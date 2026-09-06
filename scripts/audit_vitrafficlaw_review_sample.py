"""Audit determinism, coverage, blindness, overlap and contamination."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.benchmark.vitrafficlaw.review_protocol import (  # noqa: E402
    HUMAN_REVIEW,
    audit_scenario_overlap,
    audit_source_contamination,
    deterministic_sample,
    high_risk_categories,
    load_all_cases,
    read_jsonl,
    validate_family_terminology,
)


def main() -> int:
    selected_a, manifest_a = deterministic_sample()
    selected_b, manifest_b = deterministic_sample()
    blind_a = read_jsonl(HUMAN_REVIEW / "reviewer_A_assignments.jsonl")
    forbidden = {"expected", "case_origin", "rule_id", "rule_version_id", "fine", "points", "legal_basis", "expected.violation_ids"}
    blind_violations = [row["review_case_id"] for row in blind_a if forbidden & set(row)]
    blind_shape_violations = [row["review_case_id"] for row in blind_a if set(row) != {"review_case_id", "scenario", "event_date", "instructions"}]
    overlap = audit_scenario_overlap()
    contamination = audit_source_contamination()
    source_ids = {row["case_id"] for row in selected_a if row.get("case_origin") == "source_derived_gold"}
    selected_ids = {row["case_id"] for row in selected_a}
    all_cases = load_all_cases()
    mandatory_missing = [row["case_id"] for row in all_cases if high_risk_categories(row) and row["case_id"] not in selected_ids]
    split_manifest = json.loads((ROOT / "benchmark" / "vitrafficlaw" / "splits" / "split_manifest.json").read_text(encoding="utf-8"))
    review_manifest = json.loads((HUMAN_REVIEW / "review_sample_manifest.json").read_text(encoding="utf-8"))
    family_errors = validate_family_terminology(review_manifest)
    quarantine_ids = set(split_manifest.get("quarantine_case_ids", []))
    sample_file = read_jsonl(HUMAN_REVIEW / "review_sample.jsonl")
    sample_quarantine = {row["review_case_id"] for row in sample_file if row.get("quarantine")}
    result = {
        "status": "PASS" if manifest_a == manifest_b and [r["case_id"] for r in selected_a] == [r["case_id"] for r in selected_b] and not blind_violations and not blind_shape_violations and not mandatory_missing and overlap["status"] == "PASS" and contamination["status"] == "PASS" and len(source_ids) == 74 and not family_errors and not (quarantine_ids & set(split_manifest.get("model_eligible_train_case_ids", []))) and not (quarantine_ids & set(split_manifest.get("model_eligible_dev_case_ids", []))) else "FAIL",
        "deterministic": manifest_a == manifest_b,
        "unique_case_ids": len({row["case_id"] for row in selected_a}) == len(selected_a),
        "source_gold_selected": len(source_ids),
        "blind_violations": blind_violations,
        "blind_shape_violations": blind_shape_violations,
        "scenario_overlap_status": overlap["status"],
        "source_contamination_status": contamination["status"],
        "source_contamination_blocking_findings": contamination["blocking_findings"],
        "mandatory_high_risk_missing": mandatory_missing,
        "family_terminology_errors": family_errors,
        "sample_quarantine_count": len(sample_quarantine),
        "canonical_violation_families_represented": review_manifest.get("canonical_violation_families_represented"),
    }
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
