# Architecture

> **Summary.** One Python package `pre`, one linear pipeline, one function per step; data in versioned YAML files.
> The LLM is a local Ollama server behind a three-method protocol, so everything is testable without a model (round 2).
> Conventions below are fixed for every story.

## Flow
See the diagram in `overview.md`. Order inside `pipeline.run()`: sanitize -> resolve -> tier -> build prompt (+grounding, budget) -> generate (grammar, locked config) -> extract -> validate -> catalog -> guardrail -> provenance -> output.

## Patterns per area
| Area | Pattern | Reason | Rejected alternative |
|---|---|---|---|
| Entry (controllers) | FastAPI app in `api.py`, thin handlers: validate request model, call `pipeline.run` / health / golden, return model. One exception handler maps `PreError` codes to HTTP status (R3) | Your answer Q-5b; Pydantic models already exist | stdlib `http.server` (no validation, no OpenAPI; more code); CLI (dropped) |
| Services | One orchestrator function `pipeline.run()` calling step functions in order | Readable, one place for the order | Chain-of-responsibility classes (pass-through layers) |
| Engines | Plain modules with pure functions (`sanitize`, `extract`, `budget`, `resolver`, `tiering`, `catalog`, `guardrail`) | Deterministic, easy to test | Plugin/strategy registry |
| LLM access | `LlmBackend` Protocol (`generate`, `count_tokens`, `embed`) with `OllamaBackend` (stdlib HTTP to `127.0.0.1:11434`) and `FakeBackend` | Tests without model; one real adapter; no client library (Q-14) | `ollama` Python package or httpx (new dependency for a few HTTP calls) |
| Repositories | Loader functions returning frozen dataclasses (`load_kb`, `load_catalog`, `load_prompts`) | Files, not a database | Repository classes |
| Schemas | Pydantic v2 models in `schema.py` (output contract) | Grammar is derived from them (E00-S06) | dataclasses + manual validation |
| Constants | `constants.py` (error codes, injection patterns, delimiters) | One place | Scattered literals |
| Helpers | None up front; add inside the module that needs it | Avoid a grab-bag `utils` | `utils.py` |
| Configuration | `config/pre.yaml` loaded once into a frozen `Settings` dataclass | Pinned values logged per run (E00-S08) | Env vars per setting |
| Errors | One `PreError(code, message, details)` exception; codes in `constants.py` | Structured output errors | Exception class per code |
| Logging | `decision_log.record(step, decision, **data)` writing JSONL | Stories ask for "decisions logged" | stdlib logging with free text |
| Tests | pytest, mirror of `pre/`, fake backend fixture in `tests/conftest.py`, opt-in `@pytest.mark.model` for real-model tests | Deterministic, offline | — |

## Folder tree
```
pre/                 package
  api.py pipeline.py schema.py config.py errors.py constants.py decision_log.py health.py
  sanitize.py catalog.py guardrail.py
  llm/               backend.py grammar.py integrity.py prompts.py budget.py extract.py
  concepts/          kb.py resolver.py grounding.py tiering.py
  eval/              rubric.py harness.py envelope.py golden.py entity_check.py
prompts/system.yaml  versioned prompt templates
data/                catalog.yaml banned_terms.yaml kb/concepts.yaml
config/pre.yaml      pinned settings
eval/baseline.json   pinned quality baseline
tests/               mirror of pre/ + fixtures/ + golden/
docs/                phase-0/, run-log/, reproducibility.md
.github/workflows/   ci.yml
```

## Skeleton manifest
| Path | Kind | Responsibility | Used by stories | Shared? | Stub/real |
|---|---|---|---|---|---|
| pre/api.py | entry | endpoints `/v1/refine`, `/v1/health`, `/v1/golden/*`, `/v1/eval/run`; error mapping | BASE, E00-S07, E11-S01, E11-S02 | yes | real (BASE): refine, health; (E11-S01): eval/run; (E11-S02): golden/regenerate, golden/approve |
| pre/pipeline.py | service | orchestrates all steps | BASE, E00-S06, E02-S04, E07-S03, E13-S02..S05, E12-S01 | yes | real (BASE; E00-S06: schema every call; E10-S02: extraction, retry on no object or validation; E00-S09: token budget; E02-S04: sanitize; E07-S03: requested check before generation, catalog grounding after validation; E13-S01: KB loaded and logged, kb_version in meta; E13-S02: resolve after sanitize, logged; E13-S03: grounding block into the context, logged; E13-S04: tier chosen and logged, model_tier in meta; E13-S05: entities provenance; E11-S04: entity_check logged, escalation_unavailable on failure; E12-S01: guardrail last, when enabled) |
| pre/schema.py | schema | RefineRequest, LlmExpansion (model-written), PreOutput (+meta), Fingerprint, Provenance | BASE, E00-S05, E00-S07, E13-S05 | yes | real (BASE, E00-S07: Fingerprint, E13-S01: Meta.kb_version, E13-S04: Meta.model_tier, E13-S05: Provenance, PreOutput.entities) |
| pre/config.py | config | Settings, InferenceLock | BASE, E00-S07, E00-S08, E13-S04, E12-S01 | yes | real (BASE, E00-S07: model.digest, E00-S08: InferenceLock, E00-S09: num_predict, E07-S03: catalog_path, E13-S01: kb_path, E13-S04: tiers, model_for, available_tiers, E11-S03: optional hardware_class, E12-S01: optional GuardrailSettings) |
| pre/errors.py | errors | PreError | BASE | yes | real |
| pre/constants.py | constants | error codes + HTTP status, delimiters, injection patterns | BASE, E02-S04 | yes | real (BASE; E02-S04: DATA_OPEN/DATA_CLOSE, INJECTION_PATTERNS) |
| pre/decision_log.py | logging | JSONL decision records | BASE (all) | yes | real |
| pre/health.py | entry | health report with fingerprint | BASE, E00-S07, E11-S03 | no | real (BASE, E00-S07, E11-S03: envelope_key) |
| pre/sanitize.py | engine | neutralize injection patterns | E02-S04 | no | real (E02-S04) |
| pre/catalog.py | repo+engine | load catalog, filter suggestions | E07-S03 | yes | real (E07-S03: load_catalog, check_requested, ground) |
| pre/guardrail.py | engine | banned-term filter | E12-S01 | no | real (E12-S01: load_terms, apply) |
| pre/llm/backend.py | adapter | LlmBackend protocol, Ollama + Fake | BASE, E00-S06, E00-S07, E00-S08 | yes | real (BASE): generate, runtime_version; (E00-S07): model_info, gpu_offload; (E00-S08): locked options; (E00-S06): schema as `format`; (E00-S09): count_tokens |
| pre/llm/grammar.py | engine | schema -> JSON schema for Ollama `format` | E00-S06 | no | real (E00-S06) |
| pre/llm/output.schema.json | data | checked-in decoding schema (drift test) | E00-S06 | no | real (E00-S06) |
| pre/llm/integrity.py | engine | model digest check, fingerprint | E00-S07 | no | real (E00-S07) |
| pre/llm/prompts.py | repo | load/verify templates, build context | BASE, E00-S05, E02-S04, E01-S06, E13-S03 | yes | real (E00-S05): load_prompts, PromptSet; (E02-S04): build_user_message; (E13-S03): grounding field documented |
| pre/llm/budget.py | engine | token budget and reduction | E00-S09 | no | real (E00-S09) |
| pre/llm/extract.py | engine | JSON extraction | E10-S02 | no | real (E10-S02) |
| pre/concepts/kb.py | repo | load KB | E13-S01, E13-S02, E11-S04 | yes | real (E13-S01: load_kb, KnowledgeBase.lookup) |
| pre/concepts/resolver.py | engine | spans -> concepts | E13-S02 | no | real (E13-S02: resolve, Resolution, Embedder protocol) |
| pre/concepts/grounding.py | engine | grounding block text | E13-S03 | no | real (E13-S03: grounding_block, Grounding) |
| pre/concepts/tiering.py | engine | tier router | E13-S04 | no | real (E13-S04: choose_tier, TierChoice) |
| pre/eval/rubric.py | engine | rubric checks | E11-S01 | no | real (E11-S01: score, RubricResult, RUBRIC_VERSION 1.0.0; E11-S04: entity_interpretation check, 1.1.0) |
| pre/eval/harness.py | service | run fixtures, score, compare baseline | E11-S01, E11-S03 | no | real (E11-S01: run_eval replay/live, Report, CLI; E11-S03: check_golden, --golden) |
| pre/eval/envelope.py | engine | envelope key | E11-S03, E11-S02 | no | real (E11-S03: envelope_key, conformance, expansion_sha256) |
| pre/eval/golden.py | service | regenerate, diff, approve | E11-S02 | no | real (E11-S02: regenerate, approve, recorded_changes, Regeneration) |
| pre/eval/entity_check.py | engine | is / is_NOT check | E11-S04 | no | real (E11-S04: check, EntityCheck) |
| prompts/system.yaml | data | system prompt + version | E00-S05, E01-S06, E02-S04, E13-S03 | yes | real (BASE text, E00-S05 version + hash, E02-S04 data rule, 1.1.0; E01-S06 entity rule, 1.2.0; E13-S03 grounding priority rule, 1.3.0) |
| data/catalog.yaml | data | valid resources | E07-S03 | yes | real shape, placeholder ids (Q-32) |
| data/banned_terms.yaml | data | guardrail list | E12-S01 | no | real (E12-S01: version 1.0.0, terms empty until brand/safety provides them) |
| data/kb/concepts.yaml | data | KB entries | E13-S01 | yes | real (E13-S01: kb_version 1.0.0, zeus, hercules) |
| config/pre.yaml | config | pinned settings | BASE, E00-S07, E00-S08, E13-S04, E12-S01 | yes | real (BASE, E00-S07: model.digest, E00-S08: inference, E07-S03: catalog_path, E13-S01: kb_path, E13-S04: tiers 1/2 null, E11-S03: hardware_class null, E12-S01: guardrail disabled) |
| eval/baseline.json | data | quality baseline | E11-S01 | no | real (E11-S01: rubric 1.0.0, aggregate 1.0 from the replay run; E11-S04: repinned at rubric 1.1.0, aggregate 1.0) |
| .github/workflows/ci.yml | CI | ruff, mypy, pytest on push/PR | E00-S06, E11-S01, E11-S03 | yes | real (A-01) |
| docs/reproducibility.md | doc | determinism profile, envelope | E00-S05, E00-S08, E11-S03 | yes | real (E00-S05 key, E00-S08 profile, E11-S03 envelope, cross-envelope policy, CI) |
| tests/** | tests | one stub per criterion | all | - | stub |

## Conventions
| Area | Convention | Example |
|---|---|---|
| Endpoints | `/v1/<noun>` or `/v1/<noun>/<verb>`, JSON in/out, versioned prefix | `POST /v1/refine` |
| Naming | modules and functions `snake_case`, classes `PascalCase`, constants `UPPER_SNAKE`; error codes are the spec's strings | `resolve_concepts()`, `PreError`, `MODEL_INCOMPATIBLE` |
| Structure | one module per responsibility; subpackage only for `llm`, `concepts`, `eval` | `pre/concepts/kb.py` |
| Errors | raise `PreError(code, msg, details)`; `api.py` maps it once (`ERROR_STATUS`): 400 malformed JSON, 422 INVALID_INPUT / RESOURCE_NOT_FOUND, 409 golden conflict, 429 BUSY, 502 LLM_OUTPUT_INVALID, 503 MODEL_INCOMPATIBLE, 504 LLM_TIMEOUT, 500 INTERNAL; body `{"error": {code, message, details}}` (Q-30) | `raise PreError(MODEL_INCOMPATIBLE, ..., {"expected": e, "actual": a})` |
| Data flow | steps take and return plain values or frozen dataclasses / Pydantic models; no global state; `Settings` and backend passed in | `extract_json(raw: str) -> dict` |
| Configuration | everything tunable in `config/pre.yaml`, loaded once by `load_settings(path)` | `settings.inference.num_thread` |
| Logging | `DecisionLog.record(step, decision, **data)`; one record per decision; no free-text logs | `log.record("catalog", "grounded", dropped={"lora": ["cyberpunk_v9"]})` |
| Lint | ruff check + ruff format + mypy strict; E501 ignored because guide blocks are long comments (R1) | `ruff check .` |
| Tests | `tests/<mirror>/test_<module>.py`; test names state behaviour; fake backend fixture; real model only with `-m model` | `test_unknown_lora_is_dropped` |
| Docstrings | Google style; headers per comment guide | — |
| Versions | data files carry `*_version` (semver) at top | `prompt_version: 1.0.0` |

## Deliberate duplications
- `catalog.py` and `guardrail.py` both match terms against lists; kept separate (different rules and owners).

## Decisions log
- R1: CLI + library, no HTTP (Q-5). YAML data, no DB (Q-6). Fake backend for tests. Walking skeleton story (Q-2).
- R2: Ollama runtime via stdlib HTTP, default model qwen3:14b, single tier; llama-cpp-python removed (Q-14). Target RTX 5070 Ti on Windows (Q-3, Q-4). CI on GitHub Actions without a model (A-01).
- R3: HTTP service only (FastAPI + uvicorn, pending A-02), bound to 127.0.0.1, one request at a time (single worker + lock) to keep Ollama deterministic; Python 3.11.
- R4: A-02 approved (fastapi, uvicorn, httpx dev); strictly one request at a time, concurrent -> 429 (Q-31); extra status codes 400/409/429/504/500 (Q-30).
- BASE-S00: (1) `LlmExpansion` (what the model writes) split from `PreOutput` (adds `meta`), so the E00-S06 schema covers only model-written fields. (2) uvicorn factory `pre.api:create_default_app` instead of a module-level app (no work at import). (3) BASE uses a minimal `load_system_prompt`; E00-S05 adds versioning.
- E00-S07: the pinned digest lives in `model.digest` (not `tiers.0`; the tier table is E13-S04's). `meta` = `{fingerprint}` (replaces BASE's `meta.model_name`). The pipeline verifies the model on every run before generation (one `/api/tags` + one `/api/version` call), no caching. `prompt_version` and `seed` are null until E00-S05 / E00-S08.
- E00-S08: `InferenceLock` uses Ollama option names (`num_thread`, `num_batch`, ...); `think` is a request field, the rest go in `options`. Logged with `dataclasses.asdict` (no `as_log_dict`). Values are an assumed profile for the target PC (num_thread 8, seed 42, greedy: temperature 0, top_k 1, top_p 1.0, repeat_penalty 1.0).
- E00-S05: `load_prompts` replaces BASE's `load_system_prompt`. The prompt file pins its text by `content_sha256`; 'changed without a bump' is enforced by the golden gate (header stores `prompt_version` + `prompt_sha256`), because one file cannot tell a deliberate hash update from a forgotten bump. The gate lives in `tests/test_golden_gate.py` until E11-S02 adds `pre/eval/golden.py`. `Fingerprint.prompt_version` and `seed` are now required.
- E00-S06: the decoding schema is `LlmExpansion`'s (what the model writes), not `PreOutput`'s as the grammar.py guide said, because `meta` is added by the engine (BASE-1). Checked-in artefact is `pre/llm/output.schema.json` (the guide's choice), not the breakdown's `output.gbnf`: Ollama builds the grammar. `LlmBackend.generate` takes the schema as a required argument. A reply that is not JSON fails at once (`details.structural: true`); only validation failures are retried, which changes BASE's 'one retry on invalid output'.
- E10-S02: `extract_json` uses `json.JSONDecoder.raw_decode` from each `{` instead of a hand-written brace scanner (string-aware, standard library). Per E10-S02 C3 a reply with no JSON object gets the one retry again, which reverses E00-S06's 'non-JSON fails at once'; noise around an object is recovered without a retry. New decision record `extract first_object_wins` (objects = count).
- E00-S09: the output reserve is `inference.num_predict` (new lock key, also caps the reply), so the budget is `num_ctx - num_predict`. `ContextParts` (budget.py) replaces `pipeline.build_user_message` and renders the same bytes; `grounding` and `preset_notes` are optional fields filled by later stories. `fit` re-measures the whole context after each drop (chat template tokens are not additive), at most five dry calls and only one when it fits.
- E02-S04: the user message is one JSON object between `DATA_OPEN`/`DATA_CLOSE`, rendered by `prompts.build_user_message` (moved there from `budget.ContextParts`, as the guide placed it). Sanitize escapes markup with look-alike characters and quotes instruction phrases in « » (Q-18: keep the text); only user text and SSA values are sanitized (controls are ids and constraints, see open points). Adversarial fixtures follow the shared fixtures contract, one file per attempt, plus `findings`. The data rule bumped `prompt_version` to 1.1.0 and regenerated the golden header.
- E01-S06: the entity rule names no figure and lists no attributes, so the real-model fixtures (Hercules, Zeus) test the model's own knowledge, not text copied from the prompt. The production prompt the story formalizes is not available (Q-1), so the rule is written from the story text. The guide block in `tests/fixtures/README.guide.md` was replaced by the shared contract and each folder's extra fields (file kept under its name, so no file is deleted); `entities/` adds `expect` and `a|b` alternatives. `prompt_version` 1.2.0, golden header regenerated.
- E13-S01: `kb_version` lives once at file level and is copied into each `Concept` (story C1 lists it per entry). The YAML keys `is` / `is_NOT` become `is_` / `is_not` in Python (`is` is a keyword). The name index holds each canonical_id and alias, lowercased with spaces collapsed; a name owned by two concepts fails the load. `meta.kb_version` is added now (data model: meta = fingerprint + kb_version + model_tier); `model_tier` comes with E13-S04. The KB is loaded per run like the prompt and catalog (no cache).
- E13-S02: "NER" is a gazetteer of KB ids and aliases plus capitalized spans with leading and trailing function words trimmed (A-19, Q-7); no new library. `Resolution` also carries `start`/`end` so E13-S05 can report spans. Confidence = KB confidence x method weight (exact 1.0, alias 0.95), or x cosine similarity for the embedding fallback (threshold 0.85). The fallback takes an `Embedder` (protocol) instead of a new `LlmBackend.embed` method, because no embedding model is chosen (Q-26) and the pipeline passes none; an Ollama embedder comes with that choice. Resolution runs on the sanitized text, after the sanitize step and before the token budget.
- E13-S03: the block goes into the existing `grounding` field of the JSON data section (E02-S04, E00-S09), not into the system prompt, so the system prompt stays fixed and versioned and the budget can drop the block (Q-12). The user cannot forge the field, because the user text is always a JSON string value. Line format follows the guide proposal, plus the concept's names in brackets. C3 is enforced in code as well as in the prompt: an `is_NOT` item that the user text names (whole words, case-insensitive) is left out and logged in `skipped`. `grounding_block` takes the user text as a third argument for that (the guide had two). `is` items are not filtered: "beardless Zeus" against "bearded" is left to the prompt's priority rule. `prompt_version` 1.3.0, golden header regenerated.
- E13-S04: Tier 0 stays the existing `model` section (name + digest, verified every run, E00-S07); the new `tiers` section holds Tier 1 and Tier 2 and both must be null. A non-null tier fails the config load instead of being silently ignored: running another model needs its own backend and digest check, which come with the decision to add one (Q-25). The router itself takes any set of configured tiers. Rules: an unknown name asks for Tier 2, a resolved entity below 0.9 for Tier 1, else Tier 0; the highest wish wins; a missing tier falls back to the highest configured one below it. 0.6 (A-20) only names the partial band; a resolved entity below 0.6 still asks for Tier 1 ("thin" entry). The tier's model is `fingerprint.model_name`, so `meta` adds only `model_tier`. Tiering runs after grounding and before the token budget.
- E13-S05: `source` follows the E13-S03 priority: `kb` for a resolved concept given as authority, `user` when the user text overrode one of its `is_NOT` items (`grounding.skipped`), `model` for an unknown span. Entries also carry `start`, `end` and `method` (from E13-S02) so the span and the match can be checked. One entry per resolved span in text order, so a name mentioned twice appears twice. `seed` is the locked inference seed (E00-S08), the same value as `meta.fingerprint.seed`. Provenance is built in the pipeline (`pipeline.provenance`), no new module.
- E11-S01: two sources for the expansion to score: replay (each fixture's recorded `fake_output`, offline, used by CI and the baseline) and live (the fixture input through `pipeline.run` with a real backend, used on the PC and by `POST /v1/eval/run`). Replay cannot see a prompt or model regression; it gates the rubric, the fixtures and the checks. The live score shows model quality and is compared with the same baseline. `score` takes the KB (named concepts and their `is_NOT` terms, A-13) and the banned terms from `data/banned_terms.yaml` (`terms`, none until E12-S01). Terms match as case-insensitive substrings with `a|b` alternatives, like the entity fixtures. The CI gate is a pytest test (`test_project_fixtures_meet_pinned_baseline`) in the existing pytest step instead of a new `ci.yml` step, so no workflow file changes. The endpoint takes `{live}`; `mode` hash/semantic is E11-S03's. `eval/baseline.guide.md` became a short description of `baseline.json` (no file deleted).
- E11-S03: the envelope key hashes model digest, quantization, Ollama version, prompt version, all locked inference options and the hardware class into `<hardware_class>/<16 hex>`. `hardware_class` is an optional, hand-written config string (GPU + VRAM + driver, A-15), not detected: reading the GPU would need nvidia-smi and a new dependency, and the Ollama version is already in the fingerprint. No hardware class or no digest means no key, so the run is never compared by hash (fails safe). Same key: hash of the expansion fields (canonical JSON; `meta` and `entities` left out, because the golden `expected` holds only the expansion). Otherwise: schema + all rubric checks (E11-S01). The golden check lives in the harness (`check_golden`, CLI `--golden`), not a new endpoint; `POST /v1/eval/run` keeps `{live}`, since golden runs belong to E11-S02's endpoints. CI runs the cross-envelope check on the project's golden fixtures with the fake backend; the in-envelope hash run is opt-in on the PC (`-m model`). `ci.yml` unchanged. `GET /v1/health` adds `envelope_key`. No output field added.
- E11-S04: the check runs in two places. In the pipeline, after catalog grounding: the result is logged (`entity_check passed` / `failed` with missing and violating attributes); on failure the route is tier escalation, which is unavailable while only Tier 0 exists (Q-25), so it is logged as `escalation_unavailable` and the output is still returned. No same-prompt retry: under the locked greedy profile (E00-S08) the same prompt gives the same reply, so a retry would only double the cost. No output field added. In the harness, as rubric check `entity_interpretation` (rubric 1.1.0, baseline repinned): only the `is` half, because the `is_NOT` half is the same rule as `no_contradiction`. Terms match case-insensitively as substrings; an `is_NOT` term the user names is allowed (A-24). The test KB gained `bearded` for zeus so the shared fake reply holds two `is` attributes; the Zeus eval fixture reply now says `god of thunder`.
- E12-S01: the on/off switch and policy live in `config/pre.yaml` (`guardrail`, optional section, off when left out), not in the list file as data-model planned, so the list stays pure data owned by brand/safety and one config holds every switch; the list is `version` + `terms`, which the E11-S01 rubric already reads. Matching is whole-word, case-insensitive (A-17), with regex word boundaries so `gorge` does not hit `gore`. The filter covers `positive_prompt`, `camera`, `lighting`, `color` and `composition`; `negative_prompt` is left alone, because a banned term there keeps it out of the image. Remove drops empty comma parts it leaves. Reject reuses LLM_OUTPUT_INVALID (502, `details.reason` guardrail) instead of a new code. Runs last, after the entity check, so the returned output is what was filtered. Disabled: nothing logged; enabled: `guardrail passed/removed/rejected` every run. No categories yet (the story says term/category list); a category would be a named group of terms.
- E11-S02: "blocked unless the changes are recorded in the header" is enforced at approval, the step that replaces fixtures. Regenerate writes the changes itself (`header.changes`: `model_sha256`, `quantization`, `prompt_version` as the story names, plus `runtime_version` and `envelope_key`, because an Ollama or machine change also shifts output), so the gate catches a candidate edited or written by hand, and an output shift with no recorded change (unexplained drift). Candidates go to `.golden-candidates/<12 hex of their content>/` (git-ignored); approve accepts only a folder under it, so a request cannot point the service at another path. Approval checks every candidate before writing any. New error code GOLDEN_UNRECORDED -> 409. Endpoints only, no CLI (R3: approval is a person's endpoint call, A-14).
