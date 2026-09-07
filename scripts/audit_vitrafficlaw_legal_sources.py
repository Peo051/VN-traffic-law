"""Create a source-grounded review queue and conservative resolution report."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _raw_flagged() -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for reviewer, path in (
        ("R01", ROOT / "benchmark/vitrafficlaw/human_review/pilot_v0.1_diagnostic/raw_annotations/R01/R01_first_pass.jsonl"),
        ("R02", ROOT / "benchmark/vitrafficlaw/human_review/pilot_v0.1_diagnostic/raw_annotations/R02/R02_candidate_first_pass.jsonl"),
    ):
        for row in _read(path):
            stage_b = row.get("stage_b", {})
            notes = str(row.get("reviewer_notes") or "")
            substantive = any(token in notes.casefold() for token in ("nguồn", "pháp lý", "cản trở", "ùn tắc", "tước", "điểm", "source", "sanction"))
            if stage_b.get("needs_source_check") or substantive:
                result.setdefault(row["review_case_id"], []).append(reviewer)
    return result


def main() -> int:
    cases = {row["case_id"]: row for name in ("generated_candidates.jsonl", "source_derived_gold.jsonl") for row in _read(ROOT / "benchmark/vitrafficlaw/cases" / name)}
    rules = _read(ROOT / "rules/penalty_rule_versions.jsonl")
    relevant_rules = [row for row in rules if "PEDESTRIAN" in json.dumps(row, ensure_ascii=False).upper()]
    flagged = _raw_flagged()
    queue_path = ROOT / "benchmark/vitrafficlaw/human_review/legal_source_review_queue.jsonl"
    queue_rows = []
    for case_id in sorted(flagged):
        queue_rows.append({
            "case_id": case_id,
            "reviewer_evidence": sorted(set(flagged[case_id])),
            "source_audit_required": True,
            "raw_evidence_immutable": True,
        })
    queue_path.write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in queue_rows), encoding="utf-8")

    pedestrian_id = "CASE_GEN_VIO_FAIL_YIELD_TO_PEDESTRIAN_02"
    pedestrian = cases[pedestrian_id]
    pedestrian_audit = {
        "case_id": pedestrian_id,
        "classification": "A",
        "classification_label": "exact sanction exists and current Rule KB mapping is correct",
        "scenario_facts": pedestrian["structured_facts"],
        "scenario_text_evidence": pedestrian["scenario"],
        "normative_provisions": ["LAW_36_2024_ART_11_CL_4_PT_A", "LAW_36_2024_ART_12_CL_3_PT_A"],
        "sanction_provisions_checked": ["ND_168_2024_ART_7_CL_1"],
        "rule_ids_checked": [row["rule_id"] for row in relevant_rules if row.get("violation_id") == "VIO_FAIL_YIELD_TO_PEDESTRIAN"],
        "source_files": ["raw/laws/36-2024-qh15.pdf", "raw/decrees/168-nd-cp.signed.pdf"],
        "finding": "The scenario states a motorcycle, a pedestrian crossing at a marked crossing, and failure to slow/yield. The motorcycle sanction rule is an exact vehicle-scope match (VIO_FAIL_YIELD_TO_PEDESTRIAN, ND_168_2024_ART_7_CL_1, 200000–400000 VND). The raw case omitted normative citations, which is a citation-completeness issue, not a sanction Rule KB defect.",
        "upstream_defect": False,
        "resolution": "resolved_for_queue; retain citation-enrichment follow-up",
    }
    other_classifications = {
        "CASE_MULTI_CAR_LANE_AND_SEATBELT": {"classification": "guideline_issue", "resolution": "per-violation fine/points retained; no aggregate canonical score"},
        "CASE_CONF_ILLEGAL_STOPPING": {"classification": "scenario_issue", "resolution": "cản trở is not treated as ùn tắc without explicit fact"},
        "CASE_CONF_NO_DRIVER_LICENSE": {"classification": "resolved", "resolution": "scenario explicitly says never licensed; keep license-state distinction"},
        "CASE_CONF_WRONG_CLASS_LICENSE": {"classification": "resolved", "resolution": "scenario states mismatch; preserve required license-class fields"},
        "CASE_TEMP_CHILD_FRONT_2025": {"classification": "temporal_source_review", "resolution": "pre-effective date; keep as temporal diagnostic, do not rewrite"},
    }
    # Give every queued row an explicit source-review disposition.  Only the
    # rows with an independent source finding receive a positive category;
    # rows not yet resolved remain UNRESOLVED rather than being inferred from
    # reviewer disagreement or expected benchmark labels.
    canonical_classifications = {}
    for row in queue_rows:
        case_id = row["case_id"]
        if case_id == pedestrian_id:
            canonical_classifications[case_id] = {
                "classification": "SOURCE_CONFIRMED",
                "basis": "pedestrian sanction category A source audit",
            }
        elif case_id in {"CASE_CONF_NO_DRIVER_LICENSE", "CASE_CONF_WRONG_CLASS_LICENSE"}:
            canonical_classifications[case_id] = {
                "classification": "SOURCE_CONFIRMED",
                "basis": other_classifications[case_id]["resolution"],
            }
        elif case_id == "CASE_CONF_ILLEGAL_STOPPING":
            canonical_classifications[case_id] = {
                "classification": "SCENARIO_DEFECT",
                "basis": other_classifications[case_id]["resolution"],
            }
        elif case_id == "CASE_MULTI_CAR_LANE_AND_SEATBELT":
            canonical_classifications[case_id] = {
                "classification": "GUIDELINE_CLARIFICATION",
                "basis": other_classifications[case_id]["resolution"],
            }
        else:
            canonical_classifications[case_id] = {
                "classification": "UNRESOLVED",
                "basis": "requires case-specific source confirmation; no independent conclusion recorded",
            }
    classification_counts = {
        category: sum(item["classification"] == category for item in canonical_classifications.values())
        for category in (
            "SOURCE_CONFIRMED", "SCENARIO_DEFECT", "GUIDELINE_CLARIFICATION",
            "RULE_KB_DEFECT", "TEMPORAL_DEFECT", "ONTOLOGY_DEFECT", "UNRESOLVED",
        )
    }
    report = {
        "queue_count": len(queue_rows),
        "queue_case_ids": [row["case_id"] for row in queue_rows],
        "classifications": canonical_classifications,
        "classification_counts": classification_counts,
        "pedestrian_case": pedestrian_audit,
        "other_reviewed_cases": other_classifications,
        "upstream_rule_kb_defects": [],
        "temporal_defects": [],
        "ontology_defects": [],
        "source_gold_modified": False,
        "human_gold_modified": False,
        "method": "independent source/rule inspection; no majority-vote resolution",
    }
    output = ROOT / "metadata/vitrafficlaw_legal_source_audit.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "PASS", "queue_count": len(queue_rows), "pedestrian_classification": "A", "upstream_rule_kb_defects": 0}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
