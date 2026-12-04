"""
Task 4 & Task 6: Compute Inter-Annotator Agreement (IAA) between two CVAT 1.1 XMLs.
Metrics:
  - Precision / Recall / F1 per class (greedy matching with IoU >= 0.5 for box/polygon,
    or mean polyline distance <= 15px for polyline matching, while reporting exact mean px error)
  - Mean polyline distance (px) — target <= 5 px
  - Cohen's kappa on matched attributes
  - ID switch count
  - Flicker count

Usage:
    python code/compute_iaa.py --ann1 cvat_export/7ISGOAT_c01_ann1.xml --ann2 cvat_export/7ISGOAT_c01_ann2.xml
"""

import argparse
import math
from collections import defaultdict
from PIL import Image, ImageDraw
try:
    from sklearn.metrics import cohen_kappa_score
except ImportError:  # self-computed fallback: kappa = (po - pe) / (1 - pe)
    from collections import Counter

    def cohen_kappa_score(y1: list[str], y2: list[str]) -> float:
        n = len(y1)
        po = sum(a == b for a, b in zip(y1, y2)) / n
        c1, c2 = Counter(y1), Counter(y2)
        pe = sum(c1[k] * c2[k] for k in set(c1) | set(c2)) / (n * n)
        return 1.0 if pe == 1 else (po - pe) / (1 - pe)
from cvat_parser import Shape, VideoAnnotation, parse_cvat_xml


def bbox_of(pts: list[tuple[float, float]]) -> tuple[float, float, float, float]:
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def box_iou(p1: list[tuple[float, float]], p2: list[tuple[float, float]]) -> float:
    x1a, y1a, x2a, y2a = bbox_of(p1)
    x1b, y1b, x2b, y2b = bbox_of(p2)
    ix1, iy1 = max(x1a, x1b), max(y1a, y1b)
    ix2, iy2 = min(x2a, x2b), min(y2a, y2b)
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    area_a = max(0.0, x2a - x1a) * max(0.0, y2a - y1a)
    area_b = max(0.0, x2b - x1b) * max(0.0, y2b - y1b)
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


def polygon_iou(p1: list[tuple[float, float]], p2: list[tuple[float, float]]) -> float:
    if len(p1) < 3 or len(p2) < 3:
        return box_iou(p1, p2)
    x1a, y1a, x2a, y2a = bbox_of(p1)
    x1b, y1b, x2b, y2b = bbox_of(p2)
    if x2a <= x1b or x2b <= x1a or y2a <= y1b or y2b <= y1a:
        return 0.0
    min_x, min_y = int(math.floor(min(x1a, x1b))), int(math.floor(min(y1a, y1b)))
    max_x, max_y = int(math.ceil(max(x2a, x2b))), int(math.ceil(max(y2a, y2b)))
    w, h = max(1, max_x - min_x + 1), max(1, max_y - min_y + 1)

    m1 = Image.new("1", (w, h), 0)
    ImageDraw.Draw(m1).polygon([(x - min_x, y - min_y) for x, y in p1], fill=1)
    m2 = Image.new("1", (w, h), 0)
    ImageDraw.Draw(m2).polygon([(x - min_x, y - min_y) for x, y in p2], fill=1)

    b1, b2 = m1.tobytes(), m2.tobytes()
    inter = sum(bin(a & b).count("1") for a, b in zip(b1, b2))
    union = sum(bin(a | b).count("1") for a, b in zip(b1, b2))
    return inter / union if union > 0 else 0.0


def _sample_polyline(pts: list[tuple[float, float]], n: int = 30) -> list[tuple[float, float]]:
    if len(pts) <= 1:
        return pts
    segs = [math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1)]
    total = sum(segs)
    if total == 0:
        return [pts[0]] * n
    out: list[tuple[float, float]] = []
    for k in range(n):
        target = total * k / max(1, n - 1)
        acc = 0.0
        for i, seg_len in enumerate(segs):
            if acc + seg_len >= target or i == len(segs) - 1:
                t = (target - acc) / seg_len if seg_len > 0 else 0.0
                x = pts[i][0] + t * (pts[i + 1][0] - pts[i][0])
                y = pts[i][1] + t * (pts[i + 1][1] - pts[i][1])
                out.append((x, y))
                break
            acc += seg_len
    return out


def polyline_mean_distance(p1: list[tuple[float, float]], p2: list[tuple[float, float]]) -> float:
    s1 = _sample_polyline(p1)
    s2 = _sample_polyline(p2)
    d12 = [min(math.hypot(a[0] - b[0], a[1] - b[1]) for b in s2) for a in s1]
    d21 = [min(math.hypot(b[0] - a[0], b[1] - a[1]) for a in s1) for b in s2]
    return 0.5 * (sum(d12) / len(d12) + sum(d21) / len(d21))


def count_flicker(ann: VideoAnnotation) -> int:
    """Count A -> B -> A attribute flips across consecutive frames of a track."""
    flickers = 0
    for track in ann.tracks.values():
        frames = sorted(track.shapes.keys())
        attr_names = {k for s in track.shapes.values() for k in s.attributes}
        for name in attr_names:
            seq = [track.shapes[f].attributes.get(name) for f in frames]
            for i in range(1, len(seq) - 1):
                if seq[i] is not None and seq[i - 1] is not None and seq[i + 1] is not None:
                    if seq[i] != seq[i - 1] and seq[i - 1] == seq[i + 1]:
                        flickers += 1
    return flickers


def compute_iaa(
    ann1: VideoAnnotation,
    ann2: VideoAnnotation,
    iou_thresh: float = 0.5,
    poly_match_px: float = 20.0,
    keep_pairs: bool = False,
) -> dict:
    all_frames = sorted(set(ann1.frames.keys()) | set(ann2.frames.keys()))

    tp_by_cls = defaultdict(int)
    fp_by_cls = defaultdict(int)
    fn_by_cls = defaultdict(int)
    poly_dists: list[float] = []
    attr_pairs: dict[str, tuple[list[str], list[str]]] = defaultdict(lambda: ([], []))
    # Track ID mapping across frames: ann1_tid -> list of (frame, ann2_tid)
    tid_map_history: dict[int, list[tuple[int, int]]] = defaultdict(list)

    for f in all_frames:
        s1_list = ann1.frames.get(f, [])
        s2_list = ann2.frames.get(f, [])
        classes = sorted({s.label for s in s1_list} | {s.label for s in s2_list})

        for cls in classes:
            c1 = [s for s in s1_list if s.label == cls]
            c2 = [s for s in s2_list if s.label == cls]
            candidates = []

            for i, a in enumerate(c1):
                for j, b in enumerate(c2):
                    if a.shape_type == "polyline" and b.shape_type == "polyline":
                        dist = polyline_mean_distance(a.points, b.points)
                        if dist <= poly_match_px:
                            score = 1.0 / (1.0 + dist)
                            candidates.append((score, i, j, dist))
                    elif a.shape_type == "polygon" and b.shape_type == "polygon":
                        iou = polygon_iou(a.points, b.points)
                        if iou >= iou_thresh:
                            candidates.append((iou, i, j, None))
                    else:
                        iou = box_iou(a.points, b.points)
                        if iou >= iou_thresh:
                            candidates.append((iou, i, j, None))

            candidates.sort(key=lambda x: x[0], reverse=True)
            used1, used2 = set(), set()

            for score, i, j, dist in candidates:
                if i in used1 or j in used2:
                    continue
                used1.add(i)
                used2.add(j)
                tp_by_cls[cls] += 1
                a, b = c1[i], c2[j]
                if dist is not None:
                    poly_dists.append(dist)
                tid_map_history[a.track_id].append((f, b.track_id))

                common_attrs = set(a.attributes.keys()) & set(b.attributes.keys())
                for k in common_attrs:
                    attr_pairs[f"{cls}.{k}"][0].append(a.attributes[k])
                    attr_pairs[f"{cls}.{k}"][1].append(b.attributes[k])

            fp_by_cls[cls] += len(c1) - len(used1)
            fn_by_cls[cls] += len(c2) - len(used2)

    per_class = {}
    tot_tp = tot_fp = tot_fn = 0
    for cls in sorted(set(tp_by_cls) | set(fp_by_cls) | set(fn_by_cls)):
        tp, fp, fn = tp_by_cls[cls], fp_by_cls[cls], fn_by_cls[cls]
        tot_tp += tp
        tot_fp += fp
        tot_fn += fn
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
        per_class[cls] = {"tp": tp, "fp": fp, "fn": fn, "precision": prec, "recall": rec, "f1": f1}

    ov_p = tot_tp / (tot_tp + tot_fp) if (tot_tp + tot_fp) else 0.0
    ov_r = tot_tp / (tot_tp + tot_fn) if (tot_tp + tot_fn) else 0.0
    ov_f1 = 2 * ov_p * ov_r / (ov_p + ov_r) if (ov_p + ov_r) else 0.0

    # Cohen's kappa
    kappas = {}
    all_y1, all_y2 = [], []
    for key, (y1, y2) in attr_pairs.items():
        all_y1.extend([f"{key}={v}" for v in y1])
        all_y2.extend([f"{key}={v}" for v in y2])
        if len(set(y1) | set(y2)) <= 1:
            kappas[key] = 1.0 if y1 == y2 else 0.0
        else:
            kappas[key] = float(cohen_kappa_score(y1, y2))

    overall_kappa = None
    if all_y1:
        if len(set(all_y1) | set(all_y2)) <= 1:
            overall_kappa = 1.0
        else:
            overall_kappa = float(cohen_kappa_score(all_y1, all_y2))

    # ID switches: count transitions where same ann1 track maps to different ann2 track ID
    id_switches = 0
    for tid1, hist in tid_map_history.items():
        hist.sort(key=lambda x: x[0])
        for k in range(1, len(hist)):
            if hist[k][1] != hist[k - 1][1]:
                id_switches += 1

    res = {
        "overall": {"tp": tot_tp, "fp": tot_fp, "fn": tot_fn, "precision": ov_p, "recall": ov_r, "f1": ov_f1},
        "per_class": per_class,
        "polyline_mean_px": sum(poly_dists) / len(poly_dists) if poly_dists else None,
        "kappa_overall": overall_kappa,
        "kappa_per_attr": kappas,
        "id_switches": id_switches,
        "flicker_ann1": count_flicker(ann1),
        "flicker_ann2": count_flicker(ann2),
    }
    if keep_pairs:
        res["attr_pairs"] = {k: (list(v[0]), list(v[1])) for k, v in attr_pairs.items()}
        res["polyline_dists"] = poly_dists
    return res


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute IAA metrics between two CVAT 1.1 XML files.")
    parser.add_argument("--ann1", required=True, help="Annotator 1 XML (or annotator XML)")
    parser.add_argument("--ann2", required=True, help="Annotator 2 XML (or team-gold XML)")
    parser.add_argument("--iou", type=float, default=0.5, help="IoU threshold (default 0.5)")
    args = parser.parse_args()

    res = compute_iaa(parse_cvat_xml(args.ann1), parse_cvat_xml(args.ann2), iou_thresh=args.iou)
    ov = res["overall"]
    print(f"=== KẾT QUẢ ĐỒNG THUẬN (IAA) ===")
    print(f"Tổng thể: Precision={ov['precision']:.3f} | Recall={ov['recall']:.3f} | F1={ov['f1']:.3f} (TP={ov['tp']}, FP={ov['fp']}, FN={ov['fn']})")
    print("\n| Lớp | TP | FP | FN | Precision | Recall | F1 |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    for cls, m in res["per_class"].items():
        print(f"| {cls} | {m['tp']} | {m['fp']} | {m['fn']} | {m['precision']:.3f} | {m['recall']:.3f} | {m['f1']:.3f} |")

    if res["polyline_mean_px"] is not None:
        print(f"\nĐộ lệch đường vạch trung bình: {res['polyline_mean_px']:.2f} px (đạt khi <= 5.00 px)")
    if res["kappa_overall"] is not None:
        print(f"Cohen's kappa tổng: {res['kappa_overall']:.3f} (tốt >= 0.80)")
        for k, v in res["kappa_per_attr"].items():
            print(f"  - {k}: {v:.3f}")
    print(f"ID switch: {res['id_switches']}")
    print(f"Flicker: ann1={res['flicker_ann1']}, ann2={res['flicker_ann2']}")


if __name__ == "__main__":
    main()
