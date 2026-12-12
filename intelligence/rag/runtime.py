"""Explicit device selection and process-wide retrieval model initialization."""

import logging
import os
from threading import RLock

MODEL_LOCK = RLock()


def configured_device(env_name: str, requested: str | None) -> str:
    device = requested or os.getenv(env_name, "cpu")
    if device not in {"cpu", "mps"}:
        raise ValueError(f"{env_name} must be cpu or mps.")
    return device


def validate_device(device: str) -> None:
    if device == "mps":
        import torch

        if not torch.backends.mps.is_available():
            raise RuntimeError("Experimental MPS device was selected but is unavailable.")
    logging.getLogger(__name__).info("Retrieval model device: %s", device)
