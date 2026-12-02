# >>> STORY-GUIDE  US-PRE-E10-S02 - Robust JSON extraction
# Purpose:       Recover the first complete JSON object from raw model text.
# Build:         extract_json(raw) scanning for the first balanced top-level object (string-aware).
#                Report when more objects follow (caller logs 'first object wins').
# Contract:      extract_json(raw: str) -> tuple[dict, int] (object, count of objects found); none -> PreError(LLM_OUTPUT_INVALID).
# Pattern:       Pure function.
# Collaborates:  pipeline.py.
# Tests:         tests/llm/test_extract.py
# Assumptions:   Q-16.
# <<< STORY-GUIDE


def extract_json(raw):
    raise NotImplementedError("US-PRE-E10-S02")
