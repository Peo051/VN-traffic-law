"""Calculate agreement when independent annotations are supplied."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.benchmark.vitrafficlaw.review_protocol import (  # noqa: E402
    HUMAN_REVIEW,
    METADATA,
    agreement_report,
    pilot_completion,
    pilot_readiness,
    compare_annotation_pair,
    read_annotation_records,
    read_jsonl,
    source_gold_human_disagreements,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reviewer-a", type=Path, default=HUMAN_REVIEW / "annotations" / "R01")
    parser.add_argument("--reviewer-b", type=Path, default=HUMAN_REVIEW / "annotations" / "R02")
    parser.add_argument("--allow-partial", action="store_true")
    parser.add_argument("--output", type=Path, default=METADATA / "vitrafficlaw_pilot_agreement.json")
    args = parser.parse_args()
    records_a = read_annotation_records(args.reviewer_a)
    records_b = read_annotation_records(args.reviewer_b)
    report = agreement_report(records_a, records_b, allow_partial=args.allow_partial)
    completion = pilot_completion(records_a, records_b)
    adjudicators = read_annotation_records(HUMAN_REVIEW / "adjudicators")
    cases = {
        row["case_id"]: row
        for path in (ROOT / "benchmark" / "vitrafficlaw" / "cases" / "generated_candidates.jsonl", ROOT / "benchmark" / "vitrafficlaw" / "cases" / "source_derived_gold.jsonl")
        for row in read_jsonl(path)
    }
    if completion["complete"]:
        report["source_gold_human_disagreements"] = source_gold_human_disagreements(records_a, records_b, cases)
    report["PILOT_REVIEW_STARTED"] = bool(records_a or records_b)
    report["PILOT_REVIEW_COMPLETED"] = completion["complete"]
    report["READY_FOR_FULL_HUMAN_REVIEW"] = pilot_readiness(
        completion,
        [item["review_case_id"] for item in report.get("disagreement_cases", [])],
        adjudicators,
    )
    report["HUMAN_REVIEW_COMPLETED"] = False
    report["FINAL_BENCHMARK_FROZEN"] = False
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    by_a = {row.get("review_case_id"): row for row in records_a}
    by_b = {row.get("review_case_id"): row for row in records_b}
    disagreement_items = []
    for case_id in sorted(set(by_a) & set(by_b)):
        comparison = compare_annotation_pair(by_a[case_id], by_b[case_id])
        if not comparison["agreement"]:
            disagreement_items.append({
                "review_case_id": case_id,
                "disagreement": comparison,
                "reviewer_a": by_a[case_id],
                "reviewer_b": by_b[case_id],
                "confidence": {"R01": by_a[case_id].get("confidence"), "R02": by_b[case_id].get("confidence")},
                "adjudication_required": True,
            })
    disagreement = {
        "status": "not_started" if not records_a and not records_b else ("pending_completion" if not completion["complete"] else "ready_for_comparison"),
        "pilot_completion": completion,
        "disagreement_count": len(disagreement_items),
        "disagreements": disagreement_items,
        "adjudication_started": False,
        "human_gold_promoted": False,
    }
    (METADATA / "vitrafficlaw_pilot_disagreement_report.json").write_text(json.dumps(disagreement, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (METADATA / "vitrafficlaw_pilot_disagreement_report.md").write_text(
        "# ViTrafficLawBench pilot disagreement report\n\n"
        f"Pilot complete: `{completion['complete']}`.\n\n"
        "No human-vs-human disagreements are reported until both reviewers submit all 25 cases.\n",
        encoding="utf-8",
    )
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
