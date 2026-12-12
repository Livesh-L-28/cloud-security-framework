# Knowledge Base Gap Analysis (Phase 5)

## 1. Corpus Audit (`knowledge_base/processed/*.jsonl`)
- **Total Chunks**: `56`
- **Chunk Length (chars)**: min `8`, mean `1521.8`, max `4995`
- **Source Coverage**: Amazon S3 security & Block Public Access, IAM best practices, OWASP API Security Top 10, NIST CSF.

## 2. Identified Gaps
- **Chunking**: Max chunk length (`4995` chars) exceeds optimal context budget for `llama3.2:3b` when 5 chunks are passed together, contributing to schema-following failures.
- **Service Coverage**: Dedicated official documentation for AWS Lambda execution roles, Amazon EC2 Security Groups, Amazon RDS, AWS CloudTrail, and VPC Flow Logs is not yet indexed.
- **Out-of-KB Handling**: Out-of-KB queries (`6/60` in `retrieval_eval.jsonl`, `6/30` in `held_out_retrieval_eval.jsonl`) are now excluded from IR averaging and evaluated separately.
