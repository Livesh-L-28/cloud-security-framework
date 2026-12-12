# Cloud Security Framework — Member 3 (AI-Powered Security Intelligence & Governance Engine)

Part of: **"An AI-Driven Framework for Cloud Misconfiguration Detection, API Threat Intelligence and Adaptive Security Governance."**

## Member 3 Responsibilities
- **AI-Powered Security Intelligence**: Analyze cloud (AWS) and API security findings using a local LLM.
- **Evidence-Grounded Reasoning**: Separate scanner-observed facts from general security knowledge and AI interpretation, while explicitly reporting evidence gaps.
- **Adaptive Governance**: Surface human-approval requirements before remediation actions.

## Day 1 Architecture
```
FindingInput (Pydantic)
   │
   ▼
prompts.py (System + Untrusted Data Wrapper)
   │
   ▼
OllamaClient (localhost:11434, llama3.2:3b, JSON mode)
   │
   ▼
llm_service.py (Bounded retry + finding_id check)
   │
   ▼
SecurityAnalysis (Pydantic)
```

## Prerequisites
- Python 3.12+
- [Ollama](https://ollama.com/) installed locally
- `llama3.2:3b` model pulled (`ollama pull llama3.2:3b`)

## Installation
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## Running Ollama
Ensure the Ollama service is running:
```bash
ollama serve
```
(On macOS, the Ollama desktop app or background service may already be running on `http://localhost:11434`.)

## Running the Demonstration
```bash
PYTHONPATH=. python3 examples/day1_security_analyst.py
```

## Running Tests
Run unit tests (mocked Ollama, no running LLM required):
```bash
PYTHONPATH=. pytest -m "not integration"
```

Run the manual Ollama integration test (requires `ollama serve` and `llama3.2:3b`):
```bash
PYTHONPATH=. pytest -m integration
```

## Current Limitations (Day 1)
- Single-finding analysis only (no RAG, vector store, or multi-agent LangGraph orchestration yet).
- Relies on `llama3.2:3b` JSON-mode adherence; complex findings may still trigger bounded retries.
- No automated remediation execution (governance approval is flagged via `approval_required`).

---

## Day 2 — Security Knowledge-Base Ingestion Pipeline

### Day 2 Architecture
```
Document Discovery (AWS / OWASP / NIST)
   │
   ▼
document_loader.py (PDF, HTML, Markdown, TXT)
   │
   ▼
text_cleaner.py (Whitespace & page artifact normalization)
   │
   ▼
chunking.py (Sentence-aware ~600-token chunks, ~90-token overlap)
   │
   ▼
metadata.py (Pydantic ChunkMetadata + stable IDs)
   │
   ▼
ingestion.py (JSONL persistence + ingestion_manifest.json)
```

### Folder Structure
- `knowledge_base/aws/` — Official AWS security documentation
- `knowledge_base/owasp/` — Official OWASP API Security documentation
- `knowledge_base/nist/` — Official NIST Cybersecurity Framework documentation
- `knowledge_base/processed/` — Validated JSONL chunk files (`aws_chunks.jsonl`, `owasp_chunks.jsonl`, `nist_chunks.jsonl`)
- `knowledge_base/manifests/` — `ingestion_manifest.json` tracking status, errors, and duplicate prevention

### Supported Document Formats
- **PDF** (`.pdf`) — Extracts text per page and preserves `page_number`
- **HTML** (`.html`, `.htm`) — Extracts title, headings (`section`), and body text
- **Markdown** (`.md`, `.markdown`) — Splits by headings and preserves `section`
- **Plain Text** (`.txt`) — Extracts raw text

### Adding Documentation
Place official files in the corresponding directory:
- **AWS**: `knowledge_base/aws/`
- **OWASP**: `knowledge_base/owasp/`
- **NIST**: `knowledge_base/nist/`

### Running Ingestion
```bash
PYTHONPATH=. python3 -m intelligence.rag.ingestion --category AWS --input knowledge_base/aws
PYTHONPATH=. python3 -m intelligence.rag.ingestion --category OWASP --input knowledge_base/owasp
PYTHONPATH=. python3 -m intelligence.rag.ingestion --category NIST --input knowledge_base/nist
```

### Running Day 2 Tests
```bash
PYTHONPATH=. pytest -m "not integration" -v
```

### Source Traceability & Day 3 Readiness
Every chunk in `knowledge_base/processed/*.jsonl` carries `chunk_id`, `document_id`, `source_category`, `document_title`, `source_url`, `filename`, `section`, and `page_number`. This metadata will power Day 3's Hybrid RAG (dense embeddings + BM25) so retrieved security guidance can be cited accurately without hallucinating sources.

### Day 2 Known Limitations
- Token counting uses whitespace word-count approximation rather than a model-specific BPE tokenizer.
- HTML pages with heavy client-side JavaScript rendering may yield minimal static text.
- No embeddings, FAISS, BM25, or reranking are implemented yet (scheduled for Day 3).

---

## Day 3 — Hybrid RAG Retrieval Engine

### Hybrid RAG Architecture
```
User Query
   ├──► EmbeddingEngine (all-MiniLM-L6-v2) ──► FaissVectorStore (Cosine / IP)
   └──► Technical Tokenizer ──────────────────► BM25KeywordSearch (BM25Okapi)
                                                      │
                                                      ▼
                                       Reciprocal Rank Fusion (k=60)
                                                      │
                                                      ▼
                                    Deduplicated, Filtered RetrievalResponse
```

### Why FAISS + BM25 + RRF?
- **FAISS (`IndexFlatIP` with L2-normalized `all-MiniLM-L6-v2`, 384-dim)**: Captures semantic similarity for natural-language security questions.
- **BM25 (`BM25Okapi`)**: Preserves exact technical identifiers (e.g., `s3:GetObject`, `/api/v1/users`, `aws:SecureTransport`) that dense embeddings can blur.
- **Reciprocal Rank Fusion (`k=60`)**: Combines heterogeneous rank lists (`sum(1 / (k + rank))`) without requiring score calibration.

### Building & Inspecting Indexes
```bash
PYTHONPATH=. python3 -m intelligence.rag.indexing build
PYTHONPATH=. python3 -m intelligence.rag.indexing rebuild
PYTHONPATH=. python3 -m intelligence.rag.indexing status
```

### Query Example & Demonstration
```bash
PYTHONPATH=. python3 examples/day3_hybrid_retrieval.py
```

### Persistence & Metadata Filtering
- FAISS index & metadata: `knowledge_base/indexes/faiss/index.faiss` and `metadata.jsonl`
- BM25 corpus: `knowledge_base/indexes/bm25/corpus_chunks.jsonl`
- Index manifest: `knowledge_base/indexes/index_manifest.json`
- Optional `RetrievalFilters` (`source_category`, `topic`, `threat_category`, `document_id`, `content_type`) are enforced consistently on both FAISS and BM25.

### Day 3 Limitations & Day 4 Readiness
- Full rebuild is used when processed chunks change (no incremental embedding cache yet).
- No cross-encoder reranking yet (planned for Day 4 to re-score top RRF candidates).

---

## Day 4 — Cross-Encoder Reranking & Evidence-Grounded LLM

### Architecture
```
Query
   │
   ▼
HybridRetriever (Dense top-10 + BM25 top-10 + RRF)
   │
   ▼
CrossEncoderReranker (cross-encoder/ms-marco-MiniLM-L-6-v2, top 3–5)
   │
   ▼
grounded_service.py (Llama 3.2 3B + Citation Validation)
   │
   ▼
GroundedSecurityAnalysis (Pydantic + verified EvidenceCitations)
```

### Why Reranking & Citation Validation?
- **Cross-Encoder Reranking**: Jointly encodes `(query, passage)` pairs for higher precision than bi-encoder cosine + RRF alone.
- **Citation Validation**: Every `EvidenceCitation.chunk_id` returned by Llama 3.2 3B is verified against the actual retrieved `chunk_id`s; invented citations are rejected and retried within a bounded limit.

### Running the Day 4 Demonstration
```bash
PYTHONPATH=. python3 examples/day4_grounded_security_analysis.py
```

### Day 4 Limitations
- Evaluation uses qualitative demonstration queries rather than a manually labelled ground-truth benchmark.
- `approval_required` remains advisory; deterministic governance rules and LangGraph orchestration are planned for later days.

---

## Day 5 — Threat Intelligence, Risk Scoring & Knowledge Graph

### Architecture
- **`risk_scoring.py`**: Deterministic prototype formula `R = (0.4 * Severity) + (0.3 * Exposure) + (0.2 * Impact) + (0.1 * Confidence)` with factors normalized to `0–100` (`LOW` 0–29, `MEDIUM` 30–49, `HIGH` 50–74, `CRITICAL` 75–100).
- **`correlation.py`**: Evidence-based correlation (`SAME_RESOURCE`, `API_TO_AWS_RESOURCE`, `SHARED_IDENTITY`, `SHARED_TRACE_OR_REQUEST_ID`, `SAME_AWS_ACCOUNT` within configurable time window). Never correlates on description similarity or time proximity alone.
- **`knowledge_graph.py`**: NetworkX `MultiDiGraph` linking `SECURITY_FINDING`, cloud/API resources, identities, `AWS_ACCOUNT`, and `CORRELATED_INCIDENT` nodes with portable JSON export.
- **`engine.py`**: Unified `analyze_findings()` service.

### Running Day 5 Demonstration & Tests
```bash
PYTHONPATH=. python3 examples/day5_threat_intelligence.py
PYTHONPATH=. pytest -m "not integration" -v
```

### Day 5 Limitations
- Risk scoring uses prototype heuristic weights (`1.0.0-prototype`) rather than calibrated organizational asset criticality.
- Correlation relies on explicit identifiers (`resource_id`, `principal`, `trace_id`, `account_id`) present in finding evidence.

---

## Day 6 — Six-Agent LangGraph Orchestration & Adaptive Governance

### Architecture
```
START
  ├──► cloud_security_agent (AWS risk + Hybrid RAG) ──┐
  ├──► api_security_agent (API risk + Hybrid RAG) ────┼──► investigation_agent (Grounded LLM)
  └──► threat_correlation_agent (Correlation + Graph) ┘           │
                                                                  ▼
                                                         verification_agent
                                                        /                  \
                                     (retry <= max)    /                    \ (pass or max retries)
                                                      ▼                      ▼
                                            investigation_agent      governance_agent ──► END
```

### Agents
1. **Cloud Security Agent**: Scores AWS findings and retrieves AWS KB evidence.
2. **API Security Agent**: Scores API findings and retrieves OWASP KB evidence.
3. **Threat Correlation Agent**: Correlates findings and builds the NetworkX knowledge graph.
4. **Investigation Agent**: Generates citation-verified `GroundedSecurityAnalysis` (with safe fallback on Ollama error).
5. **Verification Agent**: Deterministically verifies `finding_id`s, `chunk_id`s, and guards against unsupported breach claims.
6. **Governance Agent**: Deterministically emits `GovernanceDecision` (`execution_allowed=False` always).

### Running Day 6 Demonstration & Tests
```bash
PYTHONPATH=. python3 examples/day6_langgraph_workflow.py
PYTHONPATH=. pytest -m "not integration" -v
```

---

## Day 7 — Advanced Evidence Verification & Adaptive Governance

### Modules
- **`intelligence/verification/claim_verifier.py`**: Extracts claims and classifies each as `SUPPORTED`, `UNSUPPORTED`, `CONTRADICTED`, or `INSUFFICIENT_EVIDENCE`.
- **`intelligence/verification/recommendation_validator.py`**: Validates recommendations against domain safety rules (e.g., rejects SSE-C as a public-access control) and categorizes actions (`DETECTION`, `CONTAINMENT`, `REMEDIATION`, `PREVENTION`).
- **`intelligence/governance/policy_engine.py`**: Deterministic policy engine (`ALLOW`, `WARN`, `REQUIRE_INVESTIGATION`, `REQUIRE_HUMAN_APPROVAL`, `BLOCK`).
- **`intelligence/governance/approval.py`**: Human approval workflow (`PENDING`, `APPROVED`, `REJECTED`, `EXPIRED`).
- **`intelligence/governance/remediation.py`**: Structured `RemediationPlan` and dry-run `simulate_remediation()` (no live AWS APIs called).
- **`intelligence/governance/audit.py`**: Append-only SHA-256 hash-chained `AuditTrail` (detects post-hoc modification; does not independently prevent privileged OS/storage tampering).

### Running Day 7 Demonstration & Tests
```bash
PYTHONPATH=. python3 examples/day7_governance_and_verification.py
PYTHONPATH=. pytest -m "not integration" -v
```

---

## Day 8 — Full System Integration (FastAPI + SQLAlchemy/Alembic + Next.js)

### Backend & Database Startup
```bash
PYTHONPATH=. alembic upgrade head
PYTHONPATH=. uvicorn backend.main:app --reload --port 8000
```
API docs available at `http://localhost:8000/docs`.

### Frontend Startup
```bash
cd frontend
npm run dev
```
Dashboard available at `http://localhost:3000`.

---

## Day 10 — Security Hardening, Docker & Documentation

- **Authentication & RBAC**: JWT (`HS256`) + `bcrypt` password hashing with `ADMIN`, `ANALYST`, `APPROVER`, and `VIEWER` roles (`backend/auth.py`).
- **Docker Compose**: `docker compose up --build` (PostgreSQL 16 + FastAPI + Next.js; Ollama via `host.docker.internal:11434`).
- **Full Documentation**:
  - [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) (7 Mermaid diagrams)
  - [docs/INSTALLATION.md](docs/INSTALLATION.md)
  - [docs/API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md)
  - [docs/SECURITY.md](docs/SECURITY.md)
  - [docs/METHODOLOGY.md](docs/METHODOLOGY.md)
  - [docs/TESTING_AND_EVALUATION.md](docs/TESTING_AND_EVALUATION.md)
  - [docs/LIMITATIONS.md](docs/LIMITATIONS.md)
  - [docs/DEMO_GUIDE.md](docs/DEMO_GUIDE.md)
