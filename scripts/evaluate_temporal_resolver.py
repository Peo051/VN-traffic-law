#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Evaluate the production temporal resolver against the independent oracle."""

from __future__ import annotations

import sys
from pathlib import Path


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.benchmark.temporal_evaluator import evaluate_and_write  # noqa: E402


def main() -> int:
    report = evaluate_and_write()
    overall = report["metrics"]["overall"]
    sweep = report["boundary_sweep"]
    print(f"Temporal benchmark cases:       {report['case_counts']['total']}")
    print(f"Scored resolver cases:          {report['case_counts']['scored']}")
    print(f"Failed benchmark cases:         {report['case_counts']['failed']}")
    print(f"Status accuracy:                {overall['status_accuracy']:.6f}")
    print(f"Version ID accuracy:            {overall['version_id_accuracy']:.6f}")
    print(f"Effective-from accuracy:        {overall['effective_from_accuracy']:.6f}")
    print(f"Effective-to accuracy:          {overall['effective_to_accuracy']:.6f}")
    print(f"Text-hash accuracy:             {overall['text_hash_accuracy']:.6f}")
    print(f"Provenance accuracy:            {overall['provenance_accuracy']:.6f}")
    print(f"Boundary accuracy:              {overall['boundary_accuracy']:.6f}")
    print(f"Boundary transitions checked:   {sweep['transitions_checked']}")
    print(f"Boundary sweep failures:        {sweep['failures']}")
    print(f"Interval gaps:                  {sweep['interval_gaps']}")
    print(f"Review ERROR items:             {report['review']['error']}")
    print(f"Temporal resolver evaluation:   {report['status']}")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
