"""Kiem tra loi track: QCV-22 (flicker thuoc tinh) va QCV-23 (hinh giat > 10 px)."""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cvat_xml import Shape, parse_cvat_xml


def _shape_shift_px(a: Shape, b: Shape) -> float:
    """Khoang cach dich chuyen trung binh (px) giua hai shape lien tiep."""
    if len(a.points) == len(b.points) and a.points:
        dists = [math.hypot(p[0] - q[0], p[1] - q[1]) for p, q in zip(a.points, b.points)]
        return sum(dists) / len(dists)
    ax1, ay1, ax2, ay2 = a.bbox()
    bx1, by1, bx2, by2 = b.bbox()
    return math.hypot((ax1 + ax2 - bx1 - bx2) / 2.0, (ay1 + ay2 - by1 - by2) / 2.0)


def find_flickers(shapes: list[Shape]) -> list[dict]:
    """Phat hien QCV-22: thuoc tinh doi roi quay lai gia tri cu trong cung track."""
    by_track: dict[tuple[str, str], list[Shape]] = {}
    for s in shapes:
        by_track.setdefault((s.track_id, s.label), []).append(s)

    events: list[dict] = []
    for (tid, label), items in by_track.items():
        items.sort(key=lambda x: x.frame)
        attr_names = {k for s in items for k in s.attributes}
        for attr in sorted(attr_names):
            seq = [(s.frame, s.attributes[attr]) for s in items if attr in s.attributes]
            if len(seq) < 3:
                continue
            seen = {seq[0][1]}
            prev = seq[0][1]
            for frame, val in seq[1:]:
                if val != prev:
                    if val in seen:
                        events.append({
                            "code": "QCV-22",
                            "track_id": tid,
                            "label": label,
                            "attribute": attr,
                            "frame": frame,
                            "transition": f"{prev} -> {val}",
                        })
                    seen.add(val)
                prev = val
    return events


def find_jumps(shapes: list[Shape], max_jump_px: float = 10.0) -> list[dict]:
    """Phat hien QCV-23: hinh ve nhay qua max_jump_px giua hai frame lien nhau."""
    by_track: dict[tuple[str, str], list[Shape]] = {}
    for s in shapes:
        by_track.setdefault((s.track_id, s.label), []).append(s)

    events: list[dict] = []
    for (tid, label), items in by_track.items():
        items.sort(key=lambda x: x.frame)
        for a, b in zip(items, items[1:]):
            if b.frame != a.frame + 1:
                continue
            shift = _shape_shift_px(a, b)
            if shift > max_jump_px:
                events.append({
                    "code": "QCV-23",
                    "track_id": tid,
                    "label": label,
                    "frame_pair": f"{a.frame}->{b.frame}",
                    "shift_px": round(shift, 2),
                })
    return events


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit("Cach dung: py -3 code/qc_tracks.py <file_cvat.xml>")
    shapes = parse_cvat_xml(sys.argv[1])
    flickers = find_flickers(shapes)
    jumps = find_jumps(shapes)
    print(f"Tong shape: {len(shapes)} | QCV-22 (flicker): {len(flickers)} | QCV-23 (>10px): {len(jumps)}")
    for e in flickers + jumps:
        print(" -", e)


if __name__ == "__main__":
    main()
