# Knowledge Base Coverage Report (Phase 2)

## Current Corpus (`knowledge_base/processed/`)
- **AWS S3**: 4 official docs, **39 chunks** (`s3-security.html`, `s3-block-public-access.html`, `s3-bucket-policies.html`, `s3-security-best-practices.html`)
- **OWASP API Security Top 10**: 1 official doc, **5 chunks** (`owasp-api-security.html`)
- **NIST CSF**: 1 official doc, **12 chunks** (`nist-csf.html`)
- **Total**: **6 documents**, **56 chunks**.

## Identified Coverage Gaps (`DEF-002`)
- **AWS IAM, EC2, Security Groups, RDS, VPC, Lambda**: Not yet ingested. Queries targeting these services rely on general `llama3.2:3b` security knowledge and conservatively report limitations when specific AWS documentation is absent.
