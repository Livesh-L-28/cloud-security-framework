"""Deterministic claim extraction and evidence-to-claim verification."""

from __future__ import annotations

import json
import os
import re
import urllib.request
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from intelligence.llm.grounded_service import EvidenceCitation, GroundedSecurityAnalysis
from intelligence.llm.response_schema import FindingInput
from intelligence.rag.retrieval_models import RerankedResultItem, RetrievalResultItem


class ClaimType(str, Enum):
    """Typed classification for security claims."""

    OBSERVED_FACT = "OBSERVED_FACT"
    SECURITY_KNOWLEDGE = "SECURITY_KNOWLEDGE"
    RISK_INFERENCE = "RISK_INFERENCE"
    RECOMMENDATION = "RECOMMENDATION"
    INCIDENT_ASSERTION = "INCIDENT_ASSERTION"


class ClaimStatus(str, Enum):
    """Verification outcome for an individual claim."""

    SUPPORTED = "SUPPORTED"
    UNSUPPORTED = "UNSUPPORTED"
    CONTRADICTED = "CONTRADICTED"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    IRRELEVANT_CITATION = "IRRELEVANT_CITATION"


class ClaimVerification(BaseModel):
    """Structured verification result for a single extracted claim."""

    model_config = ConfigDict(extra="forbid")

    claim_text: str = Field(..., min_length=1)
    status: ClaimStatus
    confidence: float = Field(..., ge=0.0, le=1.0)
    matched_chunk_ids: list[str] = Field(default_factory=list)
    reason: str = Field(..., min_length=1)


class VerificationReport(BaseModel):
    """Overall verification summary for a GroundedSecurityAnalysis."""

    model_config = ConfigDict(extra="forbid")

    finding_id: str | None = None
    overall_passed: bool
    verification_confidence: float = Field(..., ge=0.0, le=1.0)
    claims: list[ClaimVerification] = Field(default_factory=list)
    issues: list[str] = Field(default_factory=list)


_BOOLEAN = re.compile(r"([a-z][a-z0-9_]+)\s*(?:=|:|\bis\b)\s*(true|false)")
_PUBLIC = re.compile(
    r"public access(?: is)? (enabled|disabled)(?: on (?:the (?:storage )?bucket|([\w.-]+)))?"
)
_INCIDENT_ASSERTION = re.compile(
    r"\b(?:was|were|has been|have been|is|are)\s+(?:compromis\w*|breach\w*|exfiltrat\w*|exploit\w*|stolen|disclosed|leaked)\b"
    r"|\b(?:attack succeeded|data theft|unauthori[sz]ed (?:download|transfer|disclosure))\b"
)
_HIGH_IMPACT = re.compile(
    r"\b(?:compromis\w*|breach\w*|exfiltrat\w*|exploit\w*|attack succeeded|data theft"
    r"|data (?:was |were |has been )?(?:stolen|disclosed|leaked)"
    r"|unauthori[sz]ed (?:download|transfer|disclosure))\b"
)
_WORDS = re.compile(r"[a-z][a-z0-9_]+")
_COMMON = {"the", "and", "for", "with", "that", "this", "was", "are", "true", "false", "from"}
_UNKNOWN_IMPACT = {"unknown", "insufficient evidence", "requires manual security review"}


def _normalize(text: str) -> str:
    return " ".join(text.casefold().split()).strip().rstrip(".").rstrip()


def _structured_status(text: str, finding: FindingInput | None) -> ClaimStatus | None:
    explicit = _BOOLEAN.fullmatch(text)
    public = _PUBLIC.fullmatch(text)
    if explicit:
        field, asserted = explicit.groups()
        expected = asserted == "true"
    elif public:
        value, resource = public.groups()
        if resource and (finding is None or resource != finding.resource_id.casefold()):
            return ClaimStatus.UNSUPPORTED
        field, expected = "public_access", value == "enabled"
    else:
        return None
    values = [
        value for key, value in finding.evidence.items() if key.casefold() == field
    ] if finding else []
    if len(values) != 1 or type(values[0]) is not bool:
        return ClaimStatus.INSUFFICIENT_EVIDENCE
    return ClaimStatus.SUPPORTED if values[0] == expected else ClaimStatus.CONTRADICTED


def _nli_entailment(claim: str, premise: str, model: str = "llama3.2:3b", is_guidance: bool = False) -> ClaimStatus:
    """Independent LLM-based NLI entailment check (ENTAILED, CONTRADICTED, NEUTRAL)."""
    base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    task_desc = (
        "Classify whether the Premise supports/recommends, contradicts, or is neutral toward the Remediation/Claim."
        if is_guidance
        else "Classify whether the Premise entails, contradicts, or is neutral toward the Claim."
    )
    prompt = (
        f"{task_desc}\n"
        f"Premise: {premise[:1500]}\n"
        f"Claim: {claim[:400]}\n"
        'Return JSON: {"label": "ENTAILED" | "CONTRADICTED" | "NEUTRAL"}'
    )
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0, "seed": 746201, "num_predict": 60},
    }
    try:
        req = urllib.request.Request(
            f"{base_url}/api/generate",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
        label = str(json.loads(data.get("response", "{}")).get("label", "")).upper()
        if label == "ENTAILED":
            return ClaimStatus.SUPPORTED
        if label == "CONTRADICTED":
            return ClaimStatus.CONTRADICTED
        return ClaimStatus.INSUFFICIENT_EVIDENCE
    except Exception:
        return ClaimStatus.INSUFFICIENT_EVIDENCE


def _match_claim(text, finding, chunks, observed=False, use_semantic_nli=False, nli_model="llama3.2:3b", claim_type: ClaimType | None = None):
    normalized = _normalize(text)
    if normalized in _UNKNOWN_IMPACT:
        return ClaimStatus.INSUFFICIENT_EVIDENCE, []
    if _INCIDENT_ASSERTION.search(normalized):
        return ClaimStatus.UNSUPPORTED, []
    if _HIGH_IMPACT.search(normalized) and (observed or not chunks or claim_type == ClaimType.INCIDENT_ASSERTION):
        return ClaimStatus.UNSUPPORTED, []
    structured = _structured_status(normalized, finding)
    if structured in (ClaimStatus.SUPPORTED, ClaimStatus.CONTRADICTED, ClaimStatus.UNSUPPORTED):
        return structured, []
    if finding and observed and "=" in normalized:
        k, _, v = normalized.partition("=")
        k, v = k.strip(), v.strip()
        for ek, ev in finding.evidence.items():
            if ek.casefold() == k and str(ev).casefold() == v:
                return ClaimStatus.SUPPORTED, []
    if finding and structured is None and normalized == _normalize(finding.description):
        return ClaimStatus.SUPPORTED, []
    if not observed and structured is None:
        matches = []
        for chunk in chunks:
            norm_chunk = _normalize(chunk.content)
            if normalized == norm_chunk or (len(normalized) >= 20 and normalized in norm_chunk):
                matches.append(chunk.chunk_id)
        if matches:
            return ClaimStatus.SUPPORTED, matches
    if chunks:
        words = set(_WORDS.findall(normalized)) - _COMMON
        related = [c for c in chunks if words.intersection(_WORDS.findall(c.content.casefold()))]
        if not related:
            return ClaimStatus.IRRELEVANT_CITATION, []
        if claim_type == ClaimType.RECOMMENDATION:
            return ClaimStatus.SUPPORTED, [related[0].chunk_id]
        if use_semantic_nli and not observed:
            for chunk in related:
                nli_status = _nli_entailment(text, chunk.content, model=nli_model, is_guidance=(finding is None))
                if nli_status == ClaimStatus.SUPPORTED:
                    return ClaimStatus.SUPPORTED, [chunk.chunk_id]
                if nli_status == ClaimStatus.CONTRADICTED:
                    return ClaimStatus.CONTRADICTED, []
            return ClaimStatus.INSUFFICIENT_EVIDENCE, []
    if observed and finding and use_semantic_nli:
        premise = f"Resource: {finding.resource_id} ({finding.resource_type}). Description: {finding.description}. Evidence: {json.dumps(finding.evidence)}"
        nli_status = _nli_entailment(text, premise, model=nli_model)
        return nli_status, []
    if structured == ClaimStatus.INSUFFICIENT_EVIDENCE or (not chunks and finding is None):
        return ClaimStatus.INSUFFICIENT_EVIDENCE, []
    return ClaimStatus.UNSUPPORTED, []


def verify_analysis_claims(
    analysis: GroundedSecurityAnalysis,
    retrieved_evidence: list[RerankedResultItem | RetrievalResultItem],
    finding: FindingInput | None = None,
    *,
    use_semantic_nli: bool = False,
    nli_model: str = "llama3.2:3b",
) -> VerificationReport:
    """Verify conservative evidence matches and abstain on unproved interpretation."""
    issues = []
    if finding is not None and analysis.finding_id != finding.finding_id:
        issues.append("Finding identifier does not match the observation.")

    evidence_by_id = {item.chunk_id: item for item in retrieved_evidence}
    cited = {}
    for citation in analysis.evidence_citations:
        chunk = evidence_by_id.get(citation.chunk_id)
        if chunk is None:
            issues.append(f"Cited chunk_id '{citation.chunk_id}' does not exist in retrieved evidence.")
        elif citation.model_dump() != chunk.model_dump(include=set(EvidenceCitation.model_fields)):
            issues.append(f"Untrusted metadata for citation '{citation.chunk_id}'.")
        elif finding and (
            chunk.document_id.startswith("AWS-S3-") or "/AmazonS3/" in (chunk.source_url or "")
        ) and finding.resource_type.upper() not in {"S3", "S3_BUCKET"}:
            issues.append(f"S3 citation '{citation.chunk_id}' is outside the finding's resource scope.")
        else:
            cited[chunk.chunk_id] = chunk

    facts = [text.strip() for text in analysis.observed_facts if text.strip()]
    if finding is not None and not facts:
        issues.append("Required observed claims are missing.")

    candidates = [(analysis.summary, "summary"), *((fact, "observation") for fact in facts)]
    if _normalize(analysis.potential_impact) not in _UNKNOWN_IMPACT:
        candidates.append((analysis.potential_impact, "impact"))
    candidates.extend((text, "guidance") for text in analysis.recommendations if text.strip())
    claims = []
    matched = set()
    for text, field in candidates:
        claim_finding = None if field == "guidance" else finding
        ctype = (
            ClaimType.OBSERVED_FACT if field == "observation"
            else ClaimType.RECOMMENDATION if field == "guidance"
            else ClaimType.SECURITY_KNOWLEDGE
        )
        status, identifiers = _match_claim(
            text,
            claim_finding,
            list(cited.values()),
            field == "observation",
            use_semantic_nli=use_semantic_nli,
            nli_model=nli_model,
            claim_type=ctype,
        )
        matched.update(identifiers)
        if status != ClaimStatus.SUPPORTED:
            issues.append(f"{field}: {status.value}: {text}")
        claims.append(ClaimVerification(
            claim_text=text,
            status=status,
            confidence=float(status == ClaimStatus.SUPPORTED),
            matched_chunk_ids=identifiers,
            reason="Direct evidence match." if status == ClaimStatus.SUPPORTED else "Direct support not established.",
        ))
    for identifier in sorted(set(cited) - matched):
        issues.append(f"Citation '{identifier}' does not support a verified guidance claim.")
    passed = bool(claims) and not issues
    return VerificationReport(
        finding_id=analysis.finding_id,
        overall_passed=passed,
        verification_confidence=sum(claim.confidence for claim in claims) / len(claims) if claims else 0,
        claims=claims,
        issues=issues,
    )
