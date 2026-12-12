"""Local Ollama HTTP client for LLM inference."""

from __future__ import annotations

import os
from typing import Any

import httpx
from dotenv import load_dotenv

load_dotenv()


class OllamaClientError(Exception):
    """Base exception for Ollama client failures."""


class OllamaConnectionError(OllamaClientError):
    """Raised when the local Ollama service cannot be reached."""


class OllamaModelNotFoundError(OllamaClientError):
    """Raised when the requested model is not available in Ollama."""


class OllamaEmptyResponseError(OllamaClientError):
    """Raised when Ollama returns an empty or missing response."""


class OllamaClient:
    """Lightweight client for the local Ollama REST API."""

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        timeout: float | None = None,
    ) -> None:
        self.base_url = (base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")).rstrip("/")
        self.model = model or os.getenv("OLLAMA_MODEL", "llama3.2:3b")
        env_timeout = os.getenv("OLLAMA_TIMEOUT_SECONDS", "60")
        self.timeout = float(timeout if timeout is not None else env_timeout)

    def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        json_mode: bool = True,
        json_schema: dict[str, Any] | None = None,
        options: dict[str, Any] | None = None,
    ) -> str:
        """Send a generation request to Ollama and return the raw text response."""
        payload: dict[str, Any] = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
        }
        if options is not None:
            payload["options"] = options
        if system_prompt:
            payload["system"] = system_prompt
        if json_schema is not None:
            payload["format"] = json_schema
        elif json_mode:
            payload["format"] = "json"

        url = f"{self.base_url}/api/generate"

        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(url, json=payload)
        except (httpx.ConnectError, httpx.TimeoutException, httpx.NetworkError) as exc:
            raise OllamaConnectionError(
                f"Failed to connect to Ollama at {self.base_url}: {exc}"
            ) from exc
        except httpx.HTTPError as exc:
            raise OllamaClientError(f"HTTP error while calling Ollama: {exc}") from exc

        if response.status_code == 404:
            raise OllamaModelNotFoundError(
                f"Model '{self.model}' was not found in Ollama at {self.base_url}."
            )

        if response.status_code >= 400:
            detail = response.text
            if "not found" in detail.lower():
                raise OllamaModelNotFoundError(
                    f"Model '{self.model}' was not found in Ollama: {detail}"
                )
            raise OllamaClientError(
                f"Ollama returned HTTP {response.status_code}: {detail}"
            )

        try:
            data = response.json()
        except ValueError as exc:
            raise OllamaClientError(f"Ollama returned non-JSON HTTP body: {exc}") from exc

        if isinstance(data, dict) and data.get("error"):
            error_msg = str(data["error"])
            if "not found" in error_msg.lower():
                raise OllamaModelNotFoundError(
                    f"Model '{self.model}' was not found in Ollama: {error_msg}"
                )
            raise OllamaClientError(f"Ollama error: {error_msg}")

        text = data.get("response", "") if isinstance(data, dict) else ""
        if not isinstance(text, str) or not text.strip():
            raise OllamaEmptyResponseError(
                f"Ollama returned an empty response for model '{self.model}'."
            )

        return text.strip()
