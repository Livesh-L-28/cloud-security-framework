"""Score claim-level fixture labels independently of verdict logic."""
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from intelligence.llm.grounded_service import EvidenceCitation, GroundedSecurityAnalysis
from intelligence.llm.response_schema import FindingInput
from intelligence.rag.retrieval_models import RetrievalResultItem
from intelligence.verification.claim_verifier import verify_analysis_claims

ROOT = Path(__file__).parent
source = (ROOT / "claim_evidence.jsonl").read_bytes()
assert hashlib.sha256(source).hexdigest() == (ROOT / "claim_evidence.sha256").read_text().strip()
results = []
for row in map(json.loads, source.splitlines()):
    finding = FindingInput(finding_id=row["id"], source="AWS", resource_id="fixture-resource",
                           resource_type="S3", finding_type="fixture", severity="LOW", confidence=1,
                           timestamp=datetime(2026, 12, 11, tzinfo=timezone.utc), description="Synthetic observation.",
                           evidence=row["evidence"], is_synthetic=True)
    citation = EvidenceCitation(chunk_id="inventory-1", document_id="inventory", document_title="Inventory")
    retrieved = [RetrievalResultItem(**citation.model_dump(), content=row["passage"],
                                    source_category="AWS", rrf_score=0)] if "passage" in row else []
    analysis = GroundedSecurityAnalysis(finding_id=finding.finding_id, summary=row["claim"],
                                        observed_facts=[row["claim"]], potential_impact="Unknown.",
                                        evidence_citations=[citation] if retrieved else [], approval_required=False)
    report = verify_analysis_claims(analysis, retrieved, finding)
    predicted = next(item.status.value for item in report.claims if item.claim_text == row["claim"])
    results.append({"id":row["id"],"expected":row["expected"],"predicted":predicted,
                    "accepted":report.overall_passed})
counts = Counter((row["expected"],row["predicted"]) for row in results)
metrics = {}
for label in sorted({row["expected"] for row in results}):
    tp = counts[label,label]
    support = sum(row["expected"] == label for row in results)
    predicted = sum(row["predicted"] == label for row in results)
    metrics[label] = {"support":support,"true_positive":tp,"predicted":predicted,
                      "precision":tp/predicted if predicted else 0,"recall":tp/support,
                      "f1":2*tp/(support+predicted)}
print(json.dumps({"metrics":metrics,"false_accepts":sum(
    row["predicted"] == "SUPPORTED" and row["expected"] != "SUPPORTED" for row in results),
    "negative_pairs":sum(row["expected"] != "SUPPORTED" for row in results),"results":results}, indent=2))
