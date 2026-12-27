"""案のシートの確かめ（#1532）。使い方: python3 check_sheets.py <シートのあるフォルダ>
特別な色の画素の数、半透明の画素の色、絵の端がセルの縁に掛かっていないか、隣のマスとの索のつながりを見る"""
import sys

import numpy as np
from PIL import Image

import compose_ropeway as K

K.HERE = sys.argv[1]
SPECIAL = [0x244B67, 0x395E7C, 0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xB0D2FF, 0x7B5803, 0x8E6F04, 0xA18605, 0xB49D07, 0xC6B408, 0xD9CB0A, 0xECE20B, 0xFFF90D,
           0x57656F, 0x7F9BF1, 0xFFFF53, 0xFF211D, 0x01DD01, 0x6B6B6B, 0x9B9B9B, 0xB3B3B3, 0xC9C9C9, 0xDFDFDF, 0xE3E3FF, 0xC1B1D1, 0x4D4D4D, 0xFF017F, 0x0101FF]
for name in "way pillar_tube pillar_truss tram cabin base summit hall".split():
    im = np.asarray(Image.open(f"{K.HERE}/{name}.png").convert("RGBA")).astype(int)
    key = im[..., 0] * 65536 + im[..., 1] * 256 + im[..., 2]
    solid = im[..., 3] > 0
    solid &= key != 0xE7FFFF
    found = {f"#{c:06X}": int((solid & (key == c)).sum()) for c in SPECIAL if (solid & (key == c)).any()}
    half = solid & (im[..., 3] < 255)
    edge = sum(int(solid[r + a, c:c + 256].sum() + solid[r:r + 256, c + a].sum()) for r in range(0, im.shape[0], 256) for c in range(0, im.shape[1], 256) for a in (0, 255))
    print(name, "特別な色", found, "半透明", sorted({tuple(map(int, v)) for v in im[half]}), "セルの縁の画素", edge)


def ends(col):
    """索の画素のうち、いちばん左と右の列の (x, y)"""
    a = K.cell("way", 0, col)[..., 3] > 0
    ys, xs = np.nonzero(a)
    return xs, ys


bad = 0
for a, b, dx, dy in [(0, 0, 64, -32), (1, 1, 64, 32), (6, 0, 64, -48), (10, 0, 64, -64), (0, 6, 64, -32), (0, 10, 64, -32), (6, 10, 64, -48), (13, 1, 64, 0), (9, 1, 64, 16)]:
    big = np.zeros((480, 480), int)
    for col, ox, oy in ((a, 20, 120), (b, 20 + dx, 120 + dy)):
        m = K.cell("way", 0, col)[..., 3] > 0
        big[oy:oy + 256, ox:ox + 256] += m
    ys, xs = np.nonzero(big)
    p = set(zip(xs, ys))
    lone = sum(1 for x, y in p if sum((x + i, y + j) in p for i in (-1, 0, 1) for j in (-1, 0, 1)) < 2)
    tips = sum(1 for x, y in p if sum((x + i, y + j) in p for i in (-1, 0, 1) for j in (-1, 0, 1)) == 2)
    ok = lone == 0 and tips == 4 and big.max() == 1        # 2 本の線の端 4 つだけ
    bad += not ok
    print("索のつながり 列", a, "→", b, "端", tips, "重なり", int((big > 1).sum()), "良い" if ok else "要確認")
raise SystemExit(bad > 0)
