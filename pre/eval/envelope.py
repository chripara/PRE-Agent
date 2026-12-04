"""Reproducibility envelope (US-PRE-E11-S03): when two outputs must be byte-identical.

Byte-identical output is promised only inside one envelope: the same model digest,
quantization, Ollama version, prompt version, locked inference options (seed included) and
hardware class (A-15). ``envelope_key`` turns those parts into one string; equal keys mean the
two runs are in the same envelope.

``conformance`` applies the policy (docs/reproducibility.md):
- same envelope -> ``hash``: the expansions must have the same SHA-256 (canonical JSON);
- different envelopes, or a run without a key -> ``semantic``: the expansion must be valid
  against the output schema and pass every rubric check of US-PRE-E11-S01. Bytes may differ,
  because greedy decoding on another GPU, driver or Ollama build can pick other tokens.
"""

import hashlib
import json
from collections.abc import Iterable, Mapping
from dataclasses import asdict, dataclass
from typing import Any, Literal

from pydantic import ValidationError

from pre.concepts.kb import KnowledgeBase
from pre.config import InferenceLock
from pre.eval.rubric import score
from pre.schema import Fingerprint, LlmExpansion

Mode = Literal["hash", "semantic"]


def envelope_parts(
    fingerprint: Fingerprint, inference_lock: InferenceLock, hardware_class: str | None
) -> dict[str, Any]:
    """Return the envelope parts: runtime fingerprint fields, locked options, hardware class.

    ``model_name`` and ``runtime`` are left out: the digest names the model and the runtime is
    always Ollama. The seed is part of ``inference``.
    """
    return {
        "model_sha256": fingerprint.model_sha256,
        "quantization": fingerprint.quantization,
        "runtime_version": fingerprint.runtime_version,
        "prompt_version": fingerprint.prompt_version,
        "inference": asdict(inference_lock),
        "hardware_class": hardware_class,
    }


def envelope_key(
    fingerprint: Fingerprint, inference_lock: InferenceLock, hardware_class: str | None
) -> str | None:
    """Return the envelope key ``<hardware_class>/<16 hex>``, or ``None`` without one.

    Takes: the run's fingerprint (``meta.fingerprint``), the locked inference options and the
    configured hardware class.
    Returns: the same key for the same parts; any changed part gives another key. ``None``
    when the hardware class is not set or the fingerprint lacks the digest, quantization or
    runtime version: such a run is compared only semantically.
    """
    parts = envelope_parts(fingerprint, inference_lock, hardware_class)
    if not hardware_class or not all(
        parts[name] for name in ("model_sha256", "quantization", "runtime_version")
    ):
        return None
    digest = hashlib.sha256(_canonical(parts).encode("utf-8")).hexdigest()
    return f"{hardware_class}/{digest[:16]}"


def expansion_sha256(expansion: Mapping[str, Any]) -> str:
    """Return the SHA-256 of the expansion fields of an output, as canonical JSON."""
    data = {name: expansion[name] for name in LlmExpansion.model_fields if name in expansion}
    return hashlib.sha256(_canonical(data).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Conformance:
    """How two runs were compared, whether they conform, and why not."""

    mode: Mode
    passed: bool
    reason: str
    problems: list[str]


def conformance(
    expected: Mapping[str, Any],
    actual: Mapping[str, Any],
    expected_key: str | None,
    actual_key: str | None,
    fixture: Mapping[str, Any],
    kb: KnowledgeBase,
    banned: Iterable[str] = (),
) -> Conformance:
    """Compare a run with its approved output under the envelope policy.

    Takes: the approved expansion and the new one (plain dicts), their envelope keys, the
    fixture for the rubric (``input`` text, optional ``must_contain``/``must_not_contain``),
    the KB and the banned terms.
    Returns: ``Conformance``. Same non-null key: ``hash`` mode, passes when the hashes match.
    Otherwise ``semantic`` mode: passes when ``actual`` is schema-valid and every rubric
    check passes.
    """
    if expected_key is not None and expected_key == actual_key:
        same = expansion_sha256(expected) == expansion_sha256(actual)
        reason = "same envelope: hash equal" if same else "same envelope: hash differs"
        return Conformance("hash", same, reason, [] if same else ["sha256"])
    why = "different envelopes" if expected_key and actual_key else "no envelope key"
    try:
        fields = {name: actual[name] for name in LlmExpansion.model_fields if name in actual}
        output = LlmExpansion.model_validate(fields)
    except ValidationError as exc:
        problems = [".".join(str(p) for p in err["loc"]) for err in exc.errors()]
        return Conformance("semantic", False, f"{why}: schema invalid", problems)
    result = score(output, fixture, kb, banned)
    problems = [f"{check}: {', '.join(items)}" for check, items in result.problems.items()]
    passed = all(result.checks.values())
    verdict = "rubric passed" if passed else "rubric failed"
    return Conformance("semantic", passed, f"{why}: {verdict}", problems)


def _canonical(data: Any) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
