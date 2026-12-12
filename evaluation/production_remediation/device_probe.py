"""Run each retrieval device pairing in a fresh process."""
import json
import os
import resource
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter


def worker():
    from intelligence.rag.retriever import HybridRetriever, retrieve_and_rerank
    from intelligence.rag.reranker import CrossEncoderReranker

    retriever = HybridRetriever.from_disk()
    reranker = CrossEncoderReranker()
    queries = [("AWS", "Review bucket public access settings."), ("OWASP", "Review object authorization.")]
    start = perf_counter()
    with ThreadPoolExecutor(max_workers=2) as pool:
        outputs = list(pool.map(lambda pair: retrieve_and_rerank(
            pair[1], 10, 3, {"source_category": pair[0]}, retriever, reranker).total_results,
            queries*5))
    print(json.dumps(dict(ms=(perf_counter()-start)*1000, results=outputs,
                          peak_rss_macos_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)))


if __name__ == "__main__":
    if "--worker" in sys.argv:
        worker()
    else:
        outcomes = []
        for embed, rerank in (("cpu","cpu"),("mps","cpu"),("cpu","mps"),("mps","mps")):
            env = {**os.environ,"HF_HUB_OFFLINE":"1","TRANSFORMERS_OFFLINE":"1",
                   "EMBEDDING_DEVICE":embed,"RERANKER_DEVICE":rerank,
                   "OMP_NUM_THREADS":"1","VECLIB_MAXIMUM_THREADS":"1"}
            proc = subprocess.run([sys.executable,__file__,"--worker"],env=env,capture_output=True,text=True)
            outcomes.append(dict(embedding=embed,reranker=rerank,exit=proc.returncode,
                                 result=json.loads(proc.stdout) if proc.returncode==0 else None,
                                 stderr=proc.stderr[-3000:]))
            (Path(__file__).parent/"devices.json").write_text(json.dumps(outcomes,indent=2)+"\n")
