# Guideline v1 — Nhóm 7ISGOAT (Road/SVM Video)

**Phiên bản:** v1 (dự thảo, chờ coach duyệt 6 form CR-7ISGOAT-01…06) · **Ngày:** 2026-12-04 · **Dữ liệu áp dụng:** 10 clip (200 frame) trong `sources.csv`

> Thay đổi so với v0 được đánh dấu **[CR-xx]** và ghi đủ trong `changelog.md`. Form nào bị coach trả **Reject** thì quy tắc tương ứng trở về như v0. Form bị trả **Need info** thì giữ v0 cho đến khi gửi lại.
> Căn cứ: đồng thuận v0 trên 2 overlap clip `c02` và `c10` (`iaa_report.md`) cho F1 = 0,546, `drivable` = 0,000, `traffic_light` = 0,521, kappa `lane.style` = 0,000.

## 1. Năm lớp nhãn chính (không đổi so với v0)
- 3/10 clip là phố nhỏ, hẻm không vạch hoặc vạch mờ (`c02, c06, c07`), nên cần `drivable` và `traffic_sign`.
- 2/10 clip là giao lộ có đèn (`c09, c10`), nên cần `traffic_light` và `crosswalk`.
- 5/10 clip có vạch làn rõ, nên cần `lane`.

| Lớp nhãn | Hình vẽ | Thuộc tính bắt buộc | Phạm vi hình vẽ (mới ở v1) |
|---|---|---|---|
| `lane` | Polyline | `color` (`white`/`yellow`), `style` (`solid`/`dashed`/`double`), `occluded` | Theo tâm vạch, từ điểm gần nhất đến điểm xa nhất còn thấy |
| `drivable` | Polygon | `surface` (`asphalt`/`concrete`/`other`), `occluded` | **Vẽ amodal**, cắt ở mép vùng không gán của thân xe mình **[CR-03, CR-04]** |
| `crosswalk` | Polygon | `occluded` | Bao toàn bộ dải vạch qua đường |
| `traffic_light` | Rectangle | `color` (`red`/`yellow`/`green`/`off`/`unknown`), `occluded` | **1 box = vỏ của 1 mặt đèn, không gồm ô đếm ngược** **[CR-01]** |
| `traffic_sign` | Rectangle | `group` (`cam`/`nguy_hiem`/`hieu_lenh`/`chi_dan`/`phu`), `occluded` | **1 box = 1 tấm biển** **[CR-02]** |

> **Không gán:** xe máy, ô tô, xe tải, xe buýt, người đi bộ, người đi xe đạp. Khi các vật này che phần tử đường, bật `occluded`.

## 2. Năm quy tắc cốt lõi cho video
1. **Giữ ID nhất quán (`QCV-21`):** mỗi phần tử đường còn trong cảnh chỉ có một `track_id` suốt clip. Không gộp hai vật vào một ID.
2. **Xử lý che khuất bởi xe:**
   - **Vạch, đèn, biển:** vẽ theo phần nhìn thấy và bật `occluded=1`. Nếu bị che kín ≤ 3 frame rồi hiện lại đúng vị trí thì giữ ID cũ (`outside=1` ở các frame bị che kín). Nếu che quá 3 frame và không chắc là cùng vật thì mở track mới và ghi vào `edge_cases.csv`.
   - **`drivable` [CR-04]:** vẽ amodal, tức bao cả phần mặt đường dưới xe cộ và người. Bật `occluded=1` khi xe che quá 20% diện tích. Chỉ khoét các vật cố định không chạy xe được: dải phân cách, bồn hoa, vỉa hè, trụ cầu.
3. **Kết thúc track (`QCV-24`):** bật `outside=1` ở frame đầu tiên vật ra khỏi khung hình hoặc không còn xác định được.
4. **Mở track mới:**
   - Chỉ mở khi phần tử xuất hiện rõ: box ≥ 12×12 px, hoặc thấy rõ ≥ 20% chiều dài vạch làn.
   - **[CR-05]** Đèn và biển chỉ gán khi thấy được mặt quay về camera trong ít nhất 1 frame. Thấy mặt sau, cạnh bên, hoặc không xác định được mặt thì không gán.
   - **[CR-02]** Nhiều biển trên cùng một cột: mỗi tấm ≥ 12×12 px là một track riêng. Biển phụ (chữ nhật trắng dưới biển chính) là track riêng với `group=phu`.
5. **Chống flicker (`QCV-22`) và chống giật (`QCV-23`):**
   - Chỉ đổi `traffic_light.color` đúng tại frame đèn đổi màu thật.
   - Thuộc tính tĩnh (`lane.style`, `lane.color`, `traffic_sign.group`, `drivable.surface`) chọn một lần cho cả track và không đổi giữa chừng.
   - Dùng keyframe + nội suy của CVAT. Hình nhảy quá 10 px giữa hai frame liền nhau mà không do xe chuyển động thì phải thêm keyframe.
   - Khi xe rẽ gắt (như `c02` f00–f07), đặt keyframe dày hơn: tối đa 2 frame một keyframe.

## 3. Quy tắc thuộc tính (mới ở v1)
- **`traffic_light` [CR-01]:**
  - Box bao vỏ của một mặt đèn, gồm mọi khoang dù đang sáng hay tắt.
  - **Không gồm** ô đếm ngược, biển phụ hay giá treo.
  - Hai mặt đèn cạnh nhau trên cùng giá thì vẽ 2 box.
  - `color` là màu của khoang đang sáng. Mờ hoặc chói không đọc được thì để `unknown`.
- **`traffic_sign.group`**, theo hình dạng của QCVN 41 (nhắc lại cho rõ, có ca loại A EC-11):
  - tròn viền đỏ → `cam`
  - tam giác viền đỏ → `nguy_hiem`
  - **tròn nền xanh** → `hieu_lenh`
  - **vuông hoặc chữ nhật nền xanh** → `chi_dan` (ví dụ I.407a "đường một chiều")
  - chữ nhật trắng dưới biển chính → `phu`
  - **[CR-05]** Bảng chữ không đọc được và không có các hình dạng trên thì coi là bảng quảng cáo, không gán.
- **`lane.style` [CR-06]:**
  - Chọn theo cả track, nhìn toàn clip.
  - Chỉ gán `dashed` khi thấy rõ ≥ 2 khoảng đứt trong ít nhất 1 frame.
  - Gán `double` khi thấy 2 vạch song song.
  - Các trường hợp còn lại gán `solid`, và ghi `style_uncertain` vào `edge_cases.csv`.

## 4. Vùng không gán (Ignore regions)
- **Dòng chữ camera hành trình / GPS (`c05`, `c06`):** dải chữ `70mai M800`, ngày giờ, tốc độ, toạ độ GPS ở đáy `c05`; chữ `27°C Tp.HCM` ở góc dưới trái `c06`. Phải làm mờ khi đưa ra ngoài nhóm (QCD-26).
- **Thân xe của mình (`c02`, `c04`, `c06`, `c08`):** tay lái, ghi-đông, gương xe máy, tay người lái (`c02, c06`); cần gạt mưa (`c04`); tap-lô và nắp capo (`c08`).
  - **[CR-03]** Không polygon nào được đi vào vùng này. Cạnh dưới của `drivable` đi sát mép trên của vùng.
  - Mặt đường lộ ra hai bên ghi-đông vẫn thuộc `drivable`.
- **Overlay giao diện video (`c03`):** nút Like/Subscribe ở cạnh dưới giữa.
- **Lỗi dữ liệu loại D (`c02` f00–f07):** ngược nắng làm chói vùng trên và vạch ở xa. Không gán phần tử nào không xác định được, và ghi `note` trong `sources.csv`.
- Đèn hoặc biển < 12 px, hoặc không thấy mặt quay về camera **[CR-05]**.

## 5. Ca còn chưa rõ (chờ thêm bằng chứng)
1. **`c04`, `c08` (giá long môn):** một bảng chỉ dẫn lớn chia nhiều ô làn. Tạm áp dụng CR-02 (mỗi tấm vật lý là 1 box). Cần kiểm trên `c04` xem bảng có tách tấm được không.
2. **Quy tắc nối track khi bị che quá 3 frame:** 2 overlap clip có ID switch = 0, nên chưa có bằng chứng để chỉnh ngưỡng 3 frame.
