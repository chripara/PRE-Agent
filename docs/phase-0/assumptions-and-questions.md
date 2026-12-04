# Assumptions and questions

> **Summary.** Open: Q-32 (real catalog, E07-S03). Round 4: all questions answered, no pending approvals. Round 3: Q-5b..Q-28 answered; 3 new questions (Q-29..Q-31) and 1 pending approval (A-02 FastAPI). Earlier: Round 2: Q-1 to Q-21 answered (column "Your answer"); 7 new questions (Q-5b, Q-22 to Q-27, Q-28) mostly from the Ollama/GPU change.
> Most important now: Q-23 (fingerprint fields), Q-24 (token counting), Q-27 (Ollama and driver versions on your PC).
> A-01 approved and done (CI workflow). No pending approvals.

## Assumptions
| ID | Assumption | Story | Impact |
|---|---|---|---|
| A-1 | All stories have status `todo` (no status field) | all | low |
| A-2 | v2 backlog and code are not available; build minimal stand-ins | BASE | high |
| A-3 | (R3) HTTP service only (FastAPI, pending A-02) | BASE, E00-S07, E11-S02 | high |
| A-4 | Output contract fields as in `data-model.md` | BASE | high |
| A-5 | Templates in YAML with `prompt_version` + content hash; minimal golden gate in E00-S05 | E00-S05 | medium |
| A-6 | Grammar via llama-cpp JSON-schema grammar from `model_json_schema()`; (R2) via Ollama `format`; E00-S06: schema of `LlmExpansion` | E00-S06 | medium |
| A-7 | (R2) Quantization comes from Ollama `show` | E00-S07 | low |
| A-8 | 20-run test uses fake backend; real model behind `-m model` | E00-S08 | medium |
| A-9 | (R2) Token counting by Ollama dry call (`num_predict: 0`); fake counts words; E00-S09: assumes `prompt_eval_count` covers the whole prompt even when Ollama reuses a cached prefix (checked by an opt-in model test) | E00-S09 | medium |
| A-10 | Entity fixtures checked by keyword presence; E01-S06: case-insensitive substring on `positive_prompt`, `a|b` = either term | E01-S06 | medium |
| A-11 | Injection patterns as constants; E02-S04: three phrase patterns (instruction override, role swap, JSON escape) plus markup escapes in `sanitize.py` | E02-S04 | low |
| A-12 | Catalog not injected into prompt; checkpoint tokens out of scope; E07-S03: "explicitly requested" = named in request `controls` (a name only mentioned in the text is a model guess and is dropped); requested unknowns fail before generation | E07-S03 | low |
| A-13 | "Contradiction" = output contains an `is_NOT` term of a resolved entity; E11-S01: also a fixture `must_not_contain` term; a term the user text names is not a contradiction (A-24); CI scores recorded replies, the real model only with `--live` | E11-S01 | medium |
| A-14 | Golden approval is a separate CLI command run by a person; R3/E11-S02: a separate `POST /v1/golden/approve` call with the approver's name (no authentication, localhost, Q-29) | E11-S02 | low |
| A-15 | Hardware class = arch + build flags string in config; E11-S03: optional `hardware_class` string in `config/pre.yaml`, written by hand as GPU + VRAM + driver (e.g. `rtx5070ti-16g/driver-576.02`); Ollama version comes from the fingerprint; null = no envelope key, semantic checks only | E11-S03 | low |
| A-16 | (R2) Entity eval passes if >= 2 `is` terms present (all if fewer than 2) and no `is_NOT`; E11-S04: case-insensitive substrings, an `is_NOT` term the user names is allowed (A-24); failure is logged and escalation is unavailable (Q-25), no same-prompt retry | E11-S04 | medium |
| A-17 | Guardrail: whole-word, case-insensitive; E12-S01: regex word boundaries, applied to positive_prompt and the four descriptive fields, not to negative_prompt | E12-S01 | low |
| A-18 | KB is a YAML file; E13-S01: first entries Zeus and Hercules only, more to be curated by the TD | E13-S01 | medium |
| A-19 | Gazetteer + capitalized spans instead of NER model; E13-S02: function words trimmed from capitalized runs, so sentence-initial common words are skipped but unknown names are kept; confidence weights exact 1.0, alias 0.95, embedding threshold 0.85 | E13-S02 | medium |
| A-20 | Tier thresholds 0.9 / 0.6; only Tier 0 configured; E13-S04: any resolved entity below 0.9 asks for Tier 1 (0.6 only names the band), an unknown name for Tier 2; E13-S06: Tier 0 qwen3:4b, Tier 1 qwen3:8b, Tier 2 qwen3:14b, each verified by its own digest | E13-S04, E13-S06 | low |
| A-21 | (R2) Rope parameters are fixed by the model digest (not Ollama options) | E00-S08 | low |
| A-22 | (R2) Target OS is Windows 11 x64 (repo path is a Windows path) | all | medium |
| A-23 | (R2) `qwen3:14b` with `think: false`, `num_ctx` 8192 | E00-S05..S09 | high |
| A-24 | E13-S03: an `is_NOT` item named in the user text (whole words, case-insensitive) is left out of the grounding block; contradictions with `is` items are left to the prompt's priority rule | E13-S03 | low |

## Questionnaire
| Q-id | Question | Context | Recommended answer | Your answer |
|---|---|---|---|---|
| Q-1 | Where are `EPICS_AND_STORIES_v2.md` and the v2 code? | The file is an addendum; v2 health, retry and pipeline are referenced but absent | Not available: plan v2.1 on a fresh repo || Yes (not available) (R2) |
| Q-2 | Add a walking-skeleton story `US-PRE-BASE-S00` built first in Phase 1? | Needed for pipeline, CLI, schema, retry-once, health | Yes || Yes (R2) |
| Q-3 | Where will PRE run (OS, CPU/GPU, RAM)? | Dev facts are from the build machine (Linux x86_64) | Same as development machine: Linux x86_64, CPU only || Local PC, NVIDIA RTX 5070 Ti (Blackwell, 16 GB) (R2) |
| Q-4 | CPU-only or GPU (CUDA/Metal) llama-cpp build? | Determinism easier on CPU; GPU is a separate envelope | CPU only for now || GPU (R2) |
| Q-5 | Is a CLI enough, or must PRE be an HTTP service (the "health endpoint")? | HTTP adds a web framework dependency | CLI + Python API; `pre health` command || "GPU" (unclear for this question; CLI kept, re-asked as Q-5b) (R2) |
| Q-6 | Keep KB, catalog, prompts and banned terms as YAML files (no database)? | A database adds migrations and a driver | Yes, YAML files || Yes (R2) |
| Q-7 | Entity extraction without an NER library (gazetteer + capitalized spans)? | spaCy etc. is heavy | Yes || Yes (R2) |
| Q-8 | Embedding fallback through llama-cpp embeddings, off when no embedding model is configured? | Story asks for "offline embeddings" | Yes || Yes (R2) |
| Q-9 | E01-S06 C4 (KB authority) delivered by E13-S03? | mvp story depends on p1 epic | Yes || Yes (R2) |
| Q-10 | E00-S05 builds only a fixture-header check; E11-S02 adds regeneration? | mvp -> p1 link | Yes || Yes (R2) |
| Q-11 | Build E11-S03 before E11-S02? | Cycle between them | Yes || Yes (R2) |
| Q-12 | Budget reduction order including grounding: user text > controls > grounding > SSA > preset notes? | E00-S09 lists no grounding block | Yes || Yes (R2) |
| Q-13 | Which GGUF models per tier, quantization, expected SHA-256? Missing hash = fail? | Integrity check needs them | Configure later; tests use fake; missing hash fails closed || Yes (R2) |
| Q-14 | Pin llama-cpp-python 0.3.38 CPU build, compiled from source if no wheel? | Toolchain needed on target | Yes || Not llama-cpp-python; pick the strongest suitable model from the table -> Ollama + qwen3:14b (R2) |
| Q-15 | SSA metadata format? | From v2, unknown | Flat dict of string fields || Yes (R2) |
| Q-16 | Keep JSON extraction although grammar prevents noise? | Defence in depth per story | Yes, as written || Yes (R2) |
| Q-17 | Confirm output contract fields in `data-model.md`? | v2 model unknown | Yes || Yes (R2) |
| Q-18 | Sanitize: escape patterns (keep text) or remove them? | "neutralize" is vague | Escape/quote, keep text, log || Escape (R2) |
| Q-19 | Entity eval: how many `is` attributes must appear? | Not stated | At least one || Agent decides -> at least 2 (A-16) (R2) |
| Q-20 | Tier thresholds: high >= 0.9, partial >= 0.6? | "thin/partial" undefined | Yes || Yes (R2) |
| Q-21 | Defer the optional LLM-as-judge in E11-S01? | Optional | Yes, rule checks only || Yes (R2) |

## New questions (round 2)
| Q-id | Question | Context | Recommended answer | Your answer |
|---|---|---|---|---|
| Q-5b | CLI enough, or HTTP service? (your answer to Q-5 was "GPU", which looks meant for Q-4) | Health is a command now | CLI + Python API, `pre health` | HTTP service only; all CLI commands become endpoints; do not edit the stories, only the implementation plan (R3) |
| Q-22 | Target OS: Windows 11 x64? | Repo is on a Windows path | Yes | Yes (R3) |
| Q-23 | Fingerprint: replace `llama_cpp_version` with `runtime` ("ollama") + `runtime_version`; `model_sha256` = Ollama model digest? | Stories assume llama-cpp; Ollama hides its llama.cpp version | Yes | Yes (R3) |
| Q-24 | Token counting: exact dry call (`num_predict: 0`, read `prompt_eval_count`) or a conservative estimate (chars / 3)? | Ollama has no tokenize endpoint | Exact dry call | Exact (R3) |
| Q-25 | `qwen3:14b` as the only tier for now (tiers 1/2 empty, escalation logged as unavailable)? Add `granite4.2:8b` later as a faster Tier 0? | E13-S04 wants tiers; one 16 GB GPU holds one model at a time comfortably | Yes, single tier now | Yes (R3); E13-S06 (user request): three tiers qwen3:4b / 8b / 14b to demonstrate tiering; automatic re-run on a higher tier after an entity_check failure still open |
| Q-26 | Embedding model for the fallback (Q-8), e.g. an Ollama embedding model? | Needed only for fuzzy matches | Keep off until you choose one | Yes, off (R3) |
| Q-27 | Please run `ollama --version` and `nvidia-smi` on your PC and paste the output | I can't run commands on Windows from here; Blackwell needs a recent driver and Ollama | Ollama with RTX 50 support, driver 570 or newer | Ollama 0.40.19; KMD 621.40; CUDA UMD 13.5 (R3) |
| Q-28 | Python version on your PC? | Manifest pins 3.13 | 3.13 | 3.11.8 -> manifest re-pinned to 3.11 (R3) |

## New questions (round 3)
| Q-id | Question | Context | Recommended answer | Your answer |
|---|---|---|---|---|
| Q-29 | Bind the service to `127.0.0.1:8080` with no authentication? | Local use only; golden approve changes the baseline | Yes, localhost only, no auth | Yes (R4) |
| Q-30 | Error status codes: INVALID_INPUT and RESOURCE_NOT_FOUND 422, LLM_OUTPUT_INVALID 502, MODEL_INCOMPATIBLE 503? | One mapping in `api.py` | Yes | Yes; other known codes allowed -> added 400, 409, 429, 504, 500 (R4) |
| Q-31 | Process one request at a time (single worker + lock) so Ollama stays repeatable? | Parallel requests break determinism (E00-S08) | Yes | Yes, strictly one -> concurrent request gets 429 (R4) |
| Q-32 | Please send the real catalog: LoRA ids, ControlNet types and style presets IMG has installed | `data/catalog.yaml` holds placeholder ids (E07-S03); with them, real LoRA suggestions are dropped | Paste the three lists | |

## Pending approvals (answer once)
| ID | What | Why | Proposal |
|---|---|---|---|
| A-01 | Create CI workflow `.github/workflows/ci.yml` | Stories need CI gates | **Approved (R2), created** |
| A-02 | Add dependencies `fastapi==0.165.0`, `uvicorn==0.55.0` (runtime) and `httpx==0.29.0` (dev, for tests) | HTTP service only (Q-5b); none of them is in `environment.md` from round 2 | **Approved (R4), added to pyproject.toml** |
