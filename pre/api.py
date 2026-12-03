"""HTTP service of the engine (FastAPI).

Endpoints: ``POST /v1/refine``, ``GET /v1/health`` and ``POST /v1/eval/run`` (quality harness,
US-PRE-E11-S01; golden endpoints come with their story). Rules that apply to every endpoint:
- Strictly one request at a time (Q-31): a non-blocking lock; a second concurrent request
  gets 429 BUSY with ``Retry-After: 1``.
- Errors are mapped in one place: ``PreError`` -> ``ERROR_STATUS[code]``; malformed JSON -> 400;
  request validation -> 422 INVALID_INPUT; anything else -> 500 INTERNAL. Body is always
  ``{"error": {"code", "message", "details"}}``.
Run: ``uvicorn pre.api:create_default_app --factory --host 127.0.0.1 --port 8080 --workers 1``
(bound to localhost, no authentication, Q-29). ``PRE_CONFIG`` overrides the config path.
"""

# >>> STORY-GUIDE  US-PRE-E11-S02 - Golden regeneration
# Purpose:       Golden workflow over HTTP (replaces the story's --regenerate-golden flag, R3).
# Build:         POST /v1/golden/regenerate -> candidates + diff (never overwrites).
#                POST /v1/golden/approve {candidates_dir, approver} -> replaces baseline.
# Contract:      409 when the fixture header lacks the fingerprint changes (C2).
# Pattern:       Thin handlers.
# Collaborates:  eval/golden.py.
# Tests:         tests/eval/test_golden.py, tests/test_api.py::test_golden_endpoints
# Assumptions:   A-14, Q-29.
# <<< STORY-GUIDE

import os
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from pre import health as health_module
from pre import pipeline
from pre.concepts.kb import load_kb
from pre.config import Settings, load_settings
from pre.constants import BUSY, ERROR_STATUS, INTERNAL, INVALID_INPUT
from pre.decision_log import DecisionLog
from pre.errors import PreError
from pre.eval import harness
from pre.llm.backend import LlmBackend, OllamaBackend
from pre.schema import PreOutput, RefineRequest

DEFAULT_CONFIG = Path("config/pre.yaml")


class EvalRequest(BaseModel):
    """Body of ``POST /v1/eval/run``: ``live`` runs the fixtures through the model (default),
    ``false`` scores the recorded replies (the CI mode)."""

    model_config = ConfigDict(extra="forbid")

    live: bool = True


def _error(
    status: int, code: str, message: str, details: dict[str, Any] | None = None
) -> JSONResponse:
    headers = {"Retry-After": "1"} if code == BUSY else None
    body = {"error": {"code": code, "message": message, "details": details or {}}}
    return JSONResponse(status_code=status, content=body, headers=headers)


def create_app(settings: Settings, backend: LlmBackend, log: DecisionLog) -> FastAPI:
    """Build the FastAPI application.

    Takes: settings, the LLM backend and the decision log (injected so tests use fakes).
    Returns: the app with all endpoints and error handlers registered.
    """
    app = FastAPI(title="Prompt Refinement Engine", version="2.1.0")
    lock = threading.Lock()

    def exclusive(call: Callable[[], Any]) -> Any:
        if not lock.acquire(blocking=False):
            raise PreError(BUSY, "another request is being processed")
        try:
            return call()
        finally:
            lock.release()

    @app.exception_handler(PreError)
    def handle_pre_error(_: Request, exc: PreError) -> JSONResponse:
        return _error(ERROR_STATUS.get(exc.code, 500), exc.code, exc.message, exc.details)

    @app.exception_handler(RequestValidationError)
    def handle_validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        problems = [{"loc": list(e["loc"]), "msg": e["msg"]} for e in exc.errors()]
        if any(e["type"] == "json_invalid" for e in exc.errors()):
            return _error(
                400, INVALID_INPUT, "request body is not valid JSON", {"problems": problems}
            )
        return _error(
            422, INVALID_INPUT, "request does not match the contract", {"problems": problems}
        )

    @app.exception_handler(Exception)
    def handle_unexpected(_: Request, exc: Exception) -> JSONResponse:
        return _error(500, INTERNAL, "unexpected error", {"type": type(exc).__name__})

    @app.post("/v1/refine", response_model=PreOutput)
    def refine(request: RefineRequest) -> PreOutput:
        """Refine one prompt.

        Method/path: ``POST /v1/refine``; no authentication (localhost only).
        Request: ``{"text": "Zeus on Olympus at dawn", "ssa": {}, "controls": {}}``.
        Response 200: ``PreOutput`` (prompt fields, lora, controlnet, style_presets, meta).
        Status codes: 400 malformed JSON, 422 INVALID_INPUT, 429 BUSY, 502 LLM_OUTPUT_INVALID,
        503 MODEL_INCOMPATIBLE, 504 LLM_TIMEOUT, 500 INTERNAL.
        """
        result: PreOutput = exclusive(lambda: pipeline.run(request, settings, backend, log))
        return result

    @app.get("/v1/health")
    def health() -> dict[str, Any]:
        """Report readiness.

        Method/path: ``GET /v1/health``. Response 200:
        ``{"status": "ok", "fingerprint": {...}, "gpu_offload": 1.0}``.
        Status codes: 429 BUSY, 503 MODEL_INCOMPATIBLE (Ollama down, model missing or not the
        pinned digest), 504 LLM_TIMEOUT.
        """
        result: dict[str, Any] = exclusive(lambda: health_module.health(settings, backend))
        return result

    @app.post("/v1/eval/run")
    def eval_run(request: EvalRequest | None = None) -> dict[str, Any]:
        """Run the quality harness over the eval fixtures (US-PRE-E11-S01).

        Method/path: ``POST /v1/eval/run``; body ``{"live": true}`` (optional, default live).
        Response 200: the harness report (``per_fixture`` checks and scores, ``aggregate``,
        ``baseline``, ``passed``, ``reason``); a result below the baseline is still 200 with
        ``passed: false``. Nothing is written. Status codes: 429 BUSY, 503 MODEL_INCOMPATIBLE,
        502 LLM_OUTPUT_INVALID, 504 LLM_TIMEOUT (live runs only), 500 INTERNAL.
        """
        live = request.live if request else True

        def evaluate() -> dict[str, Any]:
            report = harness.run_eval(
                harness.FIXTURES,
                load_kb(settings.kb_path),
                harness.load_baseline(harness.BASELINE),
                backend if live else None,
                settings,
                harness.load_banned(harness.BANNED),
            )
            return report.as_dict()

        result: dict[str, Any] = exclusive(evaluate)
        return result

    return app


def create_default_app() -> FastAPI:
    """App factory for uvicorn: loads ``PRE_CONFIG`` (default ``config/pre.yaml``) and uses Ollama."""
    settings = load_settings(Path(os.environ.get("PRE_CONFIG", DEFAULT_CONFIG)))
    return create_app(settings, OllamaBackend(settings), DecisionLog(settings.decision_log_path))
