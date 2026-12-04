"""
Task 5: evidence image for a guideline change form.
Draws ann1 (red) and ann2 (blue) of one frame on top of each other, blurs license plates /
faces given with --blur (QCD-26), and writes the image into evidence/.

Usage:
    python code/draw_disagreement.py --clip c10 --frame 9 --out evidence/CR-01_c10_f009.jpg \
        --blur 740,630,820,695 --blur 30,525,105,555
"""

import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

from cvat_parser import parse_cvat_xml

ROOT = Path(__file__).resolve().parent.parent
COLORS = {"ann1": (255, 40, 40), "ann2": (40, 140, 255)}


def draw(clip: str, frame: int, out: Path, blur: list[tuple[int, int, int, int]], labels: set[str] | None) -> None:
    im = Image.open(ROOT / "frames" / clip / f"7ISGOAT_{clip}_{frame + 1:03d}.jpg").convert("RGB")
    for box in blur:  # blur first so the drawn labels stay sharp
        im.paste(im.crop(box).filter(ImageFilter.GaussianBlur(14)), box[:2])
    d = ImageDraw.Draw(im)
    for ann, color in COLORS.items():
        a = parse_cvat_xml(ROOT / "cvat_export" / f"7ISGOAT_{clip}_{ann}.xml")
        for s in a.frames.get(frame, []):
            if labels and s.label not in labels:
                continue
            if s.shape_type == "box":
                d.rectangle([s.points[0], s.points[1]], outline=color, width=3)
            elif s.shape_type == "polygon":
                d.line(s.points + [s.points[0]], fill=color, width=3)
            else:
                d.line(s.points, fill=color, width=4)
    d.rectangle([0, 0, 470, 26], fill=(0, 0, 0))
    d.text((6, 7), f"{clip} f{frame:02d} | ann1 = do, ann2 = xanh | bien so da lam mo", fill=(255, 255, 255))
    out = ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, quality=88)
    print(f"-> {out.relative_to(ROOT)}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--clip", required=True)
    ap.add_argument("--frame", type=int, required=True, help="0-based CVAT frame")
    ap.add_argument("--out", required=True)
    ap.add_argument("--blur", action="append", default=[], help="x1,y1,x2,y2 (repeatable)")
    ap.add_argument("--labels", default="", help="comma-separated labels to draw (default: all)")
    args = ap.parse_args()
    blur = [tuple(int(v) for v in b.split(",")) for b in args.blur]
    labels = set(args.labels.split(",")) if args.labels else None
    draw(args.clip, args.frame, Path(args.out), blur, labels)


if __name__ == "__main__":
    main()
