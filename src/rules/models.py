#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Data models for Violation Rules, Penalty Rule Versions, and License Point Deductions.
Phase 6: Temporal Violation Rule Knowledge Base v0.1.
"""

from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import List, Dict, Any, Optional, Union


class EvaluationStatus(str, Enum):
    MATCHED = "matched"
    NOT_MATCHED = "not_matched"
    INSUFFICIENT_FACTS = "insufficient_facts"
    NO_APPLICABLE_RULE = "no_applicable_rule"
    NOT_APPLICABLE = "not_applicable"
    AMBIGUOUS_RULES = "ambiguous_rules"
    NOT_YET_EFFECTIVE = "not_yet_effective"
    RULE_EXPIRED = "rule_expired"


class ThreeValuedLogic(str, Enum):
    TRUE = "TRUE"
    FALSE = "FALSE"
    UNKNOWN = "UNKNOWN"


@dataclass
class FineInfo:
    applicable: bool
    currency: Optional[str] = "VND"
    min: Optional[int] = None
    max: Optional[int] = None
    warning_penalty: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "applicable": self.applicable,
            "currency": self.currency if self.applicable else None,
            "min": self.min,
            "max": self.max,
            "warning_penalty": self.warning_penalty
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "FineInfo":
        return cls(
            applicable=d.get("applicable", False),
            currency=d.get("currency", "VND"),
            min=d.get("min"),
            max=d.get("max"),
            warning_penalty=d.get("warning_penalty", False),
        )


@dataclass
class LicensePointsInfo:
    applicable: bool
    deduct: Optional[int] = 0
    rule_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "applicable": self.applicable,
            "deduct": self.deduct,
            "rule_id": self.rule_id
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "LicensePointsInfo":
        return cls(
            applicable=d.get("applicable", False),
            deduct=d.get("deduct", 0),
            rule_id=d.get("rule_id"),
        )


@dataclass
class SanctionInfo:
    fine: FineInfo
    license_points: LicensePointsInfo
    other_sanctions: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "fine": self.fine.to_dict(),
            "license_points": self.license_points.to_dict(),
            "other_sanctions": self.other_sanctions
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "SanctionInfo":
        return cls(
            fine=FineInfo.from_dict(d.get("fine", {})),
            license_points=LicensePointsInfo.from_dict(d.get("license_points", {})),
            other_sanctions=d.get("other_sanctions", []),
        )


@dataclass
class LegalBasis:
    document_id: str
    provision_id: str
    version_id: Optional[str] = None
    amendment_id: Optional[str] = None
    mapping_basis: str = "statutory_behavior_match"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "document_id": self.document_id,
            "provision_id": self.provision_id,
            "version_id": self.version_id,
            "amendment_id": self.amendment_id,
            "mapping_basis": self.mapping_basis
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "LegalBasis":
        return cls(
            document_id=d.get("document_id", ""),
            provision_id=d.get("provision_id", ""),
            version_id=d.get("version_id"),
            amendment_id=d.get("amendment_id"),
            mapping_basis=d.get("mapping_basis", "statutory_behavior_match"),
        )


@dataclass
class ProvenanceInfo:
    source_file: str
    page_start: Optional[int] = None
    page_end: Optional[int] = None
    source_text_sha256: str = ""
    method: str = "source_grounded_deterministic_v0.1"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "source_file": self.source_file,
            "page_start": self.page_start,
            "page_end": self.page_end,
            "source_text_sha256": self.source_text_sha256,
            "method": self.method
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "ProvenanceInfo":
        return cls(
            source_file=d.get("source_file", ""),
            page_start=d.get("page_start"),
            page_end=d.get("page_end"),
            source_text_sha256=d.get("source_text_sha256", ""),
            method=d.get("method", "source_grounded_deterministic_v0.1"),
        )


@dataclass
class PenaltyRuleVersion:
    rule_version_id: str
    rule_id: str
    violation_id: str
    version_number: int
    name_vi: str
    actor_scope: List[str]
    vehicle_scope: List[str]
    conditions: Dict[str, Any]
    sanction: SanctionInfo
    effective_from: str
    effective_to: Optional[str]
    legal_basis: LegalBasis
    provenance: ProvenanceInfo

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rule_version_id": self.rule_version_id,
            "rule_id": self.rule_id,
            "violation_id": self.violation_id,
            "version_number": self.version_number,
            "name_vi": self.name_vi,
            "actor_scope": self.actor_scope,
            "vehicle_scope": self.vehicle_scope,
            "conditions": self.conditions,
            "sanction": self.sanction.to_dict(),
            "effective_from": self.effective_from,
            "effective_to": self.effective_to,
            "legal_basis": self.legal_basis.to_dict(),
            "provenance": self.provenance.to_dict()
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "PenaltyRuleVersion":
        return cls(
            rule_version_id=d["rule_version_id"],
            rule_id=d["rule_id"],
            violation_id=d["violation_id"],
            version_number=d.get("version_number", 1),
            name_vi=d.get("name_vi", ""),
            actor_scope=d.get("actor_scope", []),
            vehicle_scope=d.get("vehicle_scope", []),
            conditions=d.get("conditions", {}),
            sanction=SanctionInfo.from_dict(d.get("sanction", {})),
            effective_from=d.get("effective_from", ""),
            effective_to=d.get("effective_to"),
            legal_basis=LegalBasis.from_dict(d.get("legal_basis", {})),
            provenance=ProvenanceInfo.from_dict(d.get("provenance", {})),
        )


@dataclass
class ViolationRule:
    rule_id: str
    violation_id: str
    name_vi: str
    family: str
    actor_scope: List[str]
    vehicle_scope: List[str]
    rule_versions: List[str]
    status: str = "active"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "violation_id": self.violation_id,
            "name_vi": self.name_vi,
            "family": self.family,
            "actor_scope": self.actor_scope,
            "vehicle_scope": self.vehicle_scope,
            "rule_versions": self.rule_versions,
            "status": self.status
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "ViolationRule":
        return cls(
            rule_id=d["rule_id"],
            violation_id=d["violation_id"],
            name_vi=d.get("name_vi", ""),
            family=d.get("family", ""),
            actor_scope=d.get("actor_scope", []),
            vehicle_scope=d.get("vehicle_scope", []),
            rule_versions=d.get("rule_versions", []),
            status=d.get("status", "active"),
        )


@dataclass
class LicensePointRule:
    license_point_rule_id: str
    document_id: str
    provision_id: str
    actor_scope: List[str]
    vehicle_scope: List[str]
    points_deducted: int
    target_provisions: List[str]
    description_vi: str
    effective_from: str
    effective_to: Optional[str]
    provenance: ProvenanceInfo

    def to_dict(self) -> Dict[str, Any]:
        return {
            "license_point_rule_id": self.license_point_rule_id,
            "document_id": self.document_id,
            "provision_id": self.provision_id,
            "actor_scope": self.actor_scope,
            "vehicle_scope": self.vehicle_scope,
            "points_deducted": self.points_deducted,
            "target_provisions": self.target_provisions,
            "description_vi": self.description_vi,
            "effective_from": self.effective_from,
            "effective_to": self.effective_to,
            "provenance": self.provenance.to_dict()
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "LicensePointRule":
        return cls(
            license_point_rule_id=d["license_point_rule_id"],
            document_id=d.get("document_id", ""),
            provision_id=d.get("provision_id", ""),
            actor_scope=d.get("actor_scope", []),
            vehicle_scope=d.get("vehicle_scope", []),
            points_deducted=d.get("points_deducted", 0),
            target_provisions=d.get("target_provisions", []),
            description_vi=d.get("description_vi", ""),
            effective_from=d.get("effective_from", ""),
            effective_to=d.get("effective_to"),
            provenance=ProvenanceInfo.from_dict(d.get("provenance", {})),
        )


@dataclass
class EvaluationResult:
    status: EvaluationStatus
    result: Optional[ThreeValuedLogic] = None
    matched_rule_id: Optional[str] = None
    rule_version_id: Optional[str] = None
    fine: Optional[Dict[str, Any]] = None
    license_points: Optional[Dict[str, Any]] = None
    other_sanctions: List[str] = field(default_factory=list)
    effective_interval: Optional[Dict[str, Optional[str]]] = None
    legal_basis: Optional[Dict[str, Any]] = None
    missing_facts: List[str] = field(default_factory=list)
    provenance: Optional[Dict[str, Any]] = None
    message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status.value,
            "matched_rule_id": self.matched_rule_id,
            "rule_version_id": self.rule_version_id,
            "fine": self.fine,
            "license_points": self.license_points,
            "other_sanctions": self.other_sanctions,
            "effective_interval": self.effective_interval,
            "legal_basis": self.legal_basis,
            "missing_facts": self.missing_facts,
            "provenance": self.provenance,
            "message": self.message
        }
