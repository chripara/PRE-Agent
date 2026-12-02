"""The seam between the engine and the language model.

``LlmBackend`` is the protocol every step depends on. ``OllamaBackend`` talks to the local
Ollama server over its HTTP API with the standard library (no client package, Q-14);
``FakeBackend`` returns scripted replies for tests.

Ollama details: ``POST /api/chat`` with ``stream: false`` and ``think: false`` (qwen3 would
otherwise emit reasoning text); ``format: "json"`` until US-PRE-E00-S06 passes the full
schema. A refused connection means the server is not running -> MODEL_INCOMPATIBLE; a
socket timeout -> LLM_TIMEOUT. ``GET /api/version`` is used by the health check.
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
from collections.abc import Iterable
from typing import Any, Protocol

from pre.config import Settings
from pre.constants import LLM_OUTPUT_INVALID, LLM_TIMEOUT, MODEL_INCOMPATIBLE
from pre.errors import PreError


class LlmBackend(Protocol):
    def generate(self, system: str, user: str) -> str: ...

    def runtime_version(self) -> str: ...


class FakeBackend:
    """Test backend that returns scripted replies in order and records each call."""

    def __init__(self, replies: Iterable[str], version: str = "fake-1") -> None:
        self.replies = list(replies)
        self.version = version
        self.calls: list[tuple[str, str]] = []

    def generate(self, system: str, user: str) -> str:
        """Return the next scripted reply; fails with LLM_OUTPUT_INVALID when none is left."""
        self.calls.append((system, user))
        if not self.replies:
            raise PreError(LLM_OUTPUT_INVALID, "fake backend has no reply left")
        return self.replies.pop(0)

    def runtime_version(self) -> str:
        return self.version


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
