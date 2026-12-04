# Guideline v0 — Nhóm 7ISGOAT (Lab Ngày 20: Road/SVM)

**Phạm vi dữ liệu:** 10 clip × 20 frame = 200 frame (`c01`–`c10`), gồm giao lộ có đèn (`c01`, `c03`, `c04`, `c10`), đường vạch rõ (`c05`, `c06`, `c07`, `c09`, `c10`), hẻm/phố nhỏ không vạch (`c02`, `c08`), đoạn nhiều biển báo và 4 clip ban đêm.

## 1. 5 lớp nhãn chính được chọn (từ Road v2.0) & lý do
Nhóm chọn **5 lớp trọng tâm** thay vì toàn bộ 9 lớp để bảo đảm tốc độ và độ đồng thuận khi gán 200 frame trong 30 phút:
1. **`lane`** (`polyline`, thuộc tính: `type` = `solid | dashed | double | unknown`, `color` = `white | yellow`): Có mật độ cao ở các tuyến đường trục (`c05`–`c07`, `c09`, `c10`) và dễ gây ID switch khi bị xe máy che (`c01`).
2. **`drivable`** (`polygon`, thuộc tính: `surface` = `paved | rough`): Bắt buộc cho `c02` (hẻm nhỏ không vạch) và `c08` (phố nhỏ không vạch giữa đường), nơi `lane` không tồn tại.
3. **`traffic_light`** (`box`, thuộc tính: `color` = `red | yellow | green | off | unknown`): Có tại 4 clip giao lộ (`c01`, `c03`, `c04`, `c10`), cần kiểm soát lỗi `flicker` theo thời gian.
4. **`traffic_sign`** (`box`, thuộc tính: `sign_group` = `prohibition | warning | mandatory | instruction | other`): Có ở `c03`, `c04`, `c05`, `c07`, `c09`; pre-label COCO bỏ sót phần lớn biển Việt Nam.
5. **`road_curb`** (`polyline`): Xác định mép đường/dải phân cách ở cả hẻm (`c02`, `c08`) và đường có bó vỉa (`c05`, `c07`, `c09`, `c10`).

> **Không gán:** Xe máy, ô tô, xe tải, xe buýt, người đi bộ, người đi xe đạp. Khi các đối tượng này che một phần phần tử đường, bật `occluded=1` cho phần tử đường đó.

## 2. 5 quy tắc bắt buộc cho chuỗi video (20 frame/clip)
1. **Giữ ID liên tục:** Một vạch, biển báo hoặc cột đèn chỉ mang **một `track_id` duy nhất** xuyên suốt từ lúc vào đến lúc ra khỏi khung hình.
2. **Xử lý khi bị xe máy che khuất:** Nếu bị che `≤ 5 frame` (≤ 1s) và xác định chắc chắn là cùng một vật, **giữ nguyên `track_id`** và đánh dấu `occluded=1`. Nếu che `> 5 frame` hoặc không chắc chắn (vạch đứt đoạn), kết thúc track cũ (`outside=1`), mở track mới khi xuất hiện lại và ghi vào `edge_cases.csv`.
3. **Vòng đời track:** Chỉ bắt đầu track ở frame vật nhìn thấy được (`≥ 12×12 px` với box; `≥ 20 px` dài với polyline); đặt `outside=1` ngay tại frame vật ra khỏi khung hình (`QCV-24`).
4. **Độ mượt hình vẽ & nội suy:** Vẽ ở keyframe và để CVAT nội suy; chỉ chỉnh frame bị lệch. Hình vẽ giữa 2 frame liên tiếp không được giật quá `10 px` (`QCV-23`) khi xe không ngoặt gấp.
5. **Ổn định thuộc tính (`QCV-22`):** Chỉ đổi thuộc tính `color` của `traffic_light` tại đúng frame đèn đổi màu thật ngoài thực tế; không để nhảy qua lại (`red → green → red`). Đèn quá nhỏ/chói không phân biệt được màu thì gán `unknown`.

## 3. Vùng không gán
- Phần đầu xe máy, đồng hồ và 2 gương chiếu hậu ở đáy khung hình của clip `c02`.
- Logo kênh nhỏ ở góc trên bên trái của clip `c03` (`< 2%` khung hình).
- Vệt lóa đèn xe/đèn đường quá chói, vật thể nhỏ hơn `12×12 px`, và biển quảng cáo cửa hàng dọc hai bên đường (không phải `traffic_sign`).

## 4. Ca còn chưa rõ ban đầu (đưa vào `edge_cases.csv`)
- Biển báo bị khuất một nửa sau tán cây hoặc lồng ghép nhiều biển phụ trên cùng một cột (`c03`, `c09`).
- Vạch làn đứt đoạn bị dòng xe máy che liên tục > 5 frame ban đêm dưới gầm cầu (`c01`).
- Vùng `drivable` trong hẻm `c02`: có tính phần lề gạch trước cửa nhà dân hay chỉ tính lòng đường nhựa/xi măng.
