# Báo cáo đo đồng thuận (IAA) — Nhóm 7ISGOAT

- **2 overlap clip** (theo cột `overlap` của `sources.csv`):
  - `c02`: hẻm / vạch mờ, ban ngày, ngược nắng. Xe máy rẽ phải từ đường lớn vào đường nhánh, có giá long môn với biển và đèn.
  - `c10`: giao lộ có đèn, ban đêm, dưới cầu vượt Hà Nội. Ô tô và xe máy che phần lớn mặt đường.
  - Tổng cộng 40 frame. Đo trên **toàn bộ 40 frame**, không lấy mẫu.
- **Bản so sánh:** `cvat_export/7ISGOAT_<clip>_ann1.xml` và `cvat_export/7ISGOAT_<clip>_ann2.xml` (Round 1, theo guideline v0). Keyframe gốc nằm trong `cvat_export/keyframes/*.json` và được nội suy tuyến tính như chế độ interpolation của CVAT bằng `code/build_cvat_from_keyframes.py`.
- **Người gán:** cả hai bản ann1 và ann2 đều do trợ lý AI (Claude) gán thành hai lượt độc lập: xem từng keyframe trên frame thật rồi ước lượng toạ độ. Không phải người gán. Ở những quy tắc v0 có thể hiểu theo hai cách, mỗi lượt theo một cách hiểu và đã ghi trong trường `note` của file JSON. Nhóm cần kiểm lại trên CVAT trước khi chốt team-gold.
- **Cách tính:**
  - Lệnh: `python code/run_iaa_overlap.py --round v0`. Kết quả lưu ở `results/iaa_v0.json`, số của từng clip lấy từ `code/compute_iaa.py`.
  - Ghép cặp: tham lam theo từng frame và từng lớp. Box và polygon ghép khi IoU ≥ 0,5. Polyline ghép khi khoảng cách trung bình ≤ 20 px, độ lệch được báo riêng.
  - F1 gộp tính từ tổng TP/FP/FN của hai clip, không lấy trung bình hai F1.
  - Kappa tính trên các cặp đã ghép. ID switch là số lần một track của ann1 bị ghép sang ID khác của ann2 giữa hai frame. Flicker là số lần thuộc tính đổi A→B→A.
  - Code đã kiểm bằng ví dụ tính tay trong `code/test_all.py`.

## 1. Kết quả v0 (Round 1)

| Chỉ số | c02 | c10 | **Gộp 2 clip (v0)** | Round 2 (v1) | Mục tiêu |
|---|---:|---:|---:|---:|---|
| F1 tổng (IoU ≥ 0,5) | 0,448 | 0,592 | **0,546** (TP 100 · FP 84 · FN 82) | Task 6 | ≥ 0,85 |
| F1 `drivable` | 0,000 | 0,000 | **0,000** (0/40 frame khớp) | Task 6 | |
| F1 `lane` | 0,571 | 1,000 | **0,889** | Task 6 | |
| F1 `traffic_light` | 0,500 | 0,523 | **0,521** | Task 6 | |
| F1 `traffic_sign` | 0,783 | 1,000 | **0,884** | Task 6 | |
| Độ lệch đường vạch trung bình (px) | 2,49 | 2,95 | **2,87** | Task 6 | ≤ 5 px ✅ |
| Cohen's kappa (mọi thuộc tính, n = 124 cặp) | 0,729 | 1,000 | **0,939** | Task 6 | ≥ 0,80 |
| kappa `lane.style` (n = 24) | 0,000 | 1,000 | **0,000** | Task 6 | ≥ 0,80 ❌ |
| kappa `traffic_sign.group` (n = 38) | 0,700 | 1,000 | **0,894** | Task 6 | ≥ 0,80 |
| kappa `traffic_light.color`, `lane.color` | 1,000 | 1,000 | **1,000** | Task 6 | |
| ID switch | 0 | 0 | **0** | Task 6 | thấp nhất |
| Flicker (ann1 + ann2) | 0 | 0 | **0** | Task 6 | 0 |

**Dòng nộp vào tab "Bảng đồng thuận" của lớp:**
`7ISGOAT | v0 | c02 hẻm/vạch mờ ngày + c10 giao lộ có đèn đêm | F1 0,546 | lane 2,87 px | kappa 0,939 | ID switch 0 | flicker 0`

**Cách đọc:**
- **Lớp không thống nhất được là `drivable`, không phải `lane`.** Vạch làn khớp tốt: lệch 2,87 px, đạt mức ≤ 5 px. Ngược lại, `drivable` không khớp ở frame nào trong 40 frame. IoU trung bình chỉ 0,241 ở c02 và 0,355 ở c10, cao nhất 0,498.
- **Kappa tổng 0,939 trông tốt nhưng dễ hiểu nhầm.**
  - Có 62/124 cặp là màu đèn và màu vạch, hai lượt luôn giống nhau. Riêng hai thuộc tính này đã kéo kappa lên.
  - Riêng `lane.style` = 0,000 dù 20/24 cặp giống nhau (83,3%). Ở c10 cả hai lượt đều chọn `dashed`, ở c02 hai lượt chọn khác nhau. Vì vậy tỉ lệ giống do ngẫu nhiên cũng là 83,3%, và kappa = (0,833 − 0,833)/(1 − 0,833) = 0.
- **ID switch = 0 và flicker = 0** vì mỗi lượt gán theo track, keyframe cộng nội suy, và không đổi thuộc tính giữa clip. Con số này không chứng minh quy tắc nối track đã rõ: không có vạch nào bị che kín quá 3 frame trên hai clip này.
- **QC track (`code/check_qc_tracks.py`):**
  - Có 32 (ann1) và 31 (ann2) cảnh báo QCV-23 ở c02. Hình nhảy 22–93 px mỗi frame, nhưng là do xe máy đang rẽ phải nhanh và các biển trên giá long môn trôi nhanh ra mép trái. Đề lab định nghĩa QCV-23 là nhảy "không do xe di chuyển", nên các cảnh báo này **không tính là lỗi**.
  - Ở c10, ann1 không có cảnh báo nào; ann2 có 5 cảnh báo: vạch `lane` nhảy 14,2 px mỗi frame ở f14–f19. Lý do là ann2 kéo điểm cuối vạch theo phần còn nhìn thấy sau xe máy. Đưa sang Task 6 để Reviewer kiểm.

## 2. Ba chỗ đồng thuận thấp nhất ở v0 (đưa sang Task 5)

1. **`drivable`: F1 = 0,000 (0/40 frame), IoU trung bình 0,241 (c02) và 0,355 (c10).** Có hai nguyên nhân, đều đến từ quy tắc v0 hiểu được hai cách:
   - Ở c02, ann1 cắt polygon tại mép trên ghi-đông, còn ann2 kéo xuống đáy ảnh. Mục 3 chỉ nói ghi-đông là "vùng không gán", không nói polygon có được đi qua vùng đó không. Đây là EC-03.
   - Ở c10, ann1 vẽ cả mặt đường bị ô tô và xe máy che rồi bật `occluded`, còn ann2 chỉ vẽ phần mặt đường nhìn thấy theo quy tắc 2 "vẽ theo phần thấy". Quy tắc 2 viết cho vạch, đèn và biển, không nói gì về vùng `drivable`. Đây là EC-06.
2. **`traffic_light`: F1 = 0,521 (TP 38 · FP 37 · FN 33).**
   - Ở c10 có 2 cụm đèn treo trên giá, mỗi cụm có ô đếm ngược "29"→"25". ann1 gộp ô đếm ngược vào box, ann2 chỉ lấy khoang đèn. Kết quả chỉ 14/40 frame đạt IoU ≥ 0,5. Đây là EC-01 và EC-07.
   - Ở c10, cột đèn bên trái (f08–f12) được ann1 gán 1 box cho cả cột, còn ann2 chỉ gán bóng đang sáng: IoU 0,38–0,39, 0/5 frame khớp. Đây là EC-08.
   - Ở c02, ann1 gán đèn trên trụ bên đường (f04–f07, `color=unknown`, hướng chiếu không rõ), còn ann2 bỏ qua: 4 FP. Đây là EC-09.
3. **`lane.style`: kappa = 0,000 và F1 `lane` ở c02 = 0,571.**
   - Vạch trắng ở giải phân cách c02 f01–f07 bị ngược nắng: ann1 gán `solid`, ann2 gán `dashed`. Đây là EC-10.
   - Hai lượt cũng chọn keyframe khác nhau trong lúc xe rẽ gắt. Ann1 đặt keyframe ở f03, ann2 ở f04, nên điểm vạch ở các frame giữa lệch quá 20 px và 3 frame không ghép được.

**Theo dõi thêm, không nằm trong top 3:**
- `traffic_sign.group` ở c02 có kappa 0,700. Biển vuông xanh mũi tên lên (I.407a, "đường một chiều") được ann1 gán `chi_dan`, ann2 gán `hieu_lenh`. Theo QCVN 41 thì ann2 sai (loại A). Đây là EC-11.
- Cụm 2 biển cấm chồng trên một cột (c02 f09–f12): ann1 gán 1 box, ann2 gán 2 box. Đây là EC-12.

## 3. Phân loại bất đồng (Task 5)

Mọi bất đồng giữa ann1 và ann2 trên 2 overlap clip, cùng các ca cũ, đã được ghi vào `edge_cases.csv` (14 ca, EC-01…EC-14):

| Loại | Số ca | Ca | Xử lý |
|---|---:|---|---|
| (A) Một người gán sai | 1 | EC-11 | Sửa ann2 ở Round 2, không gửi form |
| (B) Quy tắc chưa rõ | 8 | EC-01, 02, 03, 06, 07, 08, 09, 12 | Form CR-7ISGOAT-01…05 |
| (C) Quá mờ/khó, "không gán" cũng đúng | 2 | EC-10, EC-14 | Form CR-7ISGOAT-05, 06 |
| (D) Lỗi dữ liệu | 3 | EC-04, 05, 13 | Ghi `note` trong `sources.csv` và thêm vào vùng không gán; không thay clip |

Có 6 form đề xuất trong `cr_forms.csv`. Ảnh bằng chứng nằm trong `evidence/`, đã làm mờ biển số, do `code/draw_disagreement.py` tạo. Bản dự thảo guideline v1 ở `guideline_v1.md`, nhật ký thay đổi ở `changelog.md`.
