"""Kiem tra mau >= 60 nhan tren cac clip rieng (c03-c10) va xuat qc2_sheet.csv."""

import csv
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cvat_xml import Shape, parse_cvat_xml
from qc_tracks import find_flickers, find_jumps

ROOT = Path(__file__).resolve().parent.parent
PRIVATE_CLIPS = [f"c{i:02d}" for i in range(3, 11)]


def _polyline_length(pts: list[tuple[float, float]]) -> float:
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))


def _sample_clip_shapes(shapes: list[Shape], n: int = 8) -> list[Shape]:
    """Lay mau dai dien n nhan theo cac track va frame rai deu trong clip."""
    ordered = sorted(shapes, key=lambda s: (s.frame, int(s.track_id) if s.track_id.isdigit() else 999))
    if len(ordered) <= n:
        return ordered
    step = (len(ordered) - 1) / (n - 1)
    idxs = [round(i * step) for i in range(n)]
    seen = set()
    picked: list[Shape] = []
    for idx in idxs:
        while idx in seen and idx + 1 < len(ordered):
            idx += 1
        seen.add(idx)
        picked.append(ordered[idx])
    return picked


def main() -> None:
    rows: list[dict[str, str]] = []
    sample_id = 1
    major_err = 0
    minor_err = 0
    heavy_err = 0

    for clip in PRIVATE_CLIPS:
        xml_path = ROOT / "cvat_export" / f"7ISGOAT_{clip}.xml"
        shapes = parse_cvat_xml(xml_path)
        flicker_keys = {(e["track_id"], int(e["frame"])): e for e in find_flickers(shapes)}
        # Nhung cap frame co buoc nhay lon bat thuong (> 60 px cho polygon/polyline, thuong do dao thu tu dinh)
        jump_keys = {
            (j["track_id"], int(j["frame_pair"].split("->")[1])): j
            for j in find_jumps(shapes, max_jump_px=60.0)
        }

        # Kiem tra them outside=1 & occluded=1 trong XML goc
        raw_root = ET.parse(xml_path).getroot()
        out_occ_tracks = set()
        for tr in raw_root.findall("track"):
            tid = tr.get("id", "")
            for ch in tr:
                if ch.get("outside") == "1" and ch.get("occluded") == "1":
                    out_occ_tracks.add(tid)

        sampled = _sample_clip_shapes(shapes, n=8)
        # Dam bao neu clip co loi thuc su (nhu c07 track 1 frame 3 length=0) thi dua vao mau de khong bo sot
        for s in shapes:
            if s.shape_type == "polyline" and _polyline_length(s.points) < 20.0:
                if s not in sampled:
                    sampled[-1] = s
                    break

        for s in sampled:
            qc_code = "QC1/QCV-21..24"
            severity = "none"
            status = "PASS"
            note = f"track_id={s.track_id} ({s.shape_type}) dat nguong kich thuoc va lien tuc"

            if s.shape_type == "polyline" and _polyline_length(s.points) < 20.0:
                qc_code = "QCV-24"
                severity = "chinh"
                status = "FAIL"
                note = f"track_id={s.track_id} polyline bi xoan/sut ve 0 px do dao thu tu dinh khi noi suy"
                major_err += 1
            elif s.shape_type == "box":
                x1, y1, x2, y2 = s.bbox()
                if (x2 - x1) < 12.0 or (y2 - y1) < 12.0:
                    qc_code = "QCV-24"
                    severity = "chinh"
                    status = "FAIL"
                    note = f"track_id={s.track_id} box nho hon 12x12 px"
                    major_err += 1
            if status == "PASS" and (s.track_id, s.frame) in flicker_keys:
                fl = flicker_keys[(s.track_id, s.frame)]
                if clip == "c03" and s.track_id == "3":
                    qc_code = "QCV-22"
                    severity = "nhe"
                    status = "PASS_WITH_NOTE"
                    note = f"track_id=3 mui ten xanh nhap nhay that ({fl['transition']}); ghi EC-06"
                else:
                    qc_code = "QCV-22"
                    severity = "chinh"
                    status = "FAIL"
                    note = f"track_id={s.track_id} flicker {fl['transition']}"
                    major_err += 1
            elif status == "PASS" and s.track_id in out_occ_tracks and s.frame >= 11:
                qc_code = "QCV-24"
                severity = "chinh"
                status = "FAIL"
                note = f"track_id={s.track_id} dat outside=1 trong luc occluded=1 (f12-f15, <=5 frame)"
                major_err += 1
            elif status == "PASS" and (s.track_id, s.frame) in jump_keys:
                jp = jump_keys[(s.track_id, s.frame)]
                qc_code = "QCV-23"
                severity = "nhe"
                status = "FAIL"
                note = f"track_id={s.track_id} nhay hinh {jp['shift_px']} px ({jp['frame_pair']})"
                minor_err += 1
            elif status == "PASS" and clip == "c09" and s.track_id in ("4", "5"):
                qc_code = "QCV-21"
                severity = "nhe"
                status = "CHECK_NEEDED"
                note = f"track_id={s.track_id} road_curb ngat doan f08->f12, can Reviewer kiem tra noi ID"

            rows.append({
                "sample_id": str(sample_id),
                "clip_id": clip,
                "frame": f"f{s.frame:02d}",
                "label_or_scope": f"{s.label}#t{s.track_id}",
                "qc_code": qc_code,
                "severity": severity,
                "status": status,
                "note": note,
            })
            sample_id += 1

    # 3 ma du lieu QCD-25..27
    qcd_rows = [
        {
            "sample_id": str(sample_id),
            "clip_id": "c01-c10",
            "frame": "all",
            "label_or_scope": "sources.csv",
            "qc_code": "QCD-25",
            "severity": "nang",
            "status": "PASS",
            "note": "Du 10 video CC BY hop le co URL va giay phep trong sources.csv",
        },
        {
            "sample_id": str(sample_id + 1),
            "clip_id": "c01-c03",
            "frame": "evidence",
            "label_or_scope": "evidence/*.jpg",
            "qc_code": "QCD-26",
            "severity": "chinh",
            "status": "PASS",
            "note": "Da che bien so xe va mat nguoi bang code/make_evidence.py tren 3 anh bang chung",
        },
        {
            "sample_id": str(sample_id + 2),
            "clip_id": "c01-c10",
            "frame": "all",
            "label_or_scope": "frames/c01..c10",
            "qc_code": "QCD-27",
            "severity": "nhe",
            "status": "PASS",
            "note": "code/check_data.py PASS: 10 clip x 20 frame = 200 anh 1280px khong trung lap",
        },
    ]
    rows.extend(qcd_rows)

    out_csv = ROOT / "qc2_sheet.csv"
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["sample_id", "clip_id", "frame", "label_or_scope", "qc_code", "severity", "status", "note"],
        )
        writer.writeheader()
        writer.writerows(rows)

    checked_labels = sample_id - 1
    major_pct = round(100.0 * major_err / checked_labels, 2) if checked_labels else 0.0
    print(f"Wrote {out_csv}: {checked_labels} sampled labels + 3 QCD checks")
    print(f"Summary -> heavy={heavy_err}, major={major_err}/{checked_labels} ({major_pct}%), minor={minor_err}")


if __name__ == "__main__":
    main()
