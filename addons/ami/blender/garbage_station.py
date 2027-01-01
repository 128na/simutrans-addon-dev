"""ごみの集積所（#2269。catalog.GARBAGE_BUILDINGS）のシートを描く。1×1 の名所の建物で、網をかけたごみ袋の山。

面（袋・網・塀・土間）は細かい点で 4 倍の画面に落として平均し、網の外の 2 つの袋は画素の絵で置く（面で描くと結び目が平均でつぶれて卵に見えた）。Blender の立体は使わない。
座標: タイル 1 辺 = 10、x = 東、y = 北、z = 上。正面は -y で、列ごとに 90 度回す（南・東・北・西）。日なたは西・南、陰は東。
絵はすべて不透明（網も袋の色と混ぜて焼き込む）。1/2 の表示が 2x2 の平均になり、点の模様にならない。
シートは 256px のマス。列 = 向き 4 つ、行 = 夏・雪。
"""
import numpy as np
import power as K
import sheetlib as R
from sheetlib.cells import save_rgb

CELL, CLEAR = K.CELL, K.CLEAR
CX, CY, SX, SY, SZ = 128, 192, 6.4, 3.2, 7.838     # 投影（power.py と同じ値。面の点をまとめて落とすので、配列を受ける project を持つ）
SS = 4
LIGHT = np.array([-0.50, -0.56, 0.66])

# ---- 寸法（1 単位 = 横 6.4px・高さ 7.8px。町家の戸は高さ 1.37・棟は 4.8）
NET_SLAB = (-1.76, 1.88, -4.96, -3.24)            # 網の案の土間
# 網の下の袋 (x, y, 底の z, 半径, 高さ)
NET_BAGS = ((-1.04, -3.86, 0, .40, .74), (-.32, -3.84, 0, .41, .80),
            (-1.03, -4.44, 0, .38, .64), (-.30, -4.46, 0, .39, .68))
OPEN_BAGS = ((.52, -4.08), (1.44, -4.10))         # 網の外の袋。x だけずらすと、4 向きのどれでも 2 つが画面で横に並ぶ
NET = (-1.46, .14, -4.76, -3.46)                  # 網の範囲
WALL_Y, WALL_H = (-3.42, -3.26), .38              # 後ろのブロック塀

# ---- 色
BAG = (244, 246, 244)
TINTS = ((200, 216, 192), (232, 208, 188), (190, 206, 226))      # 中身の透けた色
NET_C, NET_LINE, NET_ROPE = (48, 132, 216), (24, 84, 168), (24, 68, 136)
MESH = 6                                          # 網目の間隔（画素。1/2 でも斜めの目が残る）
CONC, BLOCK = (176, 174, 166), (188, 186, 178)
SNOW = (238, 244, 250)


def project(p):
    x, y, z = np.moveaxis(np.asarray(p, float), -1, 0)
    return CX + (x + y) * SX, CY + (x - y) * SY - z * SZ, 0.612 * (x - y) + 0.5 * z


def noise(x, y, seed):
    """なだらかなむら（-1〜1）"""
    r = np.random.default_rng(seed)
    return sum(np.sin(x * r.uniform(1.5, 5) + y * r.uniform(-5, 5) + r.uniform(0, 6.3)) for _ in range(5)) / 3


class Layer:
    """4 倍の画面。面を点で落とす"""
    def __init__(self, turn):
        n = CELL * SS
        self.turn, self.rgb = turn, np.zeros((n, n, 3))
        self.z, self.id = np.full((n, n), -1e9), np.zeros((n, n), int)

    def rot(self, p):
        p = np.asarray(p, float)
        for _ in range(self.turn):
            p = np.stack([-p[..., 1], p[..., 0], p[..., 2]], -1)
        return p

    def surf(self, P, colour, ident, snow=None, amb=.56, gain=.52, flip=False):
        """格子状の点 P (a,b,3) の面。colour は色か (a,b,3)。snow は雪の付く度合いの関数（法線の z → 0/1）"""
        W = self.rot(P)
        n = np.cross(np.gradient(W, axis=0), np.gradient(W, axis=1))
        n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
        if flip:
            n = -n
        c = np.broadcast_to(np.asarray(colour, float), P.shape)
        if snow is not None:
            m = snow(P, n)[..., None]
            c = c * (1 - m) + np.array(SNOW) * m
        k = (amb + gain * np.clip(n @ LIGHT, 0, 1))[..., None]
        cold = np.array([.94, .99, 1.07])                                 # 陰は青みへ
        t = np.clip((k - amb) / max(gain, 1e-6), 0, 1)
        self.splat(W, c * k * (cold * (1 - t) + t), ident)

    def splat(self, W, c, ident):
        x, y, d = (v.ravel() for v in project(W))
        i, j = np.floor(x * SS).astype(int), np.floor(y * SS).astype(int)
        c, o = c.reshape(-1, 3), np.argsort(d)
        i, j, d, c = i[o], j[o], d[o], c[o]
        last = {}
        key = j * CELL * SS + i
        u, idx = np.unique(key[::-1], return_index=True)
        idx = len(key) - 1 - idx
        j, i = u // (CELL * SS), u % (CELL * SS)
        ok = d[idx] > self.z[j, i]
        j, i, idx = j[ok], i[ok], idx[ok]
        self.z[j, i], self.rgb[j, i], self.id[j, i] = d[idx], c[idx], ident

    def quad(self, a, b, c, colour, ident, n=None, **kw):
        """a から b・c へ張る平行四辺形。colour(s, t) は 0〜1 の場所の色"""
        a, b, c = (np.array(v, float) for v in (a, b, c))
        nu, nv = (max(4, int(np.linalg.norm(v - a) * 46)) for v in (b, c))
        s, t = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")
        P = a + s[..., None] * (b - a) + t[..., None] * (c - a)
        col = colour(s, t) if callable(colour) else colour
        self.surf(P, col, ident, **kw)

    def box(self, x0, x1, y0, y1, z0, z1, colour, ident, top=None, snow=None):
        f = lambda *v: v
        for a, b, c in (((x0, y0, z0), (x1, y0, z0), (x0, y0, z1)), ((x1, y0, z0), (x1, y1, z0), (x1, y0, z1)),
                        ((x1, y1, z0), (x0, y1, z0), (x1, y1, z1)), ((x0, y1, z0), (x0, y0, z0), (x0, y1, z1))):
            self.quad(a, b, c, colour, ident)
        self.quad(f(x0, y0, z1), f(x1, y0, z1), f(x0, y1, z1), colour if top is None else top, ident, snow=snow)

    def contact(self, k=.62):
        """手前の別の物に接する所を暗くする（物どうしの境）"""
        out = self.rgb.copy()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            for r in range(1, 4):
                z, i = np.roll(self.z, (dy * r, dx * r), (0, 1)), np.roll(self.id, (dy * r, dx * r), (0, 1))
                m = (i != self.id) & (z > self.z + .02) & (self.id > 0) & (i > 0)
                out[m] = np.minimum(out[m], self.rgb[m] * k)
        self.rgb = out

    def down(self):
        on = self.z > -1e8
        w = on.reshape(CELL, SS, CELL, SS).sum((1, 3))
        c = (self.rgb * on[..., None]).reshape(CELL, SS, CELL, SS, 3).sum((1, 3)) / np.maximum(w, 1)[..., None]
        return c, w * 2 >= SS * SS


class Picture:
    def __init__(self):
        self.rgb, self.on = np.zeros((CELL, CELL, 3)), np.zeros((CELL, CELL), bool)

    def add(self, layer):
        c, on = layer.down()
        self.rgb[on], self.on = c[on], self.on | on

    def done(self):
        out = np.full((CELL, CELL, 3), CLEAR, np.uint8)
        out[self.on] = np.clip(np.round(self.rgb[self.on] / 8) * 8, 0, 248).astype(np.uint8)
        return out


def slab(L, snow, foot, seed, rect):
    """小さなコンクリの土間。foot = 影を落とす物の範囲"""
    x0, x1, y0, y1 = rect

    def col(s, t):
        x, y = x0 + (x1 - x0) * s, y0 + (y1 - y0) * t
        c = np.array(CONC) * (1 + .05 * noise(x * 1.5, y * 1.5, seed))[..., None]
        if snow:                                                            # 出し入れする正面だけ、雪をかいてある
            m = np.clip(1.5 - 2.2 * np.exp(-((x / 1.7) ** 4) - ((y - y0) / .55) ** 2) + .25 * noise(x * 2, y * 2, seed + 1), 0, 1)[..., None]
            c = c * (1 - m) + np.array(SNOW) * .97 * m
        W = L.rot(np.stack([x, y, 0 * x], -1))                              # 影は東・北へ
        F = L.rot([[foot[0], foot[2], 0], [foot[1], foot[3], 0]])
        lo, hi = F.min(0), F.max(0)
        dx = np.maximum(np.maximum(lo[0] - W[..., 0], W[..., 0] - hi[0] - .38), 0)
        dy = np.maximum(np.maximum(lo[1] - W[..., 1], W[..., 1] - hi[1] - .30), 0)
        return c * (1 - .42 * np.clip(1 - np.hypot(dx, dy) / .14, 0, 1))[..., None]
    L.quad((x0, y0, .05), (x1, y0, .05), (x0, y1, .05), col, 1, amb=.66, gain=.50)
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        L.quad((*a, -.03), (*b, -.03), (*a, .05), np.array(SNOW) * .95 if snow else np.array(CONC) * .9, 1, amb=.7 if snow else .56)


PROFILE = ((0, .08, .24, .40, .54, .65, .73, .79, .86, 1.0), (.90, 1.02, 1.0, .90, .72, .46, .25, .17, .30, .50))


def bag(L, b, ident):
    """網の下の半透明の袋。中身が薄く透け、口へ向かってしわが寄る。口は寝ている"""
    x, y, z0, r, h = b
    u, v = np.meshgrid(np.linspace(0, 2 * np.pi, 200), np.linspace(0, .84, 120), indexing="ij")
    rad = r * np.interp(v, *PROFILE)
    rad *= 1 + .08 * np.sin(7 * u + ident) * np.clip(v * 2 - .5, 0, 1) + .04 * np.sin(3 * u + 2 * ident)
    ear = np.clip((v - .79) / .21, 0, 1)
    flat = 1 - .65 * ear                                                    # 結び目の上は左右の耳
    a = (ident * 1.1) % .9 - .45
    px, py = rad * np.cos(u), rad * np.sin(u) * flat
    P = np.stack([x + px * np.cos(a) - py * np.sin(a), y + px * np.sin(a) + py * np.cos(a),
                  z0 + .05 + h * v - .10 * ear * (np.abs(np.cos(u)) < .5)], -1)
    t = np.clip(.8 * noise(u * 1.0, v * 5, ident) + .25, 0, .95)[..., None] * (v < .68)[..., None]
    c = np.array(BAG) * (1 - t) + np.array(TINTS[ident % 3]) * t
    c = c * np.where((v > .73) & (v < .83), .62, 1.0)[..., None]            # 結び目の影
    c = c * (1 - .13 * np.clip(np.sin(7 * u + ident), 0, 1) * np.clip(v * 3 - .7, 0, 1))[..., None]      # 口へ寄るしわ
    c = c * (.80 + .20 * np.clip(v / .35, 0, 1))[..., None]                 # 裾は沈む
    L.surf(P, c, ident, amb=.60, gain=.50)


def snow_cap(level, seed):
    def f(P, n):
        m = n[..., 2] + .22 * noise(P[..., 0] * 2.2, P[..., 1] * 2.2, seed)
        return np.clip((m - level) * 7, 0, 1)
    return f


# 網の外の袋は 7x9 画素しかないので、画素の絵で描く（面で描くと結び目が平均でつぶれて卵に見えた）。上から、左右の耳・結び目・すぼまり・下ぶくれの胴
# 耳を 2 つの点に分けると猫か兎の顔に見えたので、口の先は 3 画素のひとつながりの房にする
TIED = (("..EEd..",
         "...K...",
         "..Wsd..",
         "..WsD..",
         ".WWwsd.",
         "WwttwsD",
         "WwwtwsD",
         "swwTTdD",
         ".sddDD."),
        (".EEd...",
         "...K...",
         "..Wsd..",
         "..WsD..",
         ".WwwsdD",
         "WwwwtsD",
         "WwTttdD",
         "swTwsdD",
         ".sddDD."))
INK = {"W": (248, 250, 250), "w": (222, 230, 232), "s": (190, 202, 214), "d": (152, 166, 184), "D": (144, 156, 172),
       "E": (244, 248, 250), "e": (196, 206, 218), "K": (136, 148, 166)}
STUFF = (((204, 218, 202), (220, 210, 198)), ((220, 210, 198), (198, 212, 226)))      # 中身の透けた色（t・T）


def tied_bag(L, x, y, n, ident):
    """口を結んだ袋の画素の絵を、奥行きを付けて置く（手前の塀・網に隠れる）。光は画面の左から来るので、どの向きも同じ絵"""
    u, v, d = project(L.rot([x, y, .05]))
    u, v = int(round(u - 3.5)), int(round(v)) - 7
    ink = {**INK, "t": STUFF[n][0], "T": STUFF[n][1]}
    for j, row in enumerate(TIED[n]):
        up = 7 - j                                                          # 地面から上へ何画素か
        z = d + .12 + (.5 * up / SZ if up > 0 else -up * .612 / SY)
        for i, k in enumerate(row):
            if k != ".":
                box = np.s_[(v + j) * SS:(v + j + 1) * SS, (u + i) * SS:(u + i + 1) * SS]
                m = L.z[box] < z
                L.rgb[box][m], L.z[box][m], L.id[box][m] = ink[k], z, ident


def drape():
    """袋の山にかぶさる網の面。戻り値は格子の点と、網に沿った長さ（網目を引くため）"""
    x0, x1, y0, y1 = NET
    x, y = np.meshgrid(np.linspace(x0, x1, 330), np.linspace(y0, y1, 170), indexing="ij")
    h = np.zeros_like(x)
    for bx, by, _, r, bh in NET_BAGS:
        q = np.hypot(x - bx, y - by) / (r * 1.12)
        h = np.maximum(h, bh * .90 * np.sqrt(np.clip(1 - q ** 3, 0, 1)))
    for _ in range(90):                                                     # 袋の間は張って浅くたるむ
        p = np.pad(h, 1, mode="edge")
        h = np.maximum(h * .985, (p[2:, 1:-1] + p[:-2, 1:-1] + p[1:-1, 2:] + p[1:-1, :-2]) / 4)
    edge = np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y))
    h = h * np.clip(edge / .12, 0, 1) ** .5 + .09
    P = np.stack([x, y, h], -1)
    su = np.cumsum(np.linalg.norm(np.diff(P, axis=0, prepend=P[:1]), axis=-1), 0)
    sv = np.cumsum(np.linalg.norm(np.diff(P, axis=1, prepend=P[:, :1]), axis=-1), 1)
    return P, su, sv, edge


SNOW_LEVEL = (.74, .74, .85, .74)                   # 網に雪が付く面の傾き（向きごと。北向きは上の面が広く見え、青が消えるので少なめ）


def net_picture(turn, snow):
    pic, L = Picture(), Layer(turn)
    slab(L, snow, (-1.45, 1.55, -4.66, -3.46), 3, NET_SLAB)
    x0, x1 = NET_SLAB[0] + .04, NET_SLAB[1] - .04

    def blocks(s, t):                                                       # 2 段のブロックの目地
        X = s * (x1 - x0)
        row = (t * 2).astype(int)
        joint = ((X / .88 + .5 * row) % 1) < .15
        return np.array(BLOCK) * np.where(joint, .70, np.where(t < .5, .80, .88))[..., None]
    L.box(x0, x1, *WALL_Y, 0, WALL_H, blocks, 2, top=(208, 206, 198))
    if snow:                                                                # 塀の上の雪。厚みを付けないと 1 画素に満たず見えない
        L.box(x0 - .02, x1 + .02, WALL_Y[0] - .03, WALL_Y[1] + .03, WALL_H, WALL_H + .13, np.array(SNOW) * 1.05, 2)
    for i, b in enumerate(NET_BAGS):
        bag(L, b, 10 + i)
    for i, b in enumerate(OPEN_BAGS):
        tied_bag(L, *b, i, 20 + i)
    L.contact()
    # 網: 袋の色に混ぜる
    N = Layer(turn)
    P, su, sv, edge = drape()
    a = np.where(edge < .06, .75, 0.0)                                      # 端の綱。ほかは下で画面の網目から決める
    c = np.broadcast_to(np.array(NET_C, float), P.shape).copy()
    c[edge < .06] = NET_ROPE
    W = N.rot(P)
    n = np.cross(np.gradient(W, axis=0), np.gradient(W, axis=1))
    n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
    k = .84 + .32 * np.clip(n @ LIGHT, 0, 1)
    c = c * k[..., None]
    if snow:
        m = np.clip((n[..., 2] - SNOW_LEVEL[turn] + .10 * noise(P[..., 0] * 1.5, P[..., 1] * 1.5, 12)) * 6, 0, 1) * np.clip((P[..., 2] - .50) * 7, 0, 1) * .92      # 袋の盛り上がりの上だけ
        c = c * (1 - m[..., None]) + np.array(SNOW) * m[..., None]
        a = np.maximum(a, m)
    N.splat(W, np.concatenate([c], -1), 30)
    A = Layer(turn)
    A.splat(W, np.repeat(a[..., None], 3, -1), 30)
    under = (L.id >= 10) & (L.id < 20)                                      # 網の下の袋だけは、少し突き出しても網をかぶせる
    on = (N.z > L.z - .25 * under) & (N.z > -1e8)
    yy, xx = np.nonzero(on)
    yy, xx = yy // SS, xx // SS
    line = ((xx + yy) % MESH == 0) | ((xx - yy) % MESH == 0)                # 網目は画素の斜めの格子（立体に沿わせると細かくつぶれた）
    w = A.rgb[on][:, :1]
    line &= w[:, 0] < .30                                                   # 雪の下では網目を引かない（青い点が散る）
    knit = line
    N.rgb[on] = np.where(knit[:, None], N.rgb[on] * .15 + np.array(NET_LINE) * .85, N.rgb[on])
    w = np.maximum(w, np.where(line, .70, .30)[:, None])                    # 網目の線と、その間の薄い青
    bare = on & (L.z < -1e8)
    L.rgb[bare] = (176, 190, 204)                                           # 袋の外へ張った網は、後ろに何も無い
    L.rgb[on] = L.rgb[on] * (1 - w) + N.rgb[on] * w
    L.z[on] = np.maximum(L.z[on], N.z[on])
    L.id[on] = 30
    near = np.zeros(L.id.shape, bool)                                       # 結び目の下と袋のあいだの影は灰色まで（黒い点は雪の上で鳥に見えた）
    ys, xs = np.nonzero((L.id >= 20) & (L.id < 30))
    if len(ys):
        near[ys.min():ys.max() + 1, xs.min():xs.max() + 1] = True
    L.rgb[near] = np.maximum(L.rgb[near], (112, 120, 132))
    pic.add(L)
    return pic.done()


def sheet(name):
    """シート name を描く。列 = 向き（正面が南・東・北・西）、行 = 夏・雪"""
    out = np.full((2 * CELL, 4 * CELL, 3), CLEAR, np.uint8)
    for snow in (0, 1):
        for turn in range(4):
            out[snow * CELL:(snow + 1) * CELL, turn * CELL:(turn + 1) * CELL] = net_picture(turn, bool(snow))
    save_rgb(R.sheet_path(name + ".png"), out)
