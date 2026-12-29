"""高圧の送電線の地上の 5 種と橋（#1523。ADR 0055）のシートを描く。坑口と洞道は power_portal.py。

ami_power_66（66kV の四角鉄塔）・_66p（66kV の鋼管柱）・_275（275kV の四角鉄塔）・_500（500kV の灰色）・_500r（500kV の赤白）。
鉄塔の山形鋼と電線は 1〜2px の線なので、Blender の縁のぼかしに頼らず、世界の座標の線分を画素へ直に落とす（奥行きの比べつき）。
同じ入力なら GPU の有無によらず同じ画素になり、電線はマスの境で必ずつながる。形と寸法は見本（#1524）のまま。

座標は sheetlib と同じ: タイル 1 辺 = 10、x = 東、y = 北、z = 上。カメラは南東、光は画面の左上から。
セルは pak128 の 256px、タイルの中心は (128, 192)（dat の位置合わせは -64,-96。2 段の上り坂の 2 マスだけ 8px 下げて置く）。pak256 は画素を 2 倍にする。

本体（obj/leitung2.cc の calc_image）が絵を選ぶ決まりに合わせた割り当て（CELLS・KEYS）:
  image[ns]・[ew]       直線で (x + y) が偶数のマス → 鉄塔
  diagonal[nw]・[sw]    直線で (x + y) が奇数のマス → 電線だけ（南北・東西）
  diagonal[ne]・[se]    道や線路をまたぐマス → 電線だけ（南北・東西。車両より手前に描かれる）
  image[ne]・[nw]       曲がりのうち 2 向き → 電線だけ（#1857）。斜めの列は北東と南西（北西と南東）の絵が交互に並ぶので、鉄塔が 1 つおきになる
"""
from dataclasses import dataclass, replace

import catalog
import numpy as np
import sheetlib as R
from sheetlib.cells import save_rgb

CELL, CX, CY = 256, 128, 192
T = 10.0                         # タイル 1 辺
SX, SY = 6.4, 3.2                # x・y の 1 単位が画面で動く px
SZ = 7.838                       # z の 1 単位が画面で上がる px（sheetlib の 16px = 1 段 = H）
H = 16 / SZ                      # 高さ 1 段
CLEAR = (231, 255, 255)
RED = (255, 33, 29)              # 夜も暗くならない赤（特別な色 light_red）

# 色はどれも 8 の倍数（ゲームの色の段にちょうど乗る）。(日なた, 中, 陰)
STEEL = ((184, 192, 192), (136, 144, 144), (88, 96, 104))
STEEL_FAR = ((128, 136, 136), (104, 112, 112), (80, 88, 88))
PIPE = ((200, 208, 208), (160, 168, 168), (104, 112, 120))
CONC = ((192, 192, 184), (160, 160, 152), (112, 112, 112))
INS = ((232, 232, 224), (168, 168, 168))
WIRE, WIRE_HI = (56, 56, 64), (136, 144, 152)
SNOW = (232, 240, 248)
PAINT_R = ((208, 72, 48), (176, 56, 40), (120, 40, 32))
PAINT_W = ((232, 232, 232), (192, 192, 192), (136, 136, 144))


def project(p):
    """世界の点 → (画面 x, 画面 y, 手前ほど大きい奥行き)"""
    x, y, z = p
    return CX + (x + y) * SX, CY + (x - y) * SY - z * SZ, 0.612 * (x - y) + 0.5 * z


class Canvas:
    def __init__(self, w=CELL, h=CELL, dx=0, dy=0):
        self.rgb = np.zeros((h, w, 3), np.uint8)
        self.rgb[:] = CLEAR
        self.z = np.full((h, w), -1e9)
        self.off = dx, dy
        self.block = None        # 世界の点が Blender の立体に隠れるかを返す関数（draw_solids.py が入れる）

    def put(self, x, y, d, c, p=None):
        x += self.off[0]
        y += self.off[1]
        if 0 <= x < self.z.shape[1] and 0 <= y < self.z.shape[0] and d >= self.z[y, x]:
            if self.block and p is not None and self.block(p):
                return
            self.z[y, x] = d
            self.rgb[y, x] = c

    def line(self, a, b, cols, bias=0.0):
        """線分。cols は、ゆるい線なら上から下、急な線なら左から右へ並べる色（数 = 太さ px。None はすき間）"""
        a, b = np.asarray(a, float), np.asarray(b, float)
        pa, pb = project(a), project(b)
        dx, dy = pb[0] - pa[0], pb[1] - pa[1]
        flat = abs(dx) >= abs(dy)
        u0, u1 = (pa[0], pb[0]) if flat else (pa[1], pb[1])
        if u0 > u1:
            a, b, pa, pb, u0, u1 = b, a, pb, pa, u1, u0
        # 画素の中心を通る分だけ塗る。端は 1 画素の余りを持たせ、つながる線との間に穴を作らない
        for u in range(int(np.floor(u0)), int(np.floor(u1)) + 1):
            t = 0.5 if u1 - u0 < 1e-6 else min(1.0, max(0.0, (u + 0.5 - u0) / (u1 - u0)))
            q = a + (b - a) * t
            x, y, d = project(q)
            for i, c in enumerate(cols):
                if c is not None:
                    k = i - (len(cols) - 1) / 2
                    if flat:
                        self.put(u, int(np.floor(y + k)), d + bias, c, q)
                    else:
                        self.put(int(np.floor(x + k)), u, d + bias, c, q)

    def poly(self, pts, cols, bias=0.0):
        for a, b in zip(pts, pts[1:]):
            self.line(a, b, cols, bias)

    def disc(self, p, rows, bias=0.5):
        """小さな決め打ちの絵（rows は色の行。None は抜き）を、点 p を中心に置く"""
        x, y, d = project(p)
        x, y = int(np.floor(x)) - len(rows[0]) // 2, int(np.floor(y)) - len(rows) // 2
        for j, r in enumerate(rows):
            for i, c in enumerate(r):
                if c is not None:
                    self.put(x + i, y + j, d + bias, c, p)


@dataclass(frozen=True)
class Spec:
    """電圧の段階 1 つの寸法（単位は世界の座標。1 単位 = 2.64m。鉄塔は実物の 0.57 倍に縮めた）"""
    name: str
    height: float                # 頂部の高さ
    base: float                  # 根開きの半分
    waist: float                 # 一番下の腕の所の、胴の半分の幅
    top: float                   # 頂部の胴の半分の幅
    arms: tuple                  # 腕の高さ（上から）
    reach: float                 # 電線の、中心からの距離
    mid: float                   # 中の腕だけの、長さの倍率
    ins: float                   # がいしの長さ
    sag: float                   # 2 マスの径間のたるみ
    panels: int                  # 胴の下の部分の、斜めの材の段数
    wire: tuple                  # 電線の色（太さ）
    leg: int = 2                 # 主柱の太さ px
    horn: float = 0.0            # 地線を張る頂部の腕の長さ（0 = 頂部の 1 本）
    pole: bool = False           # 鋼管の柱
    spacer: float = 0.0          # 束の間隔材を置く間隔（0 = 無し）
    lamp: bool = False           # 頂部の赤い灯
    paint: bool = False          # 赤白の塗り分け
    tie: bool = False            # 腕の下の斜材（ほおづえ）を描く

    def zw(self, i):             # 柱の所の電線の高さ
        return self.arms[i] - self.ins

    def off(self, i):            # 電線の横の位置。マスの境では全部の絵で同じ
        return self.reach * (self.mid if i == 1 else 1.0)


# 暗い舗装と草と雪のどれの上でも読める明るさ（56 だと黒い舗装に沈んだ）
THIN = (80, 80, 88)
W1 = (THIN,)
W2 = (WIRE_HI, WIRE)
W3 = ((96, 104, 112), None, WIRE)

K66 = Spec("66", 6.7, 0.62, 0.30, 0.22, (5.9, 4.95, 4.0), 0.86, 1.12, 0.42, 0.45, 3, W1, leg=1)
K66P = replace(K66, name="66p", pole=True)
K275 = Spec("275", 12.0, 1.10, 0.46, 0.28, (10.7, 8.8, 6.9), 1.75, 1.14, 0.95, 0.65, 4, W2, tie=True)
K500 = Spec("500", 18.3, 1.75, 0.66, 0.36, (16.2, 13.2, 10.2), 2.80, 1.14, 1.60, 0.85, 5, W3, horn=1.5, spacer=2.5, lamp=True, tie=True)
K500R = replace(K500, name="500r", paint=True)
SPECS = {s.name: s for s in (K66, K66P, K275, K500, K500R)}


# ---------------------------------------------------------------- 鉄塔

def frame(ang):
    """腕の向き ang（度。0 = 東西に腕 = 南北の線）の (腕の向き, 線の向き)"""
    a = np.radians(ang)
    return np.array([np.cos(a), np.sin(a), 0]), np.array([-np.sin(a), np.cos(a), 0])


def half_at(s, z):
    """高さ z での胴の半分の幅"""
    low = s.arms[2] - 0.35
    if not s.horn and not s.pole and z > s.arms[0] + 0.1:      # 腕より上は、地線を張る 1 点へすぼまる
        k = (z - s.arms[0]) / (s.height - s.arms[0])
        return half_at(s, s.arms[0]) * (1 - k) + 0.02
    if z >= low:
        return s.waist + (s.top - s.waist) * (z - low) / (s.height - low)
    return s.base + (s.waist - s.base) * max(z, -3.0) / low


def tones(s, z, far=False):
    if s.paint:                  # 7 つに塗り分ける（両端が赤）
        k = int(np.clip(z / s.height * 7, 0, 6))
        r = PAINT_R if k % 2 == 0 else PAINT_W
        return (r[1], r[2], r[2]) if far else r
    return STEEL_FAR if far else STEEL


def tower(cv, s, at=(0, 0), z0=0.0, axes=(0,), feet=None, drop=0.0, snow=False, arms=(0, 1, 2), rot=None):
    """鉄塔 1 基。z0 は中心の地面の高さ、axes は腕の向き（度）、feet(x, y) は脚の下端の地面の高さ（坂）、drop は腕を下げる量（耐張）"""
    o = np.array([at[0], at[1], z0])
    ax, ay = frame(axes[0] if rot is None else rot)
    up = np.array([0, 0, 1.0])
    ground = feet or (lambda x, y: z0)

    def corner(i, z):
        h = half_at(s, z)
        sx, sy = ((1, 1), (-1, 1), (-1, -1), (1, -1))[i % 4]
        return o + (ax * sx + ay * sy) * h + up * z

    if s.pole:
        zf = ground(*o[:2]) - z0
        for lo, hi, w in ((zf, s.height * 0.5, 4), (s.height * 0.5, s.height, 3)):
            cols = (PIPE[0], PIPE[0], PIPE[1], PIPE[2]) if w == 4 else (PIPE[0], PIPE[1], PIPE[2])
            cv.line(o + up * lo, o + up * hi, cols, 0.3)
        foot(cv, o + up * (zf + 0.05), snow, big=True)
    else:
        low = s.arms[2] - 0.35
        zs = [low * (1 - (1 - k / s.panels) ** 1.25) for k in range(s.panels + 1)]     # 下の段ほど背が高い
        zs[0] = 0.0
        hi = sorted({low, *(a for a in s.arms), *(a - 0.35 for a in s.arms[:2])} | {s.height})
        if s.leg > 1:
            hi = sorted(set(hi) | {(a + b) / 2 for a, b in zip(s.arms[1:], s.arms)})
        feet_z = []                          # 脚ごとの基礎の高さ（z0 から）。坂の上側の脚は短い
        for i in range(4):
            xy = corner(i, 0)
            feet_z.append(ground(xy[0], xy[1]) - z0)

        def brace(a, za, b, zb, col, bias=0.0):
            """脚 a の高さ za から脚 b の高さ zb への斜材。基礎より下の端は、その脚の基礎で止める"""
            fa, fb = feet_z[a % 4], feet_z[b % 4]
            if zb <= fa and zb <= fb:
                return
            cv.line(corner(a, max(za, fa)), corner(b, max(zb, fb)), col, bias)

        for i in range(4):                   # 4 つの面: 斜めの材。奥の 2 面は暗く、片方だけ
            m = (corner(i, 1) + corner(i + 1, 1)) / 2 - o
            far = m[0] - m[1] < 0.02 * s.base
            left = m[0] + m[1] < 0           # 画面の左を向く面が日なた
            seq = zs + [z for z in hi if z > low + 0.01]
            for k, (za, zb) in enumerate(zip(seq, seq[1:])):
                c = tones(s, (za + zb) / 2, far)
                col = (c[2],) if far else (c[1] if left else c[2],)
                if zb - za < 0.3:
                    continue
                if far:
                    if s.leg > 1 and k < s.panels - 1:
                        brace(i + k % 2, za, i + (k + 1) % 2, zb, col, -0.2)
                    continue
                if s.leg > 1 and k < s.panels - 1:              # 下の広い段は X
                    brace(i, za, i + 1, zb, col)
                    brace(i + 1, za, i, zb, col)
                else:                                           # 上の狭い段は 1 本ずつ交互
                    brace(i + k % 2, za, i + (k + 1) % 2, zb, col)
        for i in range(4):                   # 主柱
            zf = feet_z[i]
            p = corner(i, 0) - o
            far = p[0] - p[1] < -0.02
            for za, zb in zip([zf] + list(np.linspace(0, s.height, 15)[1:-1]), list(np.linspace(0, s.height, 15)[1:])):
                c = tones(s, (za + zb) / 2, far)
                narrow = s.leg == 1 or za > low
                right = p[0] + p[1] > 0.02
                cols = ((c[1],) if right else (c[0],)) if narrow else (c[0], c[2] if not far else c[1])
                if zb > zf:                  # 基礎より下の段は描かない
                    cv.line(corner(i, max(za, zf)), corner(i, zb), cols, 0.1)
            foot(cv, corner(i, zf), snow, big=s.leg > 1)
    for n, ang in enumerate(axes):
        for i in arms:
            crossarm(cv, s, o, ang, i, drop, snow)
    ptop = o + up * s.height
    if s.horn:
        d, _ = frame(axes[0])
        c = tones(s, s.height)
        for k in (-1, 1):
            tip = ptop + d * s.horn * k + up * 0.35
            cv.line(ptop - up * 0.5, tip, (c[0], c[2]) if not snow else (SNOW, c[2]), 0.4)
            cv.line(ptop - up * 1.3 + d * k * s.top, tip, (c[2],), 0.3)
    elif not s.pole:
        c = tones(s, s.height)
        cv.line(ptop - up * 0.2, ptop + up * 0.35, (c[0], c[2]) if s.leg > 1 else (c[0],), 0.4)
    if s.lamp:                               # 灯の 2x2 のまわりは普通の色で囲む
        d = STEEL[2]
        cv.disc(ptop + up * 0.45, [[None, d, d, None], [d, RED, RED, d], [d, RED, RED, d], [None, d, d, None]], 1.5)


def foot(cv, p, snow, big):
    """脚の基礎（コンクリート）。接地する暗い 1 行を下に付ける"""
    a, b, c = (SNOW, CONC[0], CONC[2]) if snow else CONC
    if big:
        cv.disc(p, [[a, a, a, b], [a, a, b, c], [c, c, c, c]], 0.6)
    else:
        cv.disc(p, [[a, a, b], [c, c, c]], 0.6)


def crossarm(cv, s, o, ang, i, drop, snow):
    """腕 1 段（左右）。上の材と下の材が先で合わさる三角の形"""
    d, e = frame(ang)
    up = np.array([0, 0, 1.0])
    z = s.arms[i] - drop
    h = half_at(s, z)
    c = tones(s, z)
    for k in (-1, 1):
        tip = o + d * k * (s.off(i) + 0.05) + up * z
        far = d[0] * k - d[1] * k < 0
        lit = c[0]
        if s.pole:
            cv.line(o + up * z, tip + up * 0.12, (SNOW if snow else lit, PIPE[2]), 0.35)
        elif s.leg == 1:
            cv.line(o + d * k * h * 0.5 + up * (z + 0.1), tip, (SNOW if snow else lit, c[2]), 0.35)
        else:
            deep = 0.75 if s.horn else 0.6
            for q in (-1, 1):                # 手前と奥の 2 枚の面
                near = (e * q)[0] - (e * q)[1] > 0
                root = o + d * k * h + e * q * h + up * z
                if near:
                    cv.line(root, tip, (lit, c[2]), 0.35)
                    cv.line(root + up * deep, tip, (SNOW if snow else c[1],), 0.4)
                else:
                    cv.line(root + up * deep, tip, (c[2],), 0.0)
                    if far:                  # 画面の奥へ伸びる腕は、下の材を見せて太さをそろえる
                        cv.line(root, tip, (c[1], c[2]), 0.0)
            if s.horn:                       # 長い腕は、途中の縦の材で骨組みに見せる
                for f in (0.35, 0.62):
                    p = o + d * k * (h + (s.off(i) - h) * f) + up * z
                    cv.line(p, p + up * deep * (1 - f), (c[1],), 0.3)


def string(cv, a, b, bias=0.6):
    """がいしの連（a から b）。2px の白い筒で、両端の金具だけ暗い"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    cv.line(a, b, INS, bias)
    for p in (a, b):
        x, y, d = project(p)
        cv.put(int(np.floor(x)), int(np.floor(y)), d + bias + 0.1, STEEL[2], p)


# ---------------------------------------------------------------- 電線

def wire(cv, s, pts, bias=0.0, ground=False):
    cols = (THIN,) if ground else s.wire
    cv.poly(pts, cols, bias)
    if s.spacer and not ground:              # 束の間隔材: 2 本の間を 2px 埋める
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        for t in np.arange(s.spacer / 2, L[-1], s.spacer):
            k = min(np.searchsorted(L, t), len(pts) - 1)
            x, y, d = project(pts[k])
            a, b = project(pts[max(k - 1, 0)]), project(pts[k])
            steep = abs(b[1] - a[1]) > abs(b[0] - a[0])
            for j in (0, 1):
                cv.put(int(np.floor(x)) + j * (not steep), int(np.floor(y)) + j * steep, d + 0.2 + bias, STEEL[2], pts[k])


def droop(s, u):
    """柱（u = 0）からマスの境（u = 1）までの、電線の下がり。境で 0.75 × たるみ"""
    return 0.75 * s.sag * (1 - (1 - u) ** 2)


def span(s, a, b, rise=0.0, n=16, both=True):
    """a（柱）から b（境）への折れ線。z は a[2] から、境までの下がりと、坂の上がり rise"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    out = []
    for u in np.linspace(0, 1, n + 1):
        p = a + (b - a) * u
        p[2] = a[2] - droop(s, u) + rise * u
        out.append(p)
    return np.array(out)


EDGE = {"n": (0, 5), "s": (0, -5), "e": (5, 0), "w": (-5, 0)}


def edge_point(s, side, k, i):
    """境での電線の横の位置（k = -1, 1）。南北の辺は x、東西の辺は y が正の側が k = 1"""
    x, y = EDGE[side]
    r = k * s.off(i) if i is not None else k * s.horn
    return (r, y) if side in "ns" else (x, r)


def lines(s):
    """張る電線の一覧: (段 or None, 左右)。None は頂部の地線"""
    g = [(None, -1), (None, 1)] if s.horn else [(None, 0)]
    return [(i, k) for i in range(3) for k in (-1, 1)] + g


def z_mast(s, i):
    return s.zw(i) if i is not None else s.height + 0.35


def z_edge(s, i):
    return z_mast(s, i) - 0.75 * s.sag * (0.7 if i is None else 1.0)


def hang(cv, s, o, ang, axes=1):
    """懸垂がいし（まっすぐ下がる）"""
    d, _ = frame(ang)
    for i in range(3):
        for k in (-1, 1):
            p = o + d * k * s.off(i)
            string(cv, p + [0, 0, s.arms[i]], p + [0, 0, s.zw(i)])


def strain(cv, s, pts, L, cols=INS):
    """耐張がいし: 折れ線の柱側の L の長さをがいしにする"""
    acc = 0.0
    for a, b in zip(pts, pts[1:]):
        if acc >= L:
            break
        cv.line(a, b, cols, 0.9)
        acc += np.linalg.norm(b - a)


def jumper(cv, s, p, q, low):
    """柱の両側の電線をつなぐ、腕の下のたるんだ線"""
    m = (p + q) / 2 - np.array([0, 0, low])
    t = np.linspace(0, 1, 7)[:, None]
    cv.poly((1 - t) ** 2 * p + 2 * t * (1 - t) * (2 * m - (p + q) / 2) + t ** 2 * q, (WIRE,), 0.5)


# ---------------------------------------------------------------- 1 マスの絵

def cell_mast(cv, s, exits, slope=None, snow=False, z0=0.0, style="chord", mast=True, ground=None):
    """鉄塔のあるマス。exits はつながる辺、slope は高い側の辺と段数（("n", 1) など）"""
    hi, lev = slope or (None, 0)
    rise = lev * H

    def gz(x, y):
        if not hi:
            return z0
        ex, ey = EDGE[hi]
        return z0 + rise * (0.5 + (x * ex + y * ey) / 50)
    c0 = np.array([0, 0, gz(0, 0)])
    if ground:                               # 橋の端: 電線の高さは gz のまま、脚だけを本当の地面まで伸ばす
        gz = ground
    ns = [e for e in "ns" if e in exits]
    ew = [e for e in "ew" if e in exits]
    straight = len(exits) == 2 and (len(ns) == 2 or len(ew) == 2)
    if len(exits) == 2 and not straight and style == "chord":         # 曲がり: 2 辺の中点を結ぶ線の上に、斜めに立てる
        a, b = ns[0], ew[0]
        mid = (np.array(EDGE[a]) + np.array(EDGE[b])) / 2.0
        c = np.array([*mid, z0])
        ang = 45 if mid[0] * mid[1] > 0 else -45
        d = np.array([*mid, 0]) / np.linalg.norm(mid)                # 角の向き
        slim = replace(s, reach=s.reach / np.sqrt(2), horn=s.horn / np.sqrt(2))
        drop = s.ins * 0.75
        if mast:
            tower(cv, slim, mid, z0, (ang,), drop=drop, snow=snow)
        for i, k in lines(s):
            # k は「角に近い側」= 1
            r = s.off(i) if i is not None else s.horn
            sa = np.sign(EDGE[b][0])
            sb = np.sign(EDGE[a][1])
            pa = np.array([k * r * sa, EDGE[a][1], 0.0])
            pb = np.array([EDGE[b][0], k * r * sb, 0.0])
            m = c + d * k * r / np.sqrt(2)
            m[2] = z0 + z_mast(s, i)
            if not mast:                     # 斜めの列で 1 つおきに抜くとき: 電線だけを辺から辺へ
                a3, b3 = (np.array([p[0], p[1], z0 + z_edge(s, i)]) for p in (pa, pb))
                wire(cv, s, np.array([a3 + (b3 - a3) * u - [0, 0, s.sag * u * (1 - u)] for u in np.linspace(0, 1, 13)]), ground=i is None)
                continue
            tense(cv, s, i, m, (pa, pb), INS if ang == -45 else ((160, 168, 168), (112, 120, 128)))   # 画面で縦の線は 3 段が重なり、白だと縞になる
        return
    axes = ((0,) if ns else ()) + ((90,) if ew else ()) or (0,)
    corner = len(exits) == 2 and not straight
    plain = straight or not exits
    drop = 0.0 if plain else s.ins * 0.75
    tower(cv, s, (0, 0), c0[2], axes, gz, drop, snow)
    if plain:
        hang(cv, s, c0, axes[0])
    for group, ang in ((ns, 0), (ew, 90)):
        d, _ = frame(ang)
        for i, k in lines(s):
            if not group:
                continue
            r = s.off(i) if i is not None else s.horn
            m = c0 + (np.array([1, 0, 0]) if ang == 0 else np.array([0, 1, 0])) * k * r
            m[2] += z_mast(s, i)
            ends = []
            for e in group:
                x, y = edge_point(s, e, k, i)
                q = np.array([x, y, 0.0])
                up = rise / 2 if e == hi else (-rise / 2 if hi else 0.0)
                ends.append((q, up))
            if plain:
                for q, up in ends:
                    wire(cv, s, span(s, m, [q[0], q[1], 0], up) if i is not None else gspan(s, m, q, up), ground=i is None)
            else:
                tense(cv, s, i, m, [q for q, _ in ends], INS[:1] if len(axes) > 1 and s.leg == 1 else INS)   # 66kV の T 字・十字は、短いがいしが 2px だと 1 つの白い塊に見える
    if corner:                               # 中央に立てる曲がり: 角で向きを変える電線を、腕の先どうしの短い線でつなぐ
        for i in range(3):
            for k in (-1, 1):
                sa, sb = np.sign(EDGE[ew[0]][0]), np.sign(EDGE[ns[0]][1])
                p = c0 + [k * s.off(i) * sa, 0, s.zw(i) + 0.1]
                q = c0 + [0, k * s.off(i) * sb, s.zw(i) + 0.1]
                cv.line(p, q, (WIRE,), 0.4)


def gspan(s, m, q, up=0.0):
    """地線（たるみは電線の 0.7 倍）"""
    return span(replace(s, sag=s.sag * 0.7), m, [q[0], q[1], 0], up)


def tense(cv, s, i, m, ends, cols=INS):
    """耐張の取り付け: 柱の点 m から各辺へ電線を張り、柱側をがいしに、腕の下にジャンパ線を下げる"""
    joint = []
    for q in ends:
        pts = span(s, m, [q[0], q[1], 0], n=24) if i is not None else gspan(s, m, q)
        wire(cv, s, pts, ground=i is None)
        if i is not None:
            L = s.ins * 0.9
            strain(cv, s, pts, L, cols)
            acc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
            joint.append(pts[min(np.searchsorted(acc, L), len(pts) - 1)])
    if len(joint) == 2:
        jumper(cv, s, joint[0], joint[1], s.ins * 0.75)


def cell_wires(cv, s, axis, over=False, snow=False):
    """電線だけのマス。over は道・線路をまたぐ絵（低い所を上げて平らに張る）"""
    e0, e1 = "sn" if axis == "ns" else "we"
    for i, k in lines(s):
        a, b = (np.array([*edge_point(s, e, k, i), z_edge(s, i)]) for e in (e0, e1))
        dip = 0.25 * s.sag * (0.7 if i is None else 1) * (0.35 if over else 1.0)
        t = np.linspace(0, 1, 25)[:, None]
        pts = a + (b - a) * t
        pts[:, 2:] -= dip * 4 * t * (1 - t)
        wire(cv, s, pts, ground=i is None)


# ---------------------------------------------------------------- シート

# (行, 列): (種類, つながる辺, 坂)。夏が上の 4 行、雪が下の 4 行。(0, 7) はアイコン、(2, 6) はカーソルの置き場（icons.py が書く）
CELLS = {
    (0, 0): ("mast", "ns", None), (0, 1): ("mast", "ew", None), (0, 2): ("wires", "ns", None), (0, 3): ("wires", "ew", None),
    (0, 4): ("over", "ns", None), (0, 5): ("over", "ew", None), (0, 6): ("mast", "", None),
    (1, 0): ("mast", "n", None), (1, 1): ("mast", "e", None), (1, 2): ("mast", "s", None), (1, 3): ("mast", "w", None),
    (1, 4): ("bend", "ne", None), (1, 5): ("bend", "nw", None), (1, 6): ("mast", "se", None), (1, 7): ("mast", "sw", None),
    (2, 0): ("mast", "nse", None), (2, 1): ("mast", "new", None), (2, 2): ("mast", "nsw", None), (2, 3): ("mast", "sew", None),
    (2, 4): ("mast", "nsew", None),
    (3, 0): ("mast", "ns", ("n", 1)), (3, 1): ("mast", "ew", ("w", 1)), (3, 2): ("mast", "ns", ("s", 1)), (3, 3): ("mast", "ew", ("e", 1)),
    (3, 4): ("mast", "ns", ("n", 2)), (3, 5): ("mast", "ew", ("w", 2)), (3, 6): ("mast", "ns", ("s", 2)), (3, 7): ("mast", "ew", ("e", 2)),
}
ICON_CELL, CURSOR_CELL = (0, 7), (2, 6)
ROWS, COLS = 8, 8


def cell_image(s, kind, exits, slope, snow, lower=0):
    """lower は絵を下げる px（catalog.POWER_LINE_LOWER。dat の位置合わせで戻す）"""
    cv = Canvas(dy=lower)
    if kind == "wires":
        cell_wires(cv, s, exits)
    elif kind == "over":
        cell_wires(cv, s, exits, over=True)
    else:
        cell_mast(cv, s, exits, slope, snow, mast=kind != "bend")
    return cv.rgb


def sheet_rgb(key):
    s = SPECS[key]
    out = np.zeros((ROWS * CELL, COLS * CELL, 3), np.uint8)
    out[:] = CLEAR
    for (r, c), (kind, exits, slope) in CELLS.items():
        for snow in (0, 1):
            y = (r + 4 * snow) * CELL
            out[y:y + CELL, c * CELL:(c + 1) * CELL] = cell_image(s, kind, exits, slope, bool(snow), catalog.POWER_LINE_LOWER.get((r, c), 0))
    return out


def sheet(name, key):
    """src/<name>.png を書く。pak256 は画素を 2 倍にする（描き直さない）"""
    rgb = sheet_rgb(key)
    save_cells(name, {(r, c): rgb[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL] for r in range(ROWS) for c in range(COLS)}, ROWS, COLS)


# ---------------------------------------------------------------- 橋（川や谷を越える径間）

def ball(cv, p, red):
    """地線の標識球（4px）。白い球は、雪の上でも読めるように陰を濃くする"""
    a, b, c = PAINT_R if red else ((232, 232, 232), (168, 168, 176), (96, 96, 104))
    cv.disc(p, [[None, a, a, None], [a, a, b, b], [b, b, c, c], [None, c, c, None]], 1.0)


def bridge_middle(s, axis):
    """橋の途中のマス: 電線だけ。向きごとに 1 枚しか無いので、境の高さのまま平らに張り、赤白の標識球で長い径間だと分かるようにする"""
    cv = Canvas()
    cell_wires(cv, s, axis, over=True)
    z = z_edge(s, None) - 0.03
    for t, red in ((-2.5, True), (2.5, False)):
        ball(cv, (0, t, z) if axis == "ns" else (t, 0, z), red)
    return cv.rgb


def bridge_end(s, d, lev, snow, ramp):
    """橋の端の鉄塔。d は橋の出る向き。ramp でなければ坂の端（電線は坂の上の高さのまま、脚を d へ lev 段下がる坂まで伸ばす）、
    ramp なら平地の端（地面は平らで、電線が d へ lev 段上がる）"""
    cv = Canvas()
    ex, ey = EDGE[d]
    ground = (lambda x, y: 0.0) if ramp else (lambda x, y: -lev * H * (0.5 + (x * ex + y * ey) / 50))
    cell_mast(cv, s, "ns" if d in "ns" else "ew", (d, lev) if ramp else None, snow, ground=ground)
    return cv.rgb


def save_cells(name, cells, rows, cols):
    """{(行, 列): 256px の RGB} を src/<name>.png に書く。pak256 は画素を 2 倍にする（描き直さない）"""
    out = np.zeros((rows * CELL, cols * CELL, 3), np.uint8)
    out[:] = CLEAR
    for (r, c), im in cells.items():
        out[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL] = im
    if R.SCALE > 1:
        out = out.repeat(R.SCALE, 0).repeat(R.SCALE, 1)
    path = R.sheet_path(f"{name}.png")
    save_rgb(path, out)
    print(f"[sheet] {path}")


def bridge_sheet(name):
    """列 0・1 = 途中（南北・東西）、2〜5 = 1 段の端（n s e w）、6〜9 = 2 段の端。行 0 = 坂の端、1 = 平地の端、2・3 = 雪。(1, 0) はアイコン、(1, 1) はカーソル（icons.py が書く）"""
    s, cells = K275, {}
    for snow in (0, 1):
        for c, axis in enumerate(("ns", "ew")):
            cells[2 * snow, c] = bridge_middle(s, axis)
        for ramp in (0, 1):
            for lev in (1, 2):
                for i, d in enumerate("nsew"):
                    cells[2 * snow + ramp, 4 * lev - 2 + i] = bridge_end(s, d, lev, bool(snow), bool(ramp))
    save_cells(name, cells, 4, 10)
