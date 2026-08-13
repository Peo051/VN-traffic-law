from src.amendments.mapper import ROOT, read_jsonl
from src.benchmark.temporal_evaluator import evaluate_cases, run_boundary_sweep
from src.benchmark.temporal_metrics import compare_expected, mutation_detection_checks
from src.temporal.resolver import resolve_provision


def test_required_mutations_are_all_detected():
    assert all(mutation_detection_checks().values())


def test_wrong_version_and_hash_fail_even_when_status_matches():
    expected = {
        "status": "effective",
        "version_id": "P_V2",
        "effective_from": "2026-08-15",
        "effective_to": None,
        "text_sha256": "correct",
    }
    actual = {**expected, "version_id": "P_V1", "text_sha256": "wrong", "provenance_valid": True}
    checks = compare_expected(expected, actual)
    assert checks["status"]
    assert not checks["version_id"]
    assert not checks["text_sha256"]


def test_resolver_evaluation_is_order_independent():
    cases = read_jsonl(ROOT / "benchmark" / "temporal" / "temporal_cases.jsonl")
    versions = read_jsonl(ROOT / "temporal" / "provision_versions.jsonl")
    canonical = read_jsonl(ROOT / "normalized" / "legal_provisions.jsonl")
    resolver_cases = [row for row in cases if row["evaluation_mode"] == "resolver"][:40]

    def run(rows):
        return {
            row["case_id"]: resolve_provision(
                row["provision_id"], row["query_date"], versions, canonical
            )
            for row in rows
        }

    assert run(resolver_cases) == run(reversed(resolver_cases))


def test_full_boundary_sweep_has_no_failures_or_gaps():
    sweep = run_boundary_sweep()
    assert sweep["transitions_checked"] > 0
    assert sweep["failures"] == 0
    assert sweep["interval_gaps"] == 0
