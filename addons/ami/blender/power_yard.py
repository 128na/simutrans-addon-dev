"""送電線の変電設備（見た目だけの建物。#1523。ADR 0055）のシートを描く: small（1×1）・large（2×2）。電気はつながない飾り。

コンクリート・機器・建物・地面は Blender の場面（sheetlib のカメラ・光）で描き、鉄構・がいし・電線・柵・窓は power.py の線と面で重ねる（坑口の power_portal.py と同じ作り）。
形・寸法・色は見本（#1524 の draw_solids.py の yard1・yard2）。

座標は power.py と同じ（タイル 1 辺 = 10、z = 上）。向き 0（門が南）の形で書き、90 度ずつ反時計回りに回す（門が 南 → 東 → 北 → 西）。
セルの 2 倍の 1 枚に敷地の全体を描き、見えている点の世界座標でマスに分ける（sheetlib の station_building_large.py と同じ考え）。
どの画素も 1 つのマスだけに入るので、重ねると元の 1 枚に戻る。
"""
import math
import os

import bpy
import level_greys
import numpy as np
import power as K
import power_portal as PP
import sheetlib as R
import turf_grain
from mathutils import Vector
from sheetlib.cells import SPECIAL, cut_alpha, dither_alpha, finalize, put_glow, save_rgba
from sheetlib.core import ORTHO, SCALE, clear_models
from sheetlib.depot import building_ground
from sheetlib.station_building import centres
from sheetlib.station_building_large import STEPS, _id_material, _spread
from sheetlib.station_canopy import _under_glow

CELL, N = K.CELL, 2 * K.CELL
OX, OY = (N - CELL) // 2, (N - CELL) // 2                       # 1 マスのセルの左上の、描く絵の中での位置（敷地の中心に置いたとき）
LAYOUTS = 4
LAMP, WINDOW = SPECIAL["light_white"][0], SPECIAL["window_dark"][0]      # 夜に光る色
OUT = 0.6                                                       # 地面を敷地の外へ延ばして描き、本体の菱形で切る量（下の縁に側面や草が出ない）
GRAVEL, KERB, PAVE = (168, 168, 160), (192, 192, 184), (152, 152, 152)
FOOTING, CABINET, CABINET_B, PANEL = (184, 184, 176), (200, 200, 192), (184, 192, 184), (160, 168, 168)
TANK, TANK_DK, TANK_HI = (160, 176, 168), (120, 136, 128), (176, 192, 184)
BREAKER, BREAKER_LEG = (184, 192, 192), (128, 136, 136)
FIREWALL, HEDGE = (176, 176, 168), (72, 104, 56)
WALL, WALL_FOOT, ROOF, DOOR = (216, 208, 192), (144, 136, 128), (168, 168, 168), (96, 112, 120)
SASH, SASH_SIDE = (240, 240, 232), (208, 208, 200)
POOL = (3.4, 3.4, 11)                                           # 構内の灯の足元の光（半径 x・y、いちばん明るい所の段）
POOL_SNOW = 0.6


class Sheet(K.Canvas):
    """敷地の全体の画布。塗った画素がどのマスの物かも覚える"""
    def __init__(self, tiles):
        super().__init__(N, N, OX, OY)
        self.tiles, self.which = tiles, np.full((N, N), -1)

    def tile(self, p):
        """世界の点 → centres の並び（北の行から、西から東）のマスの番号"""
        ix, iy = (min(self.tiles - 1, max(0, int((v + 5 * self.tiles) // 10))) for v in p[:2])
        return (self.tiles - 1 - iy) * self.tiles + ix

    def put(self, x, y, d, c, p=None):
        cx, cy = x + self.off[0], y + self.off[1]
        if not (0 <= cx < N and 0 <= cy < N):
            raise ValueError("敷地の絵が画布に収まらない")
        before = self.z[cy, cx]
        super().put(x, y, d, c, p)
        if p is not None and self.z[cy, cx] == d and d >= before:
            self.which[cy, cx] = self.tile(p)


class Yard(PP.Model):
    """部品の置き場。寸法は向き 0 の形で書く"""
    def __init__(self, turn, snow, tiles):
        super().__init__(turn, snow)
        self.cv, self.tiles, self.e = Sheet(tiles), tiles, 5.0 * tiles
        self.grounds, self.lamps = set(), []

    # ---- 立体
    def solid(self, *a, bevel=0.0, **kw):
        ob = self.box(*a, **kw)
        if bevel:
            m = ob.modifiers.new("b", "BEVEL")
            m.width, m.segments = bevel, 2
        return ob

    def ground(self, x0, x1, y0, y1, z, rgb, noise, grain=3.0):
        """地面の板。敷地の端に届く辺は、外へ延ばす"""
        x0, x1, y0, y1 = (v + math.copysign(OUT, v) if abs(v) > self.e - 1e-6 else v for v in (x0, x1, y0, y1))
        ob = self.box(x0, x1, y0, y1, -0.05, z, rgb, noise, grain)
        ob.visible_shadow = False
        self.grounds.add(ob.name)

    def lot(self):
        """敷地: 砕石と、まわりのコンクリートの縁"""
        e = self.e
        self.ground(-e, e, -e, e, 0.02, GRAVEL, 0.10, 6.0)
        for a in ((-e, e, -e, -e + 0.25), (-e, e, e - 0.25, e), (-e, -e + 0.25, -e, e), (e - 0.25, e, -e, e)):
            self.ground(*a, 0.05, KERB, 0.05)

    # ---- 線と面
    def lit(self, a, b, col=(K.STEEL[0], K.STEEL[2]), shade=0.14):
        self.line(a, b, col)
        if shade:
            self.ghost(a, b, shade)

    def string(self, a, b, shade=0.0):
        self.jobs.append(lambda: K.string(self.cv, self.at(a), self.at(b), 0.3))
        if shade:
            self.ghost(a, b, shade)

    def sag(self, a, b, d=0.5, cols=(K.WIRE,)):
        """たるんだ電線。張った線の上の点を返す関数を返す"""
        a, b = np.array(a, float), np.array(b, float)

        def at(t):
            return a + (b - a) * t - [0, 0, 4 * d * t * (1 - t)]
        pts = [at(t) for t in np.linspace(0, 1, 13)]
        for p, q in zip(pts, pts[1:]):
            self.line(p, q, cols)
        return at

    def plate(self, o, along, rows, lift=0.1):
        """立った面に貼る小さな絵（窓・戸・扉）。o は左下か右下の角の点、along は幅の向き（長さ 1）、rows は上から下への色の行。
        列ごとに 2:1 の段で下げて、画素の数で置く。同じ部品は、どこに置いても同じ形になる"""
        def job():
            a, d = self.at(o), self.at(along)
            x0, y0, _ = K.project(a)
            step = 1 if d[0] + d[1] > 0 else -1                                    # 画面の右へ伸びるか
            down = (d[0] - d[1]) * step > 0                                        # 右へ行くほど下がるか
            x0, y0 = int(math.floor(x0 + 0.5)), int(math.floor(y0 + 0.5))
            for c in range(len(rows[0])):
                for r, row in enumerate(rows):
                    x = x0 + c if step > 0 else x0 - 1 - c
                    fall = (c // 2) * (1 if down == (step > 0) else -1)
                    p = a + d * (c + 0.5) / K.SX + [0, 0, (len(rows) - r - 0.5) / K.SZ]
                    self.cv.put(x, y0 - len(rows) + r + fall, K.project(p)[2] + lift, row[c], p)
        self.jobs.append(job)

    def window(self, side, plane, u):
        """引き違いの窓（白い枠と 2 枚の硝子。幅 7・高さ 7 の画素）。side の面の、横の位置 u から"""
        flat, q = side in "sn", plane + (0.04 if side in "ne" else -0.04)
        f, g = SASH if flat else SASH_SIDE, WINDOW
        self.plate((u, q, 0.9) if flat else (q, u, 0.9), (1, 0, 0) if flat else (0, 1, 0), [[f] * 7, *[[f, g, g, f, g, g, f]] * 5, [f] * 7])

    def panel(self, x, y, z, w, h, col):
        """南の面の戸・扉（w × h の画素）"""
        self.plate((x, y - 0.04, z), (1, 0, 0), [[col] * w] * h)

    def lattice(self, a, b, w, side):
        """鉄構の部材（主材 2 本と斜めの材）。side は幅の向き。1 つの面だけを描き、等倍での込み合いを防ぐ"""
        a, b, s = np.array(a, float), np.array(b, float), np.array(side, float) * w / 2
        for k in (-1, 1):
            self.line(a + s * k, b + s * k, (K.STEEL[0], K.STEEL[2]))
        n = max(2, int(round(np.linalg.norm(b - a) / (w * 1.5))))
        for i in range(n):
            p, q, k = a + (b - a) * i / n, a + (b - a) * (i + 1) / n, 1 if i % 2 else -1
            self.line(p + s * k, q - s * k, (K.STEEL[1],))
        self.ghost(a, b, w * 0.6)

    # ---- 部品
    def lamp(self, x, y, h):
        """構内の灯: 柱と、夜に光る灯具。足元に光を落とす"""
        self.lit((x, y, 0), (x, y, h))
        d = K.STEEL[2]
        self.jobs.append(lambda: self.cv.disc(self.at((x, y, h + 0.1)), [[d, d, d, d], [d, LAMP, LAMP, d], [None, d, d, None]], 0.6))
        self.lamps.append((x, y))

    def transformer(self, x, y, k):
        """主変圧器。長い辺が東西。前後に放熱器、上に油の槽、3 本の口"""
        self.solid(x - 2.5 * k, x + 2.5 * k, y - 2.1 * k, y + 2.1 * k, 0, 0.22, FIREWALL)
        self.solid(x - 1.6 * k, x + 1.6 * k, y - 0.8 * k, y + 0.8 * k, 0.2, 2.1 * k, TANK, noise=0.03, bevel=0.06)
        for s in (-1, 1):
            for i in range(5):
                cx = x + (-1.28 + 0.64 * i) * k
                y0, y1 = sorted((y + s * 0.85 * k, y + s * 1.55 * k))
                self.solid(cx - 0.2 * k, cx + 0.2 * k, y0, y1, 0.5, 1.9 * k, TANK_DK if i % 2 else TANK, noise=0.03)
        zc = 2.75 * k
        self.tube((x - 1.5 * k, y + 0.45 * k, zc), (x + 1.5 * k, y + 0.45 * k, zc), 0.34 * k, TANK_HI)
        for s in (-1, 1):
            self.solid(x + (s - 0.1) * k, x + (s + 0.1) * k, y + 0.3 * k, y + 0.6 * k, 2.0 * k, zc, TANK_DK)
        tops = []
        for i in (-1, 0, 1):
            px, py = x + i * 0.95 * k, y - 0.35 * k
            self.string((px, py, 2.1 * k), (px, py, 3.45 * k), 0.2)
            tops.append((px, py, 3.5 * k))
        return tops

    def breaker(self, x, y):
        """ガス遮断器: 台に載せた横の筒と、上へ開く 2 本の口"""
        for s in (-0.55, 0.55):
            self.solid(x - 0.12, x + 0.12, y + s - 0.12, y + s + 0.12, 0, 0.7, BREAKER_LEG)
        self.tube((x, y - 0.95, 0.95), (x, y + 0.95, 0.95), 0.32, BREAKER)
        for s in (-1, 1):
            self.string((x, y + 0.6 * s, 1.2), (x, y + 0.95 * s, 2.5), 0.2)
        return (x, y - 0.95, 2.55), (x, y + 0.95, 2.55)

    def gantry(self, x, ya, yb, z, w):
        """引き込みの門形の鉄構。柱 2 本と、その上の梁"""
        for y in (ya, yb):
            self.lattice((x, y, 0), (x, y, z + 0.9), w, (0, 1, 0))
            self.solid(x - 0.35, x + 0.35, y - 0.35, y + 0.35, 0, 0.2, FOOTING)
        self.lattice((x, ya, z), (x, yb, z), w, (0, 0, 1))

    def fence(self, e, gate):
        """敷地の柵（高さ 0.95）。gate は南の辺の門の x の範囲"""
        h, post, rail = 0.95, K.STEEL[2], K.STEEL[1]
        gate_rail = K.STEEL[1] if self.snow else K.STEEL[0]                        # 門の扉は明るくして見分ける（雪では、白に紛れない明るさまで）
        n = int(round(2 * e / 1.6))
        for (ax, ay), (bx, by) in (((-e, -e), (e, -e)), ((e, -e), (e, e)), ((e, e), (-e, e)), ((-e, e), (-e, -e))):
            for i in range(n):
                p, q = (np.array([ax + (bx - ax) * j / n, ay + (by - ay) * j / n]) for j in (i, i + 1))
                door = ay == by == -e and gate[0] <= (p[0] + q[0]) / 2 <= gate[1]
                self.line((*p, 0.1), (*p, h), (post,))
                self.line((*p, h), (*q, h), (gate_rail if door else rail,))
                self.line((*p, 0.45), (*q, 0.45), (gate_rail if door else post,))
            self.ghost((ax, ay, h), (bx, by, h), 0.12)

    def hedge(self, x0, x1, y0, y1, h=0.7):
        self.solid(x0, x1, y0, y1, 0, h, HEDGE, noise=0.22, grain=5.0, bevel=0.12)

    def cabinet(self, x0, x1, y0, y1, h, rgb, doors):
        """屋外の盤。doors は南の面の扉の (x, 幅の画素)"""
        self.solid(x0, x1, y0, y1, 0, h, rgb, noise=0.03, bevel=0.05)
        for x, w in doors:
            self.panel(x, y0, 0.3, w, int((h - 0.5) * K.SZ), PANEL)

    def house(self, x0, x1, y0, y1, h):
        """制御の建物: 平屋根、腰の帯、窓と戸"""
        self.solid(x0, x1, y0, y1, 0, h, WALL, noise=0.03, conc=True)
        self.solid(x0 - 0.02, x1 + 0.02, y0 - 0.02, y1 + 0.02, 0, 0.45, WALL_FOOT, noise=0.04)
        self.solid(x0 - 0.15, x1 + 0.15, y0 - 0.15, y1 + 0.15, h, h + 0.22, ROOF, noise=0.02, conc=True)
        self.solid(x0 + 0.6, x0 + 1.5, y1 - 1.3, y1 - 0.5, h + 0.2, h + 0.85, (192, 192, 192), noise=0.03)
        for i in range(2):
            self.window("s", y0, x0 + 0.5 + 1.6 * i)
            self.window("n", y1, x0 + 1.1 + 2.4 * i)
            self.window("e", x1, y0 + 0.6 + 1.6 * i)
            self.window("w", x0, y0 + 0.6 + 1.6 * i)
        self.panel(x1 - 1.0, y0, 0.05, 5, 13, DOOR)


def small(m):
    """1×1: 変圧器 1 台・引き込みの鉄構・屋外の盤"""
    m.lot()
    m.ground(-0.9, 1.3, -5.0, -2.6, 0.06, PAVE, 0.04)                             # 門の前の舗装
    m.gantry(-3.2, -2.6, 4.0, 6.6, 0.6)
    tops = m.transformer(1.6, 0.9, 0.95)
    for top, y in zip(tops, (-1.1, 0.7, 2.5)):
        m.string((-3.2, y, 6.2), (-3.2, y, 5.3))
        m.sag((-3.2, y, 5.3), top, 0.35)
    m.cabinet(-4.0, -2.0, -4.2, -3.2, 1.6, CABINET, ((-3.8, 5), (-2.9, 5)))
    m.lamp(4.0, 4.0, 4.6)
    m.hedge(2.0, 4.4, -4.5, -3.8)
    m.fence(4.75, (-1.0, 1.4))


def large(m):
    """2×2: 引き込みの鉄構 2 基と母線・遮断器の列・変圧器 2 台と防火の壁・制御の建物"""
    m.lot()
    m.ground(-2.2, 1.6, -10.0, 1.4, 0.06, PAVE, 0.04)                             # 構内の道
    m.ground(1.6, 9.0, -3.6, -2.0, 0.06, PAVE, 0.04)
    # 手前の鉄構は、北西のマスの中で small の鉄構と同じ位置・高さ・柱の間隔にする（景観用の送電線の引き込みの標識を 1×1 と共用する。#1938）。奥の鉄構も高さと柱をそろえる
    m.gantry(-8.2, 2.4, 9.0, 6.6, 0.6)
    m.gantry(-2.6, 2.4, 9.0, 6.6, 0.6)
    for y in (2.6, 5.0, 7.4):                                                    # 2 基の鉄構の間の母線と、遮断器へ下ろす線
        m.string((-8.2, y, 6.2), (-7.2, y, 5.9))
        m.string((-2.6, y, 6.2), (-3.6, y, 5.9))
        bus = m.sag((-7.2, y, 5.9), (-3.6, y, 5.9), 0.3, K.W2)
        for t, end in zip((0.8 / 3.6, 2.8 / 3.6), m.breaker(-5.4, y)):
            m.line(bus(t), end, (K.WIRE,))
    t1, t2 = m.transformer(3.6, 6.6, 1.15), m.transformer(3.6, 1.4, 1.15)
    m.solid(0.6, 6.8, 3.75, 4.15, 0, 3.4, FIREWALL, noise=0.02, grain=2.0, conc=True)       # 防火の壁
    for top, y in zip(t2 + t1, (2.7, 3.6, 4.5, 6.2, 7.1, 8.0)):                  # 変圧器 2 台へ下ろす 3 本ずつ
        m.string((-2.6, y, 6.2), (-2.6, y, 5.3))
        m.sag((-2.6, y, 5.3), top, 0.35)
    m.house(-9.0, -3.4, -8.6, -4.8, 2.5)
    for i in range(4):                                                           # 配電の盤の列
        x = 4.0 + 1.15 * i
        m.cabinet(x, x + 1.05, -7.4, -6.0, 1.9, CABINET_B if i % 2 else CABINET, ((x + 0.2, 4),))
    m.lamp(8.8, 9.0, 6.2)
    m.lamp(-9.0, -3.2, 6.2)
    m.hedge(3.0, 9.3, -9.4, -8.6)
    m.hedge(-9.3, -3.0, -9.5, -9.0, 0.6)
    m.hedge(8.6, 9.3, -7.8, 6.0)
    m.fence(9.75, (-2.4, 1.8))


KINDS = {"small": (small, 1), "large": (large, 2)}


# ---------------------------------------------------------------- 描く
def _glow(m, floor):
    """構内の灯の足元の光の濃さ（アルファ）。見えている地面 floor だけに載せる"""
    yy, xx = np.mgrid[0:N, 0:N] + 0.5
    s, q = (xx - OX - K.CX) / K.SX, (yy - OY - K.CY) / K.SY          # x + y、x − y（世界の座標）
    v = np.zeros((N, N))
    for lx, ly in m.lamps:
        x, y, _ = m.at((lx, ly, 0))
        r = np.hypot(((s + q) / 2 - x) / POOL[0], ((s - q) / 2 - y) / POOL[1])
        v = np.maximum(v, np.where(r < 1, 0.5 + 0.5 * np.cos(math.pi * np.minimum(r, 1)), 0) * POOL[2])
    v[~floor] = 0
    return dither_alpha(v * (POOL_SNOW if m.snow else 1.0))


def _fit_ground(rgb, solid, ground, seen, want):
    """地面を、本体の地面の菱形（want）ちょうどにする: 外へ出た分（番号の絵に写らない縁の画素も）は消し、中で透ける画素は真上（角は敷地の中の側）の色で埋める"""
    solid[(ground | ~seen) & ~want] = False
    for y, x in zip(*np.nonzero(want & ~solid)):
        for fy, fx in ((y - 1, x), (y, x + (1 if x < N // 2 else -1)), (y + 1, x)):
            if solid[fy, fx]:
                rgb[y, x], solid[y, x], ground[y, x] = rgb[fy, fx], True, True
                break
        else:
            raise ValueError("敷地の中に、埋められない透けがある")


def _snow_ground(rgb, ground):
    """敷地の雪を、ゲームの地面の雪と同じ色と粒（turf_grain.py）にする。影は、日なたの雪に対する明るさの割合で掛け直す。
    日なたに近い明るさ（地面の薄い板の縁の、1 画素の線）は日なたにそろえる"""
    table = turf_grain.turf_map("snow")
    turf = np.tile(table, (N // table.shape[0], N // table.shape[1], 1))[ground]
    level = rgb[ground] @ np.array([0.299, 0.587, 0.114])
    k = level / np.percentile(level, 80)                       # 半分より多くが日なた
    k = np.where(k > 0.85, 1.0, k)
    out = rgb.copy()
    out[ground] = np.clip(np.floor(turf * k[:, None] / 8 + 0.5) * 8, 0, 248).astype(np.uint8)
    return out


def _under(rgb, plain, alpha):
    """足元の光の下の地面の色と、光の濃さ。濃さは、地面の雪を塗る前の色 plain で決める（夜の灯りの形を、雪の粒で変えない）。
    その濃さで元の色に戻しきれない明るい粒は、戻せるまで 1 段ずつ暗くする"""
    under, a = _under_glow(plain, alpha)
    want, todo = rgb.astype(int), a > 0
    for _ in range(4):
        out, level = _under_glow(np.clip(want, 0, 255).astype(np.uint8), a)
        ok = todo & (level == a)
        under[ok] = out[ok]
        todo &= ~ok
        want[todo] -= 8
    return under, a


def draw(name, kind, turn, snow, fit=True):
    """1 つの向き・季節を描き、マスごとの (奥の絵, 足元の光) の RGBA を、シートの列の順に返す。fit が False なら、地面をタイルの
    菱形ちょうどに合わせない（敷地がタイルより小さい、景観用の送電線の末端。power_scenic.py）"""
    build, tiles = KINDS[kind]
    clear_models()
    scene = bpy.context.scene
    r, cam = scene.render, scene.camera.data
    m = Yard(turn, snow, tiles)
    build(m)
    saved = r.resolution_x, r.resolution_y, cam.ortho_scale, cam.shift_y, r.filter_size, scene.eevee.taa_render_samples

    def shoot(suffix):
        scene.render.filepath = os.path.join(R.WORK, f"{name}_{turn}_{int(snow)}{suffix}.png")
        bpy.ops.render.render(write_still=True)
        return R.load_rgba8(scene.render.filepath).copy()
    r.resolution_x = r.resolution_y = N
    cam.ortho_scale, cam.shift_y = ORTHO * N / CELL, (OY + K.CY - N / 2) / N
    try:
        im = shoot("")
        r.filter_size, scene.eevee.taa_render_samples = 0.01, 1
        for ob in scene.objects:
            if ob.type == "MESH" and ob.visible_camera:
                ob.data.materials.clear()
                ob.data.materials.append(_id_material(ob.name in m.grounds, tiles, tiles))
        ids = shoot("_ids")
    finally:
        r.resolution_x, r.resolution_y, cam.ortho_scale, cam.shift_y, r.filter_size, scene.eevee.taa_render_samples = saved
    cut_alpha(im, 128)
    solid, seen = im[..., 3] > 0, ids[..., 3] >= 128
    ground = seen & (ids[..., 0] > 128)
    pos = centres((tiles, tiles), turn)
    corner = [(round((x - y) * K.SY) + OY, round((x + y) * K.SX) + OX) for x, y in pos]                # マスのセルの左上
    own = []
    for y, x in corner:
        g = np.zeros((N, N), bool)
        g[y:y + CELL, x:x + CELL] = building_ground()[::SCALE, ::SCALE]
        own.append(g)
    want = np.any(own, axis=0)
    rgb = im[..., :3].copy()
    if fit:
        _fit_ground(rgb, solid, ground, seen, want)
    rgb = level_greys.level_steps(level_greys.even_faces(rgb, ground | ~solid), tidy=True)       # 灰色の面の、色の段のまだらを取る
    rgb, _ = finalize(np.dstack([rgb, np.where(solid, 255, 0).astype(np.uint8)]))
    plain = rgb
    if snow:
        rgb = _snow_ground(rgb, ground & solid)
    cv = m.cv
    ix, iy = (abs(ids[..., c].astype(int)[..., None] - STEPS).argmin(-1) for c in (1, 2))
    cv.which = np.where(solid & seen, (tiles - 1 - iy) * tiles + ix, -1)
    for i, g in enumerate(own):
        cv.which[ground & g] = i
    cv.rgb[solid] = rgb[solid]
    for ob in m.ghosts:                                          # 影だけの棒は視線をさえぎらない
        ob.hide_viewport = True
    deps = bpy.context.evaluated_depsgraph_get()
    deps.update()
    cv.block = lambda p: scene.ray_cast(deps, Vector(p) + PP.TO_CAM * 0.12, PP.TO_CAM)[0]
    for job in m.jobs:
        job()
    lined = cv.z > -1e8
    solid |= lined
    _spread(cv.which, solid)                                     # がいしの端の金具（点の座標を持たない）は隣から決める
    if (solid & (cv.which < 0)).any():
        raise ValueError(f"{name}: どのマスにも入らない画素がある（{np.argwhere(solid & (cv.which < 0))[:4].tolist()}）")
    alpha = _glow(m, ground & ~lined)
    res = []
    for i, (y, x) in enumerate(corner):
        cut, mine = (slice(y, y + CELL), slice(x, x + CELL)), solid & (cv.which == i)
        if mine.sum() != mine[cut].sum():
            raise ValueError(f"{name}: マス {i} の絵がセルに収まらない")
        back = np.where(mine[cut][..., None], np.dstack([cv.rgb[cut], np.full((CELL, CELL), 255, np.uint8)]), 0).astype(np.uint8)
        under, a = _under(back[..., :3], plain[cut], np.where(mine, alpha, 0)[cut].astype(np.uint8))      # 昼は、光の灰色が重なった後で元の色に戻る
        back[..., :3][a > 0] = under[a > 0]
        light = np.zeros((CELL, CELL, 4), np.uint8)
        put_glow(light, a, a > 0)
        res.append((back, light))
    print(f"[draw] {name} 向き {turn} {'雪' if snow else '夏'} マスの画素 {[int((q[0][..., 3] > 0).sum()) for q in res]} 光 {[int((q[1][..., 3] > 0).sum()) for q in res]}", flush=True)
    return res


def sheet(name, kind):
    """列 = 向き × マス（地図の y・x の小さい順）、行 0・1 = 夏・雪の奥の絵、行 2・3 = 夏・雪の足元の光（手前の絵。半透明）。pak256 は画素を 2 倍にする（描き直さない）"""
    n = KINDS[kind][1] ** 2
    out = np.zeros((4 * CELL, LAYOUTS * n * CELL, 4), np.uint8)
    for turn in range(LAYOUTS):
        for snow in (0, 1):
            for i, pics in enumerate(draw(name, kind, turn, bool(snow))):
                for row, pic in zip((snow, 2 + snow), pics):
                    c = turn * n + i
                    out[row * CELL:(row + 1) * CELL, c * CELL:(c + 1) * CELL] = pic
    out[out[..., 3] == 0, :3] = K.CLEAR
    if SCALE > 1:
        out = out.repeat(SCALE, 0).repeat(SCALE, 1)
    path = R.sheet_path(f"{name}.png")
    save_rgba(path, out)
    print(f"[sheet] {path}")
