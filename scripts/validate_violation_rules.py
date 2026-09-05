#!/usr/bin/env python3
"""Validates the ViTrafficLaw Sanction Rule Knowledge Base.

Usage:
    python scripts/validate_violation_rules.py
"""

import sys
import os
import json
import hashlib
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.rules.models import ViolationRule, PenaltyRuleVersion, LicensePointRule
from src.rules.validator import RuleValidator


def compute_file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def count_lines(path: Path) -> int:
    with open(path, "r", encoding="utf-8") as f:
        return sum(1 for line in f if line.strip())


def main():
    repo_root = Path(".")
    rules_dir = repo_root / "rules"
    metadata_dir = repo_root / "metadata"

    print("Loading rules, versions, and license points...")
    rules = []
    with open(rules_dir / "violation_rules.jsonl", "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rules.append(ViolationRule.from_dict(json.loads(line)))

    versions = []
    with open(rules_dir / "penalty_rule_versions.jsonl", "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                versions.append(PenaltyRuleVersion.from_dict(json.loads(line)))

    point_rules = []
    with open(rules_dir / "license_point_rules.jsonl", "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                point_rules.append(LicensePointRule.from_dict(json.loads(line)))

    gold_cases = []
    gold_file = metadata_dir / "violation_rule_gold.json"
    if gold_file.exists():
        with open(gold_file, "r", encoding="utf-8") as f:
            gold_cases = json.load(f).get("cases", [])

    print(f"Loaded {len(rules)} rules, {len(versions)} versions, {len(point_rules)} point rules, {len(gold_cases)} gold cases.")
    print("Running 20-check validation suite...")

    validator = RuleValidator(base_dir=str(repo_root))
    report = validator.validate_rules(rules, versions, point_rules, gold_cases)

    # Save JSON report
    report_json_path = metadata_dir / "violation_rule_kb_report.json"
    with open(report_json_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    # Save Markdown report
    report_md_path = metadata_dir / "violation_rule_kb_report.md"
    with open(report_md_path, "w", encoding="utf-8") as f:
        f.write("# ViTrafficLaw Sanction Rule Knowledge Base — Validation Report\n\n")
        f.write(f"- **Overall Status**: `{report['status']}`\n")
        f.write(f"- **Timestamp**: `{report['timestamp']}`\n")
        f.write(f"- **Total Rules**: `{report['summary']['total_rules']}`\n")
        f.write(f"- **Total Penalty Versions**: `{report['summary']['total_penalty_versions']}`\n")
        f.write(f"- **Total License Point Rules**: `{report['summary']['total_license_point_rules']}`\n")
        f.write(f"- **Errors**: `{report['summary']['errors_count']}`\n")
        f.write(f"- **Warnings**: `{report['summary']['warnings_count']}`\n\n")
        f.write("## Detailed Checks\n\n")
        f.write("| Check Name | Result |\n")
        f.write("| :--- | :--- |\n")
        for k, v in sorted(report["checks"].items()):
            icon = "✅ PASS" if v == "PASS" else "❌ FAIL"
            f.write(f"| `{k}` | {icon} |\n")

        if report["errors"]:
            f.write("\n## Errors\n\n")
            for err in report["errors"]:
                f.write(f"- **{err['check']}**: {err['message']}\n")

        if report["warnings"]:
            f.write("\n## Warnings\n\n")
            for w in report["warnings"]:
                f.write(f"- **{w.get('conflict_type')}**: {w.get('description')}\n")

    # Generate Manifest
    manifest = {
        "manifest_version": "0.1",
        "generated_at": report["timestamp"],
        "status": report["status"],
        "files": {
            "rules/violation_rules.jsonl": {
                "records": len(rules),
                "sha256": compute_file_hash(rules_dir / "violation_rules.jsonl"),
            },
            "rules/penalty_rule_versions.jsonl": {
                "records": len(versions),
                "sha256": compute_file_hash(rules_dir / "penalty_rule_versions.jsonl"),
            },
            "rules/license_point_rules.jsonl": {
                "records": len(point_rules),
                "sha256": compute_file_hash(rules_dir / "license_point_rules.jsonl"),
            },
            "rules/rule_sets.json": {
                "records": None,
                "sha256": compute_file_hash(rules_dir / "rule_sets.json"),
            },
            "rules/rule_operators.json": {
                "records": None,
                "sha256": compute_file_hash(rules_dir / "rule_operators.json"),
            },
            "metadata/violation_rule_gold.json": {
                "records": len(gold_cases),
                "sha256": compute_file_hash(gold_file),
            },
        },
    }
    manifest_path = metadata_dir / "violation_rule_kb_manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print(f"\nValidation Result: {report['status']}")
    print(f"Reports written to:")
    print(f"  - {report_json_path}")
    print(f"  - {report_md_path}")
    print(f"  - {manifest_path}")

    if report["status"] != "PASS":
        sys.exit(1)


if __name__ == "__main__":
    main()
