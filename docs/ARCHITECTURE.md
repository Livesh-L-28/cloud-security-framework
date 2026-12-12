# System Architecture

**An AI-Driven Framework for Cloud Misconfiguration Detection, API Threat Intelligence and Adaptive Security Governance**

## 1. Overall System Architecture
```mermaid
flowchart LR
    M1["Member 1: AWS Scanner (feature/aws-scanner)"] -->|Normalized FindingInput| API["FastAPI Backend + JWT/RBAC"]
    M2["Member 2: API Monitor + ML (feature/api-security)"] -->|Normalized FindingInput| API
    UI["Next.js 16 Dashboard"] <-->|HTTPS / JSON + Bearer JWT| API
    API <--> DB[("SQLAlchemy / PostgreSQL or SQLite")]
    API --> LG["6-Agent LangGraph Engine"]
    LG <--> RAG["Hybrid RAG (FAISS + BM25 + CrossEncoder)"]
    LG <--> OLL["Local Ollama (llama3.2:3b)"]
    LG --> GOV["Verification + Adaptive Governance + AuditTrail"]
```

## 2. AWS & Customer-Facing API Monitoring Architecture
```mermaid
flowchart TD
    AWS["AWS Account (S3, IAM, EC2, SG, RDS)"] -->|"Member 1 Collector (planned)"| NORM["Shared FindingInput Schema"]
    APIT["Customer API Traffic"] -->|"Member 2 Feature Extractor + XGBoost/IsoForest (planned)"| NORM
    NORM -->|POST /api/findings| INGEST["FastAPI Ingestion + Deterministic Risk Score"]
```

## 3. Hybrid RAG & Reranking Architecture
```mermaid
flowchart LR
    Q["Security Query / Finding"] --> E["all-MiniLM-L6-v2 (384-dim)"]
    Q --> T["Technical Tokenizer"]
    E --> FAISS["FAISS IndexFlatIP"]
    T --> BM25["BM25Okapi"]
    FAISS --> RRF["Reciprocal Rank Fusion (k=60)"]
    BM25 --> RRF
    RRF --> CE["CrossEncoder (ms-marco-MiniLM-L-6-v2)"]
    CE --> EV["Top 3-5 Traceable Chunks"]
```

## 4. Six-Agent LangGraph Workflow
```mermaid
flowchart TD
    S["START"] -->|"AWS findings"| C["Cloud Security Agent"]
    S -->|"API findings"| A["API Security Agent"]
    S -->|"All findings"| CORR["Threat Correlation Agent"]
    C --> INV["Investigation Agent (Grounded LLM)"]
    A --> INV
    CORR --> INV
    INV --> VER["Verification Agent"]
    VER -->|"Fail & retries < max"| INV
    VER -->|"Pass or max retries"| GOV["Governance Agent"]
    GOV --> E["END"]
```

## 5. Evidence Verification & Governance Workflow
```mermaid
flowchart LR
    LLM["GroundedSecurityAnalysis"] --> CV["Claim Verifier (SUPPORTED / UNSUPPORTED / CONTRADICTED / INSUFFICIENT)"]
    LLM --> RV["Recommendation Validator"]
    CV --> POL["Deterministic Policy Engine"]
    RV --> POL
    POL -->|REQUIRE_HUMAN_APPROVAL| APR["ApprovalRecord (PENDING -> APPROVED/REJECTED/EXPIRED)"]
    APR -->|APPROVED| SIM["Dry-Run Remediation Simulation (No Live AWS Calls)"]
    POL --> AUD["SHA-256 Hash-Chained AuditTrail"]
```

## 6. Database Entity Relationship Diagram
```mermaid
erDiagram
    FINDINGS ||--o{ SECURITY_ANALYSES : has
    FINDINGS ||--o{ GOVERNANCE_DECISIONS : has
    FINDINGS {
        string finding_id PK
        string source
        string severity
        float risk_score
        string risk_level
    }
    INCIDENTS {
        string incident_id PK
        json related_finding_ids
        string incident_status
    }
    APPROVAL_RECORDS {
        string approval_id PK
        string target_id
        string approval_status
        string reviewer_identity
    }
    AUDIT_EVENTS {
        string event_id PK
        string target_id
        string previous_hash
        string event_hash
    }
    USERS {
        string username PK
        string role
        bool is_active
    }
```

## 7. Complete End-to-End Data Flow
```mermaid
sequenceDiagram
    participant Analyst
    participant API as FastAPI + RBAC
    participant Graph as LangGraph + RAG + Ollama
    participant DB as SQLAlchemy DB
    participant Approver

    Analyst->>API: POST /api/findings (JWT: ANALYST)
    API->>DB: Store Finding + AuditEvent
    Analyst->>API: POST /api/analyze (JWT: ANALYST)
    API->>Graph: Run 6-Agent Workflow
    Graph-->>API: Analyses + Incidents + GovernanceDecisions
    API->>DB: Persist Results + PENDING ApprovalRecord
    Approver->>API: POST /api/governance/approvals/{id} (JWT: APPROVER)
    API->>DB: Update Approval + Append Hash-Chained AuditEvent
```
