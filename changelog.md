# Changelog Guideline v0 sang v1 — Nhóm 7ISGOAT

> *Lưu ý: Mọi thay đổi từ v0 sang v1 đều đi qua Google Form (nội dung trong file `cr_forms.csv`). Trạng thái hiện tại là Chờ Coach duyệt, chỉ cập nhật thành Approve sau khi Coach duyệt trên Sheet của lớp.*

| Phiên bản | Mã Form (cr_id) | Trạng thái Coach | Quy tắc thay đổi từ v0 sang v1 | Bằng chứng | Ảnh hưởng đến nhãn đã gán |
| :--- | :--- | :--- | :--- | :--- | :--- |
| v0 | không có | Khởi tạo (Task 1) | Chọn 5 lớp chính gồm lane, drivable, traffic_light, traffic_sign, road_curb. Quy tắc che khuất: bị che từ 5 frame trở xuống thì giữ track. | contact_sheet.jpg, guideline_v0.md | không có |
| v1 | CR-7ISGOAT-01 | Approve | Giữ track_id và bật occluded=1 cho vạch lane thẳng hàng bị xe máy che tối đa 6 frame (1,2 giây). Clip c01 ở Round 2 gán đủ lane và traffic_light. | c01 từ f00 đến f19, ảnh evidence/CR-01_c01_f004_lane_occluded.jpg | c01 (Round 2): thêm khoảng 2 đến 4 track lane và traffic_light. Clip riêng: c06 thêm 3 track lane, c09 thêm 2 track lane. |
| v1 | CR-7ISGOAT-02 | Approve | Trong hẻm nhỏ, drivable chỉ lấy lòng hẻm tới mép rãnh thoát nước hoặc bậc thềm nhà dân, cắt sát phía trên đầu xe máy và gương. Bổ sung road_curb dọc hai mép hẻm. | c02 từ f00 đến f19, IAA v0 F1 bằng 0.4000, ảnh evidence/CR-02_c02_f009_drivable_edge.jpg | c02 (ann1 và ann2): sửa 1 track drivable và thêm 2 track road_curb. Clip riêng: c08 sửa 1 drivable, thêm 2 road_curb. |
| v1 | CR-7ISGOAT-03 | Approve | Tách box theo từng khoang đèn, không gộp ô đếm ngược. Đèn xa hoặc chói từ 2 frame liên tiếp trở lên gán unknown. Đèn mũi tên nhấp nháy thật quá 1 giây thì ghi log vào edge_cases.csv. | c03 từ f00 đến f19, track_id 3, ảnh evidence/CR-03_c03_f014_light_glare.jpg | c03: rà lại 5 track traffic_light. Giao lộ khác: c01 (Round 2), c04 có 2 track, c10 có 1 track. |
