"""Structured error for every failure the engine reports.

PreError carries one of the error codes from ``pre.constants`` plus a message and
details. The HTTP layer (``pre.api``) maps the code to a status in one place.
"""

from typing import Any


class PreError(Exception):
    """Engine failure with a stable error code.

    Does: carries a code from ``pre.constants`` so callers and the HTTP layer can react.
    Takes: code (an error code constant), message (human-readable), details (extra data).
    Returns: n/a (exception).
    """

    def __init__(self, code: str, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        """Return ``{"code", "message", "details"}`` for JSON error bodies."""
        return {"code": self.code, "message": self.message, "details": self.details}
