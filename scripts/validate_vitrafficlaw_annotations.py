"""Validate real ViTrafficLawBench pilot annotation submissions."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.benchmark.vitrafficlaw.review_protocol import (  # noqa: E402
    CASES,
    HUMAN_REVIEW,
    REVIEWER_IDS,
    agreement_report,
    pilot_case_ids,
    pilot_completion,
    pilot_readiness,
    read_annotation_records,
    read_jsonl,
    validate_annotation_records,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--annotations", type=Path, default=None, help="legacy single file or annotation directory")
    parser.add_argument("--reviewer-id", choices=REVIEWER_IDS, default=None)
    parser.add_argument("--adjudicators", type=Path, default=None)
    parser.add_argument("--allow-partial", action="store_true", help="report partial submissions without treating them as complete")
    args = parser.parse_args()
    if args.annotations:
        records = read_annotation_records(args.annotations)
        reviewer_sets = {args.reviewer_id or "all": records}
    else:
        reviewer_sets = {
            "R01": read_annotation_records(HUMAN_REVIEW / "annotations" / "R01"),
            "R02": read_annotation_records(HUMAN_REVIEW / "annotations" / "R02"),
        }
    adjudicator_path = args.adjudicators or (HUMAN_REVIEW / "adjudicators")
    adjudicators = read_annotation_records(adjudicator_path)
    cases = {row["case_id"]: row for path in (CASES / "generated_candidates.jsonl", CASES / "source_derived_gold.jsonl") for row in read_jsonl(path)}
    errors: list[str] = []
    for reviewer_id, records in reviewer_sets.items():
        errors.extend(
            f"{reviewer_id}: {error}"
            for error in validate_annotation_records(
                records,
                cases=cases,
                adjudicator_records=adjudicators,
                expected_reviewer_id=reviewer_id if reviewer_id in REVIEWER_IDS else None,
                expected_case_ids=pilot_case_ids(),
                require_submission_metadata=True,
            )
        )
    r01 = reviewer_sets.get("R01", [])
    r02 = reviewer_sets.get("R02", [])
    completion = pilot_completion(r01, r02)
    comparison = agreement_report(r01, r02)
    human_gold = sum(1 for rows in reviewer_sets.values() for row in rows if row.get("workflow_state") == "human_gold")
    result = {
        "status": "PASS" if not errors else "FAIL",
        "annotation_count": sum(len(rows) for rows in reviewer_sets.values()),
        "reviewer_counts": {key: len(value) for key, value in reviewer_sets.items()},
        "human_gold_count": human_gold,
        "PILOT_REVIEW_STARTED": bool(r01 or r02),
        "PILOT_REVIEW_COMPLETED": completion["complete"],
        "READY_FOR_FULL_HUMAN_REVIEW": pilot_readiness(
            completion,
            [item["review_case_id"] for item in comparison.get("disagreement_cases", [])],
            adjudicators,
        ),
        "HUMAN_REVIEW_COMPLETED": False,
        "FINAL_BENCHMARK_FROZEN": False,
        "completion": completion,
        "errors": errors,
    }
    print(json.dumps(result, ensure_ascii=False))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
