"""Focused regression tests for the Phase 7.3d methodology gates."""

import json
from pathlib import Path

from src.benchmark.vitrafficlaw.answer_leakage import audit_cases, classify_scenario, find_prohibited_patterns
from src.benchmark.vitrafficlaw.methodology import (
    is_material_missing_fact,
    license_points_state,
    resolve_open_world_status,
    resolve_sanction_resolution,
)
from src.benchmark.vitrafficlaw.scenario_templates import render_scenario_for_concepts


ROOT = Path(__file__).resolve().parents[1]


def test_answer_leakage_classification_ignores_expected_answer():
    text = "Ngày 2026-01-01, biên bản ghi nhận xe đang dừng tại tuyến đường nội đô."
    assert classify_scenario(text)["category"] == "CLEAN_OBSERVATIONAL"
    assert classify_scenario(text + " không vi phạm.")["category"] == "LEGAL_CONCLUSION_LEAKAGE"


def test_known_leakage_patterns_are_fail_closed():
    assert find_prohibited_patterns("Quy định chưa có hiệu lực nên chưa phát sinh vi phạm")
    assert classify_scenario("Hồ sơ nêu không có vi phạm trong tình huống này.")[
        "category"
    ] == "LEGAL_CONCLUSION_LEAKAGE"
    assert classify_scenario("Hồ sơ có đủ dữ kiện để xác định trách nhiệm pháp lý.")[
        "category"
    ] == "ANSWER_LIKE_LEAKAGE"


def test_generated_leakage_is_marked_as_generation_defect():
    report = audit_cases(
        [
            {
                "case_id": "CASE_TEST_LEAK",
                "case_origin": "generated_candidate",
                "scenario": "Hồ sơ nêu không có vi phạm trong tình huống này.",
                "generation": {"scenario_quality_status": "valid_negative"},
            }
        ]
    )
    result = report["results"][0]
    assert result["generation_defect"] is True
    assert result["scenario_quality_status"] == "generation_defect"


def test_repaired_missing_and_temporal_renderings_are_observational():
    missing, _, _ = render_scenario_for_concepts(
        ["VIO_SPEED_EXCEED_LIMIT"], "speed", 0,
        {"actor_type": "driver", "vehicle_type": "car", "speed_limit": 50},
        "2025-05-01", "missing_fact",
    )
    assert classify_scenario(missing)["category"] == "CLEAN_OBSERVATIONAL"
    temporal, _, _ = render_scenario_for_concepts(
        ["VIO_CHILD_RESTRAINT_NONCOMPLIANCE"], "safety_equipment", 0,
        {"actor_type": "driver", "vehicle_type": "car", "child_age": 8, "child_height": 1.2, "child_seated_front_row": False, "child_restraint_used": False},
        "2025-05-01", "temporal_negative",
    )
    assert classify_scenario(temporal)["category"] == "CLEAN_OBSERVATIONAL"


def test_v03_methodology_helpers():
    assert resolve_open_world_status(2) == "multiple_violations"
    assert resolve_open_world_status(1) == "violation"
    assert resolve_open_world_status(0) == "no_violation"
    assert resolve_open_world_status(0, material_unresolved=True) == "insufficient_facts"
    assert is_material_missing_fact(directly_implicated=True, plausible_values_change_conclusion=True)
    assert not is_material_missing_fact(directly_implicated=False, plausible_values_change_conclusion=True)
    assert resolve_sanction_resolution(violation_established=True, conditional=True) == "conditional"
    assert resolve_sanction_resolution(violation_established=False, exact=True) == "not_applicable"
    assert license_points_state(applicable=True, value=0) == "resolved"
    assert license_points_state(applicable=True, value=None) == "unknown"
    assert license_points_state(applicable=False) == "not_applicable"


def test_phase73d_artifacts_and_pilot_are_ready_but_not_started():
    audit = json.loads((ROOT / "metadata/vitrafficlaw_answer_leakage_audit.json").read_text(encoding="utf-8"))
    assert audit["benchmark_cases_audited"] == 950
    assert audit["generated_eligible_leakage_count"] == 0
    assert audit["category_counts"]["CLEAN_OBSERVATIONAL"] == 950
    freeze = json.loads((ROOT / "benchmark/vitrafficlaw/human_review/pilot_v0.3/integrity/pilot_freeze_manifest.json").read_text(encoding="utf-8"))
    assert freeze["case_count"] == 20
    assert freeze["PILOT_V0_3_STARTED"] is False
    assert freeze["HUMAN_GOLD"] == 0
    assert freeze["READY_FOR_FULL_HUMAN_REVIEW"] is False
    for reviewer in ("R01", "R02"):
        rows = [json.loads(line) for line in (ROOT / f"benchmark/vitrafficlaw/human_review/pilot_v0.3/reviewer_forms/{reviewer}.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
        assert len(rows) == 20
        assert all(set(row) == {"opaque_review_id", "scenario", "event_date", "instructions", "guideline_help"} for row in rows)


def test_v03_annotation_schema_separates_sanction_and_license_states():
    schema = json.loads(
        (ROOT / "benchmark/vitrafficlaw/annotation/annotation_form_v0.3.schema.json").read_text(encoding="utf-8")
    )
    assert "sanction_resolution_status" in schema["required"]
    assert schema["properties"]["sanction_resolution_status"]["enum"] == [
        "resolved",
        "conditional",
        "insufficient_facts",
        "not_applicable",
    ]
    assert schema["properties"]["fine_resolution"]["enum"] == [
        "exact",
        "conditional",
        "insufficient_facts",
        "not_applicable",
    ]
    assert "license_deprivation_months" in schema["properties"]
    assert "license_suspension" in schema["properties"]
    assert "revocation" in schema["properties"]
