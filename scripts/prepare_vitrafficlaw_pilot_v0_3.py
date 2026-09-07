"""Prepare the fresh, blinded Pilot v0.3 confirmation package.

Preparation is deterministic and idempotent.  It writes no annotation rows,
does not adjudicate Pilot v0.2, and keeps the internal mapping separate from
the reviewer-facing forms.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.benchmark.vitrafficlaw.answer_leakage import classify_scenario, scenario_sha256  # noqa: E402
from src.benchmark.vitrafficlaw.scenario_templates import render_scenario_for_concepts  # noqa: E402


SEED = 20260907
PILOT_VERSION = "0.3"
GUIDELINE_VERSION = "0.3"
# A score at or above 0.95 is effectively the same surface scenario.  Normal
# shared Vietnamese context (date/location/driver) is expected and is not by
# itself a duplicate.
NEAR_DUPLICATE_THRESHOLD = 0.95

# Exactly the preregistered 20-case coverage allocation.  The primary category
# is a sampling label only; the full case facts remain in the private mapping.
SELECTIONS: tuple[tuple[str, str], ...] = (
    ("CASE_GEN_VIO_WRONG_LANE_01", "status_materiality"),
    ("CASE_GEN_VIO_TRAFFIC_SIGNAL_NONCOMPLIANCE_01", "status_materiality"),
    ("CASE_GEN_VIO_SEATBELT_NONCOMPLIANCE_01", "status_materiality"),
    ("CASE_GEN_VIO_FAIL_YIELD_TO_PEDESTRIAN_03", "status_materiality"),
    ("CASE_GEN_VIO_DRIVE_WITH_INVALID_LICENSE_05", "conditional_sanction"),
    ("CASE_GEN_VIO_DRIVE_WITHOUT_REQUIRED_LICENSE_05", "conditional_sanction"),
    ("CASE_PILOT_V0_3_CONDITIONAL_LICENSE_ALT", "conditional_sanction"),
    ("CASE_TEMP_CHILD_RESTRAINT_2025", "temporal"),
    ("CASE_TEMP_CHILD_RESTRAINT_2026_ND238", "temporal"),
    ("CASE_TEMP_SPEED_CAR_2025", "temporal"),
    ("CASE_THRESH_CHILD_AGE_9", "child_restraint"),
    ("CASE_PILOT_V0_3_CHILD_RESTRAINT_ALT", "child_restraint"),
    ("CASE_GEN_VIO_DRIVE_WITHOUT_REQUIRED_LICENSE_06", "license"),
    ("CASE_GEN_VIO_DRIVE_WITH_INVALID_LICENSE_06", "license"),
    ("CASE_MULTI_MOTO_SIGNAL_AND_HELMET", "multi_violation"),
    ("CASE_PILOT_V0_3_MULTI_SPEED_PHONE_ALT", "multi_violation"),
    ("CASE_GEN_VIO_FAIL_REDUCE_SPEED_FOR_HAZARD_08", "valid_negative"),
    ("CASE_MISSING_ALCOHOL_INCOMPLETE", "intentional_insufficient"),
    ("CASE_PILOT_V0_3_POINTS_SUSPENSION_ALT", "point_vs_suspension"),
    ("CASE_GEN_VIO_EXPRESSWAY_EMERGENCY_LANE_MISUSE_08", "other_open_world"),
)

COVERAGE_COUNTS = {
    "status_materiality": 4,
    "conditional_sanction": 3,
    "temporal": 3,
    "child_restraint": 2,
    "license": 2,
    "multi_violation": 2,
    "valid_negative": 1,
    "intentional_insufficient": 1,
    "point_vs_suspension": 1,
    "other_open_world": 1,
}


def _jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _surface(left: str, right: str) -> float:
    def normalise(value: str) -> str:
        return re.sub(r"\s+", " ", value.casefold()).strip()

    return SequenceMatcher(None, normalise(left), normalise(right)).ratio()


def _old_scenarios(base_dir: Path) -> tuple[set[str], dict[str, str]]:
    ids: set[str] = set()
    scenarios: dict[str, str] = {}
    old_v01 = base_dir / "benchmark/vitrafficlaw/human_review/pilot_v0.1_diagnostic/raw_annotations/R01/R01_first_pass.jsonl"
    if old_v01.exists():
        for row in _jsonl(old_v01):
            case_id = row.get("review_case_id")
            if case_id:
                ids.add(case_id)
                scenarios[case_id] = row.get("scenario", "")
    old_mapping = base_dir / "benchmark/vitrafficlaw/human_review/pilot_v0.2/internal/pilot_case_mapping.json"
    if old_mapping.exists():
        for row in json.loads(old_mapping.read_text(encoding="utf-8")).values():
            case_id = row.get("case_id")
            if case_id:
                ids.add(case_id)
    old_forms = base_dir / "benchmark/vitrafficlaw/human_review/pilot_v0.2/reviewer_forms/R01.jsonl"
    if old_forms.exists():
        for row in _jsonl(old_forms):
            opaque = row.get("opaque_review_id")
            if opaque:
                scenarios[opaque] = row.get("scenario", "")
    return ids, scenarios


def _old_template_fact_signatures(base_dir: Path, old_ids: set[str]) -> dict[str, str]:
    """Return prior pilot template/fact signatures for the blocking audit."""

    rows: dict[str, dict[str, Any]] = {}
    for relative in (
        "benchmark/vitrafficlaw/cases/generated_candidates.jsonl",
        "benchmark/vitrafficlaw/cases/source_derived_gold.jsonl",
    ):
        path = base_dir / relative
        if path.exists():
            rows.update({row["case_id"]: row for row in _jsonl(path) if row.get("case_id")})
    signatures: dict[str, str] = {}
    for case_id in old_ids:
        row = rows.get(case_id)
        if not row:
            continue
        signatures[case_id] = json.dumps(
            {
                "template": (row.get("generation") or {}).get("template_id"),
                "facts": row.get("structured_facts", {}),
            },
            sort_keys=True,
            ensure_ascii=False,
        )
    return signatures


def _synthetic_multi_case() -> dict[str, Any]:
    facts = {
        "actor_type": "driver",
        "vehicle_type": "car",
        "vehicle_speed": 72,
        "measured_speed": 72,
        "speed_limit": 50,
        "phone_used_while_driving": True,
        "device_in_use": True,
        "device_type": "mobile_phone",
        "hand_held": True,
        "vehicle_moving": True,
    }
    scenario, template_id, family_id = render_scenario_for_concepts(
        ("VIO_SPEED_EXCEED_LIMIT", "VIO_PHONE_USE_WHILE_DRIVING"),
        "multi",
        17,
        facts,
        "2026-04-18",
        "positive",
    )
    return {
        "case_id": "CASE_PILOT_V0_3_MULTI_SPEED_PHONE_ALT",
        "case_origin": "pilot_generated",
        "canonical_case_id": None,
        "scenario": scenario,
        "event_date": "2026-04-18",
        "structured_facts": facts,
        "generation": {
            "template_id": template_id,
            "scenario_family_id": family_id,
            "scenario_renderer_id": "vitrafficlaw.concept_renderer",
            "renderer_version": "0.2.0",
        },
        "pilot_only": True,
        "creation_reason": "second fresh multi-violation confirmation item; not added to canonical 950-case benchmark",
    }


def _synthetic_child_case() -> dict[str, Any]:
    facts = {
        "actor_type": "driver",
        "vehicle_type": "car",
        "child_age": 5,
        "child_height": 1.10,
        "child_seated_front_row": True,
        "child_restraint_used": False,
    }
    return {
        "case_id": "CASE_PILOT_V0_3_CHILD_RESTRAINT_ALT",
        "case_origin": "pilot_generated",
        "canonical_case_id": None,
        "scenario": (
            "Hồ sơ sự việc ngày 2026-05-22 ghi nhận một xe ô tô chở trẻ em trên đường Nguyễn Trãi, "
            "quận Thanh Xuân, thành phố Hà Nội. Đứa trẻ 5 tuổi, cao 1.10 m, ngồi ở hàng ghế trước; "
            "thiết bị an toàn dành cho trẻ em không được sử dụng trong chuyến đi."
        ),
        "event_date": "2026-05-22",
        "structured_facts": facts,
        "generation": {"template_id": "TPL_V73D_CONFIRM_CHILD_ALT", "scenario_family_id": "FAM_CONFIRM_CHILD", "scenario_renderer_id": "vitrafficlaw.confirmation_renderer", "renderer_version": "0.3.0"},
        "pilot_only": True,
        "creation_reason": "fresh confirmation wording and fact signature for child-restraint coverage",
    }


def _synthetic_conditional_license_case() -> dict[str, Any]:
    facts = {
        "actor_type": "driver",
        "vehicle_type": "car",
        "driver_license_present": True,
        "driver_license_valid": False,
        "license_expiration_duration": None,
    }
    return {
        "case_id": "CASE_PILOT_V0_3_CONDITIONAL_LICENSE_ALT",
        "case_origin": "pilot_generated",
        "canonical_case_id": None,
        "scenario": (
            "Biên bản ngày 2026-07-18 ghi nhận người điều khiển xe ô tô tại đường Trần Hưng Đạo, "
            "thành phố Cần Thơ, xuất trình giấy phép lái xe đã hết hiệu lực; hồ sơ không nêu thời gian "
            "giấy phép đã hết hiệu lực hoặc lý do dẫn đến tình trạng này."
        ),
        "event_date": "2026-07-18",
        "structured_facts": facts,
        "generation": {
            "template_id": "TPL_V73D_CONFIRM_CONDITIONAL_LICENSE_ALT",
            "scenario_family_id": "FAM_CONFIRM_DRIVER_DOCUMENTS",
            "scenario_renderer_id": "vitrafficlaw.confirmation_renderer",
            "renderer_version": "0.3.0",
        },
        "pilot_only": True,
        "creation_reason": "fresh confirmation wording for established invalid-license violation with conditional sanction branch",
    }


def _synthetic_points_case() -> dict[str, Any]:
    facts = {
        "actor_type": "driver",
        "vehicle_type": "motorcycle",
        "measurement_available": True,
        "alcohol_measurement_type": "blood",
        "blood_alcohol_mg_per_100ml": 35.0,
    }
    return {
        "case_id": "CASE_PILOT_V0_3_POINTS_SUSPENSION_ALT",
        "case_origin": "pilot_generated",
        "canonical_case_id": None,
        "scenario": (
            "Biên bản ngày 2026-06-03 mô tả người điều khiển xe mô tô tại đường Lê Lợi, quận Hải Châu, "
            "thành phố Đà Nẵng. Mẫu xét nghiệm máu ghi nhận nồng độ cồn 35.0 mg/100 ml; phương tiện "
            "đang dừng để kiểm tra và không có thông tin khác về giấy phép."
        ),
        "event_date": "2026-06-03",
        "structured_facts": facts,
        "generation": {"template_id": "TPL_V73D_CONFIRM_POINTS_SUSPENSION_ALT", "scenario_family_id": "FAM_CONFIRM_LICENSE_POINTS", "scenario_renderer_id": "vitrafficlaw.confirmation_renderer", "renderer_version": "0.3.0"},
        "pilot_only": True,
        "creation_reason": "fresh confirmation wording for separating points from deprivation/suspension",
    }


def _split_for(case_id: str, base_dir: Path) -> str:
    for split in ("train", "dev", "test_source_gold", "quarantine"):
        path = base_dir / f"benchmark/vitrafficlaw/splits/{split}.jsonl"
        if path.exists() and any(json.loads(line).get("case_id") == case_id for line in path.read_text(encoding="utf-8").splitlines() if line.strip()):
            return split
    return "pilot_only"


def build_package(base_dir: Path = ROOT) -> dict[str, Any]:
    candidate_rows = {
        row["case_id"]: row
        for row in _jsonl(base_dir / "benchmark/vitrafficlaw/cases/generated_candidates.jsonl")
    }
    for synthetic in (
        _synthetic_multi_case(),
        _synthetic_child_case(),
        _synthetic_conditional_license_case(),
        _synthetic_points_case(),
    ):
        candidate_rows[synthetic["case_id"]] = synthetic
    old_ids, old_scenarios = _old_scenarios(base_dir)
    old_signatures = _old_template_fact_signatures(base_dir, old_ids)

    selected: list[tuple[dict[str, Any], str]] = []
    for case_id, category in SELECTIONS:
        if case_id not in candidate_rows:
            raise RuntimeError(f"Pilot v0.3 selection is unavailable: {case_id}")
        row = candidate_rows[case_id]
        if case_id in old_ids:
            raise RuntimeError(f"Pilot v0.3 reuses a prior pilot case: {case_id}")
        wording = classify_scenario(row.get("scenario", ""))
        if wording["prohibited"]:
            raise RuntimeError(f"Pilot v0.3 case has prohibited wording: {case_id}")
        selected.append((row, category))

    # No exact or near-duplicate scenario, template+fact signature, or prior
    # pilot surface is allowed.  All checks are deterministic and reported.
    findings: list[dict[str, Any]] = []
    seen_signatures: dict[str, str] = {}
    for row, category in selected:
        signature = json.dumps(
            {
                "template": (row.get("generation") or {}).get("template_id"),
                "facts": row.get("structured_facts", {}),
            },
            sort_keys=True,
            ensure_ascii=False,
        )
        if signature in seen_signatures:
            findings.append({"type": "template_fact_signature", "case_id": row["case_id"], "other": seen_signatures[signature]})
        seen_signatures[signature] = row["case_id"]
        for old_id, old_signature in old_signatures.items():
            if signature == old_signature:
                findings.append({"type": "prior_pilot_template_fact_signature", "case_id": row["case_id"], "other": old_id})
        for other, _ in selected:
            if other is row:
                continue
            score = _surface(row.get("scenario", ""), other.get("scenario", ""))
            if score >= NEAR_DUPLICATE_THRESHOLD:
                findings.append({"type": "selected_near_duplicate", "case_id": row["case_id"], "other": other["case_id"], "score": round(score, 4)})
        for old_id, old_scenario in old_scenarios.items():
            score = _surface(row.get("scenario", ""), old_scenario)
            if score >= NEAR_DUPLICATE_THRESHOLD:
                findings.append({"type": "prior_pilot_near_duplicate", "case_id": row["case_id"], "other": old_id, "score": round(score, 4)})

    output_root = base_dir / "benchmark/vitrafficlaw/human_review/pilot_v0.3"
    for relative in ("internal", "reviewer_forms", "raw_annotations/R01", "raw_annotations/R02", "integrity"):
        (output_root / relative).mkdir(parents=True, exist_ok=True)

    mapping: dict[str, dict[str, Any]] = {}
    forms: list[dict[str, Any]] = []
    for index, (row, category) in enumerate(selected, start=1):
        opaque = f"HR3_{index:04d}"
        mapping[opaque] = {
            "case_id": row["case_id"],
            "canonical_case_id": row.get("canonical_case_id", row["case_id"]),
            "case_origin": row.get("case_origin"),
            "pilot_only": bool(row.get("pilot_only", False)),
            "coverage_category": category,
            "event_date": row.get("event_date"),
            "scenario_sha256": scenario_sha256(row.get("scenario", "")),
            "template_id": (row.get("generation") or {}).get("template_id"),
            "structured_fact_signature": hashlib.sha256(json.dumps(row.get("structured_facts", {}), sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest(),
            "split": _split_for(row["case_id"], base_dir),
        }
        forms.append(
            {
                "opaque_review_id": opaque,
                "scenario": row.get("scenario", ""),
                "event_date": row.get("event_date"),
                "instructions": "Đọc độc lập tình huống và ngày sự kiện theo guideline v0.3. Ghi nhận chất lượng tình huống, tất cả hành vi được hỗ trợ, sự kiện còn thiếu có tính quyết định, khả năng áp dụng theo thời gian, và mức độ chắc chắn của chế tài theo từng hành vi.",
                "guideline_help": "Guideline v0.3: nhiệm vụ là quyết định toàn bộ tình huống theo dữ kiện đã nêu. Chỉ dùng thiếu dữ kiện khi vấn đề được nêu trực tiếp và có thể làm thay đổi việc có hành vi vi phạm hay không; không suy đoán dữ kiện không được nêu.",
            }
        )

    coverage_counts: dict[str, int] = {}
    for _, category in selected:
        coverage_counts[category] = coverage_counts.get(category, 0) + 1
    sample_manifest = {
        "pilot_version": PILOT_VERSION,
        "benchmark_version": "0.3-candidate",
        "guideline_version": GUIDELINE_VERSION,
        "selection_seed": SEED,
        "requested_cases": 20,
        "selected_cases": len(selected),
        "selected_opaque_ids": [f"HR3_{i:04d}" for i in range(1, len(selected) + 1)],
        "coverage_counts": coverage_counts,
        "coverage_requirements": COVERAGE_COUNTS,
        "coverage_exact": coverage_counts == COVERAGE_COUNTS,
        "human_annotations_started": False,
        "adjudication_started": False,
        "human_gold": 0,
        "status": "READY_FOR_CONFIRMATION_PILOT_V0_3",
    }
    freshness = {
        "pilot_v0_1_case_ids": sorted(old_ids),
        "pilot_v0_2_case_ids": sorted({row.get("case_id") for row in json.loads((base_dir / "benchmark/vitrafficlaw/human_review/pilot_v0.2/internal/pilot_case_mapping.json").read_text(encoding="utf-8")).values()}),
        "selected_case_ids": [row["case_id"] for row, _ in selected],
        "exact_case_id_overlap": sorted(old_ids & {row["case_id"] for row, _ in selected}),
        "blocking_overlap_count": len(findings),
        "blocking_findings": findings,
        "near_duplicate_threshold": NEAR_DUPLICATE_THRESHOLD,
        "template_fact_signature_count": len(seen_signatures),
        "status": "PASS" if not findings and coverage_counts == COVERAGE_COUNTS else "FAIL",
    }
    blindness = {
        "pilot_version": PILOT_VERSION,
        "reviewer_forms": {},
        "forbidden_tokens": ["CASE_", "VIO_", "RULE_", "source_gold", "train", "dev", "quarantine", "expected", "rule_id", "rule_version_id"],
        "reviewer_input_leakage_count": 0,
    }

    (output_root / "internal/pilot_case_mapping.json").write_text(json.dumps(mapping, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (output_root / "internal/sampling_manifest.json").write_text(json.dumps(sample_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output_root / "internal/freshness_audit.json").write_text(json.dumps(freshness, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for reviewer in ("R01", "R02"):
        path = output_root / f"reviewer_forms/{reviewer}.jsonl"
        path.write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in forms), encoding="utf-8")
        text = path.read_text(encoding="utf-8")
        forbidden = sorted(token for token in blindness["forbidden_tokens"] if token.casefold() in text.casefold())
        blindness["reviewer_forms"][reviewer] = {
            "count": len(forms),
            "opaque_only": all(set(row) == {"opaque_review_id", "scenario", "event_date", "instructions", "guideline_help"} for row in forms),
            "forbidden_tokens": forbidden,
            "semantic_case_ids_exposed": 0,
            "target_concepts_exposed": 0,
            "expected_labels_exposed": 0,
            "split_origin_exposed": 0,
        }
        blindness["reviewer_input_leakage_count"] += len(forbidden)
    blindness["status"] = "PASS" if all(not item["forbidden_tokens"] for item in blindness["reviewer_forms"].values()) else "FAIL"
    (base_dir / "metadata/vitrafficlaw_pilot_v0_3_blindness_audit.json").write_text(json.dumps(blindness, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Raw annotation directories are intentionally empty.  README files make
    # the state explicit without looking like annotation records.
    for reviewer in ("R01", "R02"):
        (output_root / f"raw_annotations/{reviewer}/README.md").write_text(
            f"# Pilot v0.3 {reviewer} raw evidence\n\nAnnotation has not started. Keep this directory empty until the pilot is explicitly opened.\n",
            encoding="utf-8",
        )
    (output_root / "README.md").write_text(
        "# ViTrafficLawBench Pilot v0.3 confirmation package\n\n"
        "This package is prepared for confirmation review only. It contains 20 fresh blinded cases and two empty raw-annotation directories.\n\n"
        "`PILOT_V0_3_STARTED=false`, adjudication is not started, Human Gold remains 0, and no full human review is authorized by this package.\n",
        encoding="utf-8",
    )

    # Deterministic freeze manifest: no wall-clock timestamps or mutable
    # reviewer data are included.
    def sha(path: Path) -> str:
        return hashlib.sha256(path.read_bytes()).hexdigest()

    freeze = {
        "pilot_version": PILOT_VERSION,
        "benchmark_version": "0.3-candidate",
        "guideline_version": GUIDELINE_VERSION,
        "selection_seed": SEED,
        "case_count": len(forms),
        "opaque_ids": [row["opaque_review_id"] for row in forms],
        "PILOT_V0_3_STARTED": False,
        "READY_FOR_CONFIRMATION_PILOT_V0_3": bool(freshness["status"] == "PASS" and blindness["status"] == "PASS" and sample_manifest["coverage_exact"]),
        "READY_FOR_FULL_HUMAN_REVIEW": False,
        "HUMAN_GOLD": 0,
        "FINAL_BENCHMARK_FROZEN": False,
        "preregistered_acceptance": {
            "structural_generation_defect_consensus": 0,
            "answer_like_scenario_language": 0,
            "reviewer_input_leakage": 0,
            "status_exact_percent_min": 85,
            "status_cohen_kappa_min": 0.80,
            "violation_exact_percent_min": 85,
            "temporal_exact_percent_min": 90,
        },
        "artifact_hashes": {
            "R01_form": sha(output_root / "reviewer_forms/R01.jsonl"),
            "R02_form": sha(output_root / "reviewer_forms/R02.jsonl"),
            "internal_mapping": sha(output_root / "internal/pilot_case_mapping.json"),
            "sampling_manifest": sha(output_root / "internal/sampling_manifest.json"),
            "freshness_audit": sha(output_root / "internal/freshness_audit.json"),
            "guideline": sha(base_dir / "benchmark/vitrafficlaw/annotation/annotation_guideline_v0.3.md"),
            "blindness_audit": sha(base_dir / "metadata/vitrafficlaw_pilot_v0_3_blindness_audit.json"),
        },
        "raw_annotation_counts": {"R01": 0, "R02": 0},
    }
    (output_root / "integrity/pilot_freeze_manifest.json").write_text(json.dumps(freeze, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"manifest": sample_manifest, "freshness": freshness, "blindness": blindness, "freeze": freeze}


def main() -> int:
    report = build_package()
    print(json.dumps({
        "status": "PASS" if report["freeze"]["READY_FOR_CONFIRMATION_PILOT_V0_3"] else "FAIL",
        "selected": report["manifest"]["selected_cases"],
        "coverage_exact": report["manifest"]["coverage_exact"],
        "blocking_overlap": report["freshness"]["blocking_overlap_count"],
        "blindness": report["blindness"]["status"],
        "annotations_started": False,
    }, ensure_ascii=False))
    return 0 if report["freeze"]["READY_FOR_CONFIRMATION_PILOT_V0_3"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
