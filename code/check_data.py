"""
Task 0 & Task 6: Validate dataset compliance for QCD-25 (sources/licences)
and QCD-27 (20 frames/clip, width 1280px, naming, order, duplicate frame hash).

Usage:
    python code/check_data.py --sources sources.csv --frames-dir frames --team 7ISGOAT
"""

import argparse
import csv
import hashlib
import re
import sys
from collections import Counter
from pathlib import Path
from PIL import Image

VALID_SOURCE_TYPES = {"tu_quay", "dashcam_nguoi_than", "creative_commons"}
REQUIRED_SCENES = {
    "giao_lo_co_den": 2,
    "duong_vach_ro": 2,
    "hem_vach_mo": 2,
    "nhieu_bien_bao": 2,
}


def md5_file(path: Path) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def check_sources(sources_path: Path) -> tuple[list[dict], list[str]]:
    errors: list[str] = []
    if not sources_path.exists():
        return [], [f"[QCD-25] Không tìm thấy file {sources_path}"]

    with open(sources_path, "r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    if len(rows) < 8:
        errors.append(f"[QCD-25] Chỉ có {len(rows)} clip (tối thiểu 8 clip để làm tiếp, chuẩn là 10).")
    elif len(rows) < 10:
        errors.append(f"[WARN] Hiện có {len(rows)}/10 clip.")

    scene_counts = Counter()
    overlap_count = 0
    seen_videos = set()

    for idx, r in enumerate(rows, start=2):
        cid = (r.get("clip_id") or "").strip()
        vfile = (r.get("video_file") or "").strip()
        stype = (r.get("source_type") or "").strip()
        owner = (r.get("url_or_owner") or "").strip()
        lic = (r.get("licence_or_consent") or "").strip()
        stime = (r.get("start_time") or "").strip()
        scene = (r.get("scene") or "").strip()
        overlap = (r.get("overlap") or "").strip().lower()

        if vfile in seen_videos:
            errors.append(f"[QCD-25] Dòng {idx} ({cid}): video_file '{vfile}' bị lặp (mỗi video chỉ lấy 1 đoạn).")
        seen_videos.add(vfile)

        if stype not in VALID_SOURCE_TYPES:
            errors.append(f"[QCD-25] Dòng {idx} ({cid}): source_type='{stype}' không hợp lệ.")
        if not owner:
            errors.append(f"[QCD-25] Dòng {idx} ({cid}): thiếu url_or_owner.")
        if not lic:
            errors.append(f"[QCD-25] Dòng {idx} ({cid}): thiếu licence_or_consent.")
        if stype == "creative_commons" and ("cc" not in lic.lower() and "creative commons" not in lic.lower()):
            errors.append(f"[QCD-25] Dòng {idx} ({cid}): creative_commons nhưng giấy phép '{lic}' không rõ CC.")
        if not re.match(r"^\d{2}:\d{2}:\d{2}$", stime):
            errors.append(f"[QCD-25] Dòng {idx} ({cid}): start_time='{stime}' không đúng định dạng hh:mm:ss.")

        if scene:
            scene_counts[scene] += 1
        if overlap in {"yes", "true", "1"}:
            overlap_count += 1

    for sc, min_n in REQUIRED_SCENES.items():
        if scene_counts[sc] < min_n:
            errors.append(f"[QCD-25] Thiếu loại cảnh '{sc}': hiện có {scene_counts[sc]}, yêu cầu >= {min_n}.")

    if overlap_count < 2:
        errors.append(f"[QCD-25] Thiếu overlap clip: hiện có {overlap_count}, yêu cầu >= 2.")

    return rows, errors


def check_frames(rows: list[dict], frames_dir: Path, team: str, expected_frames: int = 20, expected_w: int = 1280) -> list[str]:
    errors: list[str] = []
    for r in rows:
        cid = (r.get("clip_id") or "").strip()
        cdir = frames_dir / cid
        if not cdir.exists():
            errors.append(f"[QCD-27] Thiếu thư mục frame: {cdir}")
            continue

        jpgs = sorted(cdir.glob("*.jpg"))
        if len(jpgs) != expected_frames:
            errors.append(f"[QCD-27] {cid}: có {len(jpgs)}/{expected_frames} frame.")

        hashes: dict[str, str] = {}
        for i, jp in enumerate(jpgs, start=1):
            expected_name = f"{team}_{cid}_{i:03d}.jpg"
            if jp.name != expected_name:
                errors.append(f"[QCD-27] {cid}: sai tên/thứ tự '{jp.name}' (kỳ vọng '{expected_name}').")
            try:
                with Image.open(jp) as im:
                    w, h = im.size
                    if w != expected_w:
                        errors.append(f"[QCD-27] {cid}/{jp.name}: width={w}px (yêu cầu {expected_w}px).")
                    if h >= w:
                        errors.append(f"[QCD-27] {cid}/{jp.name}: ảnh dọc ({w}x{h}), yêu cầu quay ngang.")
            except Exception as e:
                errors.append(f"[QCD-27] {cid}/{jp.name}: lỗi đọc ảnh ({e}).")

            digest = md5_file(jp)
            if digest in hashes:
                errors.append(f"[QCD-27] {cid}: frame trùng hash giữa {hashes[digest]} và {jp.name}.")
            else:
                hashes[digest] = jp.name

    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate QCD-25 and QCD-27 data requirements.")
    parser.add_argument("--sources", default="sources.csv")
    parser.add_argument("--frames-dir", default="frames")
    parser.add_argument("--team", default="7ISGOAT")
    args = parser.parse_args()

    rows, src_errors = check_sources(Path(args.sources))
    frm_errors = check_frames(rows, Path(args.frames_dir), args.team)
    all_errors = src_errors + frm_errors

    print(f"=== KIỂM TRA QUY CÁCH DỮ LIỆU ({args.sources}) ===")
    print(f"Tổng số dòng clip: {len(rows)}")
    if not all_errors:
        print("PASS: Đạt toàn bộ QCD-25 và QCD-27!")
        sys.exit(0)
    else:
        print(f"PHÁT HIỆN {len(all_errors)} VẤN ĐỀ:")
        for e in all_errors:
            print(f"  - {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
