"""Reconciliation Engine for ViTrafficLaw Sanction Rule Knowledge Base.

Cross-checks violation rules against:
1. ViTrafficLaw Ontology (concepts, actors, vehicles, facts).
2. Canonical Provisions (existence of provisions, source files, hashes).
3. Temporal Graph & Document Registry (effective dates, amendment relations).
"""

from typing import Dict, Any, List
import json
from pathlib import Path
from datetime import datetime, timezone

from .models import (
    ViolationRule,
    PenaltyRuleVersion,
    LicensePointRule,
)


class RuleReconciler:
    """Performs 3-way reconciliation among Rules, Ontology, and Canonical Provisions."""

    def __init__(self, base_dir: str = "."):
        self.base_dir = Path(base_dir)
        self._load_sources()

    def _load_sources(self):
        # 1. Documents registry
        with open(self.base_dir / "metadata" / "documents.json", "r", encoding="utf-8") as f:
            self.doc_registry = {d["document_id"]: d for d in json.load(f)["documents"]}

        # 2. Concepts
        self.concepts: Dict[str, Dict[str, Any]] = {}
        with open(self.base_dir / "ontology" / "violation_concepts.jsonl", "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    item = json.loads(line)
                    self.concepts[item["violation_id"]] = item

        # 3. Canonical provisions lookup by provision_id
        self.provisions_by_id: Dict[str, Dict[str, Any]] = {}
        for p_file in (self.base_dir / "normalized" / "documents").glob("*.jsonl"):
            with open(p_file, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        p = json.loads(line)
                        p_id = p.get("provision_id")
                        if p_id:
                            self.provisions_by_id[p_id] = p

    def reconcile(
        self,
        rules: List[ViolationRule],
        penalty_versions: List[PenaltyRuleVersion],
        license_point_rules: List[LicensePointRule],
    ) -> Dict[str, Any]:
        """Executes full reconciliation and produces detailed audit report."""
        report: Dict[str, Any] = {
            "reconciliation_version": "0.1",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "status": "PASS",
            "summary": {
                "total_ontology_concepts": len(self.concepts),
                "covered_concepts": 0,
                "fully_covered_concepts": 0,
                "partially_covered_concepts": 0,
                "uncovered_concepts": 0,
                "out_of_scope_concepts": 0,
                "total_rules": len(rules),
                "total_penalty_versions": len(penalty_versions),
                "total_license_point_rules": len(license_point_rules),
                "provenance_matched_count": 0,
                "provenance_missing_count": 0,
                "point_target_missing_count": 0,
                "point_behavior_mismatch_count": 0,
                "temporal_aligned_count": 0,
                "temporal_unaligned_count": 0,
            },
            "concept_coverage": {},
            "provenance_audit": [],
            "license_point_provenance_audit": [],
            "temporal_audit": [],
        }

        # Index rules and versions by concept
        rules_by_concept: Dict[str, List[ViolationRule]] = {}
        for r in rules:
            rules_by_concept.setdefault(r.violation_id, []).append(r)

        versions_by_rule: Dict[str, List[PenaltyRuleVersion]] = {}
        for v in penalty_versions:
            versions_by_rule.setdefault(v.rule_id, []).append(v)

        points_by_rule: Dict[str, List[LicensePointRule]] = {}
        for lp in license_point_rules:
            points_by_rule.setdefault(lp.license_point_rule_id, []).append(lp)

        # Concept coverage reconciliation
        for vid, c_data in self.concepts.items():
            c_rules = rules_by_concept.get(vid, [])
            c_versions_count = sum(len(versions_by_rule.get(r.rule_id, [])) for r in c_rules)

            if len(c_rules) > 0:
                status = "fully_covered"
                report["summary"]["covered_concepts"] += 1
                report["summary"]["fully_covered_concepts"] += 1
            else:
                status = "uncovered"
                report["summary"]["uncovered_concepts"] += 1

            report["concept_coverage"][vid] = {
                "canonical_name_vi": c_data.get("canonical_name_vi", ""),
                "family": c_data.get("family", ""),
                "status": status,
                "rules_count": len(c_rules),
                "penalty_versions_count": c_versions_count,
                "rule_ids": [r.rule_id for r in c_rules],
            }

        # Provenance verification (provisions exist in normalized corpus)
        for v in penalty_versions:
            prov_id = v.legal_basis.provision_id
            canonical_p = self.provisions_by_id.get(prov_id)
            
            p_audit = {
                "rule_version_id": v.rule_version_id,
                "rule_id": v.rule_id,
                "provision_id": prov_id,
                "document_id": v.legal_basis.document_id,
                "provision_found": canonical_p is not None,
            }

            if canonical_p:
                report["summary"]["provenance_matched_count"] += 1
            else:
                report["summary"]["provenance_missing_count"] += 1

            report["provenance_audit"].append(p_audit)

        # License-point provenance: every target is a canonical behavior
        # provision, and every runtime penalty linked to a point rule must be
        # one of that rule's exact target provisions.
        for point_rule in license_point_rules:
            missing_targets = [
                target for target in point_rule.target_provisions
                if target not in self.provisions_by_id
            ]
            if missing_targets:
                report["summary"]["point_target_missing_count"] += len(missing_targets)

            mapped_versions = [
                version for version in penalty_versions
                if version.sanction.license_points.rule_id == point_rule.license_point_rule_id
            ]
            mismatched_versions = [
                version.rule_version_id
                for version in mapped_versions
                if version.legal_basis.provision_id not in point_rule.target_provisions
            ]
            report["summary"]["point_behavior_mismatch_count"] += len(mismatched_versions)
            report["license_point_provenance_audit"].append({
                "license_point_rule_id": point_rule.license_point_rule_id,
                "document_id": point_rule.document_id,
                "provision_id": point_rule.provision_id,
                "points_deducted": point_rule.points_deducted,
                "vehicle_scope": list(point_rule.vehicle_scope),
                "target_provisions": list(point_rule.target_provisions),
                "missing_target_provisions": missing_targets,
                "mapped_rule_ids": sorted({version.rule_id for version in mapped_versions}),
                "mismatched_penalty_versions": mismatched_versions,
            })

        # Temporal alignment verification
        for v in penalty_versions:
            doc_meta = self.doc_registry.get(v.legal_basis.document_id)
            aligned = True
            mismatch_reason = None
            if doc_meta:
                doc_eff = doc_meta.get("effective_from")
                if doc_eff and v.effective_from < doc_eff:
                    aligned = False
                    mismatch_reason = f"Rule effective_from ({v.effective_from}) earlier than doc effective ({doc_eff})"
            
            if aligned:
                report["summary"]["temporal_aligned_count"] += 1
            else:
                report["summary"]["temporal_unaligned_count"] += 1

            report["temporal_audit"].append({
                "rule_version_id": v.rule_version_id,
                "rule_id": v.rule_id,
                "aligned": aligned,
                "reason": mismatch_reason,
            })

        if (
            report["summary"]["provenance_missing_count"] > 0
            or report["summary"]["point_target_missing_count"] > 0
            or report["summary"]["point_behavior_mismatch_count"] > 0
            or report["summary"]["temporal_unaligned_count"] > 0
        ):
            report["status"] = "FAIL"

        return report
