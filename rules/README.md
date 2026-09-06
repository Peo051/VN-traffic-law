# ViTrafficLaw Sanction Rule Knowledge Base v0.1

Cơ sở tri thức quy tắc xử phạt vi phạm hành chính và trừ điểm giấy phép lái xe (GPLX) giao thông đường bộ Việt Nam, được chuẩn hóa có cấu trúc (structured), có tính lịch sử (temporal), xác định (deterministic) và truy vết nguồn gốc 100% từ văn bản pháp luật chính thức (**Nghị định 168/2024/NĐ-CP** và sửa đổi bổ sung bởi **Nghị định 238/2026/NĐ-CP**).

---

## 1. Kiến trúc Thực thể & Tệp Dữ liệu

| Thực thể / Tệp | Định dạng | Mô tả |
| :--- | :--- | :--- |
| `rules/violation_rules.jsonl` | JSON Lines | Thực thể khung quy tắc vi phạm (`ViolationRule`), liên kết 1-N tới các phiên bản thời gian. |
| `rules/penalty_rule_versions.jsonl` | JSON Lines | Phiên bản xử phạt bất biến (`PenaltyRuleVersion`), lưu cây điều kiện DSL, mức phạt tiền (VND), căn cứ pháp lý và provenance. |
| `rules/license_point_rules.jsonl` | JSON Lines | 9 quy tắc trừ điểm GPLX runtime (`LicensePointRule`) theo phạm vi hiện hành của Điều 6 Khoản 16, Điều 7 Khoản 13 và Điều 13 Khoản 13 NĐ 168. Đây là tập con phục vụ Rule KB, không phải bảng kê toàn bộ điểm trong NĐ 168. |
| `rules/rule_sets.json` | JSON | Phân nhóm quy tắc theo 15 họ vi phạm pháp luật (Rule Families). |
| `rules/rule_operators.json` | JSON | Đặc tả DSL cho các toán tử điều kiện logic (`all`, `any`, `not`) và so sánh (`eq`, `gt`, `gte`, `lt`, `lte`, `between`, `in`...). |

---

## 2. Nguyên tắc Pháp lý & Kỹ thuật Cốt lõi

1. **100% Source-Grounded**:
   - Không bịa đặt mức phạt, không sinh hallucinated text.
   - Mọi mức phạt tiền (`min`, `max`) là số nguyên đồng (VND), đối soát trực tiếp tới từng Điều, Khoản, Điểm của NĐ 168/2024 và NĐ 238/2026.
2. **Quản lý Phiên bản Thời gian (Temporal Reasoning)**:
   - Khoảng hiệu lực nửa mở: `[effective_from, effective_to)`.
   - Mốc biến thiên quan trọng: Nghị định 238/2026 có hiệu lực từ `2026-08-15`:
     - Thiết bị an toàn trẻ em (`VIO_CHILD_RESTRAINT_NONCOMPLIANCE`):
       - V1 (`[2025-01-01, 2026-08-15)`): Phạt tiền 800.000 - 1.000.000 VND (NĐ 168 Điều 6 Khoản 3 Điểm m).
       - V2 (`[2026-08-15, None)`): Phạt cảnh cáo đối với hành vi không sử dụng thiết bị an toàn (NĐ 238 Điều 2 Khoản 1); phạt tiền 800.000 - 1.000.000 VND đối với hành vi chở trẻ ngồi hàng ghế trước (NĐ 238 Điều 2 Khoản 2).
3. **Logic Tam trị & Cơ chế Bỏ phiếu trắng (Three-Valued Logic & Abstention)**:
   - Hỗ trợ `TRUE`, `FALSE`, `UNKNOWN`.
   - Khi dữ kiện không đủ để xác định điều kiện, trạng thái trả về là `insufficient_facts` kèm danh sách `missing_facts`, ngăn chặn việc kết luận sai lệch khi thiếu thông tin.
4. **Trừ điểm GPLX**:
   - Tách biệt rõ ràng giữa hình thức phạt chính (phạt tiền, cảnh cáo) và trừ điểm GPLX. Schema cho phép miền luật định 0–12 điểm; tập runtime hiện hành chỉ audit các giá trị `2, 4, 6, 10` trên 9 point-rule records và 53 target provisions.
   - Tự động liên kết qua `target_provisions`.
   - Toàn bộ các point provision của NĐ 168 chưa được liệt kê đầy đủ trong Phase C1.1 (`not exhaustively enumerated in Phase C1.1`).

---

## 3. Hướng dẫn Sử dụng CLI

### A. Xây dựng Knowledge Base
```bash
# Xây dựng toàn bộ quy tắc
python scripts/build_violation_rules.py --all

# Xây dựng theo concept cụ thể
python scripts/build_violation_rules.py --violation-id VIO_SPEED_EXCEED_LIMIT

# Xây dựng theo họ vi phạm
python scripts/build_violation_rules.py --family speed
```

### B. Kiểm thử và Thẩm định (Validation - 20 Checks)
```bash
python scripts/validate_violation_rules.py
```
Kiểm tra 24 chỉ tiêu chất lượng: Schema Draft 2020-12, tính duy nhất ID, tính hợp lệ concept/actor/vehicle/facts/operators, ranh giới tiền phạt, điểm trừ, provenance source tốc độ, liên kết hành vi–point-rule, không chồng lấn thời gian, không chồng lấn điều kiện, và 40 ca kiểm thử vàng (Gold Benchmark).

### C. Khảo sát Độ phủ (Coverage & Candidate Audit)
```bash
python scripts/audit_violation_rules.py
```
Sinh báo cáo độ phủ 44/44 concepts tại `metadata/violation_rule_candidate_audit.json` và `metadata/violation_rule_kb_coverage.json`.

### D. Đối soát Chéo Tam giác (3-Way Reconciliation)
```bash
python scripts/reconcile_violation_rules.py
```
Đối soát 3 chiều giữa Rules, Ontology v0.1 và Canonical Provisions trong `normalized/documents/`.

### E. Tra cứu & Đánh giá Vi phạm (Rule Resolver Engine)
```bash
# Đánh giá hành vi chạy quá tốc độ 15 km/h của ô tô
python scripts/evaluate_violation_rule.py \
  --violation-id VIO_SPEED_EXCEED_LIMIT \
  --date 2025-06-01 \
  --actor driver \
  --vehicle car \
  --facts '{"speed_excess": 15}'

# Đánh giá nồng độ cồn khí thở 0.35 mg/l của ô tô
python scripts/evaluate_violation_rule.py \
  --violation-id VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION \
  --date 2025-06-01 \
  --actor driver \
  --vehicle car \
  --facts '{"alcohol_concentration_breath": 0.35}'
```
