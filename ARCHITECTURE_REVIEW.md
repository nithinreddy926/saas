# Phase 2 Technical Architecture Review: Semantic Clustering Engine

**Reviewer**: Principal AI Infrastructure Engineer
**Component**: Social Stream Trust Layer (SSTL) Phase 2

## 1. Memory Usage
- **Current State**: The `ClusterEngine` maintains active `Cluster` objects and an array of embeddings in memory. The `EmbeddingService` uses an `OrderedDict` LRU cache.
- **Risk**: A continuous stream of millions of posts will result in unbound memory expansion over time, inevitably leading to Out-Of-Memory (OOM) errors. 
- **Mitigation/Recommendation**: We must implement a Time-To-Live (TTL) eviction policy in the `ClusterEngine` (e.g., aging out clusters inactive for >24 hours) or a sliding window approach. 

## 2. CPU Usage
- **Current State**: We rely on `sentence-transformers` executing on the CPU, with `SimilarityEngine` leveraging NumPy for vectorized dot-product arithmetic.
- **Risk**: Transformer forward passes are computationally expensive. Without GPU acceleration, processing large batches synchronously could stall the ingestion stream during traffic spikes.
- **Mitigation/Recommendation**: Ensure `process_batch` sizes are perfectly tuned to the underlying hardware's cache and core count. We must implement background worker threads or async processing for embedding to avoid blocking the main event loop.

## 3. Scalability Bottlenecks
- **Current State**: To find the best cluster, the `SimilarityEngine` performs an exact $O(N)$ search against a dense matrix of all active cluster embeddings.
- **Risk**: As the number of active clusters $N$ scales into the hundreds of thousands, the exact dot-product matrix multiplication latency will linearly degrade, breaking our `< 100ms` SLA constraint.
- **Mitigation/Recommendation**: We must integrate an Approximate Nearest Neighbor (ANN) library such as FAISS (HNSW or IVFFlat indexes) to achieve $O(\log N)$ sub-linear retrieval times for massive scales.

## 4. Clustering Quality
- **Current State**: We use a static cosine similarity threshold (default `0.90`) to group semantically identical concepts. The `RepresentativeSelector` selects the optimal claim based on heuristics (Density, Length, Time).
- **Risk**: A rigid $0.90$ threshold may over-cluster loosely related posts in dense semantic spaces or under-cluster variations with high syntactic noise.
- **Mitigation/Recommendation**: Establish a feedback loop using sample-based human validation or an LLM-as-a-judge mechanism to dynamically tune the threshold based on empirical precision/recall metrics.

## 5. Future Distributed Deployment
- **Current State**: The architecture is stateful within a single Python process.
- **Risk**: We cannot deploy multiple replicas of the `ClusterEngine` horizontally because they do not share cluster state.
- **Mitigation/Recommendation**:
  1. Extract `EmbeddingService` into an isolated, GPU-accelerated microservice over gRPC.
  2. Migrate the in-memory `ClusterEngine` state to a distributed vector database (e.g., Qdrant, Milvus, or RedisVSS). This allows horizontal scaling of stateless processing nodes that query a centralized vector store.
