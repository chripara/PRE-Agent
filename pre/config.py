# >>> STORY-GUIDE  US-PRE-BASE-S00 - Walking skeleton
# Purpose:       Load config/pre.yaml once into frozen settings.
# Build:         Settings dataclass; load_settings(path) -> Settings.
# Contract:      load_settings(path: Path) -> Settings; unknown keys -> PreError(INVALID_INPUT).
# Pattern:       Frozen dataclasses, one loader.
# Collaborates:  cli.py, pipeline.py, llm/backend.py.
# Tests:         tests/test_config.py
# Assumptions:   none.
# <<< STORY-GUIDE

# >>> STORY-GUIDE  US-PRE-E00-S08 - Deterministic inference configuration lock
# Purpose:       Pin inference parameters and expose them for logging.
# Build:         InferenceLock (Ollama options): num_thread, num_batch, num_ctx, num_gpu, seed, temperature=0, top_k, top_p, repeat_penalty; think=False.
#                as_ollama_options() -> dict sent with every request.
#                as_log_dict() for the per-run decision record.
# Contract:      InferenceLock (frozen); missing or extra keys rejected.
# Pattern:       Frozen dataclass inside Settings.
# Collaborates:  llm/backend.py, pipeline.py.
# Tests:         tests/test_config.py::test_inference_lock_rejects_unknown_keys
# Assumptions:   A-21 (rope fixed by model), A-23.
# <<< STORY-GUIDE

# >>> STORY-GUIDE  US-PRE-E13-S04 - Confidence-based model tiering
# Purpose:       Tier -> model path table.
# Build:         tiers: {0: ModelSpec, 1: ModelSpec | None, 2: ModelSpec | None}.
# Contract:      ModelSpec(name: Ollama tag e.g. 'qwen3:14b', digest: expected sha256 digest). Tier 0 only for now (Q-25).
# Pattern:       Part of Settings.
# Collaborates:  concepts/tiering.py, llm/backend.py.
# Tests:         tests/concepts/test_tiering.py
# Assumptions:   Q-13, Q-20.
# <<< STORY-GUIDE

# >>> STORY-GUIDE  US-PRE-E12-S01 - Deterministic output content guardrail
# Purpose:       Guardrail on/off and policy.
# Build:         guardrail: enabled (default False), policy remove|reject, terms_path.
# Contract:      GuardrailSettings.
# Pattern:       Part of Settings.
# Collaborates:  guardrail.py.
# Tests:         tests/test_guardrail.py
# Assumptions:   none.
# <<< STORY-GUIDE


def load_settings(path):
    raise NotImplementedError("US-PRE-BASE-S00")
