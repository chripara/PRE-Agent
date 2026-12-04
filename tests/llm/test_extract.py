"""Tests for JSON extraction from raw model text (US-PRE-E10-S02)."""

import pytest

from pre.constants import LLM_OUTPUT_INVALID
from pre.errors import PreError
from pre.llm.extract import extract_json

OBJECT = '{"positive_prompt": "a fox {in braces}", "note": "quote \\" and } inside"}'
EXPECTED = {"positive_prompt": "a fox {in braces}", "note": 'quote " and } inside'}


def test_plain_object():
    assert extract_json(OBJECT) == (EXPECTED, 1)


def test_fenced_output():
    assert extract_json(f"```json\n{OBJECT}\n```") == (EXPECTED, 1)


def test_prose_prefixed_output():
    raw = f"Sure! Here is the prompt {{as requested}}:\n{OBJECT}\nHope this helps."

    assert extract_json(raw) == (EXPECTED, 1)


def test_double_object_first_wins():
    assert extract_json(OBJECT + '\n{"second": true}') == (EXPECTED, 2)


def test_top_level_array_is_not_an_object():
    assert extract_json("[1, 2] then " + OBJECT) == (EXPECTED, 1)


@pytest.mark.parametrize("raw", ["", "no json here", '{"cut": "off', "[1, 2, 3]"])
def test_no_object_raises(raw):
    with pytest.raises(PreError) as caught:
        extract_json(raw)

    assert caught.value.code == LLM_OUTPUT_INVALID
    assert caught.value.details == {"chars": len(raw)}
