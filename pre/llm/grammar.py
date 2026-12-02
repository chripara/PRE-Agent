# >>> STORY-GUIDE  US-PRE-E00-S06 - Grammar-constrained JSON decoding
# Purpose:       Derive the decoding grammar from PreOutput so it cannot drift.
# Build:         output_json_schema() from PreOutput.model_json_schema().
#                build_format() -> dict: the JSON schema passed as Ollama 'format' (Ollama converts it to a grammar).
#                Checked-in schema snapshot pre/llm/output.schema.json + drift test.
# Contract:      build_format() -> dict; output_json_schema() -> dict.
# Pattern:       Plain functions.
# Collaborates:  schema.py, llm/backend.py.
# Tests:         tests/llm/test_grammar.py::test_grammar_matches_schema
# Assumptions:   A-6; CI needs A-01.
# <<< STORY-GUIDE


def output_json_schema():
    raise NotImplementedError("US-PRE-E00-S06")
