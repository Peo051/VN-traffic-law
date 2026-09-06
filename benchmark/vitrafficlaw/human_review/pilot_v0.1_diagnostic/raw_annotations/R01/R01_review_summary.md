# R01 — Pilot Human Review (25/25 cases)

## 1. Phản biện độc lập trước khi chốt

- Không sử dụng Source Gold, Rule Engine, expected labels hoặc annotation R02. Tên `case_id` chỉ được xem là mã định danh, không dùng để bổ sung facts bị thiếu.
- `UNKNOWN ≠ FALSE`: fact không xuất hiện trong scenario được đưa vào `missing_facts`, không biến thành phủ định.
- Không ép sanction khi normative violation có thể nhận diện nhưng facts chưa đủ để chọn đúng điều khoản/mức phạt.
- Citation ghi theo tên văn bản pháp lý tự nhiên, Điều/Khoản/Điểm; không dùng internal dataset IDs.

## 2. Kết quả tổng quan

| Kết quả | Số case |
|---|---:|
| `violation` | 11 |
| `multiple_violations` | 1 |
| `no_violation` | 3 |
| `insufficient_facts` | 10 |

- Ambiguous: **11/25**.
- Cần source check bổ sung cho sanction mapping: **1/25**.

## 3. Review chi tiết 14 tiêu chí

### 1. `CASE_THRESH_ALCOHOL_BREATH_0_40`

1. **Scenario có rõ không?** Có, đủ rõ cho phân loại.
2. **Actor:** tài xế xe ô tô con 5 chỗ.
3. **Vehicle / applicable:** xe ô tô con 5 chỗ; Có — áp dụng nhóm quy tắc cho ô tô.
4. **Facts thực sự có trong scenario:** event_date=2025-05-15; location=Km 85+200 Quốc lộ 1A, Ninh Bình; breath_alcohol_mg_per_l=0.4; measurement=máy đo nồng độ cồn chuyên dụng
5. **Thiếu fact quan trọng:** Không có fact trọng yếu bị thiếu cho kết luận đã chọn.
6. **Có vi phạm hay không?** `violation`.
7. **Violation concept:** Điều khiển ô tô có nồng độ cồn trong khí thở vượt 0,25 đến 0,4 mg/L
8. **Temporal applicability:** `applicable`.
9. **Normative legal basis:** Luật 36/2024/QH15, Điều 9, Khoản 2.
10. **Sanction legal basis:** Nghị định 168/2024/NĐ-CP, Điều 6, Khoản 9, Điểm a; Nghị định 168/2024/NĐ-CP, Điều 6, Khoản 16, Điểm d.
11. **Fine min/max:** 18.000.000–20.000.000 VND.
12. **License points:** 10.
13. **Confidence:** scenario=3/3; legal_decision=3/3.
14. **Ambiguity:** Không.
**Reviewer note:** Phản biện ngưỡng: 0,4 mg/L không thuộc mức “vượt quá 0,4”; đây là giá trị biên trên của Điểm a Khoản 9 Điều 6. Kết luận: có vi phạm, phạt 18–20 triệu đồng và trừ 10 điểm GPLX.

### 2. `CASE_SRC_GOLD_GOLD_INSUFFICIENT_FACTS_SPEED`

1. **Scenario có rõ không?** Scenario mô tả sự kiện rõ, nhưng còn ambiguity pháp lý/material fact.
2. **Actor:** người điều khiển xe ô tô con 4 chỗ.
3. **Vehicle / applicable:** xe ô tô con 4 chỗ; Có — áp dụng nhóm quy tắc cho ô tô.
4. **Facts thực sự có trong scenario:** event_date=2025-06-01; location=đường tránh thành phố Vinh, Nghệ An; speed_above_limit=Có
5. **Thiếu fact quan trọng:** tốc độ xe thực tế; tốc độ tối đa áp dụng hoặc số km/h vượt quá
6. **Có vi phạm hay không?** `insufficient_facts`.
7. **Violation concept:** Vượt tốc độ quy định nhưng chưa xác định mức vượt
8. **Temporal applicability:** `applicable`.
9. **Normative legal basis:** Luật 36/2024/QH15, Điều 12, Khoản 1.
10. **Sanction legal basis:** Nghị định 168/2024/NĐ-CP, Điều 6, Khoản 3, Điểm a (vượt 5 đến dưới 10 km/h); Nghị định 168/2024/NĐ-CP, Điều 6, Khoản 5, Điểm đ (vượt 10 đến 20 km/h); Nghị định 168/2024/NĐ-CP, Điều 6, Khoản 6, Điểm a (vượt trên 20 đến 35 km/h); Nghị định 168/2024/NĐ-CP, Điều 6, Khoản 7, Điểm a (vượt trên 35 km/h).
11. **Fine min/max:** Không xác định / không áp dụng.
12. **License points:** Không xác định.
13. **Confidence:** scenario=3/3; legal_decision=2/3.
14. **Ambiguity:** Có — Scenario khẳng định xe nhanh hơn tốc độ quy định nhưng không cho biết mức vượt; không thể xác định có đạt ngưỡng xử phạt 5 km/h hay thuộc khung nào..
**Reviewer note:** Trường hợp mạnh nhất chống lại việc gán ngay “speeding có mức phạt”: scenario chỉ xác nhận vượt tốc độ, chưa cho biết vượt bao nhiêu. Nếu mức vượt dưới 5 km/h thì các khung tốc độ tại Điều 6 nêu trên không xác lập mức phạt. Kết luận: đủ để nhận diện vi phạm quy tắc tốc độ, nhưng thiếu dữ kiện để quyết định sanction/fine/points.

### 3. `CASE_THRESH_ALCOHOL_BREATH_0_401`

1. **Scenario có rõ không?** Có, đủ rõ cho phân loại.
2. **Actor:** tài xế xe ô tô con 5 chỗ.
3. **Vehicle / applicable:** xe ô tô con 5 chỗ; Có — áp dụng nhóm quy tắc cho ô tô.
4. **Facts thực sự có trong scenario:** event_date=2025-05-15; location=Km 85+200 Quốc lộ 1A, Ninh Bình; breath_alcohol_mg_per_l=0.401; measurement=máy đo nồng độ cồn chuyên dụng
5. **Thiếu fact quan trọng:** Không có fact trọng yếu bị thiếu cho kết luận đã chọn.
6. **Có vi phạm hay không?** `violation`.
7. **Violation concept:** Điều khiển ô tô có nồng độ cồn trong khí thở vượt 0,4 mg/L
8. **Temporal applicability:** `applicable`.
9. **Normative legal basis:** Luật 36/2024/QH15, Điều 9, Khoản 2.
10. **Sanction legal basis:** Nghị định 168/2024/NĐ-CP, Điều 6, Khoản 11, Điểm a; Nghị định 168/2024/NĐ-CP, Điều 6, Khoản 15, Điểm c.
11. **Fine min/max:** 30.000.000–40.000.000 VND.
12. **License points:** 0.
13. **Confidence:** scenario=3/3; legal_decision=3/3.
14. **Ambiguity:** Không.
**Reviewer note:** Giá trị 0,401 mg/L lớn hơn 0,4 nên thuộc Điểm a Khoản 11 Điều 6. Điều khoản này không trừ điểm theo Khoản 16; thay vào đó bị tước quyền sử dụng GPLX 22–24 tháng theo Điểm c Khoản 15. license_points=0 để tránh nhầm “tước GPLX” với “trừ điểm”.

### 4. `CASE_GEN_VIO_CHILD_RESTRAINT_NONCOMPLIANCE_03`

1. **Scenario có rõ không?** Không đủ rõ để xác định hành vi vi phạm.
2. **Actor:** Không được nêu/xác định trong scenario.
3. **Vehicle / applicable:** xe ô tô bán tải; Có — áp dụng nhóm quy tắc cho ô tô.
4. **Facts thực sự có trong scenario:** event_date=2026-02-14; vehicle_observed=xe ô tô bán tải; authority_checked_vehicle=Có
5. **Thiếu fact quan trọng:** người thực hiện hành vi/actor; hành vi cụ thể của người điều khiển; nếu đánh giá an toàn trẻ em: có chở trẻ em hay không, tuổi, chiều cao, vị trí ngồi, việc sử dụng thiết bị an toàn và loại xe có một hàng ghế hay không
6. **Có vi phạm hay không?** `insufficient_facts`.
7. **Violation concept:** Không chọn violation concept.
8. **Temporal applicability:** `applicable`.
9. **Normative legal basis:** Không chọn căn cứ.
10. **Sanction legal basis:** Không chọn căn cứ.
11. **Fine min/max:** Không xác định / không áp dụng.
12. **License points:** Không xác định.
13. **Confidence:** scenario=1/3; legal_decision=2/3.
14. **Ambiguity:** Có — Scenario chỉ nói cơ quan chức năng kiểm tra phương tiện và ghi nhận “các thông số vận hành”, không nêu bất kỳ hành vi vi phạm cụ thể nào. Không được suy facts từ tên case..
**Reviewer note:** Trường hợp mạnh nhất chống lại nhãn gợi ý từ case_id: chính scenario không có fact về trẻ em, vị trí ngồi hay thiết bị an toàn, thậm chí không xác định actor. Tên case chỉ là mã định danh và không được dùng để bổ sung facts. Kết luận: insufficient_facts; không chọn violation concept, fine hoặc points.

### 5. `CASE_CONF_ILLEGAL_PARKING`

1. **Scenario có rõ không?** Có, đủ rõ cho phân loại.
2. **Actor:** tài xế xe ô tô con 5 chỗ.
3. **Vehicle / applicable:** xe ô tô con 5 chỗ; Có — áp dụng nhóm quy tắc cho ô tô.
4. **Facts thực sự có trong scenario:** event_date=2025-06-10; location=Km 85+200 Quốc lộ 1A, Ninh Bình; vehicle_parked=Có; sign=P.131 Cấm đỗ xe; driver_left_driving_position=Có
5. **Thiếu fact quan trọng:** Không có fact trọng yếu bị thiếu cho kết luận đã chọn.
6. **Có vi phạm hay không?** `violation`.
7. **Violation concept:** Đỗ xe tại nơi có biển P.131 Cấm đỗ xe
8. **Temporal applicability:** `applicable`.
9. **Normative legal basis:** Luật 36/2024/QH15, Điều 10, Khoản 1; Luật 36/2024/QH15, Điều 11, Khoản 1; QCVN 41:2024/BGTVT, Điều Phụ lục B, Khoản B.31.
10. **Sanction legal basis:** Nghị định 168/2024/NĐ-CP, Điều 6, Khoản 3, Điểm e.
11. **Fine min/max:** 800.000–1.000.000 VND.
12. **License points:** 0.
13. **Confidence:** scenario=3/3; legal_decision=3/3.
14. **Ambiguity:** Không.
**Reviewer note:** Scenario nêu rõ “đỗ xe” tại P.131 và tài xế đã rời vị trí lái; không có cơ sở chuyển sang hành vi dừng xe. Kết luận: Điểm e Khoản 3 Điều 6, 800.000–1.000.000 đồng, không trừ điểm.

### 6. `CASE_MISSING_ALCOHOL_COMPLETE`

1. **Scenario có rõ không?** Có, đủ rõ cho phân loại.
2. **Actor:** tài xế xe ô tô con 5 chỗ.
3. **Vehicle / applicable:** xe ô tô con 5 chỗ; Có — áp dụng nhóm quy tắc cho ô tô.
4. **Facts thực sự có trong scenario:** event_date=2025-07-20; location=Km 85+200 Quốc lộ 1A, Ninh Bình; breath_alcohol_mg_per_l=0.32; measurement=máy đo nồng độ cồn chuyên dụng
5. **Thiếu fact quan trọng:** Không có fact trọng yếu bị thiếu cho kết luận đã chọn.
6. **Có vi phạm hay không?** `violation`.
7. **Violation concept:** Điều khiển ô tô có nồng độ cồn trong khí thở vượt 0,25 đến 0,4 mg/L
8. **Temporal applicability:** `applicable`.
9. **Normative legal basis:** Luật 36/2024/QH15, Điều 9, Khoản 2.
10. **Sanction legal basis:** Nghị định 168/2024/NĐ-CP, Điều 6, Khoản 9, Điểm a; Nghị định 168/2024/NĐ-CP, Điều 6, Khoản 16, Điểm d.
11. **Fine min/max:** 18.000.000–20.000.000 VND.
12. **License points:** 10.
13. **Confidence:** scenario=3/3; legal_decision=3/3.
14. **Ambiguity:** Không.
**Reviewer note:** 0,32 mg/L nằm trong khoảng trên 0,25 đến 0,4 mg/L. Kết luận: phạt 18–20 triệu đồng, trừ 10 điểm GPLX.

### 7. `CASE_TEMP_CHILD_FRONT_2025`

1. **Scenario có rõ không?** Có, đủ rõ cho phân loại.
2. **Actor:** người lái xe ô tô 7 chỗ gia đình.
3. **Vehicle / applicable:** xe ô tô 7 chỗ gia đình; Có — áp dụng nhóm quy tắc cho ô tô.
4. **Facts thực sự có trong scenario:** event_date=2025-06-15; location=đường Phạm Văn Đồng, Cầu Giấy, Hà Nội; child_age_years=7; child_height_m=1.2; child_same_row_as_driver=Có; child_safety_device=Không; adult_accompanying_child=Không
5. **Thiếu fact quan trọng:** Không có fact trọng yếu bị thiếu cho kết luận đã chọn.
6. **Có vi phạm hay không?** `no_violation`.
7. **Violation concept:** Không chọn violation concept.
8. **Temporal applicability:** `not_yet_effective`.
9. **Normative legal basis:** Luật 36/2024/QH15, Điều 10, Khoản 3; Luật 36/2024/QH15, Điều 88, Khoản 2.
10. **Sanction legal basis:** Không chọn căn cứ.
11. **Fine min/max:** Không xác định / không áp dụng.
12. **License points:** 0.
13. **Confidence:** scenario=3/3; legal_decision=3/3.
14. **Ambiguity:** Không.
**Reviewer note:** Facts thỏa nội dung quy tắc trẻ em tại Khoản 3 Điều 10, nhưng ngày 15/06/2025 nằm trước thời điểm điều khoản này có hiệu lực. Theo bản Luật 36/2024/QH15 tại thời điểm đó, Khoản 3 Điều 10 có hiệu lực từ 01/01/2026 (sau này còn được sửa mốc thành 01/07/2026). Vì vậy không thể xử phạt hành vi này theo quy tắc đó tại ngày scenario. Việc “không có người lớn ngồi kèm” không phải là fact thay thế cho điều kiện pháp lý của Khoản 3 Điều 10.

### 8. `CASE_MULTI_CAR_LANE_AND_SEATBELT`

1. **Scenario có rõ không?** Có, đủ rõ cho phân loại.
2. **Actor:** tài xế xe ô tô con 4 chỗ.
3. **Vehicle / applicable:** xe ô tô con 4 chỗ; Có — áp dụng nhóm quy tắc cho ô tô.
4. **Facts thực sự có trong scenario:** event_date=2025-08-15; location=đại lộ Võ Văn Kiệt; entered_motorcycle_only_lane=Có; driver_seat_has_seatbelt=Có; driver_seatbelt_worn=Không
5. **Thiếu fact quan trọng:** Không có fact trọng yếu bị thiếu cho kết luận đã chọn.
6. **Có vi phạm hay không?** `multiple_violations`.
7. **Violation concept:** Ô tô đi không đúng làn đường/đi vào làn dành riêng cho mô tô, xe gắn máy; Người lái ô tô không thắt dây đai an toàn tại vị trí có trang bị dây
8. **Temporal applicability:** `applicable`.
9. **Normative legal basis:** Luật 36/2024/QH15, Điều 13, Khoản 4; Luật 36/2024/QH15, Điều 10, Khoản 2.
10. **Sanction legal basis:** Nghị định 168/2024/NĐ-CP, Điều 6, Khoản 5, Điểm b; Nghị định 168/2024/NĐ-CP, Điều 6, Khoản 16, Điểm a; Nghị định 168/2024/NĐ-CP, Điều 6, Khoản 3, Điểm k.
11. **Fine min/max:** wrong_lane: 4.000.000–6.000.000 VND; driver_no_seatbelt: 800.000–1.000.000 VND; tổng nếu xử phạt riêng: 4.800.000–7.000.000 VND.
12. **License points:** 2.
13. **Confidence:** scenario=3/3; legal_decision=3/3.
14. **Ambiguity:** Không.
**Reviewer note:** Hai hành vi độc lập đều có facts rõ. Lỗi sai làn bị phạt 4–6 triệu và trừ 2 điểm; lỗi người lái không thắt dây an toàn bị phạt 800.000–1.000.000 đồng và không có điểm trừ riêng. Nếu xử phạt riêng từng hành vi, tổng khung tiền là 4,8–7 triệu đồng; tổng điểm trừ từ hai hành vi là 2.

### 9. `CASE_GEN_VIO_FAIL_YIELD_TO_PEDESTRIAN_02`

1. **Scenario có rõ không?** Scenario mô tả sự kiện rõ, nhưng còn ambiguity pháp lý/material fact.
2. **Actor:** người điều khiển xe mô tô tay ga.
3. **Vehicle / applicable:** xe mô tô tay ga; Có — áp dụng nhóm quy tắc cho ô tô.
4. **Facts thực sự có trong scenario:** event_date=2025-08-25; location=đường Phạm Văn Đồng, Cầu Giấy, Hà Nội; pedestrian_crossing_at_marked_crosswalk=Có; driver_failed_to_reduce_speed=Có; driver_failed_to_yield=Có
5. **Thiếu fact quan trọng:** có hay không hành vi chuyển hướng tại thời điểm không nhường người đi bộ
6. **Có vi phạm hay không?** `violation`.
7. **Violation concept:** Không giảm tốc độ/không nhường để bảo đảm an toàn khi người đi bộ đang qua đường tại vạch qua đường
8. **Temporal applicability:** `applicable`.
9. **Normative legal basis:** Luật 36/2024/QH15, Điều 12, Khoản 3, Điểm a.
10. **Sanction legal basis:** Không chọn căn cứ.
11. **Fine min/max:** Không xác định / không áp dụng.
12. **License points:** Không xác định.
13. **Confidence:** scenario=3/3; legal_decision=2/3.
14. **Ambiguity:** Có — Normative breach theo Điều 12(3)(a) rõ, nhưng scenario không nói người điều khiển đang chuyển hướng. Do đó không đủ căn cứ áp trực tiếp Điểm b Khoản 5 Điều 7 Nghị định 168, vì điều khoản đó yêu cầu “chuyển hướng”..
**Reviewer note:** Phản biện quan trọng: không được tự thêm fact “chuyển hướng”. Điều 12(3)(a) xác lập nghĩa vụ giảm tốc/dừng để bảo đảm an toàn, nên có normative violation. Tuy nhiên sanction tương ứng chưa được xác định chắc chắn từ scenario và corpus: Điểm b Khoản 5 Điều 7 NĐ 168 chỉ áp khi chuyển hướng. Giữ fine/points=null và needs_source_check=true thay vì ép khung 1–2 triệu, 2 điểm.

### 10. `CASE_CONF_INVALID_DRIVER_LICENSE`

1. **Scenario có rõ không?** Chỉ rõ một phần; còn chi tiết trọng yếu chưa xác định.
2. **Actor:** tài xế xe ô tô con 5 chỗ.
3. **Vehicle / applicable:** xe ô tô con 5 chỗ; Có — áp dụng nhóm quy tắc cho ô tô.
4. **Facts thực sự có trong scenario:** event_date=2025-06-10; location=Km 85+200 Quốc lộ 1A, Ninh Bình; could_not_present_valid_driver_license=Có
5. **Thiếu fact quan trọng:** tài xế thực tế có GPLX hay không; nếu có: hạng GPLX; nếu có: thời hạn/hết hạn bao lâu; GPLX có do cơ quan có thẩm quyền cấp hay bị tẩy xóa/không còn hiệu lực hay không; việc xuất trình có thể thực hiện qua thông tin điện tử tích hợp hay không
6. **Có vi phạm hay không?** `insufficient_facts`.
7. **Violation concept:** Không chọn violation concept.
8. **Temporal applicability:** `applicable`.
9. **Normative legal basis:** Luật 36/2024/QH15, Điều 56, Khoản 1; Luật 36/2024/QH15, Điều 56, Khoản 3.
10. **Sanction legal basis:** Không chọn căn cứ.
11. **Fine min/max:** Không xác định / không áp dụng.
12. **License points:** Không xác định.
13. **Confidence:** scenario=2/3; legal_decision=2/3.
14. **Ambiguity:** Có — “Không xuất trình được GPLX hợp lệ” có thể là không mang/không xuất trình, không có GPLX, GPLX hết hạn, sai hạng, không hợp lệ hoặc không còn hiệu lực; mỗi trường hợp có hậu quả xử phạt khác nhau..
**Reviewer note:** Không đồng nhất “không xuất trình được GPLX hợp lệ” với “không có GPLX”. NĐ 168 phân biệt nhiều trường hợp: không mang/không xuất trình, hết hạn dưới 1 năm, sai hạng/hết hạn từ 1 năm, không có, không hợp lệ... Scenario chưa phân biệt được. Kết luận: insufficient_facts, không chọn fine/points.

### 11. `CASE_CONF_ILLEGAL_STOPPING`

1. **Scenario có rõ không?** Có, đủ rõ cho phân loại.
2. **Actor:** người điều khiển xe ô tô con 5 chỗ.
3. **Vehicle / applicable:** xe ô tô con 5 chỗ; Có — áp dụng nhóm quy tắc cho ô tô.
4. **Facts thực sự có trong scenario:** event_date=2025-06-10; location=Km 85+200 Quốc lộ 1A, Ninh Bình; vehicle_stopped=Có; sign=P.130 Cấm dừng xe và đỗ xe; obstructed_traffic_flow=Có
5. **Thiếu fact quan trọng:** có gây ùn tắc giao thông hay không (scenario chỉ nêu gây cản trở dòng phương tiện)
6. **Có vi phạm hay không?** `violation`.
7. **Violation concept:** Dừng xe tại nơi có biển P.130 Cấm dừng xe và đỗ xe
8. **Temporal applicability:** `applicable`.
9. **Normative legal basis:** Luật 36/2024/QH15, Điều 10, Khoản 1; Luật 36/2024/QH15, Điều 11, Khoản 1; QCVN 41:2024/BGTVT, Điều Phụ lục B, Khoản B.30.
10. **Sanction legal basis:** Nghị định 168/2024/NĐ-CP, Điều 6, Khoản 2, Điểm đ.
11. **Fine min/max:** 600.000–800.000 VND.
12. **License points:** 0.
13. **Confidence:** scenario=3/3; legal_decision=3/3.
14. **Ambiguity:** Không.
**Reviewer note:** Scenario nói “gây cản trở dòng phương tiện”, nhưng không nói “gây ùn tắc giao thông”. Không được nâng sang Điểm k Khoản 5 Điều 6 chỉ từ chữ “cản trở”. Căn cứ trực tiếp là Điểm đ Khoản 2 Điều 6: 600.000–800.000 đồng, không trừ điểm.

### 12. `CASE_CONF_NO_DRIVER_LICENSE`

1. **Scenario có rõ không?** Có, đủ rõ cho phân loại.
2. **Actor:** người điều khiển xe ô tô con 5 chỗ.
3. **Vehicle / applicable:** xe ô tô con 5 chỗ; Có — áp dụng nhóm quy tắc cho ô tô.
4. **Facts thực sự có trong scenario:** event_date=2025-06-10; location=Km 85+200 Quốc lộ 1A, Ninh Bình; driver_admits_never_issued_license=Có
5. **Thiếu fact quan trọng:** Không có fact trọng yếu bị thiếu cho kết luận đã chọn.
6. **Có vi phạm hay không?** `violation`.
7. **Violation concept:** Điều khiển ô tô không có giấy phép lái xe
8. **Temporal applicability:** `applicable`.
9. **Normative legal basis:** Luật 36/2024/QH15, Điều 9, Khoản 1; Luật 36/2024/QH15, Điều 56, Khoản 1.
10. **Sanction legal basis:** Nghị định 168/2024/NĐ-CP, Điều 18, Khoản 9, Điểm b.
11. **Fine min/max:** 18.000.000–20.000.000 VND.
12. **License points:** 0.
13. **Confidence:** scenario=3/3; legal_decision=3/3.
14. **Ambiguity:** Không.
**Reviewer note:** “Chưa từng được cấp GPLX” là fact đủ rõ để phân biệt với không mang giấy hoặc hết hạn. Kết luận: Điểm b Khoản 9 Điều 18, phạt 18–20 triệu đồng; không có điểm để trừ vì người vi phạm không có GPLX hợp lệ.

### 13. `CASE_CONF_WRONG_CLASS_LICENSE`

1. **Scenario có rõ không?** Có, đủ rõ cho phân loại.
2. **Actor:** người điều khiển xe ô tô con 5 chỗ.
3. **Vehicle / applicable:** xe ô tô con 5 chỗ; Có — áp dụng nhóm quy tắc cho ô tô.
4. **Facts thực sự có trong scenario:** event_date=2025-06-10; location=Km 85+200 Quốc lộ 1A, Ninh Bình; has_driver_license=Có; license_wrong_class_for_vehicle=Có
5. **Thiếu fact quan trọng:** Không có fact trọng yếu bị thiếu cho kết luận đã chọn.
6. **Có vi phạm hay không?** `violation`.
7. **Violation concept:** Có GPLX nhưng không phù hợp với loại xe đang điều khiển
8. **Temporal applicability:** `applicable`.
9. **Normative legal basis:** Luật 36/2024/QH15, Điều 56, Khoản 1.
10. **Sanction legal basis:** Nghị định 168/2024/NĐ-CP, Điều 18, Khoản 9, Điểm a.
11. **Fine min/max:** 18.000.000–20.000.000 VND.
12. **License points:** 0.
13. **Confidence:** scenario=3/3; legal_decision=3/3.
14. **Ambiguity:** Không.
**Reviewer note:** Scenario xác định chính xác fact “GPLX không phù hợp với loại phương tiện”. Kết luận: Điểm a Khoản 9 Điều 18, phạt 18–20 triệu đồng; không có quy định trừ điểm cho hành vi này tại Khoản 12 Điều 18.

### 14. `CASE_CONF_WRONG_DIRECTION`

1. **Scenario có rõ không?** Có, đủ rõ cho phân loại.
2. **Actor:** người điều khiển xe ô tô con 5 chỗ.
3. **Vehicle / applicable:** xe ô tô con 5 chỗ; Có — áp dụng nhóm quy tắc cho ô tô.
4. **Facts thực sự có trong scenario:** event_date=2025-06-10; location=Km 85+200 Quốc lộ 1A, Ninh Bình; wrong_way_on_one_way_road=Có; one_way_sign_applies_to_vehicle=Có
5. **Thiếu fact quan trọng:** Không có fact trọng yếu bị thiếu cho kết luận đã chọn.
6. **Có vi phạm hay không?** `violation`.
7. **Violation concept:** Đi ngược chiều của đường một chiều
8. **Temporal applicability:** `applicable`.
9. **Normative legal basis:** Luật 36/2024/QH15, Điều 10, Khoản 1; Luật 36/2024/QH15, Điều 11, Khoản 1.
10. **Sanction legal basis:** Nghị định 168/2024/NĐ-CP, Điều 6, Khoản 9, Điểm d; Nghị định 168/2024/NĐ-CP, Điều 6, Khoản 16, Điểm b.
11. **Fine min/max:** 18.000.000–20.000.000 VND.
12. **License points:** 4.
13. **Confidence:** scenario=3/3; legal_decision=3/3.
14. **Ambiguity:** Không.
**Reviewer note:** Facts đủ rõ và không nêu tình huống xe ưu tiên làm nhiệm vụ khẩn cấp. Kết luận: Điểm d Khoản 9 Điều 6, 18–20 triệu đồng; trừ 4 điểm theo Điểm b Khoản 16.

### 15. `CASE_CONF_WRONG_LANE`

1. **Scenario có rõ không?** Có, đủ rõ cho phân loại.
2. **Actor:** người điều khiển xe ô tô con 5 chỗ.
3. **Vehicle / applicable:** xe ô tô con 5 chỗ; Có — áp dụng nhóm quy tắc cho ô tô.
4. **Facts thực sự có trong scenario:** event_date=2025-06-10; location=Km 85+200 Quốc lộ 1A, Ninh Bình; road_has_multiple_marked_lanes=Có; lane_signage_present=Có; vehicle_in_wrong_designated_lane=Có
5. **Thiếu fact quan trọng:** Không có fact trọng yếu bị thiếu cho kết luận đã chọn.
6. **Có vi phạm hay không?** `violation`.
7. **Violation concept:** Đi không đúng làn đường quy định dành cho loại phương tiện
8. **Temporal applicability:** `applicable`.
9. **Normative legal basis:** Luật 36/2024/QH15, Điều 10, Khoản 1; Luật 36/2024/QH15, Điều 13, Khoản 2; Luật 36/2024/QH15, Điều 13, Khoản 4.
10. **Sanction legal basis:** Nghị định 168/2024/NĐ-CP, Điều 6, Khoản 5, Điểm b; Nghị định 168/2024/NĐ-CP, Điều 6, Khoản 16, Điểm a.
11. **Fine min/max:** 4.000.000–6.000.000 VND.
12. **License points:** 2.
13. **Confidence:** scenario=3/3; legal_decision=3/3.
14. **Ambiguity:** Không.
**Reviewer note:** Scenario xác định làn được phân chia bằng vạch và biển phân làn, và xe đi sai làn dành cho loại phương tiện. Kết luận: Điểm b Khoản 5 Điều 6, 4–6 triệu đồng; trừ 2 điểm.

### 16. `CASE_GEN_VIO_CHILD_RESTRAINT_NONCOMPLIANCE_04`

1. **Scenario có rõ không?** Không đủ rõ để xác định hành vi vi phạm.
2. **Actor:** Không được nêu/xác định trong scenario.
3. **Vehicle / applicable:** xe ô tô con 4 chỗ; Có — áp dụng nhóm quy tắc cho ô tô.
4. **Facts thực sự có trong scenario:** event_date=2026-10-05; vehicle_observed=xe ô tô con 4 chỗ; authority_checked_vehicle=Có
5. **Thiếu fact quan trọng:** người thực hiện hành vi/actor; hành vi cụ thể của người điều khiển; nếu đánh giá an toàn trẻ em: có chở trẻ em hay không, tuổi, chiều cao, vị trí ngồi, việc sử dụng thiết bị an toàn và loại xe có một hàng ghế hay không
6. **Có vi phạm hay không?** `insufficient_facts`.
7. **Violation concept:** Không chọn violation concept.
8. **Temporal applicability:** `applicable`.
9. **Normative legal basis:** Không chọn căn cứ.
10. **Sanction legal basis:** Không chọn căn cứ.
11. **Fine min/max:** Không xác định / không áp dụng.
12. **License points:** Không xác định.
13. **Confidence:** scenario=1/3; legal_decision=2/3.
14. **Ambiguity:** Có — Scenario chỉ nói cơ quan chức năng kiểm tra phương tiện và ghi nhận “các thông số vận hành”, không nêu bất kỳ hành vi vi phạm cụ thể nào. Không được suy facts từ tên case..
**Reviewer note:** Trường hợp mạnh nhất chống lại nhãn gợi ý từ case_id: chính scenario không có fact về trẻ em, vị trí ngồi hay thiết bị an toàn, thậm chí không xác định actor. Tên case chỉ là mã định danh và không được dùng để bổ sung facts. Kết luận: insufficient_facts; không chọn violation concept, fine hoặc points.

### 17. `CASE_GEN_VIO_CHILD_RESTRAINT_NONCOMPLIANCE_07`

1. **Scenario có rõ không?** Không đủ rõ để xác định hành vi vi phạm.
2. **Actor:** Không được nêu/xác định trong scenario.
3. **Vehicle / applicable:** xe ô tô bán tải; Có — áp dụng nhóm quy tắc cho ô tô.
4. **Facts thực sự có trong scenario:** event_date=2026-02-14; vehicle_observed=xe ô tô bán tải; authority_checked_vehicle=Có
5. **Thiếu fact quan trọng:** người thực hiện hành vi/actor; hành vi cụ thể của người điều khiển; nếu đánh giá an toàn trẻ em: có chở trẻ em hay không, tuổi, chiều cao, vị trí ngồi, việc sử dụng thiết bị an toàn và loại xe có một hàng ghế hay không
6. **Có vi phạm hay không?** `insufficient_facts`.
7. **Violation concept:** Không chọn violation concept.
8. **Temporal applicability:** `applicable`.
9. **Normative legal basis:** Không chọn căn cứ.
10. **Sanction legal basis:** Không chọn căn cứ.
11. **Fine min/max:** Không xác định / không áp dụng.
12. **License points:** Không xác định.
13. **Confidence:** scenario=1/3; legal_decision=2/3.
14. **Ambiguity:** Có — Scenario chỉ nói cơ quan chức năng kiểm tra phương tiện và ghi nhận “các thông số vận hành”, không nêu bất kỳ hành vi vi phạm cụ thể nào. Không được suy facts từ tên case..
**Reviewer note:** Trường hợp mạnh nhất chống lại nhãn gợi ý từ case_id: chính scenario không có fact về trẻ em, vị trí ngồi hay thiết bị an toàn, thậm chí không xác định actor. Tên case chỉ là mã định danh và không được dùng để bổ sung facts. Kết luận: insufficient_facts; không chọn violation concept, fine hoặc points.

### 18. `CASE_GEN_VIO_CHILD_RESTRAINT_NONCOMPLIANCE_11`

1. **Scenario có rõ không?** Không đủ rõ để xác định hành vi vi phạm.
2. **Actor:** Không được nêu/xác định trong scenario.
3. **Vehicle / applicable:** xe ô tô bán tải; Có — áp dụng nhóm quy tắc cho ô tô.
4. **Facts thực sự có trong scenario:** event_date=2026-02-14; vehicle_observed=xe ô tô bán tải; authority_checked_vehicle=Có
5. **Thiếu fact quan trọng:** người thực hiện hành vi/actor; hành vi cụ thể của người điều khiển; nếu đánh giá an toàn trẻ em: có chở trẻ em hay không, tuổi, chiều cao, vị trí ngồi, việc sử dụng thiết bị an toàn và loại xe có một hàng ghế hay không
6. **Có vi phạm hay không?** `insufficient_facts`.
7. **Violation concept:** Không chọn violation concept.
8. **Temporal applicability:** `applicable`.
9. **Normative legal basis:** Không chọn căn cứ.
10. **Sanction legal basis:** Không chọn căn cứ.
11. **Fine min/max:** Không xác định / không áp dụng.
12. **License points:** Không xác định.
13. **Confidence:** scenario=1/3; legal_decision=2/3.
14. **Ambiguity:** Có — Scenario chỉ nói cơ quan chức năng kiểm tra phương tiện và ghi nhận “các thông số vận hành”, không nêu bất kỳ hành vi vi phạm cụ thể nào. Không được suy facts từ tên case..
**Reviewer note:** Trường hợp mạnh nhất chống lại nhãn gợi ý từ case_id: chính scenario không có fact về trẻ em, vị trí ngồi hay thiết bị an toàn, thậm chí không xác định actor. Tên case chỉ là mã định danh và không được dùng để bổ sung facts. Kết luận: insufficient_facts; không chọn violation concept, fine hoặc points.

### 19. `CASE_GEN_VIO_CHILD_RESTRAINT_NONCOMPLIANCE_12`

1. **Scenario có rõ không?** Không đủ rõ để xác định hành vi vi phạm.
2. **Actor:** Không được nêu/xác định trong scenario.
3. **Vehicle / applicable:** xe ô tô con 4 chỗ; Có — áp dụng nhóm quy tắc cho ô tô.
4. **Facts thực sự có trong scenario:** event_date=2026-10-05; vehicle_observed=xe ô tô con 4 chỗ; authority_checked_vehicle=Có
5. **Thiếu fact quan trọng:** người thực hiện hành vi/actor; hành vi cụ thể của người điều khiển; nếu đánh giá an toàn trẻ em: có chở trẻ em hay không, tuổi, chiều cao, vị trí ngồi, việc sử dụng thiết bị an toàn và loại xe có một hàng ghế hay không
6. **Có vi phạm hay không?** `insufficient_facts`.
7. **Violation concept:** Không chọn violation concept.
8. **Temporal applicability:** `applicable`.
9. **Normative legal basis:** Không chọn căn cứ.
10. **Sanction legal basis:** Không chọn căn cứ.
11. **Fine min/max:** Không xác định / không áp dụng.
12. **License points:** Không xác định.
13. **Confidence:** scenario=1/3; legal_decision=2/3.
14. **Ambiguity:** Có — Scenario chỉ nói cơ quan chức năng kiểm tra phương tiện và ghi nhận “các thông số vận hành”, không nêu bất kỳ hành vi vi phạm cụ thể nào. Không được suy facts từ tên case..
**Reviewer note:** Trường hợp mạnh nhất chống lại nhãn gợi ý từ case_id: chính scenario không có fact về trẻ em, vị trí ngồi hay thiết bị an toàn, thậm chí không xác định actor. Tên case chỉ là mã định danh và không được dùng để bổ sung facts. Kết luận: insufficient_facts; không chọn violation concept, fine hoặc points.

### 20. `CASE_GEN_VIO_CHILD_RESTRAINT_NONCOMPLIANCE_16`

1. **Scenario có rõ không?** Không đủ rõ để xác định hành vi vi phạm.
2. **Actor:** Không được nêu/xác định trong scenario.
3. **Vehicle / applicable:** xe ô tô con 4 chỗ; Có — áp dụng nhóm quy tắc cho ô tô.
4. **Facts thực sự có trong scenario:** event_date=2026-10-05; vehicle_observed=xe ô tô con 4 chỗ; authority_checked_vehicle=Có
5. **Thiếu fact quan trọng:** người thực hiện hành vi/actor; hành vi cụ thể của người điều khiển; nếu đánh giá an toàn trẻ em: có chở trẻ em hay không, tuổi, chiều cao, vị trí ngồi, việc sử dụng thiết bị an toàn và loại xe có một hàng ghế hay không
6. **Có vi phạm hay không?** `insufficient_facts`.
7. **Violation concept:** Không chọn violation concept.
8. **Temporal applicability:** `applicable`.
9. **Normative legal basis:** Không chọn căn cứ.
10. **Sanction legal basis:** Không chọn căn cứ.
11. **Fine min/max:** Không xác định / không áp dụng.
12. **License points:** Không xác định.
13. **Confidence:** scenario=1/3; legal_decision=2/3.
14. **Ambiguity:** Có — Scenario chỉ nói cơ quan chức năng kiểm tra phương tiện và ghi nhận “các thông số vận hành”, không nêu bất kỳ hành vi vi phạm cụ thể nào. Không được suy facts từ tên case..
**Reviewer note:** Trường hợp mạnh nhất chống lại nhãn gợi ý từ case_id: chính scenario không có fact về trẻ em, vị trí ngồi hay thiết bị an toàn, thậm chí không xác định actor. Tên case chỉ là mã định danh và không được dùng để bổ sung facts. Kết luận: insufficient_facts; không chọn violation concept, fine hoặc points.

### 21. `CASE_GEN_VIO_CHILD_RESTRAINT_NONCOMPLIANCE_19`

1. **Scenario có rõ không?** Không đủ rõ để xác định hành vi vi phạm.
2. **Actor:** Không được nêu/xác định trong scenario.
3. **Vehicle / applicable:** xe ô tô bán tải; Có — áp dụng nhóm quy tắc cho ô tô.
4. **Facts thực sự có trong scenario:** event_date=2026-02-14; vehicle_observed=xe ô tô bán tải; authority_checked_vehicle=Có
5. **Thiếu fact quan trọng:** người thực hiện hành vi/actor; hành vi cụ thể của người điều khiển; nếu đánh giá an toàn trẻ em: có chở trẻ em hay không, tuổi, chiều cao, vị trí ngồi, việc sử dụng thiết bị an toàn và loại xe có một hàng ghế hay không
6. **Có vi phạm hay không?** `insufficient_facts`.
7. **Violation concept:** Không chọn violation concept.
8. **Temporal applicability:** `applicable`.
9. **Normative legal basis:** Không chọn căn cứ.
10. **Sanction legal basis:** Không chọn căn cứ.
11. **Fine min/max:** Không xác định / không áp dụng.
12. **License points:** Không xác định.
13. **Confidence:** scenario=1/3; legal_decision=2/3.
14. **Ambiguity:** Có — Scenario chỉ nói cơ quan chức năng kiểm tra phương tiện và ghi nhận “các thông số vận hành”, không nêu bất kỳ hành vi vi phạm cụ thể nào. Không được suy facts từ tên case..
**Reviewer note:** Trường hợp mạnh nhất chống lại nhãn gợi ý từ case_id: chính scenario không có fact về trẻ em, vị trí ngồi hay thiết bị an toàn, thậm chí không xác định actor. Tên case chỉ là mã định danh và không được dùng để bổ sung facts. Kết luận: insufficient_facts; không chọn violation concept, fine hoặc points.

### 22. `CASE_GEN_VIO_CHILD_RESTRAINT_NONCOMPLIANCE_20`

1. **Scenario có rõ không?** Không đủ rõ để xác định hành vi vi phạm.
2. **Actor:** Không được nêu/xác định trong scenario.
3. **Vehicle / applicable:** xe ô tô con 4 chỗ; Có — áp dụng nhóm quy tắc cho ô tô.
4. **Facts thực sự có trong scenario:** event_date=2026-10-05; vehicle_observed=xe ô tô con 4 chỗ; authority_checked_vehicle=Có
5. **Thiếu fact quan trọng:** người thực hiện hành vi/actor; hành vi cụ thể của người điều khiển; nếu đánh giá an toàn trẻ em: có chở trẻ em hay không, tuổi, chiều cao, vị trí ngồi, việc sử dụng thiết bị an toàn và loại xe có một hàng ghế hay không
6. **Có vi phạm hay không?** `insufficient_facts`.
7. **Violation concept:** Không chọn violation concept.
8. **Temporal applicability:** `applicable`.
9. **Normative legal basis:** Không chọn căn cứ.
10. **Sanction legal basis:** Không chọn căn cứ.
11. **Fine min/max:** Không xác định / không áp dụng.
12. **License points:** Không xác định.
13. **Confidence:** scenario=1/3; legal_decision=2/3.
14. **Ambiguity:** Có — Scenario chỉ nói cơ quan chức năng kiểm tra phương tiện và ghi nhận “các thông số vận hành”, không nêu bất kỳ hành vi vi phạm cụ thể nào. Không được suy facts từ tên case..
**Reviewer note:** Trường hợp mạnh nhất chống lại nhãn gợi ý từ case_id: chính scenario không có fact về trẻ em, vị trí ngồi hay thiết bị an toàn, thậm chí không xác định actor. Tên case chỉ là mã định danh và không được dùng để bổ sung facts. Kết luận: insufficient_facts; không chọn violation concept, fine hoặc points.

### 23. `CASE_GEN_VIO_EXPRESSWAY_EMERGENCY_LANE_MISUSE_01`

1. **Scenario có rõ không?** Có, đủ rõ cho phân loại.
2. **Actor:** người điều khiển xe ô tô con 5 chỗ.
3. **Vehicle / applicable:** xe ô tô con 5 chỗ; Có — áp dụng nhóm quy tắc cho ô tô.
4. **Facts thực sự có trong scenario:** event_date=2025-03-12; location=Km 85+200 Quốc lộ 1A, Ninh Bình; correct_lane=Có; correct_one_way_direction=Có
5. **Thiếu fact quan trọng:** Không có fact trọng yếu bị thiếu cho kết luận đã chọn.
6. **Có vi phạm hay không?** `no_violation`.
7. **Violation concept:** Không chọn violation concept.
8. **Temporal applicability:** `applicable`.
9. **Normative legal basis:** Luật 36/2024/QH15, Điều 10, Khoản 1; Luật 36/2024/QH15, Điều 13, Khoản 2.
10. **Sanction legal basis:** Không chọn căn cứ.
11. **Fine min/max:** Không xác định / không áp dụng.
12. **License points:** 0.
13. **Confidence:** scenario=3/3; legal_decision=3/3.
14. **Ambiguity:** Không.
**Reviewer note:** Tên case gợi “expressway emergency lane misuse” nhưng scenario nêu ngược lại: xe chấp hành đúng làn và đúng chiều; cũng không nói đây là đường cao tốc hay xe chạy ở làn dừng khẩn cấp. Không được suy violation từ case_id. Kết luận: no_violation.

### 24. `CASE_GEN_VIO_EXPRESSWAY_EMERGENCY_LANE_MISUSE_02`

1. **Scenario có rõ không?** Có, đủ rõ cho phân loại.
2. **Actor:** người điều khiển xe ô tô 7 chỗ gia đình.
3. **Vehicle / applicable:** xe ô tô 7 chỗ gia đình; Có — áp dụng nhóm quy tắc cho ô tô.
4. **Facts thực sự có trong scenario:** event_date=2025-08-25; location=đường Phạm Văn Đồng, Cầu Giấy, Hà Nội; road_has_multiple_marked_lanes=Có; lane_signage_present=Có; vehicle_in_wrong_designated_lane=Có
5. **Thiếu fact quan trọng:** Không có fact trọng yếu bị thiếu cho kết luận đã chọn.
6. **Có vi phạm hay không?** `violation`.
7. **Violation concept:** Đi không đúng làn đường quy định dành cho loại phương tiện
8. **Temporal applicability:** `applicable`.
9. **Normative legal basis:** Luật 36/2024/QH15, Điều 10, Khoản 1; Luật 36/2024/QH15, Điều 13, Khoản 2; Luật 36/2024/QH15, Điều 13, Khoản 4.
10. **Sanction legal basis:** Nghị định 168/2024/NĐ-CP, Điều 6, Khoản 5, Điểm b; Nghị định 168/2024/NĐ-CP, Điều 6, Khoản 16, Điểm a.
11. **Fine min/max:** 4.000.000–6.000.000 VND.
12. **License points:** 2.
13. **Confidence:** scenario=3/3; legal_decision=3/3.
14. **Ambiguity:** Không.
**Reviewer note:** Scenario đủ cho lỗi sai làn, nhưng không có bất kỳ fact nào về đường cao tốc hay làn dừng khẩn cấp. Vì vậy không áp Điểm d Khoản 5 Điều 6 về làn dừng khẩn cấp trên cao tốc dù case_id gợi ý như vậy. Kết luận: sai làn thông thường, 4–6 triệu đồng, trừ 2 điểm.

### 25. `CASE_GEN_VIO_FAIL_REDUCE_SPEED_FOR_HAZARD_01`

1. **Scenario có rõ không?** Có, đủ rõ cho phân loại.
2. **Actor:** người điều khiển xe ô tô con 5 chỗ.
3. **Vehicle / applicable:** xe ô tô con 5 chỗ; Có — áp dụng nhóm quy tắc cho ô tô.
4. **Facts thực sự có trong scenario:** event_date=2025-03-12; location=Km 85+200 Quốc lộ 1A, Ninh Bình; actual_speed_kmh=50; posted_max_speed_kmh=50
5. **Thiếu fact quan trọng:** Không có fact trọng yếu bị thiếu cho kết luận đã chọn.
6. **Có vi phạm hay không?** `no_violation`.
7. **Violation concept:** Không chọn violation concept.
8. **Temporal applicability:** `applicable`.
9. **Normative legal basis:** Luật 36/2024/QH15, Điều 12, Khoản 1; Luật 36/2024/QH15, Điều 12, Khoản 2.
10. **Sanction legal basis:** Không chọn căn cứ.
11. **Fine min/max:** Không xác định / không áp dụng.
12. **License points:** 0.
13. **Confidence:** scenario=3/3; legal_decision=3/3.
14. **Ambiguity:** Không.
**Reviewer note:** Tốc độ thực tế đúng bằng tốc độ tối đa cho phép, không phải vượt tốc độ. Scenario cũng không nêu chướng ngại vật, cảnh báo nguy hiểm, người đi bộ hay điều kiện khác buộc phải giảm dưới 50 km/h. Không được suy “hazard” từ case_id. Kết luận: no_violation.

## 4. Kết luận

R01 đã review đủ 25/25 case. R02 không được điền trong lượt này để giữ độc lập giữa hai reviewer. Các case có `insufficient_facts`, `ambiguous=true` hoặc `needs_source_check=true` phải được giữ nguyên như một tín hiệu chất lượng của pilot, không nên sửa chỉ để tăng agreement.
