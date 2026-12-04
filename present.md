# Slide Present (5 Slide, 4 phút) — Nhóm 7ISGOAT

> **Nhắc nhở `QCD-26`:** Mọi ảnh frame chèn vào slide phải làm mờ biển số xe và mặt người nhìn rõ.

---

## Slide 1 · Dữ liệu & Pre-label (Task 0 & Task 2)
- **Nguồn 10 clip (200 frame, `1280px`):** 10 video YouTube **Creative Commons (CC BY)** quay tại Hà Nội, TP.HCM, Hải Phòng (đã loại 2 video góc cabin/bên hông và lọc các đoạn intro/chuyển cảnh).
- **Độ phủ cảnh:** 4 giao lộ có đèn · 5 đường vạch rõ · 2 hẻm/không vạch · 5 đoạn nhiều biển báo · 4 clip ban đêm.
- **Pre-label (`YOLO11n` COCO + `SegFormer-b0` Cityscapes) trên `c03` (4 track đầu):**
  - Giữ: **0** | Sửa: **2** (`drivable`, `traffic_light`) | Xoá: **2** (1 box trùng + 1 ID switch) | Bỏ sót: **≥ 5** (100% biển báo VN, đèn mũi tên xanh, `lane`, `road_curb`).

---

## Slide 2 · Quy trình & Phân vai (Round 1 ↔ Round 2)
| Vai trò | Round 1 (Task 3) | Round 2 (Task 6) |
| :--- | :--- | :--- |
| **Data lead + Annotator** | *(Tên TV 1)* | *(Đổi sang Reviewer)* |
| **Annotator** | *(Tên TV 2, 3)* | *(Đổi sang Guideline owner / Reviewer)* |
| **Reviewer** | *(Tên TV 4)* | *(Đổi sang Annotator)* |
| **Guideline owner** | *(Tên TV 5)* | *(Đổi sang Annotator)* |

- **Overlap clips (`c01`, `c02`):** mỗi annotator gán trên task CVAT riêng, không trao đổi trước Task 5.

---

## Slide 3 · Mức đồng thuận v0 → v1 (Task 4 & Task 6)
| Chỉ số | v0 (`c01` / `c02`) | v1 (`c01` / `c02`) | Ghi chú |
| :--- | :---: | :---: | :--- |
| **F1 tổng thể (`IoU ≥ 0.5`)** | `…` | `…` | *(Chạy `code/iaa_metrics.py`)* |
| **Độ lệch vạch (px)** | `…` | `…` | Ngưỡng đạt `≤ 5 px` |
| **Cohen's kappa** | `…` | `…` | Ngưỡng tốt `≥ 0.8` |
| **ID switch / Flicker** | `… / …` | `… / …` | Kiểm bằng `code/qc_tracks.py` |

---

## Slide 4 · Edge cases & Kết quả duyệt Form (Task 5)
1. **`EC-01` (`c01`, ban đêm dưới gầm cầu):** Vạch làn bị xe máy che liên tục → Form `CR-7ISGOAT-01` → *(Trạng thái Coach: Approve / …)*.
2. **`EC-02` (`c02`, hẻm nhỏ Sài Gòn):** Ranh giới `drivable` với lề bê tông sát cửa nhà → Form `CR-7ISGOAT-02` → *(Trạng thái Coach: Approve / …)*.
*(Chèn 2 ảnh minh hoạ clip + frame đã làm mờ biển số/mặt người.)*

---

## Slide 5 · Quyết định QC 2 & Bài học (Task 6)
- **Mẫu kiểm clip riêng:** `… / ≥ 60` nhãn · Lỗi nặng: `…` · Lỗi chính: `…%` · `QCD-25/27`: **PASS**.
- **Quyết định:** **Release / Hold / Rework** *(hiện tại trước buổi học: **Hold** chờ CVAT & Coach)*.
- **1 bài học rút ra:** Model pre-label học trên dữ liệu nước ngoài (COCO/Cityscapes) bỏ sót hầu hết biển báo Việt Nam và dễ bị ID switch khi đèn giao thông chói/khuất, nên phải dùng keyframe + nội suy và kiểm chéo qua số liệu IAA chứ không giữ nguyên pre-label.
