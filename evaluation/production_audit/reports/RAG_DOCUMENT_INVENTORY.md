# RAG document inventory

**PASS** for local presence, parsing and index mapping. **PARTIALLY VERIFIED** for provenance and completeness.

| Document ID | Local HTML | Chunks | Publisher source |
|---|---|---:|---|
| AWS-S3-SECURITY-E7D47B | `aws/s3-security.html` | 5 | [AWS S3 security](https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html) |
| AWS-S3-BLOCK-PUB-E1085B | `aws/s3-block-public-access.html` | 17 | [AWS Block Public Access](https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html) |
| AWS-S3-BUCKET-PO-4984EA | `aws/s3-bucket-policies.html` | 3 | [AWS bucket policies](https://docs.aws.amazon.com/AmazonS3/latest/userguide/bucket-policies.html) |
| AWS-S3-SECURITY-243EE5 | `aws/s3-security-best-practices.html` | 14 | [AWS S3 best practices](https://docs.aws.amazon.com/AmazonS3/latest/userguide/security-best-practices.html) |
| OWASP-OWASP-API-SE-81F0F0 | `owasp/owasp-api-security.html` | 5 | [OWASP API Security](https://owasp.org/API-Security/) |
| NIST-NIST-CSF-B05670 | `nist/nist-csf.html` | 12 | [NIST CSF](https://www.nist.gov/cyberframework) |

Paths are under `knowledge_base/`. Exact local bytes, SHA-256, publisher, source URLs, ingest timestamps, parsing section counts and per-chunk metadata are in `retrieval_results/corpus.json`. All six publisher URLs returned matching page titles. This verifies reachability and source identity at the URL level. Historical download authenticity, publication versions for AWS snapshots, and byte-for-byte freshness remain unverified. Original fetch timestamps are unavailable. The OWASP and NIST pages provide navigation to details outside the local corpus. No HTML files were empty, and no exact duplicate document was found.
