"""片側の壁の版の分岐・十字に、角の壁が細い明るい縦線で立っていないかの検査（#1297）。check.sh が呼ぶ。Pillow と numpy を使う。

    python -X utf8 checks/check_wall_corner.py [src のディレクトリ]
    python -X utf8 checks/check_wall_corner.py --self-test

画面で縦向きの角の壁（北と東・南と西をつなぐ経路の側壁）は真横から見え、上の面だけが 1×16px の明るい線になる。
back・front の版と、その架線つき（ami_wall_rail_*。近い斜め用の twin_catenary も）では描かない（sheetlib の drop_corner_walls。描き分けの wall_corners_drop）。
数え方: 分岐・十字のセル（JUNCTIONS）で、左右が透明で幅が 1px（pak128 の画素）以下の、明るさ BRIGHT 以上の画素が縦に MIN_ROWS 以上続く列を失敗にする。
架線の柱・線は暗いので当たらない。両側の壁の版（single）は角の壁を残すので見ない。斜め・カーブのセルも、隣の斜めの壁とつながる線なので見ない。
"""
import glob
import os
import re
import sys

import numpy as np
from PIL import Image

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))  # check_lib
from check_lib import CELL, SCALE, SRC, TRANSPARENT  # noqa: E402

SHEET = re.compile(r"ami_wall_rail_(old_)?((back|front)(_catenary)?|twin_catenary_(back|front))$")
# 分岐・十字のセル（行 4 つの組の中の行 → 列）。行 0 は Y字、行 1 は三方分岐、行 2・3 の 10〜14 は分岐の絵、行 3 の 5〜9 は T字・十字
JUNCTIONS = {0: range(10, 14), 1: range(10, 14), 2: range(10, 15), 3: range(5, 15)}
SHEETS = 12  # 新・旧の描画位置 × back・front × 壁だけ・架線つき・近い斜め用の架線つき
BRIGHT = 130  # 明るさ（RGB の平均）。壁の上の面は 190 前後、架線の部品は 110 以下
MIN_ROWS = 8  # pak128 での行数。直す前の線は 16


def corner_lines(cell):
    """cell: セルの RGB(A) の配列。細い明るい縦線の [(列, 上の行, 行数)]"""
    rgb = cell[..., :3].astype(int)
    opaque = ~np.all(rgb == TRANSPARENT, axis=2)
    if cell.shape[2] == 4:
        opaque &= cell[..., 3] > 0
    bright = opaque & (rgb.mean(axis=2) >= BRIGHT)
    padded = np.pad(opaque, ((0, 0), (SCALE + 1, SCALE + 1)))
    width = cell.shape[1]
    thin = np.zeros_like(opaque)
    for w in range(1, SCALE + 1):  # 幅 w の並びの左端: 左隣と w 先が透明で、間が全部不透明
        run = ~padded[:, SCALE:SCALE + width] & ~padded[:, SCALE + 1 + w:SCALE + 1 + w + width]
        for k in range(w):
            run &= padded[:, SCALE + 1 + k:SCALE + 1 + k + width]
        thin |= run
    hit, out = thin & bright, []
    for x in np.nonzero(hit.sum(axis=0) >= MIN_ROWS * SCALE)[0]:
        rows = np.flatnonzero(hit[:, x])
        for part in np.split(rows, np.nonzero(np.diff(rows) > 1)[0] + 1):
            if len(part) >= MIN_ROWS * SCALE:
                out.append((int(x), int(part[0]), len(part)))
    return out


def main(src):
    if not os.path.isdir(src):
        raise SystemExit(f"シートのフォルダが無い: {src}")
    paths = [p for p in sorted(glob.glob(os.path.join(src, "ami_wall_rail_*.png"))) if SHEET.match(os.path.basename(p)[:-4])]
    errors = []
    if len(paths) != SHEETS and not os.environ.get("CHECK_SKIP_MISSING"):
        errors.append(f"見るシートが {len(paths)} 枚（{SHEETS} 枚のはず）")
    for p in paths:
        with Image.open(p) as im:
            a = np.asarray(im.convert("RGBA"))
        for r in range(a.shape[0] // CELL):
            for c in JUNCTIONS[r % 4]:
                for x, y, n in corner_lines(a[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL]):
                    errors.append(f"{os.path.basename(p)} のセル {r}.{c}: 列 {x}・行 {y} から {n} 行の細い明るい縦線")
    for e in errors:
        print("[wall_corner] " + e)
    print(f"[wall_corner] {len(paths)} 枚を見た。失敗 {len(errors)}")
    return 1 if errors else 0


def self_test():
    """作った絵で、細い明るい縦線だけを数えることを確かめる"""
    def cell(w, grey, rows):
        a = np.zeros((CELL, CELL, 4), np.uint8)
        a[..., :3] = TRANSPARENT
        a[10:10 + rows, 5:5 + w] = (grey, grey, grey, 255)
        return a
    rows = 16 * SCALE
    assert corner_lines(cell(SCALE, 190, rows)) == [(5, 10, rows)]
    assert corner_lines(cell(1, 190, rows)) == [(5, 10, rows)]
    assert corner_lines(cell(SCALE + 1, 190, rows)) == []  # 太い物（壁の面）
    assert corner_lines(cell(SCALE, 100, rows)) == []  # 暗い線（架線）
    assert corner_lines(cell(SCALE, 190, MIN_ROWS * SCALE - 1)) == []  # 短い物
    edge = cell(SCALE, 190, rows)
    assert corner_lines(np.roll(edge, -5, axis=1)) == [(0, 10, rows)]  # セルの左の端
    print("[wall_corner] self-test ok")
    return 0


if __name__ == "__main__":
    sys.exit(self_test() if "--self-test" in sys.argv[1:] else main(sys.argv[1] if len(sys.argv) > 1 else SRC))
