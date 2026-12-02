# Catalog fixtures (US-PRE-E07-S03)

One JSON file per grounding case, same contract as the entity fixtures (`../README.guide.md`)
plus `kept` and `dropped`, the resource ids per kind (`lora`, `controlnet`, `style_presets`)
that must survive or be removed when checked against the test catalog in `tests/conftest.py`:

```json
{"input": "...", "must_contain": ["neon"], "must_not_contain": [], "fake_output": "<model reply JSON>", "kept": {"lora": ["film_grain"]}, "dropped": {"lora": ["cyberpunk_v9"]}}
```

The resource is only mentioned in `input`, not requested in `controls`, so it is a model guess:
dropped and logged, never RESOURCE_NOT_FOUND. `tests/test_catalog.py::test_cyberpunk_v9_fixture`
runs each file through the pipeline with the fake backend.
