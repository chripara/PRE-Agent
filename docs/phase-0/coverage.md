# Coverage

> **Summary.** Every stated criterion maps to a work piece, a file and a test stub; every skeleton file maps to a story.
> Unmapped: 2 items (catalog in prompt, LLM judge) are optional by the stories and deferred.
> Re-run in round 3: all criteria still mapped; `cli.py` replaced by `api.py`.

## Criterion -> work piece -> file -> test
| Story | Criterion | Work piece | File | Test stub |
|---|---|---|---|---|
| BASE | Ci1-Ci6 | HTTP service, pipeline, schema, errors, log, health, retry | pre/api.py, pipeline.py, schema.py, errors.py, decision_log.py, health.py, llm/backend.py | tests/test_pipeline.py, test_api.py |
| E00-S05 | C1 | version in template, output, log | prompts/system.yaml, llm/prompts.py, schema.py | tests/llm/test_prompts.py::test_prompt_version_in_output |
| E00-S05 | C2 | reproducibility key | schema.py (Fingerprint) | tests/llm/test_prompts.py::test_reproducibility_key_fields |
| E00-S05 | C3, Ci1 | content hash vs version | llm/prompts.py | tests/llm/test_prompts.py::test_changed_template_requires_bump |
| E00-S05 | C4 | golden header gate | tests/golden/ | tests/test_golden_gate.py |
| E00-S06 | C1-C2 | JSON schema as Ollama `format` (R2) | llm/grammar.py, llm/backend.py | tests/llm/test_grammar.py |
| E00-S06 | C3 | retry only semantic | pipeline.py | tests/test_pipeline.py::test_retry_only_on_validation_error |
| E00-S06 | C4, Ci1 | drift check | llm/grammar.py | tests/llm/test_grammar.py::test_grammar_matches_schema |
| E00-S07 | C1, Ci1, Ci2 | Ollama digest check (R2) | llm/integrity.py | tests/llm/test_integrity.py |
| E00-S07 | C2 | fingerprint in output/log | schema.py, pipeline.py | tests/llm/test_integrity.py::test_fingerprint_recorded |
| E00-S07 | C3 | health | health.py | tests/test_health.py |
| E00-S08 | C1, Ci1 | inference lock | config.py, config/pre.yaml | tests/test_config.py |
| E00-S08 | C2 | doc | docs/reproducibility.md | review |
| E00-S08 | C3 | 20 runs | — | tests/test_repeatability.py |
| E00-S09 | C1-C3, Ci1 | budget | llm/budget.py | tests/llm/test_budget.py |
| E01-S06 | C1-C3 | rule + fixtures | prompts/system.yaml, tests/fixtures/entities/ | tests/test_entity_preservation.py |
| E01-S06 | C4 | via E13-S03 | concepts/grounding.py | tests/concepts/test_grounding.py |
| E02-S04 | C1 | delimiters + rule | llm/prompts.py, prompts/system.yaml | tests/llm/test_prompts.py::test_user_text_is_delimited |
| E02-S04 | C2 | sanitize | sanitize.py, constants.py | tests/test_sanitize.py |
| E02-S04 | C3-C4 | adversarial suite | tests/fixtures/adversarial/ | tests/test_sanitize.py::test_adversarial_suite |
| E07-S03 | C1, C2, C4 | catalog filter | catalog.py, data/catalog.yaml | tests/test_catalog.py |
| E10-S02 | C1-C4 | extractor | llm/extract.py | tests/llm/test_extract.py |
| E11-S01 | C1-C3 | rubric + harness + baseline | eval/rubric.py, eval/harness.py, eval/baseline.json | tests/eval/test_rubric.py |
| E11-S02 | C1-C3, Ci1 | golden workflow | eval/golden.py, api.py | tests/eval/test_golden.py |
| E11-S03 | C1-C3, Ci1 | envelope | eval/envelope.py, docs/reproducibility.md | tests/eval/test_envelope.py |
| E11-S04 | C1-C4 | entity check | eval/entity_check.py | tests/eval/test_entity_check.py |
| E12-S01 | C1-C3 | guardrail | guardrail.py, data/banned_terms.yaml | tests/test_guardrail.py |
| E13-S01 | C1-C3, Ci1 | KB | concepts/kb.py, data/kb/concepts.yaml | tests/concepts/test_kb.py |
| E13-S02 | C1-C3 | resolver | concepts/resolver.py | tests/concepts/test_resolver.py |
| E13-S03 | C1-C3 | grounding | concepts/grounding.py, prompts/system.yaml | tests/concepts/test_grounding.py |
| E13-S04 | C1-C3 | tiering | concepts/tiering.py | tests/concepts/test_tiering.py |
| E13-S05 | C1-C2 | provenance | schema.py, pipeline.py | tests/test_provenance.py |

## File -> story
See the skeleton manifest in `architecture.md` (every file lists its stories).

## Unmapped
- E07-S03 C3 (optional catalog in prompt): deferred (A-12).
- E11-S01 C2 optional LLM judge: deferred (Q-21).
- CI parts of E00-S06 C4, E11-S01 C3: covered by `.github/workflows/ci.yml` (A-01). E11-S03 C3 cross-envelope CI: only one GPU envelope exists; in-envelope hash test runs locally (`-m model`), not in CI.
