"""
Task 3 (Round 1): Build a CVAT for video 1.1 XML from a keyframe spec (JSON),
interpolating linearly between keyframes exactly like CVAT's interpolation mode
(same vertex index -> linear blend; box corners -> linear blend).

Spec format (cvat_export/keyframes/<team>_<clip>_<ann>.json):
{
  "task": "7ISGOAT_c02", "annotator": "ann1", "size": 20,
  "tracks": [
    {"label": "traffic_light", "type": "box", "occluded": false,
     "attrs": {"color": "green"},
     "attr_changes": {"12": {"color": "red"}},          # optional, frame -> new values
     "kf": {"0": [[x1, y1], [x2, y2]], "9": [[...], [...]]}}
  ]
}
Frames are 0-based (frame 0 = file *_001.jpg). The track is visible from its first to its
last keyframe; if the last keyframe is before the final frame, an outside="1" shape is
written on the next frame (QCV-24: track ends when the object leaves the image).

Usage:
    python code/build_cvat_from_keyframes.py cvat_export/keyframes/7ISGOAT_c02_ann1.json
    python code/build_cvat_from_keyframes.py --all
"""

import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
KF_DIR = ROOT / "cvat_export" / "keyframes"
OUT_DIR = ROOT / "cvat_export"
TAG = {"box": "box", "polyline": "polyline", "polygon": "polygon"}


def lerp_pts(p0: list, p1: list, t: float) -> list[tuple[float, float]]:
    if len(p0) != len(p1):
        raise ValueError("Keyframes of one track must have the same number of vertices")
    return [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(p0, p1)]


def track_shapes(tr: dict) -> dict[int, list[tuple[float, float]]]:
    kfs = sorted((int(f), pts) for f, pts in tr["kf"].items())
    out: dict[int, list[tuple[float, float]]] = {}
    for (f0, p0), (f1, p1) in zip(kfs, kfs[1:]):
        for f in range(f0, f1):
            out[f] = lerp_pts(p0, p1, (f - f0) / (f1 - f0))
    out[kfs[-1][0]] = [tuple(p) for p in kfs[-1][1]]
    return out


def attrs_at(tr: dict, frame: int) -> dict[str, str]:
    attrs = dict(tr.get("attrs", {}))
    for f, change in sorted((int(k), v) for k, v in tr.get("attr_changes", {}).items()):
        if f <= frame:
            attrs.update(change)
    return attrs


def shape_el(parent: ET.Element, kind: str, frame: int, pts, outside: bool,
             occluded: bool, keyframe: bool, attrs: dict[str, str]) -> None:
    el = ET.SubElement(parent, TAG[kind], {
        "frame": str(frame),
        "outside": "1" if outside else "0",
        "occluded": "1" if occluded else "0",
        "keyframe": "1" if keyframe else "0",
    })
    if kind == "box":
        (x1, y1), (x2, y2) = pts
        el.set("xtl", f"{x1:.1f}"); el.set("ytl", f"{y1:.1f}")
        el.set("xbr", f"{x2:.1f}"); el.set("ybr", f"{y2:.1f}")
    else:
        el.set("points", ";".join(f"{x:.1f},{y:.1f}" for x, y in pts))
    for k, v in attrs.items():
        a = ET.SubElement(el, "attribute", {"name": k})
        a.text = v


def build(spec_path: Path) -> Path:
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    size = int(spec.get("size", 20))
    root = ET.Element("annotations")
    ET.SubElement(root, "version").text = "1.1"
    meta = ET.SubElement(ET.SubElement(root, "meta"), "task")
    ET.SubElement(meta, "name").text = f"{spec['task']}_{spec['annotator']}"
    ET.SubElement(meta, "size").text = str(size)
    ET.SubElement(meta, "mode").text = "interpolation"

    for tid, tr in enumerate(spec["tracks"]):
        t_el = ET.SubElement(root, "track", {"id": str(tid), "label": tr["label"], "source": "manual"})
        shapes = track_shapes(tr)
        kf_frames = {int(f) for f in tr["kf"]}
        changes = {int(f) for f in tr.get("attr_changes", {})}
        occ = bool(tr.get("occluded", False))
        for f in sorted(shapes):
            shape_el(t_el, tr["type"], f, shapes[f], False, occ,
                     f in kf_frames or f in changes, attrs_at(tr, f))
        last = max(shapes)
        if last + 1 < size:
            shape_el(t_el, tr["type"], last + 1, shapes[last], True, occ, True, attrs_at(tr, last))

    ET.indent(root, space="  ")
    out = OUT_DIR / f"{spec['task']}_{spec['annotator']}.xml"
    ET.ElementTree(root).write(out, encoding="utf-8", xml_declaration=True)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    ap.add_argument("specs", nargs="*", help="keyframe JSON files")
    ap.add_argument("--all", action="store_true", help="build every JSON in cvat_export/keyframes/")
    args = ap.parse_args()
    specs = sorted(KF_DIR.glob("*.json")) if args.all else [Path(p) for p in args.specs]
    for p in specs:
        out = build(p)
        print(f"{p.name} -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
