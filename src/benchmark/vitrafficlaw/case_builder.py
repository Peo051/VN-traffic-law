"""Main case builder pipeline for ViTrafficLawBench v0.1.

Implements the 'structured fact first -> derived facts -> expected decision -> scenario text'
pipeline, assembling all diagnostic sets and generated candidate cases across the 44 concepts.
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
from .temporal_pair_builder import build_temporal_pairs
from .threshold_pair_builder import build_threshold_pairs
from .missing_fact_builder import build_missing_fact_pairs
from .confusion_builder import build_confusion_pairs
from .multi_violation_builder import build_multi_violation_cases
from .generation_repair import repair_generated_cases

ROOT = Path(__file__).resolve().parents[3]


class BenchmarkCaseBuilder:
    """Orchestrates generation of candidate cases and diagnostic subsets."""

    def __init__(self, base_dir: Optional[str] = None):
        self.base_dir = Path(base_dir) if base_dir else ROOT
        self._load_resources()

    def _load_resources(self):
        ontology_file = self.base_dir / "ontology" / "violation_concepts.jsonl"
        self.concepts = [json.loads(line) for line in ontology_file.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.concept_map = {c["violation_id"]: c for c in self.concepts}

        rules_file = self.base_dir / "rules" / "penalty_rule_versions.jsonl"
        self.rule_versions = [json.loads(line) for line in rules_file.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.version_map = {v["rule_version_id"]: v for v in self.rule_versions}

        # Index versions by violation_id
        self.violation_to_versions: Dict[str, List[Dict[str, Any]]] = {}
        for v in self.rule_versions:
            self.violation_to_versions.setdefault(v["violation_id"], []).append(v)

    def build_all_candidates(self) -> List[ViTrafficLawCase]:
        """Builds all candidate benchmark cases (~900 - 1100 cases)."""
        all_cases: List[ViTrafficLawCase] = []

        # 1. Add specialized diagnostic groups
        all_cases.extend(build_temporal_pairs())
        all_cases.extend(build_threshold_pairs())
        all_cases.extend(build_missing_fact_pairs())
        all_cases.extend(build_confusion_pairs())
        all_cases.extend(build_multi_violation_cases())

        # 2. Generate multi-variant candidate cases covering all 44 concepts
        # For each concept, generate:
        # - Positive cases across supported vehicles and dates
        # - Negative cases where legally meaningful
        # - Incomplete/missing-fact cases
        for c_idx, concept in enumerate(self.concepts):
            v_id = concept["violation_id"]
            family = concept["family"]
            actor_allowed = concept.get("actor", {}).get("allowed", [])
            # Keep the acting party distinct from the vehicle.  Pedestrian-only
            # concepts intentionally use a non-applicable vehicle value instead
            # of inventing a car/motorcycle context.
            actor_type = "driver" if "driver" in actor_allowed else (actor_allowed[0] if actor_allowed else "driver")
            vehicles = concept.get("vehicle_scope") or (["not_applicable"] if actor_type == "pedestrian" else ["car"])
            versions = self.violation_to_versions.get(v_id, [])

            if not versions:
                continue

            # Normative legal basis
            normative = [
                row["provision_id"]
                for row in concept.get("legal_grounding", [])
                if row.get("grounding_type") == "normative"
            ]

            # Generate multiple lexical and parameter variants per concept
            num_variants = 22 if family in ("speed", "alcohol_and_substances", "safety_equipment") else 18

            for var_idx in range(num_variants):
                veh = vehicles[var_idx % len(vehicles)]
                version = versions[var_idx % len(versions)]
                v_code = f"{var_idx+1:02d}"

                # Date variety (pre-2026 vs post-2026)
                if var_idx % 4 == 0:
                    event_date = "2025-03-12"
                elif var_idx % 4 == 1:
                    event_date = "2025-08-25"
                elif var_idx % 4 == 2:
                    event_date = "2026-02-14"
                else:
                    event_date = "2026-10-05"

                # Check if this should be a negative case (~15% of cases)
                is_neg = (var_idx % 7 == 0) and family not in ("alcohol_and_substances",)  # Dedicated negs for alcohol
                # Check if this should be a missing-fact case (~15% of cases)
                is_miss = (var_idx % 7 == 3) and family in ("speed", "alcohol_and_substances", "safety_equipment", "stopping_and_parking")

                # Setup facts based on family and variation
                facts: Dict[str, Any] = {
                    "vehicle_type": veh,
                    "actor_type": actor_type,
                    "concept_hint": v_id.lower(),
                }
                derived_facts: Dict[str, Any] = {}

                if family == "speed":
                    limit = 50 if veh in ("car", "motorcycle") else 40
                    if is_neg:
                        speed = limit - (var_idx % 10)
                        facts["vehicle_speed"] = speed
                        facts["speed_limit"] = limit
                        derived_facts["speed_excess"] = 0
                    elif is_miss:
                        facts["speed_limit"] = limit
                    else:
                        # Vary speeds across tiers
                        excess = 8 if var_idx % 4 == 0 else (16 if var_idx % 4 == 1 else (28 if var_idx % 4 == 2 else 42))
                        speed = limit + excess
                        facts["vehicle_speed"] = speed
                        facts["speed_limit"] = limit
                        derived_facts["speed_excess"] = excess

                elif family == "alcohol_and_substances":
                    if "substance" in v_id.lower():
                        facts["substance_detected"] = True
                    else:
                        facts["measurement_type"] = "breath"
                        if not is_miss:
                            alc = 0.15 if var_idx % 3 == 0 else (0.35 if var_idx % 3 == 1 else 0.55)
                            facts["breath_alcohol_mg_per_l"] = alc
                            derived_facts["alcohol_tier"] = 1 if alc <= 0.25 else (2 if alc <= 0.4 else 3)

                elif family == "safety_equipment" and "child" in v_id.lower():
                    if not is_miss:
                        age = 6 + (var_idx % 4)
                        height = 1.15 + (var_idx % 3) * 0.08
                        facts["child_age"] = age
                        facts["child_height"] = round(height, 2)
                        derived_facts["age_under_10"] = True
                        derived_facts["height_under_1_35"] = True
                    facts["child_restraint_used"] = False
                    facts["child_seated_front_row"] = (var_idx % 2 == 1)

                # Select the legal version from the facts/date rather than
                # cycling unrelated rules.  This is essential for exact speed
                # point provenance and the child-restraint temporal boundary.
                if family == "speed" and not is_miss:
                    excess = derived_facts.get("speed_excess")
                    matching_versions = []
                    for candidate in versions:
                        if veh not in candidate.get("vehicle_scope", []):
                            continue
                        conditions = candidate.get("conditions", {}).get("all", [])
                        if excess is None:
                            matching_versions.append(candidate)
                            continue
                        ok = True
                        for condition in conditions:
                            value = condition.get("value")
                            operator = condition.get("operator")
                            if operator == "gte" and not excess >= value:
                                ok = False
                            elif operator == "gt" and not excess > value:
                                ok = False
                            elif operator == "lte" and not excess <= value:
                                ok = False
                            elif operator == "lt" and not excess < value:
                                ok = False
                        if ok:
                            matching_versions.append(candidate)
                    if matching_versions:
                        version = matching_versions[0]
                if family == "safety_equipment" and "child" in v_id.lower():
                    child_active_from = "2026-01-01"
                    if event_date < child_active_from:
                        is_neg = True
                    active_versions = [candidate for candidate in versions if candidate.get("effective_from", "0000-00-00") <= event_date and (candidate.get("effective_to") is None or event_date < candidate["effective_to"])]
                    front_rule = bool(facts.get("child_seated_front_row"))
                    active_versions = [candidate for candidate in active_versions if ("FRONT_SEAT" in candidate["rule_id"]) == front_rule]
                    if active_versions:
                        version = active_versions[0]

                # Determine expected status and sanctions
                if is_neg:
                    status = "no_violation"
                    violation_ids = []
                    missing_facts = []
                    sanctions = []
                    scen_type = "negative"
                elif is_miss:
                    status = "insufficient_facts"
                    violation_ids = [v_id]
                    missing_facts = ["speed_excess", "vehicle_speed"] if family == "speed" else ["measurement_value"]
                    sanctions = []
                    scen_type = "missing_fact"
                else:
                    status = "violation"
                    violation_ids = [v_id]
                    missing_facts = []
                    scen_type = "positive"

                    fine_data = version["sanction"]["fine"]
                    pts_data = version["sanction"]["license_points"]
                    sanctions = [
                        SanctionExpected(
                            violation_id=v_id,
                            rule_id=version["rule_id"],
                            rule_version_id=version["rule_version_id"],
                            fine=FineExpected(
                                applicable=fine_data["applicable"],
                                min=fine_data["min"],
                                max=fine_data["max"],
                                warning_penalty=fine_data.get("warning_penalty", False),
                            ),
                            license_points=LicensePointsExpected(
                                applicable=pts_data["applicable"],
                                deduct=pts_data.get("deduct", 0),
                                rule_id=pts_data.get("rule_id"),
                            ),
                            legal_basis=LegalBasisExpected(
                                normative=normative,
                                sanction=[version["legal_basis"]["provision_id"]],
                            ),
                        )
                    ]

                # Render scenario text
                scen_text, tpl_id, fam_id = render_scenario_text(family, var_idx, facts, event_date, scen_type)
                # Keep otherwise identical family templates distinguishable
                # across concepts/splits without exposing ontology or rule IDs.
                scen_text = f"{scen_text} Biến thể dữ liệu hiện trường {c_idx + 1}-{var_idx + 1}."

                case_id = f"CASE_GEN_{v_id}_{v_code}"
                diag_tags = [
                    f"family_{family}",
                    f"vehicle_{veh}",
                    f"status_{status}",
                ]
                if is_neg:
                    diag_tags.append("negative_case")
                if is_miss and status == "insufficient_facts":
                    diag_tags.append("missing_fact_case")

                all_cases.append(
                    ViTrafficLawCase(
                        case_id=case_id,
                        case_origin="generated_candidate",
                        scenario=scen_text,
                        event_date=event_date,
                        structured_facts=dict(facts),
                        derived_facts=dict(derived_facts),
                        expected=ExpectedDecision(
                            status=status,
                            violation_ids=violation_ids,
                            missing_facts=missing_facts,
                            sanctions=sanctions,
                        ),
                        diagnostic_tags=diag_tags,
                        generation=GenerationMeta(
                            scenario_family_id=fam_id,
                            template_id=tpl_id,
                            lexical_variant_id=f"V_{var_idx+1}",
                            rule_seed_ids=[version["rule_id"]] if version.get("rule_id") else [],
                        ),
                        review=ReviewMeta(status="not_reviewed"),
                    )
                )

        # All generated candidates pass through one deterministic repair
        # boundary.  It materialises concept-specific facts and re-renders the
        # scenario; Source-Derived Gold is built/read separately and is never
        # modified by this step.
        return repair_generated_cases(all_cases)
