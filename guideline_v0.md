# Guideline v0 — Nhóm 7ISGOAT (Road/SVM Video)

**Phiên bản:** v0 · **Ngày:** 2026-12-04 · **Dữ liệu áp dụng:** 10 clip (200 frame) trong `sources.csv`

## 1. Năm lớp nhãn chính được chọn (theo Road v2.0)
Sau khi rà soát `contact_sheet.jpg` của 10 clip thực tế (gồm 3 clip hẻm/vạch mờ `c02, c06, c07`, 2 giao lộ có đèn `c09, c10`, 3 đường vạch rõ `c01, c03, c05`, 2 đoạn nhiều biển báo `c04, c08`), nhóm chọn **5 lớp chính**:
- 3/10 clip là phố nhỏ/hẻm không vạch hoặc vạch mờ nên bắt buộc cần `drivable` và `traffic_sign`;
- 2/10 clip là giao lộ có đèn (`c09, c10`, trong đó `c09` có vạch qua đường rất rõ) nên chọn `traffic_light` và `crosswalk`;
- 5/10 clip có vạch làn rõ nên chọn `lane`.

| Lớp nhãn | Hình vẽ | Thuộc tính bắt buộc |
|---|---|---|
| `lane` | Polyline | `color` (`white`/`yellow`), `style` (`solid`/`dashed`/`double`), cờ `occluded` của CVAT |
| `drivable` | Polygon | `surface` (`asphalt`/`concrete`/`other`), cờ `occluded` |
| `crosswalk` | Polygon | cờ `occluded` |
| `traffic_light` | Rectangle (Box) | `color` (`red`/`yellow`/`green`/`off`/`unknown`), cờ `occluded` |
| `traffic_sign` | Rectangle (Box) | `group` (`cam`/`nguy_hiem`/`hieu_lenh`/`chi_dan`/`phu`), cờ `occluded` |

> **Không gán:** xe máy, ô tô, xe tải, xe buýt, người đi bộ, người đi xe đạp. Khi các vật này che phần tử đường (như xe tải/xe máy ở `c10`), bật thuộc tính `occluded` của CVAT cho phần tử đường bị che.

## 2. Năm quy tắc cốt lõi cho video
1. **Giữ ID nhất quán (`QCV-21`):** Một phần tử đường còn trong cảnh chỉ mang duy nhất 1 `track_id` suốt clip. Không gộp 2 vật khác nhau vào cùng 1 ID.
2. **Xử lý che khuất bởi xe máy/ô tô:** Nếu bị che 1 phần vẫn thấy phần đầu/đuôi → vẽ theo phần thấy và bật `occluded=1`. Nếu bị che kín tạm thời ≤ 3 frame rồi hiện lại đúng vị trí → giữ nguyên ID cũ (bật `outside=1` ở frame che kín). Nếu che > 3 frame và không chắc cùng vạch → mở track mới và ghi vào `edge_cases.csv`.
3. **Kết thúc track (`QCV-24`):** Tại frame đầu tiên vật ra khỏi khung hình (hoặc không còn xác định được), bật `outside=1`.
4. **Mở track mới:** Chỉ mở track mới khi phần tử đường xuất hiện rõ (box ≥ 12×12 px; vạch làn thấy rõ ≥ 20% chiều dài).
5. **Chống flicker (`QCV-22`) và chống giật (`QCV-23`):** Chỉ đổi `traffic_light.color` đúng tại frame đèn đổi màu thật. Dùng keyframe + nội suy CVAT để hình vẽ không nhảy quá 10 px giữa 2 frame liền nhau.

## 3. Vùng không gán (Ignore regions — cụ thể trên 10 clip của nhóm)
- **Dòng chữ camera hành trình / GPS (`c05`, `c06`):** dải chữ `70mai M800`, ngày giờ, tốc độ, tọa độ GPS `106.7111°, 10.8013°` ở đáy `c05` và chữ `27°C Tp.HCM` ở góc dưới trái `c06`.
- **Thân xe / ghi-đông / cần gạt mưa (`c02`, `c04`, `c06`, `c08`):** tay lái, gương chiếu hậu xe máy ở đáy `c02, c06`; cần gạt mưa trái ở `c04`; tap-lô/nắp capo ở `c08`.
- **Overlay giao diện video (`c03`):** nút Like/Subscribe nhỏ (< 3% hình) ở cạnh dưới giữa của `c03`.
- Đèn/biển quá nhỏ (< 12 px) ở rất xa hoặc thuộc chiều đường cắt ngang không áp dụng cho hướng xe chạy.

## 4. Các ca chưa rõ cần kiểm chứng (Edge cases ban đầu)
1. **`c10` (giao lộ dưới cầu vượt):** Đèn tín hiệu nằm trên giá cầu vượt màu tím chói — gộp đèn đếm ngược vào chung box `traffic_light` hay tách riêng?
2. **`c04`, `c08` (giá long môn nhiều biển):** Một tấm biển chỉ dẫn lớn gồm nhiều mũi tên làn trên cao tốc/cầu vượt → gán 1 box `traffic_sign (chi_dan)` cho cả bảng hay tách từng ô làn?
3. **`c06`, `c07` (phố nhỏ/hẻm ban đêm):** Mép đường bị xe máy đỗ kín hai bên → polygon `drivable` vẽ ôm sát mép xe đỗ hay kéo ra sát lề nhà?
