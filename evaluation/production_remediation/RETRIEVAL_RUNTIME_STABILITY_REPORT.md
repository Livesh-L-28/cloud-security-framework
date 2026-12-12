# Retrieval runtime stability

The audit recorded a native Metal command-buffer assertion after both retrieval branches began loading models. The crash did not identify an individual kernel and did not implicate FAISS. Device selection previously came from library defaults. Both wrappers now log explicit CPU defaults and serialize model import, construction and execution. They cache initialized models by device and artifact revision. MPS must be selected explicitly and startup fails clearly when it is unavailable.

Device probes run each combination in a fresh subprocess and record exit status, processing time and peak RSS in devices.json. They test the revised serialized runtime. The original unsynchronized Metal crash remains the comparison evidence. The original workflow and recovery fixtures reran over the actual application with real retrieval on CPU.

| Embedding | Reranker | Results | Elapsed for 10 queries | Peak RSS |
|---|---|---:|---:|---:|
| CPU | CPU | 10/10 | 30.35 s | 719 MiB |
| MPS | CPU | 10/10 | 30.11 s | 775 MiB |
| CPU | MPS | 10/10 | 16.07 s | 531 MiB |
| MPS | MPS | 10/10 | 21.93 s | 546 MiB |

All four probes completed with the new global lock. These short GPU experiments do not establish production stability. The CPU startup path was exercised independently in the Docker deployment.
