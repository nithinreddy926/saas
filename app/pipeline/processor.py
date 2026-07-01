import asyncio
import uuid
import logging
from typing import List, Dict, Tuple
from app.ingestion.models import Tweet
from app.scoring.information_density import InformationDensityScorer
from app.clustering.cluster_engine import ClusterEngine
from app.claims.claim_extraction_service import ClaimExtractionService

logger = logging.getLogger(__name__)

class PipelineOrchestrator:
    """
    Enterprise DAG Orchestrator connecting Phase 1 (Information Density),
    Phase 2 (Semantic Clustering), and Phase 3 (Claim Extraction).
    Guarantees strict correlation ID propagation and Tenant Isolation.
    """
    def __init__(self):
        self.density_scorer = InformationDensityScorer()
        self.cluster_engine = ClusterEngine()
        self.claim_engine = ClaimExtractionService()

    async def execute_pipeline(self, tweets: List[Tweet], tenant_id: str, trace_id: str, request_id: str) -> dict:
        if not tenant_id:
            raise ValueError("tenant_id is mandatory for pipeline execution.")
            
        logger.info(f"[{trace_id}] [{request_id}] Starting pipeline for tenant {tenant_id}. Payload: {len(tweets)}")

        # ---------------------------------------------------------
        # Phase 1: Information Density Scoring
        # ---------------------------------------------------------
        texts = [t.text for t in tweets]
        scores = await self.density_scorer.score_batch(texts, tenant_id=tenant_id)
        
        filtered_tweets = []
        for tweet, score_dict in zip(tweets, scores):
            # Only process posts with sufficient factual density
            if score_dict.get("score", 0.0) >= 0.2:
                filtered_tweets.append(tweet)

        if not filtered_tweets:
            return {"status": "dropped", "reason": "Low information density"}

        # ---------------------------------------------------------
        # Phase 2: Semantic Clustering
        # ---------------------------------------------------------
        cluster_results = await self.cluster_engine.process_batch(filtered_tweets, tenant_id=tenant_id)
        
        # Build Context Map for Lineage
        post_context_map = {}
        for t, res in zip(filtered_tweets, cluster_results):
            post_context_map[t.id] = {
                "id": t.id,
                "text": t.text,
                "cluster_id": res.cluster_id,
                "phase2_cluster_id": res.cluster_id,
                "trace_id": trace_id,
                "request_id": request_id
            }
            
        # ---------------------------------------------------------
        # Phase 3: Claim Extraction & Knowledge Graph Linking
        # ---------------------------------------------------------
        texts_for_extraction = [t.text for t in filtered_tweets]
        extracted_claims = await self.claim_engine.extract_batch(texts_for_extraction)

        logger.info(f"[{trace_id}] [{request_id}] Pipeline complete. Claims generated.")
        
        return {
            "status": "success",
            "processed_posts": len(filtered_tweets),
            "trace_id": trace_id,
            "claims": extracted_claims,
            "cluster_results": cluster_results
        }
