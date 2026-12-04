"""
Task 2: Run lightweight CPU pre-label (YOLOv8n COCO) on a 20-frame clip,
export CVAT for video 1.1 XML (ready to import into CVAT), and save a preview contact sheet.

COCO road-element classes mapped to Road v2.0:
  - 9  (traffic light) -> traffic_light (attribute color=unknown)
  - 11 (stop sign)     -> traffic_sign  (attribute group=cam)

Usage:
    python code/run_prelabel.py --clip c09 --frames-dir frames --out cvat_export/7ISGOAT_c09_prelabel.xml
"""

import argparse
import os
from pathlib import Path
import xml.etree.ElementTree as ET
from xml.dom import minidom
from PIL import Image, ImageDraw

COCO_TO_ROAD = {
    9: ("traffic_light", {"color": "unknown"}),
    11: ("traffic_sign", {"group": "cam"}),
}


def run_yolo_prelabel(
    frames_dir: Path,
    clip_id: str,
    out_xml: Path,
    model_name: str = "yolov8n.pt",
    conf: float = 0.20,
    preview_out: Path | None = None,
) -> dict:
    # Keep Ultralytics config in workspace temp if AppData is read-only
    os.environ.setdefault("YOLO_CONFIG_DIR", str(Path(".yolo_cfg").resolve()))
    from ultralytics import YOLO

    clip_dir = frames_dir / clip_id
    frame_paths = sorted(clip_dir.glob("*.jpg"))
    if not frame_paths:
        raise FileNotFoundError(f"Không tìm thấy frame trong {clip_dir}")

    model = YOLO(model_name)
    tracks: dict[int, dict] = {}
    per_frame_boxes: dict[int, list[tuple[int, str, float, tuple[float, float, float, float]]]] = {}
    fallback_tid = 1000

    for frame_idx, fp in enumerate(frame_paths):
        results = model.track(
            source=str(fp),
            persist=True,
            classes=list(COCO_TO_ROAD.keys()),
            conf=conf,
            verbose=False,
        )
        r = results[0]
        if r.boxes is None or len(r.boxes) == 0:
            continue

        xyxys = r.boxes.xyxy.cpu().tolist()
        clss = r.boxes.cls.cpu().tolist()
        confs = r.boxes.conf.cpu().tolist()
        ids = r.boxes.id.cpu().tolist() if r.boxes.id is not None else [None] * len(xyxys)

        for box, cls_id, score, tid in zip(xyxys, clss, confs, ids):
            cls_int = int(cls_id)
            if cls_int not in COCO_TO_ROAD:
                continue
            label, default_attrs = COCO_TO_ROAD[cls_int]
            if tid is None:
                tid_int = fallback_tid
                fallback_tid += 1
            else:
                tid_int = int(tid)

            xtl, ytl, xbr, ybr = [round(v, 2) for v in box]
            if tid_int not in tracks:
                tracks[tid_int] = {"label": label, "attrs": default_attrs, "frames": {}}
            tracks[tid_int]["frames"][frame_idx] = (xtl, ytl, xbr, ybr, round(float(score), 3))
            per_frame_boxes.setdefault(frame_idx, []).append((tid_int, label, float(score), (xtl, ytl, xbr, ybr)))

    # Build CVAT for video 1.1 XML
    root = ET.Element("annotations")
    ET.SubElement(root, "version").text = "1.1"
    meta = ET.SubElement(root, "meta")
    task = ET.SubElement(meta, "task")
    ET.SubElement(task, "name").text = f"{clip_id}_prelabel"
    ET.SubElement(task, "size").text = str(len(frame_paths))
    ET.SubElement(task, "mode").text = "interpolation"

    for tid in sorted(tracks.keys()):
        tinfo = tracks[tid]
        t_el = ET.SubElement(root, "track", id=str(tid), label=tinfo["label"])
        f_indices = sorted(tinfo["frames"].keys())
        for f_idx in f_indices:
            xtl, ytl, xbr, ybr, _ = tinfo["frames"][f_idx]
            b_el = ET.SubElement(
                t_el,
                "box",
                frame=str(f_idx),
                outside="0",
                occluded="0",
                keyframe="1",
                xtl=f"{xtl:.2f}",
                ytl=f"{ytl:.2f}",
                xbr=f"{xbr:.2f}",
                ybr=f"{ybr:.2f}",
            )
            for ak, av in tinfo["attrs"].items():
                a_el = ET.SubElement(b_el, "attribute", name=ak)
                a_el.text = av
        # Mark outside=1 right after last visible frame if not at final frame
        last_f = f_indices[-1]
        if last_f + 1 < len(frame_paths):
            xtl, ytl, xbr, ybr, _ = tinfo["frames"][last_f]
            ET.SubElement(
                t_el,
                "box",
                frame=str(last_f + 1),
                outside="1",
                occluded="0",
                keyframe="1",
                xtl=f"{xtl:.2f}",
                ytl=f"{ytl:.2f}",
                xbr=f"{xbr:.2f}",
                ybr=f"{ybr:.2f}",
            )

    pretty = minidom.parseString(ET.tostring(root, encoding="utf-8")).toprettyxml(indent="  ", encoding="utf-8")
    out_xml.parent.mkdir(parents=True, exist_ok=True)
    out_xml.write_bytes(pretty)

    # Render preview contact sheet (5x4)
    if preview_out is not None:
        cols, rows = 5, 4
        tw, th = 320, 180
        sheet = Image.new("RGB", (cols * tw, rows * th + 32), (20, 20, 20))
        sdraw = ImageDraw.Draw(sheet)
        sdraw.text((10, 8), f"Pre-label Preview ({model_name}, conf>={conf}) | {clip_id} | {len(tracks)} tracks", fill=(255, 255, 255))

        for idx, fp in enumerate(frame_paths[:20]):
            r_i, c_i = divmod(idx, cols)
            with Image.open(fp) as im:
                im = im.convert("RGB")
                ow, oh = im.size
                d = ImageDraw.Draw(im)
                for tid, lbl, sc, (x1, y1, x2, y2) in per_frame_boxes.get(idx, []):
                    color = (255, 60, 60) if lbl == "traffic_light" else (60, 180, 255)
                    d.rectangle([x1, y1, x2, y2], outline=color, width=4)
                    d.text((x1, max(0, y1 - 18)), f"#{tid} {lbl} {sc:.2f}", fill=color)
                im = im.resize((tw, th), Image.Resampling.LANCZOS)
                sheet.paste(im, (c_i * tw, 32 + r_i * th))
            sdraw.text((c_i * tw + 6, 32 + r_i * th + 6), f"f{idx:02d}", fill=(255, 255, 0))

        preview_out.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(preview_out, quality=88)

    summary = {
        "clip_id": clip_id,
        "model": model_name,
        "conf": conf,
        "num_tracks": len(tracks),
        "tracks": {
            tid: {
                "label": info["label"],
                "num_frames": len(info["frames"]),
                "frames": sorted(info["frames"].keys()),
                "avg_conf": round(sum(v[4] for v in info["frames"].values()) / len(info["frames"]), 3),
            }
            for tid, info in sorted(tracks.items())
        },
    }
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Run YOLOv8n pre-label on a clip and export CVAT 1.1 XML.")
    parser.add_argument("--clip", default="c09", help="Clip ID (e.g. c09)")
    parser.add_argument("--frames-dir", default="frames")
    parser.add_argument("--out", default=None, help="Output CVAT XML path")
    parser.add_argument("--model", default="yolov8n.pt")
    parser.add_argument("--conf", type=float, default=0.20)
    args = parser.parse_args()

    out_xml = Path(args.out) if args.out else Path("cvat_export") / f"7ISGOAT_{args.clip}_prelabel.xml"
    preview_out = Path("frames") / f"{args.clip}_prelabel_preview.jpg"
    summary = run_yolo_prelabel(
        frames_dir=Path(args.frames_dir),
        clip_id=args.clip,
        out_xml=out_xml,
        model_name=args.model,
        conf=args.conf,
        preview_out=preview_out,
    )
    print(f"=== PRE-LABEL SUMMARY ({summary['clip_id']}) ===")
    print(f"Model: {summary['model']} | Tracks: {summary['num_tracks']} | XML: {out_xml}")
    for tid, t in summary["tracks"].items():
        print(f"  - Track #{tid}: {t['label']} | {t['num_frames']} frames ({t['frames'][0]}..{t['frames'][-1]}) | avg_conf={t['avg_conf']}")


if __name__ == "__main__":
    main()
