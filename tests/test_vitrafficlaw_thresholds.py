"""Unit tests for ViTrafficLawBench v0.1 numeric threshold diagnostic pairs."""

import json
from pathlib import Path
import pytest

from src.benchmark.vitrafficlaw.models import ViTrafficLawCase

ROOT = Path(__file__).resolve().parents[1]


def _load_threshold_cases():
    fpath = ROOT / "benchmark" / "vitrafficlaw" / "diagnostics" / "threshold_pairs.jsonl"
    assert fpath.exists(), "threshold_pairs.jsonl missing"
    return {c.case_id: c for c in [ViTrafficLawCase.from_dict(json.loads(line)) for line in fpath.read_text(encoding="utf-8").splitlines() if line.strip()]}


def test_car_speed_boundary_cases():
    cases = _load_threshold_cases()

    # 4.999 vs 5.0
    c_4_9 = cases["CASE_THRESH_CAR_SPEED_4_999"]
    assert c_4_9.expected.status == "no_violation"
    c_5_0 = cases["CASE_THRESH_CAR_SPEED_5_0"]
    assert c_5_0.expected.status == "violation"
    assert c_5_0.expected.sanctions[0].fine.min == 800000
    assert c_5_0.expected.sanctions[0].license_points.deduct == 0

    # 9.999 vs 10.0
    c_9_9 = cases["CASE_THRESH_CAR_SPEED_9_999"]
    assert c_9_9.expected.sanctions[0].fine.min == 800000
    assert c_9_9.expected.sanctions[0].license_points.deduct == 0
    c_10_0 = cases["CASE_THRESH_CAR_SPEED_10_0"]
    assert c_10_0.expected.sanctions[0].fine.min == 4000000
    assert c_10_0.expected.sanctions[0].license_points.deduct == 2

    # 20.0 vs 20.001
    c_20_0 = cases["CASE_THRESH_CAR_SPEED_20_0"]
    assert c_20_0.expected.sanctions[0].fine.min == 4000000
    assert c_20_0.expected.sanctions[0].license_points.deduct == 2
    c_20_001 = cases["CASE_THRESH_CAR_SPEED_20_001"]
    assert c_20_001.expected.sanctions[0].fine.min == 6000000
    assert c_20_001.expected.sanctions[0].license_points.deduct == 4

    # 35.0 vs 35.001
    c_35_0 = cases["CASE_THRESH_CAR_SPEED_35_0"]
    assert c_35_0.expected.sanctions[0].fine.min == 6000000
    assert c_35_0.expected.sanctions[0].license_points.deduct == 4
    c_35_001 = cases["CASE_THRESH_CAR_SPEED_35_001"]
    assert c_35_001.expected.sanctions[0].fine.min == 12000000
    assert c_35_001.expected.sanctions[0].license_points.deduct == 6


def test_motorcycle_speed_boundary_zero_points_tier2():
    cases = _load_threshold_cases()

    c_moto_10 = cases["CASE_THRESH_MOTO_SPEED_10_0"]
    assert c_moto_10.expected.status == "violation"
    assert c_moto_10.expected.sanctions[0].fine.min == 800000
    assert c_moto_10.expected.sanctions[0].fine.max == 1000000
    # Crucial statutory requirement: Moto Tier 2 has 0 points deducted!
    assert c_moto_10.expected.sanctions[0].license_points.deduct == 0

    c_moto_20 = cases["CASE_THRESH_MOTO_SPEED_20_0"]
    assert c_moto_20.expected.sanctions[0].license_points.deduct == 0

    c_moto_20_001 = cases["CASE_THRESH_MOTO_SPEED_20_001"]
    assert c_moto_20_001.expected.sanctions[0].license_points.deduct == 4


def test_alcohol_tier3_ten_points():
    cases = _load_threshold_cases()

    c_alc_0_40 = cases["CASE_THRESH_ALCOHOL_BREATH_0_40"]
    assert c_alc_0_40.expected.sanctions[0].license_points.deduct == 4

    c_alc_0_401 = cases["CASE_THRESH_ALCOHOL_BREATH_0_401"]
    # Crucial: Car alcohol Tier 3 has 10 points (statutory Art 6 Cl 16 Pt d)
    assert c_alc_0_401.expected.sanctions[0].license_points.deduct == 10
