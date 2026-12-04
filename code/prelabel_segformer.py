"""
Auto pre-label pipeline using SegFormer (nvidia/segformer-b0-finetuned-cityscapes-1024-1024)
+ lightweight OpenCV post-processing & IoU/centroid tracking.

Exports CVAT for video 1.1 XML files ready to upload via:
  CVAT Task -> Actions -> Upload annotations -> CVAT 1.1

Predicted Road v2.0 classes (matching cvat_labels.json):
  - drivable      (polygon, surface=asphalt)   from Cityscapes class 0 (road)
  - traffic_light (box, color=red/yellow/green/unknown) from Cityscapes class 6
  - traffic_sign  (box, group=cam/nguy_hiem/chi_dan)    from Cityscapes class 7

Usage:
    python code/prelabel_segformer.py --clips all
    python code/prelabel_segformer.py --clips c02,c09,c10
"""

import argparse
import math
from pathlib import Path
import xml.etree.ElementTree as ET
from xml.dom import minidom

import cv2
import numpy as np
import torch
from PIL import Image, ImageDraw
from transformers import AutoImageProcessor, SegformerForSemanticSegmentation

MODEL_ID = "nvidia/segformer-b0-finetuned-cityscapes-1024-1024"
CITYSCAPES_ROAD = 0
CITYSCAPES_TRAFFIC_LIGHT = 6
CITYSCAPES_TRAFFIC_SIGN = 7

# Clips with bottom watermark/handlebars to mask out from drivable polygon
BOTTOM_IGNORE_PX = {
    "c05": 75,  # 70mai timestamp + GPS
}


def box_iou(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> float:
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


def box_center_dist(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> float:
    ax, ay = 0.5 * (a[0] + a[2]), 0.5 * (a[1] + a[3])
    bx, by = 0.5 * (b[0] + b[2]), 0.5 * (b[1] + b[3])
    return math.hypot(ax - bx, ay - by)


def guess_traffic_light_color(img_bgr: np.ndarray, box: tuple[int, int, int, int]) -> str:
    x1, y1, x2, y2 = box
    crop = img_bgr[max(0, y1):max(1, y2), max(0, x1):max(1, x2)]
    if crop.size == 0:
        return "unknown"
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    bright = hsv[:, :, 2] > 140
    sat = hsv[:, :, 1] > 80
    mask = bright & sat
    if int(mask.sum()) < 4:
        return "unknown"
    h = hsv[:, :, 0][mask]
    red = int(((h <= 12) | (h >= 165)).sum())
    yellow = int(((h > 12) & (h <= 34)).sum())
    green = int(((h >= 40) & (h <= 95)).sum())
    best = max((red, "red"), (yellow, "yellow"), (green, "green"), key=lambda x: x[0])
    return best[1] if best[0] >= 4 else "unknown"


def guess_sign_group(img_bgr: np.ndarray, box: tuple[int, int, int, int]) -> str:
    x1, y1, x2, y2 = box
    crop = img_bgr[max(0, y1):max(1, y2), max(0, x1):max(1, x2)]
    if crop.size == 0:
        return "chi_dan"
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    sat = (hsv[:, :, 1] > 70) & (hsv[:, :, 2] > 60)
    if int(sat.sum()) < 10:
        return "chi_dan"
    h = hsv[:, :, 0][sat]
    red = int(((h <= 12) | (h >= 165)).sum())
    yellow = int(((h > 12) & (h <= 34)).sum())
    blue = int(((h >= 95) & (h <= 135)).sum())
    best = max((red, "cam"), (yellow, "nguy_hiem"), (blue, "chi_dan"), key=lambda x: x[0])
    return best[1]


def extract_drivable_polygon(road_mask: np.ndarray, bottom_ignore: int = 0) -> list[tuple[float, float]] | None:
    mask = (road_mask.astype(np.uint8) * 255)
    if bottom_ignore > 0:
        mask[-bottom_ignore:, :] = 0
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None
    largest = max(contours, key=cv2.contourArea)
    if cv2.contourArea(largest) < 5000:
        return None
    peri = cv2.arcLength(largest, True)
    approx = cv2.approxPolyDP(largest, 0.008 * peri, True)
    pts = [(round(float(p[0][0]), 1), round(float(p[0][1]), 1)) for p in approx]
    return pts if len(pts) >= 3 else None


def extract_boxes(binary_mask: np.ndarray, min_w: int, min_h: int, max_boxes: int = 8) -> list[tuple[int, int, int, int]]:
    mask = (binary_mask.astype(np.uint8) * 255)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    num_labels, _, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    boxes = []
    for i in range(1, num_labels):
        x, y, w, h, area = stats[i]
        if w >= min_w and h >= min_h and area >= min_w * min_h * 0.35:
            boxes.append((int(x), int(y), int(x + w), int(y + h), int(area)))
    boxes.sort(key=lambda b: b[4], reverse=True)
    return [(b[0], b[1], b[2], b[3]) for b in boxes[:max_boxes]]


def link_boxes_into_tracks(
    per_frame_dets: dict[int, list[tuple[tuple[int, int, int, int], dict[str, str]]]],
    label: str,
    start_tid: int,
    max_dist: float = 90.0,
) -> tuple[list[dict], int]:
    """Simple IoU + centroid multi-frame tracker for boxes."""
    active: list[dict] = []  # {tid, last_frame, last_box, frames: {f: (box, attrs)}}
    finished: list[dict] = []
    next_tid = start_tid

    for f in sorted(per_frame_dets.keys()):
        dets = per_frame_dets[f]
        # Expire stale tracks (> 3 frames missing)
        still_active = []
        for tr in active:
            if f - tr["last_frame"] > 3:
                finished.append(tr)
            else:
                still_active.append(tr)
        active = still_active

        used_tr, used_det = set(), set()
        pairs = []
        for ti, tr in enumerate(active):
            for di, (box, _) in enumerate(dets):
                iou = box_iou(tr["last_box"], box)
                dist = box_center_dist(tr["last_box"], box)
                if iou >= 0.15 or dist <= max_dist:
                    score = iou * 2.0 + max(0.0, 1.0 - dist / max_dist)
                    pairs.append((score, ti, di))
        pairs.sort(key=lambda x: x[0], reverse=True)

        for _, ti, di in pairs:
            if ti in used_tr or di in used_det:
                continue
            used_tr.add(ti)
            used_det.add(di)
            box, attrs = dets[di]
            active[ti]["last_frame"] = f
            active[ti]["last_box"] = box
            active[ti]["frames"][f] = (box, attrs)

        for di, (box, attrs) in enumerate(dets):
            if di in used_det:
                continue
            active.append({
                "tid": next_tid,
                "label": label,
                "last_frame": f,
                "last_box": box,
                "frames": {f: (box, attrs)},
            })
            next_tid += 1

    all_tracks = finished + active
    # Keep tracks that appear in at least 2 frames (reduces single-frame noise!)
    clean_tracks = [t for t in all_tracks if len(t["frames"]) >= 2]
    # Stabilize attributes per track by majority vote to prevent flicker (QCV-22)
    for tr in clean_tracks:
        attr_keys = {k for _, attrs in tr["frames"].values() for k in attrs}
        for k in attr_keys:
            vals = [attrs[k] for _, attrs in tr["frames"].values() if k in attrs and attrs[k] != "unknown"]
            if vals:
                dominant = max(set(vals), key=vals.count)
                for f_idx, (box, attrs) in tr["frames"].items():
                    attrs[k] = dominant
    return clean_tracks, next_tid


def write_cvat_xml(
    clip_id: str,
    num_frames: int,
    drivable_frames: dict[int, list[tuple[float, float]]],
    box_tracks: list[dict],
    out_xml: Path,
) -> None:
    root = ET.Element("annotations")
    ET.SubElement(root, "version").text = "1.1"
    meta = ET.SubElement(root, "meta")
    task = ET.SubElement(meta, "task")
    ET.SubElement(task, "name").text = f"7ISGOAT_{clip_id}"
    ET.SubElement(task, "size").text = str(num_frames)
    ET.SubElement(task, "mode").text = "interpolation"

    # Track 0: drivable polygon
    if drivable_frames:
        t_el = ET.SubElement(root, "track", id="0", label="drivable")
        f_list = sorted(drivable_frames.keys())
        for f in f_list:
            pts_str = ";".join(f"{x:.1f},{y:.1f}" for x, y in drivable_frames[f])
            p_el = ET.SubElement(
                t_el, "polygon",
                frame=str(f), outside="0", occluded="0", keyframe="1", points=pts_str,
            )
            a_el = ET.SubElement(p_el, "attribute", name="surface")
            a_el.text = "asphalt"
        if f_list[-1] + 1 < num_frames:
            pts_str = ";".join(f"{x:.1f},{y:.1f}" for x, y in drivable_frames[f_list[-1]])
            ET.SubElement(
                t_el, "polygon",
                frame=str(f_list[-1] + 1), outside="1", occluded="0", keyframe="1", points=pts_str,
            )

    # Box tracks: traffic_light & traffic_sign
    for tr in box_tracks:
        t_el = ET.SubElement(root, "track", id=str(tr["tid"]), label=tr["label"])
        f_list = sorted(tr["frames"].keys())
        for f in f_list:
            (x1, y1, x2, y2), attrs = tr["frames"][f]
            b_el = ET.SubElement(
                t_el, "box",
                frame=str(f), outside="0", occluded="0", keyframe="1",
                xtl=f"{x1:.1f}", ytl=f"{y1:.1f}", xbr=f"{x2:.1f}", ybr=f"{y2:.1f}",
            )
            for ak, av in attrs.items():
                a_el = ET.SubElement(b_el, "attribute", name=ak)
                a_el.text = av
        if f_list[-1] + 1 < num_frames:
            (x1, y1, x2, y2), _ = tr["frames"][f_list[-1]]
            ET.SubElement(
                t_el, "box",
                frame=str(f_list[-1] + 1), outside="1", occluded="0", keyframe="1",
                xtl=f"{x1:.1f}", ytl=f"{y1:.1f}", xbr=f"{x2:.1f}", ybr=f"{y2:.1f}",
            )

    pretty = minidom.parseString(ET.tostring(root, encoding="utf-8")).toprettyxml(indent="  ", encoding="utf-8")
    out_xml.parent.mkdir(parents=True, exist_ok=True)
    out_xml.write_bytes(pretty)


def draw_preview_tile(
    frame_path: Path,
    poly: list[tuple[float, float]] | None,
    boxes: list[tuple[int, str, tuple[int, int, int, int], dict[str, str]]],
    title: str,
) -> Image.Image:
    with Image.open(frame_path) as im:
        im = im.convert("RGBA")
        overlay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        odraw = ImageDraw.Draw(overlay)
        if poly and len(poly) >= 3:
            odraw.polygon(poly, fill=(76, 175, 80, 75), outline=(76, 175, 80, 230))
        im = Image.alpha_composite(im, overlay).convert("RGB")
        draw = ImageDraw.Draw(im)
        for tid, label, (x1, y1, x2, y2), attrs in boxes:
            color = (255, 60, 60) if label == "traffic_light" else (60, 180, 255)
            draw.rectangle([x1, y1, x2, y2], outline=color, width=4)
            tag = f"#{tid} {label}"
            if "color" in attrs:
                tag += f"({attrs['color']})"
            elif "group" in attrs:
                tag += f"({attrs['group']})"
            draw.text((x1, max(0, y1 - 18)), tag, fill=color)
        im = im.resize((320, 180), Image.Resampling.LANCZOS)
        d2 = ImageDraw.Draw(im)
        d2.rectangle([4, 4, 150, 22], fill=(0, 0, 0))
        d2.text((8, 6), title, fill=(255, 255, 0))
        return im


def process_clip(
    clip_id: str,
    frames_dir: Path,
    out_dir: Path,
    processor,
    model,
    infer_w: int = 640,
) -> tuple[dict, list[Image.Image]]:
    clip_dir = frames_dir / clip_id
    frame_paths = sorted(clip_dir.glob("*.jpg"))
    if not frame_paths:
        raise FileNotFoundError(f"Không có frame trong {clip_dir}")

    drivable_frames: dict[int, list[tuple[float, float]]] = {}
    tl_dets: dict[int, list[tuple[tuple[int, int, int, int], dict[str, str]]]] = {}
    ts_dets: dict[int, list[tuple[tuple[int, int, int, int], dict[str, str]]]] = {}

    bottom_ign = BOTTOM_IGNORE_PX.get(clip_id, 0)

    for idx, fp in enumerate(frame_paths):
        pil_im = Image.open(fp).convert("RGB")
        orig_w, orig_h = pil_im.size
        small_h = int(round(orig_h * infer_w / orig_w))
        pil_small = pil_im.resize((infer_w, small_h), Image.Resampling.BILINEAR)

        inputs = processor(images=pil_small, return_tensors="pt")
        with torch.no_grad():
            outputs = model(**inputs)
        logits = torch.nn.functional.interpolate(
            outputs.logits,
            size=(orig_h, orig_w),
            mode="bilinear",
            align_corners=False,
        )
        pred = logits.argmax(dim=1)[0].cpu().numpy()

        poly = extract_drivable_polygon(pred == CITYSCAPES_ROAD, bottom_ignore=bottom_ign)
        if poly:
            drivable_frames[idx] = poly

        img_bgr = cv2.cvtColor(np.array(pil_im), cv2.COLOR_RGB2BGR)
        tl_boxes = extract_boxes(pred == CITYSCAPES_TRAFFIC_LIGHT, min_w=12, min_h=12, max_boxes=6)
        tl_dets[idx] = [(b, {"color": guess_traffic_light_color(img_bgr, b)}) for b in tl_boxes]

        ts_boxes = extract_boxes(pred == CITYSCAPES_TRAFFIC_SIGN, min_w=16, min_h=16, max_boxes=8)
        ts_dets[idx] = [(b, {"group": guess_sign_group(img_bgr, b)}) for b in ts_boxes]

    tl_tracks, next_tid = link_boxes_into_tracks(tl_dets, "traffic_light", start_tid=1)
    ts_tracks, _ = link_boxes_into_tracks(ts_dets, "traffic_sign", start_tid=next_tid)
    all_box_tracks = tl_tracks + ts_tracks

    out_xml = out_dir / f"7ISGOAT_{clip_id}_draft.xml"
    write_cvat_xml(clip_id, len(frame_paths), drivable_frames, all_box_tracks, out_xml)

    # Render 2 preview tiles (f00 and f10) for master prelabel overview
    tiles = []
    for sample_idx in (0, min(10, len(frame_paths) - 1)):
        sample_boxes = []
        for tr in all_box_tracks:
            if sample_idx in tr["frames"]:
                b, attrs = tr["frames"][sample_idx]
                sample_boxes.append((tr["tid"], tr["label"], b, attrs))
        tiles.append(
            draw_preview_tile(
                frame_paths[sample_idx],
                drivable_frames.get(sample_idx),
                sample_boxes,
                f"{clip_id}_f{sample_idx:02d}",
            )
        )

    stats = {
        "clip_id": clip_id,
        "xml": str(out_xml),
        "drivable_frames": len(drivable_frames),
        "traffic_light_tracks": len(tl_tracks),
        "traffic_sign_tracks": len(ts_tracks),
    }
    print(
        f"[DONE] {clip_id}: drivable={stats['drivable_frames']}/20 frames | "
        f"traffic_light={stats['traffic_light_tracks']} tracks | "
        f"traffic_sign={stats['traffic_sign_tracks']} tracks -> {out_xml}",
        flush=True,
    )
    return stats, tiles


def main() -> None:
    parser = argparse.ArgumentParser(description="SegFormer Cityscapes auto pre-label for CVAT 1.1.")
    parser.add_argument("--clips", default="all", help="'all' or comma-separated clip IDs (e.g. c01,c02)")
    parser.add_argument("--frames-dir", default="frames")
    parser.add_argument("--out-dir", default="cvat_export")
    parser.add_argument("--infer-w", type=int, default=640, help="Inference resize width for speed on CPU")
    args = parser.parse_args()

    frames_dir = Path(args.frames_dir)
    out_dir = Path(args.out_dir)

    if args.clips == "all":
        clip_ids = sorted(p.name for p in frames_dir.iterdir() if p.is_dir() and p.name.startswith("c"))
    else:
        clip_ids = [c.strip() for c in args.clips.split(",") if c.strip()]

    print(f"Loading {MODEL_ID} ...", flush=True)
    processor = AutoImageProcessor.from_pretrained(MODEL_ID)
    model = SegformerForSemanticSegmentation.from_pretrained(MODEL_ID)
    model.eval()

    all_tiles: list[Image.Image] = []
    for cid in clip_ids:
        _, tiles = process_clip(cid, frames_dir, out_dir, processor, model, infer_w=args.infer_w)
        all_tiles.extend(tiles)

    if all_tiles:
        cols = 5
        rows = math.ceil(len(all_tiles) / cols)
        sheet = Image.new("RGB", (cols * 320, rows * 180 + 32), (20, 20, 20))
        d = ImageDraw.Draw(sheet)
        d.text((10, 8), f"7ISGOAT — SegFormer Cityscapes Draft Pre-label Overview ({len(clip_ids)} clips)", fill=(255, 255, 255))
        for idx, tile in enumerate(all_tiles):
            r, c = divmod(idx, cols)
            sheet.paste(tile, (c * 320, 32 + r * 180))
        sheet.save("prelabel_overview.jpg", quality=88)
        print("[OK] Đã tạo ảnh xem nhanh prelabel_overview.jpg", flush=True)


if __name__ == "__main__":
    main()
