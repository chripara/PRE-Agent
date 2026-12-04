"""The refine pipeline: one function that runs every step in order.

How it works:
1. Start a decision-log run and load the versioned system prompt.
2. Verify the model and log the runtime fingerprint, including prompt version and seed (a
   rejected model is logged with expected/actual digest and stops the run before any
   generation); log the locked inference profile used for this run.
3. Render the request (text, SSA, controls) as the user message.
4. Ask the backend for JSON; parse it and validate it as ``LlmExpansion``.
5. On a parse or validation failure retry once, then fail with LLM_OUTPUT_INVALID.
6. Add ``meta`` (the fingerprint) and return ``PreOutput``.
Later stories add their steps here (sanitize, resolve, tier, catalog, guardrail...).
"""

# >>> STORY-GUIDE  US-PRE-E00-S06 - Grammar-constrained decoding
# Purpose:       Retry only on semantic/validation failure.
# Build:         Call generate with build_format().
# Contract:      —
# Pattern:       Step in run().
# Collaborates:  llm/grammar.py.
# Tests:         tests/test_pipeline.py::test_retry_only_on_validation_error
# Assumptions:   none.
# <<< STORY-GUIDE

# >>> STORY-GUIDE  US-PRE-E02-S04 - Prompt-injection resistance
# Purpose:       Sanitize before building the context.
# Build:         Call sanitize() first; log findings.
# Contract:      —
# Pattern:       Step in run().
# Collaborates:  sanitize.py.
# Tests:         tests/test_sanitize.py::test_adversarial_suite
# Assumptions:   none.
# <<< STORY-GUIDE

# >>> STORY-GUIDE  US-PRE-E07-S03 - Catalog grounding
# Purpose:       Ground resources after validation.
# Build:         Call catalog.ground().
# Contract:      —
# Pattern:       Step in run().
# Collaborates:  catalog.py.
# Tests:         tests/test_catalog.py
# Assumptions:   none.
# <<< STORY-GUIDE

# >>> STORY-GUIDE  US-PRE-E13-S02 - Concept resolution
# Purpose:       Resolve entities before any LLM call.
# Build:         Call resolve() after sanitize.
# Contract:      —
# Pattern:       Step in run().
# Collaborates:  concepts/resolver.py.
# Tests:         tests/concepts/test_resolver.py
# Assumptions:   none.
# <<< STORY-GUIDE

# >>> STORY-GUIDE  US-PRE-E13-S04 - Model tiering
# Purpose:       Pick backend by tier.
# Build:         Call choose_tier(); log tier and model.
# Contract:      —
# Pattern:       Step in run().
# Collaborates:  concepts/tiering.py.
# Tests:         tests/concepts/test_tiering.py
# Assumptions:   none.
# <<< STORY-GUIDE

# >>> STORY-GUIDE  US-PRE-E13-S05 - Provenance
# Purpose:       Fill output.entities.
# Build:         Map resolutions + tier + seed to Provenance.
# Contract:      —
# Pattern:       Step in run().
# Collaborates:  schema.py.
# Tests:         tests/test_provenance.py
# Assumptions:   none.
# <<< STORY-GUIDE

# >>> STORY-GUIDE  US-PRE-E12-S01 - Guardrail
# Purpose:       Apply guardrail last.
# Build:         Call guardrail.apply().
# Contract:      —
# Pattern:       Step in run().
# Collaborates:  guardrail.py.
# Tests:         tests/test_guardrail.py
# Assumptions:   none.
# <<< STORY-GUIDE

import json
from dataclasses import asdict

from pydantic import ValidationError

from pre.config import Settings
from pre.constants import LLM_OUTPUT_INVALID
from pre.decision_log import DecisionLog
from pre.errors import PreError
from pre.llm.backend import LlmBackend
from pre.llm.integrity import fingerprint
from pre.llm.prompts import load_prompts
from pre.schema import LlmExpansion, Meta, PreOutput, RefineRequest

MAX_ATTEMPTS = 2


def build_user_message(request: RefineRequest) -> str:
    """Render the request as the user message (a JSON object with text, ssa and controls)."""
    return json.dumps(request.model_dump(), ensure_ascii=False, sort_keys=True)


def run(
    request: RefineRequest, settings: Settings, backend: LlmBackend, log: DecisionLog
) -> PreOutput:
    """Refine one prompt.

    Does: calls the backend (at most twice) and writes a decision-log record per step.
    Takes: the validated request, settings, a backend and the decision log.
    Returns: ``PreOutput`` with the model's expansion and ``meta``.
    Fails with: INVALID_INPUT when the prompt file was edited without a new hash;
    MODEL_INCOMPATIBLE when the model is not the pinned one; LLM_OUTPUT_INVALID after two
    unusable replies; backend errors pass through.
    """
    log.start_run()
    prompts = load_prompts(settings.prompts_path)
    try:
        runtime = fingerprint(
            settings.model, backend, prompt_version=prompts.version, seed=settings.inference.seed
        )
    except PreError as exc:
        log.record("integrity", "rejected", reason=exc.message, **exc.details)
        raise
    log.record("integrity", "verified", **runtime.model_dump())
    log.record("inference", "locked", **asdict(settings.inference))
    system = prompts.text
    user = build_user_message(request)
    log.record("input", "accepted", chars=len(request.text), ssa_keys=sorted(request.ssa))
    errors: list[str] = []
    for attempt in range(1, MAX_ATTEMPTS + 1):
        raw = backend.generate(system, user)
        try:
            expansion = LlmExpansion.model_validate(json.loads(raw))
        except (json.JSONDecodeError, ValidationError) as exc:
            errors.append(type(exc).__name__)
            log.record("validate", "rejected", attempt=attempt, error=type(exc).__name__)
            continue
        log.record("validate", "accepted", attempt=attempt)
        output = PreOutput(**expansion.model_dump(), meta=Meta(fingerprint=runtime))
        log.record("output", "returned", model=settings.model.name)
        return output
    raise PreError(LLM_OUTPUT_INVALID, "model output was not valid after retry", {"errors": errors})
