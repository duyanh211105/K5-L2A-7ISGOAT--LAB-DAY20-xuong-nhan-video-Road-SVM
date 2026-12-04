# Guideline v0 — Nhóm 7ISGOAT (Road/SVM Video)

**Phiên bản:** v0 · **Ngày:** 2026-12-04 · **Guideline owner:** [Điền tên]

## 1. Các lớp nhãn chính (5 lớp theo Road v2.0)
Lý do chọn: Trong 10 clip đường Việt Nam của nhóm có cả giao lộ có đèn, đường lớn vạch rõ, hẻm/vạch mờ và đoạn nhiều biển báo; 5 lớp dưới đây bao phủ đầy đủ hình học mặt đường và tín hiệu điều khiển giao thông, đồng thời phù hợp thời lượng 30 phút Round 1.

| Lớp nhãn | Hình vẽ | Thuộc tính bắt buộc |
|---|---|---|
| `lane` | Polyline | `color` (white/yellow), `style` (solid/dashed/double), `occluded` (true/false) |
| `drivable` | Polygon | `surface` (asphalt/concrete/other), `occluded` (true/false) |
| `crosswalk` | Polygon | `occluded` (true/false) |
| `traffic_light` | Box | `color` (red/yellow/green/off/unknown), `occluded` (true/false) |
| `traffic_sign` | Box | `group` (cam/nguy_hiem/hieu_lenh/chi_dan/phu), `occluded` (true/false) |

*(Không gán xe máy, ô tô, xe tải, xe buýt, người đi bộ, người đi xe đạp. Nếu các vật này che phần tử đường thì bật `occluded=true`.)*

## 2. Năm quy tắc cốt lõi cho video
1. **Giữ nguyên ID (Track consistency):** Một phần tử đường còn xuất hiện trong khung hình thì giữ đúng 1 `track_id` từ lúc vào đến lúc ra khỏi ảnh. Không gộp 2 vật khác nhau vào cùng 1 ID.
2. **Xử lý khi bị xe máy/ô tô che khuất (`occluded`):** Nếu phần tử bị che 1 phần vẫn nhìn thấy đầu/đuôi thì vẽ phần nhìn thấy (hoặc nội suy nhẹ) và bật `occluded=true`. Nếu bị che kín tạm thời ≤ 3 frame rồi hiện lại đúng vị trí liên tục → giữ ID cũ (bật `outside=1` ở frame che kín, hoặc bật `occluded=true` nếu xác định chắc vị trí). Nếu che > 3 frame và không chắc là cùng vạch → mở track mới và ghi vào `edge_cases.csv`.
3. **Kết thúc track (`outside=1`):** Ngay tại frame đầu tiên vật ra khỏi khung hình (hoặc bị che kín hoàn toàn không còn ước lượng được), đánh dấu `outside=1`.
4. **Mở track mới:** Chỉ mở track mới khi một phần tử đường mới bắt đầu xuất hiện rõ (tối thiểu ≥ 12 px chiều rộng/cao với box, hoặc thấy rõ ≥ 20% độ dài vạch).
5. **Đổi thuộc tính theo thời gian (chống flicker):** Chỉ đổi thuộc tính (ví dụ `traffic_light.color`) đúng tại frame đèn đổi màu thật ngoài thực tế. Không để thuộc tính nhảy qua lại giữa các frame liền kề.

## 3. Vùng không gán (Ignore regions)
- Dòng chữ in sẵn của camera hành trình: ngày giờ, tốc độ, tọa độ GPS, logo hãng camera (góc trên/dưới).
- Nắp ca-pô xe, gạt mưa, giá đỡ điện thoại, vết bẩn/phản chiếu trên kính lái.
- Đèn tín hiệu hoặc biển báo ở làn đường cắt ngang không áp dụng cho hướng xe đang chạy (hoặc quá nhỏ < 10×10 px không đọc được màu/nhóm).

## 4. Danh sách ca chưa rõ ban đầu (cần kiểm chứng khi gán thử 3 frame)
- [ ] Vạch kẻ bị mòn > 70% ở hẻm/ngã tư: có gán `lane` hay chỉ gán `drivable`?
- [ ] Đèn đếm ngược (số giây) nằm cạnh đèn tín hiệu: gộp chung box `traffic_light` hay bỏ qua?
- [ ] Biển phụ gắn ngay dưới biển chính: gán riêng 1 box `traffic_sign (group=phu)` hay gộp vào biển chính?
