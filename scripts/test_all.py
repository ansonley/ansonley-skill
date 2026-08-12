#!/usr/bin/env python3
"""Run the public validation entrypoints for every Skill under skills/."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


CHECKS = (
    ("structure", "validate_skill_structure.py", []),
    ("privacy", "privacy_scan.py", ["{skill}"]),
    ("self_test", "self_test.py", []),
)


def run_check(
    python: str,
    skill: Path,
    label: str,
    script_name: str,
    args: list[str],
    test_home: Path,
) -> dict[str, Any]:
    script = skill / "scripts" / script_name
    if not script.is_file():
        return {"name": label, "ok": False, "error": f"missing scripts/{script_name}"}
    rendered_args = [str(skill) if item == "{skill}" else item for item in args]
    result = subprocess.run(
        [python, str(script), *rendered_args],
        cwd=skill,
        text=True,
        capture_output=True,
        check=False,
        env={
            "HOME": str(test_home),
            "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
            "TMPDIR": str(test_home / "tmp"),
            "PYTHONNOUSERSITE": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONUTF8": "1",
            "LANG": "C",
        },
    )
    return {
        "name": label,
        "ok": result.returncode == 0,
        "exitCode": result.returncode,
        "stdout": result.stdout.strip(),
        "stderr": result.stderr.strip(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate all Skills in this repository")
    parser.add_argument(
        "--isolated",
        action="store_true",
        help="also run each Skill's empty-HOME isolated smoke test",
    )
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    skills_root = root / "skills"
    skills = sorted(
        path
        for path in skills_root.iterdir()
        if path.is_dir() and not path.name.startswith(".") and (path / "SKILL.md").is_file()
    ) if skills_root.is_dir() else []
    if not skills:
        print(json.dumps({"ok": False, "error": "no Skills found under skills/"}, indent=2))
        return 1

    python = str(Path(sys.executable).resolve())
    results: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="ansonley-test-all-") as temporary:
        test_home = Path(temporary) / "home"
        (test_home / "tmp").mkdir(parents=True)
        for skill in skills:
            checks = [
                run_check(
                    python,
                    skill,
                    label,
                    script_name,
                    check_args,
                    test_home,
                )
                for label, script_name, check_args in CHECKS
            ]
            if args.isolated:
                checks.append(
                    run_check(
                        python,
                        skill,
                        "isolated_smoke",
                        "run_isolated_smoke.py",
                        [],
                        test_home,
                    )
                )
            results.append(
                {
                    "skill": skill.name,
                    "ok": all(check["ok"] for check in checks),
                    "checks": checks,
                }
            )

    report = {"ok": all(item["ok"] for item in results), "skills": results}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
