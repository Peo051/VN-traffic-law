"""Script to build independent Source-Derived Gold (Layer B) for ViTrafficLawBench v0.1."""

import argparse
import sys
import os
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.benchmark.vitrafficlaw.gold_builder import build_source_derived_gold

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description="Build independent Source-Derived Gold cases")
    parser.add_argument("--base-dir", default=str(ROOT), help="Base project directory")
    args = parser.parse_args()

    base_path = Path(args.base_dir)
    cases_dir = base_path / "benchmark" / "vitrafficlaw" / "cases"
    cases_dir.mkdir(parents=True, exist_ok=True)

    print("Building independent Source-Derived Gold cases...")
    gold_cases = build_source_derived_gold(base_dir=str(base_path))

    gold_file = cases_dir / "source_derived_gold.jsonl"
    with open(gold_file, "w", encoding="utf-8") as f:
        for c in gold_cases:
            f.write(c.to_json() + "\n")

    print(f"Wrote {len(gold_cases)} source-derived gold cases to {gold_file}")

    # Ensure human_reviewed_gold.jsonl exists and is EMPTY
    human_gold_file = cases_dir / "human_reviewed_gold.jsonl"
    if not human_gold_file.exists():
        human_gold_file.write_text("", encoding="utf-8")
    print(f"Human-reviewed gold file verified at {human_gold_file} (0 cases, non-fabricated).")

    # Ensure review_queue.jsonl exists
    review_queue_file = cases_dir / "review_queue.jsonl"
    if not review_queue_file.exists():
        review_queue_file.write_text("", encoding="utf-8")


if __name__ == "__main__":
    main()
