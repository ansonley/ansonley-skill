#!/usr/bin/env python3
"""Build and validate Feishu summary fields with explicit units."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


COUNT_FIELDS = ("contacted", "read", "effectiveReply", "resumeRequestedOrAccepted")
RATE_FIELDS = ("openRate", "replyRate", "applicationRate")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def is_nonnegative_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def ratio(numerator: int, denominator: int, digits: int) -> float | None:
    if denominator == 0:
        return None
    return round(numerator / denominator, digits)


def load_metric_settings(config_path: Path | None) -> tuple[dict[str, Any], list[str]]:
    settings = {
        "rateScale": "ratio_0_1",
        "zeroDenominator": "null",
        "roundDigits": 4,
        "readbackRequired": True,
    }
    errors: list[str] = []
    if config_path is not None:
        config = load_json(config_path)
        configured = config.get("outputs", {}).get("feishu", {}).get("metrics")
        if not isinstance(configured, dict):
            return settings, ["config.outputs.feishu.metrics must be an object"]
        settings.update({key: configured[key] for key in settings if key in configured})

    if settings["rateScale"] != "ratio_0_1":
        errors.append("rateScale must be ratio_0_1")
    if settings["zeroDenominator"] != "null":
        errors.append("zeroDenominator must be null")
    digits = settings["roundDigits"]
    if not isinstance(digits, int) or isinstance(digits, bool) or not 1 <= digits <= 8:
        errors.append("roundDigits must be an integer from 1 to 8")
    if settings["readbackRequired"] is not True:
        errors.append("readbackRequired must remain true")
    return settings, errors


def build_summary(source: Any, settings: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
    errors: list[str] = []
    if not isinstance(source, dict):
        return None, ["summary input root must be an object"]
    if source.get("schemaVersion") != "1.0":
        errors.append("schemaVersion must be 1.0")
    if source.get("sourceMode") != "recomputed_from_details":
        errors.append("sourceMode must be recomputed_from_details")
    if source.get("periodType") not in {"day", "rolling_7d"}:
        errors.append("periodType must be day or rolling_7d")
    for field in ("periodKey", "summaryKey"):
        if not isinstance(source.get(field), str) or not source[field].strip():
            errors.append(f"{field} must be a non-empty string")
    if "rates" in source:
        errors.append("do not provide precomputed rates; this script derives decimal ratios from counts")

    counts = source.get("counts")
    if not isinstance(counts, dict):
        errors.append("counts must be an object")
        counts = {}
    for field in COUNT_FIELDS:
        if not is_nonnegative_int(counts.get(field)):
            errors.append(f"counts.{field} must be a non-negative integer")

    if not errors:
        if counts["read"] > counts["contacted"]:
            errors.append("counts.read cannot exceed counts.contacted")
        if counts["effectiveReply"] > counts["read"]:
            errors.append("counts.effectiveReply cannot exceed counts.read")
        if counts["resumeRequestedOrAccepted"] > counts["contacted"]:
            errors.append("counts.resumeRequestedOrAccepted cannot exceed counts.contacted")
    if errors:
        return None, errors

    digits = settings["roundDigits"]
    rates = {
        "openRate": ratio(counts["read"], counts["contacted"], digits),
        "replyRate": ratio(counts["effectiveReply"], counts["read"], digits),
        "applicationRate": ratio(
            counts["resumeRequestedOrAccepted"], counts["contacted"], digits
        ),
    }
    fields = {
        "summaryKey": source["summaryKey"],
        **{field: counts[field] for field in COUNT_FIELDS},
        **rates,
    }
    return (
        {
            "schemaVersion": "1.0",
            "periodType": source["periodType"],
            "periodKey": source["periodKey"],
            "sourceMode": source["sourceMode"],
            "rateScale": settings["rateScale"],
            "zeroDenominator": settings["zeroDenominator"],
            "fields": fields,
            "units": {
                **{field: "count" for field in COUNT_FIELDS},
                **{field: "ratio_0_1" for field in RATE_FIELDS},
            },
        },
        [],
    )


def validate_readback(
    expected: dict[str, Any], readback: Any, round_digits: int
) -> list[str]:
    errors: list[str] = []
    if not isinstance(readback, dict):
        return ["readback root must be an object"]
    if readback.get("matchCount") != 1:
        errors.append("readback.matchCount must be exactly 1")
    fields = readback.get("fields")
    if not isinstance(fields, dict):
        return errors + ["readback.fields must be an object"]

    expected_fields = expected["fields"]
    if fields.get("summaryKey") != expected_fields["summaryKey"]:
        errors.append("readback summaryKey does not match")
    for field in COUNT_FIELDS:
        if fields.get(field) != expected_fields[field] or not is_nonnegative_int(fields.get(field)):
            errors.append(f"readback {field} does not match the integer count")
    tolerance = 10 ** (-(round_digits + 1))
    for field in RATE_FIELDS:
        actual = fields.get(field)
        wanted = expected_fields[field]
        if actual is None or wanted is None:
            if actual is not wanted:
                errors.append(f"readback {field} must preserve null for a zero denominator")
            continue
        if isinstance(actual, bool) or not isinstance(actual, (int, float)):
            errors.append(f"readback {field} must be a decimal ratio")
            continue
        if not 0 <= actual <= 1:
            errors.append(f"readback {field} must remain in the 0-1 range")
        if abs(float(actual) - float(wanted)) > tolerance:
            errors.append(f"readback {field} does not match the computed ratio")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build Feishu summary fields and optionally validate an exact readback"
    )
    parser.add_argument("--input", required=True, help="count summary JSON")
    parser.add_argument("--config", help="runtime config JSON")
    parser.add_argument("--readback", help="exact-key Feishu readback JSON")
    parser.add_argument("--output", help="optional local payload JSON")
    args = parser.parse_args()

    try:
        settings, errors = load_metric_settings(Path(args.config) if args.config else None)
        source = load_json(Path(args.input))
        payload, build_errors = build_summary(source, settings)
        errors.extend(build_errors)
        if payload is not None and args.readback:
            errors.extend(
                validate_readback(
                    payload,
                    load_json(Path(args.readback)),
                    settings["roundDigits"],
                )
            )
        result = {"ok": not errors, "errors": errors, "payload": payload}
    except (OSError, json.JSONDecodeError) as exc:
        result = {"ok": False, "errors": [str(exc)], "payload": None}

    rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output and result["ok"]:
        Path(args.output).write_text(
            json.dumps(result["payload"], ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    print(rendered, end="")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
