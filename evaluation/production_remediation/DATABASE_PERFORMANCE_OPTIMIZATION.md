# Database performance

The isolated before-and-after harness bulk-loads synthetic rows and alternates the existing findings list with risk summary. The unbounded baseline sent graph-independent read requests against 100, 1,000, 5,000 and 10,000 rows. At 10,000 and 25 readers, SQLite P95 was approximately 14.8 seconds, consistent with the audit's 15.3 seconds. The bounded repeat was approximately 0.39 seconds in the same harness. PostgreSQL's post-change P95 was approximately 0.47 seconds at the same workload point.

The legacy list keeps its array shape and now accepts bounded limit and offset. The findings console uses a projected page with server filters, sort and total. Source and severity queries have compound indexes with ingestion ID. Risk summary counts in SQL without materializing findings. JSON artifacts provide P50, P95, P99, throughput, errors, response sizes and process RSS. These are small-cohort laptop measurements. Analysis-all and broad substring search have separate operational costs.

The optional matching PostgreSQL unbounded control was interrupted when laptop host load rose sharply. It produced no complete timing artifact. SQLite supplies the controlled before-and-after comparison. PostgreSQL after-change timings are independent observed results, with no PostgreSQL speedup ratio inferred from them.
