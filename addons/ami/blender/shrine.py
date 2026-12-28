"""山の小さな神社の社殿と手水舎（#1510。catalog.SHRINE_BUILDINGS）の形。どれも 1×1 で、正面は -y。特定の神社の写しにしない。

    shrine_a = 流造: 前の流れが長い、緑青の銅板の屋根。素木。千木と鰹木    shrine_b = 入母屋造: 朱塗りの柱と白い壁、檜皮の屋根、石段、朱の高欄
    chozu_a = 手水舎: 素木の四本柱に緑青の切妻                            chozu_b = 手水舎: 朱塗りの四本柱に檜皮の切妻
色と部品は shrine_parts.py、描く流れとシートの並びは wa_parts.py。
"""
import bpy
import level_greys
import numpy as np
import sheetlib as R
import wa_materials
import wa_parts
from shrine_parts import (BAMBOO, BARK_ROOF, BLACK, COPPER_ROOF, DECK, GOLD, GREEN, PLASTER, RED, RED_DK, SNOW, STONE, STONE_DK, UNDER, WATER, WATER_HI, WOOD, WOOD_DK,
                          WOOD_LT, WOOD_MD, Precinct, chigi, hanging_lamp, hedge, hip_skirt, katsuogi, lattice, line_of, offering_box, precinct, ridge_box,
                          rope, sag, slope, steps, verge)
from sheetlib.cells import SPECIAL, load_rgba8, put_glow, save_rgba
from sheetlib.core import CELL, TRANSPARENT
from sheetlib.depot_model import LIT, box, cyl, ex_x, fbox
from sheetlib.station_canopy import _under_glow


def shrine_a(k):
    snow = k.snow
    precinct(k, 1.15, -2.9, [(-1.9, 1.9, -3.5, -1.9)])
    bx, yf, yb, fz = 1.95, 0.25, 3.0, 1.10                   # 身舎の半幅・前・後ろ・床の高さ
    top = 3.75
    # 基壇と床下
    k.add(STONE, box(-2.75, 2.75, -0.75, 3.75, 0, 0.32))
    if snow:
        k.add(SNOW, box(-2.70, 2.70, 3.0, 3.70, 0.32, 0.42), box(2.3, 2.70, -0.6, 3.7, 0.32, 0.42), box(-2.70, -2.3, -0.6, 3.7, 0.32, 0.42))
    k.add(UNDER, box(-bx + 0.1, bx - 0.1, yf, yb - 0.1, 0.3, fz))
    for x in (-2.2, -0.95, 0.95, 2.2):
        k.add(WOOD_DK, box(x - 0.15, x + 0.15, -0.38, -0.08, 0.3, fz))
    for x in (-2.2, 2.2):
        for y in (1.2, 2.9):
            k.add(WOOD_DK, box(x - 0.15, x + 0.15, y - 0.15, y + 0.15, 0.3, fz))
    # 縁と高欄
    k.add(DECK, box(-2.45, 2.45, -0.50, yb + 0.15, fz - 0.05, fz + 0.12))
    k.add(WOOD, box(-2.50, 2.50, -0.55, -0.40, fz - 0.22, fz + 0.06), box(2.35, 2.50, -0.5, yb + 0.15, fz - 0.22, fz + 0.06), box(-2.50, -2.35, -0.5, yb + 0.15, fz - 0.22, fz + 0.06))
    for s in (-1, 1):
        a, b = sorted((s * 2.32, s * 2.32 - s * 0.24))
        k.add(WOOD, box(a, b, -0.42, yb, fz + 0.52, fz + 0.72))
        for y in (-0.42, 1.2, yb - 0.24):
            k.add(WOOD, box(a, b, y, y + 0.24, fz, fz + 0.90 if y < 0 else fz + 0.6))
        a, b = sorted((s * 1.25, s * 2.32))
        k.add(WOOD, box(a, b, -0.42, -0.20, fz + 0.52, fz + 0.72), box(s * 1.25 - 0.12, s * 1.25 + 0.12, -0.44, -0.20, fz, fz + 0.90))
    # 身舎: 板壁・柱・長押
    k.add(WOOD_MD, box(-bx + 0.05, bx - 0.05, yf + 0.05, yb - 0.05, fz, top))
    for x in (-bx, bx):
        for y in (yf, yb):
            k.add(WOOD_LT, cyl(x, y, 0.20, fz, top + 0.1, n=10))
    planes = (("s", -yf, -bx, bx), ("n", yb, -bx, bx), ("e", bx, yf, yb), ("w", bx, yf, yb))
    for s, p, a, b in planes:
        for z in (fz + 0.12, top - 0.42):
            k.add(WOOD_LT, fbox(s, p, a, b, z, z + 0.26, -0.05, 0.12))
        if s != "s":
            k.add(WOOD_DK, *(fbox(s, p, a + (b - a) * k / 3 - 0.07, a + (b - a) * k / 3 + 0.07, fz + 0.38, top - 0.42, -0.05, 0.03) for k in (1, 2)))
    lattice(k, "s", -yf, -1.35, 1.35, fz + 0.36, top - 0.44, WOOD_LT, WOOD_DK, 3)
    k.spills.append((0.0, -2.2, 2.6, 2.6, 12))
    # 屋根（前の流れが長く、緩く延びる）
    yr, zr, half = 1.65, 5.15, 2.65
    front, back = sag(3.62, zr, 1.50), sag(3.80, zr, 1.25)
    ye, yk = -1.95, 3.75
    slope(k, COPPER_ROOF, -half, half, ye, yr, front, 9)
    slope(k, COPPER_ROOF, -half, half, yk, yr, back, 6)
    curve = line_of(ye, yr, front) + line_of(yk, yr, back)[::-1][1:]
    for s in (-1, 1):
        k.add(WOOD, ex_x([(yf, top - 0.1), (yb, top - 0.1)] + [(y, z - 0.25) for y, z in reversed(curve) if yf <= y <= yb], *sorted((s * (bx - 0.2), s * bx))))
        verge(k, WOOD_LT, s * (half + 0.02), curve, 0.20, 0.42, -0.16)
        k.add(WOOD_DK, fbox("e" if s > 0 else "w", half + 0.1, yr - 0.16, yr + 0.16, zr - 1.12, zr - 0.42, 0, 0.08))    # 懸魚
        k.add(WOOD_LT, box(*sorted((s * bx, s * (half - 0.1))), yr - 0.14, yr + 0.14, zr - 0.62, zr - 0.34))           # 棟木
    ridge_box(k, COPPER_ROOF, -half + 0.10, half - 0.10, yr, zr, 0.26, 0.24)
    katsuogi(k, (-1.35, 0.0, 1.35), yr, zr + 0.40, WOOD_LT, GOLD)
    for s in (-1, 1):
        chigi(k, s * (half - 0.22), yr, zr + 0.30, WOOD_LT, GOLD)
    # 向拝: 柱・虹梁・しめ縄・階
    py, px = -1.60, 1.75
    for s in (-1, 1):
        k.add(STONE, box(s * px - 0.30, s * px + 0.30, py - 0.30, py + 0.30, 0, 0.24))
        k.add(WOOD_LT, box(s * px - 0.17, s * px + 0.17, py - 0.17, py + 0.17, 0.2, 3.50))
        k.add(WOOD, box(s * px - 0.12, s * px + 0.12, py, yf, 3.16, 3.42))
    k.add(WOOD, box(-px - 0.45, px + 0.45, py - 0.14, py + 0.14, 3.12, 3.44))
    rope(k, -px + 0.1, px - 0.1, py - 0.24, 3.06)
    steps(k, -1.05, 1.05, -1.75, -0.45, fz, 4, WOOD_DK, WOOD, WOOD_LT)
    offering_box(k, 0.0, -2.35, 0.03, 1.3, 0.62, 0.70)
    for s in (-1, 1):
        hanging_lamp(k, s * 2.38, -1.55, 3.30, WOOD_DK)
    hedge(k, -4.18, -4.1, -4.18, 4.1, 3)
    hedge(k, 4.18, -4.1, 4.18, 4.1, 17)
    hedge(k, -3.5, 4.18, 3.5, 4.18, 31)
    for s in (-1, 1):
        hedge(k, s * 3.6, -4.18, s * 2.5, -4.18, 47 + s)


def shrine_b(k):
    snow = k.snow
    precinct(k, 1.35, -2.6, [(-1.95, 1.95, -3.3, -2.0)])
    bx, yf, yb, fz = 2.05, 0.35, 3.05, 0.95
    top = 3.45
    cy = (yf + yb) / 2 - 0.10
    # 石の基壇と、朱の束・縁・高欄
    k.add(STONE, box(-2.95, 2.95, -0.85, 3.85, 0, 0.42))
    k.add(STONE_DK, box(-3.02, 3.02, -0.92, 3.92, 0, 0.14))
    if snow:
        k.add(SNOW, box(2.55, 2.90, -0.8, 3.8, 0.42, 0.52), box(-2.90, -2.55, -0.8, 3.8, 0.42, 0.52), box(-2.9, 2.9, 3.4, 3.8, 0.42, 0.52))
    k.add(UNDER, box(-2.3, 2.3, -0.4, yb + 0.1, 0.4, fz - 0.05))
    k.add(RED_DK, box(-2.55, 2.55, -0.62, yb + 0.35, fz - 0.16, fz + 0.02))
    k.add(DECK, box(-2.45, 2.45, -0.52, yb + 0.25, fz, fz + 0.08))
    for s in (-1, 1):
        a, b = sorted((s * 2.50, s * 2.26))
        k.add(RED, box(a, b, -0.56, 0.30, fz + 0.50, fz + 0.72))
        for y in (-0.56, 0.18):
            k.add(RED, box(a, b, y, y + 0.24, fz, fz + (0.95 if y < 0 else 0.6)))
        k.add(RED, box(*sorted((s * 1.35, s * 2.50)), -0.56, -0.32, fz + 0.50, fz + 0.72), box(s * 1.35 - 0.13, s * 1.35 + 0.13, -0.58, -0.32, fz, fz + 0.95))
        for x, y in ((2.38, -0.44), (1.35, -0.45)):
            k.add(SNOW if snow else GOLD, box(s * x - 0.15, s * x + 0.15, y - 0.15, y + 0.15, fz + 0.95, fz + 1.12))
    # 壁: 白い漆喰、朱の柱と貫、緑の連子窓、正面の格子戸
    k.add(PLASTER, box(-bx + 0.05, bx - 0.05, yf + 0.05, yb - 0.05, fz, top + 0.3))
    planes = (("s", -yf, -bx, bx), ("n", yb, -bx, bx), ("e", bx, yf, yb), ("w", bx, yf, yb))
    for s, p, a, b in planes:
        for z in (fz + 0.08, top - 0.30):
            k.add(RED, fbox(s, p, a, b, z, z + 0.28, -0.05, 0.12))
        if s != "s":
            c, w = (a + b) / 2, 0.62
            k.add(RED, fbox(s, p, c - w - 0.2, c + w + 0.2, fz + 0.78, top - 0.36, -0.05, 0.07))
            k.add(GREEN, fbox(s, p, c - w, c + w, fz + 0.94, top - 0.46, -0.05, 0.11))
    for x in (-bx, bx):
        for y in (yf, yb):
            k.add(RED, cyl(x, y, 0.21, fz, top + 0.2, n=10))
    lattice(k, "s", -yf, -1.10, 1.10, fz + 0.32, top - 0.34, RED, RED_DK, 3)
    k.spills.append((0.0, -2.3, 2.6, 2.6, 12))
    # 入母屋の屋根: 四方へ流れる下の輪と、上の切妻
    hx, hy, ds, over = 2.95, 2.35, 0.95, 0.26
    z0, zr = 3.55, 5.55
    prof = sag(z0, zr, 1.30)
    k.add(UNDER, box(-hx + 0.5, hx - 0.5, cy - hy + 0.5, cy + hy - 0.5, top + 0.05, z0 + 0.10))
    hip_skirt(k, BARK_ROOF, 0, cy, hx, hy, ds, prof, hy)
    gx = hx - ds + over
    t0 = (ds - 0.12) / hy
    sub = lambda t: prof(t0 + (1 - t0) * t)
    for s in (-1, 1):
        slope(k, BARK_ROOF, -gx, gx, cy + s * (hy - ds + 0.12), cy, sub, 4, lift=0.03)
    curve = line_of(cy - hy + ds - 0.12, cy, sub) + line_of(cy + hy - ds + 0.12, cy, sub)[::-1][1:]
    for s in (-1, 1):
        g = hx - ds - 0.12
        k.add(PLASTER, ex_x([(cy - hy + ds + 0.1, prof(ds / hy) - 0.1)] + [(y, z - 0.20) for y, z in curve[1:-1]] + [(cy + hy - ds - 0.1, prof(ds / hy) - 0.1)], *sorted((s * (g - 0.3), s * g))))
        side = "e" if s > 0 else "w"
        k.add(RED, fbox(side, g, cy - 0.14, cy + 0.14, prof(ds / hy), zr - 0.3, 0, 0.07), fbox(side, g, cy - 0.95, cy + 0.95, prof(ds / hy) + 0.20, prof(ds / hy) + 0.44, 0, 0.08))
        verge(k, RED, s * (gx + 0.02), curve, 0.20, 0.44, -0.12)
        k.add(GOLD, fbox(side, gx + 0.1, cy - 0.17, cy + 0.17, zr - 0.72, zr - 0.30, 0, 0.08))
    ridge_box(k, BARK_ROOF, -gx + 0.05, gx - 0.05, cy, zr, 0.34, 0.24, tips=GOLD)
    # 向拝: 前へ延びる屋根と、朱の柱・石段・賽銭箱（縁の上）
    ye, half = -2.05, 2.05
    y1 = cy - hy + 0.75
    ext = lambda t: 3.38 + (prof(0.75 / hy) + 0.05 - 3.38) * t ** 1.15
    slope(k, BARK_ROOF, -half, half, ye, y1, ext, 3, lift=0.04)
    for s in (-1, 1):
        verge(k, RED, s * (half + 0.02), line_of(ye, y1, ext, 6, 0.04), 0.18, 0.40, -0.10)
    py, px = -1.70, 1.42
    for s in (-1, 1):
        k.add(STONE, box(s * px - 0.31, s * px + 0.31, py - 0.31, py + 0.31, 0, 0.24))
        k.add(RED, box(s * px - 0.17, s * px + 0.17, py - 0.17, py + 0.17, 0.2, 3.25))
        k.add(RED, box(s * px - 0.12, s * px + 0.12, py, yf, 2.94, 3.20))
        k.add(SNOW if snow else GOLD, box(s * (px + 0.32) - 0.15, s * (px + 0.32) + 0.15, py - 0.17, py + 0.17, 2.88, 3.18))
    k.add(RED, box(-px - 0.2, px + 0.2, py - 0.14, py + 0.14, 2.86, 3.20))
    rope(k, -px + 0.1, px - 0.1, py - 0.24, 2.82, 0.18)
    steps(k, -1.05, 1.05, -1.75, -0.60, fz, 4, STONE_DK, STONE, STONE)
    offering_box(k, 0.0, -0.12, fz + 0.08, 1.5, 0.56, 0.62)
    for s in (-1, 1):
        # 柱と木鼻に重ねない: 正面が見える向きの手前の側は柱の奥へ、ほかは軒の前の隅へ寄せる（重なると、灯りが細い点に分かれる）
        behind = k.layout < 2 and s == k.near
        hanging_lamp(k, s * 1.99, *((-1.12, 3.20) if behind else (-1.95, 3.10)), BLACK)
    hedge(k, -4.18, -4.1, -4.18, 4.1, 5)
    hedge(k, 4.18, -4.1, 4.18, 4.1, 23)
    hedge(k, -3.5, 4.18, 3.5, 4.18, 37)
    for s in (-1, 1):
        hedge(k, s * 3.6, -4.18, s * 2.6, -4.18, 53 + s)


def _chozu(k, look, post, beam, tip, board):
    snow = k.snow
    precinct(k, 1.15, -2.6, [(-2.4, 2.4, -2.6, 2.1)])
    hx, hy, ph = 1.90, 1.40, 3.35                            # 柱の位置と高さ
    for x in (-hx, hx):
        for y in (-hy, hy):
            k.add(STONE, box(x - 0.36, x + 0.36, y - 0.36, y + 0.36, 0, 0.26))
            with k.no_shadow():
                k.add(post, box(x - 0.18, x + 0.18, y - 0.18, y + 0.18, 0.2, ph + 0.2))
            k.caster(box(x - 0.18, x + 0.18, y - 0.18, y + 0.18, 0.2, 2.5))
    # 屋根と柱の実物の影は敷地の角からはみ出し、升の端で四角く切れる。影は、小さくして光の側へ寄せた板と短い柱に落とさせ、升の中で終わらせる（#1805）
    sx, sy = (-c * 0.95 for c in k.lee)
    ex, ew, cut = 2.25, 1.75, 0.5
    k.caster(wa_parts.slab([(sx + x, sy + y) for x, y in ((-ex + cut, -ew), (ex - cut, -ew), (ex, -ew + cut), (ex, ew - cut), (ex - cut, ew), (-ex + cut, ew), (-ex, ew - cut), (-ex, -ew + cut))],
                           lambda x, y: 3.4, 0, 0.08))
    with k.no_shadow():
        for y in (-hy, hy):                                      # 桁と貫（先は柱の外へ出る）
            k.add(beam, box(-hx - 0.75, hx + 0.75, y - 0.16, y + 0.16, ph, ph + 0.32))
        for x in (-hx, hx):
            k.add(beam, box(x - 0.15, x + 0.15, -hy - 0.42, hy + 0.42, ph + 0.02, ph + 0.30), box(x - 0.12, x + 0.12, -hy - 0.40, hy + 0.40, ph - 0.62, ph - 0.36))
            k.add(board, ex_x([(-hy, ph + 0.28), (hy, ph + 0.28), (0, ph + 1.30)], x - 0.08, x + 0.08))
            k.add(beam, box(x - 0.14, x + 0.14, -0.15, 0.15, ph + 0.28, ph + 1.30))
        # 切妻の屋根
        half, ey, z0, zr = 2.70, 2.15, 3.52, 5.00
        prof = sag(z0, zr, 1.30)
        for s in (-1, 1):
            slope(k, look, -half, half, s * ey, 0, prof, 5)
        curve = line_of(-ey, 0, prof) + line_of(ey, 0, prof)[::-1][1:]
        for s in (-1, 1):
            verge(k, beam, s * (half + 0.02), curve if s == k.near else [(max(-ey + 0.25, min(ey - 0.25, y)), z) for y, z in curve], 0.20, 0.44, -0.14)     # 奥の妻は先を縮める（軒の下に点でのぞく）
            k.add(tip, fbox("e" if s > 0 else "w", half + 0.1, -0.16, 0.16, zr - 0.96, zr - 0.40, 0, 0.08))
        ridge_box(k, look, -half + 0.05, half - 0.05, 0, zr, 0.28, 0.24, tips=tip if look is not COPPER_ROOF else None)
    # 石の水盤: 台石・縁・水面・竹の柄杓置きと柄杓・筧
    a, b, h = 1.35, 0.80, 1.02
    k.add(STONE_DK, box(-a + 0.15, a - 0.15, -b + 0.12, b - 0.12, 0, 0.30))
    k.add(STONE, box(-a, a, -b, b, 0.26, h - 0.06))
    for q in ((-a, a, -b, -b + 0.26), (-a, a, b - 0.26, b), (-a, -a + 0.26, -b, b), (a - 0.26, a, -b, b)):
        k.add(STONE, box(*q, h - 0.2, h + 0.06))
    k.add(WATER, box(-a + 0.2, a - 0.2, -b + 0.2, b - 0.2, h - 0.12, h - 0.03))
    k.add(WATER_HI, box(-a + 0.35, -a + 1.0, -b + 0.32, -b + 0.60, h - 0.03, h - 0.02), box(0.15, 0.65, 0.05, 0.30, h - 0.03, h - 0.02))
    k.add(BAMBOO, box(-a - 0.12, a + 0.12, -b + 0.02, -b + 0.24, h + 0.06, h + 0.22))
    for x in (-0.45, 0.45):                            # 柄杓: 柄と合
        k.add(WOOD_LT, box(x - 0.10, x + 0.10, -b - 0.20, b - 0.35, h + 0.20, h + 0.32))
        k.add(WOOD_LT, cyl(x, b - 0.42, 0.20, h + 0.10, h + 0.42, n=10))
    k.add(BAMBOO, box(a - 0.32, a - 0.08, b + 0.05, b + 0.29, 0, h + 0.82), box(a - 0.32, a - 0.08, -0.05, b + 0.29, h + 0.62, h + 0.84))
    k.add(WATER_HI, box(a - 0.30, a - 0.10, -0.03, 0.17, h - 0.05, h + 0.62))
    # 足元の水はけの石
    for x, y, r in ((-1.75, -0.2, 0.26), (-1.7, 0.45, 0.22), (1.72, -0.55, 0.24), (-0.9, -1.15, 0.24), (0.95, -1.2, 0.22), (0.1, -1.1, 0.26)):
        k.add(STONE_DK, cyl(x, y, r, 0, 0.16, r * 0.7, n=9))
    # 梁の下の灯り
    k.add(WOOD_DK, box(-0.36, 0.36, -hy - 0.20, -hy + 0.20, ph - 0.58, ph - 0.46))
    k.add(LIT, box(-0.30, 0.30, -hy - 0.16, -hy + 0.16, ph - 1.00, ph - 0.58))
    k.spills.append((0, -hy, 1.3, 1.3, 6))
    k.spills.append((0.0, -1.2, 3.0, 3.0, 13))
    hedge(k, -4.18, -4.1, -4.18, 4.1, 7, drift=True)
    hedge(k, -3.5, 4.18, 4.1, 4.18, 41, drift=True)
    if snow:
        k.add(SNOW, box(-a - 0.02, -a + 0.26, -b, b, h + 0.06, h + 0.14))


def chozu_a(k):
    _chozu(k, COPPER_ROOF, WOOD_LT, WOOD, WOOD_DK, WOOD)


def chozu_b(k):
    _chozu(k, BARK_ROOF, RED, RED, GOLD, PLASTER)


KINDS = {"shrine_a": shrine_a, "shrine_b": shrine_b, "chozu_a": chozu_a, "chozu_b": chozu_b}
# 白木の明るさを残す: 濡れ・日焼け・むらは付けず、板の継ぎ目・木口と、1 本ごとの小さい差だけ（#1747）。朱塗りと白壁は元の材質のまま（面が小さく、雨だれは読めない）。手水鉢は目地の無い 1 つの石
LOOK = wa_materials.Look(wood=0.5, plank=0.9, age=0.0, drift=0.0, grain=1.0)
LOOKS = {"shrine_a": LOOK, "shrine_b": LOOK, "chozu_a": LOOK._replace(block=-1.0), "chozu_b": LOOK._replace(block=-1.0)}


FINS = set()                       # いま描いている絵の、影を落とさない物の名前
GHOSTS = set()                     # 同じく、影だけを落とす見えない物（Precinct.caster）


def _no_fin_shadow(*_):
    """棟の飾り（shrine_parts.py の fin）の影を消し、影だけの部品（caster）をカメラから隠す。wa_parts も fin の影を消すようになった（#1716）ので、重なる処理"""
    for name in FINS:
        bpy.data.objects[name].visible_shadow = False
    for name in GHOSTS:
        bpy.data.objects[name].visible_camera = False


def _build(kind):
    def build(m, layout):
        k = Precinct(m, layout)
        KINDS[kind](k)
        FINS.clear()
        FINS.update(f"wa_{i}" for i, (tag, _) in enumerate(m.parts) if tag == "fin")      # wa_parts._draw が付ける物の名前
        GHOSTS.clear()
        GHOSTS.update(f"wa_{i}" for i, (tag, _) in enumerate(m.parts) if tag == "ghost")
        return k
    return build


def _drop_lone_lights(rgb, solid):
    """夜に灯る色の、隣に仲間の無い 1 画素（柱や屋根のすき間からのぞく格子戸の灯り）を、まわりの色の中央値にする。夜に光る点が散らない"""
    lit = solid & (rgb == SPECIAL["window_dark"][0]).all(-1)
    for y, x in zip(*np.nonzero(lit)):
        near = np.s_[y - 1:y + 2, x - 1:x + 2]
        if lit[near].sum() == 1:
            rgb[y, x] = np.median(rgb[near][solid[near] & ~lit[near]], axis=0)


def _finish(path):
    """描いたシートの仕上げ: 灰色の面の段をそろえ、足元の光の下の地面を、昼に光の灰色が重なった後で元の色に戻る色にする"""
    out = load_rgba8(path).copy()
    for row in (0, 1):
        for col in range(wa_parts.LAYOUTS):
            x = slice(col * CELL, (col + 1) * CELL)
            back, light = out[row * CELL:(row + 1) * CELL, x], out[(2 + row) * CELL:(3 + row) * CELL, x]
            rgb = back[..., :3]
            _drop_lone_lights(rgb, back[..., 3] > 0)
            rgb[:] = level_greys.level_steps(rgb, tidy=True)
            under, alpha = _under_glow(rgb, np.where(light[..., 3] < 255, light[..., 3], 0))
            on = alpha > 0
            rgb[on] = under[on]
            light[:] = (*TRANSPARENT, 0)
            put_glow(light, alpha, on)
    save_rgba(path, out)


def sheet(name, kind):
    """シート name を描く"""
    bpy.app.handlers.render_pre.append(_no_fin_shadow)
    try:
        wa_parts.sheet(name, (1, 1), _build(kind), LOOKS[kind])
    finally:
        bpy.app.handlers.render_pre.remove(_no_fin_shadow)
    _finish(R.sheet_path(name + ".png"))
