"""LLM service for analyzing security findings with bounded retries."""

from __future__ import annotations

import json
import re

from pydantic import ValidationError

from intelligence.llm.ollama_client import OllamaClient, OllamaClientError
from intelligence.llm.prompts import SYSTEM_PROMPT, build_finding_prompt
from intelligence.llm.response_schema import FindingInput, SecurityAnalysis


class LLMServiceError(Exception):
    """Raised when the LLM service cannot produce a valid SecurityAnalysis."""


def _extract_json_object(raw_text: str) -> str:
    """Strip optional markdown code fences around a JSON response."""
    cleaned = raw_text.strip()
    fence_match = re.match(r"^```(?:json)?\s*\n?(.*?)\n?```$", cleaned, re.DOTALL | re.IGNORECASE)
    if fence_match:
        return fence_match.group(1).strip()
    return cleaned


def analyze_finding(
    finding: FindingInput,
    client: OllamaClient | None = None,
    max_retries: int = 1,
) -> SecurityAnalysis:
    """Validate a finding, query the local Ollama model, and return a validated SecurityAnalysis."""
    if not isinstance(finding, FindingInput):
        finding = FindingInput.model_validate(finding)

    if max_retries < 0:
        raise ValueError("max_retries must be >= 0")

    llm_client = client or OllamaClient()
    prompt = build_finding_prompt(finding)

    last_error: Exception | None = None
    attempts = 1 + max_retries

    for _ in range(attempts):
        try:
            raw_output = llm_client.generate(
                prompt=prompt,
                system_prompt=SYSTEM_PROMPT,
                json_mode=True,
            )
        except OllamaClientError as exc:
            raise LLMServiceError(f"Ollama request failed: {exc}") from exc

        json_text = _extract_json_object(raw_output)
        try:
            parsed = json.loads(json_text)
        except json.JSONDecodeError as exc:
            last_error = LLMServiceError(f"Model returned malformed JSON: {exc}")
            continue

        try:
            analysis = SecurityAnalysis.model_validate(parsed)
        except ValidationError as exc:
            last_error = LLMServiceError(f"Model output failed schema validation: {exc}")
            continue

        if analysis.finding_id != finding.finding_id:
            last_error = LLMServiceError(
                f"Finding ID mismatch: expected '{finding.finding_id}', got '{analysis.finding_id}'."
            )
            continue

        return analysis

    assert last_error is not None
    raise last_error
