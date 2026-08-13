#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit signed-source amendment targets against frozen Phase 2 provisions."""

import json
import os
import sys


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.extraction.amendment_targets import (  # noqa: E402
    AMENDMENT_TARGET_DOCUMENTS,
    audit_target_structure,
    build_target_reference_inventory,
    load_target_structure_gold,
    reference_document_summaries,
    summarize_target_references,
)
from src.extraction.reconciliation import read_jsonl  # noqa: E402


def audit_amendment_targets(*, write_inventory: bool = True):
    source_documents = {
        source_id: read_jsonl(os.path.join(
            ROOT_DIR, "normalized", "documents", f"{source_id}.jsonl"
        ))
        for source_id in AMENDMENT_TARGET_DOCUMENTS
    }
    target_document_ids = {
        str(config["target_document_id"])
        for config in AMENDMENT_TARGET_DOCUMENTS.values()
    }
    target_documents = {
        target_id: read_jsonl(os.path.join(
            ROOT_DIR, "normalized", "documents", f"{target_id}.jsonl"
        ))
        for target_id in target_document_ids
    }

    gold_audit = audit_target_structure(
        target_documents,
        load_target_structure_gold(ROOT_DIR),
    )
    references = build_target_reference_inventory(source_documents, target_documents)
    summary = summarize_target_references(references)
    document_summaries = reference_document_summaries(references)
    output = {
        "schema_version": "0.1",
        "purpose": (
            "QA-only target-reference inventory derived from canonical amendment "
            "sources; not an amendment-event or temporal dataset."
        ),
        "source_target_pairs": [
            {
                "source_document_id": source_id,
                "target_document_id": config["target_document_id"],
            }
            for source_id, config in AMENDMENT_TARGET_DOCUMENTS.items()
        ],
        "summary": summary,
        "by_source_document": document_summaries,
        "references": references,
    }
    if write_inventory:
        path = os.path.join(
            ROOT_DIR, "metadata", "amendment_target_reference_audit.json"
        )
        with open(path, "w", encoding="utf-8") as stream:
            json.dump(output, stream, ensure_ascii=False, indent=2)
            stream.write("\n")

    print(f"Target structural gold regions: {gold_audit['target_structural_gold_regions']}")
    print(f"Passed:                         {gold_audit['target_structural_gold_passed']}")
    print(f"Failed:                         {gold_audit['target_structural_gold_failed']}")
    print()
    print(f"Target references audited:      {summary['total_references']}")
    print(f"Existing targets audited:       {summary['expected_existing']}")
    print(f"Existing targets found:         {summary['existing_found']}")
    print(f"Existing targets missing:       {summary['existing_missing']}")
    print(f"New targets audited:            {summary['expected_new']}")
    print(f"Correctly absent:               {summary['new_correctly_absent']}")
    print(f"Unexpectedly pre-existing:      {summary['new_unexpectedly_existing']}")
    print(f"Uncertain targets:              {summary['uncertain']}")
    print(f"Noncanonical targets:           {summary['noncanonical']}")
    print()

    for error in gold_audit["blocking_errors"]:
        print(f"[ERROR] target structure: {error}")
    for reference in references:
        if reference.get("verification_status") == "ERROR":
            print(
                "[ERROR] target reference: "
                f"{reference.get('source_provision_id')} -> "
                f"{reference.get('canonical_target_id')} "
                f"(expected_preexisting={reference.get('expected_preexisting')})"
            )

    passed = not gold_audit["blocking_errors"] and summary["errors"] == 0
    print(f"Target structural audit:        {'PASS' if passed else 'FAIL'}")
    return passed, gold_audit, output


if __name__ == "__main__":
    success, _, _ = audit_amendment_targets()
    sys.exit(0 if success else 1)
