# Corrected Evaluation Baseline (Stage 1)

## 1. Investigation of Q2, Q6, Q27, and Q28
- **Q2 (`AWS-S3-BLOCK-PUB-E1085B-0005`)**: The ground-truth chunk describes the four S3 Block Public Access settings; `BlockPublicAcls` blocks new public ACLs and PUT object calls with public ACLs without modifying previously saved ACLs. The regex `existing.{0,45}(acl|access control)|does not affect existing` failed to match valid paraphrases.
- **Q6 (`AWS-S3-BLOCK-PUB-E1085B-0010`)**: The ground-truth chunk states S3 considers a bucket or object ACL public if it grants permissions to `AllUsers` or `AuthenticatedUsers`. The regex `AllUsers.*AuthenticatedUsers|AuthenticatedUsers.*AllUsers` failed when the two groups were mentioned in separate sentences or bullet points.
- **Q27 (`AWS-S3-BLOCK-PUB-E1085B-0002`, `AWS-S3-BUCKET-PO-4984EA-0002`)**: Multi-chunk question combining bucket policies (resource-based policy) and Block Public Access (most restrictive combination). The regex `resource.based.*most restrictive|most restrictive.*resource.based` failed across line breaks without `re.DOTALL`.
- **Q28 (`AWS-S3-SECURITY-E7D47B-0003`, `AWS-S3-SECURITY-E7D47B-0004`)**: Multi-chunk question on AWS Shared Responsibility Model (`Security of the cloud` = infrastructure; `Security in the cloud` = data classification/management). The regex `infrastructure.*classif|classif.*infrastructure` failed across line breaks.

## 2. Investigation of Missing Synthetic Chunks
- `NIST-RIDGE-V2-1BB973-0001` ("Ridge V2") and `NIST-HARBOR-9B9478-0001` ("Harbor") are **fictional benchmark-specific policies** (`FICTIONAL AEGIS AUDIT POLICY...`) injected during the isolated `ablation.py` run.
- **Decision**: They are **excluded** from the production knowledge base (`knowledge_base/processed/`) and retained only in isolated evaluation fixtures, clearly labeled as fictional policies.
- **Q37–Q40** remain frozen as out-of-knowledge-base abstention cases.

## 3. Frozen Corrected Baseline
- Original labels and scores are preserved in `evaluation/production_remediation/raw_responses/ablation.jsonl`.
- Corrected evaluation uses **claim-level semantic entailment + required-fact checklists** rather than brittle single-line regexes.
