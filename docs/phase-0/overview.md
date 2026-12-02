# Overview - Prompt Refinement Engine (PRE) v2.1

> **Summary.** PRE turns one English user prompt into a detailed, model-specific image prompt (JSON) using a local LLM (Ollama, `qwen3:14b`, on an RTX 5070 Ti).
> v2.1 adds the safeguards a generative model needs: pinned prompts and runtime, grammar-constrained JSON, injection defence, catalog grounding, a concept knowledge base, quality gates and a content filter.
> Round 3: PRE becomes a local HTTP service (no CLI); Python 3.11 to match your PC; 3 new questions and 1 approval (FastAPI).

## What it is and who uses it
- Offline engine served as a local HTTP service (R3, Q-5b); one request per prompt. Users: authors (prompt writers), TDs, SREs, QA.
- Output goes to the image generator (IMG). No network calls at run time.

## Main flow
```mermaid
flowchart LR
  API[POST /v1/refine] --> IN[User text + SSA + controls]
  IN --> SAN[Sanitize\nE02-S04]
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
| HTTP service only: every former CLI command is an endpoint (R3, Q-5b) | Your answer; health was an endpoint in the stories anyway |
| One linear pipeline module, one function per step | Fewest moving parts; each story adds or fills one step |
| Data in versioned YAML files (KB, catalog, banned terms, prompts); no database | Offline, reviewable in git, versioned with `*_version` fields (Q-6) |
| LLM is a local Ollama server behind a small `LlmBackend` protocol; tests use a fake backend | Tests run without a GPU or Ollama; no client library needed (R2, Q-14) |
| Walking skeleton as its own story `US-PRE-BASE-S00` | The v2 baseline (pipeline, health, retry) is not in the repo (Q-1, Q-2) |
| GPU target RTX 5070 Ti 16 GB, model `qwen3:14b` Q4_K_M, thinking off | Strongest model from your table that fits with room for context (R2, Q-3, Q-4, Q-25) |

## Stack
Python 3.11 · FastAPI + uvicorn (pending approval A-02) · Pydantic 2.14 · PyYAML 6.0 · Ollama (local server, stdlib HTTP) · qwen3:14b · pytest · ruff · mypy · GitHub Actions CI.

## State of this round
| Round | Open questions | Pending approvals | Skeleton runs? |
|---|---|---|---|
| 3 | 3 (Q-29 to Q-31) | 1 (A-02 FastAPI + uvicorn) | Imports and tests collect; every function raises `NotImplementedError` |

## Size note
20 stories (+1 walking skeleton) in 8 epics: **large**. Most useful at this size: `dependency-graph.md` (order), `assumptions-and-questions.md` (decisions you need to make), `architecture.md` (manifest and conventions). `data-model.md` is short because there is no database. Advice only.
