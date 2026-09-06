"""Unit tests for ViTrafficLawBench v0.1 temporal diagnostic pairs and triplets."""

import json
from pathlib import Path
import pytest

from src.benchmark.vitrafficlaw.models import ViTrafficLawCase

ROOT = Path(__file__).resolve().parents[1]


def _load_temporal_cases():
    fpath = ROOT / "benchmark" / "vitrafficlaw" / "diagnostics" / "temporal_pairs.jsonl"
    assert fpath.exists(), "temporal_pairs.jsonl missing"
    return [ViTrafficLawCase.from_dict(json.loads(line)) for line in fpath.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_child_restraint_temporal_triplet_behavior():
    cases = {c.case_id: c for c in _load_temporal_cases()}

    # 1. Before 2026-01-01 -> Not yet effective -> no_violation
    c_2025 = cases.get("CASE_TEMP_CHILD_RESTRAINT_2025")
    assert c_2025 is not None
    assert c_2025.event_date == "2025-06-15"
    assert c_2025.expected.status == "no_violation"
    assert len(c_2025.expected.sanctions) == 0

    # 2. From 2026-01-01 under ND 168 -> fine 800k - 1tr, 0 points
    c_168 = cases.get("CASE_TEMP_CHILD_RESTRAINT_2026_ND168")
    assert c_168 is not None
    assert c_168.event_date == "2026-03-10"
    assert c_168.expected.status == "violation"
    assert c_168.expected.sanctions[0].fine.min == 800000
    assert c_168.expected.sanctions[0].fine.max == 1000000
    assert c_168.expected.sanctions[0].fine.warning_penalty is False
    assert c_168.expected.sanctions[0].license_points.deduct == 0

    # 3. From 2026-08-15 under ND 238 -> warning penalty, 0 points
    c_238 = cases.get("CASE_TEMP_CHILD_RESTRAINT_2026_ND238")
    assert c_238 is not None
    assert c_238.event_date == "2026-09-01"
    assert c_238.expected.status == "violation"
    assert c_238.expected.sanctions[0].fine.warning_penalty is True
    assert c_238.expected.sanctions[0].license_points.deduct == 0


def test_speed_temporal_invariance_pair():
    cases = {c.case_id: c for c in _load_temporal_cases()}
    c_2025 = cases.get("CASE_TEMP_SPEED_CAR_2025")
    c_2026 = cases.get("CASE_TEMP_SPEED_CAR_2026")

    assert c_2025 is not None and c_2026 is not None
    # Identical facts
    assert c_2025.structured_facts == c_2026.structured_facts
    # Different dates
    assert c_2025.event_date != c_2026.event_date
    # Identical outcomes (invariance)
    assert c_2025.expected.status == c_2026.expected.status
    assert c_2025.expected.sanctions[0].fine.min == c_2026.expected.sanctions[0].fine.min
    assert c_2025.expected.sanctions[0].license_points.deduct == c_2026.expected.sanctions[0].license_points.deduct
