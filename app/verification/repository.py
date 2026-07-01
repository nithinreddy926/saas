import sqlite3
import json
import logging
from typing import Optional, List, Dict
from datetime import datetime, timezone

from app.verification.models import (
    VerificationResult, EvidenceSnapshot, TruthAuditTrail, ContradictionEdge, VerificationStatus
)

logger = logging.getLogger(__name__)

class SQLiteVerificationRepository:
    def __init__(self, db_path: str = "verification.db"):
        self.db_path = db_path
        self._init_db()

    def _get_connection(self):
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute("PRAGMA busy_timeout=5000")
        return conn

    def _init_db(self):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS verification_results (
                    claim_id TEXT,
                    tenant_id TEXT,
                    status TEXT,
                    truth_probability REAL,
                    data JSON,
                    PRIMARY KEY (claim_id, tenant_id)
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS evidence_snapshots (
                    snapshot_id TEXT PRIMARY KEY,
                    claim_id TEXT,
                    tenant_id TEXT,
                    data JSON
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS truth_audit_trail (
                    audit_id TEXT PRIMARY KEY,
                    claim_id TEXT,
                    tenant_id TEXT,
                    timestamp REAL,
                    data JSON
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS contradiction_registry (
                    claim_a TEXT,
                    claim_b TEXT,
                    tenant_id TEXT,
                    contradiction_strength REAL,
                    timestamp REAL,
                    data JSON,
                    PRIMARY KEY (claim_a, claim_b, tenant_id)
                )
            """)
            conn.commit()

    def get_verification(self, claim_id: str, tenant_id: str) -> Optional[VerificationResult]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT data FROM verification_results WHERE claim_id=? AND tenant_id=?", (claim_id, tenant_id))
            row = cursor.fetchone()
            if row:
                return VerificationResult.model_validate_json(row[0])
            return None

    def upsert_verification(self, result: VerificationResult):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO verification_results (claim_id, tenant_id, status, truth_probability, data)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(claim_id, tenant_id) DO UPDATE SET
                    status=excluded.status,
                    truth_probability=excluded.truth_probability,
                    data=excluded.data
            """, (result.claim_id, result.tenant_id, result.status.value, result.truth_probability, result.model_dump_json()))
            conn.commit()

    def record_snapshot(self, snapshot: EvidenceSnapshot):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO evidence_snapshots (snapshot_id, claim_id, tenant_id, data)
                VALUES (?, ?, ?, ?)
            """, (snapshot.snapshot_id, snapshot.claim_id, snapshot.tenant_id, snapshot.model_dump_json()))
            conn.commit()

    def record_audit_trail(self, audit: TruthAuditTrail):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO truth_audit_trail (audit_id, claim_id, tenant_id, timestamp, data)
                VALUES (?, ?, ?, ?, ?)
            """, (audit.audit_id, audit.claim_id, audit.tenant_id, audit.timestamp.timestamp(), audit.model_dump_json()))
            conn.commit()

    def register_contradiction(self, edge: ContradictionEdge):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO contradiction_registry (claim_a, claim_b, tenant_id, contradiction_strength, timestamp, data)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(claim_a, claim_b, tenant_id) DO UPDATE SET
                    contradiction_strength=excluded.contradiction_strength,
                    timestamp=excluded.timestamp,
                    data=excluded.data
            """, (edge.claim_a, edge.claim_b, edge.tenant_id, edge.contradiction_strength, edge.timestamp.timestamp(), edge.model_dump_json()))
            conn.commit()
