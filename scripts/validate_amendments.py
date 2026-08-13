#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate atomic amendment events and preexistence semantics."""

import json
import os
import sys
from pathlib import Path


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.amendments.mapper import read_jsonl  # noqa: E402
from src.amendments.validation import validate_amendment_events  # noqa: E402


def main() -> int:
    events = read_jsonl(ROOT_DIR / "temporal" / "amendment_events.jsonl")
    report = json.loads((ROOT_DIR / "metadata" / "amendment_mapping_report.json").read_text(encoding="utf-8"))
    review = json.loads((ROOT_DIR / "metadata" / "amendment_review_required.json").read_text(encoding="utf-8"))
    result = validate_amendment_events(events, report, review)

    print(f"Amendment events:               {result['events']}")
    print(f"Unique amendment IDs:           {result['unique_amendment_ids']}")
    print(f"Duplicate amendment IDs:        {result['duplicate_amendment_ids']}")
    print(f"Expected-existing references:   {result['expected_existing']}")
    print(f"Existing resolved:              {result['existing_resolved']}")
    print(f"Existing missing:               {result['existing_missing']}")
    print(f"New-target references:          {result['new_targets']}")
    print(f"Noncanonical targets:           {result['noncanonical']}")
    print(f"External targets:               {result['external']}")
    print(f"Partial targets:                {result['partial']}")
    print(f"Ambiguous in-corpus:            {result['ambiguous']}")
    print(f"Unresolved in-corpus:           {result['unresolved_in_corpus']}")
    print(f"LAW_112 -> LAW_35 events:       {result['law112_to_law35']}")
    print(f"Warnings:                       {len(result['warnings'])}")
    print(f"Errors:                         {len(result['errors'])}")
    for error in result["errors"]:
        print(f"[ERROR] {error}")
    print(f"Amendment validator:            {result['status']}")
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
