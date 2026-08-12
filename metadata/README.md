# Document Registry v1.1 - Vietnam Traffic Legal Dataset

Thu mục này chứa registry tài liệu và tài nguyên schema chuẩn hóa cho **Vietnam Traffic Legal Dataset (v1.1)**.

---

## 1. Phân biệt Logical Document và Physical Source File

- **Logical Document**: Là một văn bản quy phạm pháp luật hoàn chỉnh về mặt pháp lý (ví dụ: `Luật 36/2024/QH15` hay `Nghị định 165/2024/NĐ-CP`).
- **Physical Source File**: Là các file PDF thực tế được lưu trữ trong thư mục `raw/`.

Một **Logical Document** có thể bao gồm một hoặc nhiều **Physical Source Files**:
- `LAW_36_2024` gồm 2 file vật lý: `36-2024-qh15.pdf` (`sequence: 1`, `role: main`) và `36-2024-qh15_tiep.pdf` (`sequence: 2`, `role: continuation`).
- `ND_165_2024` gồm 2 file vật lý: `165_2024_nd-cp_26122024-signed.pdf` (`role: main`) và `165_2024_nd-cp_pl1-signed.pdf` (`role: appendix`).

---

## 2. Mô hình Hiệu lực Cấp Điều khoản (`effective_exceptions`)

Cấu trúc `effective_exceptions` phân biệt rõ ràng giữa **TARGET PROVISIONS** (`targets[]`) và **LEGAL BASIS** (`basis`):
- `LAW_35_2024`: Khoản 2 Điều 85 (`basis`) quy định mốc hiệu lực `2024-10-01` cho các target provisions: Điểm a, b khoản 2 Điều 42, Điều 43, Điều 50, khoản 1 Điều 84.
- `LAW_36_2024`: Khoản 2 Điều 88 (`basis`) quy định mốc hiệu lực `2026-01-01` cho Khoản 3 Điều 10 (`target`).
- `LAW_118_2025`: Khoản 2 Điều 11 (`basis`) quy định mốc hiệu lực `2026-01-01` cho Điểm a khoản 20 Điều 7 (`target`).

---

## 3. Tích hợp Luật Quy hoạch (`LAW_112_2025`)

Luật Quy hoạch số 112/2025/QH15 (ban hành ngày 10/12/2025, hiệu lực từ ngày 01/03/2026) được đưa chính thức vào corpus dưới dạng `LAW_112_2025` để đảm bảo tính toàn vẹn của chuỗi sửa đổi cho `LAW_35_2024`. File PDF chính thức được tải trực tiếp từ Cổng TTĐT Chính phủ vào `raw/laws/112-2025-qh15.pdf`.

---

## 4. Xác thực URL Nguồn Chính thức (Canonical Government URLs)

Tất cả các URL trong trường `source.document_page_url` đều được xác thực tiêu đề trang và mã băm đính kèm từ Cổng Thông tin điện tử Chính phủ (`https://vanban.chinhphu.vn/`).
