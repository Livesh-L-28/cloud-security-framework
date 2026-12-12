"""Reapply the final verifier to frozen outputs without repeating inference."""
import json
from pathlib import Path
import shutil
import tempfile

from pydantic import ValidationError

from intelligence.llm.grounded_service import EvidenceCitation, GroundedSecurityAnalysis, _extract_json_object
from intelligence.rag.indexing import load_processed_chunks
from intelligence.rag.ingestion import ingest_document
from intelligence.rag.metadata import SourceCategory
from intelligence.rag.retrieval_models import RetrievalResultItem
from intelligence.verification.claim_verifier import verify_analysis_claims

ROOT = Path(__file__).resolve().parent


def main(work):
    processed = work / "processed"
    shutil.copytree("knowledge_base/processed", processed)
    for policy in sorted((ROOT.parent / "production_audit/datasets/policies").glob("*.txt")):
        result = ingest_document(policy, SourceCategory.NIST, processed_dir=processed,
                                 manifest_path=work / "ingestion.json")
        assert result["status"] == "ingested", result
    chunks, _ = load_processed_chunks(processed)
    fields = set(RetrievalResultItem.model_fields)
    corpus = {chunk.metadata.chunk_id: RetrievalResultItem(
        **chunk.metadata.model_dump(include=fields),content=chunk.text,rrf_score=0
    ) for chunk in chunks}
    inputs = ROOT / "raw_responses/ablation.jsonl"
    outputs = ROOT / "raw_responses/ablation_post_verification.jsonl"
    with inputs.open() as stream, outputs.open("w") as result:
        for row in map(json.loads,stream):
            evidence = [corpus[chunk_id] for chunk_id in row["eligible_ids"]]
            valid_ids = {chunk.chunk_id for chunk in evidence}
            record = {"id":row["id"],"arm":row["strategy"],"accepted":False,"evaluated":False}
            try:
                analysis = GroundedSecurityAnalysis.model_validate_json(_extract_json_object(row.get("raw","")))
            except ValidationError:
                record["reason"] = "Invalid or missing structured completion."
            else:
                cited = {citation.chunk_id for citation in analysis.evidence_citations}
                if not cited.issubset(valid_ids):
                    record["reason"] = "At least one citation is outside the retrieved set."
                else:
                    trusted = [EvidenceCitation.model_validate(corpus[item.chunk_id].model_dump(
                        include=set(EvidenceCitation.model_fields)
                    )) for item in analysis.evidence_citations]
                    report = verify_analysis_claims(
                        analysis.model_copy(update={"evidence_citations":trusted}),
                        evidence,
                    )
                    record.update(evaluated=True, accepted=report.overall_passed,
                                  claim_statuses=[claim.status.value for claim in report.claims],
                                  rejected_reasons=report.issues)
            result.write(json.dumps(record) + "\n")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="aegis-remediation-ablation-review-") as directory:
        main(Path(directory))
