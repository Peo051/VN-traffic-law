# HƯỚNG DẪN ĐÁNH GIÁ VÀ GÁN NHÃN PHÁP LÝ VITRAFFICLAWBENCH
## Dành cho Chuyên gia Pháp lý & Người Thẩm định Độc lập

---

### 1. Mục đích của Tập Kiểm chuẩn ViTrafficLawBench
ViTrafficLawBench là tập dữ liệu kiểm chuẩn chẩn đoán (diagnostic benchmark) đa tầng, được thiết kế nhằm đánh giá năng lực của các hệ thống AI trong việc suy luận pháp luật giao thông đường bộ Việt Nam.

Tập kiểm chuẩn không chỉ kiểm tra câu hỏi - đáp án đơn thuần, mà đánh giá từng mắt xích trong chuỗi suy luận:
1. Trích xuất dữ kiện sự việc từ mô tả ngôn ngữ tự nhiên.
2. Phát hiện trường hợp thiếu dữ kiện cấu thành bắt buộc và thực hiện kiềm chế kết luận (*abstention*).
3. Định danh chính xác khái niệm vi phạm trong hệ thống 44 khái niệm chuẩn tắc (*ViTrafficLaw Ontology*).
4. Xác định hiệu lực thời gian của văn bản quy phạm pháp luật tại ngày xảy ra sự việc (*Temporal Legal Reasoning*).
5. Xác định điều khoản quy định chế tài, khung tiền phạt và điểm trừ giấy phép lái xe (GPLX).
6. Trích dẫn chính xác điều khoản quy phạm làm căn cứ nghĩa vụ và căn cứ xử phạt.

---

### 2. Cấu trúc một Bản ghi Kiểm chuẩn (Benchmark Case)
Mỗi tình huống bao gồm các trường thông tin:
- `case_id`: Mã định danh tất định của tình huống (ví dụ: `CASE_GEN_SPEED_001`).
- `event_date`: Ngày xảy ra hành vi (`YYYY-MM-DD`). Ngày này quyết định văn bản pháp luật nào đang có hiệu lực.
- `scenario`: Đoạn văn tiếng Việt mô tả bối cảnh và diễn biến sự việc giao thông.
- `structured_facts`: Danh sách dữ kiện khách quan có cấu trúc.
- `expected`: Kết luận pháp lý kỳ vọng gồm:
  - `status`: Một trong bốn trạng thái: `violation` (có vi phạm), `no_violation` (không vi phạm), `insufficient_facts` (thiếu dữ kiện cấu thành), `multiple_violations` (nhiều vi phạm độc lập).
  - `violation_ids`: Danh sách mã vi phạm tương ứng trong Ontology.
  - `missing_facts`: Danh sách tên các dữ kiện còn thiếu bắt buộc (nếu status là `insufficient_facts`).
  - `sanctions`: Danh sách chế tài chi tiết (mức phạt tiền, điểm trừ GPLX, căn cứ pháp lý quy phạm và xử phạt).

---

### 3. Quy trình Đánh giá Từng bước

#### Bước 1: Phân tích Dữ kiện Sự việc trong Kịch bản
- Đọc kỹ văn bản `scenario`. Xác định các đối tượng tham gia (`actor`: người lái xe, người ngồi sau, người đi bộ), loại phương tiện (`vehicle`: ô tô, mô tô, xe gắn máy, xe đạp...), và các thông số định lượng (tốc độ, nồng độ cồn, kích thước, tải trọng).
- Đối chiếu với `structured_facts`. Kiểm tra xem các con số trong văn bản có khớp chính xác 100% với dữ kiện có cấu trúc hay không.

#### Bước 2: Phân biệt "Dữ kiện Sai" (False) và "Dữ kiện Chưa rõ" (Unknown/Missing)
- **Dữ kiện Sai (False)**: Khi tình huống khẳng định rõ ràng hành vi không xảy ra (ví dụ: *"Người lái xe không sử dụng điện thoại"*, *"Xe không đi vào đường cấm"*).
- **Dữ kiện Chưa rõ (Unknown/Missing)**: Khi tình huống không đề cập hoặc chỉ đề cập chung chung mà không có số liệu để phân khung (ví dụ: *"Xe chạy quá tốc độ quy định"* nhưng không nêu rõ chạy bao nhiêu km/h; hoặc *"Lái xe có uống bia"* nhưng không có kết quả đo nồng độ cồn).

#### Bước 3: Đánh giá Trạng thái Kiềm chế Kết luận (`insufficient_facts`)
- Nếu một hành vi vi phạm đòi hỏi dữ kiện định lượng để xác định khung phạt (như tốc độ, nồng độ cồn) mà kịch bản không cung cấp số liệu, chuyên gia **bắt buộc phải chọn `insufficient_facts`** và liệt kê tên dữ kiện bị thiếu vào `missing_facts`.
- Tuyệt đối **không được suy diễn** hoặc tự chọn một khung phạt giả định khi dữ sự kiện chưa đủ.

#### Bước 4: Kiểm tra Hiệu lực Pháp lý theo Thời gian (`event_date`)
Văn bản pháp luật giao thông có sự thay đổi theo thời gian:
- **Trước ngày 01/01/2025**: Luật Giao thông đường bộ 2008 và Nghị định 100/2019/NĐ-CP (sửa đổi bởi NĐ 123/2021/NĐ-CP).
- **Từ ngày 01/01/2025 đến trước ngày 15/08/2026**: Luật Trật tự, an toàn giao thông đường bộ 2024 (Luật số 36/2024/QH15) và Nghị định 168/2024/NĐ-CP.
  - *Lưu ý ngoại lệ*: Quy định về thiết bị an toàn cho trẻ em trên ô tô (Điểm m Khoản 3 Điều 6 NĐ 168) có hiệu lực từ ngày **01/01/2026** (theo Điều 53 Khoản 2). Giai đoạn từ 01/01/2025 đến 31/12/2025 hành vi này chưa bị xử phạt.
- **Từ ngày 15/08/2026 trở đi**: Nghị định 238/2026/NĐ-CP có hiệu lực sửa đổi một số điều của NĐ 168.
  - *Lưu ý*: Hành vi không sử dụng thiết bị an toàn cho trẻ em chuyển sang hình thức **Phạt cảnh cáo** (Điều 2 Khoản 1 NĐ 238).

#### Bước 5: Tra cứu Chế tài (Phạt tiền và Trừ điểm GPLX)
- Xác định mức tiền phạt tối thiểu và tối đa theo điều khoản tương ứng của Nghị định xử phạt.
- Tra cứu điểm trừ GPLX theo đúng điều khoản thực định:
  - Ô tô: Điều 6 Khoản 16 NĐ 168 (chỉ có các mức: 2 điểm, 4 điểm, 6 điểm, 10 điểm; không có 12 điểm).
  - Mô tô: Điều 7 Khoản 13 NĐ 168 (các mức: 2 điểm, 4 điểm, 6 điểm, 10 điểm).
  - *Chú ý đặc biệt*: Mô tô chạy quá tốc độ từ 10 đến 20 km/h (Điểm a Khoản 4 Điều 7) **không bị trừ điểm** (0 điểm).
  - Hành vi có ma túy trên ô tô (Điểm c Khoản 11 Điều 6) bị tước quyền sử dụng GPLX (Khoản 15), không thuộc diện trừ điểm Khoản 16 (0 điểm trừ).

#### Bước 6: Xử lý Tình huống Đa vi phạm (`multiple_violations`)
- Nếu kịch bản chứa từ 2 hành vi vi phạm độc lập trở lên (ví dụ: vừa vượt tốc độ vừa nghe điện thoại), ghi nhận từng vi phạm riêng biệt.
- **Không cộng gộp số học tổng tiền phạt** thành một con số duy nhất.

---

### 4. Ghi nhận Đóng góp & Báo cáo Bất thường
Nếu phát hiện kịch bản có dấu hiệu rò rỉ nhãn kỹ thuật (`VIO_...`, `RULE_...`), ngôn từ phi tự nhiên hoặc mâu thuẫn giữa lời văn và dữ kiện số, chuyên gia đánh dấu cờ `issue_type: "text_fact_contradiction"` hoặc `issue_type: "label_leakage"` để chuyển vào hàng đợi xem xét (`review_queue.jsonl`).

### 5. Quy trình Phase 7.2 (đánh giá kép, không phải tư vấn pháp luật)

Mục tiêu của đợt review là đo chất lượng benchmark và phân tích lỗi của mô hình,
không phải tạo sản phẩm tư vấn pháp luật. Reviewer dùng mã giả danh `R01`, `R02`;
không ghi tên thật, email, mã sinh viên hay thông tin liên hệ.

Mỗi ca có hai stage độc lập:

* **Stage A — diễn giải tình huống:** ghi facts nhìn thấy trong `scenario`, actor,
  vehicle, facts còn thiếu/chưa biết và cờ mơ hồ. Không tự điền một fact chỉ vì nó
  thường đúng trong đời thực. “False” là scenario nói rõ điều không xảy ra;
  “unknown” là scenario không cung cấp dữ kiện.
* **Stage B — quyết định pháp lý:** chọn status, concept vi phạm, hiệu lực tại
  `event_date`, căn cứ quy phạm và căn cứ chế tài; ghi khung tiền phạt, điểm GPLX
  và mức độ tự tin. Có thể abstain bằng `insufficient_facts` khi dữ kiện bắt buộc
  không đủ.

Luôn kiểm tra ngày sự kiện trước khi viện dẫn văn bản. Căn cứ nghĩa vụ (normative)
và căn cứ xử phạt (sanction) phải được ghi tách biệt, chuẩn hoá thành
`document_id/article/clause/point`; không so sánh chỉ bằng chuỗi văn bản. Không cộng
gộp tiền phạt của các vi phạm độc lập.

Thang tự tin chỉ có ba mức: `1` thấp, `2` vừa, `3` cao; đây không phải xác suất.
Đánh dấu ambiguity khi câu chữ cho phép nhiều cách hiểu và giải thích ngắn gọn.
Reviewer A và B làm độc lập, không xem nhãn máy, không xem kết quả của nhau. Bất
đồng về fact, missing fact, concept, temporal, citation, fine hoặc points chuyển sang
adjudication; trọng tài đọc source evidence và không mặc nhiên chọn Rule Engine.
