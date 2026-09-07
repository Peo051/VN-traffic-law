"""Audit the competing R02 exports without selecting an authority."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.benchmark.vitrafficlaw.human_review.conflict_audit import audit_r02_artifacts, read_jsonl  # noqa: E402


def main() -> int:
    diagnostic = ROOT / "benchmark" / "vitrafficlaw" / "human_review" / "pilot_v0.1_diagnostic"
    candidate_path = diagnostic / "raw_annotations" / "R02" / "R02_candidate_first_pass.jsonl"
    alternate_path = diagnostic / "conflicting_artifacts" / "R02" / "R02_alternate_version.txt"
    report = audit_r02_artifacts(read_jsonl(candidate_path), read_jsonl(alternate_path))
    report["candidate_sha256"] = __import__("hashlib").sha256(candidate_path.read_bytes()).hexdigest()
    report["alternate_sha256"] = __import__("hashlib").sha256(alternate_path.read_bytes()).hexdigest()
    output = ROOT / "metadata" / "vitrafficlaw_r02_artifact_conflict_audit.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    semantic = report["semantic_difference_counts"]
    format_only = report["format_only_difference_counts"]
    md = [
        "# R02 artifact conflict report",
        "",
        "This is an objective artifact comparison. It does not select an authoritative R02 version.",
        "",
        f"- Cases compared: **{report['cases_compared']}**",
        f"- Aligned cases: **{report['aligned_case_count']}**",
        f"- Identical cases: **{report['identical_case_count']}**",
        f"- Differing cases: **{report['differing_case_count']}**",
        f"- Candidate SHA256: `{report['candidate_sha256']}`",
        f"- Alternate SHA256: `{report['alternate_sha256']}`",
        "",
        "## Field audit",
        "",
        "| Field | Semantic differences | Format-only differences |",
        "|---|---:|---:|",
    ]
    fields = sorted(set(semantic) | set(format_only))
    for field in fields:
        md.append(f"| `{field}` | {semantic.get(field, 0)} | {format_only.get(field, 0)} |")
    md.extend([
        "",
        "## Authority",
        "",
        "- `R02_AUTHORITY_STATUS = unresolved`",
        "- `MANUAL_PROVENANCE_DECISION_REQUIRED = true`",
        "- No selection was made from R01 agreement, Source Gold agreement, legal correctness, confidence, or detail.",
        "- Publication IAA remains `NOT_COMPUTED_PENDING_R02_PROVENANCE`.",
        "",
        "The complete case-by-case comparison is in `metadata/vitrafficlaw_r02_artifact_conflict_audit.json`.",
    ])
    (diagnostic / "integrity" / "R02_conflict_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps({"status": "PASS", "cases_compared": report["cases_compared"], "differing_cases": report["differing_case_count"], "authority": "unresolved"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
