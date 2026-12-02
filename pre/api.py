# >>> STORY-GUIDE  US-PRE-BASE-S00 - Walking skeleton
# Purpose:       HTTP entry point of the engine (R3: HTTP service only, Q-5b).
# Build:         create_app(settings, backend) -> FastAPI app (pending approval A-02).
#                POST /v1/refine: RefineRequest -> pipeline.run -> PreOutput.
#                GET /v1/health: health.health().
#                One exception handler: PreError -> status (Q-30) + {"error": {code, message, details}}.
#                A process-wide lock so one request runs at a time (Q-31).
# Contract:      POST /v1/refine  body {text, ssa?, controls?} -> 200 PreOutput | 422 INVALID_INPUT/RESOURCE_NOT_FOUND | 502 LLM_OUTPUT_INVALID | 503 MODEL_INCOMPATIBLE.
#                GET /v1/health -> 200 {status, fingerprint, gpu_offload} | 503.
#                Bound to 127.0.0.1:8080, no auth (Q-29); run with uvicorn, one worker.
# Pattern:       Thin handlers: validate, call one function, return a model; errors mapped in one place.
# Collaborates:  pipeline.py, health.py, config.py, llm/backend.py.
# Tests:         tests/test_api.py (FastAPI TestClient, needs httpx, A-02).
# Assumptions:   Q-29, Q-30, Q-31; A-02 pending.
# <<< STORY-GUIDE

# >>> STORY-GUIDE  US-PRE-E11-S01 - Expansion-quality evaluation harness
# Purpose:       Run the quality harness over HTTP.
# Build:         POST /v1/eval/run {mode: "hash"|"semantic"} -> Report.
# Contract:      200 Report; the CI gate calls the harness function directly in pytest, not over HTTP.
# Pattern:       Thin handler.
# Collaborates:  eval/harness.py.
# Tests:         tests/test_api.py::test_eval_run_endpoint
# Assumptions:   none.
# <<< STORY-GUIDE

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


def create_app(settings, backend):
    raise NotImplementedError("US-PRE-BASE-S00")
