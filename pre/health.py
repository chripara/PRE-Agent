"""Health report for ``GET /v1/health``.

The engine is ready when the runtime answers and the installed model is the pinned one;
the report then carries the runtime fingerprint and the GPU share of the loaded model
(US-PRE-E00-S07; below 1.0 the model spilled to CPU, which leaves the GPU reproducibility
envelope, environment.md) and the envelope key of this machine (US-PRE-E11-S03, ``None`` when
``hardware_class`` is not configured). Each configured higher tier (US-PRE-E13-S06) is checked
too and reported under ``tiers``; a tier that fails its check is reported with its error and
does not make the engine unhealthy, because requests that stay on Tier 0 still work.
"""

from typing import Any

from pre.config import Settings
from pre.errors import PreError
from pre.eval.envelope import envelope_key
from pre.llm.backend import LlmBackend
from pre.llm.integrity import fingerprint
from pre.llm.prompts import load_prompts


def health(settings: Settings, backend: LlmBackend) -> dict[str, Any]:
    """Return the engine status.

    Does: loads the versioned prompt, verifies the pinned model, builds the same fingerprint
    as a refine run (prompt version and locked seed included) and reads the GPU share
    (three backend calls).
    Returns: ``{"status": "ok", "fingerprint": {model_name, model_sha256, quantization,
    runtime, runtime_version, prompt_version, seed}, "gpu_offload": 0.0-1.0 or None,
    "envelope_key": str or None, "tiers": {"1": {"fingerprint": {...}} or {"error": {code,
    message, details}}, ...}}`` (``tiers`` has one entry per configured tier above 0;
    ``gpu_offload`` is ``None`` until the model is loaded by a
    first request; ``envelope_key`` is ``None`` without a configured ``hardware_class``).
    Fails with: MODEL_INCOMPATIBLE (Ollama down, model missing, digest not pinned or
    different), LLM_TIMEOUT, INVALID_INPUT (prompt file edited without a new hash).
    """
    runtime = fingerprint(
        settings.model,
        backend,
        prompt_version=load_prompts(settings.prompts_path).version,
        seed=settings.inference.seed,
    )
    tiers: dict[str, Any] = {}
    for tier in settings.available_tiers()[1:]:
        try:
            tier_runtime = fingerprint(
                settings.model_for(tier),
                backend,
                prompt_version=runtime.prompt_version,
                seed=settings.inference.seed,
            )
            tiers[str(tier)] = {"fingerprint": tier_runtime.model_dump()}
        except PreError as exc:
            tiers[str(tier)] = {"error": exc.to_dict()}
    return {
        "status": "ok",
        "fingerprint": runtime.model_dump(),
        "gpu_offload": backend.gpu_offload(settings.model.name),
        "envelope_key": envelope_key(runtime, settings.inference, settings.hardware_class),
        "tiers": tiers,
    }
