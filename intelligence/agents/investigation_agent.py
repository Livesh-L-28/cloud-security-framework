"""Node 4: Investigation Agent using grounded LLM generation with safe fallbacks."""

from __future__ import annotations

import json
import logging
import os
from typing import Any

from intelligence.agents.state import InvestigationStatus, SecurityGraphState
from intelligence.llm.evidence_first import (
    CompactReasoningOutput,
    EvidenceRegistry,
    assemble_grounded_analysis,
)
from intelligence.llm.grounded_service import (
    GroundedLLMError,
    GroundedOutputExhausted,
    GroundedSecurityAnalysis,
    analyze_with_evidence,
)
from intelligence.llm.ollama_client import OllamaClient
from intelligence.llm.security_rules import evaluate_security_rules
from intelligence.rag.retrieval_models import RerankedResultItem
from intelligence.rag.retriever import retrieve_chunks_by_ids


def _deduplicate_evidence(items: list[RerankedResultItem]) -> list[RerankedResultItem]:
    seen: set[str] = set()
    unique: list[RerankedResultItem] = []
    for item in items:
        if item.chunk_id not in seen:
            seen.add(item.chunk_id)
            unique.append(item)
    return unique


def investigation_agent(
    state: SecurityGraphState,
    client: OllamaClient | None = None,
) -> dict[str, Any]:
    """Run evidence-grounded analysis for each finding with safe fallback on failure."""
    findings = state.get("findings", [])
    scoped = state.get("evidence_by_finding")
    status = dict(state.get("investigation_statuses", {}))
    previous = {row.finding_id: row for row in state.get("investigations", [])}
    retries = state.get("investigation_retries", 0) + int(bool(previous))

    investigations: list[GroundedSecurityAnalysis] = []
    errors: list[str] = []
    updated_scoped = dict(scoped) if scoped is not None else {}

    for finding in findings:
        identifier = finding.finding_id
        if identifier in previous and status.get(identifier) != InvestigationStatus.COMPLETED_UNVERIFIED:
            investigations.append(previous[identifier])
            continue
        status[identifier] = InvestigationStatus.RUNNING
        evidence = _deduplicate_evidence(
            scoped.get(identifier, []) if scoped is not None else state.get("retrieved_evidence", [])
        )
        try:
            if identifier in state.get("retrieval_errors", {}):
                raise GroundedLLMError("Required retrieval failed.")
            if os.getenv("AEGIS_HYBRID_EVIDENCE_FIRST", "0") == "1" and client is None:
                rule = evaluate_security_rules(finding)
                if rule and rule.matched and not rule.abstained and rule.authoritative_chunk_ids:
                    direct_chunks = retrieve_chunks_by_ids(rule.authoritative_chunk_ids)
                    evidence = _deduplicate_evidence([*direct_chunks, *evidence])
                    if scoped is not None:
                        updated_scoped[identifier] = evidence
                reg = EvidenceRegistry.build(finding, evidence)
                if rule and rule.matched and not rule.abstained:
                    cids = [cid for cid in rule.authoritative_chunk_ids if cid in reg.chunks_by_id]
                    if not cids and evidence:
                        cids = [evidence[0].chunk_id]
                    reasoning = CompactReasoningOutput(
                        summary=finding.description,
                        potential_impact=rule.risk_interpretation,
                        supporting_chunk_ids=cids,
                        recommendations=rule.recommendations,
                        abstained=False,
                    )
                else:
                    reasoning = CompactReasoningOutput(
                        summary=finding.description,
                        potential_impact="Insufficient evidence",
                        supporting_chunk_ids=[],
                        recommendations=[],
                        abstained=True,
                    )
                analysis = assemble_grounded_analysis(finding, reg, reasoning)
            else:
                analysis = analyze_with_evidence(
                    query_or_finding=finding,
                    evidence_items=evidence,
                    client=client or OllamaClient(),
                    max_retries=1,
                )
            investigations.append(analysis)
            status[identifier] = InvestigationStatus.COMPLETED_UNVERIFIED
        except Exception as exc:
            if not isinstance(exc, (GroundedLLMError, ValueError)):
                logging.getLogger(__name__).exception("Investigation failed for %s", identifier)
                exc = GroundedLLMError("Unexpected investigation failure.")
            status[identifier] = (
                InvestigationStatus.RETRY_EXHAUSTED if isinstance(exc, GroundedOutputExhausted)
                else InvestigationStatus.FAILED
            )
            errors.append(f"investigation_agent fallback for {finding.finding_id}: {exc}")
            investigations.append(
                GroundedSecurityAnalysis(
                    finding_id=finding.finding_id,
                    summary=f"Automated LLM investigation unavailable for {finding.finding_id}.",
                    observed_facts=[f"{finding.source.value} finding on {finding.resource_id}"],
                    potential_impact="Requires manual security review.",
                    evidence_citations=[],
                    recommendations=["Review finding evidence and retrieved documentation manually."],
                    limitations=[f"LLM investigation failed safely: {exc}"],
                    approval_required=True,
                )
            )

    out: dict[str, Any] = {
        "investigations": investigations,
        "investigation_statuses": status,
        "investigation_retries": retries,
        "node_errors": errors,
    }
    if scoped is not None:
        out["evidence_by_finding"] = updated_scoped
    return out
