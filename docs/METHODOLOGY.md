# Methodology

## 1. Problem Statement & Objectives
Modern cloud-native applications combine AWS infrastructure with customer-facing APIs, creating correlated attack paths that isolated scanners miss. This framework unifies cloud misconfiguration detection, API threat intelligence, evidence-grounded LLM reasoning, and deterministic adaptive governance.

## 2. Team Ownership & Scope (AWS-First)
- **Member 1 (`feature/aws-scanner`)**: AWS collectors, security checks, normalized AWS findings *(pending branch merge)*.
- **Member 2 (`feature/api-security`)**: API traffic monitoring, feature extraction, **XGBoost classifier** and **Isolation Forest detector** *(pending branch merge; not yet in `integration`)*.
- **Member 3 (`feature/ai-intelligence`)**: Hybrid RAG, Cross-Encoder reranking, Llama 3.2 3B grounded analysis, explainable risk scoring, threat correlation, NetworkX knowledge graph, 6-agent LangGraph orchestration, verification, governance, FastAPI/DB, and Next.js UI *(implemented & tested)*.

## 3. Deterministic Risk Scoring & Correlation
- **Risk Formula**: `R = (0.4 * Severity) + (0.3 * Exposure) + (0.2 * Impact) + (0.1 * Confidence)` normalized to `0–100` (`LOW` 0–29, `MEDIUM` 30–49, `HIGH` 50–74, `CRITICAL` 75–100).
- **Correlation**: Evidence-based rules (`SAME_RESOURCE`, `API_TO_AWS_RESOURCE`, `SHARED_IDENTITY`, `SHARED_TRACE_OR_REQUEST_ID`, `SAME_AWS_ACCOUNT` within time window). Never correlates on description similarity or timestamp alone.
