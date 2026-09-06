"""Build the deterministic, blinded Phase 7.2 review package."""

from __future__ import annotations

import json
import sys
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.benchmark.vitrafficlaw.review_protocol import (  # noqa: E402
    ANNOTATION,
    HUMAN_REVIEW,
    METADATA,
    blind_assignment,
    build_source_reference_package,
    deterministic_sample,
    load_all_cases,
    pilot_rows,
    read_jsonl,
    split_hashes,
    write_jsonl,
)


def main() -> None:
    selected, manifest = deterministic_sample()
    HUMAN_REVIEW.mkdir(parents=True, exist_ok=True)
    sample_rows = []
    by_id = {case["case_id"]: case for case in load_all_cases()}
    prior_rows = read_jsonl(HUMAN_REVIEW / "review_sample.jsonl")
    prior_original_split = {row["review_case_id"]: row.get("original_split_before_phase_7_2a", row.get("split", "unknown")) for row in prior_rows}
    current_split = __import__("src.benchmark.vitrafficlaw.review_protocol", fromlist=["split_index"]).split_index()
    quarantine_ids = {row["case_id"] for row in read_jsonl(ROOT / "benchmark" / "vitrafficlaw" / "splits" / "quarantine.jsonl")}
    for row in selected:
        # The internal sample retains split/origin for auditability, but never
        # includes expected legal output in reviewer-facing files.
        from src.benchmark.vitrafficlaw.review_protocol import high_risk_categories, sample_record

        record = sample_record(row, current_split.get(row["case_id"], "unknown"), high_risk_categories(row))
        record.update({
            "original_split_before_phase_7_2a": prior_original_split.get(row["case_id"], current_split.get(row["case_id"], "unknown")),
            "quarantine": row["case_id"] in quarantine_ids,
            "quarantine_reason": "source_gold_contamination" if row["case_id"] in quarantine_ids else None,
            "selected_review_reason": record.get("diagnostic_categories") or ["stratified_generated"],
            "high_risk_tags": record.get("diagnostic_tags", []),
        })
        sample_rows.append(record)
    write_jsonl(HUMAN_REVIEW / "review_sample.jsonl", sample_rows)
    (HUMAN_REVIEW / "review_sample_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    blinded = [blind_assignment(row) for row in sample_rows]
    write_jsonl(HUMAN_REVIEW / "reviewer_A_assignments.jsonl", blinded)
    write_jsonl(HUMAN_REVIEW / "reviewer_B_assignments.jsonl", blinded)
    write_jsonl(HUMAN_REVIEW / "adjudication_queue.jsonl", [])
    pilot = pilot_rows(sample_rows)
    write_jsonl(HUMAN_REVIEW / "pilot_assignments.jsonl", [blind_assignment(row) for row in pilot])
    write_jsonl(HUMAN_REVIEW / "pilot_metadata.jsonl", [{"review_case_id": row["review_case_id"], "corrected_split": row["split"], "quarantine": row.get("quarantine", False), "quarantine_reason": row.get("quarantine_reason")} for row in pilot])
    progress = {
        "workflow_states": ["not_reviewed", "reviewer_a_complete", "reviewer_b_complete", "agreement", "needs_adjudication", "adjudicated", "human_gold"],
        "total_selected": len(sample_rows),
        "pilot_selected": len(pilot),
        "counts": {"not_reviewed": len(sample_rows), "reviewer_a_complete": 0, "reviewer_b_complete": 0, "agreement": 0, "needs_adjudication": 0, "adjudicated": 0, "human_gold": 0},
        "reviewer_ids": ["R01", "R02", "ADJ01"],
        "human_review_completed": False,
        "final_benchmark_frozen": False,
        "ready_for_human_review_execution": False,
        "quarantine_case_count_selected": sum(row.get("quarantine", False) for row in sample_rows),
    }
    (HUMAN_REVIEW / "review_progress.json").write_text(json.dumps(progress, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_jsonl(ANNOTATION / "source_reference_package.jsonl", build_source_reference_package(sample_rows, by_id))
    overlap = __import__("src.benchmark.vitrafficlaw.review_protocol", fromlist=["audit_scenario_overlap"]).audit_scenario_overlap()
    contamination = __import__("src.benchmark.vitrafficlaw.review_protocol", fromlist=["audit_source_contamination"]).audit_source_contamination()
    (METADATA / "vitrafficlaw_scenario_overlap_audit.json").write_text(json.dumps(overlap, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    pilot_concepts = sorted({concept for row in pilot for concept in row.get("concept_ids", [])})
    pilot_diagnostics = sorted({category for row in pilot for category in row.get("diagnostic_categories", [])})
    ready = contamination["status"] == "PASS" and overlap["status"] == "PASS"
    manifest_report = {
        **manifest,
        "source_gold_contamination_status": contamination["status"],
        "scenario_overlap_status": overlap["status"],
        "ready_for_human_review_execution": ready,
        "quarantine_case_count_selected": sum(row.get("quarantine", False) for row in sample_rows),
        "split_hashes": split_hashes(),
        "review_sample_hash": hashlib.sha256((HUMAN_REVIEW / "review_sample.jsonl").read_bytes()).hexdigest(),
        "pilot_hash": hashlib.sha256((HUMAN_REVIEW / "pilot_assignments.jsonl").read_bytes()).hexdigest(),
    }
    previous_sampling = json.loads((METADATA / "vitrafficlaw_human_review_sampling_report.json").read_text(encoding="utf-8")) if (METADATA / "vitrafficlaw_human_review_sampling_report.json").exists() else {}
    sampling_report = {"manifest": manifest_report, "source_gold_contamination": contamination, "scenario_overlap": overlap}
    for key in ("contamination_audit", "split_reconciliation"):
        if key in previous_sampling:
            sampling_report[key] = previous_sampling[key]
    (METADATA / "vitrafficlaw_human_review_sampling_report.json").write_text(json.dumps(sampling_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (HUMAN_REVIEW / "review_sample_manifest.json").write_text(json.dumps(manifest_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    previous_review_manifest = json.loads((METADATA / "vitrafficlaw_human_review_manifest.json").read_text(encoding="utf-8")) if (METADATA / "vitrafficlaw_human_review_manifest.json").exists() else {}
    review_metadata = {**manifest_report, "pilot_size": len(pilot), "pilot_concept_coverage": pilot_concepts, "pilot_diagnostic_coverage": pilot_diagnostics}
    for key in ("split_reconciliation", "canonical_violation_family_count", "canonical_violation_families_represented"):
        if key in previous_review_manifest:
            review_metadata[key] = previous_review_manifest[key]
    (METADATA / "vitrafficlaw_human_review_manifest.json").write_text(json.dumps(review_metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"total_selected": len(sample_rows), "pilot_selected": len(pilot), "source_gold_selected": manifest["source_gold_selected"], "generated_candidates_selected": manifest["generated_candidates_selected"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
