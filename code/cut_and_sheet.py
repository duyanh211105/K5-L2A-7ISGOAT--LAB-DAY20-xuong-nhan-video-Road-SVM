"""Cat 20 frame moi clip tu sources.csv bang ffmpeg va ghep contact_sheet.jpg (luoi 5x4)."""

import csv
import glob
import os
import shutil
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw

TEAM = "7ISGOAT"
ROOT = Path(__file__).resolve().parent.parent
SOURCES_CSV = ROOT / "sources.csv"
RAW_DIR = ROOT / "raw"
FRAMES_DIR = ROOT / "frames"


def find_ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    winget_dir = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet"
    for p in winget_dir.rglob("ffmpeg.exe"):
        return str(p)
    sys.exit("Khong tim thay ffmpeg. Hay cai dat hoac them vao PATH.")


def make_clip_sheet(frame_paths: list[Path], clip_id: str, out_path: Path) -> Image.Image:
    thumb_w, thumb_h = 320, 180
    cols, rows = 5, 4
    header_h = 28
    sheet = Image.new("RGB", (cols * thumb_w, header_h + rows * thumb_h), (24, 24, 28))
    draw = ImageDraw.Draw(sheet)
    draw.text((8, 6), f"{clip_id} ({len(frame_paths)} frames)", fill=(255, 255, 255))

    for idx, fp in enumerate(frame_paths[:20]):
        r, c = divmod(idx, cols)
        with Image.open(fp) as im:
            im = im.convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        x, y = c * thumb_w, header_h + r * thumb_h
        sheet.paste(im, (x, y))
        draw.rectangle([x + 2, y + 2, x + 38, y + 18], fill=(0, 0, 0))
        draw.text((x + 5, y + 4), f"f{idx+1:02d}", fill=(255, 220, 100))

    sheet.save(out_path, quality=88)
    return sheet


def main() -> None:
    if not SOURCES_CSV.exists():
        sys.exit(f"Chua co file {SOURCES_CSV}")

    ffmpeg = find_ffmpeg()
    clip_sheets: list[Image.Image] = []
    sheets_dir = FRAMES_DIR / "_sheets"
    sheets_dir.mkdir(parents=True, exist_ok=True)

    with open(SOURCES_CSV, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    for row in rows:
        clip_id = row["clip_id"].strip()
        video_file = row["video_file"].strip()
        start_time = row["start_time"].strip()
        src = RAW_DIR / video_file
        if not src.exists():
            print(f"[BO QUA] {clip_id}: khong thay {src}")
            continue

        out_dir = FRAMES_DIR / clip_id
        out_dir.mkdir(parents=True, exist_ok=True)
        for old in out_dir.glob("*.jpg"):
            old.unlink()

        pattern = str(out_dir / f"{TEAM}_{clip_id}_%03d.jpg")
        cmd = [
            ffmpeg, "-y", "-loglevel", "error",
            "-ss", start_time, "-i", str(src),
            "-vf", "fps=5,scale=1280:-2",
            "-frames:v", "20", "-q:v", "2", pattern,
        ]
        subprocess.run(cmd, check=True)

        frames = sorted(out_dir.glob(f"{TEAM}_{clip_id}_*.jpg"))
        print(f"[OK] {clip_id}: {len(frames)} frames tu {video_file} @ {start_time}")
        sheet = make_clip_sheet(frames, clip_id, sheets_dir / f"{clip_id}_sheet.jpg")
        clip_sheets.append(sheet)

    if clip_sheets:
        total_w = max(s.width for s in clip_sheets)
        total_h = sum(s.height + 12 for s in clip_sheets)
        master = Image.new("RGB", (total_w, total_h), (15, 15, 18))
        y = 0
        for s in clip_sheets:
            master.paste(s, (0, y))
            y += s.height + 12
        master.save(ROOT / "contact_sheet.jpg", quality=85)
        print(f"[OK] Da tao {ROOT / 'contact_sheet.jpg'}")


if __name__ == "__main__":
    main()
