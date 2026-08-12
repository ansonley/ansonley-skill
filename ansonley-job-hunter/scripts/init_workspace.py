#!/usr/bin/env python3
"""Initialize an isolated runtime workspace without overwriting user data."""

from __future__ import annotations

import argparse
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path


DEFAULT_DIR = "ansonley-job-hunter-workspace"
DIRECTORIES = (
    "config/strategy-history",
    "data",
    "feedback",
    "simulations",
    "reports",
    "logs",
    "state",
)


def safe_root(raw: str | None) -> Path:
    root = Path(raw or DEFAULT_DIR).expanduser().resolve()
    forbidden = {Path("/").resolve(), Path.home().resolve()}
    if root in forbidden:
        raise ValueError("workspace root must be a dedicated subdirectory, not / or the home directory")
    return root


def copy_if_missing(source: Path, destination: Path) -> str:
    if destination.exists():
        return "preserved"
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)
    return "created"


def initialize(root: Path, skill_root: Path) -> dict:
    root.mkdir(parents=True, exist_ok=True)
    for relative in DIRECTORIES:
        (root / relative).mkdir(parents=True, exist_ok=True)

    assets = skill_root / "assets"
    results = {
        "config/config.json": copy_if_missing(
            assets / "config.template.json", root / "config/config.json"
        ),
        "data/application-records.json": copy_if_missing(
            assets / "application-records.template.json",
            root / "data/application-records.json",
        ),
        "state/current-batch.json": copy_if_missing(
            assets / "batch-events.template.json",
            root / "state/current-batch.json",
        ),
        ".gitignore": copy_if_missing(assets / "runtime.gitignore", root / ".gitignore"),
    }

    manifest_path = root / "state/manifest.json"
    if manifest_path.exists():
        results["state/manifest.json"] = "preserved"
    else:
        manifest = {
            "skill": "ansonley-job-hunter",
            "schemaVersion": "1.0",
            "runtimeRoot": str(root),
            "createdAt": datetime.now(timezone.utc).isoformat(),
        }
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        results["state/manifest.json"] = "created"

    return {"ok": True, "root": str(root), "files": results}


def main() -> int:
    parser = argparse.ArgumentParser(description="Initialize ansonley-job-hunter workspace")
    parser.add_argument(
        "--root",
        help=f"runtime workspace; default is ./{DEFAULT_DIR}",
    )
    args = parser.parse_args()

    try:
        root = safe_root(args.root)
        skill_root = Path(__file__).resolve().parent.parent
        result = initialize(root, skill_root)
    except (OSError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 1

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
