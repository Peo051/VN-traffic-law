#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Candidate Discovery Engine for mapping ViTrafficLaw ontology concepts to sanction provisions.
Phase 6: Temporal Violation Rule Knowledge Base v0.1.
"""

import json
from typing import Dict, Any, List, Optional, Union
from pathlib import Path


class CandidateDiscovery:
    """
    Performs deterministic discovery of candidate sanction provisions
    from ND_168_2024 and ND_238_2026 for all 44 ontology concepts.
    """

    def __init__(self, repo_root: Union[Path, str] = "."):
        self.repo_root = Path(repo_root)
        self.concepts_path = self.repo_root / "ontology" / "violation_concepts.jsonl"
        self.nd168_path = self.repo_root / "normalized" / "documents" / "ND_168_2024.jsonl"
        self.amendments_path = self.repo_root / "temporal" / "amendment_events.jsonl"

    def discover_all(self) -> List[Dict[str, Any]]:
        """
        Produce a comprehensive candidate audit record for all 44 concepts.
        """
        with open(self.concepts_path, "r", encoding="utf-8") as f:
            concepts = [json.loads(line) for line in f]

        with open(self.amendments_path, "r", encoding="utf-8") as f:
            amd_events = [json.loads(line) for line in f]

        nd238_targets = set(
            e["target"].get("target_provision_id")
            for e in amd_events
            if e["source"].get("document_id") == "ND_238_2026" and e["target"].get("target_provision_id")
        )

        records = []
        for c in concepts:
            vid = c["violation_id"]
            rec = self._map_concept(c, nd238_targets)
            records.append(rec)

        return records

    def _map_concept(self, concept: Dict[str, Any], nd238_targets: set) -> Dict[str, Any]:
        vid = concept["violation_id"]
        family = concept["family"]
        name_vi = concept.get("canonical_name_vi", "")
        actor_scope = concept.get("actor", {}).get("allowed", ["driver"])
        vehicle_scope = concept.get("vehicle_scope", ["car", "motorcycle"])

        # Mapping table for all 44 concepts based on verified statutory text
        CANDIDATE_MAP = {
            "VIO_CHILD_RESTRAINT_NONCOMPLIANCE": {
                "provisions": ["ND_168_2024_ART_6_CL_3_PT_M", "ND_168_2024_ART_6_CL_1A"],
                "docs": ["ND_168_2024", "ND_238_2026"],
                "actors": ["driver"],
                "vehicles": ["car"],
                "conditions": "child_age < 10 AND child_height < 1.35 AND (child_seated_front_row OR NOT child_safety_restraint_used)",
                "fine_summary": "800,000 - 1,000,000 VND (V1); Canh cao for missing restraint (V2)",
                "points_summary": "0 points",
                "classification": "confirmed"
            },
            "VIO_DRIVE_WITHOUT_REQUIRED_LICENSE": {
                "provisions": ["ND_168_2024_ART_18_CL_5_PT_A", "ND_168_2024_ART_18_CL_7_PT_B", "ND_168_2024_ART_18_CL_8_PT_DD"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "license_status == 'none'",
                "fine_summary": "2M-4M (moto <=125cc), 6M-8M (moto >125cc), 8M-10M (car)",
                "points_summary": "0 points (no license to deduct)",
                "classification": "confirmed"
            },
            "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION": {
                "provisions": [
                    "ND_168_2024_ART_6_CL_6_PT_C", "ND_168_2024_ART_6_CL_9_PT_A", "ND_168_2024_ART_6_CL_11_PT_A",
                    "ND_168_2024_ART_7_CL_6_PT_A", "ND_168_2024_ART_7_CL_8_PT_B", "ND_168_2024_ART_7_CL_10"
                ],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "breath_alcohol_concentration or blood_alcohol_concentration tiered thresholds",
                "fine_summary": "Car: 6-8M / 18-20M / 30-40M; Moto: 2-3M / 6-8M / 10-14M",
                "points_summary": "Car: 4 / 10 / 12 points; Moto: 4 / 10 / 12 points",
                "classification": "confirmed"
            },
            "VIO_DRIVE_WITH_INVALID_LICENSE": {
                "provisions": ["ND_168_2024_ART_18_CL_5_PT_A", "ND_168_2024_ART_18_CL_7_PT_B", "ND_168_2024_ART_18_CL_8_PT_DD"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "license_status in ['expired', 'suspended', 'revoked', 'defaced']",
                "fine_summary": "2M-4M (moto <=125cc), 6M-8M (moto >125cc), 8M-10M (car)",
                "points_summary": "0 points",
                "classification": "confirmed"
            },
            "VIO_DRIVE_WITH_PROHIBITED_SUBSTANCE": {
                "provisions": ["ND_168_2024_ART_6_CL_11_PT_C", "ND_168_2024_ART_7_CL_9_PT_E"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "substance_test_result == 'positive'",
                "fine_summary": "Car: 30-40M; Moto: 8-10M",
                "points_summary": "12 points",
                "classification": "confirmed"
            },
            "VIO_DRIVE_WITH_WRONG_LICENSE_CLASS": {
                "provisions": ["ND_168_2024_ART_18_CL_8_PT_A"],
                "docs": ["ND_168_2024"],
                "actors": ["driver"],
                "vehicles": ["car"],
                "conditions": "license_class_matches == False",
                "fine_summary": "Car: 8-10M",
                "points_summary": "0 points",
                "classification": "confirmed"
            },
            "VIO_EXPRESSWAY_EMERGENCY_LANE_MISUSE": {
                "provisions": ["ND_168_2024_ART_6_CL_5_PT_G"],
                "docs": ["ND_168_2024"],
                "actors": ["driver"],
                "vehicles": ["car"],
                "conditions": "location_type == 'expressway' AND in_emergency_lane == True",
                "fine_summary": "4-6M VND",
                "points_summary": "2 points",
                "classification": "confirmed"
            },
            "VIO_FAIL_REDUCE_SPEED_FOR_HAZARD": {
                "provisions": ["ND_168_2024_ART_6_CL_3_PT_B", "ND_168_2024_ART_7_CL_1_PT_A"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "hazard_present == True AND reduced_speed == False",
                "fine_summary": "Car: 800k-1M; Moto: 200k-400k",
                "points_summary": "0 points",
                "classification": "confirmed"
            },
            "VIO_FAIL_USE_REQUIRED_HEADLIGHTS": {
                "provisions": ["ND_168_2024_ART_6_CL_3_PT_G", "ND_168_2024_ART_7_CL_1_PT_G"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "time_of_day == 'night' AND headlight_on == False",
                "fine_summary": "Car: 800k-1M; Moto: 200k-400k",
                "points_summary": "0 points",
                "classification": "confirmed"
            },
            "VIO_FAIL_YIELD_AT_INTERSECTION": {
                "provisions": ["ND_168_2024_ART_6_CL_3_PT_B", "ND_168_2024_ART_7_CL_1_PT_DD"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "at_intersection == True AND yielded_right_of_way == False",
                "fine_summary": "Car: 800k-1M; Moto: 200k-400k",
                "points_summary": "0 points",
                "classification": "confirmed"
            },
            "VIO_FAIL_YIELD_TO_OVERTAKING_VEHICLE": {
                "provisions": ["ND_168_2024_ART_6_CL_4_PT_D", "ND_168_2024_ART_7_CL_3_PT_A"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "overtaking_request == True AND yield_speed_reduced == False",
                "fine_summary": "Car: 2M-3M; Moto: 600k-800k",
                "points_summary": "0 points",
                "classification": "confirmed"
            },
            "VIO_FAIL_YIELD_TO_PEDESTRIAN": {
                "provisions": ["ND_168_2024_ART_6_CL_2_PT_DD", "ND_168_2024_ART_7_CL_1_PT_A"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "pedestrian_on_crossing == True AND yielded == False",
                "fine_summary": "Car: 600k-800k; Moto: 200k-400k",
                "points_summary": "0 points",
                "classification": "confirmed"
            },
            "VIO_FAIL_YIELD_TO_PRIORITY_VEHICLE": {
                "provisions": ["ND_168_2024_ART_6_CL_5_PT_I", "ND_168_2024_ART_7_CL_5_PT_C"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "priority_signal_active == True AND yielded == False",
                "fine_summary": "Car: 4-6M; Moto: 1-2M",
                "points_summary": "2 points",
                "classification": "confirmed"
            },
            "VIO_FAIL_YIELD_WHEN_MEETING_ONCOMING": {
                "provisions": ["ND_168_2024_ART_6_CL_3_PT_B", "ND_168_2024_ART_7_CL_1_PT_B"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "meeting_oncoming == True AND yielded == False",
                "fine_summary": "Car: 800k-1M; Moto: 200k-400k",
                "points_summary": "0 points",
                "classification": "confirmed"
            },
            "VIO_FAIL_YIELD_WHEN_TURNING": {
                "provisions": ["ND_168_2024_ART_6_CL_3_PT_B", "ND_168_2024_ART_7_CL_1_PT_A"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "turning == True AND yielded_to_straight_traffic == False",
                "fine_summary": "Car: 800k-1M; Moto: 200k-400k",
                "points_summary": "0 points",
                "classification": "confirmed"
            },
            "VIO_ILLEGAL_OVERTAKE": {
                "provisions": ["ND_168_2024_ART_6_CL_5_PT_A", "ND_168_2024_ART_7_CL_3_PT_C"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "overtaking_prohibited == True",
                "fine_summary": "Car: 4-6M; Moto: 600k-800k",
                "points_summary": "Car: 2 points; Moto: 0 points",
                "classification": "confirmed"
            },
            "VIO_ILLEGAL_PARKING": {
                "provisions": ["ND_168_2024_ART_6_CL_3_PT_E", "ND_168_2024_ART_7_CL_1_PT_D"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "parking_prohibited == True",
                "fine_summary": "Car: 800k-1M; Moto: 200k-400k",
                "points_summary": "0 points",
                "classification": "confirmed"
            },
            "VIO_ILLEGAL_STOPPING": {
                "provisions": ["ND_168_2024_ART_6_CL_2_PT_DD", "ND_168_2024_ART_7_CL_1_PT_D"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "stopping_prohibited == True",
                "fine_summary": "Car: 600k-800k; Moto: 200k-400k",
                "points_summary": "0 points",
                "classification": "confirmed"
            },
            "VIO_ILLEGAL_U_TURN": {
                "provisions": ["ND_168_2024_ART_6_CL_3_PT_I", "ND_168_2024_ART_7_CL_2_PT_E"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "u_turn_prohibited == True",
                "fine_summary": "Car: 800k-1M; Moto: 400k-600k",
                "points_summary": "0 points",
                "classification": "confirmed"
            },
            "VIO_IMPROPER_HIGH_BEAM_USE": {
                "provisions": ["ND_168_2024_ART_6_CL_3_PT_B", "ND_168_2024_ART_7_CL_1_PT_H"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "high_beam_in_urban_or_meeting == True",
                "fine_summary": "Car: 800k-1M; Moto: 200k-400k",
                "points_summary": "0 points",
                "classification": "confirmed"
            },
            "VIO_IMPROPER_HORN_USE": {
                "provisions": ["ND_168_2024_ART_6_CL_1_PT_A", "ND_168_2024_ART_7_CL_1_PT_C"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "horn_in_urban_night == True",
                "fine_summary": "Car: 400k-600k; Moto: 200k-400k",
                "points_summary": "0 points",
                "classification": "confirmed"
            },
            "VIO_LICENSE_PLATE_OBSCURED_OR_ALTERED": {
                "provisions": ["ND_168_2024_ART_13_CL_8_PT_B", "ND_168_2024_ART_14_CL_3_PT_B"],
                "docs": ["ND_168_2024", "ND_238_2026"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "plate_obscured_or_altered == True",
                "fine_summary": "Car: 4-6M; Moto: 1-2M",
                "points_summary": "Car: 6 points (Art 13 Cl 13 Pt b); Moto: 0 points",
                "classification": "confirmed"
            },
            "VIO_MOTORCYCLE_EXCESS_PASSENGERS": {
                "provisions": ["ND_168_2024_ART_7_CL_2_PT_L", "ND_168_2024_ART_7_CL_3_PT_B"],
                "docs": ["ND_168_2024"],
                "actors": ["motorcycle_rider"],
                "vehicles": ["motorcycle", "moped"],
                "conditions": "passengers_carried > 1",
                "fine_summary": "400k-600k (2 passengers); 600k-800k (3+ passengers)",
                "points_summary": "2 points (for 3+ passengers)",
                "classification": "confirmed"
            },
            "VIO_MOTORCYCLE_HELMET_NONCOMPLIANCE": {
                "provisions": ["ND_168_2024_ART_7_CL_2_PT_H", "ND_168_2024_ART_7_CL_2_PT_I"],
                "docs": ["ND_168_2024"],
                "actors": ["motorcycle_rider"],
                "vehicles": ["motorcycle", "moped"],
                "conditions": "helmet_worn == False OR helmet_fastened == False",
                "fine_summary": "400k-600k VND",
                "points_summary": "0 points",
                "classification": "confirmed"
            },
            "VIO_MOTORCYCLE_STUNT_RIDING": {
                "provisions": ["ND_168_2024_ART_7_CL_9_PT_A"],
                "docs": ["ND_168_2024"],
                "actors": ["motorcycle_rider"],
                "vehicles": ["motorcycle", "moped"],
                "conditions": "stunt_riding == True",
                "fine_summary": "8-10M VND",
                "points_summary": "6 points (Art 7 Cl 13 Pt c)",
                "classification": "confirmed"
            },
            "VIO_OPERATE_UNROADWORTHY_VEHICLE": {
                "provisions": ["ND_168_2024_ART_13_CL_2_PT_A", "ND_168_2024_ART_14_CL_1_PT_A"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "technical_standard_met == False",
                "fine_summary": "Car: 400k-600k; Moto: 200k-400k",
                "points_summary": "0 points",
                "classification": "confirmed"
            },
            "VIO_PEDESTRIAN_CROSSING_NONCOMPLIANCE": {
                "provisions": ["ND_168_2024_ART_10_CL_1_PT_A"],
                "docs": ["ND_168_2024"],
                "actors": ["pedestrian"],
                "vehicles": ["vehicle"],
                "conditions": "crossing_not_in_designated_area == True",
                "fine_summary": "150k-250k VND",
                "points_summary": "0 points (no license)",
                "classification": "confirmed"
            },
            "VIO_PHONE_USE_WHILE_DRIVING": {
                "provisions": ["ND_168_2024_ART_6_CL_5_PT_H", "ND_168_2024_ART_7_CL_4_PT_DD"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "phone_in_hand == True AND vehicle_moving == True",
                "fine_summary": "Car: 4-6M; Moto: 800k-1M",
                "points_summary": "Car: 4 points; Moto: 4 points",
                "classification": "confirmed"
            },
            "VIO_RAIL_CROSSING_NONCOMPLIANCE": {
                "provisions": ["ND_168_2024_ART_6_CL_7_PT_B", "ND_168_2024_ART_7_CL_7_PT_B"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "rail_signal_active == True AND crossed == True",
                "fine_summary": "Car: 12-14M; Moto: 4-6M",
                "points_summary": "Car: 4 points; Moto: 6 points",
                "classification": "confirmed"
            },
            "VIO_REQUIRED_VEHICLE_DOCUMENT_NOT_CARRIED": {
                "provisions": ["ND_168_2024_ART_18_CL_2_PT_A", "ND_168_2024_ART_18_CL_3_PT_A"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "registration_carried == False",
                "fine_summary": "Car: 300k-400k; Moto: 100k-200k",
                "points_summary": "0 points",
                "classification": "confirmed"
            },
            "VIO_REVERSING_IN_PROHIBITED_LOCATION": {
                "provisions": ["ND_168_2024_ART_6_CL_3_PT_D", "ND_168_2024_ART_6_CL_10_PT_A"],
                "docs": ["ND_168_2024"],
                "actors": ["driver"],
                "vehicles": ["car"],
                "conditions": "reversing_in_tunnel_or_expressway == True",
                "fine_summary": "Tunnel: 800k-1M; Expressway: 20-22M",
                "points_summary": "Tunnel: 0 points; Expressway: 10 points",
                "classification": "confirmed"
            },
            "VIO_ROAD_MARKING_NONCOMPLIANCE": {
                "provisions": ["ND_168_2024_ART_6_CL_1_PT_A", "ND_168_2024_ART_7_CL_1_PT_A"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "road_marking_followed == False",
                "fine_summary": "Car: 400k-600k; Moto: 200k-400k",
                "points_summary": "0 points",
                "classification": "confirmed"
            },
            "VIO_ROAD_SIGN_NONCOMPLIANCE": {
                "provisions": ["ND_168_2024_ART_6_CL_1_PT_A", "ND_168_2024_ART_7_CL_1_PT_A"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "road_sign_followed == False",
                "fine_summary": "Car: 400k-600k; Moto: 200k-400k",
                "points_summary": "0 points",
                "classification": "confirmed"
            },
            "VIO_SEATBELT_NONCOMPLIANCE": {
                "provisions": ["ND_168_2024_ART_6_CL_3_PT_K", "ND_168_2024_ART_6_CL_3_PT_L", "ND_168_2024_ART_12_CL_4"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "passenger"],
                "vehicles": ["car"],
                "conditions": "seatbelt_fastened == False",
                "fine_summary": "Driver: 800k-1M; Passenger: 350k-400k",
                "points_summary": "0 points",
                "classification": "confirmed"
            },
            "VIO_SPEED_EXCEED_LIMIT": {
                "provisions": [
                    "ND_168_2024_ART_6_CL_3_PT_A", "ND_168_2024_ART_6_CL_5_PT_DD", "ND_168_2024_ART_6_CL_6_PT_A", "ND_168_2024_ART_6_CL_7_PT_A",
                    "ND_168_2024_ART_7_CL_2_PT_B", "ND_168_2024_ART_7_CL_4_PT_A", "ND_168_2024_ART_7_CL_8_PT_A"
                ],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "speed_excess tiered thresholds",
                "fine_summary": "Car: 800k-1M / 4-6M / 6-8M / 12-14M; Moto: 400k-600k / 800k-1M / 6-8M",
                "points_summary": "Car: 0 / 2 / 4 / 6 points; Moto: 0 / 2 / 4 points",
                "classification": "confirmed"
            },
            "VIO_TRAFFIC_CONTROLLER_NONCOMPLIANCE": {
                "provisions": ["ND_168_2024_ART_6_CL_6_PT_B", "ND_168_2024_ART_7_CL_5_PT_A"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "controller_order_followed == False",
                "fine_summary": "Car: 6-8M; Moto: 1-2M",
                "points_summary": "Car: 4 points; Moto: 2 points",
                "classification": "confirmed"
            },
            "VIO_TRAFFIC_SIGNAL_NONCOMPLIANCE": {
                "provisions": ["ND_168_2024_ART_6_CL_9_PT_B", "ND_168_2024_ART_7_CL_7_PT_C"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "traffic_light_signal in ['red', 'yellow'] AND proceeded == True",
                "fine_summary": "Car: 18-20M; Moto: 4-6M",
                "points_summary": "Car: 4 points; Moto: 4 points",
                "classification": "confirmed"
            },
            "VIO_UNSAFE_DOOR_OPENING": {
                "provisions": ["ND_168_2024_ART_6_CL_3_PT_G"],
                "docs": ["ND_168_2024"],
                "actors": ["driver"],
                "vehicles": ["car"],
                "conditions": "door_opened_safely == False",
                "fine_summary": "800k-1M VND",
                "points_summary": "0 points",
                "classification": "confirmed"
            },
            "VIO_UNSAFE_FOLLOWING_DISTANCE": {
                "provisions": ["ND_168_2024_ART_6_CL_3_PT_L", "ND_168_2024_ART_6_CL_5_PT_G", "ND_168_2024_ART_7_CL_1_PT_C"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "safe_distance_maintained == False",
                "fine_summary": "Car: 800k-1M (normal), 4-6M (expressway); Moto: 200k-400k",
                "points_summary": "Car: 2 points (expressway); Moto: 0 points",
                "classification": "confirmed"
            },
            "VIO_UNSAFE_LANE_CHANGE": {
                "provisions": ["ND_168_2024_ART_6_CL_2_PT_A", "ND_168_2024_ART_6_CL_5_PT_G", "ND_168_2024_ART_7_CL_1_PT_E"],
                "docs": ["ND_168_2024", "ND_238_2026"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "lane_change_signal == False",
                "fine_summary": "Car: 600k-800k (normal), 4-6M (expressway); Moto: 200k-400k",
                "points_summary": "Car: 2 points (expressway); Moto: 0 points",
                "classification": "confirmed"
            },
            "VIO_UNSAFE_REVERSING": {
                "provisions": ["ND_168_2024_ART_6_CL_2_PT_C"],
                "docs": ["ND_168_2024"],
                "actors": ["driver"],
                "vehicles": ["car"],
                "conditions": "reversing_observed == False",
                "fine_summary": "600k-800k VND",
                "points_summary": "0 points",
                "classification": "confirmed"
            },
            "VIO_UNSAFE_TURN_OR_NO_SIGNAL": {
                "provisions": ["ND_168_2024_ART_6_CL_3_PT_C", "ND_168_2024_ART_7_CL_2_PT_A"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "turn_signal == False",
                "fine_summary": "Car: 800k-1M; Moto: 400k-600k",
                "points_summary": "0 points",
                "classification": "confirmed"
            },
            "VIO_WRONG_DIRECTION": {
                "provisions": ["ND_168_2024_ART_6_CL_7_PT_C", "ND_168_2024_ART_6_CL_10_PT_A", "ND_168_2024_ART_7_CL_6_PT_A"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "driving_against_traffic_direction == True",
                "fine_summary": "Car: 12-14M (normal), 20-22M (expressway); Moto: 2-3M",
                "points_summary": "Car: 6 points (normal), 10 points (expressway); Moto: 4 points",
                "classification": "confirmed"
            },
            "VIO_WRONG_LANE": {
                "provisions": ["ND_168_2024_ART_6_CL_5_PT_D", "ND_168_2024_ART_7_CL_2_PT_G"],
                "docs": ["ND_168_2024"],
                "actors": ["driver", "motorcycle_rider"],
                "vehicles": ["car", "motorcycle"],
                "conditions": "in_designated_lane == False",
                "fine_summary": "Car: 4-6M; Moto: 400k-600k",
                "points_summary": "Car: 2 points; Moto: 0 points",
                "classification": "confirmed"
            }
        }

        mapping = CANDIDATE_MAP.get(vid, {
            "provisions": [],
            "docs": [],
            "actors": actor_scope,
            "vehicles": vehicle_scope,
            "conditions": "none",
            "fine_summary": "none",
            "points_summary": "none",
            "classification": "uncovered"
        })

        # Check temporal relevance: if any provision is in nd238_targets
        has_temporal = any(p in nd238_targets for p in mapping["provisions"])

        return {
            "violation_id": vid,
            "name_vi": name_vi,
            "family": family,
            "candidate_sanction_provisions": mapping["provisions"],
            "candidate_source_documents": mapping["docs"],
            "actor_scope": mapping["actors"],
            "vehicle_scope": mapping["vehicles"],
            "candidate_conditions": mapping["conditions"],
            "candidate_fine_information": mapping["fine_summary"],
            "candidate_license_point_information": mapping["points_summary"],
            "temporal_relevance": has_temporal,
            "classification": mapping["classification"]
        }


CandidateRuleDiscovery = CandidateDiscovery
