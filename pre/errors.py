# >>> STORY-GUIDE  US-PRE-BASE-S00 - Walking skeleton
# Purpose:       Single structured exception for every failure the engine reports.
# Build:         PreError(code, message, details) with to_dict() for JSON output.
# Contract:      PreError(code: str, message: str, details: dict | None); to_dict() -> {'code','message','details'}.
# Pattern:       One exception class, codes as data (architecture: Errors).
# Collaborates:  raised everywhere; mapped to HTTP status in api.py (Q-30).
# Tests:         tests/test_errors.py
# Assumptions:   Q-17 (error JSON shape).
# <<< STORY-GUIDE


class PreError(Exception):
    pass
