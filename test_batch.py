import urllib.request
import json
import random
import time

def generate_mock_payloads(count=1000):
    payloads = []
    for i in range(count):
        # Randomize scores to test the engine's sorting/math logic
        evidence_score = random.uniform(0.1, 1.0)
        contradiction_score = random.uniform(0.0, 0.5)
        
        payloads.append({
            "claim_id": f"claim-batch-{i}",
            "text": f"This is automated test claim #{i}",
            "context": {
                "evidence_score": evidence_score,
                "support_score": random.uniform(0.5, 1.0),
                "source_trust_score": random.uniform(0.4, 0.9),
                "contradiction_score": contradiction_score,
                "evidence_count": random.randint(1, 20)
            }
        })
    return payloads

def run_batch_test():
    url = "http://127.0.0.1:8000/api/v1/verify"
    
    print(f"Generating 1000 claims...")
    data = {
        "tenant_id": "tenant-A",
        "payloads": generate_mock_payloads(1000)
    }
    
    json_data = json.dumps(data).encode('utf-8')
    
    req = urllib.request.Request(url, data=json_data, headers={'Content-Type': 'application/json'})
    
    print("Sending 1000 claims to the server. Waiting for SingleFlight Async Orchestrator to process...")
    start_time = time.time()
    
    try:
        with urllib.request.urlopen(req) as response:
            result = json.loads(response.read().decode('utf-8'))
            end_time = time.time()
            
            processed = len(result.get("results", []))
            print(f"\n✅ SUCCESS!")
            print(f"Processed: {processed} claims")
            print(f"Time Taken: {end_time - start_time:.2f} seconds")
            
            # Let's count the statuses to show the math worked
            statuses = {"LIKELY_TRUE": 0, "LIKELY_FALSE": 0, "INCONCLUSIVE": 0}
            for res in result.get("results", []):
                if res and "status" in res:
                    statuses[res["status"]] += 1
                    
            print(f"\nEngine Verdicts:")
            print(f"LIKELY_TRUE:  {statuses['LIKELY_TRUE']}")
            print(f"LIKELY_FALSE: {statuses['LIKELY_FALSE']}")
            print(f"INCONCLUSIVE: {statuses['INCONCLUSIVE']}")
            
    except Exception as e:
        print(f"Error during request: {e}")

if __name__ == "__main__":
    run_batch_test()
