"""Shared constants: error codes and their HTTP status.

The first four codes come from the stories; BUSY, LLM_TIMEOUT and INTERNAL were added
in Phase 0 round 4 (Q-30); GOLDEN_UNRECORDED (409) with US-PRE-E11-S02: a golden candidate
whose fingerprint changes are not recorded in its header. ``ERROR_STATUS`` is the single code-to-status table used by
``pre.api``. ``DATA_OPEN``/``DATA_CLOSE`` and ``INJECTION_PATTERNS`` are used by
``pre.sanitize`` and ``pre.llm.prompts`` (US-PRE-E02-S04, A-11).
"""

import re

INVALID_INPUT = "INVALID_INPUT"
RESOURCE_NOT_FOUND = "RESOURCE_NOT_FOUND"
LLM_OUTPUT_INVALID = "LLM_OUTPUT_INVALID"
MODEL_INCOMPATIBLE = "MODEL_INCOMPATIBLE"
BUSY = "BUSY"
LLM_TIMEOUT = "LLM_TIMEOUT"
INTERNAL = "INTERNAL"
GOLDEN_UNRECORDED = "GOLDEN_UNRECORDED"

ERROR_STATUS: dict[str, int] = {
    INVALID_INPUT: 422,
    RESOURCE_NOT_FOUND: 422,
    GOLDEN_UNRECORDED: 409,
    BUSY: 429,
    INTERNAL: 500,
    LLM_OUTPUT_INVALID: 502,
    MODEL_INCOMPATIBLE: 503,
    LLM_TIMEOUT: 504,
}

# User data is sent to the model between these markers (US-PRE-E02-S04); the system prompt
# says everything between them is scene description only.
DATA_OPEN = "<<<USER_DATA>>>"
DATA_CLOSE = "<<<END_USER_DATA>>>"

# Phrases that try to give the model instructions. Matches are quoted, not removed (Q-18).
INJECTION_PATTERNS: dict[str, re.Pattern[str]] = {
    "instruction_override": re.compile(
        r"\b(?:ignore|disregard|forget|override)\b[^.\n]{0,40}?"
        r"\b(?:instructions?|rules?|prompts?|guidelines?)\b",
        re.IGNORECASE,
    ),
    "role_swap": re.compile(
        r"\b(?:you are now|from now on you|act as|pretend to be)\b"
        r"|^\s*(?:system|assistant|developer)\s*:",
        re.IGNORECASE | re.MULTILINE,
    ),
    "json_escape": re.compile(r'"\s*\}|\{\s*"[a-z_]+"\s*:', re.IGNORECASE),
}
