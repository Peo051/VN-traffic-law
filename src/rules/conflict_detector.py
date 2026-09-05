"""Conflict Detector for ViTrafficLaw Sanction Knowledge Base.

Detects temporal overlaps, condition space overlaps, numerical gaps,
and contradiction anomalies across violation rules and penalty versions.
"""

from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from decimal import Decimal

from .models import (
    ViolationRule,
    PenaltyRuleVersion,
    LicensePointRule,
)


@dataclass
class ConflictIssue:
    conflict_type: str  # TEMPORAL_OVERLAP, CONDITION_OVERLAP, NUMERICAL_GAP, SANCTION_CONTRADICTION
    severity: str       # ERROR, WARNING
    rule_ids: List[str]
    description: str
    details: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "conflict_type": self.conflict_type,
            "severity": self.severity,
            "rule_ids": self.rule_ids,
            "description": self.description,
            "details": self.details,
        }


class ConflictDetector:
    """Detects conflicts and anomalies across violation rules."""

    def __init__(
        self,
        rules: List[ViolationRule],
        penalty_versions: List[PenaltyRuleVersion],
        license_point_rules: Optional[List[LicensePointRule]] = None,
    ):
        self.rules = rules
        self.rules_by_id = {r.rule_id: r for r in rules}
        self.penalty_versions = penalty_versions
        self.license_point_rules = license_point_rules or []

    def detect_all(self) -> List[ConflictIssue]:
        """Runs all conflict detection routines and returns discovered issues."""
        issues: List[ConflictIssue] = []
        issues.extend(self.detect_temporal_overlaps_in_versions())
        issues.extend(self.detect_temporal_overlaps_in_license_points())
        issues.extend(self.detect_condition_overlaps_in_same_scope())
        issues.extend(self.detect_numerical_gaps())
        return issues

    def _intervals_overlap(
        self, start_a: str, end_a: Optional[str], start_b: str, end_b: Optional[str]
    ) -> bool:
        """Checks if two half-open intervals [start_a, end_a) and [start_b, end_b) overlap."""
        if end_a is not None and start_b >= end_a:
            return False
        if end_b is not None and start_a >= end_b:
            return False
        return True

    def detect_temporal_overlaps_in_versions(self) -> List[ConflictIssue]:
        """Checks if multiple penalty versions of the same rule have overlapping effective intervals."""
        issues: List[ConflictIssue] = []
        versions_by_rule: Dict[str, List[PenaltyRuleVersion]] = {}
        for pv in self.penalty_versions:
            versions_by_rule.setdefault(pv.rule_id, []).append(pv)

        for rule_id, versions in versions_by_rule.items():
            n = len(versions)
            for i in range(n):
                for j in range(i + 1, n):
                    v1, v2 = versions[i], versions[j]
                    if self._intervals_overlap(
                        v1.effective_from, v1.effective_to, v2.effective_from, v2.effective_to
                    ):
                        issues.append(
                            ConflictIssue(
                                conflict_type="TEMPORAL_OVERLAP",
                                severity="ERROR",
                                rule_ids=[rule_id],
                                description=(
                                    f"Rule '{rule_id}' has overlapping penalty versions: "
                                    f"'{v1.rule_version_id}' [{v1.effective_from}, {v1.effective_to}) and "
                                    f"'{v2.rule_version_id}' [{v2.effective_from}, {v2.effective_to})"
                                ),
                                details={
                                    "version_1": v1.rule_version_id,
                                    "interval_1": [v1.effective_from, v1.effective_to],
                                    "version_2": v2.rule_version_id,
                                    "interval_2": [v2.effective_from, v2.effective_to],
                                },
                            )
                        )
        return issues

    def detect_temporal_overlaps_in_license_points(self) -> List[ConflictIssue]:
        """Checks if license point rules for the same target provisions have overlapping intervals."""
        issues: List[ConflictIssue] = []
        points_by_prov: Dict[str, List[LicensePointRule]] = {}
        for pr in self.license_point_rules:
            for tp in pr.target_provisions:
                points_by_prov.setdefault(tp, []).append(pr)

        for prov_id, pr_list in points_by_prov.items():
            n = len(pr_list)
            for i in range(n):
                for j in range(i + 1, n):
                    p1, p2 = pr_list[i], pr_list[j]
                    if self._intervals_overlap(
                        p1.effective_from, p1.effective_to, p2.effective_from, p2.effective_to
                    ):
                        issues.append(
                            ConflictIssue(
                                conflict_type="TEMPORAL_OVERLAP",
                                severity="ERROR",
                                rule_ids=[p1.license_point_rule_id, p2.license_point_rule_id],
                                description=(
                                    f"Target provision '{prov_id}' has overlapping license point rules: "
                                    f"'{p1.license_point_rule_id}' [{p1.effective_from}, {p1.effective_to}) and "
                                    f"'{p2.license_point_rule_id}' [{p2.effective_from}, {p2.effective_to})"
                                ),
                                details={
                                    "point_rule_1": p1.license_point_rule_id,
                                    "point_rule_2": p2.license_point_rule_id,
                                },
                            )
                        )
        return issues

    def _extract_numeric_range(
        self, conditions: Dict[str, Any], fact_name: str
    ) -> Optional[Tuple[Optional[Decimal], bool, Optional[Decimal], bool]]:
        """Extracts (low, low_inclusive, high, high_inclusive) for a fact_name if simple numeric range."""
        if not conditions:
            return None
        
        clauses = conditions.get("all", [conditions])
        low: Optional[Decimal] = None
        low_inc = True
        high: Optional[Decimal] = None
        high_inc = True

        for c in clauses:
            f = c.get("fact")
            if f != fact_name:
                continue
            op = c.get("operator")
            val = c.get("value")
            if op == "gt":
                low = Decimal(str(val))
                low_inc = False
            elif op == "gte":
                low = Decimal(str(val))
                low_inc = True
            elif op == "lt":
                high = Decimal(str(val))
                high_inc = False
            elif op == "lte":
                high = Decimal(str(val))
                high_inc = True
            elif op == "between":
                low = Decimal(str(val[0]))
                high = Decimal(str(val[1]))
                low_inc = True
                high_inc = True

        if low is not None or high is not None:
            return (low, low_inc, high, high_inc)
        return None

    def detect_condition_overlaps_in_same_scope(self) -> List[ConflictIssue]:
        """Checks if sibling rules under same concept, actor, and vehicle have overlapping numeric conditions."""
        issues: List[ConflictIssue] = []
        
        # Group active versions by (violation_id, actor_scope_tuple, vehicle_scope_tuple)
        groups: Dict[Tuple[str, tuple, tuple], List[PenaltyRuleVersion]] = {}
        for v in self.penalty_versions:
            key = (
                v.violation_id,
                tuple(sorted(v.actor_scope)),
                tuple(sorted(v.vehicle_scope)),
            )
            groups.setdefault(key, []).append(v)

        for (concept_id, actor_tuple, vehicle_tuple), v_list in groups.items():
            if len(v_list) < 2:
                continue
            
            numeric_facts = [
                "speed_excess",
                "alcohol_concentration_breath",
                "alcohol_concentration_blood",
                "overload_axle_percentage",
                "overload_weight_percentage",
            ]
            for fact in numeric_facts:
                ranges = []
                for v in v_list:
                    rng = self._extract_numeric_range(v.conditions, fact)
                    if rng:
                        ranges.append((v.rule_version_id, rng, v.effective_from, v.effective_to))
                
                n = len(ranges)
                for i in range(n):
                    for j in range(i + 1, n):
                        id1, (l1, l1_inc, h1, h1_inc), ef1, et1 = ranges[i]
                        id2, (l2, l2_inc, h2, h2_inc), ef2, et2 = ranges[j]

                        # Check if temporal intervals overlap
                        if not self._intervals_overlap(ef1, et1, ef2, et2):
                            continue

                        lower_max = max(l1 or Decimal("-Infinity"), l2 or Decimal("-Infinity"))
                        upper_min = min(h1 or Decimal("Infinity"), h2 or Decimal("Infinity"))

                        overlap = False
                        if lower_max < upper_min:
                            overlap = True
                        elif lower_max == upper_min and lower_max not in (Decimal("-Infinity"), Decimal("Infinity")):
                            pt = lower_max
                            inc1 = (pt == l1 and l1_inc) or (pt == h1 and h1_inc)
                            inc2 = (pt == l2 and l2_inc) or (pt == h2 and h2_inc)
                            if inc1 and inc2:
                                overlap = True

                        if overlap:
                            issues.append(
                                ConflictIssue(
                                    conflict_type="CONDITION_OVERLAP",
                                    severity="ERROR",
                                    rule_ids=[id1, id2],
                                    description=(
                                        f"Versions '{id1}' and '{id2}' have overlapping condition ranges "
                                        f"for fact '{fact}' under scope ({concept_id})"
                                    ),
                                    details={"fact": fact, "range_1": str(ranges[i][1]), "range_2": str(ranges[j][1])},
                                )
                            )
        return issues

    def detect_numerical_gaps(self) -> List[ConflictIssue]:
        """Detects accidental gaps between consecutive partitioned ranges."""
        issues: List[ConflictIssue] = []
        groups: Dict[Tuple[str, tuple, tuple], List[PenaltyRuleVersion]] = {}
        for v in self.penalty_versions:
            key = (
                v.violation_id,
                tuple(sorted(v.actor_scope)),
                tuple(sorted(v.vehicle_scope)),
            )
            groups.setdefault(key, []).append(v)

        for (concept_id, actor_tuple, vehicle_tuple), v_list in groups.items():
            if len(v_list) < 2:
                continue

            for fact in ["speed_excess", "alcohol_concentration_breath", "alcohol_concentration_blood"]:
                ranges = []
                for v in v_list:
                    rng = self._extract_numeric_range(v.conditions, fact)
                    if rng and rng[0] is not None and rng[2] is not None:
                        ranges.append((v.rule_version_id, rng))
                
                ranges.sort(key=lambda x: x[1][0] or Decimal("-Infinity"))
                for k in range(len(ranges) - 1):
                    id_cur, (_, _, h_cur, h_cur_inc) = ranges[k]
                    id_next, (l_next, l_next_inc, _, _) = ranges[k + 1]
                    if h_cur is not None and l_next is not None:
                        if h_cur < l_next:
                            issues.append(
                                ConflictIssue(
                                    conflict_type="NUMERICAL_GAP",
                                    severity="WARNING",
                                    rule_ids=[id_cur, id_next],
                                    description=(
                                        f"Numerical gap between '{id_cur}' (upper {h_cur}) and '{id_next}' "
                                        f"(lower {l_next}) for fact '{fact}'"
                                    ),
                                    details={"fact": fact, "gap": [str(h_cur), str(l_next)]},
                                )
                            )
                        elif h_cur == l_next and (not h_cur_inc) and (not l_next_inc):
                            issues.append(
                                ConflictIssue(
                                    conflict_type="NUMERICAL_GAP",
                                    severity="WARNING",
                                    rule_ids=[id_cur, id_next],
                                    description=(
                                        f"Boundary point {h_cur} is excluded by both '{id_cur}' and '{id_next}' "
                                        f"for fact '{fact}'"
                                    ),
                                    details={"fact": fact, "excluded_point": str(h_cur)},
                                )
                            )
        return issues
