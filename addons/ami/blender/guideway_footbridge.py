"""新交通の駅の橋（#1766）のシートを描く。6 車線の道路の中央の新交通の駅から、道路をまたいで歩道へ降りる屋根つきの橋。

2 つの物（どちらも停留所で、駅と 1 つの停留所になる）:
    橋  (ami_guideway_footbridge)        道路の升に置くバス停。道路を直角にまたぐ。車は下を通る。道路が広いときは升の数だけ並べる
    階段(ami_guideway_footbridge_stairs_right・_left) 歩道の升に置く船の停留所（歩道は船の way）。橋の端から道と平行に歩道へ降りる（右へ・左へ）

屋根・柱・柵の形と色は高架駅（guideway_station.py）にそろえ、床の高さは駅のホームの床と同じ。屋根は駅より少し低い。
座標: 1 マス = 10、マスの中心が原点、z = 0 が地面。u = 道に直角、y = 道に沿う向き。道が南北の形で作り、東西は 90 度回す
（+u が北になる）。画面の手前の側の柵は、どちらの向きでも y の負の側。
階段のビット 3（停留所の「側」）: 0 は道路が北・西の隣、8 は南・東の隣。建てた直後は隣の橋の反対の側になる（本体 simtool.cc）。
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
from sheetlib.depot_model import SNOW, SNOW_LOW, box, ex_x, flat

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
# 階段は道と平行に降りる。d = 道の側の辺からの奥行き、r = 橋を出た人の右の向き（左へ降りる物は左右を裏返す）。
# 橋の口から道の側の踊り場を後ろへ歩き、折り返して、踊り場の外側を降りる。歩道の外側の 6 割は人の通る幅として空ける
WD, FD = 1.8, 1.8                               # 踊り場（通路）と階段の奥行き
R_BACK, R_TURN, R_END = -4.8, -3.0, 4.85        # 折り返しの奥の端・階段の上の端・下り口
FOOT_Z = 0.14
STEPS = 14
ROOF_REACH = 0.34                               # 階段の屋根は上の側だけ（下の段は見せる）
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


def _stairs(m, s, hand, ew):
    """橋の端（u = -5s）の踊り場から折り返し、道と平行に降りる階段。s = 道から離れる向き、hand = 1 は右へ・-1 は左へ降りる"""
    near_u = -1 if ew else 1                                            # 画面の手前を向く面の u の向き（手前の y は常に負）
    ku, ky = s, -s * hand                                               # u = u_road + ku d、y = ky r
    u_road = -5 * s
    run = R_END - R_TURN
    d_out = WD + FD

    def U(d):
        return u_road + ku * d

    def add(mat, d0, d1, r0, r1, z0, z1):
        m.add("front", mat, box(*sorted((U(d0), U(d1))), *sorted((ky * r0, ky * r1)), z0, z1))

    def sloped(mat, ra, za, rb, zb, d0, d1, depth):
        """(ra, za) から (rb, zb) への、上の縁がその線で厚み depth の板"""
        pts = [(ky * ra, za - depth), (ky * rb, zb - depth), (ky * rb, zb), (ky * ra, za)]
        m.add("front", mat, ex_x(pts if ky * rb > ky * ra else pts[::-1], *sorted((U(d0), U(d1)))))

    def z_at(r):
        return DECK + (FOOT_Z - DECK) * (r - R_TURN) / run

    def rail(axis, at, a, b, out):
        """踊り場の柵。axis = "d" は奥行き at の辺（r が a〜b）、"r" は端 at（d が a〜b）。out = 外を向く向き（d か r の増減）"""
        facing = out * ku == near_u if axis == "d" else out * ky == -1
        top = DECK + (NEAR_RAIL if facing else FAR_RAIL)
        put = (lambda mat, t, p0, p1, z0, z1: add(mat, at - t, at + t, p0, p1, z0, z1)) if axis == "d" else \
            (lambda mat, t, p0, p1, z0, z1: add(mat, p0, p1, at - t, at + t, z0, z1))
        put(FRAME, 0.08, a, b, top - S.RAIL_T, top)
        if not facing:
            put(FROST, 0.03, a, b, DECK, top - S.RAIL_T)
        n = max(1, round((b - a) / 1.25))
        for i in range(n + 1):
            p = a + (b - a) * i / n
            put(FRAME, 0.07, p - 0.07, p + 0.07, DECK, top)
        if m.snow:
            put(SNOW, 0.08, a, b, top, top + S.CAP)

    # 踊り場と折り返し
    for d0, d1, r0, r1 in ((-S.LAP, WD, R_BACK, W), (WD, d_out, R_BACK, R_TURN)):
        add(FASCIA, d0, d1, r0, r1, DECK - SLAB, DECK - 0.08)
        add(PAVE, max(d0, 0.0) + (0.16 if d0 < 0 else 0), d1 - (0.16 if d1 == d_out else 0), r0 + 0.16, r1 - (0.16 if d1 == WD else 0), DECK - 0.08, DECK)
    add(PAVE, -S.LAP, 0.16, -W + 0.16, W - 0.16, DECK - 0.08, DECK)
    # 段
    dr, dz = run / STEPS, (DECK - FOOT_Z) / STEPS
    for i in range(STEPS):
        a, b = R_TURN + dr * i, R_TURN + dr * (i + 1)
        z = DECK - dz * (i + 1)
        add(PAVE, WD + 0.16, d_out - 0.16, a, b, z - 0.3, z)
        add(RISER, WD + 0.16, d_out - 0.16, a - 0.03, a + 0.09, z, z + dz)
        add(NOSE, WD + 0.16, d_out - 0.16, a, a + 0.16, z + dz - 0.04, z + dz + 0.012)
        if m.snow:                                                      # 段の両端の雪
            for d in (WD + 0.16, d_out - 0.46):
                add(SNOW, d, d + 0.3, a, b, z, z + 0.05)
    for d in (WD + 0.09, d_out - 0.09):
        facing = (1 if d > WD + FD / 2 else -1) * ku == near_u
        h = NEAR_RAIL if facing else FAR_RAIL
        sloped(FASCIA, R_TURN, DECK + 0.02, R_END, FOOT_Z + 0.02, d - 0.1, d + 0.1, 0.55)
        sloped(DARK, R_TURN, DECK - 0.45, R_END, FOOT_Z - 0.45, d - 0.12, d + 0.12, 0.08)     # 側の桁の下の影の線（橋と同じ）
        sloped(FRAME, R_TURN, DECK + h, R_END, FOOT_Z + h, d - 0.08, d + 0.08, S.RAIL_T)
        if m.snow:
            sloped(SNOW, R_TURN, DECK + h + S.CAP, R_END, FOOT_Z + h + S.CAP, d - 0.08, d + 0.08, S.CAP)
        for k in range(7):
            r = R_TURN + run * (k + 0.5) / 7 if k < 6 else R_END - 0.08
            add(STEEL, d - 0.07, d + 0.07, r - 0.07, r + 0.07, z_at(r), z_at(r) + h - S.RAIL_T)
    rail("d", 0.09, R_BACK, -W, -1)
    rail("r", W - 0.08, 0.09, WD - 0.09, 1)
    rail("d", WD - 0.09, R_TURN, W, 1)
    rail("r", R_BACK + 0.08, 0.09, d_out - 0.09, -1)
    rail("d", d_out - 0.09, R_BACK, R_TURN, 1)
    # 脚（下り口の側は地面に着くので要らない）
    for d, r in ((0.3, R_BACK + 0.3), (d_out - 0.3, R_BACK + 0.3), (0.3, W - 0.3), (0.3, -W)):
        add(STEEL, d - PILLAR, d + PILLAR, r - PILLAR, r + PILLAR, 0, DECK - SLAB)
    mid = R_TURN + run * 0.45
    add(STEEL, WD + FD / 2 - 0.18, WD + FD / 2 + 0.18, mid - 0.18, mid + 0.18, 0, z_at(mid) - 0.45)
    # 屋根: 踊り場と折り返し、階段の上の側
    r_roof = R_TURN + run * ROOF_REACH
    z_roof = ROOF_Z - (DECK - FOOT_Z) * ROOF_REACH
    edge, lip = (EDGE_SNOW, 0.15) if m.snow else (EDGE, 0.1)
    lift = ROOF_T + (S.ROOF_SNOW if m.snow else 0.02)
    over = 0.16
    flats = ((-S.LAP, WD + over, R_BACK - over, W + over), (WD + over, d_out + over, R_BACK - over, R_TURN))
    for d0, d1, r0, r1 in flats:
        add(ROOF, d0, d1, r0, r1, ROOF_Z, ROOF_Z + ROOF_T)
        if m.snow:
            add(SNOW, d0 + (lip if d0 > 0 else 0), d1 - (lip if d1 != WD + over else 0), r0 + lip, r1 - (lip if r1 > 0 else 0),
                ROOF_Z + ROOF_T, ROOF_Z + ROOF_T + S.ROOF_SNOW)
    sloped(ROOF, R_TURN, ROOF_Z + ROOF_T, r_roof, z_roof + ROOF_T, WD, d_out + over, ROOF_T)
    if m.snow:
        sloped(SNOW, R_TURN, ROOF_Z + ROOF_T + S.ROOF_SNOW, r_roof, z_roof + ROOF_T + S.ROOF_SNOW, WD + lip, d_out + over - lip, S.ROOF_SNOW)
    z0, z1 = ROOF_Z - 0.03, ROOF_Z + lift
    add(edge, -S.LAP, WD + over, W + over - lip, W + over, z0, z1)              # 橋の先の端
    add(edge, -S.LAP, d_out + over, R_BACK - over, R_BACK - over + lip, z0, z1)  # 折り返しの端
    add(edge, 0.0, lip, R_BACK - over, -W, z0, z1)                              # 道の側
    add(edge, d_out + over - lip, d_out + over, R_BACK - over, R_TURN, z0, z1)
    add(edge, WD + over - lip, WD + over, R_TURN, W + over, z0, z1)
    sloped(edge, R_TURN, ROOF_Z + lift, r_roof, z_roof + lift, d_out + over - lip, d_out + over, lift + 0.03)
    sloped(edge, R_TURN, ROOF_Z + lift, r_roof, z_roof + lift, WD, WD + lip, lift + 0.03)
    add(edge, WD, d_out + over, r_roof - 0.07, r_roof + 0.07, z_roof - 0.03, z_roof + ROOF_T + 0.02)
    rib, zt = (SNOW_LOW if m.snow else RIB), ROOF_Z + ROOF_T + (S.ROOF_SNOW if m.snow else 0)    # 屋根の板の継ぎ目
    for i in range(1, 6):
        r = R_BACK + (W - R_BACK) * i / 6
        add(rib, 0.0, WD + over - lip, r - 0.06, r + 0.06, zt, zt + 0.012)
    for i in range(1, 3):
        r = R_TURN + run * ROOF_REACH * i / 3
        z = zt - (DECK - FOOT_Z) * ROOF_REACH * i / 3
        add(rib, WD + over, d_out + over - lip, r - 0.06, r + 0.06, z, z + 0.02)
    # 屋根の柱
    for d, r in ((0.12, R_BACK + 0.1), (d_out - 0.12, R_BACK + 0.1), (0.12, -W), (0.12, W - 0.12), (WD - 0.12, W - 0.12), (WD - 0.12, -0.9)):
        add(STEEL, d - 0.085, d + 0.085, r - 0.085, r + 0.085, DECK, ROOF_Z)
    for d in (WD + 0.12, d_out - 0.12):
        r = r_roof - 0.15
        add(STEEL, d - 0.085, d + 0.085, r - 0.085, r + 0.085, z_at(r), ROOF_Z - (DECK - z_at(r)))
    # 灯は手前の軒下（駅と同じ色）
    d = WD + 0.05 if ku == near_u else 0.07
    add(LIT, d - 0.09, d + 0.09, -2.9, -2.1, ROOF_Z - 0.34, ROOF_Z - 0.09)
    add(LIT, d - 0.09, d + 0.09, 0.0, 0.8, ROOF_Z - 0.34, ROOF_Z - 0.09)


def _shadow(im, ew, rects):
    """地面の陰: 床の真下の四角（u0, u1, y0, y1）を、絵の無い画素に置く"""
    n = core.CELL
    yy, xx = np.mgrid[0:n, 0:n] + 0.5
    a, b = (xx - n / 2) / ropeway.KX, (yy - ropeway.CY) / ropeway.KY
    x, y = (a + b) / 2, (a - b) / 2
    u, along = (y, -x) if ew else (x, y)
    on = np.zeros(u.shape, bool)
    for u0, u1, y0, y1 in rects:
        on |= (u >= u0) & (u < u1) & (along >= y0) & (along <= y1)
    im[on & (im[..., 3] == 0)] = (0, 0, 0, SHADOW_ALPHA)


def _render(name, variants):
    """variants = [(部品を作る関数(snow), 東西か, 陰の四角の並び)]。戻り値は {(行, 列): 絵}"""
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
            _shadow(im, variants[col][1], variants[col][2])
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
    variants = [(lambda m, ew=ew: _span(m, ew), ew, ((-5.0, 5.0, -W, W),)) for ew in (False, True)]
    _write(name, _render(name, variants), 2)


def stairs_sheet(name, hand):
    """hand = 1 は橋を出て右へ、-1 は左へ降りる物"""
    _check()
    variants = []
    for face in (0, 8):
        for ew in (False, True):
            s = (1 if face == 0 else -1) * (-1 if ew else 1)    # 回す前の座標での道から離れる向き
            rects = []
            for d0, d1, r0, r1 in ((0.0, WD, R_BACK, W), (WD, WD + FD, R_BACK, R_END)):
                rects.append((*sorted((-5.0 * s + s * d0, -5.0 * s + s * d1)), *sorted((-s * hand * r0, -s * hand * r1))))
            variants.append((lambda m, s=s, ew=ew: _stairs(m, s, hand, ew), ew, rects))
    _write(name, _render(name, variants), 4)
