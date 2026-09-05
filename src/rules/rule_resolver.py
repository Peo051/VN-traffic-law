"""Rule Resolver for ViTrafficLaw Sanction Knowledge Base.

Matches violation concepts, actors, vehicles, temporal dates, and facts
to identify applicable penalty versions and license point deductions.
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
import json
from pathlib import Path

from .models import (
    ViolationRule,
    PenaltyRuleVersion,
    LicensePointRule,
    SanctionInfo,
    LegalBasis,
    ProvenanceInfo,
    EvaluationStatus,
    ThreeValuedLogic,
)
from .evaluator import RuleEvaluator


@dataclass
class ResolutionResult:
    rule_id: str
    version_id: Optional[str] = None
    violation_id: str = ""
    status: EvaluationStatus = EvaluationStatus.NOT_APPLICABLE
    evaluation_result: Optional[ThreeValuedLogic] = None
    missing_facts: List[str] = field(default_factory=list)
    sanction: Optional[SanctionInfo] = None
    license_points: Optional[int] = None
    license_point_rule_id: Optional[str] = None
    legal_basis: Optional[LegalBasis] = None
    provenance: Optional[ProvenanceInfo] = None
    effective_from: str = ""
    effective_to: Optional[str] = None
    notes: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "version_id": self.version_id,
            "violation_id": self.violation_id,
            "status": self.status.value,
            "evaluation_result": self.evaluation_result.value if self.evaluation_result else None,
            "missing_facts": self.missing_facts,
            "sanction": self.sanction.to_dict() if self.sanction else None,
            "license_points": self.license_points,
            "license_point_rule_id": self.license_point_rule_id,
            "legal_basis": self.legal_basis.to_dict() if self.legal_basis else None,
            "provenance": self.provenance.to_dict() if self.provenance else None,
            "effective_from": self.effective_from,
            "effective_to": self.effective_to,
            "notes": self.notes,
        }


class RuleResolver:
    """Resolves applicable sanctions and license points based on facts, actor, vehicle, and date."""

    def __init__(
        self,
        rules: Optional[List[ViolationRule]] = None,
        penalty_versions: Optional[List[PenaltyRuleVersion]] = None,
        license_point_rules: Optional[List[LicensePointRule]] = None,
    ):
        self.rules: Dict[str, ViolationRule] = {r.rule_id: r for r in (rules or [])}
        self.penalty_versions: Dict[str, List[PenaltyRuleVersion]] = {}
        for pv in (penalty_versions or []):
            self.penalty_versions.setdefault(pv.rule_id, []).append(pv)
        
        self.license_point_rules = license_point_rules or []
        self.evaluator = RuleEvaluator()

    @classmethod
    def from_directory(cls, rules_dir: str = "rules") -> "RuleResolver":
        """Loads rules, versions, and point rules from jsonl files in directory."""
        dir_path = Path(rules_dir)
        rules: List[ViolationRule] = []
        penalty_versions: List[PenaltyRuleVersion] = []
        point_rules: List[LicensePointRule] = []

        rules_file = dir_path / "violation_rules.jsonl"
        if rules_file.exists():
            with open(rules_file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        rules.append(ViolationRule.from_dict(json.loads(line)))

        versions_file = dir_path / "penalty_rule_versions.jsonl"
        if versions_file.exists():
            with open(versions_file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        penalty_versions.append(PenaltyRuleVersion.from_dict(json.loads(line)))

        point_rules_file = dir_path / "license_point_rules.jsonl"
        if point_rules_file.exists():
            with open(point_rules_file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        point_rules.append(LicensePointRule.from_dict(json.loads(line)))

        return cls(rules=rules, penalty_versions=penalty_versions, license_point_rules=point_rules)

    def is_date_active(self, effective_from: str, effective_to: Optional[str], on_date: str) -> bool:
        """Checks if on_date falls within [effective_from, effective_to)."""
        if on_date < effective_from:
            return False
        if effective_to is not None and on_date >= effective_to:
            return False
        return True

    def resolve(
        self,
        violation_id: Optional[str] = None,
        on_date: str = "2025-01-01",
        facts: Optional[Dict[str, Any]] = None,
        actor: Optional[str] = None,
        vehicle: Optional[str] = None,
    ) -> List[ResolutionResult]:
        """Resolves all candidate rules against criteria and facts."""
        facts = facts or {}
        results: List[ResolutionResult] = []

        candidates: List[ViolationRule] = []
        for r in self.rules.values():
            if violation_id and r.violation_id != violation_id:
                continue
            if actor and r.actor_scope and (actor not in r.actor_scope):
                continue
            if vehicle and r.vehicle_scope and (vehicle not in r.vehicle_scope):
                continue
            candidates.append(r)

        for rule in candidates:
            # Check active penalty version for on_date
            versions = self.penalty_versions.get(rule.rule_id, [])
            active_version: Optional[PenaltyRuleVersion] = None
            for v in versions:
                if self.is_date_active(v.effective_from, v.effective_to, on_date):
                    active_version = v
                    break

            if not active_version:
                results.append(
                    ResolutionResult(
                        rule_id=rule.rule_id,
                        violation_id=rule.violation_id,
                        status=EvaluationStatus.NOT_APPLICABLE,
                        notes=[f"No active penalty version found for date {on_date}"],
                    )
                )
                continue

            # Evaluate rule conditions against facts
            eval_res = self.evaluator.evaluate(active_version.conditions, facts)

            if eval_res.result == ThreeValuedLogic.TRUE:
                # Find matching license point deduction if applicable
                pts_rule = self._resolve_license_points(active_version, on_date)
                pts_deducted = pts_rule.points_deducted if pts_rule else 0
                pts_rule_id = pts_rule.license_point_rule_id if pts_rule else None

                results.append(
                    ResolutionResult(
                        rule_id=rule.rule_id,
                        version_id=active_version.rule_version_id,
                        violation_id=rule.violation_id,
                        status=EvaluationStatus.MATCHED,
                        evaluation_result=ThreeValuedLogic.TRUE,
                        sanction=active_version.sanction,
                        license_points=pts_deducted,
                        license_point_rule_id=pts_rule_id,
                        legal_basis=active_version.legal_basis,
                        provenance=active_version.provenance,
                        effective_from=active_version.effective_from,
                        effective_to=active_version.effective_to,
                    )
                )
            elif eval_res.result == ThreeValuedLogic.UNKNOWN:
                results.append(
                    ResolutionResult(
                        rule_id=rule.rule_id,
                        version_id=active_version.rule_version_id,
                        violation_id=rule.violation_id,
                        status=EvaluationStatus.INSUFFICIENT_FACTS,
                        evaluation_result=ThreeValuedLogic.UNKNOWN,
                        missing_facts=eval_res.missing_facts,
                        effective_from=active_version.effective_from,
                        effective_to=active_version.effective_to,
                    )
                )
            else:
                results.append(
                    ResolutionResult(
                        rule_id=rule.rule_id,
                        version_id=active_version.rule_version_id,
                        violation_id=rule.violation_id,
                        status=EvaluationStatus.NOT_MATCHED,
                        evaluation_result=ThreeValuedLogic.FALSE,
                        effective_from=active_version.effective_from,
                        effective_to=active_version.effective_to,
                    )
                )

        return results

    def _resolve_license_points(
        self, active_version: PenaltyRuleVersion, on_date: str
    ) -> Optional[LicensePointRule]:
        """Resolves license point rule applicable to active penalty version on on_date."""
        prov_id = active_version.legal_basis.provision_id
        for pr in self.license_point_rules:
            if not self.is_date_active(pr.effective_from, pr.effective_to, on_date):
                continue
            if prov_id in pr.target_provisions:
                return pr
        return None
