#!/usr/bin/env python3
"""Run an isolated synthetic end-to-end test of local Skill utilities."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path


def run(command: list[str]) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(command, text=True, capture_output=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(
            f"command failed ({result.returncode}): {' '.join(command)}\n"
            f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        )
    return result


def run_expect_fail(command: list[str]) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(command, text=True, capture_output=True, check=False)
    if result.returncode == 0:
        raise RuntimeError(f"command unexpectedly succeeded: {' '.join(command)}")
    return result


def run_expect_code(command: list[str], expected: int) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(command, text=True, capture_output=True, check=False)
    if result.returncode != expected:
        raise RuntimeError(
            f"command returned {result.returncode}, expected {expected}: {' '.join(command)}\n"
            f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        )
    return result


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    skill_root = Path(__file__).resolve().parent.parent
    scripts = skill_root / "scripts"
    python = sys.executable

    with tempfile.TemporaryDirectory(prefix="ansonley-job-hunter-test-") as temporary:
        test_root = Path(temporary)
        workspace = test_root / "workspace"
        run([python, str(scripts / "init_workspace.py"), "--root", str(workspace)])
        second_init = run([python, str(scripts / "init_workspace.py"), "--root", str(workspace)])
        assert "preserved" in second_init.stdout

        config_path = workspace / "config/config.json"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        config["candidate"]["capabilities"] = ["AI product discovery", "cross-functional leadership"]
        config["candidate"]["targetRoles"] = ["AI Product Lead"]
        config["candidate"]["preferredIndustries"] = ["software"]
        config["candidate"]["hardConstraints"]["cities"] = ["Sample City"]
        config["search"]["keywords"] = ["AI product lead"]
        config["search"]["cityOrder"] = ["Sample City"]
        config["search"]["cityCodes"] = {"Sample City": "c000000000"}
        config["greeting"]["bossDefaultMessageReady"] = True
        config["greeting"]["bossDefaultMessageSummary"] = "A concise general introduction"
        config["greeting"]["supplementalMessage"] = {
            "enabled": True,
            "content": "Portfolio: https://example.com/portfolio",
        }
        write_json(config_path, config)

        initial_progress = json.loads(
            run(
                [
                    python,
                    str(scripts / "onboarding_progress.py"),
                    "--config",
                    str(config_path),
                ]
            ).stdout
        )
        assert initial_progress["onboarding"]["status"] == "not_started"
        assert "配置进度 0/5" in initial_progress["markdown"]
        round_one_progress = json.loads(
            run(
                [
                    python,
                    str(scripts / "onboarding_progress.py"),
                    "--config",
                    str(config_path),
                    "--set",
                    "resume_profile=completed",
                    "--set",
                    "direction_scope=in_progress",
                    "--round",
                    "1",
                    "--apply",
                ]
            ).stdout
        )
        assert round_one_progress["onboarding"]["status"] == "in_progress"
        assert "问题进度：第 1/3 轮" in round_one_progress["markdown"]

        detection = run(
            [
                python,
                str(scripts / "detect_browser_backends.py"),
                "--skip-runtime-probe",
            ]
        )
        detected = json.loads(detection.stdout)
        assert detected["ok"] is True
        assert detected["privacy"]["cookiesInspected"] is False
        assert detected["privacy"]["historyInspected"] is False

        auto_config_path = test_root / "auto-config.json"
        write_json(auto_config_path, config)
        run(
            [
                python,
                str(scripts / "configure_browser_backend.py"),
                "--config",
                str(auto_config_path),
                "--backend",
                "auto",
                "--verification-scope",
                "installed",
                "--skip-runtime-probe",
                "--apply",
            ]
        )
        auto_config = json.loads(auto_config_path.read_text(encoding="utf-8"))
        assert auto_config["browser"]["status"] in {"candidate", "host_probe_required"}
        assert auto_config["browser"]["selectedBackend"] in {
            "auto",
            "ego-lite",
            "workbuddy-agent-browser",
        }

        run(
            [
                python,
                str(scripts / "configure_browser_backend.py"),
                "--config",
                str(config_path),
                "--backend",
                "offline-simulation",
                "--verification-scope",
                "none",
                "--apply",
            ]
        )
        offline_config = json.loads(config_path.read_text(encoding="utf-8"))
        assert offline_config["browser"]["status"] == "simulation_only"

        completed_progress = json.loads(
            run(
                [
                    python,
                    str(scripts / "onboarding_progress.py"),
                    "--config",
                    str(config_path),
                    "--set",
                    "resume_profile=completed",
                    "--set",
                    "direction_scope=completed",
                    "--set",
                    "constraints_preferences=completed",
                    "--set",
                    "greeting_reporting=completed",
                    "--set",
                    "browser_final_review=completed",
                    "--round",
                    "3",
                    "--apply",
                ]
            ).stdout
        )
        assert completed_progress["onboarding"]["status"] == "ready"
        assert "配置进度 5/5" in completed_progress["markdown"]

        run(
            [
                python,
                str(scripts / "validate_config.py"),
                "--config",
                str(config_path),
                "--stage",
                "onboarding",
            ]
        )
        run_expect_fail(
            [
                python,
                str(scripts / "validate_config.py"),
                "--config",
                str(config_path),
                "--stage",
                "live",
            ]
        )

        simulation = {
            "mode": "simulation",
            "runId": "synthetic-run-001",
            "strategyVersion": 1,
            "scope": {
                "keywords": ["AI product lead"],
                "cities": ["Sample City"],
                "perRunLimit": 20,
            },
            "communicationActions": [],
            "externalWrites": [],
            "jobs": [
                {
                    "id": "synthetic-job-001",
                    "decision": "would_contact",
                    "title": "AI Product Lead",
                    "company": "Example Labs",
                    "url": "https://example.com/jobs/ai-product-lead",
                    "retrievedAt": "2030-01-01T00:00:00Z",
                    "city": "Sample City",
                    "salary": "Example range",
                    "companyContext": "Synthetic software company",
                    "matchReasons": ["Target role and capability alignment"],
                    "exceptions": [],
                    "uncertainties": [],
                    "jd": {
                        "fullText": "Responsibilities: lead AI product discovery. Requirements: product leadership experience."
                    },
                },
                {
                    "id": "synthetic-job-002",
                    "decision": "skip",
                    "title": "Retail Operations Manager",
                    "company": "Example Retail",
                    "ruleIds": ["synthetic-function-mismatch"],
                },
            ],
        }
        simulation_path = test_root / "simulation.json"
        report_path = workspace / "simulations/synthetic-run-001.md"
        write_json(simulation_path, simulation)
        run(
            [
                python,
                str(scripts / "build_simulation_report.py"),
                "--config",
                str(config_path),
                "--input",
                str(simulation_path),
                "--output",
                str(report_path),
            ]
        )
        report = report_path.read_text(encoding="utf-8")
        assert "完整 JD" in report
        assert "lead AI product discovery" in report
        assert "用户最终评价" in report

        unsafe_simulation = dict(simulation)
        unsafe_simulation["communicationActions"] = ["click_immediate_contact"]
        unsafe_path = test_root / "unsafe-simulation.json"
        write_json(unsafe_path, unsafe_simulation)
        run_expect_fail(
            [
                python,
                str(scripts / "build_simulation_report.py"),
                "--config",
                str(config_path),
                "--input",
                str(unsafe_path),
                "--output",
                str(test_root / "unsafe.md"),
            ]
        )

        incomplete_simulation = json.loads(json.dumps(simulation))
        incomplete_simulation["jobs"][0]["jd"]["fullText"] = ""
        incomplete_path = test_root / "incomplete-simulation.json"
        write_json(incomplete_path, incomplete_simulation)
        run_expect_fail(
            [
                python,
                str(scripts / "build_simulation_report.py"),
                "--config",
                str(config_path),
                "--input",
                str(incomplete_path),
                "--output",
                str(test_root / "incomplete.md"),
            ]
        )

        feedback = {
            "feedbackId": "synthetic-feedback-001",
            "confirmed": True,
            "baseStrategyVersion": 1,
            "examples": [
                {
                    "jobId": "synthetic-job-002",
                    "label": "mismatch",
                    "reasonCodes": ["function"],
                    "note": "Synthetic regression case",
                }
            ],
            "changes": {
                "hardExclusionsAdd": [
                    {
                        "id": "exclude-retail-operations",
                        "scope": ["title", "jobDescription"],
                        "match": {"anyPhrases": ["retail operations"]},
                        "exceptions": [],
                        "rationale": "Synthetic function mismatch",
                        "sourceFeedbackId": "synthetic-feedback-001",
                    }
                ],
                "hardExclusionsRemove": [],
                "softPreferencesAdd": [],
                "softPreferencesRemove": [],
                "exceptionsAdd": [],
                "exceptionsRemove": [],
                "requiredInformationAdd": [],
                "requiredInformationRemove": [],
                "searchKeywordsAdd": [],
                "searchKeywordsRemove": [],
            },
            "impactPreview": {
                "reviewed": True,
                "newlyBlocked": ["synthetic-job-002"],
                "acceptedJobsAffected": [],
                "ambiguousJobs": [],
            },
        }
        feedback_path = test_root / "feedback.json"
        write_json(feedback_path, feedback)
        run(
            [
                python,
                str(scripts / "apply_feedback.py"),
                "--config",
                str(config_path),
                "--feedback",
                str(feedback_path),
                "--apply",
            ]
        )
        updated = json.loads(config_path.read_text(encoding="utf-8"))
        assert updated["strategy"]["version"] == 2
        assert updated["strategy"]["status"] == "simulation_pending"
        assert updated["strategy"]["hardExclusions"][0]["id"] == "exclude-retail-operations"

        revised_simulation = json.loads(json.dumps(simulation))
        revised_simulation["runId"] = "synthetic-run-002"
        revised_simulation["strategyVersion"] = 2
        revised_path = test_root / "revised-simulation.json"
        revised_report = workspace / "simulations/synthetic-run-002.md"
        write_json(revised_path, revised_simulation)
        run(
            [
                python,
                str(scripts / "build_simulation_report.py"),
                "--config",
                str(config_path),
                "--input",
                str(revised_path),
                "--output",
                str(revised_report),
            ]
        )
        evaluation = {
            "runId": "synthetic-run-002",
            "strategyVersion": 2,
            "confirmed": True,
            "finalDecision": "approve",
            "ratings": [
                {
                    "jobId": "synthetic-job-001",
                    "rating": "accept",
                    "reason": "Synthetic accepted match",
                }
            ],
        }
        evaluation_path = test_root / "evaluation.json"
        write_json(evaluation_path, evaluation)
        run(
            [
                python,
                str(scripts / "approve_simulation.py"),
                "--config",
                str(config_path),
                "--simulation",
                str(revised_path),
                "--evaluation",
                str(evaluation_path),
                "--apply",
            ]
        )
        approved = json.loads(config_path.read_text(encoding="utf-8"))
        assert approved["strategy"]["status"] == "approved"
        assert approved["strategy"]["approvedBySimulation"] == "synthetic-run-002"
        run_expect_fail(
            [
                python,
                str(scripts / "validate_config.py"),
                "--config",
                str(config_path),
                "--stage",
                "live",
            ]
        )
        run(
            [
                python,
                str(scripts / "configure_browser_backend.py"),
                "--config",
                str(config_path),
                "--backend",
                "codex-in-app",
                "--verification-scope",
                "authenticated",
                "--pass",
                "all",
                "--note",
                "Synthetic test fixture only",
                "--apply",
            ]
        )
        browser_ready = json.loads(config_path.read_text(encoding="utf-8"))
        assert browser_ready["browser"]["status"] == "ready"
        assert browser_ready["browser"]["checks"]["trustedTextInput"] is True
        run(
            [
                python,
                str(scripts / "validate_config.py"),
                "--config",
                str(config_path),
                "--stage",
                "live",
            ]
        )

        untrusted_input_path = test_root / "untrusted-input-config.json"
        untrusted_input = json.loads(config_path.read_text(encoding="utf-8"))
        untrusted_input["browser"]["checks"]["trustedTextInput"] = False
        write_json(untrusted_input_path, untrusted_input)
        run_expect_fail(
            [
                python,
                str(scripts / "validate_config.py"),
                "--config",
                str(untrusted_input_path),
                "--stage",
                "live",
            ]
        )

        fixture = (skill_root / "tests/fixtures/browser-capability.html").read_text(
            encoding="utf-8"
        )
        assert 'contenteditable="true"' in fixture
        assert "event.isTrusted" in fixture
        assert "编辑器已清空且出站消息已回显" in fixture

        unsafe_config_path = test_root / "unsafe-config.json"
        unsafe_config = json.loads(config_path.read_text(encoding="utf-8"))
        unsafe_config["execution"]["batchGuard"]["maxFailureRate"] = 0.5
        write_json(unsafe_config_path, unsafe_config)
        run_expect_fail(
            [
                python,
                str(scripts / "validate_config.py"),
                "--config",
                str(unsafe_config_path),
                "--stage",
                "live",
            ]
        )

        complete_event = {
            "jobId": "synthetic-job-guard-001",
            "greetingStatus": "sent",
            "supplementStatus": "verified",
            "communicationStatus": "complete",
            "failureClass": "none",
            "failureType": "",
            "needsManualRepair": False,
            "isSupplementFlowCanary": True,
            "messagePageEntered": True,
            "trustedTextInputUsed": True,
            "conversationIdentityVerified": True,
            "editorClearedAfterSend": True,
            "outboundMessageVerified": True,
            "reason": "Synthetic verified message evidence",
        }
        partial_event = {
            "jobId": "synthetic-job-guard-002",
            "greetingStatus": "sent",
            "supplementStatus": "failed",
            "communicationStatus": "partial",
            "failureClass": "recoverable",
            "failureType": "send_timeout",
            "needsManualRepair": True,
            "isSupplementFlowCanary": False,
            "messagePageEntered": True,
            "trustedTextInputUsed": True,
            "conversationIdentityVerified": True,
            "editorClearedAfterSend": False,
            "outboundMessageVerified": False,
            "reason": "Synthetic supplemental send timeout",
        }

        complete_ledger = {
            "schemaVersion": "1.1",
            "supplementRequired": True,
            "resumePoint": {"nextJobIndex": 1},
            "events": [complete_event],
        }
        complete_ledger_path = test_root / "batch-complete.json"
        write_json(complete_ledger_path, complete_ledger)
        complete_guard = run(
            [
                python,
                str(scripts / "evaluate_batch_guard.py"),
                "--input",
                str(complete_ledger_path),
                "--config",
                str(config_path),
            ]
        )
        complete_decision = json.loads(complete_guard.stdout)
        assert complete_decision["decision"] == "continue"
        assert complete_decision["counts"]["complete"] == 1
        false_positive_ledger = json.loads(json.dumps(complete_ledger))
        false_positive_ledger["events"][0]["editorClearedAfterSend"] = False
        false_positive_path = test_root / "batch-false-send-evidence.json"
        write_json(false_positive_path, false_positive_ledger)
        false_positive = run_expect_code(
            [
                python,
                str(scripts / "evaluate_batch_guard.py"),
                "--input",
                str(false_positive_path),
                "--config",
                str(config_path),
            ],
            1,
        )
        assert json.loads(false_positive.stdout)["stopReasons"] == ["data_contract_invalid"]
        unsafe_guard = run_expect_code(
            [
                python,
                str(scripts / "evaluate_batch_guard.py"),
                "--input",
                str(complete_ledger_path),
                "--config",
                str(unsafe_config_path),
            ],
            1,
        )
        assert json.loads(unsafe_guard.stdout)["stopReasons"] == [
            "batch_guard_config_invalid"
        ]

        partial_ledger = dict(complete_ledger)
        partial_ledger["resumePoint"] = {"nextJobIndex": 2}
        partial_ledger["events"] = [complete_event, partial_event]
        partial_ledger_path = test_root / "batch-partial.json"
        write_json(partial_ledger_path, partial_ledger)
        partial_guard = run(
            [
                python,
                str(scripts / "evaluate_batch_guard.py"),
                "--input",
                str(partial_ledger_path),
                "--config",
                str(config_path),
            ]
        )
        partial_decision = json.loads(partial_guard.stdout)
        assert partial_decision["decision"] == "continue"
        assert partial_decision["counts"]["partial"] == 1
        assert partial_decision["manualRepairQueue"][0]["jobId"] == partial_event["jobId"]

        failed_canary_event = dict(partial_event)
        failed_canary_event["isSupplementFlowCanary"] = True
        failed_canary_ledger = dict(complete_ledger)
        failed_canary_ledger["events"] = [failed_canary_event]
        failed_canary_path = test_root / "batch-failed-canary.json"
        write_json(failed_canary_path, failed_canary_ledger)
        failed_canary = run_expect_code(
            [
                python,
                str(scripts / "evaluate_batch_guard.py"),
                "--input",
                str(failed_canary_path),
                "--config",
                str(config_path),
            ],
            2,
        )
        failed_canary_decision = json.loads(failed_canary.stdout)
        assert "supplement_flow_canary_failed" in failed_canary_decision["stopReasons"]
        assert failed_canary_decision["supplementFlowCanary"]["status"] == "failed"

        simple_greeting_event = {
            "jobId": "synthetic-job-greeting-only-001",
            "greetingStatus": "sent",
            "supplementStatus": "not_required",
            "communicationStatus": "complete",
            "failureClass": "none",
            "failureType": "",
            "needsManualRepair": False,
            "isSupplementFlowCanary": False,
            "messagePageEntered": False,
            "trustedTextInputUsed": False,
            "conversationIdentityVerified": False,
            "editorClearedAfterSend": False,
            "outboundMessageVerified": False,
            "reason": "Synthetic automatic greeting evidence",
        }
        simple_greeting_ledger = {
            "schemaVersion": "1.1",
            "supplementRequired": False,
            "resumePoint": {"nextJobIndex": 1},
            "events": [simple_greeting_event],
        }
        simple_greeting_path = test_root / "batch-greeting-only.json"
        write_json(simple_greeting_path, simple_greeting_ledger)
        simple_greeting = run(
            [
                python,
                str(scripts / "evaluate_batch_guard.py"),
                "--input",
                str(simple_greeting_path),
                "--config",
                str(config_path),
            ]
        )
        assert json.loads(simple_greeting.stdout)["supplementFlowCanary"]["status"] == "not_required"

        unnecessary_message_page = json.loads(json.dumps(simple_greeting_ledger))
        unnecessary_message_page["events"][0]["messagePageEntered"] = True
        unnecessary_message_page_path = test_root / "batch-greeting-only-message-page.json"
        write_json(unnecessary_message_page_path, unnecessary_message_page)
        unnecessary_result = run_expect_code(
            [
                python,
                str(scripts / "evaluate_batch_guard.py"),
                "--input",
                str(unnecessary_message_page_path),
                "--config",
                str(config_path),
            ],
            1,
        )
        assert json.loads(unnecessary_result.stdout)["stopReasons"] == ["data_contract_invalid"]

        critical_event = dict(partial_event)
        critical_event.update(
            {
                "jobId": "synthetic-job-guard-003",
                "failureClass": "critical_structure",
                "failureType": "message_input_missing",
            }
        )
        critical_ledger = dict(complete_ledger)
        critical_ledger["resumePoint"] = {"nextJobIndex": 2}
        critical_ledger["events"] = [complete_event, critical_event]
        critical_path = test_root / "batch-critical.json"
        write_json(critical_path, critical_ledger)
        critical_guard = run_expect_code(
            [
                python,
                str(scripts / "evaluate_batch_guard.py"),
                "--input",
                str(critical_path),
                "--config",
                str(config_path),
            ],
            2,
        )
        critical_decision = json.loads(critical_guard.stdout)
        assert critical_decision["decision"] == "stop"
        assert "immediate_critical_structure" in critical_decision["stopReasons"]

        consecutive_events = []
        for index in range(3):
            event = dict(partial_event)
            event["jobId"] = f"synthetic-job-consecutive-{index + 1:03d}"
            consecutive_events.append(event)
        consecutive_ledger = dict(complete_ledger)
        consecutive_ledger["events"] = [complete_event, *consecutive_events]
        consecutive_path = test_root / "batch-consecutive.json"
        write_json(consecutive_path, consecutive_ledger)
        consecutive_guard = run_expect_code(
            [
                python,
                str(scripts / "evaluate_batch_guard.py"),
                "--input",
                str(consecutive_path),
                "--config",
                str(config_path),
            ],
            2,
        )
        assert "consecutive_same_failure_limit" in json.loads(consecutive_guard.stdout)[
            "stopReasons"
        ]

        rate_failure = dict(partial_event)
        rate_failure.update(
            {
                "jobId": "synthetic-job-rate-002",
                "failureType": "send_control_disabled",
            }
        )
        rate_success = dict(complete_event)
        rate_success["jobId"] = "synthetic-job-rate-003"
        rate_success["isSupplementFlowCanary"] = False
        rate_ledger = dict(complete_ledger)
        rate_ledger["events"] = [complete_event, partial_event, rate_success, rate_failure, rate_success]
        rate_path = test_root / "batch-rate.json"
        write_json(rate_path, rate_ledger)
        rate_guard = run_expect_code(
            [
                python,
                str(scripts / "evaluate_batch_guard.py"),
                "--input",
                str(rate_path),
                "--config",
                str(config_path),
            ],
            2,
        )
        assert "batch_failure_rate_limit" in json.loads(rate_guard.stdout)["stopReasons"]

        invalid_complete = dict(partial_event)
        invalid_complete["communicationStatus"] = "complete"
        invalid_complete["isSupplementFlowCanary"] = True
        invalid_ledger = dict(complete_ledger)
        invalid_ledger["events"] = [invalid_complete]
        invalid_ledger_path = test_root / "batch-invalid-complete.json"
        write_json(invalid_ledger_path, invalid_ledger)
        invalid_guard = run_expect_code(
            [
                python,
                str(scripts / "evaluate_batch_guard.py"),
                "--input",
                str(invalid_ledger_path),
                "--config",
                str(config_path),
            ],
            1,
        )
        assert json.loads(invalid_guard.stdout)["stopReasons"] == ["data_contract_invalid"]

        summary_input = {
            "schemaVersion": "1.0",
            "periodType": "day",
            "periodKey": "2030-01-01",
            "summaryKey": "day-2030-01-01",
            "sourceMode": "recomputed_from_details",
            "counts": {
                "contacted": 20,
                "read": 6,
                "effectiveReply": 1,
                "resumeRequestedOrAccepted": 0,
            },
        }
        summary_input_path = test_root / "lark-summary-input.json"
        summary_output_path = test_root / "lark-summary-output.json"
        write_json(summary_input_path, summary_input)
        summary_result = run(
            [
                python,
                str(scripts / "build_lark_summary.py"),
                "--input",
                str(summary_input_path),
                "--config",
                str(config_path),
                "--output",
                str(summary_output_path),
            ]
        )
        summary_payload = json.loads(summary_result.stdout)["payload"]
        assert summary_payload["fields"]["openRate"] == 0.3
        assert summary_payload["fields"]["replyRate"] == 0.1667
        assert summary_payload["fields"]["applicationRate"] == 0.0
        assert summary_payload["units"]["openRate"] == "ratio_0_1"

        readback = {
            "matchCount": 1,
            "fields": dict(summary_payload["fields"]),
        }
        readback_path = test_root / "lark-summary-readback.json"
        write_json(readback_path, readback)
        run(
            [
                python,
                str(scripts / "build_lark_summary.py"),
                "--input",
                str(summary_input_path),
                "--config",
                str(config_path),
                "--readback",
                str(readback_path),
            ]
        )

        bad_readback = json.loads(json.dumps(readback))
        bad_readback["fields"]["openRate"] = 30.0
        bad_readback_path = test_root / "lark-summary-bad-readback.json"
        write_json(bad_readback_path, bad_readback)
        run_expect_fail(
            [
                python,
                str(scripts / "build_lark_summary.py"),
                "--input",
                str(summary_input_path),
                "--config",
                str(config_path),
                "--readback",
                str(bad_readback_path),
            ]
        )

        precomputed_rate_input = json.loads(json.dumps(summary_input))
        precomputed_rate_input["rates"] = {"openRate": 30.0}
        precomputed_path = test_root / "lark-summary-precomputed-rate.json"
        write_json(precomputed_path, precomputed_rate_input)
        run_expect_fail(
            [
                python,
                str(scripts / "build_lark_summary.py"),
                "--input",
                str(precomputed_path),
                "--config",
                str(config_path),
            ]
        )

        zero_summary_input = json.loads(json.dumps(summary_input))
        zero_summary_input["summaryKey"] = "day-2030-01-02"
        zero_summary_input["periodKey"] = "2030-01-02"
        zero_summary_input["counts"] = {field: 0 for field in summary_input["counts"]}
        zero_summary_path = test_root / "lark-summary-zero.json"
        write_json(zero_summary_path, zero_summary_input)
        zero_summary = run(
            [
                python,
                str(scripts / "build_lark_summary.py"),
                "--input",
                str(zero_summary_path),
                "--config",
                str(config_path),
            ]
        )
        zero_fields = json.loads(zero_summary.stdout)["payload"]["fields"]
        assert zero_fields["openRate"] is None
        assert zero_fields["replyRate"] is None
        assert zero_fields["applicationRate"] is None

        run([python, str(scripts / "validate_skill_structure.py")])
        run([python, str(scripts / "privacy_scan.py"), str(skill_root)])

    print(json.dumps({"ok": True, "tests": 48}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
