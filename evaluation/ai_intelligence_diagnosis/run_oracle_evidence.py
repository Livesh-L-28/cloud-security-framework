"""Oracle Evidence Experiment (Section 6) on 30 representative cases."""
import json
import glob
import re
import time
import urllib.request
from pathlib import Path

ROOT = Path("/Users/livesh/cloud_security")
OUT_DIR = ROOT / "evaluation/ai_intelligence_diagnosis"

# Load chunks from processed KB
chunks = {}
for p in glob.glob(str(ROOT / "knowledge_base/processed/*.jsonl")):
    with open(p) as f:
        for l in f:
            c = json.loads(l)
            chunks[c["metadata"]["chunk_id"]] = c

# Load ablation.jsonl (reranked_verified & standalone)
with open(ROOT / "evaluation/production_remediation/raw_responses/ablation.jsonl") as f:
    ab = [json.loads(l) for l in f]

rr = {r["id"]: r for r in ab if r["strategy"] == "reranked_verified"}
st = {r["id"]: r for r in ab if r["strategy"] == "standalone"}

# Load ablation.tsv for regexes & questions
with open(ROOT / "evaluation/production_audit/datasets/ablation.tsv") as f:
    tsv_lines = [l.rstrip("\n").split("\t") for l in f if l.strip() and not l.startswith("#")]

# Select 30 representative cases: 1-26 (AWS, API, exception, updated, multi) + 37-40 (out-of-KB)
# Note: 29-36 are fictional chunks not in processed KB
selected_ids = list(range(1, 27)) + [37, 38, 39, 40]

def call_ollama(prompt: str, system: str, num_predict: int = 600) -> tuple[str, float]:
    payload = {
        "model": "llama3.2:3b",
        "prompt": prompt,
        "system": system,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0, "seed": 746201, "num_ctx": 4096, "num_predict": num_predict},
    }
    req = urllib.request.Request(
        "http://localhost:11434/api/generate",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode())
    dt = (time.perf_counter() - t0) * 1000
    return data.get("response", ""), dt

SYSTEM_ORACLE = (
    "You are a security analyst. Answer the question using ONLY the provided evidence passages. "
    "Return valid JSON with keys: answer (string), cited_chunk_ids (list of strings), "
    "abstained (boolean, true if evidence is insufficient). "
    "Do not invent facts not in the evidence."
)

results = []
for qid in selected_ids:
    cat, req_regex, _, question = tsv_lines[qid - 1]
    r_rr = rr[qid]
    r_st = st[qid]
    rel_ids = r_rr["relevant"]
    rel_chunks = [chunks[cid] for cid in rel_ids if cid in chunks]

    # Condition B: Oracle passages
    if rel_chunks:
        ev_text = "\n\n".join(f"[{c['metadata']['chunk_id']}]\n{c['text']}" for c in rel_chunks)
    else:
        ev_text = "(No relevant evidence passages available.)"

    prompt_b = f"Question: {question}\n\nEvidence:\n{ev_text}\n\nRespond in JSON."
    raw_b, ms_b = call_ollama(prompt_b, SYSTEM_ORACLE, num_predict=600)

    try:
        parsed_b = json.loads(raw_b)
        valid_b = isinstance(parsed_b, dict) and "answer" in parsed_b
    except Exception:
        parsed_b = {}
        valid_b = False

    ans_b = str(parsed_b.get("answer", "")) if valid_b else raw_b
    anchor_b = None
    if req_regex and req_regex != "-":
        anchor_b = bool(re.search(req_regex, ans_b, re.IGNORECASE))
    abstain_b = bool(parsed_b.get("abstained", False)) if valid_b else False
    cited_b = parsed_b.get("cited_chunk_ids", []) if valid_b else []
    cite_ok_b = any(cid in cited_b for cid in rel_ids) if rel_ids else (len(cited_b) == 0)

    results.append({
        "id": qid,
        "category": cat,
        "A_prod_schema_valid": r_rr["schema_valid"],
        "A_prod_anchor": r_rr.get("required_anchor_found"),
        "B_oracle_schema_valid": valid_b,
        "B_oracle_anchor": anchor_b,
        "B_oracle_abstained": abstain_b,
        "B_oracle_cite_ok": cite_ok_b,
        "B_ms": round(ms_b, 1),
        "D_standalone_anchor": r_st.get("required_anchor_found"),
        "B_answer": ans_b[:300],
    })

out_path = OUT_DIR / "oracle_evidence_results.jsonl"
with open(out_path, "w") as f:
    for row in results:
        f.write(json.dumps(row) + "\n")

ans_rows = [r for r in results if r["A_prod_anchor"] is not None]
out_rows = [r for r in results if r["A_prod_anchor"] is None]
print(f"Answerable ({len(ans_rows)}):")
print(f"  A (Prod RAG):   schema_valid={sum(r['A_prod_schema_valid'] for r in ans_rows)}/{len(ans_rows)}, anchor={sum(bool(r['A_prod_anchor']) for r in ans_rows)}/{len(ans_rows)}")
print(f"  B (Oracle):     schema_valid={sum(r['B_oracle_schema_valid'] for r in ans_rows)}/{len(ans_rows)}, anchor={sum(bool(r['B_oracle_anchor']) for r in ans_rows)}/{len(ans_rows)}, cite_ok={sum(r['B_oracle_cite_ok'] for r in ans_rows)}/{len(ans_rows)}")
print(f"  D (Standalone): anchor={sum(bool(r['D_standalone_anchor']) for r in ans_rows)}/{len(ans_rows)}")
print(f"Unanswerable ({len(out_rows)}):")
print(f"  B (Oracle):     abstained={sum(r['B_oracle_abstained'] for r in out_rows)}/{len(out_rows)}")
