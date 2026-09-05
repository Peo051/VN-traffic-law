#!/usr/bin/env python3
"""Reconciles ViTrafficLaw Sanction Rules against Ontology, Provisions, and Document Registry.

Usage:
    python scripts/reconcile_violation_rules.py
"""

import sys
import os
import json
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.rules.models import ViolationRule, PenaltyRuleVersion, LicensePointRule
from src.rules.reconciliation import RuleReconciler


def main():
    repo_root = Path(".")
    metadata_dir = repo_root / "metadata"
    rules_dir = repo_root / "rules"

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

    print("Executing 3-way reconciliation...")
    reconciler = RuleReconciler(base_dir=str(repo_root))
    report = reconciler.reconcile(rules, versions, point_rules)

    out_path = metadata_dir / "violation_rule_reconciliation_report.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"Reconciliation Status: {report['status']}")
    print(f"  - Covered concepts: {report['summary']['covered_concepts']}/{report['summary']['total_ontology_concepts']}")
    print(f"  - Provenance matched: {report['summary']['provenance_matched_count']}/{len(versions)}")
    print(f"  - Temporal aligned: {report['summary']['temporal_aligned_count']}/{len(versions)}")
    print(f"Report written to: {out_path}")

    if report["status"] != "PASS":
        sys.exit(1)


if __name__ == "__main__":
    main()
