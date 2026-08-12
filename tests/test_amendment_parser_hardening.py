from src.extraction.legal_parser import LegalParser
from src.extraction.models import PageData, PageExtractionMeta, PageSource


def _parse_structural_fixture(text, document_id="LAW_118_2025"):
    doc_meta = {
        "document_id": document_id,
        "effective_from": "2026-07-01",
        "effective_to": None,
        "effective_exceptions": [],
    }
    page = PageData(
        document_id=document_id,
        logical_page=1,
        source=PageSource(file="fixture.pdf", source_page=1, sequence=1),
        extraction=PageExtractionMeta(method="ocr_fallback"),
        raw_text=text,
        normalized_text=text.strip(),
    )
    return LegalParser(doc_meta).parse_pages([page])


def _outer_clause_numbers(provisions):
    return [
        provision.hierarchy.clause
        for provision in provisions
        if provision.provision_type == "clause"
    ]


def test_generic_lost_quote_payload_not_promoted():
    text = """
Điều 1. Sửa đổi các quy định
1. Sửa đổi khoản 1 Điều 5 như sau:
6. Người thực hiện phải tuân theo quy định.
2. Bổ sung khoản 2 Điều 5.
"""
    provisions, reviews = _parse_structural_fixture(text)
    assert _outer_clause_numbers(provisions) == [1, 2]
    clause_1 = next(
        provision for provision in provisions
        if provision.provision_id == "LAW_118_2025_ART_1_CL_1"
    )
    assert "6. Người thực hiện" in clause_1.text
    assert any(item.issue_type == "payload_boundary_inferred" for item in reviews)


def test_generic_ocr_repeated1_recovers_next_outer_clause():
    text = """
Điều 1. Sửa đổi các quy định
1. Sửa đổi Điều 1.
2. Bổ sung Điều 2.
3. Bãi bỏ Điều 3.
4. Thay thế cụm từ tại Điều 4.
5. Bỏ cụm từ tại Điều 5.
6. Đổi tên Điều 6.
1. Thay thế cụm từ tại Điều 7.
"""
    provisions, reviews = _parse_structural_fixture(text)
    assert _outer_clause_numbers(provisions) == list(range(1, 8))
    recovery = next(
        item for item in reviews
        if item.issue_type == "ocr_outer_clause_number_recovered"
    )
    assert recovery.severity == "info"
    assert recovery.recovery["event"] == "ocr_outer_clause_number_recovered"
    assert recovery.recovery["raw_heading"].startswith("1. Thay thế")
    assert recovery.recovery["canonical_heading"].startswith("7. Thay thế")


def test_generic_ocr_repeated1_not_recovered_inside_payload():
    text = """
Điều 1. Sửa đổi các quy định
1. Sửa đổi Điều 1.
2. Bổ sung Điều 2.
3. Bãi bỏ Điều 3.
4. Thay thế cụm từ tại Điều 4.
5. Bỏ cụm từ tại Điều 5.
6. Sửa đổi khoản 1 Điều 6 như sau:
1. Người thực hiện phải tuân theo quy định.
"""
    provisions, reviews = _parse_structural_fixture(text)
    assert _outer_clause_numbers(provisions) == list(range(1, 7))
    assert not any(
        item.issue_type == "ocr_outer_clause_number_recovered" for item in reviews
    )


def test_nd241_outer_operation_closes_payload_state():
    text = """
Điều 6. Sửa đổi các quy định
1. Sửa đổi khoản 1 Điều 5 như sau:
7. Nội dung điều khoản mục tiêu.
2. Bổ sung khoản 2 Điều 5.
"""
    provisions, reviews = _parse_structural_fixture(text, "ND_241_2026")
    assert _outer_clause_numbers(provisions) == [1, 2]
    assert any(
        item.issue_type == "payload_to_outer_transition_recovered"
        and item.parser_decision == "resumed_outer_clause_2"
        for item in reviews
    )


def test_full_article_restatement_without_quote_keeps_nested_clauses_as_payload():
    text = """
Điều 3. Sửa đổi, bổ sung Điều 7
Điều 7. Nội dung thay thế
1. Nội dung mục tiêu thứ nhất.
2. Nội dung mục tiêu thứ hai.
"""
    provisions, reviews = _parse_structural_fixture(text, "ND_241_2026")
    assert _outer_clause_numbers(provisions) == []
    article = next(
        provision for provision in provisions
        if provision.provision_id == "ND_241_2026_ART_3"
    )
    assert "1. Nội dung mục tiêu thứ nhất" in article.text
    assert any(item.issue_type == "payload_boundary_inferred" for item in reviews)


def test_signature_footer_terminates_canonical_body_before_appendix():
    text = """
Điều 1. Điều khoản chuyển tiếp
1. Nội dung thứ nhất.
Nơi nhận: TM. CHÍNH PHỦ
PHỤ LỤC I
2. Nội dung mẫu không phải khoản của điều.
a) Nội dung mẫu.
"""
    provisions, _ = _parse_structural_fixture(text, "ND_241_2026")
    assert _outer_clause_numbers(provisions) == [1]
    assert not any(provision.provision_type == "point" for provision in provisions)
