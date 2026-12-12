"""Reuse the frozen audit inputs while storing fresh runs separately."""
import tempfile
from pathlib import Path

from evaluation.production_audit.runners import live

live.AUDIT = Path(__file__).resolve().parent
for child in ("raw_responses", "agent_traces"):
    (live.AUDIT / child).mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(prefix="aegis-remediation-") as directory:
    live.main(directory)
