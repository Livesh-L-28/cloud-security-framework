"""Conservative text cleaner that preserves security terminology and code."""

from __future__ import annotations

import re

_PAGE_ARTIFACT_RE = re.compile(
    r"^\s*(?:page\s+\d+(?:\s+of\s+\d+)?|\d+\s*/\s*\d+)\s*$",
    re.IGNORECASE,
)


def clean_text(text: str) -> str:
    """Normalize whitespace and remove obvious page artifacts without altering technical content."""
    if not text:
        return ""

    normalized = text.replace("\r\n", "\n").replace("\r", "\n")

    cleaned_lines: list[str] = []
    for line in normalized.split("\n"):
        if _PAGE_ARTIFACT_RE.match(line):
            continue
        cleaned_lines.append(line.rstrip())

    joined = "\n".join(cleaned_lines)
    joined = re.sub(r"\n{3,}", "\n\n", joined)
    return joined.strip()
