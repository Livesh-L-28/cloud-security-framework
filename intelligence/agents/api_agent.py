"""Node 2: API Security Agent for API findings."""

from __future__ import annotations

from typing import Any

from intelligence.agents.state import SecurityGraphState
from intelligence.llm.response_schema import FindingSource
from intelligence.rag.embeddings import EmbeddingModelError
from intelligence.rag.reranker import CrossEncoderReranker, RerankerModelError
from intelligence.rag.retriever import HybridRetriever, retrieve_and_rerank
from intelligence.rag.vector_store import VectorStoreError
from intelligence.threat_intelligence.risk_scoring import score_finding


def api_security_agent(
    state: SecurityGraphState,
    retriever: HybridRetriever | None = None,
    reranker: CrossEncoderReranker | None = None,
) -> dict[str, Any]:
    """Score API findings and retrieve OWASP API security guidance."""
    findings = state.get("findings", [])
    api_findings = [f for f in findings if f.source == FindingSource.API]
    if not api_findings:
        return {"api_findings": []}

    assessments = [score_finding(f) for f in api_findings]
    evidence = []
    errors: dict[str, str] = {}
    evidence_by_finding = {}

    for finding in api_findings:
        query = f"{finding.resource_type} {finding.finding_type}: {finding.description}"
        try:
            resp = retrieve_and_rerank(
                query=query,
                candidate_k=10,
                top_k=3,
                filters={"source_category": "OWASP"},
                retriever=retriever,
                reranker=reranker,
            )
            evidence_by_finding[finding.finding_id] = resp.results
            evidence.extend(resp.results)
        except (
            RerankerModelError,
            VectorStoreError,
            EmbeddingModelError,
            FileNotFoundError,
            RuntimeError,
            ValueError,
        ) as exc:
            errors[finding.finding_id] = f"api_security_agent retrieval failed for {finding.finding_id}: {exc}"

    return {
        "api_findings": api_findings,
        "risk_assessments": assessments,
        "retrieved_evidence": evidence,
        "node_errors": list(errors.values()),
        "evidence_by_finding": evidence_by_finding,
        "retrieval_errors": errors,
    }
