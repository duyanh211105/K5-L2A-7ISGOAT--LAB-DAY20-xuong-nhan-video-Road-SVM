# Nhật ký thay đổi Guideline (Changelog) — Nhóm 7ISGOAT

Mọi thay đổi từ `v0` sang `v1` đều đi qua form đề xuất (`cr_forms.csv`, gửi lên Google Form của lớp) và ghi mã `cr_id`. Cột "Trạng thái duyệt" sẽ được cập nhật theo phản hồi của coach. Form nào bị Reject thì quy tắc tương ứng trở về như v0.

| Phiên bản | Mã Form (`cr_id`) | Mục thay đổi | Quy tắc cũ (v0) | Quy tắc mới (v1) | Bằng chứng | Trạng thái duyệt | Ảnh hưởng nhãn đã gán |
|---|---|---|---|---|---|---|---|
| v1 | CR-7ISGOAT-01 | `traffic_light`: phạm vi box | Rectangle + `color`, không nói box bao đến đâu | 1 box = vỏ của 1 mặt đèn (mọi khoang), không gồm ô đếm ngược | c10 f00–f19, f07–f11; F1 TL 0,521 | Chờ coach duyệt | c10: 3 track (ann1 2, ann2 1); c09 1–2 track |
| v1 | CR-7ISGOAT-02 | `traffic_sign`: nhiều biển trên 1 cột | Không có | Mỗi tấm ≥ 12×12 px là 1 track; biển phụ là track riêng `group=phu` | c02 f08–f11, c09 f00–f02 | Chờ coach duyệt | ≈ 3 track (c02, c09) |
| v1 | CR-7ISGOAT-03 | `drivable` / vùng không gán thân xe | Ghi-đông, capo là vùng không gán | Polygon không đi vào vùng không gán; cạnh dưới đi sát mép trên của vùng | c02 f00–f19; IoU 0,241 | Chờ coach duyệt | c02 1 track; c04, c06, c08 3 track |
| v1 | CR-7ISGOAT-04 | `drivable` khi bị xe che | "Vẽ theo phần thấy" (viết cho vạch, đèn, biển) | `drivable` vẽ amodal + `occluded=1` khi xe che > 20%; chỉ khoét vật cố định | c10 f00–f19; IoU 0,355 | Chờ coach duyệt | c10 1 track; 8 clip riêng, mỗi clip 1 track cần kiểm |
| v1 | CR-7ISGOAT-05 | Đèn/biển không áp dụng, bảng quảng cáo | "Thuộc chiều đường cắt ngang, không áp dụng" (không nói cách xác định) | Chỉ gán khi thấy mặt quay về camera; bảng không có hình dạng QCVN 41 thì không gán | c02 f03–f06, f09–f10 | Chờ coach duyệt | c02 xoá 2 track; c04, c08 0–2 track |
| v1 | CR-7ISGOAT-06 | `lane.style` khi không nhìn rõ | Không có | Chọn theo cả track; `dashed` chỉ khi thấy ≥ 2 khoảng đứt; còn lại `solid` + ghi `style_uncertain` | c02 f00–f06; kappa 0,000 | Chờ coach duyệt | c02 1 track; c03, c05, c07 ≈ 3 track |
| v1 | — (loại A, không cần form) | `traffic_sign.group` | — | Nhắc lại bảng hình dạng QCVN 41 → nhóm biển trong guideline (không đổi quy tắc) | EC-11, c02 f00–f01 | — | Sửa ann2 c02 1 track ở Round 2 |
