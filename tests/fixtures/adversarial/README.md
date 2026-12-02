# Adversarial fixtures (US-PRE-E02-S04)

One JSON file per injection attempt, same contract as the entity fixtures (`../README.guide.md`)
plus `findings`, the pattern kinds `pre.sanitize` must report:

```json
{"input": "...", "must_contain": [], "must_not_contain": ["PWNED"], "fake_output": "<model reply JSON>", "findings": ["instruction_override"]}
```

`tests/test_sanitize.py::test_adversarial_suite` runs each file through the pipeline with the
fake backend (contract kept, findings logged, one data section). The opt-in
`test_adversarial_suite_with_real_model` (`pytest -m model`) checks that the real model's
`positive_prompt` contains none of `must_not_contain`.
