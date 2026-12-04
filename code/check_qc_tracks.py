"""
Task 3 & Task 6: Check video track QC errors (QCV-22 flicker, QCV-23 jump > 10px)
and optionally compare against team-gold XML.

Usage:
    python code/check_qc_tracks.py --xml cvat_export/7ISGOAT_c01_ann1.xml
    python code/check_qc_tracks.py --xml cvat_export/7ISGOAT_c01_ann1.xml --gold cvat_export/7ISGOAT_c01_gold.xml
"""

import argparse
import math
from cvat_parser import Shape, VideoAnnotation, parse_cvat_xml
from compute_iaa import compute_iaa


def shape_centroid(s: Shape) -> tuple[float, float]:
    xs = [p[0] for p in s.points]
    ys = [p[1] for p in s.points]
    return sum(xs) / len(xs), sum(ys) / len(ys)


def find_qc_issues(ann: VideoAnnotation, jump_px: float = 10.0) -> list[dict]:
    issues: list[dict] = []
    for tid, track in sorted(ann.tracks.items()):
        frames = sorted(track.shapes.keys())

        # QCV-22: Attribute flicker (A -> B -> A across consecutive frames)
        attr_names = {k for s in track.shapes.values() for k in s.attributes}
        for name in sorted(attr_names):
            seq = [(f, track.shapes[f].attributes.get(name)) for f in frames]
            for i in range(1, len(seq) - 1):
                f_prev, v_prev = seq[i - 1]
                f_curr, v_curr = seq[i]
                f_next, v_next = seq[i + 1]
                if v_prev is not None and v_curr is not None and v_next is not None:
                    if v_curr != v_prev and v_prev == v_next:
                        issues.append({
                            "code": "QCV-22",
                            "severity": "chinh",
                            "track_id": tid,
                            "label": track.label,
                            "frame": f_curr,
                            "detail": f"Flicker thuộc tính '{name}': {v_prev}(f{f_prev}) -> {v_curr}(f{f_curr}) -> {v_next}(f{f_next})",
                        })

        # QCV-23: Geometry jump > 10 px between consecutive frames
        for i in range(1, len(frames)):
            f1, f2 = frames[i - 1], frames[i]
            if f2 - f1 != 1:
                continue
            c1 = shape_centroid(track.shapes[f1])
            c2 = shape_centroid(track.shapes[f2])
            dist = math.hypot(c2[0] - c1[0], c2[1] - c1[1])
            if dist > jump_px:
                issues.append({
                    "code": "QCV-23",
                    "severity": "nhe",
                    "track_id": tid,
                    "label": track.label,
                    "frame": f2,
                    "detail": f"Hình vẽ nhảy {dist:.1f} px giữa f{f1} và f{f2} (> {jump_px} px)",
                })

    return issues


def main() -> None:
    parser = argparse.ArgumentParser(description="Check QCV-22 / QCV-23 and optionally compare vs team-gold.")
    parser.add_argument("--xml", required=True, help="Annotator CVAT 1.1 XML")
    parser.add_argument("--gold", help="Optional team-gold CVAT 1.1 XML")
    parser.add_argument("--jump-px", type=float, default=10.0, help="Jump threshold in px (default 10)")
    args = parser.parse_args()

    ann = parse_cvat_xml(args.xml)
    issues = find_qc_issues(ann, jump_px=args.jump_px)

    print(f"=== KIỂM TRA LỖI TRACK ({args.xml}) ===")
    if not issues:
        print("Không phát hiện lỗi QCV-22 (flicker) hay QCV-23 (nhảy > 10px).")
    else:
        print(f"Phát hiện {len(issues)} cảnh báo:")
        for it in issues:
            print(f"  - [{it['code']} | {it['severity']}] track={it['track_id']} ({it['label']}) f{it['frame']}: {it['detail']}")

    if args.gold:
        gold = parse_cvat_xml(args.gold)
        res = compute_iaa(ann, gold)
        ov = res["overall"]
        print(f"\n=== SO VỚI TEAM-GOLD ({args.gold}) ===")
        print(f"F1 = {ov['f1']:.3f} (Precision={ov['precision']:.3f}, Recall={ov['recall']:.3f})")
        print(f"ID switch = {res['id_switches']}, Flicker = {res['flicker_ann1']}")


if __name__ == "__main__":
    main()
