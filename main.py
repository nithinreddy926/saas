import asyncio
from app.verification.truth_engine import TruthEngine

async def test_run():
    print("Initializing Truth Engine...")
    engine = TruthEngine()
    
    # Mock a payload
    payload = [{
        "claim_id": "claim-101",
        "text": "The launch has been delayed.",
        "context": {
            "evidence_score": 0.9,
            "support_score": 0.8,
            "source_trust_score": 0.95,
            "contradiction_score": 0.05
        }
    }]
    
    print("Running verification batch...")
    results = await engine.verify_claims_batch(payload, tenant_id="tenant-A")
    
    for res in results:
        print("\n--- VERIFICATION RESULT ---")
        print(f"Status: {res.status}")
        print(f"Truth Probability: {res.truth_probability:.2f}")
        print(f"Confidence: {res.confidence:.2f}")
        print(f"Explanation: {res.explanation.factors}")

if __name__ == "__main__":
    asyncio.run(test_run())
