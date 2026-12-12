# PostgreSQL audit concurrency

A fresh PostgreSQL 16.15 baseline reproduced two fork points after ten concurrent HTTP ingestion writes. Eleven individual row hashes were valid. The original predecessor read and later insert were separate and admitted concurrent reads of the same head.

The append path locks a singleton row via a transactional update. Event insertion and head advancement commit or roll back with the business operation. SQLite obtains an equivalent database write lock. PostgreSQL blocks other writers until the row update commits or rolls back. A durable expected head provides a local continuity checkpoint. Existing uninitialized history is verified before adoption. Inconsistent legacy history is rejected without rewriting rows.

The fresh PostgreSQL test committed 2, 5, 10 and 25 writers with zero integrity issues, totaling 42 committed events. A rollback retained 42. A subprocess exit after flushing its append also left no committed event, and the next writer brought the intact chain to 43 rows. The verifier detects row hash changes, missing predecessors, multiple successors or roots, cycles, disconnected segments, sequence errors and an unexpected head. The local checkpoint shares the database's trust boundary.
