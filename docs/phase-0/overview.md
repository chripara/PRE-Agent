# Overview - Prompt Refinement Engine (PRE) v2.1

> **Summary.** PRE turns one English user prompt into a detailed, model-specific image prompt (JSON) using a local LLM.
> v2.1 adds the safeguards a generative model needs: pinned prompts and runtime, grammar-constrained JSON, injection defence, catalog grounding, a concept knowledge base, quality gates and a content filter.
> Round 1: plan and skeleton ready for review; 21 open questions; skeleton imports but does nothing yet.

## What it is and who uses it
- Offline engine, called once per prompt (CLI and Python function). Users: authors (prompt writers), TDs, SREs, QA.
- Output goes to the image generator (IMG). No network calls at run time.

## Main flow
```mermaid
flowchart LR
  IN[User text + SSA + controls] --> SAN[Sanitize\nE02-S04]
  SAN --> RES[Resolve concepts\nE13-S02]
  RES --> TIER[Pick model tier\nE13-S04]
  TIER --> CTX[Build context\nprompt E00-S05, grounding E13-S03, budget E00-S09]
  CTX --> LLM[Local LLM\nlocked config E00-S08, grammar E00-S06, fingerprint E00-S07]
  LLM --> EXT[Extract JSON\nE10-S02]
  EXT --> VAL[Validate model]
  VAL --> CAT[Catalog grounding\nE07-S03]
  CAT --> GR[Content guardrail\nE12-S01]
  GR --> OUT[Output JSON + provenance E13-S05]
  LLM -.decision log.-> LOG[(decision log)]
```

## Key decisions
| Decision | Why |
|---|---|
| One linear pipeline module, one function per step | Fewest moving parts; each story adds or fills one step |
| Data in versioned YAML files (KB, catalog, banned terms, prompts); no database | Offline, reviewable in git, versioned with `*_version` fields (Q-6) |
| LLM behind a small `LlmBackend` protocol; tests use a fake backend | Tests run without a model file or llama-cpp build |
| Walking skeleton as its own story `US-PRE-BASE-S00` | The v2 baseline (pipeline, health, retry) is not in the repo (Q-1, Q-2) |
| CPU-only llama-cpp build | Reproducible greedy decoding is easier on one CPU profile (Q-4) |

## Stack
Python 3.13 · Pydantic 2.14 · PyYAML 6.0 · llama-cpp-python 0.3.38 (optional extra `llm`) · pytest · ruff · mypy.

## State of this round
| Round | Open questions | Pending approvals | Skeleton runs? |
|---|---|---|---|
| 1 | 21 (see `assumptions-and-questions.md`) | 1 (CI workflow) | Imports and tests collect; every function raises `NotImplementedError` |

## Size note
20 stories (+1 walking skeleton) in 8 epics: **large**. Most useful at this size: `dependency-graph.md` (order), `assumptions-and-questions.md` (decisions you need to make), `architecture.md` (manifest and conventions). `data-model.md` is short because there is no database. Advice only.
