# Environment

> **Summary.** Target and development machine are the same: your Windows PC with an RTX 5070 Ti (Blackwell, 16 GB) (Q-3, Q-4, Q-22).
> LLM runtime is a local **Ollama** server (Q-14), called over its local HTTP API with the Python standard library, so no new Python package is needed. Models (US-PRE-E13-S06): `qwen3:4b` (Tier 0, default), `qwen3:8b` (Tier 1) and `qwen3:14b` (Tier 2, Q4_K_M, about 9.3 GB), thinking off.
> Confirmed in round 3: Ollama 0.40.19, NVIDIA KMD 621.40 / CUDA UMD 13.5, Python 3.11.8. FastAPI + uvicorn approved (A-02).

## Commands run (read-only)
- Round 1, on the agent's build machine (Linux): `python3 --version`, `uname -a`, `cat /etc/os-release`, `nproc`, `free -h`, `nvidia-smi`, `lscpu`, CPU flags, tool versions, `pip index versions`.
- Round 2, in your repo folder: `git log`, `git status`, reading `.git/config`. Nothing installed or changed.
- Not possible from here: `nvidia-smi` and `ollama --version` on Windows (Q-27).

## Per environment
| Environment | OS / platform | Arch / hardware | Drivers, toolkits | Runtime | Services | Network | Other | How found |
|---|---|---|---|---|---|---|---|---|
| Development = target (your PC) | Windows 11 x64 (Q-22) | x86_64; NVIDIA RTX 5070 Ti, Blackwell, 16 GB VRAM | NVIDIA KMD 621.40, CUDA UMD 13.5 (Q-27) | Python 3.11.8 (Q-28) | Ollama 0.40.19 on `http://127.0.0.1:11434`, `OLLAMA_NUM_PARALLEL=1`; PRE service on `127.0.0.1:8080` (Q-29) | offline at run time; internet only to pull models | repo `C:\Projects\Agentic Development\PRE agent v0.7\PRE Agent` | user answers Q-3/Q-4/Q-14/Q-27/Q-28; repo path |
| Agent build machine (this test) | Ubuntu 24.04 | x86_64, no GPU | none | Python 3.11.18 available (`uv python list`), default 3.13.18 | none | proxy | used only to run unit tests with the fake backend | round 1 commands |
| CI | GitHub Actions `ubuntu-latest` | x86_64, no GPU | none | Python 3.11 | none (no Ollama) | internet for install | unit tests only; model tests run locally with `-m model` | approval A-01 |

## Compatibility
| Library / tool / service | Why | Version chosen | Requirement | Source |
|---|---|---|---|---|
| Python | runtime | 3.11 (R3: target has 3.11.8; was 3.13) | no 3.12+ syntax (`type` statements, PEP 695 generics); all pinned libraries support 3.11 | Q-28 |
| Ollama | local model server: structured output (`format` = JSON schema), seed, options, embeddings, model digest | 0.40.19 (installed) | NVIDIA driver supporting RTX 50 (570+): 621.40 OK | Q-14, Q-27 |
| FastAPI | HTTP service, request validation, OpenAPI | 0.165.0 (approved A-02) | Pydantic 2 | PyPI; Q-5b |
| uvicorn | ASGI server, single worker | 0.55.0 (approved A-02) | — | PyPI |
| httpx | FastAPI TestClient in tests (dev) | 0.29.0 (approved A-02) | — | PyPI |
| qwen3:4b | Tier 0 (default), E13-S06 | digest pinned in `config/pre.yaml` (`model.digest`) after `ollama pull` | ~2.6 GB VRAM + KV cache (assumed) | E13-S06 |
| qwen3:8b | Tier 1, E13-S06 | digest in `tiers.1.digest` | ~5.2 GB VRAM + KV cache (assumed) | E13-S06 |
| qwen3:14b (Q4_K_M) | Tier 2 (was the only tier until E13-S06) | digest in `tiers.2.digest` | ~9.3 GB VRAM + KV cache; fits 16 GB with `num_ctx` 8192 (assumed). The three together do not fit 16 GB: Ollama unloads one to load another on a tier change | user's model table; Q-25 |
| pydantic | output contract, JSON schema passed to Ollama | 2.14.4 | — | PyPI |
| PyYAML | data and config | 6.0.4 | — | PyPI |
| pytest / ruff / mypy | dev | 9.2.0 / 0.17.6 / 2.4.1 | — | PyPI |
| llama-cpp-python | — | **removed** (Q-14) | — | user answer |

## Choices and conflicts
- Model: `qwen3:14b` over `gpt-oss:20b` (reasoning tokens add latency, fit is marginal), `gemma4:12b`, `ministral-3:14b` (fit tightly at 19K context) and `granite4.2:8b` (smaller). The table you sent gives an opinion on instruction-following, not a benchmark, so treat this as a starting choice to re-evaluate with the E11 harness. Thinking mode is turned off (`think: false`) so the output is only JSON.
- Repeatability: Ollama must run one request at a time (`OLLAMA_NUM_PARALLEL=1`); seed and temperature 0 come from the inference lock. GPU decoding is one envelope (E11-S03); there is no CPU envelope unless the model spills to CPU, which the health check reports (`ollama ps`, 100% GPU).
- Conflict between the stories and Q-14: the stories name llama-cpp (GBNF, `llama_cpp_version`, GGUF file hash). Mapping: JSON schema through Ollama `format` (Ollama turns it into a grammar internally); runtime version = Ollama version; model hash = Ollama model digest (Q-23).
- Token counting: Ollama has no tokenize endpoint. Proposal: count exactly with a dry call (`num_predict: 0`, read `prompt_eval_count`) (Q-24).

## Assumptions to confirm
Q-5, Q-22 to Q-28 in `assumptions-and-questions.md`.
