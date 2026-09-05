#!/usr/bin/env python3
"""Builds the ViTrafficLaw Sanction Rule Knowledge Base.

Usage:
    python scripts/build_violation_rules.py --all
    python scripts/build_violation_rules.py --violation-id VIO_SPEED_EXCESS
    python scripts/build_violation_rules.py --family SPEED
"""

import sys
import os
import argparse
import json
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.rules.temporal_rule_builder import TemporalRuleBuilder


def main():
    parser = argparse.ArgumentParser(description="Build ViTrafficLaw Sanction Rule KB")
    parser.add_argument("--all", action="store_true", help="Build rules for all concepts")
    parser.add_argument("--violation-id", type=str, help="Filter by violation concept ID")
    parser.add_argument("--family", type=str, help="Filter by violation family")
    parser.add_argument("--output-dir", type=str, default="rules", help="Output directory for rules")
    args = parser.parse_args()

    builder = TemporalRuleBuilder(base_dir=".")
    print("Building sanction rules, penalty versions, and license point rules...")
    rules, versions, point_rules, rule_sets = builder.build_all()

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # Filter if requested
    if args.violation_id:
        rules = [r for r in rules if r.violation_concept_id == args.violation_id]
        rule_ids = {r.rule_id for r in rules}
        versions = [v for v in versions if v.rule_id in rule_ids]
        point_rules = [p for p in point_rules if p.rule_id in rule_ids]

    if args.family:
        # Load concept families
        with open("ontology/violation_concepts.jsonl", "r", encoding="utf-8") as f:
            fam_concepts = {
                json.loads(line)["concept_id"]
                for line in f
                if line.strip() and json.loads(line).get("family") == args.family
            }
        rules = [r for r in rules if r.violation_concept_id in fam_concepts]
        rule_ids = {r.rule_id for r in rules}
        versions = [v for v in versions if v.rule_id in rule_ids]
        point_rules = [p for p in point_rules if p.rule_id in rule_ids]

    # Write files
    rules_file = out_dir / "violation_rules.jsonl"
    with open(rules_file, "w", encoding="utf-8") as f:
        for r in rules:
            f.write(json.dumps(r.to_dict(), ensure_ascii=False) + "\n")

    versions_file = out_dir / "penalty_rule_versions.jsonl"
    with open(versions_file, "w", encoding="utf-8") as f:
        for v in versions:
            f.write(json.dumps(v.to_dict(), ensure_ascii=False) + "\n")

    point_rules_file = out_dir / "license_point_rules.jsonl"
    with open(point_rules_file, "w", encoding="utf-8") as f:
        for p in point_rules:
            f.write(json.dumps(p.to_dict(), ensure_ascii=False) + "\n")

    rule_sets_file = out_dir / "rule_sets.json"
    with open(rule_sets_file, "w", encoding="utf-8") as f:
        json.dump(rule_sets, f, ensure_ascii=False, indent=2)

    print(f"Build complete:")
    print(f"  - Violation rules: {len(rules)} -> {rules_file}")
    print(f"  - Penalty versions: {len(versions)} -> {versions_file}")
    print(f"  - License point rules: {len(point_rules)} -> {point_rules_file}")
    print(f"  - Rule sets (families): {len(rule_sets.get('rule_families', {}))} -> {rule_sets_file}")


if __name__ == "__main__":
    main()
