"""The seam between the engine and the language model.

``LlmBackend`` is the protocol every step depends on. ``OllamaBackend`` talks to the local
Ollama server over its HTTP API with the standard library (no client package, Q-14);
``FakeBackend`` returns scripted replies for tests.

Ollama details: ``POST /api/chat`` with ``stream: false``; ``think`` and ``options`` come
only from the inference lock (US-PRE-E00-S08; ``think: false`` stops qwen3 emitting reasoning
text); ``format`` is the JSON schema of the reply, sent on every call so Ollama constrains
decoding to it (US-PRE-E00-S06). A refused connection means the server is not running ->
MODEL_INCOMPATIBLE; a socket timeout -> LLM_TIMEOUT.
``GET /api/version`` gives the runtime version, ``GET /api/tags`` the installed models with
their sha256 ``digest`` and ``details.quantization_level`` (integrity check, US-PRE-E00-S07),
and ``GET /api/ps`` the loaded models with ``size`` and ``size_vram`` (GPU share, for health).
Model per call (US-PRE-E13-S06): ``generate`` and ``count_tokens`` take an optional ``model`` tag,
so the pipeline can run the tier it chose; ``None`` means the Tier 0 model (``settings.model``).
Token counting (US-PRE-E00-S09, Q-24): Ollama has no tokenize endpoint, so ``count_tokens``
makes a dry ``/api/chat`` call with ``num_predict: 0`` and reads ``prompt_eval_count``.
"""

import json
import socket
import urllib.error
import urllib.request
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any, Protocol

from pre.config import Settings
from pre.constants import LLM_OUTPUT_INVALID, LLM_TIMEOUT, MODEL_INCOMPATIBLE
from pre.errors import PreError


@dataclass(frozen=True)
class ModelInfo:
    """What the runtime reports about an installed model."""

    digest: str
    quantization: str


class LlmBackend(Protocol):
    def generate(
        self, system: str, user: str, schema: Mapping[str, Any], model: str | None = None
    ) -> str: ...

    def count_tokens(self, system: str, user: str, model: str | None = None) -> int: ...

    def runtime_version(self) -> str: ...

    def model_info(self, name: str) -> ModelInfo | None: ...

    def gpu_offload(self, name: str) -> float | None: ...


class FakeBackend:
    """Test backend that returns scripted replies in order and records each call.

    ``models`` maps a model tag to the ``ModelInfo`` the fake runtime reports for it;
    ``offload`` is the GPU share reported for any model (``None`` = not loaded).
    ``calls`` records (system, user) per call, ``schemas`` the decoding schema of each call and
    ``used_models`` the model tag each generation asked for (``None`` = Tier 0 default).
    """

    def __init__(
        self,
        replies: Iterable[str],
        version: str = "fake-1",
        models: Mapping[str, ModelInfo] | None = None,
        offload: float | None = None,
    ) -> None:
        self.replies = list(replies)
        self.version = version
        self.models = dict(models or {})
        self.offload = offload
        self.calls: list[tuple[str, str]] = []
        self.schemas: list[Mapping[str, Any]] = []
        self.used_models: list[str | None] = []

    def generate(
        self, system: str, user: str, schema: Mapping[str, Any], model: str | None = None
    ) -> str:
        """Return the next scripted reply; fails with LLM_OUTPUT_INVALID when none is left.

        The fake does not decode, so it cannot enforce ``schema``; it only records it.
        """
        self.calls.append((system, user))
        self.schemas.append(schema)
        self.used_models.append(model)
        if not self.replies:
            raise PreError(LLM_OUTPUT_INVALID, "fake backend has no reply left")
        return self.replies.pop(0)

    def count_tokens(self, system: str, user: str, model: str | None = None) -> int:
        """Count words of system prompt and user message (a stand-in for a tokenizer, A-9)."""
        return len(system.split()) + len(user.split())

    def runtime_version(self) -> str:
        return self.version

    def model_info(self, name: str) -> ModelInfo | None:
        return self.models.get(name)

    def gpu_offload(self, name: str) -> float | None:
        return self.offload


class OllamaBackend:
    """Backend for a local Ollama server.

    State: base URL, model tag, timeout and the inference lock from ``Settings``.
    Use: one instance per service; calls are synchronous.
    """

    def __init__(self, settings: Settings) -> None:
        self.base_url = settings.ollama.base_url.rstrip("/")
        self.timeout_s = settings.ollama.timeout_s
        self.model = settings.model.name
        self.lock = settings.inference

    def generate(
        self, system: str, user: str, schema: Mapping[str, Any], model: str | None = None
    ) -> str:
        """Ask the model for one JSON reply constrained to ``schema``.

        Does: one non-streaming ``POST /api/chat`` call with the locked options and the schema
        as ``format`` (Ollama turns it into a decoding grammar).
        Takes: system prompt, user message, the JSON schema of the reply (required) and the
        model tag (``None`` = the configured Tier 0 model).
        Returns: the assistant message content (raw text, JSON of the schema's shape).
        Fails with: MODEL_INCOMPATIBLE (server down or model missing), LLM_TIMEOUT;
        ``ValueError`` for an empty schema (a programming error: decoding would be
        unconstrained).
        """
        if not schema:
            raise ValueError("generation needs a decoding schema")
        body = {
            "model": model or self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "stream": False,
            "think": self.lock.think,
            "format": dict(schema),
            "options": self.lock.as_ollama_options(),
        }
        reply = self._request("POST", "/api/chat", body)
        return str(reply.get("message", {}).get("content", ""))

    def count_tokens(self, system: str, user: str, model: str | None = None) -> int:
        """Count the prompt tokens of a chat exactly as the model sees them (template included).

        Does: one dry ``POST /api/chat`` with the locked options and ``num_predict: 0``, so the
        prompt is evaluated but nothing is generated.
        Takes: system prompt, user message and the model tag (``None`` = Tier 0 model); each
        model has its own tokenizer, so the count is for the model that will generate.
        Returns: ``prompt_eval_count`` from the reply.
        Fails with: MODEL_INCOMPATIBLE (server down, or no count in the reply), LLM_TIMEOUT.
        """
        body = {
            "model": model or self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "stream": False,
            "think": self.lock.think,
            "options": {**self.lock.as_ollama_options(), "num_predict": 0},
        }
        reply = self._request("POST", "/api/chat", body)
        if "prompt_eval_count" not in reply:
            raise PreError(MODEL_INCOMPATIBLE, "Ollama did not report prompt_eval_count")
        return int(reply["prompt_eval_count"])

    def runtime_version(self) -> str:
        """Return the Ollama server version (``GET /api/version``)."""
        return str(self._request("GET", "/api/version").get("version", ""))

    def model_info(self, name: str) -> ModelInfo | None:
        """Describe an installed model.

        Does: one ``GET /api/tags`` call and looks up the entry whose ``name`` or ``model`` is
        the tag.
        Takes: the Ollama tag, e.g. ``qwen3:14b``.
        Returns: ``ModelInfo(digest, quantization)``; ``None`` when the model is not pulled.
        Fails with: MODEL_INCOMPATIBLE (server down), LLM_TIMEOUT.
        """
        for entry in self._request("GET", "/api/tags").get("models", []):
            if name in (entry.get("name"), entry.get("model")):
                details = entry.get("details") or {}
                return ModelInfo(
                    digest=str(entry.get("digest", "")),
                    quantization=str(details.get("quantization_level", "")),
                )
        return None

    def gpu_offload(self, name: str) -> float | None:
        """Share of the loaded model that sits in GPU memory.

        Does: one ``GET /api/ps`` call.
        Takes: the Ollama tag.
        Returns: ``size_vram / size`` rounded to 2 decimals (1.0 = fully on the GPU); ``None``
        when the model is not loaded (Ollama loads it on the first request).
        Fails with: MODEL_INCOMPATIBLE (server down), LLM_TIMEOUT.
        """
        for entry in self._request("GET", "/api/ps").get("models", []):
            if name in (entry.get("name"), entry.get("model")) and entry.get("size"):
                return round(float(entry.get("size_vram", 0)) / float(entry["size"]), 2)
        return None

    def _request(
        self, method: str, path: str, body: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        data = json.dumps(body).encode("utf-8") if body is not None else None
        request = urllib.request.Request(
            self.base_url + path,
            data=data,
            method=method,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_s) as response:
                return dict(json.loads(response.read().decode("utf-8")))
        except TimeoutError as exc:
            raise PreError(
                LLM_TIMEOUT, "Ollama did not answer in time", {"timeout_s": self.timeout_s}
            ) from exc
        except urllib.error.HTTPError as exc:
            raise PreError(
                MODEL_INCOMPATIBLE, f"Ollama returned HTTP {exc.code}", {"path": path}
            ) from exc
        except urllib.error.URLError as exc:
            if isinstance(exc.reason, socket.timeout | TimeoutError):
                raise PreError(
                    LLM_TIMEOUT, "Ollama did not answer in time", {"timeout_s": self.timeout_s}
                ) from exc
            raise PreError(
                MODEL_INCOMPATIBLE, "Ollama is not reachable", {"base_url": self.base_url}
            ) from exc
