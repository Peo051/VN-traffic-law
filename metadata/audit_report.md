# Audit Report - Document Registry v1.1 (Final Corrective Audit)

Báo cáo này ghi nhận toàn bộ các điều chỉnh metadata, sửa lỗi căn cứ pháp lý và cập nhật URL nguồn chính thức cho **Vietnam Traffic Legal Dataset (v1.1)**.

Registry vẫn dùng schema `1.1`; thay đổi dưới đây là **corrective data revision** có lịch sử kiểm toán, không phải thay đổi schema.

---

## 1. Danh sách các hiệu chỉnh Metadata (Metadata Corrections)

| document_id | field | Giá trị cũ | Giá trị mới | Lý do & Căn cứ xác thực | Phương pháp verify |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `LAW_118_2025` | `effective_exceptions.basis` | `article: 10` | `article: 11, clause: 2` | Đã xác thực từ trang 28 chính văn PDF `118-2025-qh15.pdf`: Khoản 2 Điều 11 (Điều khoản thi hành) quy định điểm a khoản 20 Điều 7 có hiệu lực từ 2026-01-01. | `pdf_text_audit` |
| `LAW_35_2024` | `effective_exceptions.targets` | Single target `85.2` | `targets[]` array (42.2a, 42.2b, 43, 50, 84.1) | Khoản 2 Điều 85 là LEGAL BASIS quy định các target provisions có hiệu lực từ 2024-10-01. | `pdf_text_audit` |
| `LAW_112_2025` | `corpus_inclusion` | N/A | Bổ sung record `LAW_112_2025` | Tải file đính kèm chính thức `112-qh15-2025.signed.pdf` từ Cổng TTĐT Chính phủ (docid 216547) vào `raw/laws/112-2025-qh15.pdf`; việc đưa văn bản vào corpus không tự tạo quan hệ sửa đổi. | `official_attachment_audit` |
| `LAW_112_2025` | `relationships.amends`, `legal_relations` | Direct edge tới `LAW_35_2024` | Không có direct edge tới `LAW_35_2024` | Điều 55 của chính văn ký số Luật 112 sửa đổi 14 luật khác và không có Luật Đường bộ 35/2024; VBHN 49/VBHN-VPQH chỉ liệt kê Luật 118/2025 là luật sửa đổi trực tiếp. | `signed_source_cross_audit` |
| `LAW_35_2024` | `relationships.amended_by`, `legal_relations` | `LAW_112_2025`, `LAW_118_2025` | Chỉ `LAW_118_2025` | Loại bỏ quan hệ đối ứng không được chính văn Luật 112 và văn bản hợp nhất Luật Đường bộ hỗ trợ. | `signed_source_cross_audit` |
| `LAW_118_2025` | `document_page_url` | `docid=213500` | `https://vanban.chinhphu.vn/?pageid=27160&docid=216534` | Cập nhật URL chính thức sau khi đối soát tiêu đề trang web khớp 100% với số hiệu `118/2025/QH15`. | `official_document_page_audit` |
| `ND_238_2026` | `document_page_url` | `docid=214120` | `https://vanban.chinhphu.vn/?pageid=27160&docid=218613` | Cập nhật URL chính thức sau khi đối soát tiêu đề trang web khớp 100% với số hiệu `238/2026/NĐ-CP`. | `official_document_page_audit` |
| `ND_241_2026` | `document_page_url` | `docid=214125` | `https://vanban.chinhphu.vn/?pageid=27160&docid=218631` | Cập nhật URL chính thức sau khi đối soát tiêu đề trang web khớp 100% với số hiệu `241/2026/NĐ-CP`. | `official_document_page_audit` |

---

## 2. Thống kê Kiểm định

- **Số lượng văn bản**: 11
- **Số mục review thủ công (`review_required.json`)**: 4
- **Tỷ lệ xác thực mã băm SHA-256**: 100% (13 physical files)

---

## 3. Source conflict: `LAW_112_2025` / `LAW_118_2025` / `LAW_35_2024`

- Chính văn ký số `LAW_112_2025`, Điều 55, trang 34-39 không có điều khoản sửa đổi trực tiếp `LAW_35_2024`.
- Phần dẫn nhập của chính văn ký số `LAW_118_2025`, trang 1 có phát biểu rằng Luật Đường bộ số 35/2024/QH15 đã được sửa đổi, bổ sung theo Luật số 112/2025/QH15.
- Văn bản hợp nhất số 49/VBHN-VPQH, trang 1 chỉ liệt kê Luật số 118/2025/QH15 là luật sửa đổi trực tiếp Luật Đường bộ; chú thích của văn bản hợp nhất vẫn bảo tồn nguyên văn phát biểu mâu thuẫn trong phần dẫn nhập Luật 118.

Quyết định canonical: `no_direct_amendment_edge`. Xung đột nguồn được giữ ở mức `warning` trong `review_required.json`; không kết luận đây là lỗi soạn thảo khi chưa có nguồn có thẩm quyền xác nhận.
