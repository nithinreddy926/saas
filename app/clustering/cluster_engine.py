import uuid
import time
import asyncio
import logging
import sqlite3
from typing import List, Dict, Optional
import numpy as np
import yaml

try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False

from app.ingestion.models import Tweet
from app.clustering.embedding_service import EmbeddingService
from app.clustering.cluster_models import ClusterResult

logger = logging.getLogger(__name__)

# FUTURE MIGRATION PATH:
# Currently using Shared FAISS Index + Tenant Metadata Filtering.
# For massive enterprise scale (>10M posts/tenant), transition to Dedicated Tenant FAISS Indexes
# to prevent memory pressure on a single unified structure.

def load_yaml_config() -> dict:
    try:
        with open("config/clustering.yaml", "r") as f:
            return yaml.safe_load(f)
    except Exception:
        return {"limits": {"max_cluster_count": 100000, "expiration_seconds": 86400}}

YAML_CONFIG = load_yaml_config()

class ClusterQualityMetrics:
    def __init__(self):
        self.cluster_count = 0
        self.average_cluster_size = 0.0
        self.singleton_cluster_rate = 0.0

cq_metrics = ClusterQualityMetrics()

class ClusterMetadata:
    def __init__(self, faiss_id: int, cluster_id: str, tenant_id: str, text: str, embedding_version: str, vector_blob: bytes = b""):
        self.faiss_id = faiss_id
        self.cluster_id = cluster_id
        self.tenant_id = tenant_id
        self.representative_text = text
        self.embedding_version = embedding_version
        self.vector_blob = vector_blob
        self.size = 1
        self.created_at = time.time()
        self.last_activity = time.time()

class SQLiteMetadataStore:
    def __init__(self, db_path="clusters.db"):
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self._init_db()

    def _init_db(self):
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA synchronous=NORMAL")
        self.conn.execute("PRAGMA busy_timeout=5000")
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS clusters (
                faiss_id INTEGER PRIMARY KEY,
                cluster_id TEXT,
                tenant_id TEXT,
                representative_text TEXT,
                embedding_version TEXT,
                vector_blob BLOB,
                size INTEGER,
                created_at REAL,
                last_activity REAL
            )
        """)
        self.conn.commit()

    def insert(self, meta: ClusterMetadata):
        self.conn.execute(
            "INSERT INTO clusters VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (meta.faiss_id, meta.cluster_id, meta.tenant_id, meta.representative_text,
             meta.embedding_version, meta.vector_blob, meta.size, meta.created_at, meta.last_activity)
        )
        self.conn.commit()

    def insert_many(self, metas: List[ClusterMetadata]):
        if not metas: return
        self.conn.executemany(
            "INSERT INTO clusters VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [(m.faiss_id, m.cluster_id, m.tenant_id, m.representative_text,
             m.embedding_version, m.vector_blob, m.size, m.created_at, m.last_activity) for m in metas]
        )
        self.conn.commit()

    def update_activity(self, faiss_id: int, size: int, last_activity: float):
        self.conn.execute(
            "UPDATE clusters SET size=?, last_activity=? WHERE faiss_id=?",
            (size, last_activity, faiss_id)
        )
        self.conn.commit()

    def update_activity_many(self, updates: List[tuple]):
        if not updates: return
        self.conn.executemany(
            "UPDATE clusters SET size=?, last_activity=? WHERE faiss_id=?",
            updates
        )
        self.conn.commit()

    def get_all_active(self, expiration_sec: float, current_version: str):
        now = time.time()
        cur = self.conn.execute(
            "SELECT * FROM clusters WHERE (? - last_activity) <= ? AND embedding_version = ?",
            (now, expiration_sec, current_version)
        )
        return cur.fetchall()

    def delete_expired(self, expiration_sec: float):
        now = time.time()
        self.conn.execute("DELETE FROM clusters WHERE (? - last_activity) > ?", (now, expiration_sec))
        self.conn.commit()

class ClusterEngine:
    """Production-Ready Engine utilizing FAISS, SQLite, Rebuild routines, and Quality monitoring."""
    def __init__(self, threshold: float = 0.90) -> None:
        self.threshold = threshold
        self.embedding_service = EmbeddingService()
        self.dim = 384 
        
        self.metadata_store = SQLiteMetadataStore()
        
        self.max_clusters = YAML_CONFIG["limits"].get("max_cluster_count", 100000)
        self.expiration_sec = YAML_CONFIG["limits"].get("expiration_seconds", 86400)
        self.version = self.embedding_service.version
        
        self._lock = asyncio.Lock()
        
        self.index = None
        self.faiss_id_counter = 0
        if FAISS_AVAILABLE:
            self._load_or_rebuild_faiss()

    def _load_or_rebuild_faiss(self):
        try:
            self.index = faiss.read_index(f"faiss_{self.version}.bin")
            self.faiss_id_counter = self.index.ntotal
            logger.info("FAISS index loaded successfully.")
        except Exception:
            logger.warning("FAISS index missing or corrupt. Initiating REBUILD procedure.")
            self.index = faiss.IndexFlatIP(self.dim)
            self._rebuild_from_sqlite()

    def _rebuild_from_sqlite(self):
        t0 = time.perf_counter()
        rows = self.metadata_store.get_all_active(self.expiration_sec, self.version)
        if not rows:
            self.faiss_id_counter = 0
            return
            
        self.metadata_store.conn.execute("BEGIN TRANSACTION")
        self.metadata_store.conn.execute("DELETE FROM clusters WHERE embedding_version=?", (self.version,))
        
        self.faiss_id_counter = 0
        for row in rows:
            blob = row[5]
            emb_np = np.frombuffer(blob, dtype=np.float32).reshape(1, -1) if blob else np.zeros((1, self.dim), dtype=np.float32)
            self.index.add(emb_np)
            
            meta = ClusterMetadata(self.faiss_id_counter, row[1], row[2], row[3], row[4], blob)
            meta.size = row[6]
            meta.created_at = row[7]
            meta.last_activity = row[8]
            self.metadata_store.conn.execute(
                "INSERT INTO clusters VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (meta.faiss_id, meta.cluster_id, meta.tenant_id, meta.representative_text,
                 meta.embedding_version, meta.vector_blob, meta.size, meta.created_at, meta.last_activity)
            )
            self.faiss_id_counter += 1
            
        self.metadata_store.conn.commit()
        latency = time.perf_counter() - t0
        logger.info(f"FAISS Rebuild complete in {latency:.2f} seconds.")

    def _update_quality_metrics(self):
        rows = self.metadata_store.get_all_active(self.expiration_sec, self.version)
        if not rows:
            return
        sizes = [r[6] for r in rows]  # r[6] is the size column, r[5] is vector_blob
        cq_metrics.cluster_count = len(sizes)
        cq_metrics.average_cluster_size = sum(sizes) / len(sizes)
        cq_metrics.singleton_cluster_rate = sizes.count(1) / len(sizes)
        if cq_metrics.singleton_cluster_rate > 0.90:
            logger.warning("Clustering degradation alert: >90% singleton clusters detected.")

    async def process_batch(self, tweets: List[Tweet], tenant_id: str = "default") -> List[ClusterResult]:
        if not tweets:
            return []
            
        texts = [t.text for t in tweets]
        embeddings = await self.embedding_service.encode(texts)
        
        results: List[ClusterResult] = []
        
        embeddings_np = np.array(embeddings).astype('float32')
        if FAISS_AVAILABLE and self.index and self.index.ntotal > 0:
            k = min(5, self.index.ntotal)
            distances, indices = self.index.search(embeddings_np, k)
        else:
            distances, indices = np.zeros((len(tweets), 1)), np.full((len(tweets), 1), -1)

        async with self._lock:
            self.metadata_store.delete_expired(self.expiration_sec)
            
            pending_inserts = []
            pending_updates = []
            
            for i, tweet in enumerate(tweets):
                emb = embeddings_np[i:i+1]
                assigned = False
                
                for j in range(len(indices[i])):
                    faiss_id = indices[i][j]
                    sim = distances[i][j]
                    
                    if faiss_id == -1 or sim < self.threshold:
                        continue
                        
                    cur = self.metadata_store.conn.execute("SELECT * FROM clusters WHERE faiss_id=? AND tenant_id=?", (int(faiss_id), tenant_id))
                    row = cur.fetchone()
                    if row:
                        size = row[6] + 1
                        last_activity = time.time()
                        pending_updates.append((size, last_activity, int(faiss_id)))
                        
                        results.append(ClusterResult(
                            post_id=tweet.id,
                            cluster_id=row[1],
                            is_new_cluster=False,
                            similarity_score=float(sim),
                            cluster_size_after=size,
                            embedding=emb[0],
                            embedding_version=self.version,
                            embedding_dimension=self.dim,
                            embedding_source="Phase2_ClusterEngine"
                        ))
                        assigned = True
                        break
                
                if not assigned:
                    if self.index and self.index.ntotal >= self.max_clusters:
                        continue
                        
                    new_cluster_id = str(uuid.uuid4())
                    faiss_id = self.faiss_id_counter
                    self.faiss_id_counter += 1
                    
                    vector_blob = emb.tobytes()
                    meta = ClusterMetadata(faiss_id, new_cluster_id, tenant_id, tweet.text, self.version, vector_blob)
                    pending_inserts.append(meta)
                    
                    if FAISS_AVAILABLE:
                        self.index.add(emb)
                        
                    results.append(ClusterResult(
                        post_id=tweet.id,
                        cluster_id=new_cluster_id,
                        is_new_cluster=True,
                        similarity_score=1.0,
                        cluster_size_after=1,
                        embedding=emb[0],
                        embedding_version=self.version,
                        embedding_dimension=self.dim,
                        embedding_source="Phase2_ClusterEngine"
                    ))
                    
            if pending_updates:
                self.metadata_store.update_activity_many(pending_updates)
            if pending_inserts:
                self.metadata_store.insert_many(pending_inserts)
                
            self._update_quality_metrics()
                    
        return results

    def snapshot(self):
        if FAISS_AVAILABLE and self.index:
            faiss.write_index(self.index, f"faiss_{self.version}.bin")
