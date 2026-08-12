#!/usr/bin/env python3
"""Dependency-free structural validation for this distributable Skill."""

from __future__ import annotations

import json
import re
from pathlib import Path


NAME_PATTERN = re.compile(r"^[a-z0-9-]+$")
LINK_PATTERN = re.compile(r"\[[^\]]+\]\((references/[^)]+)\)")


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    skill_path = root / "SKILL.md"
    content = skill_path.read_text(encoding="utf-8")
    errors: list[str] = []

    match = re.match(r"^---\n(.*?)\n---\n", content, re.DOTALL)
    if not match:
        errors.append("SKILL.md needs bounded YAML frontmatter")
        frontmatter = {}
    else:
        frontmatter = {}
        for line in match.group(1).splitlines():
            if not line.strip():
                continue
            if ":" not in line:
                errors.append(f"unsupported frontmatter line: {line}")
                continue
            key, value = line.split(":", 1)
            frontmatter[key.strip()] = value.strip()

    if set(frontmatter) != {"name", "description"}:
        errors.append("frontmatter must contain exactly name and description")
    name = frontmatter.get("name", "")
    if not NAME_PATTERN.fullmatch(name) or len(name) > 64:
        errors.append("invalid Skill name")
    description = frontmatter.get("description", "")
    if not description or len(description) > 1024 or "<" in description or ">" in description:
        errors.append("invalid Skill description")
    if "TODO" in content:
        errors.append("SKILL.md still contains TODO")
    if len(content.splitlines()) >= 500:
        errors.append("SKILL.md must stay below 500 lines")

    required_files = (
        "references/browser-backends.md",
        "scripts/detect_browser_backends.py",
        "scripts/configure_browser_backend.py",
        "scripts/onboarding_progress.py",
        "scripts/evaluate_batch_guard.py",
        "scripts/build_lark_summary.py",
        "scripts/check_prerequisites.py",
        "scripts/run_isolated_smoke.py",
        "assets/batch-events.template.json",
        "assets/lark-summary-input.template.json",
        "references/testing.md",
        "tests/fixtures/browser-capability.html",
    )
    for relative in required_files:
        if not (root / relative).is_file():
            errors.append(f"missing required file: {relative}")
    if (root / "README.md").exists():
        errors.append("installation documentation belongs at repository root, not in the Skill")

    for relative in LINK_PATTERN.findall(content):
        if not (root / relative).is_file():
            errors.append(f"missing reference: {relative}")

    openai = (root / "agents/openai.yaml").read_text(encoding="utf-8")
    for field in ("display_name", "short_description", "default_prompt"):
        if not re.search(rf"^\s+{field}:\s+\"[^\"]+\"\s*$", openai, re.MULTILINE):
            errors.append(f"agents/openai.yaml missing quoted {field}")
    if "$ansonley-job-hunter" not in openai:
        errors.append("default_prompt must mention $ansonley-job-hunter")

    print(json.dumps({"ok": not errors, "errors": errors}, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
