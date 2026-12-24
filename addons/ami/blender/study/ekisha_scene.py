"""駅舎の試し（#1320）の合成。相対式の低いホームの手前（道路の側）に駅舎を置き、今の絵と案を縦に並べる。

    python -X utf8 addons/ami/blender/study/ekisha_scene.py

出力は work/1320/ekisha/ の compare_x1.png・compare_x3.png（今・案 A・案 B）と、案ごとの scene_<案>_x3.png、
見直し用の crop_<案>.png（背景なしの 6 倍）・crop_<案>_<1〜4>.png（4 つに切った物）。
絵は pak と同じく各色 8 きざみに落としてから重ねる（docs/reference/pak-image-color.md の 2 章）。pak128 の車両を含むので、画像はコミットしない。
"""
import os

from PIL import Image, ImageChops, ImageDraw, ImageFont
from station_scene import GRASS, HERE, Scene

OUT = os.path.normpath(os.path.join(HERE, "..", "..", "work", "1320", "ekisha"))
FONT = "C:/Windows/Fonts/meiryo.ttc"
N = 6                      # 線路の長さ（マス）
PLANS = {"a": 1, "b": 2}   # 案 → マスの数
LABELS = (("now", "今の絵（駅舎なし）"), ("a", "案A 地方の木造駅舎（1マス）"), ("b", "案B 街の地平駅（2マス）"))


class StationHouseScene(Scene):
    def _sheet(self, path):
        im = super()._sheet(path)
        if not getattr(im, "stepped", False):
            r, g, b, a = im.split()
            im = Image.merge("RGBA", [c.point(lambda v: v & 0xF8) for c in (r, g, b)] + [a])
            im.stepped = True
            self._sheets[path] = im
        return im

    def house(self, i, j, plan):
        for t in range(PLANS[plan]):
            self.cell(i + t, j, os.path.join(OUT, f"ekisha_{plan}.png"), 0, t)


def scene(plan):
    sc = StationHouseScene(N, 6)
    for i in range(N):
        sc.way(i, 1)
        sc.way(i, 2)
        sc.way(i, 4, name="ami_road_local")
    for i in range(1, N - 1):
        ends = (4 if i == 1 else 0) | (2 if i == N - 2 else 0)
        sc.platform(i, 1, 1 | ends)
        sc.platform(i, 2, 1 | ends | 8)
    sc.vehicle(4, 2, "W")
    sc.vehicle(2, 1, "E")
    if plan in PLANS:
        sc.house(2, 3, plan)
    return sc


def label(im, text, size):
    bar = Image.new("RGB", (im.width, im.height + size * 2), (32, 34, 38))
    bar.paste(im, (0, size * 2))
    ImageDraw.Draw(bar).text((size // 2, size // 4), text, font=ImageFont.truetype(FONT, size), fill=(255, 255, 255))
    return bar


def stack(ims):
    out = Image.new("RGB", (max(i.width for i in ims), sum(i.height for i in ims)))
    y = 0
    for im in ims:
        out.paste(im, (0, y))
        y += im.height
    return out


def crops(plan, zoom=6):
    """駅舎だけの拡大（余白は切る）と、4 つに切った物"""
    sc = StationHouseScene(PLANS[plan], 1)
    sc.house(0, 0, plan)
    path = os.path.join(OUT, f"crop_{plan}.png")
    im = sc.render(path, margin=0)
    box = ImageChops.difference(im, Image.new("RGB", im.size, GRASS[:3])).getbbox()
    im = im.crop((max(0, box[0] - 2), max(0, box[1] - 2), min(im.width, box[2] + 2), min(im.height, box[3] + 2)))
    big = im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)
    big.save(path)
    hw, hh = big.width // 2, big.height // 2
    for k in range(4):
        x, y = (k % 2) * hw, (k // 2) * hh
        big.crop((x, y, x + hw, y + hh)).save(path[:-4] + f"_{k + 1}.png")


def main():
    for zoom in (1, 3):
        ims = []
        for plan, text in LABELS:
            im = scene(plan).render(os.path.join(OUT, f"scene_{plan}_x{zoom}.png"), zoom=zoom)
            ims.append(label(im, text, 14 * zoom))
        stack(ims).save(os.path.join(OUT, f"compare_x{zoom}.png"))
    for plan in PLANS:
        crops(plan)


if __name__ == "__main__":
    main()
