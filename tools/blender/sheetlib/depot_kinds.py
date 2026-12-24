"""車庫 7 種の形（AMI。#1231）。描く流れと部品・座標・札は depot_model.py。

種類の違いを、屋根の形と材料・口の脇の小物で出す（案の記録は docs/records/2026-12-24_ami-depot-ideas.md、選んだ案は docs/reference/refine-picks.md）。
どれも箱 1 段（タイル 1 辺 10 × 高さ 2 段 = 4.08）に収め、入口の壁の面は y = -4.9、入口の幅と高さは depot.py の DEPOT_SHAPES の値。"""
import math

from .depot_model import EDGE, FRONT, GLASS, IRON, LAMP, LIT, RED, ROOF_LIT, RUBBER, SKY, SNOW, SNOW_GROUND, SNOW_LOW, STEEL, UNDER, WHITE, WOOD, YELLOW
from .depot_model import arc, box, company, cyl, disc, ex_x, ex_y, fbox, flat, fpoly, height, mottled, shell

S = -FRONT
CUBICLE = flat("cubicle", (0.52, 0.58, 0.50), 0.6)   # 屋外の機器の箱
CUBICLE_CAP = flat("cubicle_cap", (0.24, 0.26, 0.25), 0.7)


def _pair(sx, a, b):
    """x の範囲 a〜b（正の側で書く）を、sx = -1 なら西の側へ折り返す"""
    return sorted((sx * a, sx * b))


def _front_barge(m, curve, y0, y1, lo, hi):
    """口の側の破風の板。shell と同じく curve から lo〜hi の間だが、口の上では下の端を口の高さで止める（出入りする車両に掛からないように）"""
    n = 16
    door = [-m.dw + 2 * m.dw * i / n for i in range(n + 1)]
    under = [(x, z + lo) for x, z in curve if x < -m.dw] + [(-m.dw, height(curve, -m.dw) + lo)]
    under += [(x, max(height(curve, x) + lo, m.dh)) for x in door]
    under += [(m.dw, height(curve, m.dw) + lo)] + [(x, z + lo) for x, z in curve if x > m.dw]
    return ex_y(under + [(x, z + hi) for x, z in reversed(curve)], y0, y1)


def rail(m):
    """電車の検修庫: 青みの濃い灰の折板の切妻屋根と天窓、会社の色の門形の枠と軒の帯、連なる高窓。脇に機器の箱と、台に並べた車輪"""
    wall = mottled("panel_white", (0.64, 0.655, 0.64), 0.05, 2.0, 0.10, streak=0.10)
    base = mottled("base_grey", (0.24, 0.25, 0.26), 0.08, 2.6, 0.10)
    roof = mottled("roof_slate", (0.135, 0.170, 0.225), 0.07, 1.6, 0.12)
    rib = flat("roof_slate_rib", (0.085, 0.110, 0.150), 0.6)
    trim = flat("trim_grey", (0.42, 0.44, 0.45), 0.6)
    sky = flat("skylight", (0.52, 0.64, 0.68), 0.3)
    pave = mottled("pave", (0.37, 0.37, 0.355), 0.10, 3.0, 0.14)
    rust = flat("wheel_rust", (0.27, 0.115, 0.06), 0.8)
    w, y1 = 4.15, 4.8
    curve = [(-w - 0.25, 2.96), (0, 3.80), (w + 0.25, 2.96)]
    gable = [(-w, height(curve, -w)), (0, 3.80), (w, height(curve, w))]
    m.yard(pave)
    m.inside(w - 0.3, y1 - 0.3)
    for side, y in (("s", FRONT), ("n", y1)):
        m.end_wall(side, wall, gable, plane=y, door=side == "s")
        for a, b in (((-w, -m.dw), (m.dw, w)) if side == "s" else ((-w, w),)):
            m.add(side, base, fbox(side, y, a, b, 0, 0.75, 0, 0.05))
    # 口の枠（会社の色）と、開いた引き戸
    frame = company("frame", 0.42)
    for sx in (-1, 1):
        m.add("s", frame, fbox("s", FRONT, *_pair(sx, m.dw, m.dw + 0.5), 0, m.dh, 0, 0.1))
        m.add("s", trim, fbox("s", FRONT, *_pair(sx, m.dw + 0.55, m.dw + 1.75), 0.1, 2.75, 0, 0.07))
        m.add("s", GLASS, fbox("s", FRONT, *_pair(sx, m.dw + 0.8, m.dw + 1.5), 1.55, 2.4, 0.03, 0.09))
    m.add("s", frame, fbox("s", FRONT, -m.dw, m.dw, m.dh + 0.04, m.dh + 0.26, 0, 0.1))
    # 側と裏: 連なる高窓、腰の帯、軒の下の会社の色の帯。裏には鋼の通用口
    band = company("band", 0.36)
    for side, plane, u0, u1 in (("e", w, S, y1), ("w", w, S, y1), ("n", y1, -w, w)):
        if side != "n":
            m.add(side, wall, fbox(side, plane, S + 0.3, y1 - 0.3, -0.1, 2.98, -0.3, 0))
            m.add(side, base, fbox(side, plane, S, y1, 0, 0.75, 0, 0.05))
        m.add(side, band, fbox(side, plane, u0, u1, 2.45, 2.82, 0, 0.06))
        for k in range(3):
            step = (u1 - u0) / 3
            lit = k == (0 if side == "w" else 1) or (side == "n" and k == 2)
            m.window(side, plane, u0 + step * (k + 0.5), step - 0.85, 1.2, 2.12, lit=lit, frame=trim, fr=0.16)
    # 屋根: 折板の山、天窓 6 枚、棟の換気
    m.roof(roof, curve, S + 0.02, y1 - 0.02, thick=0.12, snow=0.10)
    m.ribs(SNOW_LOW if m.snow else rib, curve, S + 0.02, y1 - 0.02, 0.97, 0.28, 0.25 if m.snow else 0.17)
    for y in (-3.0, 0.0, 3.0):
        for sx in (-1, 1):
            seg = sorted((sx * x, height(curve, sx * x)) for x in (1.25, 3.7))
            m.add("roof", sky, shell(seg, y - 0.42, y + 0.42, 0.05, 0.27 if m.snow else 0.21))
    ridge = [(-0.5, 3.80), (0.5, 3.80)]
    m.add("roof", trim, shell(ridge, S + 0.9, y1 - 0.9, 0, 0.18))
    m.add("roof", SNOW if m.snow else trim, shell(ridge, S + 0.8, y1 - 0.8, 0.18, 0.25))
    # 両脇の細い庭
    for tag, sx in (("e", 1), ("w", -1)):
        m.crate(tag, *_pair(sx, 4.38, 4.9), -4.0, -1.8, 0.95, CUBICLE, CUBICLE_CAP)
        m.add(tag, YELLOW, box(*_pair(sx, 4.36, 4.92), 0.1, 3.7, 0, 0.2))
        for y in (0.7, 1.9, 3.1):   # 黄色の台に並べた、さびた車輪（白い軸の端）
            for r, mat, x in ((0.52, rust, 4.72), (0.2, WHITE, 4.8)):
                ring = [(y + r * math.cos(math.pi * i / 7), 0.72 + r * math.sin(math.pi * i / 7)) for i in range(14)]
                m.add(tag, mat, ex_x(ring, *_pair(sx, 4.42, x)))
    # 中: 黄色の作業台と輪軸
    m.add("in_w", YELLOW, box(-3.6, -2.5, -4.2, -1.4, 0.62, 0.9))
    m.add("in_w", STEEL, box(-3.5, -2.6, -4.1, -1.5, 0, 0.62))
    m.wheelsets("in_e", 2.75, -4.0, 3)


def road(m):
    """かまぼこ屋根の車庫と給油所: 半円の波板の屋根、裏の妻の大きい窓、東に会社の色の屋根の給油場、西に差し掛けの整備室"""
    wall = mottled("cream", (0.70, 0.62, 0.42), 0.05, 2.2, 0.12, streak=0.10, grime=0.18, grime_z=(0.0, 0.9))
    trim = flat("trim_brown", (0.20, 0.13, 0.085), 0.7)
    roof = mottled("galva", (0.44, 0.49, 0.52), 0.07, 1.8, 0.16)
    rib = flat("galva_rib", (0.29, 0.33, 0.36), 0.5)
    lean = mottled("lean_roof", (0.26, 0.29, 0.31), 0.08, 2.0, 0.12)
    asphalt = mottled("yard_asphalt", (0.135, 0.135, 0.14), 0.12, 2.6, 0.12)
    xh, y1 = 3.45, 4.75
    curve = arc(xh + 0.22, 3.92, 2.75)
    gable = [(-xh, height(curve, -xh))] + [(x, z) for x, z in curve if abs(x) < xh] + [(xh, height(curve, xh))]
    m.paving(asphalt, xh - 0.3, y1 - 0.3)
    m.inside(xh - 0.3, y1 - 0.3, z=2.2)
    for side, y in (("s", FRONT), ("n", y1)):
        m.end_wall(side, wall, gable, plane=y, door=side == "s")
        a, b = (-y - 0.06, -y + 0.3) if side == "s" else (y - 0.3, y + 0.06)
        m.add(side, SNOW if m.snow else trim, shell(curve, a, b, -0.10, 0.14))
    frame = company("frame_r", 0.36)
    for sx in (-1, 1):
        m.add("s", frame, fbox("s", FRONT, *_pair(sx, m.dw, m.dw + 0.36), 0, m.dh - 0.08, 0, 0.09))
    m.add("s", frame, fpoly("s", FRONT, [(m.dw, m.dh), (-m.dw, m.dh)] + [(x, z - 0.12) for x, z in curve if abs(x) < m.dw], 0, 0.09))
    # 裏の妻: 3 つに割った大きい窓と、窓の上の会社の色の帯
    for u, lit in ((-2.0, False), (0.05, True), (2.0, True)):   # 真ん中を 0 に置くと、桟の端が画素の中心に重なり、灯りの点が 1px 残る
        m.window("n", y1, u, 1.35, 1.0, 2.3, lit=lit, frame=WHITE, fr=0.18)
    m.add("n", company("sign_r", 0.36), fbox("n", y1, -2.6, 2.6, 2.68, 3.04, 0, 0.09))
    m.add("n", trim, fbox("n", y1, -xh, xh, 0, 0.4, 0, 0.07))
    for side in "ew":
        m.add(side, wall, fbox(side, xh, S + 0.3, y1 - 0.3, -0.1, 2.8, -0.3, 0))
        m.add(side, trim, fbox(side, xh, S, y1, 0, 0.4, 0, 0.06))
    for u, lit in ((0.9, False), (2.3, True), (3.7, False)):
        m.window("e", xh, u, 0.75, 1.05, 1.95, lit=lit, frame=WHITE, fr=0.18, bars=0)
    # 屋根: 波板の山
    m.roof(roof, curve, S + 0.28, y1 - 0.28, thick=0.06, snow=0.075)
    m.ribs(SNOW_LOW if m.snow else rib, curve, S + 0.5, y1 - 0.5, 0.95, 0.28, 0.155 if m.snow else 0.12)
    # 給油場（東）: 平らな屋根・柱・給油機 2 台・黄色の縁の島。奥にドラム缶
    m.add("e", STEEL, box(4.25, 4.53, -4.45, -4.17, 0, 2.2), box(4.25, 4.53, -0.75, -0.47, 0, 2.2))
    m.add("e", company("canopy", 0.40), box(3.5, 4.96, -4.88, -0.05, 2.2, 2.62))
    m.add("e", SNOW if m.snow else WHITE, box(3.5, 4.96, -4.88, -0.05, 2.62, 2.74 if m.snow else 2.66))
    m.add("e", YELLOW, box(3.95, 4.85, -4.1, -0.85, 0, 0.15))
    for y in (-3.2, -1.7):
        m.add("e", RED, box(4.16, 4.64, y - 0.34, y + 0.34, 0.15, 1.15))
        m.add("e", WHITE, box(4.13, 4.67, y - 0.37, y + 0.37, 1.15, 1.5))
        m.add("e", RUBBER, fbox("e", 4.64, y - 0.2, y + 0.2, 0.62, 0.95, 0, 0.05), fbox("s", 0.34 - y, 4.26, 4.54, 0.62, 0.95, 0, 0.05))
    m.drums("e", 4.3, 2.2, (flat("oil_green", (0.05, 0.22, 0.13), 0.6), RED, IRON), dy=0.78)
    # 整備室（西の差し掛け）と、その前のタイヤ
    m.add("w", wall, box(-4.85, -xh, -2.3, 4.5, -0.1, 1.95))
    m.add("w", trim, box(-4.91, -xh, -2.36, 4.56, 0, 0.36))
    slope = [(-4.98, 1.92), (-xh, 2.40)]
    m.roof(lean, slope, -2.45, 4.65, thick=0.13)
    m.window("w", 4.85, -1.2, 0.95, 0.8, 1.5, frame=WHITE, fr=0.16, bars=0)
    m.add("w", company("shutter", 0.40), fbox("w", 4.85, -0.05, 1.45, 0.1, 1.6, 0, 0.07))
    m.add("w", STEEL, fbox("w", 4.85, -0.05, 1.45, 0.75, 1.0, 0.03, 0.09))
    m.window("w", 4.85, 2.6, 0.95, 0.8, 1.5, lit=True, frame=WHITE, fr=0.16, bars=0)
    m.tyres("w", -4.25, -3.1, 4)
    m.tyres("w", -4.25, -4.2, 2)
    # 中: リフトの柱と工具の棚
    m.add("in_w", RED, box(-3.05, -2.6, -3.4, -2.2, 0, 1.1))
    m.add("in_w", YELLOW, box(-3.05, -2.7, -1.9, -1.5, 0, 1.4))
    m.add("in_e", RED, box(2.6, 3.05, -3.4, -2.2, 0, 1.1))


def tram(m):
    """街なかの電車庫: 白い壁と赤い瓦の屋根。正面は段の付いた看板の壁で、腰に会社の色のタイル。脇に街灯と生け垣"""
    wall = mottled("stucco", (0.74, 0.71, 0.62), 0.05, 2.2, 0.12, streak=0.10)
    stone = mottled("stone_t", (0.50, 0.47, 0.41), 0.07, 2.4, 0.08)
    tile = mottled("tile_red", (0.42, 0.125, 0.06), 0.12, 2.2, 0.14)
    rib = flat("tile_red_rib", (0.29, 0.08, 0.04), 0.8)
    wood = flat("frame_teak", (0.17, 0.085, 0.04), 0.7)
    hedge = mottled("hedge", (0.05, 0.13, 0.03), 0.30, 3.0, 0.10)
    pave = mottled("pave_t", (0.42, 0.38, 0.33), 0.09, 3.0, 0.12)
    w, y1 = 3.6, 4.7
    front = [(-w - 0.1, 3.22), (-2.51, 3.22), (-2.5, 3.62), (-1.31, 3.62), (-1.3, 3.92), (1.3, 3.92), (1.31, 3.62), (2.5, 3.62), (2.51, 3.22), (w + 0.1, 3.22)]
    curve = [(-w - 0.4, 2.62), (0, 3.58), (w + 0.4, 2.62)]
    m.yard(pave)
    m.inside(w - 0.3, y1 - 0.3)
    m.end_wall("s", wall, front, door=True)
    m.end_wall("n", wall, [(-w, height(curve, -w)), (0, 3.62), (w, height(curve, w))], plane=y1)
    for a, b, z in ((-w - 0.16, -2.5, 3.2), (-2.56, -1.3, 3.6), (-1.36, 1.36, 3.9), (1.3, 2.56, 3.6), (2.5, w + 0.16, 3.2)):
        m.add("s", SNOW if m.snow else stone, box(a, b, S - 0.09, S + 0.36, z, z + 0.16))
    blue = company("tile_t", 0.36)
    for sx in (-1, 1):
        m.add("s", blue, fbox("s", FRONT, *_pair(sx, m.dw + 0.3, w + 0.1), 0, 1.0, 0, 0.08))
        m.add("s", stone, fbox("s", FRONT, *_pair(sx, m.dw, m.dw + 0.3), 0, m.dh, 0, 0.09))
        m.window("s", FRONT, sx * 2.82, 0.8, 1.35, 2.6, lit=sx > 0, frame=wood, fr=0.16, round_top=0.35, bars=0)
    m.add("s", stone, fbox("s", FRONT, -m.dw - 0.3, m.dw + 0.3, m.dh, m.dh + 0.26, 0, 0.09))
    for side, plane, u0, u1, n in (("e", w, S, y1, 4), ("w", w, S, y1, 4), ("n", y1, -w, w, 3)):
        if side != "n":
            m.add(side, wall, fbox(side, plane, S + 0.3, y1 - 0.3, -0.1, 2.72, -0.3, 0))
        m.add(side, blue, fbox(side, plane, u0, u1, 0, 0.72, 0, 0.07))
        for k in range(n):
            m.window(side, plane, u0 + (u1 - u0) * (k + 0.5) / n, 1.15, 1.05, 2.3, lit=k % 2 == (side == "e"), frame=wood, fr=0.18, round_top=0.45)
    m.roof(tile, curve, S + 0.32, y1 + 0.12, thick=0.13)
    m.ribs(SNOW_LOW if m.snow else rib, curve, S + 0.5, y1 + 0.12, 0.95, 0.28, 0.27 if m.snow else 0.18)
    m.add("roof", SNOW if m.snow else rib, box(-0.22, 0.22, S + 0.32, y1 + 0.12, 3.66, 3.86))
    for tag, sx in (("e", 1), ("w", -1)):
        a, b = _pair(sx, 4.15, 4.85)
        m.add(tag, stone, box(a, b, -3.2, 3.9, 0, 0.3))
        for k in range(4):
            m.add(tag, SNOW if m.snow else hedge, box(a + 0.06, b - 0.06, -3.05 + 1.75 * k, -1.65 + 1.75 * k, 0.3, 0.85))
        m.add(tag, STEEL, cyl(sx * 4.45, -4.3, 0.15, 0, 2.7, n=8))
        m.add(tag, LAMP, cyl(sx * 4.45, -4.3, 0.30, 2.7, 3.15, n=8))
        m.add(tag, SNOW if m.snow else STEEL, cyl(sx * 4.45, -4.3, 0.36, 3.15, 3.35, r1=0.1, n=8))
    m.add("in_w", wood, box(-3.1, -2.4, -3.6, -1.2, 0, 0.8))


def narrow(m):
    """板張りの小さい庫: 腰折れのさびたトタンの屋根、縦張りの板。会社の色の破風・板戸・窓の鎧戸。東に丸太の山、西に木の水槽"""
    board = mottled("board", (0.30, 0.175, 0.09), 0.14, 2.6, 0.16, streak=0.22, streak_scale=5.0)
    batten = flat("board_batten", (0.18, 0.10, 0.05), 0.9)
    tin = mottled("tin_rust", (0.36, 0.17, 0.095), 0.18, 1.6, 0.20)
    rib = flat("tin_rust_rib", (0.21, 0.090, 0.050), 0.7)
    dirt = mottled("dirt", (0.30, 0.245, 0.17), 0.14, 3.0, 0.12)
    w, y1 = 2.95, 4.5
    curve = [(-w - 0.32, 2.05), (-2.2, 3.18), (0, 3.80), (2.2, 3.18), (w + 0.32, 2.05)]
    gable = [(-w, height(curve, -w))] + curve[1:-1] + [(w, height(curve, w))]
    barge = company("barge", 0.42)
    m.yard(dirt)
    m.inside(w - 0.3, y1 - 0.3)
    for side, y in (("s", FRONT), ("n", y1)):
        m.end_wall(side, board, gable, plane=y, door=side == "s")
    m.add("s", barge, _front_barge(m, gable, S - 0.09, S + 0.12, -0.26, 0.22))
    m.add("n", barge, shell(gable, y1 - 0.12, y1 + 0.24, -0.26, 0.10))   # 裏は屋根（y1 + 0.2 まで）より外へ出し、破風の幅を見せる
    # 裏の妻: 会社の色の両開きの板戸と、その両脇の小窓。入口が奥の向きでも会社の色が読める
    for u in (-2.72, 2.72):
        m.add("n", batten, fbox("n", y1, u - 0.14, u + 0.14, 0, height(gable, u) - 0.3, 0, 0.06))
    m.add("n", WHITE, fbox("n", y1, -1.38, 1.38, 0, 2.52, 0, 0.06))
    for sx in (-1, 1):
        m.add("n", company("back_door", 0.40), fbox("n", y1, *_pair(sx, 0.10, 1.12), 0.08, 2.26, 0.03, 0.09))
        for z in (0.42, 1.60):
            m.add("n", company("back_door_bar", 0.17), fbox("n", y1, *_pair(sx, 0.10, 1.12), z, z + 0.28, 0.05, 0.11))
        m.window("n", y1, sx * 2.0, 0.62, 1.2, 1.95, lit=sx < 0, frame=WHITE, fr=0.18, bars=0)
    # 口: 太い木の枠と、開いた板戸（会社の色の横木）
    for sx in (-1, 1):
        a, b = _pair(sx, m.dw + 0.02, w + 0.02)
        m.add("s", WOOD, fbox("s", FRONT, a, b, 0.1, 2.7, 0, 0.08))
        for z in (0.45, 1.35, 2.25):
            m.add("s", company("strap", 0.36), fbox("s", FRONT, a, b, z, z + 0.3, 0.05, 0.095))
    for side in "ew":
        m.add(side, board, fbox(side, w, S + 0.3, y1 - 0.3, -0.1, 2.35, -0.3, 0))
        for k in range(10):
            u = S + 0.14 + (y1 - S - 0.28) * k / 9
            m.add(side, batten, fbox(side, w, u - 0.14, u + 0.14, 0, 2.2, 0, 0.04))
        for k, u in enumerate((-2.8, 0.0, 2.8)):
            m.window(side, w, u, 0.85, 0.95, 1.75, lit=(k == 1) == (side == "e"), frame=WHITE, fr=0.18, bars=0)
            for s in (-1, 1):   # 鎧戸
                m.add(side, company("blind", 0.40), fbox(side, w, *sorted((u + s * 0.60, u + s * 1.00)), 0.77, 1.93, 0, 0.08))
    m.roof(tin, curve, S + 0.02, y1 + 0.2, thick=0.10)
    m.ribs(SNOW_LOW if m.snow else rib, curve, S + 0.1, y1 + 0.2, 0.92, 0.28, 0.24 if m.snow else 0.155)
    m.add("roof", STEEL, cyl(1.3, 2.4, 0.2, 3.3, 3.98, n=8))   # 煙突
    # 東: 丸太の山とドラム缶
    log = mottled("log", (0.36, 0.22, 0.11), 0.14, 3.0, 0.10)
    cut = flat("log_cut", (0.62, 0.45, 0.25), 0.8)
    for x, z in ((3.72, 0.32), (4.38, 0.32), (4.05, 0.88)):
        ring = [(x + 0.33 * math.cos(math.pi * i / 5), z + 0.33 * math.sin(math.pi * i / 5)) for i in range(10)]
        m.add("e", log, ex_y(ring, -4.2, -1.0))
        m.add("e", cut, ex_y(ring, -4.26, -4.18))
    if m.snow:
        m.add("e", SNOW, box(3.85, 4.25, -4.1, -1.1, 1.18, 1.3))
    m.drums("e", 4.0, 1.2, (IRON, RED, IRON), dy=0.85, r=0.36)
    # 西: 木の台の水槽と枕木
    tank = mottled("tank_wood", (0.46, 0.31, 0.165), 0.12, 2.6, 0.10)
    for dx in (-0.55, 0.55):
        for dy in (-0.55, 0.55):
            m.add("w", batten, box(-4.05 + dx - 0.15, -4.05 + dx + 0.15, 2.6 + dy - 0.15, 2.6 + dy + 0.15, 0, 1.5))
    m.add("w", tank, cyl(-4.05, 2.6, 0.85, 1.5, 2.75))
    m.add("w", STEEL, cyl(-4.05, 2.6, 0.89, 1.76, 2.04))
    m.add("w", SNOW if m.snow else STEEL, cyl(-4.05, 2.6, 0.9, 2.75, 3.2, r1=0.1))
    for k in range(3):
        m.add("w", WOOD if k % 2 else batten, box(-4.75, -3.5, -3.8, -1.4, 0.28 * k, 0.28 * k + 0.28))
    if m.snow:
        m.add("w", SNOW, box(-4.65, -3.6, -3.7, -1.5, 0.84, 0.96))
    m.add("in_w", WOOD, box(-2.5, -2.0, -3.4, -1.6, 0, 0.7))


def monorail(m):
    """外に門形の骨を見せた、角の丸い庫: 白い殻に濃い骨、横に連なる窓の帯。会社の色は口の輪と腰の帯"""
    skin = mottled("skin_white", (0.68, 0.70, 0.70), 0.04, 1.8, 0.10)
    bone = flat("bone", (0.20, 0.235, 0.27), 0.5)
    base = mottled("base_m", (0.36, 0.365, 0.36), 0.08, 2.4, 0.12)
    pave = mottled("pave_m", (0.40, 0.40, 0.385), 0.09, 3.0, 0.12)
    sky = flat("skylight_m", (0.16, 0.24, 0.30), 0.3)
    w, y1 = 4.35, 4.75
    # 肩の丸い屋根（だ円より四角い曲線）。24 に割って、面の境の段を見せない
    turn = [math.pi * i / 24 for i in range(24, -1, -1)]
    curve = [(math.copysign(w * abs(math.cos(t)) ** 0.62, math.cos(t)), 2.45 + 1.35 * abs(math.sin(t)) ** 0.62) for t in turn]
    curve[0], curve[-1] = (-w, 2.45), (w, 2.45)
    m.yard(pave)
    m.inside(w - 0.3, y1 - 0.3)
    for side, y in (("s", FRONT), ("n", y1)):
        m.end_wall(side, skin, curve, plane=y, door=side == "s")
        a, b = (-y - 0.08, -y + 0.3) if side == "s" else (y - 0.3, y + 0.08)
        m.add(side, bone, shell(curve, a, b, -0.16, 0.12))
    ring = company("ring", 0.42)
    for sx in (-1, 1):
        m.add("s", ring, fbox("s", FRONT, *_pair(sx, m.dw, m.dw + 0.5), 0, m.dh, 0, 0.09))
        m.window("s", FRONT, sx * 3.35, 1.0, 1.1, 2.3, lit=sx < 0, frame=bone, fr=0.16, bars=0)
    m.add("s", ring, fbox("s", FRONT, -m.dw - 0.5, m.dw + 0.5, m.dh + 0.05, m.dh + 0.30, 0, 0.09))
    for side, plane, u0, u1, n, lits in (("e", w, S, y1, 4, (1, 2)), ("w", w, S, y1, 4, (1, 2)), ("n", y1, -w, w, 3, (1,))):
        if side != "n":
            m.add(side, skin, fbox(side, plane, S + 0.3, y1 - 0.3, -0.1, 2.5, -0.3, 0))
        m.add(side, base, fbox(side, plane, u0, u1, 0, 0.5, 0, 0.06))
        m.add(side, ring, fbox(side, plane, u0, u1, 0.62, 1.0, 0, 0.06))
        m.add(side, GLASS, fbox(side, plane, u0 + 0.4, u1 - 0.4, 1.32, 2.2, 0, 0.05))
        m.add(side, SKY, fbox(side, plane, u0 + 0.4, u1 - 0.4, 1.9, 2.2, 0, 0.06))
        step = (u1 - u0) / n
        for k in lits:
            m.add(side, LIT, fbox(side, plane, u0 + step * k + 0.3, u0 + step * (k + 1) - 0.3, 1.32, 2.2, 0, 0.07))
        for k in range(1, n):
            m.add(side, bone, fbox(side, plane, u0 + step * k - 0.2, u0 + step * k + 0.2, 0, 2.5, 0, 0.16))
    m.roof(skin, curve, S + 0.1, y1 - 0.1, thick=0.06, snow=0.07)
    step = (y1 - S) / 4
    for k in range(1, 4):
        m.add("roof", bone, shell(curve, S + step * k - 0.2, S + step * k + 0.2, 0, 0.20))
    for k in range(4):   # 棟の天窓
        y = S + step * (k + 0.5)
        m.add("roof", sky, shell([(-1.1, 3.77), (0, 3.80), (1.1, 3.77)], y - 0.6, y + 0.6, 0.05, 0.18))


def maglev(m):
    """流線形の庫: 端から端までの白い弓形の屋根を、縦の羽根の壁が支える。棟に黒いガラスの帯（夜は壁の窓より暗く灯る）、口の側の屋根の縁は会社の色"""
    white = mottled("hull_white", (0.80, 0.80, 0.775), 0.03, 1.6, 0.07)   # 青みを入れると、8 段きざみで藤色に寄る
    fin = flat("fin", (0.60, 0.63, 0.66), 0.5)
    dark = flat("hull_dark", (0.06, 0.075, 0.095), 0.35)
    joint = flat("hull_joint", (0.50, 0.53, 0.56), 0.5)
    pave = mottled("pave_g", (0.40, 0.40, 0.39), 0.08, 3.0, 0.12)
    w, y1 = 4.6, 4.8
    curve = arc(4.93, 3.88, 2.55, n=14)
    gable = [(-w, height(curve, -w))] + [(x, z) for x, z in curve if abs(x) < w] + [(w, height(curve, w))]
    rim = company("rim", 0.40)
    m.yard(pave)
    m.inside(w - 0.3, y1 - 0.3)
    for side, y in (("s", FRONT), ("n", y1)):
        m.end_wall(side, dark, gable, plane=y, door=side == "s")
        a, b = (-y - 0.09, -y + 0.5) if side == "s" else (y - 0.5, y + 0.09)
        # 口の側の縁は会社の色（面の高さ約 3px）。口が手前の向きでは、側面の帯がガイドウェイの壁に隠れ、ここだけが壁より上に見える
        m.add(side, rim if side == "s" else white, shell(curve, a, b, -0.24, 0.13))
    for sx in (-1, 1):
        m.add("s", white, fbox("s", FRONT, *_pair(sx, m.dw, m.dw + 0.55), 0, m.dh, 0, 0.09))
        for k in range(2):
            u = sx * (2.95 + 0.85 * k)
            m.add("s", fin, fbox("s", FRONT, u - 0.16, u + 0.16, 0, height(gable, u) - 0.2, 0, 0.09))
    m.add("s", rim, fbox("s", FRONT, -m.dw - 0.55, m.dw + 0.55, m.dh + 0.06, m.dh + 0.30, 0, 0.09))
    # 裏: 羽根の間の窓。会社の色の帯は、手前に来るガイドウェイの壁（高さ約 1.5）より上に置く
    pitch = (2 * w - 1.0) / 7
    for k in range(8):
        u = -w + 0.5 + pitch * k
        m.add("n", fin, fbox("n", y1, u - 0.16, u + 0.16, 0, height(gable, u) - 0.2, 0, 0.09))
        if k in (2, 3, 4):
            m.add("n", LIT, fbox("n", y1, u + 0.24, u + pitch - 0.24, 1.2, 2.1, 0, 0.05))
    m.add("n", rim, fbox("n", y1, -w, w, 2.18, 2.58, 0, 0.12))
    for side in "ew":
        m.add(side, dark, fbox(side, w, S + 0.3, y1 - 0.3, -0.1, 2.75, -0.3, 0))
        for k in range(9):
            u = S + 0.2 + (y1 - S - 0.4) * k / 8
            m.add(side, fin, fbox(side, w, u - 0.18, u + 0.18, 0, 2.6, 0, 0.2))
        m.add(side, rim, fbox(side, w, S, y1, 2.18, 2.58, 0, 0.24))
    m.roof(white, curve, S + 0.1, y1 - 0.1, thick=0.08, snow=0.07)
    step = (y1 - S) / 5
    for k in range(1, 5):
        m.add("roof", SNOW_LOW if m.snow else joint, shell(curve, S + step * k - 0.14, S + step * k + 0.14, 0, 0.17 if m.snow else 0.10))
    m.add("roof", dark, shell([(x, height(curve, x)) for x in (-1.0, -0.5, 0, 0.5, 1.0)], S + 0.7, y1 - 0.7, 0, 0.17))
    pane = [(-0.7, height(curve, -0.7)), (0, 3.88), (0.7, height(curve, 0.7))]
    for k in range(5):
        y = S + step * (k + 0.5)
        m.add("roof", ROOF_LIT, shell(pane, y - 0.62, y + 0.62, 0, 0.185))


def canal(m):
    """板張りの艇庫: 緑の板葺きの緩い切妻、白い枠の窓、会社の色の破風。壁に小舟と浮き輪、口の両脇に黄色い係船柱"""
    board = mottled("clap", (0.46, 0.30, 0.17), 0.10, 2.4, 0.14, streak=0.14)
    lap = flat("clap_line", (0.31, 0.19, 0.10), 0.9)
    roof = mottled("shingle", (0.10, 0.20, 0.13), 0.14, 2.2, 0.16)
    rib = flat("shingle_rib", (0.06, 0.13, 0.085), 0.9)
    stone = mottled("quay", (0.44, 0.43, 0.40), 0.10, 2.6, 0.12)
    w, y1 = 4.8, 4.8
    curve = [(-4.97, 3.18), (0, 3.86), (4.97, 3.18)]
    gable = [(-w, height(curve, -w)), (0, 3.86), (w, height(curve, w))]
    edge = m.dw + 0.3
    m.add("pave", SNOW_GROUND if m.snow else stone, box(-EDGE, -edge, -EDGE, EDGE, UNDER, 0), box(edge, EDGE, -EDGE, EDGE, UNDER, 0),
          box(-EDGE, EDGE, 4.3, EDGE, UNDER, 0))
    m.inside(w - 0.3, y1 - 0.3)
    for side, y in (("s", FRONT), ("n", y1)):
        m.end_wall(side, board, gable, plane=y, door=side == "s")
    barge = company("barge_c", 0.40)
    m.add("s", barge, _front_barge(m, curve, S - 0.09, S + 0.25, -0.24, 0.20))
    m.add("n", barge, shell(curve, y1 - 0.25, y1 + 0.09, -0.24, 0.14))
    for sx in (-1, 1):
        m.add("s", WHITE, fbox("s", FRONT, *_pair(sx, m.dw, m.dw + 0.32), 0, m.dh, 0, 0.09))
        m.add("s", YELLOW, fbox("s", FRONT, *_pair(sx, 4.35, 4.75), 0, 0.95, 0, 0.1))
        m.add("s", RED, disc("s", FRONT, sx * 4.36, 2.0, 0.40, 0, 0.08))
        m.add("s", board, disc("s", FRONT, sx * 4.36, 2.0, 0.17, 0, 0.095))
    for side, plane, u0, u1 in (("e", w, S, y1), ("w", w, S, y1), ("n", y1, -w, w)):
        if side != "n":
            m.add(side, board, fbox(side, plane, S + 0.3, y1 - 0.3, -0.1, 3.2, -0.3, 0))
        m.add(side, stone, fbox(side, plane, u0, u1, UNDER, 0.5, 0, EDGE - plane))
        for z in (0.95, 1.55, 2.15, 2.75):
            m.add(side, lap, fbox(side, plane, u0, u1, z - 0.13, z + 0.13, 0, 0.04))
        step = (u1 - u0) / 3
        for k in (0, 2):
            m.window(side, plane, u0 + step * (k + 0.5), 1.4, 1.15, 2.35, lit=(k == 0) == (side != "w"), frame=WHITE, fr=0.2)
        u = u0 + step * 1.5   # 真ん中の区画: 壁に掛けた小舟と浮き輪
        m.add(side, WHITE, fpoly(side, plane, [(u - 1.25, 1.75), (u - 0.85, 1.05), (u + 0.85, 1.05), (u + 1.25, 1.75)], 0, 0.14))
        m.add(side, company("boat", 0.40), fbox(side, plane, u - 1.3, u + 1.3, 1.62, 1.95, 0, 0.17))
        m.add(side, RED, disc(side, plane, u, 2.55, 0.40, 0, 0.10))
        m.add(side, WHITE, disc(side, plane, u, 2.55, 0.17, 0, 0.12))
    m.roof(roof, curve, S + 0.1, y1 - 0.1, thick=0.10, snow=0.08)
    m.ribs(SNOW_LOW if m.snow else rib, curve, S + 0.2, y1 - 0.2, 1.05, 0.28, 0.21 if m.snow else 0.145)
    m.add("roof", SNOW if m.snow else rib, box(-0.22, 0.22, S + 0.1, y1 - 0.1, 3.90, 4.05))


DEPOT_KINDS = {"rail": rail, "road": road, "tram": tram, "narrow": narrow, "monorail": monorail, "maglev": maglev, "canal": canal}
