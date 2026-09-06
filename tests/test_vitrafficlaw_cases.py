"""Unit tests for ViTrafficLawBench v0.1 case integrity and schema compliance."""

import json
from pathlib import Path
import pytest

from src.benchmark.vitrafficlaw.models import ViTrafficLawCase
from src.benchmark.vitrafficlaw.validator import BenchmarkValidator

ROOT = Path(__file__).resolve().parents[1]


def _load_all_cases():
    cases_dir = ROOT / "benchmark" / "vitrafficlaw" / "cases"
    all_cases = []
    for fname in ["generated_candidates.jsonl", "source_derived_gold.jsonl", "human_reviewed_gold.jsonl"]:
        fpath = cases_dir / fname
        if fpath.exists():
            for line in fpath.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    all_cases.append(ViTrafficLawCase.from_dict(json.loads(line)))
    return all_cases


def test_cases_exist_and_volume_range():
    cases = _load_all_cases()
    assert len(cases) >= 600, f"Benchmark case volume ({len(cases)}) below expected target."


def test_unique_case_ids():
    cases = _load_all_cases()
    ids = [c.case_id for c in cases]
    assert len(ids) == len(set(ids)), "Duplicate case_id found in benchmark!"


def test_no_label_leakage_in_scenarios():
    cases = _load_all_cases()
    forbidden = ["VIO_", "RULE_", "ND_168_", "ND_238_", "LAW_36_", "CASE_"]
    for c in cases:
        for term in forbidden:
            assert term not in c.scenario, f"Label leakage '{term}' in case {c.case_id}: {c.scenario}"


def test_no_unresolved_placeholders_in_scenarios():
    cases = _load_all_cases()
    for c in cases:
        assert "{" not in c.scenario and "}" not in c.scenario, f"Unresolved placeholder in {c.case_id}: {c.scenario}"


def test_full_benchmark_validation_passes():
    cases = _load_all_cases()
    validator = BenchmarkValidator(base_dir=str(ROOT))
    report = validator.validate_cases(cases)
    assert report["status"] == "PASS", f"Validation failed with {report['errors_count']} errors: {report['errors'][:5]}"
    assert report["errors_count"] == 0
