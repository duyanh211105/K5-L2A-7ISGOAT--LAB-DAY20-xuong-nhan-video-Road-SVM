"""
Task 4 / Task 6: run IAA on both overlap clips (c02, c10), pool the counts and save a JSON
that iaa_report.md is filled from.

Pooled F1 = from summed TP/FP/FN of both clips (not the mean of two F1s).
Pooled kappa = Cohen's kappa over all matched attribute pairs of both clips.

Usage:
    python code/run_iaa_overlap.py --round v0                       # *_ann1.xml vs *_ann2.xml
    python code/run_iaa_overlap.py --round v1 --suffix1 ann1_v1 --suffix2 ann2_v1
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from compute_iaa import cohen_kappa_score, compute_iaa
from cvat_parser import parse_cvat_xml

ROOT = Path(__file__).resolve().parent.parent
CLIPS = ["c02", "c10"]


def prf(tp: int, fp: int, fn: int) -> dict:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": p, "recall": r,
            "f1": 2 * p * r / (p + r) if p + r else 0.0}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="v0")
    ap.add_argument("--suffix1", default="ann1")
    ap.add_argument("--suffix2", default="ann2")
    args = ap.parse_args()

    per_clip, pooled_cls = {}, defaultdict(lambda: [0, 0, 0])
    poly_px, y1_all, y2_all = [], [], []
    attr_all: dict[str, tuple[list, list]] = defaultdict(lambda: ([], []))
    id_sw = flick1 = flick2 = 0

    for c in CLIPS:
        a1 = parse_cvat_xml(ROOT / "cvat_export" / f"7ISGOAT_{c}_{args.suffix1}.xml")
        a2 = parse_cvat_xml(ROOT / "cvat_export" / f"7ISGOAT_{c}_{args.suffix2}.xml")
        res = compute_iaa(a1, a2, keep_pairs=True)
        per_clip[c] = {k: v for k, v in res.items() if k != "attr_pairs"}
        for cls, m in res["per_class"].items():
            pooled_cls[cls][0] += m["tp"]; pooled_cls[cls][1] += m["fp"]; pooled_cls[cls][2] += m["fn"]
        poly_px += res["polyline_dists"]
        for key, (y1, y2) in res["attr_pairs"].items():
            attr_all[key][0].extend(y1); attr_all[key][1].extend(y2)
            y1_all += [f"{key}={v}" for v in y1]; y2_all += [f"{key}={v}" for v in y2]
        id_sw += res["id_switches"]; flick1 += res["flicker_ann1"]; flick2 += res["flicker_ann2"]

    per_class = {cls: prf(*v) for cls, v in sorted(pooled_cls.items())}
    tot = [sum(v[i] for v in pooled_cls.values()) for i in range(3)]

    def kappa(y1: list, y2: list) -> float:
        if len(set(y1) | set(y2)) <= 1:
            return 1.0 if y1 == y2 else 0.0
        return float(cohen_kappa_score(y1, y2))

    pooled = {
        "overall": prf(*tot),
        "per_class": per_class,
        "polyline_mean_px": sum(poly_px) / len(poly_px) if poly_px else None,
        "kappa_overall": kappa(y1_all, y2_all) if y1_all else None,
        "kappa_per_attr": {k: kappa(*v) for k, v in sorted(attr_all.items())},
        "n_attr_pairs": len(y1_all),
        "id_switches": id_sw,
        "flicker": flick1 + flick2,
    }
    out = ROOT / "results" / f"iaa_{args.round}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"round": args.round, "clips": CLIPS, "pooled": pooled,
                               "per_clip": per_clip}, indent=2, ensure_ascii=False), encoding="utf-8")

    o = pooled["overall"]
    print(f"[{args.round}] pooled {'+'.join(CLIPS)}: P={o['precision']:.3f} R={o['recall']:.3f} "
          f"F1={o['f1']:.3f} (TP={o['tp']} FP={o['fp']} FN={o['fn']})")
    for cls, m in per_class.items():
        print(f"  {cls:14s} F1={m['f1']:.3f} (TP={m['tp']} FP={m['fp']} FN={m['fn']})")
    print(f"  lane mean px={pooled['polyline_mean_px']:.2f}  kappa={pooled['kappa_overall']:.3f} "
          f"(n={pooled['n_attr_pairs']})  ID switch={id_sw}  flicker={flick1 + flick2}")
    for k, v in pooled["kappa_per_attr"].items():
        print(f"  kappa {k}: {v:.3f} (n={len(attr_all[k][0])})")
    print(f"-> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
