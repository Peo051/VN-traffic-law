#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the source-grounded Traffic Violation Ontology v0.1."""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.ontology.concept_builder import build_and_write_ontology  # noqa: E402
from src.ontology.fact_schema import VIOLATION_FAMILIES  # noqa: E402
from src.ontology.models import DEFAULT_REFERENCE_DATE  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="build all canonical v0.1 concepts")
    parser.add_argument(
        "--family",
        action="append",
        choices=tuple(row["family_id"] for row in VIOLATION_FAMILIES),
        default=[],
        help="build a diagnostic family subset",
    )
    parser.add_argument("--reference-date", default=DEFAULT_REFERENCE_DATE)
    args = parser.parse_args()
    if not args.all and not args.family:
        parser.error("choose --all or at least one --family")
    if args.all and args.family:
        parser.error("--all cannot be combined with --family")
    try:
        date.fromisoformat(args.reference_date)
    except ValueError:
        parser.error("--reference-date must use YYYY-MM-DD")
    manifest, determinism = build_and_write_ontology(
        families=args.family, reference_date=args.reference_date
    )
    print(f"Candidate behaviors reviewed:   {manifest['concept_count'] + 4}")
    print(f"Canonical violation concepts:   {manifest['concept_count']}")
    print(f"Violation families:             {manifest['family_count']}")
    print(f"Fact types:                     {manifest['fact_count']}")
    print(f"Actor types:                    {manifest['actor_count']}")
    print(f"Vehicle types:                  {manifest['vehicle_count']}")
    print(f"Legal grounding rows:           {manifest['grounding_count']}")
    print(f"Stable violation IDs:           {determinism['stable_violation_ids']}")
    print(f"Stable concepts:                {determinism['stable_concepts']}")
    print(f"Stable grounding:               {determinism['stable_grounding']}")
    print(f"Stable fact definitions:        {determinism['stable_fact_definitions']}")
    print(f"Stable counts:                  {determinism['stable_counts']}")
    print(f"Violation ontology build:       {manifest['status']}")
    return 0 if manifest["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
