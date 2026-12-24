"""跨線橋の試し（#1320）の比べの絵。今の絵と案を、同じ場面・同じ倍率で縦に並べる。

    python -X utf8 blender/study/kosen_scene.py      # addons/ami で。先に kosen.py で描く

場面は東西の線路 2 本と、外側へ向いた相対式の低いホーム（i = 1〜5）。跨線橋は i = 3 の 2 マスで、ホームと入れ替える。
手前の絵は、本体と同じく架線（way-object）→ 駅の建物の順に重ねる（本体 objlist.cc: display_after は並びの後ろから。建物 3 < way-object 8）。
"""
import os

from PIL import Image, ImageDraw, ImageFont

import station_scene as S

OUT = os.path.normpath(os.path.join(S.HERE, "..", "..", "work", "1320", "kosen"))
FONT = "C:/Windows/Fonts/meiryo.ttc"
N, AT = 7, 3
CAT = "ami_wall_rail_center_catenary.dat"
CASES = (("今の低いホーム", None), ("案A 鉄骨の跨線橋（屋根なし）", "A"), ("案B 箱形の跨線橋（屋根と窓）", "B"))


def under(sc, i, j, direction):
    """橋の真下（x = -3.35）まで西へ寄せた車両。高さの余裕を見る"""
    sc.vehicle(i, j, direction)
    item = sc.items[-1]
    sc.items[-1] = item[:-1] + ((item[-1][0] - 21, item[-1][1] - 11),)


def scene(plan, wires, tracks=(3, 4)):
    sc = S.Scene(N, 8)
    for i in range(N):
        for j in tracks:
            sc.way(i, j)
    if wires:
        for i in range(N):
            for j in tracks:
                sc.dat(i, j, CAT, "frontimage[ew]", layer="front")
    for i in range(1, N - 1):
        ends = (4 if i == 1 else 0) | (2 if i == N - 2 else 0)
        for col, (j, face) in enumerate(((3, 0), (4, 8))):
            if j not in tracks:
                continue
            if plan and i == AT:
                png = os.path.join(OUT, f"kosen_{plan}.png")
                sc.cell(i, j, png, 0, col, layer="back")
                sc.cell(i, j, png, 1, col, layer="front")
            else:
                sc.platform(i, j, 1 | ends | face)
    under(sc, 3, 3, "E")
    sc.vehicle(5, 3, "E")
    if 4 in tracks:
        sc.vehicle(3, 4, "W")
        sc.vehicle(2, 4, "W")
    return sc


def stack(name, wires, tracks=(3, 4), cases=CASES):
    tmp = os.path.join(OUT, "cells", "scene.png")
    ims = [(label, scene(plan, wires, tracks).render(tmp)) for label, plan in cases]
    ims = [(label, im.crop((0, 70, im.width, im.height))) for label, im in ims]
    for zoom in (1, 3):
        bar = 22 * zoom
        w, h = ims[0][1].width * zoom, ims[0][1].height * zoom
        page = Image.new("RGB", (w, (h + bar) * len(ims)), (32, 34, 38))
        draw, font = ImageDraw.Draw(page), ImageFont.truetype(FONT, 14 * zoom)
        for k, (label, im) in enumerate(ims):
            page.paste(im.resize((w, h), Image.NEAREST), (0, k * (h + bar) + bar))
            draw.text((6 * zoom, k * (h + bar) + 1 * zoom), label, font=font, fill=(240, 240, 240))
        page.save(os.path.join(OUT, f"{name}_x{zoom}.png"))


if __name__ == "__main__":
    stack("kosen_compare", False)
    stack("kosen_compare_catenary", True)
    stack("kosen_compare_single", False, tracks=(3,))
