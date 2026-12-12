# Performance and load

**FAIL** for production-scale responsiveness on the test laptop. Hardware was MacBookPro18,3 with Apple M1 Pro, eight reported CPU cores and 16 GiB unified memory. Synthetic seed 746201, real ASGI routes, SQLite, distinct identifiers and no per-finding inference. The read workload alternated the full findings list and risk summary.

| Findings | Incremental ingest/s | Correlation s | Graph build ms | Read P95 ms, 25 readers | Peak RSS MiB |
|---:|---:|---:|---:|---:|---:|
| 100 | 17.3 | 0.01 | 1 | 375 | 160 |
| 1,000 | 17.3 | 2.28 | 6 | 1,056 | 185 |
| 5,000 | 21.0 | 20.11 | 31 | 8,948 | 305 |
| 10,000 | 8.1 | 83.16 | 63 | 15,329 | 409 |

All read cohorts recorded zero HTTP errors. The result file records cohort sizes, throughput, percentiles, CPU time and filtered SQL latency. Cohorts were 10, 10, 10 and 25 requests at concurrency 1, 5, 10 and 25. Correlation is quadratic and produced no incidents among these independent records. Other stages ran on the same laptop during portions of this test. Browser workload, PostgreSQL capacity and distributed queues were NOT TESTED.
