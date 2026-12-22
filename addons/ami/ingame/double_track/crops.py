"""場面ごとに車両がよく写るコマを選び、中央を切り出して(等倍)、4 つに切った 6 倍の絵を crops/ に書く。"""
import glob
from pathlib import Path
import numpy as np
from PIL import Image

OUT = Path("crops"); OUT.mkdir(exist_ok=True)
SPOTS = ["stA", "diag", "stM", "curve1", "curve2", "slope1", "slope2", "portalW", "portalE", "bridge", "stB"]
CW, CH = 320, 240


def pick(o, spot):
    bg = np.asarray(Image.open(f"bg/o{o:02d}_{spot}.png").convert("RGB"), np.int16)
    best = None
    for f in sorted(glob.glob(f"shots/shots/o{o:02d}_{spot}_*.png") or glob.glob(f"shots/o{o:02d}_{spot}_*.png")):
        a = np.asarray(Image.open(f).convert("RGB"), np.int16)
        h, w, _ = a.shape
        cx, cy = 320, 372
        n = int((np.abs(a - bg)[cy - CH // 2:cy + CH // 2, cx - CW // 2:cx + CW // 2].sum(axis=2) > 60).sum())
        if best is None or n > best[0]:
            best = (n, f)
    return best


def emit(name, f):
    im = Image.open(f).convert("RGB")
    w, h = im.size
    c = im.crop((320 - CW // 2, 372 - CH // 2, 320 + CW // 2, 372 + CH // 2))
    c.save(OUT / f"{name}_1x.png")
    for i, (x, y) in enumerate([(0, 0), (1, 0), (0, 1), (1, 1)]):
        c.crop((x * CW // 2, y * CH // 2, (x + 1) * CW // 2, (y + 1) * CH // 2)).resize((CW * 3, CH * 3), Image.NEAREST).save(OUT / f"{name}_q{i + 1}.png")


for o in (8, 13):
    for s in SPOTS:
        try:
            b = pick(o, s)
        except FileNotFoundError:
            continue
        if b:
            emit(f"o{o:02d}_{s}", b[1]); print(o, s, b)
for o in (8, 13):
    fs = sorted(glob.glob(f"meet/shots/o{o:02d}_meet_*.png"))
    for k in (len(fs) // 2, len(fs) - 3):
        emit(f"o{o:02d}_meet{k}", fs[k]); print(fs[k])
