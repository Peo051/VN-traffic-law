"""Create a non-adjudicative legal-source audit for Pilot v0.2 candidates."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def build_audit(base_dir: Path = ROOT) -> dict:
    pilot = base_dir / "benchmark/vitrafficlaw/human_review/pilot_v0.2"
    comparison = _json(pilot / "diagnostic/pilot_v0.2_diagnostic_comparison.json")
    mapping = _json(pilot / "internal/pilot_case_mapping.json")
    candidates = {
        row["case_id"]: row
        for row in _jsonl(base_dir / "benchmark/vitrafficlaw/cases/generated_candidates.jsonl")
    }
    normalized = {}
    for reviewer in ("R01", "R02"):
        for row in _jsonl(pilot / f"normalized_annotations/{reviewer}_normalized.jsonl"):
            normalized.setdefault(row["review_case_id"], {})[reviewer] = row

    rows: list[dict] = []
    for item in comparison.get("legal_source_review_candidates", []):
        opaque = item["opaque_review_id"]
        mapped = mapping.get(opaque, {})
        case = candidates.get(mapped.get("case_id"), {})
        source_finding = {
            "classification": "SOURCE_REVIEW_REQUIRED",
            "source_confirmed": False,
            "scenario_fact_missing": False,
            "legal_classification_ambiguous": False,
            "violation_established": None,
            "exact_fine_status": "unresolved",
            "conditional_ranges": [],
            "recommended_action": "retain raw evidence and resolve against the cited primary source; do not adjudicate reviewer correctness",
        }
        if opaque in {"HR2_0008", "HR2_0009"}:
            source_finding.update(
                {
                    "classification": "SCENARIO_FACT_MISSING",
                    "scenario_fact_missing": True,
                    "legal_classification_ambiguous": True,
                    "violation_established": False,
                    "exact_fine_status": "not_applicable_until_location_classified",
                    "recommended_action": "obtain a primary-source classification of the exact road segment; do not infer expressway status from the route name, emergency-lane wording, or geographic knowledge",
                }
            )
        elif opaque == "HR2_0023":
            source_finding.update(
                {
                    "classification": "VIOLATION_ESTABLISHED_EXACT_FINE_UNRESOLVED",
                    "violation_established": True,
                    "exact_fine_status": "conditional",
                    "conditional_ranges": [
                        {
                            "condition": "GPLX hết hạn dưới 01 năm",
                            "fine_range_vnd": {"min": 8000000, "max": 10000000},
                            "source_branch": "ND_168_2024_ART_18_CL_8_PT_A",
                        },
                        {
                            "condition": "GPLX hết hạn từ 01 năm trở lên hoặc không còn hiệu lực theo nhánh khác",
                            "fine_range_vnd": {"min": 18000000, "max": 20000000},
                            "source_branch": "ND_168_2024_ART_18_CL_9_PT_A_OR_PT_B",
                        },
                    ],
                    "recommended_action": "confirm the legal branch and exact ranges from the primary source; preserve conditional ranges and do not force 18–20 million VND",
                }
            )
        reviewer_summary = {}
        for reviewer, record in normalized.get(opaque, {}).items():
            reviewer_summary[reviewer] = {
                "status": record.get("status"),
                "violation_ids": record.get("violation_ids", []),
                "needs_source_check": record.get("needs_source_check"),
                "missing_facts": record.get("missing_facts", []),
                "raw_sha256": record.get("source_raw_sha256"),
            }
        rows.append(
            {
                "opaque_review_id": opaque,
                "case_id": mapped.get("case_id"),
                "scenario": case.get("scenario"),
                "event_date": case.get("event_date"),
                "reason_codes": item.get("reasons", []),
                "source_finding": source_finding,
                "reviewer_first_pass_summary": reviewer_summary,
                "diagnostic_only": True,
                "adjudication_started": False,
            }
        )
    return {
        "audit_version": "0.3d",
        "pilot_version": "0.2",
        "diagnostic_only": True,
        "adjudication_started": False,
        "human_gold": 0,
        "reviewer_correctness_adjudicated": False,
        "candidate_count": len(rows),
        "candidates": rows,
        "protected_raw_evidence": True,
        "source_gold_modified": False,
    }


def main() -> int:
    report = build_audit()
    output = ROOT / "metadata/vitrafficlaw_pilot_v0_2_source_audit.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "PASS", "candidate_count": report["candidate_count"], "adjudication_started": False}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
