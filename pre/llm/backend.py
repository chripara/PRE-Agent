# >>> STORY-GUIDE  US-PRE-BASE-S00 - Walking skeleton
# Purpose:       Single seam between the engine and the LLM.
# Build:         LlmBackend Protocol.
#                FakeBackend returning scripted outputs (tests).
#                OllamaBackend: stdlib urllib calls to http://127.0.0.1:11434 (/api/chat, /api/show, /api/tags, /api/version, /api/embed); timeouts; connection error -> MODEL_INCOMPATIBLE.
# Contract:      generate(system: str, user: str, grammar: object|None) -> str
#                count_tokens(text: str) -> int (Ollama: dry call num_predict=0, prompt_eval_count; Q-24)
#                embed(text: str) -> list[float] (raises if no embedding model; Q-26)
#                runtime_info() -> {'runtime': 'ollama', 'runtime_version', 'digest', 'quantization'}
# Pattern:       Protocol + two adapters; no base class hierarchy.
# Collaborates:  pipeline.py, llm/budget.py, concepts/resolver.py.
# Tests:         tests/llm/test_backend.py
# Assumptions:   Q-13.
# <<< STORY-GUIDE

# >>> STORY-GUIDE  US-PRE-E00-S06 - Grammar-constrained decoding
# Purpose:       Pass the grammar to the sampler on every call.
# Build:         OllamaBackend.generate sends the JSON schema as 'format' on every /api/chat call.
# Contract:      schema is required for OllamaBackend.generate (None -> error).
# Pattern:       Adapter detail.
# Collaborates:  llm/grammar.py.
# Tests:         tests/llm/test_grammar.py
# Assumptions:   A-6.
# <<< STORY-GUIDE

# >>> STORY-GUIDE  US-PRE-E00-S08 - Inference configuration lock
# Purpose:       Apply the locked parameters when loading and sampling.
# Build:         Send 'options' and 'think' only from InferenceLock.as_ollama_options(); stream=false.
# Contract:      no other code passes sampler arguments.
# Pattern:       Adapter detail.
# Collaborates:  config.py.
# Tests:         tests/test_repeatability.py
# Assumptions:   A-8.
# <<< STORY-GUIDE


class FakeBackend:
    pass
