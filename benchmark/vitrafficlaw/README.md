# ViTrafficLawBench v0.1: Vietnamese Traffic Law Diagnostic Benchmark

## 1. Giới thiệu Tổng quan
**ViTrafficLawBench v0.1** là tập dữ liệu kiểm chuẩn chẩn đoán (diagnostic benchmark) đa tầng, nhận thức rò rỉ dữ liệu (leakage-aware) và gắn chặt với căn cứ pháp lý thực định (source-grounded) của Việt Nam.

Tập kiểm chuẩn được xây dựng để đánh giá toàn diện năng lực suy luận pháp lý giao thông của các mô hình ngôn ngữ lớn (LLMs) qua 8 nhiệm vụ cụ thể từ trích xuất dữ kiện, phát hiện thiếu dữ kiện bắt buộc, định danh vi phạm, xác định hiệu lực thời gian, dự đoán mức phạt và trừ điểm GPLX, đến đưa ra quyết định pháp lý hoàn chỉnh.

---

## 2. Cấu trúc 3 Tầng Dữ liệu Nghiêm ngặt
1. **Layer A — Generated Candidates (`cases/generated_candidates.jsonl`)**:
   - Các trường hợp được sinh tất định từ Ontology, Knowledge Base quy tắc xử phạt và thư viện mẫu kịch bản tiếng Việt tự nhiên theo quy trình *"dữ kiện có cấu trúc trước, văn bản tình huống sau"*.
   - Thuộc tính nhận diện: `case_origin: "generated_candidate"`.
2. **Layer B — Source-Derived Gold (`cases/source_derived_gold.jsonl`)**:
   - Các trường hợp kiểm chuẩn độc lập, được xây dựng từ các fixture nguồn luật và bộ Gold độc lập của Phase 6, không phụ thuộc vào bộ suy luận runtime.
   - Thuộc tính nhận diện: `case_origin: "source_derived_gold"`.
3. **Layer C — Human-Reviewed Gold (`cases/human_reviewed_gold.jsonl`)**:
   - Các trường hợp đã được chuyên gia pháp lý con người thẩm định và phân xử thực tế theo quy trình đánh giá kép (double-annotation).
   - **Hiện tại để trống (0 cases)** nhằm đảm bảo tính trung thực khoa học, không ngụy tạo kết quả chuyên gia.

---

## 3. Hệ thống Nhiệm vụ Đánh giá (Tasks T1 – T8)
- **T1 — Fact Extraction**: Trích xuất dữ kiện sự việc khách quan từ kịch bản ngôn ngữ tự nhiên.
- **T2 — Violation Classification**: Nhận diện tập mã vi phạm tương ứng trong 44 khái niệm chuẩn tắc.
- **T3 — Missing-Fact Detection**: Phát hiện tình huống thiếu dữ kiện bắt buộc và thực hiện kiềm chế kết luận (`insufficient_facts`).
- **T4 — Temporal Legal Resolution**: Xác định phiên bản điều khoản quy định áp dụng tại ngày xảy ra sự việc (`event_date`).
- **T5 — Penalty Prediction**: Dự đoán chính xác khung tiền phạt hoặc phạt cảnh cáo.
- **T6 — License-Point Prediction**: Dự đoán chính xác số điểm trừ GPLX (0, 2, 4, 6, 10 điểm).
- **T7 — Legal Citation**: Trích dẫn điều khoản luật quy phạm và nghị định xử phạt tương ứng.
- **T8 — Full Legal Decision**: Chuỗi suy luận hoàn chỉnh từ tình huống đến quyết định pháp lý có cấu trúc.

---

## 4. Cấu trúc Thư mục
```
benchmark/vitrafficlaw/
├── cases/
│   ├── generated_candidates.jsonl    (Tập tình huống sinh tự động có kiểm soát)
│   ├── source_derived_gold.jsonl     (Tập kiểm chuẩn độc lập từ nguồn luật)
│   ├── human_reviewed_gold.jsonl     (Tập kiểm chuẩn chuyên gia con người - 0 cases)
│   └── review_queue.jsonl            (Hàng đợi các trường hợp phức tạp cần chuyên gia)
├── splits/
│   ├── train.jsonl                   (Tập huấn luyện kiểm soát rò rỉ)
│   ├── dev.jsonl                     (Tập phát triển)
│   ├── test_source_gold.jsonl        (Tập kiểm thử chính thức từ Source-Derived Gold)
│   ├── quarantine.jsonl               (Generated cases blocked by Source Gold contamination; not model-eligible)
│   └── split_manifest.json           (Báo cáo phân bổ chi tiết các tập)
├── diagnostics/
│   ├── temporal_pairs.jsonl          (Cặp tình huống cùng sự kiện, khác ngày hiệu lực)
│   ├── threshold_pairs.jsonl         (Cặp tình huống tại các điểm biên số học)
│   ├── missing_fact_pairs.jsonl      (Cặp tình huống đầy đủ vs thiếu dữ kiện)
│   ├── confusion_pairs.jsonl         (Cặp hành vi dễ nhầm lẫn theo ontology)
│   └── multi_violation_cases.jsonl   (Các trường hợp vi phạm nhiều lỗi đồng thời)
├── annotation/
│   ├── annotation_guideline.md       (Hướng dẫn gán nhãn chuyên gia)
│   ├── annotation_form.schema.json   (Schema biểu mẫu đánh giá)
│   ├── adjudication_guideline.md     (Quy trình phân xử bất đồng)
│   └── README.md
├── benchmark_tasks.json              (Đặc tả 8 nhiệm vụ)
├── benchmark_metrics.json            (Đặc tả các chỉ số đo lường)
└── README.md
```

---

## 5. Lệnh Tái hiện & Thẩm định
```powershell
python scripts/build_vitrafficlaw_benchmark.py
python scripts/build_vitrafficlaw_gold.py
python scripts/validate_vitrafficlaw_benchmark.py
python scripts/audit_vitrafficlaw_benchmark.py
python scripts/audit_vitrafficlaw_leakage.py
python scripts/validate_vitrafficlaw_decontamination.py
python scripts/reconcile_vitrafficlaw_benchmark.py
```

`quarantine.jsonl` remains part of the 950-case research corpus, but is excluded
from every model-eligible manifest. It is available only for contamination
diagnostics, qualitative analysis and the separately blinded human-review package.
