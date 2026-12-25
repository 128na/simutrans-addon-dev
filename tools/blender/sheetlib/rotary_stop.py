"""駅前ロータリーの停留所（AMI #1181。building の type=stop・waytype=road）の停車枠のシート。名前が rotary_stop で始まるものだけを出す。

絵は白線の枠だけで、路面は塗らない（下の道路の路面と線がそのまま見える。どの道路に建てても路面は変わらない）。曲がりは絵を持たない（dat が空の絵を指す）。
列 = 0 アイコン（仮の絵。icons.py が書く）・1 カーソル・2 南北の直線・3 東西の直線。雪の絵は持たない（除雪した想定で夏と同じ）。
線は、周りの車線の線と同じ太さ（road_parts の LINE_W）の一色の灰色（ROTARY_STOP_LINE）で引く。白の太い線は車線の線より目立った（#1351）。"""
from . import marking as _m
from . import sheetlib as _s
from .cells import ROAD_CY, make_sheet, render_cell
from .core import clear_models, material, set_anchor
from .road_parts import LINE_W

# 枠の寸法（1 単位 ≈ 1 m。2 車線の道路の中央 v=0 の両側に 1 つずつ）。u は道の向き、v は横
# 外の線は道路の外側線（内の縁 v=3.3）から離す。近いと 1px の点の列になる（#1248）
ROTARY_STOP_BUS = dict(u=((-4.55, 4.55),), v0=0.75, v1=2.6)                         # バス（1 タイル 1 台）
ROTARY_STOP_TAXI = dict(u=((-4.5, -0.45), (0.45, 4.5)), v0=0.85, v1=2.55)           # タクシー（1 タイル 2 台）

# 線の材質（material の引数）。車線の線（約 0.72〜0.90 の白）より暗い灰色。自己発光は白線と同じ（#1351 で案 B）
ROTARY_STOP_LINE = ("rotary_stop_line", (0.58, 0.58, 0.60), 0.6, 0.0, 0.35)


def _frames(plan, box):
    for s in (1, -1):
        v0, v1 = s * box["v0"], s * box["v1"]
        for u0, u1 in box["u"]:
            for a, b in (((u0, v0), (u1, v0)), ((u1, v0), (u1, v1)), ((u1, v1), (u0, v1)), ((u0, v1), (u0, v0))):
                plan.seg(a, b, LINE_W)


def rotary_stop_sheet(sheet, box, path, label="M"):
    set_anchor(ROAD_CY)  # 道路と同じ（dat のオフセット -64,-32）
    mat = material(*ROTARY_STOP_LINE)
    cells = {}
    for col, a in ((2, _m._DIRS["s"]), (3, _m._DIRS["w"])):
        clear_models()
        plan = _m._Plan()
        _frames(plan, box)
        plan.emit(a, mat)
        cells[(0, col)] = render_cell(f"{sheet}_0_{col}")
    cells[(0, 1)] = cells[(0, 2)]
    cells[(0, 0)] = _s.render_icon(sheet + "_icon", 0.5, shift=(-0.14, 0.2), label=label, style="tram")
    make_sheet(cells, 1, 4, path)
