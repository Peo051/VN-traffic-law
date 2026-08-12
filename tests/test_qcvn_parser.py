import pytest
from src.extraction.models import PageData, PageSource, PageExtractionMeta
from src.extraction.qcvn_parser import QCVNParser

def test_qcvn_parser_structure():
    doc_meta = {
        "document_id": "QCVN_41_2024_BGTVT",
        "effective_from": "2025-01-01",
        "effective_to": None
    }

    sample_text = """
CHƯƠNG I
QUY ĐỊNH CHUNG

Điều 1. Phạm vi điều chỉnh
Quy chuẩn này quy định về báo hiệu đường bộ.

PHỤ LỤC A
BIỂN BÁO CẤM
1. Ý nghĩa biển báo cấm...
"""

    pdata = PageData(
        document_id="QCVN_41_2024_BGTVT",
        logical_page=1,
        source=PageSource(file="raw/circulars/51-bgtvt-kem.pdf", source_page=1, sequence=1),
        extraction=PageExtractionMeta(method="native_text"),
        raw_text=sample_text,
        normalized_text=sample_text.strip()
    )

    parser = QCVNParser(doc_meta)
    provisions, reviews = parser.parse_pages([pdata])

    prov_map = {p.provision_id: p for p in provisions}

    assert "QCVN_41_2024_BGTVT_ARTICLE_1" in prov_map
    assert "QCVN_41_2024_BGTVT_APPENDIX_A" in prov_map
