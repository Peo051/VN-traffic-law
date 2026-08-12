import pytest
from src.extraction.models import PageData, PageSource, PageExtractionMeta
from src.extraction.legal_parser import LegalParser

def test_legal_parser_article_clause_point():
    doc_meta = {
        "document_id": "LAW_35_2024",
        "effective_from": "2025-01-01",
        "effective_to": None,
        "effective_exceptions": [
            {
                "effective_from": "2024-10-01",
                "effective_to": None,
                "targets": [
                    { "article": 42, "clause": 2, "points": ["a", "b"] },
                    { "article": 43 }
                ],
                "basis": { "article": 85, "clause": 2 }
            }
        ]
    }

    sample_text = """
CHƯƠNG II
QUẢN LÝ ĐƯỜNG BỘ

Điều 42. Quy định bảo trì
1. Việc bảo trì đường bộ thực hiện theo quy trình.
2. Công tác sửa chữa bao gồm:
a) Sửa chữa định kỳ;
b) Sửa chữa đột xuất;
c) Sửa chữa thường xuyên.

Điều 43. Quản lý hành lang an toàn
1. Tổ chức quản lý hành lang an toàn đường bộ.
"""

    pdata = PageData(
        document_id="LAW_35_2024",
        logical_page=1,
        source=PageSource(file="raw/laws/35-2024-qh15.pdf", source_page=1, sequence=1),
        extraction=PageExtractionMeta(method="native_text"),
        raw_text=sample_text,
        normalized_text=sample_text.strip()
    )

    parser = LegalParser(doc_meta)
    provisions, reviews = parser.parse_pages([pdata])

    prov_map = {p.provision_id: p for p in provisions}

    # Verify Article 42
    assert "LAW_35_2024_ART_42" in prov_map
    art_42 = prov_map["LAW_35_2024_ART_42"]
    assert art_42.title == "Quy định bảo trì"
    assert art_42.temporal.effective_from == "2025-01-01"

    # Verify Clause 2 of Article 42
    assert "LAW_35_2024_ART_42_CL_2" in prov_map
    cl_2 = prov_map["LAW_35_2024_ART_42_CL_2"]
    assert cl_2.parent_provision_id == "LAW_35_2024_ART_42"
    assert cl_2.temporal.effective_from == "2024-10-01"
    assert cl_2.temporal.source == "document_effective_exception"

    # Verify Point a & Point c
    assert "LAW_35_2024_ART_42_CL_2_PT_A" in prov_map
    pt_a = prov_map["LAW_35_2024_ART_42_CL_2_PT_A"]
    assert pt_a.temporal.effective_from == "2024-10-01"

    assert "LAW_35_2024_ART_42_CL_2_PT_C" in prov_map
    pt_c = prov_map["LAW_35_2024_ART_42_CL_2_PT_C"]
    assert pt_c.temporal.effective_from == "2025-01-01"

def test_vietnamese_point_dd_canonical_id():
    doc_meta = {
        "document_id": "TEST_DOC",
        "effective_from": "2025-01-01",
        "effective_to": None,
        "effective_exceptions": []
    }

    sample_text = """
Điều 1. Phạm vi
1. Các hành vi:
d) Hành vi d;
đ) Hành vi đ;
e) Hành vi e.
"""
    pdata = PageData(
        document_id="TEST_DOC",
        logical_page=1,
        source=PageSource(file="test.pdf", source_page=1, sequence=1),
        extraction=PageExtractionMeta(method="native_text"),
        raw_text=sample_text,
        normalized_text=sample_text.strip()
    )

    parser = LegalParser(doc_meta)
    provisions, _ = parser.parse_pages([pdata])
    prov_map = {p.provision_id: p for p in provisions}

    assert "TEST_DOC_ART_1_CL_1_PT_D" in prov_map
    assert "TEST_DOC_ART_1_CL_1_PT_DD" in prov_map
    assert "TEST_DOC_ART_1_CL_1_PT_E" in prov_map


def test_quoted_amendment_article_is_not_canonical():
    doc_meta = {
        "document_id": "ND_238_2026",
        "effective_from": "2026-08-15",
        "effective_to": None,
        "effective_exceptions": [],
    }
    sample_text = """
Điều 1. Sửa đổi Điều 42
1. Sửa đổi như sau:
"Điều 42. Thẩm quyền xử phạt
1. Nội dung thay thế.";
Điều 2. Điều khoản thi hành
1. Nghị định này có hiệu lực.
"""
    page = PageData(
        document_id="ND_238_2026",
        logical_page=1,
        source=PageSource(file="test.pdf", source_page=1, sequence=1),
        extraction=PageExtractionMeta(method="native_text"),
        raw_text=sample_text,
        normalized_text=sample_text.strip(),
    )
    provisions, _ = LegalParser(doc_meta).parse_pages([page])
    article_ids = {
        provision.provision_id
        for provision in provisions
        if provision.provision_type == "article"
    }
    assert article_ids == {"ND_238_2026_ART_1", "ND_238_2026_ART_2"}


def test_ocr_clause_heading_recovery_across_pages():
    doc_meta = {
        "document_id": "LAW_112_2025",
        "effective_from": "2026-03-01",
        "effective_to": None,
        "effective_exceptions": [],
    }
    page_36_text = """
Điều 55. Sửa đổi, bổ sung, bãi bỏ một số điều, khoản của các luật có liên quan đến quy hoạch
6. Sửa đổi, bổ sung một số điều của Luật Bưu chính số 49/2010/QH12 như sau:
a) Thay thế cụm từ theo quy định;
b) Bãi bỏ khoản 11 Điều 44.
"""
    page_37_text = """
7. Sửa đổi, bổ sung một số điều của Luật Xuất bản số 19/2012/QH13 như sau:
a) Bãi bỏ một cụm từ tại điểm a khoản 1 Điều 6;
b) Bãi bỏ một cụm từ tại khoản 1 Điều 7;
c) Bãi bỏ điểm d khoản 1 Điều 32.
§. Sửa đổi, bổ sung một số điều của Luật Năng lượng nguyên tử số 94/2025/QH15 như sau:
a) Sửa đổi, bổ sung tên Điều 10 như sau:
“Điều 10. Chiến lược phát triển, ứng dụng năng lượng nguyên tử vì mục đích hòa bình”;
b) Thay thế một cụm từ tại khoản 4 Điều 23;
c) Sửa đổi, bổ sung khoản 5 Điều 23;
d) Bãi bỏ khoản 2 Điều 10;
đ) Thay thế một cụm từ tại điểm a khoản 3 Điều 43.
9. Thay thế một cụm từ tại điểm c khoản 1 Điều 5 của Luật Khám bệnh, chữa bệnh.
"""
    pages = [
        PageData(
            document_id="LAW_112_2025",
            logical_page=36,
            source=PageSource(file="raw/laws/112-2025-qh15.pdf", source_page=36, sequence=1),
            extraction=PageExtractionMeta(method="ocr_fallback"),
            raw_text=page_36_text,
            normalized_text=page_36_text.strip(),
        ),
        PageData(
            document_id="LAW_112_2025",
            logical_page=37,
            source=PageSource(file="raw/laws/112-2025-qh15.pdf", source_page=37, sequence=1),
            extraction=PageExtractionMeta(method="ocr_fallback"),
            raw_text=page_37_text,
            normalized_text=page_37_text.strip(),
        ),
    ]

    provisions, reviews = LegalParser(doc_meta).parse_pages(pages)
    provision_map = {provision.provision_id: provision for provision in provisions}

    clause_7 = provision_map["LAW_112_2025_ART_55_CL_7"]
    clause_8 = provision_map["LAW_112_2025_ART_55_CL_8"]
    assert "Luật Năng lượng nguyên tử" not in clause_7.text
    assert clause_8.text.startswith("8. Sửa đổi, bổ sung")
    assert "Luật Năng lượng nguyên tử" in clause_8.text
    assert {
        provision.hierarchy.point
        for provision in provisions
        if provision.parent_provision_id == clause_8.provision_id
    } == {"a", "b", "c", "d", "đ"}
    assert any(
        item.issue_type == "ocr_clause_heading_recovered"
        and item.parser_decision == "normalized_to_clause_8"
        for item in reviews
    )
