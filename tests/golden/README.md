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
bump. `envelope_key` is the reproducibility
envelope the output was approved in (US-PRE-E11-S03, docs/reproducibility.md): inside it the output
must match by hash, elsewhere by schema + rubric (`python -m pre.eval.harness --golden`); `null`
means it is checked only semantically.

## Regenerating and approving (US-PRE-E11-S02)
1. `POST /v1/golden/regenerate` (body `{"fixtures": [...]}` optional) runs the fixtures through the
   model and writes candidates to `.golden-candidates/<id>/` (not tracked by git). It returns the
   folder, a unified diff against these files and, per fixture, `changes`: which of `model_sha256`,
   `quantization`, `runtime_version`, `prompt_version` and `envelope_key` differ, from and to. The
   files here are not touched.
2. A person reads the diff and calls `POST /v1/golden/approve` with `{"candidates_dir", "approver"}`.
   The candidates replace these files with `approved_by` set and `changes` kept in the header.
   It is refused (409 GOLDEN_UNRECORDED, nothing written) when a header's `changes` does not match
   its fingerprint, or when the output changed with no recorded change.

`zeus_dawn.json` is a placeholder: its `expected` output is the fake backend's reply and its
runtime fields are null, because no real model run exists yet. Regenerate and approve it on the PC
with Ollama to replace it.
