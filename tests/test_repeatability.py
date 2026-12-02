"""Repeatability under the locked profile (US-PRE-E00-S08, C3).

The fake-backend test proves the engine itself adds nothing that varies between runs (no time,
no random ids in the output). The ``model`` test repeats it against the real Ollama on this
machine; it is opt-in (``pytest -m model``) and needs ``model.digest`` set in config/pre.yaml.
"""

from pathlib import Path

import pytest

from pre.config import load_settings
from pre.decision_log import DecisionLog
from pre.llm.backend import FakeBackend, OllamaBackend
from pre.pipeline import run
from pre.schema import RefineRequest
from tests.conftest import MODELS, VALID_REPLY

RUNS = 20
FIXTURE = RefineRequest(text="Zeus on Mount Olympus at dawn")


def test_twenty_runs_byte_identical(settings):
    backend = FakeBackend([VALID_REPLY] * RUNS, models=MODELS)

    outputs = {
        run(FIXTURE, settings, backend, DecisionLog()).model_dump_json() for _ in range(RUNS)
    }

    assert len(outputs) == 1


@pytest.mark.model
def test_twenty_runs_byte_identical_with_real_model():
    settings = load_settings(Path(__file__).resolve().parents[1] / "config" / "pre.yaml")
    backend = OllamaBackend(settings)

    outputs = {
        run(FIXTURE, settings, backend, DecisionLog()).model_dump_json() for _ in range(RUNS)
    }

    assert len(outputs) == 1
