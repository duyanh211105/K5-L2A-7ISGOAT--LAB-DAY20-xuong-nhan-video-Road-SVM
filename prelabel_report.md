# Báo cáo Pre-label (Task 2) — Nhóm 7ISGOAT

## 1. Model đã sử dụng (`code/prelabel.py`)
- **`traffic_light`:** `GroundingDINO-tiny` (`IDEA-Research/grounding-dino-tiny`, text prompt `"traffic light."`, ghép track IoU ≥ 0.25, lọc track ≥ 3 frame) + đoán màu đèn qua kênh HSV (`red | yellow | green | unknown`). *(Ở bản thử nghiệm đầu tiên dùng `YOLO11n` COCO — đã nâng cấp sang `GroundingDINO` để bắt được đèn mũi tên xanh và đèn trụ phụ mà YOLO bỏ sót).*
- **`drivable`:** `SegFormer-b0` Cityscapes + `SAM 1` (`facebook/sam-vit-huge`, lọc IoU ≥ 0.50 với vùng đường SegFormer) chạy trên 5 keyframe đều nhau (`f01`, `f06`, `f11`, `f16`, `f20`) để CVAT nội suy mượt, hạn chế lỗi giật `QCV-23`.
- **`lane`, `road_curb`, `traffic_sign`:** Không dùng text-prompt tự động cho biển báo vì `GroundingDINO` dễ nhận nhầm biển hiệu cửa hàng Việt Nam (`"VÀNG"`, `"KÍNH MÁT ĐƯỜNG"`); phần này người vẽ bằng keyframe + nội suy trong CVAT.
- **Lý do chốt pre-label cho Round 1:** Giữ lại `prelabel_c02.xml`–`prelabel_c10.xml` đã nạp thẳng lên CVAT (`#32`–`#41`), giảm tối đa nhiễu biển hiệu và giảm số keyframe `drivable` từ 20 xuống 5.

## 2. Kết quả đối chiếu thật trên clip `c03` (`eval_prelabel.py`)
Chạy `py -3 code/eval_prelabel.py cvat_export/prelabel_c03.xml cvat_export/7ISGOAT_c03.xml` (so `8` track pre-label với `7` track sau khi người sửa xong trên CVAT):

| Hạng mục | Số track | Tỉ lệ / Ghi chú thực tế trên `c03` |
| :--- | :---: | :--- |
| **Giữ (`keep`)** | **0** | `0 / 8` (`0%`) — Không track nào giữ nguyên 100% mà không chỉnh hình hoặc thuộc tính. |
| **Sửa (`edit`)** | **5** | `5 / 8` (`62.5%`) — `drivable` và 4 track `traffic_light` được chỉnh khung/thuộc tính màu đèn. |
| **Xoá (`delete`)** | **3** | `3 / 8` (`37.5%`) — Các khung nhiễu trên cột/dây treo hoặc track đứt đoạn do model tạo thừa. |
| **Bỏ sót (`missed`)** | **2** | `2` track người phải vẽ thêm mới (biển báo `traffic_sign` và đèn phụ model bỏ sót; ngoài ra còn `lane`/`road_curb` chưa vẽ bằng model). |

## 3. 3 điểm model bỏ sót / sai điển hình trên cảnh Việt Nam
1. **Bỏ sót toàn bộ biển báo Việt Nam (`c03`, `c05`, `c07`, `c09`):** `YOLO11n` COCO chỉ có lớp `stop sign`, nên bỏ sót 100% biển cấm rẽ phải tròn đỏ (`c03`), biển chỉ dẫn xanh (`c07`, `c09`), biển cảnh báo trên Vành đai 3 (`c05`).
2. **Không nhận ra màu đèn & dễ bị ID switch (`c03`, `c04`):** COCO chỉ gán nhãn `traffic_light` (`color=unknown`), bỏ sót đèn mũi tên xanh cạnh đèn đỏ (`c03`), và khi đèn bị khuất/chói nhẹ ở `f11`–`f12` thì đứt thành track ID mới (`Track #1 → Track #3`).
3. **Suy giảm trong hẻm và ban đêm (`c02`, `c01`, `c04`):** Trong hẻm nhỏ Sài Gòn (`c02`), SegFormer Cityscapes bị đứt mất `drivable` ở 1 frame (`19/20` frame) do thiếu vạch kẻ và đầu xe máy che đáy ảnh; ban đêm (`c01`, `c04`), YOLO dễ bỏ sót đèn nhỏ hoặc nhầm đèn xe/đèn đường.
