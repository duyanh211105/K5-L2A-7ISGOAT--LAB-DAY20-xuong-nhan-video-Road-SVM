"""Pre-label bang GroundingDINO (traffic_light) + SAM 1 & SegFormer (drivable) -> xuat XML CVAT for video 1.1."""

import argparse
import sys
from pathlib import Path

import cv2
import numpy as np
import torch
from PIL import Image
from transformers import (
    AutoModelForZeroShotObjectDetection,
    AutoProcessor,
    SamModel,
    SamProcessor,
    SegformerForSemanticSegmentation,
    SegformerImageProcessor,
)

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cvat_xml import Shape, write_cvat_xml
from iaa_metrics import box_iou

ROOT = Path(__file__).resolve().parent.parent
FRAMES_DIR = ROOT / "frames"
EXPORT_DIR = ROOT / "cvat_export"

GD_ID = "IDEA-Research/grounding-dino-tiny"
SAM_ID = "facebook/sam-vit-huge"
SEG_ID = "nvidia/segformer-b0-finetuned-cityscapes-1024-1024"


def guess_light_color(bgr: np.ndarray, box: tuple[float, float, float, float]) -> str:
    x1, y1, x2, y2 = [max(0, int(v)) for v in box]
    crop = bgr[y1:y2, x1:x2]
    if crop.size == 0:
        return "unknown"
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    mask = (hsv[:, :, 2] > 140) & (hsv[:, :, 1] > 90)
    if not np.any(mask):
        return "unknown"
    h = hsv[:, :, 0][mask]
    counts = {
        "red": int(np.sum((h < 12) | (h > 165))),
        "yellow": int(np.sum((h >= 12) & (h < 35))),
        "green": int(np.sum((h >= 38) & (h < 95))),
    }
    best = max(counts, key=counts.get)
    return best if counts[best] >= 5 else "unknown"


def extract_drivable_polygon_sam(
    rgb: Image.Image,
    seg_proc: SegformerImageProcessor,
    seg_model: SegformerForSemanticSegmentation,
    sam_proc: SamProcessor,
    sam_model: SamModel,
    device: str,
) -> list[tuple[float, float]]:
    w, h = rgb.size
    seg_in = seg_proc(images=rgb, return_tensors="pt").to(device)
    with torch.no_grad():
        logits = seg_model(**seg_in).logits
    up = torch.nn.functional.interpolate(logits, size=(h, w), mode="bilinear", align_corners=False)
    road_mask = (up.argmax(dim=1)[0].cpu().numpy() == 0).astype(np.uint8)

    ys, xs = np.where((road_mask == 1) & (np.arange(h)[:, None] > int(h * 0.48)))
    final_mask = road_mask
    if len(xs) >= 400:
        cx, cy = float(np.median(xs)), float(np.median(ys))
        p_left = [float(np.percentile(xs, 25)), float(np.percentile(ys, 65))]
        p_right = [float(np.percentile(xs, 75)), float(np.percentile(ys, 65))]
        sam_in = sam_proc(rgb, input_points=[[[cx, cy], p_left, p_right]], input_labels=[[1, 1, 1]], return_tensors="pt").to(device)
        with torch.no_grad():
            sam_out = sam_model(**sam_in)
        masks = sam_proc.image_processor.post_process_masks(
            sam_out.pred_masks.cpu(), sam_in["original_sizes"].cpu(), sam_in["reshaped_input_sizes"].cpu()
        )[0][0]
        # Chon mask SAM khop nhat voi road_mask cua SegFormer (tranh SAM bat nham tuong/xe)
        best_iou, best_sam = 0.0, None
        for m in masks:
            m_np = m.numpy().astype(np.uint8)
            inter = np.sum((m_np == 1) & (road_mask == 1))
            union = np.sum((m_np == 1) | (road_mask == 1))
            iou = inter / union if union > 0 else 0.0
            if iou > best_iou:
                best_iou, best_sam = iou, m_np
        if best_sam is not None and best_iou >= 0.50:
            final_mask = best_sam & (np.arange(h)[:, None] > int(h * 0.40))

    contours, _ = cv2.findContours((final_mask > 0).astype(np.uint8) * 255, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return []
    largest = max(contours, key=cv2.contourArea)
    if cv2.contourArea(largest) < 3000:
        return []
    eps = 0.012 * cv2.arcLength(largest, True)
    approx = cv2.approxPolyDP(largest, eps, True)
    return [(float(pt[0][0]), float(pt[0][1])) for pt in approx]


def prelabel_clip(
    clip_id: str,
    gd_proc: AutoProcessor,
    gd_model: AutoModelForZeroShotObjectDetection,
    sam_proc: SamProcessor,
    sam_model: SamModel,
    seg_proc: SegformerImageProcessor,
    seg_model: SegformerForSemanticSegmentation,
    device: str,
) -> Path:
    frame_paths = sorted((FRAMES_DIR / clip_id).glob("*.jpg"))
    if not frame_paths:
        raise FileNotFoundError(f"Khong thay frame trong {FRAMES_DIR / clip_id}")

    with Image.open(frame_paths[0]) as im0:
        w, h = im0.size

    shapes: list[Shape] = []
    keyframe_idxs = {0, 5, 10, 15, len(frame_paths) - 1}

    next_tid = 1
    active_tracks: list[dict] = []
    box_shapes: list[Shape] = []

    for f_idx, fp in enumerate(frame_paths):
        rgb = Image.open(fp).convert("RGB")
        bgr = cv2.cvtColor(np.array(rgb), cv2.COLOR_RGB2BGR)

        if f_idx in keyframe_idxs:
            poly = extract_drivable_polygon_sam(rgb, seg_proc, seg_model, sam_proc, sam_model, device)
            if len(poly) >= 3:
                shapes.append(
                    Shape(
                        track_id="0",
                        label="drivable",
                        frame=f_idx,
                        shape_type="polygon",
                        points=poly,
                        keyframe=True,
                        attributes={"surface": "paved"},
                    )
                )

        gd_in = gd_proc(images=rgb, text="traffic light.", return_tensors="pt").to(device)
        with torch.no_grad():
            gd_out = gd_model(**gd_in)
        det = gd_proc.post_process_grounded_object_detection(
            gd_out, gd_in.input_ids, threshold=0.40, text_threshold=0.30, target_sizes=[(h, w)]
        )[0]

        frame_dets = []
        for score, box in zip(det["scores"], det["boxes"]):
            x1, y1, x2, y2 = [float(v) for v in box]
            bw, bh = x2 - x1, y2 - y1
            if bw < 12 or bh < 12 or bw > 90 or bh > 110 or y2 > 480:
                continue
            frame_dets.append((float(score), (x1, y1, x2, y2)))

        frame_dets.sort(key=lambda x: x[0], reverse=True)
        kept_dets = []
        for sc, bx in frame_dets:
            if any(box_iou(bx, kb) > 0.45 for _, kb in kept_dets):
                continue
            kept_dets.append((sc, bx))

        used_tids = set()
        for _, bx in kept_dets:
            best_t, best_iou = None, 0.25
            for tr in active_tracks:
                if tr["tid"] in used_tids or f_idx - tr["last_frame"] > 3:
                    continue
                iou = box_iou(bx, tr["box"])
                if iou > best_iou:
                    best_iou, best_t = iou, tr
            if best_t is None:
                tid = str(next_tid)
                next_tid += 1
                best_t = {"tid": tid, "box": bx, "last_frame": f_idx}
                active_tracks.append(best_t)
            else:
                best_t["box"] = bx
                best_t["last_frame"] = f_idx
            used_tids.add(best_t["tid"])

            box_shapes.append(
                Shape(
                    track_id=best_t["tid"],
                    label="traffic_light",
                    frame=f_idx,
                    shape_type="box",
                    points=[(bx[0], bx[1]), (bx[2], bx[3])],
                    keyframe=True,
                    attributes={"color": guess_light_color(bgr, bx)},
                )
            )

    # Chi giu track traffic_light xuat hien it nhat 3 frame de loai nhieu thoang qua
    counts: dict[str, int] = {}
    for s in box_shapes:
        counts[s.track_id] = counts.get(s.track_id, 0) + 1
    shapes.extend(s for s in box_shapes if counts[s.track_id] >= 3)

    out_xml = EXPORT_DIR / f"prelabel_{clip_id}.xml"
    write_cvat_xml(shapes, out_xml, task_name=f"7ISGOAT_{clip_id}", size=len(frame_paths), width=w, height=h)
    tracks = {(s.track_id, s.label) for s in shapes}
    print(f"[PRELABEL v3] {clip_id}: {len(tracks)} tracks, {len(shapes)} shapes -> {out_xml}", flush=True)
    return out_xml


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--clips", nargs="+", default=["c02", "c03", "c04", "c05", "c06", "c07", "c08", "c09", "c10"])
    args = parser.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Loading GroundingDINO + SAM 1 + SegFormer on {device}...", flush=True)
    gd_proc = AutoProcessor.from_pretrained(GD_ID, local_files_only=True)
    gd_model = AutoModelForZeroShotObjectDetection.from_pretrained(GD_ID, local_files_only=True).to(device).eval()
    sam_proc = SamProcessor.from_pretrained(SAM_ID, local_files_only=True)
    sam_model = SamModel.from_pretrained(SAM_ID, local_files_only=True).to(device).eval()
    seg_proc = SegformerImageProcessor.from_pretrained(SEG_ID, local_files_only=True)
    seg_model = SegformerForSemanticSegmentation.from_pretrained(SEG_ID, local_files_only=True).to(device).eval()

    for cid in args.clips:
        prelabel_clip(cid, gd_proc, gd_model, sam_proc, sam_model, seg_proc, seg_model, device)


if __name__ == "__main__":
    main()
