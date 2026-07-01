import pandas as pd
import hashlib
from cachetools import TTLCache

def run_simulation(csv_path: str, max_rows: int = 10000):
    print("Loading Dataset...")
    df = pd.read_csv(csv_path, nrows=max_rows)
    
    # Simulate TrustOrchestrator profile caching (source_id)
    # Simulate Embedding Service caching (text_hash)
    
    sources = df['subreddit'].astype(str).tolist()
    texts = df['body'].astype(str).tolist()
    
    sizes_to_test = [20000, 10000, 5000, 2500, 1000]
    
    for size in sizes_to_test:
        source_cache = TTLCache(maxsize=size, ttl=86400)
        text_cache = TTLCache(maxsize=size, ttl=86400)
        
        source_hits, source_misses = 0, 0
        text_hits, text_misses = 0, 0
        
        for i in range(len(df)):
            s = sources[i]
            t = hashlib.sha256(texts[i].encode('utf-8')).hexdigest()
            
            if source_cache.get(s):
                source_hits += 1
            else:
                source_misses += 1
                source_cache[s] = True
                
            if text_cache.get(t):
                text_hits += 1
            else:
                text_misses += 1
                text_cache[t] = True
                
        source_ratio = source_hits / (source_hits + source_misses) * 100
        text_ratio = text_hits / (text_hits + text_misses) * 100
        
        print(f"Size: {size:<6} | Source Hit Ratio: {source_ratio:.2f}% | Text Hit Ratio: {text_ratio:.2f}%")

if __name__ == "__main__":
    run_simulation(r"C:\Users\vange\Downloads\kaggle_RC_2019-05.csv")
