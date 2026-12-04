"""Golden-fixture gate (US-PRE-E00-S05).

Every fixture in tests/golden/ must have been approved with the active prompt: same
``prompt_version`` and same ``prompt_sha256``. A bumped version, or an edited text under the
same version, fails the gate until the fixtures are regenerated (US-PRE-E11-S02).
"""

import json
from pathlib import Path

from pre.llm.prompts import PromptSet, load_prompts

REPO = Path(__file__).resolve().parents[1]
GOLDEN = REPO / "tests" / "golden"


def golden_problems(golden_dir: Path, prompts: PromptSet) -> list[str]:
    problems = []
    for path in sorted(golden_dir.glob("*.json")):
        header = json.loads(path.read_text(encoding="utf-8"))["header"]
        version = header["fingerprint"]["prompt_version"]
        if version != prompts.version:
            problems.append(
                f"{path.name}: prompt_version {version} != {prompts.version}, regenerate"
            )
        elif header["prompt_sha256"] != prompts.content_sha256:
            problems.append(f"{path.name}: prompt text changed without a prompt_version bump")
    return problems


def write_fixture(folder: Path, version: str, sha: str) -> None:
    header = {"fingerprint": {"prompt_version": version}, "prompt_sha256": sha}
    (folder / "f.json").write_text(json.dumps({"header": header}), encoding="utf-8")


def test_golden_header_prompt_version_matches():
    assert golden_problems(GOLDEN, load_prompts(REPO / "prompts" / "system.yaml")) == []


def test_bumped_prompt_version_flagged(tmp_path):
    write_fixture(tmp_path, "1.0.0", "a" * 64)

    problems = golden_problems(tmp_path, PromptSet("1.1.0", "new text", "b" * 64))

    assert problems == ["f.json: prompt_version 1.0.0 != 1.1.0, regenerate"]


def test_text_changed_under_same_version_flagged(tmp_path):
    write_fixture(tmp_path, "1.0.0", "a" * 64)

    problems = golden_problems(tmp_path, PromptSet("1.0.0", "edited text", "b" * 64))

    assert problems == ["f.json: prompt text changed without a prompt_version bump"]
