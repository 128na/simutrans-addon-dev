"""PR と記録に載せる画像を作る（#1530）。

    python3 -X utf8 figures.py <作業用のフォルダ> <出力の置き場>
"""
import multiprocessing
import os
import sys

from PIL import Image

import views as V
from views import SRC, Scene, around, big, grid, hairpin, label, strip

W, OUT = sys.argv[1], sys.argv[2]
P = lambda n: os.path.join(W, "sheets", n + ".png")
MODES = (("夏", {}), ("雪", dict(snow=True)), ("夜", dict(night=4)), ("雪の夜", dict(snow=True, night=4)))
NAME = {"guard_a_single": "ガードレール A（板だけ）", "guard_b_single": "ガードレール B（反射材）", "rock_a_back": "落石よけ A（ロープ）",
        "rock_b_back": "落石よけ B（針金の網）", "rock_c_back": "落石よけ C（薄い膜の網）", "rock_a_front": "落石よけ A 手前の版"}


def bend(path):
    """東西 → 円弧 → 南北"""
    return strip(["ew", "arc_nw", "ns"], path)


def compare(kind, names):
    for k in (1, 3):
        rows = []
        for n in names:
            rows.append([label(big(bend(P(n)).draw(**m), k), (NAME[n] + " " if i == 0 or k == 3 else "") + t, 14 if k == 3 else 11)
                         for i, (t, m) in enumerate(MODES)])
        grid(rows).save(os.path.join(OUT, f"compare_{kind}_{k}x.png"), optimize=True)


def shapes():
    """描いた向き: 直線 2・坂 4・斜め 2・L 字・端"""
    for kind, names in (("guard", ["guard_b_single"]), ("rock", ["rock_a_back", "rock_a_front"])):
        rows = []
        for n in names:
            p = P(n)
            one = lambda c: Scene(around({(0, 0): (0, "flat" if c in V.POS and not c.startswith("up") else c, c, [(p, c)])}) if not c.startswith("up")
                                  else {(0, 0): (0, c, c, [(p, c)])}, None).draw()
            ends = Scene(around({(0, 0): (0, "flat", "ew", [(p, "e")]), (1, 0): (0, "flat", "ew", [(p, "w")])}), None).draw()
            rows.append([label(big(one(c), 2), f"{NAME[n]} {t}" if i == 0 else t) for i, (c, t) in enumerate((("ew", "東西"), ("ns", "南北"), ("up12", "坂 北へ"), ("up9", "坂 西へ"), ("up3", "坂 南へ"), ("up6", "坂 東へ")))])
            rows.append([label(big(s, 2), t) for s, t in (
                (strip(["ew", "diag_nw", "diag_se", "ew"], p).draw(), "斜め（画面で横）"), (strip(["ns", "diag_sw", "diag_ne", "ns"], p).draw(), "斜め（画面で縦）"),
                (strip(["ew", "ell_nw", "ell_se", "ew"], p, road="ami_road_local").draw(), "L 字の曲がり"), (ends, "両端（柵の始まりと終わり）"))])
        grid(rows).save(os.path.join(OUT, f"shapes_{kind}.png"), optimize=True)


def pins():
    """つづら折り（坂 → 曲がり → 坂）"""
    for curve in ("arc", "ell"):
        s = hairpin(P("guard_b_single"), P("pair_valley_front"), curve=curve)
        ims = [s.draw(**m) for _, m in MODES[:3]]
        grid([[label(big(ims[0], 2), "つづら折り " + ("一般道路（円弧）" if curve == "arc" else "生活道路（L 字）") + " 夏 2 倍")],
              [label(i, t + " 等倍") for i, (t, _) in zip(ims[1:], MODES[1:3])]]).save(os.path.join(OUT, f"hairpin_{curve}.png"), optimize=True)


def beside():
    """今ある AMI の物との並び（同じ縮尺）"""
    src = lambda n: os.path.join(SRC, n + ".png")
    items = (("今の道路の壁", src("ami_wall_road_single_arc")), ("ガードレール A", P("guard_a_single")), ("ガードレール B", P("guard_b_single")),
             ("落石よけ A + ガードレール B", P("pair_valley_front")), ("今の道路の電柱", src("ami_road_pole_back")))
    for k in (1, 3):
        rows = []
        for t, m in MODES[:3]:
            row = []
            for n, p in items:
                walk = [(p, "ew")]
                sc = Scene(around({(i, 0): (0, "flat", "ew", walk) for i in range(2)}), None)
                row.append(label(big(sc.draw(pad=(6, 44, 6, 8), **m), k), f"{n} {t}", 14 if k == 3 else 11))
            rows.append(row)
        grid(rows).save(os.path.join(OUT, f"beside_{k}x.png"), optimize=True)


def steps():
    """シートの色のままと、8 段きざみに落とした色"""
    rows = []
    for n in ("guard_b_single", "rock_a_back", "rock_b_back", "rock_c_back"):
        s = bend(P(n))
        rows.append([label(big(s.draw(snow=w, raw=r), 3), f"{NAME[n]} {'雪' if w else '夏'} {'元の色' if r else '8 段の色'}") for w in (False, True) for r in (True, False)])
    grid(rows).save(os.path.join(OUT, "steps8.png"), optimize=True)


def game():
    """ゲームの画面の切り抜き"""
    for n in ("day", "snow", "night"):
        Image.open(os.path.join(W, f"game_{n}.png")).convert("RGB").crop((60, 130, 1560, 942)).save(os.path.join(OUT, f"game_{n}.png"), optimize=True)


def run(job):
    globals()[job[0]](*job[1:])


if __name__ == "__main__":
    jobs = [("compare", "guard", ["guard_a_single", "guard_b_single"]), ("compare", "rock", ["rock_a_back", "rock_b_back", "rock_c_back"]),
            ("shapes",), ("pins",), ("beside",), ("steps",), ("game",)]
    with multiprocessing.Pool(4) as pool:
        pool.map(run, jobs, 1)
    print("[figures]", OUT)
