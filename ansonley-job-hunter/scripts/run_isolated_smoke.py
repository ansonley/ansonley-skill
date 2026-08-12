#!/usr/bin/env python3
"""Run first-use smoke tests from a temporary Skill install and empty HOME."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


IGNORED_COPY_NAMES = (
    ".DS_Store",
    ".git",
    "__pycache__",
    "*.pyc",
    "*.pyo",
    "ansonley-job-hunter-workspace",
)


def run(
    command: list[str], *, cwd: Path, env: dict[str, str], expected: set[int] = {0}
) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        command,
        cwd=cwd,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode not in expected:
        raise RuntimeError(
            f"unexpected exit code {result.returncode}: {Path(command[0]).name} {Path(command[1]).name}\n"
            f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        )
    return result


def parse_json(result: subprocess.CompletedProcess[str]) -> Any:
    return json.loads(result.stdout)


def isolated_environment(root: Path) -> dict[str, str]:
    fake_home = root / "home"
    fake_tmp = root / "tmp"
    xdg_root = root / "xdg"
    for path in (
        fake_home,
        fake_tmp,
        xdg_root / "config",
        xdg_root / "cache",
        xdg_root / "data",
    ):
        path.mkdir(parents=True, exist_ok=True)
    return {
        "HOME": str(fake_home),
        "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
        "TMPDIR": str(fake_tmp),
        "XDG_CONFIG_HOME": str(xdg_root / "config"),
        "XDG_CACHE_HOME": str(xdg_root / "cache"),
        "XDG_DATA_HOME": str(xdg_root / "data"),
        "PYTHONNOUSERSITE": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUTF8": "1",
        "LANG": "C",
    }


def stage(name: str, evidence: dict[str, Any] | None = None) -> dict[str, Any]:
    return {"name": name, "ok": True, "evidence": evidence or {}}


def execute(root: Path, keep: bool) -> dict[str, Any]:
    source_skill = Path(__file__).resolve().parent.parent
    env = isolated_environment(root)
    fake_home = Path(env["HOME"])
    fake_machine = root / "machine"
    (fake_machine / "Applications").mkdir(parents=True, exist_ok=True)
    (fake_machine / "home/Applications").mkdir(parents=True, exist_ok=True)
    project = root / "project"
    project.mkdir(parents=True, exist_ok=True)

    installed_skill = fake_home / ".codex/skills/ansonley-job-hunter"
    installed_skill.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        source_skill,
        installed_skill,
        ignore=shutil.ignore_patterns(*IGNORED_COPY_NAMES),
    )

    python = str(Path(sys.executable).resolve())
    scripts = installed_skill / "scripts"
    stages: list[dict[str, Any]] = []
    copied_private_markers = [
        marker
        for marker in (".DS_Store", "__pycache__", "ansonley-job-hunter-workspace")
        if any(path.name == marker for path in installed_skill.rglob("*"))
    ]
    if copied_private_markers:
        raise RuntimeError("temporary Skill install contains ignored runtime artifacts")
    stages.append(
        stage(
            "temporary_skill_install",
            {"agentSkillDirectory": ".codex/skills/ansonley-job-hunter"},
        )
    )

    prerequisites = parse_json(
        run(
            [
                python,
                str(scripts / "check_prerequisites.py"),
                "--probe-root",
                str(fake_machine),
            ],
            cwd=project,
            env=env,
        )
    )
    detected = prerequisites["browserBackends"]
    if any(
        (
            detected["local"]["egoLite"]["appInstalled"],
            detected["local"]["egoLite"]["commandAvailable"],
            detected["local"]["chrome"]["appInstalled"],
            detected["local"]["workbuddy"]["appInstalled"],
            detected["local"]["workbuddy"]["agentBrowserCommandAvailable"],
            detected["local"]["workbuddy"]["nodeAvailable"],
        )
    ):
        raise RuntimeError("empty dependency probe inherited a browser dependency")
    if detected["recommendation"]["backend"] != "auto":
        raise RuntimeError("empty dependency probe did not request a host capability probe")
    stages.append(
        stage(
            "empty_dependency_detection",
            {
                "egoLite": "not_detected",
                "chrome": "not_detected",
                "workbuddy": "not_detected",
                "node": "not_detected",
                "recommendation": "host_probe_required",
            },
        )
    )

    first_init = parse_json(
        run([python, str(scripts / "init_workspace.py")], cwd=project, env=env)
    )
    workspace = project / "ansonley-job-hunter-workspace"
    expected_files = (
        "config/config.json",
        "data/application-records.json",
        "state/current-batch.json",
        "state/manifest.json",
        ".gitignore",
    )
    missing = [name for name in expected_files if not (workspace / name).is_file()]
    if missing:
        raise RuntimeError("initialization omitted files: " + ", ".join(missing))
    if Path(str(first_init.get("root", ""))).resolve() != workspace.resolve():
        raise RuntimeError("default runtime workspace did not resolve under the empty project")

    second_init = parse_json(
        run([python, str(scripts / "init_workspace.py")], cwd=project, env=env)
    )
    if any(value != "preserved" for value in second_init["files"].values()):
        raise RuntimeError("second initialization did not preserve every existing file")
    stages.append(
        stage(
            "workspace_initialization",
            {"firstRun": "created", "secondRun": "preserved", "missingFiles": []},
        )
    )

    config_path = workspace / "config/config.json"
    unconfigured = parse_json(
        run(
            [
                python,
                str(scripts / "validate_config.py"),
                "--config",
                str(config_path),
                "--stage",
                "onboarding",
                "--json",
            ],
            cwd=project,
            env=env,
            expected={1},
        )
    )
    if unconfigured.get("ok") is not False or not unconfigured.get("errors"):
        raise RuntimeError("unconfigured onboarding was not blocked")
    stages.append(
        stage(
            "unconfigured_onboarding_gate",
            {"blocked": True, "errorCount": len(unconfigured["errors"])},
        )
    )

    configured = parse_json(
        run(
            [
                python,
                str(scripts / "configure_browser_backend.py"),
                "--config",
                str(config_path),
                "--backend",
                "auto",
                "--verification-scope",
                "installed",
                "--skip-runtime-probe",
                "--apply",
            ],
            cwd=project,
            env=env,
        )
    )
    if configured["browser"]["status"] != "host_probe_required":
        raise RuntimeError("empty environment auto-configured a live browser")
    stages.append(
        stage(
            "empty_environment_auto_configuration",
            {"backend": "auto", "status": "host_probe_required"},
        )
    )

    compile_result = run(
        [python, "-m", "compileall", "-q", "-f", str(scripts)],
        cwd=project,
        env=env,
    )
    if compile_result.stdout.strip() or compile_result.stderr.strip():
        raise RuntimeError("script compilation emitted unexpected output")
    self_test = parse_json(
        run([python, str(scripts / "self_test.py")], cwd=project, env=env)
    )
    if self_test.get("ok") is not True:
        raise RuntimeError("installed-copy self-test failed")
    stages.append(
        stage(
            "installed_copy_script_regression",
            {"compiled": True, "selfTests": self_test.get("tests")},
        )
    )

    report: dict[str, Any] = {
        "ok": True,
        "isolation": {
            "temporaryHome": True,
            "temporaryXdgDirectories": True,
            "temporaryTmpdir": True,
            "minimalPath": True,
            "userSitePackagesDisabled": True,
            "systemApplicationsMasked": True,
            "sourceSkillExecutedDirectly": False,
        },
        "stages": stages,
        "installerPrerequisites": {
            "pythonReady": prerequisites["skillRuntime"]["python"]["ok"],
            "egoLiteInstallerSupported": prerequisites["egoLiteInstaller"][
                "supportedPlatform"
            ],
            "egoLiteInstallerCommandsReady": prerequisites["egoLiteInstaller"][
                "readyForInstaller"
            ],
        },
        "externalActions": {
            "networkAccess": False,
            "softwareInstalled": False,
            "browserStarted": False,
            "bossAccessed": False,
            "feishuAccessed": False,
        },
        "limitations": [
            "This proves Skill scripts and empty-environment branches, not macOS app installation.",
            "Use a clean macOS VM or spare Mac for the Ego Lite DMG and GUI onboarding flow.",
            "Use a new macOS user to test per-user Agent discovery without exposing daily profiles.",
        ],
    }
    if keep:
        report["debugRoot"] = str(root)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Test ansonley-job-hunter from a temporary install and empty HOME"
    )
    parser.add_argument("--output", help="optional JSON report path")
    parser.add_argument(
        "--keep",
        action="store_true",
        help="preserve the generated temporary root for debugging",
    )
    args = parser.parse_args()

    root = Path(tempfile.mkdtemp(prefix="ansonley-isolated-smoke-"))
    exit_code = 0
    try:
        report = execute(root, args.keep)
    except (OSError, ValueError, KeyError, json.JSONDecodeError, RuntimeError) as exc:
        report = {
            "ok": False,
            "error": str(exc),
            "debugRoot": str(root) if args.keep else "",
        }
        exit_code = 1

    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        output_path = Path(args.output).expanduser().resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(rendered, encoding="utf-8")
    print(rendered, end="")

    if not args.keep:
        shutil.rmtree(root)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
