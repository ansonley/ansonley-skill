#!/usr/bin/env python3
"""Show and update the persistent first-run onboarding TodoList."""

from __future__ import annotations

import argparse
import json
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path


TASKS = (
    ("resume_profile", "读取简历并提取候选人画像"),
    ("direction_scope", "确认求职方向与搜索范围"),
    ("constraints_preferences", "确认薪资、用工与公司偏好"),
    ("greeting_reporting", "配置打招呼、补充消息与结果输出"),
    ("browser_final_review", "浏览器准备与最终确认"),
)
TASK_STATUSES = {"pending", "in_progress", "completed", "blocked"}
MARKERS = {
    "pending": "○",
    "in_progress": "→",
    "completed": "✓",
    "blocked": "!",
}


def default_onboarding() -> dict[str, object]:
    return {
        "status": "not_started",
        "completedAt": "",
        "questionRound": 0,
        "questionRoundLimit": 3,
        "tasks": [
            {"id": task_id, "label": label, "status": "pending"}
            for task_id, label in TASKS
        ],
    }


def normalize_onboarding(value: object) -> dict[str, object]:
    defaults = default_onboarding()
    if not isinstance(value, dict):
        return defaults

    existing_tasks = value.get("tasks")
    existing_by_id = {
        str(task.get("id")): task
        for task in existing_tasks
        if isinstance(existing_tasks, list) and isinstance(task, dict)
    } if isinstance(existing_tasks, list) else {}
    tasks = []
    for task_id, label in TASKS:
        existing = existing_by_id.get(task_id, {})
        status = existing.get("status", "pending")
        if status not in TASK_STATUSES:
            status = "pending"
        tasks.append({"id": task_id, "label": label, "status": status})

    question_round = value.get("questionRound", 0)
    if not isinstance(question_round, int) or isinstance(question_round, bool):
        question_round = 0
    return {
        "status": value.get("status", "not_started"),
        "completedAt": str(value.get("completedAt", "")),
        "questionRound": question_round,
        "questionRoundLimit": 3,
        "tasks": tasks,
    }


def parse_updates(values: list[str]) -> dict[str, str]:
    known_ids = {task_id for task_id, _ in TASKS}
    updates: dict[str, str] = {}
    for value in values:
        if "=" not in value:
            raise ValueError("--set expects TASK_ID=STATUS")
        task_id, status = (part.strip() for part in value.split("=", 1))
        if task_id not in known_ids:
            raise ValueError(f"unknown onboarding task: {task_id}")
        if status not in TASK_STATUSES:
            raise ValueError(f"unsupported task status: {status}")
        updates[task_id] = status
    return updates


def derive_status(onboarding: dict[str, object]) -> None:
    tasks = onboarding["tasks"]
    statuses = [task["status"] for task in tasks]  # type: ignore[index]
    if all(status == "completed" for status in statuses):
        onboarding["status"] = "ready"
        onboarding["completedAt"] = datetime.now(timezone.utc).isoformat()
    elif "blocked" in statuses:
        onboarding["status"] = "blocked"
        onboarding["completedAt"] = ""
    elif any(status in {"completed", "in_progress"} for status in statuses):
        onboarding["status"] = "in_progress"
        onboarding["completedAt"] = ""
    else:
        onboarding["status"] = "not_started"
        onboarding["completedAt"] = ""


def validate(onboarding: dict[str, object]) -> None:
    question_round = onboarding["questionRound"]
    if not isinstance(question_round, int) or not 0 <= question_round <= 3:
        raise ValueError("question round must be an integer from 0 to 3")
    tasks = onboarding["tasks"]
    in_progress = sum(task["status"] == "in_progress" for task in tasks)  # type: ignore[index]
    if in_progress > 1:
        raise ValueError("only one onboarding task may be in_progress")


def render_markdown(onboarding: dict[str, object]) -> str:
    tasks = onboarding["tasks"]
    completed = sum(task["status"] == "completed" for task in tasks)  # type: ignore[index]
    lines = [f"配置进度 {completed}/{len(tasks)}"]
    for task in tasks:  # type: ignore[assignment]
        lines.append(f"{MARKERS[task['status']]} {task['label']}")
    question_round = onboarding["questionRound"]
    if question_round:
        lines.extend(["", f"问题进度：第 {question_round}/3 轮"])
    else:
        lines.extend(["", "问题进度：尚未开始"])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Show or update onboarding progress")
    parser.add_argument("--config", required=True)
    parser.add_argument(
        "--set",
        action="append",
        default=[],
        metavar="TASK_ID=STATUS",
        dest="updates",
    )
    parser.add_argument("--round", type=int, dest="question_round")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    config_path = Path(args.config).expanduser().resolve()
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
        if not isinstance(config, dict):
            raise ValueError("config root must be an object")
        onboarding = normalize_onboarding(config.get("onboarding"))
        updated = deepcopy(onboarding)
        by_id = {task["id"]: task for task in updated["tasks"]}  # type: ignore[index]
        for task_id, status in parse_updates(args.updates).items():
            by_id[task_id]["status"] = status
        if args.question_round is not None:
            updated["questionRound"] = args.question_round
        validate(updated)
        derive_status(updated)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 1

    if args.apply:
        config["onboarding"] = updated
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

    print(
        json.dumps(
            {
                "ok": True,
                "applied": args.apply,
                "onboarding": updated,
                "markdown": render_markdown(updated),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
