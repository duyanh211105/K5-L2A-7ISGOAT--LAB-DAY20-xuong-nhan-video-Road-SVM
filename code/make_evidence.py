"""Tao anh bang chung cho form CR va slide: che bien so xe + mat nguoi nhin ro (QCD-26).

Usage:
    py -3 code/make_evidence.py
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "evidence"
OUT.mkdir(exist_ok=True)

# (frame, blur_boxes, highlight_boxes, ten output, caption)
# - blur_boxes: bien so xe, mat/nguoi dieu khien, logo/bien hieu can che (vien do)
# - highlight_boxes: vung minh hoa edge case KHONG bi lam mo (vien vang)
JOBS = [
    (
        "frames/c01/7ISGOAT_c01_005.jpg",
        [
            (500, 470, 640, 540),    # bien so xe ban tai giua
            (350, 445, 405, 468),    # bien so xe xanh ben trai
            (825, 452, 868, 480),    # bien so xe den ben phai
            (60, 430, 170, 480),     # khu vuc hong/duoi xe do ben trai
            (950, 588, 1060, 640),   # bien so xe may phai
            (870, 360, 945, 420),    # dau/mat nguoi tren xe may giua-phai
            (960, 385, 1015, 425),   # dau/mat nguoi xe may phai
            (1135, 390, 1200, 440),  # dau/mat nguoi xe may ngoai cung phai
            (100, 320, 170, 400),    # logo/bang hieu ben trai
        ],
        [
            (460, 560, 740, 710),    # vung vach lan bi xe may che duoi gam cau (EC-01)
        ],
        "CR-01_c01_f004_lane_occluded.jpg",
        "CR-01 (EC-01) | c01 f04 | Vach lan bi xe may che duoi gam cau | Do=che QCD-26, Vang=EC-01",
    ),
    (
        "frames/c02/7ISGOAT_c02_010.jpg",
        [
            (480, 340, 560, 395),    # bien so xe may truoc
            (495, 130, 560, 175),    # dau/mat nguoi tren xe may truoc
            (200, 425, 360, 560),    # guong trai phan chieu nguoi dieu khien
        ],
        [
            (535, 290, 760, 640),    # le be tong sat cua nha dan ben phai hem (EC-02)
        ],
        "CR-02_c02_f009_drivable_edge.jpg",
        "CR-02 (EC-02) | c02 f09 | Ranh gioi drivable voi le be tong nha dan | Do=che QCD-26, Vang=EC-02",
    ),
    (
        "frames/c03/7ISGOAT_c03_015.jpg",
        [
            (758, 606, 804, 632),    # bien so vang o to trang giua
            (190, 680, 268, 720),    # bien so xe may goc duoi trai
            (228, 500, 285, 545),    # dau/mu nguoi xe may trai
            (355, 545, 415, 605),    # nguoi/bien so xe may xa ben trai
            (520, 535, 605, 605),    # nguoi/bien so xe may phia truoc
        ],
        [
            (862, 262, 962, 318),    # cum den giao thong: den do + dem nguoc + mui ten xanh (EC-03)
        ],
        "CR-03_c03_f014_light_glare.jpg",
        "CR-03 (EC-03) | c03 f14 | Cum den do + dem nguoc + mui ten xanh xa/choi | Do=che QCD-26, Vang=EC-03",
    ),
]

FONT = None
for cand in ("arial.ttf", "segoeui.ttf", "DejaVuSans.ttf"):
    try:
        FONT = ImageFont.truetype(cand, 20)
        break
    except OSError:
        continue
if FONT is None:
    FONT = ImageFont.load_default()


def blur_region(im: Image.Image, box: tuple[int, int, int, int], radius: int = 14) -> None:
    region = im.crop(box)
    region = region.filter(ImageFilter.GaussianBlur(radius))
    region = region.filter(ImageFilter.GaussianBlur(radius))
    im.paste(region, box)


def draw_box(
    im: Image.Image,
    box: tuple[int, int, int, int],
    color: tuple[int, int, int],
    width: int = 3,
) -> None:
    d = ImageDraw.Draw(im)
    d.rectangle(box, outline=color, width=width)


def main() -> None:
    bar_h = 40
    for src, blur_boxes, highlight_boxes, out_name, caption in JOBS:
        im = Image.open(ROOT / src).convert("RGB")
        for box in blur_boxes:
            blur_region(im, box)
        for box in blur_boxes:
            draw_box(im, box, (255, 40, 40), width=2)
        for box in highlight_boxes:
            draw_box(im, box, (255, 215, 0), width=3)

        canvas = Image.new("RGB", (im.width, im.height + bar_h), (0, 0, 0))
        canvas.paste(im, (0, 0))
        d = ImageDraw.Draw(canvas)
        d.text((10, im.height + 9), caption, fill=(255, 255, 255), font=FONT)
        out_path = OUT / out_name
        canvas.save(out_path, quality=92)
        print(f"OK {out_path} ({len(blur_boxes)} vung lam mo, {len(highlight_boxes)} vung EC)")


if __name__ == "__main__":
    main()
