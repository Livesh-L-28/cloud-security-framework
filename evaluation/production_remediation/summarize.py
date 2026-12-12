"""Build the machine-readable remediation record from preserved artifacts."""
from collections import Counter
import csv
import json
from pathlib import Path
import re
from statistics import median, quantiles

ROOT = Path(__file__).resolve().parent
BASELINE = ROOT.parent / "production_audit"


def load(path):
    p = ROOT / path
    return json.loads(p.read_text()) if p.exists() and p.stat().st_size else None


def rows(path):
    p = ROOT / path
    return [json.loads(row) for row in p.read_text().splitlines()] if p.exists() else []


def summarize_live(suite):
    group = rows(f"raw_responses/{suite}.jsonl")
    outcome = Counter()
    governance_fail_with_approval = 0
    verified_fallbacks = 0
    recorded_analyses = 0
    for row in group:
        statuses = row["analyze"].get("investigation_statuses", {})
        outcome.update(statuses.values())
        persisted = row.get("persisted")
        if isinstance(persisted, list):
            details = persisted
        else:
            details = [persisted] if persisted else []
        for detail in details:
            analysis = detail.get("analysis") or {}
            decision = detail.get("governance") or {}
            recorded_analyses += bool(analysis)
            if analysis.get("investigation_status") != "VERIFIED" and decision.get("approval_required") is True:
                governance_fail_with_approval += 1
            if analysis.get("verification_passed") and analysis["summary"].startswith("Automated LLM investigation unavailable"):
                verified_fallbacks += 1
    return {
        "cases":len(group),
        "model_output_cases":sum(bool(item["live_outputs"]) for item in group),
        "verified_cases":sum(item["analyze"].get("verification_passed", False) for item in group),
        "node_error_cases":sum(bool(item["analyze"].get("node_errors")) for item in group),
        "technical_fallback_cases":sum(
            any("investigation_agent fallback" in error for error in item["analyze"].get("node_errors", []))
            for item in group
        ),
        "verified_fallbacks":verified_fallbacks,
        "unverified_with_actionable_approval":governance_fail_with_approval,
        "statuses":dict(outcome),
        "recorded_analyses":recorded_analyses,
        "p50_ms":median(item["analysis_ms"] for item in group) if group else None,
    }


def ablation():
    results = rows("raw_responses/ablation.jsonl")
    conditions = sorted({row["strategy"] for row in results})
    data = {}
    for name in conditions:
        group = [row for row in results if row["strategy"] == name]
        eligible = [row for row in group if row["relevant"]]
        out = len(group) - len(eligible)
        data[name] = {
            "calls":len(group),
            "schema_valid":sum(bool(r.get("schema_valid")) for r in group),
            "answerable":len(eligible),
            "anchor_matches":sum(bool(r.get("required_anchor_found")) for r in eligible),
            "oracle_citation_hits":sum(bool(r.get("oracle_citation_coverage")) for r in eligible),
            "unanswerable":out,
            "explicit_gap_proxy":sum(bool(r.get("explicit_gap_proxy")) for r in group),
            "p50_ms":median(r["total_ms"] for r in group),
            "p95_ms":quantiles([r["total_ms"] for r in group],n=20,method="inclusive")[18] if len(group) > 1 else None,
        }
        if name == "reranked_verified":
            data[name]["accepted"] = sum(bool(r.get("post_verification_accepted")) for r in group)
            data[name]["accepted_without_required_anchor"] = sum(
                bool(r.get("post_verification_accepted")) and not r.get("required_anchor_found")
                for r in eligible
            )
    with (ROOT/"ablation_manual_sample.tsv").open() as stream:
        reviewed = list(csv.DictReader(stream,delimiter="\t"))
    sample = {name:dict(Counter(row["verdict"] for row in reviewed if row["strategy"] == name))
              for name in conditions}
    abstention_path = ROOT / "ablation_abstention_review.tsv"
    reviewed_abstention = []
    if abstention_path.exists():
        with abstention_path.open() as stream:
            reviewed_abstention = list(csv.DictReader(stream,delimiter="\t"))
    recomputed = rows("raw_responses/ablation_post_verification.jsonl")
    for name, item in data.items():
        reviewed_cases = [row for row in reviewed_abstention if row["strategy"] == name]
        item["manual_abstention_correct"] = sum(row["verdict"] == "ABSTAINED" for row in reviewed_cases)
        item["manual_abstention_sample"] = len(reviewed_cases)
        checked = [row for row in recomputed if row["arm"] == name]
        item["final_gate_replays"] = len(checked)
        item["final_gate_acceptances"] = sum(row["accepted"] for row in checked)
        item["final_gate_claim_classifications"] = dict(Counter(
            status for row in checked for status in row.get("claim_statuses", [])
        ))
    return {"planned":200,"completed":len(results),"by_condition":data,
            "purposive_manual_sample":{"cases":len(reviewed),"by_condition":sample,
                                       "entailed_citations":sum(int(row["entailed_citations"]) for row in reviewed)}}


def workloads():
    def point(path):
        payload = load(path)
        if not payload:
            return None
        return {str(stage["findings"]):stage["loads"][-1] for stage in payload["stages"]}
    return {"sqlite_before":point("sqlite_before.json"),"sqlite_after":point("sqlite_after.json"),
            "postgres_before":point("postgres_performance_before.json"),
            "postgres_after":point("postgres_performance_after.json")}


baseline = json.loads((BASELINE/"summary.json").read_text())
browser = load("security/browser_interactive.json") or {}
smoke = summarize_live("smoke")
with (ROOT/"smoke_required_facts_after.tsv").open() as stream:
    smoke["required_fact_pass"] = sum(row["required_fact_pass"] == "true"
                                      for row in csv.DictReader(stream,delimiter="\t"))
regression = ROOT/"regression_final_after_scope.txt"
if not regression.exists():
    regression = ROOT/"regression_final.txt"
markers = re.findall(r"\d+ (?:passed|failed|deselected|skipped)",regression.read_text() if regression.exists() else "")
output = {
    "release_verdict":"FAIL",
    "baseline":{"smoke":baseline["smoke"],"postgres":load("postgres_before.json"),"audit":"../production_audit/"},
    "after":{"smoke":smoke,"workflow":summarize_live("workflow"),"recovery":summarize_live("recovery"),
             "postgres":load("postgres_after.json"),
             "browser":{"routes":len(browser.get("pages",[])),
                        "viewports":browser.get("viewports",[]),
                        "exceptions":browser.get("errors",[]),
                        "interaction":browser.get("interaction",{})},
             "readiness":load("index_readiness.json"),"docker_deployment":load("docker_readiness.json"),
             "regressions":markers,
             "generation_ablation":ablation()},
    "structured_claim_benchmark":{
        name:{key:value for key,value in (load(f"claims_{name}.json") or {}).items() if key != "results"}
        for name in ("before","after")
    },
    "concurrency_workloads_25_readers":workloads(),
    "ollama_identity":load("model_identity.json"),
    "device_comparison":load("devices.json"),
    "archived_claim_review":load("archive_claim_review.json"),
    "unverified_release_criteria":["broad claim factual accuracy >=90%","broad citation entailment >=90%",
                                   "AWS scanner and upstream API ML integration"],
}
(ROOT/"summary.json").write_text(json.dumps(output,indent=2)+"\n")
