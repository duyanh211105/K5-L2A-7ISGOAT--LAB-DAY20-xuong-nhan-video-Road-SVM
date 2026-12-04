"""Kiem tra quy cach du lieu (QCD-25, QCD-27) tren sources.csv va frames/."""

import csv
import hashlib
import re
import sys
from pathlib import Path
from PIL import Image

TEAM = "7ISGOAT"
ROOT = Path(__file__).resolve().parent.parent
SOURCES_CSV = ROOT / "sources.csv"
FRAMES_DIR = ROOT / "frames"

ALLOWED_SOURCES = {"tu_quay", "dashcam_nguoi_than", "creative_commons"}
REQUIRED_COLS = [
    "clip_id", "video_file", "source_type", "url_or_owner",
    "licence_or_consent", "recorded_date", "location",
    "start_time", "scene", "conditions", "overlap", "note",
]


def file_md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def main() -> None:
    if not SOURCES_CSV.exists():
        sys.exit(f"Thieu {SOURCES_CSV}")

    with open(SOURCES_CSV, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing_cols = [c for c in REQUIRED_COLS if c not in (reader.fieldnames or [])]
        if missing_cols:
            sys.exit(f"QCD-25 LOI: Thieu cot trong sources.csv: {missing_cols}")
        rows = list(reader)

    errors: list[str] = []
    overlap_count = 0
    scene_text = []

    for r in rows:
        cid = r["clip_id"].strip()
        stype = r["source_type"].strip()
        if stype not in ALLOWED_SOURCES:
            errors.append(f"QCD-25 [{cid}]: source_type '{stype}' khong hop le")
        if not r["url_or_owner"].strip() or not r["licence_or_consent"].strip():
            errors.append(f"QCD-25 [{cid}]: thieu url_or_owner hoac licence_or_consent")
        if r["overlap"].strip().lower() == "yes":
            overlap_count += 1
        scene_text.append(f"{r['scene']} {r['conditions']}".lower())

        cdir = FRAMES_DIR / cid
        if not cdir.exists():
            errors.append(f"QCD-27 [{cid}]: khong thay thu muc {cdir}")
            continue

        jpgs = sorted(cdir.glob("*.jpg"))
        if len(jpgs) != 20:
            errors.append(f"QCD-27 [{cid}]: co {len(jpgs)} frame (yeu cau dung 20)")

        hashes = {}
        for idx, fp in enumerate(jpgs, 1):
            expected_name = f"{TEAM}_{cid}_{idx:03d}.jpg"
            if fp.name != expected_name:
                errors.append(f"QCD-27 [{cid}]: ten file '{fp.name}' != '{expected_name}'")
            with Image.open(fp) as im:
                if im.width != 1280:
                    errors.append(f"QCD-27 [{cid}] {fp.name}: width={im.width} != 1280")
            h = file_md5(fp)
            if h in hashes:
                errors.append(f"QCD-27 [{cid}]: frame trung {fp.name} == {hashes[h]}")
            hashes[h] = fp.name

    if len(rows) < 10:
        errors.append(f"Tong so clip = {len(rows)} (< 10)")
    if overlap_count != 2:
        errors.append(f"So overlap clip = {overlap_count} (yeu cau dung 2)")

    joined = " | ".join(scene_text)
    print(f"So clip: {len(rows)} | Overlap: {overlap_count}")
    print("Kiem tra nhanh loai canh (thong ke tu cot scene/conditions):")
    for label, pat in [
        ("Giao lo co den", r"giao\s*lo|den"),
        ("Duong vach ro", r"vach\s*ro"),
        ("Hem / vach mo", r"hem|vach\s*mo|khong\s*vach"),
        ("Nhieu bien bao", r"bien"),
        ("Dem / mua", r"dem|mua"),
    ]:
        cnt = sum(1 for s in scene_text if re.search(pat, s))
        print(f"  - {label}: {cnt} clip")

    if errors:
        print("\nCAC LOI CAN SUA:")
        for e in errors:
            print(" -", e)
        sys.exit(1)
    print("\nDAT TAT CA QUY CACH QCD-25 VA QCD-27!")


if __name__ == "__main__":
    main()
