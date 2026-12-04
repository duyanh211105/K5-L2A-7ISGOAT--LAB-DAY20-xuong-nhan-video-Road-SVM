"""
Search YouTube with Creative Commons filter (sp=EgIwAQ%3D%3D) for Vietnam driving/dashcam videos
and verify the license field is explicitly Creative Commons.

Usage:
    python code/find_cc_videos.py
"""

import json
import subprocess
import sys
import urllib.parse

QUERIES = [
    "Hanoi dashcam driving",
    "Ho Chi Minh City driving POV",
    "Vietnam traffic dashcam",
    "camera hanh trinh Ha Noi",
    "lai xe pho Sai Gon",
]


def search_cc(query: str, max_items: int = 8) -> list[dict]:
    encoded = urllib.parse.quote_plus(query)
    # sp=EgIwAQ%3D%3D is YouTube's built-in "Creative Commons" search filter
    url = f"https://www.youtube.com/results?search_query={encoded}&sp=EgIwAQ%3D%3D"
    cmd = [
        sys.executable, "-m", "yt_dlp",
        "--flat-playlist",
        "--playlist-end", str(max_items),
        "--dump-json",
        url,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    entries = []
    for line in proc.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return entries


def verify_video(video_id: str) -> dict | None:
    url = f"https://www.youtube.com/watch?v={video_id}"
    cmd = [
        sys.executable, "-m", "yt_dlp",
        "--skip-download",
        "--dump-json",
        url,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0 or not proc.stdout.strip():
        return None
    try:
        info = json.loads(proc.stdout.splitlines()[0])
    except json.JSONDecodeError:
        return None
    lic = str(info.get("license") or "")
    width = info.get("width") or 0
    height = info.get("height") or 0
    duration = info.get("duration") or 0
    if "creative commons" not in lic.lower():
        return None
    if height < 720 or width <= height or duration < 15:
        return None
    return {
        "url": url,
        "title": info.get("title", ""),
        "channel": info.get("channel", "") or info.get("uploader", ""),
        "license": lic,
        "resolution": f"{width}x{height}",
        "duration": duration,
        "upload_date": info.get("upload_date", ""),
    }


def main() -> None:
    seen = set()
    verified = []
    for q in QUERIES:
        print(f"Searching CC: {q} ...", flush=True)
        for entry in search_cc(q, max_items=6):
            vid = entry.get("id")
            if not vid or vid in seen:
                continue
            seen.add(vid)
            info = verify_video(vid)
            if info:
                verified.append(info)
                print(
                    f"  [CC OK] {info['url']} | {info['resolution']} | {info['duration']}s | "
                    f"{info['channel']} | {info['title']}",
                    flush=True,
                )
            if len(verified) >= 15:
                break
        if len(verified) >= 15:
            break

    print(f"\nFound {len(verified)} verified CC horizontal >=720p videos.")
    with open("cc_candidates.json", "w", encoding="utf-8") as f:
        json.dump(verified, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
