"""Tests for the concept knowledge base (US-PRE-E13-S01)."""

from pathlib import Path

import pytest

from pre.concepts.kb import load_kb
from pre.constants import INVALID_INPUT
from pre.errors import PreError
from pre.llm.backend import FakeBackend
from pre.pipeline import run
from pre.schema import RefineRequest
from tests.conftest import MODELS, VALID_REPLY

REPO = Path(__file__).resolve().parents[2]
ENTRY = """  - canonical_id: {cid}
    aliases: [{aliases}]
    category: greek_deity
    is: [god of thunder]
    is_NOT: [generic warrior]
    confidence: {confidence}
"""


def write_kb(tmp_path: Path, *entries: str, version: str = "1.0.0") -> Path:
    path = tmp_path / "concepts.yaml"
    path.write_text(f"kb_version: {version}\nentries:\n" + "".join(entries), encoding="utf-8")
    return path


def entry(cid: str = "zeus", aliases: str = "Zeus", confidence: str = "1.0") -> str:
    return ENTRY.format(cid=cid, aliases=aliases, confidence=confidence)


def test_entry_fields():
    kb = load_kb(REPO / "data" / "kb" / "concepts.yaml")

    assert kb.concepts
    for concept in kb.concepts.values():
        assert concept.canonical_id and concept.aliases and concept.category
        assert concept.is_ and concept.is_not
        assert 0.0 <= concept.confidence <= 1.0
        assert concept.kb_version == kb.kb_version


def test_zeus_example():
    zeus = load_kb(REPO / "data" / "kb" / "concepts.yaml").lookup("Zeus")

    assert zeus is not None
    assert zeus.canonical_id == "zeus" and zeus.category == "greek_deity"
    assert zeus.is_ == ("god of thunder", "lightning bolt", "bearded", "regal", "Olympian", "eagle")
    assert zeus.is_not == ("generic warrior", "hiker", "mountaineer")


def test_lookup_ignores_case_and_spacing(tmp_path):
    kb = load_kb(write_kb(tmp_path, entry(aliases="Zeus Olympios")))

    assert kb.lookup("  zeus   OLYMPIOS ") is kb.concepts["zeus"]
    assert kb.lookup("ZEUS") is kb.concepts["zeus"]
    assert kb.lookup("hera") is None


def test_kb_version_in_output(settings, log):
    output = run(
        RefineRequest(text="Zeus"), settings, FakeBackend([VALID_REPLY], models=MODELS), log
    )

    assert output.meta.kb_version == "0.1.0"
    record = next(r for r in log.records if r["step"] == "kb")
    assert record["data"] == {"kb_version": "0.1.0", "concepts": 1}


def test_duplicate_alias_rejected(tmp_path):
    path = write_kb(tmp_path, entry(), entry(cid="jupiter", aliases="Jupiter, zeus"))

    with pytest.raises(PreError) as caught:
        load_kb(path)

    assert caught.value.code == INVALID_INPUT
    assert caught.value.details == {"name": "zeus", "concepts": ["zeus", "jupiter"]}


def test_duplicate_canonical_id_rejected(tmp_path):
    with pytest.raises(PreError) as caught:
        load_kb(write_kb(tmp_path, entry(), entry(aliases="Dias")))

    assert caught.value.details["name"] == "zeus"


@pytest.mark.parametrize(
    "bad",
    [
        {"version": "1.0"},
        {"cid": "Zeus"},
        {"confidence": "1.5"},
        {"confidence": "high"},
        {"aliases": "''"},
    ],
)
def test_malformed_kb_rejected(tmp_path, bad):
    version = bad.pop("version", "1.0.0")
    path = write_kb(tmp_path, entry(**bad), version=version)

    with pytest.raises(PreError) as caught:
        load_kb(path)

    assert caught.value.code == INVALID_INPUT
