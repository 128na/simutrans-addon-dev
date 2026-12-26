"""見本のシートを数で確かめる（#1528）。python3 check_ideas.py <sheets の置き場>

見る物: 特別な色の画素（提灯・行灯の #E3E3FF だけのはず）、升の幅の外の画素、絵の上端、湯気の 1px の粒、
湯気のコマどうしの違い（最後 → 最初が、ほかの隣どうしより大きくないか）、湯気の範囲（1 回に描き直す大きさ）。
"""
import os
import sys

import numpy as np
from PIL import Image

from make_pak import NAMES
from steam import CELL, CLEAR, tidy

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
from zoom_preview import SPECIAL  # noqa: E402

LAMP = 0xE3E3FF


def on(im):
    return (im != np.array(CLEAR)).any(axis=2)


def cells(path):
    im = np.asarray(Image.open(path).convert("RGB"))
    return [[im[r:r + CELL, c:c + CELL] for c in range(0, im.shape[1], CELL)] for r in range(0, im.shape[0], CELL)]


def specials(im):
    v = im.astype(int) @ np.array([65536, 256, 1])
    return {f"#{c:06X}": int((v == c).sum()) for c in SPECIAL if (v == c).any()}


def main(where):
    bad = 0
    for n in NAMES:
        body, smoke = cells(os.path.join(where, n + ".png")), {k: cells(os.path.join(where, f"{n}_steam{k}.png")) for k in (4, 8)}
        sp = specials(np.vstack([np.hstack(r) for r in body]))
        out = sum(int(on(c)[:, :64].sum() + on(c)[:, 192:].sum()) for r in body + smoke[8] for c in r)
        top = min(int(np.nonzero(on(c).any(axis=1))[0][0]) for r in body for c in r)
        s_sp = {k: v for r in smoke[8] + smoke[4] for c in r for k, v in specials(c).items()}
        grain = sum(int((on(c) & ~tidy(on(c), 1)).sum()) for r in smoke[8] + smoke[4] for c in r)
        res = []
        for k, sheet in smoke.items():
            d = np.array([[(row[i] != row[(i + 1) % k]).any(axis=2).sum() for i in range(k)] for row in sheet])
            res.append(f"{k} コマ: 隣どうし 平均 {d[:, :-1].mean():.0f}・最大 {d[:, :-1].max()}、最後→最初 平均 {d[:, -1].mean():.0f}・最大 {d[:, -1].max()}")
        area = [np.nonzero(on(c)) for r in smoke[8] for c in r]
        size = max(np.ptp(a[1]) + 1 for a in area if len(a[0])), max(np.ptp(a[0]) + 1 for a in area if len(a[0]))
        empty = sum(not len(a[0]) for a in area)
        wrong = [k for k in sp if k != f"#{LAMP:06X}"] + list(s_sp) + (["はみ出し"] if out else []) + (["粒"] if grain else []) + (["空のコマ"] if empty else [])
        bad += bool(wrong)
        print(f"{n}: 特別な色 {sp or 'なし'}・湯気の特別な色 {s_sp or 'なし'}・升の幅の外 {out}・上端 y{top}・湯気の粒 {grain}・空のコマ {empty}・湯気の範囲 最大 {size[0]}×{size[1]}px"
              f"\n    " + "\n    ".join(res) + (f"\n    要確認: {wrong}" if wrong else ""))
    return bad


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1]) else 0)
