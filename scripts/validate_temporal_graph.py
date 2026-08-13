#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate temporal versions, edges, hashes, intervals, and boundaries."""

import json
import sys
from pathlib import Path


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.amendments.mapper import read_jsonl  # noqa: E402
from src.temporal.validation import validate_temporal_graph  # noqa: E402


def main() -> int:
    events = read_jsonl(ROOT_DIR / "temporal" / "amendment_events.jsonl")
    versions = read_jsonl(ROOT_DIR / "temporal" / "provision_versions.jsonl")
    edges = read_jsonl(ROOT_DIR / "temporal" / "temporal_edges.jsonl")
    canonical = read_jsonl(ROOT_DIR / "normalized" / "legal_provisions.jsonl")
    result = validate_temporal_graph(events, versions, edges, canonical)
    manifest_path = ROOT_DIR / "metadata" / "temporal_graph_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["validation"] = {key: value for key, value in result.items() if key != "errors"}
    manifest["status"] = result["status"]
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"Provision versions:             {result['versions']}")
    print(f"Temporal edges:                 {result['edges']}")
    print(f"Duplicate versions:             {result['duplicate_versions']}")
    print(f"Duplicate edges:                {result['duplicate_edges']}")
    print(f"Invalid intervals:              {result['invalid_intervals']}")
    print(f"Interval overlaps:              {result['interval_overlaps']}")
    print(f"Multiple active versions:       {result['multiple_active']}")
    print(f"V1 source hash errors:          {result['v1_source_hash_errors']}")
    print(f"Versions without provenance:    {result['provenance_errors']}")
    print(f"New-before-effective errors:    {result['new_before_effective_errors']}")
    print(f"Repeal-state errors:            {result['repeal_errors']}")
    print(f"Missing amendment edges:        {result['missing_edges']}")
    print(f"Temporal regression errors:     {result['temporal_regression_errors']}")
    print(f"ND_238 existing boundary:       {result['nd238_existing_boundary']}")
    print(f"ND_238 new-target boundary:     {result['nd238_new_boundary']}")
    print(f"Errors:                         {len(result['errors'])}")
    for error in result["errors"]:
        print(f"[ERROR] {error}")
    print(f"Temporal validator:             {result['status']}")
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
