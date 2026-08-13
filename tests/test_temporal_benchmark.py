from src.benchmark.temporal_case_builder import build_cases
from src.benchmark.temporal_validator import validate_benchmark


def test_benchmark_generation_is_deterministic_and_source_backed():
    first_cases, first_expected, first_stats = build_cases()
    second_cases, second_expected, second_stats = build_cases()
    assert first_cases == second_cases
    assert first_expected == second_expected
    assert first_stats == second_stats
    assert 150 <= len(first_cases) <= 300
    assert all(row["oracle"]["resolver_used"] is False for row in first_expected)


def test_mandatory_temporal_cases_are_present():
    cases, _, stats = build_cases()
    provision_ids = {row["provision_id"] for row in cases}
    assert "ND_168_2024_ART_3_CL_3_PT_L" in provision_ids
    assert "ND_168_2024_ART_6_CL_1A" in provision_ids
    assert "LAW_35_2024_ART_42_CL_2_PT_A" in provision_ids
    assert "LAW_36_2024_ART_10_CL_3" in provision_ids
    assert "LAW_118_2025_ART_7_CL_20_PT_A" in provision_ids
    assert stats["multiple_version_history_available"] is False


def test_generated_benchmark_validates_without_review_errors():
    result = validate_benchmark()
    assert result["status"] == "PASS", result["errors"]
    assert result["review_errors"] == 0
