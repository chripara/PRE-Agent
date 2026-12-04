"""Tests for the HTTP layer (US-PRE-BASE-S00, fingerprint US-PRE-E00-S07)."""

import threading
from collections.abc import Mapping
from typing import Any

import pytest
from fastapi.testclient import TestClient

from pre.api import create_app
from pre.constants import MODEL_INCOMPATIBLE
from pre.errors import PreError
from pre.llm.backend import FakeBackend
from tests.conftest import MODELS, VALID_REPLY


def client_for(settings, log, backend) -> TestClient:
    return TestClient(create_app(settings, backend, log), raise_server_exceptions=False)


def test_refine_returns_output_json(settings, log):
    response = client_for(settings, log, FakeBackend([VALID_REPLY], models=MODELS)).post(
        "/v1/refine", json={"text": "a fox"}
    )

    assert response.status_code == 200
    assert response.json()["meta"]["fingerprint"]["model_name"] == "qwen3:14b"


@pytest.mark.parametrize(
    ("replies", "body", "status", "code"),
    [
        (["x", "y"], {"text": "a fox"}, 502, "LLM_OUTPUT_INVALID"),
        ([], {"text": ""}, 422, "INVALID_INPUT"),
        ([], {"text": "a fox", "extra": 1}, 422, "INVALID_INPUT"),
    ],
)
def test_pre_error_mapped_to_status_and_error_body(settings, log, replies, body, status, code):
    response = client_for(settings, log, FakeBackend(replies, models=MODELS)).post(
        "/v1/refine", json=body
    )

    assert response.status_code == status
    assert response.json()["error"]["code"] == code


def test_malformed_json_returns_400(settings, log):
    response = client_for(settings, log, FakeBackend([], models=MODELS)).post(
        "/v1/refine", content=b"{not json", headers={"Content-Type": "application/json"}
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_INPUT"


def test_health_endpoint(settings, log):
    response = client_for(settings, log, FakeBackend([], version="0.40.19", models=MODELS)).get(
        "/v1/health"
    )

    assert response.json()["status"] == "ok"
    assert response.json()["fingerprint"]["runtime_version"] == "0.40.19"


class DownBackend(FakeBackend):
    def model_info(self, name):
        raise PreError(MODEL_INCOMPATIBLE, "Ollama is not reachable")


def test_health_returns_503_when_ollama_down(settings, log):
    response = client_for(settings, log, DownBackend([])).get("/v1/health")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "MODEL_INCOMPATIBLE"


class BlockingBackend(FakeBackend):
    def __init__(self) -> None:
        super().__init__([VALID_REPLY], models=MODELS)
        self.entered = threading.Event()
        self.release = threading.Event()

    def generate(
        self, system: str, user: str, schema: Mapping[str, Any], model: str | None = None
    ) -> str:
        self.entered.set()
        self.release.wait(timeout=5)
        return super().generate(system, user, schema, model)


def test_concurrent_request_gets_429(settings, log):
    backend = BlockingBackend()
    client = client_for(settings, log, backend)
    first: dict[str, int] = {}
    worker = threading.Thread(
        target=lambda: first.update(
            status=client.post("/v1/refine", json={"text": "a"}).status_code
        )
    )
    worker.start()
    assert backend.entered.wait(timeout=5)

    second = client.post("/v1/refine", json={"text": "b"})
    backend.release.set()
    worker.join(timeout=5)

    assert second.status_code == 429
    assert second.headers["Retry-After"] == "1"
    assert first["status"] == 200
