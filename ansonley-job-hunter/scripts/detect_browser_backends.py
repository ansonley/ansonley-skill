#!/usr/bin/env python3
"""Detect local browser candidates without inspecting browser user data."""

from __future__ import annotations

import argparse
import json
import platform
import shutil
import subprocess
from pathlib import Path


def command_path(name: str) -> str:
    return shutil.which(name) or ""


def run_probe(command: list[str], *, input_text: str | None = None, timeout: int = 15) -> dict:
    try:
        result = subprocess.run(
            command,
            input=input_text,
            text=True,
            capture_output=True,
            check=False,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "timeout"}
    except OSError:
        return {"ok": False, "error": "unavailable"}
    return {
        "ok": result.returncode == 0,
        "exitCode": result.returncode,
    }


def detect_environment(
    runtime_probe: bool = True, *, probe_root: Path | None = None
) -> dict:
    ego_command = command_path("ego-browser")
    agent_browser_command = command_path("agent-browser")
    node_command = command_path("node")

    if probe_root is None:
        system_applications = Path("/Applications")
        probe_home = Path.home()
    else:
        probe_root = probe_root.expanduser().resolve()
        system_applications = probe_root / "Applications"
        probe_home = probe_root / "home"

    ego_app_candidates = [
        system_applications / "ego lite.app",
        probe_home / "Applications/ego lite.app",
    ]
    ego_apps = [str(path) for path in ego_app_candidates if path.is_dir()]
    chrome_app = (system_applications / "Google Chrome.app").is_dir()
    workbuddy_app = (system_applications / "WorkBuddy.app").is_dir()

    ego_probe = {"ok": False, "skipped": True}
    if runtime_probe and ego_command:
        ego_probe = run_probe(
            [ego_command, "nodejs"],
            input_text="cliLog('ansonley-ego-ready')\n",
        )

    node_probe = {"ok": False, "skipped": True}
    agent_browser_probe = {"ok": False, "skipped": True}
    if runtime_probe and node_command:
        node_probe = run_probe([node_command, "-e", "console.log('ok')"])
    if runtime_probe and agent_browser_command:
        agent_browser_probe = run_probe([agent_browser_command, "--version"])

    ego_ready = bool(ego_command) and (ego_probe.get("ok") or not runtime_probe)
    agent_browser_ready = bool(agent_browser_command) and (
        agent_browser_probe.get("ok") or not runtime_probe
    )

    if ego_ready:
        recommendation = {
            "backend": "ego-lite",
            "reason": "ego-browser command is available",
            "requiresCapabilityProbe": True,
        }
    elif agent_browser_ready:
        recommendation = {
            "backend": "workbuddy-agent-browser",
            "reason": "agent-browser command is available but login must be verified",
            "requiresCapabilityProbe": True,
        }
    else:
        recommendation = {
            "backend": "auto",
            "reason": "no local certified runtime; ask the host to probe managed browser tools",
            "requiresCapabilityProbe": True,
        }

    return {
        "ok": True,
        "platform": {
            "system": platform.system(),
            "machine": platform.machine(),
            "egoLiteSupported": platform.system() == "Darwin",
        },
        "local": {
            "egoLite": {
                "appInstalled": bool(ego_apps),
                "appPaths": ego_apps,
                "commandAvailable": bool(ego_command),
                "runtimeProbe": ego_probe,
            },
            "chrome": {
                "appInstalled": chrome_app,
                "controlRequiresHostTool": True,
            },
            "workbuddy": {
                "appInstalled": workbuddy_app,
                "agentBrowserCommandAvailable": bool(agent_browser_command),
                "nodeAvailable": bool(node_command),
                "nodeProbe": node_probe,
                "agentBrowserProbe": agent_browser_probe,
            },
        },
        "hostManaged": {
            "codex-in-app": "requires_host_probe",
            "codex-chrome": "requires_host_probe",
            "computer-use": "requires_host_probe",
        },
        "recommendation": recommendation,
        "privacy": {
            "browserProfilesInspected": False,
            "cookiesInspected": False,
            "historyInspected": False,
        },
        "isolation": {
            "probeRootApplied": probe_root is not None,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Detect browser backends for ansonley-job-hunter")
    parser.add_argument(
        "--skip-runtime-probe",
        action="store_true",
        help="only inspect command/application presence; do not execute browser commands",
    )
    parser.add_argument(
        "--probe-root",
        help=(
            "testing only: resolve system/user Applications under this synthetic root "
            "instead of inspecting the real machine"
        ),
    )
    args = parser.parse_args()
    result = detect_environment(
        runtime_probe=not args.skip_runtime_probe,
        probe_root=Path(args.probe_root) if args.probe_root else None,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
