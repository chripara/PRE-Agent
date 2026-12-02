# Assumptions and questions

> **Summary.** 20 assumptions keep the plan moving; 21 questions need your answer (recommended answers given, "ok" accepts them).
> Most important: Q-1/Q-2 (missing v2 baseline), Q-3/Q-4 (where it runs), Q-6 (no database).
> One pending approval is listed at the end (CI workflow); nothing that needs approval was done.

## Assumptions
| ID | Assumption | Story | Impact |
|---|---|---|---|
| A-1 | All stories have status `todo` (no status field) | all | low |
| A-2 | v2 backlog and code are not available; build minimal stand-ins | BASE | high |
| A-3 | CLI + Python API, no HTTP server | BASE, E00-S07 | medium |
| A-4 | Output contract fields as in `data-model.md` | BASE | high |
| A-5 | Templates in YAML with `prompt_version` + content hash; minimal golden gate in E00-S05 | E00-S05 | medium |
| A-6 | Grammar via llama-cpp JSON-schema grammar from `model_json_schema()` | E00-S06 | medium |
| A-7 | Quantization comes from config, not parsed from GGUF | E00-S07 | low |
| A-8 | 20-run test uses fake backend; real model behind `-m model` | E00-S08 | medium |
| A-9 | Token counting via backend; fake counts words | E00-S09 | low |
| A-10 | Entity fixtures checked by keyword presence | E01-S06 | medium |
| A-11 | Injection patterns as constants | E02-S04 | low |
| A-12 | Catalog not injected into prompt; checkpoint tokens out of scope | E07-S03 | low |
| A-13 | "Contradiction" = output contains an `is_NOT` term of a resolved entity | E11-S01 | medium |
| A-14 | Golden approval is a separate CLI command run by a person | E11-S02 | low |
| A-15 | Hardware class = arch + build flags string in config | E11-S03 | low |
| A-16 | Entity eval passes if >= 1 `is` term present and no `is_NOT` | E11-S04 | medium |
| A-17 | Guardrail: whole-word, case-insensitive | E12-S01 | low |
| A-18 | KB is a YAML file | E13-S01 | medium |
| A-19 | Gazetteer + capitalized spans instead of NER model | E13-S02 | medium |
| A-20 | Tier thresholds 0.9 / 0.6 | E13-S04 | low |

## Questionnaire
| Q-id | Question | Context | Recommended answer | Your answer |
|---|---|---|---|---|
| Q-1 | Where are `EPICS_AND_STORIES_v2.md` and the v2 code? | The file is an addendum; v2 health, retry and pipeline are referenced but absent | Not available: plan v2.1 on a fresh repo | |
| Q-2 | Add a walking-skeleton story `US-PRE-BASE-S00` built first in Phase 1? | Needed for pipeline, CLI, schema, retry-once, health | Yes | |
| Q-3 | Where will PRE run (OS, CPU/GPU, RAM)? | Dev facts are from the build machine (Linux x86_64) | Same as development machine: Linux x86_64, CPU only | |
| Q-4 | CPU-only or GPU (CUDA/Metal) llama-cpp build? | Determinism easier on CPU; GPU is a separate envelope | CPU only for now | |
| Q-5 | Is a CLI enough, or must PRE be an HTTP service (the "health endpoint")? | HTTP adds a web framework dependency | CLI + Python API; `pre health` command | |
| Q-6 | Keep KB, catalog, prompts and banned terms as YAML files (no database)? | A database adds migrations and a driver | Yes, YAML files | |
| Q-7 | Entity extraction without an NER library (gazetteer + capitalized spans)? | spaCy etc. is heavy | Yes | |
| Q-8 | Embedding fallback through llama-cpp embeddings, off when no embedding model is configured? | Story asks for "offline embeddings" | Yes | |
| Q-9 | E01-S06 C4 (KB authority) delivered by E13-S03? | mvp story depends on p1 epic | Yes | |
| Q-10 | E00-S05 builds only a fixture-header check; E11-S02 adds regeneration? | mvp -> p1 link | Yes | |
| Q-11 | Build E11-S03 before E11-S02? | Cycle between them | Yes | |
| Q-12 | Budget reduction order including grounding: user text > controls > grounding > SSA > preset notes? | E00-S09 lists no grounding block | Yes | |
| Q-13 | Which GGUF models per tier, quantization, expected SHA-256? Missing hash = fail? | Integrity check needs them | Configure later; tests use fake; missing hash fails closed | |
| Q-14 | Pin llama-cpp-python 0.3.38 CPU build, compiled from source if no wheel? | Toolchain needed on target | Yes | |
| Q-15 | SSA metadata format? | From v2, unknown | Flat dict of string fields | |
| Q-16 | Keep JSON extraction although grammar prevents noise? | Defence in depth per story | Yes, as written | |
| Q-17 | Confirm output contract fields in `data-model.md`? | v2 model unknown | Yes | |
| Q-18 | Sanitize: escape patterns (keep text) or remove them? | "neutralize" is vague | Escape/quote, keep text, log | |
| Q-19 | Entity eval: how many `is` attributes must appear? | Not stated | At least one | |
| Q-20 | Tier thresholds: high >= 0.9, partial >= 0.6? | "thin/partial" undefined | Yes | |
| Q-21 | Defer the optional LLM-as-judge in E11-S01? | Optional | Yes, rule checks only | |

## Pending approvals (answer once)
| ID | What | Why | Proposal |
|---|---|---|---|
| A-01 | Create CI workflow `.github/workflows/ci.yml` | Stories need CI gates (grammar drift, golden, quality baseline); CI files need your approval | GitHub Actions, Python 3.13, CPU: ruff, mypy, pytest (no `-m model`) |
