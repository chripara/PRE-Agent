<!--
>>> STORY-GUIDE  US-PRE-E11-S03 - Reproducibility envelope
Purpose:       Define the envelope (C1) and cross-envelope policy (C2).
Build:         Section "Envelope": tuple; section "Across envelopes": semantic checks; section "CI".
Contract:      Matches pre/eval/envelope.py.
Pattern:       Doc.
Collaborates:  pre/eval/envelope.py.
Tests:         review.
Assumptions:   A-15.
<<< STORY-GUIDE
-->
# Reproducibility

> **Summary.** One supported reproducible profile: the pinned model digest (US-PRE-E00-S07) plus the
> locked inference options below, one request at a time, on one machine with the model fully on the GPU.
> Under that profile the same input gives byte-identical JSON. Anything outside it is best effort.

## Reproducibility key (US-PRE-E00-S05)
Two outputs are expected to be identical only when all five values match; all of them are in
`meta.fingerprint` of every output, in the decision log and in `GET /v1/health`:

| Part | Source |
|---|---|
| `model_sha256` | Ollama digest of the pinned model (US-PRE-E00-S07) |
| `quantization` | Ollama model details |
| `runtime_version` | Ollama version (replaces the story's llama-cpp version, Q-23) |
| `prompt_version` | `prompts/system.yaml` (semver; text pinned by `content_sha256`) |
| `seed` | `config/pre.yaml` `inference.seed` |

The seed alone is not enough: a new model build, Ollama release or prompt text changes the output
with the same seed. A prompt change therefore needs a new `prompt_version`, a new `content_sha256`
and regenerated golden fixtures (tests/golden/README.md).

## Locked profile (US-PRE-E00-S08)
The values live in `config/pre.yaml` (`inference`), are sent with every Ollama request and are written
to the decision log once per run (`step: inference, decision: locked`). Change them only on purpose:
a change starts a new profile, and golden outputs must be regenerated.

| Option | Value | Why |
|---|---|---|
| `temperature` | 0 | Greedy decoding: always the most likely token |
| `top_k` / `top_p` | 1 / 1.0 | No sampling pool; makes greedy explicit even if a default changes |
| `repeat_penalty` | 1.0 | No penalty, so the output depends only on the model and the prompt |
| `seed` | 42 | Fixed seed; recorded in `meta.fingerprint.seed` |
| `num_ctx` | 8192 | Context window (A-23); also the token budget of US-PRE-E00-S09 |
| `num_predict` | 1024 | Most tokens the reply may have; reserved in the token budget (US-PRE-E00-S09) |
| `num_batch` | 512 | Prompt batch size; a different batch changes the order of float additions |
| `num_thread` | 8 | CPU threads for the parts Ollama runs on the CPU |
| `num_gpu` | 999 | Offload all layers to the GPU |
| `think` | false | qwen3 reasoning text off |

Not request options: rope and scaling parameters are fixed by the model file, so the model digest pins
them (A-21). Ollama must run with `OLLAMA_NUM_PARALLEL=1`, and the service accepts one request at a
time (Q-31), because batching requests together changes the computation.

## Float non-determinism
Greedy decoding is only as repeatable as the arithmetic under it. GPU kernels and multi-threaded CPU
code add floating-point numbers in parallel; when the split into threads or batches changes, the order
of additions changes, and because float addition is not associative the last bits of a logit can differ.
When two tokens are almost tied, that is enough to pick a different token, and the outputs diverge from
there. Fixed `num_thread`, `num_batch`, one request at a time and a fully offloaded model keep the
order stable on one machine. A different GPU, driver, Ollama version or a partial CPU offload is a
different profile (`GET /v1/health` reports `gpu_offload`; below 1.0 the profile is broken).

## Checking it
- `pytest tests/test_repeatability.py` runs one fixture 20 times through the engine with the fake
  backend and checks the JSON is byte-identical (the engine adds no time or random values to output).
- `pytest -m model tests/test_repeatability.py` does the same against the real Ollama on this machine
  (needs `model.digest` set and the model pulled).
