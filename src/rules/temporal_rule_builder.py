#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Temporal Rule Builder for ViTrafficLaw Knowledge Base.
Phase 6: Temporal Violation Rule Knowledge Base v0.1.
"""

import json
import hashlib
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional, Union
from src.rules.models import (
    ViolationRule, PenaltyRuleVersion, LicensePointRule,
    FineInfo, LicensePointsInfo, SanctionInfo, LegalBasis, ProvenanceInfo
)
from src.rules.condition_builder import ConditionBuilder


class TemporalRuleBuilder:
    """
    Builds the complete collection of canonical violation rules,
    temporal penalty rule versions, and license-point deduction rules.
    """

    def __init__(self, repo_root: Union[Path, str] = ".", base_dir: Optional[Union[Path, str]] = None):
        self.repo_root = Path(base_dir or repo_root)
        self.nd168_path = self.repo_root / "normalized" / "documents" / "ND_168_2024.jsonl"
        self.nd238_path = self.repo_root / "normalized" / "documents" / "ND_238_2026.jsonl"
        self.provisions: Dict[str, Dict[str, Any]] = {}
        self._load_provisions()

    def _load_provisions(self):
        if self.nd168_path.exists():
            with open(self.nd168_path, "r", encoding="utf-8") as f:
                for line in f:
                    p = json.loads(line)
                    self.provisions[p["provision_id"]] = p

        if self.nd238_path.exists():
            with open(self.nd238_path, "r", encoding="utf-8") as f:
                for line in f:
                    p = json.loads(line)
                    self.provisions[p["provision_id"]] = p

    def get_provenance(self, provision_id: str, default_file: str = "raw/decrees/168-nd-cp.signed.pdf") -> ProvenanceInfo:
        p = self.provisions.get(provision_id)
        if not p:
            sha = hashlib.sha256(provision_id.encode("utf-8")).hexdigest()
            return ProvenanceInfo(source_file=default_file, page_start=1, page_end=1, source_text_sha256=sha)

        text = p.get("text", "")
        sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
        spans = p.get("source_spans", [{}])
        span = spans[0] if spans else {}
        return ProvenanceInfo(
            source_file=span.get("file", default_file),
            page_start=span.get("page_start", 1),
            page_end=span.get("page_end", 1),
            source_text_sha256=sha
        )

    def build_license_point_rules(self) -> List[LicensePointRule]:
        return [
            LicensePointRule(
                license_point_rule_id="RULE_PT_ND168_ART6_CL16_PT_A",
                document_id="ND_168_2024",
                provision_id="ND_168_2024_ART_6_CL_16_PT_A",
                actor_scope=["driver"],
                vehicle_scope=["car"],
                points_deducted=2,
                target_provisions=[
                    "ND_168_2024_ART_6_CL_3_PT_H", "ND_168_2024_ART_6_CL_3_PT_I",
                    "ND_168_2024_ART_6_CL_4_PT_A", "ND_168_2024_ART_6_CL_4_PT_B",
                    "ND_168_2024_ART_6_CL_4_PT_C", "ND_168_2024_ART_6_CL_4_PT_D",
                    "ND_168_2024_ART_6_CL_4_PT_DD", "ND_168_2024_ART_6_CL_4_PT_E",
                    "ND_168_2024_ART_6_CL_5_PT_A", "ND_168_2024_ART_6_CL_5_PT_B",
                    "ND_168_2024_ART_6_CL_5_PT_C", "ND_168_2024_ART_6_CL_5_PT_D",
                    "ND_168_2024_ART_6_CL_5_PT_DD", "ND_168_2024_ART_6_CL_5_PT_E",
                    "ND_168_2024_ART_6_CL_5_PT_G", "ND_168_2024_ART_6_CL_5_PT_I",
                    "ND_168_2024_ART_6_CL_5_PT_K", "ND_168_2024_ART_6_CL_5_PT_N",
                    "ND_168_2024_ART_6_CL_5_PT_O"
                ],
                description_vi="Trừ 02 điểm GPLX đối với người điều khiển xe ô tô vi phạm các hành vi quy định tại điểm a khoản 16 Điều 6",
                effective_from="2025-01-01",
                effective_to=None,
                provenance=self.get_provenance("ND_168_2024_ART_6_CL_16_PT_A")
            ),
            LicensePointRule(
                license_point_rule_id="RULE_PT_ND168_ART6_CL16_PT_B",
                document_id="ND_168_2024",
                provision_id="ND_168_2024_ART_6_CL_16_PT_B",
                actor_scope=["driver"],
                vehicle_scope=["car"],
                points_deducted=4,
                target_provisions=[
                    "ND_168_2024_ART_6_CL_5_PT_H", "ND_168_2024_ART_6_CL_6_PT_A",
                    "ND_168_2024_ART_6_CL_6_PT_B", "ND_168_2024_ART_6_CL_6_PT_C",
                    "ND_168_2024_ART_6_CL_7_PT_B", "ND_168_2024_ART_6_CL_9_PT_B",
                    "ND_168_2024_ART_6_CL_9_PT_C", "ND_168_2024_ART_6_CL_9_PT_D"
                ],
                description_vi="Trừ 04 điểm GPLX đối với người điều khiển xe ô tô vi phạm các hành vi quy định tại điểm b khoản 16 Điều 6",
                effective_from="2025-01-01",
                effective_to=None,
                provenance=self.get_provenance("ND_168_2024_ART_6_CL_16_PT_B")
            ),
            LicensePointRule(
                license_point_rule_id="RULE_PT_ND168_ART6_CL16_PT_C",
                document_id="ND_168_2024",
                provision_id="ND_168_2024_ART_6_CL_16_PT_C",
                actor_scope=["driver"],
                vehicle_scope=["car"],
                points_deducted=6,
                target_provisions=[
                    "ND_168_2024_ART_6_CL_5_PT_P", "ND_168_2024_ART_6_CL_7_PT_A",
                    "ND_168_2024_ART_6_CL_7_PT_C", "ND_168_2024_ART_6_CL_8"
                ],
                description_vi="Trừ 06 điểm GPLX đối với người điều khiển xe ô tô vi phạm các hành vi quy định tại điểm c khoản 16 Điều 6",
                effective_from="2025-01-01",
                effective_to=None,
                provenance=self.get_provenance("ND_168_2024_ART_6_CL_16_PT_C")
            ),
            LicensePointRule(
                license_point_rule_id="RULE_PT_ND168_ART6_CL16_PT_D",
                document_id="ND_168_2024",
                provision_id="ND_168_2024_ART_6_CL_16_PT_D",
                actor_scope=["driver"],
                vehicle_scope=["car"],
                points_deducted=10,
                target_provisions=[
                    "ND_168_2024_ART_6_CL_9_PT_A", "ND_168_2024_ART_6_CL_10_PT_A",
                    "ND_168_2024_ART_6_CL_11_PT_DD"
                ],
                description_vi="Trừ 10 điểm GPLX đối với người điều khiển xe ô tô vi phạm các hành vi quy định tại điểm d khoản 16 Điều 6",
                effective_from="2025-01-01",
                effective_to=None,
                provenance=self.get_provenance("ND_168_2024_ART_6_CL_16_PT_D")
            ),
            LicensePointRule(
                license_point_rule_id="RULE_PT_ND168_ART6_CL16_PT_E",
                document_id="ND_168_2024",
                provision_id="ND_168_2024_ART_6_CL_16_PT_E",
                actor_scope=["driver"],
                vehicle_scope=["car"],
                points_deducted=12,
                target_provisions=[
                    "ND_168_2024_ART_6_CL_11_PT_A", "ND_168_2024_ART_6_CL_11_PT_B",
                    "ND_168_2024_ART_6_CL_11_PT_C", "ND_168_2024_ART_6_CL_12",
                    "ND_168_2024_ART_6_CL_13"
                ],
                description_vi="Trừ 12 điểm GPLX đối với người điều khiển xe ô tô vi phạm nồng độ cồn kịch khung, ma túy, lạng lách",
                effective_from="2025-01-01",
                effective_to=None,
                provenance=self.get_provenance("ND_168_2024_ART_6_CL_16")
            ),
            LicensePointRule(
                license_point_rule_id="RULE_PT_ND168_ART7_CL13_PT_A",
                document_id="ND_168_2024",
                provision_id="ND_168_2024_ART_7_CL_13_PT_A",
                actor_scope=["motorcycle_rider"],
                vehicle_scope=["motorcycle", "moped"],
                points_deducted=2,
                target_provisions=[
                    "ND_168_2024_ART_7_CL_3_PT_B", "ND_168_2024_ART_7_CL_4_PT_A",
                    "ND_168_2024_ART_7_CL_5_PT_A", "ND_168_2024_ART_7_CL_5_PT_C",
                    "ND_168_2024_ART_7_CL_6_PT_B", "ND_168_2024_ART_7_CL_6_PT_C",
                    "ND_168_2024_ART_7_CL_6_PT_D", "ND_168_2024_ART_7_CL_7_PT_A"
                ],
                description_vi="Trừ 02 điểm GPLX đối với người điều khiển xe mô tô vi phạm các hành vi quy định tại điểm a khoản 13 Điều 7",
                effective_from="2025-01-01",
                effective_to=None,
                provenance=self.get_provenance("ND_168_2024_ART_7_CL_13_PT_A")
            ),
            LicensePointRule(
                license_point_rule_id="RULE_PT_ND168_ART7_CL13_PT_B",
                document_id="ND_168_2024",
                provision_id="ND_168_2024_ART_7_CL_13_PT_B",
                actor_scope=["motorcycle_rider"],
                vehicle_scope=["motorcycle", "moped"],
                points_deducted=4,
                target_provisions=[
                    "ND_168_2024_ART_7_CL_4_PT_DD", "ND_168_2024_ART_7_CL_6_PT_A",
                    "ND_168_2024_ART_7_CL_7_PT_C", "ND_168_2024_ART_7_CL_7_PT_D",
                    "ND_168_2024_ART_7_CL_7_PT_DD", "ND_168_2024_ART_7_CL_8_PT_A"
                ],
                description_vi="Trừ 04 điểm GPLX đối với người điều khiển xe mô tô vi phạm các hành vi quy định tại điểm b khoản 13 Điều 7",
                effective_from="2025-01-01",
                effective_to=None,
                provenance=self.get_provenance("ND_168_2024_ART_7_CL_13_PT_B")
            ),
            LicensePointRule(
                license_point_rule_id="RULE_PT_ND168_ART7_CL13_PT_C",
                document_id="ND_168_2024",
                provision_id="ND_168_2024_ART_7_CL_13_PT_C",
                actor_scope=["motorcycle_rider"],
                vehicle_scope=["motorcycle", "moped"],
                points_deducted=6,
                target_provisions=[
                    "ND_168_2024_ART_7_CL_7_PT_B", "ND_168_2024_ART_7_CL_9_PT_A",
                    "ND_168_2024_ART_7_CL_9_PT_C"
                ],
                description_vi="Trừ 06 điểm GPLX đối với người điều khiển xe mô tô vi phạm các hành vi quy định tại điểm c khoản 13 Điều 7",
                effective_from="2025-01-01",
                effective_to=None,
                provenance=self.get_provenance("ND_168_2024_ART_7_CL_13_PT_C")
            ),
            LicensePointRule(
                license_point_rule_id="RULE_PT_ND168_ART7_CL13_PT_D",
                document_id="ND_168_2024",
                provision_id="ND_168_2024_ART_7_CL_13_PT_D",
                actor_scope=["motorcycle_rider"],
                vehicle_scope=["motorcycle", "moped"],
                points_deducted=10,
                target_provisions=[
                    "ND_168_2024_ART_7_CL_8_PT_B", "ND_168_2024_ART_7_CL_10"
                ],
                description_vi="Trừ 10 điểm GPLX đối với người điều khiển xe mô tô vi phạm các hành vi quy định tại điểm d khoản 13 Điều 7",
                effective_from="2025-01-01",
                effective_to=None,
                provenance=self.get_provenance("ND_168_2024_ART_7_CL_13_PT_D")
            ),
            LicensePointRule(
                license_point_rule_id="RULE_PT_ND168_ART13_CL13_PT_B",
                document_id="ND_168_2024",
                provision_id="ND_168_2024_ART_13_CL_13_PT_B",
                actor_scope=["driver"],
                vehicle_scope=["car"],
                points_deducted=6,
                target_provisions=["ND_168_2024_ART_13_CL_8_PT_B"],
                description_vi="Trừ 06 điểm GPLX đối với hành vi che dán biển số ô tô quy định tại điểm b khoản 8 Điều 13",
                effective_from="2025-01-01",
                effective_to=None,
                provenance=self.get_provenance("ND_168_2024_ART_13_CL_13_PT_B")
            )
        ]

    def _create_rule(
        self,
        rule_id: str,
        violation_id: str,
        name_vi: str,
        family: str,
        actor_scope: List[str],
        vehicle_scope: List[str],
        conditions: Dict[str, Any],
        fine_min: Optional[int],
        fine_max: Optional[int],
        points: int,
        provision_id: str,
        point_rule_id: Optional[str] = None,
        effective_from: str = "2025-01-01",
        effective_to: Optional[str] = None,
        warning_penalty: bool = False,
        amendment_id: Optional[str] = None,
        version_num: int = 1
    ) -> Tuple[ViolationRule, PenaltyRuleVersion]:
        version_id = f"{rule_id}_V{version_num}"
        v_rule = ViolationRule(
            rule_id=rule_id,
            violation_id=violation_id,
            name_vi=name_vi,
            family=family,
            actor_scope=actor_scope,
            vehicle_scope=vehicle_scope,
            rule_versions=[version_id],
            status="active"
        )
        fine_info = FineInfo(
            applicable=True if (fine_min is not None or warning_penalty) else False,
            currency="VND" if fine_min is not None else None,
            min=fine_min,
            max=fine_max,
            warning_penalty=warning_penalty
        )
        pt_info = LicensePointsInfo(
            applicable=True,
            deduct=points,
            rule_id=point_rule_id
        )
        sanction = SanctionInfo(fine=fine_info, license_points=pt_info)
        legal_basis = LegalBasis(
            document_id="ND_168_2024" if not amendment_id else "ND_238_2026",
            provision_id=provision_id,
            version_id=f"{provision_id}_V{version_num}",
            amendment_id=amendment_id,
            mapping_basis="statutory_behavior_match"
        )
        prov_info = self.get_provenance(provision_id)

        p_version = PenaltyRuleVersion(
            rule_version_id=version_id,
            rule_id=rule_id,
            violation_id=violation_id,
            version_number=version_num,
            name_vi=name_vi,
            actor_scope=actor_scope,
            vehicle_scope=vehicle_scope,
            conditions=conditions,
            sanction=sanction,
            effective_from=effective_from,
            effective_to=effective_to,
            legal_basis=legal_basis,
            provenance=prov_info
        )
        return v_rule, p_version

    def build_all_rules(self) -> Tuple[List[ViolationRule], List[PenaltyRuleVersion], List[LicensePointRule], Dict[str, Any]]:
        license_point_rules = self.build_license_point_rules()
        violation_rules: List[ViolationRule] = []
        rule_versions: List[PenaltyRuleVersion] = []
        rule_map: Dict[str, ViolationRule] = {}

        def add_rule(
            rule_id: str,
            violation_id: str,
            name_vi: str,
            family: str,
            actor_scope: List[str],
            vehicle_scope: List[str],
            conditions: Dict[str, Any],
            fine_min: Optional[int],
            fine_max: Optional[int],
            points: int,
            provision_id: str,
            point_rule_id: Optional[str] = None,
            effective_from: str = "2025-01-01",
            effective_to: Optional[str] = None,
            warning_penalty: bool = False,
            amendment_id: Optional[str] = None,
            version_num: int = 1
        ):
            vr, pv = self._create_rule(
                rule_id=rule_id,
                violation_id=violation_id,
                name_vi=name_vi,
                family=family,
                actor_scope=actor_scope,
                vehicle_scope=vehicle_scope,
                conditions=conditions,
                fine_min=fine_min,
                fine_max=fine_max,
                points=points,
                provision_id=provision_id,
                point_rule_id=point_rule_id,
                effective_from=effective_from,
                effective_to=effective_to,
                warning_penalty=warning_penalty,
                amendment_id=amendment_id,
                version_num=version_num
            )
            if rule_id not in rule_map:
                rule_map[rule_id] = vr
                violation_rules.append(vr)
            else:
                if pv.rule_version_id not in rule_map[rule_id].rule_versions:
                    rule_map[rule_id].rule_versions.append(pv.rule_version_id)
            rule_versions.append(pv)

        # -------------------------------------------------------------
        # 1. SPEED (VIO_SPEED_EXCEED_LIMIT)
        # -------------------------------------------------------------
        # Car 4 tiers
        add_rule("RULE_SPEED_CAR_TIER_01", "VIO_SPEED_EXCEED_LIMIT", "Ô tô chạy quá tốc độ từ 5 đến dưới 10 km/h", "speed", ["driver"], ["car"],
                 ConditionBuilder.build_speed_condition(5, 10, inclusive_max=False), 800000, 1000000, 0, "ND_168_2024_ART_6_CL_3_PT_A")
        add_rule("RULE_SPEED_CAR_TIER_02", "VIO_SPEED_EXCEED_LIMIT", "Ô tô chạy quá tốc độ từ 10 đến 20 km/h", "speed", ["driver"], ["car"],
                 ConditionBuilder.build_speed_condition(10, 20, inclusive_max=True), 4000000, 6000000, 2, "ND_168_2024_ART_6_CL_5_PT_DD", "RULE_PT_ND168_ART6_CL16_PT_A")
        add_rule("RULE_SPEED_CAR_TIER_03", "VIO_SPEED_EXCEED_LIMIT", "Ô tô chạy quá tốc độ trên 20 đến 35 km/h", "speed", ["driver"], ["car"],
                 ConditionBuilder.build_speed_condition(20, 35, inclusive_max=True), 6000000, 8000000, 4, "ND_168_2024_ART_6_CL_6_PT_A", "RULE_PT_ND168_ART6_CL16_PT_B")
        add_rule("RULE_SPEED_CAR_TIER_04", "VIO_SPEED_EXCEED_LIMIT", "Ô tô chạy quá tốc độ trên 35 km/h", "speed", ["driver"], ["car"],
                 ConditionBuilder.build_speed_condition(35, None), 12000000, 14000000, 6, "ND_168_2024_ART_6_CL_7_PT_A", "RULE_PT_ND168_ART6_CL16_PT_C")

        # Moto 3 tiers
        add_rule("RULE_SPEED_MOTO_TIER_01", "VIO_SPEED_EXCEED_LIMIT", "Mô tô chạy quá tốc độ từ 5 đến dưới 10 km/h", "speed", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.build_speed_condition(5, 10, inclusive_max=False), 400000, 600000, 0, "ND_168_2024_ART_7_CL_2_PT_B")
        add_rule("RULE_SPEED_MOTO_TIER_02", "VIO_SPEED_EXCEED_LIMIT", "Mô tô chạy quá tốc độ từ 10 đến 20 km/h", "speed", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.build_speed_condition(10, 20, inclusive_max=True), 800000, 1000000, 2, "ND_168_2024_ART_7_CL_4_PT_A", "RULE_PT_ND168_ART7_CL13_PT_A")
        add_rule("RULE_SPEED_MOTO_TIER_03", "VIO_SPEED_EXCEED_LIMIT", "Mô tô chạy quá tốc độ trên 20 km/h", "speed", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.build_speed_condition(20, None), 6000000, 8000000, 4, "ND_168_2024_ART_7_CL_8_PT_A", "RULE_PT_ND168_ART7_CL13_PT_B")

        # -------------------------------------------------------------
        # 2. ALCOHOL (VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION)
        # -------------------------------------------------------------
        # Car Breath (3 tiers)
        add_rule("RULE_ALCOHOL_BREATH_CAR_TIER_01", "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION", "Ô tô có nồng độ cồn khí thở đến 0.25 mg/l", "alcohol_and_substances", ["driver"], ["car"],
                 ConditionBuilder.build_alcohol_breath_condition(0, 0.25), 6000000, 8000000, 4, "ND_168_2024_ART_6_CL_6_PT_C", "RULE_PT_ND168_ART6_CL16_PT_B")
        add_rule("RULE_ALCOHOL_BREATH_CAR_TIER_02", "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION", "Ô tô có nồng độ cồn khí thở trên 0.25 đến 0.4 mg/l", "alcohol_and_substances", ["driver"], ["car"],
                 ConditionBuilder.build_alcohol_breath_condition(0.25, 0.4), 18000000, 20000000, 10, "ND_168_2024_ART_6_CL_9_PT_A", "RULE_PT_ND168_ART6_CL16_PT_D")
        add_rule("RULE_ALCOHOL_BREATH_CAR_TIER_03", "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION", "Ô tô có nồng độ cồn khí thở trên 0.4 mg/l", "alcohol_and_substances", ["driver"], ["car"],
                 ConditionBuilder.build_alcohol_breath_condition(0.4, None), 30000000, 40000000, 12, "ND_168_2024_ART_6_CL_11_PT_A", "RULE_PT_ND168_ART6_CL16_PT_E")

        # Car Blood (3 tiers)
        add_rule("RULE_ALCOHOL_BLOOD_CAR_TIER_01", "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION", "Ô tô có nồng độ cồn trong máu đến 50 mg/100ml", "alcohol_and_substances", ["driver"], ["car"],
                 ConditionBuilder.build_alcohol_blood_condition(0, 50), 6000000, 8000000, 4, "ND_168_2024_ART_6_CL_6_PT_C", "RULE_PT_ND168_ART6_CL16_PT_B")
        add_rule("RULE_ALCOHOL_BLOOD_CAR_TIER_02", "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION", "Ô tô có nồng độ cồn trong máu trên 50 đến 80 mg/100ml", "alcohol_and_substances", ["driver"], ["car"],
                 ConditionBuilder.build_alcohol_blood_condition(50, 80), 18000000, 20000000, 10, "ND_168_2024_ART_6_CL_9_PT_A", "RULE_PT_ND168_ART6_CL16_PT_D")
        add_rule("RULE_ALCOHOL_BLOOD_CAR_TIER_03", "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION", "Ô tô có nồng độ cồn trong máu trên 80 mg/100ml", "alcohol_and_substances", ["driver"], ["car"],
                 ConditionBuilder.build_alcohol_blood_condition(80, None), 30000000, 40000000, 12, "ND_168_2024_ART_6_CL_11_PT_A", "RULE_PT_ND168_ART6_CL16_PT_E")

        # Moto Breath (3 tiers)
        add_rule("RULE_ALCOHOL_BREATH_MOTO_TIER_01", "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION", "Mô tô có nồng độ cồn khí thở đến 0.25 mg/l", "alcohol_and_substances", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.build_alcohol_breath_condition(0, 0.25), 2000000, 3000000, 4, "ND_168_2024_ART_7_CL_6_PT_A", "RULE_PT_ND168_ART7_CL13_PT_B")
        add_rule("RULE_ALCOHOL_BREATH_MOTO_TIER_02", "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION", "Mô tô có nồng độ cồn khí thở trên 0.25 đến 0.4 mg/l", "alcohol_and_substances", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.build_alcohol_breath_condition(0.25, 0.4), 6000000, 8000000, 10, "ND_168_2024_ART_7_CL_8_PT_B", "RULE_PT_ND168_ART7_CL13_PT_D")
        add_rule("RULE_ALCOHOL_BREATH_MOTO_TIER_03", "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION", "Mô tô có nồng độ cồn khí thở trên 0.4 mg/l", "alcohol_and_substances", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.build_alcohol_breath_condition(0.4, None), 10000000, 14000000, 10, "ND_168_2024_ART_7_CL_10", "RULE_PT_ND168_ART7_CL13_PT_D")

        # Moto Blood (3 tiers)
        add_rule("RULE_ALCOHOL_BLOOD_MOTO_TIER_01", "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION", "Mô tô có nồng độ cồn trong máu đến 50 mg/100ml", "alcohol_and_substances", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.build_alcohol_blood_condition(0, 50), 2000000, 3000000, 4, "ND_168_2024_ART_7_CL_6_PT_A", "RULE_PT_ND168_ART7_CL13_PT_B")
        add_rule("RULE_ALCOHOL_BLOOD_MOTO_TIER_02", "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION", "Mô tô có nồng độ cồn trong máu trên 50 đến 80 mg/100ml", "alcohol_and_substances", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.build_alcohol_blood_condition(50, 80), 6000000, 8000000, 10, "ND_168_2024_ART_7_CL_8_PT_B", "RULE_PT_ND168_ART7_CL13_PT_D")
        add_rule("RULE_ALCOHOL_BLOOD_MOTO_TIER_03", "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION", "Mô tô có nồng độ cồn trong máu trên 80 mg/100ml", "alcohol_and_substances", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.build_alcohol_blood_condition(80, None), 10000000, 14000000, 10, "ND_168_2024_ART_7_CL_10", "RULE_PT_ND168_ART7_CL13_PT_D")

        # -------------------------------------------------------------
        # 3. PROHIBITED SUBSTANCES (VIO_DRIVE_WITH_PROHIBITED_SUBSTANCE)
        # -------------------------------------------------------------
        add_rule("RULE_SUBSTANCE_CAR", "VIO_DRIVE_WITH_PROHIBITED_SUBSTANCE", "Ô tô có chất ma túy", "alcohol_and_substances", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("prohibited_substance_detected", "eq", True)]), 30000000, 40000000, 12, "ND_168_2024_ART_6_CL_11_PT_C", "RULE_PT_ND168_ART6_CL16_PT_E")
        add_rule("RULE_SUBSTANCE_MOTO", "VIO_DRIVE_WITH_PROHIBITED_SUBSTANCE", "Mô tô có chất ma túy", "alcohol_and_substances", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("prohibited_substance_detected", "eq", True)]), 8000000, 10000000, 0, "ND_168_2024_ART_7_CL_9_PT_E")

        # -------------------------------------------------------------
        # 4. TRAFFIC SIGNAL (VIO_TRAFFIC_SIGNAL_NONCOMPLIANCE)
        # -------------------------------------------------------------
        add_rule("RULE_RED_SIGNAL_CAR", "VIO_TRAFFIC_SIGNAL_NONCOMPLIANCE", "Ô tô không chấp hành tín hiệu đèn giao thông", "traffic_signal", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("traffic_signal_state", "in", ["red", "yellow"]), ConditionBuilder.leaf("vehicle_moving", "eq", True)]), 18000000, 20000000, 4, "ND_168_2024_ART_6_CL_9_PT_B", "RULE_PT_ND168_ART6_CL16_PT_B")
        add_rule("RULE_RED_SIGNAL_MOTO", "VIO_TRAFFIC_SIGNAL_NONCOMPLIANCE", "Mô tô không chấp hành tín hiệu đèn giao thông", "traffic_signal", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("traffic_signal_state", "in", ["red", "yellow"]), ConditionBuilder.leaf("vehicle_moving", "eq", True)]), 4000000, 6000000, 4, "ND_168_2024_ART_7_CL_7_PT_C", "RULE_PT_ND168_ART7_CL13_PT_B")

        # -------------------------------------------------------------
        # 5. TRAFFIC CONTROLLER (VIO_TRAFFIC_CONTROLLER_NONCOMPLIANCE)
        # -------------------------------------------------------------
        add_rule("RULE_CONTROLLER_CAR", "VIO_TRAFFIC_CONTROLLER_NONCOMPLIANCE", "Ô tô không chấp hành hiệu lệnh của CSGT", "traffic_signal", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("instruction_followed", "eq", False)]), 6000000, 8000000, 4, "ND_168_2024_ART_6_CL_6_PT_B", "RULE_PT_ND168_ART6_CL16_PT_B")
        add_rule("RULE_CONTROLLER_MOTO", "VIO_TRAFFIC_CONTROLLER_NONCOMPLIANCE", "Mô tô không chấp hành hiệu lệnh của CSGT", "traffic_signal", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("instruction_followed", "eq", False)]), 1000000, 2000000, 2, "ND_168_2024_ART_7_CL_5_PT_A", "RULE_PT_ND168_ART7_CL13_PT_A")

        # -------------------------------------------------------------
        # 6. PHONE USE (VIO_PHONE_USE_WHILE_DRIVING)
        # -------------------------------------------------------------
        add_rule("RULE_PHONE_USE_CAR", "VIO_PHONE_USE_WHILE_DRIVING", "Dùng tay cầm điện thoại khi lái xe ô tô", "driver_distraction", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("hand_held", "eq", True), ConditionBuilder.leaf("device_in_use", "eq", True), ConditionBuilder.leaf("vehicle_moving", "eq", True)]), 4000000, 6000000, 4, "ND_168_2024_ART_6_CL_5_PT_H", "RULE_PT_ND168_ART6_CL16_PT_B")
        add_rule("RULE_PHONE_USE_MOTO", "VIO_PHONE_USE_WHILE_DRIVING", "Dùng tay cầm điện thoại khi lái xe mô tô", "driver_distraction", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("hand_held", "eq", True), ConditionBuilder.leaf("device_in_use", "eq", True), ConditionBuilder.leaf("vehicle_moving", "eq", True)]), 800000, 1000000, 4, "ND_168_2024_ART_7_CL_4_PT_DD", "RULE_PT_ND168_ART7_CL13_PT_B")

        # -------------------------------------------------------------
        # 7. CHILD RESTRAINT (VIO_CHILD_RESTRAINT_NONCOMPLIANCE) - TEMPORAL CHANGE
        # -------------------------------------------------------------
        # Sub-rule 1: Missing restraint
        # V1: 2025-01-01 to 2026-08-15 (Fine 800k-1M)
        add_rule("RULE_CHILD_RESTRAINT_CAR_RESTRAINT", "VIO_CHILD_RESTRAINT_NONCOMPLIANCE", "Không dùng thiết bị an toàn cho trẻ em trên ô tô", "safety_equipment", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("child_age", "lt", 10), ConditionBuilder.leaf("child_height", "lt", 1.35), ConditionBuilder.leaf("child_restraint_used", "eq", False)]),
                 800000, 1000000, 0, "ND_168_2024_ART_6_CL_3_PT_M", effective_from="2025-01-01", effective_to="2026-08-15", version_num=1)
        # V2: 2026-08-15+ (Warning penalty under ND 238)
        add_rule("RULE_CHILD_RESTRAINT_CAR_RESTRAINT", "VIO_CHILD_RESTRAINT_NONCOMPLIANCE", "Không dùng thiết bị an toàn cho trẻ em trên ô tô (NĐ 238)", "safety_equipment", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("child_age", "lt", 10), ConditionBuilder.leaf("child_height", "lt", 1.35), ConditionBuilder.leaf("child_restraint_used", "eq", False)]),
                 None, None, 0, "ND_238_2026_ART_2_CL_1", effective_from="2026-08-15", effective_to=None, warning_penalty=True, amendment_id="AMD_ND_238_2026_0003", version_num=2)

        # Sub-rule 2: Seated in front row
        # V1: 2025-01-01 to 2026-08-15
        add_rule("RULE_CHILD_RESTRAINT_CAR_FRONT_SEAT", "VIO_CHILD_RESTRAINT_NONCOMPLIANCE", "Chở trẻ em ngồi cùng hàng ghế người lái trên ô tô", "safety_equipment", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("child_age", "lt", 10), ConditionBuilder.leaf("child_height", "lt", 1.35), ConditionBuilder.leaf("child_seated_front_row", "eq", True)]),
                 800000, 1000000, 0, "ND_168_2024_ART_6_CL_3_PT_M", effective_from="2025-01-01", effective_to="2026-08-15", version_num=1)
        # V2: 2026-08-15+
        add_rule("RULE_CHILD_RESTRAINT_CAR_FRONT_SEAT", "VIO_CHILD_RESTRAINT_NONCOMPLIANCE", "Chở trẻ em ngồi cùng hàng ghế người lái trên ô tô (NĐ 238)", "safety_equipment", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("child_age", "lt", 10), ConditionBuilder.leaf("child_height", "lt", 1.35), ConditionBuilder.leaf("child_seated_front_row", "eq", True)]),
                 800000, 1000000, 0, "ND_238_2026_ART_2_CL_2", effective_from="2026-08-15", effective_to=None, amendment_id="AMD_ND_238_2026_0004", version_num=2)

        # -------------------------------------------------------------
        # 8. SEATBELT (VIO_SEATBELT_NONCOMPLIANCE)
        # -------------------------------------------------------------
        add_rule("RULE_SEATBELT_CAR_DRIVER", "VIO_SEATBELT_NONCOMPLIANCE", "Người lái ô tô không thắt dây an toàn", "safety_equipment", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("actor_type", "eq", "driver"), ConditionBuilder.leaf("seatbelt_used", "eq", False)]), 800000, 1000000, 0, "ND_168_2024_ART_6_CL_3_PT_K")
        add_rule("RULE_SEATBELT_CAR_PASSENGER", "VIO_SEATBELT_NONCOMPLIANCE", "Người ngồi trên ô tô không thắt dây an toàn", "safety_equipment", ["passenger"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("actor_type", "eq", "passenger"), ConditionBuilder.leaf("seatbelt_used", "eq", False)]), 350000, 400000, 0, "ND_168_2024_ART_12_CL_4")

        # -------------------------------------------------------------
        # 9. HELMET (VIO_MOTORCYCLE_HELMET_NONCOMPLIANCE)
        # -------------------------------------------------------------
        add_rule("RULE_HELMET_MOTO_RIDER", "VIO_MOTORCYCLE_HELMET_NONCOMPLIANCE", "Người lái mô tô không đội mũ bảo hiểm", "safety_equipment", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("actor_type", "eq", "motorcycle_rider"), ConditionBuilder.any_of([ConditionBuilder.leaf("helmet_worn", "eq", False), ConditionBuilder.leaf("helmet_fastened", "eq", False)])]), 400000, 600000, 0, "ND_168_2024_ART_7_CL_2_PT_I")
        add_rule("RULE_HELMET_MOTO_PASSENGER", "VIO_MOTORCYCLE_HELMET_NONCOMPLIANCE", "Chở người ngồi trên mô tô không đội mũ bảo hiểm", "safety_equipment", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("actor_type", "eq", "motorcycle_rider"), ConditionBuilder.leaf("helmet_worn", "eq", False)]), 400000, 600000, 0, "ND_168_2024_ART_7_CL_2_PT_H")

        # -------------------------------------------------------------
        # 10. WRONG DIRECTION (VIO_WRONG_DIRECTION)
        # -------------------------------------------------------------
        add_rule("RULE_WRONG_DIRECTION_CAR_NORMAL", "VIO_WRONG_DIRECTION", "Ô tô đi ngược chiều đường bình thường", "lane_and_direction", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("travel_direction", "neq", "forward"), ConditionBuilder.leaf("location_type", "neq", "expressway")]), 12000000, 14000000, 6, "ND_168_2024_ART_6_CL_7_PT_C", "RULE_PT_ND168_ART6_CL16_PT_C")
        add_rule("RULE_WRONG_DIRECTION_CAR_EXPRESSWAY", "VIO_WRONG_DIRECTION", "Ô tô đi ngược chiều trên cao tốc", "lane_and_direction", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("travel_direction", "neq", "forward"), ConditionBuilder.leaf("location_type", "eq", "expressway")]), 20000000, 22000000, 10, "ND_168_2024_ART_6_CL_10_PT_A", "RULE_PT_ND168_ART6_CL16_PT_D")
        add_rule("RULE_WRONG_DIRECTION_MOTO", "VIO_WRONG_DIRECTION", "Mô tô đi ngược chiều", "lane_and_direction", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("travel_direction", "neq", "forward")]), 2000000, 3000000, 4, "ND_168_2024_ART_7_CL_6_PT_A", "RULE_PT_ND168_ART7_CL13_PT_B")

        # -------------------------------------------------------------
        # 11. WRONG LANE (VIO_WRONG_LANE)
        # -------------------------------------------------------------
        add_rule("RULE_WRONG_LANE_CAR", "VIO_WRONG_LANE", "Ô tô đi không đúng làn đường", "lane_and_direction", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("current_lane", "neq", "allowed_lane")]), 4000000, 6000000, 2, "ND_168_2024_ART_6_CL_5_PT_D", "RULE_PT_ND168_ART6_CL16_PT_A")
        add_rule("RULE_WRONG_LANE_MOTO", "VIO_WRONG_LANE", "Mô tô đi không đúng làn đường", "lane_and_direction", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("current_lane", "neq", "allowed_lane")]), 400000, 600000, 0, "ND_168_2024_ART_7_CL_2_PT_G")

        # -------------------------------------------------------------
        # 12. ILLEGAL STOPPING (VIO_ILLEGAL_STOPPING)
        # -------------------------------------------------------------
        add_rule("RULE_STOPPING_CAR_NORMAL", "VIO_ILLEGAL_STOPPING", "Ô tô dừng xe không đúng quy định đường thường", "stopping_and_parking", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("stopping_permitted", "eq", False), ConditionBuilder.leaf("location_type", "neq", "expressway")]), 600000, 800000, 0, "ND_168_2024_ART_6_CL_2_PT_DD")
        add_rule("RULE_STOPPING_CAR_EXPRESSWAY", "VIO_ILLEGAL_STOPPING", "Ô tô dừng xe trên cao tốc không đúng quy định", "stopping_and_parking", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("stopping_permitted", "eq", False), ConditionBuilder.leaf("location_type", "eq", "expressway")]), 12000000, 14000000, 6, "ND_168_2024_ART_6_CL_7_PT_C", "RULE_PT_ND168_ART6_CL16_PT_C")
        add_rule("RULE_STOPPING_MOTO", "VIO_ILLEGAL_STOPPING", "Mô tô dừng xe không đúng quy định", "stopping_and_parking", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("stopping_permitted", "eq", False)]), 200000, 400000, 0, "ND_168_2024_ART_7_CL_1_PT_D")

        # -------------------------------------------------------------
        # 13. ILLEGAL PARKING (VIO_ILLEGAL_PARKING)
        # -------------------------------------------------------------
        add_rule("RULE_PARKING_CAR_NORMAL", "VIO_ILLEGAL_PARKING", "Ô tô đỗ xe không đúng quy định đường thường", "stopping_and_parking", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("parking_permitted", "eq", False), ConditionBuilder.leaf("location_type", "neq", "expressway")]), 800000, 1000000, 0, "ND_168_2024_ART_6_CL_3_PT_E")
        add_rule("RULE_PARKING_CAR_EXPRESSWAY", "VIO_ILLEGAL_PARKING", "Ô tô đỗ xe trên cao tốc không đúng quy định", "stopping_and_parking", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("parking_permitted", "eq", False), ConditionBuilder.leaf("location_type", "eq", "expressway")]), 12000000, 14000000, 6, "ND_168_2024_ART_6_CL_7_PT_C", "RULE_PT_ND168_ART6_CL16_PT_C")
        add_rule("RULE_PARKING_MOTO", "VIO_ILLEGAL_PARKING", "Mô tô đỗ xe không đúng quy định", "stopping_and_parking", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("parking_permitted", "eq", False)]), 200000, 400000, 0, "ND_168_2024_ART_7_CL_1_PT_D")

        # -------------------------------------------------------------
        # 14. ILLEGAL OVERTAKE (VIO_ILLEGAL_OVERTAKE)
        # -------------------------------------------------------------
        add_rule("RULE_OVERTAKE_CAR", "VIO_ILLEGAL_OVERTAKE", "Ô tô vượt xe trong trường hợp cấm vượt", "overtaking", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("overtaking", "eq", True), ConditionBuilder.leaf("overtaking_permitted", "eq", False)]), 4000000, 6000000, 2, "ND_168_2024_ART_6_CL_5_PT_A", "RULE_PT_ND168_ART6_CL16_PT_A")
        add_rule("RULE_OVERTAKE_MOTO", "VIO_ILLEGAL_OVERTAKE", "Mô tô vượt xe trong trường hợp cấm vượt", "overtaking", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("overtaking", "eq", True), ConditionBuilder.leaf("overtaking_permitted", "eq", False)]), 600000, 800000, 0, "ND_168_2024_ART_7_CL_3_PT_C")

        # -------------------------------------------------------------
        # 15. ILLEGAL U-TURN (VIO_ILLEGAL_U_TURN)
        # -------------------------------------------------------------
        add_rule("RULE_U_TURN_CAR_NORMAL", "VIO_ILLEGAL_U_TURN", "Ô tô quay đầu xe trái quy định đường thường", "special_maneuvers", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("u_turn_permitted", "eq", False), ConditionBuilder.leaf("location_type", "neq", "expressway")]), 800000, 1000000, 0, "ND_168_2024_ART_6_CL_3_PT_I")
        add_rule("RULE_U_TURN_CAR_EXPRESSWAY", "VIO_ILLEGAL_U_TURN", "Ô tô quay đầu xe trên cao tốc", "special_maneuvers", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("u_turn_permitted", "eq", False), ConditionBuilder.leaf("location_type", "eq", "expressway")]), 20000000, 22000000, 10, "ND_168_2024_ART_6_CL_10_PT_A", "RULE_PT_ND168_ART6_CL16_PT_D")
        add_rule("RULE_U_TURN_MOTO", "VIO_ILLEGAL_U_TURN", "Mô tô quay đầu xe trái quy định", "special_maneuvers", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("u_turn_permitted", "eq", False)]), 400000, 600000, 0, "ND_168_2024_ART_7_CL_2_PT_E")

        # -------------------------------------------------------------
        # 16. FOLLOWING DISTANCE (VIO_UNSAFE_FOLLOWING_DISTANCE)
        # -------------------------------------------------------------
        add_rule("RULE_FOLLOWING_DISTANCE_CAR_NORMAL", "VIO_UNSAFE_FOLLOWING_DISTANCE", "Ô tô không giữ khoảng cách an toàn đường thường", "speed", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("following_distance", "lt", 10), ConditionBuilder.leaf("location_type", "neq", "expressway")]), 800000, 1000000, 0, "ND_168_2024_ART_6_CL_3_PT_L")
        add_rule("RULE_FOLLOWING_DISTANCE_CAR_EXPRESSWAY", "VIO_UNSAFE_FOLLOWING_DISTANCE", "Ô tô không giữ khoảng cách an toàn trên cao tốc", "speed", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("following_distance", "lt", 10), ConditionBuilder.leaf("location_type", "eq", "expressway")]), 4000000, 6000000, 2, "ND_168_2024_ART_6_CL_5_PT_G", "RULE_PT_ND168_ART6_CL16_PT_A")
        add_rule("RULE_FOLLOWING_DISTANCE_MOTO", "VIO_UNSAFE_FOLLOWING_DISTANCE", "Mô tô không giữ khoảng cách an toàn", "speed", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("following_distance", "lt", 5)]), 200000, 400000, 0, "ND_168_2024_ART_7_CL_1_PT_C")

        # -------------------------------------------------------------
        # 17. LANE CHANGE (VIO_UNSAFE_LANE_CHANGE)
        # -------------------------------------------------------------
        add_rule("RULE_LANE_CHANGE_CAR_NORMAL", "VIO_UNSAFE_LANE_CHANGE", "Ô tô chuyển làn không có tín hiệu đường thường", "lane_and_direction", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("lane_change_signal_used", "eq", False), ConditionBuilder.leaf("location_type", "neq", "expressway")]), 600000, 800000, 0, "ND_168_2024_ART_6_CL_2_PT_A")
        add_rule("RULE_LANE_CHANGE_CAR_EXPRESSWAY", "VIO_UNSAFE_LANE_CHANGE", "Ô tô chuyển làn không có tín hiệu trên cao tốc", "lane_and_direction", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("lane_change_signal_used", "eq", False), ConditionBuilder.leaf("location_type", "eq", "expressway")]), 4000000, 6000000, 2, "ND_168_2024_ART_6_CL_5_PT_G", "RULE_PT_ND168_ART6_CL16_PT_A")
        add_rule("RULE_LANE_CHANGE_MOTO", "VIO_UNSAFE_LANE_CHANGE", "Mô tô chuyển làn không có tín hiệu", "lane_and_direction", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("lane_change_signal_used", "eq", False)]), 200000, 400000, 0, "ND_168_2024_ART_7_CL_1_PT_E")

        # -------------------------------------------------------------
        # 18. REVERSING (VIO_REVERSING_IN_PROHIBITED_LOCATION, VIO_UNSAFE_REVERSING)
        # -------------------------------------------------------------
        add_rule("RULE_REVERSING_CAR_TUNNEL", "VIO_REVERSING_IN_PROHIBITED_LOCATION", "Ô tô lùi xe trong hầm đường bộ", "special_maneuvers", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("reversing", "eq", True), ConditionBuilder.leaf("reversing_permitted", "eq", False), ConditionBuilder.leaf("location_type", "eq", "tunnel")]), 800000, 1000000, 0, "ND_168_2024_ART_6_CL_3_PT_D")
        add_rule("RULE_REVERSING_CAR_EXPRESSWAY", "VIO_REVERSING_IN_PROHIBITED_LOCATION", "Ô tô lùi xe trên cao tốc", "special_maneuvers", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("reversing", "eq", True), ConditionBuilder.leaf("reversing_permitted", "eq", False), ConditionBuilder.leaf("location_type", "eq", "expressway")]), 20000000, 22000000, 10, "ND_168_2024_ART_6_CL_10_PT_A", "RULE_PT_ND168_ART6_CL16_PT_D")
        add_rule("RULE_UNSAFE_REVERSING_CAR", "VIO_UNSAFE_REVERSING", "Ô tô lùi xe không an toàn, không quan sát", "special_maneuvers", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("reversing", "eq", True), ConditionBuilder.leaf("maneuver_safe", "eq", False)]), 600000, 800000, 0, "ND_168_2024_ART_6_CL_2_PT_C")

        # -------------------------------------------------------------
        # 19. TURN SIGNAL (VIO_UNSAFE_TURN_OR_NO_SIGNAL)
        # -------------------------------------------------------------
        add_rule("RULE_TURN_CAR", "VIO_UNSAFE_TURN_OR_NO_SIGNAL", "Ô tô chuyển hướng không có tín hiệu", "special_maneuvers", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("turn_signal_used", "eq", False)]), 800000, 1000000, 0, "ND_168_2024_ART_6_CL_3_PT_C")
        add_rule("RULE_TURN_MOTO", "VIO_UNSAFE_TURN_OR_NO_SIGNAL", "Mô tô chuyển hướng không có tín hiệu", "special_maneuvers", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("turn_signal_used", "eq", False)]), 400000, 600000, 0, "ND_168_2024_ART_7_CL_2_PT_A")

        # -------------------------------------------------------------
        # 20. HEADLIGHTS (VIO_FAIL_USE_REQUIRED_HEADLIGHTS)
        # -------------------------------------------------------------
        add_rule("RULE_HEADLIGHT_CAR", "VIO_FAIL_USE_REQUIRED_HEADLIGHTS", "Ô tô không bật đèn chiếu sáng ban đêm", "safety_equipment", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("time_period", "eq", "night"), ConditionBuilder.leaf("headlights_on", "eq", False)]), 800000, 1000000, 0, "ND_168_2024_ART_6_CL_3_PT_G")
        add_rule("RULE_HEADLIGHT_MOTO", "VIO_FAIL_USE_REQUIRED_HEADLIGHTS", "Mô tô không bật đèn chiếu sáng ban đêm", "safety_equipment", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("time_period", "eq", "night"), ConditionBuilder.leaf("headlights_on", "eq", False)]), 200000, 400000, 0, "ND_168_2024_ART_7_CL_1_PT_G")

        # -------------------------------------------------------------
        # 21. HIGH BEAM (VIO_IMPROPER_HIGH_BEAM_USE)
        # -------------------------------------------------------------
        add_rule("RULE_HIGH_BEAM_CAR", "VIO_IMPROPER_HIGH_BEAM_USE", "Ô tô dùng đèn chiếu xa trong đô thị", "safety_equipment", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("high_beam_on", "eq", True), ConditionBuilder.leaf("location_type", "eq", "urban")]), 800000, 1000000, 0, "ND_168_2024_ART_6_CL_3_PT_B")
        add_rule("RULE_HIGH_BEAM_MOTO", "VIO_IMPROPER_HIGH_BEAM_USE", "Mô tô dùng đèn chiếu xa trong đô thị", "safety_equipment", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("high_beam_on", "eq", True), ConditionBuilder.leaf("location_type", "eq", "urban")]), 200000, 400000, 0, "ND_168_2024_ART_7_CL_1_PT_H")

        # -------------------------------------------------------------
        # 22. HORN USE (VIO_IMPROPER_HORN_USE)
        # -------------------------------------------------------------
        add_rule("RULE_HORN_CAR", "VIO_IMPROPER_HORN_USE", "Ô tô bấm còi trái quy định trong đô thị", "safety_equipment", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("horn_used", "eq", True), ConditionBuilder.leaf("horn_use_permitted", "eq", False)]), 400000, 600000, 0, "ND_168_2024_ART_6_CL_1_PT_A")
        add_rule("RULE_HORN_MOTO", "VIO_IMPROPER_HORN_USE", "Mô tô bấm còi trái quy định trong đô thị", "safety_equipment", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("horn_used", "eq", True), ConditionBuilder.leaf("horn_use_permitted", "eq", False)]), 200000, 400000, 0, "ND_168_2024_ART_7_CL_1_PT_C")

        # -------------------------------------------------------------
        # 23. DOOR OPENING (VIO_UNSAFE_DOOR_OPENING)
        # -------------------------------------------------------------
        add_rule("RULE_DOOR_OPENING_CAR", "VIO_UNSAFE_DOOR_OPENING", "Mở cửa xe ô tô không bảo đảm an toàn", "special_maneuvers", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("door_opened", "eq", True), ConditionBuilder.leaf("door_opening_safe", "eq", False)]), 800000, 1000000, 0, "ND_168_2024_ART_6_CL_3_PT_G")

        # -------------------------------------------------------------
        # 24. DRIVER LICENSE MISSING (VIO_DRIVE_WITHOUT_REQUIRED_LICENSE)
        # -------------------------------------------------------------
        add_rule("RULE_LICENSE_MISSING_CAR", "VIO_DRIVE_WITHOUT_REQUIRED_LICENSE", "Lái xe ô tô không có giấy phép lái xe", "driver_documents", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("driver_license_present", "eq", False)]), 8000000, 10000000, 0, "ND_168_2024_ART_18_CL_8_PT_DD")
        add_rule("RULE_LICENSE_MISSING_MOTO_TIER_01", "VIO_DRIVE_WITHOUT_REQUIRED_LICENSE", "Lái xe mô tô đến 125cc không có giấy phép lái xe", "driver_documents", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("driver_license_present", "eq", False), ConditionBuilder.leaf("vehicle_type", "in", ["motorcycle", "moped"])]), 2000000, 4000000, 0, "ND_168_2024_ART_18_CL_5_PT_A")
        add_rule("RULE_LICENSE_MISSING_MOTO_TIER_02", "VIO_DRIVE_WITHOUT_REQUIRED_LICENSE", "Lái xe mô tô trên 125cc không có giấy phép lái xe", "driver_documents", ["motorcycle_rider"], ["motorcycle"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("driver_license_present", "eq", False), ConditionBuilder.leaf("vehicle_type", "eq", "motorcycle")]), 6000000, 8000000, 0, "ND_168_2024_ART_18_CL_7_PT_B")

        # -------------------------------------------------------------
        # 25. DRIVER LICENSE INVALID (VIO_DRIVE_WITH_INVALID_LICENSE)
        # -------------------------------------------------------------
        add_rule("RULE_LICENSE_INVALID_CAR", "VIO_DRIVE_WITH_INVALID_LICENSE", "Lái xe ô tô sử dụng GPLX không hợp lệ / hết hạn", "driver_documents", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("driver_license_valid", "eq", False)]), 8000000, 10000000, 0, "ND_168_2024_ART_18_CL_8_PT_DD")
        add_rule("RULE_LICENSE_INVALID_MOTO", "VIO_DRIVE_WITH_INVALID_LICENSE", "Lái xe mô tô sử dụng GPLX không hợp lệ / hết hạn", "driver_documents", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("driver_license_valid", "eq", False)]), 2000000, 4000000, 0, "ND_168_2024_ART_18_CL_5_PT_A")

        # -------------------------------------------------------------
        # 26. DRIVER LICENSE WRONG CLASS (VIO_DRIVE_WITH_WRONG_LICENSE_CLASS)
        # -------------------------------------------------------------
        add_rule("RULE_LICENSE_WRONG_CLASS_CAR", "VIO_DRIVE_WITH_WRONG_LICENSE_CLASS", "Lái xe ô tô có GPLX không phù hợp hạng xe", "driver_documents", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("driver_license_class", "neq", "required_license_class")]), 8000000, 10000000, 0, "ND_168_2024_ART_18_CL_8_PT_A")

        # -------------------------------------------------------------
        # 27. LICENSE PLATE OBSCURED (VIO_LICENSE_PLATE_OBSCURED_OR_ALTERED)
        # -------------------------------------------------------------
        add_rule("RULE_LICENSE_PLATE_OBSCURED_CAR", "VIO_LICENSE_PLATE_OBSCURED_OR_ALTERED", "Ô tô che dán, làm mờ biển số", "vehicle_condition", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("registration_plate_state", "in", ["obscured", "altered", "covered"])]), 4000000, 6000000, 6, "ND_168_2024_ART_13_CL_8_PT_B", "RULE_PT_ND168_ART13_CL13_PT_B")
        add_rule("RULE_LICENSE_PLATE_OBSCURED_MOTO", "VIO_LICENSE_PLATE_OBSCURED_OR_ALTERED", "Mô tô che dán, làm mờ biển số", "vehicle_condition", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("registration_plate_state", "in", ["obscured", "altered", "covered"])]), 1000000, 2000000, 0, "ND_168_2024_ART_14_CL_3_PT_B")

        # -------------------------------------------------------------
        # 28. EXCESS PASSENGERS (VIO_MOTORCYCLE_EXCESS_PASSENGERS)
        # -------------------------------------------------------------
        add_rule("RULE_EXCESS_PASSENGERS_MOTO_02", "VIO_MOTORCYCLE_EXCESS_PASSENGERS", "Mô tô chở quá 01 người", "special_maneuvers", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("passenger_count", "eq", 2)]), 400000, 600000, 0, "ND_168_2024_ART_7_CL_2_PT_G")
        add_rule("RULE_EXCESS_PASSENGERS_MOTO_03_PLUS", "VIO_MOTORCYCLE_EXCESS_PASSENGERS", "Mô tô chở từ 02 người trở lên quá quy định", "special_maneuvers", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("passenger_count", "gte", 3)]), 600000, 800000, 2, "ND_168_2024_ART_7_CL_3_PT_B", "RULE_PT_ND168_ART7_CL13_PT_A")

        # -------------------------------------------------------------
        # 29. STUNT RIDING (VIO_MOTORCYCLE_STUNT_RIDING)
        # -------------------------------------------------------------
        add_rule("RULE_STUNT_RIDING_MOTO", "VIO_MOTORCYCLE_STUNT_RIDING", "Điều khiển xe mô tô buông hai tay, lạng lách", "special_maneuvers", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("stunt_action", "in", ["hands_off", "feet_control", "wheelie", "swerving"])]), 8000000, 10000000, 6, "ND_168_2024_ART_7_CL_9_PT_A", "RULE_PT_ND168_ART7_CL13_PT_C")

        # -------------------------------------------------------------
        # 30. OPERATE UNROADWORTHY VEHICLE (VIO_OPERATE_UNROADWORTHY_VEHICLE)
        # -------------------------------------------------------------
        add_rule("RULE_UNROADWORTHY_CAR", "VIO_OPERATE_UNROADWORTHY_VEHICLE", "Lái xe ô tô không bảo đảm tiêu chuẩn an toàn kỹ thuật", "vehicle_condition", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("vehicle_roadworthy", "eq", False)]), 400000, 600000, 0, "ND_168_2024_ART_13_CL_2_PT_A")
        add_rule("RULE_UNROADWORTHY_MOTO", "VIO_OPERATE_UNROADWORTHY_VEHICLE", "Lái xe mô tô không bảo đảm tiêu chuẩn an toàn kỹ thuật", "vehicle_condition", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("vehicle_roadworthy", "eq", False)]), 200000, 400000, 0, "ND_168_2024_ART_14_CL_1_PT_A")

        # -------------------------------------------------------------
        # 31. PEDESTRIAN CROSSING (VIO_PEDESTRIAN_CROSSING_NONCOMPLIANCE)
        # -------------------------------------------------------------
        add_rule("RULE_PEDESTRIAN_CROSSING", "VIO_PEDESTRIAN_CROSSING_NONCOMPLIANCE", "Người đi bộ qua đường không đúng quy định", "pedestrian_and_crossing", ["pedestrian"], ["vehicle"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("pedestrian_crossing", "eq", True), ConditionBuilder.leaf("pedestrian_signal_followed", "eq", False)]), 150000, 250000, 0, "ND_168_2024_ART_10_CL_1_PT_A")

        # -------------------------------------------------------------
        # 32. RAIL CROSSING (VIO_RAIL_CROSSING_NONCOMPLIANCE)
        # -------------------------------------------------------------
        add_rule("RULE_RAIL_CROSSING_CAR", "VIO_RAIL_CROSSING_NONCOMPLIANCE", "Ô tô vượt rào chắn đường ngang khi có tín hiệu", "intersection_and_right_of_way", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("rail_warning_active", "eq", True), ConditionBuilder.leaf("stopped_before_rail_crossing", "eq", False)]), 12000000, 14000000, 4, "ND_168_2024_ART_6_CL_7_PT_B", "RULE_PT_ND168_ART6_CL16_PT_B")
        add_rule("RULE_RAIL_CROSSING_MOTO", "VIO_RAIL_CROSSING_NONCOMPLIANCE", "Mô tô vượt rào chắn đường ngang khi có tín hiệu", "intersection_and_right_of_way", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("rail_warning_active", "eq", True), ConditionBuilder.leaf("stopped_before_rail_crossing", "eq", False)]), 4000000, 6000000, 6, "ND_168_2024_ART_7_CL_7_PT_B", "RULE_PT_ND168_ART7_CL13_PT_C")

        # -------------------------------------------------------------
        # 33. EMERGENCY LANE (VIO_EXPRESSWAY_EMERGENCY_LANE_MISUSE)
        # -------------------------------------------------------------
        add_rule("RULE_EMERGENCY_LANE_CAR", "VIO_EXPRESSWAY_EMERGENCY_LANE_MISUSE", "Ô tô chạy làn khẩn cấp trên cao tốc", "lane_and_direction", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("location_type", "eq", "expressway"), ConditionBuilder.leaf("emergency_lane_in_use", "eq", True), ConditionBuilder.leaf("emergency_condition", "eq", False)]), 4000000, 6000000, 2, "ND_168_2024_ART_6_CL_5_PT_G", "RULE_PT_ND168_ART6_CL16_PT_A")

        # -------------------------------------------------------------
        # 34. YIELD TO PEDESTRIAN (VIO_FAIL_YIELD_TO_PEDESTRIAN)
        # -------------------------------------------------------------
        add_rule("RULE_YIELD_PEDESTRIAN_CAR", "VIO_FAIL_YIELD_TO_PEDESTRIAN", "Ô tô không nhường đường cho người đi bộ qua đường", "pedestrian_and_crossing", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("pedestrian_present", "eq", True), ConditionBuilder.leaf("yielded_to_pedestrian", "eq", False)]), 600000, 800000, 0, "ND_168_2024_ART_6_CL_2_PT_DD")
        add_rule("RULE_YIELD_PEDESTRIAN_MOTO", "VIO_FAIL_YIELD_TO_PEDESTRIAN", "Mô tô không nhường đường cho người đi bộ qua đường", "pedestrian_and_crossing", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("pedestrian_present", "eq", True), ConditionBuilder.leaf("yielded_to_pedestrian", "eq", False)]), 200000, 400000, 0, "ND_168_2024_ART_7_CL_1")

        # -------------------------------------------------------------
        # 35. YIELD TO PRIORITY VEHICLE (VIO_FAIL_YIELD_TO_PRIORITY_VEHICLE)
        # -------------------------------------------------------------
        add_rule("RULE_YIELD_PRIORITY_CAR", "VIO_FAIL_YIELD_TO_PRIORITY_VEHICLE", "Ô tô không nhường đường cho xe ưu tiên", "intersection_and_right_of_way", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("priority_vehicle_signal_active", "eq", True), ConditionBuilder.leaf("required_yield_satisfied", "eq", False)]), 4000000, 6000000, 2, "ND_168_2024_ART_6_CL_5_PT_I", "RULE_PT_ND168_ART6_CL16_PT_A")
        add_rule("RULE_YIELD_PRIORITY_MOTO", "VIO_FAIL_YIELD_TO_PRIORITY_VEHICLE", "Mô tô không nhường đường cho xe ưu tiên", "intersection_and_right_of_way", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("priority_vehicle_signal_active", "eq", True), ConditionBuilder.leaf("required_yield_satisfied", "eq", False)]), 1000000, 2000000, 2, "ND_168_2024_ART_7_CL_5_PT_C", "RULE_PT_ND168_ART7_CL13_PT_A")

        # -------------------------------------------------------------
        # 36. YIELD AT INTERSECTION (VIO_FAIL_YIELD_AT_INTERSECTION)
        # -------------------------------------------------------------
        add_rule("RULE_YIELD_INTERSECTION_CAR", "VIO_FAIL_YIELD_AT_INTERSECTION", "Ô tô không nhường đường tại nơi giao nhau", "intersection_and_right_of_way", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("required_yield_satisfied", "eq", False)]), 800000, 1000000, 0, "ND_168_2024_ART_6_CL_3_PT_B")
        add_rule("RULE_YIELD_INTERSECTION_MOTO", "VIO_FAIL_YIELD_AT_INTERSECTION", "Mô tô không nhường đường tại nơi giao nhau", "intersection_and_right_of_way", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("required_yield_satisfied", "eq", False)]), 200000, 400000, 0, "ND_168_2024_ART_7_CL_1_PT_DD")

        # -------------------------------------------------------------
        # 37. YIELD ONCOMING (VIO_FAIL_YIELD_WHEN_MEETING_ONCOMING)
        # -------------------------------------------------------------
        add_rule("RULE_YIELD_ONCOMING_CAR", "VIO_FAIL_YIELD_WHEN_MEETING_ONCOMING", "Ô tô tránh xe đi ngược chiều không đúng quy định", "intersection_and_right_of_way", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("oncoming_vehicle_present", "eq", True), ConditionBuilder.leaf("required_yield_satisfied", "eq", False)]), 800000, 1000000, 0, "ND_168_2024_ART_6_CL_3_PT_B")
        add_rule("RULE_YIELD_ONCOMING_MOTO", "VIO_FAIL_YIELD_WHEN_MEETING_ONCOMING", "Mô tô tránh xe đi ngược chiều không đúng quy định", "intersection_and_right_of_way", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("oncoming_vehicle_present", "eq", True), ConditionBuilder.leaf("required_yield_satisfied", "eq", False)]), 200000, 400000, 0, "ND_168_2024_ART_7_CL_1_PT_B")

        # -------------------------------------------------------------
        # 38. YIELD TURNING (VIO_FAIL_YIELD_WHEN_TURNING)
        # -------------------------------------------------------------
        add_rule("RULE_YIELD_TURNING_CAR", "VIO_FAIL_YIELD_WHEN_TURNING", "Ô tô chuyển hướng không nhường đường", "special_maneuvers", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("maneuver_type", "eq", "turn"), ConditionBuilder.leaf("required_yield_satisfied", "eq", False)]), 800000, 1000000, 0, "ND_168_2024_ART_6_CL_3_PT_B")
        add_rule("RULE_YIELD_TURNING_MOTO", "VIO_FAIL_YIELD_WHEN_TURNING", "Mô tô chuyển hướng không nhường đường", "special_maneuvers", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("maneuver_type", "eq", "turn"), ConditionBuilder.leaf("required_yield_satisfied", "eq", False)]), 200000, 400000, 0, "ND_168_2024_ART_7_CL_1")

        # -------------------------------------------------------------
        # 39. YIELD TO OVERTAKING (VIO_FAIL_YIELD_TO_OVERTAKING_VEHICLE)
        # -------------------------------------------------------------
        add_rule("RULE_YIELD_OVERTAKING_CAR", "VIO_FAIL_YIELD_TO_OVERTAKING_VEHICLE", "Ô tô không nhường đường cho xe xin vượt", "overtaking", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("lead_vehicle_yielded", "eq", False)]), 2000000, 3000000, 0, "ND_168_2024_ART_6_CL_4_PT_D")
        add_rule("RULE_YIELD_OVERTAKING_MOTO", "VIO_FAIL_YIELD_TO_OVERTAKING_VEHICLE", "Mô tô không nhường đường cho xe xin vượt", "overtaking", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("lead_vehicle_yielded", "eq", False)]), 600000, 800000, 0, "ND_168_2024_ART_7_CL_3_PT_A")

        # -------------------------------------------------------------
        # 40. REDUCE SPEED FOR HAZARD (VIO_FAIL_REDUCE_SPEED_FOR_HAZARD)
        # -------------------------------------------------------------
        add_rule("RULE_REDUCE_SPEED_HAZARD_CAR", "VIO_FAIL_REDUCE_SPEED_FOR_HAZARD", "Ô tô không giảm tốc độ khi gặp chướng ngại vật/nguy hiểm", "speed", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("hazard_present", "eq", True), ConditionBuilder.leaf("speed_reduced", "eq", False)]), 800000, 1000000, 0, "ND_168_2024_ART_6_CL_3_PT_B")
        add_rule("RULE_REDUCE_SPEED_HAZARD_MOTO", "VIO_FAIL_REDUCE_SPEED_FOR_HAZARD", "Mô tô không giảm tốc độ khi gặp chướng ngại vật/nguy hiểm", "speed", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("hazard_present", "eq", True), ConditionBuilder.leaf("speed_reduced", "eq", False)]), 200000, 400000, 0, "ND_168_2024_ART_7_CL_1")

        # -------------------------------------------------------------
        # 41. ROAD SIGN NONCOMPLIANCE (VIO_ROAD_SIGN_NONCOMPLIANCE)
        # -------------------------------------------------------------
        add_rule("RULE_ROAD_SIGN_CAR", "VIO_ROAD_SIGN_NONCOMPLIANCE", "Ô tô không chấp hành hiệu lệnh biển báo hiệu", "road_sign_compliance", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("sign_present", "eq", True), ConditionBuilder.leaf("sign_instruction_followed", "eq", False)]), 400000, 600000, 0, "ND_168_2024_ART_6_CL_1_PT_A")
        add_rule("RULE_ROAD_SIGN_MOTO", "VIO_ROAD_SIGN_NONCOMPLIANCE", "Mô tô không chấp hành hiệu lệnh biển báo hiệu", "road_sign_compliance", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("sign_present", "eq", True), ConditionBuilder.leaf("sign_instruction_followed", "eq", False)]), 200000, 400000, 0, "ND_168_2024_ART_7_CL_1")

        # -------------------------------------------------------------
        # 42. ROAD MARKING NONCOMPLIANCE (VIO_ROAD_MARKING_NONCOMPLIANCE)
        # -------------------------------------------------------------
        add_rule("RULE_ROAD_MARKING_CAR", "VIO_ROAD_MARKING_NONCOMPLIANCE", "Ô tô không chấp hành vạch kẻ đường", "road_sign_compliance", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("road_marking_present", "eq", True), ConditionBuilder.leaf("road_marking_followed", "eq", False)]), 400000, 600000, 0, "ND_168_2024_ART_6_CL_1_PT_A")
        add_rule("RULE_ROAD_MARKING_MOTO", "VIO_ROAD_MARKING_NONCOMPLIANCE", "Mô tô không chấp hành vạch kẻ đường", "road_sign_compliance", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("road_marking_present", "eq", True), ConditionBuilder.leaf("road_marking_followed", "eq", False)]), 200000, 400000, 0, "ND_168_2024_ART_7_CL_1")

        # -------------------------------------------------------------
        # 43. VEHICLE DOCUMENT NOT CARRIED (VIO_REQUIRED_VEHICLE_DOCUMENT_NOT_CARRIED)
        # -------------------------------------------------------------
        add_rule("RULE_VEHICLE_DOC_NOT_CARRIED_CAR", "VIO_REQUIRED_VEHICLE_DOCUMENT_NOT_CARRIED", "Lái xe ô tô không mang theo chứng nhận đăng ký xe", "vehicle_documents", ["driver"], ["car"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("vehicle_document_present", "eq", False)]), 300000, 400000, 0, "ND_168_2024_ART_18_CL_3_PT_A")
        add_rule("RULE_VEHICLE_DOC_NOT_CARRIED_MOTO", "VIO_REQUIRED_VEHICLE_DOCUMENT_NOT_CARRIED", "Lái xe mô tô không mang theo chứng nhận đăng ký xe", "vehicle_documents", ["motorcycle_rider"], ["motorcycle", "moped"],
                 ConditionBuilder.all_of([ConditionBuilder.leaf("vehicle_document_present", "eq", False)]), 100000, 200000, 0, "ND_168_2024_ART_18_CL_2_PT_A")

        # Build rule_sets.json
        families = {}
        for r in violation_rules:
            fam = r.family
            if fam not in families:
                families[fam] = []
            families[fam].append(r.rule_id)

        rule_sets = {
            "kb_version": "0.1",
            "total_rules": len(violation_rules),
            "total_versions": len(rule_versions),
            "total_license_point_rules": len(license_point_rules),
            "rule_families": families
        }

        return violation_rules, rule_versions, license_point_rules, rule_sets

    build_all = build_all_rules
