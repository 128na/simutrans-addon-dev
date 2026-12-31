"""和風の旅館（#1508。catalog.RYOKAN_BUILDINGS。ADR 0053）の形。正面は -y。a・b・d は 1×1（x・y とも ±5）、c は正面を長い辺に置いた 2×1（x ±10・y ±5）。

    a = 瓦の 2 階    b = 瓦の 3 階    c = 望楼の本館と離れ・庭    d = 銅板の屋根の 2 階
部品・材質・描く流れとシートの並びは wa_parts.py。特定の旅館の写しにせず、看板に名前を入れない。
"""
import wa_materials
import wa_parts
from sheetlib import station_house as H
from sheetlib.depot_model import ROOF_SNOW, box, fbox
from wa_parts import (BENGARA, BOARD, COPPER, CREAM, CRIMSON, FLOOR, GRAVEL, INDIGO, KAWARA, MOSS, OCHRE, SASH, STOREY, TIMBER, WATER, WATER_HI,
                      Builder)

F1 = 2.42                    # 1 階の壁の高さ（木造の駅舎の軒の高さ）
SIZES = {"a": (1, 1), "b": (1, 1), "c": (2, 1), "d": (1, 1)}


def ryokan_a(m, layout):
    """A: 木造 2 階。瓦の入母屋（棟は通りと平行）、下屋の庇、切妻の車寄せに藍ののれんと提灯"""
    k = Builder(m, layout, KAWARA, CREAM)
    k.snow_roof = ROOF_SNOW
    k.yard(GRAVEL)
    x0, x1, y0, y1 = -4.0, 3.5, -1.3, 4.1
    k.patch(MOSS, -5, -2.7, -5, -1.8)
    k.patch(MOSS, 1.6, 5, -5, -1.8)
    k.path(-0.6, 1.35, -5, y0)
    f = k.body(x0, x1, y0, y1, 0, F1 + 0.1)
    k.wains(f, 0.05, 0.72)
    k.shoji("s", -y0, -3.6, -3.05, 1.12, 2.0, 1, (0,), rail=False)
    k.shoji("s", -y0, 1.9, 3.1, 1.12, 2.0, 2, (1,), rail=False)
    for s, us in (("e", (0.0, 2.7)), ("w", (0.0, 2.7))):
        for u in us:
            k.window(s, f[s][0], u, 1.3, 1.2, 2.0)
    k.window("n", y1, -2.4, 1.4, 1.2, 2.0)
    k.window("n", y1, 2.2, 1.2, 1.2, 2.0)
    H.doors(m, "n", y1, -0.7, 2, 0.8, 1.9, TIMBER, SASH)                     # 勝手口
    # 2 階
    a0, a1, b0, b1 = x0 + 0.35, x1 - 0.35, y0 + 0.35, y1 - 0.35
    z = F1 + 0.42
    top = z + STOREY - 0.05
    g = k.body(a0, a1, b0, b1, F1, top)
    k.skirt(a0, a1, b0, b1, 0.95, F1 - 0.05, 0.52, flash=0.42)
    k.shoji("s", -b0, a0 + 0.55, a1 - 0.55, z + 0.20, top - 0.40, 6, (0, 1, 3, 4))
    k.handrail("s", -b0 + 0.34, a0 + 0.35, a1 - 0.35, z, 0.50)
    for s, lit in (("e", (2, 3)), ("w", (0, 1))):
        k.shoji(s, g[s][0], b0 + 0.55, b1 - 0.55, z + 0.20, top - 0.40, 4, lit)
        k.handrail(s, g[s][0] + 0.34, b0 + 0.35, b1 - 0.35, z, 0.50)
    for u, lit in ((-2.1, (0, 1)), (1.6, (0,))):
        k.shoji("n", b1, u - 0.85, u + 0.85, z + 0.42, top - 0.42, 2, lit, rail=False)
    k.irimoya(a0 - 0.75, a1 + 0.75, b0 - 0.75, b1 + 0.72, top - 0.02, 1.45, 0.42, 0.78)
    # 玄関
    c = -0.6
    k.porch(c, 2.0, -2.95, b0 + 0.1, 2.50, 1.12, cloth=INDIGO, lamp=1.22)
    k.entrance(y0, c, 0.9, 1.98)
    k.spills += [(c, -3.1, 2.0, 1.9, 15)]
    k.toro(3.0, -2.75)
    k.pine(-3.75, -3.35, 2.9, 1.15, 5)
    k.bush(-2.75, -4.35, 0.46, 0.85, 3)
    k.bush(-4.35, -4.4, 0.42, 0.72, 8)
    k.bush(2.55, -4.25, 0.60, 1.05, 12)
    k.bush(3.75, -4.1, 0.50, 0.85, 17)
    k.rock(3.95, -3.0, 0.46, 0.62, 5)
    return k


def ryokan_b(m, layout):
    """B: 木造 3 階。階ごとに縁側と手すりが回り、障子が並ぶ。入母屋の妻を通りに向け、玄関は唐破風"""
    k = Builder(m, layout, KAWARA, CREAM)
    k.snow_roof = ROOF_SNOW
    k.yard(GRAVEL)
    k.path(0.0, 1.35, -5, -2.3)
    k.patch(MOSS, -5, -2.5, -5, -2.7)
    k.patch(MOSS, 2.5, 5, -5, -2.7)
    x0, x1, y0, y1 = -3.65, 3.65, -1.9, 4.1
    f = k.body(x0, x1, y0, y1, 0, F1 + 0.1, BOARD)
    k.shoji("s", -y0, -3.2, -2.1, 0.62, 1.96, 2, (0, 1))
    k.shoji("s", -y0, 2.1, 3.2, 0.62, 1.96, 2, (0, 1))
    for s, lit in (("e", (1, 2, 4)), ("w", (0, 2, 3))):
        k.shoji(s, f[s][0], y0 + 0.6, y1 - 0.6, 0.62, 1.96, 5, lit)
    k.lattice("n", y1, -2.2, 1.86, 0.85, 1.95)
    k.lattice("n", y1, 2.2, 1.86, 0.85, 1.95)
    H.doors(m, "n", y1, -0.6, 2, 0.8, 1.9, TIMBER, SASH)
    lits = {2: {"s": (0, 1, 4), "e": (0, 1, 3), "w": (1, 2, 4)}, 3: {"s": (2, 3, 4), "e": (2, 3), "w": (0, 1)}}
    z = F1
    ins = 0.45
    for fl in (2, 3):
        a0, a1, b0, b1 = x0 + ins, x1 - ins, y0 + ins, y1 - ins * 0.7
        top = z + STOREY + (0.34 if fl == 2 else 0.42)
        g = k.body(a0, a1, b0, b1, z, top, posts=True)
        k.skirt(a0, a1, b0, b1, 0.95 if fl == 2 else 0.88, z - 0.06, 0.34, flash=0.63)
        zf = z + 0.34                                                           # 縁側の床。庇の上に張り出す
        for s in "sew":
            p, u0, u1 = g[s]
            e = 0.55 if s == "s" else 0
            k.engawa(s, p, u0 - e, u1 + e, zf, 0.55, 0.64)
            n = 6 if s == "s" else 5
            k.shoji(s, p, u0 + 0.45, u1 - 0.45, zf + 0.16, top - 0.32, n, lits[fl][s])
        for u, lit in ((-1.7, (0, 1) if fl == 2 else (1,)), (1.7, () if fl == 2 else (0, 1))):
            k.shoji("n", b1, u - 0.8, u + 0.8, zf + 0.3, top - 0.42, 2, lit, rail=False)
            k.window_rail("n", b1, u, 1.05, zf + 0.06)
        k.tobukuro("n", b1, -0.66, 0.0, zf + 0.16, top - 0.36)
        k.tobukuro("n", b1, 0.0, 0.66, zf + 0.16, top - 0.36)
        z = top
        ins += 0.12
    k.irimoya(a0 - 0.80, a1 + 0.80, b0 - 0.80, b1 + 0.72, top - 0.02, 1.05, 0.36, 0.62, axis=1)
    k.porch(0.0, 2.05, -3.15, y0 + 0.3, 2.42, 0.92, "kara", CRIMSON, 1.24)
    k.entrance(y0, 0.0, 0.55, 1.96)
    for s in (-1, 1):
        k.andon(s * 1.95, -4.1)
    k.spills += [(0, -3.4, 2.2, 1.8, 15)]
    k.bush(-3.1, -3.75, 0.62, 1.05, 3)
    k.bush(-4.2, -4.0, 0.50, 0.80, 8)
    k.bush(3.15, -3.75, 0.55, 0.92, 12)
    k.rock(-3.55, -4.5, 0.40, 0.5, 4)
    k.pine(4.05, -3.55, 2.5, 0.95, 11, -0.4)
    return k


def ryokan_c(m, layout):
    """C: 1×2。望楼を載せた入母屋の本館と、妻を通りに向けた離れを、渡り廊下でつなぎ、間を池と松の庭にする"""
    k = Builder(m, layout, KAWARA, CREAM)
    k.snow_roof = ROOF_SNOW
    k.yard(GRAVEL, -10, 10)
    k.patch(MOSS, -3.4, 10, -5, 0.8)
    k.patch(MOSS, -10, -7.6, -5, -1.9)
    # 本館
    x0, x1, y0, y1 = -9.1, -1.5, -1.5, 4.1
    c = -5.5
    k.path(c, 1.45, -5, y0)
    f = k.body(x0, x1, y0, y1, 0, F1 + 0.1)
    k.wains(f, 0.05, 0.72)
    k.shoji("s", -y0, -8.65, -8.0, 1.12, 2.0, 1, (0,), rail=False)
    k.shoji("s", -y0, -3.0, -1.9, 1.12, 2.0, 2, (0, 1), rail=False)
    k.shoji("e", x1, y0 + 0.5, y0 + 2.4, 1.12, 2.0, 2, (0,), rail=False)
    for u in (0.0, 2.7):
        k.window("w", -x0, u, 1.3, 1.2, 2.0)
    for u in (-7.6, -3.0):
        k.window("n", y1, u, 1.4, 1.2, 2.0)
    H.doors(m, "n", y1, -6.1, 2, 0.8, 1.9, TIMBER, SASH)
    a0, a1, b0, b1 = x0 + 0.35, x1 - 0.35, y0 + 0.35, y1 - 0.35
    z = F1 + 0.42
    top = z + STOREY
    g = k.body(a0, a1, b0, b1, F1, top)
    k.skirt(a0, a1, b0, b1, 0.95, F1 - 0.05, 0.50, flash=0.63)
    k.engawa("s", -b0, a0 - 0.1, a1 + 0.1, z + 0.02, 0.55, 0.62)
    k.shoji("s", -b0, a0 + 0.5, a1 - 0.5, z + 0.18, top - 0.40, 7, (0, 1, 2, 4, 5))
    for s, lit in (("e", (0, 1, 3)), ("w", (1, 2))):
        k.shoji(s, g[s][0], b0 + 0.55, b1 - 0.55, z + 0.32, top - 0.40, 4, lit)
        k.handrail(s, g[s][0] + 0.34, b0 + 0.35, b1 - 0.35, z, 0.56)
    for u, lit in ((-7.3, (0, 1)), (-3.4, (1,))):
        k.shoji("n", b1, u - 0.85, u + 0.85, z + 0.42, top - 0.42, 2, lit, rail=False)
    ridge = k.irimoya(a0 - 0.78, a1 + 0.78, b0 - 0.85, b1 + 0.75, top - 0.02, 1.45, 0.40, 0.70)
    # 望楼: 棟をまたぐ小さな 3 階
    yc, t = (b0 + b1) / 2 - 0.05, 1.55
    z3 = ridge - 0.95
    zt = z3 + 2.45
    h = k.body(c + 0.2 - t, c + 0.2 + t, yc - t, yc + t, z3 - 0.6, zt)
    for s, lit in (("s", (0, 1, 2)), ("e", (0, 1, 2)), ("w", (1, 2)), ("n", (0, 1))):
        p, u0, u1 = h[s]
        k.shoji(s, p, u0 + 0.42, u1 - 0.42, zt - 1.45, zt - 0.38, 3, lit, rail=False)
        k.handrail(s, p + 0.34, u0 - 0.34, u1 + 0.34, zt - 1.72, 0.66)
        k.add(FLOOR, fbox(s, p, u0 - 0.34, u1 + 0.34, zt - 1.86, zt - 1.66, 0, 0.34))
        k.add(BOARD[s == k.shade], fbox(s, p, u0, u1, z3 - 0.6, zt - 1.8, 0, 0.10))
    k.irimoya(c + 0.2 - t - 0.75, c + 0.2 + t + 0.75, yc - t - 0.75, yc + t + 0.75, zt - 0.02, 1.0, 0.42, 0.72)
    k.porch(c, 2.05, -3.15, b0 + 0.1, 2.50, 1.0, "kara", INDIGO, 1.30)
    k.entrance(y0, c, 0.9, 1.98)
    for s in (-1, 1):
        k.andon(c + s * 2.05, -4.1)
    k.spills += [(c, -3.4, 2.2, 1.8, 15)]
    # 離れ（2 階、棟は通りと直角）
    p0, p1, q0, q1 = 4.75, 9.1, -2.6, 4.1
    f = k.body(p0, p1, q0, q1, 0, F1 + 0.1, OCHRE)
    k.wains(f, 0.05, 0.55)
    k.shoji("s", -q0, p0 + 0.55, p1 - 0.55, 0.72, 1.98, 4, (1, 2, 3))
    k.shoji("w", -p0, q0 + 0.5, q0 + 3.7, 0.72, 1.98, 3, (0, 1))
    for u in (-1.0, 1.4):
        k.window("e", p1, u, 1.3, 1.1, 1.95)
    k.window("n", q1, 6.9, 1.5, 1.2, 2.0)
    r0, r1, s0, s1 = p0 + 0.3, p1 - 0.3, q0 + 0.35, q1 - 0.35
    top2 = z + STOREY - 0.15
    g = k.body(r0, r1, s0, s1, F1, top2, OCHRE)
    k.skirt(r0, r1, s0, s1, 0.90, F1 - 0.05, 0.48, flash=0.58)
    k.engawa("s", -s0, r0 - 0.1, r1 + 0.1, z + 0.02, 0.50, 0.62)
    k.shoji("s", -s0, r0 + 0.45, r1 - 0.45, z + 0.18, top2 - 0.40, 4, (0, 1))
    for s, lit in (("e", (1, 2, 3)), ("w", (2, 3, 4))):
        k.shoji(s, g[s][0], s0 + 0.55, s1 - 0.55, z + 0.32, top2 - 0.40, 5, lit)
        k.handrail(s, g[s][0] + 0.34, s0 + 0.35, s1 - 0.35, z, 0.56)
    k.shoji("n", s1, 6.05, 7.75, z + 0.42, top2 - 0.42, 2, (0, 1), rail=False)
    k.irimoya(r0 - 0.78, r1 + 0.78, s0 - 0.85, s1 + 0.75, top2 - 0.02, 1.25, 0.42, 0.76, axis=1, wall=OCHRE)
    # 渡り廊下: 石の束に載せた床、手すり、切妻の屋根
    h0, h1 = 1.0, 2.6
    k.add(FLOOR, box(x1, p0, h0, h1, 0.42, 0.62))
    k.add(TIMBER, box(x1, p0, h0, h0 + 0.2, 0.30, 0.60))
    for i in range(5):
        x = x1 + 0.35 + i * 1.38
        k.add(H.STONE, box(x - 0.05, x + 0.37, h0 + 0.05, h0 + 0.45, 0, 0.34))
        k.add(SASH, box(x, x + 0.28, h0 + 0.06, h0 + 0.34, 0.5, 2.0), box(x, x + 0.28, h1 - 0.34, h1 - 0.06, 0.5, 2.0))
    k.shoji("n", h1, x1 + 0.3, p0 - 0.3, 0.75, 1.75, 6, (1, 2, 4))
    k.add(CREAM[k.shade == "s"], box(x1, p0, h1 - 0.12, h1, 0.5, 2.0))
    k.handrail("s", -h0, x1, p0, 0.6, 0.62)
    k.gable(x1 - 0.5, p0 + 0.5, h0 - 0.45, h1 + 0.45, 1.98, 0.55, lattice=False)
    # 庭: 池・石・松・灯籠・刈り込み、離れの前は板塀。離れに隠れない所（x + y < 1.7）に主な物を置く
    if not k.snow:
        k.ground(H.STONE, box(-2.1, 2.5, -4.0, -1.0, -0.05, 0.05))
    k.ground(WATER, box(-1.8, 2.2, -3.7, -1.3, -0.05, 0.07))
    k.ground(WATER_HI, box(-1.2, 0.3, -2.5, -2.15, 0, 0.08), box(0.2, 1.7, -3.2, -2.85, 0, 0.08))
    for i, (x, y, r, hh) in enumerate(((-2.1, -3.7, 0.50, 0.55), (2.5, -1.5, 0.62, 0.85), (-1.9, -1.1, 0.50, 0.55), (2.3, -3.9, 0.45, 0.45), (0.3, -0.95, 0.42, 0.45))):
        k.rock(x, y, r, hh, 30 + 3 * i)
    k.pine(0.9, -0.05, 3.3, 1.25, 5, -0.5)
    k.toro(-0.95, -0.35)
    k.spills += [(-0.95, -0.6, 1.3, 1.3, 9)]
    k.bush(-2.7, -2.6, 0.50, 0.8, 41)
    k.bush(3.35, -3.0, 0.62, 0.95, 44)
    k.bush(3.4, -4.2, 0.50, 0.75, 47)
    k.fence("s", 4.5, 4.4, 9.5, 0.85)
    k.bush(5.6, -3.45, 0.50, 0.95, 51)
    k.bush(7.0, -3.45, 0.55, 1.10, 54)
    k.bush(8.4, -3.45, 0.50, 0.95, 57)
    k.pine(-9.0, -3.4, 2.7, 1.0, 11, 0.4)
    k.bush(-8.5, -4.4, 0.42, 0.72, 60)
    return k


def ryokan_d(m, layout):
    """D: A と並べる色違い。切妻の妻を通りに向け、銅板の緑の屋根と、べんがら色の壁。玄関は片側に寄せる"""
    k = Builder(m, layout, COPPER, BENGARA)
    k.snow_roof = ROOF_SNOW
    k.yard(GRAVEL)
    c = 1.35
    k.path(c, 1.30, -5, -1.7)
    k.patch(MOSS, -5, -0.7, -5, -2.2)
    k.patch(MOSS, 3.3, 5, -5, -2.2)
    x0, x1, y0, y1 = -3.7, 3.7, -1.7, 4.1
    f = k.body(x0, x1, y0, y1, 0, F1 + 0.1)
    k.wains(f, 0.05, 0.72)
    k.shoji("s", -y0, -3.2, -0.9, 1.12, 2.0, 3, (0, 1), rail=False)
    for s, u in (("e", 0.0), ("e", 2.6), ("w", 0.0), ("w", 2.6)):
        k.window(s, f[s][0], u, 1.3, 1.2, 2.0)
    k.window("n", y1, 2.2, 1.4, 1.2, 2.0)
    k.window("n", y1, -0.3, 1.2, 1.2, 2.0)
    H.doors(m, "n", y1, -3.0, 2, 0.8, 1.9, TIMBER, SASH)
    a0, a1, b0, b1 = x0 + 0.35, x1 - 0.35, y0 + 0.4, y1 - 0.35
    z = F1 + 0.42
    top = z + STOREY - 0.15
    g = k.body(a0, a1, b0, b1, F1, top)
    k.skirt(a0, a1, b0, b1, 0.92, F1 - 0.05, 0.50, flash=0.63, flash_sides="s")
    k.engawa("s", -b0, a0, a1, z + 0.02, 0.55, 0.62)
    k.shoji("s", -b0, a0 + 0.5, a1 - 0.5, z + 0.18, top - 0.38, 6, (1, 2, 3, 5))
    for s, us in (("e", ((-0.1, (0, 1)), (2.5, ()))), ("w", ((-0.1, (1,)), (2.5, (0, 1))))):
        for u, lit in us:
            k.shoji(s, g[s][0], u - 0.8, u + 0.8, z + 0.34, top - 0.40, 2, lit, rail=False)
    for u, lit in ((-1.7, (0, 1)), (1.7, ())):
        k.shoji("n", b1, u - 0.8, u + 0.8, z + 0.42, top - 0.42, 2, lit, rail=False)
    k.gable(a0 - 0.72, a1 + 0.72, b0 - 0.95, b1 + 0.62, top - 0.30, 0.60, axis=1, wall=CREAM, inn=0.72)
    k.porch(c, 1.95, -3.05, b0 + 0.1, 2.46, 1.0, cloth=INDIGO, lamp=1.26)
    k.entrance(y0, c, 0.75, 1.96)
    k.spills += [(c, -3.3, 2.1, 1.8, 15)]
    k.pine(-3.6, -3.4, 2.7, 1.1, 21)
    k.toro(-1.75, -3.0)
    k.bush(-2.4, -4.3, 0.55, 0.92, 3)
    k.bush(-4.3, -4.45, 0.40, 0.65, 8)
    k.bush(3.9, -2.8, 0.55, 0.95, 12)
    k.bush(4.1, -4.0, 0.50, 0.82, 15)
    return k



LOOK = wa_materials.Look(wood=1.8, plank=1.5, tan=0.30)      # 欄干・柱が細かいので、木の差を強める。上の階ほど日に焼ける
KINDS = {"a": ryokan_a, "b": ryokan_b, "c": ryokan_c, "d": ryokan_d}


def sheet(name, kind):
    """シート name を描く"""
    wa_parts.sheet(name, SIZES[kind], KINDS[kind], LOOK)
