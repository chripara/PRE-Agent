"""Tests for the health report (US-PRE-BASE-S00)."""

from pre.health import health
from pre.llm.backend import FakeBackend


def test_health_ok(settings):
    assert health(settings, FakeBackend([], version="0.40.19")) == {
        "status": "ok",
        "model": "qwen3:14b",
        "runtime_version": "0.40.19",
    }
