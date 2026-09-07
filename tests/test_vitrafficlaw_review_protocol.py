"""Phase 7.2 review package and promotion-gate tests."""

import json
from pathlib import Path

from src.benchmark.vitrafficlaw.review_protocol import (
    HUMAN_REVIEW,
    audit_reconstruction_overlaps,
    agreement_report,
    audit_scenario_overlap,
    audit_source_contamination,
    canonical_concepts,
    concept_family_map,
    classify_surface_similarity,
    deterministic_sample,
    promotion_gate,
    read_jsonl,
    validate_family_terminology,
    validate_split_integrity,
    validate_annotation_records,
)
from src.benchmark.vitrafficlaw.leakage_detector import LeakageDetector
from src.benchmark.vitrafficlaw.models import ViTrafficLawCase

ROOT = Path(__file__).resolve().parents[1]
CASES = {row["case_id"]: row for name in ("generated_candidates.jsonl", "source_derived_gold.jsonl") for row in read_jsonl(ROOT / "benchmark" / "vitrafficlaw" / "cases" / name)}


def _annotation(case_id: str, reviewer_id: str, *, status: str = "violation", violation_ids=None, workflow_state: str = "reviewer_a_complete"):
    return {
        "annotation_id": f"ANN_{reviewer_id}_{case_id}",
        "review_case_id": case_id,
        "reviewer_id": reviewer_id,
        "stage_a": {"facts": {}, "missing_facts": [], "ambiguous": False, "actor": "driver", "vehicle": "car"},
        "stage_b": {"status": status, "violation_ids": violation_ids or [], "normative_citations": [], "sanction_citations": [], "fine": None, "license_points": None},
        "confidence": {"scenario": 2, "legal_decision": 2},
        "workflow_state": workflow_state,
    }


def test_sampling_is_deterministic_and_covers_source_and_concepts():
    selected_a, manifest_a = deterministic_sample()
    selected_b, manifest_b = deterministic_sample()
    assert [row["case_id"] for row in selected_a] == [row["case_id"] for row in selected_b]
    assert manifest_a == manifest_b
    assert sum(row["case_origin"] == "source_derived_gold" for row in selected_a) == 74
    assert set(concept for row in selected_a for concept in row["expected"]["violation_ids"]) == canonical_concepts()


def test_blind_view_does_not_expose_machine_expected_values():
    row = json.loads((HUMAN_REVIEW / "reviewer_A_assignments.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert set(row) == {"review_case_id", "scenario", "event_date", "instructions"}
    assert not any(token in json.dumps(row).lower() for token in ("rule_id", "fine", "points", "case_origin", "legal_basis", "violation_ids"))


def test_annotation_validator_rejects_duplicate_reviewer_case():
    records = [_annotation(next(iter(CASES)), "R01"), _annotation(next(iter(CASES)), "R01")]
    errors = validate_annotation_records(records, cases=CASES)
    assert any("duplicate reviewer/case" in error for error in errors)


def test_human_gold_requires_two_agreeing_reviewers():
    case_id = next(iter(CASES))
    one = [_annotation(case_id, "R01", workflow_state="human_gold")]
    assert not promotion_gate(one, case_id)
    assert validate_annotation_records(one, cases=CASES)
    conflict = [_annotation(case_id, "R01", violation_ids=["VIO_SPEED_EXCEED_LIMIT"], workflow_state="human_gold"), _annotation(case_id, "R02", violation_ids=["VIO_WRONG_LANE"], workflow_state="human_gold")]
    assert not promotion_gate(conflict, case_id)
    assert validate_annotation_records(conflict, cases=CASES)
    agree = [_annotation(case_id, "R01", violation_ids=["VIO_SPEED_EXCEED_LIMIT"], workflow_state="human_gold"), _annotation(case_id, "R02", violation_ids=["VIO_SPEED_EXCEED_LIMIT"], workflow_state="human_gold")]
    assert promotion_gate(agree, case_id)
    assert not validate_annotation_records(agree, cases=CASES)


def test_adjudicated_requires_adjudicator_record():
    case_id = next(iter(CASES))
    record = _annotation(case_id, "R01", workflow_state="adjudicated")
    assert validate_annotation_records([record], cases=CASES)
    assert not validate_annotation_records([record], cases=CASES, adjudicator_records=[{"review_case_id": case_id, "reviewer_id": "ADJ01"}])


def test_empty_agreement_has_explicit_no_annotations_status():
    assert agreement_report([], []) == {"status": "no_annotations", "reviewer_a_count": 0, "reviewer_b_count": 0, "dimensions": {}}


def test_scenario_overlap_audit_explicitly_covers_phase71_warnings():
    report = audit_scenario_overlap()
    assert report["warnings_audited"] == 16
    assert report["status"] == "PASS"
    assert report["train_to_source_test_leakage_count"] == 0


def test_source_gold_contamination_audit_surfaces_near_duplicates_as_blocking():
    report = audit_source_contamination()
    assert report["test_source_gold_count"] == 74
    # Phase 7.3b rebuilds Layer A and decontaminates the derived splits; the
    # protected Source Gold test split remains 74 while eligible generated
    # rows are now 625 train / 251 dev.
    assert report["train_count"] == 625
    assert report["dev_count"] == 251
    assert report["exact_duplicates"] == []
    assert report["normalized_duplicates"] == []
    assert report["near_identical_count"] == 0
    assert report["blocking_findings"] == []
    assert report["status"] == "PASS"


def _synthetic_case(case_id: str, scenario: str, *, template: str = "TPL_X", family: str = "FAM_X", facts=None, concept: str = "VIO_SPEED_EXCEED_LIMIT"):
    return {
        "case_id": case_id,
        "scenario": scenario,
        "event_date": "2025-01-01",
        "case_origin": "generated_candidate",
        "structured_facts": facts or {"actor_type": "driver", "vehicle_type": "car", "concept_hint": "speed"},
        "derived_facts": {},
        "expected": {"status": "violation", "violation_ids": [concept], "sanctions": [], "missing_facts": []},
        "diagnostic_tags": [],
        "generation": {"scenario_family_id": family, "template_id": template},
    }


def test_contamination_mutation_levels_are_explicit():
    source = _synthetic_case("CASE_SRC", "Ngày 2025-01-01 xe chạy quá tốc độ 10 km/h.")
    source["case_origin"] = "source_derived_gold"
    exact = _synthetic_case("CASE_GEN_EXACT", source["scenario"])
    warning = _synthetic_case("CASE_GEN_WARNING", "Một bối cảnh khác với cùng dữ kiện.")
    safe = _synthetic_case("CASE_GEN_SAFE", "Một bối cảnh khác với dữ kiện khác.", facts={"actor_type": "driver", "vehicle_type": "car", "concept_hint": "speed", "speed_excess": 11})
    overlaps = audit_reconstruction_overlaps([exact, warning, safe], [], [source])
    assert any(row["contamination_level"] == 4 and row["blocking"] for row in overlaps)
    assert any(row["contamination_level"] == 3 and not row["blocking"] for row in overlaps)
    assert not audit_reconstruction_overlaps([_synthetic_case("CASE_GEN_FAMILY", "Hoàn toàn khác.", template="TPL_OTHER")], [], [source])


def test_quarantine_membership_is_a_leakage_error():
    def model_case(case_id):
        return ViTrafficLawCase.from_dict(_synthetic_case(case_id, "Một tình huống giao thông độc lập đủ dài."))

    detector = LeakageDetector()
    report = detector.audit_splits([model_case("CASE_Q")], [], [], [model_case("CASE_Q")])
    assert report["status"] == "FAIL"
    assert any(item["issue_type"] == "quarantine_case_in_eligible_split" for item in report["findings"])


def test_surface_mutation_controls_are_explicit():
    assert classify_surface_similarity("A B", "A B")["class"] == "exact_duplicate"
    assert classify_surface_similarity("A,  B", "a b")["class"] == "normalized_duplicate"
    assert classify_surface_similarity("Ngày 2025-01-01 xe chạy quá tốc độ tại tuyến đường.", "Ngày 2025-01-01 xe chạy quá tốc độ tại tuyến đường khác.")["class"] == "near_duplicate"
    assert classify_surface_similarity("Xe chạy tốc độ khác.", "Người đi bộ qua đường.")["blocking"] is False


def test_quarantine_validator_rejects_model_eligible_reference():
    quarantine = {"case_id": "CASE_Q", "case_origin": "generated_candidate", "split": "quarantine", "quarantine_reason": "source_gold_contamination"}
    splits = {"train": [], "dev": [], "test_source_gold": [], "quarantine": [quarantine]}
    manifest = {"quarantine_case_ids": ["CASE_Q"], "model_eligible_train_case_ids": ["CASE_Q"]}
    errors = validate_split_integrity(splits, split_manifest=manifest, expected_total=1, expected_source_gold=0)
    assert any("model_eligible_train_case_ids" in error for error in errors)


def test_family_terminology_rejects_false_seventeen_family_report():
    families = sorted(set(concept_family_map().values()))
    false_report = {
        "canonical_violation_family_count": 17,
        "canonical_violation_families_represented": 17,
        "violation_family_distribution": {family: 1 for family in families},
    }
    assert any("canonical violation family count" in error for error in validate_family_terminology(false_report))
