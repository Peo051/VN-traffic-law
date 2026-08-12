import pytest
from src.extraction.models import PageData, PageSource, PageExtractionMeta
from src.extraction.legal_parser import LegalParser
from src.extraction.structural_parser import StructuralParser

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


def test_missing_open_quote_does_not_promote_inner_clause_heading():
    doc_meta = {
        "document_id": "LAW_118_2025",
        "effective_from": "2026-07-01",
        "effective_to": None,
        "effective_exceptions": [],
    }
    page_22 = """
Điều 8. Sửa đổi, bổ sung một số điều của Luật Đường bộ
1. Sửa đổi, bổ sung khoản 6 Điều 2 như sau:
6. Cơ quan quản lý đường bộ là cơ quan thuộc Bộ Xây dựng;
cơ quan chuyên môn thuộc Ủy ban nhân dân cấp tỉnh.”.
2. Sửa đổi, bổ sung một số điểm, khoản của Điều 5 như sau:
a) Sửa đổi, bổ sung điểm c khoản 1 như sau:
“c) Bộ Xây dựng tổ chức lập quy hoạch mạng lưới đường bộ.”;
b) Sửa đổi, bổ sung điểm c khoản 2 như sau:
“c) Bộ Xây dựng tổ chức lập quy hoạch kết cấu hạ tầng đường bộ.”
3. Sửa đổi, bổ sung Điều 8 như sau:
“Điều 8. Phân loại đường bộ theo cấp quản lý
1. Đường bộ theo cấp quản lý bao gồm các loại đường sau đây:
a) Quốc lộ;
b) Đường tỉnh;
6. Chính phủ quy định chi tiết Điều này.”.
4. Sửa đổi, bổ sung khoản 3 Điều 27 như sau:
“3. Trách nhiệm công bố tải trọng được quy định như sau:”
5. Sửa đổi, bổ sung khoản 1 Điều 29 như sau:
“1. Đường bộ được thẩm tra về an toàn giao thông.”.
"""
    page_24 = """
6. Sửa đổi, bổ sung điểm a và điểm b khoản 1 Điều 39 như sau:
“a) Bến xe được xây dựng tại các khu vực cần thiết;
b) Bãi đỗ xe được xây dựng phù hợp với nhu cầu.”.
7. Sửa đổi, bổ sung khoản 3 Điều 78 như sau:
“3. Người thuê phương tiện để tự lái.”.
§. Thay thế cụm từ “Bộ Giao thông vận tải” bằng cụm từ “Bộ Xây dựng”.
9. Bỏ một số cụm từ tại một số khoản, điều như sau:
a) Bỏ cụm từ tại khoản 3 Điều 10;
b) Bỏ cụm từ tại khoản 1 Điều 12.
10. Bãi bỏ khoản 4 Điều 10, Điều 83.
"""
    pages = [
        PageData(
            document_id="LAW_118_2025",
            logical_page=22,
            source=PageSource(file="raw/laws/118-2025-qh15.pdf", source_page=22, sequence=1),
            extraction=PageExtractionMeta(method="ocr_fallback"),
            raw_text=page_22,
            normalized_text=page_22.strip(),
        ),
        PageData(
            document_id="LAW_118_2025",
            logical_page=24,
            source=PageSource(file="raw/laws/118-2025-qh15.pdf", source_page=24, sequence=1),
            extraction=PageExtractionMeta(method="ocr_fallback"),
            raw_text=page_24,
            normalized_text=page_24.strip(),
        ),
    ]

    provisions, reviews = LegalParser(doc_meta).parse_pages(pages)
    clauses = [
        provision
        for provision in provisions
        if provision.provision_type == "clause"
        and provision.hierarchy.article == "8"
    ]
    clause_map = {provision.hierarchy.clause: provision for provision in clauses}
    assert [provision.hierarchy.clause for provision in clauses] == list(range(1, 11))
    assert "6. Cơ quan quản lý đường bộ" in clause_map[1].text
    assert clause_map[6].text.startswith("6. Sửa đổi, bổ sung")
    assert "Điều 39" in clause_map[6].text.splitlines()[0]
    assert {
        provision.hierarchy.point
        for provision in provisions
        if provision.parent_provision_id == "LAW_118_2025_ART_8_CL_2"
    } == {"a", "b"}
    assert any(
        item.issue_type == "quoted_clause_heading_ignored"
        and item.context.startswith("6. Cơ quan quản lý đường bộ")
        for item in reviews
    )
    assert sum(
        item.issue_type == "quoted_point_heading_ignored" for item in reviews
    ) >= 2


def test_ocr_prefixed_expected_amendment_clause_is_recovered():
    doc_meta = {
        "document_id": "LAW_118_2025",
        "effective_from": "2026-07-01",
        "effective_to": None,
        "effective_exceptions": [],
    }
    text = """
Điều 6. Sửa đổi, bổ sung một số điều của Luật có liên quan
1. Sửa đổi khoản 3 Điều 30 như sau:
“3. Nội dung thay thế.”.
„2. Thay thế từ “thị trấn” bằng từ “đặc khu”.
3. Bỏ một cụm từ tại khoản 2 Điều 14.
"""
    page = PageData(
        document_id="LAW_118_2025",
        logical_page=16,
        source=PageSource(file="raw/laws/118-2025-qh15.pdf", source_page=16, sequence=1),
        extraction=PageExtractionMeta(method="ocr_fallback"),
        raw_text=text,
        normalized_text=text.strip(),
    )
    provisions, _ = LegalParser(doc_meta).parse_pages([page])
    assert [
        provision.hierarchy.clause
        for provision in provisions
        if provision.provision_type == "clause"
    ] == [1, 2, 3]


def test_ascii_quote_payload_survives_stray_leading_quote_across_page():
    doc_meta = {
        "document_id": "ND_241_2026",
        "effective_from": "2026-07-01",
        "effective_to": None,
        "effective_exceptions": [],
    }
    page_23 = """
Điều 19. Sửa đổi, bổ sung Điều 46
"Điều 46. Lập dự án đầu tư mở rộng, nâng cấp đường cao tốc
1. Cơ quan ký kết hợp đồng thỏa thuận với nhà đầu tư hiện hữu.
2. Trường hợp các bên thống nhất thì đơn vị chuẩn bị dự án lập báo cáo.
3. Việc lập, thẩm định báo cáo thực hiện theo pháp luật về đầu tư theo phương thức đối
"tác công tư.
"""
    page_24 = """
4. Trường hợp nhà đầu tư hiện hữu tham gia thực hiện dự án mở rộng.
5. Nhà đầu tư hiện hữu và nhà đầu tư mở rộng có trách nhiệm phối hợp.
6. Trường hợp cơ quan ký kết hợp đồng không thỏa thuận được với nhà đầu tư hiện hữu.".
Điều 20. Sửa đổi, bổ sung Điều 47
"Điều 47. Điều chỉnh dự án để mở rộng, nâng cấp đường cao tốc".
"""
    pages = [
        PageData(
            document_id="ND_241_2026",
            logical_page=23,
            source=PageSource(file="raw/decrees/241-ndcp.signed.pdf", source_page=23, sequence=1),
            extraction=PageExtractionMeta(method="ocr_fallback"),
            raw_text=page_23,
            normalized_text=page_23.strip(),
        ),
        PageData(
            document_id="ND_241_2026",
            logical_page=24,
            source=PageSource(file="raw/decrees/241-ndcp.signed.pdf", source_page=24, sequence=1),
            extraction=PageExtractionMeta(method="ocr_fallback"),
            raw_text=page_24,
            normalized_text=page_24.strip(),
        ),
    ]
    provisions, reviews = LegalParser(doc_meta).parse_pages(pages)
    assert not any(
        provision.provision_type == "clause"
        and provision.hierarchy.article == "19"
        for provision in provisions
    )
    article_19 = next(
        provision
        for provision in provisions
        if provision.provision_id == "ND_241_2026_ART_19"
    )
    assert "4. Trường hợp nhà đầu tư hiện hữu" in article_19.text
    assert sum(
        item.issue_type == "quoted_clause_heading_ignored" for item in reviews
    ) >= 6


def test_unquoted_full_clause_payload_points_are_not_promoted():
    doc_meta = {
        "document_id": "ND_241_2026",
        "effective_from": "2026-07-01",
        "effective_to": None,
        "effective_exceptions": [],
    }
    text = """
Điều 5. Sửa đổi, bổ sung Điều 10
2. Bổ sung khoản 7 vào sau khoản 6 như sau:
7. Target clause text
a) target point A
b) target point B
c) target point C
"""
    page = PageData(
        document_id="ND_241_2026",
        logical_page=9,
        source=PageSource(file="test.pdf", source_page=9, sequence=1),
        extraction=PageExtractionMeta(method="ocr_fallback"),
        raw_text=text,
        normalized_text=text.strip(),
    )

    provisions, reviews = LegalParser(doc_meta).parse_pages([page])
    clause = next(
        provision for provision in provisions
        if provision.provision_id == "ND_241_2026_ART_5_CL_2"
    )
    assert not any(provision.provision_type == "point" for provision in provisions)
    assert all(value in clause.text for value in (
        "a) target point A", "b) target point B", "c) target point C"
    ))
    payload_reviews = [
        item for item in reviews
        if item.issue_type == "payload_point_heading_ignored"
    ]
    assert len(payload_reviews) == 3
    assert all(item.recovery["outer_clause"] == 2 for item in payload_reviews)


def test_genuine_outer_amendment_points_are_retained():
    doc_meta = {
        "document_id": "ND_241_2026",
        "effective_from": "2026-07-01",
        "effective_to": None,
        "effective_exceptions": [],
    }
    text = """
Điều 2. Sửa đổi, bổ sung Điều 9
2. Sửa đổi một số điểm như sau:
a) Thay cụm từ cũ bằng cụm từ mới;
b) Bỏ cụm từ không còn phù hợp.
"""
    page = PageData(
        document_id="ND_241_2026",
        logical_page=2,
        source=PageSource(file="test.pdf", source_page=2, sequence=1),
        extraction=PageExtractionMeta(method="native_text"),
        raw_text=text,
        normalized_text=text.strip(),
    )

    provisions, _ = LegalParser(doc_meta).parse_pages([page])
    assert [
        provision.hierarchy.point for provision in provisions
        if provision.provision_type == "point"
    ] == ["a", "b"]


def test_punctuation_prefixed_expected_outer_clause_is_recovered():
    doc_meta = {
        "document_id": "ND_241_2026",
        "effective_from": "2026-07-01",
        "effective_to": None,
        "effective_exceptions": [],
    }
    text = """
Điều 25. Bổ sung, thay thế, bãi bỏ một số quy định
._ 1. Thay thế cụm từ “Bộ Giao thông vận tải” bằng cụm từ “Bộ Xây dựng”.
2. Thay thế cụm từ “Bộ Kế hoạch và Đầu tư” bằng cụm từ “Bộ Tài chính”.
"""
    page = PageData(
        document_id="ND_241_2026",
        logical_page=28,
        source=PageSource(file="raw/decrees/241-ndcp.signed.pdf", source_page=28, sequence=1),
        extraction=PageExtractionMeta(method="ocr_fallback"),
        raw_text=text,
        normalized_text=text.strip(),
    )
    provisions, _ = LegalParser(doc_meta).parse_pages([page])
    assert [
        provision.hierarchy.clause
        for provision in provisions
        if provision.provision_type == "clause"
    ] == [1, 2]


def test_amendment_heading_does_not_confuse_bo_with_bo_ministry():
    assert StructuralParser.looks_like_amendment_heading(
        "Bỏ cụm từ tại khoản 1 Điều 12"
    )
    assert not StructuralParser.looks_like_amendment_heading(
        "Bộ Xây dựng tổ chức lập quy hoạch"
    )
