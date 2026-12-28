"""町の寺の本堂（#1716。2×2 の名所の建物）の形。正面は -y、敷地は x・y とも ±10 で、建物は中央。特定の寺の写しにしない。朱は使わない。

    build(roof, ridge_m, scale) の roof = irimoya（入母屋。正面に小さな向拝）・yosemune（寄棟。向拝なし）、ridge_m = 棟の高さ（m）、scale = 平面の大きさの倍率（Dims）
本番は ami_temple_hall = 既定の値（入母屋・棟 17m・1.35 倍）。
瓦の色は wa_parts.KAWARA（駅舎・旅館と同じ）、描く流れとシートの並びは wa_parts.py。
屋根は軒から棟へ少し反り、隅の軒がわずかに上がる。wa_parts の屋根は平らな面なので、ここで格子の面を作る。
敷地は舗装しない。描くのは建物・石の基壇・正面の石段・石灯籠だけで、残りは透明（本体の地面や、敷いた白砂が見える）。
夜に灯るのは正面の障子と石灯籠だけ。足元の光は石段のいちばん下の広い段と石灯籠の台石に置き、石の縁より手前で消す（縁まで届くと、光が四角く見える）。
"""
import numpy as np
import sheetlib as R
import wa_parts
from shrine_parts import STONE, UNDER, grid_slab, sag
from sheetlib import station_parts as P
from sheetlib.cells import SPECIAL, load_rgba8, put_glow, save_rgba
from sheetlib.core import CELL, TRANSPARENT
from sheetlib.depot_model import LIT, _prism, box, ex_x, fbox, flat, fpoly, mottled
from sheetlib.station_canopy import _under_glow
from sheetlib.station_house import shell_x
from wa_parts import BOARD, KAWARA, PAPER, PAPER_SHADE, SASH, SHOJI, TIMBER, Builder, pair

SIZE = (2, 2)
SAND_SHEET = "ami_sidewalk_gravel_white.png"      # 足元の白砂の元。列 9 の行 3・7 が夏・雪の十字（歩道のシートの並び）
SAND_COL, SAND_ROWS = 9, (3, 7)
UNIT_M = 2.64                      # モデルの 1 = 2.64m（1 マス 26.4m）
WHITE = pair("te_plaster", (0.80, 0.775, 0.70), (0.95, 0.92, 0.83), 0.03)          # 白壁
DECK = mottled("te_deck", (0.335, 0.205, 0.115), 0.07, 2.0, 0.08)                  # 縁の床板
DECK_EDGE = flat("te_deck_edge", (0.43, 0.275, 0.155), 0.85)                       # 縁の端の明るい線
EAVES = flat("te_eaves", (0.185, 0.108, 0.060), 0.85)                              # 軒の木口
STONE_LT = flat("te_stone_lt", (0.70, 0.685, 0.635), 0.9)                          # 基壇と石段の角の明るい線
SNOW = flat("te_snow", (0.890, 0.885, 0.970), 0.9)                                 # 屋根の雪。station_parts の SNOW は、広い屋根だと地面の雪より水色に見える
SNOW_LOW = flat("te_snow_low", (0.675, 0.690, 0.830), 0.9)                         # 雪の屋根の瓦の筋
PATH_SNOW = flat("te_path_snow", (0.60, 0.595, 0.665), 0.95)                       # 雪かきした石段の前と台石
STEP_TOP = flat("te_step_top", (0.50, 0.49, 0.455), 0.9)                           # 石段の踏み面。基壇より 1 段暗くして、白砂と分ける
STEP_EDGE = flat("te_step_edge", (0.25, 0.235, 0.215), 0.9)                        # 石段の鼻先の暗い線（約 1px）
P.EMIT.update({SNOW: 0.07, SNOW_LOW: 0.07, PATH_SNOW: 0.21})

# 寸法（モデルの単位）
CY = 0.45                          # 建物の中心の y（正面の階段の分だけ奥へ寄せる）
ZE = 2.86                          # 軒先の瓦の高さ（7.5m）
FZ = 0.62                          # 縁の高さ
PZ = 0.20                          # 石の基壇の高さ（0.5m）
PLINTH = 0.50                      # 基壇の、縁からの出
RIDGE = 0.50                       # 大棟の、屋根の面から上の高さ
RIB, RIB_W = 0.80, 0.32            # 瓦の筋の間隔（約 5px）と幅（約 2px）


class Dims:
    """平面の寸法（モデルの単位）。scale = 1 で壁 20.1×16.1m・屋根 25.6×21.6m、1.35 で壁 27.1×21.7m・屋根 33.2×27.8m。大きくしても壁の高さは変わらないので、軒の出と縁の幅は控えめに広げる（軒が深すぎると障子が隠れる）"""

    def __init__(self, scale=1.0):
        self.scale = scale
        self.bx, self.by = 3.80 * scale, 3.05 * scale                    # 壁の半分
        eave = 1.05 + 0.29 * (scale - 1)                                 # 軒の出（壁から）
        self.hx, self.hy = self.bx + eave, self.by + eave                # 軒の半分
        self.ver = 0.82 + 0.50 * (scale - 1)                             # 縁の、壁からの幅


class Roof:
    """四方へ流れる屋根の面。t = 0（軒）〜1（棟）。run = 妻の側の流れの奥行き、end = 四方へ流れる所の終わりの t（入母屋は途中、寄棟は 1）"""

    def __init__(self, k, apex, run, end, up=0.24):
        self.d = k.d
        self.prof, self.run, self.end, self.up, self.far = sag(ZE, apex, 1.22), run, end, up, k.far

    def half(self, side, t):
        """高さ t での、面の横の半分"""
        return self.d.hx - self.run * t if side in "sn" else self.d.hy * (1 - t)

    def lift(self, side, t, v):
        """隅の軒の反り。v は横の位置。カメラからいちばん遠い隅は反らせない（大棟の向こうに角のように突き出る）"""
        sx, sy = (1 if v > 0 else -1, 1 if side == "n" else -1) if side in "sn" else (1 if side == "e" else -1, 1 if v > 0 else -1)
        if (sx, sy) == self.far:
            return 0.0
        u = min(1.0, abs(v) / max(0.01, self.half(side, t)))
        return self.up * max(0.0, 1 - t / 0.42) ** 1.4 * max(0.0, (u - 0.40) / 0.60) ** 2

    def at(self, side, t, v, dz=0.0):
        z = self.prof(t) + self.lift(side, t, v) + dz
        if side in "sn":
            return v, CY + (-1 if side == "s" else 1) * self.d.hy * (1 - t), z
        return (1 if side == "e" else -1) * (self.d.hx - self.run * t), CY + v, z


def _face(k, roof, side, t0, t1, half=None, n=9, m=12):
    """屋根の 1 つの面と瓦の筋。half を渡すと、横の半分が一定（切妻の所）"""
    tile, rib, _ = k.roof
    ts = [t0 + (t1 - t0) * i / n for i in range(n + 1)]

    def rows(ts_, dz, w=None):
        return [[roof.at(side, t, (w or half or roof.half(side, t)) * (2 * j / m - 1), dz) for j in range(m + 1)] for t in ts_]
    k.add(tile, grid_slab(rows(ts, 0.16), 0.16))
    if k.snow:
        k.add(SNOW, grid_slab(rows([max(t, 0.02) for t in ts], 0.28), 0.12))
    lim = half or roof.half(side, t0)
    count = int((lim - RIB_W / 2) / RIB)
    for i in range(-count, count + 1):
        v = i * RIB
        room = 1.0 if half else ((k.d.hx - abs(v) - RIB_W / 2) / roof.run if side in "sn" else 1 - (abs(v) + RIB_W / 2) / k.d.hy)
        stop = min(t1, room)
        if stop - t0 < 0.05:
            continue
        line = [t0 + (stop - t0) * j / 8 for j in range(9)]
        k.add(SNOW_LOW if k.snow else rib, grid_slab([[roof.at(side, t, v + s * RIB_W / 2, 0.325 if k.snow else 0.235) for s in (-1, 1)] for t in line], 0.2))


def _eaves(k, roof, side, m=16):
    """軒先: 瓦の端の明るい線と、その下の木口の濃い線"""
    def strip(a, b, dz):
        return [[roof.at(side, t, roof.half(side, t) * (2 * j / m - 1), dz) for j in range(m + 1)] for t in (a, b)]
    k.add(SNOW if k.snow else k.roof[2], grid_slab(strip(-0.012, 0.030, 0.29 if k.snow else 0.19), 0.19))
    k.add(EAVES, grid_slab(strip(0.004, 0.060, 0.0), 0.26))
    k.add(UNDER, grid_slab(strip(0.05, 0.27, -0.10), 0.12))


def _rail(k, pts, w=0.36, lo=0.10, hi=0.42):
    """面の上を通る棟（隅棟・降り棟）: 点の並びに沿う棒"""
    (x0, y0, _), (x1, y1, _) = pts[0], pts[-1]
    d = (x1 - x0, y1 - y0)
    s = w / 2 / (d[0] ** 2 + d[1] ** 2) ** 0.5
    nx, ny = -d[1] * s, d[0] * s
    k.add(SNOW if k.snow else k.roof[2], grid_slab([[(x + nx, y + ny, z + hi), (x - nx, y - ny, z + hi)] for x, y, z in pts], hi - lo))


def _main_ridge(k, half, z):
    """大棟: 濃いのし瓦の上に明るい冠瓦。両端に鬼瓦。影は落とさない（tag の fin。落とすと、日陰の向きの屋根に暗い斑が出る）"""
    _, rib, cap = k.roof
    k.m.add("fin", rib, box(-half, half, CY - 0.17, CY + 0.17, z - 0.12, z + RIDGE - 0.18))
    k.m.add("fin", SNOW if k.snow else cap, box(-half - 0.04, half + 0.04, CY - 0.22, CY + 0.22, z + RIDGE - 0.18, z + RIDGE + (0.06 if k.snow else 0)))
    for s in (-1, 1):
        k.m.add("fin", rib, box(*sorted((s * (half - 0.10), s * (half + 0.20))), CY - 0.31, CY + 0.31, z - 0.16, z + RIDGE + 0.12))


def _farthest(k, sx, q):
    """カメラからいちばん遠い隅か。そこの隅棟は、描くと大棟の上に角のように突き出る"""
    return (sx, 1 if q == "n" else -1) == k.far


def irimoya(k, apex):
    """入母屋: 四方へ流れる下の屋根と、上の切妻。妻は白壁に濃い束と貫"""
    end = 0.34
    roof = Roof(k, apex, k.d.hy, end)
    g = k.d.hx - k.d.hy * end                                     # 妻の壁の位置
    out = g + 0.24                                        # 上の屋根の端
    for side in "senw":
        _face(k, roof, side, 0, end, n=4)
        _eaves(k, roof, side)
    for side in "sn":
        _face(k, roof, side, end - 0.01, 1.0, half=out, n=6, m=2)
    edge = [end + (1 - end) * i / 6 for i in range(7)]
    curve = [roof.at("s", t, 0)[1:] for t in edge] + [roof.at("n", t, 0)[1:] for t in edge[::-1][1:]]
    y0, zg = curve[0]
    for s, side in ((-1, "w"), (1, "e")):
        wall = g - 0.06
        k.add(WHITE[side == k.shade], ex_x([(y0 + 0.05, zg - 0.15)] + [(y, z - 0.02) for y, z in curve] + [(2 * CY - y0 - 0.05, zg - 0.15)], *sorted((s * (wall - 0.2), s * wall))))
        k.add(TIMBER, fbox(side, wall, CY - 0.17, CY + 0.17, zg, apex - 0.25, 0, 0.09))
        k.add(SASH, shell_x(curve, *sorted((s * (out - 0.10), s * (out + 0.06))), -0.20, 0.06))                      # 破風板
        k.add(TIMBER, fbox(side, out, CY - 0.18, CY + 0.18, apex - 0.48, apex - 0.10, 0, 0.12))                      # 懸魚
        zb = zg + 0.36 * (apex - zg)                                                                                 # 妻の貫
        w = np.interp(zb + 0.22, [z for _, z in curve[:7]], [CY - y for y, _ in curve[:7]]) - 0.05
        k.add(TIMBER, fbox(side, wall, CY - w, CY + w, zb, zb + 0.22, 0, 0.07))
        for q in "sn":
            _rail(k, [roof.at(q, t, s * (out - 0.12)) for t in edge])                                               # 降り棟
            if not _farthest(k, s, q):
                _rail(k, [roof.at(q, t, s * roof.half(q, t)) for t in (end * i / 6 for i in range(7))])              # 隅棟
    _main_ridge(k, out - 0.02, apex + 0.10)
    return roof


def yosemune(k, apex):
    """寄棟: 四方へ流れる 4 つの面と、短い大棟"""
    roof = Roof(k, apex, 2.95 * k.d.scale, 1.0)
    for side in "senw":
        _face(k, roof, side, 0, 1.0 if side in "sn" else 0.995, n=10)
        _eaves(k, roof, side)
    for s in (-1, 1):
        for q in "sn":
            if not _farthest(k, s, q):
                _rail(k, [roof.at(q, t, s * roof.half(q, t)) for t in (0.97 * i / 10 for i in range(11))])
    _main_ridge(k, k.d.hx - roof.run + 0.10, apex + 0.10)
    return roof


ROOFS = {"irimoya": irimoya, "yosemune": yosemune}


# ---------------------------------------------------------------- 壁と縁
def _shoji(k, side, plane, u0, u1, n, lit):
    """障子 n 枚。lit は夜に灯る枚の番号。いつも日陰になる面の灯る枚は、下を紙・上を灯る格子にする（wa_parts.Builder.shoji と同じ考え）"""
    z0, z1 = FZ + 0.16, ZE - 0.46
    w = (u1 - u0) / n
    k.add(SASH, fbox(side, plane, u0, u1, FZ, z1, 0, 0.05))
    for i in range(n):
        a, b = u0 + w * i + 0.12, u0 + w * (i + 1) - 0.12
        if i not in lit:
            k.add(PAPER_SHADE if side == k.shade else PAPER, fbox(side, plane, a, b, z0, z1, 0, 0.09))
        elif side == k.shade:
            k.add(PAPER_SHADE, fbox(side, plane, a, b, z0, z0 + 0.30, 0, 0.09))
            k.add(LIT, fbox(side, plane, a, b, z0 + 0.30, z1, 0, 0.09))
        else:
            k.add(SHOJI, fbox(side, plane, a, b, z0, z1, 0, 0.09))


def _kato(k, side, plane, u):
    """花頭窓: 裾の広い、頭のとがった窓。灯らない。中は茶の板戸の色（紙の色だと、白壁の上で縁だけの落書きに見える）"""
    def shape(w, z0, z1):
        h = z1 - z0
        half = [(1.0, 0), (0.84, 0.45), (0.80, 0.66), (0.52, 0.86), (0, 1.0)]
        return [(u + w * a, z0 + h * b) for a, b in half] + [(u - w * a, z0 + h * b) for a, b in half[-2::-1]]
    k.add(TIMBER, fpoly(side, plane, shape(0.56, FZ + 0.16, FZ + 1.10), 0, 0.06))
    k.add(SASH, fpoly(side, plane, shape(0.33, FZ + 0.32, FZ + 0.92), 0, 0.10))


def _walls(k):
    top = ZE + 0.10
    k.add(WHITE[0], box(-k.d.bx, k.d.bx, CY - k.d.by, CY + k.d.by, FZ, top))
    nx, ny = round(2 * k.d.bx / 1.52), round(2 * k.d.by / 1.52)                    # 1 間は約 4m（約 10px）
    f = {"s": (k.d.by - CY, -k.d.bx, k.d.bx, nx), "n": (k.d.by + CY, -k.d.bx, k.d.bx, nx), "e": (k.d.bx, CY - k.d.by, CY + k.d.by, ny), "w": (k.d.bx, CY - k.d.by, CY + k.d.by, ny)}
    p, a, b, _ = f[k.shade]
    k.add(WHITE[1], fbox(k.shade, p, a, b, FZ, top, 0, 0.02))
    for side, (p, a, b, n) in f.items():
        w = (b - a) / n
        for i in range(n):
            u0, u1 = a + w * i, a + w * (i + 1)
            c = (u0 + u1) / 2
            if side == "s":
                if i in (0, n - 1):
                    _kato(k, side, p, c)
                else:
                    _shoji(k, side, p, u0, u1, 2, [j for j in (0, 1) if 2 < abs(2 * i + j + 0.5 - n) < 4])      # 灯るのは向拝の両脇の 2 枚ずつ（中央は向拝に隠れ、端だけが点でのぞく）
            elif side == "n":
                if i == n // 2:                              # 裏口の板戸
                    k.add(BOARD[side == k.shade], fbox(side, p, u0, u1, FZ, top, 0, 0.05))
                    k.add(TIMBER, fbox(side, p, c - 0.14, c + 0.14, FZ, top, 0, 0.08))
            elif i == 0:                                   # 脇の、正面に近い 1 間だけ障子
                _shoji(k, side, p, u0, u1, 2, ())
            elif i == 1:
                _kato(k, side, p, c)
        k.add(TIMBER, *(fbox(side, p, a - 0.02 + (b - a - 0.30 + 0.04) * i / n, a - 0.02 + (b - a - 0.30 + 0.04) * i / n + 0.30, FZ, top, 0, 0.12) for i in range(n + 1)))
        if side != "s":
            k.add(TIMBER, fbox(side, p, a, b, FZ, FZ + 0.16, 0, 0.10))
        k.add(TIMBER, fbox(side, p, a, b, top - 0.50, top, 0, 0.14))


def _veranda(k):
    """まわりの縁: 床板と端の明るい線。床下は、束を描かずに 1 本のまっすぐな陰にする（1〜2px の束を並べると、ふぞろいな黒い塊の列に見える）"""
    x, y0, y1 = k.d.bx + k.d.ver, CY - k.d.by - k.d.ver, CY + k.d.by + k.d.ver
    k.add(UNDER, box(-x + 0.22, x - 0.22, y0 + 0.22, y1 - 0.22, PZ - 0.05, FZ - 0.05))
    k.add(DECK, box(-x, x, y0, y1, FZ - 0.14, FZ))
    for q in ((-x, x, y0, y0 + 0.16), (-x, x, y1 - 0.16, y1), (-x, -x + 0.16, y0, y1), (x - 0.16, x, y0, y1)):
        k.add(DECK_EDGE, box(q[0], q[1], q[2], q[3], FZ - 0.20, FZ + 0.02))


def _kohai(k):
    """向拝: 正面の石段の上の、本屋根の軒の下から出る低い庇と 2 本の柱。
    出の 0.82 倍（画面の奥行き ÷ 高さ）より多く本屋根の軒から下げる。これより高いと、裏から見て大棟の向こうに段でのぞく"""
    big = k.d.scale
    eave = CY - k.d.hy
    half, y0, y1, z0, z1 = 1.80 * big, eave - 0.80, eave + 0.40, ZE - 0.74, ZE - 0.46
    tile, rib, cap = k.roof

    def row(t, dz, a=-half, b=half):
        y, z = y0 + (y1 - y0) * t, z0 + (z1 - z0) * max(0.0, t) ** 1.1 + dz
        return [(a, y, z), (b, y, z)]
    ts = [i / 5 for i in range(6)]
    k.add(tile, grid_slab([row(t, 0.16) for t in ts], 0.18))
    if k.snow:
        k.add(SNOW, grid_slab([row(max(t, 0.03), 0.28) for t in ts], 0.12))
    n = int((half - 0.28) / RIB)
    for i in range(-n, n + 1):
        v = i * RIB
        k.add(SNOW_LOW if k.snow else rib, grid_slab([row(t, 0.325 if k.snow else 0.235, v - RIB_W / 2, v + RIB_W / 2) for t in ts], 0.2))
    k.add(SNOW if k.snow else cap, grid_slab([row(t, 0.29 if k.snow else 0.19) for t in (-0.03, 0.11)], 0.19))
    k.add(EAVES, grid_slab([row(t, 0.0) for t in (0.0, 0.14)], 0.24))
    for s in (-1, 1):
        a, b = sorted((s * (half - 0.10), s * (half + 0.06)))
        k.add(SASH, grid_slab([row(t, 0.10, a, b) for t in ts], 0.34))
        a, b = sorted((s * (half - 0.26), s * (half + 0.06)))
        k.add(SNOW if k.snow else cap, grid_slab([row(t, 0.33 if k.snow else 0.27, a, b) for t in ts], 0.2))
    px, py = 1.46 * big, y0 + 0.28
    for s in (-1, 1):
        k.add(STONE_LT, box(s * px - 0.27, s * px + 0.27, py - 0.27, py + 0.27, PZ, PZ + 0.12))
        k.add(TIMBER, box(s * px - 0.16, s * px + 0.16, py - 0.16, py + 0.16, PZ + 0.10, z0 + 0.05))
    k.add(SASH, box(-px - 0.38, px + 0.38, py - 0.13, py + 0.13, z0 - 0.34, z0 - 0.04))


# ---------------------------------------------------------------- 足元
def _block(k, x0, x1, y0, y1, z0, z1, snow=False):
    """角の明るい石の台。snow = 雪のときに上を雪で覆う"""
    k.add(STONE, box(x0, x1, y0, y1, z0, z1 - 0.03))
    if k.snow and snow:                                   # 雪は地面までなだらかに覆う（1px ほどの石の側面が残ると、雪の地面との境が点線に見える）
        k.add(SNOW, _prism(*([(x0 - o, y0 - o, z), (x1 + o, y0 - o, z), (x1 + o, y1 + o, z), (x0 - o, y1 + o, z)] for o, z in ((0.30, z0), (0.02, z1 + 0.03)))))
    else:
        k.add(STONE_LT, box(x0 - 0.02, x1 + 0.02, y0 - 0.02, y1 + 0.02, z1 - 0.06, z1))


def _step(k, x0, x1, y0, y1, z1):
    """石段の 1 段。踏み面を暗くし、手前（y0）の縁に暗い線を入れる。明るい台のままだと、白砂に溶けて平らな影に見える"""
    k.add(STONE, box(x0, x1, y0, y1, 0, z1 - 0.03))
    k.add(STEP_TOP, box(x0, x1, y0 + 0.14, y1, z1 - 0.06, z1))
    k.add(STEP_EDGE, box(x0, x1, y0 - 0.02, y0 + 0.14, z1 - 0.10, z1 + 0.01))


def _footing(k, deck):
    """石の基壇 1 段と、その正面の張り出し・縁へ上がる石段・地面の広い段。deck は縁の正面の端の y。地面の段の (y0, y1) を返す"""
    big = k.d.scale
    x, back = k.d.bx + k.d.ver + PLINTH, CY + k.d.by + k.d.ver + PLINTH
    front, wide = deck - 1.26, 1.78 * big
    _block(k, -x, x, deck - PLINTH, back, 0, PZ, True)
    _step(k, -wide, wide, front, deck - PLINTH + 0.1, PZ)
    half = 1.16 * big
    for i in range(2):                                    # 基壇から縁へ 3 段で上がる（3 段目は縁）
        _step(k, -half, half, deck - 0.80 + 0.40 * i, deck + 0.05, PZ + (FZ - PZ) * (i + 1) / 3)
    for s in (-1, 1):                                     # 石段の両側の耳石
        a, b = sorted((s * half, s * (half + 0.28)))
        k.add(STONE_LT, ex_x([(deck - 0.90, PZ), (deck + 0.02, PZ), (deck + 0.02, FZ + 0.04), (deck - 0.90, PZ + 0.16)], a, b))
    y0, hw = front - 1.15, wide + 0.30
    k.ground(PATH_SNOW if k.snow else STONE, box(-hw, hw, y0, front + 0.1, -0.05, 0.07))
    return y0, front


def _temple(k, roof_kind, ridge_m):
    apex = ridge_m / UNIT_M - RIDGE - 0.10
    deck = CY - k.d.by - k.d.ver
    y0, y1 = _footing(k, deck)
    _veranda(k)
    _walls(k)
    ROOFS[roof_kind](k, apex)
    if roof_kind == "irimoya":
        _kohai(k)
        k.add(TIMBER, box(-0.80, 0.80, deck + 0.16, deck + 0.62, FZ, FZ + 0.46))                 # 賽銭箱
        k.add(DECK_EDGE, box(-0.86, 0.86, deck + 0.10, deck + 0.68, FZ + 0.40, FZ + 0.56))
    k.spills.append((0.0, (y0 + y1) / 2, 1.70 * k.d.scale, 0.50, 6))
    side, y = 3.30 * k.d.scale, deck - 1.10
    for s in (-1, 1):                                     # 正面の両脇の石灯籠と台石
        k.ground(PATH_SNOW if k.snow else STONE, box(s * side - 0.68, s * side + 0.68, y - 0.68, y + 0.68, -0.05, 0.06))
        k.toro(s * side, y, 1.12)
        k.spills.append((s * side, y, 0.62, 0.62, 6))


def build(roof="irimoya", ridge_m=17.0, scale=1.35):
    """wa_parts.sheet に渡す組み立ての関数"""
    def make(m, layout):
        k = Builder(m, layout, KAWARA, WHITE)
        k.d = Dims(scale)
        _temple(k, roof, ridge_m)
        return k
    return make


# ---------------------------------------------------------------- 仕上げ
def _finish(path):
    """足元の光の下の地面を、昼に光の灰色が重なった後で元の色に戻る色にし、屋根や柱のすき間からのぞく 1 画素の灯りを消す"""
    out = load_rgba8(path).copy()
    for row in (0, 1):
        for col in range(out.shape[1] // CELL):
            x = slice(col * CELL, (col + 1) * CELL)
            back, light = out[row * CELL:(row + 1) * CELL, x], out[(2 + row) * CELL:(3 + row) * CELL, x]
            rgb, solid = back[..., :3], back[..., 3] > 0
            lit = solid & (rgb == SPECIAL["window_dark"][0]).all(-1)
            for y, c in zip(*np.nonzero(lit)):
                near = np.s_[y - 1:y + 2, c - 1:c + 2]
                if lit[near].sum() == 1 and solid[near].all():
                    rgb[y, c] = np.median(rgb[near][~lit[near]], axis=0)
            rgb[solid & (rgb == SPECIAL["window_dark"][0]).all(-1)] = SPECIAL["light_white"][0]      # 日陰の面の灯る格子は、昼に水色に見えるので白にする（夜も灯る）
            under, alpha = _under_glow(rgb, np.where(light[..., 3] < 255, light[..., 3], 0))
            on = alpha > 0
            rgb[on] = under[on]
            light[:] = (*TRANSPARENT, 0)
            put_glow(light, alpha, on)
    save_rgba(path, out)


def _sand(path):
    """足元に、歩道の白砂（#1715 の ami_sidewalk_gravel_white の十字 image[nsew]）を敷く。歩道は敷石の分（3px）高いので、手前のマスの砂が
    奥のマスの建物の下の端にかかる。向きごとに奥のマスの建物が覆う所の砂は抜く。歩道のセルは -64,-32、建物は -64,-96 なので 64 行下げる"""
    floor = load_rgba8(R.sheet_path(SAND_SHEET))
    out = load_rgba8(path).copy()
    tiles = [(x, y) for y in range(SIZE[1]) for x in range(SIZE[0])]                # シートの列の順（y・x の小さい順）
    for season in (0, 1):
        cell = floor[SAND_ROWS[season] * CELL:(SAND_ROWS[season] + 1) * CELL, SAND_COL * CELL:(SAND_COL + 1) * CELL]
        sand = np.zeros((CELL, CELL, 4), np.uint8)
        sand[64:] = cell[:CELL - 64]
        solid = (sand[..., 3] > 0) & (sand[..., :3] != TRANSPARENT).any(-1)
        for layout in range(wa_parts.LAYOUTS):
            cols = [slice((layout * len(tiles) + i) * CELL, (layout * len(tiles) + i + 1) * CELL) for i in range(len(tiles))]
            row = slice(season * CELL, (season + 1) * CELL)
            backs = [out[row, c].copy() for c in cols]
            for i, (x, y) in enumerate(tiles):
                mask = solid.copy()
                for j, (u, v) in enumerate(tiles):
                    if u + v >= x + y:
                        continue
                    dx, dy = ((u - v) - (x - y)) * 64, ((u + v) - (x + y)) * 32      # 奥のマス j のセルが、マス i のセルの中で始まる位置
                    a = np.zeros((CELL, CELL), bool)
                    a[max(dy, 0):CELL + min(dy, 0), max(dx, 0):CELL + min(dx, 0)] = \
                        backs[j][max(-dy, 0):CELL - max(dy, 0), max(-dx, 0):CELL - max(dx, 0), 3] > 0
                    mask &= ~a
                under = mask & (backs[i][..., 3] == 0)
                tile = out[row, cols[i]]
                tile[under] = sand[under]
    save_rgba(path, out)


def sheet(name="ami_temple_hall", roof="irimoya", ridge_m=17.0, scale=1.35):
    """シート name を描く。行 = 夏の奥・雪の奥・夏の足元の光・雪の足元の光、列 = 向き（正面が南・東・北・西）× マス（地図の y・x の小さい順）"""
    wa_parts.sheet(name, SIZE, build(roof, ridge_m, scale))
    _sand(R.sheet_path(name + ".png"))
    _finish(R.sheet_path(name + ".png"))
