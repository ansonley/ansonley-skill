#!/usr/bin/env python3
"""Validate runtime config with no third-party Python dependencies."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


ALLOWED_STAGES = {"onboarding", "simulation", "live"}
ALLOWED_STRATEGY_STATUS = {"draft", "simulation_pending", "approved"}
ALLOWED_BROWSER_BACKENDS = {
    "auto",
    "ego-lite",
    "codex-in-app",
    "codex-chrome",
    "computer-use",
    "workbuddy-agent-browser",
    "offline-simulation",
}
ALLOWED_BROWSER_STATUS = {
    "not_configured",
    "host_probe_required",
    "candidate",
    "limited",
    "simulation_only",
    "ready",
}
REQUIRED_BROWSER_CHECKS = (
    "navigation",
    "semanticInspection",
    "input",
    "trustedTextInput",
    "pointerInput",
    "dialogHandling",
    "userHandoff",
    "authenticatedSession",
)
REQUIRED_ONBOARDING_TASKS = (
    "resume_profile",
    "direction_scope",
    "constraints_preferences",
    "greeting_reporting",
    "browser_final_review",
)
ALLOWED_ONBOARDING_STATUS = {"not_started", "in_progress", "blocked", "ready"}
ALLOWED_TASK_STATUS = {"pending", "in_progress", "completed", "blocked"}


def nonempty_strings(value: Any) -> bool:
    return isinstance(value, list) and bool(value) and all(
        isinstance(item, str) and item.strip() for item in value
    )


def is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def validate(config: dict, stage: str) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    if stage not in ALLOWED_STAGES:
        return [f"unsupported stage: {stage}"], warnings
    if not isinstance(config, dict):
        return ["config root must be an object"], warnings
    if not isinstance(config.get("schemaVersion"), str):
        errors.append("schemaVersion must be a string")

    candidate = config.get("candidate")
    onboarding = config.get("onboarding")
    browser = config.get("browser")
    search = config.get("search")
    strategy = config.get("strategy")
    greeting = config.get("greeting")
    execution = config.get("execution")
    outputs = config.get("outputs")

    for name, value in (
        ("onboarding", onboarding),
        ("browser", browser),
        ("candidate", candidate),
        ("search", search),
        ("strategy", strategy),
        ("greeting", greeting),
        ("execution", execution),
        ("outputs", outputs),
    ):
        if not isinstance(value, dict):
            errors.append(f"{name} must be an object")

    if errors:
        return errors, warnings

    onboarding_status = onboarding.get("status")
    question_round = onboarding.get("questionRound")
    question_round_limit = onboarding.get("questionRoundLimit")
    tasks = onboarding.get("tasks")
    if onboarding_status not in ALLOWED_ONBOARDING_STATUS:
        errors.append("onboarding.status is unsupported")
    if not is_int(question_round) or not 0 <= question_round <= 3:
        errors.append("onboarding.questionRound must be an integer from 0 to 3")
    if question_round_limit != 3:
        errors.append("onboarding.questionRoundLimit must remain 3")
    task_statuses: dict[str, str] = {}
    if not isinstance(tasks, list):
        errors.append("onboarding.tasks must be an array")
    else:
        for index, task in enumerate(tasks):
            if not isinstance(task, dict):
                errors.append(f"onboarding task {index} must be an object")
                continue
            task_id = str(task.get("id", "")).strip()
            label = str(task.get("label", "")).strip()
            task_status = task.get("status")
            if not task_id or task_id in task_statuses:
                errors.append(f"onboarding task {index} has a missing or duplicate id")
            if not label:
                errors.append(f"onboarding task {index} needs a label")
            if task_status not in ALLOWED_TASK_STATUS:
                errors.append(f"onboarding task {index} has unsupported status")
            if task_id:
                task_statuses[task_id] = str(task_status)
        if tuple(task_statuses) != REQUIRED_ONBOARDING_TASKS:
            errors.append("onboarding.tasks must use the required ordered task ids")
        if sum(status == "in_progress" for status in task_statuses.values()) > 1:
            errors.append("onboarding.tasks allows at most one in_progress task")
    if onboarding_status == "ready" and any(
        task_statuses.get(task_id) != "completed" for task_id in REQUIRED_ONBOARDING_TASKS
    ):
        errors.append("onboarding.status=ready requires every onboarding task completed")

    backend = browser.get("selectedBackend")
    browser_status = browser.get("status")
    browser_scope = browser.get("verificationScope")
    browser_checks = browser.get("checks")
    if backend not in ALLOWED_BROWSER_BACKENDS:
        errors.append("browser.selectedBackend is unsupported")
    if browser_status not in ALLOWED_BROWSER_STATUS:
        errors.append("browser.status is unsupported")
    if browser_scope not in {"none", "installed", "synthetic", "authenticated"}:
        errors.append("browser.verificationScope is unsupported")
    if not isinstance(browser_checks, dict):
        errors.append("browser.checks must be an object")
        browser_checks = {}
    else:
        for check in REQUIRED_BROWSER_CHECKS:
            if not isinstance(browser_checks.get(check), bool):
                errors.append(f"browser.checks.{check} must be boolean")

    if stage == "onboarding" and browser_status not in {"ready", "simulation_only"}:
        errors.append("finish browser setup or explicitly select offline-simulation")
    if stage == "onboarding" and onboarding_status != "ready":
        errors.append("finish every onboarding Todo before final onboarding validation")
    if backend == "offline-simulation" and browser_status != "simulation_only":
        errors.append("offline-simulation requires browser.status=simulation_only")
    if browser_status == "ready":
        if browser_scope != "authenticated":
            errors.append("browser.status=ready requires authenticated verification")
        missing = [name for name in REQUIRED_BROWSER_CHECKS if browser_checks.get(name) is not True]
        if missing:
            errors.append("browser.status=ready is missing checks: " + ", ".join(missing))

    if not nonempty_strings(candidate.get("capabilities")):
        errors.append("candidate.capabilities needs at least one capability")
    if not nonempty_strings(candidate.get("targetRoles")):
        errors.append("candidate.targetRoles needs at least one target role")

    hard = candidate.get("hardConstraints")
    if not isinstance(hard, dict):
        errors.append("candidate.hardConstraints must be an object")
    else:
        cities = hard.get("cities")
        remote = hard.get("remotePreference")
        if not nonempty_strings(cities) and remote == "unspecified":
            errors.append("set candidate.hardConstraints.cities or remotePreference")

    if not nonempty_strings(search.get("keywords")):
        errors.append("search.keywords needs at least one keyword")
    if not nonempty_strings(search.get("cityOrder")):
        errors.append("search.cityOrder needs at least one city")
    if not isinstance(search.get("cityCodes"), dict) or not search.get("cityCodes"):
        errors.append("search.cityCodes needs at least one verified city code")

    version = strategy.get("version")
    if not isinstance(version, int) or version < 1:
        errors.append("strategy.version must be an integer >= 1")
    if strategy.get("status") not in ALLOWED_STRATEGY_STATUS:
        errors.append("strategy.status must be draft, simulation_pending, or approved")
    for field in ("hardExclusions", "softPreferences", "exceptions"):
        if not isinstance(strategy.get(field), list):
            errors.append(f"strategy.{field} must be an array")

    ready = greeting.get("bossDefaultMessageReady")
    if not isinstance(ready, bool):
        errors.append("answer whether greeting.bossDefaultMessageReady is true or false")
    supplemental = greeting.get("supplementalMessage")
    if not isinstance(supplemental, dict):
        errors.append("greeting.supplementalMessage must be an object")
    elif supplemental.get("enabled") is True and not str(supplemental.get("content", "")).strip():
        errors.append("enabled supplemental message requires content")
    role_specific = greeting.get("roleSpecificMessages")
    if not isinstance(role_specific, dict):
        errors.append("greeting.roleSpecificMessages must be an object")
    elif role_specific.get("enabled") is True:
        rules = role_specific.get("rules")
        if not isinstance(rules, list) or not rules:
            errors.append("enabled role-specific messages require at least one rule")
        else:
            for index, rule in enumerate(rules):
                if not isinstance(rule, dict) or not str(rule.get("rolePattern", "")).strip():
                    errors.append(f"role-specific rule {index} needs rolePattern")
                if not isinstance(rule, dict) or not str(rule.get("content", "")).strip():
                    errors.append(f"role-specific rule {index} needs content")

    if execution.get("confirmBeforeLiveRun") is not True:
        errors.append("execution.confirmBeforeLiveRun must remain true")
    if execution.get("stopAfterInitialGreeting") is not True:
        errors.append("execution.stopAfterInitialGreeting must remain true")
    limit = execution.get("perRunLimit")
    if not is_int(limit) or limit < 1:
        errors.append("execution.perRunLimit must be a positive integer")
    guard = execution.get("batchGuard")
    if not isinstance(guard, dict):
        errors.append("execution.batchGuard must be an object")
    else:
        if guard.get("enabled") is not True:
            errors.append("execution.batchGuard.enabled must remain true")
        consecutive = guard.get("maxConsecutiveSameFailures")
        if not is_int(consecutive) or not 2 <= consecutive <= 3:
            errors.append("batch guard consecutive failure limit must be 2 or 3")
        rate = guard.get("maxFailureRate")
        if not is_number(rate) or not 0 < rate <= 0.30:
            errors.append("batch guard failure rate must be in (0, 0.30]")
        min_failures = guard.get("minFailuresForRate")
        if not is_int(min_failures) or min_failures != 2:
            errors.append("batch guard minFailuresForRate must remain 2")
        min_processed = guard.get("minProcessedForRate")
        if not is_int(min_processed) or not 2 <= min_processed <= 3:
            errors.append("batch guard minProcessedForRate must be 2 or 3")
        retries = guard.get("maxRetriesPerPosition")
        if not is_int(retries) or not 0 <= retries <= 1:
            errors.append("batch guard maxRetriesPerPosition must be 0 or 1")
        if guard.get("stopOnCriticalInvariantFailure") is not True:
            errors.append("batch guard must stop on critical invariant failure")
        if guard.get("requireSupplementVerification") is not True:
            errors.append("batch guard must require supplemental-message verification")
        if guard.get("requireSupplementFlowCanary") is not True:
            errors.append("batch guard must require a supplemental-flow canary")

    if outputs.get("localRecords") is not True:
        errors.append("outputs.localRecords must remain true for deduplication")
    feishu = outputs.get("feishu")
    if not isinstance(feishu, dict):
        errors.append("outputs.feishu must be an object")
    else:
        if feishu.get("recordIdentity") != "stable_local_key":
            errors.append("outputs.feishu.recordIdentity must be stable_local_key")
        metrics = feishu.get("metrics")
        if not isinstance(metrics, dict):
            errors.append("outputs.feishu.metrics must be an object")
        else:
            if metrics.get("rateScale") != "ratio_0_1":
                errors.append("Feishu rateScale must be ratio_0_1")
            if metrics.get("zeroDenominator") != "null":
                errors.append("Feishu zeroDenominator must be null")
            digits = metrics.get("roundDigits")
            if not is_int(digits) or not 1 <= digits <= 8:
                errors.append("Feishu roundDigits must be an integer from 1 to 8")
            if metrics.get("readbackRequired") is not True:
                errors.append("Feishu readbackRequired must remain true")
        if feishu.get("enabled") is True:
            if feishu.get("mode") not in {"existing", "create"}:
                warnings.append("Feishu is enabled but mode is not existing/create; use local fallback")
            if feishu.get("connectionStatus") != "ready":
                warnings.append("Feishu is not ready; continue with local records and chat summary")

    if stage == "live" and strategy.get("status") != "approved":
        errors.append("live stage requires strategy.status=approved")
    if stage == "live" and browser_status != "ready":
        errors.append("live stage requires browser.status=ready")
    if stage == "live" and backend == "offline-simulation":
        errors.append("offline-simulation cannot run live")

    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate ansonley-job-hunter config")
    parser.add_argument("--config", required=True)
    parser.add_argument("--stage", choices=sorted(ALLOWED_STAGES), required=True)
    parser.add_argument("--json", action="store_true", dest="json_output")
    args = parser.parse_args()

    try:
        config = json.loads(Path(args.config).read_text(encoding="utf-8"))
        errors, warnings = validate(config, args.stage)
    except (OSError, json.JSONDecodeError) as exc:
        errors, warnings = [str(exc)], []

    result = {"ok": not errors, "stage": args.stage, "errors": errors, "warnings": warnings}
    if args.json_output:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("OK" if result["ok"] else "INVALID")
        for warning in warnings:
            print(f"warning: {warning}")
        for error in errors:
            print(f"error: {error}")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
