# >>> STORY-GUIDE  US-PRE-BASE-S00 - Walking skeleton
# Purpose:       One function that runs all steps in order.
# Build:         run(request, settings, backend, log) -> PreOutput.
#                Retry-once on validation failure, then LLM_OUTPUT_INVALID.
# Contract:      run(request: Request, settings: Settings, backend: LlmBackend, log: DecisionLog) -> PreOutput.
#                Request(text, ssa: dict[str,str], controls).
# Pattern:       Orchestrator function, steps are plain calls (no chain classes).
# Collaborates:  api.py (caller), every engine module.
# Tests:         tests/test_pipeline.py
# Assumptions:   Q-15, Q-17.
# <<< STORY-GUIDE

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


def run(request, settings, backend, log):
    raise NotImplementedError("US-PRE-BASE-S00")
