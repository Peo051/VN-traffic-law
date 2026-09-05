#!/usr/bin/env python3
"""Audits coverage and candidate mappings for ViTrafficLaw Sanction Rules.

Usage:
    python scripts/audit_violation_rules.py
"""

import sys
import os
import json
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.rules.candidate_discovery import CandidateDiscovery
from src.rules.models import ViolationRule, PenaltyRuleVersion, LicensePointRule


def main():
    repo_root = Path(".")
    metadata_dir = repo_root / "metadata"
    rules_dir = repo_root / "rules"

    print("Running Candidate Discovery for all 44 violation concepts...")
    discovery = CandidateDiscovery(repo_root=repo_root)
    candidates = discovery.discover_all()

    # Write metadata/violation_rule_candidate_audit.json
    candidate_audit_path = metadata_dir / "violation_rule_candidate_audit.json"
    with open(candidate_audit_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "audit_version": "0.1",
                "total_concepts": len(candidates),
                "candidates": candidates,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    # Load built rules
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

    # Compute coverage breakdown
    covered_vids = {r.violation_id for r in rules}
    coverage_items = {}
    fully_covered = 0
    partially_covered = 0
    uncovered = 0
    out_of_scope = 0

    for c in candidates:
        vid = c["violation_id"]
        classification = c.get("classification", "fully_covered")
        if vid in covered_vids:
            if classification == "fully_covered":
                fully_covered += 1
            else:
                partially_covered += 1
            status = classification
        else:
            if classification == "out_of_scope":
                out_of_scope += 1
                status = "out_of_scope"
            else:
                uncovered += 1
                status = "uncovered"

        matching_rules = [r.rule_id for r in rules if r.violation_id == vid]
        coverage_items[vid] = {
            "violation_id": vid,
            "name_vi": c["name_vi"],
            "family": c["family"],
            "status": status,
            "rules_count": len(matching_rules),
            "rule_ids": matching_rules,
            "candidate_provisions": c["candidate_sanction_provisions"],
            "temporal_relevance": c.get("temporal_relevance", False),
        }

    coverage_report = {
        "coverage_version": "0.1",
        "total_concepts": len(candidates),
        "metrics": {
            "total_covered": fully_covered + partially_covered,
            "fully_covered": fully_covered,
            "partially_covered": partially_covered,
            "uncovered": uncovered,
            "out_of_scope": out_of_scope,
            "coverage_percentage": round((fully_covered + partially_covered) / len(candidates) * 100, 2),
        },
        "concepts": coverage_items,
    }

    coverage_path = metadata_dir / "violation_rule_kb_coverage.json"
    with open(coverage_path, "w", encoding="utf-8") as f:
        json.dump(coverage_report, f, ensure_ascii=False, indent=2)

    # Review required items (anomalies or items requiring human confirmation)
    review_required = []
    for c in candidates:
        if c.get("classification") in ("ambiguous", "partially_covered"):
            review_required.append({
                "violation_id": c["violation_id"],
                "reason": "Classification requires verification against multi-vehicle or compound sanction provisions",
                "provisions": c["candidate_sanction_provisions"],
            })

    review_path = metadata_dir / "violation_rule_review_required.json"
    with open(review_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "review_version": "0.1",
                "items_count": len(review_required),
                "items": review_required,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    print(f"Audit completed:")
    print(f"  - Total concepts: {len(candidates)}")
    print(f"  - Covered concepts: {fully_covered + partially_covered}/{len(candidates)} ({coverage_report['metrics']['coverage_percentage']}%)")
    print(f"  - Review required items: {len(review_required)}")
    print(f"Files written:")
    print(f"  - {candidate_audit_path}")
    print(f"  - {coverage_path}")
    print(f"  - {review_path}")


if __name__ == "__main__":
    main()
