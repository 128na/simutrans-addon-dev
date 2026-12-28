"""築地塀に合わせた寺の山門（#1717。catalog.SIDEWALK_GATES）のシートを描く: 二層の楼門 romon。

鳥居の歩道（torii.py）と同じ、敷石の歩道の way の版。敷石は ami_sidewalk のシートを指し、門と脇の塀を手前の絵（frontimage）に出す（dat は ami_dat.py の
sidewalk_gate_dat_text）。立てる辺（n・e・s・w）ごとに別の way で、つながりの向きがどれでも同じ絵を出す。
シートは行 0 の列 0 がアイコン、列 1 がカーソル（icons.py が書く）、列 2 が門、列 3 がその雪。
local の座標: t = 塀に沿う向き、v = 門の中心から境内の外への距離、z = 敷石の上面から。外側の柱の列を塀の線（temple_dims.WALL_LINE）に置く。
特定の寺の写しにせず、扁額に字は入れない。朱は使わない。
"""
import bpy
import numpy as np
import plaza_items as P
import sheetlib as R
import sidewalk_lights as SL
import temple_dims as D
import temple_wall as W
import torii as T
import wa_lamps as WL
import wa_materials as M
from mathutils import Vector
from sheetlib import cells as C
from sheetlib import core

N = C.CELL
WOOD = (W._flat("tg_wood", (0.170, 0.088, 0.046), emit=0.12), W._flat("tg_wood_shade", (0.170, 0.088, 0.046), emit=0.30))
WOOD_L = (W._flat("tg_wood_l", (0.33, 0.19, 0.105), emit=0.12), W._flat("tg_wood_l_shade", (0.33, 0.19, 0.105), emit=0.32))   # 縁・軒先・破風
PLASTER, STONE = W.PLASTER, (W.STONE, W.STONE_END)
DARK = (W.EAVE, W.EAVE)
DECK = (W._flat("tg_deck", (0.215, 0.120, 0.064), emit=0.08), W._flat("tg_deck_shade", (0.215, 0.120, 0.064), emit=0.24))        # 上の階の縁。本堂の縁と同じ暗さのこげ茶
GAP = (W._flat("tg_gap", (0.060, 0.034, 0.022), emit=0.06),) * 2                                                               # 連子窓の格子のすき間
FACE, RIB, CAP = (W.TILE_FACE,) * 2, (W.TILE_RIB,) * 2, (W.TILE_CAP, W.TILE_END)
SNOW = (T.SNOW, T.SNOW)
STEP = 0.5                      # 瓦の筋の間隔
FIRST_COLUMN = 2                # 門の絵の列（次の列が雪）
SHADOW_A = (46, 26)             # 影の不透明度（中・縁の 1px）。鳥居と同じ (84, 44) では、敷石の上で黒い四角に見えた
WING_SHADE = 0.25               # 門が北の辺の脇の塀に落とす影を残す割合
POOL = (5.0, 2.3)               # 夜に門の下を照らす灯: いちばん明るい所の段と半径
POOL_COLOR = core.SPECIAL["window_lit2"][0]   # 昼は暗い灰で、影になじむ
BAYER = np.array([[0.1, 0.6], [0.8, 0.35]])
PX = 1 / 6.4                    # 画面の横の 1px（128）


class Wing(W._Run):
    """門の脇の塀: 隣の升の塀の切れる端（辺から gap 手前）まで延ばし、門の柱 inner に突き当てる"""

    def __init__(self, side, end, inner):
        super().__init__(side, side, "ew" if side in "ns" else "ns")
        self.span = (inner, None) if end > 0 else (None, -inner)
        self.kind = ["wing", "wing"]

    def limit(self, k, u, gap):
        return self.span[k] if self.span[k] is not None else (core.TILE / 2 + gap + 0.02) * (1 if k else -1)


class Gate:
    def __init__(self, side, depth):
        self.side, self.sc = side, T.Scene()
        self.c = W.LINE - depth

    def at(self, t, v, z):
        a = (self.c + v) * (1 if self.side in "ne" else -1)
        return Vector((t, a, z) if self.side in "ns" else (a, t, z))

    def add(self, mats, verts, faces, shadow=True):
        """面の向きで、日なたの材質と日陰（東向き）の材質に分けて置く"""
        pts = [self.at(*p) for p in verts]
        mid = sum(pts, Vector()) / len(pts)
        groups = ([], [])
        for f in faces:
            q = [pts[i] for i in f]
            n = sum(((q[i] - q[0]).cross(q[i + 1] - q[0]) for i in range(1, len(q) - 1)), Vector())
            if n.dot(sum(q, Vector()) / len(q) - mid) < 0:
                n = -n
                f = f[::-1]
            groups[1 if n.length and n.x / n.length > 0.7 else 0].append(f)
        if mats[0] is mats[1]:
            groups = (groups[0] + groups[1], [])
        for m, g in zip(mats, groups):
            if g:
                self.sc.add(m, (pts, g), shadow=shadow)
                shadow = False

    def box(self, mats, t0, t1, v0, v1, z0, z1, shadow=True):
        if mats in (WOOD, WOOD_L, DECK):               # 木は 1 本ごとに色を変える
            mats = tuple(M.member(m, *M.member_tone(t0, t1, v0, v1, z0, z1)) for m in mats)
        elif mats is PLASTER:
            mats = tuple(M.wall_plaster(m, a, SL.Z0 + z0) for m, a in zip(mats, (0, 1)))
        elif mats is STONE:
            mats = tuple(M.wall_base(m, a, 16) for m, a in zip(mats, (0, 1)))
        vs = [(t, v, z) for t in (t0, t1) for v in (v0, v1) for z in (z0, z1)]
        self.add(mats, vs, [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)], shadow)

    def slab(self, mats, grid, th, shadow=False):
        """格子の点 grid[i][j] を上の面にした、厚み th の板"""
        n, m = len(grid), len(grid[0])
        top = [p for r in grid for p in r]
        vs = top + [(t, v, z - th) for t, v, z in top]
        k = n * m
        fs = []
        for i in range(n - 1):
            for j in range(m - 1):
                q = (i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j)
                fs += [q, tuple(a + k for a in q)[::-1]]
        rim = [(0, j) for j in range(m)] + [(i, m - 1) for i in range(1, n)] + [(n - 1, j) for j in range(m - 2, -1, -1)] + [(i, 0) for i in range(n - 2, 0, -1)]
        rim = [i * m + j for i, j in rim]
        fs += [(a, b, b + k, a + k) for a, b in zip(rim, rim[1:] + rim[:1])]
        pts = [self.at(*p) for p in vs]
        self.sc.add(mats[0], (pts, fs), shadow=shadow)


class Roof:
    """反りのある瓦屋根。half = 軒の端までの t、depth = 軒までの v、gable = 棟の端の t（入母屋は half より小さい。half と同じなら切妻）"""

    def __init__(self, g, half, depth, eave, ridge, gable, lift, snow):
        self.g, self.h, self.d, self.e, self.r, self.gb, self.lift, self.snow = g, half, depth, eave, ridge, gable, lift, snow
        self.hip = gable < half

    def f(self, a):
        return self.e + (self.r - self.e) * (0.68 * (1 - a) + 0.32 * (1 - a) ** 2)

    def z(self, a, t, v):
        return self.f(a) + self.lift * (abs(t) / self.h) ** 4 * min(1, abs(v) / self.d) ** 2

    def bands(self, a, b):
        """a〜b を、マスの座標で STEP ごとの明暗の帯に割る"""
        k = int(np.floor(a / STEP)) - 1
        while k * STEP < b:
            for t0, t1, m in ((k * STEP, (k + 0.56) * STEP, FACE), ((k + 0.56) * STEP, (k + 1) * STEP, RIB)):
                t0, t1 = max(t0, a), min(t1, b)
                if t1 - t0 > 1e-3:
                    yield t0, t1, m
            k += 1

    def main(self, t, s, x):
        """正面・裏の流れの点（x = 0 が棟、1 が軒）"""
        lo = max(0.0, abs(t) - (self.h - self.d)) if abs(t) > self.gb + 1e-6 else 0.0
        v = lo + (self.d - lo) * x
        return (t, s * v, self.z(v / self.d, t, v))

    def end(self, v, s, x):
        """入母屋の妻側の流れの点（x = 0 が妻の壁の際、1 が軒）"""
        lo = max(self.gb, self.h - self.d + abs(v))
        t = lo + (self.h - lo) * x
        a = (t - (self.h - self.d)) / self.d
        return (s * t, v, self.f(a) + self.lift * (abs(v) / self.d) ** 4 * a ** 2)

    def build(self, over=()):
        g, xs = self.g, [i / 6 for i in range(7)]
        th = 0.09
        cover = (lambda m: SNOW) if self.snow else (lambda m: m)
        up = 0.10 if self.snow else 0.0
        put = lambda m, grid: g.slab(cover(m), [[(t, v, z + up) for t, v, z in r] for r in grid], th + up)

        def tiles(m, k):
            """瓦の 1 列（k = 列の番号）の材質"""
            return (M.roof_tile(m[0], k, SL.Z0 + self.e, SL.Z0 + self.r, self.d, 0.5 if m is RIB else 0.0),)
        cuts = [(-self.gb, self.gb)] + ([(-self.h, -self.gb), (self.gb, self.h)] if self.hip else [])
        eps = 2e-6
        column = lambda a, b: int(np.floor((a + b) / 2 / STEP))
        for a, b in cuts:
            inner = (a, b) == cuts[0]
            for t0, t1, m in self.bands(a, b):
                if not inner:                      # 棟の端の境の点は、外側の式で作る
                    t0, t1 = (t0 + eps * 2 if abs(t0) < abs(t1) else t0), (t1 - eps * 2 if abs(t1) < abs(t0) else t1)
                for s in (-1, 1):
                    put(tiles(m, column(t0, t1) + 50 * s), [[self.main(t, s, x) for x in xs] for t in (t0, t1)])
        if self.hip:
            for v0, v1, m in self.bands(-self.d, self.d):
                for s in (-1, 1):
                    put(tiles(m, column(v0, v1) + 50 * s + 200), [[self.end(v, s, x) for x in xs] for v in (v0, v1)])
            for s in (-1, 1):                      # 妻の壁と破風、隅棟
                lo = self.f((self.gb - self.h + self.d) / self.d)
                w = self.gb - (self.h - self.d)
                k = s * (self.gb - 0.14)
                g.add(PLASTER, [(q, v, z) for q in (k - 0.05, k + 0.05) for v, z in ((-w, lo - 0.05), (w, lo - 0.05), (0, self.r - 0.08))],
                      [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (0, 2, 5, 3)], False)
                for q in (-1, 1):
                    line = [(s * (self.h - self.d + self.d * a), q * self.d * a, 0) for a in np.linspace(w / self.d, 1, 6)]
                    self.rope([(t, v, self.z(abs(v) / self.d, t, v)) for t, v, _ in line])
        for s in (-1, 1):                          # 破風板と降り棟
            for q in (-1, 1):
                a1 = (self.gb - self.h + self.d) / self.d if self.hip else 1.0
                pts = [(s * self.gb, q * self.d * a, self.z(a, self.gb, self.d * a)) for a in np.linspace(0, a1, 6)]
                g.slab(WOOD_L, [[(t + d, v, z - 0.05) for t, v, z in pts] for d in (-0.05, 0.035)], 0.15)
                self.rope([(t - s * 0.14, v, z) for t, v, z in pts])
        # 棟と鬼瓦
        g.box(tuple(map(M.roof_cap, CAP)), -self.gb, self.gb, -0.10, 0.10, self.r - 0.10, self.r + 0.17)
        for s in (-1, 1):
            g.box(CAP, *sorted((s * (self.gb - 0.16), s * (self.gb + 0.05))), -0.13, 0.13, self.r - 0.14, self.r + 0.27)
        if self.snow:
            g.box(SNOW, -self.gb + 0.16, self.gb - 0.16, -0.12, 0.12, self.r + 0.15, self.r + 0.24, False)
        # 影のための大きな形
        g.slab(DARK, [[self.main(t, 1, x)[:2] + (self.f(1) - 0.02,) for x in (0, 1)] for t in (-self.gb, self.gb)], 0.05, True)
        g.slab(DARK, [[(t, v, self.e - 0.03) for v in (-self.d + 0.08, self.d - 0.08)] for t in (-self.h + 0.08, self.h - 0.08)], 0.05, True)

    def rope(self, pts):
        """屋根の面に沿う丸瓦の列"""
        w = 0.07
        along_t = abs(pts[0][0] - pts[-1][0]) > 0.5
        d = (0, w) if along_t else (w, 0)
        self.g.slab((M.roof_cap(CAP[0]),), [[(t + k * d[0], v + k * d[1], z + 0.10) for t, v, z in pts] for k in (-1, 1)], 0.12)


def romon(g, snow):
    """二層の楼門（三間一戸）"""
    inner, outer, d = INNER, OUTER, DEPTH
    for s in (-1, 1):
        a, b = sorted((s * inner, s * outer))
        g.box(STONE, a - 0.22, b + 0.22, -d - 0.22, d + 0.22, 0, 0.12)
        g.box(PLASTER, a, b, -d + 0.03, d - 0.03, 0.12, 1.36)                                # 脇の間
        g.box(WOOD, a, b, -d - 0.02, d + 0.02, 0.12, 0.42, False)                            # 腰板
        for x in (inner, outer):
            for v in (-d, d):
                g.box(WOOD, s * x - 0.13, s * x + 0.13, v - 0.13, v + 0.13, 0.12, 1.48)
    for v in (-d, d):
        g.box(WOOD, -outer - 0.2, outer + 0.2, v - 0.10, v + 0.10, 1.30, 1.48)
    for s in (-1, 1):
        g.box(WOOD, s * outer - 0.10, s * outer + 0.10, -d - 0.2, d + 0.2, 1.30, 1.48)
    g.box(DARK, -outer - 0.12, outer + 0.12, -d - 0.14, d + 0.14, 1.48, 1.60)               # 腰組の陰
    bt, bv, fl = outer + 0.32, d + 0.30, 1.70
    g.box(DECK, -bt, bt, -bv, bv, 1.60, fl)                                                  # 縁
    ut, uv = outer - 0.18, d - 0.10
    g.box(PLASTER, -ut, ut, -uv, uv, fl, 3.08)                                               # 上の層
    for x in (-ut, -0.85, 0.85, ut):
        for v in (-uv, uv):
            g.box(WOOD, x - 0.10, x + 0.10, v - 0.10, v + 0.10, fl, 3.08, False)
    for v in (-uv, uv):
        g.box(WOOD, -0.85, 0.85, v - 0.05, v + 0.05, fl, 2.80, False)                       # 中の間の板の扉
        for s in (-1, 1):                                                                    # 左右の白壁の連子窓
            c, h = s * (0.85 + ut) / 2, 2.5 * PX
            g.box(GAP, c - h, c + h, v - 0.03, v + 0.03, fl + 0.34, 2.70, False)
            for k in (-2, 0, 2):
                g.box(WOOD, c + (k - 0.5) * PX, c + (k + 0.5) * PX, v - 0.06, v + 0.06, fl + 0.34, 2.70, False)
            for z in (fl + 0.34, 2.70):
                g.box(WOOD, c - h, c + h, v - 0.06, v + 0.06, z - 0.05, z + 0.05, False)
    g.box(WOOD, -ut - 0.12, ut + 0.12, -uv - 0.12, uv + 0.12, 2.86, 3.04, False)            # 頭貫と組物
    g.box(DARK, -ut - 0.28, ut + 0.28, -uv - 0.28, uv + 0.28, 3.02, 3.14, False)
    for v in (-bv + 0.05, bv - 0.05):                                                        # 高欄
        g.box(WOOD, -bt, bt, v - 0.035, v + 0.035, fl + 0.24, fl + 0.32, False)
        for x in np.linspace(-bt + 0.05, bt - 0.05, 7):
            g.box(WOOD, x - 0.04, x + 0.04, v - 0.035, v + 0.035, fl, fl + 0.28, False)
    for x in (-bt + 0.05, bt - 0.05):
        g.box(WOOD, x - 0.035, x + 0.035, -bv, bv, fl + 0.24, fl + 0.32, False)
        g.box(WOOD, x - 0.035, x + 0.035, -0.04, 0.04, fl, fl + 0.28, False)
    Roof(g, 3.20, 1.45, 3.12, 4.02, 2.45, 0.14, snow).build()


INNER, OUTER, DEPTH = 1.62, 2.62, 0.78       # 脇の間の内と外の柱の t、柱の列の v
KINDS = {"romon": romon}


def _wings(sc, side):
    """門の脇の塀（影は、塀と同じく西の辺だけ）"""
    for end in (-1, 1):
        for mat, geo in W._tsuiji(Wing(side, end, INNER), D.TSUIJI):
            if geo:
                sc.add(mat, geo, shadow=side == "w")


def _render(tag, make, side, snow):
    whole = Gate(side, DEPTH)
    make(whole, snow)
    _wings(whole.sc, side)
    keep, P.SHADOW_A = P.SHADOW_A, SHADOW_A
    im = P._render(tag, whole.sc)
    P.SHADOW_A = keep
    if side == "n":                              # 門の影が塀の白い面に濃く落ちるので、塀だけの絵で薄める
        gate, wings = Gate(side, DEPTH), T.Scene()
        make(gate, snow)
        _wings(wings, side)
        gate, wings = P._render(tag + "_g", gate.sc), P._render(tag + "_w", wings)
        m = (gate[..., 3] < 255) & (wings[..., 3] == 255) & (im[..., 3] == 255)
        im[m, :3] = np.round(im[m, :3] * WING_SHADE + wings[m, :3] * (1 - WING_SHADE))
    for blob in SL._blobs((im[..., 3] > 0) & (im[..., 3] < 255)):
        if blob.sum() < T.BLOB_MIN * core.SCALE ** 2:
            im[blob] = 0
    c = whole.at(0, 0, 0)
    light = SL._pool((c.x, c.y), None, *POOL)[..., 3]
    m = (light > 0) & (im[..., 3] < 255) & ~WL._near(im[..., 3] == 255, core.SCALE)     # 物のまわり 1px は空ける（縮小の画面で柱が光の色になる）
    yy, xx = np.indices(m.shape) // core.SCALE
    m &= (im[..., 3] == 0) | (light > light.max() * BAYER[yy % 2, xx % 2])              # 影の中では、灯の縁を網目でぼかす（濃さが影で決まり、縁が円に見えるため）
    im[m, :3], im[m, 3] = POOL_COLOR, np.maximum(light, im[..., 3])[m]
    return im


def sheet(name, kind, side):
    """シート name を描く"""
    core.set_anchor(C.ROAD_CY)
    eevee = bpy.context.scene.eevee
    keep, eevee.taa_render_samples = eevee.taa_render_samples, P.SAMPLES
    out = np.zeros((N, (FIRST_COLUMN + 2) * N, 4), np.uint8)
    for snow in (0, 1):
        out[:, (FIRST_COLUMN + snow) * N:(FIRST_COLUMN + snow + 1) * N] = _render(f"{name}_{snow}", KINDS[kind], side, bool(snow))
    eevee.taa_render_samples = keep
    out[out[..., 3] == 0] = (*core.TRANSPARENT, 255)
    C.save_rgba(R.sheet_path(name + ".png"), out)
    print(f"[sheet] {name}")
