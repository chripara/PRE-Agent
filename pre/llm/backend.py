# >>> STORY-GUIDE  US-PRE-BASE-S00 - Walking skeleton
# Purpose:       Single seam between the engine and the LLM.
# Build:         LlmBackend Protocol.
#                FakeBackend returning scripted outputs (tests).
#                LlamaCppBackend wrapping llama_cpp.Llama (lazy import).
# Contract:      generate(system: str, user: str, grammar: object|None) -> str
#                count_tokens(text: str) -> int
#                embed(text: str) -> list[float] (raises if no embedding model)
# Pattern:       Protocol + two adapters; no base class hierarchy.
# Collaborates:  pipeline.py, llm/budget.py, concepts/resolver.py.
# Tests:         tests/llm/test_backend.py
# Assumptions:   Q-13.
# <<< STORY-GUIDE

# >>> STORY-GUIDE  US-PRE-E00-S06 - Grammar-constrained decoding
# Purpose:       Pass the grammar to the sampler on every call.
# Build:         LlamaCppBackend.generate passes grammar to create_completion.
# Contract:      grammar is required for LlamaCppBackend.generate (None -> error).
# Pattern:       Adapter detail.
# Collaborates:  llm/grammar.py.
# Tests:         tests/llm/test_grammar.py
# Assumptions:   A-6.
# <<< STORY-GUIDE

# >>> STORY-GUIDE  US-PRE-E00-S08 - Inference configuration lock
# Purpose:       Apply the locked parameters when loading and sampling.
# Build:         Build Llama(...) and completion kwargs only from InferenceLock.
# Contract:      no other code passes sampler arguments.
# Pattern:       Adapter detail.
# Collaborates:  config.py.
# Tests:         tests/test_repeatability.py
# Assumptions:   A-8.
# <<< STORY-GUIDE


class FakeBackend:
    pass
