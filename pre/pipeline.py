"""The refine pipeline: one function that runs every step in order.

How it works:
1. Start a decision-log run and load the versioned system prompt.
2. Verify the model and log the runtime fingerprint, including prompt version and seed (a
   rejected model is logged with expected/actual digest and stops the run before any
   generation); log the locked inference profile used for this run.
3. Sanitize the user text and SSA values (US-PRE-E02-S04): control characters removed,
   section markup escaped, instruction phrases quoted; findings logged. Then resolve named
   entities in the sanitized text against the KB (US-PRE-E13-S02, no model call): each span
   gets a canonical_id or ``unknown`` and a confidence; all resolutions are logged. The KB's
   ``is`` / ``is_NOT`` facts for the resolved concepts go into the ``grounding`` field of the
   data section as an authoritative block (US-PRE-E13-S03); ``is_NOT`` items the user text
   names are left out, so the user's scene wins; concepts and left-out items are logged.
   Choose the model tier from the resolutions (US-PRE-E13-S04): Tier 0 when every entity is a
   high-confidence KB hit, 1 for a partial entry, 2 for an unknown name; an unconfigured tier
   falls back to the highest configured one and the log says escalation was unavailable.
   A chosen tier above 0 runs its own model (US-PRE-E13-S06): that model is verified against
   its pinned digest first (rejected -> MODEL_INCOMPATIBLE, before any generation) and its
   fingerprint goes into ``meta``; token counting and generation use that model.
4. Fit the context into the token budget (US-PRE-E00-S09): measure system prompt + user
   message against ``num_ctx - num_predict``; drop optional parts in a fixed, logged order;
   fail with INVALID_INPUT (context_overflow) if the user text alone does not fit.
5. Ask the backend for JSON constrained to the ``LlmExpansion`` schema (US-PRE-E00-S06);
   extract the first JSON object from the reply, ignoring formatting noise (US-PRE-E10-S02;
   more than one object is logged, the first wins), and validate it. The user data goes in a
   delimited data section the system prompt marks as scene description only.
6. A reply with no JSON object, or one that fails validation (what the grammar cannot
   express, e.g. a value range), is retried once; then LLM_OUTPUT_INVALID.
7. Ground resources in the versioned catalog (US-PRE-E07-S03): a resource the user asked
   for that the catalog lacks fails with RESOURCE_NOT_FOUND before any generation; after
   validation, every LoRA, ControlNet type and style preset the model suggested that is not in
   the catalog is dropped and logged.
8. Add ``meta`` (the fingerprint, the KB version, US-PRE-E13-S01, and the model tier,
   US-PRE-E13-S04; the KB is loaded once per run and logged) and ``entities``, one provenance
   entry per resolved span (US-PRE-E13-S05: source, confidence, kb_version, model_tier,
   seed), and return ``PreOutput``.
9. Check the interpretation of every KB-resolved entity (US-PRE-E11-S04,
   ``pre.eval.entity_check``): at least two ``is`` attributes present and no ``is_NOT``. The
   result is logged (``entity_check passed`` or ``failed`` with the missing and violating
   attributes). A failure is logged as ``escalation_not_run`` with the next configured tier
   (US-PRE-E13-S06; re-running on it is not automatic yet, Q-25), or ``escalation_unavailable``
   when no higher tier is configured, and the output is returned. It is not retried on the same
   tier: with the locked greedy profile the same prompt gives the same reply.
10. Apply the output content guardrail last (US-PRE-E12-S01, ``pre.guardrail``), only when
    enabled: banned terms are removed or the run is rejected, and the decision is logged.
"""

from dataclasses import asdict, replace
from typing import Literal

from pydantic import ValidationError

from pre.catalog import check_requested, ground, load_catalog
from pre.concepts.grounding import Grounding, grounding_block
from pre.concepts.kb import load_kb
from pre.concepts.resolver import Resolution, resolve
from pre.concepts.tiering import choose_tier
from pre.config import Settings
from pre.constants import LLM_OUTPUT_INVALID
from pre.decision_log import DecisionLog
from pre.errors import PreError
from pre.eval.entity_check import check as check_entities
from pre.guardrail import apply as apply_guardrail
from pre.guardrail import load_terms
from pre.llm.backend import LlmBackend
from pre.llm.budget import ContextParts, fit
from pre.llm.extract import extract_json
from pre.llm.grammar import build_format
from pre.llm.integrity import fingerprint
from pre.llm.prompts import load_prompts
from pre.sanitize import sanitize
from pre.schema import LlmExpansion, Meta, PreOutput, Provenance, RefineRequest

MAX_ATTEMPTS = 2


def context_parts(request: RefineRequest, system: str, log: DecisionLog) -> ContextParts:
    """Collect the context of one request with text and SSA values sanitized.

    Logs one ``sanitize checked`` record with the findings per field (empty when clean).
    """
    text = sanitize(request.text)
    ssa = {key: sanitize(value) for key, value in request.ssa.items()}
    findings = {"text": text.findings} | {f"ssa.{k}": r.findings for k, r in ssa.items()}
    log.record("sanitize", "checked", findings={k: v for k, v in findings.items() if v})
    return ContextParts(
        system=system,
        text=text.text,
        controls=request.controls.model_dump(),
        ssa={key: result.text for key, result in ssa.items()},
    )


def provenance(
    resolutions: list[Resolution], grounding: Grounding, kb_version: str, tier: int, seed: int
) -> list[Provenance]:
    """Return one ``Provenance`` per resolution, in text order (US-PRE-E13-S05).

    ``source`` is ``model`` for an unknown span, ``user`` for a concept whose ``is_NOT`` items
    the user text overrode (``grounding.skipped``), otherwise ``kb``.
    """
    entries = []
    for r in resolutions:
        source: Literal["kb", "model", "user"]
        if r.canonical_id is None:
            source = "model"
        elif r.canonical_id in grounding.skipped:
            source = "user"
        else:
            source = "kb"
        entries.append(
            Provenance(
                span=r.span,
                start=r.start,
                end=r.end,
                canonical_id=r.canonical_id,
                method=r.method,
                source=source,
                confidence=r.confidence,
                kb_version=kb_version,
                model_tier=tier,
                seed=seed,
            )
        )
    return entries


def run(
    request: RefineRequest, settings: Settings, backend: LlmBackend, log: DecisionLog
) -> PreOutput:
    """Refine one prompt.

    Does: calls the backend (at most twice, each call with the decoding schema) and writes a
    decision-log record per step.
    Takes: the validated request, settings, a backend and the decision log.
    Returns: ``PreOutput`` with the model's expansion and ``meta``.
    Fails with: INVALID_INPUT when the prompt file was edited without a new hash, the catalog
    or the KB is malformed, or the user text does not fit the context (``details.reason``:
    context_overflow); RESOURCE_NOT_FOUND when ``controls`` names a resource the catalog does
    not have (before any generation);
    MODEL_INCOMPATIBLE when the Tier 0 model, or the model of the chosen higher tier, is not the
    pinned one; LLM_OUTPUT_INVALID after two
    replies without a JSON object or failing validation (``details``: errors per attempt,
    structural = at least one reply had no JSON object), or when the enabled guardrail
    rejects banned terms (``details.reason``: guardrail); backend errors pass through.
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
    catalog = load_catalog(settings.catalog_path)
    check_requested(request.controls, catalog, log)
    kb = load_kb(settings.kb_path)
    log.record("kb", "loaded", kb_version=kb.kb_version, concepts=len(kb.concepts))
    lock = settings.inference
    parts = context_parts(request, prompts.text, log)
    resolutions = resolve(parts.text, kb)
    log.record("resolve", "resolved", resolutions=[asdict(r) for r in resolutions])
    grounding = grounding_block(resolutions, kb, parts.text)
    log.record("grounding", "built", concepts=list(grounding.concepts), skipped=grounding.skipped)
    parts = replace(parts, grounding=grounding.text)
    choice = choose_tier(resolutions, settings.available_tiers())
    log.record(
        "tier",
        "chosen",
        tier=choice.tier,
        wanted=choice.wanted,
        reason=choice.reason,
        model=settings.model_for(choice.tier).name,
        kb_candidates=list(choice.kb_candidates),
    )
    if not choice.escalation_available:
        log.record("tier", "escalation_unavailable", wanted=choice.wanted, used=choice.tier)
    model = settings.model_for(choice.tier)
    if choice.tier != 0:
        try:
            runtime = fingerprint(
                model, backend, prompt_version=prompts.version, seed=settings.inference.seed
            )
        except PreError as exc:
            log.record("integrity", "rejected", tier=choice.tier, reason=exc.message, **exc.details)
            raise
        log.record("integrity", "verified", tier=choice.tier, **runtime.model_dump())
    entities = provenance(resolutions, grounding, kb.kb_version, choice.tier, lock.seed)
    parts = fit(parts, lock.num_ctx, lock.num_predict, backend, log, model.name)
    system, user = parts.system, parts.user_message()
    errors: list[str] = []
    schema = build_format()
    for attempt in range(1, MAX_ATTEMPTS + 1):
        raw = backend.generate(system, user, schema, model.name)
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
        output = PreOutput(
            **expansion.model_dump(),
            meta=Meta(fingerprint=runtime, kb_version=kb.kb_version, model_tier=choice.tier),
            entities=entities,
        )
        output = ground(output, catalog, request.controls, log)
        interpretation = check_entities(expansion, resolutions, kb, parts.text)
        if interpretation.passed:
            log.record("entity_check", "passed", concepts=len(grounding.concepts))
        else:
            log.record(
                "entity_check",
                "failed",
                missing=interpretation.missing,
                violating=interpretation.violating,
            )
            higher = [t for t in settings.available_tiers() if t > choice.tier]
            if higher:
                log.record(
                    "entity_check", "escalation_not_run", tier=choice.tier, next_tier=higher[0]
                )
            else:
                log.record("entity_check", "escalation_unavailable", tier=choice.tier)
        guard = settings.guardrail
        if guard.enabled and guard.terms_path is not None:
            output = apply_guardrail(output, guard, load_terms(guard.terms_path), log)
        log.record("output", "returned", model=model.name, tier=choice.tier)
        return output
    raise PreError(
        LLM_OUTPUT_INVALID,
        "model output was not valid after retry",
        {"errors": errors, "structural": "NoJsonObject" in errors},
    )
