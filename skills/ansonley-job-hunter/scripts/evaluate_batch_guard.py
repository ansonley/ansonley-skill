#!/usr/bin/env python3
"""Evaluate one synthetic or live-run event ledger before the next BOSS job."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


DEFAULT_LIMITS = {
    "maxConsecutiveSameFailures": 3,
    "maxFailureRate": 0.30,
    "minFailuresForRate": 2,
    "minProcessedForRate": 3,
}

GREETING_STATUSES = {"sent", "already_contacted", "failed", "unknown"}
SUPPLEMENT_STATUSES = {"verified", "not_required", "failed", "unknown"}
COMMUNICATION_STATUSES = {"complete", "partial", "failed", "skipped", "needs_review"}
FAILURE_CLASSES = {
    "none",
    "recoverable",
    "critical_structure",
    "platform_risk",
    "data_mismatch",
}
IMMEDIATE_STOP_CLASSES = {"critical_structure", "platform_risk", "data_mismatch"}
ANOMALY_STATUSES = {"partial", "failed", "needs_review"}
SUPPLEMENT_EVIDENCE_FIELDS = (
    "trustedTextInputUsed",
    "conversationIdentityVerified",
    "editorClearedAfterSend",
    "outboundMessageVerified",
)


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def positive_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def load_limits(config_path: Path | None) -> tuple[dict[str, Any], list[str]]:
    limits = dict(DEFAULT_LIMITS)
    errors: list[str] = []
    if config_path is not None:
        config = load_json(config_path)
        configured = config.get("execution", {}).get("batchGuard")
        if not isinstance(configured, dict):
            return limits, ["config.execution.batchGuard must be an object"]
        for key in limits:
            if key in configured:
                limits[key] = configured[key]

    if (
        not positive_int(limits["maxConsecutiveSameFailures"])
        or not 2 <= limits["maxConsecutiveSameFailures"] <= 3
    ):
        errors.append("maxConsecutiveSameFailures must be 2 or 3")
    rate = limits["maxFailureRate"]
    if isinstance(rate, bool) or not isinstance(rate, (int, float)) or not 0 < rate <= 0.30:
        errors.append("maxFailureRate must be a number in (0, 0.30]")
    if limits["minFailuresForRate"] != 2:
        errors.append("minFailuresForRate must remain 2")
    if (
        not positive_int(limits["minProcessedForRate"])
        or not 2 <= limits["minProcessedForRate"] <= 3
    ):
        errors.append("minProcessedForRate must be 2 or 3")
    return limits, errors


def expected_outcome(event: dict[str, Any], supplement_required: bool) -> tuple[str, bool]:
    greeting = event.get("greetingStatus")
    supplement = event.get("supplementStatus")
    if greeting == "already_contacted":
        return "skipped", False
    if greeting == "sent":
        if not supplement_required:
            return "complete", False
        if supplement == "verified":
            return "complete", False
        return "partial", True
    if greeting == "failed":
        return "failed", False
    return "needs_review", False


def validate_event(
    event: Any, index: int, supplement_required: bool
) -> tuple[list[str], dict[str, Any] | None]:
    if not isinstance(event, dict):
        return [f"events[{index}] must be an object"], None

    errors: list[str] = []
    job_id = event.get("jobId")
    if not isinstance(job_id, str) or not job_id.strip():
        errors.append(f"events[{index}].jobId must be a non-empty string")

    greeting = event.get("greetingStatus")
    supplement = event.get("supplementStatus")
    communication = event.get("communicationStatus")
    failure_class = event.get("failureClass")
    failure_type = event.get("failureType", "")
    repair = event.get("needsManualRepair")
    is_canary = event.get("isSupplementFlowCanary")
    message_page_entered = event.get("messagePageEntered")
    supplement_evidence = {
        field: event.get(field) for field in SUPPLEMENT_EVIDENCE_FIELDS
    }

    if greeting not in GREETING_STATUSES:
        errors.append(f"events[{index}].greetingStatus is unsupported")
    if supplement not in SUPPLEMENT_STATUSES:
        errors.append(f"events[{index}].supplementStatus is unsupported")
    if communication not in COMMUNICATION_STATUSES:
        errors.append(f"events[{index}].communicationStatus is unsupported")
    if failure_class not in FAILURE_CLASSES:
        errors.append(f"events[{index}].failureClass is unsupported")
    if not isinstance(repair, bool):
        errors.append(f"events[{index}].needsManualRepair must be boolean")
    if not isinstance(is_canary, bool):
        errors.append(f"events[{index}].isSupplementFlowCanary must be boolean")
    if not isinstance(message_page_entered, bool):
        errors.append(f"events[{index}].messagePageEntered must be boolean")
    for field, value in supplement_evidence.items():
        if not isinstance(value, bool):
            errors.append(f"events[{index}].{field} must be boolean")
    if failure_class in FAILURE_CLASSES - {"none"} and not str(failure_type).strip():
        errors.append(f"events[{index}].failureType is required for a failure")
    if failure_class == "none" and str(failure_type).strip():
        errors.append(f"events[{index}].failureType must be empty when failureClass=none")

    if errors:
        return errors, None

    expected_status, expected_repair = expected_outcome(event, supplement_required)
    if communication != expected_status:
        errors.append(
            f"events[{index}].communicationStatus must be {expected_status} for its greeting/supplement evidence"
        )
    if repair is not expected_repair:
        errors.append(
            f"events[{index}].needsManualRepair must be {str(expected_repair).lower()}"
        )
    if not supplement_required and supplement != "not_required":
        errors.append(
            f"events[{index}].supplementStatus must be not_required when supplemental messaging is disabled"
        )
    if greeting == "already_contacted" and supplement != "not_required":
        errors.append(
            f"events[{index}].supplementStatus must be not_required for an existing conversation"
        )
    if communication == "complete" and supplement_required and supplement != "verified":
        errors.append(
            f"events[{index}] cannot be complete until the supplemental message is verified"
        )
    if greeting == "sent" and supplement_required and supplement == "not_required":
        errors.append(
            f"events[{index}].supplementStatus cannot be not_required when a supplement was configured"
        )
    if communication in ANOMALY_STATUSES and failure_class == "none":
        errors.append(f"events[{index}] needs a failureClass and failureType for an anomaly")
    if communication in {"complete", "skipped"} and failure_class != "none":
        errors.append(f"events[{index}] cannot carry a failureClass after a complete/skipped result")
    if not supplement_required and is_canary is True:
        errors.append(
            f"events[{index}] cannot be a supplemental-flow canary when supplements are disabled"
        )
    if is_canary is True and greeting == "already_contacted":
        errors.append(f"events[{index}] cannot use an existing conversation as the canary")
    if not supplement_required and message_page_entered is True:
        errors.append(
            f"events[{index}] must not enter the message page when supplements are disabled"
        )
    if greeting == "already_contacted" and message_page_entered is True:
        errors.append(f"events[{index}] must not open an existing conversation")
    if supplement_required and communication == "complete" and message_page_entered is not True:
        errors.append(f"events[{index}] needs message-page evidence for a complete supplement")
    if supplement_required and communication == "complete":
        missing_evidence = [
            field for field, value in supplement_evidence.items() if value is not True
        ]
        if missing_evidence:
            errors.append(
                f"events[{index}] cannot complete a supplement without: "
                + ", ".join(missing_evidence)
            )
    if supplement_evidence.get("outboundMessageVerified") is True and (
        supplement_evidence.get("conversationIdentityVerified") is not True
        or supplement_evidence.get("editorClearedAfterSend") is not True
    ):
        errors.append(
            f"events[{index}] outbound verification requires matching conversation identity and an empty editor"
        )
    if supplement != "verified" and supplement_evidence.get("outboundMessageVerified") is True:
        errors.append(
            f"events[{index}] cannot verify an outbound message while supplementStatus is {supplement}"
        )
    if (not supplement_required or greeting == "already_contacted") and any(
        supplement_evidence.values()
    ):
        errors.append(
            f"events[{index}] must not record supplemental-send evidence when no supplement is attempted"
        )
    return errors, dict(event)


def evaluate(ledger: Any, limits: dict[str, Any]) -> tuple[dict[str, Any], int]:
    errors: list[str] = []
    if not isinstance(ledger, dict):
        errors.append("ledger root must be an object")
        ledger = {}
    if ledger.get("schemaVersion") != "1.1":
        errors.append("schemaVersion must be 1.1")
    supplement_required = ledger.get("supplementRequired")
    if not isinstance(supplement_required, bool):
        errors.append("supplementRequired must be boolean")
        supplement_required = False
    events = ledger.get("events")
    if not isinstance(events, list):
        errors.append("events must be an array")
        events = []
    resume_point = ledger.get("resumePoint")
    if not isinstance(resume_point, dict):
        errors.append("resumePoint must be an object")
    else:
        next_index = resume_point.get("nextJobIndex")
        if not isinstance(next_index, int) or isinstance(next_index, bool) or next_index < 0:
            errors.append("resumePoint.nextJobIndex must be a non-negative integer")

    valid_events: list[dict[str, Any]] = []
    for index, event in enumerate(events):
        event_errors, normalized = validate_event(event, index, supplement_required)
        errors.extend(event_errors)
        if normalized is not None:
            valid_events.append(normalized)

    if not errors and supplement_required:
        canary_indexes = [
            index
            for index, event in enumerate(valid_events)
            if event["isSupplementFlowCanary"] is True
        ]
        if len(canary_indexes) > 1:
            errors.append("the batch may contain only one supplemental-flow canary")
        first_attempt = next(
            (
                index
                for index, event in enumerate(valid_events)
                if event["greetingStatus"] != "already_contacted"
            ),
            None,
        )
        if first_attempt is not None and canary_indexes != [first_attempt]:
            errors.append(
                "the first non-existing-conversation attempt must be the supplemental-flow canary"
            )

    if errors:
        return (
            {
                "ok": False,
                "decision": "stop",
                "stopReasons": ["data_contract_invalid"],
                "errors": errors,
                "processed": len(events),
                "resumePoint": ledger.get("resumePoint"),
            },
            1,
        )

    counts = {status: 0 for status in sorted(COMMUNICATION_STATUSES)}
    anomalies: list[dict[str, Any]] = []
    repair_queue: list[dict[str, str]] = []
    for event in valid_events:
        counts[event["communicationStatus"]] += 1
        if (
            event["communicationStatus"] in ANOMALY_STATUSES
            or event["failureClass"] != "none"
        ):
            anomalies.append(event)
        if event["needsManualRepair"]:
            repair_queue.append(
                {
                    "jobId": event["jobId"],
                    "failureType": str(event.get("failureType", "supplement_unverified")),
                    "reason": str(event.get("reason", "Supplemental message was not verified.")),
                }
            )

    immediate = [event for event in valid_events if event["failureClass"] in IMMEDIATE_STOP_CLASSES]
    stop_reasons: list[str] = []
    canary_event = next(
        (event for event in valid_events if event["isSupplementFlowCanary"] is True),
        None,
    )
    if canary_event is not None and canary_event["communicationStatus"] != "complete":
        stop_reasons.append("supplement_flow_canary_failed")
    if immediate:
        stop_reasons.append(f"immediate_{immediate[-1]['failureClass']}")

    consecutive = 0
    consecutive_type = ""
    if valid_events and valid_events[-1]["failureClass"] != "none":
        consecutive_type = str(valid_events[-1]["failureType"])
        for event in reversed(valid_events):
            if event["failureClass"] == "none" or event["failureType"] != consecutive_type:
                break
            consecutive += 1
    if consecutive >= limits["maxConsecutiveSameFailures"]:
        stop_reasons.append("consecutive_same_failure_limit")

    processed = len(valid_events)
    failure_count = len(anomalies)
    failure_rate = failure_count / processed if processed else 0.0
    if (
        processed >= limits["minProcessedForRate"]
        and failure_count >= limits["minFailuresForRate"]
        and failure_rate >= limits["maxFailureRate"]
    ):
        stop_reasons.append("batch_failure_rate_limit")

    decision = "stop" if stop_reasons else "continue"
    if not supplement_required:
        canary_status = "not_required"
    elif canary_event is None:
        canary_status = "pending"
    elif canary_event["communicationStatus"] == "complete":
        canary_status = "passed"
    else:
        canary_status = "failed"
    result = {
        "ok": True,
        "decision": decision,
        "stopReasons": stop_reasons,
        "processed": processed,
        "counts": counts,
        "failureCount": failure_count,
        "failureRate": round(failure_rate, 4),
        "consecutiveSameFailure": {
            "type": consecutive_type,
            "count": consecutive,
        },
        "manualRepairQueue": repair_queue,
        "supplementFlowCanary": {
            "status": canary_status,
            "jobId": canary_event["jobId"] if canary_event is not None else "",
        },
        "resumePoint": ledger.get("resumePoint"),
        "limits": limits,
    }
    return result, 2 if decision == "stop" else 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Evaluate BOSS batch safety after each processed position"
    )
    parser.add_argument("--input", required=True, help="event ledger JSON")
    parser.add_argument("--config", help="runtime config JSON")
    parser.add_argument("--output", help="optional decision JSON output")
    args = parser.parse_args()

    try:
        ledger = load_json(Path(args.input))
        limits, limit_errors = load_limits(Path(args.config) if args.config else None)
        if limit_errors:
            result = {
                "ok": False,
                "decision": "stop",
                "stopReasons": ["batch_guard_config_invalid"],
                "errors": limit_errors,
            }
            exit_code = 1
        else:
            result, exit_code = evaluate(ledger, limits)
    except (OSError, json.JSONDecodeError) as exc:
        result = {
            "ok": False,
            "decision": "stop",
            "stopReasons": ["input_unreadable"],
            "errors": [str(exc)],
        }
        exit_code = 1

    rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        Path(args.output).write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
