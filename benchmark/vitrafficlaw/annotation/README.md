# ViTrafficLawBench Annotation Protocol & Status

## 1. Trạng thái Thẩm định Chuyên gia Hiện tại (Current Review Status)
- **Số lượng ca đã qua chuyên gia thẩm định (Human-Reviewed Cases)**: **0 cases**.
- **Tập tin `cases/human_reviewed_gold.jsonl`**: **Để trống ban đầu (0 bytes)**.

> [!IMPORTANT]
> **Cam kết tính trung thực khoa học**:
> Tuyệt đối không ngụy tạo dữ liệu đánh giá của chuyên gia con người. Hệ thống trong Phase 7 chỉ tạo lập hạ tầng kỹ thuật, quy chuẩn gán nhãn, và biểu mẫu để sẵn sàng cho chiến dịch đánh giá độc lập của các chuyên gia pháp lý con người trong tương lai.

## 2. Tài liệu trong Thư mục
- `annotation_guideline.md`: Hướng dẫn chi tiết phương pháp phân tích tình huống, trích xuất dữ kiện, xác định hiệu lực thời gian và tra cứu chế tài cho chuyên gia pháp lý.
- `annotation_form.schema.json`: JSON Schema đặc tả cấu trúc bản ghi biểu mẫu đánh giá của chuyên gia.
- `adjudication_guideline.md`: Quy trình đánh giá kép (double-annotation) và phân xử bất đồng giữa các chuyên gia bởi Trọng tài trưởng.
- `source_reference_package.jsonl`: Các ứng viên căn cứ pháp lý đã chuẩn hoá cho adjudicator; không phải đáp án cuối của Rule Engine.
- `../human_review/`: Gói sample, form mù Reviewer A/B, pilot và tiến độ. Không chứa quyết định người thật ở Phase 7.2.

Review records use `metadata/vitrafficlaw_human_annotation.schema.json`. Workflow:
`not_reviewed` → reviewer completion → `agreement` hoặc `needs_adjudication` →
`adjudicated` → `human_gold`. Promotion requires two independent reviewers or an
adjudicator record. `human_reviewed_gold.jsonl` intentionally remains empty.
