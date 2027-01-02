"""水力発電所の建屋の場面（hydro_scene.nut）の画面を 1 枚に並べる（#2298）。

使い方（addons/ami で）: python -X utf8 docs/2298/compose.py <撮影のフォルダ> <出力の png>
撮影のフォルダは day/・night/・snow/・rot1/・rot3/ に A.png（と B.png）を持つ（1600×1000）。
"""
import sys

from PIL import Image, ImageDraw, ImageFont

BAND, GAP = 36, 8
A_BOX = (690, 420, 1050, 660)      # 崖の下の列と運河
ROWS = (
    (("day/A.png", "昼・崖の下と運河"), ("night/A.png", "夜"), ("snow/A.png", "雪")),
)
WIDE = (("day/B.png", (0, 280, 1600, 980), "昼・平地の単独と 4 つの向き（上の道路は建屋の後ろ、下の道路はトラックが走る）"),
        ("rot3/A.png", (380, 320, 1540, 760), "地図を 270 度回した場面"))


def main(shots, out):
    font = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 22)
    w = 1600
    parts = []
    cw = (w - 2 * GAP) // 3
    for row in ROWS:
        cells = []
        for path, label in row:
            im = Image.open(f"{shots}/{path}").convert("RGB").crop(A_BOX)
            im = im.resize((cw, cw * im.height // im.width), Image.NEAREST)
            cells.append((im, label))
        canvas = Image.new("RGB", (w, cells[0][0].height + BAND), (30, 32, 40))
        d = ImageDraw.Draw(canvas)
        for i, (im, label) in enumerate(cells):
            d.text((i * (cw + GAP) + 8, 4), label, font=font, fill="white")
            canvas.paste(im, (i * (cw + GAP), BAND))
        parts.append(canvas)
    for path, box, label in WIDE:
        im = Image.open(f"{shots}/{path}").convert("RGB").crop(box)
        if im.width < w:
            im = im.resize((w, w * im.height // im.width), Image.NEAREST)
        canvas = Image.new("RGB", (w, im.height + BAND), (30, 32, 40))
        ImageDraw.Draw(canvas).text((8, 4), label, font=font, fill="white")
        canvas.paste(im, (0, BAND))
        parts.append(canvas)
    sheet = Image.new("RGB", (w, sum(p.height for p in parts) + GAP * (len(parts) - 1)), (0, 0, 0))
    y = 0
    for p in parts:
        sheet.paste(p, (0, y))
        y += p.height + GAP
    sheet.save(out)


if __name__ == "__main__":
    main(*sys.argv[1:3])
