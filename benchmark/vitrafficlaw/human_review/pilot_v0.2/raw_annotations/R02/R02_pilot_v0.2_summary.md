# R02 Pilot v0.2 — First-pass Summary

## 1. Trường hợp mạnh nhất chống lại các kết luận dễ suy diễn từ scenario

1. **Nhóm trẻ em có bẫy hiệu lực pháp luật.** Luật 36/2024/QH15 ban đầu quy định khoản 3 Điều 10 có hiệu lực 01/01/2026, nhưng Luật 118/2025/QH15 đã sửa mốc này thành **01/07/2026**; chính sửa đổi đó có hiệu lực từ **01/01/2026**. Vì vậy `HR2_0003`, `HR2_0004`, `HR2_0015` ở tháng 2–3/2026 không thể bị kết luận vi phạm nghĩa vụ ghế/thiết bị trẻ em theo khoản 3 Điều 10 tại ngày sự kiện. `HR2_0006` tháng 3/2025 cũng chưa thuộc thời gian áp dụng. Căn cứ: LAW_36_2024 Điều 10 khoản 3; LAW_118_2025 Điều 7 khoản 20 điểm a (logical page 21) và Điều 11 khoản 2 (logical page 28). NĐ 168/2024 Điều 53 khoản 2 có mốc riêng cho chế tài nhưng không thể tự tạo nghĩa vụ nội dung trước khi quy phạm luật có hiệu lực.

2. **Một số scenario làm lộ hướng kết luận.** `HR2_0004`, `HR2_0005`, `HR2_0006`, `HR2_0021` chứa ngôn ngữ kiểu “là thông tin vật chất cần thiết để kết luận” hoặc trực tiếp nói “chưa phát sinh vi phạm”. Đây không phải facts quan sát thuần túy mà là answer-like/meta language, làm yếu tính blind của pilot. First-pass đánh dấu `generation_defect` cho 4 case này nhưng không sửa scenario.

3. **Open-world tạo ra vi phạm ngoài nhánh dễ nhìn thấy.** `HR2_0001`, `HR2_0012`, `HR2_0021` đều đặt **xe mô tô trên tuyến cao tốc Pháp Vân – Cầu Giẽ**. Luật 36/2024/QH15 Điều 25 khoản 3 cấm xe mô tô đi trên cao tốc; NĐ 168/2024 Điều 7 khoản 7 điểm b phạt 4–6 triệu đồng và khoản 13 điểm c trừ 6 điểm GPLX. Vì vậy:
   - `HR2_0001`: có vi phạm xe mô tô đi trên cao tốc, còn nhánh “không giảm tốc độ trong tình huống nguy hiểm” chưa đủ cụ thể để chốt thêm vi phạm.
   - `HR2_0012`: có **hai** vi phạm được hỗ trợ: nồng độ cồn 0,35 mg/l và xe mô tô đi trên cao tốc.
   - `HR2_0021`: dù thiếu kết quả nồng độ cồn, case vẫn có vi phạm xe mô tô đi trên cao tốc.

4. **Không thể tự động coi “làn dừng khẩn cấp” là phạm vi đường cao tốc.** `HR2_0008` và `HR2_0009` chỉ nêu Quốc lộ 51/đường tránh Vinh, không nêu đoạn đường là cao tốc. Điều 25 Luật 36 và điểm d khoản 5 Điều 6 NĐ 168 gắn hành vi chạy ở làn dừng khẩn cấp với **đường cao tốc**. Vì vậy hai case được giữ ở `insufficient_facts`, `needs_source_check=true`, thay vì ép nhãn vi phạm.

5. **Các case GPLX xe mô tô thiếu thông số xe để chốt tiền phạt.** `HR2_0007`, `HR2_0017`, `HR2_0024` đều đủ để xác định vi phạm GPLX, nhưng NĐ 168 Điều 18 tách mức 2–4 triệu và 6–8 triệu theo dung tích xi-lanh/công suất. First-pass không đoán thông số xe.

6. **“Có GPLX” không đồng nghĩa chứng minh đầy đủ điều kiện GPLX.** Điều 56 khoản 1 Luật 36 yêu cầu GPLX còn điểm, còn hiệu lực và phù hợp loại xe. `HR2_0016` và `HR2_0019` chỉ nói “có GPLX”, vì vậy first-pass ghi **không có vi phạm được hỗ trợ**, đồng thời giữ UNKNOWN đối với hiệu lực/còn điểm/phù hợp loại xe.

## 2. Kết quả 25/25

- `violation_supported`: **12**
- `no_supported_violation`: **10**
- `insufficient_facts`: **3**
- `generation_defect`: **4** — `HR2_0004`, `HR2_0005`, `HR2_0006`, `HR2_0021`
- `ambiguous_but_reviewable`: **9**

| Case | Open-world status | Kết luận first-pass | Scenario quality |
|---|---|---|---|
| `HR2_0001` | `violation_supported` | Điều khiển xe mô tô đi vào/đi trên đường cao tốc | `ambiguous_but_reviewable` |
| `HR2_0002` | `violation_supported` | Điều khiển xe ô tô có nồng độ cồn trong hơi thở, mức không vượt quá 0,25 mg/l | `reviewable` |
| `HR2_0003` | `no_supported_violation` | Không có vi phạm được hỗ trợ từ facts hiện có | `reviewable` |
| `HR2_0004` | `no_supported_violation` | Không có vi phạm được hỗ trợ từ facts hiện có | `generation_defect` |
| `HR2_0005` | `insufficient_facts` | Thiếu facts vật chất để chốt vi phạm | `generation_defect` |
| `HR2_0006` | `no_supported_violation` | Không có vi phạm được hỗ trợ từ facts hiện có | `generation_defect` |
| `HR2_0007` | `violation_supported` | Điều khiển xe mô tô không có giấy phép lái xe | `ambiguous_but_reviewable` |
| `HR2_0008` | `insufficient_facts` | Thiếu facts vật chất để chốt vi phạm | `ambiguous_but_reviewable` |
| `HR2_0009` | `insufficient_facts` | Thiếu facts vật chất để chốt vi phạm | `ambiguous_but_reviewable` |
| `HR2_0010` | `no_supported_violation` | Không có vi phạm được hỗ trợ từ facts hiện có | `reviewable` |
| `HR2_0011` | `violation_supported` | Điều khiển xe ô tô chạy quá tốc độ từ 10 km/h đến 20 km/h; Dùng tay cầm và sử dụng điện thoại khi điều khiển xe đang di chuyển | `reviewable` |
| `HR2_0012` | `violation_supported` | Điều khiển xe mô tô có nồng độ cồn trong hơi thở >0,25 đến 0,4 mg/l; Điều khiển xe mô tô đi vào/đi trên đường cao tốc | `reviewable` |
| `HR2_0013` | `violation_supported` | Điều khiển xe ô tô không có giấy phép lái xe | `reviewable` |
| `HR2_0014` | `no_supported_violation` | Không có vi phạm được hỗ trợ từ facts hiện có | `reviewable` |
| `HR2_0015` | `no_supported_violation` | Không có vi phạm được hỗ trợ từ facts hiện có | `reviewable` |
| `HR2_0016` | `no_supported_violation` | Không có vi phạm được hỗ trợ từ facts hiện có | `ambiguous_but_reviewable` |
| `HR2_0017` | `violation_supported` | Điều khiển xe mô tô không có giấy phép lái xe | `ambiguous_but_reviewable` |
| `HR2_0018` | `violation_supported` | Điều khiển xe ô tô không có giấy phép lái xe | `reviewable` |
| `HR2_0019` | `no_supported_violation` | Không có vi phạm được hỗ trợ từ facts hiện có | `ambiguous_but_reviewable` |
| `HR2_0020` | `violation_supported` | Điều khiển xe gắn máy có nồng độ cồn trong hơi thở vượt quá 0,4 mg/l | `ambiguous_but_reviewable` |
| `HR2_0021` | `violation_supported` | Điều khiển xe mô tô đi vào/đi trên đường cao tốc | `generation_defect` |
| `HR2_0022` | `no_supported_violation` | Không có vi phạm được hỗ trợ từ facts hiện có | `reviewable` |
| `HR2_0023` | `violation_supported` | Điều khiển xe ô tô với giấy phép lái xe không còn hiệu lực | `reviewable` |
| `HR2_0024` | `violation_supported` | Điều khiển xe mô tô với giấy phép lái xe không còn hiệu lực | `ambiguous_but_reviewable` |
| `HR2_0025` | `no_supported_violation` | Không có vi phạm được hỗ trợ từ facts hiện có | `reviewable` |

## 3. Các sanction/citation đáng chú ý

- Ô tô, cồn 0,15 mg/l (`HR2_0002`): NĐ 168 Điều 6 khoản 6 điểm c, **6–8 triệu**, trừ **4 điểm**.
- Ô tô, 66/50 km/h (`HR2_0011`): Điều 6 khoản 5 điểm đ, **4–6 triệu**, trừ **2 điểm**.
- Ô tô, cầm và dùng điện thoại khi xe di chuyển (`HR2_0011`): Điều 6 khoản 5 điểm h, **4–6 triệu**, trừ **4 điểm**.
- Mô tô, cồn 0,35 mg/l (`HR2_0012`): Điều 7 khoản 8 điểm b, **6–8 triệu**, trừ **10 điểm**.
- Mô tô trên cao tốc (`HR2_0001`, `HR2_0012`, `HR2_0021`): Điều 7 khoản 7 điểm b, **4–6 triệu**, trừ **6 điểm**.
- Ô tô không có GPLX (`HR2_0013`, `HR2_0018`): Điều 18 khoản 9 điểm b, **18–20 triệu**.
- Ô tô dùng GPLX không còn hiệu lực (`HR2_0023`): Điều 18 khoản 9 điểm b, **18–20 triệu**.
- Xe gắn máy, cồn 0,55 mg/l (`HR2_0020`): Điều 7 khoản 9 điểm d, **8–10 triệu**; không có trừ điểm theo khoản 13 cho nhánh này, nhưng khoản 12 điểm c quy định tước quyền sử dụng GPLX **22–24 tháng** nếu có GPLX thuộc diện áp dụng.

## 4. Freeze và tính toàn vẹn

- Reviewer: `R02`
- Pass: `first_pass`
- `guideline_version`: `0.2` cho đủ 25/25 record
- Không sửa guideline giữa chừng.
- Không dùng Source Gold, Rule Engine output, expected labels, split, target_concept hay kết luận của reviewer khác làm căn cứ quyết định.
- File first-pass: `R02_pilot_v0.2_first_pass.jsonl`
- SHA-256: `f610c7e1760bb490e7a61a91a44d36a23c43e0cd6b22796b856c5f9baef0c1d5`
- Sau khi hoàn tất kiểm tra cú pháp và đủ 25 record, first-pass được đặt read-only để tránh ghi đè. Mọi đính chính sau submit phải tạo file revision mới.
