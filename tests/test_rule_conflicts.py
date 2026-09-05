"""Tests for conflict detection: temporal overlaps, condition overlaps, and numerical gaps."""

import json
from pathlib import Path
import pytest

from src.rules.models import ViolationRule, PenaltyRuleVersion, LicensePointRule
from src.rules.conflict_detector import ConflictDetector

ROOT = Path(__file__).resolve().parents[1]


def _read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


@pytest.fixture
def base_kb():
    rules = [ViolationRule.from_dict(d) for d in _read_jsonl(ROOT / "rules" / "violation_rules.jsonl")]
    versions = [PenaltyRuleVersion.from_dict(d) for d in _read_jsonl(ROOT / "rules" / "penalty_rule_versions.jsonl")]
    point_rules = [LicensePointRule.from_dict(d) for d in _read_jsonl(ROOT / "rules" / "license_point_rules.jsonl")]
    return rules, versions, point_rules


def test_production_kb_has_zero_conflict_errors(base_kb):
    rules, versions, point_rules = base_kb
    detector = ConflictDetector(rules, versions, point_rules)
    issues = detector.detect_all()
    errors = [i for i in issues if i.severity == "ERROR"]
    assert len(errors) == 0, [e.description for e in errors]


def test_synthetic_temporal_overlap_detected(base_kb):
    rules, versions, point_rules = base_kb
    # Clone a version with overlapping interval
    v_orig = versions[0]
    v_clash = PenaltyRuleVersion(
        rule_version_id=f"{v_orig.rule_id}_V99",
        rule_id=v_orig.rule_id,
        violation_id=v_orig.violation_id,
        version_number=99,
        name_vi="Clashing Version",
        actor_scope=v_orig.actor_scope,
        vehicle_scope=v_orig.vehicle_scope,
        conditions=v_orig.conditions,
        sanction=v_orig.sanction,
        effective_from=v_orig.effective_from,
        effective_to=v_orig.effective_to,
        legal_basis=v_orig.legal_basis,
        provenance=v_orig.provenance,
    )
    detector = ConflictDetector(rules, versions + [v_clash], point_rules)
    overlaps = detector.detect_temporal_overlaps_in_versions()
    assert len(overlaps) >= 1
    assert any(v_orig.rule_id in o.rule_ids for o in overlaps)


def test_synthetic_condition_overlap_detected(base_kb):
    rules, versions, point_rules = base_kb
    # Create two versions with overlapping numeric ranges in the same scope and interval
    v1 = PenaltyRuleVersion(
        rule_version_id="RULE_SYN_01_V1",
        rule_id="RULE_SYN_01",
        violation_id="VIO_SPEED_EXCEED_LIMIT",
        version_number=1,
        name_vi="Overlap 1",
        actor_scope=["driver"],
        vehicle_scope=["car"],
        conditions={"fact": "speed_excess", "operator": "between", "value": [5, 15]},
        sanction=versions[0].sanction,
        effective_from="2025-01-01",
        effective_to=None,
        legal_basis=versions[0].legal_basis,
        provenance=versions[0].provenance,
    )
    v2 = PenaltyRuleVersion(
        rule_version_id="RULE_SYN_02_V1",
        rule_id="RULE_SYN_02",
        violation_id="VIO_SPEED_EXCEED_LIMIT",
        version_number=1,
        name_vi="Overlap 2",
        actor_scope=["driver"],
        vehicle_scope=["car"],
        conditions={"fact": "speed_excess", "operator": "between", "value": [10, 20]},
        sanction=versions[0].sanction,
        effective_from="2025-01-01",
        effective_to=None,
        legal_basis=versions[0].legal_basis,
        provenance=versions[0].provenance,
    )
    detector = ConflictDetector(rules, [v1, v2], point_rules)
    cond_overlaps = detector.detect_condition_overlaps_in_same_scope()
    assert len(cond_overlaps) >= 1
    assert cond_overlaps[0].conflict_type == "CONDITION_OVERLAP"


def test_synthetic_gap_detected(base_kb):
    rules, versions, point_rules = base_kb
    # Range 5..10 and 12..20 leaves gap [10..12]
    v1 = PenaltyRuleVersion(
        rule_version_id="RULE_GAP_01_V1",
        rule_id="RULE_GAP_01",
        violation_id="VIO_SPEED_EXCEED_LIMIT",
        version_number=1,
        name_vi="Gap Low",
        actor_scope=["driver"],
        vehicle_scope=["car"],
        conditions={"fact": "speed_excess", "operator": "between", "value": [5, 10]},
        sanction=versions[0].sanction,
        effective_from="2025-01-01",
        effective_to=None,
        legal_basis=versions[0].legal_basis,
        provenance=versions[0].provenance,
    )
    v2 = PenaltyRuleVersion(
        rule_version_id="RULE_GAP_02_V1",
        rule_id="RULE_GAP_02",
        violation_id="VIO_SPEED_EXCEED_LIMIT",
        version_number=1,
        name_vi="Gap High",
        actor_scope=["driver"],
        vehicle_scope=["car"],
        conditions={"fact": "speed_excess", "operator": "between", "value": [12, 20]},
        sanction=versions[0].sanction,
        effective_from="2025-01-01",
        effective_to=None,
        legal_basis=versions[0].legal_basis,
        provenance=versions[0].provenance,
    )
    detector = ConflictDetector(rules, [v1, v2], point_rules)
    gaps = detector.detect_numerical_gaps()
    assert len(gaps) >= 1
    assert gaps[0].conflict_type == "NUMERICAL_GAP"
