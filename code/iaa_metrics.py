"""Do muc dong thuan (IAA): F1 theo lop (IoU >= 0.5), do lech polyline, Cohen's kappa, ID switch, flicker."""

import math
import sys
from pathlib import Path
from sklearn.metrics import cohen_kappa_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cvat_xml import Shape, parse_cvat_xml
from qc_tracks import find_flickers


def box_iou(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> float:
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    iw, ih = max(0.0, ix2 - ix1), max(0.0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0.0:
        return 0.0
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


def _resample_polyline(pts: list[tuple[float, float]], n: int = 20) -> list[tuple[float, float]]:
    if len(pts) <= 1:
        return pts * n
    segs = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    total = sum(segs)
    if total == 0:
        return [pts[0]] * n
    out = []
    for k in range(n):
        target = (k / (n - 1)) * total
        acc = 0.0
        for (ax, ay), (bx, by), seg in zip(pts, pts[1:], segs):
            if acc + seg >= target or seg == 0:
                t = (target - acc) / seg if seg > 0 else 0.0
                out.append((ax + t * (bx - ax), ay + t * (by - ay)))
                break
            acc += seg
    return out


def polyline_distance_px(pts_a: list[tuple[float, float]], pts_b: list[tuple[float, float]]) -> float:
    """Khoang cach trung binh doi xung (px) giua hai duong polyline."""
    ra, rb = _resample_polyline(pts_a), _resample_polyline(pts_b)
    d_ab = sum(min(math.hypot(p[0] - q[0], p[1] - q[1]) for q in rb) for p in ra) / len(ra)
    d_ba = sum(min(math.hypot(q[0] - p[0], q[1] - p[1]) for p in ra) for q in rb) / len(rb)
    return (d_ab + d_ba) / 2.0


def _match_frame_shapes(
    shapes_a: list[Shape],
    shapes_b: list[Shape],
    iou_thresh: float = 0.5,
    line_match_px: float = 25.0,
) -> tuple[list[tuple[Shape, Shape, float]], list[Shape], list[Shape]]:
    """Ghep cap tham lam theo IoU >= 0.5 (box/polygon) hoac khoang cach <= 25px (polyline)."""
    pairs: list[tuple[float, int, int, float]] = []
    for i, sa in enumerate(shapes_a):
        for j, sb in enumerate(shapes_b):
            if sa.shape_type == "polyline" or sb.shape_type == "polyline":
                dist = polyline_distance_px(sa.points, sb.points)
                if dist <= line_match_px:
                    pairs.append((-dist, i, j, dist))
            else:
                iou = box_iou(sa.bbox(), sb.bbox())
                if iou >= iou_thresh:
                    pairs.append((iou, i, j, iou))

    pairs.sort(key=lambda x: x[0], reverse=True)
    used_a, used_b = set(), set()
    matched: list[tuple[Shape, Shape, float]] = []
    for _, i, j, metric in pairs:
        if i in used_a or j in used_b:
            continue
        used_a.add(i)
        used_b.add(j)
        matched.append((shapes_a[i], shapes_b[j], metric))

    unmatched_a = [s for idx, s in enumerate(shapes_a) if idx not in used_a]
    unmatched_b = [s for idx, s in enumerate(shapes_b) if idx not in used_b]
    return matched, unmatched_a, unmatched_b


def compute_iaa(
    shapes_a: list[Shape],
    shapes_b: list[Shape],
    iou_thresh: float = 0.5,
    line_match_px: float = 25.0,
) -> dict:
    """Tinh F1 theo lop, do lech duong vach, Cohen's kappa, ID switch va flicker."""
    labels = sorted({s.label for s in shapes_a} | {s.label for s in shapes_b})
    frames = sorted({s.frame for s in shapes_a} | {s.frame for s in shapes_b})

    per_class: dict[str, dict] = {}
    all_matched: list[tuple[Shape, Shape, float]] = []
    line_dists: list[float] = []

    for lbl in labels:
        tp = fp = fn = 0
        for f in frames:
            fa = [s for s in shapes_a if s.label == lbl and s.frame == f]
            fb = [s for s in shapes_b if s.label == lbl and s.frame == f]
            matched, ua, ub = _match_frame_shapes(fa, fb, iou_thresh, line_match_px)
            tp += len(matched)
            fp += len(ua)
            fn += len(ub)
            all_matched.extend(matched)
            for sa, sb, m in matched:
                if sa.shape_type == "polyline" or sb.shape_type == "polyline":
                    line_dists.append(m)

        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
        per_class[lbl] = {
            "tp": tp, "fp": fp, "fn": fn,
            "precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4),
        }

    # Cohen's kappa tren cac thuoc tinh cua cap da ghep
    attr_names = sorted({k for sa, sb, _ in all_matched for k in (sa.attributes.keys() & sb.attributes.keys())})
    kappa: dict[str, float] = {}
    for attr in attr_names:
        va = [sa.attributes[attr] for sa, sb, _ in all_matched if attr in sa.attributes and attr in sb.attributes]
        vb = [sb.attributes[attr] for sa, sb, _ in all_matched if attr in sa.attributes and attr in sb.attributes]
        if len(set(va) | set(vb)) <= 1:
            kappa[attr] = 1.0 if va else 0.0
        else:
            kappa[attr] = round(float(cohen_kappa_score(va, vb)), 4)

    # Dem ID switch: cung track ben A nhung chuyen sang track_id khac ben B o frame sau (va nguoc lai)
    all_matched.sort(key=lambda x: x[0].frame)
    last_b_for_a: dict[tuple[str, str], str] = {}
    last_a_for_b: dict[tuple[str, str], str] = {}
    id_switches = 0
    for sa, sb, _ in all_matched:
        ka = (sa.label, sa.track_id)
        kb = (sb.label, sb.track_id)
        switched = False
        if ka in last_b_for_a and last_b_for_a[ka] != sb.track_id:
            switched = True
        if kb in last_a_for_b and last_a_for_b[kb] != sa.track_id:
            switched = True
        if switched:
            id_switches += 1
        last_b_for_a[ka] = sb.track_id
        last_a_for_b[kb] = sa.track_id

    tot_tp = sum(v["tp"] for v in per_class.values())
    tot_fp = sum(v["fp"] for v in per_class.values())
    tot_fn = sum(v["fn"] for v in per_class.values())
    overall_f1 = (2 * tot_tp / (2 * tot_tp + tot_fp + tot_fn)) if (2 * tot_tp + tot_fp + tot_fn) else 0.0

    return {
        "overall_f1": round(overall_f1, 4),
        "per_class": per_class,
        "line_offset_px": round(sum(line_dists) / len(line_dists), 2) if line_dists else None,
        "kappa": kappa,
        "id_switches": id_switches,
        "flickers_a": len(find_flickers(shapes_a)),
        "flickers_b": len(find_flickers(shapes_b)),
    }


def main() -> None:
    if len(sys.argv) < 3:
        sys.exit("Cach dung: py -3 code/iaa_metrics.py <ann1.xml> <ann2_or_gold.xml>")
    sa = parse_cvat_xml(sys.argv[1])
    sb = parse_cvat_xml(sys.argv[2])
    rep = compute_iaa(sa, sb)
    print(f"Overall F1: {rep['overall_f1']} | Line offset (px): {rep['line_offset_px']} | ID switch: {rep['id_switches']}")
    print(f"Flicker A/B: {rep['flickers_a']} / {rep['flickers_b']} | Kappa: {rep['kappa']}")
    for lbl, st in rep["per_class"].items():
        print(f"  - {lbl}: P={st['precision']} R={st['recall']} F1={st['f1']} (TP={st['tp']} FP={st['fp']} FN={st['fn']})")


if __name__ == "__main__":
    main()
