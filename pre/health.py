"""Health report for ``GET /v1/health``.

Asks the backend for its runtime version: if it answers, the engine is ready. The
fingerprint and GPU offload are added by US-PRE-E00-S07 (guide below).
"""

# >>> STORY-GUIDE  US-PRE-E00-S07 - Model & runtime integrity
# Purpose:       Expose the runtime fingerprint in health.
# Build:         Add fingerprint of the tier-0 model and gpu_offload (from Ollama /api/ps, expect 100% GPU) to the health dict.
# Contract:      health(...)['fingerprint'] = Fingerprint dict.
# Pattern:       Function.
# Collaborates:  llm/integrity.py.
# Tests:         tests/test_health.py::test_health_exposes_fingerprint
# Assumptions:   none.
# <<< STORY-GUIDE

from typing import Any

from pre.config import Settings
from pre.llm.backend import LlmBackend


def health(settings: Settings, backend: LlmBackend) -> dict[str, Any]:
    """Return the engine status.

    Does: one call to the backend's ``runtime_version``.
    Returns: ``{"status": "ok", "model": <tag>, "runtime_version": <version>}``.
    Fails with: the backend's PreError (MODEL_INCOMPATIBLE when Ollama is down, LLM_TIMEOUT).
    """
    return {
        "status": "ok",
        "model": settings.model.name,
        "runtime_version": backend.runtime_version(),
    }
