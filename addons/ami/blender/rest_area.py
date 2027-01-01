"""高速道路の休憩所の建物（#2110。catalog.REST_AREA_BUILDINGS）の形。売店とトイレの平屋。正面（広場の側）は -y。

3×2（x ±15・y ±10）: 切妻の大屋根の売店と、陸屋根のトイレの棟を、長い庇と通路でつなぐ。
描く流れとシートの並びは wa_parts.py。文字・実在の印は描かず、トイレは男女の絵の看板で示す。看板は夜に光る（light_signs）。

庇の下の壁は、庇の出 1 につき上から 0.82 が隠れる（カメラの見下ろしの角度）。庇の高さと出は、窓と戸が 1.6 ほど見えるように決めてある。
"""
import os

import numpy as np
import sheetlib as R
import wa_parts
from sheetlib import station_building as SB
from sheetlib import station_house as H
from sheetlib import station_parts as P
from sheetlib.cells import GROUND_CY, SPECIAL, finalize, load_rgba8, save_rgba
from sheetlib.core import CELL, SCALE
from sheetlib.depot import BUILDING_DROP
from sheetlib.depot_model import IRON, LIT, ROOF_SNOW, STEEL, UNDER, YELLOW, box, disc, ex_x, ex_y, fbox, flat, fpoly, mottled
from wa_parts import Builder, pair

SIZES = {"rest": (3, 2)}


def glowing(name, rgb, emit, rough=0.7, special=None):
    """日陰の面でも色が沈まないように、わずかに発光させる材質"""
    m = flat(name, rgb, rough, special)
    P.EMIT[m] = emit
    return m


WALL = pair("ra_wall", (0.76, 0.69, 0.565), (0.96, 0.87, 0.70), 0.03)         # 売店の塗り壁
TILE = pair("ra_tile", (0.66, 0.67, 0.645), (0.84, 0.85, 0.80), 0.03)          # トイレの区画
BASE = pair("ra_base", (0.27, 0.26, 0.245), (0.35, 0.335, 0.31), 0.06)        # 腰の石張り
PLANK = pair("ra_plank", (0.43, 0.235, 0.105), (0.56, 0.31, 0.14), 0.07)      # 木の板張り
PLANK_GAP = flat("ra_plank_gap", (0.25, 0.130, 0.058), 0.9)
POST = flat("ra_post", (0.40, 0.225, 0.105), 0.8)
FRAME = flat("ra_frame", (0.060, 0.058, 0.058), 0.6)                          # 窓の枠
TRIM = pair("ra_trim", (0.80, 0.79, 0.75), (0.92, 0.90, 0.84), 0.02)          # 庇・屋根の縁
CANOPY = mottled("ra_canopy", (0.56, 0.555, 0.53), 0.04, 2.0, 0.08)
DECK = mottled("ra_deck", (0.285, 0.360, 0.315), 0.05, 2.0, 0.08)              # トイレの棟の陸屋根（防水の緑がかった灰）
CANOPY_SEAM = flat("ra_canopy_seam", (0.43, 0.43, 0.42), 0.8)
GREEN = (mottled("ra_green", (0.120, 0.215, 0.170), 0.05, 1.8, 0.08), flat("ra_green_rib", (0.175, 0.290, 0.235), 0.7), flat("ra_green_cap", (0.26, 0.385, 0.32), 0.7))
PAVE = mottled("ra_pave", (0.465, 0.432, 0.375), 0.05, 2.2, 0.07)
PAVE_ALT = mottled("ra_pave_alt", (0.395, 0.365, 0.315), 0.05, 2.2, 0.07)
PAVE_JOINT = flat("ra_pave_joint", (0.285, 0.265, 0.235), 0.9)
SERVICE = mottled("ra_service", (0.31, 0.303, 0.288), 0.06, 2.4, 0.10)       # 裏の通路のコンクリート
LAWN = mottled("ra_lawn", (0.120, 0.205, 0.060), 0.10, 2.0, 0.08)
MEN = glowing("ra_men", (0.020, 0.115, 0.52), 0.30)
WOMEN = glowing("ra_women", (0.62, 0.035, 0.055), 0.30)
# 看板の青・赤・白。特別な色は看板の画素の目印で、light_signs が昼の色に戻し、SIGN_LIGHTS の光を重ねる（ほかの物に使わない）
SIGN_MEN = glowing("ra_sign_men", MEN[2], 0.30, special="light_blue")
SIGN_WOMEN = glowing("ra_sign_women", WOMEN[2], 0.30, special="light_red")
FIGURE = glowing("ra_figure", (0.93, 0.93, 0.93), 0.35, special="grey4")
SIGN_LIGHTS = {"light_blue": ("light_blue", 17), "light_red": ("light_red", 17), "grey4": ("light_white", 12)}      # 目印 → (重ねる光の色, 濃さの上限。31 段)
UNIT = pair("ra_unit", (0.62, 0.62, 0.59), (0.78, 0.78, 0.74), 0.02)          # 室外機
SHUTTER = pair("ra_shutter", (0.40, 0.42, 0.43), (0.52, 0.54, 0.55), 0.02)
SHUTTER_LINE = flat("ra_shutter_line", (0.27, 0.285, 0.295), 0.8)
VENDING = (glowing("ra_vend_white", (0.80, 0.80, 0.78), 0.08), glowing("ra_vend_green", (0.05, 0.30, 0.17), 0.08), glowing("ra_vend_navy", (0.07, 0.10, 0.20), 0.08))
VEND_LAMP = flat("ra_vend_lamp", (0.74, 0.74, 0.74), 0.4, "grey5")             # 自販機の灯り（昼も夜も #DFDFDF）。light_white は warm_paper.py が縁を藤色にする。今の向きでは自販機は隠れて画素に出ない
GOODS = tuple(flat(f"ra_goods_{i}", c) for i, c in enumerate(((0.62, 0.36, 0.08), (0.50, 0.12, 0.07), (0.66, 0.60, 0.44), (0.16, 0.30, 0.10))))
CLOTH = flat("ra_cloth", (0.62, 0.40, 0.12), 0.9)


class Rest(Builder):
    """現代の休憩所の部品を足した Builder"""

    snow_roof = ROOF_SNOW

    def dim(self, side):
        """side の面が日陰なら 1（材質の組の番号）"""
        return int(side == self.shade)

    def skin(self, mats, side, plane, u0, u1, z0, z1, d=0.06):
        self.add(mats[self.dim(side)], fbox(side, plane, u0, u1, z0, z1, 0, d))

    def block(self, x0, x1, y0, y1, z1, mats, base=0.62):
        """箱の壁と腰の石張り。面の表 {側: (面の距離, u0, u1)} を返す"""
        f = {"s": (-y0, x0, x1), "n": (y1, x0, x1), "e": (x1, y0, y1), "w": (-x0, y0, y1)}
        self.add(mats[0], box(x0, x1, y0, y1, 0, z1))
        p, a, b = f[self.shade]
        self.add(mats[1], fbox(self.shade, p, a, b, 0, z1, 0, 0.03))
        for s, (p, a, b) in f.items():
            self.skin(BASE, s, p, a - 0.07, b + 0.07, 0, base, 0.07)
        return f

    def planks(self, side, plane, u0, u1, z0, z1, step=0.62):
        """縦の板張り"""
        self.skin(PLANK, side, plane, u0, u1, z0, z1, 0.10)
        n = max(1, round((u1 - u0) / step))
        self.add(PLANK_GAP, *(fbox(side, plane, u0 + (u1 - u0) * k / n - 0.08, u0 + (u1 - u0) * k / n + 0.08, z0, z1, 0, 0.12) for k in range(1, n)))

    # ---- 屋根・庇
    def edge(self, side, plane, u0, u1, z0, z1):
        """屋根・庇の白い縁。雪では上に雪の厚みが載る"""
        self.add(TRIM[self.dim(side)], fbox(side, plane, u0, u1, z0, z1, -0.14, 0.02))
        if self.snow:
            self.add(P.SNOW, fbox(side, plane, u0, u1, z1, z1 + 0.10, -0.14, 0.0))

    def flat_roof(self, x0, x1, y0, y1, z, t=0.34, seam=0.0, sides="senw", top=CANOPY):
        """平らな屋根・庇。z は下の面、t は縁の厚み。seam は継ぎ目の間隔"""
        self.add(P.WOOD_LT, box(x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, z, z + 0.1))
        self.add(self.snow_roof[0] if self.snow else top, box(x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, z + 0.1, z + t - 0.06 + (0.12 if self.snow else 0)))
        for s, p, a, b in (("s", -y0, x0, x1), ("n", y1, x0, x1), ("e", x1, y0, y1), ("w", -x0, y0, y1)):
            if s in sides:
                self.edge(s, p, a, b, z - 0.02, z + t)
        if seam and not self.snow:
            n = round((x1 - x0) / seam)
            self.add(CANOPY_SEAM, *(box(x0 + (x1 - x0) * k / n - 0.08, x0 + (x1 - x0) * k / n + 0.08, y0 + 0.15, y1 - 0.15, z + 0.1, z + t - 0.03) for k in range(1, n)))

    def posts(self, xs, y, z):
        """庇の柱（木の柱と石の根巻き）"""
        for x in xs:
            self.add(BASE[0], box(x - 0.26, x + 0.26, y - 0.26, y + 0.26, 0, 0.30))
            self.add(POST, box(x - 0.16, x + 0.16, y - 0.16, y + 0.16, 0.30, z))

    # ---- 窓・戸・看板
    def glazing(self, side, plane, u0, u1, z0, z1, n, goods=0):
        """枠つきの大きなガラス n 枚。夜に灯る。goods は下に並ぶ品物の数（店先）"""
        self.add(FRAME, fbox(side, plane, u0 - 0.16, u1 + 0.16, z0 - 0.16, z1 + 0.16, 0, 0.08))
        w = (u1 - u0) / n
        self.add(LIT, *(fbox(side, plane, u0 + w * k + (0.12 if k else 0), u0 + w * (k + 1) - (0.12 if k < n - 1 else 0), z0, z1, 0.02, 0.12) for k in range(n)))
        for i in range(goods):
            g = (u1 - u0) / goods
            self.add(GOODS[(i * 7 + i // 3) % 4], fbox(side, plane, u0 + g * i + 0.10, u0 + g * (i + 1) - 0.10, z0, z0 + (0.42, 0.28, 0.36)[i % 3], 0.05, 0.16))

    def sliding(self, side, plane, c, half, top):
        """売店の入口の自動ドア: 木の枠の中のガラス 2 枚"""
        self.add(POST, fbox(side, plane, c - half - 0.34, c + half + 0.34, 0, top + 0.34, 0, 0.26))
        self.add(FRAME, fbox(side, plane, c - half, c + half, 0.02, top, 0.1, 0.30))
        for a, b in ((c - half + 0.13, c - 0.11), (c + 0.11, c + half - 0.13)):
            self.add(LIT, fbox(side, plane, a, b, 0.10, top - 0.10, 0.1, 0.34))
        self.add(TRIM[1], fbox(side, plane, c - half, c + half, 0.92, 1.08, 0.1, 0.37))          # 衝突防止の帯

    def door(self, side, plane, u, w=0.95, top=2.0, mat=None):
        """裏の鉄の扉"""
        self.add(FRAME, fbox(side, plane, u - w / 2 - 0.14, u + w / 2 + 0.14, 0, top + 0.14, 0, 0.09))
        self.skin(SHUTTER if mat is None else mat, side, plane, u - w / 2, u + w / 2, 0.05, top, 0.13)
        self.add(FRAME, fbox(side, plane, u + w / 2 - 0.30, u + w / 2 - 0.12, 0.9, 1.15, 0, 0.18))

    def shutter(self, side, plane, u0, u1, top):
        """搬入口のシャッター"""
        self.add(FRAME, fbox(side, plane, u0 - 0.18, u1 + 0.18, 0, top + 0.40, 0, 0.09))
        self.skin(SHUTTER, side, plane, u0, u1, 0, top, 0.12)
        self.add(SHUTTER_LINE, *(fbox(side, plane, u0, u1, z, z + 0.12, 0, 0.14) for z in (0.45, 0.90, 1.35, 1.80) if z < top - 0.2))

    def picto(self, side, plane, u, z, woman, s=1.0):
        """トイレの看板 1 枚: 青に男、赤に女の白い人の形。(u, z) は下の辺の中央"""
        def q(pts):
            return fpoly(side, plane, [(u + a * s, z + b * s) for a, b in pts], 0.08, 0.15)
        self.add(FIGURE, fbox(side, plane, u - 0.86 * s, u + 0.86 * s, z, z + 2.20 * s, 0, 0.05))
        self.add(SIGN_WOMEN if woman else SIGN_MEN, fbox(side, plane, u - 0.74 * s, u + 0.74 * s, z + 0.11 * s, z + 2.09 * s, 0, 0.09))
        self.add(FIGURE, disc(side, plane, u, z + 1.68 * s, 0.25 * s, 0.08, 0.15))
        if woman:
            self.add(FIGURE, q([(-0.17, 1.38), (0.17, 1.38), (0.52, 0.62), (-0.52, 0.62)]), q([(-0.24, 0.25), (0.24, 0.25), (0.24, 0.64), (-0.24, 0.64)]))
        else:
            self.add(FIGURE, q([(-0.42, 0.80), (0.42, 0.80), (0.42, 1.38), (-0.42, 1.38)]), q([(-0.25, 0.25), (0.25, 0.25), (0.25, 0.82), (-0.25, 0.82)]))

    def picto_pair(self, side, plane, u, z, s=1.0):
        """男女の看板を並べる"""
        self.picto(side, plane, u - 0.90 * s, z, False, s)
        self.picto(side, plane, u + 0.90 * s, z, True, s)

    def canopy_sign(self, plane, u, z, s):
        """庇の先に下げる男女の看板。裏は庇の縁と同じ白い板"""
        self.picto_pair("s", plane, u, z, s)
        self.skin(TRIM, "n", -plane + 0.01, u - 1.76 * s, u + 1.76 * s, z, z + 2.20 * s, 0.18)
        top = z + 2.20 * s                                    # 笠木。光る面の上の端が、裏の向きから点々に見えないように覆う
        self.add(P.SNOW if self.snow else TRIM[1], fbox("s", plane, u - 1.80 * s, u + 1.80 * s, top - 0.02, top + 0.06, -0.20, 0.10))

    def wc_gate(self, plane, u, woman, top=2.05):
        """トイレの入口: 男女の色の枠と、奥が灯る口"""
        self.add(WOMEN if woman else MEN, fbox("s", plane, u - 0.98, u + 0.98, 0, top + 0.3, 0, 0.16))
        self.add(FRAME, fbox("s", plane, u - 0.68, u + 0.68, 0, top, 0, 0.18))
        self.add(LIT, fbox("s", plane, u - 0.54, u + 0.54, 0.02, top - 0.1, 0, 0.20))

    # ---- 設備・小物
    def vending(self, x0, y, kinds):
        """自動販売機の並び（正面は -y、背は y）"""
        for i, k in enumerate(kinds):
            x = x0 + 1.12 * i
            self.add(VENDING[k], box(x, x + 1.0, y - 0.72, y, 0.06, 1.72))
            self.add(FRAME, box(x + 0.12, x + 0.88, y - 0.76, y - 0.7, 0.72, 1.58))
            self.add(VEND_LAMP, box(x + 0.22, x + 0.78, y - 0.80, y - 0.7, 0.86, 1.46))
            self.add(FRAME, box(x + 0.20, x + 0.80, y - 0.76, y - 0.7, 0.24, 0.46))

    def aircon(self, side, plane, u, z=0.12):
        """室外機（壁の前に置く）"""
        self.add(IRON, fbox(side, plane, u - 0.5, u + 0.5, 0, z, 0.1, 0.62))
        self.skin(UNIT, side, plane + 0.12, u - 0.62, u + 0.62, z, z + 1.02, 0.55)
        self.add(STEEL, disc(side, plane + 0.67, u - 0.12, z + 0.51, 0.38, 0, 0.04))
        self.add(UNIT[0], disc(side, plane + 0.67, u - 0.12, z + 0.51, 0.13, 0.02, 0.07))
        if self.snow:
            self.add(P.SNOW, fbox(side, plane + 0.12, u - 0.62, u + 0.62, z + 1.02, z + 1.16, 0, 0.55))

    def fan(self, side, plane, u, z):
        """換気扇のフード"""
        self.skin(UNIT, side, plane, u - 0.42, u + 0.42, z, z + 0.62, 0.34)
        self.add(STEEL, fbox(side, plane, u - 0.30, u + 0.30, z + 0.10, z + 0.36, 0.2, 0.38))

    def louver(self, side, plane, u, w, z0, z1):
        self.add(FRAME, fbox(side, plane, u - w / 2, u + w / 2, z0, z1, 0, 0.08))
        n = max(2, round((z1 - z0) / 0.30))
        self.add(SHUTTER_LINE, *(fbox(side, plane, u - w / 2 + 0.1, u + w / 2 - 0.1, z0 + (z1 - z0) * (k + 0.35) / n, z0 + (z1 - z0) * (k + 0.8) / n, 0, 0.12) for k in range(n)))

    def pipe(self, side, plane, u, z):
        """縦どい"""
        self.add(SHUTTER_LINE, fbox(side, plane, u - 0.13, u + 0.13, 0, z, 0, 0.24))

    def bench(self, x, y, half=0.85):
        self.add(IRON, box(x - half + 0.15, x - half + 0.40, y - 0.2, y + 0.2, 0, 0.36), box(x + half - 0.40, x + half - 0.15, y - 0.2, y + 0.2, 0, 0.36))
        self.add(P.SNOW if self.snow else P.WOOD_LT, box(x - half, x + half, y - 0.28, y + 0.28, 0.36, 0.52))

    def bins(self, x, y):
        """分別のごみ箱"""
        for i, m in enumerate((VENDING[1], GOODS[0], VENDING[2])):
            self.add(UNIT[0], box(x + 0.56 * i, x + 0.56 * i + 0.50, y - 0.5, y, 0, 0.78))
            self.add(m, box(x + 0.56 * i, x + 0.56 * i + 0.50, y - 0.5, y, 0.78, 0.98))

    def planter(self, x0, x1, y0, y1, seed):
        """石の縁の植え込み"""
        self.add(BASE[1], box(x0, x1, y0, y1, 0, 0.32))
        self.add(P.SNOW if self.snow else LAWN, box(x0 + 0.18, x1 - 0.18, y0 + 0.18, y1 - 0.18, 0.3, 0.38))
        n = max(1, round((x1 - x0) / 0.95))
        for i in range(n):
            self.bush(x0 + (x1 - x0) * (i + 0.5) / n, (y0 + y1) / 2, min(0.52, (y1 - y0) / 2), 0.92 + 0.12 * (i % 2), seed + 3 * i)

    def noticeboard(self, x, y):
        """案内板（道の線だけの地図。文字なし）"""
        self.add(POST, box(x - 1.0, x - 0.78, y - 0.1, y + 0.1, 0, 1.9), box(x + 0.78, x + 1.0, y - 0.1, y + 0.1, 0, 1.9))
        self.add(TRIM[0], box(x - 0.9, x + 0.9, y - 0.14, y + 0.1, 0.62, 1.8))
        self.add(GOODS[2], box(x - 0.76, x + 0.76, y - 0.18, y, 0.76, 1.66))
        self.add(LAWN, box(x - 0.76, x - 0.1, y - 0.20, y, 1.22, 1.66))
        self.add(MEN, box(x - 0.76, x + 0.76, y - 0.22, y, 1.02, 1.18))
        self.add(CLOTH, box(x + 0.22, x + 0.40, y - 0.24, y, 0.76, 1.66))
        self.add(P.SNOW if self.snow else POST, box(x - 1.12, x + 1.12, y - 0.32, y + 0.24, 1.86, 2.02))

    # ---- 敷地
    def grounds(self, hy, y1, clear):
        """敷地: 手前の広場の敷石と、y1 より奥の裏の通路。雪では、庇の下と入口の前（clear の四角）だけ敷石が出る"""
        if self.snow:
            self.ground(P.SNOW_OPEN, box(-15, 15, -hy, hy, UNDER, -0.01))
        else:
            self.ground(PAVE, box(-15, 15, -hy, y1, UNDER, -0.01))
            self.ground(SERVICE, box(-15, 15, y1, hy, UNDER, -0.01))
        for x0, x1, a, b in clear if self.snow else [(-15, 15, -hy, y1)]:
            self.ground(PAVE, box(x0, x1, a, b, -0.05, 0.0))
            w, d = 2.5, 1.25
            for i in range(int(-15 / w), int(15 / w)):
                for j in range(int(-hy / d), int(y1 / d) + 1):
                    if (i * 3 + j * 5 + i * j) % 7 in (0, 3):
                        g = max(x0, i * w), min(x1, (i + 1) * w), max(a, j * d), min(b, (j + 1) * d)
                        if g[1] - g[0] > 0.1 and g[3] - g[2] > 0.1:
                            self.ground(PAVE_ALT, box(*g, -0.05, 0.006))
            self.ground(PAVE_JOINT, *(box(x0, x1, j * d - 0.07, j * d + 0.07, -0.05, 0.012) for j in range(int(-hy / d) + 1, int(y1 / d) + 1) if a < j * d < b),
                        *(box(i * w - 0.07, i * w + 0.07, a, b, -0.05, 0.012) for i in range(-5, 6) if x0 < i * w < x1))

    def tactile(self, *rects):
        """黄色い点字ブロック。rects は (x0, x1, y0, y1)"""
        self.ground(YELLOW, *(box(*q, -0.05, 0.03) for q in rects))

    def pools(self, x0, x1, y, ry, peak, step=2.6):
        """庇の下の灯りが広場にこぼれる光の並び"""
        n = max(1, round((x1 - x0) / step))
        self.spills += [(x0 + (x1 - x0) * k / n, y, step * 1.15, ry, peak) for k in range(n + 1)]


def rest(m, layout):
    """切妻の大屋根の売店（入口の上に、ガラスの妻を正面へ向けた小屋根）と、陸屋根のトイレの棟。間は庇の続く通路"""
    k = Rest(m, layout, GREEN, WALL)
    x0, x1, y0, y1 = -13.6, 4.0, -2.6, 7.6                     # 売店
    p0, p1, q0, q1 = 7.6, 13.7, -2.0, 4.6                      # トイレ
    ce, cx = y0 - 1.75, -4.8                                   # 庇の手前の端、入口の中心
    k.grounds(10, 7.7, [(x0, p1, ce, y0 + 0.6), (cx - 1.8, cx + 1.8, -10, ce), (9.0, 12.4, -10, ce), (x1, p0, ce, 7.7)])
    k.block(x0, x1, y0, y1, 3.55, WALL)
    k.block(p0, p1, q0, q1, 3.55, TILE)
    # 売店の大屋根
    ov, slope, zw = 0.70, 0.36, 3.55
    a, b, c, d = x0 - 0.75, x1 + 0.75, y0 - ov, y1 + ov
    yc = (c + d) / 2
    ze = zw - ov * slope + 0.05
    top = ze + (yc - c) * slope
    north = k.far[1]                                           # 1 なら裏の面が棟の向こう
    k.plane([(a, c), (b, c), (b, yc), (a, yc)], lambda x, y: ze + (y - c) * slope, 1, step=1.0, w=0.24, ribs=north > 0)
    k.plane([(b, d), (a, d), (a, yc), (b, yc)], lambda x, y: ze + (d - y) * slope, 1, step=1.0, w=0.24, ribs=north < 0)
    cap = k.snow_roof[0] if k.snow else k.roof[2]
    k.add(cap, box(a, b, yc - 0.28, yc + 0.28, top - 0.02, top + (0.40 if k.snow else 0.32)))
    k.edge("s", -c, a, b, ze - 0.22, ze + 0.17)
    k.edge("n", d, a, b, ze - 0.22, ze + 0.17)
    for side, x, xi in (("e", b, x1), ("w", a, x0)):
        sg = 1 if side == "e" else -1
        k.add(PLANK[k.dim(side)], ex_x([(y0, zw - 0.1), (y1, zw - 0.1), (yc, top - 0.05)], xi - 0.1, xi + 0.06))
        k.add(PLANK_GAP, *(ex_x([(yy - 0.08, zw - 0.1), (yy + 0.08, zw - 0.1), (yy + 0.08, zz), (yy - 0.08, zz)], xi - 0.1, xi + sg * 0.10)
                           for yy in [yc + 0.8 * i for i in range(-5, 6)] for zz in [top - 0.15 - abs(yy - yc) * slope]))
        k.louver(side, abs(xi) + 0.08, yc, 1.7, 3.95, 4.75)
        for ya in (c, d):
            q = [(ya, ze - 0.24), (yc, top - 0.24), (yc, top + 0.24), (ya, ze + 0.24)]
            k.add(TRIM[k.dim(side)], ex_x(q, x - 0.08, x + 0.08))
    # 入口の小屋根: 棟は正面へ向く。妻はガラス
    h, gs, gy, gz = 3.5, 0.55, y0 - 2.15, 3.40
    gt = gz + h * gs
    back = c + (gt - ze) / slope + 0.25
    for sg in (-1, 1):
        # 谷に合わせ、大屋根に潜る所までで切る
        yv = c + (gz - ze) / slope + 0.25
        poly = [(cx + sg * h, gy), (cx, gy), (cx, back), (cx + sg * h, yv)]
        k.plane(poly, lambda x, y: gz + (h - abs(x - cx)) * gs, 0, step=1.0, w=0.24, grid=gy + 0.6, ribs=k.far[0] != sg)
    k.add(cap, box(cx - 0.25, cx + 0.25, gy, back - 0.2, gt + 0.02, gt + (0.42 if k.snow else 0.34)))
    k.add(LIT, ex_y([(cx - h + 0.75, gz + 0.12), (cx + h - 0.75, gz + 0.12), (cx, gt - 0.42)], gy + 0.14, gy + 0.6))
    k.add(FRAME, ex_y([(cx - h + 0.35, gz - 0.05), (cx + h - 0.35, gz - 0.05), (cx, gt - 0.08)], gy + 0.22, gy + 0.62))
    for u in (-1.2, 0.0, 1.2):
        k.add(POST, box(cx + u - 0.13, cx + u + 0.13, gy + 0.04, gy + 0.5, gz, gt - 0.2 - abs(u) * gs))
    k.add(POST, box(cx - h + 0.3, cx + h - 0.3, gy + 0.0, gy + 0.55, gz - 0.24, gz + 0.12))
    for sg in (-1, 1):
        k.add(TRIM[k.dim("s")], ex_y([(cx + sg * h, gz - 0.24), (cx, gt - 0.24), (cx, gt + 0.22), (cx + sg * h, gz + 0.22)], gy - 0.08, gy + 0.08))
    # 庇: 売店からトイレまで一続き
    zc = 2.80
    k.flat_roof(x0 - 0.4, p1 + 0.4, ce, y0 + 0.02, zc, 0.36, seam=2.3)
    k.flat_roof(x1 - 0.02, p0 + 0.02, y0 + 0.02, 3.4, zc, 0.36, sides="n")
    k.posts((-13.2, -10.4, cx - 2.6, cx + 2.6, 1.0, 4.4, 7.3, 10.7, 13.7), ce + 0.32, zc)
    k.posts((x1 + 0.5, p0 - 0.5), 3.0, zc)
    # 売店の正面
    k.glazing("s", -y0, -13.0, -7.3, 0.40, 2.35, 5, goods=10)
    k.sliding("s", -y0, cx, 1.35, 2.25)
    k.glazing("s", -y0, -2.4, 3.3, 0.40, 2.35, 5, goods=10)
    k.bins(1.6, y0 - 0.2)
    k.bench(-9.0, y0 - 0.85)
    k.bench(-11.6, y0 - 0.85)
    k.vending(4.3, 3.0, (1, 0, 2))
    # トイレの棟
    k.flat_roof(p0 - 0.45, p1 + 0.45, q0 - 0.45, q1 + 0.45, 3.55, 0.42, top=DECK)
    k.add(UNIT[0], box(9.0, 10.3, 1.6, 2.8, 3.8, 4.5), box(11.6, 12.6, 1.8, 2.7, 3.8, 4.4))
    k.add(P.SNOW if k.snow else CANOPY_SEAM, box(8.9, 10.4, 1.5, 2.9, 4.5, 4.66), box(11.5, 12.7, 1.7, 2.8, 4.4, 4.56))
    k.wc_gate(-q0, 9.2, False)
    k.wc_gate(-q0, 12.2, True)
    k.canopy_sign(-ce + 0.10, 10.7, 1.98, 0.87)                 # 笠木の上の端 3.95 は、トイレの棟の屋根の縁 3.97 より下
    k.planks("e", p1, -1.95, 2.35, 0.62, 3.5)
    k.picto_pair("e", p1 + 0.12, 0.15, 1.25, 0.75)
    k.glazing("e", p1, 2.7, 4.0, 2.2, 2.85, 2)
    k.louver("w", -p0, 1.2, 1.6, 2.0, 2.6)
    k.planks("n", q1, 10.6, 13.65, 0.62, 3.5)
    k.picto_pair("n", q1 + 0.12, 12.1, 1.30, 0.66)
    k.door("n", q1, 9.9, 0.9)
    k.louver("n", q1, 8.4, 1.1, 2.1, 2.8)
    # 売店の側面と裏
    for u in (-0.9, 1.7):
        k.glazing("w", -x0, u - 0.9, u + 0.9, 0.95, 2.45, 2)
    k.door("w", -x0, 4.0)
    k.fan("w", -x0, 5.7, 2.2)
    k.aircon("w", -x0, 6.1)
    k.glazing("e", x1, 3.9, 5.7, 1.1, 2.4, 2)
    k.door("e", x1, 6.7, 0.85)
    k.shutter("n", y1, -12.8, -10.0, 2.15)
    k.door("n", y1, -8.7)
    for u in (-7.0, -5.4):
        k.fan("n", y1, u, 2.1)
    for u in (-7.0, -5.5, -4.0):
        k.aircon("n", y1, u)
    for u in (-1.9, 0.5):
        k.glazing("n", y1, u - 0.8, u + 0.8, 1.45, 2.4, 2)
    k.door("n", y1, 2.6)
    for u in (-13.4, -3.1, 3.8):
        k.pipe("n", y1, u, 3.3)
    # 広場と裏の植え込み
    if not k.snow:
        k.ground(LAWN, box(7.4, 15, 5.8, 10, -0.05, 0.01))
        k.ground(PAVE_JOINT, box(7.2, 7.4, 5.6, 10, -0.05, 0.02), box(7.2, 15, 5.6, 5.8, -0.05, 0.02))
    H.tree(m, 8.9, 8.5, 3.4, 1.3, 5)
    H.tree(m, 13.7, 8.6, 3.1, 1.15, 9)
    for x, y, i in ((11.3, 9.0, 0), (14.2, 6.6, 1)):
        k.bush(x, y, 0.55, 0.9, 71 + i)
    k.planter(-13.6, -8.6, -7.6, -6.3, 3)
    k.planter(-1.2, 3.6, -7.6, -6.3, 33)
    H.tree(m, -11.1, -6.95, 3.0, 1.0, 13)
    k.bench(-11.1, -8.3, 1.1)
    k.bench(1.2, -8.3, 1.1)
    k.noticeboard(6.2, -6.2)
    # 点字ブロック: 敷地の縁から、売店の戸の前と、男女のトイレの戸口まで（10.7 の柱をよける）
    w, wx, turn = 0.17, 9.9, q0 - 1.15
    k.tactile((cx - w, cx + w, -10, y0 - 0.34), (cx - 0.8, cx + 0.8, y0 - 0.78, y0 - 0.34))
    k.tactile((wx - w, wx + w, -10, turn), (9.2 - w, 12.2 + w, turn - w, turn + w),
              *((u - w, u + w, turn, q0 - 0.18) for u in (9.2, 12.2)), *((u - 0.5, u + 0.5, q0 - 0.58, q0 - 0.18) for u in (9.2, 12.2)))
    k.pools(-12.6, 12.8, ce - 0.2, 2.2, 13)
    k.spills += [(cx, ce - 0.9, 2.8, 2.8, 17), (5.8, 1.6, 1.8, 1.8, 11)]
    return k


KINDS = {"rest": rest}


# ---------------------------------------------------------------- 夜に光る看板
def _raw_cells(name, size, layout, snow):
    """wa_parts が残した描いたままの絵（特別な色に替える前）を、シートのマスの順のセルに切る。ずらし方は wa_parts._draw と同じ"""
    im = load_rgba8(os.path.join(R.WORK, f"{name}_l{layout}_{'snow' if snow else 'summer'}.png"))
    off, base = (len(im) - CELL) // 2, GROUND_CY + BUILDING_DROP
    cy = base + off if off else base - (sum(size) - 2) * 16 * SCALE
    rgb = finalize(im)[0]
    for x, y in SB.centres(size, layout):
        yield np.roll(rgb, (-round((x - y) * SB.UY) - cy + base, -round((x + y) * SB.UX) - off), (0, 1))[:CELL, :CELL]


def _light(day, color, most):
    """昼の色 day（n×3）に光の色 color を重ねる → (下の絵の色, アルファ)。重ねた後の昼の色が day に戻るように下の絵を直す。
    直せる範囲（0〜255）に入る、いちばん濃い段を画素ごとに選ぶ（本体の計算が粗くなる 8・16・24 段は使わない）"""
    under, level = day.astype(float), np.zeros(len(day), int)
    for lv in range(1, most + 1):
        if lv % 8:
            a = lv / 32
            q = (day - a * np.array(color)) / (1 - a)
            ok = ((q >= -4) & (q <= 259)).all(1)
            under[ok], level[ok] = q[ok], lv
    return np.clip(under + 0.5, 0, 255).astype(np.uint8), np.where(level > 0, 255 - 8 * (31 - level), 0).astype(np.uint8)


def light_signs(name, size):
    """看板の画素を、昼は描いたままの色、夜だけ光る色にする: 奥の絵を直した色にし、手前の絵に半透明の光る色を重ねる"""
    path = R.sheet_path(name + ".png")
    out = load_rgba8(path).copy()
    layouts, seasons = P.asked(4)
    n = size[0] * size[1]
    for snow in seasons:
        for layout in layouts:
            for i, raw in enumerate(_raw_cells(name, size, layout, snow)):
                x = slice((layout * n + i) * CELL, (layout * n + i + 1) * CELL)
                back, front = (out[r * CELL:(r + 1) * CELL, x] for r in (int(snow), 2 + int(snow)))
                marks = {m: (back[..., 3] > 0) & (back[..., :3] == SPECIAL[m][0]).all(-1) for m in SIGN_LIGHTS}
                for m, at in marks.items():
                    if at.any():
                        color, most = SIGN_LIGHTS[m]
                        under, alpha = _light(raw[at], SPECIAL[color][0], most)
                        back[at, :3] = finalize(np.dstack([under[None], np.full((1, len(under)), 255, np.uint8)]))[0][0]
                        lit = np.zeros(at.shape, np.uint8)
                        lit[at] = alpha
                        front[lit > 0] = np.dstack([np.full_like(lit, v) for v in SPECIAL[color][0]] + [lit])[lit > 0]
    save_rgba(path, out)


def sheet(name, kind):
    """シート name を描く"""
    wa_parts.sheet(name, SIZES[kind], KINDS[kind])
    light_signs(name, SIZES[kind])
