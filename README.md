# SSTL: Social Stream Trust Layer

SSTL is an AI-powered infrastructure platform designed to process, filter, and semantically compress massive streams of social media posts.

## Architecture Status

- **Phase 1: Information Density Filtering** - COMPLETE
- **Phase 2: Semantic Clustering Engine** - COMPLETE
- **Phase 3: Trust & Credibility Engine** - COMPLETE
- **Phase 4: Claim Intelligence** - PENDING
- **Phase 5: Truth Confidence Engine** - PENDING

> **Project Evolution**: With the completion of Phase 3, SSTL has successfully moved from **Noise Reduction** to **Trust-Aware Information Processing**.

```mermaid
graph TD
    A[Raw Stream] --> B[Density Scoring]
    B --> C[Filtering]
    C --> D[Semantic Clustering]
    D --> E[Trust & Credibility Engine]
    E --> F[Compressed Feed]
```

## Phase 2: Semantic Clustering Engine

The Semantic Clustering Engine groups conceptually identical posts into semantic clusters, collapsing duplicate information and vastly reducing token counts for downstream processing.

### Overview

Thousands of social posts repeat the same underlying information. For instance:
- "SpaceX delayed launch due to weather."
- "Launch postponed because of weather conditions."
- "Weather forces SpaceX to delay launch."

The Clustering Engine detects this semantic similarity using dense vector embeddings and collapses them into a single `Cluster`, choosing the most information-dense and precise post as the `representative_post`.

### Performance Goals

- **Latency:** `< 100ms` per batch clustering.
- **Throughput:** Capable of scaling to `1,000+` posts per second using batched similarity math.
- **Resource Footprint:** CPU-friendly `sentence-transformers` inference (`all-MiniLM-L6-v2`) tightly coupled with LRU caching.

### Example I/O

**Input:**
```text
Launch delayed
Launch postponed
Weather caused launch delay
```

**Output:**
```json
{
  "cluster_id": "c1",
  "members": 3,
  "representative_post": "Weather caused launch delay"
}
```

### Compression Metrics

Before/After impact on token footprint:
- **Before:** 10,000 filtered posts
- **After:** 1,000 semantic clusters

**Phase 2 Achieved:**
- ✓ Duplicate collapse
- ✓ Context reduction
- ✓ Token reduction
- ✓ Information compression
- ✓ Semantic grouping

**Status:** PHASE 2 COMPLETE. Ready for Phase 3: Trust & Credibility Engine.

---

## Tech Stack

- Python 3.12
- FastAPI, Pydantic v2
- `sentence-transformers`, `numpy`
- Rich CLI Dashboard
- Pytest, Docker

## Local Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run CLI Dashboard

```bash
make run-cli
```

## Tests

```bash
make test
```
