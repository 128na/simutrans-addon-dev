"""車庫 7 種の形（AMI。#1231）。描く流れと部品・座標・札は depot_model.py。

種類の違いを、屋根の形と材料・口の脇の小物で出す（案の記録は docs/records/2026-12-24_ami-depot-ideas.md、選んだ案は docs/reference/refine-picks.md）。
どれも箱 1 段（タイル 1 辺 10 × 高さ 2 段 = 4.08）に収め、入口の壁の面は y = -4.9、入口の幅と高さは depot.py の DEPOT_SHAPES の値。"""
import math

from .depot_model import EDGE, FRONT, GLASS, IRON, LIT, RED, ROOF_LIT, RUBBER, SKY, SNOW, SNOW_GROUND, SNOW_LOW, STEEL, UNDER, WHITE, WOOD, YELLOW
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


def _strip_windows(m, side, plane, u0, u1, z0, z1, n, frame, lits=(), rail=True):
    """四角い窓を n 枚並べた連窓。間の桟は約 2px。rail は上下に割る横の桟。lits は夜に灯る窓の番号"""
    m.add(side, frame, fbox(side, plane, u0 - 0.2, u1 + 0.2, z0 - 0.2, z1 + 0.2, 0, 0.05))
    step = (u1 - u0) / n
    for k in range(n):
        a, b = u0 + step * k + 0.14, u0 + step * (k + 1) - 0.14
        m.add(side, LIT if k in lits else GLASS, fbox(side, plane, a, b, z0, z1, 0.02, 0.07))
        if k not in lits:
            m.add(side, SKY, fbox(side, plane, a, b, z1 - (z1 - z0) * 0.40, z1, 0.03, 0.075))
    if rail:
        z = z0 + (z1 - z0) * 0.5
        m.add(side, frame, fbox(side, plane, u0, u1, z - 0.13, z + 0.13, 0.03, 0.09))


def _pole_stock(m, tag, x, y0, y1, sleeper):
    """架線柱の資材: まくら木の台に横に積んだコンクリートの柱 3 本（1 本ずつ見分けられるよう、明るさを変える）"""
    for y in (y0 + 0.7, y1 - 0.7):
        m.add(tag, sleeper, box(x - 0.52, x + 0.52, y - 0.2, y + 0.2, 0, 0.3))
    for dx, z, v in ((-0.28, 0.56, 0.36), (0.28, 0.56, 0.36), (0.0, 1.02, 0.66)):
        ring = [(x + dx + 0.27 * math.cos(math.pi * i / 5), z + 0.27 * math.sin(math.pi * i / 5)) for i in range(10)]
        m.add(tag, flat(f"tram_pole_{v}", (v, v * 0.98, v * 0.92), 0.8), ex_y(ring, y0, y1))
        m.add(tag, IRON, ex_y(ring, y0 - 0.06, y0 + 0.02), ex_y(ring, y1 - 0.02, y1 + 0.06))
    if m.snow:
        m.add(tag, SNOW, box(x - 0.2, x + 0.2, y0 + 0.1, y1 - 0.1, 1.25, 1.38))


def tram(m):
    """路面電車の車庫: 茶みの灰の波形スレートの切妻に越屋根。クリーム色の壁に会社の色の腰帯と四角い連窓。脇に架線柱の資材と砂箱"""
    wall = mottled("tram_cream", (0.70, 0.63, 0.46), 0.05, 2.2, 0.12, streak=0.12)
    base = mottled("tram_base", (0.33, 0.32, 0.29), 0.08, 2.6, 0.10)
    slate = mottled("tram_slate", (0.36, 0.31, 0.24), 0.09, 1.7, 0.16)
    rib = flat("tram_slate_rib", (0.245, 0.205, 0.155), 0.8)
    sash = flat("tram_sash", (0.80, 0.78, 0.70), 0.6)
    trim = flat("tram_trim", (0.21, 0.17, 0.13), 0.7)
    light = flat("tram_light", (0.56, 0.65, 0.65), 0.3)
    pave = mottled("pave_t", (0.42, 0.38, 0.33), 0.09, 3.0, 0.12)
    w, y1 = 3.75, 4.75
    curve = [(-w - 0.35, 2.74), (0, 3.74), (w + 0.35, 2.74)]
    gable = [(-w, height(curve, -w)), (0, 3.74), (w, height(curve, w))]
    band, barge = company("tram_band", 0.38), company("tram_barge", 0.42)
    m.yard(pave)
    m.inside(w - 0.3, y1 - 0.3)
    for side, y in (("s", FRONT), ("n", y1)):
        m.end_wall(side, wall, gable, plane=y, door=side == "s")
    m.add("s", barge, _front_barge(m, curve, S - 0.09, S + 0.2, -0.22, 0.18))
    m.add("n", trim, shell(curve, y1 - 0.2, y1 + 0.12, -0.16, 0.26 if m.snow else 0.14))
    for sx in (-1, 1):
        m.add("s", trim, fbox("s", FRONT, *_pair(sx, m.dw, m.dw + 0.3), 0, m.dh, 0, 0.09))
        m.add("s", base, fbox("s", FRONT, *_pair(sx, m.dw + 0.3, w), 0, 0.5, 0, 0.05))
        m.add("s", band, fbox("s", FRONT, *_pair(sx, m.dw + 0.3, w), 0.5, 0.92, 0, 0.07))
        _strip_windows(m, "s", FRONT, *_pair(sx, m.dw + 0.58, w - 0.22), 1.3, 2.4, 1, sash, (0,) if sx > 0 else ())
    for side, plane, u0, u1, n, lits in (("e", w, S, y1, 6, (1, 2)), ("w", w, S, y1, 6, (3, 4)), ("n", y1, -w, w, 5, (1, 2))):
        if side != "n":
            m.add(side, wall, fbox(side, plane, S + 0.3, y1 - 0.3, -0.1, 2.78, -0.3, 0))
        m.add(side, base, fbox(side, plane, u0, u1, 0, 0.5, 0, 0.05))
        m.add(side, band, fbox(side, plane, u0, u1, 0.5, 0.92, 0, 0.07))
        _strip_windows(m, side, plane, u0 + 0.5, u1 - 0.5, 1.3, 2.3, n, sash, lits)
    m.roof(slate, curve, S + 0.2, y1 - 0.1, thick=0.10, snow=0.10)
    m.ribs(SNOW_LOW if m.snow else rib, curve, S + 0.3, y1 - 0.15, 0.95, 0.28, 0.23 if m.snow else 0.15)
    # 越屋根: 棟に沿う 1 本の明かり取りの帯（途中に柱を入れると、等倍で点線に見える）と、小さい切妻
    a, b = S + 1.4, y1 - 1.2
    m.add("roof", light, box(-1.24, 1.24, a, b, 3.3, 3.86))
    m.add("roof", trim, box(-1.24, 1.24, a - 0.05, a, 3.3, 3.86), box(-1.24, 1.24, b, b + 0.05, 3.3, 3.86))
    top = [(-1.24, 3.86), (0, 3.95), (1.24, 3.86)]
    m.roof(slate, top, a - 0.15, b + 0.15, thick=0.06, snow=0.05)
    m.ribs(SNOW_LOW if m.snow else rib, top, a - 0.1, b + 0.1, 0.95, 0.28, 0.12 if m.snow else 0.10)
    # 東: 架線柱の資材と砂箱。西: 砂箱と機器の箱
    _pole_stock(m, "e", 4.28, -3.9, 1.0, WOOD)
    m.crate("e", 3.92, 4.62, 2.0, 3.6, 0.8, YELLOW, trim)
    m.crate("w", -4.62, -3.92, -4.0, -2.4, 0.8, YELLOW, trim)
    m.crate("w", -4.6, -3.95, -1.2, 0.4, 1.25, CUBICLE, CUBICLE_CAP)
    m.crate("w", -4.6, -3.95, 1.0, 3.4, 0.55, WOOD)
    m.add("in_w", YELLOW, box(-3.2, -2.4, -3.8, -1.4, 0.55, 0.85))
    m.add("in_w", STEEL, box(-3.1, -2.5, -3.7, -1.5, 0, 0.55))


def narrow(m):
    """軽便・森林鉄道の庫: さびたトタンの切妻（ところどころ張り替え）、黒ずんだ縦板の壁、引き戸、小さい四角の窓。東に丸太の山、西にトタンの下屋と枕木"""
    board = mottled("board_black", (0.120, 0.082, 0.050), 0.16, 2.6, 0.18, streak=0.25, streak_scale=5.0)
    batten = flat("board_black_line", (0.062, 0.042, 0.024), 0.9)
    door = mottled("door_wood", (0.27, 0.185, 0.115), 0.12, 2.8, 0.14, streak=0.20, streak_scale=5.0)
    old = flat("old_frame", (0.215, 0.150, 0.095), 0.9)   # 窓枠と戸の横桟。壁より少し明るいだけの古い木
    tin = mottled("tin_rust", (0.37, 0.165, 0.085), 0.20, 1.6, 0.22)
    rib = flat("tin_rust_rib", (0.215, 0.090, 0.048), 0.7)
    patch = mottled("tin_patch", (0.36, 0.31, 0.27), 0.12, 2.0, 0.16)
    dirt = mottled("dirt", (0.30, 0.245, 0.17), 0.14, 3.0, 0.12)
    w, y1 = 2.95, 4.5
    curve = [(-w - 0.4, 2.64), (0, 3.88), (w + 0.4, 2.64)]
    gable = [(-w, height(curve, -w)), (0, 3.88), (w, height(curve, w))]
    barge = company("barge", 0.42)
    m.yard(dirt)
    m.inside(w - 0.3, y1 - 0.3)
    for side, y in (("s", FRONT), ("n", y1)):
        m.end_wall(side, board, gable, plane=y, door=side == "s")
    m.add("s", barge, _front_barge(m, curve, S - 0.09, S + 0.12, -0.24, 0.17))
    m.add("n", barge, shell(curve, y1 - 0.12, y1 + 0.24, -0.28, 0.12))
    # 口: 吊り金の横棒と、両脇へ開いた引き戸
    for sx in (-1, 1):
        a, b = _pair(sx, m.dw + 0.04, w)
        m.add("s", door, fbox("s", FRONT, a, b, 0.12, 2.5, 0, 0.07))
        m.add("s", old, fbox("s", FRONT, a, b, 1.2, 1.48, 0.03, 0.09))
        m.add("s", STEEL, fbox("s", FRONT, a, b, 2.5, 2.78, 0, 0.09))
    # 裏: 引き戸 1 枚と小窓
    for u in (-2.7, 2.7, 0.0):
        m.add("n", batten, fbox("n", y1, u - 0.14, u + 0.14, 0, height(gable, u) - 0.3, 0, 0.04))
    m.add("n", STEEL, fbox("n", y1, -2.2, 1.0, 2.36, 2.64, 0, 0.09))
    m.add("n", company("back_door", 0.38), fbox("n", y1, -1.95, 0.25, 0.12, 2.36, 0, 0.07))
    m.add("n", door, fbox("n", y1, -1.95, 0.25, 0.95, 1.25, 0.03, 0.09))
    m.window("n", y1, 1.55, 0.8, 1.2, 1.95, lit=True, frame=old, fr=0.18, bars=0)
    for side in "ew":
        m.add(side, board, fbox(side, w, S + 0.3, y1 - 0.3, -0.1, 2.7, -0.3, 0))
        for k in range(10):
            u = S + 0.14 + (y1 - S - 0.28) * k / 9
            m.add(side, batten, fbox(side, w, u - 0.14, u + 0.14, 0, 2.5, 0, 0.04))
        for k, u in enumerate((-3.1, -0.9, 1.6, 3.4) if side == "e" else (-3.1, -0.9)):
            m.window(side, w, u, 0.8, 1.2, 1.95, lit=k == 1, frame=old, fr=0.18, bars=0)
    m.roof(tin, curve, S + 0.02, y1 + 0.2, thick=0.10, snow=0.08)
    m.ribs(SNOW_LOW if m.snow else rib, curve, S + 0.1, y1 + 0.2, 0.92, 0.28, 0.21 if m.snow else 0.15)
    if not m.snow:   # 張り替えた、さびの少ないトタン
        for sx, y, x0, x1 in ((1, -2.55, 1.7, 3.3), (1, 1.1, 0.2, 1.8), (-1, -0.75, 1.5, 3.3), (-1, 2.95, 0.2, 1.9)):
            seg = sorted((sx * x, height(curve, sx * x)) for x in (x0, x1))
            m.add("roof", patch, shell(seg, y - 0.75, y + 0.75, 0.05, 0.13))
    m.add("roof", SNOW if m.snow else rib, box(-0.24, 0.24, S + 0.14, y1 + 0.1, 3.9, 4.06))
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
    # 西: トタンの下屋（道具の置き場）と枕木
    m.add("w", board, box(-4.55, -w, 0.4, 4.2, -0.1, 1.72))
    for y in (0.54, 1.75, 2.95, 4.06):
        m.add("w", batten, fbox("w", 4.55, y - 0.14, y + 0.14, 0, 1.6, 0, 0.04))
    slope = [(-4.8, 1.66), (-w, 2.24)]
    m.roof(tin, slope, 0.25, 4.35, thick=0.12, snow=0.08)
    m.ribs(SNOW_LOW if m.snow else rib, slope, 0.3, 4.3, 0.95, 0.28, 0.23 if m.snow else 0.17)
    for k in range(3):
        m.add("w", WOOD if k % 2 else batten, box(-4.6, -3.4, -3.8, -1.4, 0.28 * k, 0.28 * k + 0.28))
    if m.snow:
        m.add("w", SNOW, box(-4.5, -3.5, -3.7, -1.5, 0.84, 0.96))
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
    """港の船小屋: 潮で色のあせた波板トタンの壁、緑のトタンの緩い切妻、アルミの引き違い窓。壁に浮き輪と浮き球、裏に板の引き戸、口の両脇に黄色い係船柱"""
    tin = mottled("shed_tin", (0.43, 0.46, 0.45), 0.08, 2.0, 0.16, streak=0.20, grime=0.25, grime_z=(0.4, 1.1))
    line = flat("shed_tin_line", (0.30, 0.325, 0.32), 0.7)
    sash = flat("shed_sash", (0.26, 0.28, 0.28), 0.5)
    door = mottled("shed_door", (0.24, 0.165, 0.105), 0.12, 2.8, 0.14, streak=0.20, streak_scale=5.0)
    roof = mottled("shed_green", (0.085, 0.215, 0.130), 0.10, 1.8, 0.16)
    rib = flat("shed_green_rib", (0.050, 0.140, 0.082), 0.7)
    buoy = flat("buoy_orange", (0.72, 0.20, 0.035), 0.6)
    stone = mottled("quay", (0.44, 0.43, 0.40), 0.10, 2.6, 0.12)
    w, y1 = 4.8, 4.8
    curve = [(-4.97, 3.18), (0, 3.86), (4.97, 3.18)]
    gable = [(-w, height(curve, -w)), (0, 3.86), (w, height(curve, w))]
    edge = m.dw + 0.3
    m.add("pave", SNOW_GROUND if m.snow else stone, box(-EDGE, -edge, -EDGE, EDGE, UNDER, 0), box(edge, EDGE, -EDGE, EDGE, UNDER, 0),
          box(-EDGE, EDGE, 4.3, EDGE, UNDER, 0))
    m.inside(w - 0.3, y1 - 0.3)
    for side, y in (("s", FRONT), ("n", y1)):
        m.end_wall(side, tin, gable, plane=y, door=side == "s")
    barge = company("barge_c", 0.40)
    m.add("s", barge, _front_barge(m, curve, S - 0.09, S + 0.25, -0.24, 0.20))
    m.add("n", barge, shell(curve, y1 - 0.25, y1 + 0.09, -0.28, 0.14))
    for sx in (-1, 1):
        m.add("s", sash, fbox("s", FRONT, *_pair(sx, m.dw, m.dw + 0.3), 0, m.dh, 0, 0.09))
        m.add("s", YELLOW, fbox("s", FRONT, *_pair(sx, 4.35, 4.75), 0, 0.95, 0, 0.1))
        m.add("s", RED, disc("s", FRONT, sx * 4.36, 2.0, 0.40, 0, 0.08))
        m.add("s", WHITE, disc("s", FRONT, sx * 4.36, 2.0, 0.17, 0, 0.095))
    for side, plane, u0, u1 in (("e", w, S, y1), ("w", w, S, y1), ("n", y1, -w, w)):
        if side != "n":
            m.add(side, tin, fbox(side, plane, S + 0.3, y1 - 0.3, -0.1, 3.2, -0.3, 0))
            m.add(side, company("eave_c", 0.38), fbox(side, plane, u0, u1, 2.78, 3.12, 0, 0.09))
        m.add(side, stone, fbox(side, plane, u0, u1, UNDER, 0.5, 0, EDGE - plane))
        for k in range(11):   # 波板の筋
            u = u0 + 0.14 + (u1 - u0 - 0.28) * k / 10
            m.add(side, line, fbox(side, plane, u - 0.14, u + 0.14, 0.5, 2.78, 0, 0.04))
        step = (u1 - u0) / 3
        for k in (0, 2):
            m.window(side, plane, u0 + step * (k + 0.5), 1.7, 1.35, 2.25, lit=(k == 0) == (side != "w"), frame=sash, fr=0.16)
        u = u0 + step * 1.5
        if side == "n":   # 裏: 板の引き戸
            m.add(side, STEEL, fbox(side, plane, u - 1.35, u + 1.35, 2.5, 2.78, 0, 0.09))
            m.add(side, door, fbox(side, plane, u - 1.2, u + 1.2, 0.5, 2.5, 0, 0.07))
            m.add(side, sash, fbox(side, plane, u - 0.14, u + 0.14, 0.5, 2.5, 0.03, 0.09))
        else:             # 側: 浮き輪と、つるした浮き球
            m.add(side, RED, disc(side, plane, u - 0.65, 1.75, 0.46, 0, 0.10))
            m.add(side, WHITE, disc(side, plane, u - 0.65, 1.75, 0.18, 0, 0.12))
            for z, r in ((2.1, 0.3), (1.5, 0.3), (0.95, 0.3)):
                m.add(side, buoy if z != 1.5 else YELLOW, disc(side, plane, u + 0.6, z, r, 0, 0.14, n=10))
    m.roof(roof, curve, S + 0.1, y1 - 0.1, thick=0.10, snow=0.08)
    m.ribs(SNOW_LOW if m.snow else rib, curve, S + 0.2, y1 - 0.2, 1.05, 0.28, 0.21 if m.snow else 0.145)
    m.add("roof", SNOW if m.snow else rib, box(-0.22, 0.22, S + 0.1, y1 - 0.1, 3.90, 4.05))


DEPOT_KINDS = {"rail": rail, "road": road, "tram": tram, "narrow": narrow, "monorail": monorail, "maglev": maglev, "canal": canal}
