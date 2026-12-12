# Knowledge-base coverage audit

**FAIL** for complete AWS, API security and governance coverage. Aliases expand to full identifiers in `runners/retrieval.py` and `retrieval_results/corpus.json`.

| Topic | Coverage | Local evidence |
|---|---|---|
| S3 public access | STRONG | B02–B17, P04–P05, K02 |
| S3 encryption | PARTIAL | S02, P02, P07–P08. Specific S3 encryption guidance, limited coverage of key policy and cross-service encryption |
| IAM least privilege | PARTIAL | K02, P06–P07. S3 and roles only |
| IAM excessive permissions | PARTIAL | K02, B15, P06–P07. S3 grants and Access Analyzer |
| IAM MFA | PARTIAL | S3-oriented data protection or role context in P06–P08. No dedicated IAM MFA decision guide |
| EC2 exposure | MISSING | No EC2 exposure document |
| Security group configuration | MISSING | No security group rules or reachability guide |
| RDS publicly accessible | MISSING | No RDS document |
| RDS encryption | MISSING | No RDS document |
| VPC security | PARTIAL | K03 links to VPC endpoint policy guidance |
| Lambda permissions | MISSING | No execution or resource policy guide |
| Logging and monitoring | PARTIAL | P09–P14, S04. S3-focused |
| CloudTrail | PARTIAL | P08–P10, S04. S3 event focus |
| Credential management | PARTIAL | P06–P07, S04. AWS role and temporary credentials references |
| Broken Object Level Authorization | PARTIAL | O01 category title only |
| Broken authentication | PARTIAL | O01 category title only |
| Broken Object Property Level Authorization | PARTIAL | O01 category title only |
| Unrestricted resource consumption | PARTIAL | O01 category title only |
| Broken Function Level Authorization | PARTIAL | O01 category title only |
| Sensitive business flow abuse | PARTIAL | O01 category title only |
| Server-Side Request Forgery | PARTIAL | O01 category title only |
| API security misconfiguration | PARTIAL | O01 category title only |
| Improper inventory management | PARTIAL | O01 category title only |
| Unsafe API consumption | PARTIAL | O01 category title only |
| Governance access control | PARTIAL | S04, K02, P04–P07. S3-centric |
| Incident response | MISSING | N02 and N04 point to framework resources but supply no procedure |
| Risk management | PARTIAL | N02, N04–N07. Framework landing page and references |
| Auditability | PARTIAL | P08–P10. AWS S3 monitoring and evidence retention |
| Human approval | MISSING | No procedure in indexed passages |
| Data protection | PARTIAL | S02, S04, P02, P08. S3-focused |
| Governance least privilege | PARTIAL | K02, P06–P07. S3 permissions and role use |

A title or navigation link earns PARTIAL only when it helps identify the intended primary source. It does not substantiate a detailed recommendation. No OUTDATED determination was made without date/version evidence.
