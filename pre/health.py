"""Health report for ``GET /v1/health``.

The engine is ready when the runtime answers and the installed model is the pinned one;
the report then carries the runtime fingerprint and the GPU share of the loaded model
(US-PRE-E00-S07; below 1.0 the model spilled to CPU, which leaves the GPU reproducibility
envelope, environment.md).
"""

from typing import Any

from pre.config import Settings
from pre.llm.backend import LlmBackend
from pre.llm.integrity import fingerprint
from pre.llm.prompts import load_prompts


def health(settings: Settings, backend: LlmBackend) -> dict[str, Any]:
    """Return the engine status.

    Does: loads the versioned prompt, verifies the pinned model, builds the same fingerprint
    as a refine run (prompt version and locked seed included) and reads the GPU share
    (three backend calls).
    Returns: ``{"status": "ok", "fingerprint": {model_name, model_sha256, quantization,
    runtime, runtime_version, prompt_version, seed}, "gpu_offload": 0.0-1.0 or None}``
    (``None`` until the model is loaded by a first request).
    Fails with: MODEL_INCOMPATIBLE (Ollama down, model missing, digest not pinned or
    different), LLM_TIMEOUT, INVALID_INPUT (prompt file edited without a new hash).
    """
    return {
        "status": "ok",
        "fingerprint": fingerprint(
            settings.model,
            backend,
            prompt_version=load_prompts(settings.prompts_path).version,
            seed=settings.inference.seed,
        ).model_dump(),
        "gpu_offload": backend.gpu_offload(settings.model.name),
    }
