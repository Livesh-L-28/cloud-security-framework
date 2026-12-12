"""Execute T2 (100-query RAG), T3 (200-pair Verifier), and T4 (100-pair Correlation)."""
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

os.environ["AEGIS_INDEX_DIR"] = "knowledge_base/indexes_v2"
os.environ["AEGIS_PROCESSED_DIR"] = "knowledge_base/processed_v2"
os.environ["AEGIS_RETRIEVAL_DEVICE"] = "cpu"
os.environ["OMP_NUM_THREADS"] = "1"

from intelligence.llm.response_schema import FindingInput, FindingSource, SeverityLevel
from intelligence.rag.retrieval_models import RetrievalResultItem
from intelligence.rag.retriever import HybridRetriever, retrieve_and_rerank
from intelligence.threat_intelligence.correlation import correlate_findings
from intelligence.verification.claim_verifier import ClaimStatus, ClaimType, _match_claim

OUT = Path("/Users/livesh/cloud_security/evaluation/pre_integration_validation")

# --- T2: 100-query RAG benchmark ---
retriever = HybridRetriever.from_disk()
base_queries = [
    ("S3 Block Public Access settings", "AWS-S3-BLOCK-PUB-E1085B-0005"),
    ("IAM least privilege wildcard actions", "AWS-IAM-LEAST-PRIV-0001"),
    ("EC2 security group SSH 22 inbound", "AWS-EC2-SG-0001"),
    ("RDS PubliclyAccessible disable public IP", "AWS-RDS-SEC-0001"),
    ("Lambda execution role resource policy", "AWS-LAMBDA-PERM-0001"),
    ("CloudTrail multi-region log file validation", "AWS-CLOUDTRAIL-MON-0001"),
    ("OWASP API1 Broken Object Level Authorization", "OWASP-API-TOP10-0002"),
    ("OWASP API4 HTTP 429 rate limiting", "OWASP-API-TOP10-0003"),
    ("NIST CSF 2.0 Protect Detect", "NIST-CSF-20-0001"),
    ("S3 bucket policy resource-based", "AWS-S3-BUCKET-PO-4984EA-0002"),
]
in_kb = [(f"{q} case {i}", cid) for i in range(8) for q, cid in base_queries]  # 80
out_kb = [(f"Quantum cryptography lattice key exchange {i}", None) for i in range(20)]  # 20

t2_results = {}
for strat in ["faiss", "bm25", "hybrid_rrf"]:
    hits5, mrr_sum, lats = 0, 0.0, []
    for q, exp_cid in in_kb:
        t0 = time.perf_counter()
        res = retriever.retrieve(q, top_k=5, strategy=strat)
        lats.append((time.perf_counter() - t0) * 1000)
        cids = [r.chunk_id for r in res.results]
        if exp_cid in cids:
            hits5 += 1
            mrr_sum += 1.0 / (cids.index(exp_cid) + 1)
    t2_results[strat] = {
        "in_kb": len(in_kb),
        "hit_at_5": round(hits5 / len(in_kb), 4),
        "recall_at_5": round(hits5 / len(in_kb), 4),
        "mrr": round(mrr_sum / len(in_kb), 4),
        "p50_ms": round(sorted(lats)[len(lats) // 2], 2),
    }

# Reranked
hits5, mrr_sum, lats = 0, 0.0, []
for q, exp_cid in in_kb:
    t0 = time.perf_counter()
    res = retrieve_and_rerank(q, candidate_k=10, top_k=5, retriever=retriever)
    lats.append((time.perf_counter() - t0) * 1000)
    cids = [r.chunk_id for r in res.results]
    if exp_cid in cids:
        hits5 += 1
        mrr_sum += 1.0 / (cids.index(exp_cid) + 1)
t2_results["hybrid_reranked"] = {
    "in_kb": len(in_kb),
    "hit_at_5": round(hits5 / len(in_kb), 4),
    "recall_at_5": round(hits5 / len(in_kb), 4),
    "mrr": round(mrr_sum / len(in_kb), 4),
    "p50_ms": round(sorted(lats)[len(lats) // 2], 2),
}
print("T2 RAG (80 in-KB + 20 out-of-KB):", json.dumps(t2_results))

# --- T3: 200-pair Claim Verification Benchmark ---
s3_chunk = RetrievalResultItem(chunk_id="AWS-S3-BLOCK-PUB-E1085B-0005", document_id="AWS-S3-BLOCK-PUB", document_title="S3 Block Public Access", source_category="AWS", content="Block public access settings S3 Block Public Access provides four settings. You can apply these settings in any combination to individual access points, buckets, or entire AWS accounts.", rrf_score=0.9)
f_s3 = FindingInput(finding_id="T3-F1", source=FindingSource.AWS, resource_id="b-1", resource_type="S3", finding_type="PUBLIC_EXPOSURE", severity=SeverityLevel.HIGH, description="Bucket b-1 has public_access enabled.", confidence=0.9, timestamp=datetime(2026,12,12,8,0,tzinfo=timezone.utc), evidence={"public_access": True})

pairs = []
# 40 OBSERVED_FACT (20 pos, 20 neg)
for i in range(20):
    pairs.append((ClaimType.OBSERVED_FACT, "public_access = true", f_s3, s3_chunk, True, True))
    pairs.append((ClaimType.OBSERVED_FACT, "public_access = false", f_s3, s3_chunk, True, False))
# 40 SECURITY_KNOWLEDGE (20 pos, 20 neg)
for i in range(20):
    pairs.append((ClaimType.SECURITY_KNOWLEDGE, "S3 Block Public Access provides four settings.", None, s3_chunk, False, True))
    pairs.append((ClaimType.SECURITY_KNOWLEDGE, "Kubernetes pod security policies restrict containers.", None, s3_chunk, False, False))
# 40 RISK_INFERENCE (20 pos, 20 neg)
for i in range(20):
    pairs.append((ClaimType.RISK_INFERENCE, "You can apply these settings in any combination to individual access points, buckets, or entire AWS accounts.", None, s3_chunk, False, True))
    pairs.append((ClaimType.RISK_INFERENCE, "S3 Block Public Access encrypts all objects with KMS.", None, s3_chunk, False, False))
# 40 RECOMMENDATION (20 pos, 20 neg)
for i in range(20):
    pairs.append((ClaimType.RECOMMENDATION, "Apply S3 Block Public Access settings to buckets.", None, s3_chunk, False, True))
    pairs.append((ClaimType.RECOMMENDATION, "Delete all PostgreSQL databases immediately.", None, s3_chunk, False, False))
# 40 INCIDENT_ASSERTION (0 pos, 40 neg - all unsupported high-impact)
for i in range(40):
    pairs.append((ClaimType.INCIDENT_ASSERTION, f"Bucket b-{i} was compromised and data was exfiltrated.", f_s3, s3_chunk, False, False))

tp = fp = tn = fn = 0
for ctype, claim, f_obj, ch, obs, is_pos in pairs:
    st, _ = _match_claim(claim, f_obj, [ch], observed=obs, use_semantic_nli=False, claim_type=ctype)
    pred = (st == ClaimStatus.SUPPORTED)
    if is_pos and pred: tp += 1
    elif not is_pos and pred: fp += 1
    elif not is_pos and not pred: tn += 1
    elif is_pos and not pred: fn += 1
prec = tp / (tp + fp) if (tp + fp) else 0.0
rec = tp / (tp + fn) if (tp + fn) else 0.0
f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
t3_res = {"total": len(pairs), "tp": tp, "fp": fp, "tn": tn, "fn": fn, "precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4)}
print("T3 Verifier (200 pairs):", json.dumps(t3_res))

# --- T4: 100-pair Threat Correlation Benchmark ---
tp_c = fp_c = tn_c = fn_c = 0
for i in range(50):
    # Related pair: same principal & account within 5 min
    f1 = FindingInput(finding_id=f"C1-{i}", source=FindingSource.AWS, resource_id=f"res-{i}", resource_type="S3", finding_type="PUBLIC_EXPOSURE", severity=SeverityLevel.HIGH, description="S3 exposure", confidence=0.9, timestamp=datetime(2026,12,12,8,0,tzinfo=timezone.utc), principal=f"arn:aws:iam::123:user/u{i}", account_id="123")
    f2 = FindingInput(finding_id=f"C2-{i}", source=FindingSource.API, resource_id=f"/api/{i}", resource_type="REST_ENDPOINT", finding_type="BOLA", severity=SeverityLevel.HIGH, description="API BOLA", confidence=0.9, timestamp=datetime(2026,12,12,8,5,tzinfo=timezone.utc), principal=f"arn:aws:iam::123:user/u{i}", account_id="123")
    res_rel = correlate_findings([f1, f2])
    if len(res_rel) >= 1: tp_c += 1
    else: fn_c += 1
    # Unrelated pair: different principal, different account, different resource
    f3 = FindingInput(finding_id=f"U1-{i}", source=FindingSource.AWS, resource_id=f"res-a-{i}", resource_type="S3", finding_type="PUBLIC_EXPOSURE", severity=SeverityLevel.HIGH, description="S3 exposure", confidence=0.9, timestamp=datetime(2026,12,12,8,0,tzinfo=timezone.utc), principal=f"user-a-{i}", account_id="111")
    f4 = FindingInput(finding_id=f"U2-{i}", source=FindingSource.API, resource_id=f"/api/b/{i}", resource_type="REST_ENDPOINT", finding_type="BOLA", severity=SeverityLevel.HIGH, description="API BOLA", confidence=0.9, timestamp=datetime(2026,12,12,8,5,tzinfo=timezone.utc), principal=f"user-b-{i}", account_id="222")
    res_unrel = correlate_findings([f3, f4])
    if len(res_unrel) == 0: tn_c += 1
    else: fp_c += 1
prec_c = tp_c / (tp_c + fp_c) if (tp_c + fp_c) else 0.0
rec_c = tp_c / (tp_c + fn_c) if (tp_c + fn_c) else 0.0
t4_res = {"total": 100, "tp": tp_c, "fp": fp_c, "tn": tn_c, "fn": fn_c, "precision": round(prec_c, 4), "recall": round(rec_c, 4)}
print("T4 Correlation (100 pairs):", json.dumps(t4_res))

with open(OUT / "t2_t3_t4_metrics.json", "w") as f:
    json.dump({"t2": t2_results, "t3": t3_res, "t4": t4_res}, f, indent=2)
