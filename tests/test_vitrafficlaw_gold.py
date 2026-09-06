"""Unit tests for ViTrafficLawBench v0.1 gold layer integrity and anti-fabrication policies."""

import json
from pathlib import Path
import pytest

from src.benchmark.vitrafficlaw.models import ViTrafficLawCase
from src.benchmark.vitrafficlaw.validator import BenchmarkValidator

ROOT = Path(__file__).resolve().parents[1]


def test_source_derived_gold_integrity():
    gold_path = ROOT / "benchmark" / "vitrafficlaw" / "cases" / "source_derived_gold.jsonl"
    assert gold_path.exists(), "source_derived_gold.jsonl missing"

    gold_cases = [ViTrafficLawCase.from_dict(json.loads(line)) for line in gold_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(gold_cases) >= 40, f"Expected at least 40 source gold cases, found {len(gold_cases)}"
    assert all(c.case_origin == "source_derived_gold" for c in gold_cases)

    # Validate with BenchmarkValidator
    validator = BenchmarkValidator(base_dir=str(ROOT))
    report = validator.validate_cases(gold_cases)
    assert report["status"] == "PASS"
    assert report["errors_count"] == 0


def test_human_reviewed_gold_is_strictly_non_fabricated():
    human_path = ROOT / "benchmark" / "vitrafficlaw" / "cases" / "human_reviewed_gold.jsonl"
    assert human_path.exists(), "human_reviewed_gold.jsonl missing"

    content = human_path.read_text(encoding="utf-8").strip()
    # Must be 0 initially unless actual external review exists
    lines = [line for line in content.splitlines() if line.strip()]
    assert len(lines) == 0, f"human_reviewed_gold must be empty initially, found {len(lines)} cases"


def test_validator_detects_human_gold_fabrication():
    validator = BenchmarkValidator(base_dir=str(ROOT))

    # Construct fabricated case
    fake_case = ViTrafficLawCase(
        case_id="CASE_FABRICATED_001",
        case_origin="human_reviewed_gold",
        scenario="Trên đường có xe ô tô chạy 60 km/h trên đoạn đường giới hạn 50 km/h.",
        event_date="2025-05-10",
        structured_facts={"vehicle_speed": 60, "speed_limit": 50},
        derived_facts={"speed_excess": 10},
        expected=None,
    )
    # Set expected manually
    from src.benchmark.vitrafficlaw.models import ExpectedDecision
    fake_case.expected = ExpectedDecision(status="no_violation")
    fake_case.review.reviewer_ids = []  # Empty reviewer IDs!

    errs = validator.validate_case(fake_case)
    assert any("FABRICATION" in e for e in errs), "Validator failed to flag fabricated human gold!"
