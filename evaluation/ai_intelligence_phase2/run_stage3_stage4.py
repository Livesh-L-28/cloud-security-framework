"""Stage 3 (Token-budget isolation) and Stage 4 (Llama 3.2 3B vs Gemma 4 12B)."""
import json
import glob
import re
import time
import urllib.request
from pathlib import Path

ROOT = Path("/Users/livesh/cloud_security")
OUT_DIR = ROOT / "evaluation/ai_intelligence_phase2"

chunks = {}
for p in glob.glob(str(ROOT / "knowledge_base/processed/*.jsonl")):
    with open(p) as f:
        for l in f:
            c = json.loads(l)
            chunks[c["metadata"]["chunk_id"]] = c

with open(ROOT / "evaluation/production_remediation/raw_responses/ablation.jsonl") as f:
    ab = [json.loads(l) for l in f]
rr = {r["id"]: r for r in ab if r["strategy"] == "reranked_verified"}

with open(ROOT / "evaluation/production_audit/datasets/ablation.tsv") as f:
    tsv_lines = [l.rstrip("\n").split("\t") for l in f if l.strip() and not l.startswith("#")]

SYSTEM_CONCISE = (
    "You are a security analyst. Answer the question using ONLY the provided evidence passages. "
    "Return valid JSON with keys: answer (string), cited_chunk_ids (list of strings), "
    "abstained (boolean, true if evidence is insufficient). Do not invent facts."
)

def call_ollama(model: str, prompt: str, num_predict: int) -> dict:
    payload = {
        "model": model,
        "prompt": prompt,
        "system": SYSTEM_CONCISE,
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
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode())
    dt = (time.perf_counter() - t0) * 1000
    raw = data.get("response", "")
    try:
        parsed = json.loads(raw)
        valid = isinstance(parsed, dict) and "answer" in parsed
    except Exception:
        parsed, valid = {}, False
    return {
        "raw": raw,
        "parsed": parsed,
        "schema_valid": valid,
        "done_reason": data.get("done_reason"),
        "eval_count": data.get("eval_count"),
        "ms": round(dt, 1),
    }

# Stage 3: Token-budget isolation on 10 answerable cases
s3_ids = [1, 3, 4, 5, 7, 8, 10, 13, 18, 21]
print("=== STAGE 3: Token Budget Isolation (llama3.2:3b) ===")
s3_summary = {}
for npred in [320, 600, 800]:
    valid_c, trunc_c, anc_c, latencies = 0, 0, 0, []
    for qid in s3_ids:
        _, req_regex, _, question = tsv_lines[qid - 1]
        rel_ids = rr[qid]["relevant"]
        ev = "\n\n".join(f"[{c['metadata']['chunk_id']}]\n{c['text']}" for c in (chunks[i] for i in rel_ids if i in chunks))
        res = call_ollama("llama3.2:3b", f"Question: {question}\n\nEvidence:\n{ev}\n\nRespond in JSON.", npred)
        valid_c += int(res["schema_valid"])
        trunc_c += int(res["done_reason"] == "length")
        ans = str(res["parsed"].get("answer", "")) if res["schema_valid"] else res["raw"]
        anc_c += int(bool(re.search(req_regex, ans, re.IGNORECASE)))
        latencies.append(res["ms"])
    latencies.sort()
    s3_summary[npred] = {"schema_valid": valid_c, "truncated": trunc_c, "anchor": anc_c, "p50_ms": latencies[len(latencies)//2]}
    print(f"  num_predict={npred}: schema_valid={valid_c}/10, truncated={trunc_c}/10, anchor={anc_c}/10, p50={s3_summary[npred]['p50_ms']}ms")

# Stage 4: Llama 3.2 3B vs Gemma 4 12B on 15 cases (11 answerable + 4 out-of-KB)
s4_ans = [1, 3, 4, 5, 7, 8, 10, 13, 18, 21, 24]
s4_out = [37, 38, 39, 40]
print("\n=== STAGE 4: llama3.2:3b vs gemma4:12b (num_predict=600) ===")
s4_summary = {}
for model in ["llama3.2:3b", "gemma4:12b"]:
    valid_c, anc_c, cite_c, abs_c, latencies = 0, 0, 0, 0, []
    for qid in s4_ans + s4_out:
        _, req_regex, _, question = tsv_lines[qid - 1]
        rel_ids = rr[qid]["relevant"]
        rel_chunks = [chunks[i] for i in rel_ids if i in chunks]
        ev = "\n\n".join(f"[{c['metadata']['chunk_id']}]\n{c['text']}" for c in rel_chunks) if rel_chunks else "(No relevant evidence passages available.)"
        res = call_ollama(model, f"Question: {question}\n\nEvidence:\n{ev}\n\nRespond in JSON.", 600)
        latencies.append(res["ms"])
        valid_c += int(res["schema_valid"])
        if qid in s4_ans:
            ans = str(res["parsed"].get("answer", "")) if res["schema_valid"] else res["raw"]
            anc_c += int(bool(re.search(req_regex, ans, re.IGNORECASE)))
            cited = res["parsed"].get("cited_chunk_ids", []) if res["schema_valid"] else []
            cite_c += int(any(cid in cited for cid in rel_ids))
        else:
            abs_c += int(bool(res["parsed"].get("abstained", False)) if res["schema_valid"] else False)
    warm = sorted(latencies[1:])
    s4_summary[model] = {
        "schema_valid": valid_c,
        "anchor": anc_c,
        "cite_ok": cite_c,
        "abstained": abs_c,
        "cold_ms": latencies[0],
        "warm_p50_ms": warm[len(warm)//2],
    }
    print(f"  {model:12s}: schema_valid={valid_c}/15, anchor={anc_c}/11, cite_ok={cite_c}/11, abstained={abs_c}/4, cold={latencies[0]}ms, warm_p50={s4_summary[model]['warm_p50_ms']}ms")

with open(OUT_DIR / "stage3_stage4_metrics.json", "w") as f:
    json.dump({"stage3": s3_summary, "stage4": s4_summary}, f, indent=2)
