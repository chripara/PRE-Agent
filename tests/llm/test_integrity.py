"""Tests for the model integrity check and fingerprint (US-PRE-E00-S07)."""

from dataclasses import replace

import pytest

from pre.constants import MODEL_INCOMPATIBLE
from pre.errors import PreError
from pre.llm.backend import FakeBackend, ModelInfo
from pre.llm.integrity import fingerprint, verify_model
from tests.conftest import DIGEST, MODELS


def test_matching_hash_passes(settings):
    info = verify_model(settings.model, FakeBackend([], models=MODELS))

    assert info.digest == DIGEST


def test_sha256_prefix_and_case_ignored(settings):
    pinned = replace(settings.model, digest="sha256:" + DIGEST.upper())

    assert verify_model(pinned, FakeBackend([], models=MODELS)).digest == DIGEST


def test_mismatch_raises_model_incompatible_with_hashes(settings):
    backend = FakeBackend([], models={"qwen3:14b": ModelInfo(digest="b" * 64, quantization="Q4")})

    with pytest.raises(PreError) as caught:
        verify_model(settings.model, backend)

    assert caught.value.code == MODEL_INCOMPATIBLE
    assert caught.value.details == {"model": "qwen3:14b", "expected": DIGEST, "actual": "b" * 64}


def test_model_not_pulled_raises_model_incompatible(settings):
    with pytest.raises(PreError) as caught:
        verify_model(settings.model, FakeBackend([], models={}))

    assert caught.value.code == MODEL_INCOMPATIBLE
    assert caught.value.details["actual"] is None


def test_missing_expected_hash_fails_closed(settings):
    unpinned = replace(settings.model, digest=None)

    with pytest.raises(PreError) as caught:
        verify_model(unpinned, FakeBackend([], models=MODELS))

    assert caught.value.code == MODEL_INCOMPATIBLE
    assert caught.value.details["expected"] is None


def test_fingerprint_recorded(settings):
    result = fingerprint(
        settings.model, FakeBackend([], version="0.40.19", models=MODELS), "1.0.0", 42
    )

    assert result.model_dump() == {
        "model_name": "qwen3:14b",
        "model_sha256": DIGEST,
        "quantization": "Q4_K_M",
        "runtime": "ollama",
        "runtime_version": "0.40.19",
        "prompt_version": "1.0.0",
        "seed": 42,
    }
