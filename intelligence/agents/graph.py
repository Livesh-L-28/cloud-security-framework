"""LangGraph StateGraph orchestrating the six security intelligence & governance agents."""

from __future__ import annotations

from functools import partial
from typing import Any

from langgraph.graph import END, START, StateGraph

from intelligence.agents.api_agent import api_security_agent
from intelligence.agents.cloud_agent import cloud_security_agent
from intelligence.agents.correlation_agent import threat_correlation_agent
from intelligence.agents.governance_agent import governance_agent
from intelligence.agents.investigation_agent import investigation_agent
from intelligence.agents.state import InvestigationStatus, SecurityGraphState
from intelligence.agents.verification_agent import verification_agent
from intelligence.llm.ollama_client import OllamaClient
from intelligence.llm.response_schema import FindingInput, FindingSource
from intelligence.rag.reranker import CrossEncoderReranker
from intelligence.rag.retriever import HybridRetriever


def route_initial_branches(state: SecurityGraphState) -> list[str]:
    """Fan out in parallel to active domain agents and threat correlation."""
    findings = state.get("findings", [])
    if not findings:
        return ["governance_agent"]

    branches: list[str] = ["threat_correlation_agent"]
    if any(f.source == FindingSource.AWS for f in findings):
        branches.append("cloud_security_agent")
    if any(f.source == FindingSource.API for f in findings):
        branches.append("api_security_agent")
    return branches


def route_after_verification(state: SecurityGraphState) -> str:
    """Retry investigation once if verification fails; otherwise proceed to governance."""
    passed = state.get("verification_passed", False)
    retries = state.get("investigation_retries", 0)
    max_retries = state.get("max_investigation_retries", 1)

    statuses = state.get("investigation_statuses")
    retryable = statuses is None or InvestigationStatus.COMPLETED_UNVERIFIED in statuses.values()
    if not passed and retryable and retries < max_retries:
        return "investigation_agent"
    return "governance_agent"


def build_security_graph(
    retriever: HybridRetriever | None = None,
    reranker: CrossEncoderReranker | None = None,
    llm_client: OllamaClient | None = None,
):
    """Build and compile the six-agent LangGraph StateGraph."""
    builder = StateGraph(SecurityGraphState)

    builder.add_node(
        "cloud_security_agent",
        partial(cloud_security_agent, retriever=retriever, reranker=reranker),
    )
    builder.add_node(
        "api_security_agent",
        partial(api_security_agent, retriever=retriever, reranker=reranker),
    )
    builder.add_node("threat_correlation_agent", threat_correlation_agent)
    builder.add_node(
        "investigation_agent",
        partial(investigation_agent, client=llm_client),
    )
    builder.add_node("verification_agent", verification_agent)
    builder.add_node("governance_agent", governance_agent)

    builder.add_conditional_edges(
        START,
        route_initial_branches,
        {
            "cloud_security_agent": "cloud_security_agent",
            "api_security_agent": "api_security_agent",
            "threat_correlation_agent": "threat_correlation_agent",
            "governance_agent": "governance_agent",
        },
    )

    builder.add_edge("cloud_security_agent", "investigation_agent")
    builder.add_edge("api_security_agent", "investigation_agent")
    builder.add_edge("threat_correlation_agent", "investigation_agent")
    builder.add_edge("investigation_agent", "verification_agent")

    builder.add_conditional_edges(
        "verification_agent",
        route_after_verification,
        {
            "investigation_agent": "investigation_agent",
            "governance_agent": "governance_agent",
        },
    )
    builder.add_edge("governance_agent", END)

    return builder.compile()


def run_security_workflow(
    findings: list[FindingInput],
    max_investigation_retries: int = 1,
    retriever: HybridRetriever | None = None,
    reranker: CrossEncoderReranker | None = None,
    llm_client: OllamaClient | None = None,
) -> dict[str, Any]:
    """Validate findings and execute the compiled six-agent LangGraph workflow."""
    validated = [
        f if isinstance(f, FindingInput) else FindingInput.model_validate(f)
        for f in findings
    ]
    graph = build_security_graph(
        retriever=retriever,
        reranker=reranker,
        llm_client=llm_client,
    )
    initial_state: SecurityGraphState = {
        "findings": validated,
        "risk_assessments": [],
        "retrieved_evidence": [],
        "node_errors": [],
        "evidence_by_finding": {},
        "retrieval_errors": {},
        "investigation_statuses": {f.finding_id: InvestigationStatus.PENDING for f in validated},
        "investigation_retries": 0,
        "max_investigation_retries": max_investigation_retries,
    }
    return graph.invoke(initial_state)
