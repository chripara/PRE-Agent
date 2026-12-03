"""Tests for concept resolution (US-PRE-E13-S02)."""

from collections.abc import Sequence
from pathlib import Path

from pre.concepts.kb import load_kb
from pre.concepts.resolver import Resolution, resolve
from pre.llm.backend import FakeBackend
from pre.pipeline import run
from pre.schema import RefineRequest
from tests.conftest import MODELS, VALID_REPLY

REPO = Path(__file__).resolve().parents[2]
KB = load_kb(REPO / "data" / "kb" / "concepts.yaml")


class FakeEmbedder:
    """Maps known strings to fixed vectors; any other text gets a zero vector (similarity 0)."""

    def __init__(self, vectors: dict[str, list[float]]) -> None:
        self.vectors = vectors
        self.calls: list[list[str]] = []

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        self.calls.append(list(texts))
        return [self.vectors.get(text.lower(), [0.0, 0.0, 0.0]) for text in texts]


def test_alias_match():
    resolutions = resolve("Herakles fights beside zeus at dawn", KB)

    assert resolutions == [
        Resolution("Herakles", 0, 8, "hercules", 0.95, "alias"),
        Resolution("zeus", 23, 27, "zeus", 1.0, "exact"),
    ]


def test_longest_name_and_word_boundaries():
    assert resolve("Zeusian art", KB) == [Resolution("Zeusian", 0, 7, None, 0.0, "unknown")]
    assert [r.canonical_id for r in resolve("HERACLES and Hercules", KB)] == ["hercules"] * 2


def test_unknown_span_marked():
    resolutions = resolve("The goddess Athena stands on Mount Olympus beside Zeus.", KB)

    assert [(r.span, r.canonical_id, r.method, r.confidence) for r in resolutions] == [
        ("Athena", None, "unknown", 0.0),
        ("Mount Olympus", None, "unknown", 0.0),
        ("Zeus", "zeus", "exact", 1.0),
    ]


def test_function_words_trimmed_from_capitalized_runs():
    assert resolve("On Monday the city sleeps", KB) == [
        Resolution("Monday", 3, 9, None, 0.0, "unknown")
    ]
    assert resolve("a quiet forest at night", KB) == []


def test_embedding_fallback_off_without_model():
    assert resolve("Dias on a mountain", KB) == [Resolution("Dias", 0, 4, None, 0.0, "unknown")]


def test_embedding_fallback_resolves_close_names():
    embedder = FakeEmbedder({"dias": [1.0, 0.1, 0.0], "zeus": [1.0, 0.0, 0.0]})

    resolutions = resolve("Dias and Athena", KB, embedder)

    assert resolutions[0].method == "embedding" and resolutions[0].canonical_id == "zeus"
    assert 0.85 <= resolutions[0].confidence < 1.0
    assert resolutions[1] == Resolution("Athena", 9, 15, None, 0.0, "unknown")
    assert embedder.calls[0][:2] == ["Dias", "Athena"]


def test_resolution_is_deterministic():
    text = "Zeus and Herakles meet Athena"

    assert resolve(text, KB) == resolve(text, KB)


def test_resolutions_logged(settings, log):
    backend = FakeBackend([VALID_REPLY], models=MODELS)

    run(RefineRequest(text="Zeus meets Athena"), settings, backend, log)

    steps = [r["step"] for r in log.records]
    assert steps.index("resolve") < steps.index("budget")
    record = next(r for r in log.records if r["step"] == "resolve")
    assert record["decision"] == "resolved"
    assert record["data"]["resolutions"] == [
        {
            "span": "Zeus",
            "start": 0,
            "end": 4,
            "canonical_id": "zeus",
            "confidence": 1.0,
            "method": "exact",
        },
        {
            "span": "Athena",
            "start": 11,
            "end": 17,
            "canonical_id": None,
            "confidence": 0.0,
            "method": "unknown",
        },
    ]
