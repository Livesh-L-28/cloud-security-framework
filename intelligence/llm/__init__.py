"""Local LLM security analyst package."""

from intelligence.llm.llm_service import LLMServiceError, analyze_finding
from intelligence.llm.ollama_client import (
    OllamaClient,
    OllamaClientError,
    OllamaConnectionError,
    OllamaEmptyResponseError,
    OllamaModelNotFoundError,
)
from intelligence.llm.response_schema import (
    FindingInput,
    FindingSource,
    SecurityAnalysis,
    SeverityLevel,
)

__all__ = [
    "FindingInput",
    "FindingSource",
    "LLMServiceError",
    "OllamaClient",
    "OllamaClientError",
    "OllamaConnectionError",
    "OllamaEmptyResponseError",
    "OllamaModelNotFoundError",
    "SecurityAnalysis",
    "SeverityLevel",
    "analyze_finding",
]
