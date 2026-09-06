# QUY TRÌNH TRỌNG TÀI & PHÂN XỬ BẤT ĐỒNG ĐÁNH GIÁ (ADJUDICATION GUIDELINE)
## ViTrafficLawBench Double-Annotation Protocol

---

### 1. Nguyên tắc Đánh giá Kép (Double-Annotation Design)
Để đảm bảo độ tin cậy khoa học và tính khách quan cao nhất, mỗi trường hợp kiểm chuẩn cần được gán nhãn độc lập bởi **ít nhất hai chuyên gia pháp lý (Reviewer A và Reviewer B)** mà không thấy trước kết quả của nhau.

### 2. Tiêu chí Đo lường Độ Đồng thuận (Inter-Annotator Agreement - IAA)
Độ đồng thuận giữa các chuyên gia sẽ được tính toán định lượng theo các chỉ số:
1. **Cohen's Kappa (\(\kappa\))**:
   - Áp dụng cho quyết định phân loại danh mục: `status_decision` (violation, no_violation, insufficient_facts, multiple_violations) và tập nhãn `violation_decision`.
   - Ngưỡng chấp nhận: \(\kappa \ge 0.80\) (sự đồng thuận rất cao).
2. **Tỷ lệ Trùng khớp Tuyệt đối (Exact Agreement Rate)**:
   - Áp dụng cho khung tiền phạt (min, max), số điểm GPLX bị trừ, và tập điều khoản viện dẫn (`citation_decision`).
   - Ngưỡng chấp nhận: \(\ge 90\%\).

---

### 3. Quy trình Trọng tài Phân xử khi Xảy ra Bất đồng
Khi có sự sai lệch giữa hai chuyên gia (discrepancy), trường hợp đó sẽ tự động được chuyển sang trạng thái chờ phân xử (*Adjudication Queue*):

1. **Bước 1: Nhận diện Bản chất Bất đồng**:
   - *Bất đồng do diễn giải ngữ nghĩa ngôn ngữ tự nhiên*: Một bên hiểu tình huống theo nghĩa A, một bên hiểu theo nghĩa B.
   - *Bất đồng về ranh giới dữ kiện*: Một bên cho rằng dữ kiện đủ để kết luận, một bên cho rằng dữ kiện chưa đủ (`insufficient_facts`).
   - *Bất đồng về áp dụng pháp luật*: Áp dụng sai văn bản tại thời điểm `event_date`, hoặc nhầm lẫn giữa các điều khoản xử phạt.

2. **Bước 2: Vai trò của Trọng tài Trưởng (Lead Legal Adjudicator)**:
   - Trọng tài trưởng là chuyên gia pháp lý cấp cao về luật giao thông đường bộ.
   - Trọng tài trưởng xem xét độc lập kịch bản, các ghi chú (`notes`) của cả hai chuyên gia, và tra cứu trực tiếp văn bản quy phạm gốc.

3. **Bước 3: Ra Quyết định Phân xử (Adjudication Decision)**:
   - Nếu bất đồng bắt nguồn từ câu chữ kịch bản mơ hồ, không thể suy luận chắc chắn: Trọng tài trưởng biên tập lại văn bản kịch bản cho rõ ràng hơn hoặc chuyển kịch bản thành tình huống chẩn đoán thiếu dữ kiện (`insufficient_facts`).
   - Nếu một chuyên gia áp dụng sai quy định pháp luật (ví dụ nhầm mốc hiệu lực ngày 01/01/2026 của quy định thiết bị an toàn trẻ em): Trọng tài trưởng điều chỉnh về kết luận chuẩn xác theo luật thực định và giải thích rõ nguyên nhân.
   - Bản ghi sau khi phân xử sẽ được đánh dấu `adjudicated: true`, lưu trữ danh sách cả hai reviewer và trọng tài trưởng, đồng thời chuyển vào tập `human_reviewed_gold.jsonl`.

---

### 4. Cam kết Tính Trung thực Dữ liệu
- Tuyệt đối không tự động gán nhãn "đã qua chuyên gia thẩm định" (`human_reviewed_gold`) cho các trường hợp sinh tự động.
- Chỉ những trường hợp đã trải qua đầy đủ quy trình đánh giá kép và phân xử theo tài liệu này mới được chuyển sang tầng `human_reviewed_gold`.

### 5. Quy tắc Phase 7.2

Adjudicator dùng mã `ADJ01` và chỉ nhận ca ở trạng thái `needs_adjudication`.
Gói source-reference chỉ là các ứng viên căn cứ quy phạm/chế tài và bằng chứng ngày
hiệu lực; nó không phải đáp án cuối của Rule Engine. Adjudicator phải đọc scenario,
hai bản ghi Stage A/B và văn bản gốc trước khi quyết định.

Các loại bất đồng chuẩn hoá: `FACT_EXTRACTION`, `MISSING_FACT`, `VIOLATION_CLASS`,
`TEMPORAL_APPLICABILITY`, `NORMATIVE_CITATION`, `SANCTION_CITATION`, `FINE`,
`LICENSE_POINTS`, `SCENARIO_AMBIGUITY`, `MULTI_VIOLATION`, `OTHER`.

Chỉ được chuyển ca sang `human_gold` khi có đủ hai reviewer độc lập và họ đồng thuận
tất cả chiều quan trọng, hoặc có bản ghi adjudicator giải quyết bất đồng. Một reviewer
đơn lẻ, bản ghi adjudicated không có adjudicator, hoặc xung đột chưa phân xử đều bị
validator từ chối. Tập `human_reviewed_gold.jsonl` vẫn để trống cho tới khi con người
thực sự hoàn thành quy trình.
