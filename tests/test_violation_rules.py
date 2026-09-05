"""Unit and integration tests for ViTrafficLaw Sanction Rules."""

import json
from pathlib import Path
import pytest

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
