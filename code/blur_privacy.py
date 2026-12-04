"""
QCD-26 Privacy Helper: Blur bottom GPS/timestamp watermark and custom regions
(license plates, faces) on frames before inserting them into slides or Google Forms.

Usage:
    python code/blur_privacy.py --input frames/c05/7ISGOAT_c05_001.jpg --output slide_c05_001_blurred.jpg --blur-bottom-px 70
    python code/blur_privacy.py --input frames/c10/7ISGOAT_c10_001.jpg --output slide_c10_001_blurred.jpg --box 100,400,260,480 --box 500,450,650,530
"""

import argparse
from pathlib import Path
from PIL import Image, ImageFilter


def blur_regions(
    input_path: Path,
    output_path: Path,
    boxes: list[tuple[int, int, int, int]],
    blur_bottom_px: int = 0,
    radius: int = 15,
) -> None:
    with Image.open(input_path) as im:
        im = im.convert("RGB")
        w, h = im.size
        all_boxes = list(boxes)
        if blur_bottom_px > 0:
            all_boxes.append((0, max(0, h - blur_bottom_px), w, h))

        for x1, y1, x2, y2 in all_boxes:
            crop = im.crop((x1, y1, x2, y2)).filter(ImageFilter.GaussianBlur(radius=radius))
            im.paste(crop, (x1, y1))

        output_path.parent.mkdir(parents=True, exist_ok=True)
        im.save(output_path, quality=90)
        print(f"[QCD-26 OK] Đã làm mờ {len(all_boxes)} vùng -> {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Blur GPS strips, license plates, or faces for QCD-26.")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--blur-bottom-px", type=int, default=0, help="Blur bottom strip (e.g. 70px for GPS/timestamp)")
    parser.add_argument("--box", action="append", default=[], help="Region x1,y1,x2,y2 to blur (repeatable)")
    parser.add_argument("--radius", type=int, default=15)
    args = parser.parse_args()

    boxes = [tuple(int(v) for v in b.split(",")) for b in args.box]
    blur_regions(Path(args.input), Path(args.output), boxes, blur_bottom_px=args.blur_bottom_px, radius=args.radius)


if __name__ == "__main__":
    main()
