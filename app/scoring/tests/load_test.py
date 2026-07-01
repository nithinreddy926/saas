import time
import asyncio
from app.scoring.information_density import InformationDensityScorer

async def simulate_load(total_posts: int, batch_size: int):
    scorer = InformationDensityScorer()
    
    # 60% duplicate rate simulation (very common in social media Retweets/Shares)
    texts = [
        "This is a totally normal text without clickbait.",
        "Launch delayed due to weather! 🚀 #SpaceX",
        "YOU WON'T BELIEVE what happens next!!!",
        "Just eating lunch.",
        "Launch delayed due to weather! 🚀 #SpaceX" # Duplicate
    ] * (batch_size // 5)
    
    batches = total_posts // batch_size
    latencies = []
    
    print(f"Starting Load Test: {total_posts} posts in batches of {batch_size}")
    start_total = time.perf_counter()
    
    for _ in range(batches):
        t0 = time.perf_counter()
        await scorer.score_batch(texts, tenant_id="tenant_load_test")
        latencies.append((time.perf_counter() - t0) * 1000)
        
    total_time = time.perf_counter() - start_total
    
    latencies.sort()
    p50 = latencies[len(latencies)//2]
    p95 = latencies[int(len(latencies)*0.95)]
    p99 = latencies[int(len(latencies)*0.99)]
    
    print("\n--- Load Test Results ---")
    print(f"Total Time: {total_time:.2f}s")
    print(f"Throughput: {total_posts/total_time:.0f} posts/sec")
    print(f"Avg Batch Latency (N={batch_size}): {sum(latencies)/len(latencies):.2f}ms")
    print(f"P50 Batch Latency: {p50:.2f}ms")
    print(f"P95 Batch Latency: {p95:.2f}ms")
    print(f"P99 Batch Latency: {p99:.2f}ms")

if __name__ == "__main__":
    asyncio.run(simulate_load(total_posts=50000, batch_size=1000))
