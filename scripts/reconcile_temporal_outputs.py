#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Reconcile amendment events, versions, edges, reports, and manifest."""

import json
import sys
from pathlib import Path


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.amendments.mapper import read_jsonl  # noqa: E402
from src.temporal.reconciliation import reconcile_temporal_outputs, write_reconciliation  # noqa: E402


def main() -> int:
    events = read_jsonl(ROOT_DIR / "temporal" / "amendment_events.jsonl")
    versions = read_jsonl(ROOT_DIR / "temporal" / "provision_versions.jsonl")
    edges = read_jsonl(ROOT_DIR / "temporal" / "temporal_edges.jsonl")
    canonical = read_jsonl(ROOT_DIR / "normalized" / "legal_provisions.jsonl")
    mapping_report = json.loads((ROOT_DIR / "metadata" / "amendment_mapping_report.json").read_text(encoding="utf-8"))
    manifest = json.loads((ROOT_DIR / "metadata" / "temporal_graph_manifest.json").read_text(encoding="utf-8"))
    result = reconcile_temporal_outputs(events, versions, edges, canonical, mapping_report, manifest)
    write_reconciliation(result)

    print(f"Amendment events:               {result['counts']['events']}")
    print(f"Provision versions:             {result['counts']['versions']}")
    print(f"Temporal edges:                 {result['counts']['edges']}")
    print(f"Duplicate amendment IDs:        {result['duplicate_amendment_ids']}")
    print(f"Duplicate version IDs:          {result['duplicate_version_ids']}")
    print(f"Duplicate edge IDs:             {result['duplicate_edge_ids']}")
    print(f"Missing source refs:            {result['missing_source_refs']}")
    print(f"Missing resolved targets:       {result['missing_resolved_targets']}")
    print(f"Interval overlaps:              {result['interval_overlaps']}")
    print(f"Report mismatches:              {result['report_mismatches']}")
    print(f"Temporal validation errors:     {result['temporal_validation_errors']}")
    for mismatch in result["mismatch_details"]:
        print(f"[ERROR] {mismatch}")
    print(f"Reconciliation:                 {result['status']}")
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
