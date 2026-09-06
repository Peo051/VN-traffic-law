"""Unit and integration tests for ViTrafficLaw Sanction Rules."""

import json
from pathlib import Path

from src.rules.models import ViolationRule, PenaltyRuleVersion, LicensePointRule
from src.rules.validator import RuleValidator

ROOT = Path(__file__).resolve().parents[1]


def _read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_violation_rules_file_exists_and_populated():
    rules_file = ROOT / "rules" / "violation_rules.jsonl"
    assert rules_file.exists()
    rules = _read_jsonl(rules_file)
    assert len(rules) >= 100


def test_unique_rule_ids():
    rules = _read_jsonl(ROOT / "rules" / "violation_rules.jsonl")
    ids = [r["rule_id"] for r in rules]
    assert len(ids) == len(set(ids))


def test_unique_version_ids():
    versions = _read_jsonl(ROOT / "rules" / "penalty_rule_versions.jsonl")
    ids = [v["rule_version_id"] for v in versions]
    assert len(ids) == len(set(ids))


def test_unique_license_point_rule_ids():
    point_rules = _read_jsonl(ROOT / "rules" / "license_point_rules.jsonl")
    ids = [p["license_point_rule_id"] for p in point_rules]
    assert len(ids) == len(set(ids))


def test_fine_ranges_sanity():
    versions = _read_jsonl(ROOT / "rules" / "penalty_rule_versions.jsonl")
    for v in versions:
        fine = v["sanction"]["fine"]
        if fine["applicable"]:
            if fine["min"] is not None and fine["max"] is not None:
                assert fine["min"] <= fine["max"]
                assert fine["min"] >= 0
                assert fine["max"] >= 0


def test_license_points_sanity():
    point_rules = _read_jsonl(ROOT / "rules" / "license_point_rules.jsonl")
    for p in point_rules:
        pts = p["points_deducted"]
        assert 0 <= pts <= 12


def test_full_rule_validation_suite_passes():
    rules = [ViolationRule.from_dict(d) for d in _read_jsonl(ROOT / "rules" / "violation_rules.jsonl")]
    versions = [PenaltyRuleVersion.from_dict(d) for d in _read_jsonl(ROOT / "rules" / "penalty_rule_versions.jsonl")]
    point_rules = [LicensePointRule.from_dict(d) for d in _read_jsonl(ROOT / "rules" / "license_point_rules.jsonl")]
    gold_cases = json.loads((ROOT / "metadata" / "violation_rule_gold.json").read_text(encoding="utf-8")).get("cases", [])

    validator = RuleValidator(base_dir=str(ROOT))
    report = validator.validate_rules(rules, versions, point_rules, gold_cases)
    assert report["status"] == "PASS"
    assert report["summary"]["errors_count"] == 0


def test_speed_boundary_semantics():
    versions = {v["rule_version_id"]: v for v in _read_jsonl(ROOT / "rules" / "penalty_rule_versions.jsonl")}

    # Car Tier 1: 5 <= x < 10
    v = versions["RULE_SPEED_CAR_TIER_01_V1"]
    conds = v["conditions"]["all"]
    assert any(c["fact"] == "speed_excess" and c["operator"] == "gte" and c["value"] == 5 for c in conds)
    assert any(c["fact"] == "speed_excess" and c["operator"] == "lt" and c["value"] == 10 for c in conds)
    assert v["sanction"]["fine"]["min"] == 800000 and v["sanction"]["fine"]["max"] == 1000000
    assert v["sanction"]["license_points"]["deduct"] == 0

    # Car Tier 2: 10 <= x <= 20
    v = versions["RULE_SPEED_CAR_TIER_02_V1"]
    conds = v["conditions"]["all"]
    assert any(c["fact"] == "speed_excess" and c["operator"] == "gte" and c["value"] == 10 for c in conds)
    assert any(c["fact"] == "speed_excess" and c["operator"] == "lte" and c["value"] == 20 for c in conds)
    assert v["sanction"]["fine"]["min"] == 4000000 and v["sanction"]["fine"]["max"] == 6000000
    assert v["sanction"]["license_points"]["deduct"] == 2

    # Car Tier 3: 20 < x <= 35
    v = versions["RULE_SPEED_CAR_TIER_03_V1"]
    conds = v["conditions"]["all"]
    assert any(c["fact"] == "speed_excess" and c["operator"] == "gt" and c["value"] == 20 for c in conds)
    assert any(c["fact"] == "speed_excess" and c["operator"] == "lte" and c["value"] == 35 for c in conds)
    assert v["sanction"]["fine"]["min"] == 6000000 and v["sanction"]["fine"]["max"] == 8000000
    assert v["sanction"]["license_points"]["deduct"] == 4

    # Car Tier 4: x > 35
    v = versions["RULE_SPEED_CAR_TIER_04_V1"]
    conds = v["conditions"]["all"]
    assert any(c["fact"] == "speed_excess" and c["operator"] == "gt" and c["value"] == 35 for c in conds)
    assert v["sanction"]["fine"]["min"] == 12000000 and v["sanction"]["fine"]["max"] == 14000000
    assert v["sanction"]["license_points"]["deduct"] == 6

    # Moto Tier 1: 5 <= x < 10
    v = versions["RULE_SPEED_MOTO_TIER_01_V1"]
    conds = v["conditions"]["all"]
    assert any(c["fact"] == "speed_excess" and c["operator"] == "gte" and c["value"] == 5 for c in conds)
    assert any(c["fact"] == "speed_excess" and c["operator"] == "lt" and c["value"] == 10 for c in conds)
    assert v["sanction"]["fine"]["min"] == 400000 and v["sanction"]["fine"]["max"] == 600000
    assert v["sanction"]["license_points"]["deduct"] == 0

    # Moto Tier 2: 10 <= x <= 20
    v = versions["RULE_SPEED_MOTO_TIER_02_V1"]
    conds = v["conditions"]["all"]
    assert any(c["fact"] == "speed_excess" and c["operator"] == "gte" and c["value"] == 10 for c in conds)
    assert any(c["fact"] == "speed_excess" and c["operator"] == "lte" and c["value"] == 20 for c in conds)
    assert v["sanction"]["fine"]["min"] == 800000 and v["sanction"]["fine"]["max"] == 1000000
    assert v["sanction"]["license_points"]["deduct"] == 0  # Crucial: 0 points!

    # Moto Tier 3: x > 20
    v = versions["RULE_SPEED_MOTO_TIER_03_V1"]
    conds = v["conditions"]["all"]
    assert any(c["fact"] == "speed_excess" and c["operator"] == "gt" and c["value"] == 20 for c in conds)
    assert v["sanction"]["fine"]["min"] == 6000000 and v["sanction"]["fine"]["max"] == 8000000
    assert v["sanction"]["license_points"]["deduct"] == 4


SPEED_SOURCE_EXPECTATIONS = {
    "RULE_SPEED_CAR_TIER_01": ("ND_168_2024", "ND_168_2024_ART_6_CL_3_PT_A"),
    "RULE_SPEED_CAR_TIER_02": ("ND_168_2024", "ND_168_2024_ART_6_CL_5_PT_DD"),
    "RULE_SPEED_CAR_TIER_03": ("ND_168_2024", "ND_168_2024_ART_6_CL_6_PT_A"),
    "RULE_SPEED_CAR_TIER_04": ("ND_168_2024", "ND_168_2024_ART_6_CL_7_PT_A"),
    "RULE_SPEED_MOTO_TIER_01": ("ND_168_2024", "ND_168_2024_ART_7_CL_2_PT_B"),
    "RULE_SPEED_MOTO_TIER_02": ("ND_168_2024", "ND_168_2024_ART_7_CL_4_PT_A"),
    "RULE_SPEED_MOTO_TIER_03": ("ND_168_2024", "ND_168_2024_ART_7_CL_8_PT_A"),
}


def _assert_speed_tier_source(rule_id):
    versions = {
        v["rule_id"]: v for v in _read_jsonl(ROOT / "rules" / "penalty_rule_versions.jsonl")
    }
    version = versions[rule_id]
    expected_document, expected_provision = SPEED_SOURCE_EXPECTATIONS[rule_id]
    assert version["legal_basis"]["document_id"] == expected_document
    assert version["legal_basis"]["provision_id"] == expected_provision


def test_car_speed_tier1_source():
    _assert_speed_tier_source("RULE_SPEED_CAR_TIER_01")


def test_car_speed_tier2_source():
    _assert_speed_tier_source("RULE_SPEED_CAR_TIER_02")


def test_car_speed_tier3_source():
    _assert_speed_tier_source("RULE_SPEED_CAR_TIER_03")


def test_car_speed_tier4_source():
    _assert_speed_tier_source("RULE_SPEED_CAR_TIER_04")


def test_moto_speed_tier1_source():
    _assert_speed_tier_source("RULE_SPEED_MOTO_TIER_01")


def test_moto_speed_tier2_source():
    _assert_speed_tier_source("RULE_SPEED_MOTO_TIER_02")


def test_moto_speed_tier3_source():
    _assert_speed_tier_source("RULE_SPEED_MOTO_TIER_03")


def test_speed_point_rule_source_relationships():
    versions = {
        v["rule_id"]: v for v in _read_jsonl(ROOT / "rules" / "penalty_rule_versions.jsonl")
    }
    point_rules = {
        p["license_point_rule_id"]: p
        for p in _read_jsonl(ROOT / "rules" / "license_point_rules.jsonl")
    }

    assert versions["RULE_SPEED_CAR_TIER_02"]["sanction"]["license_points"]["rule_id"] == "RULE_PT_ND168_ART6_CL16_PT_A"
    assert point_rules["RULE_PT_ND168_ART6_CL16_PT_A"]["points_deducted"] == 2
    assert "ND_168_2024_ART_6_CL_5_PT_DD" in point_rules["RULE_PT_ND168_ART6_CL16_PT_A"]["target_provisions"]
    assert versions["RULE_SPEED_CAR_TIER_03"]["sanction"]["license_points"]["rule_id"] == "RULE_PT_ND168_ART6_CL16_PT_B"
    assert point_rules["RULE_PT_ND168_ART6_CL16_PT_B"]["points_deducted"] == 4
    assert "ND_168_2024_ART_6_CL_6_PT_A" in point_rules["RULE_PT_ND168_ART6_CL16_PT_B"]["target_provisions"]
    assert versions["RULE_SPEED_CAR_TIER_04"]["sanction"]["license_points"]["rule_id"] == "RULE_PT_ND168_ART6_CL16_PT_C"
    assert point_rules["RULE_PT_ND168_ART6_CL16_PT_C"]["points_deducted"] == 6
    assert "ND_168_2024_ART_6_CL_7_PT_A" in point_rules["RULE_PT_ND168_ART6_CL16_PT_C"]["target_provisions"]
    assert versions["RULE_SPEED_MOTO_TIER_02"]["sanction"]["license_points"]["rule_id"] is None
    assert versions["RULE_SPEED_MOTO_TIER_03"]["sanction"]["license_points"]["rule_id"] == "RULE_PT_ND168_ART7_CL13_PT_B"
    assert point_rules["RULE_PT_ND168_ART7_CL13_PT_B"]["points_deducted"] == 4
    assert "ND_168_2024_ART_7_CL_8_PT_A" in point_rules["RULE_PT_ND168_ART7_CL13_PT_B"]["target_provisions"]


def test_license_point_scope_is_runtime_subset_and_article13_is_car_scoped():
    point_rules = _read_jsonl(ROOT / "rules" / "license_point_rules.jsonl")
    target_count = len({target for rule in point_rules for target in rule["target_provisions"]})
    assert len(point_rules) == 9
    assert target_count == 53
    assert sorted({rule["points_deducted"] for rule in point_rules}) == [2, 4, 6, 10]

    article13 = next(
        rule for rule in point_rules
        if rule["license_point_rule_id"] == "RULE_PT_ND168_ART13_CL13_PT_B"
    )
    assert article13["vehicle_scope"] == ["car"]
    assert article13["provision_id"] == "ND_168_2024_ART_13_CL_13_PT_B"
    assert "ND_168_2024_ART_13_CL_8_PT_B" in article13["target_provisions"]
    assert not any(
        rule["license_point_rule_id"] == "RULE_PT_ND168_ART13_CL13_PT_A"
        for rule in point_rules
    )


def test_license_point_source_alignment():
    point_rules = _read_jsonl(ROOT / "rules" / "license_point_rules.jsonl")
    assert len(point_rules) == 9
    assert all(p["points_deducted"] in (2, 4, 6, 10) for p in point_rules)
    assert not any(p["points_deducted"] == 12 for p in point_rules)
    assert not any(p["points_deducted"] == 3 for p in point_rules)

    versions = {v["rule_version_id"]: v for v in _read_jsonl(ROOT / "rules" / "penalty_rule_versions.jsonl")}

    # Car alcohol tier 3 (Art 6 Cl 11 Pt dd) -> 10 points
    assert versions["RULE_ALCOHOL_BREATH_CAR_TIER_03_V1"]["sanction"]["license_points"]["deduct"] == 10
    assert versions["RULE_ALCOHOL_BLOOD_CAR_TIER_03_V1"]["sanction"]["license_points"]["deduct"] == 10

    # Car drug (Art 6 Cl 11 Pt c) -> 0 points (revocation only)
    assert versions["RULE_SUBSTANCE_CAR_V1"]["sanction"]["license_points"]["deduct"] == 0


def test_child_restraint_effective_timeline():
    versions = {v["rule_version_id"]: v for v in _read_jsonl(ROOT / "rules" / "penalty_rule_versions.jsonl")}
    v1 = versions["RULE_CHILD_RESTRAINT_CAR_RESTRAINT_V1"]
    assert v1["effective_from"] == "2026-01-01"
    assert v1["legal_basis"]["provision_id"] == "ND_168_2024_ART_6_CL_3_PT_M"

    v2 = versions["RULE_CHILD_RESTRAINT_CAR_FRONT_SEAT_V1"]
    assert v2["effective_from"] == "2026-01-01"
    assert v2["legal_basis"]["provision_id"] == "ND_168_2024_ART_6_CL_3_PT_M"


def test_mutation_detection_suite_detects_all_mutations():
    rules = [ViolationRule.from_dict(d) for d in _read_jsonl(ROOT / "rules" / "violation_rules.jsonl")]
    versions = [PenaltyRuleVersion.from_dict(d) for d in _read_jsonl(ROOT / "rules" / "penalty_rule_versions.jsonl")]
    point_rules = [LicensePointRule.from_dict(d) for d in _read_jsonl(ROOT / "rules" / "license_point_rules.jsonl")]

    validator = RuleValidator(base_dir=str(ROOT))
    results = validator.run_mutation_detection_suite(rules, versions, point_rules)
    assert len(results) == 12
    for mutation_name, detected in results.items():
        assert detected is True, f"Mutation not detected: {mutation_name}"
