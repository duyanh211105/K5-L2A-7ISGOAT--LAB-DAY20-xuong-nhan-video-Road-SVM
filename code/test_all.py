"""
Hand-calculated unit tests for cvat_parser, eval_prelabel, compute_iaa, and check_qc_tracks.
Satisfies Section 11 requirement: verify code on a small hand-calculated example before real data.

Usage:
    python code/test_all.py
"""

import tempfile
from pathlib import Path
from cvat_parser import parse_cvat_xml
from eval_prelabel import evaluate_prelabel
from compute_iaa import compute_iaa
from check_qc_tracks import find_qc_issues


SAMPLE_ANN1 = """<?xml version="1.0" encoding="utf-8"?>
<annotations>
  <track id="0" label="traffic_light">
    <box frame="0" outside="0" occluded="0" keyframe="1" xtl="100" ytl="100" xbr="140" ybr="180">
      <attribute name="color">red</attribute>
    </box>
    <box frame="1" outside="0" occluded="0" keyframe="1" xtl="100" ytl="100" xbr="140" ybr="180">
      <attribute name="color">green</attribute>
    </box>
    <box frame="2" outside="0" occluded="0" keyframe="1" xtl="100" ytl="100" xbr="140" ybr="180">
      <attribute name="color">red</attribute>
    </box>
    <box frame="3" outside="1" occluded="0" keyframe="1" xtl="100" ytl="100" xbr="140" ybr="180">
      <attribute name="color">red</attribute>
    </box>
  </track>
  <track id="1" label="lane">
    <polyline frame="0" outside="0" occluded="0" keyframe="1" points="100,500;200,400;300,300">
      <attribute name="color">white</attribute>
    </polyline>
    <polyline frame="1" outside="0" occluded="0" keyframe="1" points="120,500;220,400;320,300">
      <attribute name="color">white</attribute>
    </polyline>
  </track>
</annotations>
"""

SAMPLE_ANN2 = """<?xml version="1.0" encoding="utf-8"?>
<annotations>
  <track id="10" label="traffic_light">
    <box frame="0" outside="0" occluded="0" keyframe="1" xtl="102" ytl="100" xbr="142" ybr="180">
      <attribute name="color">red</attribute>
    </box>
    <box frame="1" outside="0" occluded="0" keyframe="1" xtl="102" ytl="100" xbr="142" ybr="180">
      <attribute name="color">red</attribute>
    </box>
    <box frame="2" outside="0" occluded="0" keyframe="1" xtl="102" ytl="100" xbr="142" ybr="180">
      <attribute name="color">red</attribute>
    </box>
  </track>
  <track id="11" label="lane">
    <polyline frame="0" outside="0" occluded="0" keyframe="1" points="104,500;204,400;304,300">
      <attribute name="color">white</attribute>
    </polyline>
    <polyline frame="1" outside="0" occluded="0" keyframe="1" points="124,500;224,400;324,300">
      <attribute name="color">white</attribute>
    </polyline>
  </track>
  <track id="12" label="traffic_sign">
    <box frame="0" outside="0" occluded="0" keyframe="1" xtl="500" ytl="100" xbr="550" ybr="150">
      <attribute name="group">cam</attribute>
    </box>
  </track>
</annotations>
"""


def run_tests() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        p1 = Path(tmp) / "ann1.xml"
        p2 = Path(tmp) / "ann2.xml"
        p1.write_text(SAMPLE_ANN1, encoding="utf-8")
        p2.write_text(SAMPLE_ANN2, encoding="utf-8")

        a1 = parse_cvat_xml(p1)
        a2 = parse_cvat_xml(p2)

        # 1. outside="1" on frame 3 must be skipped -> track 0 has 3 shapes (frames 0,1,2)
        assert len(a1.tracks[0].shapes) == 3, f"Expected 3 shapes, got {len(a1.tracks[0].shapes)}"

        # 2. IAA check: 3 traffic_light + 2 lane matched = 5 TP, 0 FP, 1 FN (traffic_sign)
        iaa = compute_iaa(a1, a2)
        ov = iaa["overall"]
        assert ov["tp"] == 5 and ov["fp"] == 0 and ov["fn"] == 1, f"Unexpected counts: {ov}"
        expected_f1 = 2 * (5 / 5) * (5 / 6) / ((5 / 5) + (5 / 6))
        assert abs(ov["f1"] - expected_f1) < 1e-6, f"Expected F1={expected_f1}, got {ov['f1']}"
        assert abs(iaa["polyline_mean_px"] - 4.0) < 0.5, f"Expected ~4px lane error, got {iaa['polyline_mean_px']}"
        assert iaa["flicker_ann1"] == 1, f"Expected 1 flicker in ann1 (red->green->red), got {iaa['flicker_ann1']}"
        assert iaa["flicker_ann2"] == 0, f"Expected 0 flicker in ann2, got {iaa['flicker_ann2']}"

        # 3. QC checks: ann1 has 1 QCV-22 flicker + 1 QCV-23 jump (20px on lane between f0 and f1)
        issues = find_qc_issues(a1, jump_px=10.0)
        codes = sorted(i["code"] for i in issues)
        assert codes == ["QCV-22", "QCV-23"], f"Expected ['QCV-22', 'QCV-23'], got {codes}"

        # 4. Pre-label eval: compare ann1 with itself -> 2 keep, 0 edit, 0 delete, 0 missed
        pre_same = evaluate_prelabel(str(p1), str(p1), limit=10)
        assert pre_same["keep"] == 2 and pre_same["edit"] == 0 and pre_same["delete"] == 0

        print("ALL TESTS PASSED!")
        print(f"  - Hand-checked F1: {ov['f1']:.4f} (TP=5, FP=0, FN=1)")
        print(f"  - Polyline error: {iaa['polyline_mean_px']:.2f} px")
        print(f"  - Flicker detected (QCV-22): {iaa['flicker_ann1']}")
        print(f"  - Track jump detected (QCV-23): 1")


if __name__ == "__main__":
    run_tests()
