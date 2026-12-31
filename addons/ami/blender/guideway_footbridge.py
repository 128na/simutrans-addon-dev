"""新交通の駅の橋（#1766）のシートを描く。6 車線の道路の中央の新交通の駅から、道路をまたいで歩道へ降りる屋根つきの橋。

2 つの物（どちらも停留所で、駅と 1 つの停留所になる）:
    橋  (ami_guideway_footbridge)        道路の升に置くバス停。道路を直角にまたぐ。車は下を通る。道路が広いときは升の数だけ並べる。升の片側に寄せる（#1794）
    階段(ami_guideway_footbridge_stairs_right・_left) 歩道の升に置く船の停留所（歩道は船の way）。橋の端から道と平行に歩道へ降りる（右へ・左へ）

屋根・柱・柵の形と色は高架駅（guideway_station.py）にそろえ、床の高さは駅のホームの床と同じ。屋根は駅より少し低い。
座標: 1 マス = 10、マスの中心が原点、z = 0 が地面。u = 道に直角、y = 道に沿う向き。道が南北の形で作り、東西は 90 度回す
（+u が北になる）。画面の手前の側の柵は、どちらの向きでも y の負の側。
階段のビット 3（停留所の「側」）: 右の階段は 0 は道路が北・西の隣、8 は南・東の隣で、左の階段は逆。建てた直後は隣の橋の反対の側になる（本体 simtool.cc）。
橋の「側」も隣の反対になるので、橋を横に 2 升並べると寄る向きが交互になる。回転の道具でそろえる。
シート（4 行）: 行 0 奥の絵・行 1 手前の絵・行 2 雪の奥の絵・行 3 雪の手前の絵。
    橋も階段も: 列 0・1 がビット 3 = 0 の南北・東西、列 2・3 がビット 3 = 8 の南北・東西、列 4 アイコン・列 5 カーソル
タイルの中心はセルの (128, 159) で、dat の描画位置は -64,-64（ropeway.py と同じ）。地面の陰は奥の絵に置く。
"""
import numpy as np

import guideway_dims as G
import guideway_station as S
import ropeway
import ropeway_models as M
from sheetlib import core
from sheetlib.depot_model import ROOF_SNOW, SNOW, box, ex_x, flat

STEP_H = 2.04                                   # 地面の 1 段（16px）
DECK = G.GROUND_STEPS * STEP_H + S.FLOOR        # 床の上面 = 高架駅のホームの床
SLAB = 0.34                                     # 床の厚み
W = 1.5                                         # 床の半幅
END = 5.0 + S.LAP                               # 橋の端（隣のマスへ少し重ねる）
FAR_RAIL, NEAR_RAIL = 1.15, 0.95                # 床からの手すりの高さ。手前は低くして中を見せる
ROOF_Z = DECK + 2.52                            # 屋根の下面（駅の屋根の下面より少し低い）
ROOF_T = 0.12
ROOF_W = W + 0.16
PILLAR = 0.17                                   # 階段の脚の半幅。橋には脚を描かない（車線の上に立つので。#1766）
# 橋は升の中央でなく、道に沿う向きの片側（停留所の「側」= ビット 3）に寄せて渡る（在来線の跨線橋つきホームと同じ）。
# 階段は道と平行に降りる。d = 道の側の辺からの奥行き、r = 階段を降りる向き（正が下り口の側）。橋の端の踊り場で
# 90 度曲がれば、戻らずにそのまま降りる。橋は踊り場の側（r の負の側）へ寄っている。歩道の外側の約 7 割は空く
SHIFT = 3.2                                     # 橋の中心を升の中央から寄せる量
WD = 2.2                                        # 踊り場と階段の奥行き
IN = 0.8                                        # 階段を道の側の辺から歩道の内へ寄せる量（足元が車道の縁に乗らない）
ROAD = -S.LAP - IN                              # 踊り場の道の側の端（橋の端へ少し重ねる）。d の値
R_END = 4.85                                    # 下り口
FOOT_Z = 0.14
STEPS = 14
ROOF_REACH = 0.34                               # 階段の屋根は上の側だけ（下の段は見せる）
SHADOW_ALPHA = 60                               # 地面の陰（黒の半透明）。濃いと、暗い車道の上で四角い塊に見える（#1805）
SHADOW_SOFT = 0.9                               # 陰の縁のぼかしの半幅

STEEL, FRAME, FROST, PAVE, CONC, FASCIA = S.STEEL, S.FRAME, S.FROST, S.PAVE, S.CONC, S.FASCIA
ROOF, RIB, EDGE, EDGE_SNOW, DARK, LIT = S.ROOF, S.ROOF_RIB, S.ROOF_EDGE, S.ROOF_EDGE_SNOW, S.EDGE_SHADOW, S.LIT
RISER = flat("gfb_riser", (0.27, 0.275, 0.27), 0.9)
SNOW_RIB = 0.11                                 # 雪の屋根の継ぎ目の筋の半幅（夏の幅のままだと、明るい雪に混ざって消える）
NOSE = flat("gfb_nose", (0.72, 0.72, 0.69), 0.8)


def _roof_tag(mat):
    """屋根の軒の縁は奥の絵にも置く（手前の絵が上に重なるので見た目は同じ）。本体は建物の高さを奥の絵だけから数えるので、
    無いと 0 段になって、高架の線路や橋を橋の中に通せる（building_desc.cc の get_drawn_height。3 段 = 上端 y16）"""
    return "roof" if mat in (EDGE, EDGE_SNOW) else "front"


def _span(m, o):
    """道路をまたぐ床・柵・屋根。橋脚は描かない（駅と階段の脚が支える見た目）。o = 道に沿う向きに寄せる量"""
    def add(mat, x0, x1, y0, y1, z0, z1):
        m.add(_roof_tag(mat), mat, box(x0, x1, y0 + o, y1 + o, z0, z1))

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
    # 屋根
    top = ROOF_Z + ROOF_T
    add(ROOF, -END, END, -ROOF_W, ROOF_W, ROOF_Z, top)
    edge, lip = (EDGE_SNOW, 0.15) if m.snow else (EDGE, 0.1)
    if m.snow:
        add(ROOF_SNOW[0], -END, END, -ROOF_W + lip, ROOF_W - lip, top, top + S.ROOF_SNOW)
    for y in (-ROOF_W, ROOF_W - lip):
        add(edge, -END, END, y, y + lip, ROOF_Z - 0.03, top + (S.ROOF_SNOW if m.snow else 0.02))
    if not m.snow:
        add(DARK, -END, END, -ROOF_W - 0.012, -ROOF_W + 0.07, ROOF_Z - 0.09, ROOF_Z - 0.03)
    for i in range(4 if m.snow else 8):                                                 # 屋根の板の継ぎ目
        u = -5 + (i + 0.5) * 10 / (4 if m.snow else 8)
        z = top + (S.ROOF_SNOW if m.snow else 0)
        w = SNOW_RIB if m.snow else 0.07
        add(ROOF_SNOW[1] if m.snow else RIB, u - w, u + w, -ROOF_W + lip, ROOF_W - lip, z, z + 0.012)
    for u, y in ((-4.8, W - 0.12), (0.0, W - 0.12), (4.8, W - 0.12), (-4.8, -W + 0.12), (4.8, -W + 0.12)):
        add(STEEL, u - 0.085, u + 0.085, y - 0.085, y + 0.085, DECK, ROOF_Z)
    for u in (-2.3, 2.3):                                                               # 屋根の下の灯（駅と同じ色。奥の側は屋根に隠れるので手前の軒下に下げる）
        add(LIT, u - 0.45, u + 0.45, -W - 0.02, -W + 0.16, ROOF_Z - 0.34, ROOF_Z - 0.09)


def _stairs(m, s, hand, ew):
    """橋の端（u = -5s）の踊り場で道に沿う向きへ曲がり、そのまま降りる階段。s = 道から離れる向き、
    hand = 1 は橋を出て右へ・-1 は左へ降りる"""
    near_u = -1 if ew else 1                                            # 画面の手前を向く面の u の向き（手前の y は常に負）
    ku, ky = s, -s * hand                                               # u = u_road + ku d、y = ky r
    u_road = -5 * s
    r0, r1 = -SHIFT - W, -SHIFT + W                                     # 踊り場 = 橋の端の幅
    run = R_END - r1

    def U(d):
        return u_road + ku * (d + IN)

    def add(mat, d0, d1, ra, rb, z0, z1):
        m.add(_roof_tag(mat), mat, box(*sorted((U(d0), U(d1))), *sorted((ky * ra, ky * rb)), z0, z1))

    def sloped(mat, ra, za, rb, zb, d0, d1, depth):
        """(ra, za) から (rb, zb) への、上の縁がその線で厚み depth の板"""
        pts = [(ky * ra, za - depth), (ky * rb, zb - depth), (ky * rb, zb), (ky * ra, za)]
        m.add(_roof_tag(mat), mat, ex_x(pts if ky * rb > ky * ra else pts[::-1], *sorted((U(d0), U(d1)))))

    def z_at(r):
        return DECK + (FOOT_Z - DECK) * (r - r1) / run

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

    # 踊り場
    add(FASCIA, ROAD, WD, r0, r1, DECK - SLAB, DECK - 0.08)
    add(PAVE, ROAD, WD - 0.16, r0 + 0.16, r1, DECK - 0.08, DECK)
    # 段
    dr, dz = run / STEPS, (DECK - FOOT_Z) / STEPS
    for i in range(STEPS):
        a, b = r1 + dr * i, r1 + dr * (i + 1)
        z = DECK - dz * (i + 1)
        add(PAVE, 0.16, WD - 0.16, a, b, z - 0.3, z)
        add(RISER, 0.16, WD - 0.16, a - 0.03, a + 0.09, z, z + dz)
        add(NOSE, 0.16, WD - 0.16, a, a + 0.16, z + dz - 0.04, z + dz + 0.012)
        if m.snow:                                                      # 段の両端の雪
            for d in (0.16, WD - 0.46):
                add(SNOW, d, d + 0.3, a, b, z, z + 0.05)
    for d in (0.09, WD - 0.09):
        facing = (1 if d > WD / 2 else -1) * ku == near_u
        h = NEAR_RAIL if facing else FAR_RAIL
        sloped(FASCIA, r1, DECK + 0.02, R_END, FOOT_Z + 0.02, d - 0.1, d + 0.1, 0.55)
        sloped(DARK, r1, DECK - 0.45, R_END, FOOT_Z - 0.45, d - 0.12, d + 0.12, 0.08)         # 側の桁の下の影の線（橋と同じ）
        sloped(FRAME, r1, DECK + h, R_END, FOOT_Z + h, d - 0.08, d + 0.08, S.RAIL_T)
        if m.snow:
            sloped(SNOW, r1, DECK + h + S.CAP, R_END, FOOT_Z + h + S.CAP, d - 0.08, d + 0.08, S.CAP)
        for k in range(6):
            r = r1 + run * (k + 0.5) / 6 if k < 5 else R_END - 0.08
            add(STEEL, d - 0.07, d + 0.07, r - 0.07, r + 0.07, z_at(r), z_at(r) + h - S.RAIL_T)
    rail("r", r0 + 0.08, 0.09 - IN, WD - 0.09, -1)
    rail("r", r1 - 0.08, 0.09 - IN, 0.09, 1)
    rail("d", WD - 0.09, r0, r1, 1)
    # 脚（下り口の側は地面に着くので要らない）
    for d, r in ((0.3, r0 + 0.3), (WD - 0.3, r0 + 0.3), (0.3, r1 - 0.3), (WD - 0.3, r1 - 0.3)):
        add(STEEL, d - PILLAR, d + PILLAR, r - PILLAR, r + PILLAR, 0, DECK - SLAB)
    mid = r1 + run * 0.45
    add(STEEL, WD / 2 - 0.18, WD / 2 + 0.18, mid - 0.18, mid + 0.18, 0, z_at(mid) - 0.45)
    # 屋根: 踊り場と、階段の上の側
    r_roof = r1 + run * ROOF_REACH
    z_roof = ROOF_Z - (DECK - FOOT_Z) * ROOF_REACH
    edge, lip = (EDGE_SNOW, 0.15) if m.snow else (EDGE, 0.1)
    lift = ROOF_T + (S.ROOF_SNOW if m.snow else 0.02)
    over = 0.16
    add(ROOF, ROAD, WD + over, r0 - over, r1, ROOF_Z, ROOF_Z + ROOF_T)
    if m.snow:
        add(ROOF_SNOW[0], ROAD, WD + over - lip, r0 - over + lip, r1, ROOF_Z + ROOF_T, ROOF_Z + ROOF_T + S.ROOF_SNOW)
    sloped(ROOF, r1, ROOF_Z + ROOF_T, r_roof, z_roof + ROOF_T, 0.0, WD + over, ROOF_T)
    if m.snow:
        sloped(ROOF_SNOW[0], r1, ROOF_Z + ROOF_T + S.ROOF_SNOW, r_roof, z_roof + ROOF_T + S.ROOF_SNOW, lip, WD + over - lip, S.ROOF_SNOW)
    z0, z1 = ROOF_Z - 0.03, ROOF_Z + lift
    add(edge, ROAD, WD + over, r0 - over, r0 - over + lip, z0, z1)        # 橋の先の端
    add(edge, WD + over - lip, WD + over, r0 - over, r1, z0, z1)            # 歩道の側
    sloped(edge, r1, ROOF_Z + lift, r_roof, z_roof + lift, WD + over - lip, WD + over, lift + 0.03)
    sloped(edge, r1, ROOF_Z + lift, r_roof, z_roof + lift, 0.0, lip, lift + 0.03)
    add(edge, 0.0, WD + over, r_roof - 0.07, r_roof + 0.07, z_roof - 0.03, z_roof + ROOF_T + 0.02)
    rib, zt = (ROOF_SNOW[1] if m.snow else RIB), ROOF_Z + ROOF_T + (S.ROOF_SNOW if m.snow else 0)     # 屋根の板の継ぎ目
    w = SNOW_RIB if m.snow else 0.06
    for i in range(1, 3):
        r = r0 + (r1 - r0) * i / 3
        add(rib, -IN, WD + over - lip, r - w, r + w, zt, zt + 0.012)
    for i in range(1, 3):
        r = r1 + run * ROOF_REACH * i / 3
        z = zt - (DECK - FOOT_Z) * ROOF_REACH * i / 3
        add(rib, 0.0, WD + over - lip, r - w, r + w, z, z + 0.02)
    # 屋根の柱
    for d, r in ((0.12, r0 + 0.1), (WD - 0.12, r0 + 0.1), (0.12, r1 - 0.12), (WD - 0.12, r1 - 0.12)):
        add(STEEL, d - 0.085, d + 0.085, r - 0.085, r + 0.085, DECK, ROOF_Z)
    for d in (0.12, WD - 0.12):
        r = r_roof - 0.15
        add(STEEL, d - 0.085, d + 0.085, r - 0.085, r + 0.085, z_at(r), ROOF_Z - (DECK - z_at(r)))
    # 灯は手前の軒下（駅と同じ色）
    d = WD - 0.1 if ku == near_u else 0.1
    add(LIT, d - 0.09, d + 0.09, -SHIFT - 0.4, -SHIFT + 0.4, ROOF_Z - 0.34, ROOF_Z - 0.09)


def _shadow(im, ew, rects):
    """地面の陰: 床の真下の四角（u0, u1, y0, y1。互いに重ならない）を、縁をぼかして、絵の無い画素に置く。
    升の端（u = ±5）に届く辺は、隣の升の陰へ続くのでぼかさない"""
    n = core.CELL
    yy, xx = np.mgrid[0:n, 0:n] + 0.5
    a, b = (xx - n / 2) / ropeway.KX, (yy - ropeway.CY) / ropeway.KY
    x, y = (a + b) / 2, (a - b) / 2
    u, along = (y, -x) if ew else (x, y)

    def past(d):
        t = np.clip((d + SHADOW_SOFT) / (2 * SHADOW_SOFT), 0, 1)
        return t * t * (3 - 2 * t)

    cover = np.zeros(u.shape)
    for u0, u1, y0, y1 in rects:                    # 四角ごとのぼかしの和（隣り合う四角の境に、明るい筋が出ない）
        u0, u1 = (-99 if u0 <= -5 else u0), (99 if u1 >= 5 else u1)
        cover += (past(u - u0) - past(u - u1)) * (past(along - y0) - past(along - y1))
    own = (u >= -5) & (u < 5) & (along >= -5) & (along < 5)
    alpha = np.rint(cover * SHADOW_ALPHA).astype(np.uint8)
    on = own & (alpha >= 8) & (im[..., 3] == 0)      # 8 より薄い画素は makeobj が透明にする
    im[on, :3] = 0
    im[on, 3] = alpha[on]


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
                    jobs.append((m, 90 * ew, lambda t, tag=tag: t in (tag, "roof")))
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


def _side(face, ew):
    """停留所の「側」と道の向きから、回す前の座標での符号。地図を回すと本体が配置を 0→1→8→9 と送るので、世界の向きは保たれる"""
    return (1 if face == 0 else -1) * (-1 if ew else 1)


def deck_sheet(name):
    _check()
    variants = []
    for face in (0, 8):
        for ew in (False, True):
            o = -_side(face, ew) * SHIFT
            variants.append((lambda m, o=o: _span(m, o), ew, ((-5.0, 5.0, o - W, o + W),)))
    _write(name, _render(name, variants), 4)


def stairs_sheet(name, hand):
    """hand = 1 は橋を出て右へ、-1 は左へ降りる物"""
    _check()
    variants = []
    for face in (0, 8):
        for ew in (False, True):
            # 建てた直後の階段の「側」は、初めの橋（側 0）の反対の 8。右と左で回す前の向きを反対にして、どの歩道にも橋へつながる物が 1 つあるようにする（#1818）。
            # _side に掛けるのは物ごとの定数だけにする（道の東西・南北で違えると、地図を 90 度回したときに階段が橋から外れる）
            s = _side(face, ew) * hand                          # 回す前の座標での道から離れる向き
            rects = [(*sorted((-5.0 * s + s * d0, -5.0 * s + s * d1)), *sorted((-s * hand * ra, -s * hand * rb)))
                     for d0, d1, ra, rb in ((0.0, IN + WD, -SHIFT - W, -SHIFT + W), (IN, IN + WD, -SHIFT + W, R_END))]
            variants.append((lambda m, s=s, ew=ew: _stairs(m, s, hand, ew), ew, rects))
    _write(name, _render(name, variants), 4)
