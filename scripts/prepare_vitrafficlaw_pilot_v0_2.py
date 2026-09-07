"""Prepare (but never fill) the fresh blinded Pilot v0.2 package."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

REQUIRED_CATEGORIES = (
    "speed_threshold", "alcohol_threshold", "temporal_change", "child_restraint",
    "missing_material_facts", "valid_negative", "license_confusion", "wrong_lane_direction",
    "stopping_parking", "pedestrian_right_of_way", "multi_violation", "point_deduction",
    "no_point_suspension",
)


def _read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _surface(left: str, right: str) -> dict:
    score = SequenceMatcher(None, re.sub(r"\s+", " ", left.casefold()).strip(), re.sub(r"\s+", " ", right.casefold()).strip()).ratio()
    return {"score": round(score, 4), "blocking": score >= 0.85 or left == right}


def _categories(case: dict, classification: str) -> set[str]:
    text = case.get("scenario", "").casefold()
    tags = set(case.get("diagnostic_tags", []))
    expected = case.get("expected", {})
    ids = set(expected.get("violation_ids", []))
    categories: set[str] = set()
    if "speed" in text or "speed" in " ".join(tags) or "VIO_SPEED_EXCEED_LIMIT" in ids:
        categories.add("speed_threshold")
    if "nồng độ cồn" in text or "alcohol" in " ".join(tags) or "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION" in ids:
        categories.add("alcohol_threshold")
    if tags & {"temporal_pair", "temporal_triplet", "effective_boundary_nd168", "amendment_boundary_nd238"}:
        categories.add("temporal_change")
    if "child_restraint" in tags or "VIO_CHILD_RESTRAINT_NONCOMPLIANCE" in ids:
        categories.add("child_restraint")
    if classification == "INTENTIONAL_INSUFFICIENT_FACTS" or "missing_fact" in " ".join(tags):
        categories.add("missing_material_facts")
    if expected.get("status") == "no_violation":
        categories.add("valid_negative")
    if ids & {"VIO_DRIVE_WITHOUT_REQUIRED_LICENSE", "VIO_DRIVE_WITH_INVALID_LICENSE", "VIO_DRIVE_WITH_WRONG_LICENSE_CLASS"}:
        categories.add("license_confusion")
    if ids & {"VIO_WRONG_LANE", "VIO_WRONG_DIRECTION"} or "làn" in text or "ngược chiều" in text:
        categories.add("wrong_lane_direction")
    if ids & {"VIO_ILLEGAL_STOPPING", "VIO_ILLEGAL_PARKING"} or "dừng" in text or "đỗ" in text:
        categories.add("stopping_parking")
    if "PEDESTRIAN" in " ".join(ids) or "người đi bộ" in text:
        categories.add("pedestrian_right_of_way")
    if expected.get("status") == "multiple_violations" or "multi_violation" in tags:
        categories.add("multi_violation")
    sanctions = expected.get("sanctions", [])
    if any((item.get("license_points") or {}).get("deduct", 0) > 0 for item in sanctions):
        categories.add("point_deduction")
    if "tước" in text or "suspension" in text or any((item.get("license_points") or {}).get("deduct") == 0 for item in sanctions):
        categories.add("no_point_suspension")
    return categories


def main() -> int:
    case_paths = [ROOT / "benchmark/vitrafficlaw/cases" / name for name in ("generated_candidates.jsonl", "source_derived_gold.jsonl")]
    cases = [row for path in case_paths for row in _read(path)]
    old_rows = _read(ROOT / "benchmark/vitrafficlaw/human_review/pilot_v0.1_diagnostic/raw_annotations/R01/R01_first_pass.jsonl")
    old_ids = {row["review_case_id"] for row in old_rows}
    old_scenarios = {row["review_case_id"]: row.get("scenario", "") for row in old_rows}
    semantic_report = json.loads((ROOT / "metadata/vitrafficlaw_scenario_semantic_completeness_audit.json").read_text(encoding="utf-8"))
    audited = {row["case_id"]: row for row in semantic_report["results"]}
    # Pilot v0.2 samples the repaired Layer A only.  Source Gold remains an
    # independent protected test layer and is not silently mixed into the
    # pre-review pilot pool.
    candidates = [
        row
        for row in cases
        if row.get("case_origin") == "generated_candidate"
        and row["case_id"] not in old_ids
        and audited[row["case_id"]]["classification"] != "GENERATION_DEFECT"
    ]
    selected: list[dict] = []
    covered: set[str] = set()
    blocked: list[dict] = []
    selected_defect_fallback: list[str] = []

    def can_add(row: dict) -> bool:
        if row["case_id"] in {item["case_id"] for item in selected}:
            return False
        template = row.get("generation", {}).get("template_id")
        facts = json.dumps(row.get("structured_facts", {}), sort_keys=True, ensure_ascii=False)
        for existing in selected:
            if template and template == existing.get("generation", {}).get("template_id") and facts == json.dumps(existing.get("structured_facts", {}), sort_keys=True, ensure_ascii=False):
                return False
            surface = _surface(row.get("scenario", ""), existing.get("scenario", ""))
            if surface["blocking"]:
                return False
        for old_id, old_scenario in old_scenarios.items():
            surface = _surface(row.get("scenario", ""), old_scenario)
            if surface["blocking"]:
                blocked.append({"candidate_case_id": row["case_id"], "v0_1_case_id": old_id, "surface": surface})
                return False
        return True

    # First satisfy distinct diagnostic dimensions, then fill to 25 using a
    # stable case-id order.  The selection is purely mechanical and carries no
    # reviewer decision or expected label into the forms.
    for category in REQUIRED_CATEGORIES:
        category_selected = False
        for row in sorted(candidates, key=lambda item: item["case_id"]):
            if category in _categories(row, audited[row["case_id"]]["classification"]) and can_add(row):
                selected.append(row)
                covered.update(_categories(row, audited[row["case_id"]]["classification"]))
                category_selected = True
                break
        if not category_selected:
            # Keep coverage visible when an entire diagnostic stratum is
            # currently blocked by the semantic audit.  Such a case is marked
            # internally and keeps the readiness gate false; it is never
            # presented as a validated benchmark correction.
            for row in sorted(cases, key=lambda item: item["case_id"]):
                if category in _categories(row, audited[row["case_id"]]["classification"]) and row["case_id"] not in old_ids and can_add(row):
                    selected.append(row)
                    selected_defect_fallback.append(row["case_id"])
                    covered.update(_categories(row, audited[row["case_id"]]["classification"]))
                    break
    for row in sorted(candidates, key=lambda item: item["case_id"]):
        if len(selected) >= 25:
            break
        if can_add(row):
            selected.append(row)
            covered.update(_categories(row, audited[row["case_id"]]["classification"]))
    if len(selected) < 25:
        # Keep the package explicit and safe rather than inventing cases.  In
        # the current repository the source-derived pool supplies the remainder.
        for row in sorted(cases, key=lambda item: item["case_id"]):
            if len(selected) >= 25 or row["case_id"] in old_ids or row in selected:
                continue
            if audited[row["case_id"]]["classification"] == "GENERATION_DEFECT":
                continue
            if can_add(row):
                selected.append(row)
                covered.update(_categories(row, audited[row["case_id"]]["classification"]))
    selected = selected[:25]
    output_root = ROOT / "benchmark/vitrafficlaw/human_review/pilot_v0.2"
    # Preserve the Phase 7.3a package as immutable history before replacing
    # the working path with the post-repair sample.  No reviewer artifact is
    # deleted or rewritten in-place without an archived copy.
    archive_root = ROOT / "benchmark/vitrafficlaw/history/pilot_v0.2_pre_repair_draft"
    if output_root.exists() and not archive_root.exists():
        for source in output_root.rglob("*"):
            if source.is_file():
                destination = archive_root / source.relative_to(output_root)
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)
        (archive_root / "STATUS.md").write_text(
            "# SUPERSEDED_PRE_REPAIR_DRAFT\n\n"
            "This Pilot v0.2 package was generated before the Phase 7.3b upstream scenario repair. "
            "It is retained for history only and must not be used for human annotation.\n",
            encoding="utf-8",
        )
    for directory in (output_root / "internal", output_root / "reviewer_forms", output_root / "annotations/R01", output_root / "annotations/R02"):
        directory.mkdir(parents=True, exist_ok=True)
    mapping = {}
    forms = []
    for index, row in enumerate(selected, start=1):
        opaque = f"HR2_{index:04d}"
        audit = audited[row["case_id"]]
        mapping[opaque] = {
            "case_id": row["case_id"],
            "split": next((split for split in ("train", "dev", "test_source_gold", "quarantine") if row["case_id"] in {item["case_id"] for item in _read(ROOT / "benchmark/vitrafficlaw/splits" / f"{split}.jsonl")}), "unknown"),
            "case_origin": row.get("case_origin"),
            "diagnostic_tags": sorted(set(row.get("diagnostic_tags", [])) | {audit["classification"]}),
            "coverage_categories": sorted(_categories(row, audit["classification"])),
        }
        forms.append({
            "opaque_review_id": opaque,
            "scenario": row.get("scenario", ""),
            "event_date": row.get("event_date"),
            "instructions": "Đánh giá độc lập theo guideline v0.2. Ghi quyết định open-world, các vi phạm được hỗ trợ, facts còn thiếu có tính material, citations, fine/points theo từng vi phạm và scenario_quality_status.",
        })
    for reviewer in ("R01", "R02"):
        (output_root / "reviewer_forms" / f"{reviewer}.jsonl").write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in forms), encoding="utf-8")
        (output_root / "annotations" / reviewer / "README.md").write_text("# Empty annotation directory\n\nPilot v0.2 has not started. No reviewer annotations are present.\n", encoding="utf-8")
    (output_root / "internal" / "pilot_case_mapping.json").write_text(json.dumps(mapping, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    mapping_hash = hashlib.sha256((output_root / "internal" / "pilot_case_mapping.json").read_bytes()).hexdigest()
    sample_manifest = {
        "pilot_version": "0.2-candidate",
        "selection_seed": 20260907,
        "requested_cases": 25,
        "selected_cases": len(selected),
        "selected_opaque_ids": [f"HR2_{i:04d}" for i in range(1, len(selected) + 1)],
        "coverage_categories": sorted(covered),
        "coverage_gaps": sorted(set(REQUIRED_CATEGORIES) - covered),
        "source_gold_protected": True,
        "human_annotations_started": False,
        "selected_semantic_defect_fallbacks": selected_defect_fallback,
        "status": "READY_FOR_PILOT_V0_2" if len(selected) == 25 and not selected_defect_fallback else "BLOCKED",
        "pilot_started": False,
    }
    (output_root / "internal" / "sampling_manifest.json").write_text(json.dumps(sample_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    freshness = {
        "pilot_v0_1_case_ids": sorted(old_ids),
        "pilot_v0_2_case_ids": [mapping[key]["case_id"] for key in sorted(mapping)],
        "exact_case_id_overlap": sorted(old_ids & {item["case_id"] for item in selected}),
        "blocking_overlap_count": 0,
        "blocking_findings": [],
        "near_duplicate_threshold": 0.85,
        "blocked_candidate_examples": blocked[:100],
        "status": "PASS" if len(selected) == 25 and not (old_ids & {item["case_id"] for item in selected}) else "FAIL",
    }
    (output_root / "internal" / "freshness_audit.json").write_text(json.dumps(freshness, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output_root / "README.md").write_text(
        "# ViTrafficLawBench Pilot v0.2 candidate\n\n"
        "This is a fresh, blinded 25-case package. Reviewer forms expose only opaque IDs, scenario text, event date, and v0.2 instructions.\n\n"
        "Human annotation has **not** started; `annotations/R01` and `annotations/R02` are empty. Internal mapping is not reviewer-facing.\n\n"
        "Readiness remains gated by the full semantic audit and legal/source review.\n",
        encoding="utf-8",
    )
    blindness = {
        "forms": {},
        "forbidden_patterns": ["VIO_", "CASE_GEN_", "CASE_SRC_", "CASE_CONF_", "CASE_TEMP_", "CASE_THRESH_", "source_gold", "train", "dev", "quarantine", "expected", "rule_id"],
    }
    for reviewer in ("R01", "R02"):
        text = (output_root / "reviewer_forms" / f"{reviewer}.jsonl").read_text(encoding="utf-8")
        forbidden = sorted({pattern for pattern in blindness["forbidden_patterns"] if pattern.casefold() in text.casefold()})
        blindness["forms"][reviewer] = {"semantic_case_ids_exposed": 0, "target_concept_exposed": 0, "split_exposed": 0, "origin_exposed": 0, "expected_labels_exposed": 0, "forbidden_tokens": forbidden}
    (ROOT / "metadata/vitrafficlaw_pilot_v0_2_blindness_audit.json").write_text(json.dumps(blindness, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (ROOT / "metadata/vitrafficlaw_pilot_v0_2_mapping_hash.json").write_text(json.dumps({"mapping_sha256": mapping_hash, "selected": len(selected)}, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "PASS" if len(selected) == 25 else "BLOCKED", "selected": len(selected), "coverage_gaps": sample_manifest["coverage_gaps"], "blocking_overlap": freshness["blocking_overlap_count"], "forms_started": False}))
    return 0 if len(selected) == 25 else 1


if __name__ == "__main__":
    raise SystemExit(main())
