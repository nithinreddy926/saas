import json
import sqlite3
from typing import Optional, List, Dict, Protocol
from datetime import datetime, timezone
from app.trust.models import SourceProfile
from app.trust.trust_events import TrustEvent

class TrustRepository(Protocol):
    def get_profile(self, source_id: str) -> Optional[SourceProfile]: ...
    def update_profile(self, profile: SourceProfile) -> None: ...
    def bulk_update_profiles(self, profiles: List[SourceProfile]) -> None: ...
    def record_trust_event(self, event: TrustEvent) -> None: ...
    def get_trust_history(self, source_id: str) -> List[TrustEvent]: ...


class InMemoryTrustRepository:
    def __init__(self) -> None:
        self._profiles: Dict[str, SourceProfile] = {}
        self._events: Dict[str, List[TrustEvent]] = {}

    def get_profile(self, source_id: str) -> Optional[SourceProfile]:
        return self._profiles.get(source_id)

    def update_profile(self, profile: SourceProfile) -> None:
        self._profiles[profile.source_id] = profile

    def bulk_update_profiles(self, profiles: List[SourceProfile]) -> None:
        for profile in profiles:
            self.update_profile(profile)

    def record_trust_event(self, event: TrustEvent) -> None:
        if event.source_id not in self._events:
            self._events[event.source_id] = []
        self._events[event.source_id].append(event)

    def get_trust_history(self, source_id: str) -> List[TrustEvent]:
        return self._events.get(source_id, [])


class SQLiteTrustRepository:
    def __init__(self, db_path: str = "trust.db") -> None:
        self.db_path = db_path
        self._init_db()

    def _get_connection(self):
        return sqlite3.connect(self.db_path)

    def _init_db(self) -> None:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS source_profiles (
                    source_id TEXT PRIMARY KEY,
                    data JSON
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS trust_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_id TEXT,
                    timestamp TEXT,
                    data JSON
                )
            """)
            conn.commit()

    def get_profile(self, source_id: str) -> Optional[SourceProfile]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT data FROM source_profiles WHERE source_id = ?", (source_id,))
            row = cursor.fetchone()
            if row:
                return SourceProfile.model_validate_json(row[0])
            return None

    def update_profile(self, profile: SourceProfile) -> None:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO source_profiles (source_id, data) 
                VALUES (?, ?)
                ON CONFLICT(source_id) DO UPDATE SET data=excluded.data
            """, (profile.source_id, profile.model_dump_json()))
            conn.commit()

    def bulk_update_profiles(self, profiles: List[SourceProfile]) -> None:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            data = [(p.source_id, p.model_dump_json()) for p in profiles]
            cursor.executemany("""
                INSERT INTO source_profiles (source_id, data) 
                VALUES (?, ?)
                ON CONFLICT(source_id) DO UPDATE SET data=excluded.data
            """, data)
            conn.commit()

    def record_trust_event(self, event: TrustEvent) -> None:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO trust_events (source_id, timestamp, data) 
                VALUES (?, ?, ?)
            """, (event.source_id, event.timestamp.isoformat(), event.model_dump_json()))
            conn.commit()

    def get_trust_history(self, source_id: str) -> List[TrustEvent]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT data FROM trust_events WHERE source_id = ? ORDER BY timestamp ASC", (source_id,))
            rows = cursor.fetchall()
            return [TrustEvent.model_validate_json(row[0]) for row in rows]
