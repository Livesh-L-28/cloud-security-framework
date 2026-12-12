"""Run an evidence-only paired ablation with real Ollama calls and durable checkpoints."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from time import perf_counter

from pydantic import ValidationError

from intelligence.llm.grounded_service import (EvidenceCitation, GROUNDED_SYSTEM_PROMPT, GroundedSecurityAnalysis,
                                                 _extract_json_object, build_grounded_prompt)
from intelligence.llm.ollama_client import OllamaClient, OllamaClientError
from intelligence.rag.indexing import build_indexes
from intelligence.rag.ingestion import ingest_document
from intelligence.rag.metadata import SourceCategory
from intelligence.rag.reranker import CrossEncoderReranker
from intelligence.rag.retriever import HybridRetriever
from evaluation.production_audit.runners.retrieval import PREFIXES
from intelligence.verification.claim_verifier import verify_analysis_claims

AUDIT = Path(__file__).resolve().parent
DATA = AUDIT.parent / "production_audit/datasets"
STRATEGIES = ("standalone", "no_rag", "faiss", "hybrid_rrf", "reranked_verified")
OPTIONS = {"temperature": 0, "seed": 746201, "num_ctx": 4096, "num_predict": 320}
STANDALONE = (
    "You are a security analyst. Answer the question directly and accurately using your general knowledge. "
    "Separate observed facts from potential impacts and recommendations. State uncertainty when needed. "
    "Return the requested JSON schema, set finding_id to null, and leave evidence_citations empty."
)
EVIDENCE_ONLY = GROUNDED_SYSTEM_PROMPT.replace(
    "Use the supplied finding for observed facts and retrieved passages only for general guidance.",
    "Answer the question using only the supplied passages. Abstain when they do not establish the answer."
)


def main(directory):
    labels = DATA / "ablation.tsv"
    inputs = [labels, *sorted((DATA / "policies").glob("*.txt"))]
    dataset_hash = hashlib.sha256(b"".join(item.read_bytes() for item in inputs)).hexdigest()
    rows = [line.split("\t", 3) for line in labels.read_text().splitlines() if not line.startswith("#")]
    assert len(rows) == 40 and len({row[3] for row in rows}) == 40
    processed = directory / "processed"
    shutil.copytree("knowledge_base/processed", processed)
    fictional = {}
    for policy in inputs[1:]:
        result = ingest_document(policy, SourceCategory.NIST, processed_dir=processed,
                                 manifest_path=directory / "ingestion.json")
        assert result["status"] == "ingested", result
        fictional[policy.stem] = f'{result["document_id"]}-0001'
    build_indexes(processed, directory / "faiss", directory / "bm25", directory / "index.json")
    retriever = HybridRetriever.from_disk(directory / "faiss", directory / "bm25")
    reranker = CrossEncoderReranker()
    client = OllamaClient()
    path = AUDIT / "raw_responses/ablation.jsonl"
    done = set()
    if path.exists():
        for line in path.read_text().splitlines():
            row = json.loads(line)
            if row["dataset_sha256"] == dataset_hash:
                done.add((row["id"], row["strategy"]))
    with path.open("a") as stream:
        for index, (category, pattern, refs, query) in enumerate(rows, 1):
            relevant = {fictional[ref] if ref in fictional
                        else f"{PREFIXES[ref[0]]}-{int(ref[1:]):04d}"
                        for ref in refs.split() if ref != "-"}
            # Rotate execution order to reduce systematic warmup bias.
            offset = (index - 1) % len(STRATEGIES)
            for strategy in STRATEGIES[offset:] + STRATEGIES[:offset]:
                if (index, strategy) in done:
                    continue
                total_start = perf_counter()
                if strategy in {"standalone", "no_rag"}:
                    evidence = []
                elif strategy == "reranked_verified":
                    candidates = retriever.retrieve(query, top_k=10).results
                    evidence = reranker.rerank(query, candidates, top_k=3)
                else:
                    evidence = retriever.retrieve(query, strategy=strategy, top_k=3).results
                prompt = query if strategy == "standalone" else build_grounded_prompt(query, evidence)
                instruction = STANDALONE if strategy == "standalone" else EVIDENCE_ONLY
                llm_start = perf_counter()
                result = {"id":index,"category":category,"strategy":strategy,
                          "dataset_sha256":dataset_hash,"relevant":sorted(relevant),
                          "prompt":prompt, "options":OPTIONS, "system_prompt":instruction, "eligible_ids":[item.chunk_id for item in evidence]}
                try:
                    raw = client.generate(prompt, system_prompt=instruction, options=OPTIONS,
                                          json_schema=GroundedSecurityAnalysis.model_json_schema())
                    result["raw"] = raw
                    parse = GroundedSecurityAnalysis.model_validate_json(_extract_json_object(raw))
                    cited = {item.chunk_id for item in parse.evidence_citations}
                    claim_text = " ".join([parse.summary, *parse.observed_facts])
                    result.update(
                        schema_valid=True, citation_ids_valid=cited.issubset(result["eligible_ids"]),
                        oracle_citation_coverage=sorted(cited & relevant),
                        required_anchor_found=bool(re.search(pattern, claim_text)) if relevant else None,
                        explicit_gap_proxy=bool(parse.limitations) and not cited if not relevant else None,
                    )
                    if strategy == "reranked_verified":
                        by_id = {item.chunk_id: item for item in evidence}
                        if cited.issubset(by_id):
                            trusted = [EvidenceCitation.model_validate(
                                by_id[item.chunk_id].model_dump(include=set(EvidenceCitation.model_fields))
                            ) for item in parse.evidence_citations]
                            checked = verify_analysis_claims(
                                parse.model_copy(update={"evidence_citations":trusted}), evidence
                            )
                            result["post_verification_accepted"] = checked.overall_passed
                            result["post_verification_issues"] = checked.issues
                        else:
                            result["post_verification_accepted"] = False
                except (ValidationError, OllamaClientError) as error:
                    result.update(error=str(error), schema_valid=False)
                result.update(total_ms=(perf_counter()-total_start)*1000,
                              llm_ms=(perf_counter()-llm_start)*1000)
                stream.write(json.dumps(result) + "\n")
                stream.flush()
                os.fsync(stream.fileno())
                print(index, strategy, result.get("required_anchor_found"), flush=True)


if __name__ == "__main__":
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
    with tempfile.TemporaryDirectory(prefix="aegis-ablation-") as directory:
        main(Path(directory))
