"""Focused regression tests for Phase 7.3a integrity utilities."""

import json
from pathlib import Path

from src.benchmark.vitrafficlaw.human_review.annotation_normalizer import normalize_record
from src.benchmark.vitrafficlaw.human_review.conflict_audit import audit_r02_artifacts
from src.benchmark.vitrafficlaw.human_review.semantic_completeness import audit_case


def test_points_zero_null_and_suspension_are_distinct():
    base = {"review_case_id": "CASE_X", "stage_a": {"actor_type": "người lái xe", "vehicle_type": "ô tô con"}, "stage_b": {"status": "violation", "violation_ids": [], "normative_citations": [], "sanction_citations": [], "fine": None}}
    assert normalize_record({**base, "stage_b": {**base["stage_b"], "license_points": 0}}, reviewer_id="R01").record["license_points"] == 0
    assert normalize_record({**base, "stage_b": {**base["stage_b"], "license_points": "Không trừ điểm"}}, reviewer_id="R01").record["license_points"] == 0
    unknown = normalize_record({**base, "stage_b": {**base["stage_b"], "license_points": None}}, reviewer_id="R01").record
    assert unknown["license_points"] is None
    suspension = normalize_record({**base, "stage_b": {**base["stage_b"], "license_points": "Tước GPLX 22–24 tháng"}}, reviewer_id="R01").record
    assert suspension["license_points"] is None
    assert suspension["suspension_text"]


def test_points_text_and_citation_are_normalized():
    raw = {
        "review_case_id": "CASE_X",
        "stage_a": {"actor_type": "Người điều khiển xe ô tô", "vehicle_type": "Ô tô con"},
        "stage_b": {
            "status": "violation",
            "violation_ids": ["wrong_lane"],
            "normative_citations": [{"document_id": "Luật 36/2024/QH15", "article": "10", "clause": "1", "point": None}],
            "sanction_citations": ["Văn bản: Nghị định 168/2024/NĐ-CP; Điều: 6; Khoản: 5; Điểm: b"],
            "fine": {"min": 4000000, "max": 6000000},
            "license_points": "Trừ 10 điểm GPLX (Điều 6 khoản 16 điểm d)",
        },
    }
    result = normalize_record(raw, reviewer_id="R02_CANDIDATE").record
    assert result["actor_type"] == "driver"
    assert result["vehicle_type"] == "car"
    assert result["violation_ids"] == ["VIO_WRONG_LANE"]
    assert result["license_points"] == 10
    assert result["fine_items"][0]["violation_id"] == "VIO_WRONG_LANE"
    assert result["normative_provision_ids"] == ["LAW_36_2024_ART_10_CL_1"]


def test_conflict_audit_does_not_choose_authority():
    left = {"review_case_id": "CASE_X", "stage_a": {"actor_type": "người lái xe"}, "stage_b": {"status": "violation", "violation_ids": ["wrong_lane"]}}
    right = {"review_case_id": "CASE_X", "stage_a": {"actor_type": "Người điều khiển xe ô tô"}, "stage_b": {"status": "violation", "violation_ids": ["wrong_lane"]}}
    report = audit_r02_artifacts([left], [right])
    assert report["authority"]["R02_AUTHORITY_STATUS"] == "unresolved"
    assert report["authority"]["MANUAL_PROVENANCE_DECISION_REQUIRED"] is True


def test_semantic_validator_catches_child_fallback_and_rejects_generic_missing():
    child = {
        "case_id": "CASE_CHILD",
        "case_origin": "generated_candidate",
        "scenario": "Cơ quan chức năng kiểm tra phương tiện và ghi nhận các thông số vận hành. Biến thể dữ liệu hiện trường 1.",
        "structured_facts": {"actor_type": "driver", "vehicle_type": "car", "child_age": 8, "child_height": 1.2, "child_restraint_used": False},
        "expected": {"status": "violation", "violation_ids": ["VIO_CHILD_RESTRAINT_NONCOMPLIANCE"]},
    }
    assert audit_case(child)["classification"] == "GENERATION_DEFECT"
    missing = {**child, "case_id": "CASE_CHILD_MISSING", "diagnostic_tags": ["missing_fact_case"], "expected": {"status": "insufficient_facts", "violation_ids": ["VIO_CHILD_RESTRAINT_NONCOMPLIANCE"]}}
    # A missing-fact label does not legitimise the old generic authority
    # filler; benchmark-eligible cases must carry a meaningful abstention
    # statement and material context.
    assert audit_case(missing)["classification"] == "GENERATION_DEFECT"


def test_semantic_validator_catches_positive_speed_without_measurement():
    speed = {
        "case_id": "CASE_SPEED",
        "case_origin": "generated_candidate",
        "scenario": "Người lái xe ô tô lưu thông trên đường.",
        "structured_facts": {"actor_type": "driver", "vehicle_type": "car"},
        "expected": {"status": "violation", "violation_ids": ["VIO_SPEED_EXCEED_LIMIT"]},
    }
    assert audit_case(speed)["classification"] == "GENERATION_DEFECT"


def test_semantic_validator_reports_boolean_contradiction():
    case = {
        "case_id": "CASE_CONTRADICTION",
        "case_origin": "generated_candidate",
        "scenario": "Người lái xe ô tô được trang bị thiết bị an toàn cho trẻ em.",
        "structured_facts": {"actor_type": "driver", "vehicle_type": "car", "child_restraint_used": False},
        "expected": {"status": "violation", "violation_ids": ["VIO_CHILD_RESTRAINT_NONCOMPLIANCE"]},
    }
    result = audit_case(case)
    assert "child_restraint_used" in result["fact_contradictions"]
    assert result["classification"] == "GENERATION_DEFECT"


def test_v02_forms_are_opaque_and_empty_annotations():
    root = Path("benchmark/vitrafficlaw/human_review/pilot_v0.2")
    for reviewer in ("R01", "R02"):
        rows = [json.loads(line) for line in (root / "reviewer_forms" / f"{reviewer}.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
        assert len(rows) == 25
        assert all(set(row) == {"opaque_review_id", "scenario", "event_date", "instructions"} for row in rows)
        assert all(not any(token.casefold() in json.dumps(row, ensure_ascii=False).casefold() for token in ("VIO_", "CASE_GEN_", "CASE_SRC_", "CASE_CONF_", "CASE_TEMP_", "CASE_THRESH_", "source_gold", "rule_id", "expected")) for row in rows)
        assert not list((root / "annotations" / reviewer).glob("*.jsonl"))
