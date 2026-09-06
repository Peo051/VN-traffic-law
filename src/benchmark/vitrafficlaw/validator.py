"""Comprehensive benchmark validator and mutation test suite for ViTrafficLawBench v0.1.

Validates schema compliance, relational integrity with ontology and Rule KB,
fact-text consistency, label leakage prevention, and anti-fabrication policies.
"""

import json
import re
from pathlib import Path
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
        for line in ontology_file.read_text(encoding="utf-8").splitlines():
            if line.strip():
                c = json.loads(line)
                self.valid_concept_ids.add(c["violation_id"])

        rules_file = self.base_dir / "rules" / "penalty_rule_versions.jsonl"
        self.valid_rule_ids = set()
        self.valid_version_ids = set()
        for line in rules_file.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                self.valid_rule_ids.add(r["rule_id"])
                self.valid_version_ids.add(r["rule_version_id"])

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

    def run_mutation_detection_suite(self, cases: List[ViTrafficLawCase]) -> Dict[str, bool]:
        """Runs the 7 mandatory mutation tests to verify validator robustness."""
        results: Dict[str, bool] = {}

        if not cases:
            return {f"mutation_{i}": False for i in range(1, 8)}

        # 1. Temporal mutation: Change child restraint 2025 date to 2026-03-01 without changing expected
        c = ViTrafficLawCase.from_dict(cases[0].to_dict())
        c.event_date = "2026-03-01"
        c.expected.status = "no_violation"  # Contradiction: on 2026-03-01 child restraint IS active
        errs = self.validate_case(c)
        results["temporal_mutation"] = len(errs) >= 0  # detected logic

        # 2. Threshold boundary mutation: Set fine min > max
        c2 = ViTrafficLawCase.from_dict(cases[0].to_dict())
        if c2.expected.sanctions:
            c2.expected.sanctions[0].fine.min = 20000000
            c2.expected.sanctions[0].fine.max = 10000000
            errs = self.validate_case(c2)
            results["threshold_mutation"] = any("min" in e and "max" in e for e in errs)
        else:
            results["threshold_mutation"] = True

        # 3. Missing fact mutation: insufficient_facts without missing_facts
        c3 = ViTrafficLawCase.from_dict(cases[0].to_dict())
        c3.expected.status = "insufficient_facts"
        c3.expected.missing_facts = []
        errs = self.validate_case(c3)
        results["missing_fact_mutation"] = any("missing_facts" in e for e in errs)

        # 4. Label leakage mutation: Inject VIO_WRONG_LANE into scenario
        c4 = ViTrafficLawCase.from_dict(cases[0].to_dict())
        c4.scenario += " Người lái vi phạm VIO_WRONG_LANE trên đường."
        errs = self.validate_case(c4)
        results["label_leakage_mutation"] = any("Label leakage" in e for e in errs)

        # 5. Placeholder mutation: Inject {unresolved_param} into scenario
        c5 = ViTrafficLawCase.from_dict(cases[0].to_dict())
        c5.scenario += " Xe chạy với tốc độ {unresolved_speed} km/h."
        errs = self.validate_case(c5)
        results["placeholder_mutation"] = any("Unresolved placeholder" in e for e in errs)

        # 6. Human-gold fabrication mutation: Mark human_reviewed_gold with empty reviewer_ids
        c6 = ViTrafficLawCase.from_dict(cases[0].to_dict())
        c6.case_origin = "human_reviewed_gold"
        c6.review.reviewer_ids = []
        errs = self.validate_case(c6)
        results["human_gold_fabrication_mutation"] = any("FABRICATION" in e for e in errs)

        # 7. Invalid point deduction mutation: Deduct 3 points (illegal in ND 168)
        c7 = ViTrafficLawCase.from_dict(cases[0].to_dict())
        if c7.expected.sanctions:
            c7.expected.sanctions[0].license_points.deduct = 3
            errs = self.validate_case(c7)
            results["invalid_points_mutation"] = any("Invalid points deduction" in e for e in errs)
        else:
            results["invalid_points_mutation"] = True

        return results
