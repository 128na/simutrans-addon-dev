"""draw_solids.py の絵（solids/*.npy）をシートと試しの dat にする（#1524）。

    python3 make_solids.py <solids のフォルダ> <出力の置き場>

2x2 の絵は、画面の列でマスに分ける: 左の 64px は南西のマス、右の 64px は北東のマス、真ん中の 128px は全部、手前（南東）のマス。
北西のマスは空になる。敷地の中に動く物は無いので、前後の逆転は起きない（本番では sheetlib の持ち分の分け方に替える）。
"""
import os
import sys

import numpy as np
from PIL import Image

import towers as K

HEAD = "# 見本（#1524）。make_solids.py が書いた試しの dat\n"


def save(out, name, cells, rows, cols, text):
    im = np.zeros((rows * 256, cols * 256, 3), np.uint8)
    im[:] = K.CLEAR
    for (r, c), a in cells.items():
        im[r * 256:(r + 1) * 256, c * 256:(c + 1) * 256] = a
    Image.fromarray(im).save(f"{out}/{name}.png", optimize=True)
    with open(f"{out}/{name}.dat", "w", encoding="utf-8", newline="\n") as f:
        f.write(HEAD + text)


def building(name, n, extra):
    return f"""obj=building
name={name}
copyright=AMI (CC BY 4.0)
type=cur
intro_year=1950
retire_year=2999
dims={n},{n},4
passengers=0
chance=0
noconstruction=1
needs_ground=1
climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic
{extra}"""


def split(a):
    """2x2 の 512px の絵 → {(y, x): 256px のセル}。絵の中心は (256, 384)"""
    out = {}
    for (y, x), (cx, cy), (x0, x1) in (((1, 0), (192, 384), (0, 192)), ((0, 1), (320, 384), (320, 512)), ((1, 1), (256, 416), (192, 320))):
        c = np.zeros((256, 256, 3), np.uint8)
        c[:] = K.CLEAR
        sx, sy = cx - 128, cy - 192                      # セルの左上の、絵の中の位置
        part = a.copy()
        part[:, :x0] = K.CLEAR
        part[:, x1:] = K.CLEAR
        c[:] = np.pad(part, ((0, 64), (0, 0), (0, 0)), constant_values=231)[sy:sy + 256, sx:sx + 256]
        c[(c == 231).all(2)] = K.CLEAR
        out[y, x] = c
    return out


if __name__ == "__main__":
    src, out = sys.argv[1:3]
    os.makedirs(out, exist_ok=True)

    def load(name, turn, snow):
        return np.load(f"{src}/{name}_{turn}_{snow}.npy")
    # 1x1
    name = "ami_substation_1x1"
    cells = {(s, t): load("yard1", t, s) for t in range(4) for s in (0, 1)}
    save(out, name, cells, 2, 4, building(name, 1, "cost=40000\n") +
         "".join(f"backimage[{t}][0][0][0][0][{s}]={name}.{s}.{t},-64,-96\n" for t in range(4) for s in (0, 1)) + f"icon=> {name}.0.0\n")
    # 2x2
    name = "ami_substation_2x2"
    cells, text = {}, ""
    for t in range(4):
        for s in (0, 1):
            for i, ((y, x), c) in enumerate(sorted(split(load("yard2", t, s)).items())):
                cells[s * 3 + i, t] = c
                text += f"backimage[{t}][{y}][{x}][0][0][{s}]={name}.{s * 3 + i}.{t},-64,-96\n"
    save(out, name, cells, 6, 4, building(name, 2, "cost=160000\n") + text)
    # 地下の線（洞道）と、立ち上がり（トンネルの口）
    way = "ami_power_275_under"
    cells = {(0, 0): load("under", 0, 0), (0, 1): load("under", 1, 0)}
    text = "".join(f"image[{k}]={way}.0.{0 if k in ('-', 'n', 's', 'ns', 'ne', 'nw', 'nse', 'nsw', 'nsew') else 1},-64,-96\n" for k in
                   ("-", "n", "e", "ne", "s", "ns", "se", "nse", "w", "nw", "ew", "new", "sw", "nsw", "sew", "nsew"))
    text += f"diagonal[nw]={way}.0.0,-64,-96\ndiagonal[sw]={way}.0.1,-64,-96\n"
    save(out, way, cells, 1, 2, f"obj=way\nname={way}\ncopyright=AMI (CC BY 4.0)\nwaytype=power\nintro_year=1952\nretire_year=2999\n"
                                f"cost=90000\nmaintenance=40\ntopspeed=275\nsystem_type=64\ncursor={way}.0.0,-64,-96\n" + text)
    name = "ami_power_275_tunnel"
    cells = {(s, t): load("riser", t, s) for t in range(4) for s in (0, 1)}
    cells[2, 0] = np.full((256, 256, 3), K.CLEAR, np.uint8)
    icon = load("riser", 0, 0)[118:150, 112:144].copy()
    icon[(icon == K.CLEAR).all(2)] = (208, 216, 208)
    cells[2, 1] = np.full((256, 256, 3), K.CLEAR, np.uint8)
    cells[2, 1][:32, :32] = icon
    save(out, name, cells, 3, 4, f"obj=tunnel\nname={name}\ncopyright=AMI (CC BY 4.0)\nwaytype=power\nintro_year=1952\nretire_year=2999\n"
         f"cost=90000\nmaintenance=40\ntopspeed=275\nway={way}\nicon=> {name}.2.1\ncursor={name}.0.0,-64,-96\n" +
         "".join(f"backimage[{d}][{s}]={name}.2.0\nfrontimage[{d}][{s}]={name}.{s}.{t},-64,-96\n" for t, d in enumerate("nwse") for s in (0, 1)))
