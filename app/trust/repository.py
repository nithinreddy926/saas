import sqlite3
import json
import logging
from typing import Optional, List, Dict, Protocol
from datetime import datetime, timezone, timedelta
from app.trust.models import SourceProfile, TrustEvent, ReputationEdge

logger = logging.getLogger(__name__)

class TrustRepository(Protocol):
    def get_profile(self, source_id: str, tenant_id: str) -> Optional[SourceProfile]: ...
    def update_profile(self, profile: SourceProfile) -> None: ...
    def record_trust_event(self, event: TrustEvent) -> None: ...
    def upsert_reputation_edge(self, edge: ReputationEdge) -> None: ...
    def prune_reputation_edges(self, ttl_days: int) -> None: ...

class SQLiteTrustRepository:
    def __init__(self, db_path: str = "trust.db") -> None:
        self.db_path = db_path
        self._init_db()

    def _get_connection(self):
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute("PRAGMA busy_timeout=5000")
        return conn

    def _init_db(self) -> None:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS profiles (
                    source_id TEXT,
                    tenant_id TEXT,
                    trust_score REAL,
                    state TEXT,
                    data JSON,
                    last_updated REAL,
                    PRIMARY KEY (source_id, tenant_id)
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS trust_events (
                    trust_event_id TEXT PRIMARY KEY,
                    source_id TEXT,
                    tenant_id TEXT,
                    timestamp REAL,
                    data JSON
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS reputation_graph (
                    source_a TEXT,
                    source_b TEXT,
                    tenant_id TEXT,
                    weight REAL,
                    last_seen REAL,
                    PRIMARY KEY (source_a, source_b, tenant_id)
                )
            """)
            conn.commit()

    def get_profile(self, source_id: str, tenant_id: str) -> Optional[SourceProfile]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT data FROM profiles WHERE source_id = ? AND tenant_id = ?", (source_id, tenant_id))
            row = cursor.fetchone()
            if row:
                return SourceProfile.model_validate_json(row[0])
            return None

    def update_profile(self, profile: SourceProfile) -> None:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO profiles (source_id, tenant_id, trust_score, state, data, last_updated) 
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(source_id, tenant_id) DO UPDATE SET 
                    trust_score=excluded.trust_score,
                    state=excluded.state,
                    data=excluded.data,
                    last_updated=excluded.last_updated
            """, (profile.source_id, profile.tenant_id, profile.trust_score, profile.state, profile.model_dump_json(), profile.last_updated.timestamp()))
            conn.commit()

    def record_trust_event(self, event: TrustEvent) -> None:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO trust_events (trust_event_id, source_id, tenant_id, timestamp, data) 
                VALUES (?, ?, ?, ?, ?)
            """, (event.trust_event_id, event.source_id, event.tenant_id, event.timestamp.timestamp(), event.model_dump_json()))
            conn.commit()

    def upsert_reputation_edge(self, edge: ReputationEdge) -> None:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO reputation_graph (source_a, source_b, tenant_id, weight, last_seen)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(source_a, source_b, tenant_id) DO UPDATE SET
                    weight = reputation_graph.weight + excluded.weight,
                    last_seen = excluded.last_seen
            """, (edge.source_a, edge.source_b, edge.tenant_id, edge.weight, edge.last_seen.timestamp()))
            conn.commit()

    def update_profiles(self, profiles: List[SourceProfile]) -> None:
        if not profiles: return
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.executemany("""
                INSERT INTO profiles (source_id, tenant_id, trust_score, state, data, last_updated) 
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(source_id, tenant_id) DO UPDATE SET 
                    trust_score=excluded.trust_score,
                    state=excluded.state,
                    data=excluded.data,
                    last_updated=excluded.last_updated
            """, [(p.source_id, p.tenant_id, p.trust_score, p.state, p.model_dump_json(), p.last_updated.timestamp()) for p in profiles])
            conn.commit()

    def record_trust_events(self, events: List[TrustEvent]) -> None:
        if not events: return
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.executemany("""
                INSERT INTO trust_events (trust_event_id, source_id, tenant_id, timestamp, data) 
                VALUES (?, ?, ?, ?, ?)
            """, [(e.trust_event_id, e.source_id, e.tenant_id, e.timestamp.timestamp(), e.model_dump_json()) for e in events])
            conn.commit()

    def upsert_reputation_edges(self, edges: List[ReputationEdge]) -> None:
        if not edges: return
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.executemany("""
                INSERT INTO reputation_graph (source_a, source_b, tenant_id, weight, last_seen)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(source_a, source_b, tenant_id) DO UPDATE SET
                    weight = reputation_graph.weight + excluded.weight,
                    last_seen = excluded.last_seen
            """, [(e.source_a, e.source_b, e.tenant_id, e.weight, e.last_seen.timestamp()) for e in edges])
            conn.commit()

    def prune_reputation_edges(self, ttl_days: int) -> None:
        cutoff = (datetime.now(timezone.utc) - timedelta(days=ttl_days)).timestamp()
        with self._get_connection() as conn:
            conn.execute("DELETE FROM reputation_graph WHERE last_seen < ?", (cutoff,))
            conn.commit()
