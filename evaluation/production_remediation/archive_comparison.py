"""Compare the old human claim review and recorded fallback causes."""
import csv
from collections import Counter, defaultdict
import json
from pathlib import Path

from intelligence.llm.response_schema import FindingInput
from intelligence.rag.retrieval_models import RetrievalResultItem
from intelligence.verification.claim_verifier import _match_claim

ROOT = Path(__file__).resolve().parent
AUDIT = ROOT.parent / "production_audit"


def read_reports(directory, suite):
    return [json.loads(row) for row in (directory / f"raw_responses/{suite}.jsonl").read_text().splitlines()]


def cause(message):
    if "Finding ID mismatch" in message:
        return "finding_id"
    if "Invalid citation chunk_id" in message:
        return "citation_id"
    if "malformed JSON" in message or "schema validation" in message:
        return "schema"
    if "timed out" in message:
        return "timeout"
    if "retrieval failed" in message or "Required retrieval failed" in message:
        return "retrieval"
    if "Ollama" in message:
        return "model_transport"
    return "other"


groups = {}
for title, folder, suite in (
    ("old_smoke",AUDIT,"smoke"),("old_workflow",AUDIT,"workflow_preimport"),
    ("new_smoke",ROOT,"smoke"),("new_workflow",ROOT,"workflow"),("new_recovery",ROOT,"recovery"),
):
    groups[title] = [
        {"case":r["case"],"causes":[cause(e) for e in r["analyze"].get("node_errors",[])],
         "model_outputs":r["live_outputs"],"latency_ms":r["analysis_ms"],
         "statuses":r["analyze"].get("investigation_statuses")}
        for r in read_reports(folder,suite)
    ]
(ROOT/"fallback_cause_matrix.json").write_text(json.dumps(groups,indent=2)+"\n")

calls = defaultdict(list)
for entry in read_reports(AUDIT,"ollama_calls"):
    calls[entry["case"]].append(entry)
results = []
with (AUDIT/"datasets/claim_review.tsv").open() as stream:
    for row in csv.DictReader(stream,delimiter="\t"):
        prompt = calls[row["case"]][-1]["kwargs"]["prompt"]
        finding = FindingInput.model_validate_json(prompt.split("<UNTRUSTED_INPUT>\n")[1].split("\n</UNTRUSTED_INPUT>")[0])
        source = "AWS" if finding.source.value == "AWS" else "OWASP"
        chunks = [
            RetrievalResultItem(**doc,source_category=source,rrf_score=0)
            for doc in json.loads(prompt.split("<RETRIEVED_EVIDENCE>\n")[1].split("\n</RETRIEVED_EVIDENCE>")[0])
        ]
        qualification = [c for c in chunks if row["field"] in ("summary","potential_impact")]
        predicted, _ = _match_claim(row["claim"], finding, qualification, row["field"] == "observed_facts")
        results.append({"case":row["case"],"field":row["field"],"oracle":row["status"],"predicted":predicted.value})
summary = Counter(f'{row["oracle"]} -> {row["predicted"]}' for row in results)
(ROOT/"archive_claim_review.json").write_text(json.dumps({"matrix":summary,"rows":results},indent=2)+"\n")
