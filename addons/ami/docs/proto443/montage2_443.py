"""usage: montage2_443.py <dir> <out.png> : iss の手本と、試作 A（温暖・降雪）を、直線・斜め・T字・十字で並べる（3 倍）。"""
import sys
from PIL import Image, ImageDraw

d, out = sys.argv[1:3]
D = "E:/addon_dev/refs/iss/src/way/maglev/"
CELL = 256
BG = (66, 140, 44, 255)
Z = 3


def load(n):
    im = Image.open(D + n).convert("RGBA")
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            if px[x, y][:3] == (231, 255, 255):
                px[x, y] = (0, 0, 0, 0)
    return im


L = [load(f"marine{n}.png") for n in ("_rear", "", "_surface")]


def iss(r, c, box=(40, 50, 216, 190)):
    t = Image.new("RGBA", (CELL, CELL), BG)
    for im in L:
        t.alpha_composite(im.crop((c * CELL, r * CELL, (c + 1) * CELL, (r + 1) * CELL)))
    return t.crop(box).convert("RGB")


def ours(season, name, cx, cy, w=176, h=140):
    im = Image.open(f"{d}/{season}_{name}.png").convert("RGB")
    return im.crop((cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2))


# (ラベル, iss のセル, 試作の画面 (名前, 中心))
ROWS = [("straight", (0, 2), ("tube", 600, 300)), ("diagonal", (2, 1), ("tube_diag", 220, 300)),
        ("T", (3, 0), ("tube", 170, 95)), ("cross", (3, 4), ("tube", 470, 230))]
rows = []
for lab, (r, c), (nm, cx, cy) in ROWS:
    tiles = [(iss(r, c), f"iss marine: {lab}"), (ours("temperate", nm, cx, cy), "AMI sample A"), (ours("snow", nm, cx, cy), "AMI sample A (snow)")]
    ims = []
    for im, t in tiles:
        im = im.resize((im.width * Z, im.height * Z), Image.NEAREST)
        dr = ImageDraw.Draw(im)
        dr.rectangle((0, 0, 200, 14), fill=(0, 0, 0))
        dr.text((3, 1), t, fill=(255, 255, 0))
        ims.append(im)
    w, h = ims[0].size
    row = Image.new("RGB", (w * 3 + 12, h), (255, 0, 255))
    for i, im in enumerate(ims):
        row.paste(im, (i * (w + 6), 0))
    rows.append(row)
c = Image.new("RGB", (rows[0].width, sum(r.height for r in rows) + 6 * (len(rows) - 1)), (255, 0, 255))
y = 0
for r in rows:
    c.paste(r, (0, y))
    y += r.height + 6
c.save(out)
print(out, c.size)
