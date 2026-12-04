"""
Parser for CVAT for video 1.1 XML format.
Reads <track id label> and child <box>, <polyline>, <polygon> elements,
along with <attribute name="..."> values, skipping shapes with outside="1".
"""

from dataclasses import dataclass, field
from pathlib import Path
import xml.etree.ElementTree as ET


@dataclass
class Shape:
    track_id: int
    label: str
    frame: int
    shape_type: str  # "box", "polyline", "polygon"
    points: list[tuple[float, float]]  # box: [(xtl, ytl), (xbr, ybr)]; poly: [(x1, y1), ...]
    occluded: bool = False
    keyframe: bool = False
    attributes: dict[str, str] = field(default_factory=dict)


@dataclass
class Track:
    track_id: int
    label: str
    shapes: dict[int, Shape] = field(default_factory=dict)  # frame -> Shape


@dataclass
class VideoAnnotation:
    tracks: dict[int, Track] = field(default_factory=dict)
    frames: dict[int, list[Shape]] = field(default_factory=dict)


def _parse_points(points_str: str) -> list[tuple[float, float]]:
    pts: list[tuple[float, float]] = []
    for pair in points_str.strip().split(";"):
        pair = pair.strip()
        if not pair:
            continue
        x_s, y_s = pair.split(",")
        pts.append((float(x_s), float(y_s)))
    return pts


def parse_cvat_xml(xml_path: str | Path) -> VideoAnnotation:
    tree = ET.parse(xml_path)
    root = tree.getroot()
    ann = VideoAnnotation()

    for track_el in root.findall("track"):
        tid = int(track_el.attrib["id"])
        label = track_el.attrib["label"]
        track = Track(track_id=tid, label=label)

        for shape_el in track_el:
            tag = shape_el.tag
            if tag not in {"box", "polyline", "polygon"}:
                continue
            if shape_el.attrib.get("outside", "0") == "1":
                continue

            frame = int(shape_el.attrib["frame"])
            occluded = shape_el.attrib.get("occluded", "0") == "1"
            keyframe = shape_el.attrib.get("keyframe", "0") == "1"

            if tag == "box":
                pts = [
                    (float(shape_el.attrib["xtl"]), float(shape_el.attrib["ytl"])),
                    (float(shape_el.attrib["xbr"]), float(shape_el.attrib["ybr"])),
                ]
            else:
                pts = _parse_points(shape_el.attrib["points"])

            attrs: dict[str, str] = {}
            for attr_el in shape_el.findall("attribute"):
                attrs[attr_el.attrib["name"]] = (attr_el.text or "").strip()

            shape = Shape(
                track_id=tid,
                label=label,
                frame=frame,
                shape_type=tag,
                points=pts,
                occluded=occluded,
                keyframe=keyframe,
                attributes=attrs,
            )
            track.shapes[frame] = shape
            ann.frames.setdefault(frame, []).append(shape)

        if track.shapes:
            ann.tracks[tid] = track

    return ann


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python code/cvat_parser.py <path_to_cvat.xml>")
        sys.exit(1)
    res = parse_cvat_xml(sys.argv[1])
    total_shapes = sum(len(v) for v in res.frames.values())
    print(f"Parsed {len(res.tracks)} tracks, {total_shapes} shapes across {len(res.frames)} frames.")
