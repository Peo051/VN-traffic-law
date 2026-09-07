"""Tests for the Phase 7.3c-0 Pilot v0.2 freeze gates."""

from pathlib import Path

from scripts.validate_vitrafficlaw_pilot_v0_2_freeze import (
    ROOT,
    validate_freeze,
    validate_reviewer_forms,
)


def _rows(*, scenario: str = "Một tình huống giao thông.") -> list[dict[str, object]]:
    return [
        {
            "opaque_review_id": f"HR2_{index:04d}",
            "scenario": f"{scenario} {index}",
            "event_date": "2026-01-01",
            "instructions": "Đánh giá theo guideline v0.2.",
        }
        for index in range(1, 26)
    ]


def _form_report(rows_a: list[dict[str, object]], rows_b: list[dict[str, object]] | None = None):
    return validate_reviewer_forms(
        {"R01": rows_a, "R02": rows_b if rows_b is not None else rows_a},
        cases_by_id={"CASE_INTERNAL": {"case_id": "CASE_INTERNAL", "expected": {}}},
        source_review_defect_ids=set(),
        generation_defect_ids=set(),
        diagnostic_tags=set(),
    )


def test_current_pilot_freeze_gates_pass():
    result = validate_freeze(Path(ROOT), require_manifest=True)
    assert result["status"] == "PASS"
    assert result["case_count"] == 25
    assert result["opaque_id_count"] == 25
    assert result["source_defect_intersection"] == []
    assert result["generation_defect_intersection"] == []
    assert result["freshness"]["status"] == "PASS"
    assert result["identical_case_content"] is True
    assert result["semantic_case_ids_exposed"] == 0
    assert result["target_concepts_exposed"] == 0
    assert result["expected_labels_exposed"] == 0
    assert result["raw_v01_hashes_preserved"] is True
    assert result["raw_annotation_counts"] == {"R01": 0, "R02": 0}


def test_duplicate_opaque_ids_fail_closed():
    rows = _rows()
    rows[-1]["opaque_review_id"] = rows[0]["opaque_review_id"]
    report = _form_report(rows)
    assert any("duplicate opaque IDs" in error for error in report["errors"])


def test_internal_case_and_expected_metadata_are_rejected():
    rows = _rows()
    rows[0]["case_id"] = "CASE_INTERNAL"
    rows[0]["target_concept"] = "VIO_INTERNAL"
    rows[0]["expected"] = {"status": "violation"}
    report = _form_report(rows)
    assert report["semantic_case_ids_exposed"]
    assert report["target_concepts_exposed"]
    assert report["expected_labels_exposed"]
    assert report["errors"]


def test_reviewer_content_must_match():
    left = _rows()
    right = _rows()
    right[4] = {**right[4], "scenario": "Nội dung khác."}
    report = _form_report(left, right)
    assert report["identical_case_content"] is False
    assert any("content differs" in error for error in report["errors"])
