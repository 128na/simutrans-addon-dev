"""料金所の停留所の作りの見本（ingame/tollgate_stop_sample.nut）のゲーム画面を、ラベル付きで並べる（#690）。

使い方（アドオンのディレクトリで）: python -X utf8 ../../tools/blender/tollgate_stop_compose.py
入力: work/tollstop/shots3/（温暖。前の版は shots2/）・shots_snow3/（雪。前の版は shots_snow/）の <G|E><ns|ew><0-3>.png（雪は先頭に S、区画は小文字）。画面の中央付近の灰色の屋根から切り出し位置を決め、2 倍にする。
出力: work/tollstop/game_<T|S><G|E>.png と、前の版との比べ compare_<T|S><G|E>_<4x|1x>.png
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
    for tag, clim, folder in (("T", "温暖", "shots5"), ("S", "雪", "shots_snow5")):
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


def compare():
    """前の版（shots2・shots_snow）と今の版（shots3・shots_snow3）を、同じ切り出し位置で並べる（4 倍と等倍）"""
    for tag, clim, old, new in (("T", "温暖", "shots4", "shots5"), ("S", "雪", "shots_snow4", "shots_snow5")):
        for blk, name in (("G", "一般道路"), ("E", "高速道路")):
            for scale in (4, 1):
                cw, ch = 160 * scale, 130 * scale
                img = Image.new("RGB", (230 + cw * 4, 80 + ch * 4), (30, 30, 30))
                d = ImageDraw.Draw(img)
                d.text((8, 6), f"{clim}・{name}。{scale} 倍（画面の等倍の {scale} 倍）。前 = 3 版目（f805261）、後 = 4 版目（遮断棒を出口側に・札に文字「ETC」「一般」・屋根をタイルの幅いっぱいに）", font=FONT, fill=(255, 255, 255))
                for c, (axis, which) in enumerate((("ns", "前"), ("ns", "後"), ("ew", "前"), ("ew", "後"))):
                    d.text((230 + c * cw + 6, 46), f"{'南北' if axis == 'ns' else '東西'}の道・{which}", font=FONT, fill=(255, 220, 120))
                for r in range(4):
                    d.text((8, 80 + r * ch + ch // 2), VARIANTS[r], font=FONT, fill=(255, 255, 255))
                    for c, (axis, which) in enumerate((("ns", "前"), ("ns", "後"), ("ew", "前"), ("ew", "後"))):
                        def fname(folder):
                            return os.path.join(BASE, folder, f"{'S' if tag == 'S' else ''}{blk.lower() if tag == 'S' else blk}{axis}{r}.png")
                        # 門は画面の同じ位置（撮影の中心から固定の位置）に出るので、固定の範囲を切り出す
                        im = Image.open(fname(old if which == "前" else new)).convert("RGB")
                        tile = im.crop((305, 340, 465, 470)).resize((cw, ch), Image.NEAREST)
                        img.paste(tile, (230 + c * cw, 80 + r * ch))
                out = os.path.join(BASE, f"compare_{tag}{blk}_{scale}x.png")
                img.save(out)
                print(out)


def sekisho():
    """手本の関所の門（JP Historical）と、今の料金所（有人・1 車線ずつ／ETC 専用・同じ向き 2 車線）を、同じ拡大率で並べる"""
    for tag, clim, folder in (("T", "温暖", "shots5"), ("S", "雪", "shots_snow5")):
        for scale in (4, 1):
            cw, ch = 190 * scale, 150 * scale
            img = Image.new("RGB", (cw * 3, 50 + ch * 2), (30, 30, 30))
            d = ImageDraw.Draw(img)
            d.text((8, 6), f"{clim}・手本の関所と料金所を同じ倍率（{scale} 倍）で並べた。上: 南北の道、下: 東西の道", font=FONT, fill=(255, 255, 255))
            names = (("関所の門（JP Historical）", "K"), ("料金所・有人・1 車線ずつ", "G0"), ("料金所・ETC 専用・同じ向き 2 車線", "G3"))
            for c, (label, code) in enumerate(names):
                d.text((c * cw + 6, 26), label, font=FONT, fill=(255, 220, 120))
                for r, axis in enumerate(("ns", "ew")):
                    pre = "S" if tag == "S" else ""
                    if code == "K":
                        fn = f"{pre}K{axis}.png"
                    else:
                        fn = f"{pre}{'g' if tag == 'S' else 'G'}{axis}{code[1]}.png"
                    im = Image.open(os.path.join(BASE, folder, fn)).convert("RGB")
                    img.paste(im.crop((290, 335, 480, 485)).resize((cw, ch), Image.NEAREST), (c * cw, 50 + r * ch))
            out = os.path.join(BASE, f"sekisho_{tag}_{scale}x.png")
            img.save(out)
            print(out)


def wide():
    """同じ料金所を隣のタイルに 3 台並べた画像（屋根・柱・島・札・遮断棒のつながり。駅名の札は 1 つ）"""
    for tag, clim, folder in (("T", "温暖", "shots5"), ("S", "雪", "shots_snow5")):
        pre = "S" if tag == "S" else ""
        cells = (("W" + "GNS", "一般道・有人・1 車線ずつ ×3（南北）"), ("WENS", "高速道・ETC 専用・1 車線ずつ ×3（南北）"),
                 ("WGEW", "一般道・有人・同じ向き 2 車線 ×3（東西）"), ("WEEW", "高速道・ETC 専用・同じ向き 2 車線 ×3（東西）"))
        cw, ch = 1000, 600
        img = Image.new("RGB", (cw * 2, 40 + (ch + 30) * 2), (30, 30, 30))
        d = ImageDraw.Draw(img)
        d.text((8, 8), f"{clim}・隣のタイルに 3 台並べた（2 倍）。3 台は 1 つの停留所にまとまり、駅名の札は 1 つ", font=FONT, fill=(255, 255, 255))
        for i, (code, label) in enumerate(cells):
            im = Image.open(os.path.join(BASE, folder, f"{pre}{code}.png")).convert("RGB")
            x, y = (i % 2) * cw, 40 + (i // 2) * (ch + 30)
            d.text((x + 6, y), label, font=FONT, fill=(255, 220, 120))
            img.paste(im.crop((150, 230, 650, 530)).resize((cw, ch), Image.NEAREST), (x, y + 28))
        out = os.path.join(BASE, f"wide_{tag}.png")
        img.save(out)
        print(out)


main()
compare()
sekisho()
wide()
