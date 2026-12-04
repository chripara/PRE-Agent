"""Tests for concept provenance and KB versioning in the output (US-PRE-E13-S05)."""

from pre.concepts.kb import load_kb
from pre.concepts.resolver import resolve
from pre.llm.backend import FakeBackend
from pre.pipeline import run
from pre.schema import PreOutput, RefineRequest
from tests.conftest import MODELS, VALID_REPLY


def refine(text, settings, log) -> PreOutput:
    return run(RefineRequest(text=text), settings, FakeBackend([VALID_REPLY], models=MODELS), log)


def test_provenance_fields_per_entity(settings, log):
    output = refine("Zeus meets Athena", settings, log)

    assert [e.model_dump() for e in output.entities] == [
        {
            "span": "Zeus",
            "start": 0,
            "end": 4,
            "canonical_id": "zeus",
            "method": "exact",
            "source": "kb",
            "confidence": 1.0,
            "kb_version": "0.1.0",
            "model_tier": 0,
            "seed": 42,
        },
        {
            "span": "Athena",
            "start": 11,
            "end": 17,
            "canonical_id": None,
            "method": "unknown",
            "source": "model",
            "confidence": 0.0,
            "kb_version": "0.1.0",
            "model_tier": 0,
            "seed": 42,
        },
    ]


def test_user_source_when_user_text_overrides_kb(settings, log):
    output = refine("Zeus as a generic warrior", settings, log)

    assert [(e.canonical_id, e.source) for e in output.entities] == [("zeus", "user")]


def test_no_entities_without_names(settings, log):
    assert refine("a fox in the snow", settings, log).entities == []


def test_provenance_reproducible(settings, log):
    first = refine("Zeus meets Athena", settings, log)
    second = refine("Zeus meets Athena", settings, log)

    assert first.entities == second.entities
    for entry in first.entities:
        assert entry.kb_version == first.meta.kb_version
        assert entry.model_tier == first.meta.model_tier
        assert entry.seed == first.meta.fingerprint.seed
    kb = load_kb(settings.kb_path)
    assert kb.kb_version == first.meta.kb_version
    again = resolve("Zeus meets Athena", kb)
    assert [(r.span, r.canonical_id, r.confidence) for r in again] == [
        (e.span, e.canonical_id, e.confidence) for e in first.entities
    ]
