#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the Legal Temporal Graph v0.1 from validated amendment events."""

import sys
from pathlib import Path


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.temporal.builder import build_temporal_graph, load_build_inputs, write_temporal_outputs  # noqa: E402


def main() -> int:
    events, canonical = load_build_inputs()
    try:
        versions, edges, stats = build_temporal_graph(events, canonical)
        write_temporal_outputs(versions, edges, stats)
    except ValueError as error:
        print(f"[ERROR] {error}")
        print("Temporal graph build:           FAIL")
        return 1
    print(f"Amendment events:               {stats['events']}")
    print(f"In-corpus applicable events:    {stats['applicable_in_corpus_events']}")
    print(f"Existing provisions affected:   {stats['existing_provisions_affected']}")
    print(f"Original versions:              {stats['original_versions']}")
    print(f"Amended versions:               {stats['amended_versions']}")
    print(f"New provision identities:       {stats['new_provision_identities']}")
    print(f"Repealed provisions:            {stats['repealed_provisions']}")
    print(f"Fragment modification events:   {stats['fragment_modification_events']}")
    print(f"Provision versions:             {stats['versions']}")
    print(f"Temporal edges:                 {stats['edges']}")
    print("Temporal graph build:           PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
