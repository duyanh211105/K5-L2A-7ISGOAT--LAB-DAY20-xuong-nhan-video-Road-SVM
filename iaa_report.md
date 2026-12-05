# Báo cáo đồng thuận (IAA) v0 → v1 — Nhóm 7ISGOAT

> **Round 1 (v0):** Số liệu thật tính bằng `py -3 code/iaa_metrics.py` từ `cvat_export/7ISGOAT_c01_ann1.xml`, `7ISGOAT_c01_ann2.xml`, `7ISGOAT_c02_ann1.xml`, `7ISGOAT_c02_ann2.xml`.  
> **Round 2 (v1):** *(Điền sau khi Coach duyệt Form ở Task 5 và đổi vai sửa lại `c01`, `c02` ở Task 6.)*

**Người gán:** cả hai bản ann1 và ann2 trên 2 overlap clip đều do thành viên nhóm tự gán tay trên CVAT, mỗi người một bản, gán độc lập và không trao đổi cho đến khi xong Task 5. Hai bản khác nhau rõ rệt về số điểm và tọa độ (ví dụ c01 f00: bản ann1 vẽ 11 điểm, bản ann2 vẽ 13 điểm cho cùng một track drivable), đúng tính chất hai lượt gán độc lập để đo đồng thuận.

## 1. Overlap clips sử dụng
- **`c01` (`v01.mp4`):** Giao lộ có đèn ban đêm dưới gầm cầu đường sắt, xe máy che nhiều.
- **`c02` (`v02.mp4`):** Hẻm nhỏ Sài Gòn ban ngày, không vạch kẻ.

## 2. Bảng số liệu đồng thuận

| Chỉ số | Round 1 (v0) — `c01` | Round 1 (v0) — `c02` | Round 2 (v1) — `c01` | Round 2 (v1) — `c02` | Ngưỡng tham khảo |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **F1 tổng thể (`IoU ≥ 0.5`)** | **1.0000** *(cảnh báo >0.95)* | **0.4000** | — | — | Gần `1.0` |
| `F1: drivable` | `1.0000` (`TP=20, FP=0, FN=0`) | `0.4000` (`TP=8, FP=12, FN=12`) | — | — | — |
| `F1: lane` | *(chưa gán ở v0)* | *(không có vạch)* | — | — | — |
| `F1: traffic_light` | *(chưa gán ở v0)* | *(không có đèn)* | — | — | — |
| `F1: traffic_sign` | *(chưa gán ở v0)* | *(không có biển)* | — | — | — |
| `F1: road_curb` | *(chưa gán ở v0)* | *(chưa gán ở v0)* | — | — | — |
| **Độ lệch đường vạch (px)** | `N/A` *(chưa có polyline)* | `N/A` | — | — | `≤ 5 px` |
| **Cohen's kappa (`surface`)** | **1.0000** | **1.0000** | — | — | `≥ 0.8` tốt; `< 0.6` cần sửa |
| **ID switch** | **0** | **0** | — | — | Thấp nhất có thể |
| **Flicker (`QCV-22`)** | **0 / 0** | **0 / 0** | — | — | `0` |

## 3. 3 điểm bất đồng / tồn đọng thấp nhất ở v0 (đưa sang Task 5)
1. **`c02` — `drivable` F1 rất thấp (`0.4000`, chỉ khớp `8/20` frame ở ngưỡng `IoU ≥ 0.5`):** Hai bản vẽ hẻm nhỏ khác nhau ranh giới mép đường sát cửa nhà dân và phần né đầu xe máy (`EC-02`) → cần thống nhất rõ bằng Form `CR-7ISGOAT-02`.
2. **`c01` — F1 cao bất thường (`1.0000`) do mới gán duy nhất lớp `drivable`:** Chưa bổ sung `lane` (vạch đứt trắng giữa đường) và `traffic_light` xa dưới gầm cầu (`EC-01`) → cần bổ sung ở Round 2 và làm rõ quy tắc kích thước tối thiểu + che khuất bởi xe máy.
3. **Lỗi track cần Reviewer lưu ý ở clip riêng (`qc_tracks.py`):** Clip `c03` có **1 lỗi flicker `QCV-22`** ở `track_id=3` (`traffic_light`, `color: off -> green` tại `frame=10`); ngoài ra các clip cần rà soát lại đa giác `drivable` mượt hơn giữa các frame.
