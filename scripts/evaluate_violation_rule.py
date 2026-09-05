#!/usr/bin/env python3
"""Evaluates a traffic violation rule or concept against provided facts.

Usage:
    python scripts/evaluate_violation_rule.py --violation-id VIO_SPEED_EXCEED_LIMIT --date 2025-06-01 --actor driver --vehicle car --facts '{"speed_excess": 15}'
    python scripts/evaluate_violation_rule.py --rule-id RULE_SPEED_CAR_TIER_02 --date 2025-06-01 --facts '{"speed_excess": 15}'
"""

import sys
import os
import argparse
import json
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.rules.rule_resolver import RuleResolver


def main():
    parser = argparse.ArgumentParser(description="Evaluate traffic violation rules against facts")
    parser.add_argument("--violation-id", type=str, help="Violation Concept ID (e.g. VIO_SPEED_EXCEED_LIMIT)")
    parser.add_argument("--rule-id", type=str, help="Specific Rule ID (e.g. RULE_SPEED_CAR_TIER_02)")
    parser.add_argument("--date", type=str, default="2025-06-01", help="Event date (YYYY-MM-DD)")
    parser.add_argument("--actor", type=str, help="Actor type (e.g. driver, motorcycle_rider)")
    parser.add_argument("--vehicle", type=str, help="Vehicle type (e.g. car, motorcycle)")
    parser.add_argument("--facts", type=str, default="{}", help="JSON string of facts")
    parser.add_argument("--rules-dir", type=str, default="rules", help="Path to rules directory")
    args = parser.parse_args()

    try:
        facts = json.loads(args.facts)
    except json.JSONDecodeError as e:
        print(f"Error parsing --facts JSON: {e}", file=sys.stderr)
        sys.exit(1)

    resolver = RuleResolver.from_directory(rules_dir=args.rules_dir)

    results = resolver.resolve(
        violation_id=args.violation_id,
        on_date=args.date,
        facts=facts,
        actor=args.actor,
        vehicle=args.vehicle,
    )

    if args.rule_id:
        results = [r for r in results if r.rule_id == args.rule_id]

    matched = [r for r in results if r.status.value == "matched"]
    insufficient = [r for r in results if r.status.value == "insufficient_facts"]

    output = {
        "query": {
            "violation_id": args.violation_id,
            "rule_id": args.rule_id,
            "on_date": args.date,
            "actor": args.actor,
            "vehicle": args.vehicle,
            "facts": facts,
        },
        "summary": {
            "total_candidates": len(results),
            "matched_count": len(matched),
            "insufficient_facts_count": len(insufficient),
        },
        "results": [r.to_dict() for r in results],
    }

    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
