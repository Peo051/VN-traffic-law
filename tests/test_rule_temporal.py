"""Tests for temporal validity and ND 238/2026 boundary transition mechanics."""

from pathlib import Path
import pytest

from src.rules.rule_resolver import RuleResolver
from src.rules.models import EvaluationStatus

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def resolver():
    return RuleResolver.from_directory(str(ROOT / "rules"))


def test_date_before_decree_inoperative(resolver):
    # ND 168 takes effect on 2025-01-01
    res = resolver.resolve(
        violation_id="VIO_SPEED_EXCEED_LIMIT",
        on_date="2024-12-31",
        facts={"speed_excess": 15},
        actor="driver",
        vehicle="car",
    )
    assert len(res) > 0
    # None of the versions are active before 2025-01-01
    assert all(r.status == EvaluationStatus.NOT_APPLICABLE for r in res)


def test_child_restraint_temporal_switch_nd238(resolver):
    facts = {
        "child_age": 7,
        "child_height": 1.2,
        "child_restraint_used": False,
    }

    # Day before ND 238 (2026-08-14): V1 applies (fine 800k-1M)
    res_before = resolver.resolve(
        violation_id="VIO_CHILD_RESTRAINT_NONCOMPLIANCE",
        on_date="2026-08-14",
        facts=facts,
        actor="driver",
        vehicle="car",
    )
    matched_before = [r for r in res_before if r.status == EvaluationStatus.MATCHED]
    assert len(matched_before) >= 1
    v1_match = matched_before[0]
    assert v1_match.version_id == "RULE_CHILD_RESTRAINT_CAR_RESTRAINT_V1"
    assert v1_match.sanction.fine.applicable is True
    assert v1_match.sanction.fine.min == 800000
    assert v1_match.sanction.fine.max == 1000000
    assert v1_match.sanction.fine.warning_penalty is False

    # Effective date of ND 238 (2026-08-15): V2 applies (warning penalty)
    res_on = resolver.resolve(
        violation_id="VIO_CHILD_RESTRAINT_NONCOMPLIANCE",
        on_date="2026-08-15",
        facts=facts,
        actor="driver",
        vehicle="car",
    )
    matched_on = [r for r in res_on if r.status == EvaluationStatus.MATCHED]
    assert len(matched_on) >= 1
    v2_match = matched_on[0]
    assert v2_match.version_id == "RULE_CHILD_RESTRAINT_CAR_RESTRAINT_V2"
    assert v2_match.sanction.fine.warning_penalty is True
    assert v2_match.legal_basis.document_id == "ND_238_2026"

    # Day after ND 238 (2026-08-16): V2 continues to apply
    res_after = resolver.resolve(
        violation_id="VIO_CHILD_RESTRAINT_NONCOMPLIANCE",
        on_date="2026-08-16",
        facts=facts,
        actor="driver",
        vehicle="car",
    )
    matched_after = [r for r in res_after if r.status == EvaluationStatus.MATCHED]
    assert len(matched_after) >= 1
    assert matched_after[0].version_id == "RULE_CHILD_RESTRAINT_CAR_RESTRAINT_V2"


def test_child_front_seat_temporal_switch(resolver):
    facts = {
        "child_age": 7,
        "child_height": 1.2,
        "child_seated_front_row": True,
    }

    # Before 2026-08-15: V1 applies (ND 168)
    res_before = resolver.resolve(
        violation_id="VIO_CHILD_RESTRAINT_NONCOMPLIANCE",
        on_date="2026-08-14",
        facts=facts,
        actor="driver",
        vehicle="car",
    )
    matched_before = [r for r in res_before if r.status == EvaluationStatus.MATCHED]
    assert len(matched_before) >= 1
    v1_front = [r for r in matched_before if "FRONT_SEAT" in r.rule_id][0]
    assert v1_front.version_id == "RULE_CHILD_RESTRAINT_CAR_FRONT_SEAT_V1"
    assert v1_front.legal_basis.document_id == "ND_168_2024"

    # On or after 2026-08-15: V2 applies (ND 238)
    res_after = resolver.resolve(
        violation_id="VIO_CHILD_RESTRAINT_NONCOMPLIANCE",
        on_date="2026-08-15",
        facts=facts,
        actor="driver",
        vehicle="car",
    )
    matched_after = [r for r in res_after if r.status == EvaluationStatus.MATCHED]
    assert len(matched_after) >= 1
    v2_front = [r for r in matched_after if "FRONT_SEAT" in r.rule_id][0]
    assert v2_front.version_id == "RULE_CHILD_RESTRAINT_CAR_FRONT_SEAT_V2"
    assert v2_front.legal_basis.document_id == "ND_238_2026"
