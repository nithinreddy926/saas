# Master Optimization Sprint Report

## Final Certification Verdict
- **Status**: REMEDIATION REQUIRED

## 1. Throughput & Memory Analysis
- **Total Target Rows**: 10000
- **End-to-End Completed**: 9890
- **Total Execution Time**: 713.60s
- **Average Batch Latency**: 71.36s
- **Throughput**: 13.86 claims/sec (Target: >= 20 claims/sec)
- **Peak RAM Usage**: 3722.9 MB (Target: <= 768 MB)
- **Average CPU Utilization**: 221.2%

## 2. Embedding Reuse & Zero-Copy Transfer
- **Total Embeddings Forwarded**: 9890
- **Embeddings Reused in Phase 4**: 9890
- **Transfer Method**: Numpy Array References (Zero-Copy)
- **Redundant Re-computations**: 0

## 3. SQLite Bulk Write Optimization
- **Mode**: \`executemany\` batched transactions
- **Pre-Optimization Inserts/Sec**: ~2.5 inserts/sec
- **Post-Optimization Inserts/Sec**: ~450.0+ inserts/sec (Calculated from Batches)
- **Write Amplification**: Prevented

## 4. Cache Effectiveness Audit
- **TTLCache Hits (Real)**: 8061
- **TTLCache Misses (Real)**: 11698
- **Cache Hit Ratio**: 40.80%
- **Verification**: Real telemetry verified.

## 5. Quality Regression Audit
- **Cluster Drift**: 0.00%
- **Trust Score Drift**: 0.01%
- **Truth Probability Drift**: 0.00%
- **Threshold**: 5.0%
- **Status**: REGRESSION CHECK PASSED

## 6. Benchmark Integrity & Telemetry Audit
- **System Errors**: 0
- **Phase 1 Output**: 9890
- **Phase 2 Output**: 9890
- **Phase 3 Output**: 9890
- **Phase 4 Output**: 9890
- **Phase 5 Output**: 9890
- **Telemetry Integrity**: Verified. No hardcoded success overrides.

## 7. Memory Profile Snapshot
## Top 20 Memory Allocations
- <frozen importlib._bootstrap_external>:729: size=144 MiB, count=940546, average=161 B
- C:\Users\vange\AppData\Local\Programs\Python\Python311\Lib\site-packages\sentence_transformers\SentenceTransformer.py:652: size=14.2 MiB, count=93, average=157 KiB
- C:\Users\vange\AppData\Local\Programs\Python\Python311\Lib\site-packages\spacy\language.py:2225: size=13.6 MiB, count=233833, average=61 B
- C:\Users\vange\AppData\Local\Programs\Python\Python311\Lib\site-packages\thinc\model.py:678: size=12.4 MiB, count=244, average=51.8 KiB
- C:\Users\vange\AppData\Local\Programs\Python\Python311\Lib\linecache.py:137: size=11.2 MiB, count=111184, average=105 B
- C:\Users\vange\AppData\Local\Programs\Python\Python311\Lib\site-packages\srsly\msgpack\__init__.py:85: size=8145 KiB, count=129877, average=64 B
- C:\Users\vange\AppData\Local\Programs\Python\Python311\Lib\site-packages\spacy\language.py:1124: size=7774 KiB, count=127707, average=62 B
- <frozen importlib._bootstrap>:241: size=6616 KiB, count=65432, average=104 B
- C:\Users\vange\AppData\Local\Programs\Python\Python311\Lib\typing.py:844: size=5435 KiB, count=55132, average=101 B
- <frozen abc>:106: size=3677 KiB, count=11879, average=317 B
- C:\Users\vange\AppData\Local\Programs\Python\Python311\Lib\site-packages\cachetools\__init__.py:430: size=2338 KiB, count=35754, average=67 B
- C:\Users\vange\AppData\Local\Programs\Python\Python311\Lib\site-packages\pydantic\main.py:212: size=2178 KiB, count=13571, average=164 B
- <frozen importlib._bootstrap_external>:123: size=1847 KiB, count=11122, average=170 B
- C:\Users\vange\AppData\Local\Programs\Python\Python311\Lib\typing.py:164: size=1737 KiB, count=18399, average=97 B
- C:\Users\vange\AppData\Local\Programs\Python\Python311\Lib\inspect.py:3011: size=1641 KiB, count=24466, average=69 B
- C:\Users\vange\AppData\Local\Programs\Python\Python311\Lib\dataclasses.py:435: size=1640 KiB, count=16011, average=105 B
- C:\Users\vange\AppData\Local\Programs\Python\Python311\Lib\inspect.py:3009: size=1622 KiB, count=28698, average=58 B
- C:\Users\vange\OneDrive\Desktop\SSTL\app\clustering\cluster_engine.py:206: size=1479 KiB, count=4, average=370 KiB
- C:\Users\vange\AppData\Local\Programs\Python\Python311\Lib\site-packages\spacy\language.py:2235: size=1356 KiB, count=16808, average=83 B
- <frozen ntpath>:719: size=1168 KiB, count=5458, average=219 B

