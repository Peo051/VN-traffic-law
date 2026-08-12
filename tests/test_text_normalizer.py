import pytest
from src.extraction.text_normalizer import TextNormalizer

def test_text_normalizer_nfc_and_whitespace():
    normalizer = TextNormalizer()
    raw = "Điều  10.   Quy tắc   chung  \r\n\r\n1. Người  tham gia giao thông...  "
    norm = normalizer.normalize(raw)

    assert "  " not in norm
    assert "\r" not in norm
    assert "Điều 10. Quy tắc chung" in norm

def test_text_normalizer_qcvn_artifacts():
    normalizer = TextNormalizer()
    raw = "Đi ều 1. Quychuẩn kỹ thuật báohiệu đường bộ."
    norm = normalizer.normalize(raw)

    assert "Điều 1." in norm
    assert "Quy chuẩn" in norm
    assert "báo hiệu" in norm

def test_header_footer_stripping():
    normalizer = TextNormalizer()
    p1 = "CÔNG BÁO/Số 100\nĐiều 1. Phạm vi điều chỉnh\n1. Luật này quy định..."
    p2 = "CÔNG BÁO/Số 100\nĐiều 2. Đối tượng áp dụng\n1. Cơ quan..."
    p3 = "CÔNG BÁO/Số 100\nĐiều 3. Giải thích từ ngữ\n1. Đường bộ..."

    cleaned = normalizer.strip_headers_footers([p1, p2, p3])
    assert "CÔNG BÁO/Số 100" not in cleaned[0]
    assert "Điều 1. Phạm vi điều chỉnh" in cleaned[0]
