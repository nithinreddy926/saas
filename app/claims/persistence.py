import sqlite3
import json
import logging
from typing import List, Optional
from app.claims.models import EnterpriseClaim

logger = logging.getLogger(__name__)

class SQLiteClaimStore:
    def __init__(self, db_path="claims.db"):
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self._init_db()

    def _init_db(self):
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA synchronous=NORMAL")
        self.conn.execute("PRAGMA busy_timeout=5000")
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS claims (
                claim_id TEXT PRIMARY KEY,
                tenant_id TEXT,
                canonical_hash TEXT,
                subject TEXT,
                predicate TEXT,
                object TEXT,
                confidence REAL,
                state TEXT,
                lineage_json TEXT,
                needs_review BOOLEAN
            )
        """)
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_canonical ON claims(canonical_hash)")
        self.conn.commit()

    def batch_insert(self, claims: List[EnterpriseClaim]):
        # Service-Layer Validation (Defense in Depth)
        for claim in claims:
            if not claim.tenant_id or claim.tenant_id == "":
                logger.error("Service Layer Validation Failed: Missing tenant_id")
                raise ValueError("Unauthorized claim insertion attempted")
                
        cursor = self.conn.cursor()
        for claim in claims:
            cursor.execute("""
                INSERT INTO claims VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                claim.claim_id, claim.tenant_id, claim.canonical_hash,
                claim.triplet.subject, claim.triplet.predicate, claim.triplet.object,
                claim.triplet.confidence, claim.lifecycle.state,
                json.dumps(claim.lineage.model_dump()), claim.needs_human_review
            ))
        self.conn.commit()

    def get_claim(self, claim_id: str, tenant_id: str) -> Optional[dict]:
        cur = self.conn.execute("SELECT * FROM claims WHERE claim_id = ?", (claim_id,))
        row = cur.fetchone()
        if not row:
            return None
            
        # Service-Layer Tenant Validation (Defense in Depth)
        db_tenant = row[1]
        if db_tenant != tenant_id:
            logger.error(f"Tenant isolation breach attempt. Tenant {tenant_id} requested claim belonging to {db_tenant}")
            return None
            
        return {"claim_id": row[0], "tenant_id": row[1], "state": row[7]}
