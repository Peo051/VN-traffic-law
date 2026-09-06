"""Build an adjudication queue from independent human disagreements only."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / "benchmark" / "vitrafficlaw" / "human_review" / "adjudication_queue.jsonl"
HUMAN_REVIEW = ROOT / "benchmark" / "vitrafficlaw" / "human_review"
METADATA = ROOT / "metadata"
sys.path.insert(0, str(ROOT))

from src.benchmark.vitrafficlaw.review_protocol import (  # noqa: E402
    CASES,
    build_source_reference_package,
    compare_annotation_pair,
    pilot_completion,
    pilot_readiness,
    read_annotation_records,
    read_jsonl,
)


def main() -> None:
    QUEUE.parent.mkdir(parents=True, exist_ok=True)
    records_a = read_annotation_records(HUMAN_REVIEW / "annotations" / "R01")
    records_b = read_annotation_records(HUMAN_REVIEW / "annotations" / "R02")
    completion = pilot_completion(records_a, records_b)
    adjudicators = read_annotation_records(HUMAN_REVIEW / "adjudicators")
    by_a = {row.get("review_case_id"): row for row in records_a}
    by_b = {row.get("review_case_id"): row for row in records_b}
    cases = {
        row["case_id"]: row
        for path in (CASES / "generated_candidates.jsonl", CASES / "source_derived_gold.jsonl")
        for row in read_jsonl(path)
    }
    samples = [{"review_case_id": case_id, "case_id": case_id} for case_id in sorted(set(by_a) & set(by_b)) if case_id in cases]
    references = {row["review_case_id"]: row for row in build_source_reference_package(samples, cases)}
    queue: list[dict[str, object]] = []
    for case_id in sorted(set(by_a) & set(by_b)):
        if case_id not in cases:
            continue
        comparison = compare_annotation_pair(by_a[case_id], by_b[case_id])
        if comparison["agreement"]:
            continue
        queue.append({
            "review_case_id": case_id,
            "scenario": cases[case_id].get("scenario"),
            "event_date": cases[case_id].get("event_date"),
            "disagreement": comparison,
            "disagreement_dimensions": comparison["dimensions"],
            "adjudication_required": True,
            "reviewer_a": by_a[case_id],
            "reviewer_b": by_b[case_id],
            "confidence": {
                "R01": by_a[case_id].get("confidence"),
                "R02": by_b[case_id].get("confidence"),
            },
            "source_reference_package": references.get(case_id),
            "adjudicator_id": "ADJ01",
            "authority_note": "Adjudicator evidence candidates only; no Rule Engine or Source Gold answer is supplied.",
        })
    QUEUE.write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in queue), encoding="utf-8")
    report = {
        "status": "ready" if queue else ("no_disagreements" if records_a and records_b else "not_started"),
        "reviewer_a_count": len(records_a),
        "reviewer_b_count": len(records_b),
        "disagreement_count": len(queue),
        "critical_disagreement_count": sum(1 for row in queue if row["disagreement"]["critical"]),
        "adjudication_started": False,
        "human_gold_promoted": False,
        "pilot_completion": completion,
        "PILOT_REVIEW_STARTED": bool(records_a or records_b),
        "PILOT_REVIEW_COMPLETED": completion["complete"],
        "READY_FOR_FULL_HUMAN_REVIEW": pilot_readiness(completion, [row["review_case_id"] for row in queue], adjudicators),
        "HUMAN_REVIEW_COMPLETED": False,
        "FINAL_BENCHMARK_FROZEN": False,
        "disagreements": queue,
    }
    (METADATA / "vitrafficlaw_pilot_disagreement_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (METADATA / "vitrafficlaw_pilot_disagreement_report.md").write_text(
        "# ViTrafficLawBench pilot disagreement report\n\n"
        f"- Reviewer A records: `{len(records_a)}`\n"
        f"- Reviewer B records: `{len(records_b)}`\n"
        f"- Disagreements requiring adjudication: `{len(queue)}`\n\n"
        "This report contains human-vs-human comparisons only. Source provisions are evidence candidates, not an answer.\n",
        encoding="utf-8",
    )
    print(json.dumps({"status": "PASS", "queued_cases": len(queue), "human_review_completed": False}))


if __name__ == "__main__":
    main()
