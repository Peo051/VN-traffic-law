"""Data models for ViTrafficLawBench v0.1 benchmark cases."""

from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional
import json


@dataclass
class FineExpected:
    applicable: bool
    warning_penalty: bool = False
    currency: Optional[str] = "VND"
    min: Optional[int] = None
    max: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "applicable": self.applicable,
            "currency": self.currency if self.applicable and not self.warning_penalty else None,
            "min": self.min,
            "max": self.max,
            "warning_penalty": self.warning_penalty,
        }


@dataclass
class LicensePointsExpected:
    applicable: bool
    deduct: int = 0
    rule_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "applicable": self.applicable,
            "deduct": self.deduct,
            "rule_id": self.rule_id,
        }


@dataclass
class LegalBasisExpected:
    normative: List[str] = field(default_factory=list)
    sanction: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "normative": list(self.normative),
            "sanction": list(self.sanction),
        }


@dataclass
class SanctionExpected:
    violation_id: str
    fine: FineExpected
    license_points: LicensePointsExpected
    legal_basis: LegalBasisExpected
    rule_id: Optional[str] = None
    rule_version_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "violation_id": self.violation_id,
            "rule_id": self.rule_id,
            "rule_version_id": self.rule_version_id,
            "fine": self.fine.to_dict(),
            "license_points": self.license_points.to_dict(),
            "legal_basis": self.legal_basis.to_dict(),
        }


@dataclass
class ExpectedDecision:
    status: str  # violation | no_violation | insufficient_facts | multiple_violations
    violation_ids: List[str] = field(default_factory=list)
    missing_facts: List[str] = field(default_factory=list)
    sanctions: List[SanctionExpected] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status,
            "violation_ids": list(self.violation_ids),
            "missing_facts": list(self.missing_facts),
            "sanctions": [s.to_dict() for s in self.sanctions],
        }


@dataclass
class GenerationMeta:
    scenario_family_id: str
    template_id: str
    lexical_variant_id: Optional[str] = None
    rule_seed_ids: List[str] = field(default_factory=list)
    # Quality/provenance fields are populated for rebuilt generated cases.
    # They are optional so pre-repair and independent Source Gold records keep
    # their original wire representation.
    scenario_quality_status: Optional[str] = None
    scenario_renderer_id: Optional[str] = None
    renderer_version: Optional[str] = None
    rendered_fact_keys: List[str] = field(default_factory=list)
    omitted_material_fact_keys: List[str] = field(default_factory=list)
    generation_warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        result = {
            "scenario_family_id": self.scenario_family_id,
            "template_id": self.template_id,
            "lexical_variant_id": self.lexical_variant_id,
            "rule_seed_ids": list(self.rule_seed_ids),
        }
        if self.scenario_quality_status is not None:
            result.update(
                {
                    "scenario_quality_status": self.scenario_quality_status,
                    "scenario_renderer_id": self.scenario_renderer_id,
                    "renderer_version": self.renderer_version,
                    "rendered_fact_keys": list(self.rendered_fact_keys),
                    "omitted_material_fact_keys": list(self.omitted_material_fact_keys),
                    "generation_warnings": list(self.generation_warnings),
                }
            )
        return result


@dataclass
class ReviewMeta:
    status: str = "not_reviewed"  # not_reviewed | review_required | reviewed
    reviewer_ids: List[str] = field(default_factory=list)
    adjudicated: bool = False
    review_notes: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        res = {
            "status": self.status,
            "reviewer_ids": list(self.reviewer_ids),
            "adjudicated": self.adjudicated,
        }
        if self.review_notes is not None:
            res["review_notes"] = self.review_notes
        return res


@dataclass
class ViTrafficLawCase:
    case_id: str
    case_origin: str  # generated_candidate | source_derived_gold | human_reviewed_gold
    scenario: str
    event_date: str
    structured_facts: Dict[str, Any]
    derived_facts: Dict[str, Any]
    expected: ExpectedDecision
    diagnostic_tags: List[str] = field(default_factory=list)
    generation: GenerationMeta = field(default_factory=lambda: GenerationMeta("FAM_DEFAULT", "TPL_DEFAULT"))
    review: ReviewMeta = field(default_factory=ReviewMeta)
    benchmark_version: str = "0.1"
    minimal_pair_group_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        res = {
            "case_id": self.case_id,
            "benchmark_version": self.benchmark_version,
            "case_origin": self.case_origin,
            "scenario": self.scenario,
            "event_date": self.event_date,
            "structured_facts": dict(self.structured_facts),
            "derived_facts": dict(self.derived_facts),
            "expected": self.expected.to_dict(),
            "diagnostic_tags": list(self.diagnostic_tags),
            "minimal_pair_group_id": self.minimal_pair_group_id,
            "generation": self.generation.to_dict(),
            "review": self.review.to_dict(),
        }
        return res

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ViTrafficLawCase":
        exp = data["expected"]
        sanctions = []
        for s in exp.get("sanctions", []):
            f = s["fine"]
            lp = s["license_points"]
            lb = s["legal_basis"]
            sanctions.append(
                SanctionExpected(
                    violation_id=s["violation_id"],
                    rule_id=s.get("rule_id"),
                    rule_version_id=s.get("rule_version_id"),
                    fine=FineExpected(
                        applicable=f["applicable"],
                        warning_penalty=f.get("warning_penalty", False),
                        currency=f.get("currency"),
                        min=f.get("min"),
                        max=f.get("max"),
                    ),
                    license_points=LicensePointsExpected(
                        applicable=lp["applicable"],
                        deduct=lp.get("deduct", 0),
                        rule_id=lp.get("rule_id"),
                    ),
                    legal_basis=LegalBasisExpected(
                        normative=lb.get("normative", []),
                        sanction=lb.get("sanction", []),
                    ),
                )
            )

        gen = data.get("generation", {})
        rev = data.get("review", {})

        return cls(
            case_id=data["case_id"],
            benchmark_version=data.get("benchmark_version", "0.1"),
            case_origin=data["case_origin"],
            scenario=data["scenario"],
            event_date=data["event_date"],
            structured_facts=data.get("structured_facts", {}),
            derived_facts=data.get("derived_facts", {}),
            expected=ExpectedDecision(
                status=exp["status"],
                violation_ids=exp.get("violation_ids", []),
                missing_facts=exp.get("missing_facts", []),
                sanctions=sanctions,
            ),
            diagnostic_tags=data.get("diagnostic_tags", []),
            minimal_pair_group_id=data.get("minimal_pair_group_id"),
            generation=GenerationMeta(
                scenario_family_id=gen.get("scenario_family_id", "FAM_UNKNOWN"),
                template_id=gen.get("template_id", "TPL_UNKNOWN"),
                lexical_variant_id=gen.get("lexical_variant_id"),
                rule_seed_ids=gen.get("rule_seed_ids", []),
                scenario_quality_status=gen.get("scenario_quality_status"),
                scenario_renderer_id=gen.get("scenario_renderer_id"),
                renderer_version=gen.get("renderer_version"),
                rendered_fact_keys=gen.get("rendered_fact_keys", []),
                omitted_material_fact_keys=gen.get("omitted_material_fact_keys", []),
                generation_warnings=gen.get("generation_warnings", []),
            ),
            review=ReviewMeta(
                status=rev.get("status", "not_reviewed"),
                reviewer_ids=rev.get("reviewer_ids", []),
                adjudicated=rev.get("adjudicated", False),
                review_notes=rev.get("review_notes"),
            ),
        )
