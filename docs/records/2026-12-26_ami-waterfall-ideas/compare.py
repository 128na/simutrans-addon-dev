"""見比べの画像を作る（#1531）。Blender は使わない。

    python3 compare.py <シートのあるフォルダ> <出力の置き場>"""
import os
import sys

import sheets as S

SHEETS, OUT = os.path.abspath(sys.argv[1]), sys.argv[2]
DIRS, STEP = "nwse", ("1 段", "2 段")
LABEL = {"n": "南へ落ちる", "w": "東へ落ちる", "s": "北へ落ちる", "e": "西へ落ちる"}
NAMES = {"fall_a1": "A1 直瀑", "fall_a2": "A2 段の滝"}


def cell(name, row, col):
    return S.cell(os.path.join(SHEETS, name + ".png"), row, col)


def river(name, col, snow=0, canal=False, rocks=False, **kw):
    """滝のセル（列 col）を真ん中に、上流と下流へ 1 升ずつつなぐ。canal は景観の運河、偽なら岩の岸の谷川。rocks は脇に岩場の建物"""
    d, n = DIRS[col % 4], 1 + col // 4
    a, b = S.UP[d]
    flat = S.ami("ami_canal_scenic", 8 * snow, 2 if b else 3) if canal else cell("stream", snow, 0 if b else 1)
    tiles = {}
    for u in (-1, 0, 1):
        for v in (-1, 0, 1):
            pics = [cell(name, snow, col) if u == 0 else flat] if v == 0 else []
            if rocks and v and u == -1:
                pics = [cell("rock_b1", snow, col % 4)] if v == (-1 if b else 1) else [cell("rock_b2", snow, 1)]
            tiles[(u * a + v * abs(b), u * b + v * abs(a))] = (n if u > 0 else 0, (d, n) if u == 0 else None, pics)
    return S.compose(tiles, bool(snow), **kw)


def crop(im, w=230, h=170):
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((max(0, x), max(0, y), min(im.width, x + w), min(im.height, y + h)))


def save(items, scale, name, cols=4):
    S.table(items, scale, os.path.join(OUT, name), cols)


if __name__ == "__main__":
    tag = lambda n, c: f"{NAMES[n]} {STEP[c // 4]} {LABEL[DIRS[c % 4]]}"
    for n in NAMES:
        k = n[-2:]
        save([(tag(n, c), river(n, c)) for c in range(8)], 1, f"{k}_turns_1x.png")
        save([(tag(n, c), crop(river(n, c))) for c in (0, 1, 4, 5)], 3, f"{k}_summer_3x.png", 2)
        save([(tag(n, c), crop(river(n, c))) for c in (2, 3, 6, 7)], 3, f"{k}_away_3x.png", 2)
        save([("雪 " + tag(n, c), crop(river(n, c, 1))) for c in (0, 5)] + [("夜 " + tag(n, 4), crop(river(n, 4, night=True))), ("雪の夜 " + tag(n, 5), crop(river(n, 5, 1, night=True)))], 3, f"{k}_snow_night_3x.png", 2)
        save([("雪 " + tag(n, c), river(n, c, 1)) for c in range(8)], 1, f"{k}_turns_snow_1x.png")
    save([("8 段の色 " + tag(n, c), crop(river(n, c, s, eight=True))) for n in NAMES for c, s in ((4, 0), (5, 1))], 3, "a_eight_3x.png", 2)
    save([("運河の間に " + tag(n, c), crop(river(n, c, canal=True))) for n in NAMES for c in (0, 5)], 3, "a_canal_3x.png", 2)
    save([(("雪 " if s else "") + "岩壁と岩場を足す " + tag(n, c), river(n, c, s, rocks=True, pad=(4, 60, 4, 4))) for n, c, s in (("fall_a1", 4, 0), ("fall_a2", 5, 0), ("fall_a1", 5, 1), ("fall_a2", 4, 1))],
         2, "ab_2x.png", 2)
    rocks = {"rock_b1": "B1 岩壁", "rock_b2": "B2 岩場"}
    one = lambda pic, s=0, **kw: S.compose({(0, 0): (0, None, [pic])}, bool(s), pad=(4, 62, 4, 4), **kw)
    save([(f"{t} 向き {c}", one(cell(n, 0, c))) for n, t in rocks.items() for c in range(4)], 1, "b_1x.png")
    save([(f"{t} 向き {c}", one(cell(n, 0, c))) for n, t in rocks.items() for c in range(4)], 3, "b_summer_3x.png")
    save([(f"雪 {t} 向き {c}", one(cell(n, 1, c), 1)) for n, t in rocks.items() for c in range(4)], 3, "b_snow_3x.png")
    save([(f"夜 {t}", one(cell(n, 0, 0), night=True)) for n, t in rocks.items()] + [(f"8 段の色 {t}", one(cell(n, 0, 0), eight=True)) for n, t in rocks.items()], 3, "b_night_eight_3x.png")
    near = [("B1 岩壁", cell("rock_b1", 0, 0)), ("B2 岩場", cell("rock_b2", 0, 2)), ("今の丸石の河原", S.ami("ami_riverbed_gravel", 0, 0)), ("今の葦原", S.ami("ami_riverbed_reed", 0, 0)),
            ("今の草むら", S.ami("ami_riverbed_grass", 0, 0)), ("谷川（平ら）", cell("stream", 0, 0)), ("今の景観の運河", S.ami("ami_canal_scenic", 0, 2)), ("今の閘門", None)]
    items = [(t, one(p)) for t, p in near[:-1]]
    lock = S.compose({(0, 0): (0, ("n", 1), [S.ami("ami_canal_scenic", 1, 0), S.ami("ami_canal_scenic", 5, 0)])}, pad=(4, 46, 4, 4))
    save(items + [("今の閘門（1 段の坂）", lock)], 2, "lineup_2x.png")
    print("[compare] 済み")
