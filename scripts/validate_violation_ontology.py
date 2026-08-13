#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate the Traffic Violation Ontology v0.1."""

from __future__ import annotations

import sys
from pathlib import Path


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.ontology.validator import validate_violation_ontology  # noqa: E402


def main() -> int:
    result = validate_violation_ontology()
    print(f"Canonical violation concepts:   {result['concepts']}")
    print(f"Unique violation IDs:           {result['unique_violation_ids']}")
    print(f"Violation families:             {result['families']}")
    print(f"Fact types:                     {result['facts']}")
    print(f"Actor types:                    {result['actors']}")
    print(f"Vehicle types:                  {result['vehicles']}")
    print(f"Legal grounding rows:           {result['grounding_rows']}")
    print(f"Concepts with normative basis:  {result['normative_concepts']}")
    print(f"Conditional-fact concepts:      {result['conditional_fact_concepts']}")
    print(f"Abstention-enabled concepts:    {result['abstention_concepts']}")
    print(f"Duplicate semantic signatures: {result['duplicate_semantic_signatures']}")
    print(f"Temporal grounding failures:    {result['temporal_grounding_failures']}")
    print(f"Review ERROR items:             {result['review_errors']}")
    print(f"Warnings:                       {len(result['warnings'])}")
    print(f"Errors:                         {len(result['errors'])}")
    for warning in result["warnings"]:
        print(f"[WARNING] {warning}")
    for error in result["errors"]:
        print(f"[ERROR] {error}")
    print(f"Violation ontology validator:   {result['status']}")
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
