"""Doc va ghi file XML dinh dang CVAT for video 1.1."""

from dataclasses import dataclass, field
from pathlib import Path
import xml.etree.ElementTree as ET


@dataclass
class Shape:
    track_id: str
    label: str
    frame: int
    shape_type: str  # "box", "polyline", "polygon"
    points: list[tuple[float, float]]
    occluded: bool = False
    keyframe: bool = True
    attributes: dict[str, str] = field(default_factory=dict)

    def bbox(self) -> tuple[float, float, float, float]:
        if self.shape_type == "box" and len(self.points) >= 2:
            (x1, y1), (x2, y2) = self.points[0], self.points[1]
            return (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
        xs = [p[0] for p in self.points]
        ys = [p[1] for p in self.points]
        return (min(xs), min(ys), max(xs), max(ys))


def _parse_points(text: str) -> list[tuple[float, float]]:
    pts: list[tuple[float, float]] = []
    for pair in text.strip().split(";"):
        if not pair.strip():
            continue
        x_s, y_s = pair.split(",")
        pts.append((float(x_s), float(y_s)))
    return pts


def parse_cvat_xml(xml_path: str | Path) -> list[Shape]:
    """Doc cac shape con hieu luc (bo qua outside='1') tu file CVAT for video 1.1."""
    tree = ET.parse(xml_path)
    root = tree.getroot()
    shapes: list[Shape] = []

    for track in root.findall("track"):
        tid = track.get("id", "")
        label = track.get("label", "")
        for child in track:
            if child.tag not in ("box", "polyline", "polygon"):
                continue
            if child.get("outside") == "1":
                continue
            if child.tag == "box":
                pts = [
                    (float(child.attrib["xtl"]), float(child.attrib["ytl"])),
                    (float(child.attrib["xbr"]), float(child.attrib["ybr"])),
                ]
            else:
                pts = _parse_points(child.attrib["points"])

            attrs = {
                a.attrib["name"]: (a.text or "").strip()
                for a in child.findall("attribute")
                if "name" in a.attrib
            }
            shapes.append(
                Shape(
                    track_id=tid,
                    label=label,
                    frame=int(child.attrib["frame"]),
                    shape_type=child.tag,
                    points=pts,
                    occluded=child.get("occluded") == "1",
                    keyframe=child.get("keyframe", "1") == "1",
                    attributes=attrs,
                )
            )
    return shapes


def write_cvat_xml(
    shapes: list[Shape],
    out_path: str | Path,
    task_name: str = "task",
    size: int = 20,
    width: int = 1280,
    height: int = 720,
) -> None:
    """Xuat danh sach Shape ra XML chuan CVAT for video 1.1."""
    root = ET.Element("annotations")
    ET.SubElement(root, "version").text = "1.1"
    meta = ET.SubElement(root, "meta")
    task = ET.SubElement(meta, "task")
    ET.SubElement(task, "name").text = task_name
    ET.SubElement(task, "size").text = str(size)
    ET.SubElement(task, "mode").text = "interpolation"
    orig = ET.SubElement(task, "original_size")
    ET.SubElement(orig, "width").text = str(width)
    ET.SubElement(orig, "height").text = str(height)

    by_track: dict[tuple[str, str], list[Shape]] = {}
    for s in shapes:
        by_track.setdefault((s.track_id, s.label), []).append(s)

    for (tid, label), items in sorted(by_track.items(), key=lambda kv: (int(kv[0][0]) if kv[0][0].isdigit() else 999999, kv[0][0])):
        t_el = ET.SubElement(root, "track", id=str(tid), label=label, source="manual")
        for s in sorted(items, key=lambda x: x.frame):
            common = {
                "frame": str(s.frame),
                "outside": "0",
                "occluded": "1" if s.occluded else "0",
                "keyframe": "1" if s.keyframe else "0",
            }
            if s.shape_type == "box":
                (x1, y1), (x2, y2) = s.points[0], s.points[1]
                common.update(xtl=f"{x1:.2f}", ytl=f"{y1:.2f}", xbr=f"{x2:.2f}", ybr=f"{y2:.2f}")
            else:
                common["points"] = ";".join(f"{x:.2f},{y:.2f}" for x, y in s.points)
            s_el = ET.SubElement(t_el, s.shape_type, **common)
            for k, v in s.attributes.items():
                a_el = ET.SubElement(s_el, "attribute", name=k)
                a_el.text = v

    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    tree.write(out_path, encoding="utf-8", xml_declaration=True)
