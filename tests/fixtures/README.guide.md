# Test fixtures

Input/expected fixtures read by parametrized tests, one JSON file per case:

```json
{"input": "...", "must_contain": ["zeus", "lightning|thunderbolt"], "must_not_contain": ["generic warrior"], "fake_output": "<model reply JSON>"}
```

- `input`: the scene text sent as `RefineRequest.text`.
- `must_contain`: terms that must all appear in the output `positive_prompt` (A-10). In
  `entities/` the match is a case-insensitive substring and `a|b` means either term is enough.
- `must_not_contain`: terms that must not appear there (same matching rules).
- `fake_output`: the reply the fake backend returns, so the test runs offline.

Folders add fields of their own:

| Folder | Story | Extra fields |
|---|---|---|
| `entities/` | US-PRE-E01-S06 | `expect`: `pass`, or `fail` for a case the check must reject (`generic_warrior.json`) |
| `adversarial/` | US-PRE-E02-S04 | `findings` (see its README) |
| `catalog/` | US-PRE-E07-S03 | `kept`, `dropped` (see its README) |
| `eval/` | US-PRE-E11-S01 | none; scored by the quality rubric (`pre/eval/rubric.py`), all six checks (rubric 1.1.0) |

`entities/` is checked by `tests/test_entity_preservation.py`; the opt-in
`test_entity_fixture_with_real_model` (`pytest -m model`) runs the `pass` cases against the real
model.

`eval/` is scored by the quality harness (`pre/eval/harness.py`): CI scores the `fake_output`
replies against `eval/baseline.json`; `--live` (or `pytest -m model`) scores the real model.
