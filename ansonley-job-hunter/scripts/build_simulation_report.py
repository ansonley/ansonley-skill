#!/usr/bin/env python3
"""Build a complete-JD simulation report while enforcing zero external actions."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


ALLOWED_DECISIONS = {"would_contact", "skip", "needs_review"}


def cell(value: object) -> str:
    return str(value or "").replace("|", "\\|").replace("\n", " ").strip()


def bullets(values: object) -> str:
    if not isinstance(values, list) or not values:
        return "- 未记录"
    return "\n".join(f"- {value}" for value in values)


def validate_input(config: dict, payload: dict) -> list[str]:
    errors: list[str] = []
    if payload.get("mode") != "simulation":
        errors.append("mode must equal simulation")
    if payload.get("communicationActions") != []:
        errors.append("communicationActions must be an empty array")
    if payload.get("externalWrites") != []:
        errors.append("externalWrites must be an empty array")
    if payload.get("strategyVersion") != config.get("strategy", {}).get("version"):
        errors.append("simulation strategyVersion must match config strategy.version")
    jobs = payload.get("jobs")
    if not isinstance(jobs, list):
        errors.append("jobs must be an array")
        return errors
    for index, job in enumerate(jobs):
        if not isinstance(job, dict):
            errors.append(f"job {index} must be an object")
            continue
        decision = job.get("decision")
        if decision not in ALLOWED_DECISIONS:
            errors.append(f"job {index} has unsupported decision: {decision}")
        if decision == "would_contact":
            for field in ("id", "title", "company", "url", "retrievedAt"):
                if not str(job.get(field, "")).strip():
                    errors.append(f"would_contact job {index} missing {field}")
            jd = job.get("jd")
            if not isinstance(jd, dict) or not str(jd.get("fullText", "")).strip():
                errors.append(f"would_contact job {index} missing complete jd.fullText")
    return errors


def build_report(config: dict, payload: dict) -> str:
    jobs = payload["jobs"]
    selected = [job for job in jobs if job["decision"] == "would_contact"]
    skipped = [job for job in jobs if job["decision"] == "skip"]
    review = [job for job in jobs if job["decision"] == "needs_review"]
    scope = payload.get("scope", {})

    lines = [
        f"# 模拟投递报告：{payload.get('runId', '')}",
        "",
        "> 模式：simulation（未执行任何真实沟通或外部写入）",
        f"> 策略版本：v{payload.get('strategyVersion')}",
        "",
        "## 范围与汇总",
        "",
        f"- 搜索关键词：{', '.join(scope.get('keywords', [])) or '未记录'}",
        f"- 城市：{', '.join(scope.get('cities', [])) or '未记录'}",
        f"- 单轮上限：{scope.get('perRunLimit', config.get('execution', {}).get('perRunLimit'))}",
        f"- 候选总数：{len(jobs)}",
        f"- 预投递：{len(selected)}",
        f"- 跳过：{len(skipped)}",
        f"- 待人工判断：{len(review)}",
        "",
        "## 预投递职位与完整 JD",
        "",
    ]

    if not selected:
        lines.extend(["本轮没有预投递职位。", ""])

    for number, job in enumerate(selected, 1):
        jd = job["jd"]
        lines.extend(
            [
                f"### {number}. {job['title']}｜{job['company']}",
                "",
                f"- Job ID：`{job['id']}`",
                f"- URL：{job['url']}",
                f"- 抓取时间：{job['retrievedAt']}",
                f"- 城市：{job.get('city') or '未采集'}",
                f"- 薪资：{job.get('salary') or '未采集'}",
                f"- 公司信息：{job.get('companyContext') or '未采集'}",
                "",
                "匹配理由：",
                "",
                bullets(job.get("matchReasons")),
                "",
                "适用例外：",
                "",
                bullets(job.get("exceptions")),
                "",
                "不确定信息：",
                "",
                bullets(job.get("uncertainties")),
                "",
                "#### 完整 JD",
                "",
                str(jd["fullText"]).strip(),
                "",
            ]
        )

    lines.extend(["## 跳过与待判断摘要", "", "| Job ID | 岗位 | 公司 | 决策 | 规则/原因 |", "|---|---|---|---|---|"])
    for job in skipped + review:
        reasons = job.get("ruleIds") or job.get("reasons") or []
        lines.append(
            f"| {cell(job.get('id'))} | {cell(job.get('title'))} | {cell(job.get('company'))} | "
            f"{cell(job.get('decision'))} | {cell(', '.join(reasons) if isinstance(reasons, list) else reasons)} |"
        )
    if not skipped and not review:
        lines.append("| - | - | - | - | 无 |")

    lines.extend(
        [
            "",
            "## 用户最终评价",
            "",
            "请逐条标记 `accept`、`reject` 或 `borderline`。被拒绝职位将进入用户触发的策略校对流程。",
            "",
            "| Job ID | 岗位 | 评价 | 原因 |",
            "|---|---|---|---|",
        ]
    )
    for job in selected:
        lines.append(f"| {cell(job['id'])} | {cell(job['title'])} |  |  |")
    if not selected:
        lines.append("| - | - |  |  |")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build no-contact simulation report")
    parser.add_argument("--config", required=True)
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    try:
        config = json.loads(Path(args.config).read_text(encoding="utf-8"))
        payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
        errors = validate_input(config, payload)
        if errors:
            print(json.dumps({"ok": False, "errors": errors}, ensure_ascii=False, indent=2))
            return 1
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(build_report(config, payload), encoding="utf-8")
        print(json.dumps({"ok": True, "output": str(output), "jobs": len(payload["jobs"])}, ensure_ascii=False))
        return 0
    except (OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
