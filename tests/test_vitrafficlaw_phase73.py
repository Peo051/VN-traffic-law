"""Phase 7.3 pilot execution gates and blind-form tests."""

import json
from pathlib import Path

from src.benchmark.vitrafficlaw.review_protocol import (
    CASES,
    HUMAN_REVIEW,
    agreement_report,
    pilot_case_ids,
    pilot_completion,
    read_jsonl,
    validate_annotation_records,
)

ROOT = Path(__file__).resolve().parents[1]


def _cases():
    return {
        row["case_id"]: row
        for path in (CASES / "generated_candidates.jsonl", CASES / "source_derived_gold.jsonl")
        for row in read_jsonl(path)
    }


def _record(case_id: str, reviewer_id: str, state: str):
    return {
        "annotation_id": f"ANN_{reviewer_id}_{case_id}",
        "review_case_id": case_id,
        "reviewer_id": reviewer_id,
        "annotation_version": "v1",
        "submitted_at": "2026-09-06T00:00:00Z",
        "guideline_version": "0.1",
        "stage_a": {"facts": {}, "missing_facts": [], "ambiguous": False, "actor": None, "vehicle": None},
        "stage_b": {"status": "insufficient_facts", "violation_ids": [], "normative_citations": [], "sanction_citations": [], "fine": None, "license_points": None, "temporal_applicability": "insufficient_temporal_information", "needs_source_check": False},
        "confidence": {"scenario": 2, "legal_decision": 2},
        "guideline_issue_categories": [],
        "workflow_state": state,
    }


def test_pilot_forms_are_blind_and_preserve_assignments():
    assignments = read_jsonl(HUMAN_REVIEW / "pilot_assignments.jsonl")
    expected_ids = [row["review_case_id"] for row in assignments]
    for reviewer_id in ("R01", "R02"):
        forms = read_jsonl(HUMAN_REVIEW / "pilot_forms" / f"{reviewer_id}.jsonl")
        assert [row["review_case_id"] for row in forms] == expected_ids
        assert len(forms) == 25
        assert not any(key in row for row in forms for key in ("expected", "case_origin", "split", "quarantine"))


def test_empty_pilot_is_not_complete_or_ready():
    completion = pilot_completion([], [])
    assert completion["complete"] is False
    assert agreement_report([], []) == {"status": "no_annotations", "reviewer_a_count": 0, "reviewer_b_count": 0, "dimensions": {}}


def test_strict_submission_validation_requires_provenance_and_rejects_machine_metadata():
    case_id = pilot_case_ids()[0]
    record = _record(case_id, "R01", "reviewer_a_complete")
    assert not validate_annotation_records([record], cases=_cases(), expected_reviewer_id="R01", expected_case_ids=pilot_case_ids(), require_submission_metadata=True)
    leaked = {**record, "expected": {"status": "violation"}}
    assert any("forbidden machine metadata" in error for error in validate_annotation_records([leaked], cases=_cases(), expected_reviewer_id="R01", expected_case_ids=pilot_case_ids(), require_submission_metadata=True))


def test_partial_agreement_is_provisional_without_final_dimensions():
    case_id = pilot_case_ids()[0]
    report = agreement_report([_record(case_id, "R01", "reviewer_a_complete")], [_record(case_id, "R02", "reviewer_b_complete")])
    assert report["status"] == "partial_annotations"
    assert report["dimensions"] == {}
