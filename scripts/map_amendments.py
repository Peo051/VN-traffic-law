#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Map canonical amendment sources into deterministic atomic events."""

import argparse
import os
import sys


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.amendments.mapper import (  # noqa: E402
    AMENDMENT_SOURCES,
    build_amendment_events,
    write_mapping_outputs,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--document", choices=AMENDMENT_SOURCES)
    group.add_argument("--all", action="store_true")
    args = parser.parse_args()
    selected = list(AMENDMENT_SOURCES) if args.all else [args.document]
    events, report, review = build_amendment_events(selected)
    write_mapping_outputs(events, report, review)

    total = report["summary"]["total"]
    print(f"Sources mapped:                  {len(selected)}")
    print(f"Source provisions examined:     {total['source_provisions_examined']}")
    print(f"Candidate operations:           {total['candidate_operations']}")
    print(f"Canonical amendment events:     {total['events']}")
    print(f"Expected-existing targets:      {total['expected_existing']}")
    print(f"Existing resolved:              {total['existing_resolved']}")
    print(f"Existing missing:               {total['existing_missing']}")
    print(f"New target references:          {total['new_targets']}")
    print(f"Noncanonical targets:           {total['noncanonical']}")
    print(f"External targets:               {total['external']}")
    print(f"Ambiguous targets:              {total['ambiguous']}")
    print(f"Unresolved operations:          {total['unresolved']}")
    print(f"Review errors:                  {sum(row['severity'] == 'error' for row in review)}")
    print(f"Amendment mapping:              {report['status']}")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
