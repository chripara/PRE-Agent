"""Model integrity check and runtime fingerprint (US-PRE-E00-S07).

The engine only runs the exact model bytes that were pinned. Ollama stores each model as
content-addressed blobs and reports a sha256 ``digest`` per tag, so the pinned value in
``config/pre.yaml`` (``model.digest``) is compared with what Ollama reports; there is no
GGUF file or ``.sha256`` sidecar to hash (story-breakdown, Q-23).

How it works:
1. ``verify_model`` fails closed: no pinned digest, model not pulled, or a different digest
   -> ``MODEL_INCOMPATIBLE`` with the expected and actual values in ``details``.
2. ``fingerprint`` verifies first, then adds quantization and runtime version.
Called by ``pipeline.run`` (before any generation) and ``health``.
"""

from pre.config import ModelSettings
from pre.constants import MODEL_INCOMPATIBLE
from pre.errors import PreError
from pre.llm.backend import LlmBackend, ModelInfo
from pre.schema import Fingerprint

RUNTIME = "ollama"


def _normalise(digest: str) -> str:
    return digest.lower().removeprefix("sha256:")


def verify_model(model: ModelSettings, backend: LlmBackend) -> ModelInfo:
    """Check that the installed model is the pinned one.

    Does: one ``model_info`` call to the backend.
    Takes: the configured model (tag and pinned digest) and the backend.
    Returns: the ``ModelInfo`` reported by the runtime.
    Fails with: ``MODEL_INCOMPATIBLE`` when no digest is pinned, the model is not pulled, or
    the digests differ (``details``: model, expected, actual). A ``sha256:`` prefix and
    letter case are ignored.
    """
    if not model.digest:
        raise PreError(
            MODEL_INCOMPATIBLE,
            "no expected model digest configured",
            {"model": model.name, "expected": None, "actual": None},
        )
    info = backend.model_info(model.name)
    if info is None:
        raise PreError(
            MODEL_INCOMPATIBLE,
            "model is not installed in the runtime",
            {"model": model.name, "expected": model.digest, "actual": None},
        )
    if _normalise(info.digest) != _normalise(model.digest):
        raise PreError(
            MODEL_INCOMPATIBLE,
            "model digest does not match the pinned value",
            {"model": model.name, "expected": model.digest, "actual": info.digest},
        )
    return info


def fingerprint(
    model: ModelSettings,
    backend: LlmBackend,
    prompt_version: str | None = None,
    seed: int | None = None,
) -> Fingerprint:
    """Verify the model and return the runtime fingerprint.

    Does: ``verify_model`` and one ``runtime_version`` call.
    Takes: the configured model, the backend, and the prompt version and seed when known.
    Returns: ``Fingerprint`` with the verified digest, quantization and runtime version.
    Fails with: the errors of ``verify_model`` and of the backend.
    """
    info = verify_model(model, backend)
    return Fingerprint(
        model_name=model.name,
        model_sha256=_normalise(info.digest),
        quantization=info.quantization,
        runtime=RUNTIME,
        runtime_version=backend.runtime_version(),
        prompt_version=prompt_version,
        seed=seed,
    )
