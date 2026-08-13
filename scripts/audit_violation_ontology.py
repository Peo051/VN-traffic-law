#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit ontology coverage, grounding, and semantic distinctness."""

from __future__ import annotations

import json
import sys
from pathlib import Path


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.ontology.validator import validate_violation_ontology  # noqa: E402


def main() -> int:
    coverage = json.loads(
        (ROOT_DIR / "metadata" / "violation_ontology_coverage.json").read_text(encoding="utf-8")
    )
    validation = validate_violation_ontology()
    print("Violation family coverage")
    print("=" * 40)
    for family, count in coverage["families"]["concept_counts"].items():
        print(f"{family}: {count}")
    print()
    print(f"Canonical concepts:             {coverage['concepts']}")
    print(f"Families represented:           {coverage['families']['count']}")
    print(f"Legal grounding rows:           {coverage['grounding_rows']}")
    print(f"Normative grounding rows:       {coverage['normative_grounding_rows']}")
    print(f"Penalty-support grounding rows: {coverage['penalty_source_supporting_rows']}")
    print(f"Concepts with normative basis:  {coverage['concepts_with_normative_grounding']}")
    print(f"Concepts without normative:     {len(coverage['concepts_without_normative_grounding'])}")
    print(f"Temporally amended concepts:    {len(coverage['concepts_referencing_temporally_amended_provisions'])}")
    print(f"Temporal groundings checked:    {coverage['temporal_availability_audit']['groundings_checked']}")
    print(f"Temporal grounding failures:    {coverage['temporal_availability_audit']['unavailable']}")
    print(f"Duplicate semantic signatures: {validation['duplicate_semantic_signatures']}")
    print(f"Review issues:                  {validation['review_errors']}")
    print(f"Violation ontology audit:       {validation['status']}")
    return 0 if validation["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
