# Báo cáo đo đồng thuận (IAA) — Nhóm 7ISGOAT

- **2 Overlap clips:** `c01` ([loại cảnh]) và `c02` ([loại cảnh]) — tổng 40 frame.
- **Công cụ tính:** `python code/compute_iaa.py`

## 1. So sánh chỉ số v0 → v1
| Chỉ số | Round 1 (v0) | Round 2 (v1) | Mục tiêu | Nhận xét |
|---|---:|---:|---|---|
| F1 tổng (IoU ≥ 0.5) | — | — | ≥ 0.85 | |
| F1 `lane` | — | — | | |
| F1 `drivable` | — | — | | |
| F1 `traffic_light` | — | — | | |
| F1 `traffic_sign` | — | — | | |
| Độ lệch đường vạch trung bình (px) | — | — | ≤ 5 px | |
| Cohen's kappa (thuộc tính) | — | — | ≥ 0.80 | |
| Số ID switch | — | — | Thấp nhất | |
| Số lần Flicker | — | — | 0 | |

## 2. Ba chỗ đồng thuận thấp nhất ở v0 (đưa sang Task 5)
1. **[Lớp / thuộc tính 1]:** [Số liệu cụ thể + nguyên nhân]
2. **[Lớp / thuộc tính 2]:** [Số liệu cụ thể + nguyên nhân]
3. **[Lớp / thuộc tính 3]:** [Số liệu cụ thể + nguyên nhân]
