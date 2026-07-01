import urllib.request
import json
import time
import sys

try:
    import pandas as pd
except ImportError:
    print("Error: pandas is not installed. Please run: pip install pandas openpyxl")
    sys.exit(1)

def upload_excel_data(file_path: str, tenant_id: str = "tenant-A"):
    print(f"Reading Excel file: {file_path}")
    try:
        # Read the Excel file
        df = pd.read_excel(file_path)
    except Exception as e:
        print(f"Failed to read Excel file. Make sure the file exists and is a valid Excel file. Error: {e}")
        return

    # Check for required columns. If missing, we'll use defaults so it doesn't crash.
    expected_columns = ["claim_id", "text", "evidence_score", "support_score", "source_trust_score", "contradiction_score"]
    
    payloads = []
    
    # Iterate through the rows and build the payloads
    for index, row in df.iterrows():
        # Use defaults if the column doesn't exist in the Excel file
        claim_id = str(row.get("claim_id", f"excel-claim-{index}"))
        text = str(row.get("text", "No text provided"))
        
        # We use .get() with a default in case the column is missing or empty
        context = {
            "evidence_score": float(row.get("evidence_score", 0.5) if pd.notna(row.get("evidence_score", 0.5)) else 0.5),
            "support_score": float(row.get("support_score", 0.5) if pd.notna(row.get("support_score", 0.5)) else 0.5),
            "source_trust_score": float(row.get("source_trust_score", 0.5) if pd.notna(row.get("source_trust_score", 0.5)) else 0.5),
            "contradiction_score": float(row.get("contradiction_score", 0.1) if pd.notna(row.get("contradiction_score", 0.1)) else 0.1),
        }
        
        payloads.append({
            "claim_id": claim_id,
            "text": text,
            "context": context
        })

    print(f"Successfully loaded {len(payloads)} claims from Excel.")
    
    # Prepare the API request
    url = "http://127.0.0.1:8000/api/v1/verify"
    data = {
        "tenant_id": tenant_id,
        "payloads": payloads
    }
    
    json_data = json.dumps(data).encode('utf-8')
    req = urllib.request.Request(url, data=json_data, headers={'Content-Type': 'application/json'})
    
    print("Sending batch to the SSTL local server...")
    start_time = time.time()
    
    try:
        with urllib.request.urlopen(req) as response:
            result = json.loads(response.read().decode('utf-8'))
            end_time = time.time()
            
            processed = len(result.get("results", []))
            print(f"\n✅ SUCCESS!")
            print(f"Processed: {processed} claims")
            print(f"Time Taken: {end_time - start_time:.2f} seconds")
            
            # Print a summary of the engine verdicts
            statuses = {"LIKELY_TRUE": 0, "LIKELY_FALSE": 0, "INCONCLUSIVE": 0}
            for res in result.get("results", []):
                if res and "status" in res:
                    status = res["status"]
                    if status not in statuses:
                        statuses[status] = 0
                    statuses[status] += 1
                    
            print(f"\nEngine Verdicts Summary:")
            for status, count in statuses.items():
                print(f"{status}: {count}")
                
    except Exception as e:
        print(f"Error during API request: {e}")

if __name__ == "__main__":
    # Specify the name of your Excel file here
    excel_file = "test_data.xlsx"
    upload_excel_data(excel_file)
