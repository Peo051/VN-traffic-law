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
