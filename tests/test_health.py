"""Tests for the health report (US-PRE-BASE-S00, fingerprint US-PRE-E00-S07)."""

from dataclasses import replace

import pytest

from pre.constants import MODEL_INCOMPATIBLE
from pre.errors import PreError
from pre.health import health
from pre.llm.backend import FakeBackend
from tests.conftest import DIGEST, MODELS


def test_health_exposes_fingerprint(settings):
    report = health(settings, FakeBackend([], version="0.40.19", models=MODELS))

    assert report["status"] == "ok"
    assert report["fingerprint"]["model_sha256"] == DIGEST
    assert report["fingerprint"]["runtime_version"] == "0.40.19"


@pytest.mark.parametrize("offload", [1.0, 0.6, None])
def test_health_reports_gpu_offload(settings, offload):
    report = health(settings, FakeBackend([], models=MODELS, offload=offload))

    assert report["gpu_offload"] == offload


def test_health_fails_when_digest_not_pinned(settings):
    unpinned = replace(settings, model=replace(settings.model, digest=None))

    with pytest.raises(PreError) as caught:
        health(unpinned, FakeBackend([], models=MODELS))

    assert caught.value.code == MODEL_INCOMPATIBLE


def test_health_reports_envelope_key(settings):
    backend = FakeBackend([], version="0.40.19", models=MODELS)

    unset = health(settings, backend)["envelope_key"]
    key = health(replace(settings, hardware_class="rtx5070ti-16g"), backend)["envelope_key"]

    assert unset is None
    assert key.startswith("rtx5070ti-16g/")
