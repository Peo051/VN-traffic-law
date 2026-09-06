#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Validator script for Vietnam Traffic Legal Dataset - Document Registry v1.1.
"""

import os
import sys
import json
import hashlib
import urllib.request
import re
from datetime import datetime

def sha256_file(filepath):
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()

def validate_documents():
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    json_path = os.path.join(root_dir, "metadata", "documents.json")
    audit_json_path = os.path.join(root_dir, "metadata", "audit_report.json")
    review_json_path = os.path.join(root_dir, "metadata", "review_required.json")

    if not os.path.exists(json_path):
        print(f"Error: Registry file not found at {json_path}")
        return False

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if data.get("schema_version") != "1.1":
        print(f"[ERROR] Expected schema_version '1.1', got '{data.get('schema_version')}'")
        return False

    documents = data.get("documents", [])
    total_docs = len(documents)

    if data.get("document_count") != total_docs:
        print(f"[ERROR] document_count field ({data.get('document_count')}) != len(documents) ({total_docs})")
        return False

    doc_ids = set()
    used_physical_paths = {}

    duplicate_ids = 0
    broken_files = 0
    checksum_errors = 0
    broken_relationships = 0
    invalid_docs = 0

    doc_map = {doc.get("document_id"): doc for doc in documents if doc.get("document_id")}

    print(f"Starting Document Registry v1.1 validation for {total_docs} documents...\n")

    # Regression verification anchors
    EXPECTED_REGRESSIONS = {
        "ND_168_2024": {
            "issued_date": "2024-12-26",
            "effective_from": "2025-01-01",
            "exception_basis": { "article": 53, "clause": 2 },
            "exception_target": { "article": 6, "clause": 3, "point": "m" },
            "exception_effective_from": "2026-01-01"
        },
        "LAW_118_2025": {
            "issued_date": "2025-12-10",
            "effective_from": "2026-07-01",
            "exception_basis": { "article": 11, "clause": 2 },
            "exception_target": { "article": 7, "clause": 20, "point": "a" },
            "exception_effective_from": "2026-01-01"
        },
        "LAW_35_2024": {
            "exception_basis": { "article": 85, "clause": 2 },
            "exception_effective_from": "2024-10-01"
        },
        "ND_238_2026": {
            "issued_date": "2026-06-26",
            "effective_from": "2026-08-15"
        },
        "ND_241_2026": {
            "issued_date": "2026-06-26",
            "effective_from": "2026-07-01"
        }
    }

    for idx, doc in enumerate(documents):
        is_valid = True
        doc_id = doc.get("document_id")
        number = doc.get("number")
        source_files = doc.get("source_files", [])

        # A. document_id check
        if not doc_id:
            print(f"[ERROR] Document at index {idx} has missing or null document_id.")
            is_valid = False
        elif doc_id in doc_ids:
            print(f"[ERROR] Duplicate document_id found: {doc_id}")
            duplicate_ids += 1
            is_valid = False
        else:
            doc_ids.add(doc_id)

        # B. number check
        if not number:
            print(f"[ERROR] Document '{doc_id}' has missing or null number.")
            is_valid = False

        # Regression anchors check
        if doc_id in EXPECTED_REGRESSIONS:
            exp = EXPECTED_REGRESSIONS[doc_id]
            if "issued_date" in exp and doc.get("issued_date") != exp["issued_date"]:
                print(f"[ERROR] Regression anchor failure for {doc_id}: issued_date expected {exp['issued_date']}, got {doc.get('issued_date')}")
                is_valid = False
            if "effective_from" in exp and doc.get("effective_from") != exp["effective_from"]:
                print(f"[ERROR] Regression anchor failure for {doc_id}: effective_from expected {exp['effective_from']}, got {doc.get('effective_from')}")
                is_valid = False

            # Exception checks
            if "exception_basis" in exp:
                exceptions = doc.get("effective_exceptions", [])
                found_exc = False
                for exc in exceptions:
                    b = exc.get("basis", {})
                    if b.get("article") == exp["exception_basis"]["article"]:
                        if "clause" in exp["exception_basis"] and b.get("clause") != exp["exception_basis"]["clause"]:
                            continue
                        if exc.get("effective_from") == exp["exception_effective_from"]:
                            found_exc = True
                            break
                if not found_exc:
                    print(f"[ERROR] Regression anchor failure for {doc_id}: effective_exception with basis {exp['exception_basis']} not found.")
                    is_valid = False

            if "exception_target" in exp:
                target_found = False
                for exc in doc.get("effective_exceptions", []):
                    for t in exc.get("targets", []):
                        if t.get("article") == exp["exception_target"].get("article"):
                            if "clause" in exp["exception_target"] and t.get("clause") != exp["exception_target"]["clause"]:
                                continue
                            if "point" in exp["exception_target"]:
                                pts = t.get("points", [])
                                if exp["exception_target"]["point"] not in pts:
                                    continue
                            target_found = True
                            break
                    if target_found:
                        break
                if not target_found:
                    print(f"[ERROR] Regression anchor failure for {doc_id}: exception target {exp['exception_target']} not found.")
                    is_valid = False

        # C. source_files & local_file check
        if not source_files or len(source_files) == 0:
            print(f"[ERROR] Document '{doc_id}' has empty source_files.")
            broken_files += 1
            is_valid = False
        else:
            seqs = set()
            for sfile in source_files:
                spath = sfile.get("path")
                seq = sfile.get("sequence")

                if not spath:
                    print(f"[ERROR] Document '{doc_id}' has a source_file entry with missing path.")
                    broken_files += 1
                    is_valid = False
                    continue

                if seq is None or seq in seqs:
                    print(f"[ERROR] Document '{doc_id}' has duplicate or missing sequence number {seq} for path {spath}")
                    is_valid = False
                seqs.add(seq)

                abs_file_path = os.path.join(root_dir, spath.replace("/", os.sep))
                if not os.path.exists(abs_file_path):
                    print(f"[ERROR] Document '{doc_id}': Source file path '{spath}' does not exist on disk.")
                    broken_files += 1
                    is_valid = False
                else:
                    expected_sha = sfile.get("checksum", {}).get("value")
                    actual_sha = sha256_file(abs_file_path)
                    if not expected_sha or actual_sha.lower() != expected_sha.lower():
                        print(f"[ERROR] Document '{doc_id}' ({spath}): Checksum mismatch! Expected {expected_sha}, got {actual_sha}")
                        checksum_errors += 1
                        is_valid = False

                    if spath in used_physical_paths and doc_id != "QCVN_41_2024_BGTVT" and used_physical_paths[spath] != "TT_51_2024":
                        print(f"[ERROR] Physical file '{spath}' is used by multiple documents: '{used_physical_paths[spath]}' and '{doc_id}'")
                        is_valid = False
                    used_physical_paths[spath] = doc_id

        # Multi-file sequence check for LAW_36_2024
        if doc_id == "LAW_36_2024" and len(source_files) < 2:
            print(f"[ERROR] LAW_36_2024 must have source_files count >= 2, got {len(source_files)}")
            is_valid = False

        if not is_valid:
            invalid_docs += 1

    # D. Internal relationship missing document check
    rel_pairs = [
        ("amends", "amended_by"),
        ("repeals", "repealed_by"),
        ("replaces", "replaced_by")
    ]

    for doc in documents:
        doc_id = doc.get("document_id")
        if not doc_id:
            continue

        relationships = doc.get("relationships", {})

        for forward_rel, reverse_rel in rel_pairs:
            target_ids = relationships.get(forward_rel, [])
            for target_id in target_ids:
                if target_id not in doc_map:
                    print(f"[ERROR] Internal missing document reference: Document '{doc_id}' has '{forward_rel}' pointing to non-existent document_id '{target_id}'")
                    broken_relationships += 1
                else:
                    target_doc = doc_map[target_id]
                    target_reverse_rels = target_doc.get("relationships", {}).get(reverse_rel, [])
                    if doc_id not in target_reverse_rels:
                        print(f"[ERROR] Asymmetric relationship: '{doc_id}.{forward_rel}' includes '{target_id}', but '{target_id}.{reverse_rel}' does not include '{doc_id}'")
                        broken_relationships += 1

    # Corrective Registry v1.1 regression: the signed LAW_112 source contains
    # no provision directly amending LAW_35. The contradictory LAW_118
    # preamble statement is retained in review_required.json, not as an edge.
    law_112 = doc_map.get("LAW_112_2025", {})
    law_35 = doc_map.get("LAW_35_2024", {})
    if "LAW_35_2024" in law_112.get("relationships", {}).get("amends", []):
        print("[ERROR] Unsupported relationship: LAW_112_2025 amends LAW_35_2024")
        broken_relationships += 1
    if any(
        relation.get("target_document_id") == "LAW_35_2024"
        for relation in law_112.get("legal_relations", [])
    ):
        print("[ERROR] Unsupported legal_relation: LAW_112_2025 targets LAW_35_2024")
        broken_relationships += 1
    if "LAW_112_2025" in law_35.get("relationships", {}).get("amended_by", []):
        print("[ERROR] Unsupported reciprocal relationship: LAW_35_2024 amended_by LAW_112_2025")
        broken_relationships += 1
    if any(
        relation.get("target_document_id") == "LAW_112_2025"
        for relation in law_35.get("legal_relations", [])
    ):
        print("[ERROR] Unsupported reciprocal legal_relation: LAW_35_2024 references LAW_112_2025")
        broken_relationships += 1

    # E. Manual Review Consistency Check
    if os.path.exists(review_json_path) and os.path.exists(audit_json_path):
        with open(review_json_path, "r", encoding="utf-8") as rf:
            reviews = json.load(rf)
        with open(audit_json_path, "r", encoding="utf-8") as af:
            audit = json.load(af)

        review_count = len(reviews)
        audit_reported_count = audit.get("manual_review_items_count")
        if audit_reported_count != review_count:
            print(f"[ERROR] Manual review count inconsistency: audit_report.json claims {audit_reported_count}, but review_required.json contains {review_count} items.")
            return False

    valid_docs = total_docs - invalid_docs

    print("-" * 50)
    print(f"Documents found: {total_docs}")
    print(f"Valid documents: {valid_docs}")
    print(f"Invalid documents: {invalid_docs}")
    print(f"Broken file references: {broken_files}")
    print(f"Duplicate document IDs: {duplicate_ids}")
    print(f"Broken relationships: {broken_relationships}")
    print(f"Checksum errors: {checksum_errors}")
    print("-" * 50)

    if invalid_docs > 0 or broken_files > 0 or duplicate_ids > 0 or checksum_errors > 0 or broken_relationships > 0:
        return False
    return True

if __name__ == "__main__":
    success = validate_documents()
    sys.exit(0 if success else 1)
