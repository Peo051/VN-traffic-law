import json
from collections import Counter
from pathlib import Path

from src.extraction.amendment_structure import (
    audit_amendment_corpus,
    load_amendment_structure_gold,
)
from src.extraction.reconciliation import evaluate_readiness


ROOT = Path(__file__).resolve().parents[1]


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def master_records():
    return read_jsonl(ROOT / "normalized" / "legal_provisions.jsonl")


def document_records(document_id: str):
    return read_jsonl(ROOT / "normalized" / "documents" / f"{document_id}.jsonl")


def article_numbers(document_id: str):
    return [
        int(record["hierarchy"]["article"])
        for record in document_records(document_id)
        if record["provision_type"] == "article"
        and str(record["hierarchy"]["article"]).isdigit()
    ]


def provision_map():
    return {record["provision_id"]: record for record in master_records()}


def assert_temporal_target(provision_id: str, effective_from: str):
    record = provision_map()[provision_id]
    assert record["temporal"] == {
        "effective_from": effective_from,
        "effective_to": None,
        "source": "document_effective_exception",
    }


def test_master_count_equals_actual_jsonl():
    records = master_records()
    report = read_json(ROOT / "metadata" / "provision_extraction_report.json")
    assert report["dataset_totals"]["legal_provision_records"] == len(records)


def test_per_document_counts_reconcile():
    registry = read_json(ROOT / "metadata" / "documents.json")
    master_ids = {record["provision_id"] for record in master_records()}
    per_document_ids = {
        record["provision_id"]
        for document in registry["documents"]
        for record in document_records(document["document_id"])
    }
    assert per_document_ids == master_ids


def test_extraction_report_counts_reconcile():
    records = master_records()
    counts = Counter(record["provision_type"] for record in records)
    report = read_json(ROOT / "metadata" / "provision_extraction_report.json")
    totals = report["dataset_totals"]
    assert totals["articles"] == counts["article"]
    assert totals["clauses"] == counts["clause"]
    assert totals["points"] == counts["point"]
    assert totals["other_legal_nodes"] == 0


def test_no_duplicate_provision_ids():
    ids = [record["provision_id"] for record in master_records()]
    assert len(ids) == len(set(ids))


def test_tt51_has_exactly_articles_1_and_2():
    assert article_numbers("TT_51_2024") == [1, 2]


def test_tt51_exact_outer_articles():
    test_tt51_has_exactly_articles_1_and_2()


def test_law112_has_outer_articles():
    numbers = article_numbers("LAW_112_2025")
    assert numbers
    assert numbers == list(range(1, max(numbers) + 1))


def test_nd238_has_outer_articles():
    numbers = article_numbers("ND_238_2026")
    assert numbers
    assert numbers == list(range(1, max(numbers) + 1))


def test_nd241_has_outer_articles():
    numbers = article_numbers("ND_241_2026")
    assert numbers
    assert numbers == list(range(1, max(numbers) + 1))


def test_law118_temporal_target_exists():
    assert_temporal_target("LAW_118_2025_ART_7_CL_20_PT_A", "2026-01-01")


def article_clauses(document_id: str, article: str):
    return [
        record
        for record in document_records(document_id)
        if record["provision_type"] == "clause"
        and str(record["hierarchy"]["article"]) == article
    ]


def test_law118_article1_exact_outer_clause_sequence():
    assert [
        record["hierarchy"]["clause"]
        for record in article_clauses("LAW_118_2025", "1")
    ] == list(range(1, 8))


def test_law118_article1_clause7_exists():
    clause_7 = provision_map()["LAW_118_2025_ART_1_CL_7"]
    assert clause_7["text"].startswith("7. Thay thế cụm từ")
    assert clause_7["source_spans"] == [{
        "file": "raw/laws/118-2025-qh15.pdf",
        "page_start": 5,
        "page_end": 5,
    }]


def test_law118_article1_ocr_repeated1_not_folded_into_clause6():
    clauses = {
        record["provision_id"]: record
        for record in article_clauses("LAW_118_2025", "1")
    }
    assert "Thay thế cụm từ" not in clauses["LAW_118_2025_ART_1_CL_6"]["text"]
    assert clauses["LAW_118_2025_ART_1_CL_7"]["text"].startswith("7. Thay thế")


def test_nd241_article3_quoted_target_clauses_not_outer():
    assert article_clauses("ND_241_2026", "3") == []


def test_nd241_article3_payload_preserved():
    article = provision_map()["ND_241_2026_ART_3"]
    assert "Điều 7. Điều chỉnh loại đường theo cấp quản lý" in article["text"]
    assert "5. Việc điều chuyên tài sản kết cấu hạ tầng đường bộ" in article["text"]


def test_nd241_article5_exact_outer_clause_sequence():
    assert [
        record["hierarchy"]["clause"]
        for record in article_clauses("ND_241_2026", "5")
    ] == [1, 2]


def test_nd241_article5_clause2_has_no_outer_points():
    assert not [
        record for record in document_records("ND_241_2026")
        if record["provision_type"] == "point"
        and record["parent_provision_id"] == "ND_241_2026_ART_5_CL_2"
    ]


def test_nd241_article5_target_points_not_promoted():
    records = provision_map()
    for point in ("A", "B", "C", "D"):
        assert f"ND_241_2026_ART_5_CL_2_PT_{point}" not in records


def test_nd241_article5_target_point_payload_preserved():
    clause = provision_map()["ND_241_2026_ART_5_CL_2"]
    assert all(
        heading in clause["text"]
        for heading in ("a) Đối với", "b) Đối với", "c) Đối với", "d) Đối với")
    )


def test_nd241_article5_clause2_empty_point_gold_is_enforced():
    registry = read_json(ROOT / "metadata" / "documents.json")
    per_document = {
        document["document_id"]: document_records(document["document_id"])
        for document in registry["documents"]
    }
    reviews = read_json(ROOT / "metadata" / "provision_review_required.json")
    audit = audit_amendment_corpus(
        per_document,
        reviews,
        load_amendment_structure_gold(str(ROOT)),
    )
    row = next(
        row for row in audit["point_matrix"]
        if row["document"] == "ND_241_2026"
        and row["article"] == "5"
        and row["clause"] == "2"
    )
    assert row == {
        "document": "ND_241_2026",
        "article": "5",
        "clause": "2",
        "expected": [],
        "actual": [],
        "missing": [],
        "unexpected": [],
        "status": "PASS",
    }


def test_nd241_article6_exact_outer_clause_sequence():
    assert [
        record["hierarchy"]["clause"]
        for record in article_clauses("ND_241_2026", "6")
    ] == [1, 2]


def test_nd241_article6_clause2_exists():
    clause_2 = provision_map()["ND_241_2026_ART_6_CL_2"]
    assert clause_2["text"].startswith("2. Bỗổ sung khoản 7")
    assert clause_2["source_spans"] == [{
        "file": "raw/decrees/241-ndcp.signed.pdf",
        "page_start": 9,
        "page_end": 10,
    }]


def test_nd241_article28_appendix_points_not_promoted():
    records = document_records("ND_241_2026")
    points = [
        record for record in records
        if record["provision_type"] == "point"
        and str(record["hierarchy"]["article"]) == "28"
        and record["hierarchy"]["clause"] == 4
    ]
    assert [record["hierarchy"]["point"] for record in points] == ["a", "b"]
    article = provision_map()["ND_241_2026_ART_28"]
    assert article["source_spans"] == [{
        "file": "raw/decrees/241-ndcp.signed.pdf",
        "page_start": 30,
        "page_end": 31,
    }]


def test_nd238_representative_full_replacements_have_no_outer_clauses():
    assert article_clauses("ND_238_2026", "13") == []
    assert article_clauses("ND_238_2026", "14") == []
    assert article_clauses("ND_238_2026", "15") == []


def test_law35_temporal_targets_exist():
    for provision_id in [
        "LAW_35_2024_ART_42_CL_2_PT_A",
        "LAW_35_2024_ART_42_CL_2_PT_B",
        "LAW_35_2024_ART_43",
        "LAW_35_2024_ART_50",
        "LAW_35_2024_ART_84_CL_1",
    ]:
        assert_temporal_target(provision_id, "2024-10-01")


def test_law36_temporal_target_exists():
    assert_temporal_target("LAW_36_2024_ART_10_CL_3", "2026-01-01")


def test_law36_continuation_no_duplicate_articles():
    records = document_records("LAW_36_2024")
    numbers = article_numbers("LAW_36_2024")
    assert len(numbers) == len(set(numbers))
    assert numbers == list(range(1, max(numbers) + 1))
    source_files = {
        span["file"]
        for record in records
        for span in record["source_spans"]
    }
    assert source_files == {
        "raw/laws/36-2024-qh15.pdf",
        "raw/laws/36-2024-qh15_tiep.pdf",
    }


def test_review_count_consistency():
    reviews = read_json(ROOT / "metadata" / "provision_review_required.json")
    report = read_json(ROOT / "metadata" / "provision_extraction_report.json")
    manifest = read_json(ROOT / "metadata" / "provision_dataset_manifest.json")
    severity = Counter(item["severity"] for item in reviews)
    expected = {
        "review_items_total": len(reviews),
        "review_items_info": severity["info"],
        "review_items_warning": severity["warning"],
        "review_items_error": severity["error"],
    }
    for key, value in expected.items():
        assert report["dataset_totals"][key] == value
        assert manifest["dataset_totals"][key] == value


def test_review_error_count_blocks_readiness():
    readiness = evaluate_readiness({
        "review_items_error": 1,
        "by_document_and_severity": {},
    })
    assert readiness["READY_FOR_AMENDMENT_MAPPING"] is False
    assert readiness["blockers"]


def law112_article55_clauses():
    return [
        record
        for record in document_records("LAW_112_2025")
        if record["provision_type"] == "clause"
        and str(record["hierarchy"]["article"]) == "55"
    ]


def test_law112_article55_clause8_exists():
    clauses = {record["provision_id"]: record for record in law112_article55_clauses()}
    clause_8 = clauses["LAW_112_2025_ART_55_CL_8"]
    assert clause_8["text"].startswith("8. Sửa đổi, bổ sung")
    assert "Luật Năng lượng nguyên tử" in clause_8["text"]


def test_law112_article55_outer_clause_sequence():
    assert [
        record["hierarchy"]["clause"]
        for record in law112_article55_clauses()
    ] == list(range(1, 15))


def test_law112_clause7_does_not_contain_clause8_heading():
    clauses = {record["provision_id"]: record for record in law112_article55_clauses()}
    clause_7_text = clauses["LAW_112_2025_ART_55_CL_7"]["text"]
    assert "\n8. Sửa đổi, bổ sung" not in clause_7_text
    assert "Luật Năng lượng nguyên tử" not in clause_7_text


def test_law112_article55_no_duplicate_outer_clauses():
    clause_numbers = [
        record["hierarchy"]["clause"]
        for record in law112_article55_clauses()
    ]
    assert len(clause_numbers) == len(set(clause_numbers))


def law118_article8_clauses():
    return [
        record
        for record in document_records("LAW_118_2025")
        if record["provision_type"] == "clause"
        and str(record["hierarchy"]["article"]) == "8"
    ]


def test_law118_article8_exact_outer_clause_sequence():
    assert [
        record["hierarchy"]["clause"] for record in law118_article8_clauses()
    ] == list(range(1, 11))


def test_law118_article8_quoted_clause6_not_outer_clause():
    clauses = {
        record["provision_id"]: record for record in law118_article8_clauses()
    }
    clause_6 = clauses["LAW_118_2025_ART_8_CL_6"]
    assert clause_6["text"].startswith("6. Sửa đổi, bổ sung")
    assert "Điều 39" in clause_6["text"].splitlines()[0]
    assert not clause_6["text"].startswith("6. Cơ quan quản lý đường bộ")


def test_law118_article8_genuine_clause6():
    clauses = {
        record["provision_id"]: record for record in law118_article8_clauses()
    }
    clause_6 = clauses["LAW_118_2025_ART_8_CL_6"]
    assert clause_6["text"].startswith("6. Sửa đổi, bổ sung")
    assert "Điều 39" in clause_6["text"].splitlines()[0]


def test_law118_article8_clauses_2_to_5_exist():
    ids = [record["provision_id"] for record in law118_article8_clauses()]
    for clause_number in range(2, 6):
        assert ids.count(f"LAW_118_2025_ART_8_CL_{clause_number}") == 1


def test_law118_article8_outer_clause_provenance():
    clauses = law118_article8_clauses()
    assert len(clauses) == 10
    for record in clauses:
        assert record["text"].strip()
        assert record["source_spans"]
        for span in record["source_spans"]:
            assert span["file"] == "raw/laws/118-2025-qh15.pdf"
            assert 22 <= span["page_start"] <= span["page_end"] <= 24


def test_law118_quoted_target_numbers_not_promoted():
    clause_numbers = [
        record["hierarchy"]["clause"] for record in law118_article8_clauses()
    ]
    assert clause_numbers == list(range(1, 11))
    clause_1 = provision_map()["LAW_118_2025_ART_8_CL_1"]
    clause_6 = provision_map()["LAW_118_2025_ART_8_CL_6"]
    assert "6. " in clause_1["text"]
    assert clause_6["text"].startswith("6. Sửa đổi, bổ sung")


def test_law118_article8_quoted_points_remain_payload():
    records = document_records("LAW_118_2025")
    clause_1 = next(
        record for record in records
        if record["provision_id"] == "LAW_118_2025_ART_8_CL_1"
    )
    clause_2_points = [
        record
        for record in records
        if record.get("parent_provision_id") == "LAW_118_2025_ART_8_CL_2"
    ]
    assert "6. Cơ quan quản lý đường bộ" in clause_1["text"]
    assert [record["hierarchy"]["point"] for record in clause_2_points] == ["a", "b"]
    assert all("c) Bộ Xây dựng" in record["text"] for record in clause_2_points)
