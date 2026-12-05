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

- **Task 5 (Chuẩn bị Form & Evidence `QCD-26`):**
  - `code/make_evidence.py` → 3 ảnh đã làm mờ biển số/mặt người trong `evidence/` (`CR-01_c01_f004_lane_occluded.jpg`, `CR-02_c02_f009_drivable_edge.jpg`, `CR-03_c03_f014_light_glare.jpg`).
  - `cr_forms.csv` (3 form `CR-7ISGOAT-01..03` đầy đủ số liệu & bằng chứng, trạng thái `PENDING_COACH`), `edge_cases.csv` (6 ca `EC-01..EC-06`), bản đề xuất `guideline_v1.md` và `changelog.md` chờ Coach duyệt.
- **Task 6 (QC 2 mẫu 64 nhãn & Memo tạm thời):**
  - `code/qc2_audit.py` → `qc2_sheet.csv` (**64 nhãn mẫu** từ `c03`–`c10`: `0` lỗi nặng, `1/64 = 1,56%` lỗi chính ở `c07 road_curb#t1 f03`, `3` lỗi nhẹ `QCV-23`, `QCD-25/26/27` **PASS**) và `decision.md` (**Hold** chờ Coach duyệt Form + Round 2).
- **Task 7 (Slide & PDF):** `present.md` đã điền số liệu thật & ảnh `evidence/`, xuất sẵn `guideline_v0.pdf`, `guideline_v1.pdf`, `present.pdf` qua `code/export_pdfs.py`.

---

## 2. Việc còn lại cần làm trực tiếp trên Google Form / CVAT / Drive
1. **Nộp 3 Form Google Form & chờ Coach duyệt:**
   - Copy nội dung 3 dòng trong `cr_forms.csv` (`CR-7ISGOAT-01..03`) kèm 3 ảnh trong `evidence/` nộp lên Google Form của lớp.
   - Khi Coach bấm `Approve`, cập nhật cột `status`/`Trạng thái` trong `cr_forms.csv`, `edge_cases.csv`, `changelog.md`, `guideline_v1.md` rồi chạy lại `py -3 code/export_pdfs.py` để chốt `guideline_v1.pdf`.
2. **Round 2 trên CVAT (đổi vai) & chốt `team-gold`:**
   - Sửa lại `c01` (thêm `lane`, `traffic_light` và quy tắc che khuất `CR-7ISGOAT-01`), `c02` (thống nhất `drivable` + thêm `road_curb` theo `CR-7ISGOAT-02`), sửa `c07` `track_id=1` (lỗi đảo thứ tự đỉnh ở `f03`) và `c03` `track_id=4` (`outside=1` khi `occluded=1` ở `f12–f15`).
   - Reviewer chốt `7ISGOAT_c01_gold.xml`, `7ISGOAT_c02_gold.xml` rồi chạy lại:
     ```powershell
     py -3 code/iaa_metrics.py cvat_export/<v1_ann1.xml> cvat_export/<v1_ann2.xml>
     py -3 code/iaa_metrics.py cvat_export/<v1_ann1.xml> cvat_export/<gold.xml>
     py -3 code/qc_tracks.py cvat_export/<file.xml>
     ```
   - Điền số liệu Round 2 (v1) vào `iaa_report.md`, `decision.md` (chuyển sang `Release` nếu đạt), điền tên thành viên vào Slide 2 của `present.md`, chạy `py -3 code/export_pdfs.py`.
3. **Nộp bài:** Upload gói nộp lên Drive nhóm và làm Exit ticket + Retro.
