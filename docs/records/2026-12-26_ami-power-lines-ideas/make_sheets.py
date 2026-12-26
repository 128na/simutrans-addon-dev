"""送電線の案のシートと試しの dat を書く（#1524）。Blender は要らない。

    python3 make_sheets.py <出力の置き場> [段階 ...]      # 既定は 66 66p 275 500 500r

シートは 256px のセル・8 列 8 行（上の 4 行が夏、下の 4 行が雪）。並びは CELLS。dat の位置合わせは -64,-96。
本体（OTRP-KUTAv6 の obj/leitung2.cc の calc_image）が絵を選ぶ決まりに合わせた割り当て:
  image[ns]・[ew]       直線で (x + y) が偶数のマス → 鉄塔
  diagonal[nw]・[sw]    直線で (x + y) が奇数のマス → 電線だけ（南北・東西）
  diagonal[ne]・[se]    道や線路をまたぐマス → 電線だけ（南北・東西。車両より手前に描かれる）
"""
import os
import sys

import numpy as np
from PIL import Image

import towers as K

CELLS = {  # (行, 列): (種類, つながる辺, 坂)
    (0, 0): ("mast", "ns", None), (0, 1): ("mast", "ew", None), (0, 2): ("wires", "ns", None), (0, 3): ("wires", "ew", None),
    (0, 4): ("over", "ns", None), (0, 5): ("over", "ew", None), (0, 6): ("mast", "", None), (0, 7): ("icon", "ns", None),
    (1, 0): ("mast", "n", None), (1, 1): ("mast", "e", None), (1, 2): ("mast", "s", None), (1, 3): ("mast", "w", None),
    (1, 4): ("mast", "ne", None), (1, 5): ("mast", "nw", None), (1, 6): ("mast", "se", None), (1, 7): ("mast", "sw", None),
    (2, 0): ("mast", "nse", None), (2, 1): ("mast", "new", None), (2, 2): ("mast", "nsw", None), (2, 3): ("mast", "sew", None),
    (2, 4): ("mast", "nsew", None),
    (3, 0): ("mast", "ns", ("n", 1)), (3, 1): ("mast", "ew", ("w", 1)), (3, 2): ("mast", "ns", ("s", 1)), (3, 3): ("mast", "ew", ("e", 1)),
    (3, 4): ("mast", "ns", ("n", 2)), (3, 5): ("mast", "ew", ("w", 2)), (3, 6): ("mast", "ns", ("s", 2)), (3, 7): ("mast", "ew", ("e", 2)),
}
KEYS = [("image[ns]", 0, 0), ("image[ew]", 0, 1), ("diagonal[nw]", 0, 2), ("diagonal[sw]", 0, 3), ("diagonal[ne]", 0, 4),
        ("diagonal[se]", 0, 5), ("image[-]", 0, 6), ("image[n]", 1, 0), ("image[e]", 1, 1), ("image[s]", 1, 2), ("image[w]", 1, 3),
        ("image[ne]", 1, 4), ("image[nw]", 1, 5), ("image[se]", 1, 6), ("image[sw]", 1, 7), ("image[nse]", 2, 0), ("image[new]", 2, 1),
        ("image[nsw]", 2, 2), ("image[sew]", 2, 3), ("image[nsew]", 2, 4), ("imageup[12]", 3, 0), ("imageup[9]", 3, 1),
        ("imageup[3]", 3, 2), ("imageup[6]", 3, 3), ("imageup2[12]", 3, 4), ("imageup2[9]", 3, 5), ("imageup2[3]", 3, 6), ("imageup2[6]", 3, 7)]
VALUES = {"66": (20000, 15, 1914), "66p": (24000, 14, 1970), "275": (35000, 25, 1952), "500": (60000, 40, 1973), "500r": (60000, 40, 1973)}


def draw(s, kind, exits, slope, snow=False, **kw):
    cv = K.Canvas()
    if kind == "wires":
        K.cell_wires(cv, s, exits)
    elif kind == "over":
        K.cell_wires(cv, s, exits, over=True)
    else:
        K.cell_mast(cv, s, exits, slope, snow, **kw)
    return cv.rgb


def sheet(s, style="chord", half=False):
    out = np.zeros((8 * 256, 8 * 256, 3), np.uint8)
    out[:] = K.CLEAR
    for (r, c), (kind, exits, slope) in CELLS.items():
        for snow in (0, 1):
            im = draw(s, kind, exits, slope, bool(snow), style=style, mast=not (half and exits in ("se", "sw"))) if kind == "mast" else \
                draw(s, kind, exits, slope, bool(snow))
            if kind == "icon":               # 道具のアイコン: 頭の 32px を切り出す
                y = int(192 - s.height * K.SZ) - 2
                part = im[y:y + 32, 112:144].copy()
                im = np.full_like(im, K.CLEAR)
                part[(part == K.CLEAR).all(2)] = (208, 216, 208)
                im[:32, :32] = part
            out[(r + 4 * snow) * 256:(r + 4 * snow + 1) * 256, c * 256:(c + 1) * 256] = im
    return out


def dat(s, name):
    cost, keep, year = VALUES[s.name]
    head = f"""# 見本（#1524）。make_sheets.py が書いた試しの dat
obj=way
name={name}
copyright=AMI (CC BY 4.0)
waytype=power
intro_year={year}
retire_year=2999
cost={cost}
maintenance={keep}
topspeed={ {'66': 66, '66p': 66, '275': 275, '500': 500, '500r': 500}[s.name]}
icon=> {name}.0.7
cursor={name}.0.0,-64,-96
"""
    return head + "".join(f"{k}[{sn}]={name}.{r + 4 * sn}.{c},-64,-96\n" for sn in (0, 1) for k, r, c in KEYS)


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for key in sys.argv[2:] or list(K.SPECS):
        style, half = "chord", False
        base = key
        if key.endswith("_center"):
            base, style = key[:-7], "center"
        if key.endswith("_half"):
            base, half = key[:-5], True
        s, name = K.SPECS[base], f"ami_power_{key}"
        Image.fromarray(sheet(s, style, half)).save(f"{out}/{name}.png", optimize=True)
        with open(f"{out}/{name}.dat", "w", encoding="utf-8", newline="\n") as f:
            f.write(dat(s, name))
        print(name, flush=True)
