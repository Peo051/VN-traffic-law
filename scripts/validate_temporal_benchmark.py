#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate temporal benchmark structure, determinism, and source lineage."""

from __future__ import annotations

import sys
from pathlib import Path


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.benchmark.temporal_validator import validate_benchmark  # noqa: E402


def main() -> int:
    result = validate_benchmark()
    print(f"Temporal benchmark cases:       {result['cases']}")
    print(f"Scored resolver cases:          {result['scored_cases']}")
    print(f"Artifact-integrity controls:    {result['integrity_controls']}")
    print(f"Unique case IDs:                {result['unique_case_ids']}")
    print(f"Duplicate semantic cases:       {result['duplicate_semantic_cases']}")
    print(f"Oracle lineage errors:          {result['oracle_lineage_errors']}")
    print(f"Review ERROR items:             {result['review_errors']}")
    print(f"Warnings:                       {len(result['warnings'])}")
    print(f"Errors:                         {len(result['errors'])}")
    for warning in result["warnings"]:
        print(f"[WARNING] {warning}")
    for error in result["errors"]:
        print(f"[ERROR] {error}")
    print(f"Temporal benchmark validator:   {result['status']}")
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
