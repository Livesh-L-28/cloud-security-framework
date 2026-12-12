"""Replay the ten independently reviewed citations against the revised verifier."""
import csv
import json
from collections import defaultdict
from pathlib import Path

from intelligence.llm.grounded_service import GroundedSecurityAnalysis
from intelligence.llm.response_schema import FindingInput
from intelligence.rag.retrieval_models import RetrievalResultItem
from intelligence.verification.claim_verifier import verify_analysis_claims

root = Path(__file__).resolve().parent
audit = root.parent / "production_audit"
recorded = defaultdict(list)
for row in map(json.loads,(audit/"raw_responses/ollama_calls.jsonl").read_text().splitlines()):
    recorded[row["case"]].append(row)
cases = {row["case"]:row for row in map(json.loads,(audit/"raw_responses/smoke.jsonl").read_text().splitlines())}
results = []
with (audit/"datasets/smoke_citation_review.tsv").open() as stream:
    for row in csv.DictReader(stream,delimiter="\t"):
        case = cases[row["case"]]
        raw = case["persisted"]["analysis"]
        finding = FindingInput.model_validate_json(recorded[row["case"]][-1]["kwargs"]["prompt"].split(
            "<UNTRUSTED_INPUT>\n")[1].split("\n</UNTRUSTED_INPUT>")[0])
        payload = {name:raw[name] for name in GroundedSecurityAnalysis.model_fields if name in raw}
        analysis = GroundedSecurityAnalysis(**payload, finding_id=finding.finding_id, approval_required=False)
        source = "AWS" if finding.source.value == "AWS" else "OWASP"
        docs = json.loads(recorded[row["case"]][-1]["kwargs"]["prompt"].split(
            "<RETRIEVED_EVIDENCE>\n")[1].split("\n</RETRIEVED_EVIDENCE>")[0])
        retrieved = [RetrievalResultItem(**item,source_category=source,rrf_score=0) for item in docs]
        decision = verify_analysis_claims(analysis,retrieved,finding)
        results.append({**row,"verified_after":decision.overall_passed,
                        "citation_matched_after":any(row["chunk"] in c.matched_chunk_ids for c in decision.claims)})
print(json.dumps(results,indent=2))
