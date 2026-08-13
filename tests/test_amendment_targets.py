import json
from pathlib import Path

from src.extraction.amendment_targets import (
    audit_target_structure,
    build_target_reference_inventory,
    evaluate_target_reference,
    load_target_structure_gold,
    summarize_target_references,
)
from src.extraction.legal_parser import LegalParser
from src.extraction.models import PageData, PageExtractionMeta, PageSource


ROOT = Path(__file__).resolve().parents[1]


def _read_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def _nd168_clause3_points():
    records = _read_jsonl(ROOT / "normalized" / "documents" / "ND_168_2024.jsonl")
    return [
        record for record in records
        if record.get("parent_provision_id") == "ND_168_2024_ART_3_CL_3"
    ]


def _synthetic_page(page: int, text: str) -> PageData:
    return PageData(
        document_id="TEST_DOC",
        logical_page=page,
        source=PageSource(file="test.pdf", source_page=page, sequence=1),
        extraction=PageExtractionMeta(method="native_text"),
        raw_text=text,
        normalized_text=text.strip(),
    )


def test_nd168_article3_clause3_point_l_exists():
    ids = {record["provision_id"] for record in _nd168_clause3_points()}
    assert "ND_168_2024_ART_3_CL_3_PT_L" in ids


def test_nd168_article3_clause3_point_l_not_merged_into_k():
    point_map = {record["hierarchy"]["point"]: record for record in _nd168_clause3_points()}
    assert "Buộc tháo dỡ thiết bị âm thanh" in point_map["k"]["text"]
    assert "Buộc cung cấp, cập nhật, truyền dẫn" not in point_map["k"]["text"]
    assert "Buộc cung cấp, cập nhật, truyền dẫn" in point_map["l"]["text"]
    assert "Buộc điều chỉnh lại chỉ số" in point_map["m"]["text"]
    assert point_map["l"]["source_spans"] == [{
        "file": "raw/decrees/168-nd-cp.signed.pdf",
        "page_start": 3,
        "page_end": 3,
    }]
    assert point_map["m"]["source_spans"][0]["page_start"] == 4


def test_nd168_article3_clause3_exact_point_sequence():
    assert [record["hierarchy"]["point"] for record in _nd168_clause3_points()] == [
        "a", "b", "c", "d", "đ", "e", "g", "h", "i", "k", "l",
        "m", "n", "o", "p", "q", "r", "s", "t",
    ]


def test_vietnamese_i_k_l_m_point_sequence():
    page = _synthetic_page(1, """
Điều 1. Kiểm tra
1. Danh sách:
i) Nội dung i;
k) Nội dung k;
l) Nội dung l;
m) Nội dung m.
""")
    provisions, _ = LegalParser({
        "document_id": "TEST_DOC",
        "effective_from": "2025-01-01",
        "effective_to": None,
        "effective_exceptions": [],
    }).parse_pages([page])
    assert [
        provision.hierarchy.point for provision in provisions
        if provision.provision_type == "point"
    ] == ["i", "k", "l", "m"]


def test_point_sequence_continues_across_physical_page_boundary():
    pages = [
        _synthetic_page(1, """
Điều 1. Kiểm tra
1. Danh sách:
k) Nội dung k kết thúc tại trang một;
"""),
        _synthetic_page(2, """
l) Nội dung l bắt đầu tại trang hai;
m) Nội dung m.
"""),
    ]
    provisions, _ = LegalParser({
        "document_id": "TEST_DOC",
        "effective_from": "2025-01-01",
        "effective_to": None,
        "effective_exceptions": [],
    }).parse_pages(pages)
    points = [
        provision for provision in provisions if provision.provision_type == "point"
    ]
    assert [point.hierarchy.point for point in points] == ["k", "l", "m"]
    assert points[0].source_spans[0].page_start == 1
    assert points[1].source_spans[0].page_start == 2


def test_modify_missing_target_is_an_error():
    row = evaluate_target_reference({
        "expected_preexisting": True,
        "canonical_target_id": "DOC_ART_1_CL_1",
        "target_surface": "canonical",
    }, set())
    assert row["verification_status"] == "ERROR"


def test_replace_existing_target_passes():
    target_id = "DOC_ART_1_CL_1"
    row = evaluate_target_reference({
        "expected_preexisting": True,
        "canonical_target_id": target_id,
        "target_surface": "canonical",
    }, {target_id})
    assert row["verification_status"] == "PASS"


def test_add_new_target_absent_passes():
    row = evaluate_target_reference({
        "expected_preexisting": False,
        "canonical_target_id": "DOC_ART_1_CL_1A",
        "target_surface": "canonical",
    }, set())
    assert row["verification_status"] == "PASS"


def test_add_new_target_already_existing_is_an_error():
    target_id = "DOC_ART_1_CL_1A"
    row = evaluate_target_reference({
        "expected_preexisting": False,
        "canonical_target_id": target_id,
        "target_surface": "canonical",
    }, {target_id})
    assert row["verification_status"] == "ERROR"


def test_uncertain_preexistence_requires_review():
    row = evaluate_target_reference({
        "expected_preexisting": "uncertain",
        "canonical_target_id": "DOC_ART_1",
        "target_surface": "canonical",
    }, set())
    assert row["verification_status"] == "REVIEW"


def test_committed_target_gold_and_reference_inventory_pass():
    sources = {
        document_id: _read_jsonl(
            ROOT / "normalized" / "documents" / f"{document_id}.jsonl"
        )
        for document_id in ("ND_238_2026", "ND_241_2026")
    }
    targets = {
        document_id: _read_jsonl(
            ROOT / "normalized" / "documents" / f"{document_id}.jsonl"
        )
        for document_id in ("ND_168_2024", "ND_165_2024")
    }
    structure = audit_target_structure(targets, load_target_structure_gold(str(ROOT)))
    references = build_target_reference_inventory(sources, targets)
    summary = summarize_target_references(references)
    assert structure["target_structural_gold_failed"] == 0
    assert summary["existing_missing"] == 0
    assert summary["new_unexpectedly_existing"] == 0
    assert summary["errors"] == 0
    assert summary["uncertain"] == 0


def test_signed_reference_override_uses_nd238_page_6_labels_c_and_d():
    sources = {
        "ND_238_2026": _read_jsonl(
            ROOT / "normalized" / "documents" / "ND_238_2026.jsonl"
        ),
        "ND_241_2026": [],
    }
    targets = {
        "ND_168_2024": _read_jsonl(
            ROOT / "normalized" / "documents" / "ND_168_2024.jsonl"
        ),
        "ND_165_2024": [],
    }
    references = [
        row for row in build_target_reference_inventory(sources, targets)
        if row["source_provision_id"] == "ND_238_2026_ART_9_CL_3"
    ]
    assert [row["target_scope"]["point"] for row in references] == ["c", "d"]
    assert all(row["reference_verification"] == "signed_pdf_page_6" for row in references)
