# MPS / OpenMP Segmentation Fault Root-Cause Report

## Exact Failing Test
`tests/test_embeddings.py::test_real_sentence_transformer_embedding` exited with **code 139 (Segmentation fault)** when `OMP_NUM_THREADS=1` was not set.

## Root Cause
On macOS ARM64, PyTorch + FAISS + SentenceTransformer OpenMP thread pools collide during native embedding inference unless `OMP_NUM_THREADS=1` and `AEGIS_RETRIEVAL_DEVICE=cpu` are set before `torch` / `faiss` initialization.
