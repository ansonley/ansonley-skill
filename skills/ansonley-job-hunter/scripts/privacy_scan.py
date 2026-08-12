#!/usr/bin/env python3
"""Scan distributable Skill text for likely personal paths, IDs, and private URLs."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


TEXT_SUFFIXES = {".md", ".json", ".yaml", ".yml", ".py", ".sh", ".txt"}
PATTERNS = {
    "mac_home_path": re.compile(r"/Users/[A-Za-z0-9._-]+/"),
    "linux_home_path": re.compile(r"/home/[A-Za-z0-9._-]+/"),
    "private_feishu_resource": re.compile(
        r"https?://[^\s\"']*feishu\.cn/(?:base|docx)/[A-Za-z0-9_-]{6,}", re.IGNORECASE
    ),
    "feishu_table_id": re.compile(r"\btbl[A-Za-z0-9]{8,}\b"),
    "real_boss_job_url": re.compile(r"zhipin\.com/[^\s\"']*job_detail/[A-Za-z0-9_-]{8,}"),
    "mainland_phone": re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"),
    "email": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
}


def scan(root: Path) -> list[dict]:
    findings: list[dict] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        if "__pycache__" in path.parts:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for name, pattern in PATTERNS.items():
            for match in pattern.finditer(text):
                value = match.group(0)
                if name == "email" and value.lower().endswith("@example.com"):
                    continue
                line = text.count("\n", 0, match.start()) + 1
                findings.append(
                    {
                        "type": name,
                        "file": str(path.relative_to(root)),
                        "line": line,
                    }
                )
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan Skill for likely private data")
    parser.add_argument("path")
    args = parser.parse_args()
    root = Path(args.path).resolve()
    findings = scan(root)
    print(json.dumps({"ok": not findings, "findings": findings}, ensure_ascii=False, indent=2))
    return 0 if not findings else 1


if __name__ == "__main__":
    raise SystemExit(main())
