#!/usr/bin/env python3
"""Validate the OYYO X skill pack without third-party dependencies."""

from __future__ import annotations

import json
import re
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = PLUGIN_ROOT.parents[1]
EXPECTED_VERSION = "1.0.0"
EXPECTED_SKILLS = {
    "oyyo-x",
    "oyyo-x-setup",
    "x-strategy",
    "x-profile",
    "x-voice-lab",
    "x-research",
    "x-post-writer",
    "x-thread-writer",
    "x-reply",
    "x-quote-post",
    "x-community-map",
    "x-live-audit",
    "x-analytics",
    "x-worker",
}
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
COPYRIGHT = "VINCENZO PICCIUOLO (C) 2026 HRN INNOVATION TECHNOLOGIES LTD"


def parse_frontmatter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError("missing YAML frontmatter")
    pieces = text.split("---", 2)
    if len(pieces) < 3:
        raise ValueError("unterminated YAML frontmatter")
    result: dict[str, str] = {}
    for line in pieces[1].splitlines():
        match = re.match(r"^([a-zA-Z_][\w-]*):\s*[\"']?(.+?)[\"']?\s*$", line)
        if match and not line.startswith("  "):
            result[match.group(1)] = match.group(2).strip().strip("\"'")
    return result


def validate() -> list[str]:
    errors: list[str] = []
    manifests = (
        PLUGIN_ROOT / "plugin.json",
        PLUGIN_ROOT / ".codex-plugin" / "plugin.json",
        PLUGIN_ROOT / ".claude-plugin" / "plugin.json",
    )
    for manifest in manifests:
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"{manifest}: invalid JSON: {exc}")
            continue
        if data.get("name") != "x-superagent-multiskills":
            errors.append(f"{manifest}: unexpected plugin name")
        if data.get("version") != EXPECTED_VERSION:
            errors.append(f"{manifest}: version does not match {EXPECTED_VERSION}")

    found: set[str] = set()
    for path in sorted((PLUGIN_ROOT / "skills").glob("*/SKILL.md")):
        try:
            metadata = parse_frontmatter(path)
        except ValueError as exc:
            errors.append(f"{path}: {exc}")
            continue
        name = metadata.get("name", "")
        if not NAME_RE.fullmatch(name):
            errors.append(f"{path}: invalid skill name {name!r}")
        if path.parent.name != name:
            errors.append(f"{path}: folder/name mismatch")
        if not metadata.get("description"):
            errors.append(f"{path}: missing description")
        text = path.read_text(encoding="utf-8")
        if "[TODO" in text or "TODO:" in text:
            errors.append(f"{path}: unfinished TODO placeholder")
        if COPYRIGHT not in text:
            errors.append(f"{path}: missing copyright credit")
        found.add(name)
    if found != EXPECTED_SKILLS:
        errors.append(
            f"skill set mismatch; missing={sorted(EXPECTED_SKILLS - found)} extra={sorted(found - EXPECTED_SKILLS)}"
        )

    required_references = (
        "example-profile.md",
        "session-and-safety.md",
        "algorithm-and-growth.md",
        "content-system.md",
        "experiment-design.md",
        "workspace-state.md",
    )
    for name in required_references:
        if not (PLUGIN_ROOT / "references" / name).is_file():
            errors.append(f"missing reference: {name}")

    required_templates = (
        "config.json",
        "strategy.md",
        "voice.md",
        "story-bank.md",
        "content-log.csv",
        "experiments.csv",
        "relationship-map.csv",
        "evidence-ledger.csv",
        "inbound-replies.json",
    )
    for name in required_templates:
        if not (PLUGIN_ROOT / "templates" / name).is_file():
            errors.append(f"missing template: {name}")

    for name in ("oyyo_x.py", "oyyo_x_worker.py", "validate_pack.py"):
        if not (PLUGIN_ROOT / "scripts" / name).is_file():
            errors.append(f"missing script: {name}")

    if not (REPO_ROOT / "VERSION").is_file():
        return errors
    if (REPO_ROOT / "VERSION").read_text(encoding="utf-8").strip() != EXPECTED_VERSION:
        errors.append("repository VERSION differs from plugin")
    for name in (
        "README.md",
        "LICENSE", "NOTICE", "SECURITY.md", "CONTRIBUTING.md", "THIRD_PARTY_NOTICES.md",
        "docs/ARCHITECTURE.md",
        "docs/ALGORITHM_RESEARCH.md",
        "docs/QUICKSTART.md",
        "CHANGELOG.md",
    ):
        if not (REPO_ROOT / name).is_file():
            errors.append(f"missing repository document: {name}")

    for path in REPO_ROOT.rglob("*"):
        if ".git" in path.parts or ".oyyo-x" in path.parts:
            continue
        if path.is_symlink():
            errors.append(f"symlink not allowed in distribution: {path}")
    return errors


def main() -> int:
    errors = validate()
    if errors:
        print("PACK VALIDATION FAILED")
        for error in errors:
            print(f"- {error}")
        return 1
    print("PACK VALIDATION PASSED")
    print(f"version={EXPECTED_VERSION} skills={len(EXPECTED_SKILLS)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
