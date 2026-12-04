"""The seam between the engine and the language model.

``LlmBackend`` is the protocol every step depends on. ``OllamaBackend`` talks to the local
Ollama server over its HTTP API with the standard library (no client package, Q-14);
``FakeBackend`` returns scripted replies for tests.

Ollama details: ``POST /api/chat`` with ``stream: false`` and ``think: false`` (qwen3 would
otherwise emit reasoning text); ``format: "json"`` until US-PRE-E00-S06 passes the full
schema. A refused connection means the server is not running -> MODEL_INCOMPATIBLE; a
socket timeout -> LLM_TIMEOUT. ``GET /api/version`` gives the runtime version and
``GET /api/tags`` the installed models with their sha256 ``digest`` and
``details.quantization_level`` (used by the integrity check, US-PRE-E00-S07); ``GET /api/ps``
lists loaded models with ``size`` and ``size_vram`` (share of the model on the GPU, for health).
"""

# >>> STORY-GUIDE  US-PRE-E00-S06 - Grammar-constrained decoding
# Purpose:       Pass the grammar to the sampler on every call.
# Build:         OllamaBackend.generate sends the JSON schema as 'format' on every /api/chat call.
# Contract:      schema is required for OllamaBackend.generate (None -> error).
# Pattern:       Adapter detail.
# Collaborates:  llm/grammar.py.
# Tests:         tests/llm/test_grammar.py
# Assumptions:   A-6.
# <<< STORY-GUIDE

# >>> STORY-GUIDE  US-PRE-E00-S08 - Inference configuration lock
# Purpose:       Apply the locked parameters when loading and sampling.
# Build:         Send 'options' and 'think' only from InferenceLock.as_ollama_options(); stream=false.
# Contract:      no other code passes sampler arguments.
# Pattern:       Adapter detail.
# Collaborates:  config.py.
# Tests:         tests/test_repeatability.py
# Assumptions:   A-8.
# <<< STORY-GUIDE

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
    def generate(self, system: str, user: str) -> str: ...

    def runtime_version(self) -> str: ...

    def model_info(self, name: str) -> ModelInfo | None: ...

    def gpu_offload(self, name: str) -> float | None: ...


class FakeBackend:
    """Test backend that returns scripted replies in order and records each call.

    ``models`` maps a model tag to the ``ModelInfo`` the fake runtime reports for it;
    ``offload`` is the GPU share reported for any model (``None`` = not loaded).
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

    def generate(self, system: str, user: str) -> str:
        """Return the next scripted reply; fails with LLM_OUTPUT_INVALID when none is left."""
        self.calls.append((system, user))
        if not self.replies:
            raise PreError(LLM_OUTPUT_INVALID, "fake backend has no reply left")
        return self.replies.pop(0)

    def runtime_version(self) -> str:
        return self.version

    def model_info(self, name: str) -> ModelInfo | None:
        return self.models.get(name)

    def gpu_offload(self, name: str) -> float | None:
        return self.offload


class OllamaBackend:
    """Backend for a local Ollama server.

    State: base URL, model tag and timeout from ``Settings``.
    Use: one instance per service; calls are synchronous.
    """

    def __init__(self, settings: Settings) -> None:
        self.base_url = settings.ollama.base_url.rstrip("/")
        self.timeout_s = settings.ollama.timeout_s
        self.model = settings.model.name

    def generate(self, system: str, user: str) -> str:
        """Ask the model for one JSON reply.

        Does: one non-streaming ``POST /api/chat`` call.
        Takes: system prompt and user message.
        Returns: the assistant message content (raw text, expected to be JSON).
        Fails with: MODEL_INCOMPATIBLE (server down or model missing), LLM_TIMEOUT.
        """
        body = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "stream": False,
            "think": False,
            "format": "json",
        }
        reply = self._request("POST", "/api/chat", body)
        return str(reply.get("message", {}).get("content", ""))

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
