"""新交通の駅の橋（#1766）のシートを描く。6 車線の道路の中央の新交通の駅から、道路をまたいで歩道へ降りる屋根つきの橋。

2 つの物（どちらも停留所で、駅と 1 つの停留所になる）:
    橋  (ami_guideway_footbridge)        道路の升に置くバス停。道路を直角にまたぐ。車は下を通る。道路が広いときは升の数だけ並べる
    階段(ami_guideway_footbridge_stairs) 歩道の升に置く船の停留所（歩道は船の way）。橋の端から歩道へ降りる

屋根・柱・柵の形と色は高架駅（guideway_station.py）にそろえ、床の高さは駅のホームの床と同じ。屋根は駅より少し低い。
座標: 1 マス = 10、マスの中心が原点、z = 0 が地面。u = 道に直角、y = 道に沿う向き。道が南北の形で作り、東西は 90 度回す
（+u が北になる）。画面の手前の側の柵は、どちらの向きでも y の負の側。
階段のビット 3（停留所の「側」）: 0 は南・東へ降りる（道路は北・西の隣）、8 は北・西へ降りる。建てた直後は隣の橋の反対の側になる（本体 simtool.cc）。
橋の升も隣の橋の反対になるので、逆向きになるのは片側だけで、どちらの側かは橋を並べた数で変わる。回転の道具で 1 回直す。
シート（4 行）: 行 0 奥の絵・行 1 手前の絵・行 2 雪の奥の絵・行 3 雪の手前の絵。
    橋:   列 0 南北の道・1 東西の道、列 2 の行 0 アイコン・列 3 の行 0 カーソル
    階段: 列 0・1 がビット 3 = 0 の南北・東西、列 2・3 がビット 3 = 8 の南北・東西、列 4 アイコン・列 5 カーソル
タイルの中心はセルの (128, 159) で、dat の描画位置は -64,-64（ropeway.py と同じ）。地面の陰は奥の絵に置く。
"""
import numpy as np

import guideway_dims as G
import guideway_station as S
import ropeway
import ropeway_models as M
from sheetlib import core
from sheetlib.depot_model import SNOW, SNOW_LOW, box, ex_y, flat

STEP_H = 2.04                                   # 地面の 1 段（16px）
DECK = G.GROUND_STEPS * STEP_H + S.FLOOR        # 床の上面 = 高架駅のホームの床
SLAB = 0.34                                     # 床の厚み
W = 1.5                                         # 床の半幅
END = 5.0 + S.LAP                               # 橋の端（隣のマスへ少し重ねる）
FAR_RAIL, NEAR_RAIL = 1.15, 0.95                # 床からの手すりの高さ。手前は低くして中を見せる
ROOF_Z = DECK + 2.52                            # 屋根の下面（駅の屋根の下面より少し低い）
ROOF_T = 0.12
ROOF_W = W + 0.16
PILLAR_U, PILLAR = 4.76, 0.17                   # 橋脚の位置（升の端。車線の中に立てない）と半幅
LANDING = 0.9                                   # 階段の上の平らな所
RUN = 7.0                                       # 階段の長さ（下り口は升の中に収める）
FOOT_Z = 0.14
# 降りる側が手前（南・東）は蹴上げが見えないので段を細かくしすぎない。奥（北・西）へ降りる向きも 1 段が 2px 以上になる数
STEPS = {True: 12, False: 14}
ROOF_REACH = 0.42                               # 階段の屋根は上の側だけ（下の段は見せる）
SHADOW_ALPHA = 72                               # 地面の陰（黒の半透明）

STEEL, FRAME, FROST, PAVE, CONC, FASCIA = S.STEEL, S.FRAME, S.FROST, S.PAVE, S.CONC, S.FASCIA
ROOF, RIB, EDGE, EDGE_SNOW, DARK, LIT = S.ROOF, S.ROOF_RIB, S.ROOF_EDGE, S.ROOF_EDGE_SNOW, S.EDGE_SHADOW, S.LIT
RISER = flat("gfb_riser", (0.27, 0.275, 0.27), 0.9)
NOSE = flat("gfb_nose", (0.72, 0.72, 0.69), 0.8)


def _span(m, ew):
    """道路をまたぐ床・柵・屋根と、両端の橋脚"""
    def add(mat, x0, x1, y0, y1, z0, z1, tag="front"):
        m.add(tag, mat, box(x0, x1, y0, y1, z0, z1))

    under = DECK - 0.08
    add(FASCIA, -END, END, -W, W, DECK - SLAB, under)
    add(PAVE, -END, END, -W + 0.16, W - 0.16, under, DECK)
    for y in (-W, W):
        add(DARK, -END, END, y - 0.02, y + 0.02, DECK - SLAB, DECK - SLAB + 0.08)       # 桁の下の影の線
    add(CONC, -END, END, -W + 0.3, W - 0.3, DECK - SLAB - 0.18, DECK - SLAB)            # 中の桁
    for y, top, panel in ((W - 0.07, DECK + FAR_RAIL, True), (-W + 0.07, DECK + NEAR_RAIL, False)):
        add(FRAME, -END, END, y - 0.08, y + 0.08, top - S.RAIL_T, top)
        if panel:
            add(FROST, -END, END, y - 0.03, y + 0.03, DECK, top - S.RAIL_T)
        for i in range(8):
            u = -5 + (i + 0.5) * 1.25
            add(FRAME, u - 0.07, u + 0.07, y - 0.07, y + 0.07, DECK, top)
        if m.snow:
            add(SNOW, -END, END, y - 0.08, y + 0.08, top, top + S.CAP)
    if m.snow:                                                                          # 奥の柵の際に残る雪
        add(SNOW, -END, END, W - 0.42, W - 0.15, DECK, DECK + S.DRIFT_T)
    for side in (-1, 1):                                                                # 橋脚。画面の奥の端は車両の下の絵
        tag = "back" if side == (1 if ew else -1) else "front"
        for y in (-W + 0.3, W - 0.3):
            add(STEEL, side * PILLAR_U - PILLAR, side * PILLAR_U + PILLAR, y - PILLAR, y + PILLAR, 0, DECK - SLAB, tag)
        add(STEEL, side * PILLAR_U - 0.14, side * PILLAR_U + 0.14, -W + 0.1, W - 0.1, DECK - SLAB - 0.28, DECK - SLAB, tag)
    # 屋根
    top = ROOF_Z + ROOF_T
    add(ROOF, -END, END, -ROOF_W, ROOF_W, ROOF_Z, top)
    edge, lip = (EDGE_SNOW, 0.15) if m.snow else (EDGE, 0.1)
    if m.snow:
        add(SNOW, -END, END, -ROOF_W + lip, ROOF_W - lip, top, top + S.ROOF_SNOW)
    for y in (-ROOF_W, ROOF_W - lip):
        add(edge, -END, END, y, y + lip, ROOF_Z - 0.03, top + (S.ROOF_SNOW if m.snow else 0.02))
    if not m.snow:
        add(DARK, -END, END, -ROOF_W - 0.012, -ROOF_W + 0.07, ROOF_Z - 0.09, ROOF_Z - 0.03)
    for i in range(4 if m.snow else 8):                                                 # 屋根の板の継ぎ目
        u = -5 + (i + 0.5) * 10 / (4 if m.snow else 8)
        z = top + (S.ROOF_SNOW if m.snow else 0)
        add(SNOW_LOW if m.snow else RIB, u - 0.07, u + 0.07, -ROOF_W + lip, ROOF_W - lip, z, z + 0.012)
    for u, y in ((-4.8, W - 0.12), (0.0, W - 0.12), (4.8, W - 0.12), (-4.8, -W + 0.12), (4.8, -W + 0.12)):
        add(STEEL, u - 0.085, u + 0.085, y - 0.085, y + 0.085, DECK, ROOF_Z)
    for u in (-2.3, 2.3):                                                               # 屋根の下の灯（駅と同じ色。奥の側は屋根に隠れるので手前の軒下に下げる）
        add(LIT, u - 0.45, u + 0.45, -W - 0.02, -W + 0.16, ROOF_Z - 0.34, ROOF_Z - 0.09)


def _stairs(m, s, seen):
    """橋の端（u = -5s）から s の向きへ降りる階段"""
    def add(mat, a, b, y0, y1, z0, z1):
        m.add("front", mat, box(*sorted((a, b)), y0, y1, z0, z1))

    def sloped(mat, ua, za, ub, zb, y0, y1, depth):
        """(ua, za) から (ub, zb) への、上の縁がその線で厚み depth の板"""
        pts = [(ua, za - depth), (ub, zb - depth), (ub, zb), (ua, za)]
        m.add("front", mat, ex_y(pts if ub > ua else pts[::-1], y0, y1))

    u_road = -5 * s
    u_top = u_road + s * LANDING
    u_end = u_top + s * RUN
    add(FASCIA, u_road - s * S.LAP, u_top, -W, W, DECK - SLAB, DECK - 0.08)             # 上の平らな所
    add(PAVE, u_road - s * S.LAP, u_top, -W + 0.16, W - 0.16, DECK - 0.08, DECK)
    n = STEPS[seen]
    du, dz = RUN / n * s, (DECK - FOOT_Z) / n
    for i in range(n):
        a, b = u_top + du * i, u_top + du * (i + 1)
        z = DECK - dz * (i + 1)
        add(PAVE, a, b, -W + 0.18, W - 0.18, z - 0.3, z)
        add(RISER, a - 0.03 * s, a + 0.09 * s, -W + 0.18, W - 0.18, z, z + dz)
        add(NOSE, a, a + 0.16 * s, -W + 0.18, W - 0.18, z + dz - 0.04, z + dz + 0.012)
        if m.snow:                                                                      # 段の両端の雪
            for y in (-W + 0.18, W - 0.5):
                add(SNOW, a, b, y, y + 0.32, z, z + 0.05)
    for y in (-W + 0.09, W - 0.09):
        sloped(FASCIA, u_top, DECK + 0.02, u_end, FOOT_Z + 0.02, y - 0.1, y + 0.1, 0.55)
        sloped(DARK, u_top, DECK - 0.45, u_end, FOOT_Z - 0.45, y - 0.12, y + 0.12, 0.08)      # 側の桁の下の影の線（橋と同じ）
        h = FAR_RAIL if y > 0 else NEAR_RAIL
        sloped(FRAME, u_top, DECK + h, u_end, FOOT_Z + h, y - 0.08, y + 0.08, S.RAIL_T)
        add(FRAME, u_road, u_top, y - 0.08, y + 0.08, DECK + h - S.RAIL_T, DECK + h)
        if m.snow:
            sloped(SNOW, u_top, DECK + h + S.CAP, u_end, FOOT_Z + h + S.CAP, y - 0.08, y + 0.08, S.CAP)
            add(SNOW, u_road, u_top, y - 0.08, y + 0.08, DECK + h, DECK + h + S.CAP)
        for k in range(6):
            f = (k + 0.5) / 6 if k < 5 else 0.99
            u, z = u_top + s * RUN * f, DECK + (FOOT_Z - DECK) * f
            add(STEEL, u - 0.07, u + 0.07, y - 0.07, y + 0.07, z, z + h - S.RAIL_T)
    mid = u_top + s * RUN * 0.45                                                        # 中ほどの脚
    add(STEEL, mid - 0.18, mid + 0.18, -0.22, 0.22, 0, DECK + (FOOT_Z - DECK) * 0.45 - 0.45)
    for u in (u_road + s * 0.25,):                                                      # 上の端の脚
        for y in (-W + 0.3, W - 0.3):
            add(STEEL, u - PILLAR, u + PILLAR, y - PILLAR, y + PILLAR, 0, DECK - SLAB)
    # 屋根: 上の平らな所と、階段の上の側だけ
    u_roof = u_top + s * RUN * ROOF_REACH
    z_roof = ROOF_Z - (DECK - FOOT_Z) * ROOF_REACH
    edge, lip = (EDGE_SNOW, 0.15) if m.snow else (EDGE, 0.1)
    add(ROOF, u_road - s * S.LAP, u_top, -ROOF_W, ROOF_W, ROOF_Z, ROOF_Z + ROOF_T)
    sloped(ROOF, u_top, ROOF_Z + ROOF_T, u_roof, z_roof + ROOF_T, -ROOF_W, ROOF_W, ROOF_T)
    for y in (-ROOF_W, ROOF_W - lip):
        lift = ROOF_T + (S.ROOF_SNOW if m.snow else 0.02)
        add(edge, u_road, u_top, y, y + lip, ROOF_Z - 0.03, ROOF_Z + lift)
        sloped(edge, u_top, ROOF_Z + lift, u_roof, z_roof + lift, y, y + lip, lift + 0.03)
    add(edge, u_roof - 0.07, u_roof + 0.07, -ROOF_W, ROOF_W, z_roof - 0.03, z_roof + ROOF_T + 0.02)
    if m.snow:
        top = ROOF_T + S.ROOF_SNOW
        add(SNOW, u_road, u_top, -ROOF_W + lip, ROOF_W - lip, ROOF_Z + ROOF_T, ROOF_Z + top)
        sloped(SNOW, u_top, ROOF_Z + top, u_roof, z_roof + top, -ROOF_W + lip, ROOF_W - lip, S.ROOF_SNOW)
    top = ROOF_T + (S.ROOF_SNOW if m.snow else 0)                                       # 屋根の板の継ぎ目（橋と同じ間隔）
    for i in range(1, 4):
        u = u_top + s * RUN * ROOF_REACH * i / 4
        z = ROOF_Z - (DECK - FOOT_Z) * ROOF_REACH * i / 4 + top
        add(SNOW_LOW if m.snow else RIB, u - 0.06, u + 0.06, -ROOF_W + lip, ROOF_W - lip, z, z + 0.02)
    add(SNOW_LOW if m.snow else RIB, u_top - s * 0.45 - 0.06, u_top - s * 0.45 + 0.06, -ROOF_W + lip, ROOF_W - lip,
        ROOF_Z + top, ROOF_Z + top + 0.012)
    for u in (u_road + s * 0.2, u_roof - s * 0.15):
        f = max(0.0, (u - u_top) * s / RUN)
        for y in (-W + 0.12, W - 0.12):
            add(STEEL, u - 0.085, u + 0.085, y - 0.085, y + 0.085, DECK + (FOOT_Z - DECK) * f, ROOF_Z + (z_roof - ROOF_Z) * f / ROOF_REACH)
    add(LIT, *sorted((u_road + s * 0.3, u_road + s * 0.85)), -W - 0.02, -W + 0.16, ROOF_Z - 0.34, ROOF_Z - 0.09)


def _shadow(im, ew, u0, u1):
    """地面の陰: 床の真下の四角（u0〜u1・|y| ≦ W）を、絵の無い画素に置く"""
    n = core.CELL
    yy, xx = np.mgrid[0:n, 0:n] + 0.5
    a, b = (xx - n / 2) / ropeway.KX, (yy - ropeway.CY) / ropeway.KY
    x, y = (a + b) / 2, (a - b) / 2
    u, along = (y, -x) if ew else (x, y)
    on = (u >= u0) & (u < u1) & (np.abs(along) <= W) & (im[..., 3] == 0)
    im[on] = (0, 0, 0, SHADOW_ALPHA)


def _render(name, variants):
    """variants = [(部品を作る関数(snow), 東西か, 陰の u の範囲)]。戻り値は {(行, 列): 絵}"""
    cells = {}
    with ropeway.Stage(name) as st:
        for snow in (False, True):
            jobs, where = [], []
            for col, (build, ew, _) in enumerate(variants):
                m = M.Parts(snow)
                build(m)
                for row, tag in enumerate(("back", "front")):
                    jobs.append((m, 90 * ew, lambda t, tag=tag: t == tag))
                    where.append((2 * snow + row, col))
            cells.update(zip(where, st.render(jobs)))
    for (row, col), im in cells.items():
        im[..., :3] = ropeway._even_colours(im[..., :3], row >= 2)
        if row % 2 == 0:
            _shadow(im, variants[col][1], *variants[col][2])
    return cells


def _write(name, cells, columns):
    """列の後ろに、アイコン（空）とカーソル（列 0 の奥と手前を重ねた夏の絵）を足して書く"""
    whole = cells[0, 0].copy()
    front = cells[1, 0]
    whole[front[..., 3] > 0] = front[front[..., 3] > 0]
    cells[0, columns + 1] = whole
    ropeway.write(name, 4, columns + 2, cells)


def _check():
    if core.SCALE != 1:
        raise SystemExit("[guideway_footbridge] pak128 の大きさだけを描く（256 は後の段）")


def deck_sheet(name):
    _check()
    variants = [(lambda m, ew=ew: _span(m, ew), ew, (-5.0, 5.0)) for ew in (False, True)]
    _write(name, _render(name, variants), 2)


def stairs_sheet(name):
    _check()
    variants = []
    for face in (0, 8):
        for ew in (False, True):
            s = (1 if face == 0 else -1) * (-1 if ew else 1)    # 回す前の座標での降りる向き
            span = tuple(sorted((-5.0 * s, -5.0 * s + s * (LANDING + RUN))))
            variants.append((lambda m, s=s, seen=face == 0: _stairs(m, s, seen), ew, span))
    _write(name, _render(name, variants), 4)
