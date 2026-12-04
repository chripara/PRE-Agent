"""Token budget for the model context (US-PRE-E00-S09).

Before inference the whole context (system prompt + user message) is measured with the
runtime's own tokenizer and checked against ``num_ctx`` minus the tokens reserved for the
reply (``num_predict`` of the inference lock). When it does not fit, optional parts are
dropped in a fixed order and each drop is logged; the system prompt and the user text are
never cut. If the system prompt and the user text alone do not fit, the request fails with
``INVALID_INPUT`` (reason ``context_overflow``) instead of producing a degraded prompt.

Drop order (Q-12; kept from most to least important: user text > controls > grounding >
SSA > preset notes): preset notes, then SSA, then grounding, then controls.
"""

import json
from dataclasses import dataclass, field, replace
from typing import Any

from pre.constants import INVALID_INPUT
from pre.decision_log import DecisionLog
from pre.errors import PreError
from pre.llm.backend import LlmBackend

DROP_ORDER = ("preset_notes", "ssa", "grounding", "controls")


@dataclass(frozen=True)
class ContextParts:
    """Everything that goes into the model context. ``grounding`` (US-PRE-E13-S03) and
    ``preset_notes`` are empty until the stories that produce them."""

    system: str
    text: str
    controls: dict[str, Any] = field(default_factory=dict)
    ssa: dict[str, str] = field(default_factory=dict)
    grounding: str | None = None
    preset_notes: str | None = None

    def user_message(self) -> str:
        """Render the user message: a JSON object with text, ssa and controls, plus grounding
        and preset_notes when present (sorted keys, so the same parts give the same bytes)."""
        message: dict[str, Any] = {"text": self.text, "ssa": self.ssa, "controls": self.controls}
        if self.grounding is not None:
            message["grounding"] = self.grounding
        if self.preset_notes is not None:
            message["preset_notes"] = self.preset_notes
        return json.dumps(message, ensure_ascii=False, sort_keys=True)


def _empty(parts: ContextParts, name: str) -> ContextParts:
    if name == "controls":
        return replace(parts, controls={})
    if name == "ssa":
        return replace(parts, ssa={})
    if name == "grounding":
        return replace(parts, grounding=None)
    return replace(parts, preset_notes=None)


def _present(parts: ContextParts, name: str) -> bool:
    return bool(getattr(parts, name))


def fit(
    parts: ContextParts, n_ctx: int, reserved: int, backend: LlmBackend, log: DecisionLog
) -> ContextParts:
    """Return the parts that fit into the context window, dropping optional parts if needed.

    Does: one exact token count per candidate (``backend.count_tokens``; at most five calls,
    more than one only when over budget); logs ``budget measured`` and one ``budget dropped``
    record per removed part.
    Takes: the full parts, ``num_ctx``, the tokens reserved for the reply, backend, log.
    Returns: the parts to send (unchanged when they fit).
    Fails with: ``INVALID_INPUT`` (``details``: reason ``context_overflow``, tokens, limit)
    when the system prompt and the user text alone exceed ``n_ctx - reserved``.
    """
    limit = n_ctx - reserved
    tokens = backend.count_tokens(parts.system, parts.user_message())
    log.record("budget", "measured", tokens=tokens, limit=limit, n_ctx=n_ctx, reserved=reserved)
    for name in DROP_ORDER:
        if tokens <= limit:
            return parts
        if not _present(parts, name):
            continue
        parts = _empty(parts, name)
        before, tokens = tokens, backend.count_tokens(parts.system, parts.user_message())
        log.record("budget", "dropped", part=name, tokens_before=before, tokens_after=tokens)
    if tokens <= limit:
        return parts
    log.record("budget", "overflow", tokens=tokens, limit=limit)
    raise PreError(
        INVALID_INPUT,
        "input does not fit the model context",
        {"reason": "context_overflow", "tokens": tokens, "limit": limit},
    )
