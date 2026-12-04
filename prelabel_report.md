# Báo cáo đánh giá Pre-label — Nhóm 7ISGOAT

- **Clip thử nghiệm chính (Task 2):** `c09` (20 frame, giao lộ TP.HCM ban đêm có vạch qua đường, vạch làn, biển báo và đèn tín hiệu).
- **Clip thử nghiệm bổ sung (Overlap clip):** `c10` (20 frame, giao lộ Hà Nội dưới cầu vượt ban đêm có đèn tín hiệu xanh nằm ngang và nhiều xe che mặt đường).
- **Model đã dùng:** `YOLOv8n` (pretrained COCO, nhẹ, chạy trên CPU; chỉ map 2 lớp COCO liên quan: `traffic light` → `traffic_light`, `stop sign` → `traffic_sign`, ngưỡng `conf = 0.15`).
- **Code & file xuất:** `code/run_prelabel.py` → `cvat_export/7ISGOAT_c09_prelabel.xml`, `cvat_export/7ISGOAT_c10_prelabel.xml`, ảnh xem nhanh `frames/c09_prelabel_preview.jpg`, `frames/c10_prelabel_preview.jpg`.

## 1. Thống kê kết quả Pre-label thực tế trên clip `c09` (20 frame)
Kiểm tra trực tiếp toàn bộ track sinh ra bởi YOLOv8n (`frames/c09_prelabel_preview.jpg`):
- Tổng số track model tạo ra: **2 track** (`#1000` tại f01, `conf=0.243`; `#1001` tại f01, `conf=0.220`). Cả 2 đều là nhận nhầm cụm biển báo Việt Nam bên phải thành `traffic_light` và chỉ tồn tại đúng 1 frame.

| Loại | Số lượng (`c09`) | Tỉ lệ trên track pre-label | Ghi chú thực tế |
|---|---:|---:|---|
| Giữ (Accept) | 0 | 0.0% | Không có track nào dùng được nguyên vẹn |
| Sửa (Edit) | 0 | 0.0% | Sai hoàn toàn lớp nhãn (`traffic_sign` → `traffic_light`) và thiếu 19/20 frame |
| Xoá (Delete) | 2 | 100.0% | Track `#1000`, `#1001` tại f01 bắt nhầm biển báo thành đèn tín hiệu |
| Bỏ sót (Missed) | ≥ 7 track | — | Bỏ sót 1 `crosswalk` (f00–f02), 1 `drivable` (f00–f19), 3 `lane` (f00–f19), 1 cụm `traffic_sign` (f00–f02), 1 `traffic_light` góc trái (f00–f01) |
| **ID switch trước khi sửa** | 0 (`c09`) / 2 (`c10`) | — | Trên `c10`, 3 detection liên tiếp f08–f10 bị tách thành 3 ID rời (`#1000`, `#1001`, `#1002`) |

## 2. Ba chỗ model bỏ sót / sai điển hình trên cảnh Việt Nam (đã đưa vào `edge_cases.csv`)
1. **Nhận nhầm biển báo Việt Nam thành `traffic_light` và bỏ sót biển không phải STOP (`c09` f00–f02):** Model học trên COCO chỉ biết `stop sign`, nên không nhận diện được biển cấm/chỉ dẫn Việt Nam, thậm chí gán nhầm cụm biển báo góc phải thành `traffic_light` ở f01.
2. **Bỏ sót hoàn toàn đèn tín hiệu treo ngang trên cầu vượt ban đêm (`c10` f00–f19):** Hai cụm đèn tín hiệu màu xanh treo ngang trên dầm cầu vượt ánh sáng tím rất rõ suốt 20 frame nhưng YOLOv8n bỏ sót 100%, chỉ bắt nhầm điểm sáng trên trụ cầu ở f08–f10 kèm 2 ID switch.
3. **Không hỗ trợ hình học mặt đường (`lane`, `drivable`, `crosswalk`):** Toàn bộ vạch qua đường (`c09` f00–f02), vạch làn kép vàng/đứt trắng (`c09` f00–f19) và vùng xe chạy (`c09`, `c10`) đều phải vẽ tay vì detector box COCO không phân đoạn mặt đường.

## 3. Quyết định pre-label cho Round 1
- **Quyết định:** **Không dùng** `YOLOv8n (COCO)` làm pre-label tự động cho Round 1 (tỉ lệ Xoá 100% trên `c09`, tỉ lệ Giữ 0%, bỏ sót toàn bộ phần tử đường chính).
- **Phương án thay thế:** Nhóm gán trực tiếp trên CVAT bằng cơ chế **keyframe + nội suy (interpolation)** (chỉ vẽ keyframe đầu/giữa/cuối rồi chỉnh nhẹ các frame lệch) để vừa nhanh hơn vừa tránh giữ nhầm lỗi từ model (đúng lưu ý Mục 9).
