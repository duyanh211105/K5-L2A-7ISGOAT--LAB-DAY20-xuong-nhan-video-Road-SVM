"""Unit tests with hand-calculated examples for Lab Day 20 metrics and QC."""

import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cvat_xml import Shape, parse_cvat_xml, write_cvat_xml
from eval_prelabel import compare_prelabel
from iaa_metrics import box_iou, compute_iaa
from qc_tracks import find_flickers, find_jumps


SAMPLE_XML = """<?xml version="1.0" encoding="utf-8"?>
<annotations>
  <version>1.1</version>
  <track id="0" label="traffic_light">
    <box frame="0" outside="0" occluded="0" keyframe="1" xtl="100" ytl="50" xbr="120" ybr="90">
      <attribute name="color">red</attribute>
    </box>
    <box frame="1" outside="0" occluded="0" keyframe="1" xtl="101" ytl="50" xbr="121" ybr="90">
      <attribute name="color">green</attribute>
    </box>
    <box frame="2" outside="0" occluded="0" keyframe="1" xtl="102" ytl="50" xbr="122" ybr="90">
      <attribute name="color">red</attribute>
    </box>
    <box frame="3" outside="1" occluded="0" keyframe="1" xtl="102" ytl="50" xbr="122" ybr="90">
      <attribute name="color">red</attribute>
    </box>
  </track>
  <track id="1" label="lane">
    <polyline frame="0" outside="0" occluded="0" keyframe="1" points="10,500;20,400">
      <attribute name="type">dashed</attribute>
    </polyline>
    <polyline frame="1" outside="0" occluded="0" keyframe="1" points="25,500;35,400">
      <attribute name="type">dashed</attribute>
    </polyline>
  </track>
</annotations>
"""


class TestCvatAndQc(unittest.TestCase):
    def test_parse_skips_outside_and_roundtrips(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "sample.xml"
            p.write_text(SAMPLE_XML, encoding="utf-8")
            shapes = parse_cvat_xml(p)
            self.assertEqual(len(shapes), 5)  # 3 boxes (frame 3 outside=1 skipped) + 2 polylines
            self.assertEqual(shapes[1].attributes["color"], "green")

            out = Path(td) / "out.xml"
            write_cvat_xml(shapes, out, task_name="demo", size=4)
            reloaded = parse_cvat_xml(out)
            self.assertEqual(len(reloaded), 5)
            self.assertEqual(reloaded[3].shape_type, "polyline")
            self.assertEqual(reloaded[3].points, [(10.0, 500.0), (20.0, 400.0)])

    def test_qcv22_flicker_detection(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "sample.xml"
            p.write_text(SAMPLE_XML, encoding="utf-8")
            shapes = parse_cvat_xml(p)
            flickers = find_flickers(shapes)
            self.assertEqual(len(flickers), 1)
            self.assertEqual(flickers[0]["track_id"], "0")
            self.assertEqual(flickers[0]["attribute"], "color")

    def test_qcv23_jump_detection(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "sample.xml"
            p.write_text(SAMPLE_XML, encoding="utf-8")
            shapes = parse_cvat_xml(p)
            jumps = find_jumps(shapes, max_jump_px=10.0)
            self.assertEqual(len(jumps), 1)
            self.assertEqual(jumps[0]["track_id"], "1")
            self.assertGreater(jumps[0]["shift_px"], 10.0)


class TestEvalAndIaa(unittest.TestCase):
    def test_eval_prelabel_keep_edit_delete_missed(self):
        pre = [
            Shape("0", "traffic_light", 0, "box", [(10, 10), (30, 50)], attributes={"color": "red"}),      # keep
            Shape("1", "traffic_light", 0, "box", [(50, 10), (70, 50)], attributes={"color": "red"}),      # edit (color -> green)
            Shape("2", "traffic_sign", 0, "box", [(90, 10), (110, 30)], attributes={"sign_group": "other"}),  # delete
        ]
        cor = [
            Shape("0", "traffic_light", 0, "box", [(10, 10), (30, 50)], attributes={"color": "red"}),
            Shape("1", "traffic_light", 0, "box", [(50, 10), (70, 50)], attributes={"color": "green"}),
            Shape("3", "traffic_sign", 0, "box", [(200, 10), (230, 40)], attributes={"sign_group": "warning"}),  # missed
        ]
        res = compare_prelabel(pre, cor)
        self.assertEqual(res["keep"], 1)
        self.assertEqual(res["edit"], 1)
        self.assertEqual(res["delete"], 1)
        self.assertEqual(res["missed"], 1)

    def test_iaa_hand_checked_f1_kappa_id_switch(self):
        # Hand-check:
        # Frame 0: A has boxes t0 (red), t1 (green); B has boxes t0 (red), t2 (red) -> 2 TP, 0 FP, 0 FN -> F1 = 1.0
        # Frame 1: A has t0 (red), t1 (green); B switches t0->t9 (red) and keeps t2 (green) -> ID switch = 1
        # Matched attribute pairs (color):
        #   f0: (red, red), (green, red)
        #   f1: (red, red), (green, green)
        #   4 matched pairs: Po = 3/4 = 0.75; A=(2 red, 2 green), B=(3 red, 1 green)
        #   Pe = (0.5*0.75) + (0.5*0.25) = 0.50 -> kappa = (0.75 - 0.50) / (1 - 0.50) = 0.50
        self.assertAlmostEqual(box_iou((0, 0, 10, 10), (0, 0, 10, 10)), 1.0)
        a = [
            Shape("t0", "traffic_light", 0, "box", [(0, 0), (20, 40)], attributes={"color": "red"}),
            Shape("t1", "traffic_light", 0, "box", [(100, 0), (120, 40)], attributes={"color": "green"}),
            Shape("t0", "traffic_light", 1, "box", [(0, 0), (20, 40)], attributes={"color": "red"}),
            Shape("t1", "traffic_light", 1, "box", [(100, 0), (120, 40)], attributes={"color": "green"}),
        ]
        b = [
            Shape("b0", "traffic_light", 0, "box", [(0, 0), (20, 40)], attributes={"color": "red"}),
            Shape("b1", "traffic_light", 0, "box", [(100, 0), (120, 40)], attributes={"color": "red"}),
            Shape("b9", "traffic_light", 1, "box", [(0, 0), (20, 40)], attributes={"color": "red"}),
            Shape("b1", "traffic_light", 1, "box", [(100, 0), (120, 40)], attributes={"color": "green"}),
        ]
        report = compute_iaa(a, b)
        tl = report["per_class"]["traffic_light"]
        self.assertAlmostEqual(tl["f1"], 1.0)
        self.assertAlmostEqual(report["kappa"]["color"], 0.5, places=4)
        self.assertEqual(report["id_switches"], 1)


if __name__ == "__main__":
    unittest.main()
