"""Script to validate all ViTrafficLawBench v0.1 cases, splits, and mutation suite."""

import argparse
import json
import sys
import os
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.benchmark.vitrafficlaw.models import ViTrafficLawCase
from src.benchmark.vitrafficlaw.validator import BenchmarkValidator

ROOT = Path(__file__).resolve().parents[1]


def read_jsonl(path: Path):
    if not path.exists():
        return []
    return [ViTrafficLawCase.from_dict(json.loads(line)) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main():
    parser = argparse.ArgumentParser(description="Validate ViTrafficLawBench cases and splits")
    parser.add_argument("--base-dir", default=str(ROOT), help="Base project directory")
    args = parser.parse_args()

    base_path = Path(args.base_dir)
    cases_dir = base_path / "benchmark" / "vitrafficlaw" / "cases"

    print("Loading benchmark cases for validation...")
    candidates = read_jsonl(cases_dir / "generated_candidates.jsonl")
    source_gold = read_jsonl(cases_dir / "source_derived_gold.jsonl")
    human_gold = read_jsonl(cases_dir / "human_reviewed_gold.jsonl")

    all_cases = candidates + source_gold + human_gold
    print(f"Loaded {len(all_cases)} total cases (candidates: {len(candidates)}, source_gold: {len(source_gold)}, human_gold: {len(human_gold)}).")

    validator = BenchmarkValidator(base_dir=str(base_path))
    val_report = validator.validate_cases(all_cases)
    report_path = base_path / "metadata" / "vitrafficlaw_benchmark_report.json"
    benchmark_report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.exists() else {}
    artifact_report = validator.validate_artifacts(candidates, source_gold, human_gold, benchmark_report)

    print("\nBenchmark Validation Result:")
    print(f"  - Status: {val_report['status']}")
    print(f"  - Cases Validated: {val_report['total_cases_validated']}")
    print(f"  - Errors Count: {val_report['errors_count']}")
    print(f"  - Artifact reconciliation: {artifact_report['status']} ({artifact_report['errors_count']} errors)")

    if val_report["errors_count"] > 0:
        print("\nErrors encountered:")
        for err in val_report["errors"][:20]:
            print(f"    * {err}")
        if len(val_report["errors"]) > 20:
            print(f"    ... and {len(val_report['errors']) - 20} more errors.")

    print("\nRunning benchmark mutation detection suite...")
    mutation_results = validator.run_mutation_detection_suite(all_cases, benchmark_report)
    all_mutations_detected = all(mutation_results.values())
    for mut_id, detected in mutation_results.items():
        print(f"  [{mut_id}]: {'DETECTED' if detected else 'UNDETECTED'}")

    if val_report["status"] != "PASS" or artifact_report["status"] != "PASS" or not all_mutations_detected:
        print("\nValidation FAILED.")
        sys.exit(1)

    print("\nAll validation and mutation checks PASSED successfully.")
    sys.exit(0)


if __name__ == "__main__":
    main()
