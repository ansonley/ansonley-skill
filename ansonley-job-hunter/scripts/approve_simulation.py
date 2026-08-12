#!/usr/bin/env python3
"""Approve a strategy only from a complete, user-confirmed simulation evaluation."""

from __future__ import annotations

import argparse
import json
import re
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path


ALLOWED_RATINGS = {"accept", "reject", "borderline"}
SAFE_RUN_ID = re.compile(r"^[A-Za-z0-9._-]+$")


def atomic_json_write(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def validate(config: dict, simulation: dict, evaluation: dict) -> list[str]:
    errors: list[str] = []
    run_id = evaluation.get("runId")
    version = config.get("strategy", {}).get("version")

    if not isinstance(run_id, str) or not SAFE_RUN_ID.fullmatch(run_id):
        errors.append("evaluation.runId must use letters, digits, dot, underscore, or hyphen")
    if simulation.get("mode") != "simulation":
        errors.append("source run is not a simulation")
    if simulation.get("communicationActions") != [] or simulation.get("externalWrites") != []:
        errors.append("source simulation contains external actions")
    if simulation.get("runId") != run_id:
        errors.append("evaluation runId does not match simulation")
    if simulation.get("strategyVersion") != version:
        errors.append("simulation strategy version does not match active config")
    if evaluation.get("strategyVersion") != version:
        errors.append("evaluation strategy version does not match active config")
    if evaluation.get("confirmed") is not True:
        errors.append("evaluation.confirmed must be true")
    if evaluation.get("finalDecision") != "approve":
        errors.append("evaluation.finalDecision must be approve")

    selected = {
        job.get("id")
        for job in simulation.get("jobs", [])
        if isinstance(job, dict) and job.get("decision") == "would_contact"
    }
    ratings = evaluation.get("ratings")
    if not isinstance(ratings, list):
        errors.append("evaluation.ratings must be an array")
        return errors

    rating_by_id: dict[str, str] = {}
    for item in ratings:
        if not isinstance(item, dict):
            errors.append("every rating must be an object")
            continue
        job_id = item.get("jobId")
        rating = item.get("rating")
        if job_id in rating_by_id:
            errors.append(f"duplicate rating for {job_id}")
        rating_by_id[job_id] = rating
        if rating not in ALLOWED_RATINGS:
            errors.append(f"unsupported rating for {job_id}: {rating}")

    if set(rating_by_id) != selected:
        errors.append("ratings must cover every and only would_contact job")
    rejected = [job_id for job_id, rating in rating_by_id.items() if rating == "reject"]
    if rejected:
        errors.append("rejected jobs require strategy revision before approval")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Approve a user-evaluated simulation")
    parser.add_argument("--config", required=True)
    parser.add_argument("--simulation", required=True)
    parser.add_argument("--evaluation", required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    try:
        config_path = Path(args.config).resolve()
        config = json.loads(config_path.read_text(encoding="utf-8"))
        simulation = json.loads(Path(args.simulation).read_text(encoding="utf-8"))
        evaluation = json.loads(Path(args.evaluation).read_text(encoding="utf-8"))
        errors = validate(config, simulation, evaluation)
        if errors:
            print(json.dumps({"ok": False, "errors": errors}, ensure_ascii=False, indent=2))
            return 1

        result = {
            "ok": True,
            "applied": False,
            "runId": evaluation["runId"],
            "strategyVersion": config["strategy"]["version"],
        }
        if args.apply:
            approved_at = datetime.now(timezone.utc).isoformat()
            updated = deepcopy(config)
            updated["strategy"]["status"] = "approved"
            updated["strategy"]["approvedBySimulation"] = evaluation["runId"]
            updated["strategy"]["approvedAt"] = approved_at
            atomic_json_write(config_path, updated)

            workspace = config_path.parent.parent
            receipt = deepcopy(evaluation)
            receipt["approvedAt"] = approved_at
            atomic_json_write(
                workspace / "simulations" / f"{evaluation['runId']}-evaluation.json",
                receipt,
            )
            manifest_path = workspace / "state/manifest.json"
            if manifest_path.exists():
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            else:
                manifest = {"skill": "ansonley-job-hunter", "schemaVersion": "1.0"}
            manifest["lastApprovedSimulation"] = evaluation["runId"]
            manifest["approvedStrategyVersion"] = updated["strategy"]["version"]
            atomic_json_write(manifest_path, manifest)
            result["applied"] = True

        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
