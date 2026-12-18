"""料金所の停留所の作りの見本（ingame/tollgate_stop_sample.nut）のゲーム画面を、ラベル付きで並べる（#690）。

使い方（アドオンのディレクトリで）: python -X utf8 ../../tools/blender/tollgate_stop_compose.py
入力: work/tollstop/shots2/（温暖）・shots_snow/（雪）の <G|E><ns|ew><0-3>.png（雪は先頭に S、区画は小文字）。画面の中央付近の灰色の屋根から切り出し位置を決め、2 倍にする。
出力: work/tollstop/game_<T|S><G|E>.png
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.join(os.getcwd(), "work", "tollstop")
FONT = ImageFont.truetype("C:/Windows/Fonts/YuGothM.ttc", 18)
VARIANTS = ["有人・1 車線ずつ", "有人・同じ向き 2 車線", "ETC 専用・1 車線ずつ", "ETC 専用・同じ向き 2 車線"]


def crop_box(im):
    a = np.array(im.convert("RGB")).astype(int)
    h, w, _ = a.shape
    mask = (abs(a[..., 0] - a[..., 1]) < 10) & (abs(a[..., 1] - a[..., 2]) < 14) & (a[..., 0] > 130) & (a[..., 0] < 190)
    mask[:60] = False
    mask[-30:] = False
    ys, xs = np.nonzero(mask)
    cx, cy = w // 2, h // 2
    sel = (abs(xs - cx) < 160) & (abs(ys - cy) < 150)
    if sel.sum() < 50:
        return (cx - 110, cy - 90, cx + 110, cy + 90)
    x, y = int(np.median(xs[sel])), int(np.median(ys[sel]))
    return (x - 110, y - 70, x + 110, y + 110)


def main():
    cw, ch = 440, 360
    for tag, clim, folder in (("T", "温暖", "shots2"), ("S", "雪", "shots_snow")):
        for blk, name in (("G", "一般道路"), ("E", "高速道路（0 壁・1 電柱・2 壁を後から・3 なし）")):
            img = Image.new("RGB", (230 + cw * 2, 50 + ch * 4), (30, 30, 30))
            d = ImageDraw.Draw(img)
            d.text((8, 8), f"{clim}・{name}・停留所の作り。左: 南北の道、右: 東西の道（画面を切り出して 2 倍）", font=FONT, fill=(255, 255, 255))
            for r in range(4):
                d.text((8, 50 + r * ch + ch // 2), VARIANTS[r], font=FONT, fill=(255, 255, 255))
                for c, axis in enumerate(("ns", "ew")):
                    fname = f"{'S' if tag == 'S' else ''}{blk.lower() if tag == 'S' else blk}{axis}{r}.png"
                    im = Image.open(os.path.join(BASE, folder, fname)).convert("RGB")
                    tile = im.crop(crop_box(im)).resize((cw, ch), Image.NEAREST)
                    img.paste(tile, (230 + c * cw, 50 + r * ch))
            out = os.path.join(BASE, f"game_{tag}{blk}.png")
            img.save(out)
            print(out)


main()
