"""Focused regression tests for the Phase 7.3b scenario rebuild.

These tests exercise the fail-closed renderer and the semantic audit boundary
without depending on a particular generated case ID.  The benchmark fixture
test at the bottom additionally checks that the checked-in Layer A artifact is
fully rendered for every ontology concept.
"""

import json
from pathlib import Path

import pytest

from src.benchmark.vitrafficlaw.generation_repair import _defaults
from src.benchmark.vitrafficlaw.human_review.semantic_completeness import audit_case
from src.benchmark.vitrafficlaw.scenario_templates import (
    ScenarioRendererUnavailable,
    _REQUIRED_FIELDS_BY_CONCEPT,
    render_scenario_for_concepts,
)


ROOT = Path(__file__).resolve().parents[1]


def _case(
    *,
    case_id: str,
    scenario: str,
    facts: dict,
    status: str,
    violation_ids: list[str] | None = None,
    tags: list[str] | None = None,
    generation: dict | None = None,
) -> dict:
    return {
        "case_id": case_id,
        "benchmark_version": "0.2-candidate",
        "case_origin": "generated_candidate",
        "scenario": scenario,
        "event_date": "2025-05-01",
        "structured_facts": facts,
        "expected": {
            "status": status,
            "violation_ids": violation_ids or [],
            "missing_facts": [],
        },
        "diagnostic_tags": tags or [],
        "generation": generation or {},
    }


def _complete_facts(concept: str, positive: bool) -> dict:
    facts = {"actor_type": "driver", "vehicle_type": "car"}
    facts.update(_defaults(concept, facts, positive))
    # The alcohol renderer selects one of these conditional material fields.
    if concept == "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION":
        facts.update(
            {
                "measurement_available": True,
                "alcohol_measurement_type": "breath",
                "breath_alcohol_mg_per_l": 0.4 if positive else 0.0,
            }
        )
    return facts


def test_renderer_fails_closed_for_unknown_or_incomplete_concepts():
    with pytest.raises(ScenarioRendererUnavailable, match="SCENARIO_RENDERER_UNAVAILABLE"):
        render_scenario_for_concepts(
            ["VIO_NOT_IN_ONTOLOGY"],
            "general",
            0,
            {"actor_type": "driver", "vehicle_type": "car"},
            "2025-05-01",
        )

    with pytest.raises(ScenarioRendererUnavailable, match="SCENARIO_RENDERER_UNAVAILABLE"):
        render_scenario_for_concepts(
            ["VIO_SPEED_EXCEED_LIMIT"],
            "speed",
            0,
            {"actor_type": "driver", "vehicle_type": "car", "speed_limit": 50},
            "2025-05-01",
            "positive",
        )


@pytest.mark.parametrize(
    ("concept", "missing_field"),
    [
        ("VIO_CHILD_RESTRAINT_NONCOMPLIANCE", "child_restraint_used"),
        ("VIO_SPEED_EXCEED_LIMIT", "measured_speed"),
        ("VIO_DRIVE_WITHOUT_REQUIRED_LICENSE", "driver_license_present"),
    ],
)
def test_semantic_audit_rejects_positive_cases_with_missing_material_facts(concept, missing_field):
    facts = _complete_facts(concept, positive=True)
    facts.pop(missing_field, None)
    if missing_field == "measured_speed":
        # The legacy fixture exposes both names; remove both aliases so the
        # mutation really is missing the numeric speed observation.
        facts.pop("vehicle_speed", None)
    result = audit_case(
        _case(
            case_id=f"MUTATION_{concept}",
            scenario="Biên bản ghi nhận một tình huống giao thông.",
            facts=facts,
            status="violation",
            violation_ids=[concept],
        )
    )
    assert result["classification"] == "GENERATION_DEFECT"
    assert missing_field in result["missing_structured_required_facts"]


def test_semantic_audit_rejects_negative_generic_authority_text():
    facts = _complete_facts("VIO_SPEED_EXCEED_LIMIT", positive=False)
    result = audit_case(
        _case(
            case_id="MUTATION_GENERIC_NEGATIVE",
            scenario="Cơ quan chức năng kiểm tra phương tiện và ghi nhận các thông số vận hành.",
            facts={**facts, "concept_hint": "speed"},
            status="no_violation",
        )
    )
    assert result["generic_fallback_detected"] is True
    assert result["classification"] == "GENERATION_DEFECT"


def test_semantic_audit_distinguishes_explicit_intentional_omission():
    facts = {"actor_type": "driver", "vehicle_type": "car", "speed_limit": 50}
    result = audit_case(
        _case(
            case_id="MUTATION_INTENTIONAL_MISSING",
            scenario=(
                "Ngày 2025-05-01, người điều khiển xe ô tô được kiểm tra; "
                "hồ sơ xác nhận tốc độ tối đa cho phép 50 km/h; "
                "chưa xác định tốc độ đo được nên chưa đủ dữ kiện kết luận."
            ),
            facts={**facts, "concept_hint": "speed"},
            status="insufficient_facts",
            tags=["missing_fact_case"],
            generation={"omitted_material_fact_keys": ["measured_speed"]},
        )
    )
    assert result["classification"] == "INTENTIONAL_INSUFFICIENT_FACTS"


def test_semantic_audit_rejects_unlabelled_insufficient_generic_case():
    facts = {"actor_type": "driver", "vehicle_type": "car", "concept_hint": "speed"}
    result = audit_case(
        _case(
            case_id="MUTATION_UNLABELLED_INSUFFICIENT",
            scenario="Cơ quan chức năng ghi nhận một phương tiện đang lưu thông.",
            facts=facts,
            status="insufficient_facts",
        )
    )
    assert result["classification"] == "GENERATION_DEFECT"


def test_multi_concept_resolution_is_open_world_and_not_hint_only():
    first = "VIO_WRONG_LANE"
    second = "VIO_WRONG_DIRECTION"
    facts = {"actor_type": "driver", "vehicle_type": "car"}
    facts.update(_complete_facts(first, positive=True))
    facts.update(_complete_facts(second, positive=True))
    scenario, _, _ = render_scenario_for_concepts(
        [first, second], "multi", 2, facts, "2025-05-01", "positive"
    )
    result = audit_case(
        _case(
            case_id="MUTATION_MULTI_OPEN_WORLD",
            scenario=scenario,
            facts={**facts, "concept_hint": "wrong_lane"},
            status="multiple_violations",
            violation_ids=[first, second],
        )
    )
    assert result["target_concepts"] == [first, second]
    assert result["classification"] == "VALID_POSITIVE"


def test_all_ontology_concepts_have_valid_positive_and_negative_renderings():
    for concept in _REQUIRED_FIELDS_BY_CONCEPT:
        for positive, expected_status, expected_classification in (
            (True, "violation", "VALID_POSITIVE"),
            (False, "no_violation", "VALID_NEGATIVE"),
        ):
            facts = _complete_facts(concept, positive)
            scenario, _, _ = render_scenario_for_concepts(
                [concept], "test", 0, facts, "2025-05-01", "positive" if positive else "negative"
            )
            result = audit_case(
                _case(
                    case_id=f"SYNTHETIC_{concept}_{positive}",
                    scenario=scenario,
                    facts=facts,
                    status=expected_status,
                    violation_ids=[concept],
                )
            )
            assert result["classification"] == expected_classification, (concept, result)
            assert result["generic_fallback_detected"] is False
            assert result["template_placeholder_residue"] is False


def test_checked_in_generated_layer_has_renderer_metadata_and_no_generation_defects():
    path = ROOT / "benchmark" / "vitrafficlaw" / "cases" / "generated_candidates.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert rows
    assert all(row["generation"]["scenario_quality_status"] in {"valid_positive", "valid_negative", "intentional_insufficient"} for row in rows)
    assert all(row["generation"]["scenario_renderer_id"] == "vitrafficlaw.concept_renderer" for row in rows)
    assert all(row["generation"]["renderer_version"] == "0.2.0" for row in rows)
    assert all("Biến thể dữ liệu hiện trường" not in row["scenario"] for row in rows)
    assert all("ghi nhận các thông số vận hành" not in row["scenario"] for row in rows)
