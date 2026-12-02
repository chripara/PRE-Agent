# Environment

> **Summary.** Development facts come from read-only queries on the build machine (listed below); the target is unknown (Q-3).
> Runtime: Python 3.13; llama-cpp-python 0.3.38 CPU build as an optional extra so tests run without it.
> Main risk: llama-cpp-python compiles from source on many platforms (needs a C/C++ toolchain and CMake).

## Commands run (read-only)
`python3 --version`, `uname -a`, `cat /etc/os-release`, `nproc`, `free -h`, `nvidia-smi` (not found), `lscpu`, CPU flags from `/proc/cpuinfo`, `pytest/ruff/mypy --version`, `pip index versions <pkg>`. Nothing installed or changed.

## Per environment
| Environment | OS / platform | Arch / hardware | Drivers, toolkits | Runtime | Services | Network | Other | How found |
|---|---|---|---|---|---|---|---|---|
| Development (build machine of this run) | Ubuntu 24.04 | x86_64, 4 vCPU, 15 GiB RAM, AVX2/AVX512F/FMA/F16C, no GPU | none (no CUDA) | Python 3.13.18 | none | proxy, internet for packages | git 2.43 | commands above |
| Production / user machines | unknown | unknown | unknown | unknown | none (offline engine) | offline at run time (spec) | GGUF model files on disk | assumption, Q-3 |
| CI | unknown (GitHub Actions assumed) | x86_64 CPU | none | Python 3.13 | none | internet for install | needs no model for unit tests | assumption, A-01 approval |

## Compatibility
| Library / tool | Why | Version chosen | Requirement | Source |
|---|---|---|---|---|
| Python | runtime | 3.13 | all libs below support 3.13 | dev machine; package metadata |
| llama-cpp-python | local GGUF inference, grammar, tokenizer, embeddings | 0.3.38 (extra `llm`), CPU build | C/C++ compiler + CMake if no wheel; AVX2 for good CPU speed | PyPI latest; Q-14 |
| pydantic | output contract, JSON schema for grammar | 2.14.4 | Python >= 3.9 | PyPI |
| PyYAML | data and config files | 6.0.4 | — | PyPI |
| pytest | tests | 9.2.0 (dev) | — | PyPI |
| ruff | lint/format | 0.17.6 (dev) | — | PyPI |
| mypy | types | 2.4.1 (dev) | — | PyPI |

## Choices and conflicts
- CPU-only build chosen: greedy decoding is more repeatable on one CPU profile; GPU vs CPU becomes a separate envelope (E11-S03). Q-4.
- No NER or embedding library: gazetteer + llama-cpp embeddings avoid new heavy dependencies (Q-7, Q-8).
- Conflict: none found among pins. Open: whether llama-cpp-python has a prebuilt wheel for the target OS/Python (Q-14).

## Assumptions to confirm
Target OS and hardware (Q-3), GPU (Q-4), model files and hashes (Q-13), llama-cpp build (Q-14).
