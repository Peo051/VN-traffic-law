import json
from pathlib import Path

from src.extraction.amendment_structure import (
    audit_amendment_corpus,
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
    assert audit["structural_gold_regions"] == 61
    assert audit["structural_gold_failed"] == 0
    law118_article8 = next(
        article
        for article in audit["documents"]["LAW_118_2025"]["articles"]
        if article["article"] == "8"
    )
    assert law118_article8["outer_clauses"] == list(range(1, 11))
    assert law118_article8["duplicates"] == []
