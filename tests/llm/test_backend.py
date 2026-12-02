"""Tests for the Ollama backend with a stubbed HTTP layer (US-PRE-BASE-S00)."""

import io
import json
import urllib.error

import pytest

from pre.constants import LLM_TIMEOUT, MODEL_INCOMPATIBLE
from pre.errors import PreError
from pre.llm import backend as backend_module
from pre.llm.backend import OllamaBackend


class Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def stub_urlopen(monkeypatch, reply=None, error=None):
    sent = []

    def fake(request, timeout):
        sent.append((request, timeout))
        if error:
            raise error
        return Response(json.dumps(reply).encode())

    monkeypatch.setattr(backend_module.urllib.request, "urlopen", fake)
    return sent


def test_generate_sends_chat_request_and_returns_content(monkeypatch, settings):
    sent = stub_urlopen(monkeypatch, {"message": {"content": "{}"}})

    assert OllamaBackend(settings).generate("sys", "user") == "{}"

    request, timeout = sent[0]
    body = json.loads(request.data)
    assert request.full_url == "http://127.0.0.1:11434/api/chat"
    assert body["model"] == "qwen3:14b"
    assert (body["stream"], body["think"], body["format"]) == (False, False, "json")
    assert timeout == 5


def test_runtime_version(monkeypatch, settings):
    stub_urlopen(monkeypatch, {"version": "0.40.19"})

    assert OllamaBackend(settings).runtime_version() == "0.40.19"


@pytest.mark.parametrize(
    ("error", "code"),
    [
        (urllib.error.URLError(ConnectionRefusedError()), MODEL_INCOMPATIBLE),
        (urllib.error.URLError(TimeoutError()), LLM_TIMEOUT),
        (TimeoutError(), LLM_TIMEOUT),
    ],
)
def test_transport_errors_mapped(monkeypatch, settings, error, code):
    stub_urlopen(monkeypatch, error=error)

    with pytest.raises(PreError) as caught:
        OllamaBackend(settings).generate("sys", "user")

    assert caught.value.code == code
