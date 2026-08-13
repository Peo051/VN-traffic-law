#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build deterministic source-backed temporal resolver benchmark cases."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.benchmark.temporal_case_builder import build_and_write  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="build the full deterministic benchmark")
    parser.add_argument(
        "--source",
        action="append",
        choices=("LAW_118_2025", "ND_238_2026", "ND_241_2026"),
        default=[],
    )
    parser.add_argument(
        "--case-type",
        action="append",
        choices=("amendment", "addition", "repeal", "temporal-exception"),
        default=[],
    )
    args = parser.parse_args()
    if not args.all and not args.source and not args.case_type:
        parser.error("choose --all or at least one --source/--case-type filter")
    if args.all and (args.source or args.case_type):
        parser.error("--all cannot be combined with filters")
    manifest, determinism = build_and_write(sources=args.source, case_types=args.case_type)
    stats = manifest["statistics"]
    print(f"Temporal benchmark cases:       {stats['cases']}")
    print(f"Scored resolver cases:          {stats['scored_cases']}")
    print(f"Artifact-integrity controls:    {stats['integrity_controls']}")
    print(f"Transition groups sampled:      {stats['transition_groups_sampled']}")
    print(f"Stable case IDs:                {determinism['stable_case_ids']}")
    print(f"Stable expected values:         {determinism['stable_expected_values']}")
    print(f"Stable counts:                  {determinism['stable_counts']}")
    print("Benchmark build:                PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
