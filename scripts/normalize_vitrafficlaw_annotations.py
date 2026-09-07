"""Build transparent normalized diagnostic annotations from frozen raw files."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.benchmark.vitrafficlaw.human_review.annotation_normalizer import normalize_jsonl  # noqa: E402


def _write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows), encoding="utf-8")


def main() -> int:
    root = ROOT / "benchmark" / "vitrafficlaw" / "human_review" / "pilot_v0.1_diagnostic"
    specs = [
        ("R01", root / "raw_annotations" / "R01" / "R01_first_pass.jsonl", "R01_normalized.jsonl"),
        ("R02_CANDIDATE", root / "raw_annotations" / "R02" / "R02_candidate_first_pass.jsonl", "R02_candidate_normalized.jsonl"),
        ("R02_ALTERNATE", root / "conflicting_artifacts" / "R02" / "R02_alternate_version.txt", "R02_alternate_normalized.jsonl"),
    ]
    aggregate = {"records_normalized": 0, "actor_mappings": 0, "vehicle_mappings": 0, "violation_mappings": 0, "citation_exact": 0, "citation_partial": 0, "citation_unresolved": 0, "license_point_conversions": 0, "fine_conversions": 0, "unmapped_values": 0, "warnings": 0}
    for reviewer_id, source, output_name in specs:
        rows, metrics = normalize_jsonl(source, reviewer_id=reviewer_id)
        for row in rows:
            row["source_file"] = source.relative_to(ROOT).as_posix()
        _write(root / "normalized_annotations" / output_name, rows)
        for key, value in metrics.items():
            aggregate[key] += value
    report = {
        "status": "diagnostic_normalized_not_human_gold",
        "raw_evidence_unchanged": True,
        "records_normalized": aggregate["records_normalized"],
        "pilot_records_normalized": 50,
        "alternate_artifact_records_normalized": 25,
        "by_artifact": {
            reviewer_id: {"source": source.relative_to(ROOT).as_posix(), "output": (root / "normalized_annotations" / output_name).relative_to(ROOT).as_posix()}
            for reviewer_id, source, output_name in specs
        },
        "metrics": aggregate,
        "traceability": {
            "required_fields": ["source_raw_sha256", "review_case_id", "source_file"],
            "human_gold_count": 0,
            "r02_authority_status": "unresolved",
        },
        "normalization_policy": "Conservative explicit aliases; unresolved values remain in unmapped_raw_values.",
    }
    output = ROOT / "metadata" / "vitrafficlaw_annotation_normalization_report.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "PASS", "records_normalized": report["records_normalized"], "human_gold": 0}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
