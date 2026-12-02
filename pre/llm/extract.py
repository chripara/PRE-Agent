"""JSON extraction from raw model text (US-PRE-E10-S02).

Defence in depth behind the decoding schema (Q-16): if the reply carries formatting noise
(markdown fences, leading prose, trailing text), the first complete top-level JSON object is
recovered before Pydantic validation, so noise does not waste the retry.

How it works: from each ``{`` in order, ``json.JSONDecoder.raw_decode`` tries to read one
JSON value (it understands strings and escapes, so braces inside strings do not confuse it).
The first value that is an object wins; the scan then continues after it to count further
objects, so the caller can log that only the first was used. Limit: an object nested inside
a leading array counts as well (the scan does not track array nesting); under the decoding
schema the reply is an object, so this only matters for free-form noise.
"""

import json
from typing import Any

from pre.constants import LLM_OUTPUT_INVALID
from pre.errors import PreError

_DECODER = json.JSONDecoder()


def _objects(raw: str) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    pos = raw.find("{")
    while pos != -1:
        try:
            value, end = _DECODER.raw_decode(raw, pos)
        except json.JSONDecodeError:
            pos = raw.find("{", pos + 1)
            continue
        if isinstance(value, dict):
            found.append(value)
        pos = raw.find("{", end)
    return found


def extract_json(raw: str) -> tuple[dict[str, Any], int]:
    """Return the first complete top-level JSON object in ``raw`` and how many were found.

    Takes: the raw reply text.
    Returns: ``(object, count)``; ``count > 1`` means more objects followed and were ignored.
    Fails with: ``PreError(LLM_OUTPUT_INVALID)`` when the text holds no complete JSON object
    (``details``: chars).
    """
    found = _objects(raw)
    if not found:
        raise PreError(LLM_OUTPUT_INVALID, "no JSON object in model output", {"chars": len(raw)})
    return found[0], len(found)
