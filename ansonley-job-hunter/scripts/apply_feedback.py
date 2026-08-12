#!/usr/bin/env python3
"""Apply confirmed qualitative feedback as a new strategy version."""

from __future__ import annotations

import argparse
import json
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


RULE_FIELDS = {
    "hardExclusions": ("hardExclusionsAdd", "hardExclusionsRemove"),
    "softPreferences": ("softPreferencesAdd", "softPreferencesRemove"),
    "exceptions": ("exceptionsAdd", "exceptionsRemove"),
}
STRING_FIELDS = {
    ("strategy", "requiredInformation"): (
        "requiredInformationAdd",
        "requiredInformationRemove",
    ),
    ("search", "keywords"): ("searchKeywordsAdd", "searchKeywordsRemove"),
}


def unique_strings(values: list[Any]) -> list[str]:
    result: list[str] = []
    for value in values:
        if isinstance(value, str) and value.strip() and value not in result:
            result.append(value)
    return result


def update_rules(existing: list, additions: list, removals: list, field: str) -> list:
    remove_ids = set(unique_strings(removals))
    result = [rule for rule in existing if isinstance(rule, dict) and rule.get("id") not in remove_ids]
    known = {rule.get("id") for rule in result}
    for rule in additions:
        if not isinstance(rule, dict) or not isinstance(rule.get("id"), str) or not rule["id"].strip():
            raise ValueError(f"{field} additions require a non-empty rule id")
        if rule["id"] in known:
            raise ValueError(f"duplicate rule id in {field}: {rule['id']}")
        result.append(deepcopy(rule))
        known.add(rule["id"])
    return result


def preview(config: dict, feedback: dict) -> dict:
    if feedback.get("confirmed") is not True:
        raise ValueError("feedback.confirmed must be true")
    impact = feedback.get("impactPreview")
    if not isinstance(impact, dict) or impact.get("reviewed") is not True:
        raise ValueError("feedback.impactPreview.reviewed must be true")
    current_version = config.get("strategy", {}).get("version")
    if feedback.get("baseStrategyVersion") != current_version:
        raise ValueError(
            f"stale feedback: expected base strategy {current_version}, "
            f"got {feedback.get('baseStrategyVersion')}"
        )

    updated = deepcopy(config)
    changes = feedback.get("changes")
    if not isinstance(changes, dict):
        raise ValueError("feedback.changes must be an object")

    for target, (add_key, remove_key) in RULE_FIELDS.items():
        existing = updated["strategy"].get(target, [])
        updated["strategy"][target] = update_rules(
            existing,
            changes.get(add_key, []),
            changes.get(remove_key, []),
            target,
        )

    for (section, target), (add_key, remove_key) in STRING_FIELDS.items():
        existing = unique_strings(updated[section].get(target, []))
        removals = set(unique_strings(changes.get(remove_key, [])))
        values = [value for value in existing if value not in removals]
        values.extend(value for value in unique_strings(changes.get(add_key, [])) if value not in values)
        updated[section][target] = values

    updated["strategy"]["version"] = current_version + 1
    updated["strategy"]["status"] = "simulation_pending"
    return updated


def atomic_json_write(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply confirmed job-strategy feedback")
    parser.add_argument("--config", required=True)
    parser.add_argument("--feedback", required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    try:
        config_path = Path(args.config).resolve()
        feedback_path = Path(args.feedback).resolve()
        config = json.loads(config_path.read_text(encoding="utf-8"))
        feedback = json.loads(feedback_path.read_text(encoding="utf-8"))
        updated = preview(config, feedback)

        result = {
            "ok": True,
            "applied": False,
            "feedbackId": feedback.get("feedbackId"),
            "oldVersion": config["strategy"]["version"],
            "newVersion": updated["strategy"]["version"],
            "newStatus": updated["strategy"]["status"],
        }
        if args.apply:
            workspace = config_path.parent.parent
            history = config_path.parent / "strategy-history" / f"v{config['strategy']['version']}.json"
            if history.exists():
                archived = json.loads(history.read_text(encoding="utf-8"))
                if archived != config["strategy"]:
                    raise ValueError(f"strategy history conflict: {history}")
            else:
                atomic_json_write(history, config["strategy"])

            atomic_json_write(config_path, updated)
            receipt = deepcopy(feedback)
            receipt["appliedAt"] = datetime.now(timezone.utc).isoformat()
            receipt["resultStrategyVersion"] = updated["strategy"]["version"]
            receipt_name = f"{feedback.get('feedbackId') or 'feedback'}.json"
            atomic_json_write(workspace / "feedback" / receipt_name, receipt)
            result["applied"] = True

        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
