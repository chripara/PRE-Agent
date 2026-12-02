# Story breakdown

> **Summary.** One section per story: understanding, criteria (C1.. stated, Ci.. inferred), work pieces and files, assumptions, gaps.
> All 20 stories have stated criteria; inferred items fill what the missing v2 baseline would have defined.
> `US-PRE-BASE-S00` is the walking-skeleton story (Q-2 accepted), not in the backlog. Round 2: runtime is Ollama (Q-14).

Status of every story: `todo` (the backlog has no status field; assumed, A-1).

## US-PRE-BASE-S00 - Walking skeleton (proposed, Q-2)
| | |
|---|---|
| Understanding | Minimal end-to-end path that v2 would have provided: HTTP service -> pipeline -> fake/real LLM -> validated output JSON, plus error codes, config, decision log, health, retry-once. |
| Criteria | Ci1 `POST /v1/refine` returns valid output JSON using the fake backend. Ci2 Invalid model output is retried once, then `LLM_OUTPUT_INVALID` (HTTP 502). Ci3 `GET /v1/health` returns status JSON. Ci6 requests are processed one at a time. Ci4 Every pipeline step writes a decision-log record. Ci5 Error codes: `INVALID_INPUT`, `MODEL_INCOMPATIBLE`, `LLM_OUTPUT_INVALID`, `RESOURCE_NOT_FOUND`. *(all inferred)* |
| Work -> files | `pre/api.py`, `pre/pipeline.py`, `pre/schema.py`, `pre/errors.py`, `pre/config.py`, `pre/decision_log.py`, `pre/llm/backend.py`, `pre/health.py` |
| Assumptions | A-2 v2 not present; A-3 (R3) HTTP service only, FastAPI pending A-02; A-4 output fields (Q-17) |
| Gaps | Bind address and auth (Q-29); status codes (Q-30) |

## US-PRE-E00-S05 - System-prompt / template versioning and pinning
| | |
|---|---|
| Understanding | Every prompt template has a semver `prompt_version`; reproducibility key = model hash + quant + llama-cpp version + prompt_version + seed. |
| Criteria | C1 template carries `prompt_version`; recorded in output and decision log. C2 reproducibility key defined as the 5-tuple. C3 template change requires version bump + golden regen. C4 test: same input/version/seed -> identical output; bump flagged by golden-diff gate. Ci1 a test fails if a template's content hash changed without a version bump. |
| Work -> files | `prompts/system.yaml`, `pre/llm/prompts.py`, `pre/schema.py` (meta), `tests/golden/` header, `tests/llm/test_prompts.py`, `tests/test_golden_gate.py` |
| Assumptions | A-5 templates in YAML with `prompt_version` and content hash; minimal golden gate here, regeneration in E11-S02 (Q-10) |
| Gaps | C3/C4 refer to E11-S02 (p1) from an mvp story (Q-10) |

## US-PRE-E00-S06 - Grammar-constrained JSON decoding
| | |
|---|---|
| Understanding | Build a JSON-schema/GBNF grammar from the Pydantic output model and pass it to the sampler on every call, so output is always structurally valid. |
| Criteria | C1 grammar derived from model, supplied every call. C2 only contract-shaped JSON possible. C3 retry-once only for semantic failures; `LLM_OUTPUT_INVALID` ~0 on fixtures. C4 CI regenerates grammar; drift fails. Ci1 grammar file checked in (`pre/llm/output.gbnf`) with a test comparing to fresh generation. |
| Work -> files | `pre/llm/grammar.py`, `pre/llm/backend.py`, `pre/pipeline.py` (retry path), `tests/llm/test_grammar.py` |
| Assumptions | A-6 (R2) pass `PreOutput.model_json_schema()` as Ollama `format` on every call; Ollama turns it into a grammar. Drift check = pytest comparing a checked-in schema snapshot, run in CI (A-01 approved) |
| Difference from story | Story names GBNF / llama-cpp JSON-schema; with Ollama (Q-14) the schema goes through `format`. Same guarantee, different mechanism |
| Gaps | C3 rate target needs a fixture set and a real model; fake backend cannot prove it (Q-13) |

## US-PRE-E00-S07 - Model & runtime integrity / version pinning
| | |
|---|---|
| Understanding | Check the model's digest on load against the pinned value; record the full runtime fingerprint in output, log and health. |
| Criteria | C1 (R2) Ollama model digest (sha256) vs `config/pre.yaml`; mismatch -> `MODEL_INCOMPATIBLE` with expected/actual logged. C2 output + log record model_name, model_sha256, quantization, runtime, runtime_version, prompt_version, seed (Q-23). C3 health exposes fingerprint. Ci1 model not pulled -> `MODEL_INCOMPATIBLE`. Ci2 missing expected digest -> `MODEL_INCOMPATIBLE` (fail closed, Q-13 answered). |
| Difference from story | No GGUF file or `.sha256` sidecar with Ollama; Ollama stores blobs by sha256 and reports the digest. `llama_cpp_version` replaced by `runtime_version` (Q-23) |
| Work -> files | `pre/llm/integrity.py`, `pre/schema.py` (`Fingerprint`), `pre/health.py`, `tests/llm/test_integrity.py` |
| Assumptions | A-7 (R2) quantization from Ollama `show` (`details.quantization_level`) |
| Gaps | Health endpoint built by BASE-S00 (`GET /v1/health`) |

## US-PRE-E00-S08 - Deterministic inference configuration lock
| | |
|---|---|
| Understanding | Pin Ollama options (num_thread, num_batch, num_ctx, num_gpu, seed, temperature 0, top_k, top_p, repeat_penalty) and server setting `OLLAMA_NUM_PARALLEL=1`; log per run; document GPU float non-determinism; prove 20 identical runs. |
| Criteria | C1 values pinned in config and logged per run. C2 documentation of multi-thread non-determinism and supported profile. C3 20 runs -> byte-identical JSON. Ci1 config loader rejects unknown or missing inference keys. |
| Work -> files | `pre/config.py` (`InferenceLock`), `config/pre.yaml`, `docs/reproducibility.md`, `tests/test_config.py`, `tests/test_repeatability.py` |
| Assumptions | A-8 C3 runs with the fake backend in unit tests and with a real model in an opt-in marker `@pytest.mark.model` (Q-13) |
| Gaps | Rope parameters are not Ollama request options (fixed by the model); recorded as pinned by the model digest (A-21) |

## US-PRE-E00-S09 - Context-window / token-budget management
| | |
|---|---|
| Understanding | Count tokens of all context parts before inference; reduce deterministically when over `n_ctx`; fail fast if user text alone does not fit. |
| Criteria | C1 total = system + SSA + user + reserved output computed first. C2 reduction order: keep user text, then controls, then SSA, then preset notes; never cut system prompt. C3 user text alone too big -> `INVALID_INPUT` (context overflow). Ci1 each reduction logged. |
| Work -> files | `pre/llm/budget.py`, `tests/llm/test_budget.py` |
| Assumptions | A-9 (R2) `OllamaBackend.count_tokens` = dry call with `num_predict: 0`, reads `prompt_eval_count` (Q-24); fake backend counts words |
| Gaps | Resolved: order user text > controls > grounding > SSA > preset notes (Q-12) |

## US-PRE-E01-S06 - Named-entity iconic-attribute preservation
| | |
|---|---|
| Understanding | System prompt rule: keep iconic attributes of named figures; fixtures for Hercules and Zeus. |
| Criteria | C1 explicit rule in system prompt. C2 fixtures Hercules/Zeus, generic expansion fails. C3 formalizes existing production rule. C4 KB attributes authoritative when present (E13). |
| Work -> files | `prompts/system.yaml`, `tests/fixtures/entities/`, `tests/test_entity_preservation.py` |
| Assumptions | A-10 C2 checked by keyword presence on output; C4 delivered by E13-S03 (Q-9) |
| Gaps | mvp story depends on p1 epic for C4 (Q-9); "existing production system prompt" not provided (Q-1) |

## US-PRE-E02-S04 - Prompt-injection resistance and input sanitization
| | |
|---|---|
| Understanding | Treat user text and SSA as data: delimit them, sanitize known patterns, adversarial fixtures. |
| Criteria | C1 delimited data sections + system rule. C2 sanitization neutralizes known patterns and control sequences. C3 adversarial suite (override, role-swap, JSON-escape, fence) -> contract kept, logged. C4 grammar is backstop. |
| Work -> files | `pre/sanitize.py`, `prompts/system.yaml` (data rule), `pre/llm/prompts.py` (delimiters), `tests/test_sanitize.py`, `tests/fixtures/adversarial/` |
| Assumptions | A-11 pattern list as YAML constants in `pre/constants.py` |
| Gaps | Resolved: escape, keep the text, log (Q-18) |

## US-PRE-E07-S03 - Hallucinated-resource validation
| | |
|---|---|
| Understanding | Check every LLM-suggested LoRA, ControlNet type and style preset against a versioned catalog; drop invented ones, error only if the user asked for it. |
| Criteria | C1 post-LLM check of `lora[].id`, `controlnet[].type`, `style_presets[]`. C2 unknown -> dropped + logged; user-requested unknown -> `RESOURCE_NOT_FOUND`. C3 optional catalog in system prompt. C4 fixture `cyberpunk_v9` dropped. |
| Work -> files | `pre/catalog.py`, `data/catalog.yaml`, `tests/test_catalog.py` |
| Assumptions | A-12 C3 skipped (optional) to keep prompt short |
| Gaps | Story says "checkpoint token" in the statement but not in criteria; assumed out (A-12) |

## US-PRE-E10-S02 - Robust JSON extraction
| | |
|---|---|
| Understanding | Recover the first complete JSON object from noisy output before validation. |
| Criteria | C1 handles fences, prefix and suffix text. C2 runs before validation, after grammar. C3 none found -> retry, then `LLM_OUTPUT_INVALID`. C4 fixtures: fenced, prose, double object (first wins, logged). |
| Work -> files | `pre/llm/extract.py`, `tests/llm/test_extract.py` |
| Assumptions | — |
| Gaps | With grammar active, noise is impossible; extractor only matters when grammar is off (Q-16) |

## US-PRE-E11-S01 - Expansion-quality evaluation harness
| | |
|---|---|
| Understanding | Offline rubric scoring of fixtures; aggregate threshold gates CI. |
| Criteria | C1 rubric checks (entities present, no contradiction, required fields non-null, negatives, no banned/duplicate tokens). C2 offline, optional LLM judge. C3 per-fixture + aggregate score; CI fails below baseline. |
| Work -> files | `pre/eval/rubric.py`, `pre/eval/harness.py`, `pre/api.py` (`POST /v1/eval/run`), `eval/baseline.json`, `tests/eval/test_rubric.py` |
| Assumptions | A-13 "no contradiction" = no `is_NOT` term of the input scene; LLM judge deferred (Q-21) |
| Gaps | "contradiction with stated scene" has no rule (A-13) |

## US-PRE-E11-S02 - Golden-output regeneration and approval
| | |
|---|---|
| Understanding | `--regenerate-golden` writes candidates + diff; baseline replaced only after explicit approval. |
| Criteria | C1 regenerate + diff, no overwrite without approval. C2 blocked unless fingerprint changes recorded in header. C3 CI compares within envelope (E11-S03). Ci1 (R3) approval = separate `POST /v1/golden/approve` call. |
| Difference from story | Story names a `--regenerate-golden` flag; with HTTP only (Q-5b) it is `POST /v1/golden/regenerate` |
| Work -> files | `pre/eval/golden.py`, `pre/api.py` (golden endpoints), `tests/golden/`, `tests/eval/test_golden.py` |
| Assumptions | A-14 (R3) approval is an endpoint call made by a person (Q-29 auth) |
| Gaps | Cycle with E11-S03 (Q-11) |

## US-PRE-E11-S03 - Reproducibility envelope
| | |
|---|---|
| Understanding | Define envelope key; hash equality only inside one envelope; semantic checks across envelopes. |
| Criteria | C1 documented envelope tuple. C2 cross-envelope = rubric + schema. C3 CI runs hash test in one envelope, semantic across. Ci1 `envelope_key()` function. |
| Work -> files | `docs/reproducibility.md`, `pre/eval/envelope.py`, `tests/eval/test_envelope.py` |
| Assumptions | A-15 (R2) hardware class = GPU name + VRAM + driver + Ollama version, e.g. `rtx5070ti-16g/ollama-x.y` |
| Gaps | R2: CI has no GPU and no Ollama, so CI runs the fake-backend tests; hash test inside the GPU envelope runs locally with `-m model` |

## US-PRE-E11-S04 - Entity-interpretation correctness eval
| | |
|---|---|
| Understanding | For KB-resolved entities, `is` attributes must appear and `is_NOT` must be absent. |
| Criteria | C1 is/is_NOT check. C2 name alone fails. C3 failure -> retry or tier escalation, logged. C4 offline against versioned KB. |
| Work -> files | `pre/eval/entity_check.py`, `tests/eval/test_entity_check.py` |
| Assumptions | A-16 (R2, agent's decision on Q-19) at least 2 `is` attributes present (all, if the entry has fewer than 2) and no `is_NOT` |
| Gaps | Resolved by Q-19 decision |

## US-PRE-E12-S01 - Deterministic output content guardrail
| | |
|---|---|
| Understanding | Configurable banned terms applied after generation; remove or reject, logged; off by default. |
| Criteria | C1 list applied after generation, remove or reject per policy. C2 offline rule-based. C3 disabled by default, documented. |
| Work -> files | `pre/guardrail.py`, `data/banned_terms.yaml`, `tests/test_guardrail.py` |
| Assumptions | A-17 whole-word, case-insensitive matching |
| Gaps | — |

## US-PRE-E13-S01 - Concept knowledge base
| | |
|---|---|
| Understanding | Versioned offline YAML KB of entities with is / is_NOT attributes. |
| Criteria | C1 entry fields. C2 zeus example. C3 offline load, `kb_version` in output. Ci1 load rejects duplicate ids/aliases. |
| Work -> files | `pre/concepts/kb.py`, `data/kb/concepts.yaml`, `tests/concepts/test_kb.py` |
| Assumptions | A-18 YAML file, no database (Q-6) |
| Gaps | — |

## US-PRE-E13-S02 - Concept resolution layer
| | |
|---|---|
| Understanding | Find entity spans in the input and map them to KB ids before the LLM; confidence; unknown spans. |
| Criteria | C1 extraction + exact/alias match + embedding fallback. C2 confidence; `unknown`. C3 deterministic, before LLM, logged. |
| Work -> files | `pre/concepts/resolver.py`, `tests/concepts/test_resolver.py` |
| Assumptions | A-19 gazetteer + capitalized spans (Q-7 yes); embedding fallback through Ollama `/api/embed`, off until an embedding model is configured (Q-8 yes, Q-26) |
| Gaps | "NER" would need a new library (Q-7) |

## US-PRE-E13-S03 - Authoritative grounding block
| | |
|---|---|
| Understanding | Inject is / is_NOT per resolved entity into the context; priority user > KB > model memory. |
| Criteria | C1 grounding block per entity, marked authoritative. C2 priority rule in system prompt. C3 never overrides user's scene. Ci1 delivers E01-S06 C4. |
| Work -> files | `pre/concepts/grounding.py`, `prompts/system.yaml`, `tests/concepts/test_grounding.py` |
| Assumptions | — |
| Gaps | Budget priority (Q-12) |

## US-PRE-E13-S04 - Confidence-based model tiering
| | |
|---|---|
| Understanding | Pure function from resolutions to tier 0/1/2; fall back if one model. |
| Criteria | C1 router rules. C2 pure function, tier and model recorded. C3 single-model fallback logged. |
| Work -> files | `pre/concepts/tiering.py`, `config/pre.yaml` (tiers), `tests/concepts/test_tiering.py` |
| Assumptions | A-20 thresholds 0.9 / 0.6 (Q-20 yes). R2: only Tier 0 configured (`qwen3:14b`); tiers 1/2 empty, so escalation is logged as unavailable (Q-25) |
| Gaps | "thin/partial entry" undefined (Q-20) |

## US-PRE-E13-S05 - Concept provenance & KB versioning in output
| | |
|---|---|
| Understanding | Per entity: source, confidence, kb_version, model_tier, seed in output. |
| Criteria | C1 fields. C2 enough to reproduce with same KB + fingerprint. |
| Work -> files | `pre/schema.py` (`Provenance`), `pre/pipeline.py`, `tests/test_provenance.py` |
| Assumptions | — |
| Gaps | — |
