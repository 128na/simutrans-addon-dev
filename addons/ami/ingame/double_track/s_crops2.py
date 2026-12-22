import glob
import numpy as np
from PIL import Image
exec(open('s_crops.py', encoding='utf-8').read().split('for blk in')[0])


def emit_box(name, f, left, top):
    c = Image.open(f).convert("RGB").crop((left, top, left + 320, top + 240))
    c.save(OUT / f"{name}_1x.png")
    for i, (x, y) in enumerate([(0, 0), (1, 0), (0, 1), (1, 1)]):
        c.crop((x * 160, y * 120, (x + 1) * 160, (y + 1) * 120)).resize((960, 720), Image.NEAREST).save(OUT / f"{name}_q{i+1}.png")


for blk in ("a", "b", "as", "bs"):
    fs = sorted(glob.glob(f"s/m_{blk}_straight_*.png"))
    emit_box(f"{blk}_straight", fs[1], 0, 160)
for blk in ("as", "bs"):
    fs = sorted(glob.glob(f"s/m_{blk}_hdiag_*.png"))

    def score(f):
        a = load(f)[320:450, 0:704]
        return int((a.sum(2) < 150).sum())

    # 2 本が横に並ぶほど黒い画素の縦の広がりが大きく、横の範囲が狭い
    def overlap(f):
        a = load(f)[320:450, 160:480]
        orange = ((a[..., 0] > 160) & (a[..., 1] < 140) & (a[..., 2] < 90)).sum()
        yellow = ((a[..., 0] > 150) & (a[..., 1] > 130) & (a[..., 2] < 80)).sum()
        return min(int(orange), 60) + min(int(yellow), 60) + score(f) / 100

    f = max(fs, key=overlap)
    emit(f"{blk}_hdiag", f)
    print(blk, f)
