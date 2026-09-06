"""Prepare blind, structured forms for the existing 25-case pilot.

This command only copies reviewer-visible assignment fields and blank answer
templates.  It never reads or writes machine expected labels into a reviewer
form and never creates an annotation.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.benchmark.vitrafficlaw.review_protocol import (  # noqa: E402
    GUIDELINE_VERSION,
    HUMAN_REVIEW,
    PILOT_CASE_COUNT,
    REVIEWER_IDS,
    pilot_assignment_rows,
    write_jsonl,
)


def _blank_form(row: dict[str, object]) -> dict[str, object]:
    return {
        "review_case_id": row["review_case_id"],
        "scenario": row["scenario"],
        "event_date": row["event_date"],
        "instructions": row["instructions"],
        "guideline_version": GUIDELINE_VERSION,
        "guideline_help": {
            "stage_a": "Ghi actor_type, vehicle_type, facts thấy rõ, facts suy luận có căn cứ, facts còn thiếu và ambiguity. UNKNOWN khác FALSE; không điền facts không có trong scenario.",
            "stage_b_status": ["violation", "no_violation", "insufficient_facts", "multiple_violations"],
            "temporal_applicability": ["applicable", "not_yet_effective", "expired", "insufficient_temporal_information"],
            "citation_components": ["document_id", "article", "clause", "point"],
            "confidence_scale": {"1": "low", "2": "moderate", "3": "high"},
            "independence": "Không xem annotation khác, Rule Engine output hoặc Source Gold label.",
        },
        "stage_a": {
            "facts": {},
            "explicit_facts": {},
            "inferred_facts": {},
            "missing_facts": [],
            "ambiguous": False,
            "ambiguity_notes": None,
            "actor": None,
            "vehicle": None,
            "actor_type": None,
            "vehicle_type": None,
        },
        "stage_b": {
            "status": None,
            "violation_ids": [],
            "temporal_applicability": None,
            "normative_citations": [],
            "sanction_citations": [],
            "fine": None,
            "license_points": None,
            "needs_source_check": False,
        },
        "confidence": {"scenario": None, "legal_decision": None},
        "guideline_issue_categories": [],
        "reviewer_notes": None,
    }


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _ids_hash(ids: list[str]) -> str:
    return hashlib.sha256(("\n".join(ids) + "\n").encode("utf-8")).hexdigest()


def prepare(output_dir: Path = HUMAN_REVIEW / "pilot_forms") -> dict[str, object]:
    assignments = pilot_assignment_rows()
    if len(assignments) != PILOT_CASE_COUNT:
        raise ValueError(f"pilot_assignments.jsonl must contain {PILOT_CASE_COUNT} rows, found {len(assignments)}")
    ids = [row["review_case_id"] for row in assignments]
    if len(ids) != len(set(ids)):
        raise ValueError("pilot assignments contain duplicate review_case_id values")
    output_dir.mkdir(parents=True, exist_ok=True)
    forms: dict[str, str] = {}
    for reviewer_id in REVIEWER_IDS:
        path = output_dir / f"{reviewer_id}.jsonl"
        write_jsonl(path, (_blank_form(row) for row in assignments))
        forms[reviewer_id] = _sha256(path)
    assignment_path = HUMAN_REVIEW / "pilot_assignments.jsonl"
    manifest = {
        "benchmark_name": "ViTrafficLawBench",
        "pilot_case_count": len(ids),
        "pilot_case_ids": ids,
        "pilot_assignments_sha256": _sha256(assignment_path),
        "pilot_sample_hash": _sha256(assignment_path),
        "pilot_case_ids_sha256": _ids_hash(ids),
        "reviewer_ids": list(REVIEWER_IDS),
        "guideline_version": GUIDELINE_VERSION,
        "form_sha256": forms,
        "annotations_created": False,
        "machine_expected_values_in_forms": False,
    }
    (output_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=HUMAN_REVIEW / "pilot_forms")
    args = parser.parse_args()
    manifest = prepare(args.output_dir)
    print(json.dumps({"status": "PASS", **manifest}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
