"""Script to perform rigorous leakage and contamination audit across benchmark splits."""

import argparse
import json
import sys
import os
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.benchmark.vitrafficlaw.models import ViTrafficLawCase
from src.benchmark.vitrafficlaw.leakage_detector import LeakageDetector

ROOT = Path(__file__).resolve().parents[1]


def read_jsonl(path: Path):
    if not path.exists():
        return []
    return [ViTrafficLawCase.from_dict(json.loads(line)) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main():
    parser = argparse.ArgumentParser(description="Audit ViTrafficLawBench split leakage")
    parser.add_argument("--base-dir", default=str(ROOT), help="Base project directory")
    args = parser.parse_args()

    base_path = Path(args.base_dir)
    splits_dir = base_path / "benchmark" / "vitrafficlaw" / "splits"
    meta_dir = base_path / "metadata"

    print("Loading train, dev, and test splits for leakage audit...")
    train_cases = read_jsonl(splits_dir / "train.jsonl")
    dev_cases = read_jsonl(splits_dir / "dev.jsonl")
    test_cases = read_jsonl(splits_dir / "test_source_gold.jsonl")
    quarantine_cases = read_jsonl(splits_dir / "quarantine.jsonl")

    print(f"Loaded splits: train={len(train_cases)}, dev={len(dev_cases)}, test={len(test_cases)}, quarantine={len(quarantine_cases)}")

    detector = LeakageDetector()
    audit_report = detector.audit_splits(train_cases, dev_cases, test_cases, quarantine_cases)

    # Write leakage audit report
    leakage_file = meta_dir / "vitrafficlaw_leakage_audit.json"
    with open(leakage_file, "w", encoding="utf-8") as f:
        json.dump(audit_report, f, indent=2, ensure_ascii=False)

    # Write split audit report
    split_manifest_file = splits_dir / "split_manifest.json"
    if split_manifest_file.exists():
        split_data = json.loads(split_manifest_file.read_text(encoding="utf-8"))
    else:
        split_data = {"counts": {"train": len(train_cases), "dev": len(dev_cases), "test": len(test_cases)}}

    split_audit_file = meta_dir / "vitrafficlaw_split_audit.json"
    split_data["leakage_audit_status"] = audit_report["status"]
    with open(split_audit_file, "w", encoding="utf-8") as f:
        json.dump(split_data, f, indent=2, ensure_ascii=False)

    print(f"\nLeakage Audit Result: {audit_report['status']}")
    print(f"  - Total findings: {audit_report['total_findings']}")
    print(f"  - Errors count: {audit_report['errors_count']}")
    print(f"Reports written:\n  - {leakage_file}\n  - {split_audit_file}")

    if audit_report["status"] != "PASS":
        print("\nLeakage audit FAILED. Forbidden cross-split leakage detected.")
        sys.exit(1)

    print("\nLeakage audit PASSED successfully. Zero cross-split contamination.")
    sys.exit(0)


if __name__ == "__main__":
    main()
