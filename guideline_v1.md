# Guideline v1 — Nhóm 7ISGOAT (Cập nhật từ v0 theo 3 form đã duyệt)

> **Trạng thái:** Kế thừa toàn bộ `guideline_v0.md` và bổ sung 3 quy tắc từ Task 5 (trong file `cr_forms.csv`, cả 3 form đã duyệt ngày 2026-12-04). Hiệu lực chính thức từ ngày duyệt.

**Phạm vi dữ liệu:** 10 clip, mỗi clip 20 frame, tổng cộng 200 frame từ c01 đến c10. Gồm giao lộ có đèn (c01, c03, c04, c10), đường có vạch kẻ rõ (c05, c06, c07, c09, c10), hẻm và phố nhỏ không có vạch (c02, c08), đoạn nhiều biển báo, và 4 clip quay ban đêm.

## 1. 5 lớp nhãn chính (theo Road v2.0)

1. **`lane`** — vẽ dạng `polyline`, thuộc tính `type` là `solid`, `dashed`, `double` hoặc `unknown`; thuộc tính `color` là `white` hoặc `yellow`. Dùng cho các tuyến đường trục có vạch kẻ (c01, c05, c06, c07, c09, c10).
2. **`drivable`** — vẽ dạng `polygon`, thuộc tính `surface` là `paved` (nhựa, bê tông) hoặc `rough` (lồi lõm). Bắt buộc gán cho toàn bộ 10 clip, đặc biệt là hẻm không có vạch (c02, c08).
3. **`traffic_light`** — vẽ dạng `box`, thuộc tính `color` là `red`, `yellow`, `green`, `off` hoặc `unknown`. Dùng tại 4 clip giao lộ (c01, c03, c04, c10).
4. **`traffic_sign`** — vẽ dạng `box`, thuộc tính `sign_group` là `prohibition`, `warning`, `mandatory`, `instruction` hoặc `other`. Dùng ở c03, c04, c05, c07, c09.
5. **`road_curb`** — vẽ dạng `polyline`, xác định mép đường, bó vỉa hè, dải phân cách hoặc mép rãnh hẻm (c02, c05, c07, c08, c09, c10).

> **Không gán nhãn cho:** xe máy, ô tô, xe tải, xe buýt, người đi bộ, người đi xe đạp. Khi phương tiện che một phần đối tượng đường, vẫn giữ track và bật thuộc tính `occluded=1`.

## 2. 5 quy tắc bắt buộc cho chuỗi video (20 frame mỗi clip)

1. **Giữ ID liên tục (`QCV-21`):** Một vạch, biển báo hoặc cột đèn chỉ mang một `track_id` duy nhất, xuyên suốt từ lúc vật vào đến lúc ra khỏi khung hình.
2. **Xử lý khi bị che khuất:** Nếu bị che từ 5 frame trở xuống (mở rộng thành không quá 6 frame với vạch lane thẳng hàng theo quy tắc CR-7ISGOAT-01) và xác định chắc chắn là cùng một vật, giữ nguyên `track_id` và đánh dấu `occluded=1`. Nếu bị che vượt ngưỡng hoặc mất hẳn hướng vật, kết thúc track bằng `outside=1` và mở track mới khi vật xuất hiện lại.
3. **Vòng đời track (`QCV-24`):** Chỉ bắt đầu track ở frame mà vật đạt kích thước tối thiểu (12 x 12 px với box; dài từ 20 px trở lên với polyline). Đặt `outside=1` ngay tại frame vật ra khỏi khung hình.
4. **Độ mượt hình vẽ và nội suy (`QCV-23`):** Vẽ ở các keyframe và để CVAT tự nội suy giữa các frame. Hạn chế dịch chuyển đột ngột quá 10 px giữa 2 frame liền nhau nếu không phải do chuyển động thực của camera.
5. **Ổn định thuộc tính (`QCV-22`):** Chỉ đổi thuộc tính `color` của `traffic_light` tại đúng frame đèn đổi màu thật ngoài thực tế, không để nhảy qua lại vô căn cứ.

## 3. Vùng không gán và quyền riêng tư (`QCD-26`)

- Phần đầu xe máy, đồng hồ và 2 gương chiếu hậu ở đáy khung hình của clip c02, cùng phần tap-lô và nắp capo nếu xuất hiện.
- Logo kênh nhỏ ở góc trên bên trái của clip c03 (chiếm dưới 2% khung hình).
- Vệt lóa đèn xe hoặc đèn đường quá chói, vật thể nhỏ hơn 12 x 12 px, và biển quảng cáo của cửa hàng dọc hai bên đường.
- **Quyền riêng tư (`QCD-26`):** Mọi ảnh chụp đưa ra ngoài thư mục nhóm (Form CR, slide present) phải làm mờ biển số xe và mặt người nhìn rõ, dùng script `code/make_evidence.py`.

## 4. Bổ sung quy tắc

### Vạch bị xe máy che và gán đủ lớp ở giao lộ (c01, EC-01)

- Với vạch `lane` thẳng hàng (độ lệch phương không quá 10 px giữa đoạn trước và sau khi bị che), cho phép giữ cùng một `track_id` và bật `occluded=1` khi bị xe máy che tối đa 6 frame (1,2 giây), miễn là còn nhìn thấy ít nhất một đầu vạch. Chỉ đặt `outside=1` khi bị che quá 6 frame hoặc mất hoàn toàn hướng vạch.
- Ở Round 2, clip c01 bắt buộc gán đủ 3 lớp `drivable`, `lane` và `traffic_light` (với vật đạt tối thiểu 12 x 12 px) thay vì chỉ gán `drivable` như ở Round 1.

### Ranh giới drivable trong hẻm nhỏ (c02, c08, EC-02)

- Polygon `drivable` chỉ tính phần lòng hẻm nơi xe máy lưu thông liên tục, dừng lại tại mép rãnh thoát nước hoặc bậc thềm cửa nhà dân, không bao gồm bậc dắt xe và bậu cửa.
- Cạnh dưới của `drivable` cắt sát phía trên vùng không gán (đầu xe máy, đồng hồ, 2 gương ở đáy clip c02), và vẽ thêm 2 đường `road_curb` dọc theo mép hẻm.

### Cụm đèn nhiều khoang và đèn xa, nhấp nháy (c03, c04, c10, EC-03)

- Mỗi khoang đèn có chức năng riêng (đèn tròn chính, đèn mũi tên xanh rẽ phải) là một box `traffic_light` độc lập, không gộp ô đếm ngược vào box đèn.
- Đèn ở xa quá 30 m hoặc chói đến không phân biệt được màu trong từ 2 frame liên tiếp trở lên thì gán `color=unknown`. Trường hợp đèn mũi tên nhấp nháy thật theo chu kỳ dài quá 1 giây (như c03, track_id 3, tắt từ f03 đến f09 rồi bật xanh lại từ f10 đến f19) phải ghi chú vào `edge_cases.csv` để Reviewer phân biệt với lỗi flicker `QCV-22`.
