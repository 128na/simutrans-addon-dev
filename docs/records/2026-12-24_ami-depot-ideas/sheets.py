"""案のシートを重ねて見せる部品（#1219）。Pillow と numpy だけ。見比べの画像は compare.py が作る。"""
import os
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "..", "addons", "ami", "src")
CLEAR = np.array([231, 255, 255])
# 特別な色の昼 → 夜（docs/reference/pak-image-color.md、tools/blender/special_preview.py と同じ値）
NIGHT = {(0x57, 0x65, 0x6F): (0xD3, 0xC3, 0x80), (0x4D, 0x4D, 0x4D): (0xD3, 0xC3, 0x80), (0x7F, 0x9B, 0xF1): (0x80, 0xC3, 0xD3)}
WAYS = {"rail": "ami_rail_ballast", "tram": "ami_tram", "road": "ami_road_general", "monorail": "ami_monorail_straddle",
        "maglev": "ami_maglev_guideway_single", "canal": "ami_canal", "narrow": "ami_narrow_ballast"}
BOX = (56, 24, 200, 168)     # 表示する 144px の範囲（セルに offset を足した座標。タイルの中心は (128, 127)）


def load(path):
    im = np.asarray(Image.open(path).convert("RGBA")).astype(float)
    im = im.copy()
    im[(im[..., :3] == CLEAR).all(axis=2), 3] = 0
    return im


def cell(sheet, row, col, size=256):
    return sheet[row * size:(row + 1) * size, col * size:(col + 1) * size]


def way_cells(kind, layout, snow):
    """下の道の行き止まりの絵（奥・手前）。建物のセルと同じ座標へずらす"""
    name, d = WAYS[kind], "senw"[layout]
    path = os.path.join(SRC, name + ".dat")
    if kind == "canal":        # 運河は配らないので dat が無い。シートの並びは線路と同じ（列 5〜8 = s・w・n・e）
        keys = {f"image[{d}][{snow}]": f"ami_canal.{4 * snow}.{dict(s=5, w=6, n=7, e=8)[d]},-64,-32"}
    else:
        keys = dict(ln.strip().split("=", 1) for ln in open(path, encoding="utf8") if "=" in ln and not ln.startswith("#"))
    out = []
    for key in ("image", "frontimage"):
        v = keys.get(f"{key}[{d}][{snow}]") or keys.get(f"{key}[{d}][0]") or keys.get(f"{key}[{d}]")
        m = v and re.match(r"(?:> )?([\w/]+)\.(\d+)\.(\d+),(-?\d+),(-?\d+)", v)
        if not m:
            out.append(None)
            continue
        im = cell(load(os.path.join(SRC, m[1] + ".png")), int(m[2]), int(m[3]))
        dx, dy = int(m[4]) + 64, int(m[5]) + 96
        im = np.roll(im, (dy, dx), (0, 1)).copy()
        out.append(im)
    return out


def ground(snow, night=False):
    """草か雪の地面（1px の粒は入れず、ゆるいむらだけ）"""
    rng = np.random.RandomState(3)
    n = np.asarray(Image.fromarray((rng.rand(40, 40) * 255).astype(np.uint8)).resize((256, 256), Image.BICUBIC)).astype(float) / 255 - 0.5
    base = np.array([206, 216, 230] if snow else [98, 128, 62], float)
    return base + np.round(n[..., None] * 4) * (2 if snow else 4)


def over(dst, src, night):
    """本体の重ね方に近い合成。夜は、普通の色を暗く・光る色を夜の色にしてから重ねる"""
    if src is None:
        return
    rgb, a = src[..., :3].copy(), src[..., 3:] / 255
    if night:
        dark = rgb * np.array([0.75 ** 4, 0.75 ** 4, 0.83 ** 4])
        for day, glow in NIGHT.items():
            dark[(rgb == np.array(day)).all(axis=2)] = glow
        rgb = dark
    dst[:] = dst * (1 - a) + rgb * a


def scene(kind, sheet, layout, snow=0, night=False, eight=False, way=True):
    """道 → 奥の絵 → 手前の絵を重ねた 144px の絵"""
    out = ground(snow)
    if night:
        out = out * np.array([0.75 ** 4, 0.75 ** 4, 0.83 ** 4])
    back, front = way_cells(kind, layout, snow) if way else (None, None)

    def cut(im):
        if im is None or not eight:
            return im
        im = im.copy()
        im[..., :3] = im[..., :3] // 8 * 8
        return im
    layers = [back, cell(sheet, 2 * snow, layout), cell(sheet, 2 * snow + 1, layout), front]
    for k, im in enumerate(layers):
        over(out, cut(im), night)
    if eight:
        out = out // 8 * 8
    x0, y0, x1, y1 = BOX
    # セルの座標: タイルの中心は (128, 191)。表示の範囲は y を 64 足して読む
    return Image.fromarray(np.clip(out[y0 + 72:y1 + 72, x0:x1], 0, 255).astype(np.uint8))


FONT = next((p for p in ("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
                         "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf") if os.path.exists(p)), None)


def label(draw, xy, text, size=14, fill=(235, 235, 235)):
    draw.text(xy, text, fill=fill, font=ImageFont.truetype(FONT, size) if FONT else ImageFont.load_default())


def table(rows, heads, scale, out, pad=4):
    """rows = [(行の名前, [絵, …])]。等倍か整数倍の最近傍で並べる"""
    w, h = rows[0][1][0].size
    w, h = w * scale, h * scale
    top = 22
    im = Image.new("RGB", (pad + (w + pad) * len(heads), sum(h + pad + top for _ in rows) + pad), (30, 32, 36))
    d = ImageDraw.Draw(im)
    y = pad
    for name, pics in rows:
        for i, p in enumerate(pics):
            x = pad + (w + pad) * i
            label(d, (x + 2, y + 2), (heads[i] + " " + name).strip(), 14 if scale > 1 else 12)
            im.paste(p.resize((w, h), Image.NEAREST), (x, y + top))
        y += h + pad + top
    im.save(out, optimize=True)
