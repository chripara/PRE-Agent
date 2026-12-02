"""Decoding schema for grammar-constrained JSON (US-PRE-E00-S06).

The model's reply is constrained while it is generated: the JSON schema of ``LlmExpansion``
(the fields the model writes; ``meta`` is added by the engine) is sent as Ollama's ``format``
on every call, and Ollama turns it into a grammar for the sampler, so the reply can only be a
JSON object of the contract shape (A-6). A copy of the schema is checked in as
``pre/llm/output.schema.json``; a test compares it with a fresh one on every CI run, so the
schema can never drift from the Pydantic model. After changing ``LlmExpansion`` regenerate it
with ``python -m pre.llm.grammar``.

What the grammar cannot express (number ranges such as a LoRA weight between 0 and 2, empty
strings) is still checked by Pydantic after decoding; that is the only reason left for the
pipeline's one retry.
"""

import json
from pathlib import Path
from typing import Any

from pre.schema import LlmExpansion

SNAPSHOT = Path(__file__).with_name("output.schema.json")


def output_json_schema() -> dict[str, Any]:
    """Return the JSON schema of what the model must write (``LlmExpansion``)."""
    return LlmExpansion.model_json_schema()


def build_format() -> dict[str, Any]:
    """Return the value sent as Ollama ``format`` on every generation call (the JSON schema)."""
    return output_json_schema()


def schema_text(schema: dict[str, Any]) -> str:
    """Render a schema the way the snapshot file stores it (sorted keys, 2-space indent)."""
    return json.dumps(schema, indent=2, sort_keys=True) + "\n"


def write_snapshot(path: Path = SNAPSHOT) -> None:
    """Regenerate the checked-in schema snapshot from the Pydantic model."""
    path.write_text(schema_text(output_json_schema()), encoding="utf-8")


if __name__ == "__main__":
    write_snapshot()
    print(f"wrote {SNAPSHOT}")
