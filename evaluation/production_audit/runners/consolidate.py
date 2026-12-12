"""Generate inventories and summarize only evidence that exists on disk."""
import ast
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re
from statistics import median

from intelligence.llm.grounded_service import GroundedSecurityAnalysis, _extract_json_object
from pydantic import ValidationError

AUDIT = Path(__file__).resolve().parents[1]
ROOT = AUDIT.parents[1]


def load(path, _default=None):
    file = AUDIT / path
    if not file.exists() or file.stat().st_size == 0:
        return _default
    return json.loads(file.read_text())


def rows(path):
    file = AUDIT / path
    return [json.loads(line) for line in file.read_text().splitlines()] if file.exists() else []


def tsv(path):
    with (AUDIT / path).open() as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def dump(name, data):
    (AUDIT / name).write_text(json.dumps(data, indent=2) + "\n")


def inventory():
    components = []
    for directory in ("backend","database","intelligence","evaluation/runners","tests"):
        for file in sorted((ROOT/directory).rglob("*.py")):
            parsed = ast.parse(file.read_text())
            symbols = []
            for node in parsed.body:
                if isinstance(node,(ast.ClassDef,ast.FunctionDef,ast.AsyncFunctionDef)):
                    item = {"name":node.name,"line":node.lineno,"kind":type(node).__name__}
                    if isinstance(node,ast.ClassDef):
                        item["methods"] = [
                            {"name":child.name,"line":child.lineno,"signature":ast.unparse(child.args)}
                            for child in node.body if isinstance(child,(ast.FunctionDef,ast.AsyncFunctionDef))
                        ]
                    else:
                        item["signature"] = ast.unparse(node.args)
                        item["returns"] = ast.unparse(node.returns) if node.returns else None
                    symbols.append(item)
            components.append({
                "path":str(file.relative_to(ROOT)), "sha256":hashlib.sha256(file.read_bytes()).hexdigest(),
                "symbols":symbols, "dependencies":[ast.unparse(node) for node in parsed.body
                                                    if isinstance(node,(ast.Import,ast.ImportFrom))],
            })
    for directory in ("frontend/app","frontend/lib","frontend/components"):
        for file in sorted((ROOT/directory).rglob("*.tsx"))+sorted((ROOT/directory).rglob("*.ts")):
            content = file.read_text()
            components.append({"path":str(file.relative_to(ROOT)),
                               "sha256":hashlib.sha256(file.read_bytes()).hexdigest(),
                               "symbols":re.findall(r"(?:function|export const)\s+(\w+)",content),
                               "dependencies":[line for line in content.splitlines() if line.startswith("import ")]})
    dump("reports/component_symbols.json", components)


def raw_schema(record):
    try:
        GroundedSecurityAnalysis.model_validate_json(_extract_json_object(record["output"]))
    except (KeyError, ValidationError):
        return False
    return True


def summarize():
    smoke = rows("raw_responses/smoke.jsonl")
    workflow = rows("raw_responses/workflow.jsonl")
    preimport = rows("raw_responses/workflow_preimport.jsonl")
    recovery = rows("raw_responses/recovery_preimport.jsonl")
    live = smoke + workflow
    trace = rows("agent_traces/nodes.jsonl")
    oracle_pass = Counter(r["status"] for r in tsv("datasets/smoke_review.tsv"))
    claims = Counter(r["status"] for r in tsv("datasets/claim_review.tsv"))
    citation = Counter(r["status"] for r in tsv("datasets/smoke_citation_review.tsv"))
    smoke_calls = [row for row in rows("raw_responses/ollama_calls.jsonl")
                   if row["case"].startswith("S") and "output" in row]
    ablation = rows("raw_responses/ablation.jsonl")
    ablation_stats = {}
    for strategy in sorted({row["strategy"] for row in ablation}):
        group = [row for row in ablation if row["strategy"] == strategy]
        answerable = [row for row in group if row["relevant"]]
        out = [row for row in group if not row["relevant"]]
        ablation_stats[strategy] = {
            "calls":len(group), "schema_valid":sum(bool(row.get("schema_valid")) for row in group),
            "citation_id_valid_responses":sum(bool(row.get("citation_ids_valid")) for row in group),
            "answerable":len(answerable),
            "required_anchor":sum(bool(row.get("required_anchor_found")) for row in answerable),
            "oracle_citation_hits":sum(bool(row.get("oracle_citation_coverage")) for row in answerable),
            "out_of_kb":len(out), "explicit_gap_proxy":sum(bool(row.get("explicit_gap_proxy")) for row in out),
            "p50_total_ms":median(row["total_ms"] for row in group),
        }
    node_names = {}
    for row in trace:
        node_names.setdefault(row["attempt"], set()).add(row["node"])
    dataset = {case["id"]:case for file in ("smoke","workflow")
               for case in load(f"datasets/{file}.json",[])}
    applicable = {
        "AWS":"cloud_security_agent", "API":"api_security_agent",
    }
    expected_core = {"threat_correlation_agent","investigation_agent","verification_agent","governance_agent"}
    coverage = []
    for row in smoke + (preimport if len(preimport) == len(workflow) else workflow):
        inputs = dataset[row["case"]].get("findings",[dataset[row["case"]]])
        expected = expected_core | {applicable[item["source"]] for item in inputs}
        observed = node_names.get(row["attempt"],set())
        coverage.append({"case":row["case"],"attempt":row["attempt"],"expected":sorted(expected),
                         "observed":sorted(observed),"complete":expected.issubset(observed)})
    benchmark = {}
    for item in rows("security/benchmark_results.jsonl"):
        counts = benchmark.setdefault(item["category"],Counter())
        counts[item["status"]] += 1

    retr = load("retrieval_results/summary.json")
    reviewed_citations = sum(citation.values())
    eligibility = {}
    for call in smoke_calls:
        prompt = call["kwargs"]["prompt"]
        documents = prompt.split("<RETRIEVED_EVIDENCE>\n",1)[1].split("\n</RETRIEVED_EVIDENCE>",1)[0]
        eligibility.setdefault(call["case"],set()).update(
            chunk["chunk_id"] for chunk in json.loads(documents)
        )
    persisted_citations = [(case["case"],citation["chunk_id"]) for case in smoke
                           for citation in case["persisted"]["analysis"]["evidence_citations"]]
    valid_persisted = sum(chunk in eligibility.get(case,set()) for case,chunk in persisted_citations)
    semantic_supported = citation["ENTAILS_GENERAL_GUIDANCE"]
    report = {
        "verdict":"FAIL", "product":"AEGIS", "audit_date":"2026-12-11",
        "smoke":{
            "cases":len(smoke),"required_fact_pass":oracle_pass["PASS"],
            "live_responses":len(smoke_calls),"raw_schema_valid":sum(map(raw_schema,smoke_calls)),
            "api_verified":sum(bool(row["analyze"].get("verification_passed")) for row in smoke),
            "fallbacks_verified":sum(bool(row["analyze"].get("node_errors")) and
                                     row["analyze"].get("verification_passed") is True for row in smoke),
            "claims":dict(claims),"citation_id_valid":{"numerator":valid_persisted,"denominator":len(persisted_citations)},
            "semantic_citation_support":{"numerator":semantic_supported,"denominator":reviewed_citations},
            "median_ms":median(row["analysis_ms"] for row in smoke),
        },
        "retrieval":retr,
        "generation_ablation":{"planned":160,"executed":len(ablation),"by_strategy":ablation_stats},
        "workflow":{
            "completed_cases":len(live),"successful_inference_cases":sum(bool(row["live_outputs"]) for row in live),
            "actual_node_presence_pass":sum(item["complete"] for item in coverage),
            "node_presence":coverage,"automatic_metal_diagnostic_abort":True,
            "cpu_continuation_cases":sum(row.get("retrieval_device")=="cpu" for row in workflow),
            "jobs_with_retrieval_error":sum(any("retrieval failed" in error for error in row["analyze"]["node_errors"])
                                             for row in live),
            "preimport_recheck":{
                "cases":len(preimport),
                "with_real_model_output":sum(bool(x["live_outputs"]) for x in preimport),
                "retrieval_error_cases":sum(any("retrieval failed" in error for error in x["analyze"]["node_errors"])
                                            for x in preimport),
                "inference_enabled_cases_with_fallback":sum(
                    bool(x["live_outputs"]) and any("fallback" in error for error in x["analyze"]["node_errors"])
                    for x in preimport
                ),
                "evidence":"raw_responses/workflow_preimport.jsonl",
            },
        },
        "benchmark_deterministic_scope":benchmark,
        "recovery_http":recovery,
        "browser":load("security/browser.json"),
        "browser_interactive":load("security/browser_interactive.json"),
        "advisories": {"python":load("security/python_advisories.json"),
                       "frontend":load("security/frontend_advisories.json")},
        "sqlite_integrity":load("security/integrity.json"),
        "postgres":load("security/postgres.json"),
        "authorization":load("security/authorization.json"),
        "performance":load("performance/results.json"),
        "index_rebuild":load("retrieval_results/rebuild.json"),
        "regression_log":"security/regression_live.txt",
        "not_tested":["live AWS discovery or remediation","upstream API ML detection",
                      "full semantic ablation annotation and repeated run consistency",
                      "cross-investigation isolation and all exhaustive adversarial controls",
                      "fresh container image build and deployed Compose stack"],
    }
    dump("summary.json",report)
    export_trace_index(trace,live+preimport+recovery)


def export_trace_index(records, outcomes):
    cases = {row["attempt"]:row for row in outcomes}
    by_attempt = {}
    for entry in records:
        by_attempt.setdefault(entry["attempt"],[]).append(entry)
    successors = {
        "cloud_security_agent":"investigation_agent",
        "api_security_agent":"investigation_agent",
        "threat_correlation_agent":"investigation_agent",
        "investigation_agent":"verification_agent",
        "governance_agent":"END",
    }
    with (AUDIT/"agent_traces/trace_index.jsonl").open("w") as out:
        for run, entries in by_attempt.items():
            outcome = cases.get(run,{})
            details = outcome.get("persisted",[])
            if isinstance(details,dict):
                details = [details]
            decisions = [item.get("governance") for item in details if isinstance(item,dict)]
            by_started = sorted(entries,key=lambda e:e["started"])
            for node in by_started:
                successor = successors.get(node["node"])
                if node["node"] == "verification_agent":
                    following = [r["node"] for r in by_started if r["started"] > node["finished"]]
                    successor = following[0] if following else None
                out.write(json.dumps({
                    **node,"investigation_id":run,"next_node_inferred":successor,
                    "persisted_final_decisions":decisions,
                    "requests_completed":bool(outcome),
                })+"\n")


if __name__ == "__main__":
    inventory()
    summarize()
