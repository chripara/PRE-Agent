# >>> STORY-GUIDE  US-PRE-E13-S02 - Concept resolution layer
# Purpose:       Map input spans to KB concepts before the LLM.
# Build:         find_spans(text) via alias gazetteer + capitalized spans.
#                resolve(text, kb, backend|None) -> list[Resolution]; embedding fallback via backend.embed (Ollama /api/embed) only if an embedding model is configured (Q-26).
# Contract:      Resolution(span, canonical_id|None, confidence: float, method exact|alias|embedding|unknown).
# Pattern:       Pure functions.
# Collaborates:  concepts/kb.py, llm/backend.py, pipeline.py.
# Tests:         tests/concepts/test_resolver.py
# Assumptions:   Q-7, Q-8.
# <<< STORY-GUIDE


def resolve(text, kb, backend=None):
    raise NotImplementedError("US-PRE-E13-S02")
