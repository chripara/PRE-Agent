# >>> STORY-GUIDE  US-PRE-E00-S09 - Context-window / token-budget management
# Purpose:       Fit the context into n_ctx deterministically.
# Build:         measure(parts, backend) -> per-part token counts.
#                fit(parts, n_ctx, reserved_output) -> reduced parts; drop first: preset notes, then SSA, then grounding (Q-12), then controls; user text and system prompt are never cut.
#                raise INVALID_INPUT (context overflow) when user text alone does not fit.
# Contract:      fit(parts: ContextParts, n_ctx: int, reserved: int, backend) -> ContextParts; logs each reduction.
# Pattern:       Pure function + small dataclass.
# Collaborates:  llm/prompts.py, pipeline.py.
# Tests:         tests/llm/test_budget.py
# Assumptions:   A-9, Q-12.
# <<< STORY-GUIDE


def fit(parts, n_ctx, reserved, backend):
    raise NotImplementedError("US-PRE-E00-S09")
