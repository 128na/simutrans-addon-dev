"""寺の鐘楼（#1719。catalog.BELFRY_BUILDINGS。1×1 の名所の建物）の形。正面は -y。特定の寺の写しにしない。朱は使わない。

目地のある 2 段の石の基壇、内へ傾く四本柱、梵鐘と撞木、入母屋の瓦屋根。瓦・木・石・雪の材質は本堂（temple.py）と同じで、足元に同じ白砂を敷く。
座標・描く流れは wa_parts.py（1 マス = 10 = 26.4m）。夜の灯は無いので、シートは夏・雪の 2 行だけ（列は向き。正面が南・東・北・西）。
手前の隅の柱はいつも画面の真ん中に立つ。鐘を基壇の真ん中に吊ると柱に隠れるので、画面の横へ BELL_SHIFT だけ寄せて隣の柱との間に見せる。
撞木はカメラに近い側（世界の -y か +x）に吊る。奥の側では軒と鐘に隠れる。このため鐘と撞木の位置は、向きごとに建物の中で違う。
"""
import sheetlib as R
import temple as T
import temple_sand
import wa_materials
import wa_parts as W
from mathutils import Vector
from sheetlib import station_parts as P
from sheetlib.cells import load_rgba8, save_rgba
from sheetlib.core import CELL, SCALE, TRANSPARENT
from sheetlib.depot_model import _prism, box, cyl, fbox, flat, mottled

BRONZE = flat("bf_bronze", (0.25, 0.46, 0.36), 0.6)              # 緑青の鐘
BRONZE_LT = flat("bf_bronze_lt", (0.47, 0.70, 0.57), 0.6)        # 鐘の帯と駒の爪
BRONZE_DK = flat("bf_bronze_dk", (0.13, 0.26, 0.20), 0.6)        # 帯の下の陰
LOG = flat("bf_log", (0.62, 0.43, 0.24), 0.8)                    # 撞木
RISER = mottled("bf_riser", (0.40, 0.392, 0.36), 0.07, 2.2, 0.10)   # 基壇の側面。踏み面より暗くして、段と白砂との境を見せる
JOINT = flat("bf_joint", (0.17, 0.165, 0.15), 0.9)               # 石の目地
P.EMIT.update({BRONZE: 0.13, BRONZE_LT: 0.14, BRONZE_DK: 0.08, LOG: 0.10})

RIDGE_M = 9.5                      # 棟の高さ（m）。8m では鐘が軒に隠れる
TIERS = ((1.14, 0.0, 0.128), (0.984, 0.128, 0.383))              # 基壇の段: 半分の幅・下・上（6m 角・高さ 1m）
BZ = TIERS[-1][2]
RIDGE_UP = 0.36                    # 棟瓦の、屋根の面から上の高さ
HX, HY = 1.44, 1.14                # 軒の半分
HIP, SLOPE_LO, SLOPE_HI = 0.46, 0.40, 0.88                       # 入母屋の隅の幅と、下・上の勾配
FOOT, HEAD, POST = 0.84, 0.70, 0.105                             # 柱の足元・上の位置と、太さの半分
BELL_R, BELL_H, BELL_Z = 0.40, 1.00, BZ + 0.36
LOOK = wa_materials.Look(wood=1.2, wall=1.0, block=0.5)      # block = _base の目地の間隔
BELL_SHIFT = 0.40                  # 鐘を寄せる量（世界座標の x と y の両方。画面の横で約 5px）


class Belfry(W.Builder):
    """小さい屋根に合わせて、棟と軒を細くした部品の入れ物。雪は本堂と同じ色にする"""

    def add(self, mat, *geos):
        super().add({P.SNOW: T.SNOW, P.SNOW_LOW: T.SNOW_LOW}.get(mat, mat), *geos)

    def ridge(self, p, q, big=True, ends=True):
        _, rib, cap = self.roof
        cap = T.SNOW if self.snow else cap
        if not big:
            self.add(cap, W.beam(p, q, 0.24, 0.10, 0.34))
            return
        fin = lambda mat, *a: self.m.add("fin", mat, W.beam(*a))          # 影を落とさない（落とすと、日陰の屋根に暗い斑が出る）
        fin(rib, p, q, 0.30, 0, 0.22)
        fin(cap, p, q, 0.38, 0.22, RIDGE_UP)
        for e, o in ((p, q), (q, p)):                                     # 鬼瓦
            d = Vector((e[0] - o[0], e[1] - o[1], 0)).normalized()
            at = lambda t: (e[0] + d.x * t, e[1] + d.y * t, e[2])
            fin(rib, at(-0.08), at(0.12), 0.34, 0, 0.42)
            if self.snow:
                fin(T.SNOW, at(-0.08), at(0.14), 0.38, 0.28, 0.48)

    def fascia(self, x0, x1, y0, y1, z, sides="senw"):
        """軒先: 瓦の端の明るい線と、その下の木口の濃い線"""
        for s, a, b, p in (("s", x0, x1, -y0), ("n", x0, x1, y1), ("e", y0, y1, x1), ("w", y0, y1, -x0)):
            if s in sides:
                self.add(T.SNOW if self.snow else self.roof[2], fbox(s, p, a, b, z + 0.04, z + 0.19, -0.05, 0.04))
                self.add(T.EAVES, fbox(s, p, a, b, z - 0.14, z + 0.04, -0.14, 0))


def _post(sx, sy, z0, z1):
    """内へ傾く柱"""
    ring = lambda c, z: [(sx * c + dx * POST, sy * c + dy * POST, z) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return _prism(ring(FOOT, z0), ring(HEAD, z1))


def _base(k):
    """石の基壇 2 段と、正面の石段 1 段。下の段は踏み面と側面を同じ中間の灰にして 2px の帯に、上の段は暗い側面を 2px の帯にして目地を入れる
    （1px ごとに明暗を変えると、2:1 の斜めの線が市松に崩れる）"""
    for (h, z0, z1), mat in zip(TIERS, (T.STEP_TOP, RISER)):
        k.add(mat, box(-h, h, -h, h, z0, z1 - 0.01))
    for side in "senw":
        k.add(JOINT, *(fbox(side, h, u - 0.06, u + 0.06, z0, z1 - 0.01, 0, 0.02) for u in (-0.50, 0.0, 0.50)))
    h, z0, z1 = TIERS[-1]
    k.add(T.STEP_TOP, box(-h, h, -h, h, BZ - 0.01, BZ))
    y = -TIERS[0][0]
    k.add(RISER, box(-0.56, 0.56, y - 0.36, y + 0.02, 0, 0.11))
    k.add(T.PATH_SNOW if k.snow else T.STONE_LT, box(-0.56, 0.56, y - 0.36, y + 0.02, 0.11, 0.128))
    if k.snow:                                           # 吹き込む縁だけに積もる
        for h, w, z in ((TIERS[0][0], TIERS[0][0] - TIERS[1][0], TIERS[0][2]), (TIERS[1][0], 0.18, BZ)):
            k.add(T.SNOW, *(box(*q, z, z + 0.02) for q in ((-h, h, -h, -h + w), (-h, h, h - w, h), (-h, -h + w, -h, h), (h - w, h, -h, h))))


def _bell(k, layout, eave):
    local = lambda x, y: ((x, y), (y, -x), (-x, -y), (-y, x))[layout]      # 世界座標 → 建物の座標
    s, d = (BELL_SHIFT, (0, -1)) if layout < 2 else (-BELL_SHIFT, (1, 0))  # 鐘を寄せる側と、撞木の側
    (x, y), r, h, z = local(s, s), BELL_R, BELL_H, BELL_Z
    prof = ((0.0, 1.0), (0.10, 0.96), (0.45, 0.90), (0.78, 0.82), (0.92, 0.62), (1.0, 0.24))
    ring = lambda a, b, ra, rb: cyl(x, y, r * ra, z + h * a, z + h * b, r * rb, n=16)
    k.add(BRONZE, *(ring(a[0], b[0], a[1], b[1]) for a, b in zip(prof, prof[1:])))
    k.add(BRONZE_LT, ring(0.0, 0.12, 1.04, 1.02), ring(0.50, 0.62, 0.94, 0.91))
    k.add(BRONZE_DK, ring(0.12, 0.20, 0.985, 0.965))
    k.add(W.TIMBER, box(x - 0.06, x + 0.06, y - 0.06, y + 0.06, z + h - 0.04, eave + 0.1))
    zl = z + h * 0.34
    at = lambda q: (*local(s + d[0] * q, s + d[1] * q), zl)
    k.add(LOG, W.beam(at(r + 0.03), at(r + 1.00), 0.18, -0.08, 0.10))
    for q in (r + 0.30, r + 0.80):
        a, b, _ = at(q)
        k.add(W.SASH, box(a - 0.035, a + 0.035, b - 0.035, b + 0.035, zl, eave))


def build(m, layout):
    k = Belfry(m, layout, W.KAWARA, T.WHITE)
    _base(k)
    eave = RIDGE_M / T.UNIT_M - RIDGE_UP - HIP * SLOPE_LO - (HY - HIP) * SLOPE_HI
    k.irimoya(-HX, HX, -HY, HY, eave, HIP, SLOPE_LO, SLOPE_HI, wall=T.WHITE)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.add(T.STONE_LT, box(sx * FOOT - 0.16, sx * FOOT + 0.16, sy * FOOT - 0.16, sy * FOOT + 0.16, BZ, BZ + 0.07))      # 礎石
            k.add(W.TIMBER, _post(sx, sy, BZ + 0.05, eave + 0.12))
    a, b, z0, z1 = HEAD + 0.28, 0.08, eave - 0.24, eave                    # 頭貫（柱の外へ木鼻を出す）
    for s in (-1, 1):
        k.add(W.TIMBER, box(-a, a, s * HEAD - b, s * HEAD + b, z0, z1), box(s * HEAD - b, s * HEAD + b, -a, a, z0, z1))
    _bell(k, layout, eave)
    return k


def sheet(name):
    """シート name を描く。行 = 夏・雪、列 = 向き（正面が南・東・北・西）。歩道の白砂のシートの後に描く（render_after.py）"""
    W.sheet(name, (1, 1), build, LOOK)
    path = R.sheet_path(name + ".png")
    out, floor = load_rgba8(path)[:2 * CELL].copy(), load_rgba8(R.sheet_path(T.SAND_SHEET))      # 灯が無いので、足元の光の行は捨てる
    for season, row in enumerate(T.SAND_ROWS):
        cell = floor[row * CELL:(row + 1) * CELL, T.SAND_COL * CELL:(T.SAND_COL + 1) * CELL]
        temple_sand.compose(out, cell, (1, 1), W.LAYOUTS, season, SCALE, TRANSPARENT)
    save_rgba(path, out)
