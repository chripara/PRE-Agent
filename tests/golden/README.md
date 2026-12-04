# Golden fixtures

One JSON file per fixture: an input, the approved output, and a header that says which
prompt and runtime produced it (US-PRE-E00-S05).

```json
{
  "header": {
    "fingerprint": {"model_name": "...", "model_sha256": "...", "quantization": "...",
                    "runtime": "ollama", "runtime_version": "...", "prompt_version": "1.0.0", "seed": 42},
    "prompt_sha256": "<content_sha256 of prompts/system.yaml at approval>",
    "envelope_key": null,
    "approved_by": null
  },
  "input": {"text": "..."},
  "expected": {"positive_prompt": "...", "...": "..."}
}
```

The gate (`tests/test_golden_gate.py`) fails when a fixture header does not match the active
prompt: a different `prompt_version` means the prompt was bumped and the fixtures must be
regenerated; the same version with a different `prompt_sha256` means the text changed without a
bump. Regeneration and approval come with US-PRE-E11-S02. `envelope_key` is the reproducibility
envelope the output was approved in (US-PRE-E11-S03, docs/reproducibility.md): inside it the output
must match by hash, elsewhere by schema + rubric (`python -m pre.eval.harness --golden`); `null`
means it is checked only semantically.

`zeus_dawn.json` is a placeholder: its `expected` output is the fake backend's reply and its
runtime fields are null, because no real model run exists yet. US-PRE-E11-S02 replaces it.
