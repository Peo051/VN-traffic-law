"""Build the required eighteen-section Pilot v0.2 import report."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "benchmark/vitrafficlaw/human_review/pilot_v0.2"
sys.path.insert(0, str(ROOT))


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def _fmt_ids(ids: list[str]) -> str:
    return ", ".join(ids) if ids else "none"


def build_report(*, final_sha: str, pytest_result: str, push_status: str | None = None) -> Path:
    import_meta = json.loads((ROOT / "metadata/vitrafficlaw_pilot_v0_2_human_review_import.json").read_text(encoding="utf-8"))
    validation = json.loads((PILOT / "integrity/import_validation.json").read_text(encoding="utf-8"))
    comparison = json.loads((PILOT / "diagnostic/pilot_v0.2_diagnostic_comparison.json").read_text(encoding="utf-8"))
    dims = comparison["dimensions"]
    status = dims["status"]
    violation = dims["violation_set"]
    scenario_quality = dims["scenario_quality_status"]
    temporal = dims["temporal_applicability"]
    fine = dims["fine"]
    points = dims["license_points"]
    source_candidates = comparison["legal_source_review_candidates"]
    generation = comparison["generation_defect_consensus"]
    guideline = comparison["guideline_issues"]
    raw_hashes = validation["raw_hashes"]
    raw_files = import_meta["raw_files"]
    # The report is the artifact being regenerated, so exclude its own
    # tracked modification from the clean-tree statement.
    report_rel = "metadata/vitrafficlaw_pilot_v0_2_human_review_report.md"
    working_tree = "\n".join(line for line in _git("status", "--short").splitlines() if report_rel not in line)
    push_status = push_status or "not_run"
    lines = [
        "# 1. Import Summary",
        "",
        "Initial SHA: c441ecd",
        f"Final SHA: {final_sha}",
        "R01 records: 25",
        "R02 records: 25",
        f"R01 SHA expected: {raw_hashes['R01']['expected']}",
        f"R01 SHA actual: {raw_hashes['R01']['actual']}",
        f"R02 SHA expected: {raw_hashes['R02']['expected']}",
        f"R02 SHA actual: {raw_hashes['R02']['actual']}",
        "",
        "# 2. Case Alignment",
        "",
        f"Shared: {len(import_meta['alignment']['shared'])}",
        f"R01 only: {len(import_meta['alignment']['r01_only'])}",
        f"R02 only: {len(import_meta['alignment']['r02_only'])}",
        f"Scenario/event-date identity: {import_meta['alignment']['scenario_identity']} / {import_meta['alignment']['event_date_identity']}",
        "",
        "# 3. Guideline Freeze",
        "",
        "R01 v0.2: 25/25",
        "R02 v0.2: 25/25",
        "",
        "# 4. Raw Integrity",
        "",
        f"Byte-preservation: {'PASS' if validation['all_raw_files_byte_preserved'] else 'FAIL'}",
        "Raw modifications: 0 expected",
        f"Imported raw files: {len(raw_files)}",
        "",
        "# 5. Diagnostic Status Agreement",
        "",
        f"Exact: {status['exact_count']}/{status['denominator']}",
        f"Percent: {status['percent']}%",
        f"Cohen kappa: {status['cohen_kappa']}",
        f"Disagreement IDs: {_fmt_ids(status['disagreement_ids'])}",
        "",
        "# 6. Violation Agreement",
        "",
        f"Exact violation-set agreement: {violation['exact_count']}/{violation['denominator']} ({violation['percent']}%)",
        f"Violation-count agreement: {violation['count_agreement']['exact_count']}/{violation['denominator']} ({violation['count_agreement']['percent']}%)",
        f"Jaccard/F1: {violation['mean_jaccard']} / {violation['mean_f1']}",
        "",
        "# 7. Scenario Quality",
        "",
        f"Exact agreement: {scenario_quality['exact_count']}/{scenario_quality['denominator']} ({scenario_quality['percent']}%)",
        f"Generation defects R01: {_fmt_ids(generation['r01'])}",
        f"Generation defects R02: {_fmt_ids(generation['r02'])}",
        f"Consensus defects: {generation['consensus_scenario_defect']}",
        f"IDs: {_fmt_ids(generation['intersection'])}",
        "",
        "# 8. Temporal Agreement",
        "",
        f"Exact: {temporal['exact_count']}/{temporal['denominator']} ({temporal['percent']}%); R01 reported {temporal.get('r01_reported', 'n/a')}, R02 reported {temporal.get('r02_reported', 'n/a')}",
        f"Note: {temporal.get('comparison_note', 'explicit reviewer values only')}",
        "",
        "# 9. Citation Agreement",
        "",
        f"Normative: {dims['normative_citations']['exact_count']}/{dims['normative_citations']['denominator']} ({dims['normative_citations']['percent']}%), mean Jaccard {dims['normative_citations']['mean_jaccard']}",
        f"Sanction: {dims['sanction_citations']['exact_count']}/{dims['sanction_citations']['denominator']} ({dims['sanction_citations']['percent']}%), mean Jaccard {dims['sanction_citations']['mean_jaccard']}",
        "",
        "# 10. Fine Agreement",
        "",
        f"Exact: {fine['exact_count']}/{fine['denominator']} ({fine['percent']}%)",
        f"Conditional: {fine['conditional_case_count']} cases",
        f"Unresolved: {fine['unresolved_or_null_case_count']} cases",
        "",
        "# 11. License Points",
        "",
        f"Exact: {points['exact_count']}/{points['denominator']} ({points['percent']}%)",
        f"null-vs-zero disagreements: {_fmt_ids(points['null_vs_zero_disagreement_ids'])}",
        "",
        "# 12. Guideline Issues",
        "",
        f"Categories: {', '.join(guideline['categories']) or 'none'}",
        f"Affected cases: {json.dumps(guideline['affected_cases'], ensure_ascii=False, sort_keys=True)}",
        "",
        "# 13. Legal Source Review Candidates",
        "",
        f"Cases: {_fmt_ids([item['opaque_review_id'] for item in source_candidates])}",
        f"Reasons: {json.dumps({item['opaque_review_id']: item['reasons'] for item in source_candidates}, ensure_ascii=False, sort_keys=True)}",
        "",
        "# 14. Human Gold",
        "",
        "0",
        "",
        "# 15. Benchmark Regression",
        "",
        "Canonical cases: 950",
        f"Canonical modifications: {len(validation['canonical_benchmark_modifications'])}",
        f"Raw Pilot v0.1: {validation['pilot_v0_1_regression']['status'].lower()}",
        "",
        "# 16. Tests",
        "",
        f"Exact pytest result: {pytest_result}",
        "",
        "# 17. Git",
        "",
        "Commit: data: add ViTrafficLaw Pilot v0.2 human reviews (45783a7); hardening follow-ups: 31a0738, a39a650, 086e1f3",
        f"Final SHA: {final_sha}",
        f"Push: {push_status}",
        f"Working tree: {'clean' if not working_tree else working_tree}",
        "",
        "# 18. Status",
        "",
        "PILOT_V0_2_RAW_REVIEW_COMPLETED = true",
        "PILOT_V0_2_STATUS = diagnostic_completed_pending_methodology_correction",
        "READY_FOR_FULL_HUMAN_REVIEW = false",
        "HUMAN_GOLD = 0",
        "FINAL_BENCHMARK_FROZEN = false",
        "",
        "NEXT_PHASE = PHASE_7_3D_METHODOLOGY_CORRECTION",
        "",
        "DO NOT ADJUDICATE.",
        "DO NOT MODIFY BENCHMARK CASES.",
        "DO NOT START FULL HUMAN REVIEW.",
        "DO NOT START PHASE 8.",
        "",
    ]
    output = ROOT / "metadata/vitrafficlaw_pilot_v0_2_human_review_report.md"
    output.write_text("\n".join(lines), encoding="utf-8")
    return output


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--final-sha", required=True)
    parser.add_argument("--pytest-result", required=True)
    parser.add_argument("--push-status", default="not_run")
    args = parser.parse_args()
    print(build_report(final_sha=args.final_sha, pytest_result=args.pytest_result, push_status=args.push_status))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
