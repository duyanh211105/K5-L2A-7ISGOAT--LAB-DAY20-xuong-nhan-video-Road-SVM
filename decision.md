# Memo Quyết định — Nhóm 7ISGOAT

Nhóm: 7ISGOAT. Guideline: v0 (bản v1 đề xuất đang chờ Coach duyệt). Ngày: 2026-12-04. Dữ liệu: 10 clip, tổng 200 frame (0 clip tự quay, 10 clip Creative Commons).

Mẫu kiểm: 64 nhãn (đạt ngưỡng từ 60 nhãn trở lên, kiểm trên các clip c03 đến c10 bằng script code/qc2_audit.py). Lỗi nặng: 0. Lỗi chính: 1,56% (1 trên 64, tại c07, road_curb track 1, f03, đa giác xoắn 0 px, mã QCV-24). Lỗi nhẹ: 3 (QCV-23 nhảy hình quá 60 px tại c07 f05, c07 f11 và c08 f17; ngoài ra c09 road_curb track 4 và track 5 cần rà lại mã QCV-21).

Đồng thuận trên 2 clip chồng lấn c01 và c02: F1 của c01 bằng 1,0000 (chỉ có lớp drivable), F1 của c02 bằng 0,4000 (chờ Round 2 cập nhật).

Quyết định: Hold. Lý do: Dù mẫu kiểm trên các clip riêng đạt ngưỡng lỗi nặng bằng 0 và lỗi chính 1,56% (thấp hơn ngưỡng 5%).

Rủi ro còn lại: c01 mới chỉ gán drivable (thiếu lane và traffic_light). c02 lệch ranh giới drivable.
