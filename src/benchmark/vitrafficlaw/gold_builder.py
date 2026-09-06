"""Source-Derived Gold Benchmark builder for ViTrafficLawBench v0.1.

Constructs independent gold test cases directly from legal-source fixtures and
Phase 6 gold groundings. These cases serve as Layer B (source_derived_gold) and
constitute the official test split (test_source_gold.jsonl).
"""

import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from .models import (
    ViTrafficLawCase,
    ExpectedDecision,
    SanctionExpected,
    FineExpected,
    LicensePointsExpected,
    LegalBasisExpected,
    GenerationMeta,
    ReviewMeta,
)
from .scenario_templates import render_scenario_text

ROOT = Path(__file__).resolve().parents[3]


def build_source_derived_gold(base_dir: Optional[str] = None) -> List[ViTrafficLawCase]:
    """Builds independent Source-Derived Gold cases covering all 44 concepts,

    all speed/alcohol tiers, child restraint timeline, and diagnostic types.
    """
    root_path = Path(base_dir) if base_dir else ROOT
    gold_cases: List[ViTrafficLawCase] = []

    # 1. Load Phase 6 independent Gold definitions
    p6_gold_file = root_path / "metadata" / "violation_rule_gold.json"
    p6_data = json.loads(p6_gold_file.read_text(encoding="utf-8")).get("cases", [])

    # Load concept map to find normative legal basis
    concepts_file = root_path / "ontology" / "violation_concepts.jsonl"
    concept_map = {}
    for line in concepts_file.read_text(encoding="utf-8").splitlines():
        if line.strip():
            c = json.loads(line)
            concept_map[c["violation_id"]] = c

    # 1. Transform Phase 6 gold records into full ViTrafficLawCase format
    for idx, c in enumerate(p6_data):
        c_id = c["case_id"]
        v_id = c["violation_concept_id"]
        event_date = c.get("on_date", "2025-06-01")
        facts = dict(c.get("facts", {}))
        actor = c.get("actor", "driver")
        vehicle = c.get("vehicle", "car")
        facts["actor_type"] = actor
        facts["vehicle_type"] = vehicle

        concept_info = concept_map.get(v_id, {})
        fam = concept_info.get("family", "speed")

        # Normative basis from ontology
        normative_provisions = [
            row["provision_id"]
            for row in concept_info.get("legal_grounding", [])
            if row.get("grounding_type") == "normative"
        ]

        expected_status_str = c.get("expected_status", "MATCHED")
        if expected_status_str == "NOT_MATCHED":
            status = "no_violation"
            violation_ids = []
            missing_facts = []
            sanctions = []
            scen_type = "negative"
        elif expected_status_str == "INSUFFICIENT_FACTS":
            status = "insufficient_facts"
            violation_ids = [v_id]
            required_facts = concept_info.get("fact_requirements", {}).get("required", [])
            missing_facts = [fact for fact in required_facts if fact not in facts]
            # Keep the source fixture's abstention intent even when the
            # concept metadata evolves and has no explicit required list.
            if not missing_facts:
                missing_facts = ["required_fact"]
            sanctions = []
            scen_type = "missing_fact"
        else:
            status = "violation"
            violation_ids = [v_id]
            missing_facts = []
            scen_type = "positive"

            rule_id = c.get("expected_rule_id")
            rule_v_id = f"{rule_id}_V1" if rule_id else None
            # Check if event_date is in ND 238 era for child restraint
            if rule_id == "RULE_CHILD_RESTRAINT_CAR_RESTRAINT" and event_date >= "2026-08-15":
                rule_v_id = "RULE_CHILD_RESTRAINT_CAR_RESTRAINT_V2"

            fine_min = c.get("expected_fine_min")
            fine_max = c.get("expected_fine_max")
            warning = c.get("expected_warning_penalty", False)
            pts = c.get("expected_license_points")
            if pts is None:
                pts = 0

            sanct_prov = c.get("expected_provision_id")
            sanction_provisions = [sanct_prov] if sanct_prov else []

            sanctions = [
                SanctionExpected(
                    violation_id=v_id,
                    rule_id=rule_id,
                    rule_version_id=rule_v_id,
                    fine=FineExpected(
                        applicable=True,
                        min=fine_min,
                        max=fine_max,
                        warning_penalty=warning,
                    ),
                    license_points=LicensePointsExpected(
                        applicable=True,
                        deduct=pts,
                        # Phase 6 uses the explicit ``expected_point_rule_source``
                        # field for provenance.  Preserve it in the benchmark
                        # sanction instead of silently dropping the point-rule id.
                        rule_id=c.get("expected_point_rule_id") or c.get("expected_point_rule_source"),
                    ),
                    legal_basis=LegalBasisExpected(
                        normative=normative_provisions,
                        sanction=sanction_provisions,
                    ),
                )
            ]

        # Scenario rendering
        scenario_text, tpl_id, fam_id = render_scenario_text(fam, idx, facts, event_date, scen_type)

        case_obj = ViTrafficLawCase(
            case_id=f"CASE_SRC_GOLD_{c_id}",
            case_origin="source_derived_gold",
            scenario=scenario_text,
            event_date=event_date,
            structured_facts=facts,
            derived_facts={"speed_excess": facts.get("speed_excess")} if "speed_excess" in facts else {},
            expected=ExpectedDecision(
                status=status,
                violation_ids=violation_ids,
                missing_facts=missing_facts,
                sanctions=sanctions,
            ),
            diagnostic_tags=["source_derived_gold", f"family_{fam}", f"status_{status}"],
            generation=GenerationMeta(
                scenario_family_id=fam_id,
                template_id=tpl_id,
                lexical_variant_id="V_GOLD",
            ),
            review=ReviewMeta(status="not_reviewed"),
        )
        gold_cases.append(case_obj)

    # 2. Add additional independent Gold cases to ensure 100% 44-concept coverage
    covered_v_ids = set(c.expected.violation_ids[0] for c in gold_cases if c.expected.violation_ids)
    missing_concepts = [c_id for c_id in concept_map if c_id not in covered_v_ids]

    # Load penalty rule versions to get independent source provisions and fine/points fixtures
    p_versions = [json.loads(line) for line in (root_path / "rules" / "penalty_rule_versions.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    p_map: Dict[str, List[Dict[str, Any]]] = {}
    for row in p_versions:
        p_map.setdefault(row["violation_id"], []).append(row)

    for idx, missing_id in enumerate(missing_concepts):
        concept_info = concept_map[missing_id]
        fam = concept_info.get("family", "general")
        candidate_rules = p_map.get(missing_id, [])
        if not candidate_rules:
            continue

        event_date = "2025-07-15"
        actor_allowed = concept_info.get("actor", {}).get("allowed", [])
        actor = "driver" if "driver" in actor_allowed else (actor_allowed[0] if actor_allowed else "driver")
        v_scope = concept_info.get("vehicle_scope", [])
        veh = v_scope[0] if v_scope else ("not_applicable" if actor == "pedestrian" else "car")

        facts = {
            "vehicle_type": veh,
            "actor_type": actor,
            "concept_hint": missing_id.lower(),
        }

        normative_provisions = [
            row["provision_id"]
            for row in concept_info.get("legal_grounding", [])
            if row.get("grounding_type") == "normative"
        ]

        p_info = next(
            (
                row for row in candidate_rules
                if veh in row.get("vehicle_scope", []) and actor in row.get("actor_scope", [])
            ),
            candidate_rules[0],
        )
        sanction_prov = p_info["legal_basis"]["provision_id"]
        fine_dict = p_info["sanction"]["fine"]
        pt_dict = p_info["sanction"]["license_points"]

        sanctions = [
            SanctionExpected(
                violation_id=missing_id,
                rule_id=p_info["rule_id"],
                rule_version_id=p_info["rule_version_id"],
                fine=FineExpected(
                    applicable=fine_dict["applicable"],
                    min=fine_dict["min"],
                    max=fine_dict["max"],
                    warning_penalty=fine_dict.get("warning_penalty", False),
                ),
                license_points=LicensePointsExpected(
                    applicable=pt_dict["applicable"],
                    deduct=pt_dict.get("deduct", 0),
                    rule_id=pt_dict.get("rule_id"),
                ),
                legal_basis=LegalBasisExpected(
                    normative=normative_provisions,
                    sanction=[sanction_prov],
                ),
            )
        ]

        scenario_text, tpl_id, fam_id = render_scenario_text(fam, idx + 50, facts, event_date, "positive")

        case_obj = ViTrafficLawCase(
            case_id=f"CASE_SRC_GOLD_{missing_id}",
            case_origin="source_derived_gold",
            scenario=scenario_text,
            event_date=event_date,
            structured_facts=facts,
            derived_facts={},
            expected=ExpectedDecision(
                status="violation",
                violation_ids=[missing_id],
                missing_facts=[],
                sanctions=sanctions,
            ),
            diagnostic_tags=["source_derived_gold", f"family_{fam}", "coverage_expansion"],
            generation=GenerationMeta(
                scenario_family_id=fam_id,
                template_id=tpl_id,
                lexical_variant_id="V_GOLD_EXP",
            ),
            review=ReviewMeta(status="not_reviewed"),
        )
        gold_cases.append(case_obj)

    return gold_cases
