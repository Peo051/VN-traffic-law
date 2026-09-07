"""Focused integrity and diagnostic tests for the imported Pilot v0.2 evidence."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from src.benchmark.vitrafficlaw.human_review.pilot_v0_2 import (
    diagnose_v02,
    normalize_v02_record,
    read_jsonl_bytes,
)

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "benchmark/vitrafficlaw/human_review/pilot_v0.2"


def _rows(reviewer: str) -> list[dict]:
    path = PILOT / "raw_annotations" / reviewer / f"{reviewer}_pilot_v0.2_first_pass.jsonl"
    return read_jsonl_bytes(path.read_bytes())


def test_imported_first_pass_bytes_and_hashes_are_unchanged():
    expected = {
        "R01": "96b85b9fdfed80abf2e32fc21afbd9aef4d1425c1631870a0685748fc56265f0",
        "R02": "f610c7e1760bb490e7a61a91a44d36a23c43e0cd6b22796b856c5f9baef0c1d5",
    }
    for reviewer, digest in expected.items():
        path = PILOT / "raw_annotations" / reviewer / f"{reviewer}_pilot_v0.2_first_pass.jsonl"
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest


def test_case_alignment_and_frozen_content():
    left, right = _rows("R01"), _rows("R02")
    left_by_id = {row["review_case_id"]: row for row in left}
    right_by_id = {row["opaque_review_id"]: row for row in right}
    assert set(left_by_id) == set(right_by_id) == {f"HR2_{index:04d}" for index in range(1, 26)}
    assert all(left_by_id[key]["scenario"] == right_by_id[key]["scenario"] for key in left_by_id)
    assert all(left_by_id[key]["event_date"] == right_by_id[key]["event_date"] for key in left_by_id)
    assert all(row["guideline_version"] == "0.2" for row in left + right)


def test_r02_status_normalization_uses_supported_structure():
    raw = {
        "opaque_review_id": "HR2_0001",
        "guideline_version": "0.2",
        "event_date": "2026-01-01",
        "scenario": "x",
        "actor_type": "người điều khiển",
        "vehicle_type": "xe ô tô",
        "facts_explicit": [],
        "open_world_decision": {
            "status": "violation_supported",
            "supported_violations": [
                {"reviewer_concept": "Điều khiển xe ô tô không có giấy phép lái xe", "license_points": 0},
                {"reviewer_concept": "Dùng tay cầm và sử dụng điện thoại khi điều khiển xe đang di chuyển", "license_points": None},
            ],
        },
    }
    result = normalize_v02_record(raw, reviewer_id="R02")
    assert result["status"] == "multiple_violations"
    assert result["raw_status"] == "violation_supported"
    assert result["actor_type"] == "driver"
    assert result["license_points_state"] == "multiple"


def test_points_null_zero_and_conditional_fine_are_distinct():
    raw = next(row for row in _rows("R01") if row["review_case_id"] == "HR2_0007")
    result = normalize_v02_record(raw, reviewer_id="R01")
    item = result["per_violation"][0]
    assert item["license_points"] is None
    assert item["license_points_state"] == "null"
    assert item["fine"]["kind"] == "conditional"
    assert len(item["fine"]["conditional_ranges"]) == 2


def test_diagnostic_is_dimension_specific_and_does_not_promote_gold():
    normalized = {}
    for reviewer in ("R01", "R02"):
        rows = _rows(reviewer)
        digest = hashlib.sha256((PILOT / "raw_annotations" / reviewer / f"{reviewer}_pilot_v0.2_first_pass.jsonl").read_bytes()).hexdigest()
        normalized[reviewer] = [normalize_v02_record(row, reviewer_id=reviewer, source_raw_sha256=digest) for row in rows]
    comparison, candidates = diagnose_v02(normalized)
    assert comparison["dimensions"]["status"]["exact_count"] == 21
    assert comparison["generation_defect_consensus"]["intersection"] == ["HR2_0004", "HR2_0005", "HR2_0006", "HR2_0021"]
    assert comparison["diagnostic_only"] is True
    assert comparison["human_gold"] == 0
    assert comparison["adjudication_started"] is False
    assert any(item["opaque_review_id"] == "HR2_0008" for item in comparison["legal_source_review_candidates"])
    assert isinstance(candidates, list)


def test_integrity_artifact_records_no_canonical_modification_or_gold():
    validation = json.loads((PILOT / "integrity/import_validation.json").read_text(encoding="utf-8"))
    assert validation["status"] == "PASS"
    assert validation["canonical_benchmark_modifications"] == []
    assert validation["raw_modifications"] == 0
    assert validation["human_gold_before"] == validation["human_gold_after"] == 0
    assert validation["pilot_v0_1_regression"]["status"] == "PASS"

