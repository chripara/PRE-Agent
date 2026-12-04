"""Tests for the Ollama backend with a stubbed HTTP layer (US-PRE-BASE-S00, model_info
US-PRE-E00-S07, decoding schema US-PRE-E00-S06, token count US-PRE-E00-S09, model per call
US-PRE-E13-S06)."""

import io
import json
import urllib.error

import pytest

from pre.constants import LLM_TIMEOUT, MODEL_INCOMPATIBLE
from pre.errors import PreError
from pre.llm import backend as backend_module
from pre.llm.backend import ModelInfo, OllamaBackend
from pre.llm.grammar import build_format

SCHEMA = build_format()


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

    assert OllamaBackend(settings).generate("sys", "user", SCHEMA) == "{}"

    request, timeout = sent[0]
    body = json.loads(request.data)
    assert request.full_url == "http://127.0.0.1:11434/api/chat"
    assert body["model"] == "qwen3:14b"
    assert (body["stream"], body["think"]) == (False, False)
    assert body["format"] == SCHEMA
    assert body["options"] == settings.inference.as_ollama_options()
    assert timeout == 5


def test_runtime_version(monkeypatch, settings):
    stub_urlopen(monkeypatch, {"version": "0.40.19"})

    assert OllamaBackend(settings).runtime_version() == "0.40.19"


TAGS = {
    "models": [
        {"name": "llama3:8b", "model": "llama3:8b", "digest": "c" * 64, "details": {}},
        {
            "name": "qwen3:14b",
            "model": "qwen3:14b",
            "digest": "a" * 64,
            "details": {"quantization_level": "Q4_K_M"},
        },
    ]
}


def test_model_info_reads_digest_and_quantization_from_tags(monkeypatch, settings):
    sent = stub_urlopen(monkeypatch, TAGS)

    info = OllamaBackend(settings).model_info("qwen3:14b")

    assert info == ModelInfo(digest="a" * 64, quantization="Q4_K_M")
    assert sent[0][0].full_url == "http://127.0.0.1:11434/api/tags"


def test_model_info_none_when_model_not_pulled(monkeypatch, settings):
    stub_urlopen(monkeypatch, TAGS)

    assert OllamaBackend(settings).model_info("mistral:7b") is None


def test_gpu_offload_from_ps(monkeypatch, settings):
    ps = {"models": [{"name": "qwen3:14b", "model": "qwen3:14b", "size": 100, "size_vram": 60}]}
    stub_urlopen(monkeypatch, ps)

    assert OllamaBackend(settings).gpu_offload("qwen3:14b") == 0.6


def test_gpu_offload_none_when_model_not_loaded(monkeypatch, settings):
    stub_urlopen(monkeypatch, {"models": []})

    assert OllamaBackend(settings).gpu_offload("qwen3:14b") is None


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
        OllamaBackend(settings).generate("sys", "user", SCHEMA)

    assert caught.value.code == code


def test_generate_refuses_empty_schema(monkeypatch, settings):
    sent = stub_urlopen(monkeypatch, {"message": {"content": "{}"}})

    with pytest.raises(ValueError):
        OllamaBackend(settings).generate("sys", "user", {})

    assert sent == []


def test_count_tokens_dry_call_reads_prompt_eval_count(monkeypatch, settings):
    sent = stub_urlopen(monkeypatch, {"message": {"content": ""}, "prompt_eval_count": 37})

    assert OllamaBackend(settings).count_tokens("sys", "user") == 37

    body = json.loads(sent[0][0].data)
    assert sent[0][0].full_url == "http://127.0.0.1:11434/api/chat"
    assert body["options"]["num_predict"] == 0
    assert body["options"]["num_ctx"] == 8192
    assert "format" not in body


def test_count_tokens_without_count_fails(monkeypatch, settings):
    stub_urlopen(monkeypatch, {"message": {"content": ""}})

    with pytest.raises(PreError) as caught:
        OllamaBackend(settings).count_tokens("sys", "user")

    assert caught.value.code == MODEL_INCOMPATIBLE


def test_generate_and_count_use_the_given_model(monkeypatch, settings):
    sent = stub_urlopen(monkeypatch, {"message": {"content": "{}"}, "prompt_eval_count": 3})
    backend = OllamaBackend(settings)

    backend.generate("sys", "user", SCHEMA, "qwen3:8b")
    backend.count_tokens("sys", "user", "qwen3:8b")
    backend.generate("sys", "user", SCHEMA)

    assert [json.loads(r.data)["model"] for r, _ in sent] == ["qwen3:8b", "qwen3:8b", "qwen3:14b"]
