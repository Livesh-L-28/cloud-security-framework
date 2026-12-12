"""Materialize offline oracle fixtures before verifier execution."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).parent
cases = []
controls = (
    "public_access", "encrypted", "mfa_enabled", "audit_logging",
    "versioning", "backup_enabled", "tls_required", "anonymous_access",
    "rotation_enabled", "network_isolated",
)
for index, field in enumerate(controls):
    for observed in (True, False):
        value = str(observed).lower()
        for style in ("equals", "is"):
            claim = f"{field} {'=' if style == 'equals' else 'is'} {value}"
            cases.append(dict(expected="SUPPORTED", claim=claim, evidence={field: observed}))
        for asserted in ("revoked", "confirmed"):
            cases.append(dict(expected="UNSUPPORTED", claim=f"{field} {asserted} a compromise",
                              evidence={field: observed}))
        for suffix in ("", "."):
            cases.append(dict(expected="INSUFFICIENT_EVIDENCE", claim=f"{field} is {value}{suffix}",
                              evidence={}))
        opposite = str(not observed).lower()
        cases.append(dict(expected="CONTRADICTED", claim=f"{field} is {opposite}", evidence={field: observed}))
        if index < 5:
            cases.append(dict(expected="CONTRADICTED", claim=f"{field} = {opposite}", evidence={field: observed}))
        cases.append(dict(expected="IRRELEVANT_CITATION", claim=f"{field} is {value}", evidence={},
                          passage="Inventory reference identifies an archival retention register."))
for i, item in enumerate(cases, start=1):
    item["id"] = f"claim-{i:03}"
path = ROOT / "claim_evidence.jsonl"
path.write_text("".join(json.dumps(row, sort_keys=True) + "\n" for row in cases))
(ROOT / "claim_evidence.sha256").write_text(hashlib.sha256(path.read_bytes()).hexdigest() + "\n")
