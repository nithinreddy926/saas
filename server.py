from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, List
from app.verification.truth_engine import TruthEngine

app = FastAPI(
    title="SSTL Verification Engine API",
    description="Local testing server for Phase 5 Truth Confidence Engine",
    version="1.0.0"
)

# Initialize engine globally
engine = TruthEngine()

class ClaimPayload(BaseModel):
    claim_id: str
    text: str
    context: Dict[str, Any]

class VerificationRequest(BaseModel):
    tenant_id: str
    payloads: List[ClaimPayload]

@app.post("/api/v1/verify")
async def verify_claims(request: VerificationRequest):
    try:
        # Convert Pydantic payloads to dicts for the engine
        dict_payloads = [p.model_dump() for p in request.payloads]
        
        # Run the async batch process
        results = await engine.verify_claims_batch(dict_payloads, tenant_id=request.tenant_id)
        
        # Return results
        return {"status": "success", "results": results}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    return {"status": "healthy"}
