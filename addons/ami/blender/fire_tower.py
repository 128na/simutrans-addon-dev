"""火の見やぐら（#2265。catalog.FIRE_TOWER_BUILDINGS）のシートを描く。1×1 の名所の建物で、steel は鉄骨、wood は木造の低い物。

鉄骨と手すりは 1〜2px の線なので、送電の鉄塔（power.py）と同じ投影で、世界の座標の線分を画素へ直に落とす。Blender の立体は使わない。
面は画素ごとに世界の点へ戻して塗り、4×4 の細かい点で平均する。縁は半分以上かかる画素だけを不透明にする。
座標: タイル 1 辺 = 10、x = 東、y = 北、z = 上。正面は -y で、列ごとに 90 度ずつ回す（南・東・北・西）。日なたは西・南の面、陰は東の面。
シートは 256px のマス。列 = 向き 4 つ、行 = 夏・雪。足元は地面を透かし、小さな基礎石だけを置く。
"""
import numpy as np
import power as K
import sheetlib as R
from sheetlib.cells import save_rgb

CELL, SY, SZ, CLEAR, project = K.CELL, K.SY, K.SZ, K.CLEAR, K.project
SUB = 4

# ---- 色（8 の倍数にそろえて書き出す）
STEEL = K.STEEL                                                # 日なた・中・陰（66kV の鉄塔と同じ亜鉛めっきの灰色）
BACK = (112, 120, 120)                                         # 奥の脚・奥の手すり
GRATE = (88, 96, 96)                                           # 張り出しの床（網目の鉄板）
ON_SNOW = 0.80                                                 # 雪の絵の鉄骨の明るさ（雪の地面に溶けないように落とす）
BRACE = (136, 144, 144), (96, 104, 104)                       # 斜材（南の面・東の面）
TIN = {"w": (120, 136, 152), "s": (96, 112, 128), "n": (88, 104, 120), "e": (64, 72, 88)}        # 鉄板の屋根
TILE = {"w": (120, 128, 136), "s": (96, 104, 112), "n": (88, 96, 104), "e": (64, 72, 80)}        # 瓦
SNOW = {"w": (240, 248, 248), "s": (224, 232, 240), "n": (216, 224, 232), "e": (184, 192, 208)}
SNOW_TOP = (232, 240, 248)
BOARD = {"s": (70, 61, 56), "w": (70, 61, 56), "e": (46, 41, 41), "n": (46, 41, 41)}             # 黒い板張り
TIMBER = (144, 112, 80), (104, 80, 56), (64, 48, 40)           # 柱・手すり・はしご
STONE = (176, 176, 168), (120, 120, 120)
BELL = (224, 152, 96), (176, 96, 56), (112, 56, 40), (56, 32, 32)      # 照り・赤銅・陰・縁
NORMAL = {"s": (0, -1), "e": (1, 0), "n": (0, 1), "w": (-1, 0)}


class Canvas:
    def __init__(self, turn, snow):
        self.snow = snow
        self.rgb = np.full((CELL, CELL, 3), CLEAR, float)
        self.z = np.full((CELL, CELL), -1e9)
        self.turn = turn

    def w(self, p):
        """形の座標 → 世界（正面を turn × 90 度回す）"""
        x, y, z = p
        for _ in range(self.turn):
            x, y = -y, x
        return np.array([x, y, z], float)

    def side(self, s):
        """形の面の名前 → 回した後に向く方角"""
        return "senw"[("senw".index(s) + self.turn) % 4]

    def put(self, x, y, d, c):
        if c is not None and d >= self.z[y, x]:
            self.z[y, x], self.rgb[y, x] = d, c

    def line(self, a, b, cols, bias=0.0):
        """power.py と同じ。cols は左から右（ゆるい線は上から下）の色"""
        a, b = self.w(a), self.w(b)
        pa, pb = project(a), project(b)
        flat = abs(pb[0] - pa[0]) >= abs(pb[1] - pa[1])
        i = 0 if flat else 1
        if pa[i] > pb[i]:
            a, b, pa, pb = b, a, pb, pa
        for u in range(int(np.floor(pa[i])), int(np.floor(pb[i])) + 1):
            t = 0.5 if pb[i] - pa[i] < 1e-6 else np.clip((u + 0.5 - pa[i]) / (pb[i] - pa[i]), 0, 1)
            x, y, d = project(a + (b - a) * t)
            for n, c in enumerate(cols):
                k = n - (len(cols) - 1) / 2
                self.put(*((u, int(np.floor(y + k))) if flat else (int(np.floor(x + k)), u)), d + bias, c)

    def face(self, pts, colour, bias=0.0):
        """平らな面。colour は色か、世界でなく形の座標の点 (N,3) → 色 (N,3) の関数"""
        q = np.array([project(self.w(p)) for p in pts])
        loc = np.array(pts, float)
        x0, y0 = np.floor(q[:, :2].min(0)).astype(int)
        x1, y1 = np.ceil(q[:, :2].max(0)).astype(int)
        g = (np.arange(SUB) + 0.5) / SUB
        X, Y, GX, GY = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1), g, g, indexing="ij")
        P = np.stack([X + GX, Y + GY], -1)
        m = np.array([q[1, :2] - q[0, :2], q[2, :2] - q[0, :2]])
        if abs(np.linalg.det(m)) < 1e-6:
            return
        st = (P - q[0, :2]) @ np.linalg.inv(m)
        inside = np.ones(P.shape[:-1], bool)
        sign = np.sign(sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(q, np.roll(q, -1, 0))))
        for a, b in zip(q, np.roll(q, -1, 0)):
            inside &= sign * ((b[0] - a[0]) * (P[..., 1] - a[1]) - (b[1] - a[1]) * (P[..., 0] - a[0])) >= 0
        L = loc[0] + st[..., :1] * (loc[1] - loc[0]) + st[..., 1:] * (loc[2] - loc[0])
        D = q[0, 2] + st[..., 0] * (q[1, 2] - q[0, 2]) + st[..., 1] * (q[2, 2] - q[0, 2])
        C = colour(L.reshape(-1, 3)).reshape(L.shape) if callable(colour) else np.broadcast_to(np.array(colour, float), L.shape)
        n = inside.sum((2, 3))
        for i, j in zip(*np.nonzero(n * 2 >= SUB * SUB)):
            k = inside[i, j]
            self.put(x0 + i, y0 + j, D[i, j][k].mean() + bias, C[i, j][k].mean(0))

    def stamp(self, p, rows, bias=0.0):
        """決め打ちの小さな絵。p は上の辺の中央"""
        x, y, d = project(self.w(p))
        x, y = int(np.floor(x)) - len(rows[0]) // 2, int(np.floor(y))
        for j, r in enumerate(rows):
            for i, c in enumerate(r):
                self.put(x + i, y + j, d + bias, c)

    def done(self):
        out = self.rgb.copy()
        solid = self.z > -1e8
        out[solid] = np.clip(np.round(out[solid] / 8) * 8, 0, 248)
        return out.astype(np.uint8)


def scale(c, k):
    return tuple(v * k for v in c)


def square(r, z):
    return [(-r, -r, z), (r, -r, z), (r, r, z), (-r, r, z)]


SIDES = {"s": (0, 1), "e": (1, 2), "n": (2, 3), "w": (3, 0)}


def bell(cv, p, bias):
    """半鐘。上の金具から下の縁まで、左上の照りと下の縁の暗い線で鐘の形に見せる。p は上の端"""
    h, m, s, k = BELL
    o = None
    cv.stamp(p, [[o, o, k, o, o], [o, h, m, s, o], [o, h, m, s, o], [o, h, m, s, o], [h, m, m, s, k], [k, k, k, k, k]], bias)


def pyramid(cv, r, z0, z1, cols, snow, rib, rim):
    """方形の屋根: 4 つの面・流れの筋・隅の棟・軒の線"""
    base, top = square(r, z0), (0, 0, z1)
    for s, (i, j) in SIDES.items():
        f = cv.side(s)
        col = np.array((SNOW if snow else cols)[f], float)
        along = 0 if s in "sn" else 1

        def shade(p, col=col, along=along):
            t = np.abs((p[:, along] / rib) % 1 - 0.5) * 2              # 1 = 筋の上
            k = np.where(t > 0.55, 1.20, 0.88) if not snow else np.where(t > 0.6, 1.02, 0.97)
            k = k * (0.94 + 0.12 * (p[:, 2] - z0) / (z1 - z0))         # 上ほど明るい
            return col * k[:, None]
        cv.face([base[i], base[j], top], shade)
    for p in base:
        x, y, _ = cv.w(p)
        if x < 0 and y > 0:                                            # いちばん奥の棟は見えない
            continue
        hip = SNOW["w"] if snow else scale(cols["w"], 1.22 if x < 0 or y < 0 else 1.0)
        cv.line(p, top, (hip,), 0.25)
    for s, (i, j) in SIDES.items():
        if cv.side(s) in "se":
            a, b = np.array(base[i]), np.array(base[j])
            lit = cv.side(s) == "s"
            cv.line(a, b, ((SNOW_TOP if lit else SNOW["e"]) if snow else scale(cols["w"], 1.1 if lit else 0.8), rim[0 if lit else 1]), 0.3)


def ring(r, z, n=8, off=0.5):
    a = (np.arange(n) + off) * 2 * np.pi / n
    return [(r * np.cos(t), r * np.sin(t), z) for t in a]


def cone(cv, r, z0, z1, cols, snow, rim, flat=0.4):
    """八角の屋根。面の色は、向きの近い 2 つの方角の色を混ぜる。
    軒の輪は画面で縦に flat 倍へつぶす（投影のままだと手前の軒が丸く垂れ、雪の日に上向きの椀に見える）"""
    def squash(p):
        x, y, _ = cv.w(p)
        return (p[0], p[1], p[2] + (x - y) * SY * (1 - flat) / SZ)
    base, top = [squash(p) for p in ring(r, z0, off=0)], (0, 0, z1)
    for i in range(8):
        a, b = base[i - 1], base[i]
        x, y, _ = cv.w((np.array(a) + np.array(b)) / 2)
        mix = {"e": max(x, 0) ** 2, "w": min(x, 0) ** 2, "n": max(y, 0) ** 2, "s": min(y, 0) ** 2}
        t = SNOW if snow else cols
        col = sum(np.array(t[k], float) * v for k, v in mix.items()) / sum(mix.values())
        cv.face([a, b, top], lambda p, col=col: col * (0.92 + 0.16 * (p[:, 2:] - z0) / (z1 - z0)))
        if near(cv, a, b):
            lit = x + y < 0.1
            cv.line(a, b, ((SNOW_TOP if lit else SNOW["e"]) if snow else scale(cols["w"] if lit else cols["s"], 1.15), rim), 0.3)
            if x - y > 0.5:
                cv.line(a, top, ((SNOW["n"] if lit else SNOW["e"]) if snow else scale(cols["w"], 1.1 if lit else 0.85),), 0.2)


def near(cv, a, b):
    x, y, _ = cv.w((np.array(a) + np.array(b)) / 2)
    return x - y > -0.05


def steel(cv):
    """(鉄骨, 斜材, 奥) の色。雪の絵は暗くする"""
    k = ON_SNOW if cv.snow else 1.0
    return tuple(scale(c, k) for c in STEEL), tuple(scale(c, k) for c in BRACE), scale(BACK, k)


def gallery(cv, r, z, h, snow):
    """鉄の張り出し: 八角の床・縁・手すり"""
    metal, _, dim = steel(cv)
    deck = ring(r, z)
    cv.face(deck, SNOW_TOP if snow else GRATE, -0.1)
    rail = ring(r, z + h)
    for i in range(8):
        a, b, ra, rb = deck[i - 1], deck[i], rail[i - 1], rail[i]
        front = near(cv, a, b)
        mx = sum(cv.w(a)[:2]) + sum(cv.w(b)[:2])
        lit = mx < 0.1
        if front:
            cv.line(a, b, (SNOW_TOP if snow else metal[0] if lit else metal[1], metal[2]), 0.15)
        cv.line(ra, rb, ((metal[0] if lit else metal[1]) if front else dim,), 0.2)
        cv.line(b, rb, (metal[1] if front else dim,), 0.1)


def landing(cv, r, z, h):
    """中の張り出し: 床は網目なので塗らず、暗い縁と手すりの細い線だけにして向こうを見せる"""
    metal = steel(cv)[0]
    deck, rail = ring(r, z), ring(r, z + h)
    for i in range(8):
        if not near(cv, deck[i - 1], deck[i]):                         # 奥の縁は省く（脚・はしごと重なって塊に見える）
            continue
        cv.line(deck[i - 1], deck[i], (metal[1], metal[2]), 0.15)
        cv.line(rail[i - 1], rail[i], (metal[1],), 0.2)
        for k in (i - 1, i):
            cv.line(deck[k], rail[k], (metal[2],), 0.1)


def ladder(cv, p, q, half, rail, rung, step, bias):
    """はしご。p → q、横は x の向き。段は画面で step px ごと（間は抜く）"""
    p, q = np.array(p, float), np.array(q, float)
    o = np.array([half, 0, 0])
    n = max(1, int(round(abs(project(cv.w(q))[1] - project(cv.w(p))[1]) / step)))
    for i in range(n):
        m = p + (q - p) * (i + 0.5) / n
        cv.line(m - o, m + o, (rung,), bias)
    cv.line(p - o, q - o, (rail[0],), bias + 0.02)
    cv.line(p + o, q + o, (rail[1],), bias + 0.02)


def steel_tower(turn, snow):
    """鉄骨。脚は下が開き、中の張り出しから上はほぼ真っすぐ"""
    cv = Canvas(turn, snow)
    metal, brace, dim = steel(cv)
    M, TOP, H = 3.05, 5.15, 0.36                                       # 中の張り出し・見張り台の床・手すりの高さ
    CROWN = 6.95                                                       # 見張り台の柱の頭（屋根の軒）の高さ
    zs = (0.0, 1.68, M, 4.10, TOP)
    half = lambda z: np.interp(z, (0, M, TOP), (1.22, 0.56, 0.38))
    for k in range(4):                                                 # 脚と基礎石
        c = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)][k])
        x, y, _ = cv.w((*c, 0))
        back = x < 0 and y > 0
        cols = (dim,) if back else (metal[0], metal[2]) if x * y < 0 else (metal[0], metal[1]) if x < 0 else (metal[1], metal[2])
        for a, b in ((0, M), (M, TOP)):
            cv.line((*c * half(a), a), (*c * half(b), b), cols, -0.3 if back else 0.1)
        cv.stamp((*c * half(0), 0.06), [[STONE[0]] * 4, [STONE[1]] * 4], 0.05)
    for s, (i, j) in SIDES.items():                                    # 横材と斜材
        f = cv.side(s)
        for a, b in zip(zs, zs[1:]):
            A, B = square(half(a), a), square(half(b), b)
            if f in "se":
                c = brace["se".index(f)]
                if s != "s" and a < M:                                 # はしごの面と、上の細い所は斜材を抜く（重なると塊に見える）
                    cv.line(A[i], B[j], (c,), -0.05)
                    cv.line(A[j], B[i], (c,), -0.05)
                cv.line(B[i], B[j], (metal[0] if f == "s" else metal[1],), 0.0)
            elif b == zs[1]:
                cv.line(B[i], B[j], (dim,), -0.3)
    f = cv.side("s")
    for a, b in ((0.0, M), (M, TOP)):
        ladder(cv, (0, -half(a) - 0.06, a), (0, -half(b) - 0.06, b), 0.2, *(((metal[0], metal[1]), metal[1]) if f == "s" else ((metal[1], metal[1]), metal[2]) if f == "e" else ((dim, dim), dim)), 3, 0.12 if f in "se" else -0.1)
    landing(cv, 0.96, M, H)
    gallery(cv, 0.90, TOP, H, snow)
    for p, q in zip(ring(0.84, TOP, 4, 0), ring(0.84, CROWN, 4, 0)):   # 見張り台の柱。面の中央に立て、正面の鐘を隠さない
        x, y, _ = cv.w(p)
        cv.line(p, q, (metal[0] if x + y < 0 else metal[1],) if x - y > 0 else (dim,), 0.05)
    cv.line((0, 0, 6.12), (0, 0, CROWN), (metal[2],), 0.1)               # 半鐘の吊り金具
    bell(cv, (0, 0, 6.12), 0.3)
    cone(cv, 1.34, CROWN, 7.76, TIN, snow, (56, 64, 72))
    cv.line((0, 0, 7.74), (0, 0, 8.05), (metal[0],), 0.5)
    return cv.done()


def wood_tower(turn, snow):
    """木造。黒い板張りの先細りの胴に、開いた見張り台と瓦の方形屋根"""
    cv = Canvas(turn, snow)
    Z1, B0, B1 = 3.55, 1.32, 0.72
    half = lambda z: B0 + (B1 - B0) * z / Z1
    n = 6
    rng = np.random.default_rng(2265)
    for s, (i, j) in SIDES.items():
        f = cv.side(s)
        if f not in "se":
            continue
        along = 0 if s in "sn" else 1
        tone = rng.uniform(0.88, 1.14, n)
        col = np.array(BOARD[f], float)

        def boards(p, col=col, tone=tone, along=along):
            z = p[:, 2]
            u = (p[:, along] / half(z) + 1) / 2 * n
            k = tone[np.clip(u.astype(int), 0, n - 1)]
            k = np.where(u % 1 < 0.30, k * 1.42, k)                    # 目板（明るい縦の筋）
            k = k * np.interp(z, (0, 0.5, 2.6, 3.15, Z1), (1.10, 1.0, 1.0, 0.80, 0.55))      # 裾は退色、床の下は影
            return col * k[:, None]
        A, B = square(B0, 0), square(B1, Z1)
        cv.face([A[i], A[j], B[j], B[i]], boards)
        t = TIMBER[1] if f == "s" else TIMBER[2]
        for z in (1.2, 2.4):                                          # 胴の貫
            q = square(half(z) + 0.02, z)
            cv.line(q[i], q[j], (t,), 0.1)
        q = square(B0 + 0.06, 0.05)
        cv.line(q[i], q[j], STONE if f == "s" else (STONE[1], (88, 88, 88)), 0.15)
    for c in ((-1, -1), (1, -1), (1, 1), (-1, 1)):                     # 隅の柱
        x, y, _ = cv.w((*c, 0))
        if not (x < 0 and y > 0):
            cv.line((c[0] * B0, c[1] * B0, 0.12), (c[0] * B1, c[1] * B1, Z1), (TIMBER[1],) if x < 0 or y < 0 else (TIMBER[2],), 0.15)
    if cv.side("s") in "se":                                           # 正面: はしご
        lit = cv.side("s") == "s"
        ladder(cv, (0, -B0 - 0.10, 0.1), (0, -B1 - 0.10, Z1), 0.24, TIMBER[:1] * 2 if lit else TIMBER[1:2] * 2, TIMBER[0] if lit else TIMBER[1], 3, 0.25)
    R, H = 0.98, 0.36                                                  # 見張り台の床と手すり
    deck, rail = square(R, Z1), square(R, Z1 + H)
    cv.face(deck, SNOW["s"] if snow else (72, 56, 48), 0.0)
    for s, (i, j) in SIDES.items():
        f = cv.side(s)
        front = f in "se"
        t = {"s": TIMBER[0], "e": TIMBER[1]}.get(f, TIMBER[2])
        if front:
            cv.line(deck[i], deck[j], (SNOW_TOP if snow else t, TIMBER[2]), 0.2)
        cv.line(rail[i], rail[j], (t,), 0.25)
        for k in (1, 2):
            a, b = (np.array(v[i]) + (np.array(v[j]) - np.array(v[i])) * k / 3 for v in (deck, rail))
            cv.line(a, b, (t,), 0.2)
    ZE, P = 5.06, 0.80
    for c in ((-1, -1), (1, -1), (1, 1), (-1, 1)):                     # 見張り台の柱
        x, y, _ = cv.w((*c, 0))
        back = x < 0 and y > 0
        cv.line((c[0] * P, c[1] * P, Z1), (c[0] * P, c[1] * P, ZE + 0.1), (TIMBER[2],) if back else (TIMBER[0], TIMBER[2]), -0.1 if back else 0.1)
        if not back:
            cv.line((c[0] * R, c[1] * R, Z1), (c[0] * R, c[1] * R, Z1 + H), (TIMBER[0] if y < 0 else TIMBER[1],), 0.3)
    bell(cv, (0, -0.68 if cv.side("s") in "se" else 0.68, 4.58), 0.2)      # いつも見える側の口に下げる（裏の口だと屋根に隠れる）
    pyramid(cv, 1.22, ZE, 5.88, TILE, snow, 0.40, ((72, 64, 56), (48, 40, 40)))
    cap = SNOW_TOP if snow else (144, 152, 160)
    cv.stamp((0, 0, 6.04), [[None, cap, None], [cap, cap, (80, 88, 96)], [cap, (112, 120, 128), (80, 88, 96)]], 0.8)
    return cv.done()


KINDS = {"steel": steel_tower, "wood": wood_tower}


def sheet(name, kind):
    """シート name を描く。列 = 向き（正面が南・東・北・西）、行 = 夏・雪"""
    out = np.full((2 * CELL, 4 * CELL, 3), CLEAR, np.uint8)
    for snow in (0, 1):
        for turn in range(4):
            out[snow * CELL:(snow + 1) * CELL, turn * CELL:(turn + 1) * CELL] = KINDS[kind](turn, bool(snow))
    save_rgb(R.sheet_path(name + ".png"), out)
    print(f"[sheet] {name}")
