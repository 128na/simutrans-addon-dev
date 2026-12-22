"""s/ のコマから場面ごとの代表を選び、scrops/ に等倍と 4 分割 6 倍を書く。"""
import glob
from pathlib import Path
import numpy as np
from PIL import Image

OUT = Path("scrops"); OUT.mkdir(exist_ok=True)


def load(f):
    return np.asarray(Image.open(f).convert("RGB"), np.int16)


def emit(name, f):
    c = Image.open(f).convert("RGB").crop((160, 252, 480, 492))
    c.save(OUT / f"{name}_1x.png")
    for i, (x, y) in enumerate([(0, 0), (1, 0), (0, 1), (1, 1)]):
        c.crop((x * 160, y * 120, (x + 1) * 160, (y + 1) * 120)).resize((960, 720), Image.NEAREST).save(OUT / f"{name}_q{i+1}.png")


def best(pattern, bg):
    b = load(bg)
    cand = [(int((np.abs(load(f) - b)[252:492, 160:480].sum(2) > 60).sum()), f) for f in sorted(glob.glob(pattern))]
    return max(cand) if cand else None


for blk in ("a", "b", "as", "bs"):
    for spot in ("straight", "diagV", "corner", "slope1", "slope2", "hdiag", "tee", "cross"):
        pats = [f"s/m_{blk}_{spot}_*.png", f"s/{blk}_{spot}_2_*.png", f"s/{blk}_{spot}_1_*.png"]
        for p in pats:
            r = best(p, f"s/bg_{blk}_{spot}.png")
            if r:
                emit(f"{blk}_{spot}", r[1]); print(blk, spot, r)
                break
        else:
            emit(f"{blk}_{spot}", f"s/bg_{blk}_{spot}.png")
for blk in "ab":
    for spot in ("joint", "wall1", "wall2", "base"):
        r = best(f"s/j_{blk}_{spot}_[0-9]*.png", f"s/j_{blk}_{spot}_bg.png")
        emit(f"{blk}_{spot}", r[1] if r and r[0] > 200 else f"s/j_{blk}_{spot}_bg.png")
