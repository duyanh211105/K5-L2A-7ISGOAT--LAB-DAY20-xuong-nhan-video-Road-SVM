# Báo cáo đánh giá Pre-label — Nhóm 7ISGOAT

- **Clip thử nghiệm:** `c03` (20 frame, giao lộ có đèn)
- **Model đã dùng:** [Ví dụ: YOLOv8n (COCO) cho `traffic_light`, `traffic_sign`; YOLOP / SegFormer cho `lane`, `drivable`]
- **Môi trường chạy:** [CPU / GPU]

## 1. Thống kê 10 track đầu tiên (chạy từ `code/eval_prelabel.py`)
| Loại | Số lượng | Tỉ lệ (%) |
|---|---:|---:|
| Giữ (Accept) | 0 | 0.0% |
| Sửa (Edit) | 0 | 0.0% |
| Xoá (Delete) | 0 | 0.0% |
| Bỏ sót (Missed) | 0 | — |
| **ID switch trước khi sửa** | 0 | — |

## 2. Ba chỗ model bỏ sót / sai điển hình trên cảnh Việt Nam
1. [Ví dụ: Không nhận diện được biển báo giao thông Việt Nam ngoài biển STOP; không gán màu đèn tín hiệu]
2. [Ví dụ: Bỏ sót vạch làn bị xe máy che khuất từng đoạn]
3. [Ví dụ: Nhầm đồng hồ đếm ngược hoặc bảng hiệu quảng cáo thành `traffic_light` / `traffic_sign`]

## 3. Quyết định pre-label cho Round 1
[2 dòng lý do chọn/bỏ pre-label cho từng lớp nhãn ở Round 1.]
