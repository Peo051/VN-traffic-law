"""Script to perform 4-way reconciliation for ViTrafficLawBench v0.1."""

import argparse
import sys
import os
from pathlib import Path
import json

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.benchmark.vitrafficlaw.models import ViTrafficLawCase
from src.benchmark.vitrafficlaw.reconciliation import BenchmarkReconciler

ROOT = Path(__file__).resolve().parents[1]


def read_jsonl(path: Path):
    if not path.exists():
        return []
    return [ViTrafficLawCase.from_dict(json.loads(line)) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main():
    parser = argparse.ArgumentParser(description="Reconcile ViTrafficLawBench against upstream assets")
    parser.add_argument("--base-dir", default=str(ROOT), help="Base project directory")
    args = parser.parse_args()

    base_path = Path(args.base_dir)
    cases_dir = base_path / "benchmark" / "vitrafficlaw" / "cases"

    candidates = read_jsonl(cases_dir / "generated_candidates.jsonl")
    source_gold = read_jsonl(cases_dir / "source_derived_gold.jsonl")
    human_gold = read_jsonl(cases_dir / "human_reviewed_gold.jsonl")

    all_cases = candidates + source_gold + human_gold
    print(f"Loaded {len(all_cases)} total benchmark cases for reconciliation.")

    reconciler = BenchmarkReconciler(base_dir=str(base_path))
    result = reconciler.reconcile_cases(all_cases)

    print("\nReconciliation Result:")
    print(f"  - Status: {result['status']}")
    print(f"  - Total cases audited: {result['total_cases_audited']}")
    print(f"  - Dangling concepts: {result['dangling_concepts_count']}")
    print(f"  - Dangling rules: {result['dangling_rules_count']}")
    print(f"  - Dangling versions: {result['dangling_versions_count']}")
    print(f"  - Dangling provisions: {result['dangling_provisions_count']}")
    print(f"  - Invalid dates: {result['invalid_dates_count']}")

    if result["status"] != "PASS":
        print("\nReconciliation FAILED.")
        sys.exit(1)

    print("\nReconciliation PASSED successfully.")
    sys.exit(0)


if __name__ == "__main__":
    main()
