"""Phase 7.1 semantic label and report reconciliation checks."""

import json
from pathlib import Path

from src.benchmark.vitrafficlaw.models import ViTrafficLawCase
from src.benchmark.vitrafficlaw.validator import BenchmarkValidator


ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "benchmark" / "vitrafficlaw" / "cases"


def _load(name):
    path = CASES / name
    return [ViTrafficLawCase.from_dict(json.loads(line)) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_speed_tier_point_contract_is_exact():
    report = json.loads((ROOT / "metadata" / "vitrafficlaw_benchmark_report.json").read_text(encoding="utf-8"))
    assert report["speed_point_audit"]["status"] == "PASS"
    assert not report["speed_point_audit"]["mismatches"]
    assert report["speed_point_audit"]["expected_points"] == {
        "car": {"T1": 0, "T2": 2, "T3": 4, "T4": 6},
        "motorcycle": {"T1": 0, "T2": 0, "T3": 4},
    }


def test_child_citation_and_temporal_source_gold_contract():
    report = json.loads((ROOT / "metadata" / "vitrafficlaw_benchmark_report.json").read_text(encoding="utf-8"))
    assert report["child_restraint_audit"]["status"] == "PASS"
    assert report["child_restraint_audit"]["effective_date"] == "2026-08-15"
    assert report["source_gold_audit"]["status"] == "PASS"
    assert report["source_gold_audit"]["total"] == 74


def test_pedestrian_actor_is_separate_from_vehicle():
    cases = _load("generated_candidates.jsonl") + _load("source_derived_gold.jsonl")
    pedestrian = [c for c in cases if "VIO_PEDESTRIAN_CROSSING_NONCOMPLIANCE" in c.expected.violation_ids or "pedestrian_crossing_noncompliance" in str(c.structured_facts.get("concept_hint", ""))]
    assert pedestrian
    assert all(c.structured_facts.get("actor_type") == "pedestrian" for c in pedestrian)
    assert all(c.structured_facts.get("vehicle_type") in (None, "not_applicable", "no_primary_vehicle") for c in pedestrian)


def test_report_arithmetic_and_readiness_contract():
    report = json.loads((ROOT / "metadata" / "vitrafficlaw_benchmark_report.json").read_text(encoding="utf-8"))
    assert report["audit_status"] == "PASS"
    assert report["arithmetic_reconciliation"]["status"] == "PASS"
    assert report["readiness"]["AUDIT_OVERRIDE"] is False
    assert report["readiness"]["FINAL_BENCHMARK_FROZEN"] is False
    assert report["stale_legal_reference_scan"]["findings"] == []


def test_required_mutations_are_detected():
    validator = BenchmarkValidator(base_dir=str(ROOT))
    cases = _load("generated_candidates.jsonl") + _load("source_derived_gold.jsonl")
    report = json.loads((ROOT / "metadata" / "vitrafficlaw_benchmark_report.json").read_text(encoding="utf-8"))
    results = validator.run_mutation_detection_suite(cases, report)
    assert all(results.values()), results
