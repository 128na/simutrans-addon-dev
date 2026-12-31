"""路面表示（ami_mark_*）の坂のセルの奥の縁が、1 画素おきに欠けていないかの検査（#1112）。check.sh が呼ぶ。Pillow と numpy を使う。

    python -X utf8 checks/check_slope_seam.py [src のディレクトリ]
    python -X utf8 checks/check_slope_seam.py --self-test

欠けると、下の道路の雪の路肩・白線が、坂の折れ目に点で並んで見える（描画のアルファが、しきい値に届かず透明になる）。
数え方: 坂の絵（imageup・imageup2）を、同じ坂の一般道路（ROAD）の絵に重ね、道路の一番上の画素で、表示が透明なのに、すぐ下と、左か右の隣は表示が
塗っている所を数える。1 セルで MIN_HOLES 画素以上あれば失敗にする。
直す前は、4 車線 15〜16・6 車線 20〜24・色の舗装 8〜9、直した後はどれも 0〜2（菱形の頂点と、板の側面の角）だった（2026-12-22、128）。
黄色の中央線（center_yellow）は線が細く、直す前でも 0〜1 なので、この数え方では見つからない。
傷んだ路面と路肩の草（catalog.ROAD_WEARS。#1517）は、傷みの画素だけを塗って残りを透明にする絵なので見ない。滑り止め舗装（catalog.ANTISLIP。#2105）も道の中だけを覆うので見ない。
見るのは 128 だけ（256 の路面表示の絵はコミットしないので、しきい値を確かめていない）。
"""
import os
import re
import sys

import numpy as np
from PIL import Image

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))  # check_lib
from check_lib import CELL, SRC, TRANSPARENT, read_dats  # noqa: E402
import catalog  # noqa: E402

KEY = re.compile(r"(imageup2?\[\d+\])\[([01])\]")
VALUE = re.compile(r"([a-z0-9_]+)\.(\d+)\.(\d+)")
ROAD = "ami_road_general"
SLOPE_ROW, SLOPE_COLS = 1, (0, 1, 2, 3, 5, 6, 7, 8)  # 坂のセル（季節の行のずらしは 4 行ごと。marking_kinds.SLOPES）。坂の絵の無い種類は図のセルを指すので見ない
MIN_HOLES = 4


def holes(mark, road):
    """表示 mark と下の道路 road の塗りの範囲（bool の配列）から、奥の縁の欠けの画素の座標"""
    above = np.zeros_like(road)
    above[1:] = road[:-1]
    below, right, left = (np.zeros_like(mark) for _ in range(3))
    below[:-1] = mark[1:]
    right[:, :-1] = mark[:, 1:]
    left[:, 1:] = mark[:, :-1]
    ys, xs = np.nonzero(road & ~above & ~mark & below & (left | right))
    return [(int(x), int(y)) for x, y in zip(xs, ys)]


def slope_cells(obj):
    """dat の物 → {(坂のキー, 季節): (シート, 行, 列)}"""
    out = {}
    for key, value in obj["keys"].items():
        k, v = KEY.fullmatch(key), VALUE.match(value)
        if k and v and int(v[2]) % 4 == SLOPE_ROW and int(v[3]) in SLOPE_COLS:
            out[(k[1], int(k[2]))] = (v[1], int(v[2]), int(v[3]))
    return out


def main(src):
    sheets = {}

    def cell(ref):
        s, r, c = ref
        if s not in sheets:
            with Image.open(os.path.join(src, s + ".png")) as im:
                a = np.asarray(im.convert("RGBA"))
            sheets[s] = (a[..., 3] > 0) & ~np.all(a[..., :3] == TRANSPARENT, axis=2)
        return sheets[s][r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL]

    objs = [(o["file"], slope_cells(o)) for o in read_dats(src) if o["file"].startswith(("ami_mark_", ROAD + "."))]
    roads = [cells for name, cells in objs if name == ROAD + ".dat"]
    marks = [(name, cells) for name, cells in objs if name.startswith("ami_mark_") and cells and name[:-len(".dat")] not in (*catalog.ROAD_WEARS, catalog.ANTISLIP)]
    if not roads or not marks:
        raise SystemExit(f"{ROAD} か、坂の絵のある路面表示の dat が無い: {src}")
    errors, checked = [], 0
    for name, cells in marks:
        for (key, season), ref in sorted(cells.items()):
            checked += 1
            hs = holes(cell(ref), cell(roads[0][(key, 0)]))
            if len(hs) >= MIN_HOLES:
                errors.append(f"{name}: {key}[{season}] の奥の縁に、欠けが {len(hs)} 画素（セルの座標 {hs[:6]}。#1112）")
    print(f"check_slope_seam: {src}: 路面表示 {len(marks)} 種類、坂の絵 {checked} 枚")
    for e in errors:
        print("ERROR:", e)
    return 1 if errors else 0


def self_test():
    """菱形を塗った絵で、縁がそろっていれば数えず、奥の縁を 1 画素おきに抜くと数えることを確かめる"""
    yy, xx = np.mgrid[0:CELL, 0:CELL]
    c = CELL / 2
    road = np.abs(xx + 0.5 - c) / (CELL / 4) + np.abs(yy + 0.5 - c) / (CELL / 8) <= 1
    assert not holes(road, road), holes(road, road)
    cut = road.copy()
    for x in range(CELL // 2 - CELL // 8, CELL // 2):
        top = int(np.nonzero(road[:, x])[0].min())
        if not road[top, x - 1]:  # 段の先の 1 画素
            cut[top, x] = False
    assert len(holes(cut, road)) >= MIN_HOLES, holes(cut, road)
    print("check_slope_seam: self-test OK")
    return 0


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        sys.exit(self_test())
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    sys.exit(main(args[0] if args else SRC))
