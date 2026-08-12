#!/usr/bin/env python3
"""Report local and Ego Lite installation prerequisites without changing the machine."""

from __future__ import annotations

import argparse
import json
import platform
import shutil
import sys
from pathlib import Path

from detect_browser_backends import detect_environment


MINIMUM_PYTHON = (3, 10)
MACOS_INSTALL_COMMANDS = (
    "curl",
    "hdiutil",
    "ditto",
    "xattr",
    "open",
    "find",
    "mktemp",
    "uname",
)


def command_status(name: str) -> dict[str, object]:
    path = shutil.which(name)
    return {"available": bool(path)}


def redact_detection_paths(detection: dict[str, object]) -> dict[str, object]:
    local = detection.get("local")
    if isinstance(local, dict):
        ego = local.get("egoLite")
        if isinstance(ego, dict):
            paths = ego.pop("appPaths", [])
            ego["appLocations"] = [
                "system" if str(path).startswith("/Applications/") else "user"
                for path in paths
            ]
    return detection


def build_report(probe_root: Path | None = None) -> dict[str, object]:
    python_ok = sys.version_info[:2] >= MINIMUM_PYTHON
    system = platform.system()
    install_commands = {name: command_status(name) for name in MACOS_INSTALL_COMMANDS}
    missing_install_commands = [
        name for name, status in install_commands.items() if not status["available"]
    ]
    browser_detection = redact_detection_paths(
        detect_environment(runtime_probe=False, probe_root=probe_root)
    )

    return {
        "ok": python_ok,
        "skillRuntime": {
            "python": {
                "ok": python_ok,
                "version": platform.python_version(),
                "minimum": ".".join(str(item) for item in MINIMUM_PYTHON),
            },
            "thirdPartyPythonPackagesRequired": False,
        },
        "egoLiteInstaller": {
            "supportedPlatform": system == "Darwin",
            "platform": system,
            "requiredCommands": install_commands,
            "missingCommands": missing_install_commands,
            "readyForInstaller": system == "Darwin" and not missing_install_commands,
            "networkRequired": True,
            "writesSystemOrUserApplications": True,
            "requiresGuiOnboarding": True,
            "expectedCommandAfterOnboarding": "ego-browser",
            "expectedUserCommandDirectory": "~/.local/bin",
        },
        "browserBackends": browser_detection,
        "optionalDependencies": {
            "feishu": "optional; disabled mode keeps local records and chat reporting",
            "workbuddyAgentBrowser": "optional; requires node/npm and agent-browser only when selected",
            "chromeControl": "optional; supplied and capability-tested by the host Agent",
        },
        "privacy": {
            "browserProfilesInspected": False,
            "cookiesInspected": False,
            "credentialsInspected": False,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check ansonley-job-hunter prerequisites without installing anything"
    )
    parser.add_argument(
        "--probe-root",
        help="testing only: inspect a synthetic Applications root instead of the real machine",
    )
    args = parser.parse_args()
    try:
        report = build_report(Path(args.probe_root) if args.probe_root else None)
    except OSError as exc:
        report = {"ok": False, "error": str(exc)}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
