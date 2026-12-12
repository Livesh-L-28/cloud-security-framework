# Production system inventory

Baseline commit `ea681b3e27e3848466f8fe542e1e91a74211d176` plus the existing working-tree changes. The audit left application source and frozen parameters as found. The symbol inventory records source locations and imports for backend, intelligence, database, and frontend files.

| Component | Implementation and dependency | Normal path and data flow | Independent evidence |
|---|---|---|---|
| FastAPI | `backend/main.py` lifespan and security headers, `backend/routes.py` endpoint functions | Pydantic HTTP requests → SQLAlchemy or LangGraph → typed responses | Live smoke via ASGI, browser over loopback HTTP |
| Next.js | `frontend/app/**/page.tsx`, `frontend/lib/api.ts`, React Query | Browser session → REST → dashboard state, list and detail views | Chromium |
| Storage | `database/session.py` and `database/models.py` | SQLite default, PostgreSQL in Compose. Findings, analyses, incidents, policy decisions, approvals, audit and users | SQLite live, PostgreSQL separate status |
| Migrations | `database/migrations/versions/0001_initial_schema.py`, `0002_add_users_table.py` | Compose migrates first, app lifespan uses create-all | SQLite migration exercised by browser runner |
| Auth | `backend/auth.py` user/password and JWT, role dependency, rate limiter | bcrypt → HS256 → active user lookup and role | Regression, actual HTTP login |
| Normalized integration | `backend/routes.py::ingest_finding`, `backend/service.py::create_finding` | AWS/API finding → enrich evidence → score → persist and audit | Synthetic only |
| Graph orchestration | `intelligence/agents/graph.py::run_security_workflow` | Stored findings → compiled StateGraph → investigations, graph, verification, policy | Actual workflow via analysis endpoint |
| Generation | `intelligence/llm/grounded_service.py::analyze_with_evidence`, `ollama_client.py::generate` | Finding/evidence → JSON prompt → Ollama → model schema and ID checks | Raw request and model responses captured |
| Standalone LLM | `intelligence/llm/llm_service.py::analyze_finding` | Example and integration test path | Repo regression; no direct production route |
| KB | `knowledge_base/{aws,owasp,nist,processed,indexes}` | Local HTML → JSONL → persisted indexes | 6 HTML documents, 56 chunks |
| Ingestion | `intelligence/rag/{document_loader,text_cleaner,chunking,ingestion,metadata,indexing}.py` | Offline parser/index CLI, separate from finding ingestion | Corpus reconciliation and regression |
| Retrieval | `intelligence/rag/{retriever,vector_store,keyword_search,fusion,embeddings,reranker}.py` | MiniLM vector + BM25 → RRF → cross-encoder → prompt | Real persisted retrieval, smoke |
| Risk | `intelligence/threat_intelligence/risk_scoring.py::score_finding` | Normalized severity, exposure, impact and confidence → weighted score | Ingestion, reads and regression |
| Correlation | `intelligence/threat_intelligence/correlation.py::correlate_findings` | Finding pairs → evidence-derived incidents | Graph runs and regression |
| Knowledge graph | `intelligence/threat_intelligence/knowledge_graph.py::SecurityKnowledgeGraph` | NetworkX constructed during correlation, graph data only in workflow state | Source and graph runs |
| Claim and recommendation verification | `intelligence/verification/{claim_verifier,recommendation_validator}.py` | Generated text, citation IDs and evidence → heuristic status and issues | Regression and live failures |
| Governance | `intelligence/governance/{policy_engine,approval,remediation}.py`, `backend/service.py::process_approval_action` | Risk and verification → policy/approval, HTTP review uses separate transition logic | Regression and source |
| Audit | `backend/service.py::_record_audit_event`, `intelligence/governance/audit.py::AuditTrail` | SQL audit rows and separate in-memory chain helper | Actual persisted events, unit chain tests |
| AWS scanner | No concrete scanner or boto3 dependency found in app source | Normalized API input contract | NOT TESTED for scanner detection |
| API ML | No detector or training/inference path found in app source | Normalized API input contract | NOT TESTED for ML detection |
| Deployment | `Dockerfile.backend`, `frontend/Dockerfile`, `docker-compose.yml`, `.dockerignore` | Compose starts app containers and PostgreSQL | Source, local server and cached frontend build |

The frontend lists agent names statically. Its knowledge graph is independently reconstructed in TypeScript from findings and incidents. The backend stores issues and aggregate verification but exposes no investigation ID or node status API. The standalone LLM service, in-memory approval transition, in-memory audit chain and remediation simulator are independently callable. The HTTP pipeline uses other paths for these functions.

Compose's resolved configuration validated with a synthetic local secret. The backend Docker build copies processed chunks and the manifest but omits the indexes, which are also excluded by .dockerignore. Compose does not mount or rebuild them. The production health check therefore can pass while retrieval cannot start.

The risk formula in risk_scoring.py uses 0.4 severity + 0.3 exposure + 0.2 impact + 0.1 confidence, on 0–100 inputs. Level thresholds are 30, 50 and 75. Severity normalizes to 25/50/75/95. Public exposure sets 90, default exposure is 50, and impact defaults to 45 for lower severity or 80 for high/critical severity. These defaults are heuristic inputs and do not establish measured exposure or impact. Confidence is required and bounded at ingestion. The independent grid verifies the formula against precomputed scores, and the regression checks explicit factor extremes.

The graph represents accounts, resources, identities, findings and incidents. It emits AFFECTS, CONTAINS, ASSOCIATED_WITH, ACCESSES and RELATED_TO edges tied to a finding ID. HAS_PERMISSION and EXPOSES exist as enum labels without this builder emitting them. IDs suppress exact repeated nodes and edges. Short resource IDs are not namespaced, so distinct accounts can collapse into one resource node. Unknown AWS types and mapped resources default to S3_BUCKET. Principal presence alone creates an ACCESSES edge, which overstates what a configuration finding establishes. The graph is built in memory for each analysis. The frontend graph uses its own logic over findings and incidents.
