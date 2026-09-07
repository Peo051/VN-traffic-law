"""Script to build complete ViTrafficLawBench v0.1 benchmark candidates, diagnostics, and splits."""

import argparse
import json
import sys
import os
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.benchmark.vitrafficlaw.case_builder import BenchmarkCaseBuilder
from src.benchmark.vitrafficlaw.gold_builder import build_source_derived_gold
from src.benchmark.vitrafficlaw.split_builder import partition_benchmark_cases
from src.benchmark.vitrafficlaw.models import ViTrafficLawCase

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description="Build complete ViTrafficLawBench benchmark")
    parser.add_argument("--base-dir", default=str(ROOT), help="Base project directory")
    args = parser.parse_args()

    base_path = Path(args.base_dir)
    cases_dir = base_path / "benchmark" / "vitrafficlaw" / "cases"
    diag_dir = base_path / "benchmark" / "vitrafficlaw" / "diagnostics"
    splits_dir = base_path / "benchmark" / "vitrafficlaw" / "splits"
    # Source Gold and its test split are protected evidence.  Keep the
    # existing split bytes (including its historical line endings) when the
    # case IDs are unchanged; only Layer A candidates and derived splits are
    # rebuilt.
    source_split_path = splits_dir / "test_source_gold.jsonl"
    source_split_original = source_split_path.read_bytes() if source_split_path.exists() else None

    cases_dir.mkdir(parents=True, exist_ok=True)
    diag_dir.mkdir(parents=True, exist_ok=True)
    splits_dir.mkdir(parents=True, exist_ok=True)

    print("1. Generating candidate benchmark cases...")
    builder = BenchmarkCaseBuilder(base_dir=str(base_path))
    candidates = builder.build_all_candidates()

    candidates_file = cases_dir / "generated_candidates.jsonl"
    with open(candidates_file, "w", encoding="utf-8") as f:
        for c in candidates:
            f.write(c.to_json() + "\n")
    print(f"Wrote {len(candidates)} candidates to {candidates_file}")

    print("2. Writing diagnostic subsets...")
    temporal_cases = [c for c in candidates if "temporal_pair" in c.diagnostic_tags or "temporal_triplet" in c.diagnostic_tags]
    threshold_cases = [c for c in candidates if "threshold_boundary" in c.diagnostic_tags]
    missing_fact_cases = [c for c in candidates if "missing_fact_pair" in c.diagnostic_tags or c.expected.status == "insufficient_facts"]
    confusion_cases = [c for c in candidates if "confusion_pair" in c.diagnostic_tags]
    multi_cases = [c for c in candidates if "multi_violation" in c.diagnostic_tags]

    with open(diag_dir / "temporal_pairs.jsonl", "w", encoding="utf-8") as f:
        for c in temporal_cases:
            f.write(c.to_json() + "\n")
    with open(diag_dir / "threshold_pairs.jsonl", "w", encoding="utf-8") as f:
        for c in threshold_cases:
            f.write(c.to_json() + "\n")
    with open(diag_dir / "missing_fact_pairs.jsonl", "w", encoding="utf-8") as f:
        for c in missing_fact_cases:
            f.write(c.to_json() + "\n")
    with open(diag_dir / "confusion_pairs.jsonl", "w", encoding="utf-8") as f:
        for c in confusion_cases:
            f.write(c.to_json() + "\n")
    with open(diag_dir / "multi_violation_cases.jsonl", "w", encoding="utf-8") as f:
        for c in multi_cases:
            f.write(c.to_json() + "\n")
    print(f"Diagnostic files written: temporal={len(temporal_cases)}, threshold={len(threshold_cases)}, missing={len(missing_fact_cases)}, confusion={len(confusion_cases)}, multi={len(multi_cases)}")

    print("3. Loading Source-Derived Gold...")
    gold_file = cases_dir / "source_derived_gold.jsonl"
    if not gold_file.exists():
        gold_cases = build_source_derived_gold(base_dir=str(base_path))
        with open(gold_file, "w", encoding="utf-8") as f:
            for c in gold_cases:
                f.write(c.to_json() + "\n")
    else:
        gold_cases = [ViTrafficLawCase.from_dict(json.loads(line)) for line in gold_file.read_text(encoding="utf-8").splitlines() if line.strip()]

    print("4. Partitioning into leakage-aware splits...")
    train_cases, dev_cases, test_cases, manifest = partition_benchmark_cases(candidates, gold_cases)

    with open(splits_dir / "train.jsonl", "w", encoding="utf-8") as f:
        for c in train_cases:
            f.write(c.to_json() + "\n")
    with open(splits_dir / "dev.jsonl", "w", encoding="utf-8") as f:
        for c in dev_cases:
            f.write(c.to_json() + "\n")
    if source_split_original is not None:
        try:
            original_ids = [
                json.loads(line)["case_id"]
                for line in source_split_original.decode("utf-8").splitlines()
                if line.strip()
            ]
        except (UnicodeDecodeError, json.JSONDecodeError, KeyError):
            original_ids = []
        current_ids = [c.case_id for c in test_cases]
        if original_ids == current_ids:
            source_split_path.write_bytes(source_split_original)
        else:
            with open(source_split_path, "w", encoding="utf-8") as f:
                for c in test_cases:
                    f.write(c.to_json() + "\n")
    else:
        with open(source_split_path, "w", encoding="utf-8") as f:
            for c in test_cases:
                f.write(c.to_json() + "\n")
    with open(splits_dir / "split_manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    print(f"Splits generated: train={len(train_cases)}, dev={len(dev_cases)}, test_source_gold={len(test_cases)}")
    print("ViTrafficLawBench build completed successfully.")


if __name__ == "__main__":
    main()
