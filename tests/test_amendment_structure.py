import json
from pathlib import Path

from src.extraction.amendment_structure import (
    audit_amendment_corpus,
    audit_amendment_document,
    load_amendment_structure_gold,
)


ROOT = Path(__file__).resolve().parents[1]


def _read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def test_amendment_structure_source_backed_invariants():
    document_ids = (
        "LAW_112_2025",
        "LAW_118_2025",
        "ND_238_2026",
        "ND_241_2026",
    )
    audit = audit_amendment_corpus(
        {
            document_id: _read_jsonl(
                ROOT / "normalized" / "documents" / f"{document_id}.jsonl"
            )
            for document_id in document_ids
        },
        _read_json(ROOT / "metadata" / "provision_review_required.json"),
        load_amendment_structure_gold(str(ROOT)),
    )
    assert audit["status"] == "PASS"
    assert audit["structural_gold_articles"] == 61
    assert audit["structural_gold_point_regions"] == 232
    assert audit["structural_gold_regions"] == 293
    assert audit["structural_gold_failed"] == 0
    law118_article8 = next(
        article
        for article in audit["documents"]["LAW_118_2025"]["articles"]
        if article["article"] == "8"
    )
    assert law118_article8["outer_clauses"] == list(range(1, 11))
    assert law118_article8["duplicates"] == []


def test_empty_point_gold_rejects_an_unexpected_canonical_point():
    records = _read_jsonl(
        ROOT / "normalized" / "documents" / "ND_241_2026.jsonl"
    )
    false_point = dict(
        next(
            record for record in records
            if record["provision_id"] == "ND_241_2026_ART_7_CL_1_PT_A"
        )
    )
    false_point["provision_id"] = "ND_241_2026_ART_5_CL_2_PT_A"
    false_point["parent_provision_id"] = "ND_241_2026_ART_5_CL_2"
    false_point["hierarchy"] = dict(false_point["hierarchy"])
    false_point["hierarchy"].update({"article": "5", "clause": 2, "point": "a"})

    audit = audit_amendment_document(
        "ND_241_2026",
        [*records, false_point],
        [],
        load_amendment_structure_gold(str(ROOT)),
    )
    article = next(
        row for row in audit["articles"] if row["article"] == "5"
    )
    row = next(row for row in article["point_regions"] if row["clause"] == "2")
    assert row["expected"] == []
    assert row["unexpected"] == ["a"]
    assert row["status"] == "FAIL"
    assert audit["status"] == "FAIL"


def test_nonempty_point_gold_rejects_a_missing_canonical_point():
    records = _read_jsonl(
        ROOT / "normalized" / "documents" / "LAW_118_2025.jsonl"
    )
    records = [
        record for record in records
        if record["provision_id"] != "LAW_118_2025_ART_1_CL_1_PT_D"
    ]
    audit = audit_amendment_document(
        "LAW_118_2025",
        records,
        [],
        load_amendment_structure_gold(str(ROOT)),
    )
    article = next(
        row for row in audit["articles"] if row["article"] == "1"
    )
    row = next(row for row in article["point_regions"] if row["clause"] == "1")
    assert row["expected"] == ["a", "b", "c", "d"]
    assert row["missing"] == ["d"]
    assert row["status"] == "FAIL"
    assert audit["status"] == "FAIL"
