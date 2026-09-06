import os
import json
import hashlib
import pytest

root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def get_registry():
    json_path = os.path.join(root_dir, "metadata", "documents.json")
    with open(json_path, "r", encoding="utf-8") as f:
        return json.load(f)

def test_document_count_and_schema_version():
    data = get_registry()
    assert data.get("schema_version") == "1.1"
    docs = data.get("documents", [])
    assert len(docs) == 11
    assert data.get("document_count") == 11

def test_law_118_effective_exception():
    data = get_registry()
    doc_map = {d["document_id"]: d for d in data["documents"]}
    law_118 = doc_map.get("LAW_118_2025")
    assert law_118 is not None
    assert law_118.get("issued_date") == "2025-12-10"
    assert law_118.get("effective_from") == "2026-07-01"

    exceptions = law_118.get("effective_exceptions", [])
    assert len(exceptions) == 1

    exc = exceptions[0]
    assert exc.get("effective_from") == "2026-01-01"
    assert exc.get("basis") == { "article": 11, "clause": 2 }

    targets = exc.get("targets", [])
    assert len(targets) == 1
    t = targets[0]
    assert t.get("article") == 7
    assert t.get("clause") == 20
    assert t.get("points") == ["a"]

def test_law_35_effective_exception_targets():
    data = get_registry()
    doc_map = {d["document_id"]: d for d in data["documents"]}
    law_35 = doc_map.get("LAW_35_2024")
    assert law_35 is not None
    assert law_35.get("effective_from") == "2025-01-01"

    exceptions = law_35.get("effective_exceptions", [])
    assert len(exceptions) == 1

    exc = exceptions[0]
    assert exc.get("effective_from") == "2024-10-01"
    assert exc.get("basis") == { "article": 85, "clause": 2 }

    targets = exc.get("targets", [])
    assert len(targets) == 4

    # Verify targets detail
    # Target 1: article 42, clause 2, points ["a", "b"]
    assert targets[0] == { "article": 42, "clause": 2, "points": ["a", "b"] }
    # Target 2: article 43
    assert targets[1] == { "article": 43 }
    # Target 3: article 50
    assert targets[2] == { "article": 50 }
    # Target 4: article 84, clause 1
    assert targets[3] == { "article": 84, "clause": 1 }

    # Ensure effective_from 2024-10-01 is NOT applied to main law or whole article 85
    assert law_35.get("effective_from") != "2024-10-01"

def test_nd_168_effective_exceptions():
    data = get_registry()
    doc_map = {d["document_id"]: d for d in data["documents"]}
    nd_168 = doc_map.get("ND_168_2024")
    assert nd_168 is not None
    assert nd_168.get("effective_from") == "2025-01-01"

    exceptions = nd_168.get("effective_exceptions", [])
    assert len(exceptions) == 1

    exc = exceptions[0]
    assert exc.get("effective_from") == "2026-01-01"
    assert exc.get("basis") == {"article": 53, "clause": 2}

    targets = exc.get("targets", [])
    assert len(targets) == 3
    assert targets[0] == {"article": 6, "clause": 3, "points": ["m"]}
    assert targets[1] == {"article": 26, "clause": 4, "points": ["e"]}
    assert targets[2] == {"article": 27, "clause": 1, "points": ["b"]}

def test_law_112_integrity_and_relationships():
    data = get_registry()
    doc_map = {d["document_id"]: d for d in data["documents"]}
    law_112 = doc_map.get("LAW_112_2025")
    assert law_112 is not None
    assert law_112.get("number") == "112/2025/QH15"
    assert law_112.get("title") == "Luật Quy hoạch"
    assert law_112.get("issued_date") == "2025-12-10"
    assert law_112.get("effective_from") == "2026-03-01"

    # LAW_112 remains an authentic corpus document, but its signed text does not
    # support a direct canonical amendment relationship to LAW_35.
    assert "LAW_35_2024" not in law_112.get("relationships", {}).get("amends", [])
    assert not any(
        relation.get("target_document_id") == "LAW_35_2024"
        for relation in law_112.get("legal_relations", [])
    )
    law_35 = doc_map.get("LAW_35_2024")
    assert "LAW_112_2025" not in law_35.get("relationships", {}).get("amended_by", [])
    assert "LAW_118_2025" in law_35.get("relationships", {}).get("amended_by", [])
    assert not any(
        relation.get("target_document_id") == "LAW_112_2025"
        for relation in law_35.get("legal_relations", [])
    )

    # Verify physical file existence and checksum
    local_f = os.path.join(root_dir, law_112["local_file"].replace("/", os.sep))
    assert os.path.exists(local_f)
    h = hashlib.sha256(open(local_f, "rb").read()).hexdigest()
    assert h == law_112["checksum"]["value"]

def test_review_items_consistency():
    review_path = os.path.join(root_dir, "metadata", "review_required.json")
    audit_path = os.path.join(root_dir, "metadata", "audit_report.json")

    with open(review_path, "r", encoding="utf-8") as rf:
        reviews = json.load(rf)
    with open(audit_path, "r", encoding="utf-8") as af:
        audit = json.load(af)

    assert len(reviews) == audit.get("manual_review_items_count")


def test_law112_relationship_source_conflict_is_preserved():
    review_path = os.path.join(root_dir, "metadata", "review_required.json")
    with open(review_path, "r", encoding="utf-8") as review_file:
        reviews = json.load(review_file)

    conflicts = [
        item
        for item in reviews
        if item.get("issue_type") == "legal_source_relationship_conflict"
    ]
    assert len(conflicts) == 1
    conflict = conflicts[0]
    assert conflict.get("severity") == "warning"
    assert conflict.get("canonical_decision") == "no_direct_amendment_edge"
    assert set(conflict.get("documents", [])) == {
        "LAW_112_2025",
        "LAW_118_2025",
        "LAW_35_2024",
    }
    assert len(conflict.get("evidence", [])) == 3

def test_source_files_checksums():
    data = get_registry()
    for doc in data["documents"]:
        for sfile in doc["source_files"]:
            spath = sfile["path"]
            abs_p = os.path.join(root_dir, spath.replace("/", os.sep))
            assert os.path.exists(abs_p), f"File {spath} missing on disk"
            h = hashlib.sha256(open(abs_p, "rb").read()).hexdigest()
            assert h == sfile["checksum"]["value"], f"Checksum mismatch for {spath}"

def test_relationship_reciprocity():
    data = get_registry()
    doc_map = {d["document_id"]: d for d in data["documents"]}

    for doc in data["documents"]:
        doc_id = doc["document_id"]
        rel = doc.get("relationships", {})

        for target_id in rel.get("amends", []):
            assert target_id in doc_map, f"Target {target_id} missing"
            assert doc_id in doc_map[target_id]["relationships"]["amended_by"], f"Asymmetric relationship {doc_id} amends {target_id}"

        for target_id in rel.get("amended_by", []):
            assert target_id in doc_map, f"Target {target_id} missing"
            assert doc_id in doc_map[target_id]["relationships"]["amends"], f"Asymmetric relationship {doc_id} amended_by {target_id}"
