"""
Task 0: Cut 20 frames (4s @ 5fps, width 1280px) per clip from sources.csv
and build 5x4 contact sheets using ffmpeg + Pillow.

Usage:
    python code/extract_frames.py --team 7ISGOAT --sources sources.csv
    python code/extract_frames.py --team 7ISGOAT --sources sources.csv --download
"""

import argparse
import csv
import math
import shutil
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw


def get_ffmpeg_exe() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        raise RuntimeError(
            "Không tìm thấy ffmpeg trong PATH và chưa cài imageio-ffmpeg. "
            "Hãy cài ffmpeg hoặc chạy: pip install imageio-ffmpeg"
        )


def _hms_to_seconds(hms: str) -> int:
    parts = [int(p) for p in hms.strip().split(":")]
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    if len(parts) == 2:
        return parts[0] * 60 + parts[1]
    return parts[0]


def _seconds_to_hms(sec: int) -> str:
    h, rem = divmod(max(0, sec), 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def _extract_url(url_or_owner: str) -> str:
    for token in url_or_owner.split():
        if token.startswith("http://") or token.startswith("https://"):
            return token.strip()
    return url_or_owner.strip()


def download_cc_video(url_or_owner: str, output_path: Path, licence: str, ffmpeg_exe: str, start_time: str = "00:00:10", section_sec: int = 10) -> None:
    url = _extract_url(url_or_owner)
    if not url.startswith("http"):
        raise ValueError(f"Thiếu URL hợp lệ để tải {output_path.name}: '{url_or_owner}'")
    if "cc" not in licence.lower() and "creative commons" not in licence.lower():
        raise ValueError(
            f"Từ chối tải {output_path.name}: licence_or_consent='{licence}' "
            "không phải Creative Commons (vi phạm QCD-25)."
        )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    start_s = _hms_to_seconds(start_time)
    end_hms = _seconds_to_hms(start_s + section_sec)
    cmd = [
        sys.executable, "-m", "yt_dlp",
        "--ffmpeg-location", ffmpeg_exe,
        "-f", "bv*[height<=1080][ext=mp4]/b[height<=1080][ext=mp4]/best[height<=1080]",
        "--download-sections", f"*{start_time}-{end_hms}",
        "--force-keyframes-at-cuts",
        "--merge-output-format", "mp4",
        "-o", str(output_path),
        url,
    ]
    print(f"[DOWNLOAD] {output_path.name} ({start_time}..{end_hms}) from {url}", flush=True)
    subprocess.run(cmd, check=True)


def _get_duration_seconds(ffmpeg_exe: str, video_path: Path) -> float:
    proc = subprocess.run(
        [ffmpeg_exe, "-i", str(video_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    import re
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr)
    if not m:
        return 0.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def extract_clip_frames(
    ffmpeg_exe: str,
    video_path: Path,
    out_dir: Path,
    team: str,
    clip_id: str,
    start_time: str,
    fps: int = 5,
    num_frames: int = 20,
    width: int = 1280,
) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("*.jpg"):
        old.unlink()

    pattern = str(out_dir / f"{team}_{clip_id}_%03d.jpg")
    cmd = [
        ffmpeg_exe,
        "-y",
        "-ss", start_time,
        "-i", str(video_path),
        "-vf", f"fps={fps},scale={width}:-2",
        "-frames:v", str(num_frames),
        "-q:v", "2",
        pattern,
    ]
    print(f"[FFMPEG] {clip_id}: {video_path.name} @ {start_time}")
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    frames = sorted(out_dir.glob(f"{team}_{clip_id}_*.jpg"))
    if len(frames) != num_frames:
        print(f"  [WARN] {clip_id}: chỉ xuất được {len(frames)}/{num_frames} frame!")
    return frames


def make_contact_sheet(
    image_paths: list[Path],
    output_path: Path,
    cols: int = 5,
    rows: int = 4,
    thumb_w: int = 320,
    thumb_h: int = 180,
    title: str = "",
) -> None:
    if not image_paths:
        return
    header_h = 32 if title else 0
    sheet = Image.new("RGB", (cols * thumb_w, rows * thumb_h + header_h), (20, 20, 20))
    draw = ImageDraw.Draw(sheet)
    if title:
        draw.text((10, 8), title, fill=(255, 255, 255))

    for idx, img_path in enumerate(image_paths[: cols * rows]):
        r, c = divmod(idx, cols)
        with Image.open(img_path) as im:
            im = im.convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
            sheet.paste(im, (c * thumb_w, header_h + r * thumb_h))
        draw.rectangle(
            [c * thumb_w + 4, header_h + r * thumb_h + 4, c * thumb_w + 150, header_h + r * thumb_h + 22],
            fill=(0, 0, 0),
        )
        draw.text((c * thumb_w + 8, header_h + r * thumb_h + 6), img_path.name, fill=(255, 255, 0))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output_path, quality=88)


def main() -> None:
    parser = argparse.ArgumentParser(description="Cut 20 frames/clip and build contact sheets.")
    parser.add_argument("--sources", default="sources.csv", help="Path to sources.csv")
    parser.add_argument("--raw-dir", default="raw", help="Directory containing raw videos")
    parser.add_argument("--frames-dir", default="frames", help="Output frames directory")
    parser.add_argument("--team", default="7ISGOAT", help="Team name prefix")
    parser.add_argument("--download", action="store_true", help="Download missing CC videos with yt-dlp")
    args = parser.parse_args()

    ffmpeg_exe = get_ffmpeg_exe()
    raw_dir = Path(args.raw_dir)
    frames_dir = Path(args.frames_dir)
    master_samples: list[Path] = []

    with open(args.sources, "r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    for row in rows:
        clip_id = row["clip_id"].strip()
        video_file = row["video_file"].strip()
        start_time = row["start_time"].strip() or "00:00:00"
        video_path = raw_dir / video_file

        if not video_path.exists():
            if args.download and row["source_type"].strip() == "creative_commons":
                download_cc_video(
                    row["url_or_owner"].strip(),
                    video_path,
                    row["licence_or_consent"].strip(),
                    ffmpeg_exe=ffmpeg_exe,
                    start_time=start_time,
                )
            else:
                print(f"[SKIP] {clip_id}: không thấy file {video_path}")
                continue

        # If video was pre-trimmed by --download-sections, seek from 00:00:00
        dur = _get_duration_seconds(ffmpeg_exe, video_path)
        effective_start = start_time if dur >= _hms_to_seconds(start_time) + 4 else "00:00:00"

        clip_frames = extract_clip_frames(
            ffmpeg_exe=ffmpeg_exe,
            video_path=video_path,
            out_dir=frames_dir / clip_id,
            team=args.team,
            clip_id=clip_id,
            start_time=effective_start,
        )
        if clip_frames:
            make_contact_sheet(
                clip_frames,
                frames_dir / f"{clip_id}_contact_sheet.jpg",
                cols=5,
                rows=4,
                title=f"{args.team} | {clip_id} | {row.get('scene', '')} | {row.get('conditions', '')}",
            )
            # Take 2 representative frames per clip for master contact_sheet.jpg (10 clips -> 20 tiles)
            master_samples.append(clip_frames[0])
            if len(clip_frames) > 10:
                master_samples.append(clip_frames[10])

    if master_samples:
        cols = 5
        rows_cnt = max(1, math.ceil(len(master_samples) / cols))
        make_contact_sheet(
            master_samples,
            Path("contact_sheet.jpg"),
            cols=cols,
            rows=rows_cnt,
            title=f"{args.team} — Master Contact Sheet ({len(master_samples)} preview frames)",
        )
        print("[OK] Đã tạo contact_sheet.jpg")


if __name__ == "__main__":
    main()
