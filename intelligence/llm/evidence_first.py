"""Evidence-first deterministic registry, fact extraction, compact reasoning, and assembly."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from intelligence.llm.grounded_service import EvidenceCitation, GroundedSecurityAnalysis
from intelligence.llm.response_schema import FindingInput
from intelligence.rag.retrieval_models import RerankedResultItem, RetrievalResultItem


class RegisteredFact(BaseModel):
    """Typed observed fact extracted deterministically from a FindingInput."""

    model_config = ConfigDict(extra="forbid")

    fact_id: str
    finding_id: str
    resource_id: str
    resource_type: str
    key: str
    value: Any
    fact_text: str


class EvidenceRegistry(BaseModel):
    """Programmatic registry separating observed facts from retrieved KB knowledge."""

    model_config = ConfigDict(extra="forbid")

    facts: list[RegisteredFact] = Field(default_factory=list)
    chunks_by_id: dict[str, EvidenceCitation] = Field(default_factory=dict)
    chunk_contents: dict[str, str] = Field(default_factory=dict)

    @classmethod
    def build(
        cls,
        finding: FindingInput,
        retrieved: list[RerankedResultItem | RetrievalResultItem],
    ) -> EvidenceRegistry:
        facts = extract_observed_facts(finding)
        chunks_by_id: dict[str, EvidenceCitation] = {}
        chunk_contents: dict[str, str] = {}
        for item in retrieved:
            chunks_by_id[item.chunk_id] = EvidenceCitation(
                chunk_id=item.chunk_id,
                document_id=item.document_id,
                document_title=item.document_title,
                source_url=item.source_url,
                section=item.section,
                page_number=item.page_number,
            )
            chunk_contents[item.chunk_id] = item.content
        return cls(facts=facts, chunks_by_id=chunks_by_id, chunk_contents=chunk_contents)


def extract_observed_facts(finding: FindingInput) -> list[RegisteredFact]:
    """Deterministically extract observed facts from FindingInput without LLM regeneration."""
    facts = [
        RegisteredFact(
            fact_id="F0",
            finding_id=finding.finding_id,
            resource_id=finding.resource_id,
            resource_type=finding.resource_type,
            key="description",
            value=finding.description,
            fact_text=finding.description,
        )
    ]
    for idx, (key, value) in enumerate(sorted(finding.evidence.items()), start=1):
        if isinstance(value, bool):
            text = f"{key} = {'true' if value else 'false'}"
        else:
            text = f"{key} = {value}"
        facts.append(
            RegisteredFact(
                fact_id=f"F{idx}",
                finding_id=finding.finding_id,
                resource_id=finding.resource_id,
                resource_type=finding.resource_type,
                key=key,
                value=value,
                fact_text=text,
            )
        )
    return facts


class CompactReasoningOutput(BaseModel):
    """Minimal LLM output schema containing only fields requiring language reasoning."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    summary: str = Field(..., min_length=1)
    potential_impact: str = Field(..., min_length=1)
    supporting_chunk_ids: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    abstained: bool = False


def assemble_grounded_analysis(
    finding: FindingInput,
    registry: EvidenceRegistry,
    reasoning: CompactReasoningOutput,
) -> GroundedSecurityAnalysis:
    """Programmatically assemble GroundedSecurityAnalysis from deterministic facts + compact reasoning."""
    citations = [
        registry.chunks_by_id[cid]
        for cid in reasoning.supporting_chunk_ids
        if cid in registry.chunks_by_id
    ]
    limitations = (
        ["Insufficient evidence to establish security impact or remediation."]
        if reasoning.abstained
        else []
    )
    return GroundedSecurityAnalysis(
        finding_id=finding.finding_id,
        summary=reasoning.summary,
        observed_facts=[f.fact_text for f in registry.facts],
        potential_impact="Insufficient evidence" if reasoning.abstained else reasoning.potential_impact,
        evidence_citations=citations,
        recommendations=[] if reasoning.abstained else reasoning.recommendations,
        limitations=limitations,
        approval_required=finding.severity.value in ("HIGH", "CRITICAL"),
    )
