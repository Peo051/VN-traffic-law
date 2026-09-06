"""Validator for ViTrafficLaw Sanction Rule Knowledge Base.

Performs comprehensive verification (20+ checks) covering schemas, IDs,
ontology references, conditions, sanctions, license points, provenance,
temporal consistency, and gold benchmarks.
"""

from typing import Dict, Any, List, Optional, Set
import json
from pathlib import Path
from datetime import datetime, timezone
import jsonschema

from .models import (
    ViolationRule,
    PenaltyRuleVersion,
    LicensePointRule,
    EvaluationStatus,
)
from .conflict_detector import ConflictDetector
from .rule_resolver import RuleResolver


class RuleValidator:
    """Validates the complete Sanction Rule Knowledge Base."""

    # Independent audit contract for the seven speed tiers.  This deliberately
    # lives in the validator rather than being read from the runtime builder so
    # a source mutation cannot silently redefine the expected mapping.
    SPEED_PROVENANCE_EXPECTATIONS = {
        "RULE_SPEED_CAR_TIER_01": {
            "document_id": "ND_168_2024",
            "provision_id": "ND_168_2024_ART_6_CL_3_PT_A",
            "numeric_condition": "5 <= speed_excess < 10",
            "vehicle": "car",
        },
        "RULE_SPEED_CAR_TIER_02": {
            "document_id": "ND_168_2024",
            "provision_id": "ND_168_2024_ART_6_CL_5_PT_DD",
            "numeric_condition": "10 <= speed_excess <= 20",
            "vehicle": "car",
        },
        "RULE_SPEED_CAR_TIER_03": {
            "document_id": "ND_168_2024",
            "provision_id": "ND_168_2024_ART_6_CL_6_PT_A",
            "numeric_condition": "20 < speed_excess <= 35",
            "vehicle": "car",
        },
        "RULE_SPEED_CAR_TIER_04": {
            "document_id": "ND_168_2024",
            "provision_id": "ND_168_2024_ART_6_CL_7_PT_A",
            "numeric_condition": "speed_excess > 35",
            "vehicle": "car",
        },
        "RULE_SPEED_MOTO_TIER_01": {
            "document_id": "ND_168_2024",
            "provision_id": "ND_168_2024_ART_7_CL_2_PT_B",
            "numeric_condition": "5 <= speed_excess < 10",
            "vehicle": "motorcycle",
        },
        "RULE_SPEED_MOTO_TIER_02": {
            "document_id": "ND_168_2024",
            "provision_id": "ND_168_2024_ART_7_CL_4_PT_A",
            "numeric_condition": "10 <= speed_excess <= 20",
            "vehicle": "motorcycle",
        },
        "RULE_SPEED_MOTO_TIER_03": {
            "document_id": "ND_168_2024",
            "provision_id": "ND_168_2024_ART_7_CL_8_PT_A",
            "numeric_condition": "speed_excess > 20",
            "vehicle": "motorcycle",
        },
    }

    LEGACY_SPEED_MAPPING_AUDIT = {
        "car_tier2": {
            "legacy_report_provision_id": "ND_168_2024_ART_6_CL_5_PT_I",
            "canonical_provision_id": "ND_168_2024_ART_6_CL_5_PT_DD",
            "rule_id": "RULE_SPEED_CAR_TIER_02",
        },
        "car_tier4": {
            "legacy_report_provision_id": "ND_168_2024_ART_9_CL_9_PT_A",
            "canonical_provision_id": "ND_168_2024_ART_6_CL_7_PT_A",
            "rule_id": "RULE_SPEED_CAR_TIER_04",
        },
        "moto_tier1": {
            "legacy_report_provision_id": "ND_168_2024_ART_7_CL_2_PT_A",
            "canonical_provision_id": "ND_168_2024_ART_7_CL_2_PT_B",
            "rule_id": "RULE_SPEED_MOTO_TIER_01",
        },
        "moto_tier3": {
            "legacy_report_provision_id": "ND_168_2024_ART_7_CL_7_PT_A",
            "canonical_provision_id": "ND_168_2024_ART_7_CL_8_PT_A",
            "rule_id": "RULE_SPEED_MOTO_TIER_03",
        },
    }

    def __init__(self, base_dir: str = "."):
        self.base_dir = Path(base_dir)
        self._load_reference_data()

    def _load_reference_data(self):
        """Loads schemas, ontology files, and document registry for cross-validation."""
        with open(self.base_dir / "metadata" / "violation_rule.schema.json", "r", encoding="utf-8") as f:
            self.rule_schema = json.load(f)
        with open(self.base_dir / "metadata" / "penalty_rule_version.schema.json", "r", encoding="utf-8") as f:
            self.version_schema = json.load(f)
        with open(self.base_dir / "metadata" / "license_point_rule.schema.json", "r", encoding="utf-8") as f:
            self.point_rule_schema = json.load(f)

        with open(self.base_dir / "rules" / "rule_operators.json", "r", encoding="utf-8") as f:
            ops_data = json.load(f)
            self.valid_operators: Set[str] = set()
            for cat in ["logical_operators", "comparison_operators"]:
                cat_dict = ops_data.get(cat, {})
                if isinstance(cat_dict, dict):
                    self.valid_operators.update(cat_dict.keys())

        self.valid_concepts: Set[str] = set()
        with open(self.base_dir / "ontology" / "violation_concepts.jsonl", "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    self.valid_concepts.add(json.loads(line)["violation_id"])

        with open(self.base_dir / "ontology" / "actor_types.json", "r", encoding="utf-8") as f:
            self.valid_actors = {a["actor_id"] for a in json.load(f).get("actor_types", [])}

        with open(self.base_dir / "ontology" / "vehicle_types.json", "r", encoding="utf-8") as f:
            self.valid_vehicles = {v["vehicle_id"] for v in json.load(f).get("vehicle_types", [])}

        with open(self.base_dir / "ontology" / "fact_types.json", "r", encoding="utf-8") as f:
            self.valid_facts = {fact["fact_id"] for fact in json.load(f).get("facts", [])}

        with open(self.base_dir / "metadata" / "documents.json", "r", encoding="utf-8") as f:
            doc_data = json.load(f)
            self.valid_documents = {d["document_id"] for d in doc_data.get("documents", [])}

        # Canonical provisions cache
        self.provision_ids: Set[str] = set()
        self.provisions_by_id: Dict[str, Dict[str, Any]] = {}
        for p_file in (self.base_dir / "normalized" / "documents").glob("*.jsonl"):
            with open(p_file, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        p = json.loads(line)
                        p_id = p.get("provision_id")
                        if p_id:
                            self.provision_ids.add(p_id)
                            self.provisions_by_id[p_id] = p

    def _speed_provenance_issues(
        self, penalty_versions: List[PenaltyRuleVersion]
    ) -> List[str]:
        """Checks the statutory source of every speed tier independently."""
        by_rule = {version.rule_id: version for version in penalty_versions}
        issues: List[str] = []
        for rule_id, expected in self.SPEED_PROVENANCE_EXPECTATIONS.items():
            version = by_rule.get(rule_id)
            if version is None:
                issues.append(f"{rule_id}: missing penalty version")
                continue
            actual = version.legal_basis
            if actual.document_id != expected["document_id"]:
                issues.append(
                    f"{rule_id}: document expected {expected['document_id']}, got {actual.document_id}"
                )
            if actual.provision_id != expected["provision_id"]:
                issues.append(
                    f"{rule_id}: provision expected {expected['provision_id']}, got {actual.provision_id}"
                )
        return issues

    def _license_point_provenance_issues(
        self,
        penalty_versions: List[PenaltyRuleVersion],
        license_point_rules: List[LicensePointRule],
    ) -> List[str]:
        """Checks point-rule anchors and exact behavior-to-point relationships."""
        point_by_id = {rule.license_point_rule_id: rule for rule in license_point_rules}
        issues: List[str] = []

        for point_rule in license_point_rules:
            if point_rule.provision_id not in self.provision_ids:
                issues.append(
                    f"{point_rule.license_point_rule_id}: source provision {point_rule.provision_id} is missing"
                )
            missing_targets = [
                target for target in point_rule.target_provisions if target not in self.provision_ids
            ]
            if missing_targets:
                issues.append(
                    f"{point_rule.license_point_rule_id}: missing target provisions {missing_targets}"
                )

        for version in penalty_versions:
            point_rule_id = version.sanction.license_points.rule_id
            if not point_rule_id:
                continue
            point_rule = point_by_id.get(point_rule_id)
            if point_rule is None:
                issues.append(f"{version.rule_version_id}: unknown point rule {point_rule_id}")
                continue
            if version.legal_basis.provision_id not in point_rule.target_provisions:
                issues.append(
                    f"{version.rule_version_id}: behavior source {version.legal_basis.provision_id} "
                    f"is not targeted by {point_rule_id}"
                )
            if version.legal_basis.document_id != point_rule.document_id:
                issues.append(
                    f"{version.rule_version_id}: document {version.legal_basis.document_id} "
                    f"does not match {point_rule_id} document {point_rule.document_id}"
                )
        return issues

    def _license_point_scope_report(
        self, license_point_rules: List[LicensePointRule]
    ) -> Dict[str, Any]:
        target_provisions = sorted({
            target for rule in license_point_rules for target in rule.target_provisions
        })
        return {
            "whole_decree_point_provisions": "not exhaustively enumerated in Phase C1.1",
            "current_rule_kb_target_provisions_count": len(target_provisions),
            "runtime_point_rule_records": len(license_point_rules),
            "distinct_point_values_current_rule_kb": sorted({
                rule.points_deducted for rule in license_point_rules
            }),
            "target_provision_ids": target_provisions,
        }

    def _speed_provenance_report(
        self, penalty_versions: List[PenaltyRuleVersion]
    ) -> List[Dict[str, Any]]:
        rows = []
        for rule_id, expected in self.SPEED_PROVENANCE_EXPECTATIONS.items():
            version = next((v for v in penalty_versions if v.rule_id == rule_id), None)
            if version is None:
                rows.append({"rule_id": rule_id, "status": "MISSING"})
                continue
            fine = version.sanction.fine
            rows.append({
                "rule_id": rule_id,
                "rule_version_id": version.rule_version_id,
                "vehicle": expected["vehicle"],
                "numeric_condition": expected["numeric_condition"],
                "document_id": version.legal_basis.document_id,
                "provision_id": version.legal_basis.provision_id,
                "expected_document_id": expected["document_id"],
                "expected_provision_id": expected["provision_id"],
                "fine_min": fine.min,
                "fine_max": fine.max,
                "license_point_rule_id": version.sanction.license_points.rule_id,
                "status": "PASS" if (
                    version.legal_basis.document_id == expected["document_id"]
                    and version.legal_basis.provision_id == expected["provision_id"]
                ) else "FAIL",
            })
        return rows

    def _legacy_speed_mapping_report(self) -> List[Dict[str, Any]]:
        return [
            {
                "mapping": mapping_name,
                **mapping,
                "status": "report_only_mismatch",
                "note": "Legacy label is not the canonical source of this speed tier.",
            }
            for mapping_name, mapping in self.LEGACY_SPEED_MAPPING_AUDIT.items()
        ]

    def _license_point_provenance_report(
        self,
        penalty_versions: List[PenaltyRuleVersion],
        license_point_rules: List[LicensePointRule],
    ) -> List[Dict[str, Any]]:
        rows = []
        for point_rule in license_point_rules:
            mapped_rule_ids = sorted({
                version.rule_id
                for version in penalty_versions
                if version.sanction.license_points.rule_id == point_rule.license_point_rule_id
            })
            mapped_violation_ids = sorted({
                version.violation_id
                for version in penalty_versions
                if version.sanction.license_points.rule_id == point_rule.license_point_rule_id
            })
            rows.append({
                "license_point_rule_id": point_rule.license_point_rule_id,
                "points_deducted": point_rule.points_deducted,
                "document_id": point_rule.document_id,
                "provision_id": point_rule.provision_id,
                "source_behavior_provision_ids": list(point_rule.target_provisions),
                "mapped_rule_ids": mapped_rule_ids,
                "mapped_violation_ids": mapped_violation_ids,
                "vehicle_scope": list(point_rule.vehicle_scope),
            })
        return rows

    def _article_13_clause_13_audit(
        self,
        penalty_versions: List[PenaltyRuleVersion],
        license_point_rules: List[LicensePointRule],
    ) -> Dict[str, Any]:
        runtime_rule_id = "RULE_PT_ND168_ART13_CL13_PT_B"
        runtime_rule = next(
            (rule for rule in license_point_rules if rule.license_point_rule_id == runtime_rule_id),
            None,
        )
        article = self.provisions_by_id.get("ND_168_2024_ART_13", {})
        clause_a = self.provisions_by_id.get("ND_168_2024_ART_13_CL_13_PT_A", {})
        clause_b = self.provisions_by_id.get("ND_168_2024_ART_13_CL_13_PT_B", {})
        runtime_violation_ids = sorted({
            version.violation_id
            for version in penalty_versions
            if version.sanction.license_points.rule_id == runtime_rule_id
        })
        return {
            "requested_rule_id": "RULE_PT_ND168_ART13_CL13_PT_A",
            "requested_rule_present": any(
                rule.license_point_rule_id == "RULE_PT_ND168_ART13_CL13_PT_A"
                for rule in license_point_rules
            ),
            "runtime_rule_id": runtime_rule_id if runtime_rule else None,
            "runtime_rule_present": runtime_rule is not None,
            "runtime_points_deducted": runtime_rule.points_deducted if runtime_rule else None,
            "runtime_violation_ids": runtime_violation_ids,
            "article_title": article.get("title"),
            "runtime_vehicle_scope": list(runtime_rule.vehicle_scope) if runtime_rule else [],
            "runtime_source_behavior_provision_ids": (
                list(runtime_rule.target_provisions) if runtime_rule else []
            ),
            "clause_13_point_a_source_text": clause_a.get("text"),
            "clause_13_point_b_source_text": clause_b.get("text"),
            "assessment": (
                "Runtime uses Article 13 Clause 13(b) for the car-scoped Article 13 Clause 8(b) "
                "behavior. The requested Clause 13(a) runtime ID is not present; no broader "
                "máy kéo/xe máy chuyên dùng classification is asserted."
            ),
        }

    def validate_rules(
        self,
        rules: List[ViolationRule],
        penalty_versions: List[PenaltyRuleVersion],
        license_point_rules: List[LicensePointRule],
        gold_cases: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Runs all 20 validation checks and returns comprehensive report."""
        report: Dict[str, Any] = {
            "status": "PASS",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "checks": {},
            "summary": {
                "total_rules": len(rules),
                "total_penalty_versions": len(penalty_versions),
                "total_license_point_rules": len(license_point_rules),
                "errors_count": 0,
                "warnings_count": 0,
            },
            "errors": [],
            "warnings": [],
        }
        report["license_point_scope"] = self._license_point_scope_report(license_point_rules)
        report["speed_sanction_provenance"] = self._speed_provenance_report(penalty_versions)
        report["legacy_speed_mapping_audit"] = self._legacy_speed_mapping_report()
        report["license_point_provenance"] = self._license_point_provenance_report(
            penalty_versions, license_point_rules
        )
        report["article_13_clause_13_audit"] = self._article_13_clause_13_audit(
            penalty_versions, license_point_rules
        )

        def record_check(name: str, passed: bool, error_msg: Optional[str] = None):
            report["checks"][name] = "PASS" if passed else "FAIL"
            if not passed and error_msg:
                report["status"] = "FAIL"
                report["summary"]["errors_count"] += 1
                report["errors"].append({"check": name, "message": error_msg})

        # 1. Schema: violation rules
        schema_errs = []
        for r in rules:
            try:
                jsonschema.validate(instance=r.to_dict(), schema=self.rule_schema)
            except jsonschema.ValidationError as e:
                schema_errs.append(f"Rule {r.rule_id}: {e.message}")
        record_check("rule_schema_valid", len(schema_errs) == 0, "; ".join(schema_errs[:3]))

        # 2. Schema: penalty versions
        v_schema_errs = []
        for v in penalty_versions:
            try:
                jsonschema.validate(instance=v.to_dict(), schema=self.version_schema)
            except jsonschema.ValidationError as e:
                v_schema_errs.append(f"Version {v.rule_version_id}: {e.message}")
        record_check("penalty_version_schema_valid", len(v_schema_errs) == 0, "; ".join(v_schema_errs[:3]))

        # 3. Schema: license point rules
        lp_schema_errs = []
        for lp in license_point_rules:
            try:
                jsonschema.validate(instance=lp.to_dict(), schema=self.point_rule_schema)
            except jsonschema.ValidationError as e:
                lp_schema_errs.append(f"PointRule {lp.license_point_rule_id}: {e.message}")
        record_check("license_point_schema_valid", len(lp_schema_errs) == 0, "; ".join(lp_schema_errs[:3]))

        # 4. Unique Rule IDs
        rule_ids = [r.rule_id for r in rules]
        dup_rules = [x for x in rule_ids if rule_ids.count(x) > 1]
        record_check("unique_rule_ids", len(dup_rules) == 0, f"Duplicate rule IDs: {set(dup_rules)}")

        # 5. Unique Version IDs
        v_ids = [v.rule_version_id for v in penalty_versions]
        dup_v = [x for x in v_ids if v_ids.count(x) > 1]
        record_check("unique_version_ids", len(dup_v) == 0, f"Duplicate version IDs: {set(dup_v)}")

        # 6. Unique Point Rule IDs
        lp_ids = [lp.license_point_rule_id for lp in license_point_rules]
        dup_lp = [x for x in lp_ids if lp_ids.count(x) > 1]
        record_check("unique_point_rule_ids", len(dup_lp) == 0, f"Duplicate point rule IDs: {set(dup_lp)}")

        # 7. Concept IDs exist in ontology
        bad_concepts = [r.violation_id for r in rules if r.violation_id not in self.valid_concepts]
        record_check("concept_id_exists", len(bad_concepts) == 0, f"Invalid concepts: {set(bad_concepts)}")

        # 8. Valid Actor Types
        bad_actors = []
        for r in rules:
            for a in r.actor_scope:
                if a not in self.valid_actors:
                    bad_actors.append(f"{r.rule_id}: {a}")
        record_check("valid_actor_types", len(bad_actors) == 0, f"Invalid actors: {set(bad_actors)}")

        # 9. Valid Vehicle Categories
        bad_vehs = []
        for r in rules:
            for vh in r.vehicle_scope:
                if vh not in self.valid_vehicles:
                    bad_vehs.append(f"{r.rule_id}: {vh}")
        record_check("valid_vehicle_categories", len(bad_vehs) == 0, f"Invalid vehicle categories: {set(bad_vehs)}")

        # 10 & 11. Valid Fact Types and Operators in Conditions
        bad_facts: Set[str] = set()
        bad_ops: Set[str] = set()

        def inspect_condition_node(node: Dict[str, Any]):
            if not isinstance(node, dict):
                return
            for key, val in node.items():
                if key in ("all", "any"):
                    if isinstance(val, list):
                        for item in val:
                            inspect_condition_node(item)
                elif key == "not":
                    inspect_condition_node(val)
                elif key == "fact":
                    if val not in self.valid_facts:
                        bad_facts.add(val)
                elif key == "operator":
                    if val not in self.valid_operators:
                        bad_ops.add(val)

        for v in penalty_versions:
            inspect_condition_node(v.conditions)

        record_check("valid_fact_types", len(bad_facts) == 0, f"Invalid facts used: {bad_facts}")
        record_check("valid_operators", len(bad_ops) == 0, f"Invalid operators used: {bad_ops}")

        # 12. Fine ranges validity (min <= max, positive integers or null/0)
        bad_fines = []
        for v in penalty_versions:
            f = v.sanction.fine
            if f.applicable:
                if f.min is not None and f.max is not None:
                    if f.min > f.max:
                        bad_fines.append(f"{v.rule_version_id}: min ({f.min}) > max ({f.max})")
                    if f.min < 0 or f.max < 0:
                        bad_fines.append(f"{v.rule_version_id}: negative fine amount")
            else:
                if f.min is not None or f.max is not None:
                    bad_fines.append(f"{v.rule_version_id}: applicable=false but fine amounts are not null")
        record_check("fine_ranges_valid", len(bad_fines) == 0, "; ".join(bad_fines[:3]))

        # 13. License points validity (0 <= points <= 12)
        bad_points = []
        for lp in license_point_rules:
            if not (0 <= lp.points_deducted <= 12):
                bad_points.append(f"{lp.license_point_rule_id}: invalid points {lp.points_deducted}")
        record_check("points_valid", len(bad_points) == 0, "; ".join(bad_points[:3]))

        # 14. Temporal intervals valid
        bad_dates = []
        for v in penalty_versions:
            try:
                d_from = datetime.fromisoformat(v.effective_from)
                if v.effective_to:
                    d_to = datetime.fromisoformat(v.effective_to)
                    if d_from >= d_to:
                        bad_dates.append(f"{v.rule_version_id}: effective_from ({v.effective_from}) >= effective_to ({v.effective_to})")
            except Exception as e:
                bad_dates.append(f"{v.rule_version_id}: invalid date format ({e})")
        record_check("temporal_intervals_valid", len(bad_dates) == 0, "; ".join(bad_dates[:3]))

        # 15. No temporal overlaps
        conflict_detector = ConflictDetector(rules, penalty_versions, license_point_rules)
        conflict_issues = conflict_detector.detect_all()
        overlap_errors = [c for c in conflict_issues if c.conflict_type == "TEMPORAL_OVERLAP"]
        record_check("no_temporal_overlaps", len(overlap_errors) == 0, f"{len(overlap_errors)} temporal overlaps found")

        # 16. No condition overlaps (within same scope and fact)
        cond_overlap_errors = [c for c in conflict_issues if c.conflict_type == "CONDITION_OVERLAP"]
        record_check("no_condition_overlaps", len(cond_overlap_errors) == 0, f"{len(cond_overlap_errors)} condition overlaps found")

        # Gaps check (warning)
        gaps = [c for c in conflict_issues if c.conflict_type == "NUMERICAL_GAP"]
        if gaps:
            report["summary"]["warnings_count"] += len(gaps)
            report["warnings"].extend([g.to_dict() for g in gaps])

        # 17. Provenance anchors exist (document_id in registry)
        bad_docs = []
        for v in penalty_versions:
            if v.legal_basis.document_id not in self.valid_documents:
                bad_docs.append(f"{v.rule_version_id}: unknown doc {v.legal_basis.document_id}")
        for lp in license_point_rules:
            if lp.document_id not in self.valid_documents:
                bad_docs.append(f"{lp.license_point_rule_id}: unknown doc {lp.document_id}")
        record_check("provenance_anchors_exist", len(bad_docs) == 0, "; ".join(bad_docs[:3]))

        # 18. Exact statutory provenance and behavior-to-point relationships
        speed_provenance_issues = self._speed_provenance_issues(penalty_versions)
        record_check(
            "speed_sanction_provenance_exact",
            len(speed_provenance_issues) == 0,
            "; ".join(speed_provenance_issues[:3]),
        )
        point_provenance_issues = self._license_point_provenance_issues(
            penalty_versions, license_point_rules
        )
        record_check(
            "license_point_behavior_provenance",
            len(point_provenance_issues) == 0,
            "; ".join(point_provenance_issues[:3]),
        )

        # 19. Evaluator resilience check
        eval_errs = []
        resolver = RuleResolver(rules, penalty_versions, license_point_rules)
        try:
            sample_facts = {
                "speed_excess": 12.5,
                "alcohol_concentration_breath": 0.35,
                "alcohol_concentration_blood": 65.0,
                "passenger_count": 3,
                "child_age": 8,
                "child_height": 130,
            }
            res = resolver.resolve(violation_id=None, on_date="2025-06-01", facts=sample_facts)
            if not res:
                eval_errs.append("Resolver returned 0 results for sample facts")
        except Exception as e:
            eval_errs.append(f"Resolver crash: {e}")
        record_check("evaluator_resilience", len(eval_errs) == 0, "; ".join(eval_errs))

        # 20. Coverage completeness (rules map to covered concepts)
        covered_concepts = {r.violation_id for r in rules}
        record_check("coverage_completeness", len(covered_concepts) >= 40, f"Covered concepts: {len(covered_concepts)}/44")

        # 21. Gold benchmark consistency
        if gold_cases:
            gold_fails = []
            for idx, case in enumerate(gold_cases):
                cid = case.get("case_id", f"case_{idx}")
                v_id = case.get("violation_concept_id")
                on_date = case.get("on_date", "2025-01-01")
                facts = case.get("facts", {})
                actor = case.get("actor")
                vehicle = case.get("vehicle")
                expected_status = case.get("expected_status")
                expected_min = case.get("expected_fine_min")
                expected_max = case.get("expected_fine_max")
                expected_pts = case.get("expected_license_points")

                res_list = resolver.resolve(
                    violation_id=v_id, on_date=on_date, facts=facts, actor=actor, vehicle=vehicle
                )
                matched = [r for r in res_list if r.status == EvaluationStatus.MATCHED]

                if expected_status == "MATCHED":
                    if not matched:
                        gold_fails.append(f"{cid}: Expected MATCHED but got none")
                        continue
                    m = matched[0]
                    if expected_min is not None and m.sanction and m.sanction.fine:
                        if m.sanction.fine.min != expected_min:
                            gold_fails.append(f"{cid}: Fine min expected {expected_min}, got {m.sanction.fine.min}")
                    if expected_max is not None and m.sanction and m.sanction.fine:
                        if m.sanction.fine.max != expected_max:
                            gold_fails.append(f"{cid}: Fine max expected {expected_max}, got {m.sanction.fine.max}")
                    if expected_pts is not None and m.license_points != expected_pts:
                        gold_fails.append(f"{cid}: Points expected {expected_pts}, got {m.license_points}")
                    expected_rule = case.get("expected_rule_id")
                    if expected_rule and m.rule_id != expected_rule:
                        gold_fails.append(f"{cid}: Rule expected {expected_rule}, got {m.rule_id}")
                    expected_prov = case.get("expected_provision_id")
                    if expected_prov and m.legal_basis and m.legal_basis.provision_id != expected_prov:
                        gold_fails.append(f"{cid}: Provision expected {expected_prov}, got {m.legal_basis.provision_id}")
                    if "expected_document_id" in case:
                        actual_document = m.legal_basis.document_id if m.legal_basis else None
                        if actual_document != case["expected_document_id"]:
                            gold_fails.append(
                                f"{cid}: Document expected {case['expected_document_id']}, got {actual_document}"
                            )
                    if "expected_point_rule_source" in case:
                        if m.license_point_rule_id != case["expected_point_rule_source"]:
                            gold_fails.append(
                                f"{cid}: Point rule expected {case['expected_point_rule_source']}, "
                                f"got {m.license_point_rule_id}"
                            )
                elif expected_status == "INSUFFICIENT_FACTS":
                    unknowns = [r for r in res_list if r.status == EvaluationStatus.INSUFFICIENT_FACTS]
                    if not unknowns:
                        gold_fails.append(f"{cid}: Expected INSUFFICIENT_FACTS but got none")
                elif expected_status == "NOT_MATCHED":
                    if matched:
                        gold_fails.append(f"{cid}: Expected NOT_MATCHED but got matched rule {matched[0].rule_id}")

            record_check("gold_benchmark_consistency", len(gold_fails) == 0, "; ".join(gold_fails[:3]))
        else:
            record_check("gold_benchmark_consistency", True, None)

        # 22. Mutation detection checks (12 required mutation tests)
        mutation_results = self.run_mutation_detection_suite(rules, penalty_versions, license_point_rules)
        all_detected = all(mutation_results.values())
        failed_mutations = [m for m, detected in mutation_results.items() if not detected]
        record_check(
            "mutation_tests_detected",
            all_detected,
            f"Undetected mutations: {', '.join(failed_mutations)}" if failed_mutations else None,
        )

        return report

    def run_mutation_detection_suite(
        self,
        rules: List[ViolationRule],
        penalty_versions: List[PenaltyRuleVersion],
        license_point_rules: List[LicensePointRule],
    ) -> Dict[str, bool]:
        """Runs the mandatory semantic and provenance mutations."""
        import copy
        results: Dict[str, bool] = {}

        # 1. speed-5 inclusivity (5 changed from inclusive gte to exclusive gt)
        mut_versions = copy.deepcopy(penalty_versions)
        for v in mut_versions:
            if v.rule_id == "RULE_SPEED_CAR_TIER_01":
                v.conditions = {"all": [
                    {"fact": "speed_excess", "operator": "gt", "value": 5.0},
                    {"fact": "speed_excess", "operator": "lt", "value": 10.0}
                ]}
        resolver = RuleResolver(rules, mut_versions, license_point_rules)
        res = resolver.resolve("VIO_SPEED_EXCEED_LIMIT", "2025-06-01", {"speed_excess": 5.0}, actor="driver", vehicle="car")
        matched = [r for r in res if r.status == EvaluationStatus.MATCHED]
        results["speed_5_inclusivity"] = len(matched) == 0

        # 2. speed-10 ownership (10 assigned to lower tier <= 10)
        mut_versions = copy.deepcopy(penalty_versions)
        for v in mut_versions:
            if v.rule_id == "RULE_SPEED_CAR_TIER_01":
                v.conditions = {"all": [
                    {"fact": "speed_excess", "operator": "gte", "value": 5.0},
                    {"fact": "speed_excess", "operator": "lte", "value": 10.0}
                ]}
        resolver = RuleResolver(rules, mut_versions, license_point_rules)
        res = resolver.resolve("VIO_SPEED_EXCEED_LIMIT", "2025-06-01", {"speed_excess": 10.0}, actor="driver", vehicle="car")
        matched = [r for r in res if r.status == EvaluationStatus.MATCHED]
        results["speed_10_ownership"] = any(r.rule_id == "RULE_SPEED_CAR_TIER_01" for r in matched)

        # 3. child initial-effective date (2026-01-01 changed to 2025-01-01)
        mut_versions = copy.deepcopy(penalty_versions)
        for v in mut_versions:
            if v.rule_id == "RULE_CHILD_RESTRAINT_CAR_RESTRAINT" and v.version_number == 1:
                v.effective_from = "2025-01-01"
        resolver = RuleResolver(rules, mut_versions, license_point_rules)
        res = resolver.resolve(
            "VIO_CHILD_RESTRAINT_NONCOMPLIANCE", "2025-12-31",
            {"child_age": 8, "child_height": 1.2, "child_restraint_used": False},
            actor="driver", vehicle="car"
        )
        matched = [r for r in res if r.status == EvaluationStatus.MATCHED]
        results["child_initial_effective_date"] = len(matched) > 0

        # 4. ND238 early start (V2 starts one day early on 2026-08-14)
        mut_versions = copy.deepcopy(penalty_versions)
        for v in mut_versions:
            if v.rule_id == "RULE_CHILD_RESTRAINT_CAR_RESTRAINT":
                if v.version_number == 1:
                    v.effective_to = "2026-08-14"
                elif v.version_number == 2:
                    v.effective_from = "2026-08-14"
        resolver = RuleResolver(rules, mut_versions, license_point_rules)
        res = resolver.resolve(
            "VIO_CHILD_RESTRAINT_NONCOMPLIANCE", "2026-08-14",
            {"child_age": 8, "child_height": 1.2, "child_restraint_used": False},
            actor="driver", vehicle="car"
        )
        matched = [r for r in res if r.status == EvaluationStatus.MATCHED]
        results["nd238_early_start"] = any(r.version_id == "RULE_CHILD_RESTRAINT_CAR_RESTRAINT_V2" for r in matched)

        # 5. fine mutation (fine amount altered)
        mut_versions = copy.deepcopy(penalty_versions)
        for v in mut_versions:
            if v.rule_id == "RULE_SPEED_CAR_TIER_01":
                v.sanction.fine.min = 500000
        resolver = RuleResolver(rules, mut_versions, license_point_rules)
        res = resolver.resolve("VIO_SPEED_EXCEED_LIMIT", "2025-06-01", {"speed_excess": 5.0}, actor="driver", vehicle="car")
        matched = [r for r in res if r.status == EvaluationStatus.MATCHED]
        results["fine_mutation"] = any(r.sanction.fine.min != 800000 for r in matched)

        # 6. point mutation (point deduction altered 4 -> 2)
        mut_pts = copy.deepcopy(license_point_rules)
        for p in mut_pts:
            if p.license_point_rule_id == "RULE_PT_ND168_ART6_CL16_PT_B":
                p.points_deducted = 2
        resolver = RuleResolver(rules, penalty_versions, mut_pts)
        res = resolver.resolve("VIO_SPEED_EXCEED_LIMIT", "2025-06-01", {"speed_excess": 25.0}, actor="driver", vehicle="car")
        matched = [r for r in res if r.status == EvaluationStatus.MATCHED]
        results["point_mutation"] = any(r.license_points != 4 for r in matched)

        # 7. wrong point-source mutation (point-rule legal source changed to wrong clause)
        mut_pts = copy.deepcopy(license_point_rules)
        for p in mut_pts:
            if p.license_point_rule_id == "RULE_PT_ND168_ART6_CL16_PT_A":
                p.provision_id = "ND_168_2024_ART_6_CL_99"
        results["wrong_point_source_mutation"] = any(p.provision_id not in self.provision_ids for p in mut_pts)

        # 8. Car tier 2 sanction source mutation (đ -> i)
        mut_versions = copy.deepcopy(penalty_versions)
        for v in mut_versions:
            if v.rule_id == "RULE_SPEED_CAR_TIER_02":
                v.legal_basis.provision_id = "ND_168_2024_ART_6_CL_5_PT_I"
        results["car_tier2_source_mutation"] = bool(self._speed_provenance_issues(mut_versions))

        # 9. Car tier 4 sanction source mutation (Art 6 Cl 7(a) -> Art 6 Cl 9(a))
        mut_versions = copy.deepcopy(penalty_versions)
        for v in mut_versions:
            if v.rule_id == "RULE_SPEED_CAR_TIER_04":
                v.legal_basis.provision_id = "ND_168_2024_ART_9_CL_9_PT_A"
        results["car_tier4_source_mutation"] = bool(self._speed_provenance_issues(mut_versions))

        # 10. Motorcycle tier 1 sanction source mutation (b -> a)
        mut_versions = copy.deepcopy(penalty_versions)
        for v in mut_versions:
            if v.rule_id == "RULE_SPEED_MOTO_TIER_01":
                v.legal_basis.provision_id = "ND_168_2024_ART_7_CL_2_PT_A"
        results["moto_tier1_source_mutation"] = bool(self._speed_provenance_issues(mut_versions))

        # 11. Motorcycle tier 3 sanction source mutation (Art 7 Cl 8(a) -> Cl 7(a))
        mut_versions = copy.deepcopy(penalty_versions)
        for v in mut_versions:
            if v.rule_id == "RULE_SPEED_MOTO_TIER_03":
                v.legal_basis.provision_id = "ND_168_2024_ART_7_CL_7_PT_A"
        results["moto_tier3_source_mutation"] = bool(self._speed_provenance_issues(mut_versions))

        # 12. Point behavior reference mutation: remove the car 10-20 km/h source
        # from the two-point rule.  The linked penalty version must now fail.
        mut_pts = copy.deepcopy(license_point_rules)
        for point_rule in mut_pts:
            if point_rule.license_point_rule_id == "RULE_PT_ND168_ART6_CL16_PT_A":
                point_rule.target_provisions = [
                    target for target in point_rule.target_provisions
                    if target != "ND_168_2024_ART_6_CL_5_PT_DD"
                ]
        results["point_behavior_source_mutation"] = bool(
            self._license_point_provenance_issues(penalty_versions, mut_pts)
        )

        return results
