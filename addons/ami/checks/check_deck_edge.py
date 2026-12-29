"""雪の道路の高架・橋を 2 本並べた境に点線がのぞかないかと、雪の盛土の建物の角に点が残っていないかの検査（#1314）。check.sh が呼ぶ。Pillow と numpy を使う。

    python -X utf8 checks/check_deck_edge.py [src のディレクトリ]
    python -X utf8 checks/check_deck_edge.py --self-test

床の縁の、雪の板と側面が半分ずつの灰色の画素は、手前に並べた同じ床の奥の縁（2:1 の段）に 1 列おきに隠されず、雪の上の点線に見えた。
直し（sheetlib の _heal_deck_edge）は、隠れない画素を真上の雪の色で塗る。
数え方: 道路の高架（ami_road_<種類>_elev_<版>）と橋の雪のセル（直線・坂・橋の端）に、同じセルを手前の隣のタイルの位置へずらして重ね、境のすぐ上の
画素が、真上の画素とも隣の床の画素とも CONTRAST 以上違い、その 2 つどうしは似ている列を数える。1 つのセルで MIN_COLUMNS 列以上なら失敗にする。
盛土: 盛土の建物（ami_embankment_building*。坂の脇も）の雪の絵の、タイルの左の角より外（セルの左の 1/4）に画素があれば失敗にする（左手前の鉄道ホームの上に灰色の点で出た）。
見ていない物: 夏の絵、カーブ・分岐・行き止まり・斜め、版の違う床の並び、線路など道路のほかの高架。
"""
import functools
import os
import re
import sys

import numpy as np
from PIL import Image

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))  # check_lib
from check_lib import CELL, SCALE, SRC, TRANSPARENT, cell_of, read_dats  # noqa: E402
from landmark_names import drawn_name  # noqa: E402  名所の建物は群の語を付けた名前（#1823）

DECK = re.compile(r"ami_road_[a-z]+_(elev_(single|back|center|front)|bridge)$")
KEY = re.compile(r"(?:back)?(?:image|imageup2?|ramp2?|start2?)\[(ns|ew|[nsew]|12|3|6|9)\]\[1\]$")
AXIS = {"12": "ns", "3": "ns", "6": "ew", "9": "ew", "n": "ns", "s": "ns", "e": "ew", "w": "ew"}
EMBANKMENT = "ami_embankment_building"
CONTRAST = 25  # RGB の距離
MIN_COLUMNS = 12  # pak128 での列数。直す前は 17〜41 列（front の 1 段の坂などは 0）、直した後は 0 列


def _opaque(a):
    return (a[..., 3] > 0) & ~np.all(a[..., :3] == TRANSPARENT, axis=2)


def dotted_columns(cell, axis):
    """cell（RGBA）の手前の隣に同じセルを並べたとき、境の上に点が残る列の数。axis は道の向き（ns は東、ew は南の隣）"""
    n = cell.shape[0]
    dy, w = n // 8, n // 4
    near = np.zeros_like(cell)
    if axis == "ew":
        near[dy:, :-w] = cell[:-dy, w:]
    else:
        near[dy:, w:] = cell[:-dy, :-w]
    op, op_n, rgb, rgb_n = _opaque(cell), _opaque(near), cell[..., :3].astype(float), near[..., :3].astype(float)

    def far(a, b):
        return np.sqrt(((a - b) ** 2).sum()) > CONTRAST

    count = 0
    for x in np.nonzero((op & op_n).any(axis=0))[0]:
        y = int(np.argmax(op_n[:, x])) - 1
        if y < SCALE or not (op[y, x] and op[y - SCALE, x]):
            continue
        up, here, down = rgb[y - SCALE, x], rgb[y, x], rgb_n[y + 1, x]
        count += bool(far(here, up) and far(here, down) and not far(up, down))
    return count


def main(src):
    if not os.path.isdir(src):
        raise SystemExit(f"dat のフォルダが無い: {src}")
    skip = bool(os.environ.get("CHECK_SKIP_MISSING"))
    errors, decks, corners, most = [], 0, 0, 0

    @functools.lru_cache(maxsize=4)
    def sheet(name):
        with Image.open(os.path.join(src, name + ".png")) as im:
            return np.asarray(im.convert("RGBA"))

    def load(name, key, value):
        ref = cell_of(value)
        if not ref:
            return None
        if not os.path.isfile(os.path.join(src, ref[0] + ".png")):
            if not skip:
                errors.append(f"{name} {key}: シートが無い {ref[0]}")
            return None
        return sheet(ref[0])[ref[1] * CELL:(ref[1] + 1) * CELL, ref[2] * CELL:(ref[2] + 1) * CELL]

    for o in read_dats(src):
        name = o["name"]
        for key, value in o["keys"].items():
            m = KEY.match(key)
            if m and DECK.match(name) and (len(m[1]) == 2 and m[1].isalpha() or key.startswith(("backramp", "backstart", "imageup"))):
                cell = load(name, key, value)
                if cell is None:
                    continue
                decks += 1
                n = dotted_columns(cell, AXIS.get(m[1], m[1]))
                most = max(most, n)
                if n >= MIN_COLUMNS * SCALE:
                    errors.append(f"{name} {key}: 手前に並べた床との境に点が {n} 列")
            elif drawn_name(name).startswith(EMBANKMENT) and key.startswith("backimage[") and key.endswith("[1]"):
                cell = load(name, key, value)
                if cell is None:
                    continue
                corners += 1
                n = int(_opaque(cell)[:, :CELL // 4].sum())
                if n:
                    errors.append(f"{name} {key}: タイルの左の角の外に画素が {n}")
    if not (decks and corners) and not skip:
        errors.append("見たセルが 0（dat の名前かキーを確かめる）")
    for e in errors:
        print("[deck_edge] " + e)
    print(f"[deck_edge] 床 {decks} セル（点の列はいちばん多くて {most}）と盛土の角 {corners} セルを見た。失敗 {len(errors)}")
    return 1 if errors else 0


def self_test():
    """作った絵で、縁の灰色の画素を数え、雪の色なら数えないことを確かめる"""
    n = 32 * SCALE
    for axis in ("ew", "ns"):
        cell = np.zeros((n, n, 4), np.uint8)
        for x in range(n // 4, 3 * n // 4):
            m = x if x < n // 2 else n - 1 - x
            top, bottom = n // 2 - (m - n // 4) // 2, n // 2 + (m - n // 4) // 2
            cell[top:bottom + 1, x] = (225, 225, 235, 255)  # 雪の菱形
            cell[bottom + 1:bottom + 1 + 2 * SCALE, x] = (150, 150, 150, 255)  # 床の側面
        assert dotted_columns(cell, axis) == 0
        dy, w = n // 8, n // 4
        shifted = np.zeros((n, n), bool)
        if axis == "ew":
            shifted[dy:, :-w] = cell[:-dy, w:, 3] > 0
        else:
            shifted[dy:, w:] = cell[:-dy, :-w, 3] > 0
        cols = np.nonzero((shifted & (cell[..., 3] > 0)).any(axis=0))[0]
        for x in cols[::2]:
            cell[int(np.argmax(shifted[:, x])) - 1, x, :3] = (174, 174, 180)
        assert dotted_columns(cell, axis) >= len(cols[::2]) // 2 > 0, (axis, dotted_columns(cell, axis))
    print("[deck_edge] self-test ok")
    return 0


if __name__ == "__main__":
    sys.exit(self_test() if "--self-test" in sys.argv[1:] else main(sys.argv[1] if len(sys.argv) > 1 else SRC))
