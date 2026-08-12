#!/usr/bin/env python3
"""Persist evidence-based browser backend selection in a runtime config."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from detect_browser_backends import detect_environment


BACKENDS = {
    "auto",
    "ego-lite",
    "codex-in-app",
    "codex-chrome",
    "computer-use",
    "workbuddy-agent-browser",
    "offline-simulation",
}
SCOPES = {"none", "installed", "synthetic", "authenticated"}
CHECKS = (
    "navigation",
    "semanticInspection",
    "input",
    "trustedTextInput",
    "pointerInput",
    "dialogHandling",
    "userHandoff",
    "authenticatedSession",
)


def parse_checks(values: list[str]) -> set[str]:
    parsed: set[str] = set()
    for value in values:
        for item in value.split(","):
            item = item.strip()
            if not item:
                continue
            if item == "all":
                parsed.update(CHECKS)
            elif item not in CHECKS:
                raise ValueError(f"unsupported capability check: {item}")
            else:
                parsed.add(item)
    return parsed


def choose_auto(runtime_probe: bool) -> tuple[str, str]:
    detection = detect_environment(runtime_probe=runtime_probe)
    recommendation = detection["recommendation"]
    return recommendation["backend"], recommendation["reason"]


def build_browser_config(
    current: dict,
    *,
    backend: str,
    scope: str,
    passed: set[str],
    failed: set[str],
    notes: list[str],
    auto_reason: str = "",
) -> dict:
    if backend not in BACKENDS:
        raise ValueError(f"unsupported backend: {backend}")
    if scope not in SCOPES:
        raise ValueError(f"unsupported verification scope: {scope}")
    if passed & failed:
        overlap = ", ".join(sorted(passed & failed))
        raise ValueError(f"checks cannot both pass and fail: {overlap}")

    previous_backend = current.get("selectedBackend")
    previous_checks = current.get("checks") if previous_backend == backend else None
    checks = {name: False for name in CHECKS}
    if isinstance(previous_checks, dict):
        for name in CHECKS:
            if isinstance(previous_checks.get(name), bool):
                checks[name] = previous_checks[name]
    for name in passed:
        checks[name] = True
    for name in failed:
        checks[name] = False

    if backend == "offline-simulation":
        status = "simulation_only"
        scope = "none"
        checks = {name: False for name in CHECKS}
    elif backend == "auto":
        status = "host_probe_required"
    elif scope == "authenticated" and all(checks.values()):
        status = "ready"
    elif failed:
        status = "limited"
    else:
        status = "candidate"

    combined_notes = [str(note).strip() for note in notes if str(note).strip()]
    if auto_reason:
        combined_notes.insert(0, auto_reason)

    return {
        "selectedBackend": backend,
        "status": status,
        "verificationScope": scope,
        "checkedAt": datetime.now(timezone.utc).isoformat(),
        "checks": checks,
        "notes": combined_notes,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Configure browser backend evidence")
    parser.add_argument("--config", required=True)
    parser.add_argument("--backend", choices=sorted(BACKENDS), required=True)
    parser.add_argument("--verification-scope", choices=sorted(SCOPES), default="none")
    parser.add_argument("--pass", action="append", default=[], dest="passed")
    parser.add_argument("--fail", action="append", default=[], dest="failed")
    parser.add_argument("--note", action="append", default=[])
    parser.add_argument("--skip-runtime-probe", action="store_true")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    config_path = Path(args.config).expanduser().resolve()
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
        if not isinstance(config, dict):
            raise ValueError("config root must be an object")
        passed = parse_checks(args.passed)
        failed = parse_checks(args.failed)
        backend = args.backend
        auto_reason = ""
        if backend == "auto":
            backend, auto_reason = choose_auto(runtime_probe=not args.skip_runtime_probe)
        current = config.get("browser") if isinstance(config.get("browser"), dict) else {}
        updated = build_browser_config(
            current,
            backend=backend,
            scope=args.verification_scope,
            passed=passed,
            failed=failed,
            notes=args.note,
            auto_reason=auto_reason,
        )
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 1

    result = {"ok": True, "applied": False, "browser": updated}
    if args.apply:
        config["browser"] = updated
        temporary = config_path.with_suffix(config_path.suffix + ".tmp")
        try:
            temporary.write_text(
                json.dumps(config, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            temporary.replace(config_path)
        except OSError as exc:
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
            return 1
        result["applied"] = True

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
