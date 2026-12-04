"""
Task 2: Evaluate pre-label XML against human-corrected XML.
Counts: keep (giữ), edit (sửa), delete (xoá), missed (bỏ sót), and ID switches.

Usage:
    python code/eval_prelabel.py --prelabel pre.xml --corrected fixed.xml --limit 10
"""

import argparse
import math
from cvat_parser import Shape, Track, parse_cvat_xml


def shape_center(s: Shape) -> tuple[float, float]:
    xs = [p[0] for p in s.points]
    ys = [p[1] for p in s.points]
    return sum(xs) / len(xs), sum(ys) / len(ys)


def shapes_equal(a: Shape, b: Shape, px_tol: float = 2.0) -> bool:
    if a.label != b.label or a.shape_type != b.shape_type:
        return False
    if a.attributes != b.attributes or a.occluded != b.occluded:
        return False
    if len(a.points) != len(b.points):
        return False
    for (x1, y1), (x2, y2) in zip(a.points, b.points):
        if math.hypot(x1 - x2, y1 - y2) > px_tol:
            return False
    return True


def tracks_identical(t1: Track, t2: Track, px_tol: float = 2.0) -> bool:
    if t1.label != t2.label or set(t1.shapes.keys()) != set(t2.shapes.keys()):
        return False
    return all(shapes_equal(t1.shapes[f], t2.shapes[f], px_tol) for f in t1.shapes)


def box_iou(p1: list[tuple[float, float]], p2: list[tuple[float, float]]) -> float:
    x1a, y1a = min(p[0] for p in p1), min(p[1] for p in p1)
    x2a, y2a = max(p[0] for p in p1), max(p[1] for p in p1)
    x1b, y1b = min(p[0] for p in p2), min(p[1] for p in p2)
    x2b, y2b = max(p[0] for p in p2), max(p[1] for p in p2)
    ix1, iy1 = max(x1a, x1b), max(y1a, y1b)
    ix2, iy2 = min(x2a, x2b), min(y2a, y2b)
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    area_a = max(0.0, x2a - x1a) * max(0.0, y2a - y1a)
    area_b = max(0.0, x2b - x1b) * max(0.0, y2b - y1b)
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


def evaluate_prelabel(pre_xml: str, fix_xml: str, limit: int | None = 10, px_tol: float = 2.0) -> dict:
    pre = parse_cvat_xml(pre_xml)
    fix = parse_cvat_xml(fix_xml)

    pre_ids = sorted(pre.tracks.keys())
    if limit is not None:
        pre_ids = pre_ids[:limit]

    keep, edit, delete = 0, 0, 0
    matched_fix_ids: set[int] = set()

    for tid in pre_ids:
        pt = pre.tracks[tid]
        if tid in fix.tracks:
            ft = fix.tracks[tid]
            matched_fix_ids.add(tid)
            if tracks_identical(pt, ft, px_tol=px_tol):
                keep += 1
            else:
                edit += 1
        else:
            delete += 1

    missed = len([tid for tid in fix.tracks if tid not in pre.tracks])

    # Count pre-label ID switches: how many times a single corrected track matches >1 pre-label track across frames
    id_switches = 0
    for ftid, ft in fix.tracks.items():
        prev_pid = None
        for f in sorted(ft.shapes.keys()):
            fs = ft.shapes[f]
            best_pid, best_iou = None, 0.5
            for ps in pre.frames.get(f, []):
                if ps.label != fs.label:
                    continue
                iou = box_iou(fs.points, ps.points)
                if iou >= best_iou:
                    best_iou = iou
                    best_pid = ps.track_id
            if best_pid is not None:
                if prev_pid is not None and best_pid != prev_pid:
                    id_switches += 1
                prev_pid = best_pid

    total_pre = keep + edit + delete
    return {
        "evaluated_pre_tracks": total_pre,
        "keep": keep,
        "edit": edit,
        "delete": delete,
        "missed": missed,
        "id_switches": id_switches,
        "keep_rate": keep / total_pre if total_pre else 0.0,
        "edit_rate": edit / total_pre if total_pre else 0.0,
        "delete_rate": delete / total_pre if total_pre else 0.0,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate pre-label vs human-corrected CVAT XML.")
    parser.add_argument("--prelabel", required=True, help="Pre-label CVAT XML")
    parser.add_argument("--corrected", required=True, help="Human-corrected CVAT XML")
    parser.add_argument("--limit", type=int, default=10, help="Evaluate first N pre-label tracks (0 = all)")
    args = parser.parse_args()

    res = evaluate_prelabel(args.prelabel, args.corrected, limit=None if args.limit == 0 else args.limit)
    print("| Loại | Số lượng | Tỉ lệ |")
    print("|---|---:|---:|")
    print(f"| Giữ (Accept) | {res['keep']} | {res['keep_rate']*100:.1f}% |")
    print(f"| Sửa (Edit) | {res['edit']} | {res['edit_rate']*100:.1f}% |")
    print(f"| Xoá (Delete) | {res['delete']} | {res['delete_rate']*100:.1f}% |")
    print(f"| Bỏ sót (Missed) | {res['missed']} | — |")
    print(f"| ID switch trước khi sửa | {res['id_switches']} | — |")


if __name__ == "__main__":
    main()
