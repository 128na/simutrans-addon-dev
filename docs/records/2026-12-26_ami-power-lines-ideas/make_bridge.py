"""送電線の橋（川や谷を越える径間）の案のシートと試しの dat（#1524）。Blender は要らない。

    python3 make_bridge.py <出力の置き場>

本体は、送電線の橋の奥の絵（backimage など）を地図に描かない（obj/bruecke.cc: 奥の絵は 1 本目の way に渡すが、送電線は way ではない。
bruecke.h の get_image は空）。全部を手前の絵（front…）に描く。橋の途中のマスは向きごとに 1 枚なので、電線は境の高さのまま平らに張り、
地線に赤白の標識球を 1 マスに 1 つ付けて、長い径間だと分かるようにする。橋脚は使わない（pillar_distance=0）。
"""
import os
import sys

import numpy as np
from PIL import Image

import towers as K

S = K.K275
UPPER = {"n": "s", "s": "n", "e": "w", "w": "e"}
# 列: 0・1 = 途中（南北・東西）、2〜5 = 1 段の坂の端（n s e w）、6〜9 = 2 段の坂の端。行 1 の 2〜5・6〜9 = 平地からの立ち上がり 1 段・2 段
KEYS = [("image[ns]", 0, 0), ("image[ew]", 0, 1)] + [(f"start[{d}]", 0, 2 + i) for i, d in enumerate("nsew")] + \
       [(f"start2[{d}]", 0, 6 + i) for i, d in enumerate("nsew")] + [(f"ramp[{d}]", 1, 2 + i) for i, d in enumerate("nsew")] + \
       [(f"ramp2[{d}]", 1, 6 + i) for i, d in enumerate("nsew")]


def ball(cv, p, red):
    a, b, c = K.PAINT_R if red else ((232, 232, 232), (168, 168, 176), (96, 96, 104))   # 白い球は、雪の上でも読めるように陰を濃くする
    cv.disc(p, [[None, a, a, None], [a, a, b, b], [b, b, c, c], [None, c, c, None]], 1.0)


def middle(axis):
    cv = K.Canvas()
    K.cell_wires(cv, S, axis, over=True)
    z = K.z_edge(S, None) - 0.03
    for t, red in ((-2.5, True), (2.5, False)):
        ball(cv, (0, t, z) if axis == "ns" else (t, 0, z), red)
    return cv.rgb


def start(d, lev, snow):
    """坂の端: 床（電線の基準の高さ）は 0、地面は橋の出る向き d へ lev 段下がる。脚を坂まで伸ばす"""
    cv = K.Canvas()
    ex, ey = K.EDGE[d]
    K.cell_mast(cv, S, "ns" if d in "ns" else "ew", None, snow, ground=lambda x, y: -lev * K.H * (0.5 + (x * ex + y * ey) / 50))
    return cv.rgb


def ramp(d, lev, snow):
    """平地の端: 地面は平らで、電線は橋の向き d へ lev 段上がる（鉄塔をその半分だけ高くする）"""
    cv = K.Canvas()
    K.cell_mast(cv, S, "ns" if d in "ns" else "ew", (d, lev), snow, ground=lambda x, y: 0.0)
    return cv.rgb


if __name__ == "__main__":
    out = np.zeros((4 * 256, 10 * 256, 3), np.uint8)
    out[:] = K.CLEAR
    for sn in (0, 1):
        def put(r, c, im):
            out[(r + 2 * sn) * 256:(r + 2 * sn + 1) * 256, c * 256:(c + 1) * 256] = im
        put(0, 0, middle("ns"))
        put(0, 1, middle("ew"))
        for i, d in enumerate("nsew"):
            for lev in (1, 2):
                put(0, 4 * lev - 2 + i, start(d, lev, bool(sn)))
                put(1, 4 * lev - 2 + i, ramp(d, lev, bool(sn)))
    name = "ami_power_275_bridge"
    os.makedirs(sys.argv[1], exist_ok=True)
    icon = middle("ew")[80:112, 112:144].copy()
    icon[(icon == K.CLEAR).all(2)] = (208, 216, 208)
    out[256:288, :32] = icon
    Image.fromarray(out).save(f"{sys.argv[1]}/{name}.png", optimize=True)
    lines = [f"# 見本（#1524）。make_bridge.py が書いた試しの dat\nobj=bridge\nname={name}\ncopyright=AMI (CC BY 4.0)\nwaytype=power\n"
             f"intro_year=1952\nretire_year=2999\ncost=60000\nmaintenance=30\ntopspeed=275\npillar_distance=0\nmax_length=0\n"
             f"icon=> {name}.1.0\ncursor={name}.0.1,-64,-96\n"]
    for sn in (0, 1):
        for k, r, c in KEYS:
            lines.append(f"back{k}[{sn}]={name}.3.0\nfront{k}[{sn}]={name}.{r + 2 * sn}.{c},-64,-96\n")
    with open(f"{sys.argv[1]}/{name}.dat", "w", encoding="utf-8", newline="\n") as f:
        f.write("".join(lines))
