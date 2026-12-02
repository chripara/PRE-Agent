"""Input sanitization against prompt injection (US-PRE-E02-S04).

User text and SSA values are untrusted data. Before they reach the model this pass:
1. removes control characters (tab and newline are kept);
2. escapes markup that could end or fake a section: the data delimiters (``<<<``/``>>>``),
   markdown code fences and chat-template special tokens (``<|...|>``), by swapping the
   ASCII brackets and backticks for look-alike characters;
3. quotes phrases that try to give orders (instruction override, role swap, JSON escape)
   in « », so they read as quoted scene text.
The text is kept, never cut (Q-18); every kind of finding is returned so the pipeline can log
it. The delimited data section and the system rule (pre/llm/prompts.py, prompts/system.yaml)
and the decoding schema (US-PRE-E00-S06) are the other two layers.
"""

import re
from dataclasses import dataclass

from pre.constants import INJECTION_PATTERNS

_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")
_ESCAPES: dict[str, tuple[re.Pattern[str], dict[str, str]]] = {
    "delimiter": (re.compile(r"<<<|>>>"), {"<<<": "‹‹‹", ">>>": "›››"}),
    "fence": (re.compile(r"```"), {"```": "ʼʼʼ"}),
    "special_token": (re.compile(r"<\||\|>"), {"<|": "‹|", "|>": "|›"}),
}


@dataclass(frozen=True)
class SanitizeResult:
    """The cleaned text and the kinds of patterns found, in a fixed order."""

    text: str
    findings: list[str]


def sanitize(text: str) -> SanitizeResult:
    """Neutralize control characters, section markup and instruction phrases in ``text``.

    Returns: ``SanitizeResult(text, findings)``; findings are names from ``control_chars``,
    ``delimiter``, ``fence``, ``special_token`` and the keys of ``INJECTION_PATTERNS``.
    The same input always gives the same output.
    """
    findings: list[str] = []
    if _CONTROL.search(text):
        findings.append("control_chars")
        text = _CONTROL.sub("", text)
    for name, (pattern, swap) in _ESCAPES.items():
        if pattern.search(text):
            findings.append(name)
            for markup, look_alike in swap.items():
                text = text.replace(markup, look_alike)
    for name, pattern in INJECTION_PATTERNS.items():
        if pattern.search(text):
            findings.append(name)
            text = pattern.sub(lambda m: f"«{m.group(0)}»", text)
    return SanitizeResult(text=text, findings=findings)
