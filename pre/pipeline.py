"""The refine pipeline: one function that runs every step in order.

How it works:
1. Start a decision-log run and load the versioned system prompt.
2. Verify the model and log the runtime fingerprint, including prompt version and seed (a
   rejected model is logged with expected/actual digest and stops the run before any
   generation); log the locked inference profile used for this run.
3. Fit the context into the token budget (US-PRE-E00-S09): measure system prompt + user
   message against ``num_ctx - num_predict``; drop optional parts in a fixed, logged order;
   fail with INVALID_INPUT (context_overflow) if the user text alone does not fit.
4. Ask the backend for JSON constrained to the ``LlmExpansion`` schema (US-PRE-E00-S06);
   extract the first JSON object from the reply, ignoring formatting noise (US-PRE-E10-S02;
   more than one object is logged, the first wins), and validate it.
5. A reply with no JSON object, or one that fails validation (what the grammar cannot
   express, e.g. a value range), is retried once; then LLM_OUTPUT_INVALID.
6. Add ``meta`` (the fingerprint) and return ``PreOutput``.
Later stories add their steps here (sanitize, resolve, tier, catalog, guardrail...).
"""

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

from dataclasses import asdict

from pydantic import ValidationError

from pre.config import Settings
from pre.constants import LLM_OUTPUT_INVALID
from pre.decision_log import DecisionLog
from pre.errors import PreError
from pre.llm.backend import LlmBackend
from pre.llm.budget import ContextParts, fit
from pre.llm.extract import extract_json
from pre.llm.grammar import build_format
from pre.llm.integrity import fingerprint
from pre.llm.prompts import load_prompts
from pre.schema import LlmExpansion, Meta, PreOutput, RefineRequest

MAX_ATTEMPTS = 2


def context_parts(request: RefineRequest, system: str) -> ContextParts:
    """Collect the context of one request (system prompt, text, controls, SSA)."""
    return ContextParts(
        system=system, text=request.text, controls=request.controls.model_dump(), ssa=request.ssa
    )


def run(
    request: RefineRequest, settings: Settings, backend: LlmBackend, log: DecisionLog
) -> PreOutput:
    """Refine one prompt.

    Does: calls the backend (at most twice, each call with the decoding schema) and writes a
    decision-log record per step.
    Takes: the validated request, settings, a backend and the decision log.
    Returns: ``PreOutput`` with the model's expansion and ``meta``.
    Fails with: INVALID_INPUT when the prompt file was edited without a new hash or the user
    text does not fit the context (``details.reason``: context_overflow);
    MODEL_INCOMPATIBLE when the model is not the pinned one; LLM_OUTPUT_INVALID after two
    replies without a JSON object or failing validation (``details``: errors per attempt,
    structural = at least one reply had no JSON object); backend errors pass through.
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
    log.record("input", "accepted", chars=len(request.text), ssa_keys=sorted(request.ssa))
    lock = settings.inference
    parts = fit(context_parts(request, prompts.text), lock.num_ctx, lock.num_predict, backend, log)
    system, user = parts.system, parts.user_message()
    errors: list[str] = []
    schema = build_format()
    for attempt in range(1, MAX_ATTEMPTS + 1):
        raw = backend.generate(system, user, schema)
        try:
            data, objects = extract_json(raw)
        except PreError:
            errors.append("NoJsonObject")
            log.record("validate", "rejected", attempt=attempt, error="NoJsonObject")
            continue
        if objects > 1:
            log.record("extract", "first_object_wins", attempt=attempt, objects=objects)
        try:
            expansion = LlmExpansion.model_validate(data)
        except ValidationError:
            errors.append("ValidationError")
            log.record("validate", "rejected", attempt=attempt, error="ValidationError")
            continue
        log.record("validate", "accepted", attempt=attempt)
        output = PreOutput(**expansion.model_dump(), meta=Meta(fingerprint=runtime))
        log.record("output", "returned", model=settings.model.name)
        return output
    raise PreError(
        LLM_OUTPUT_INVALID,
        "model output was not valid after retry",
        {"errors": errors, "structural": "NoJsonObject" in errors},
    )
