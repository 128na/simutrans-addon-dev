"""シートのセルから、見比べの画像を作る（#1524）。ゲームの画面ではなく、1 色の地面に重ねた絵。

    python3 compare.py <シートの置き場> <出力の置き場>
"""
import sys

import numpy as np
from PIL import Image, ImageDraw

CLEAR = np.array((231, 255, 255))
GRASS, WHITE = (104, 144, 56), (216, 216, 232)
SRC, OUT = sys.argv[1:3]


def cell(name, r, c):
    im = np.asarray(Image.open(f"{SRC}/{name}.png").convert("RGB"))
    return im[r * 256:(r + 1) * 256, c * 256:(c + 1) * 256]


def panel(im, ground, box, step=False):
    """セルを、タイルの菱形を少し暗くした地面に重ねて切り出す"""
    yy, xx = np.mgrid[0:256, 0:256] + 0.5
    out = np.zeros((256, 256, 3), np.uint8)
    out[:] = ground
    out[np.abs(xx - 128) / 64 + np.abs(yy - 192) / 32 <= 1] = tuple(int(v * 0.93) for v in ground)
    m = ~(im == CLEAR).all(2)
    out[m] = im[m]
    if step:
        out &= 0xF8
    x0, y0, x1, y1 = box
    return out[y0:y1, x0:x1]


def grid(rows, scale, path, labels):
    h = [max(p.shape[0] for p in r) for r in rows]
    w = [max(r[i].shape[1] for r in rows if i < len(r)) for i in range(max(map(len, rows)))]
    top = 16
    im = Image.new("RGB", (sum(w) * scale, sum(h) * scale + top * len(rows)), (248, 248, 248))
    d = ImageDraw.Draw(im)
    y = 0
    for r, hh, lab in zip(rows, h, labels):
        x = 0
        for p, ww, t in zip(r, w, lab):
            d.text((x + 3, y + 2), t, (32, 32, 32))
            im.paste(Image.fromarray(p).resize((p.shape[1] * scale, p.shape[0] * scale), 0), (x, y + top))
            x += ww * scale
        y += hh * scale + top
    im.save(path, optimize=True)


KV = ["66", "66p", "275", "500", "500r"]
BOX = (56, 6, 200, 230)
# 段階ごとの形（鉄塔の南北・東西・曲がり・十字）と、色を 8 段きざみに落とした絵
rows, labs = [], []
for tag, sn, ground, step in (("summer", 0, GRASS, False), ("summer 8-step", 0, GRASS, True), ("snow", 1, WHITE, False), ("snow 8-step", 1, WHITE, True)):
    rows.append([panel(cell(f"ami_power_{k}", 4 * sn, 0), ground, BOX, step) for k in KV])
    labs.append([f"{k} ns {tag}" for k in KV])
grid(rows, 1, f"{OUT}/kv_1x.png", labs)
grid([rows[0], rows[2]], 3, f"{OUT}/kv_3x.png", [labs[0], labs[2]])
rows, labs = [], []
for k in ("66", "66p", "275", "500"):
    rows.append([panel(cell(f"ami_power_{k}", r, c), GRASS, BOX) for r, c in ((0, 0), (0, 1), (1, 4), (1, 5), (2, 4))])
    labs.append([f"{k} {t}" for t in ("ns", "ew", "bend ne", "bend nw", "cross")])
grid(rows, 2, f"{OUT}/kv_shapes_2x.png", labs)
# 275 の全部のセル
NAMES = [["ns mast", "ew mast", "ns wires", "ew wires", "ns over way", "ew over way", "single", ""],
         ["end n", "end e", "end s", "end w", "bend ne", "bend nw", "bend se", "bend sw"],
         ["nse", "new", "nsw", "sew", "nsew", "", "", ""],
         ["up n", "up w", "up s", "up e", "up2 n", "up2 w", "up2 s", "up2 e"]]
for sn, tag in ((0, "summer"), (1, "snow")):
    rows = [[panel(cell("ami_power_275", r + 4 * sn, c) if NAMES[r][c] else np.full((256, 256, 3), CLEAR, np.uint8), WHITE if sn else GRASS,
                   (56, 40, 200, 230)) for c in range(8)] for r in range(4)]
    grid(rows, 1, f"{OUT}/cells_275_{tag}.png", NAMES)
# 地下・橋の部品
rows = [[panel(cell("ami_power_275_tunnel", s, t), WHITE if s else GRASS, (56, 60, 200, 230)) for t in range(4)] for s in (0, 1)]
grid(rows, 2, f"{OUT}/tunnel_2x.png", [[f"high side {d} {t}" for d in "nwse"] for t in ("summer", "snow")])
grid([[panel(cell("ami_power_275_under", 0, t), (72, 64, 56), (56, 140, 200, 230)) for t in (0, 1)]], 3, f"{OUT}/under_3x.png", [["ns", "ew"]])
rows = [[panel(cell("ami_power_275_bridge", 0, c), GRASS, (56, 60, 200, 250)) for c in (0, 1, 2, 3, 4, 5)],
        [panel(cell("ami_power_275_bridge", 1, c), GRASS, (56, 60, 200, 250)) for c in (2, 3, 4, 5, 6, 8)]]
grid(rows, 1, f"{OUT}/bridge_1x.png", [["mid ns", "mid ew"] + [f"start {d}" for d in "nsew"], [f"ramp {d}" for d in "nsew"] + ["ramp2 n", "ramp2 e"]])


# 変電設備（切り分ける前の絵。draw_solids.py の solids を 3 番目の引数で渡す）
def whole(name, turn, snow, step=False):
    a = np.load(f"{sys.argv[3]}/{name}_{turn}_{snow}.npy").copy()
    m = (a == CLEAR).all(2)
    ys, xs = np.nonzero(~m)
    a[m] = WHITE if snow else GRASS
    if step:
        a &= 0xF8
    return a[ys.min() - 4:ys.max() + 5, xs.min() - 4:xs.max() + 5]


for name in ("yard1", "yard2"):
    grid([[whole(name, t, s) for t in range(4)] for s in (0, 1)] + [[whole(name, 0, 0, True), whole(name, 0, 1, True)]], 1, f"{OUT}/{name}_1x.png",
         [[f"{name} turn {t} {s}" for t in range(4)] for s in ("summer", "snow")] + [["8-step summer", "8-step snow"]])
    grid([[whole(name, 0, 0), whole(name, 0, 1)]], 3, f"{OUT}/{name}_3x.png", [["summer", "snow"]])
