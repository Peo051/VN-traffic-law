"""Audit wording leakage across the 950-case benchmark."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.benchmark.vitrafficlaw.answer_leakage import audit_cases, markdown_report  # noqa: E402


def _read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def build_report(base_dir: Path) -> dict:
    case_dir = base_dir / "benchmark" / "vitrafficlaw" / "cases"
    cases: list[dict] = []
    for name in ("generated_candidates.jsonl", "source_derived_gold.jsonl"):
        path = case_dir / name
        if path.exists():
            cases.extend(_read_jsonl(path))
    return audit_cases(cases)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-dir", default=str(ROOT))
    parser.add_argument("--output", default="metadata/vitrafficlaw_answer_leakage_audit.json")
    parser.add_argument("--markdown", default="metadata/vitrafficlaw_answer_leakage_audit.md")
    args = parser.parse_args()
    base_dir = Path(args.base_dir)
    report = build_report(base_dir)
    (base_dir / args.output).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (base_dir / args.markdown).write_text(markdown_report(report), encoding="utf-8")
    print(json.dumps({
        "status": "PASS" if report["generated_eligible_leakage_count"] == 0 else "BLOCKED",
        "cases": report["benchmark_cases_audited"],
        "category_counts": report["category_counts"],
        "generated_eligible_leakage": report["generated_eligible_leakage_count"],
        "source_gold_flagged": report["source_gold_flagged_count"],
    }, ensure_ascii=False))
    return 0 if report["benchmark_cases_audited"] == 950 and report["generated_eligible_leakage_count"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())

