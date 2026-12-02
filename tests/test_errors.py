"""Tests for PreError (US-PRE-BASE-S00)."""

from pre.constants import ERROR_STATUS, INVALID_INPUT
from pre.errors import PreError


def test_to_dict_has_code_message_details():
    assert PreError(INVALID_INPUT, "bad", {"field": "text"}).to_dict() == {
        "code": "INVALID_INPUT",
        "message": "bad",
        "details": {"field": "text"},
    }


def test_every_code_has_a_status():
    assert set(ERROR_STATUS.values()) == {422, 429, 500, 502, 503, 504}
