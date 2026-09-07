"""Classify Pilot v0.2 status disagreements without adjudicating them.

The classification is recomputed from the two immutable first-pass files.  It
is a diagnostic artifact only: no reviewer record, guideline-v0.2 file, or
Human Gold case is modified.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
ALLOWED_CATEGORIES = {
    "GUIDELINE_AMBIGUITY",
    "FACT_INTERPRETATION",
    "LEGAL_SOURCE_DIFFERENCE",
    "NORMALIZATION",
    "OTHER",
}


def _rows(path: Path) -> dict[str, dict[str, Any]]:
    records: dict[str, dict[str, Any]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        opaque_id = row.get("opaque_review_id") or row.get("review_case_id")
        if opaque_id:
            records[str(opaque_id)] = row
    return records


def _status(row: dict[str, Any]) -> str | None:
    decision = row.get("open_world_decision") or row.get("stage_b") or {}
    value = decision.get("status")
    supported = decision.get("supported_violations") or []
    # Reproduce the v0.2 normalization rule from the raw records: a
    # ``violation_supported`` record with two supported items is a
    # multiple-violations decision.  This avoids mistaking a status spelling
    # difference for a substantive disagreement (e.g. HR2_0011/0012).
    supported_count = len(supported)
    if supported_count >= 2:
        return "multiple_violations"
    if value in {"violation_supported", "violation"} and supported_count == 1:
        return "violation"
    if value in {"no_supported_violation", "no_violation"} and supported_count == 0:
        return "no_violation"
    return {
        "no_supported_violation": "no_violation",
        "violation_supported": "violation",
        "multiple_violations": "multiple_violations",
        "insufficient_facts": "insufficient_facts",
        "no_violation": "no_violation",
        "violation": "violation",
    }.get(str(value), str(value) if value is not None else None)


def _flatten_text(row: dict[str, Any]) -> str:
    values = [
        *(row.get("guideline_issue_categories") or []),
        row.get("reviewer_notes"),
        (row.get("stage_a") or {}).get("ambiguity_notes"),
        (row.get("open_world_decision") or {}).get("material_missing_facts"),
        (row.get("stage_b") or {}).get("guideline_issue_categories"),
    ]
    return json.dumps(values, ensure_ascii=False).casefold()


def _category(left: dict[str, Any], right: dict[str, Any]) -> tuple[str, str]:
    text = f"{_flatten_text(left)} {_flatten_text(right)}"
    if any(token in text for token in ("license", "gplx", "giấy phép", "open_world_scope")):
        return "GUIDELINE_AMBIGUITY", "Pilot v0.2 did not delimit the open-world scope for asserted license attributes."
    if any(token in text for token in ("source_check", "citation", "nguồn", "trích dẫn")):
        return "LEGAL_SOURCE_DIFFERENCE", "The first-pass records point to a source or citation interpretation difference."
    left_missing = json.dumps((left.get("stage_a") or {}).get("missing_facts", []), ensure_ascii=False, sort_keys=True)
    right_missing = json.dumps((right.get("stage_a") or {}).get("missing_facts", []), ensure_ascii=False, sort_keys=True)
    if left_missing != right_missing:
        return "FACT_INTERPRETATION", "Reviewers recorded different missing-fact interpretations."
    if any(token in text for token in ("normal", "chuẩn hóa", "normalize")):
        return "NORMALIZATION", "The disagreement is associated with a normalization representation."
    return "OTHER", "Cause requires later adjudication; this artifact does not decide reviewer correctness."


def build_report(base_dir: Path = ROOT) -> dict[str, Any]:
    pilot = base_dir / "benchmark/vitrafficlaw/human_review/pilot_v0.2/raw_annotations"
    reviewers = {
        "R01": _rows(pilot / "R01/R01_pilot_v0.2_first_pass.jsonl"),
        "R02": _rows(pilot / "R02/R02_pilot_v0.2_first_pass.jsonl"),
    }
    disagreements: list[dict[str, Any]] = []
    for opaque_id in sorted(set(reviewers["R01"]) & set(reviewers["R02"])):
        left, right = reviewers["R01"][opaque_id], reviewers["R02"][opaque_id]
        left_status, right_status = _status(left), _status(right)
        if left_status == right_status:
            continue
        category, reason = _category(left, right)
        disagreements.append(
            {
                "opaque_review_id": opaque_id,
                "r01_status": left_status,
                "r02_status": right_status,
                "category": category,
                "reason": reason,
            }
        )
    return {
        "pilot_version": "0.2",
        "diagnostic_only": True,
        "adjudication_started": False,
        "human_gold": 0,
        "retroactive_annotation_modification": False,
        "status_disagreement_count": len(disagreements),
        "categories": sorted(ALLOWED_CATEGORIES),
        "disagreements": disagreements,
    }


def main() -> int:
    report = build_report()
    output = ROOT / "metadata/vitrafficlaw_pilot_v0_2_disagreement_classification.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    valid = report["status_disagreement_count"] == 4 and all(
        row["category"] in ALLOWED_CATEGORIES for row in report["disagreements"]
    )
    print(json.dumps({"status": "PASS" if valid else "FAIL", "disagreements": report["status_disagreement_count"], "adjudication_started": False}))
    return 0 if valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
