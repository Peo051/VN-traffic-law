"""Comprehensive benchmark validator and mutation test suite for ViTrafficLawBench v0.1.

Validates schema compliance, relational integrity with ontology and Rule KB,
fact-text consistency, label leakage prevention, and anti-fabrication policies.
"""

import json
import re
from pathlib import Path
from copy import deepcopy
from typing import List, Dict, Any, Optional
import jsonschema

from .models import ViTrafficLawCase
from .leakage_detector import FORBIDDEN_LABEL_PATTERNS, PLACEHOLDER_PATTERN

ROOT = Path(__file__).resolve().parents[3]


class BenchmarkValidator:
    """Validates ViTrafficLawBench cases and splits against all legal & technical invariants."""

    def __init__(self, base_dir: Optional[str] = None):
        self.base_dir = Path(base_dir) if base_dir else ROOT
        self._load_reference_data()

    def _load_reference_data(self):
        schema_file = self.base_dir / "metadata" / "vitrafficlaw_case.schema.json"
        self.case_schema = json.loads(schema_file.read_text(encoding="utf-8"))

        ontology_file = self.base_dir / "ontology" / "violation_concepts.jsonl"
        self.valid_concept_ids = set()
        self.concept_map = {}
        for line in ontology_file.read_text(encoding="utf-8").splitlines():
            if line.strip():
                c = json.loads(line)
                self.valid_concept_ids.add(c["violation_id"])
                self.concept_map[c["violation_id"]] = c

        rules_file = self.base_dir / "rules" / "penalty_rule_versions.jsonl"
        self.valid_rule_ids = set()
        self.valid_version_ids = set()
        self.rule_versions = {}
        for line in rules_file.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                self.valid_rule_ids.add(r["rule_id"])
                self.valid_version_ids.add(r["rule_version_id"])
                self.rule_versions[r["rule_version_id"]] = r

        provisions_file = self.base_dir / "normalized" / "legal_provisions.jsonl"
        self.valid_provision_ids = set()
        if provisions_file.exists():
            for line in provisions_file.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    self.valid_provision_ids.add(json.loads(line)["provision_id"])

        p6_file = self.base_dir / "metadata" / "violation_rule_gold.json"
        self.p6_gold = {}
        if p6_file.exists():
            self.p6_gold = {row["case_id"]: row for row in json.loads(p6_file.read_text(encoding="utf-8")).get("cases", [])}

    def validate_case(self, case: ViTrafficLawCase) -> List[str]:
        """Validates a single benchmark case. Returns list of error strings."""
        errors: List[str] = []
        c_dict = case.to_dict()

        # 1. Schema Draft 2020-12 validation
        try:
            jsonschema.validate(instance=c_dict, schema=self.case_schema)
        except jsonschema.ValidationError as ve:
            errors.append(f"[{case.case_id}] Schema validation failed: {ve.message}")

        # 2. Concept ID validity
        for v_id in case.expected.violation_ids:
            if v_id not in self.valid_concept_ids:
                errors.append(f"[{case.case_id}] Unknown violation_id: {v_id}")

        # 3. Rule and version validity in sanctions
        for s in case.expected.sanctions:
            if s.rule_id and s.rule_id not in self.valid_rule_ids:
                errors.append(f"[{case.case_id}] Unknown rule_id: {s.rule_id}")
            if s.rule_version_id and s.rule_version_id not in self.valid_version_ids:
                errors.append(f"[{case.case_id}] Unknown rule_version_id: {s.rule_version_id}")

            # Fine bounds
            if s.fine.applicable and not s.fine.warning_penalty:
                if s.fine.min is not None and s.fine.max is not None:
                    if s.fine.min > s.fine.max:
                        errors.append(f"[{case.case_id}] fine min ({s.fine.min}) > max ({s.fine.max})")

            # Points bounds (allowed values: 0, 2, 4, 6, 10)
            if s.license_points.applicable:
                if s.license_points.deduct not in (0, 2, 4, 6, 10):
                    errors.append(f"[{case.case_id}] Invalid points deduction: {s.license_points.deduct}")

            for provision_id in s.legal_basis.sanction + s.legal_basis.normative:
                if provision_id not in self.valid_provision_ids:
                    errors.append(f"[{case.case_id}] Unknown legal provision: {provision_id}")

            # Speed point provenance is a semantic label, not just a numeric
            # field.  These exact tiers are the Phase 7.1 regression contract.
            if s.violation_id == "VIO_SPEED_EXCEED_LIMIT":
                vehicle = case.structured_facts.get("vehicle_type")
                excess = case.derived_facts.get("speed_excess")
                speed = case.structured_facts.get("vehicle_speed")
                limit = case.structured_facts.get("speed_limit")
                if excess is None and isinstance(speed, (int, float)) and isinstance(limit, (int, float)):
                    excess = speed - limit
                tier = None
                if vehicle == "car" and isinstance(excess, (int, float)):
                    tier = "T1" if 5 <= excess < 10 else "T2" if 10 <= excess <= 20 else "T3" if 20 < excess <= 35 else "T4" if excess > 35 else None
                elif vehicle == "motorcycle" and isinstance(excess, (int, float)):
                    tier = "T1" if 5 <= excess < 10 else "T2" if 10 <= excess <= 20 else "T3" if excess > 20 else None
                expected_points = {"car": {"T1": 0, "T2": 2, "T3": 4, "T4": 6}, "motorcycle": {"T1": 0, "T2": 0, "T3": 4}}
                expected_point_rule = {
                    ("car", "T2"): "RULE_PT_ND168_ART6_CL16_PT_A",
                    ("car", "T3"): "RULE_PT_ND168_ART6_CL16_PT_B",
                    ("car", "T4"): "RULE_PT_ND168_ART6_CL16_PT_C",
                    ("motorcycle", "T3"): "RULE_PT_ND168_ART7_CL13_PT_B",
                }.get((vehicle, tier))
                if tier and vehicle in expected_points:
                    if s.license_points.deduct != expected_points[vehicle][tier]:
                        errors.append(f"[{case.case_id}] Speed {vehicle} {tier} requires {expected_points[vehicle][tier]} points")
                    if s.license_points.rule_id != expected_point_rule:
                        errors.append(f"[{case.case_id}] Speed {vehicle} {tier} point source mismatch: expected {expected_point_rule}")
                    if vehicle == "car" and tier == "T3":
                        if (s.fine.min, s.fine.max) != (6_000_000, 8_000_000):
                            errors.append(f"[{case.case_id}] Car speed Tier 3 requires fine 6000000-8000000")
                        if s.legal_basis.sanction != ["ND_168_2024_ART_6_CL_6_PT_A"]:
                            errors.append(f"[{case.case_id}] Car speed Tier 3 sanction provision mismatch")

            if s.violation_id == "VIO_CHILD_RESTRAINT_NONCOMPLIANCE":
                if case.event_date < "2026-08-15":
                    expected = ["ND_168_2024_ART_6_CL_3_PT_M"]
                    if s.legal_basis.sanction != expected:
                        errors.append(f"[{case.case_id}] Child restraint before 2026-08-15 requires {expected[0]}")
                elif not s.legal_basis.sanction or not s.legal_basis.sanction[0].startswith("ND_238_2026_ART_2_CL_"):
                    errors.append(f"[{case.case_id}] Child restraint after 2026-08-15 requires ND_238_2026 Article 2")

        # Actor and vehicle are separate semantic fields.  A pedestrian-only
        # violation cannot be represented as a driver operating a car.
        actor = case.structured_facts.get("actor_type")
        vehicle = case.structured_facts.get("vehicle_type")
        pedestrian_case = "VIO_PEDESTRIAN_CROSSING_NONCOMPLIANCE" in case.expected.violation_ids or "pedestrian_crossing_noncompliance" in str(case.structured_facts.get("concept_hint", "")).lower()
        if pedestrian_case:
            if actor != "pedestrian":
                errors.append(f"[{case.case_id}] Pedestrian crossing concept requires actor_type=pedestrian")
            if vehicle not in (None, "", "not_applicable", "no_primary_vehicle"):
                errors.append(f"[{case.case_id}] Pedestrian crossing concept cannot use vehicle_type={vehicle}")
        if actor == "pedestrian" and vehicle not in (None, "", "not_applicable", "no_primary_vehicle"):
            errors.append(f"[{case.case_id}] pedestrian actor has incompatible vehicle_type={vehicle}")

        child_case = "child_restraint" in case.case_id.lower() or "child_restraint" in str(case.structured_facts.get("concept_hint", "")).lower() or "VIO_CHILD_RESTRAINT_NONCOMPLIANCE" in case.expected.violation_ids
        if "temporal_pair" in case.diagnostic_tags or "temporal_triplet" in case.diagnostic_tags:
            if child_case and case.event_date >= "2026-01-01" and case.expected.status == "no_violation":
                errors.append(f"[{case.case_id}] Child restraint is active from 2026-01-01")
            if child_case and case.event_date < "2026-01-01" and case.expected.status == "violation":
                errors.append(f"[{case.case_id}] Child restraint cannot be sanctioned before 2026-01-01")

        # 4. Status consistency
        st = case.expected.status
        if st == "no_violation":
            if len(case.expected.violation_ids) != 0 or len(case.expected.sanctions) != 0:
                errors.append(f"[{case.case_id}] no_violation status cannot have violation_ids or sanctions")
        elif st == "insufficient_facts":
            if len(case.expected.missing_facts) == 0:
                errors.append(f"[{case.case_id}] insufficient_facts status requires missing_facts")
            if len(case.expected.sanctions) != 0:
                errors.append(f"[{case.case_id}] insufficient_facts status must not have sanctions")
        elif st == "violation":
            if len(case.expected.violation_ids) != 1 or len(case.expected.sanctions) != 1:
                errors.append(f"[{case.case_id}] single violation status requires exactly 1 violation and 1 sanction")
        elif st == "multiple_violations":
            if len(case.expected.violation_ids) < 2 or len(case.expected.sanctions) < 2:
                errors.append(f"[{case.case_id}] multiple_violations status requires >= 2 violations and sanctions")

        # 5. Anti-fabrication check for Human-Reviewed Gold
        if case.case_origin == "human_reviewed_gold":
            if not case.review.reviewer_ids or case.review.status != "reviewed":
                errors.append(f"[{case.case_id}] FABRICATION: human_reviewed_gold marked without valid reviewers")

        # 6. Label leakage in scenario text
        for pat in FORBIDDEN_LABEL_PATTERNS:
            matches = pat.findall(case.scenario)
            if matches:
                errors.append(f"[{case.case_id}] Label leakage in scenario: {matches}")

        # 7. Unresolved placeholders
        placeholders = PLACEHOLDER_PATTERN.findall(case.scenario)
        if placeholders:
            errors.append(f"[{case.case_id}] Unresolved placeholder in scenario: {placeholders}")

        # 8. Fact-text numeric consistency
        # If speed or limit is in structured_facts, verify it appears in scenario text
        if "vehicle_speed" in case.structured_facts:
            sp = str(case.structured_facts["vehicle_speed"])
            if sp not in case.scenario:
                errors.append(f"[{case.case_id}] Structured speed {sp} does not appear in scenario text")
        if "breath_alcohol_mg_per_l" in case.structured_facts:
            alc = str(case.structured_facts["breath_alcohol_mg_per_l"])
            if alc not in case.scenario:
                errors.append(f"[{case.case_id}] Structured breath alcohol {alc} does not appear in scenario text")

        return errors

    def validate_cases(self, cases: List[ViTrafficLawCase]) -> Dict[str, Any]:
        """Validates an entire list of benchmark cases."""
        all_errors: List[str] = []
        seen_ids = set()

        for c in cases:
            if c.case_id in seen_ids:
                all_errors.append(f"Duplicate case_id: {c.case_id}")
            seen_ids.add(c.case_id)

            errs = self.validate_case(c)
            all_errors.extend(errs)

        status = "PASS" if not all_errors else "FAIL"
        return {
            "status": status,
            "total_cases_validated": len(cases),
            "errors_count": len(all_errors),
            "errors": all_errors,
        }

    def validate_artifacts(
        self,
        candidates: List[ViTrafficLawCase],
        source_gold: List[ViTrafficLawCase],
        human_gold: List[ViTrafficLawCase],
        report: Dict[str, Any],
        include_case_validation: bool = True,
    ) -> Dict[str, Any]:
        """Validate cross-file arithmetic and semantic report invariants."""
        errors: List[str] = []
        all_cases = candidates + source_gold + human_gold
        if report.get("total_cases") != len(all_cases):
            errors.append("report total_cases does not equal case artifacts")
        origins = report.get("origin_distribution", {})
        if sum(origins.values()) != len(all_cases):
            errors.append("origin distribution is not additive")
        statuses = report.get("status_distribution", {})
        if sum(statuses.values()) != len(all_cases):
            errors.append("status distribution is not additive")
        family_rows = report.get("family_coverage", [])
        if sum(row.get("cases_count", 0) for row in family_rows) != len(all_cases):
            errors.append("family total rows do not sum to total_cases")
        if sum(row.get("source_gold_count", 0) for row in family_rows) != len(source_gold):
            errors.append("family source_gold rows do not sum to source_gold count")
        concept_rows = report.get("concept_category_coverage", [])
        if len(concept_rows) != len(self.valid_concept_ids):
            errors.append("concept category coverage is not canonical 44-concept coverage")
        if report.get("ontology_coverage", {}).get("covered_concepts") != sum(1 for row in concept_rows if row.get("positive", 0) > 0):
            errors.append("ontology coverage contradicts per-concept coverage")
        actual_concepts = {
            concept_id: {"positive": 0, "negative": 0, "insufficient_facts": 0, "source_gold": 0}
            for concept_id in self.valid_concept_ids
        }
        for case in all_cases:
            ids = set(case.expected.violation_ids)
            hint = str(case.structured_facts.get("concept_hint", "")).lower()
            for concept_id in self.valid_concept_ids:
                if concept_id.lower() in hint:
                    ids.add(concept_id)
            if "child_restraint" in hint:
                ids.add("VIO_CHILD_RESTRAINT_NONCOMPLIANCE")
            if "speed_exceed_limit" in hint:
                ids.add("VIO_SPEED_EXCEED_LIMIT")
            source_key = case.case_id.removeprefix("CASE_SRC_GOLD_")
            if source_key in self.p6_gold:
                ids.add(self.p6_gold[source_key]["violation_concept_id"])
            if not ids and not hint:
                tags = {tag.lower() for tag in case.diagnostic_tags}
                case_id = case.case_id.lower()
                if "speed_boundary" in tags or case_id.startswith("case_temp_speed") or case_id.startswith("case_thresh_") or case_id.startswith("case_missing_speed"):
                    ids.add("VIO_SPEED_EXCEED_LIMIT")
                if "child_restraint" in tags:
                    ids.add("VIO_CHILD_RESTRAINT_NONCOMPLIANCE")
                if "wrong_lane" in tags:
                    ids.add("VIO_WRONG_LANE")
                if "wrong_direction" in tags:
                    ids.add("VIO_WRONG_DIRECTION")
            for concept_id in ids & self.valid_concept_ids:
                bucket = "positive" if case.expected.status in ("violation", "multiple_violations") else ("negative" if case.expected.status == "no_violation" else case.expected.status)
                if bucket in actual_concepts[concept_id]:
                    actual_concepts[concept_id][bucket] += 1
                if case.case_origin == "source_derived_gold":
                    actual_concepts[concept_id]["source_gold"] += 1
        reported_by_id = {row.get("violation_id"): row for row in concept_rows}
        for concept_id, actual in actual_concepts.items():
            if concept_id not in reported_by_id:
                continue
            for key, value in actual.items():
                if reported_by_id[concept_id].get(key) != value:
                    errors.append(f"concept category mismatch for {concept_id}: {key} report={reported_by_id[concept_id].get(key)} actual={value}")
        mapping = report.get("document_display_mapping", {})
        if "238/2025" in str(mapping) or "ND_238_2025" in str(mapping) or "2025/NĐ-CP" in str(mapping):
            errors.append("document display mapping contains stale 238/2025 reference")
        if report.get("arithmetic_reconciliation", {}).get("status") != "PASS":
            errors.append("report arithmetic reconciliation is not PASS")
        if report.get("diagnostic_subsets", {}).get("status") != "PASS":
            errors.append("diagnostic subset IDs do not match canonical artifacts")
        if report.get("speed_point_audit", {}).get("status") != "PASS":
            errors.append("speed point audit is not PASS")
        if report.get("child_restraint_audit", {}).get("status") != "PASS":
            errors.append("child restraint citation audit is not PASS")
        if report.get("source_gold_audit", {}).get("status") != "PASS":
            errors.append("source-derived Gold audit is not PASS")
        if report.get("stale_legal_reference_scan", {}).get("status") != "PASS":
            errors.append("stale legal reference scan is not PASS")
        if report.get("readiness", {}).get("AUDIT_OVERRIDE") is not False:
            errors.append("readiness audit override must be false")
        if include_case_validation:
            for case in all_cases:
                errors.extend(self.validate_case(case))
        return {
            "status": "PASS" if not errors else "FAIL",
            "errors_count": len(errors),
            "errors": errors,
        }

    def run_mutation_detection_suite(self, cases: List[ViTrafficLawCase], report: Optional[Dict[str, Any]] = None) -> Dict[str, bool]:
        """Run baseline and Phase 7.1 semantic mutation tests."""
        results: Dict[str, bool] = {}

        if not cases:
            return {"mutation_suite_empty": False}

        def first_case(predicate):
            return next((c for c in cases if predicate(c)), cases[0])

        child_no_violation = first_case(lambda c: "child_restraint" in c.case_id.lower() and c.expected.status == "no_violation")
        speed_t3 = first_case(lambda c: any(s.violation_id == "VIO_SPEED_EXCEED_LIMIT" and c.structured_facts.get("vehicle_type") == "car" and 20 < (c.derived_facts.get("speed_excess") or -1) <= 35 for s in c.expected.sanctions))
        child_violation = first_case(lambda c: any(s.violation_id == "VIO_CHILD_RESTRAINT_NONCOMPLIANCE" for s in c.expected.sanctions))
        pedestrian = first_case(lambda c: "VIO_PEDESTRIAN_CROSSING_NONCOMPLIANCE" in c.expected.violation_ids or "pedestrian_crossing_noncompliance" in str(c.structured_facts.get("concept_hint", "")).lower())
        sanctioned = first_case(lambda c: bool(c.expected.sanctions))

        # Existing baseline mutations.
        c = ViTrafficLawCase.from_dict(child_no_violation.to_dict())
        c.event_date = "2026-03-01"
        results["temporal_mutation"] = bool(self.validate_case(c))

        c2 = ViTrafficLawCase.from_dict(sanctioned.to_dict())
        c2.expected.sanctions[0].fine.min = 20_000_000
        c2.expected.sanctions[0].fine.max = 10_000_000
        results["threshold_mutation"] = any("min" in e and "max" in e for e in self.validate_case(c2))

        c3 = ViTrafficLawCase.from_dict(cases[0].to_dict())
        c3.expected.status = "insufficient_facts"
        c3.expected.missing_facts = []
        results["missing_fact_mutation"] = any("missing_facts" in e for e in self.validate_case(c3))

        c4 = ViTrafficLawCase.from_dict(cases[0].to_dict())
        c4.scenario += " Người lái vi phạm VIO_WRONG_LANE trên đường."
        results["label_leakage_mutation"] = any("Label leakage" in e for e in self.validate_case(c4))

        c5 = ViTrafficLawCase.from_dict(cases[0].to_dict())
        c5.scenario += " Xe chạy với tốc độ {unresolved_speed} km/h."
        results["placeholder_mutation"] = any("Unresolved placeholder" in e for e in self.validate_case(c5))

        c6 = ViTrafficLawCase.from_dict(cases[0].to_dict())
        c6.case_origin = "human_reviewed_gold"
        c6.review.reviewer_ids = []
        results["human_gold_fabrication_mutation"] = any("FABRICATION" in e for e in self.validate_case(c6))

        c7 = ViTrafficLawCase.from_dict(speed_t3.to_dict())
        c7.expected.sanctions[0].license_points.deduct = 3
        results["invalid_points_mutation"] = any("points" in e.lower() for e in self.validate_case(c7))

        # Phase 7.1 required semantic mutations.
        a = ViTrafficLawCase.from_dict(speed_t3.to_dict())
        a.expected.sanctions[0].license_points.deduct = 3
        results["car_tier3_points_4_to_3"] = bool(self.validate_case(a))

        b = ViTrafficLawCase.from_dict(child_violation.to_dict())
        b.expected.sanctions[0].legal_basis.sanction = ["ND_168_2024_ART_6_CL_3_PT_H"]
        results["child_point_m_to_h"] = bool(self.validate_case(b))

        if report is not None:
            candidate_cases = [case for case in cases if case.case_origin == "generated_candidate"]
            source_cases = [case for case in cases if case.case_origin == "source_derived_gold"]
            human_cases = [case for case in cases if case.case_origin == "human_reviewed_gold"]
            c_report = deepcopy(report)
            c_report["document_display_mapping"]["ND_238_2026"] = "Nghị định 238/2025/NĐ-CP"
            results["nd238_display_2026_to_2025"] = bool(self.validate_artifacts(candidate_cases, source_cases, human_cases, c_report, include_case_validation=False)["errors"])

            d_report = deepcopy(report)
            d_report["family_coverage"][0]["cases_count"] += 1
            results["family_total_plus_one"] = bool(self.validate_artifacts(candidate_cases, source_cases, human_cases, d_report, include_case_validation=False)["errors"])

            e_report = deepcopy(report)
            for row in e_report["concept_category_coverage"]:
                row["insufficient_facts"] = 1
            results["all_44_insufficient_claim"] = bool(self.validate_artifacts(candidate_cases, source_cases, human_cases, e_report, include_case_validation=False)["errors"])
        else:
            results["nd238_display_2026_to_2025"] = False
            results["family_total_plus_one"] = False
            results["all_44_insufficient_claim"] = False

        f = ViTrafficLawCase.from_dict(pedestrian.to_dict())
        f.structured_facts["vehicle_type"] = "car"
        results["pedestrian_incompatible_vehicle"] = bool(self.validate_case(f))

        return results
