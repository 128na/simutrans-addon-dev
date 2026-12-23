"""車庫の案の形（#1219）。関数の名前 = 案の名前で、先頭の語が車庫の種類（入口の寸法と、下の道）。描くのは draw_ideas.py。
座標と札は parts_ideas.py の先頭。入口の壁の面は y = -4.9、口の幅と高さは今の車庫のまま。"""
import math

from parts_ideas import EDGE, FRONT, GLASS, IRON, LAMP, LIT, RED, RUBBER, RUBBER_HI, SKY, SNOW, SNOW_GROUND, SNOW_LOW, STEEL, WHITE, WOOD, YELLOW
from parts_ideas import arc, box, company, cyl, disc, ex_x, ex_y, fbox, flat, fpoly, height, rough, shell

S = -FRONT
ASPHALT = rough("yard_asphalt", (0.135, 0.135, 0.14), 0.12, 2.6, 0.12)


def _roof(m, mat, curve, y0, y1, thick=0.16, snow=0.12):
    """屋根の板。雪では白い板を厚くして、軒に元の色を 1 本残す"""
    m.add("roof", mat, shell(curve, y0, y1, 0, thick))
    if m.snow:
        m.add("roof", SNOW, shell(curve, y0 + 0.06, y1 - 0.06, thick, thick + snow))


# ================================================================ 線路
def rail_a(m):
    """煉瓦の機関庫: 切妻の石板の屋根と棟の煙出し、石の笠木の妻壁、丸窓の並ぶ煉瓦の側壁。脇に給水塔と石炭の置き場"""
    brick = rough("brick", (0.33, 0.105, 0.062), 0.16, 3.0, 0.18, grime=0.30, grime_z=(0.0, 1.0))
    pier = rough("brick_pier", (0.40, 0.135, 0.08), 0.12, 3.0, 0.10)
    stone = rough("stone", (0.60, 0.56, 0.47), 0.07, 2.4, 0.08)
    slate = rough("slate", (0.105, 0.125, 0.155), 0.14, 2.0, 0.15)
    seam = flat("slate_seam", (0.065, 0.078, 0.10), 0.8)
    yard = rough("cinder", (0.22, 0.205, 0.185), 0.20, 3.2, 0.12)
    door = company("door", 0.36)
    xw, xe = -4.1, 3.0
    y1 = 4.7
    curve = [(xw - 0.4, 2.62), (0, 3.64), (xe + 0.4, 2.87)]
    gable = [(xw, 2.94), (0, 3.84), (xe, 3.18)]
    m.yard(yard)
    m.inside(xw + 0.3, xe - 0.3, y1 - 0.3)
    for side, y in (("s", FRONT), ("n", y1)):
        m.end_wall(side, brick, gable, plane=y, door=side == "s")
        cap = [(xw - 0.1, 2.92), (0, 3.84), (xe + 0.1, 3.16)]
        a, b = (-y - 0.08, -y + 0.42) if side == "s" else (y - 0.42, y + 0.08)
        m.add(side, SNOW if m.snow else stone, shell(cap, a, b, 0, 0.22))
        for u in (xw + 0.3, xe - 0.3):          # 角の柱
            m.add(side, pier, fbox(side, y, u - 0.3, u + 0.3, 0, height(gable, u), 0, 0.09))
            m.add(side, stone, fbox(side, y, u - 0.36, u + 0.36, 0, 0.42, 0, 0.1))
    # 口: 石のまぐさと、外へ開いた大戸（会社の色）
    m.add("s", stone, fbox("s", FRONT, -2.0, 2.0, m.dh, m.dh + 0.28, 0, 0.1))
    for a, b in ((-3.42, -1.86), (1.86, 2.42)):
        m.add("s", door, fbox("s", FRONT, a, b, 0.12, 3.0, 0, 0.07))
        m.add("s", STEEL, fbox("s", FRONT, a, b, 1.42, 1.70, 0.05, 0.095))
    m.mouth_lamps(z=2.75, xs=(-3.75,))
    # 裏の妻: 丸い窓 3 つ
    for u, lit in ((-2.6, False), (-0.5, True), (1.6, True)):
        m.window("n", y1, u, 1.15, 0.9, 2.55, lit=lit, frame=stone, round_top=0.5, bars=1)
    m.add("n", stone, fbox("n", y1, xw, xe, 0, 0.4, 0, 0.08))
    # 側壁: 柱と、上の丸い窓。軒の下に石の帯
    for side, plane, ztop in (("e", xe, 2.95), ("w", -xw, 2.75)):
        m.add(side, brick, fbox(side, plane, S + 0.3, y1 - 0.3, -0.1, ztop, -0.3, 0))
        m.add(side, stone, fbox(side, plane, S + 0.1, y1 - 0.1, 0, 0.36, 0, 0.09))
        for k in range(5):
            u = S + 0.32 + (y1 - S - 0.64) * k / 4
            m.add(side, pier, fbox(side, plane, u - 0.27, u + 0.27, 0, ztop, 0, 0.1))
            if k < 4:
                m.window(side, plane, u + (y1 - S - 0.64) / 8, 1.0, 0.85, 2.3, lit=(k + (side == "w")) % 2 == 0, frame=stone, fr=0.2, round_top=0.45, bars=0)
    # 屋根と煙出し
    _roof(m, slate, curve, S + 0.38, y1 - 0.38)
    m.ribs(SNOW_LOW if m.snow else seam, curve, S + 0.7, y1 - 0.7, 1.1, 0.26, 0.30 if m.snow else 0.20)
    louver = flat("louver", (0.05, 0.05, 0.055), 0.8)
    m.add("roof", louver, box(-0.75, 0.75, -3.5, 3.3, 3.6, 3.95))
    top = [(-1.1, 3.88), (0, 3.93), (1.1, 3.88)]
    m.add("roof", SNOW if m.snow else flat("vent_cap", (0.20, 0.225, 0.26), 0.7), shell(top, -3.75, 3.55, 0, 0.13))
    m.ribs(SNOW_LOW if m.snow else seam, top, -3.5, 3.3, 1.7, 0.28, 0.145)
    # 給水塔（北東の庭）
    tx, ty = 4.08, 3.3
    for dx in (-0.55, 0.55):
        for dy in (-0.55, 0.55):
            m.add("e", STEEL, box(tx + dx - 0.15, tx + dx + 0.15, ty + dy - 0.15, ty + dy + 0.15, 0, 2.0))
    m.add("e", company("tank", 0.42), cyl(tx, ty, 0.86, 2.0, 3.45))
    m.add("e", STEEL, cyl(tx, ty, 0.90, 2.0, 2.2), cyl(tx, ty, 0.90, 3.2, 3.45))
    m.add("e", SNOW if m.snow else slate, cyl(tx, ty, 0.92, 3.45, 3.98, r1=0.12))
    # 石炭の置き場（南東の庭）と、西の庭のドラム缶
    m.add("e", WOOD, box(3.35, 4.9, -4.5, -4.2, 0, 0.95), box(3.35, 4.9, -1.5, -1.2, 0, 0.95), box(4.62, 4.9, -4.2, -1.5, 0, 0.62))
    coal = flat("coal", (0.022, 0.023, 0.028), 0.45)
    m.add("e", coal, ex_y([(3.3, 0), (4.62, 0), (4.62, 0.35), (4.1, 0.85), (3.3, 1.05)], -4.2, -1.5))
    if m.snow:
        m.add("e", SNOW, ex_y([(3.3, 1.02), (4.1, 0.83), (4.1, 0.95), (3.3, 1.16)], -3.9, -1.8))
    m.crate("w", -4.85, -4.3, -2.6, -0.9, 0.7, WOOD)
    # 中: 作業台と輪軸
    m.add("in_w", WOOD, box(-3.7, -2.6, -2.6, -0.9, 0, 0.7))
    m.wheelsets("in_e", 2.25, -3.2, 2)


def rail_b(m):
    """鋼板の検修庫（今の電車の車庫）: 緩い切妻の折板の屋根と明かり取りの帯、会社の色の門形の枠、連なる高窓。脇に機器の箱"""
    wall = rough("panel_white", (0.62, 0.64, 0.62), 0.05, 2.0, 0.10, streak=0.10)
    base = rough("base_grey", (0.24, 0.25, 0.26), 0.08, 2.6, 0.10)
    roof = rough("roof_green", (0.17, 0.30, 0.27), 0.07, 1.6, 0.14)
    rib = flat("roof_green_rib", (0.115, 0.215, 0.195), 0.6)
    trim = flat("trim_grey", (0.42, 0.44, 0.45), 0.6)
    sky = flat("skylight", (0.52, 0.64, 0.66), 0.3)
    pave = rough("pave", (0.37, 0.37, 0.355), 0.10, 3.0, 0.14)
    w, y1 = 4.15, 4.8
    curve = [(-w - 0.25, 2.96), (0, 3.80), (w + 0.25, 2.96)]
    m.yard(pave)
    m.inside(-w + 0.3, w - 0.3, y1 - 0.3)
    gable = [(-w, height(curve, -w)), (0, 3.80), (w, height(curve, w))]
    for side, y in (("s", FRONT), ("n", y1)):
        m.end_wall(side, wall, gable, plane=y, door=side == "s")
        for a, b in (((-w, -m.dw), (m.dw, w)) if side == "s" else ((-w, w),)):
            m.add(side, base, fbox(side, y, a, b, 0, 0.75, 0, 0.05))
    # 口の枠（会社の色）と、開いた引き戸
    frame = company("frame", 0.42)
    for sx in (-1, 1):
        a, b = sorted((sx * m.dw, sx * (m.dw + 0.5)))
        m.add("s", frame, fbox("s", FRONT, a, b, 0, m.dh, 0, 0.1))
        a, b = sorted((sx * (m.dw + 0.55), sx * (m.dw + 1.75)))
        m.add("s", trim, fbox("s", FRONT, a, b, 0.1, 2.75, 0, 0.07))
        m.add("s", GLASS, fbox("s", FRONT, a + 0.25, b - 0.25, 1.55, 2.4, 0.03, 0.09))
    m.add("s", frame, fbox("s", FRONT, -m.dw, m.dw, m.dh + 0.04, m.dh + 0.26, 0, 0.1))
    # 側と裏: 連なる高窓、腰の帯、軒の下の会社の色の帯
    for side, plane, u0, u1 in (("e", w, S, y1), ("w", w, S, y1), ("n", y1, -w, w)):
        if side != "n":
            m.add(side, wall, fbox(side, plane, S + 0.3, y1 - 0.3, -0.1, 2.98, -0.3, 0))
            m.add(side, base, fbox(side, plane, S, y1, 0, 0.75, 0, 0.05))
        m.add(side, company("band", 0.36), fbox(side, plane, u0, u1, 2.45, 2.82, 0, 0.06))
        n = 3
        for k in range(n):
            c = u0 + (u1 - u0) * (k + 0.5) / n
            m.window(side, plane, c, (u1 - u0) / n - 0.85, 1.2, 2.12, lit=k == (1 if side != "w" else 0) or (side == "n" and k == 2), frame=trim, fr=0.16, bars=1)
    m.add("n", trim, fbox("n", y1, -0.55, 0.55, 0, 1.0, 0.03, 0.06))
    # 屋根: 折板の山、明かり取り 3 本、棟の換気
    _roof(m, roof, curve, S + 0.02, y1 - 0.02, thick=0.12, snow=0.10)
    m.ribs(SNOW_LOW if m.snow else rib, curve, S + 0.02, y1 - 0.02, 0.97, 0.28, 0.25 if m.snow else 0.17)
    for y in (-3.0, 0.0, 3.0):
        for sx in (-1, 1):
            seg = sorted(((sx * 1.25, height(curve, sx * 1.25)), (sx * 3.7, height(curve, sx * 3.7))))
            m.add("roof", sky, shell(seg, y - 0.42, y + 0.42, 0.05, 0.27 if m.snow else 0.21))
    ridge = [(-0.5, 3.80), (0.5, 3.80)]
    m.add("roof", trim, shell(ridge, S + 0.9, y1 - 0.9, 0, 0.18))
    m.add("roof", SNOW if m.snow else trim, shell(ridge, S + 0.8, y1 - 0.8, 0.18, 0.25))
    # 両脇の細い庭: 機器の箱・黄色の手すり・配管
    for tag, s in (("e", 1), ("w", -1)):
        def b(x0, x1, *r):
            lo, hi = sorted((s * x0, s * x1))
            return box(lo, hi, *r)
        for k, y in enumerate((-3.9, -2.7)):
            m.add(tag, flat("cubicle", (0.60, 0.66, 0.58), 0.6), b(4.35, 4.92, y, y + 0.95, 0, 1.0))
            m.add(tag, SNOW if m.snow else base, b(4.3, 4.95, y - 0.04, y + 0.99, 1.0, 1.12))
        for y in (0.4, 1.9, 3.4):
            m.add(tag, YELLOW, b(4.6, 4.88, y - 0.14, y + 0.14, 0, 0.75))
        m.add(tag, YELLOW, b(4.6, 4.88, 0.4, 3.4, 0.58, 0.86))
    # 中: 黄色の作業台と輪軸
    m.add("in_w", YELLOW, box(-3.6, -2.5, -4.2, -1.4, 0.62, 0.9))
    m.add("in_w", STEEL, box(-3.5, -2.6, -4.1, -1.5, 0, 0.62))
    m.wheelsets("in_e", 2.75, -4.0, 3)


def rail_c(m):
    """のこぎり屋根の工場形の車庫: 口の上と屋根に 3 段の明かり取り。漆喰の壁に縦長の鋼の窓。脇に枕木の山"""
    wall = rough("plaster", (0.64, 0.58, 0.44), 0.07, 2.2, 0.16, streak=0.16, grime=0.22, grime_z=(0.0, 1.0))
    pil = rough("plaster_pier", (0.50, 0.44, 0.33), 0.06, 2.4, 0.08)
    roof = rough("roof_rust", (0.30, 0.135, 0.085), 0.14, 1.8, 0.16)
    rib = flat("roof_rust_rib", (0.20, 0.085, 0.055), 0.8)
    green = flat("steel_green", (0.10, 0.23, 0.18), 0.6)
    yard = rough("cinder", (0.22, 0.205, 0.185), 0.20, 3.2, 0.12)
    w, y1 = 4.15, 4.8
    lo, hi = 2.92, 3.87
    n, pitch = 3, (y1 - S) / 3
    m.yard(yard)
    m.inside(-w + 0.3, w - 0.3, y1 - 0.3)
    m.end_wall("s", wall, [(-w, hi - 0.05), (w, hi - 0.05)], door=True)
    m.end_wall("n", wall, [(-w, lo), (w, lo)], plane=y1)
    prof = []
    for k in range(n):
        y = S + pitch * k
        prof += [(y, hi - 0.02), (y + pitch, lo - 0.02)]
    for side in "ew":
        m.add(side, wall, fpoly(side, w, [(y1 - 0.3, -0.1), (S + 0.3, -0.1), (S + 0.3, hi - 0.1)] + prof[1:-1] + [(y1 - 0.3, lo)], -0.3, 0))
    # 屋根 3 段（低い側が奥）と、南を向く明かり取り
    for k in range(n):
        y = S + pitch * k
        slope = [(y - (0.0 if k else 0.05), hi - 0.06), (y + pitch, lo - 0.06 - (0.0 if k < n - 1 else 0.03))]
        m.add("roof", roof, shell(slope, -w - 0.2, w + 0.2, 0, 0.14, along="x"))
        if m.snow:
            m.add("roof", SNOW, shell([(slope[0][0] + 0.12, slope[0][1]), slope[1]], -w - 0.14, w + 0.14, 0.14, 0.24, along="x"))
        for j in range(8):
            x = -w - 0.2 + (2 * w + 0.12) * j / 7
            m.add("roof", SNOW_LOW if m.snow else rib, shell(slope, x, x + 0.28, 0, 0.27 if m.snow else 0.19, along="x"))
        tag = "s" if k == 0 else "roof"
        zb = m.dh + 0.06 if k == 0 else lo - 0.05
        m.add(tag, green, box(-w, w, y - 0.03, y + 0.1, zb, hi))
        for j in range(5):
            a = -w + 0.2 + (2 * w - 0.2) * j / 5
            m.add(tag, LIT if (j + k) % 5 in (1, 3) else SKY, box(a, a + (2 * w - 0.2) / 5 - 0.24, y - 0.08, y, zb + 0.13, hi - 0.10))
    # 会社の色の帯と、口の両脇の折れ戸
    m.add("n", company("band_c", 0.36), fbox("n", y1, -w, w, 2.52, 2.88, 0, 0.1))
    for sx in (-1, 1):
        for k in range(2):
            a, b = sorted((sx * (m.dw + 0.12 + 0.85 * k), sx * (m.dw + 0.80 + 0.85 * k)))
            m.add("s", company("leaf", 0.33), fbox("s", FRONT, a, b, 0.1, 3.1, 0, 0.08))
            m.add("s", GLASS, fbox("s", FRONT, a + 0.17, b - 0.17, 1.8, 2.7, 0.03, 0.095))
    # 側と裏の縦長の窓
    for side, plane, u0, u1, k0 in (("e", w, S, y1, 3), ("w", w, S, y1, 3), ("n", y1, -w, w, 3)):
        step = (u1 - u0) / k0
        for k in range(k0 + 1):
            u = min(max(u0 + step * k, u0 + 0.24), u1 - 0.24)
            m.add(side, pil, fbox(side, plane, u - 0.24, u + 0.24, 0, lo - 0.05, 0, 0.09))
            if k < k0:
                m.window(side, plane, u0 + step * (k + 0.5), step - 1.25, 0.9, 2.25, lit=k == (1 if side == "e" else 2), frame=green, fr=0.16, bars=1)
        m.add(side, pil, fbox(side, plane, u0, u1, 0, 0.42, 0, 0.09))
    # 庭: 枕木の山・輪軸・消火栓
    for tag, s in (("e", 1), ("w", -1)):
        for k in range(3):
            lo_x, hi_x = sorted((s * 4.36, s * 4.92))
            m.add(tag, WOOD if k % 2 == 0 else flat("sleeper_dark", (0.10, 0.065, 0.04), 0.9), box(lo_x, hi_x, -4.3 + 0.1 * k, -1.9 - 0.1 * k, 0.3 * k, 0.3 * k + 0.3))
        if m.snow:
            m.add(tag, SNOW, box(*sorted((s * 4.36, s * 4.92)), -4.0, -2.2, 0.9, 1.02))
        m.drums(tag, s * 4.6, 2.2, (IRON, RED), dy=0.8, r=0.3)
    m.add("in_w", WOOD, box(-3.6, -2.5, -3.6, -1.2, 0, 0.75))
    m.wheelsets("in_e", 2.75, -4.0, 3)


# ================================================================ 道路
def _pump(m, tag, x, y, body):
    """給油機: 白い台に色の胴、黒い表示"""
    m.add(tag, body, box(x - 0.24, x + 0.24, y - 0.34, y + 0.34, 0.15, 1.15))
    m.add(tag, WHITE, box(x - 0.27, x + 0.27, y - 0.37, y + 0.37, 1.15, 1.5))
    m.add(tag, RUBBER, fbox("e", x + 0.24, y - 0.2, y + 0.2, 0.62, 0.95, 0, 0.05), fbox("s", -(y - 0.34), x - 0.14, x + 0.14, 0.62, 0.95, 0, 0.05))


def road_a(m):
    """かまぼこ屋根の車庫と給油所: 半円の波板の屋根、妻の大きい窓、東に会社の色の屋根の給油場、西に差し掛けの整備室"""
    wall = rough("cream", (0.70, 0.62, 0.42), 0.05, 2.2, 0.12, streak=0.10, grime=0.18, grime_z=(0.0, 0.9))
    trim = flat("trim_brown", (0.20, 0.13, 0.085), 0.7)
    roof = rough("galva", (0.44, 0.49, 0.52), 0.07, 1.8, 0.16)
    rib = flat("galva_rib", (0.29, 0.33, 0.36), 0.5)
    lean = rough("lean_roof", (0.26, 0.29, 0.31), 0.08, 2.0, 0.12)
    xh, y1 = 3.45, 4.75
    curve = arc(xh + 0.22, 3.92, 2.75)
    inner = [(x, z) for x, z in curve if abs(x) < xh]
    inner = [(-xh, height(curve, -xh))] + inner + [(xh, height(curve, xh))]
    m.paving(ASPHALT, xh - 0.3, y1 - 0.3)
    m.inside(-xh + 0.3, xh - 0.3, y1 - 0.3, z=2.2)
    for side, y in (("s", FRONT), ("n", y1)):
        m.end_wall(side, wall, inner, plane=y, door=side == "s")
        a, b = (-y - 0.06, -y + 0.3) if side == "s" else (y - 0.3, y + 0.06)
        m.add(side, SNOW if m.snow else trim, shell(curve, a, b, -0.10, 0.14))
    frame = company("frame_r", 0.36)
    for sx in (-1, 1):
        m.add("s", frame, fbox("s", FRONT, *sorted((sx * m.dw, sx * (m.dw + 0.36))), 0, m.dh - 0.08, 0, 0.09))
    arch_top = [(x, z - 0.12) for x, z in curve if abs(x) < m.dw]
    m.add("s", frame, fpoly("s", FRONT, [(m.dw, m.dh), (-m.dw, m.dh)] + arch_top, 0, 0.09))
    # 裏の妻の窓: 3 つに割った大きい窓と、腰の帯
    for k, u in enumerate((-2.0, 0.0, 2.0)):
        m.window("n", y1, u, 1.35, 1.1, 2.6 if k != 1 else 3.1, lit=k != 0, frame=WHITE, fr=0.18, bars=1)
    m.add("n", trim, fbox("n", y1, -xh, xh, 0, 0.4, 0, 0.07))
    # 側壁
    for side in "ew":
        m.add(side, wall, fbox(side, xh, S + 0.3, y1 - 0.3, -0.1, 2.8, -0.3, 0))
        m.add(side, trim, fbox(side, xh, S, y1, 0, 0.4, 0, 0.06))
    for k, u in enumerate((0.9, 2.3, 3.7)):
        m.window("e", xh, u, 0.75, 1.05, 1.95, lit=k == 1, frame=WHITE, fr=0.18, bars=0)
    # 屋根: 波板の山
    _roof(m, roof, curve, S + 0.28, y1 - 0.28, thick=0.06, snow=0.075)
    m.ribs(SNOW_LOW if m.snow else rib, curve, S + 0.5, y1 - 0.5, 0.95, 0.28, 0.155 if m.snow else 0.12)
    # 給油場（東）: 平らな屋根・柱・給油機 2 台・黄色の縁の島
    m.add("e", STEEL, box(4.25, 4.53, -4.45, -4.17, 0, 2.2), box(4.25, 4.53, -0.75, -0.47, 0, 2.2))
    m.add("e", company("canopy", 0.40), box(3.5, 4.96, -4.88, -0.05, 2.2, 2.62))
    m.add("e", SNOW if m.snow else WHITE, box(3.62, 4.84, -4.76, -0.17, 2.62, 2.74 if m.snow else 2.66))
    m.add("e", YELLOW, box(3.95, 4.85, -4.1, -0.85, 0, 0.15))
    for y in (-3.2, -1.7):
        _pump(m, "e", 4.4, y, RED)
    m.drums("e", 4.3, 2.2, (flat("oil_green", (0.05, 0.22, 0.13), 0.6), RED, IRON), dy=0.78, r=0.33)
    # 整備室（西の差し掛け）と、その前のタイヤ
    m.add("w", wall, box(-4.85, -xh, -2.3, 4.5, -0.1, 1.95))
    m.add("w", trim, box(-4.91, -xh, -2.36, 4.56, 0, 0.36))
    slope = [(-4.98, 1.92), (-xh, 2.40)]
    m.add("roof", lean, shell(slope, -2.45, 4.65, 0, 0.13))
    if m.snow:
        m.add("roof", SNOW, shell(slope, -2.38, 4.58, 0.13, 0.25))
    for k, u in enumerate((-1.2, 0.7, 2.6)):
        if k == 1:
            m.add("w", company("shutter", 0.40), fbox("w", 4.85, u - 0.75, u + 0.75, 0.1, 1.6, 0, 0.07))
            m.add("w", STEEL, fbox("w", 4.85, u - 0.75, u + 0.75, 0.75, 1.0, 0.03, 0.09))
        else:
            m.window("w", 4.85, u, 0.95, 0.8, 1.5, lit=k == 2, frame=WHITE, fr=0.16, bars=0)
    m.tyres("w", -4.25, -3.1, 4, r=0.5)
    m.tyres("w", -4.25, -4.2, 2, r=0.5)
    # 中: リフトの柱と工具の棚
    m.add("in_w", RED, box(-3.05, -2.6, -3.4, -2.2, 0, 1.1))
    m.add("in_w", YELLOW, box(-3.05, -2.7, -1.9, -1.5, 0, 1.4))
    m.add("in_e", RED, box(2.6, 3.05, -3.4, -2.2, 0, 1.1))


def road_b(m):
    """高い中央と低い両翼の整備工場: 中央に連なる高窓、両翼に会社の色の巻き上げ戸 3 つずつ。前庭の角にタイヤと看板柱"""
    metal = rough("navy_metal", (0.075, 0.105, 0.15), 0.10, 2.0, 0.12)
    wall = rough("white_wall", (0.68, 0.68, 0.65), 0.05, 2.2, 0.10, streak=0.10, grime=0.20, grime_z=(0.0, 0.8))
    roof = rough("roof_pale", (0.50, 0.52, 0.52), 0.05, 1.8, 0.14)
    rib = flat("roof_pale_rib", (0.36, 0.38, 0.39), 0.6)
    wing = rough("roof_wing", (0.24, 0.26, 0.28), 0.07, 2.0, 0.14)
    wrib = flat("roof_wing_rib", (0.16, 0.175, 0.19), 0.7)
    xn, y1 = 2.75, 4.8
    ys = -3.5                                    # 翼の前の端
    m.paving(ASPHALT, xn - 0.2, y1 - 0.3)
    m.inside(-xn + 0.2, xn - 0.2, y1 - 0.3)
    top = [(-xn, 3.80), (0, 3.90), (xn, 3.80)]
    for side, y in (("s", FRONT), ("n", y1)):
        m.end_wall(side, metal, top, plane=y, door=side == "s")
    m.add("s", company("sign", 0.42), fbox("s", FRONT, -xn, xn, m.dh + 0.06, 3.86, 0, 0.09))
    for sx in (-1, 1):
        m.add("s", YELLOW, fbox("s", FRONT, *sorted((sx * m.dw, sx * (m.dw + 0.3))), 0, 1.0, 0, 0.09))
    m.mouth_lamps(z=2.7, xs=(-m.dw - 0.25, m.dw + 0.25))
    # 高窓
    for side in "ew":
        m.add(side, metal, fbox(side, xn, S + 0.3, y1 - 0.3, -0.1, 3.8, -0.3, 0))
        for k in range(5):
            u = ys + 0.95 + 1.62 * k
            m.add(side, LIT if k in (1, 2, 4) else SKY, fbox(side, xn, u - 0.62, u + 0.62, 2.98, 3.55, 0.0, 0.06))
    _roof(m, roof, [(-xn - 0.18, 3.79), (0, 3.90), (xn + 0.18, 3.79)], S - 0.05, y1 + 0.05, thick=0.10, snow=0.05)
    m.ribs(SNOW_LOW if m.snow else rib, [(-xn - 0.18, 3.79), (0, 3.90), (xn + 0.18, 3.79)], S - 0.05, y1 + 0.05, 1.4, 0.28, 0.155)
    # 翼
    for tag, s in (("e", 1), ("w", -1)):
        slope = sorted(((s * 4.98, 2.36), (s * xn, 2.78)))
        body = sorted(((s * 4.8, 2.36), (s * xn, 2.72)))
        m.add(tag, wall, ex_y([(body[1][0], -0.1), (body[0][0], -0.1)] + body, ys, 4.6))
        m.add("roof", wing, shell(slope, ys - 0.15, 4.75, 0, 0.13))
        if m.snow:
            m.add("roof", SNOW, shell(slope, ys - 0.09, 4.69, 0.13, 0.24))
        m.ribs(SNOW_LOW if m.snow else wrib, slope, ys - 0.15, 4.75, 1.35, 0.28, 0.27 if m.snow else 0.18)
        for k in range(3):
            u = ys + 1.35 + 2.7 * k
            m.add(tag, STEEL, fbox(tag, 4.8, u - 1.12, u + 1.12, 0, 2.1, 0, 0.05))
            if (k == 1) == (s > 0) and k != 2:   # 開いた口: 中が灯り、車の前が見える
                m.add(tag, LIT, fbox(tag, 4.8, u - 0.9, u + 0.9, 1.05, 1.9, 0.03, 0.08))
                m.add(tag, WHITE, fbox(tag, 4.8, u - 0.72, u + 0.72, 0.3, 1.3, 0.05, 0.12))
                m.add(tag, GLASS, fbox(tag, 4.8, u - 0.55, u + 0.55, 0.82, 1.2, 0.08, 0.14))
                m.add(tag, RUBBER, fbox(tag, 4.8, u - 0.72, u - 0.38, 0.02, 0.32, 0.05, 0.13), fbox(tag, 4.8, u + 0.38, u + 0.72, 0.02, 0.32, 0.05, 0.13))
            else:
                m.add(tag, company("wing_shutter", 0.40), fbox(tag, 4.8, u - 0.9, u + 0.9, 0.05, 1.9, 0.03, 0.08))
                m.add(tag, company("wing_shutter_lo", 0.20), fbox(tag, 4.8, u - 0.9, u + 0.9, 0.55, 0.83, 0.05, 0.095), fbox(tag, 4.8, u - 0.9, u + 0.9, 1.2, 1.48, 0.05, 0.095))
        # 翼の前の壁の窓と、前庭
        m.window("s", -ys, s * 3.8, 1.0, 1.05, 1.85, lit=s < 0, frame=WHITE, fr=0.16, bars=0, tag=tag)
        m.window("n", 4.6, s * 3.8, 1.0, 1.05, 1.85, lit=s > 0, frame=STEEL, fr=0.16, bars=0, tag="n")
        m.tyres(tag, s * 4.35, -4.3, 3, r=0.52)
        m.tyres(tag, s * 3.3, -4.3, 2, r=0.45)
    # 裏の妻
    for k, u in enumerate((-1.3, 1.3)):
        m.window("n", y1, u, 1.5, 1.5, 2.7, lit=k == 0, frame=WHITE, fr=0.16, bars=1)
    m.add("n", company("sign_n", 0.42), fbox("n", y1, -xn, xn, 3.3, 3.78, 0, 0.07))
    m.add("in_w", RED, box(-2.5, -2.35, -3.6, -2.2, 0, 1.0))


def road_c(m):
    """屋上駐車場の営業所: コンクリートの平屋根に白線と車、角に階段室と会社の色の看板塔。1 階はガラスの事務所"""
    conc = rough("concrete", (0.52, 0.51, 0.47), 0.08, 2.4, 0.18, streak=0.18, grime=0.18, grime_z=(0.0, 0.8))
    deck = rough("deck", (0.20, 0.205, 0.21), 0.09, 2.6, 0.12)
    line = flat("deck_line", (0.80, 0.80, 0.76), 0.7)
    dark = flat("frame_dark", (0.09, 0.095, 0.10), 0.6)
    w, y1, z = 4.7, 4.8, 3.42
    m.paving(ASPHALT, w - 0.3, y1 - 0.3)
    m.inside(-w + 0.3, w - 0.3, y1 - 0.3)
    for side, y in (("s", FRONT), ("n", y1)):
        m.end_wall(side, conc, [(-w, 3.74), (w, 3.74)], plane=y, door=side == "s", thick=0.34)
    for side in "ew":
        m.add(side, conc, fbox(side, w, S + 0.3, y1 - 0.3, -0.1, 3.74, -0.34, 0))
    m.add("roof", SNOW_LOW if m.snow else deck, box(-w + 0.3, w - 0.3, S + 0.3, y1 - 0.3, z - 0.1, z))
    if m.snow:
        for s, geo in (("s", box(-w, w, S - 0.03, S + 0.34, 3.74, 3.84)), ("n", box(-w, w, y1 - 0.34, y1 + 0.03, 3.74, 3.84)),
                       ("e", box(w - 0.34, w, S + 0.34, y1 - 0.34, 3.74, 3.84)), ("w", box(-w, -w + 0.34, S + 0.34, y1 - 0.34, 3.74, 3.84))):
            m.add(s, SNOW, geo)
    # 口の枠と、1 階の窓・会社の色の帯
    frame = company("frame_c", 0.42)
    m.add("s", frame, fbox("s", FRONT, -w, w, m.dh + 0.08, 3.64, 0, 0.09))
    for sx in (-1, 1):
        m.add("s", dark, fbox("s", FRONT, *sorted((sx * m.dw, sx * (m.dw + 0.3))), 0, m.dh, 0, 0.09))
        m.window("s", FRONT, sx * 3.6, 1.2, 0.9, 2.5, lit=sx < 0, frame=dark, fr=0.16, bars=0)
    for side, plane, u0, u1 in (("e", w, S, y1), ("w", w, S, y1), ("n", y1, -w, w)):
        m.add(side, frame, fbox(side, plane, u0, u1, m.dh + 0.02, 3.62, 0, 0.07))
        for k in range(4):
            c = u0 + (u1 - u0) * (k + 0.5) / 4
            m.window(side, plane, c, 1.55, 0.9, 2.5, lit=k in (1, 2), frame=dark, fr=0.16, bars=1)
    # 屋上: 白線と車。階段室
    if not m.snow:
        for k in range(5):
            y = -3.9 + 1.55 * k
            m.add("roof", line, box(-4.3, -1.9, y - 0.14, y + 0.14, z, z + 0.015), box(1.9, 4.3, y - 0.14, y + 0.14, z, z + 0.015))
    cars = ((-3.1, 0, flat("car_white", (0.75, 0.76, 0.76), 0.4)), (-3.1, 2, flat("car_red", (0.50, 0.05, 0.04), 0.4)),
            (3.1, 0, flat("car_yellow", (0.75, 0.50, 0.05), 0.4)), (3.1, 1, flat("car_blue", (0.05, 0.14, 0.36), 0.4)), (-3.1, 3, flat("car_silver", (0.42, 0.44, 0.47), 0.4)))
    for x, k, mat in cars:
        y = -3.9 + 1.55 * (k + 0.5)
        m.add("roof", mat, box(x - 1.0, x + 1.0, y - 0.45, y + 0.45, z + 0.08, z + 0.38))
        m.add("roof", GLASS, box(x - 0.6, x + 0.55, y - 0.40, y + 0.40, z + 0.38, z + 0.56))
        m.add("roof", SNOW if m.snow else mat, box(x - 0.45, x + 0.4, y - 0.36, y + 0.36, z + 0.56, z + 0.62))
    m.add("roof", conc, box(2.5, 4.3, 2.7, 4.4, z, 3.94))
    m.add("roof", SNOW if m.snow else frame, box(2.4, 4.4, 2.6, 4.5, 3.92, 4.05))
    m.add("roof", LIT, box(2.8, 3.7, 2.63, 2.7, z + 0.08, 3.82))
    for x in (-0.6, 0.6):                    # 空調の室外機
        m.add("roof", WHITE, box(x - 0.45, x + 0.45, 3.2, 4.1, z, 3.86))
        m.add("roof", SNOW if m.snow else IRON, cyl(x, 3.65, 0.32, 3.86, 3.89))
    m.add("in_w", RED, box(-4.0, -3.2, -3.6, -2.0, 0, 1.0))


# ================================================================ 残りの 5 種
def tram_a(m):
    """街なかの電車庫: 白い壁と赤い瓦の屋根。正面は段の付いた看板の壁で、腰に会社の色のタイル。脇に街灯と植え込み"""
    wall = rough("stucco", (0.74, 0.71, 0.62), 0.05, 2.2, 0.12, streak=0.10)
    stone = rough("stone_t", (0.50, 0.47, 0.41), 0.07, 2.4, 0.08)
    tile = rough("tile_red", (0.42, 0.125, 0.06), 0.12, 2.2, 0.14)
    rib = flat("tile_red_rib", (0.29, 0.08, 0.04), 0.8)
    wood = flat("frame_teak", (0.17, 0.085, 0.04), 0.7)
    hedge = rough("hedge", (0.05, 0.13, 0.03), 0.30, 3.0, 0.10)
    pave = rough("pave_t", (0.42, 0.38, 0.33), 0.09, 3.0, 0.12)
    w, y1 = 3.6, 4.7
    m.yard(pave)
    m.inside(-w + 0.3, w - 0.3, y1 - 0.3)
    front = [(-w - 0.1, 3.22), (-2.51, 3.22), (-2.5, 3.62), (-1.31, 3.62), (-1.3, 3.92), (1.3, 3.92), (1.31, 3.62), (2.5, 3.62), (2.51, 3.22), (w + 0.1, 3.22)]
    curve = [(-w - 0.4, 2.62), (0, 3.58), (w + 0.4, 2.62)]
    m.end_wall("s", wall, front, door=True)
    m.end_wall("n", wall, [(-w, height(curve, -w)), (0, 3.62), (w, height(curve, w))], plane=y1)
    for a, b, z in ((-w - 0.16, -2.5, 3.2), (-2.56, -1.3, 3.6), (-1.36, 1.36, 3.9), (1.3, 2.56, 3.6), (2.5, w + 0.16, 3.2)):
        m.add("s", SNOW if m.snow else stone, box(a, b, S - 0.09, S + 0.36, z, z + 0.16))
    blue = company("tile_t", 0.36)
    for sx in (-1, 1):
        a, b = sorted((sx * (m.dw + 0.3), sx * (w + 0.1)))
        m.add("s", blue, fbox("s", FRONT, a, b, 0, 1.0, 0, 0.08))
        m.add("s", stone, fbox("s", FRONT, *sorted((sx * m.dw, sx * (m.dw + 0.3))), 0, m.dh, 0, 0.09))
        m.window("s", FRONT, sx * 2.82, 0.8, 1.35, 2.6, lit=sx > 0, frame=wood, fr=0.16, round_top=0.35, bars=0)
    m.add("s", stone, fbox("s", FRONT, -m.dw - 0.3, m.dw + 0.3, m.dh, m.dh + 0.26, 0, 0.09))
    for side, plane, u0, u1, k0 in (("e", w, S, y1, 4), ("w", w, S, y1, 4), ("n", y1, -w, w, 3)):
        if side != "n":
            m.add(side, wall, fbox(side, plane, S + 0.3, y1 - 0.3, -0.1, 2.72, -0.3, 0))
        m.add(side, blue, fbox(side, plane, u0, u1, 0, 0.72, 0, 0.07))
        for k in range(k0):
            u = u0 + (u1 - u0) * (k + 0.5) / k0
            m.window(side, plane, u, 1.15, 1.05, 2.3, lit=k % 2 == (side == "e"), frame=wood, fr=0.18, round_top=0.45, bars=1)
    _roof(m, tile, curve, S + 0.32, y1 + 0.12, thick=0.13)
    m.ribs(SNOW_LOW if m.snow else rib, curve, S + 0.5, y1 + 0.12, 0.95, 0.28, 0.27 if m.snow else 0.18)
    m.add("roof", SNOW if m.snow else rib, box(-0.22, 0.22, S + 0.32, y1 + 0.12, 3.66, 3.86))
    for tag, s in (("e", 1), ("w", -1)):
        a, b = sorted((s * 4.15, s * 4.85))
        m.add(tag, stone, box(a, b, -3.2, 3.9, 0, 0.3))
        for k in range(4):
            m.add(tag, SNOW if m.snow else hedge, box(a + 0.06, b - 0.06, -3.05 + 1.75 * k, -1.65 + 1.75 * k, 0.3, 0.85))
        m.add(tag, STEEL, cyl(s * 4.45, -4.3, 0.15, 0, 2.7, n=8))
        m.add(tag, LAMP, cyl(s * 4.45, -4.3, 0.30, 2.7, 3.15, n=8))
        m.add(tag, SNOW if m.snow else STEEL, cyl(s * 4.45, -4.3, 0.36, 3.15, 3.35, r1=0.1, n=8))
    m.add("in_w", wood, box(-3.1, -2.4, -3.6, -1.2, 0, 0.8))


def narrow_a(m):
    """板張りの小さい庫: 腰折れのさびたトタンの屋根、縦張りの板。東に丸太の山、西に木の台の水槽"""
    board = rough("board", (0.27, 0.155, 0.08), 0.14, 2.6, 0.16, streak=0.22, streak_scale=5.0)
    batten = flat("board_batten", (0.17, 0.092, 0.045), 0.9)
    tin = rough("tin_rust", (0.33, 0.17, 0.10), 0.20, 1.6, 0.22)
    rib = flat("tin_rust_rib", (0.21, 0.095, 0.055), 0.7)
    dirt = rough("dirt", (0.235, 0.185, 0.125), 0.18, 3.0, 0.12)
    w, y1 = 2.95, 4.5
    curve = [(-w - 0.32, 2.05), (-2.2, 3.18), (0, 3.80), (2.2, 3.18), (w + 0.32, 2.05)]
    wallc = [(-w, height(curve, -w)), (-2.2, 3.18), (0, 3.80), (2.2, 3.18), (w, height(curve, w))]
    m.yard(dirt)
    m.inside(-w + 0.3, w - 0.3, y1 - 0.3)
    for side, y in (("s", FRONT), ("n", y1)):
        m.end_wall(side, board, wallc, plane=y, door=side == "s")
        a, b = (-y - 0.09, -y + 0.12) if side == "s" else (y - 0.12, y + 0.09)
        m.add(side, company("barge", 0.42), shell(wallc, a, b, -0.22, 0.10))
    for u in (-2.75, -1.95, -1.15, -0.35, 0.45, 1.25, 2.05, 2.75):
        m.add("n", batten, fbox("n", y1, u - 0.14, u + 0.14, 0, height(wallc, u) - 0.2, 0, 0.06))
    m.window("n", y1, -1.0, 0.9, 1.2, 2.2, lit=True, frame=WHITE, fr=0.18, bars=0)
    m.window("n", y1, 1.0, 0.9, 1.2, 2.2, frame=WHITE, fr=0.18, bars=0)
    # 口: 太い木の枠と、開いた板戸（会社の色の筋かい）
    for sx in (-1, 1):
        a, b = sorted((sx * (m.dw + 0.02), sx * (w + 0.02)))
        m.add("s", WOOD, fbox("s", FRONT, a, b, 0.1, 2.7, 0, 0.08))
        for z in (0.45, 1.35, 2.25):
            m.add("s", company("strap", 0.36), fbox("s", FRONT, a, b, z, z + 0.3, 0.05, 0.095))
    for side in "ew":
        m.add(side, board, fbox(side, w, S + 0.3, y1 - 0.3, -0.1, 2.35, -0.3, 0))
        for k in range(10):
            u = S + 0.14 + (y1 - S - 0.28) * k / 9
            m.add(side, batten, fbox(side, w, u - 0.14, u + 0.14, 0, 2.2, 0, 0.06))
        for k, u in enumerate((-2.8, 0.0, 2.8)):
            m.window(side, w, u, 0.95, 0.95, 1.75, lit=(k == 1) == (side == "e"), frame=WHITE, fr=0.18, bars=1)
    _roof(m, tin, curve, S + 0.02, y1 + 0.2, thick=0.10)
    m.ribs(SNOW_LOW if m.snow else rib, curve, S + 0.1, y1 + 0.2, 0.92, 0.28, 0.24 if m.snow else 0.155)
    # 煙突
    m.add("roof", STEEL, cyl(1.3, 2.4, 0.2, 3.3, 3.98, n=8))
    # 東: 丸太の山
    log = rough("log", (0.36, 0.22, 0.11), 0.14, 3.0, 0.10)
    cut = flat("log_cut", (0.62, 0.45, 0.25), 0.8)
    for k, (x, z) in enumerate(((3.72, 0.32), (4.38, 0.32), (4.05, 0.88))):
        for y0, y2, mat in ((-4.2, -1.0, log), (-4.26, -4.18, cut)):
            m.add("e", mat, ex_y([(x + 0.33 * math.cos(math.pi * i / 5), z + 0.33 * math.sin(math.pi * i / 5)) for i in range(10)], y0, y2))
    if m.snow:
        m.add("e", SNOW, box(3.85, 4.25, -4.1, -1.1, 1.18, 1.3))
    m.drums("e", 4.0, 1.2, (IRON, RED, IRON), dy=0.85, r=0.36)
    # 西: 木の台の水槽と枕木
    for dx in (-0.55, 0.55):
        for dy in (-0.55, 0.55):
            m.add("w", batten, box(-4.05 + dx - 0.15, -4.05 + dx + 0.15, 2.6 + dy - 0.15, 2.6 + dy + 0.15, 0, 1.5))
    m.add("w", WOOD, cyl(-4.05, 2.6, 0.85, 1.5, 2.75))
    m.add("w", STEEL, cyl(-4.05, 2.6, 0.89, 1.72, 2.0))
    m.add("w", SNOW if m.snow else rib, cyl(-4.05, 2.6, 0.9, 2.75, 3.2, r1=0.1))
    for k in range(3):
        m.add("w", WOOD if k % 2 else batten, box(-4.75, -3.5, -3.8, -1.4, 0.28 * k, 0.28 * k + 0.28))
    m.add("in_w", WOOD, box(-2.5, -2.0, -3.4, -1.6, 0, 0.7))


def monorail_a(m):
    """外に門形の骨を見せた、角の丸い庫: 白い殻に濃い骨 5 本、横に連なる窓の帯。会社の色は口の輪と腰の帯"""
    skin = rough("skin_white", (0.68, 0.70, 0.70), 0.04, 1.8, 0.10)
    bone = flat("bone", (0.20, 0.235, 0.27), 0.5)
    base = rough("base_m", (0.36, 0.365, 0.36), 0.08, 2.4, 0.12)
    pave = rough("pave_m", (0.40, 0.40, 0.385), 0.09, 3.0, 0.12)
    w, y1 = 4.35, 4.75
    curve = [(-w, 2.45), (-w + 0.25, 3.05), (-w + 0.85, 3.50), (-w + 1.75, 3.72), (0, 3.80), (w - 1.75, 3.72), (w - 0.85, 3.50), (w - 0.25, 3.05), (w, 2.45)]
    m.yard(pave)
    m.inside(-w + 0.3, w - 0.3, y1 - 0.3)
    for side, y in (("s", FRONT), ("n", y1)):
        m.end_wall(side, skin, curve, plane=y, door=side == "s")
        a, b = (-y - 0.08, -y + 0.3) if side == "s" else (y - 0.3, y + 0.08)
        m.add(side, bone, shell(curve, a, b, -0.16, 0.12))
    ring = company("ring", 0.42)
    for sx in (-1, 1):
        m.add("s", ring, fbox("s", FRONT, *sorted((sx * m.dw, sx * (m.dw + 0.5))), 0, m.dh, 0, 0.09))
        m.window("s", FRONT, sx * 3.35, 1.0, 1.1, 2.3, lit=sx < 0, frame=bone, fr=0.16, bars=0)
    m.add("s", ring, fbox("s", FRONT, -m.dw - 0.5, m.dw + 0.5, m.dh + 0.05, m.dh + 0.30, 0, 0.09))
    for side, plane, u0, u1 in (("e", w, S, y1), ("w", w, S, y1), ("n", y1, -w, w)):
        if side != "n":
            m.add(side, skin, fbox(side, plane, S + 0.3, y1 - 0.3, -0.1, 2.5, -0.3, 0))
        m.add(side, base, fbox(side, plane, u0, u1, 0, 0.5, 0, 0.06))
        m.add(side, ring, fbox(side, plane, u0, u1, 0.62, 1.0, 0, 0.06))
        m.add(side, GLASS, fbox(side, plane, u0 + 0.4, u1 - 0.4, 1.32, 2.2, 0, 0.05))
        m.add(side, SKY, fbox(side, plane, u0 + 0.4, u1 - 0.4, 1.9, 2.2, 0, 0.06))
        n = 4 if side != "n" else 3
        for k in range(n):
            if k in (1, 2) and not (side == "n" and k == 2):
                a = u0 + (u1 - u0) * k / n
                m.add(side, LIT, fbox(side, plane, a + 0.3, a + (u1 - u0) / n - 0.3, 1.32, 2.2, 0, 0.07))
        for k in range(1, n):
            u = u0 + (u1 - u0) * k / n
            m.add(side, bone, fbox(side, plane, u - 0.2, u + 0.2, 0, 2.5, 0, 0.16))
    _roof(m, skin, curve, S + 0.1, y1 - 0.1, thick=0.06, snow=0.07)
    for k in range(1, 4):
        y = S + (y1 - S) * k / 4
        m.add("roof", bone, shell(curve, y - 0.2, y + 0.2, 0, 0.20))
    for k in range(4):                       # 棟の明かり取り
        y = S + (y1 - S) * (k + 0.5) / 4
        m.add("roof", flat("skylight_m", (0.16, 0.24, 0.30), 0.3), shell([(-1.1, 3.77), (0, 3.80), (1.1, 3.77)], y - 0.6, y + 0.6, 0.05, 0.18))
    m.crate("e", 4.5, 4.92, -3.4, -2.2, 0.8, flat("cubicle_m", (0.60, 0.66, 0.58), 0.6))
    m.crate("w", -4.92, -4.5, -3.4, -2.2, 0.8, flat("cubicle_m", (0.60, 0.66, 0.58), 0.6))


def maglev_a(m):
    """流線形の庫: 端から端までの白い弓形の屋根を、縦の羽根の壁が支える。棟に黒いガラスの帯（夜に灯る）、口は白い厚い輪"""
    white = rough("hull_white", (0.76, 0.78, 0.80), 0.03, 1.6, 0.07)
    fin = flat("fin", (0.60, 0.63, 0.66), 0.5)
    dark = flat("hull_dark", (0.06, 0.075, 0.095), 0.35)
    joint = flat("hull_joint", (0.50, 0.53, 0.56), 0.5)
    pave = rough("pave_g", (0.40, 0.40, 0.39), 0.08, 3.0, 0.12)
    w, y1 = 4.6, 4.8
    curve = arc(4.93, 3.88, 2.55, n=14)
    wallc = [(-w, height(curve, -w))] + [(x, z) for x, z in curve if abs(x) < w] + [(w, height(curve, w))]
    m.yard(pave)
    m.inside(-w + 0.3, w - 0.3, y1 - 0.3)
    for side, y in (("s", FRONT), ("n", y1)):
        m.end_wall(side, dark, wallc, plane=y, door=side == "s")
        a, b = (-y - 0.09, -y + 0.5) if side == "s" else (y - 0.5, y + 0.09)
        m.add(side, white, shell(curve, a, b, -0.24, 0.13))
    rim = company("rim", 0.40)
    for sx in (-1, 1):
        m.add("s", white, fbox("s", FRONT, *sorted((sx * m.dw, sx * (m.dw + 0.55))), 0, m.dh, 0, 0.09))
        for k in range(2):
            u = sx * (2.95 + 0.85 * k)
            m.add("s", fin, fbox("s", FRONT, u - 0.16, u + 0.16, 0, height(wallc, u) - 0.2, 0, 0.09))
    m.add("s", rim, fbox("s", FRONT, -m.dw - 0.55, m.dw + 0.55, m.dh + 0.06, m.dh + 0.30, 0, 0.09))
    m.add("n", rim, fbox("n", y1, -w, w, 0.5, 0.95, 0, 0.07))
    for k in range(8):
        u = -w + 0.5 + (2 * w - 1.0) * k / 7
        m.add("n", fin, fbox("n", y1, u - 0.16, u + 0.16, 0, height(wallc, u) - 0.2, 0, 0.09))
        if k in (2, 3, 4) :
            m.add("n", LIT, fbox("n", y1, u + 0.24, u + (2 * w - 1.0) / 7 - 0.24, 1.3, 2.4, 0, 0.05))
    for side in "ew":
        m.add(side, dark, fbox(side, w, S + 0.3, y1 - 0.3, -0.1, 2.75, -0.3, 0))
        for k in range(9):
            u = S + 0.2 + (y1 - S - 0.4) * k / 8
            m.add(side, fin, fbox(side, w, u - 0.18, u + 0.18, 0, 2.6, 0, 0.2))
        m.add(side, rim, fbox(side, w, S, y1, 2.18, 2.58, 0, 0.24))
    _roof(m, white, curve, S + 0.1, y1 - 0.1, thick=0.08, snow=0.07)
    for k in range(1, 5):
        y = S + (y1 - S) * k / 5
        m.add("roof", SNOW_LOW if m.snow else joint, shell(curve, y - 0.14, y + 0.14, 0, 0.17 if m.snow else 0.10))
    mid = [(x, height(curve, x)) for x in (-1.0, -0.5, 0, 0.5, 1.0)]
    m.add("roof", dark, shell(mid, S + 0.7, y1 - 0.7, 0, 0.17))
    for k in range(5):
        y = S + (y1 - S) * (k + 0.5) / 5
        m.add("roof", LIT if k % 2 else SKY, shell([(-0.7, height(curve, -0.7)), (0, 3.88), (0.7, height(curve, 0.7))], y - 0.62, y + 0.62, 0, 0.185))


def canal_a(m):
    """板張りの艇庫: 緑の板葺きの緩い切妻、白い枠の窓、会社の色の破風。壁に浮き輪と櫂、口の両脇に黄色い係船柱"""
    board = rough("clap", (0.46, 0.30, 0.17), 0.10, 2.4, 0.14, streak=0.14)
    lap = flat("clap_line", (0.31, 0.19, 0.10), 0.9)
    roof = rough("shingle", (0.10, 0.20, 0.13), 0.14, 2.2, 0.16)
    rib = flat("shingle_rib", (0.06, 0.13, 0.085), 0.9)
    stone = rough("quay", (0.44, 0.43, 0.40), 0.10, 2.6, 0.12)
    w, y1 = 4.8, 4.8
    curve = [(-4.97, 3.18), (0, 3.86), (4.97, 3.18)]
    gable = [(-w, height(curve, -w)), (0, 3.86), (w, height(curve, w))]
    m.add("pave", SNOW_GROUND if m.snow else stone, box(-EDGE, -m.dw - 0.3, -EDGE, EDGE, -0.13, 0), box(m.dw + 0.3, EDGE, -EDGE, EDGE, -0.13, 0),
          box(-EDGE, EDGE, 4.3, EDGE, -0.13, 0))
    m.inside(-w + 0.3, w - 0.3, y1 - 0.3)
    for side, y in (("s", FRONT), ("n", y1)):
        m.end_wall(side, board, gable, plane=y, door=side == "s")
        a, b = (-y - 0.09, -y + 0.25) if side == "s" else (y - 0.25, y + 0.09)
        m.add(side, company("barge_c", 0.40), shell(curve, a, b, -0.24, 0.14))
    for sx in (-1, 1):
        m.add("s", WHITE, fbox("s", FRONT, *sorted((sx * m.dw, sx * (m.dw + 0.32))), 0, m.dh, 0, 0.09))
        m.add("s", YELLOW, fbox("s", FRONT, *sorted((sx * 4.35, sx * 4.75)), 0, 0.95, 0, 0.1))
        ring = [(0.40, RED), (0.17, board)]
        for r, mat in ring:
            m.add("s", mat, disc("s", FRONT, sx * 4.36, 2.0, r, 0, 0.08 if mat is RED else 0.095))
    for side, plane, u0, u1 in (("e", w, S, y1), ("w", w, S, y1), ("n", y1, -w, w)):
        if side != "n":
            m.add(side, board, fbox(side, plane, S + 0.3, y1 - 0.3, -0.1, 3.2, -0.3, 0))
        m.add(side, stone, fbox(side, plane, u0, u1, -0.05, 0.5, 0, 0.12))
        for z in (0.95, 1.55, 2.15, 2.75):
            m.add(side, lap, fbox(side, plane, u0, u1, z - 0.13, z + 0.13, 0, 0.04))
        for k in range(3):
            u = u0 + (u1 - u0) * (k + 0.5) / 3
            if k == 1:                       # 真ん中の区画: 壁に掛けた小舟と浮き輪
                m.add(side, WHITE, fpoly(side, plane, [(u - 1.25, 1.75), (u - 0.85, 1.05), (u + 0.85, 1.05), (u + 1.25, 1.75)], 0, 0.14))
                m.add(side, company("boat", 0.40), fbox(side, plane, u - 1.3, u + 1.3, 1.62, 1.95, 0, 0.17))
                for r, mat in ((0.40, RED), (0.17, WHITE)):
                    m.add(side, mat, disc(side, plane, u, 2.55, r, 0, 0.10 if mat is RED else 0.12))
            else:
                m.window(side, plane, u, 1.4, 1.15, 2.35, lit=(k == 0) == (side != "w"), frame=WHITE, fr=0.2, bars=1)
    _roof(m, roof, curve, S + 0.1, y1 - 0.1, thick=0.10, snow=0.08)
    m.ribs(SNOW_LOW if m.snow else rib, curve, S + 0.2, y1 - 0.2, 1.05, 0.28, 0.21 if m.snow else 0.145)
    m.add("roof", SNOW if m.snow else rib, box(-0.22, 0.22, S + 0.1, y1 - 0.1, 3.90, 4.05))
