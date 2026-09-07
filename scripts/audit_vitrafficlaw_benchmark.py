"""Script to audit ViTrafficLawBench v0.1 coverage, distribution, and diagnostics."""

import argparse
import hashlib
import json
import sys
import os
from pathlib import Path
from typing import Optional

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.benchmark.vitrafficlaw.models import ViTrafficLawCase
from src.benchmark.vitrafficlaw.auditor import BenchmarkAuditor

ROOT = Path(__file__).resolve().parents[1]


def read_jsonl(path: Path):
    if not path.exists():
        return []
    return [ViTrafficLawCase.from_dict(json.loads(line)) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def sha256_file(path: Path) -> Optional[str]:
    if not path.exists():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description="Audit ViTrafficLawBench dataset")
    parser.add_argument("--base-dir", default=str(ROOT), help="Base project directory")
    args = parser.parse_args()

    base_path = Path(args.base_dir)
    cases_dir = base_path / "benchmark" / "vitrafficlaw" / "cases"
    meta_dir = base_path / "metadata"

    candidates = read_jsonl(cases_dir / "generated_candidates.jsonl")
    source_gold = read_jsonl(cases_dir / "source_derived_gold.jsonl")
    human_gold = read_jsonl(cases_dir / "human_reviewed_gold.jsonl")
    review_queue = read_jsonl(cases_dir / "review_queue.jsonl")

    auditor = BenchmarkAuditor(base_dir=str(base_path))
    report = auditor.audit_benchmark(candidates, source_gold, human_gold, review_queue)

    # 1. Write JSON Report
    json_report_file = meta_dir / "vitrafficlaw_benchmark_report.json"
    with open(json_report_file, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    # 2. Write Markdown Report
    md_report = auditor.generate_markdown_report(report)
    md_report_file = meta_dir / "vitrafficlaw_benchmark_report.md"
    md_report_file.write_text(md_report, encoding="utf-8")

    # 3. Write Manifest
    manifest = {
        "benchmark_name": "ViTrafficLawBench",
        "benchmark_version": "0.2-candidate",
        "counts": {
            "total_cases": report["total_cases"],
            "generated_candidates": len(candidates),
            "source_derived_gold": len(source_gold),
            "human_reviewed_gold": len(human_gold),
            "review_queue": len(review_queue),
        },
        "coverage": {
            "canonical_concepts": report["ontology_coverage"]["total_canonical_concepts"],
            "covered_concepts": report["ontology_coverage"]["covered_concepts"],
            "coverage_pct": report["ontology_coverage"]["coverage_pct"],
        },
        "artifact_hashes": {
            "generated_candidates": sha256_file(cases_dir / "generated_candidates.jsonl"),
            "source_derived_gold": sha256_file(cases_dir / "source_derived_gold.jsonl"),
            "human_reviewed_gold": sha256_file(cases_dir / "human_reviewed_gold.jsonl"),
            "review_queue": sha256_file(cases_dir / "review_queue.jsonl"),
            "train_split": sha256_file(base_path / "benchmark" / "vitrafficlaw" / "splits" / "train.jsonl"),
            "dev_split": sha256_file(base_path / "benchmark" / "vitrafficlaw" / "splits" / "dev.jsonl"),
            "test_split": sha256_file(base_path / "benchmark" / "vitrafficlaw" / "splits" / "test_source_gold.jsonl"),
        },
        "readiness": {
            # Readiness is derived from the audit gates; never preserve the
            # old hard-coded true value when an audit fails.
            "AUDIT_OVERRIDE": report["readiness"]["AUDIT_OVERRIDE"],
            "READY_FOR_BENCHMARK_HUMAN_REVIEW": report["readiness"]["READY_FOR_BENCHMARK_HUMAN_REVIEW"],
            "FINAL_BENCHMARK_FROZEN": False,
        },
    }

    manifest_file = meta_dir / "vitrafficlaw_benchmark_manifest.json"
    with open(manifest_file, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    # 4. Write Review Required items
    review_file = meta_dir / "vitrafficlaw_benchmark_review_required.json"
    with open(review_file, "w", encoding="utf-8") as f:
        json.dump([c.to_dict() for c in review_queue], f, indent=2, ensure_ascii=False)

    print(f"Audit complete: {report['total_cases']} cases, {report['ontology_coverage']['coverage_pct']}% concept coverage.")
    print(f"Files written:\n  - {json_report_file}\n  - {md_report_file}\n  - {manifest_file}\n  - {review_file}")


if __name__ == "__main__":
    main()
