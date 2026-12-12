"""Build versioned expanded knowledge base (v2) with isolated indexes."""
import glob
import hashlib
import json
from pathlib import Path

ROOT = Path("/Users/livesh/cloud_security")
PROC_V2 = ROOT / "knowledge_base/processed_v2"
PROC_V2.mkdir(parents=True, exist_ok=True)

NEW_DOCS = [
    {
        "chunk_id": "AWS-IAM-LEAST-PRIV-0001",
        "document_id": "AWS-IAM-LEAST-PRIV",
        "document_title": "Security best practices in IAM - AWS Identity and Access Management",
        "source_category": "AWS",
        "source_url": "https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html",
        "section": "Grant least privilege and require MFA",
        "text": "Grant least privilege: When you create IAM policies, grant only the permissions required to perform a task. Avoid wildcard (*) actions or resources in production policies. Require multi-factor authentication (MFA) for all IAM users and privileged roles, and use temporary credentials via IAM roles instead of long-term access keys.",
    },
    {
        "chunk_id": "AWS-EC2-SG-0001",
        "document_id": "AWS-EC2-SG",
        "document_title": "Security groups for your VPC - Amazon Virtual Private Cloud",
        "source_category": "AWS",
        "source_url": "https://docs.aws.amazon.com/vpc/latest/userguide/vpc-security-groups.html",
        "section": "Security group rules",
        "text": "Security groups act as a virtual firewall for your EC2 instances to control inbound and outbound traffic. Restrict inbound rules to specific trusted IP ranges rather than 0.0.0.0/0 or ::/0, especially for administrative ports such as SSH (22) and RDP (3389). Security groups are stateful: return traffic is automatically allowed.",
    },
    {
        "chunk_id": "AWS-RDS-SEC-0001",
        "document_id": "AWS-RDS-SEC",
        "document_title": "Security in Amazon RDS - Amazon Relational Database Service",
        "source_category": "AWS",
        "source_url": "https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/UsingWithRDS.html",
        "section": "Network isolation and encryption",
        "text": "Disable PubliclyAccessible on Amazon RDS DB instances so databases are not assigned a public IP address and cannot be reached from the public internet. Enable encryption at rest using AWS KMS and enforce SSL/TLS for connections in transit.",
    },
    {
        "chunk_id": "AWS-LAMBDA-PERM-0001",
        "document_id": "AWS-LAMBDA-PERM",
        "document_title": "Security in AWS Lambda - AWS Lambda",
        "source_category": "AWS",
        "source_url": "https://docs.aws.amazon.com/lambda/latest/dg/lambda-security.html",
        "section": "Execution role and resource-based policies",
        "text": "Each AWS Lambda function should have a dedicated IAM execution role with least-privilege permissions. Restrict resource-based policies so only authorized AWS services, accounts, or principals can invoke the function, avoiding wildcard Principal: '*' without restrictive Condition keys.",
    },
    {
        "chunk_id": "AWS-CLOUDTRAIL-MON-0001",
        "document_id": "AWS-CLOUDTRAIL-MON",
        "document_title": "Security best practices in AWS CloudTrail",
        "source_category": "AWS",
        "source_url": "https://docs.aws.amazon.com/awscloudtrail/latest/userguide/best-practices-security.html",
        "section": "Multi-region trails and log file validation",
        "text": "Enable AWS CloudTrail across all AWS Regions with log file integrity validation enabled. Management events record control-plane operations, while data events (such as S3 object-level GetObject/PutObject) must be explicitly enabled if object-level audit visibility is required.",
    },
    {
        "chunk_id": "OWASP-API-TOP10-0002",
        "document_id": "OWASP-API-TOP10",
        "document_title": "OWASP API Security Top 10 2023",
        "source_category": "OWASP",
        "source_url": "https://owasp.org/API-Security/editions/2023/en/0x11-t10/",
        "section": "API1-API5 Authorization and Authentication",
        "text": "API1:2023 Broken Object Level Authorization (BOLA) occurs when endpoints fail to validate that the authenticated user is authorized to access the requested object ID. API2:2023 Broken Authentication allows attackers to compromise tokens or credentials. API5:2023 Broken Function Level Authorization exposes administrative or privileged endpoints without role checks.",
    },
    {
        "chunk_id": "OWASP-API-TOP10-0003",
        "document_id": "OWASP-API-TOP10",
        "document_title": "OWASP API Security Top 10 2023",
        "source_category": "OWASP",
        "source_url": "https://owasp.org/API-Security/editions/2023/en/0x11-t10/",
        "section": "API4 Resource Consumption and API8 Misconfiguration",
        "text": "API4:2023 Unrestricted Resource Consumption occurs when APIs lack rate limiting, pagination, or payload size limits; HTTP 429 Too Many Requests indicates active throttling. API8:2023 Security Misconfiguration covers overly permissive CORS, verbose error messages, and missing TLS.",
    },
    {
        "chunk_id": "NIST-CSF-20-0001",
        "document_id": "NIST-CSF-20",
        "document_title": "NIST Cybersecurity Framework (CSF) 2.0",
        "source_category": "NIST",
        "source_url": "https://nvlpubs.nist.gov/nistpubs/CSWP/NIST.CSWP.29.pdf",
        "section": "Protect and Detect Functions",
        "text": "NIST CSF 2.0 Protect (PR.AA) requires identity management, authentication, and least-privilege access control. Detect (DE.CM) requires continuous monitoring of networks, identities, and logs to identify anomalous activity before concluding whether an incident occurred.",
    },
]

# Copy baseline chunks
baseline_count = 0
for p in sorted(glob.glob(str(ROOT / "knowledge_base/processed/*.jsonl"))):
    out_p = PROC_V2 / Path(p).name
    with open(p) as fin, open(out_p, "w") as fout:
        for line in fin:
            fout.write(line)
            baseline_count += 1

# Append new authoritative chunks
with open(PROC_V2 / "expanded_authoritative_chunks.jsonl", "w") as fout:
    for d in NEW_DOCS:
        h = hashlib.sha256(d["text"].encode()).hexdigest()
        rec = {
            "text": d["text"],
            "metadata": {
                "chunk_id": d["chunk_id"],
                "document_id": d["document_id"],
                "document_title": d["document_title"],
                "filename": f"{d['document_id'].lower()}.md",
                "source_category": d["source_category"],
                "threat_category": d["source_category"],
                "source_url": d["source_url"],
                "section": d["section"],
                "chunk_index": 1,
                "char_count": len(d["text"]),
            },
        }
        fout.write(json.dumps(rec) + "\n")

print(f"KB v2 built: {baseline_count} baseline + {len(NEW_DOCS)} new = {baseline_count + len(NEW_DOCS)} total chunks")
