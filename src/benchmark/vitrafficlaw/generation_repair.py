"""Deterministic Phase 7.3b repair for generated ViTrafficLaw scenarios.

The original candidate builder assigned a useful *family* and a concept hint,
but most concepts were left with only actor/vehicle facts.  This module is the
single post-generation boundary that materialises the ontology facts, renders
all generated cases through the concept-aware renderer, and records the
quality/provenance trace used by the semantic audit.

Source-Derived Gold is deliberately not handled here.  It is an independent,
protected layer and must remain byte-for-byte unchanged during a rebuild.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable, Mapping

from .models import ViTrafficLawCase
from .scenario_templates import (
    ScenarioRendererUnavailable,
    _REQUIRED_FIELDS_BY_CONCEPT,
    canonical_concept,
    render_scenario_for_concepts,
)


RENDERER_ID = "vitrafficlaw.concept_renderer"
RENDERER_VERSION = "0.2.0"
CHILD_RESTRAINT_EFFECTIVE_FROM = "2026-01-01"

ROOT = Path(__file__).resolve().parents[3]


def _load_concept_families() -> dict[str, str]:
    path = ROOT / "ontology" / "violation_concepts.jsonl"
    result: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            result[row["violation_id"]] = row.get("family", "general")
    return result


CONCEPT_FAMILIES = _load_concept_families()


def _unique(values: Iterable[str]) -> list[str]:
    result: list[str] = []
    for value in values:
        if value and value not in result:
            result.append(value)
    return result


def _lookup(facts: Mapping[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in facts and facts[key] is not None:
            return facts[key]
    return None


def _set_aliases(facts: dict[str, Any], canonical: str, *aliases: str) -> None:
    value = _lookup(facts, canonical, *aliases)
    if value is None:
        return
    facts.setdefault(canonical, value)
    for alias in aliases:
        facts.setdefault(alias, value)


def _concepts_for_case(case: ViTrafficLawCase) -> list[str]:
    """Resolve concepts from facts and generation metadata only.

    Expected decisions are intentionally not consulted here: they are outputs
    of the benchmark decision layer, while structured facts and diagnostic
    hints are the renderer's inputs.  This prevents a post-render label from
    being used to manufacture a supporting fact.
    """

    concepts: list[str] = []
    hint = case.structured_facts.get("concept_hint")
    resolved_hint = canonical_concept(hint)
    if resolved_hint:
        concepts.append(resolved_hint)

    case_id = case.case_id.casefold()
    tags = " ".join(case.diagnostic_tags).casefold()
    token_text = f"{case_id} {tags}"
    token_map = (
        ("child", "VIO_CHILD_RESTRAINT_NONCOMPLIANCE"),
        ("alcohol", "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION"),
        ("substance", "VIO_DRIVE_WITH_PROHIBITED_SUBSTANCE"),
        ("speed", "VIO_SPEED_EXCEED_LIMIT"),
        ("wrong_lane", "VIO_WRONG_LANE"),
        ("wrong_direction", "VIO_WRONG_DIRECTION"),
        ("stopping", "VIO_ILLEGAL_STOPPING"),
        ("parking", "VIO_ILLEGAL_PARKING"),
        ("no_license", "VIO_DRIVE_WITHOUT_REQUIRED_LICENSE"),
        ("invalid_license", "VIO_DRIVE_WITH_INVALID_LICENSE"),
        ("wrong_class", "VIO_DRIVE_WITH_WRONG_LICENSE_CLASS"),
    )
    for concept in _REQUIRED_FIELDS_BY_CONCEPT:
        token = concept.removeprefix("VIO_").casefold()
        if token in token_text:
            concepts.append(concept)
    # Only explicit diagnostic tags may contribute short aliases.  Family
    # names such as ``family_speed`` and compound case IDs contain incidental
    # words that must not add a second concept to a single-concept case.
    explicit_tags = {
        tag.casefold()
        for tag in case.diagnostic_tags
        if not tag.startswith(("family_", "vehicle_", "status_"))
    }
    for token, concept in token_map:
        if token in explicit_tags:
            concepts.append(concept)

    facts = case.structured_facts
    fact_concepts = (
        (("child_age", "child_height", "child_restraint_used", "child_seated_front_row"), "VIO_CHILD_RESTRAINT_NONCOMPLIANCE"),
        (("measurement_type", "alcohol_measurement_type", "breath_alcohol_mg_per_l", "blood_alcohol_mg_per_100ml"), "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION"),
        (("substance_detected", "prohibited_substance_detected"), "VIO_DRIVE_WITH_PROHIBITED_SUBSTANCE"),
        (("vehicle_speed", "measured_speed", "speed_limit"), "VIO_SPEED_EXCEED_LIMIT"),
        (("phone_used_while_driving", "device_in_use", "hand_held"), "VIO_PHONE_USE_WHILE_DRIVING"),
        (("traffic_signal_state", "passed_stop_line_on_red"), "VIO_TRAFFIC_SIGNAL_NONCOMPLIANCE"),
        (("helmet_worn", "helmet_fastened", "helmet_standard_compliant"), "VIO_MOTORCYCLE_HELMET_NONCOMPLIANCE"),
        (("current_lane", "allowed_lane", "lane_current", "lane_allowed"), "VIO_WRONG_LANE"),
        (("travel_direction", "allowed_direction"), "VIO_WRONG_DIRECTION"),
        (("seatbelt_used", "driver_seatbelt_fastened", "seatbelt_available"), "VIO_SEATBELT_NONCOMPLIANCE"),
        (("parking_permitted",), "VIO_ILLEGAL_PARKING"),
        (("stopping_permitted",), "VIO_ILLEGAL_STOPPING"),
    )
    if not resolved_hint:
        for fields, concept in fact_concepts:
            if any(field in facts for field in fields):
                concepts.append(concept)

        # These legacy discriminators encode a choice between two concepts;
        # their boolean value, rather than mere field presence, is material.
        if "is_wrong_direction" in facts:
            concepts.append("VIO_WRONG_DIRECTION" if facts["is_wrong_direction"] else "VIO_WRONG_LANE")
        if "is_wrong_lane" in facts:
            concepts.append("VIO_WRONG_LANE")
        if "is_parking" in facts:
            concepts.append("VIO_ILLEGAL_PARKING" if facts["is_parking"] else "VIO_ILLEGAL_STOPPING")

    if "document_issue" in facts:
        issue_map = {
            "no_license": "VIO_DRIVE_WITHOUT_REQUIRED_LICENSE",
            "invalid_license": "VIO_DRIVE_WITH_INVALID_LICENSE",
            "wrong_class": "VIO_DRIVE_WITH_WRONG_LICENSE_CLASS",
        }
        if facts["document_issue"] in issue_map:
            concepts.append(issue_map[facts["document_issue"]])

    # Multi-violation case IDs carry an explicit, human-readable concept
    # order (for example ``SPEED_AND_PHONE``).  Use that input-side order as
    # the stable tie-breaker rather than the order in which facts happened to
    # be discovered.  The repair step adds canonical aliases later, so a
    # fact-discovery order would otherwise change between the pre-repair and
    # post-repair representations and make the renderer trace non-repeatable.
    unique = _unique(concepts)
    case_text = case.case_id.casefold()
    aliases = {
        "VIO_CHILD_RESTRAINT_NONCOMPLIANCE": ("child", "restraint"),
        "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION": ("alcohol",),
        "VIO_DRIVE_WITH_PROHIBITED_SUBSTANCE": ("substance",),
        "VIO_SPEED_EXCEED_LIMIT": ("speed",),
        "VIO_PHONE_USE_WHILE_DRIVING": ("phone",),
        "VIO_TRAFFIC_SIGNAL_NONCOMPLIANCE": ("signal",),
        "VIO_MOTORCYCLE_HELMET_NONCOMPLIANCE": ("helmet",),
        "VIO_WRONG_LANE": ("wrong_lane", "lane"),
        "VIO_WRONG_DIRECTION": ("wrong_direction", "direction"),
        "VIO_SEATBELT_NONCOMPLIANCE": ("seatbelt", "belt"),
        "VIO_ILLEGAL_PARKING": ("parking",),
        "VIO_ILLEGAL_STOPPING": ("stopping",),
    }
    positions = {
        concept: min(
            (case_text.find(alias) for alias in aliases.get(concept, ()) if case_text.find(alias) >= 0),
            default=len(case_text) + index,
        )
        for index, concept in enumerate(unique)
    }
    return sorted(unique, key=lambda concept: (positions[concept], unique.index(concept)))


def _normalise_legacy_facts(facts: dict[str, Any], concepts: list[str]) -> None:
    """Preserve legacy keys while exposing canonical ontology keys."""

    for canonical, aliases in (
        ("measured_speed", ("vehicle_speed",)),
        ("vehicle_speed", ("measured_speed",)),
        ("alcohol_measurement_type", ("measurement_type",)),
        ("measurement_type", ("alcohol_measurement_type",)),
        ("prohibited_substance_detected", ("substance_detected",)),
        ("substance_detected", ("prohibited_substance_detected",)),
        ("device_in_use", ("phone_used_while_driving",)),
        ("phone_used_while_driving", ("device_in_use",)),
        ("seatbelt_used", ("driver_seatbelt_fastened",)),
        ("driver_seatbelt_fastened", ("seatbelt_used",)),
        ("current_lane", ("lane_current",)),
        ("allowed_lane", ("lane_allowed",)),
    ):
        _set_aliases(facts, canonical, *aliases)

    if "VIO_WRONG_LANE" in concepts and "is_wrong_lane" in facts:
        facts.setdefault("current_lane", "motorcycle_only" if facts["is_wrong_lane"] else "car_lane")
        facts.setdefault("allowed_lane", "car_lane")
    if "VIO_WRONG_DIRECTION" in concepts and "is_wrong_direction" in facts:
        facts.setdefault("travel_direction", "opposite" if facts["is_wrong_direction"] else "forward")
        facts.setdefault("allowed_direction", "forward")
    if ("VIO_ILLEGAL_PARKING" in concepts or "VIO_ILLEGAL_STOPPING" in concepts) and "is_parking" in facts:
        is_parking = bool(facts["is_parking"])
        facts.setdefault("action_type", "parking" if is_parking else "stopping")
        facts.setdefault("stopping_location", "no_parking_sign" if is_parking else "no_stopping_zone")
        if is_parking:
            facts.setdefault("parking_permitted", False)
        else:
            facts.setdefault("stopping_permitted", False)
    if "VIO_DRIVE_WITHOUT_REQUIRED_LICENSE" in concepts or "VIO_DRIVE_WITH_INVALID_LICENSE" in concepts or "VIO_DRIVE_WITH_WRONG_LICENSE_CLASS" in concepts:
        issue = facts.get("document_issue")
        if issue == "no_license":
            facts.setdefault("driver_license_present", False)
        elif issue == "invalid_license":
            facts.setdefault("driver_license_present", True)
            facts.setdefault("driver_license_valid", False)
        elif issue == "wrong_class":
            facts.setdefault("driver_license_present", True)
            facts.setdefault("driver_license_valid", True)
            facts.setdefault("driver_license_class", "B")
            facts.setdefault("required_license_class", "C")
    if "VIO_TRAFFIC_SIGNAL_NONCOMPLIANCE" in concepts and "passed_stop_line_on_red" in facts:
        facts.setdefault("signal_applicable", True)
        facts.setdefault("vehicle_movement", "proceed" if facts["passed_stop_line_on_red"] else "stopped")
    if "VIO_MOTORCYCLE_HELMET_NONCOMPLIANCE" in concepts and "helmet_worn" in facts:
        facts.setdefault("helmet_standard_compliant", True)
        facts.setdefault("helmet_fastened", bool(facts["helmet_worn"]))


def _defaults(concept: str, facts: Mapping[str, Any], positive: bool) -> dict[str, Any]:
    """Return semantically explicit positive/negative defaults for one concept."""

    vehicle = facts.get("vehicle_type") or "car"
    if concept == "VIO_CHILD_RESTRAINT_NONCOMPLIANCE":
        age = _lookup(facts, "child_age")
        under_threshold = isinstance(age, (int, float)) and age < 10
        return {
            "child_age": 8 if positive or under_threshold else 10,
            "child_height": 1.25 if positive or under_threshold else 1.40,
            "child_seated_front_row": bool(positive),
            "child_restraint_used": not positive,
        }
    if concept == "VIO_DRIVE_WITHOUT_REQUIRED_LICENSE":
        return {"driver_license_present": not positive}
    if concept == "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION":
        measurement_type = _lookup(facts, "alcohol_measurement_type", "measurement_type") or "breath"
        values: dict[str, Any] = {"measurement_available": True, "alcohol_measurement_type": measurement_type}
        if measurement_type == "blood":
            values["blood_alcohol_mg_per_100ml"] = 20.0 if positive else 0.0
        else:
            values["breath_alcohol_mg_per_l"] = 0.35 if positive else 0.0
        return values
    if concept == "VIO_DRIVE_WITH_INVALID_LICENSE":
        return {"driver_license_present": True, "driver_license_valid": not positive}
    if concept == "VIO_DRIVE_WITH_PROHIBITED_SUBSTANCE":
        return {"prohibited_substance_detected": positive}
    if concept == "VIO_DRIVE_WITH_WRONG_LICENSE_CLASS":
        return {
            "driver_license_present": True,
            "driver_license_valid": True,
            "driver_license_class": "B" if positive else "C",
            "required_license_class": "C",
        }
    if concept == "VIO_EXPRESSWAY_EMERGENCY_LANE_MISUSE":
        return {"emergency_lane_in_use": positive, "emergency_condition": not positive}
    if concept == "VIO_FAIL_REDUCE_SPEED_FOR_HAZARD":
        return {"hazard_present": positive, "speed_reduced": not positive}
    if concept == "VIO_FAIL_USE_REQUIRED_HEADLIGHTS":
        return {"headlights_on": not positive, "time_period": "night", "visibility_limited": False}
    if concept == "VIO_FAIL_YIELD_AT_INTERSECTION":
        return {"intersection_control_type": "no_signal", "approach_priority": "right", "conflicting_vehicle_present": True, "required_yield_satisfied": not positive}
    if concept == "VIO_FAIL_YIELD_TO_OVERTAKING_VEHICLE":
        return {"overtaking": True, "overtaking_safe": True, "lead_vehicle_yielded": not positive}
    if concept == "VIO_FAIL_YIELD_TO_PEDESTRIAN":
        return {"pedestrian_present": True, "yielded_to_pedestrian": not positive}
    if concept == "VIO_FAIL_YIELD_TO_PRIORITY_VEHICLE":
        return {"priority_vehicle_signal_active": True, "required_yield_satisfied": not positive}
    if concept == "VIO_FAIL_YIELD_WHEN_MEETING_ONCOMING":
        return {"oncoming_vehicle_present": True, "required_yield_satisfied": not positive}
    if concept == "VIO_FAIL_YIELD_WHEN_TURNING":
        return {"maneuver_type": "turning_left", "required_yield_satisfied": not positive}
    if concept == "VIO_ILLEGAL_OVERTAKE":
        return {"overtaking": True, "overtaking_side": "right", "overtaking_permitted": not positive, "overtaking_safe": not positive}
    if concept == "VIO_ILLEGAL_PARKING":
        return {"action_type": "parking", "stopping_location": "no_parking_sign" if positive else "permitted_parking_area", "parking_permitted": not positive}
    if concept == "VIO_ILLEGAL_STOPPING":
        return {"action_type": "stopping", "stopping_location": "no_stopping_zone" if positive else "permitted_stopping_area", "stopping_permitted": not positive}
    if concept == "VIO_ILLEGAL_U_TURN":
        return {"maneuver_type": "u_turn", "u_turn_permitted": not positive, "location_type": "no_u_turn_zone" if positive else "u_turn_permitted_area"}
    if concept == "VIO_IMPROPER_HIGH_BEAM_USE":
        return {"high_beam_on": positive, "low_beam_required": positive}
    if concept == "VIO_IMPROPER_HORN_USE":
        return {"horn_used": positive, "horn_use_permitted": not positive, "time_period": "night" if positive else "day"}
    if concept == "VIO_LICENSE_PLATE_OBSCURED_OR_ALTERED":
        return {"registration_plate_state": "obscured" if positive else "clear"}
    if concept == "VIO_MOTORCYCLE_EXCESS_PASSENGERS":
        return {"passenger_count": 3 if positive else 1, "passenger_exception": False}
    if concept == "VIO_MOTORCYCLE_HELMET_NONCOMPLIANCE":
        return {"helmet_worn": not positive, "helmet_standard_compliant": True, "helmet_fastened": not positive}
    if concept == "VIO_MOTORCYCLE_STUNT_RIDING":
        return {"stunt_action": "wheelie" if positive else "normal_riding"}
    if concept == "VIO_OPERATE_UNROADWORTHY_VEHICLE":
        return {"vehicle_roadworthy": not positive}
    if concept == "VIO_PEDESTRIAN_CROSSING_NONCOMPLIANCE":
        return {"pedestrian_crossing": True, "pedestrian_location": "outside_crossing" if positive else "marked_crossing", "pedestrian_signal_followed": not positive}
    if concept == "VIO_PHONE_USE_WHILE_DRIVING":
        return {"device_type": "mobile_phone", "device_in_use": positive, "hand_held": positive, "vehicle_moving": True}
    if concept == "VIO_RAIL_CROSSING_NONCOMPLIANCE":
        return {"rail_warning_active": positive, "train_approaching": positive, "stopped_before_rail_crossing": not positive}
    if concept == "VIO_REQUIRED_VEHICLE_DOCUMENT_NOT_CARRIED":
        return {"vehicle_document_type": "registration", "vehicle_document_present": not positive}
    if concept == "VIO_REVERSING_IN_PROHIBITED_LOCATION":
        return {"reversing": positive, "reversing_permitted": not positive, "location_type": "expressway" if positive else "permitted_reversing_area"}
    if concept == "VIO_ROAD_MARKING_NONCOMPLIANCE":
        return {"road_marking_present": True, "road_marking_instruction": "solid_line", "road_marking_followed": not positive}
    if concept == "VIO_ROAD_SIGN_NONCOMPLIANCE":
        return {"sign_present": True, "sign_type": "no_entry", "sign_applicable": True, "sign_instruction_followed": not positive}
    if concept == "VIO_SEATBELT_NONCOMPLIANCE":
        return {"seatbelt_available": True, "seatbelt_used": not positive}
    if concept == "VIO_SPEED_EXCEED_LIMIT":
        limit = _lookup(facts, "speed_limit")
        if not isinstance(limit, (int, float)):
            limit = 40 if vehicle in {"motorcycle", "moped"} else 50
        speed = _lookup(facts, "measured_speed", "vehicle_speed")
        if not isinstance(speed, (int, float)):
            speed = limit + 8 if positive else limit
        return {"measured_speed": speed, "vehicle_speed": speed, "speed_limit": limit}
    if concept == "VIO_TRAFFIC_CONTROLLER_NONCOMPLIANCE":
        return {"traffic_controller_instruction": "stop", "instruction_applicable": True, "instruction_followed": not positive}
    if concept == "VIO_TRAFFIC_SIGNAL_NONCOMPLIANCE":
        return {"traffic_signal_state": "red" if positive else "green", "signal_applicable": True, "vehicle_movement": "proceed"}
    if concept == "VIO_UNSAFE_DOOR_OPENING":
        return {"vehicle_stationary": True, "door_opened": True, "door_opening_safe": not positive}
    if concept == "VIO_UNSAFE_FOLLOWING_DISTANCE":
        return {"following_distance": 5.0 if positive else 15.0, "minimum_safe_distance": 10.0}
    if concept == "VIO_UNSAFE_LANE_CHANGE":
        return {"lane_change_permitted": True, "lane_change_signal_used": not positive, "lane_change_safe": not positive}
    if concept == "VIO_UNSAFE_REVERSING":
        return {"reversing": True, "maneuver_safe": not positive}
    if concept == "VIO_UNSAFE_TURN_OR_NO_SIGNAL":
        return {"maneuver_type": "turning_left", "turn_signal_used": not positive, "maneuver_safe": not positive}
    if concept == "VIO_WRONG_DIRECTION":
        return {"travel_direction": "opposite" if positive else "forward", "allowed_direction": "forward"}
    if concept == "VIO_WRONG_LANE":
        return {"current_lane": "motorcycle_only" if positive else "car_lane", "allowed_lane": "car_lane"}
    # No silent generic fallback: callers treat this as a hard generation error.
    raise ScenarioRendererUnavailable(f"{ScenarioRendererUnavailable.code}: no defaults for {concept}")


def _conditional_fields(concept: str, facts: Mapping[str, Any]) -> list[str]:
    if concept != "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION":
        return []
    measurement_type = _lookup(facts, "alcohol_measurement_type", "measurement_type")
    if measurement_type == "blood":
        return ["blood_alcohol_mg_per_100ml"]
    return ["breath_alcohol_mg_per_l"]


def _required_with_conditionals(concepts: Iterable[str], facts: Mapping[str, Any]) -> list[str]:
    fields: list[str] = []
    for concept in concepts:
        for field in _REQUIRED_FIELDS_BY_CONCEPT[concept]:
            if field not in fields:
                fields.append(field)
        for field in _conditional_fields(concept, facts):
            if field not in fields:
                fields.append(field)
    return fields


def _is_child_temporal_negative(case: ViTrafficLawCase, concepts: list[str], facts: Mapping[str, Any]) -> bool:
    if "VIO_CHILD_RESTRAINT_NONCOMPLIANCE" not in concepts:
        return False
    age = facts.get("child_age")
    height = facts.get("child_height")
    thresholds_met = isinstance(age, (int, float)) and age < 10 and isinstance(height, (int, float)) and height < 1.35
    return thresholds_met and case.event_date < CHILD_RESTRAINT_EFFECTIVE_FROM


def _scenario_role(case: ViTrafficLawCase, concepts: list[str], facts: Mapping[str, Any]) -> str:
    """Determine the renderer role from generation inputs, never expected labels."""

    tags = set(case.diagnostic_tags)
    if tags & {"missing_fact_case", "abstention_required"}:
        return "missing_fact"
    if _is_child_temporal_negative(case, concepts, facts):
        return "temporal_negative"
    if tags & {"negative_case", "subthreshold"}:
        return "negative"
    return "positive"


def repair_generated_case(case: ViTrafficLawCase) -> ViTrafficLawCase:
    if case.case_origin != "generated_candidate":
        return case

    concepts = _concepts_for_case(case)
    if not concepts:
        raise ScenarioRendererUnavailable(f"{ScenarioRendererUnavailable.code}: cannot resolve {case.case_id}")
    facts = dict(case.structured_facts)
    _normalise_legacy_facts(facts, concepts)
    # The legacy family builder populated speed fields for every concept in
    # the speed family.  They are not material to hazard/following-distance
    # concepts; drop that accidental residue instead of forcing unrelated
    # numbers into their scenarios.
    if "VIO_SPEED_EXCEED_LIMIT" not in concepts:
        for key in ("vehicle_speed", "measured_speed", "speed_limit"):
            facts.pop(key, None)
        case.derived_facts.pop("speed_excess", None)
    status = case.expected.status
    scenario_type = _scenario_role(case, concepts, facts)
    is_missing = scenario_type == "missing_fact"
    positive = scenario_type == "positive"

    if not is_missing:
        for concept in concepts:
            for key, value in _defaults(concept, facts, positive).items():
                facts.setdefault(key, value)
    if "VIO_CHILD_RESTRAINT_NONCOMPLIANCE" in concepts and not positive and not _is_child_temporal_negative(case, concepts, facts):
        # A post-effective negative case must demonstrate compliance when the
        # child is under both thresholds.  Do not preserve the old generator's
        # ``child_restraint_used=False`` residue as a hidden contradiction.
        age = facts.get("child_age")
        height = facts.get("child_height")
        if isinstance(age, (int, float)) and age < 10 and isinstance(height, (int, float)) and height < 1.35:
            facts["child_restraint_used"] = True
            facts["child_seated_front_row"] = False
    # Canonical aliases are also mirrored after defaults are applied.
    _normalise_legacy_facts(facts, concepts)

    required = _required_with_conditionals(concepts, facts)
    omitted = [field for field in required if field not in {"actor_type", "vehicle_type"} and _lookup(facts, field) is None]
    if is_missing:
        if not omitted:
            # A legacy diagnostic row occasionally labelled a case as
            # insufficient while retaining every ontology-required fact (for
            # example, substance detection with an unrelated
            # ``measurement_value`` marker).  Repair it into a real abstention
            # by omitting one material field, rather than silently accepting a
            # contradictory status.
            material = next((field for field in required if field not in {"actor_type", "vehicle_type"}), None)
            if material:
                facts.pop(material, None)
                for key in ("substance_detected", "prohibited_substance_detected") if material == "prohibited_substance_detected" else ():
                    facts.pop(key, None)
                omitted = [material]
        # Preserve the abstention intent, but make the omitted material fields
        # explicit and deterministic for the reviewer/audit layers.
        case.expected.missing_facts = _unique(list(case.expected.missing_facts) + omitted)
        scenario_type = "missing_fact"
    family = "multi" if len(concepts) > 1 else CONCEPT_FAMILIES.get(concepts[0], "general")
    # ``variant_idx`` is deterministic for a case and supplies harmless lexical
    # diversity without leaking IDs or labels into the scenario.
    variant_idx = sum(ord(char) for char in case.case_id) % 1000
    scenario, template_id, family_id = render_scenario_for_concepts(
        concepts,
        family,
        variant_idx,
        facts,
        case.event_date,
        scenario_type,
    )

    case.scenario = scenario
    case.structured_facts = facts
    if "measured_speed" in facts and "speed_limit" in facts:
        speed = facts.get("measured_speed")
        limit = facts.get("speed_limit")
        if isinstance(speed, (int, float)) and isinstance(limit, (int, float)):
            case.derived_facts["speed_excess"] = speed - limit
    if "child_age" in facts:
        case.derived_facts["age_under_10"] = bool(facts["child_age"] < 10)
    if "child_height" in facts:
        case.derived_facts["height_under_1_35"] = bool(facts["child_height"] < 1.35)

    case.generation.scenario_family_id = family_id
    case.generation.template_id = template_id
    case.generation.scenario_quality_status = {
        "violation": "valid_positive",
        "multiple_violations": "valid_positive",
        "no_violation": "valid_negative",
        "insufficient_facts": "intentional_insufficient",
    }.get(status, "generation_defect")
    case.generation.scenario_renderer_id = RENDERER_ID
    case.generation.renderer_version = RENDERER_VERSION
    case.generation.rendered_fact_keys = [
        field for field in required if field not in omitted
    ]
    case.generation.omitted_material_fact_keys = omitted
    case.generation.generation_warnings = []
    # Methodology-corrected generated layer.  Source Gold remains version
    # 0.1 and is protected by the build script.
    case.benchmark_version = "0.3-candidate"
    return case


def repair_generated_cases(cases: Iterable[ViTrafficLawCase]) -> list[ViTrafficLawCase]:
    """Repair all generated candidates in stable input order."""

    repaired: list[ViTrafficLawCase] = []
    for case in cases:
        repaired.append(repair_generated_case(case))
    return repaired
