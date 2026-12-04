# K5-L2A-7ISGOAT — Lab Ngày 20: Xưởng nhãn video Road/SVM

## 1. Phần đã hoàn thành (đã đẩy lên repo)
- **Task 0 (Dữ liệu):** `sources.csv` (10 video YouTube CC BY hợp lệ), `frames/c01`–`c10` (200 ảnh `1280px`), `contact_sheet.jpg`, `code/check_data.py` (**PASS `QCD-25`, `QCD-27`**). *(Video gốc `raw/` > 100 MB không đẩy lên GitHub theo `.gitignore`.)*
- **Task 1 (Guideline v0):** `guideline_v0.md`, `edge_cases.csv` (5 ca đầu tiên), `cvat_labels.json` (schema 5 nhãn dùng import vào CVAT).
- **Task 2 (Pre-label):** `code/prelabel.py` (`GroundingDINO + SAM 1 + SegFormer`), `cvat_export/prelabel_c01.xml`–`prelabel_c10.xml`, `prelabel_report.md` (đo thật trên `c03`: `keep=0, edit=5, delete=3, missed=2`).
- **Task 3 (Round 1 CVAT exports):** Đã export đủ 12 file XML `CVAT for video 1.1` vào `cvat_export/`:
  - Overlap: `7ISGOAT_c01_ann1.xml`, `7ISGOAT_c01_ann2.xml`, `7ISGOAT_c02_ann1.xml`, `7ISGOAT_c02_ann2.xml`
  - Clip riêng: `7ISGOAT_c03.xml` → `7ISGOAT_c10.xml`
- **Task 4 (Đo đồng thuận v0):** Đã chạy `code/iaa_metrics.py` và điền số liệu thật vào `iaa_report.md`:
  - `c01`: `F1 = 1.0000` *(cảnh báo > 0.95 vì mới có 1 lớp `drivable`)*, `kappa = 1.0`, `ID switch = 0`
  - `c02`: `F1 = 0.4000` (`drivable` lệch biên hẻm `12/20` frame), `kappa = 1.0`, `ID switch = 0`
- **Mục 11 (Code & Unit Test):** Đủ 6 script trong `code/` (`cut_and_sheet.py`, `check_data.py`, `cvat_xml.py`, `prelabel.py`, `eval_prelabel.py`, `iaa_metrics.py`, `qc_tracks.py`) + `code/test_lab_metrics.py` (**5/5 test PASS**).

---

## 2. Việc còn lại cho đồng đội sau khi `git pull`
1. **Task 5 — Gửi Google Form sửa Guideline & chờ Coach duyệt:**
   - Dựa vào `edge_cases.csv` và 3 vấn đề ở `iaa_report.md` (đặc biệt `c02` F1 = `0.40` và `c01` thiếu `lane`/`traffic_light`), gửi **≥ 3 Google Form** kèm ảnh chụp **đã làm mờ biển số & mặt người (`QCD-26`)**.
   - Sau khi Coach bấm `Approve`, cập nhật `guideline_v1.md` và `changelog.md` (ghi kèm mã `CR-...`).
2. **Task 6 — Round 2 (đổi vai), QC 2 & Quyết định:**
   - Tạo Project trên CVAT local bằng `cvat_labels.json`, nạp `frames/` + file XML tương ứng từ `cvat_export/`.
   - Sửa lại 2 overlap clip (`c01`, `c02`) theo `guideline_v1` (bổ sung `lane`/`road_curb`/`traffic_light` nếu thiếu), sửa lỗi **flicker `QCV-22`** trên `7ISGOAT_c03.xml` (`track_id=3`, `traffic_light`, frame `10`: `off -> green`).
   - Reviewer chốt `7ISGOAT_c01_gold.xml`, `7ISGOAT_c02_gold.xml` rồi chạy lại:
     ```powershell
     py -3 code/iaa_metrics.py cvat_export/<v1_ann1.xml> cvat_export/<v1_ann2.xml>
     py -3 code/iaa_metrics.py cvat_export/<v1_ann1.xml> cvat_export/<gold.xml>
     py -3 code/qc_tracks.py cvat_export/<file.xml>
     ```
   - Điền số liệu v1 vào `iaa_report.md`, kiểm ≥ 60 nhãn clip riêng vào `qc2_sheet.csv`, chốt `Release / Hold / Rework` trong `decision.md`.
3. **Task 7 & Nộp bài:**
   - Điền số liệu thật + ảnh đã làm mờ biển số/mặt người vào `present.md`, xuất `.pdf` (`guideline_v0.pdf`, `guideline_v1.pdf`, `present.pdf`), upload gói nộp lên Drive nhóm và làm Exit ticket + Retro.
