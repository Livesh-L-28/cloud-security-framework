"""Replay recorded model outputs with the original prompt inputs."""
import json
from pathlib import Path
from unittest.mock import Mock

from intelligence.agents.graph import run_security_workflow
from intelligence.llm.response_schema import FindingInput
from intelligence.rag.retrieval_models import RerankedResultItem

AUDIT = Path(__file__).resolve().parents[1] / "production_audit"
calls = [json.loads(line) for line in (AUDIT / "raw_responses/ollama_calls.jsonl").read_text().splitlines()]
results = []
for case in ("S03", "S05", "S07"):
    recorded = [row for row in calls if row["case"] == case]
    prompt = recorded[0]["kwargs"]["prompt"]
    finding = FindingInput.model_validate_json(prompt.split("<UNTRUSTED_INPUT>\n")[1].split("\n</UNTRUSTED_INPUT>")[0])
    passages = json.loads(prompt.split("<RETRIEVED_EVIDENCE>\n")[1].split("\n</RETRIEVED_EVIDENCE>")[0])
    evidence = [
        RerankedResultItem.model_validate({**row, "source_category": "AWS", "rrf_score": 0, "rerank_score": 0})
        for row in passages
    ]
    client = Mock()
    client.generate.side_effect = [row["output"] for row in recorded] * 2
    retriever = Mock()
    retriever.retrieve.return_value = Mock(query="recorded", filters=None, total_results=len(evidence), results=evidence)
    reranker = Mock()
    reranker.rerank.return_value = evidence
    state = run_security_workflow([finding], retriever=retriever, reranker=reranker, llm_client=client)
    results.append({"case": case, "verified": state["verification_passed"], "errors": state["node_errors"],
                    "status": state.get("investigation_statuses"), "governance": [d.model_dump(mode="json") for d in state["governance_decisions"]]})
print(json.dumps(results, indent=2))
