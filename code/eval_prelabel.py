"""Danh gia pre-label theo tung track: dem giu / sua / xoa / bo sot."""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cvat_xml import Shape, parse_cvat_xml
from iaa_metrics import box_iou, polyline_distance_px


def _group_tracks(shapes: list[Shape]) -> dict[tuple[str, str], dict[int, Shape]]:
    tracks: dict[tuple[str, str], dict[int, Shape]] = {}
    for s in shapes:
        tracks.setdefault((s.track_id, s.label), {})[s.frame] = s
    return tracks


def _shapes_identical(a: Shape, b: Shape, tol_px: float = 2.0) -> bool:
    if a.label != b.label or a.shape_type != b.shape_type or a.attributes != b.attributes or a.occluded != b.occluded:
        return False
    if len(a.points) != len(b.points):
        return False
    return all(math.hypot(p[0] - q[0], p[1] - q[1]) <= tol_px for p, q in zip(a.points, b.points))


def _tracks_identical(ta: dict[int, Shape], tb: dict[int, Shape]) -> bool:
    if set(ta.keys()) != set(tb.keys()):
        return False
    return all(_shapes_identical(ta[f], tb[f]) for f in ta)


def _track_similarity(ta: dict[int, Shape], tb: dict[int, Shape]) -> float:
    common = set(ta.keys()) & set(tb.keys())
    if not common:
        return 0.0
    scores = []
    for f in common:
        sa, sb = ta[f], tb[f]
        if sa.shape_type == "polyline" or sb.shape_type == "polyline":
            scores.append(1.0 if polyline_distance_px(sa.points, sb.points) <= 25.0 else 0.0)
        else:
            scores.append(box_iou(sa.bbox(), sb.bbox()))
    return sum(scores) / len(common)


def compare_prelabel(pre_shapes: list[Shape], cor_shapes: list[Shape]) -> dict:
    """So pre-label voi ban da sua theo tung track: keep, edit, delete, missed."""
    pre_tracks = _group_tracks(pre_shapes)
    cor_tracks = _group_tracks(cor_shapes)

    matched_pre = set()
    matched_cor = set()
    keep = edit = 0

    # 1. Uu tien ghep track giu nguyen (track_id, label) trong CVAT
    for key in sorted(pre_tracks.keys() & cor_tracks.keys()):
        matched_pre.add(key)
        matched_cor.add(key)
        if _tracks_identical(pre_tracks[key], cor_tracks[key]):
            keep += 1
        else:
            edit += 1

    # 2. Ghep cac track con lai theo do chong lap khong gian >= 0.5 cung label
    candidates = []
    for pk, pt in pre_tracks.items():
        if pk in matched_pre:
            continue
        for ck, ct in cor_tracks.items():
            if ck in matched_cor or pk[1] != ck[1]:
                continue
            sim = _track_similarity(pt, ct)
            if sim >= 0.5:
                candidates.append((sim, pk, ck))
    candidates.sort(key=lambda x: x[0], reverse=True)
    for _, pk, ck in candidates:
        if pk in matched_pre or ck in matched_cor:
            continue
        matched_pre.add(pk)
        matched_cor.add(ck)
        if _tracks_identical(pre_tracks[pk], cor_tracks[ck]):
            keep += 1
        else:
            edit += 1

    delete = len(pre_tracks) - len(matched_pre)
    missed = len(cor_tracks) - len(matched_cor)
    return {
        "total_pre": len(pre_tracks),
        "total_corrected": len(cor_tracks),
        "keep": keep,
        "edit": edit,
        "delete": delete,
        "missed": missed,
    }


def main() -> None:
    if len(sys.argv) < 3:
        sys.exit("Cach dung: py -3 code/eval_prelabel.py <prelabel.xml> <corrected.xml>")
    res = compare_prelabel(parse_cvat_xml(sys.argv[1]), parse_cvat_xml(sys.argv[2]))
    print(res)


if __name__ == "__main__":
    main()
