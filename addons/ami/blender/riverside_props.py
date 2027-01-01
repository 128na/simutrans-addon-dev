"""河川敷の移動式のサッカーゴールと、簡易テントとベンチ（どちらも 1×1 の建物）のシート（#2262）。場面は組まずに numpy で塗る。

- シートは列 = layout（向き 4 つ）、行 = 夏・雪。セルの大きさと菱形の位置は riverside_ground.py（#2251）と同じ
- 座標 (a, b) は升の中心が (0,0) で、単位は升。a = 正面の向き、b = 横。高さは px。layout ごとに riverside_ground の TURNS で回す
- 正面（ゴールの口、テントの前のベンチの側）は layout 0 = +x、1 = -y、2 = -x、3 = +y を向く
- 半透明（網・網の枠の棒・踏み跡・影）の決まりは riverside_ground と同じ（_pack）。網の目は 2x2 の最初の画素を通さない。
  テントは、影と不透明が同じ 2x2 に入る所を濃い半透明にして、影に穴をあけない（done の blend）
- 細い枠と柱は 2px。1/2 の表示で残る偶数の行・列を必ず通す
"""
import numpy as np

import riverside_ground as G

CELL, SS = G.CELL, 4
LIGHT = np.array((-0.50, 0.22, 0.84))           # 地面の座標での光の向き（画面の左上から）

# ---- ゴール（a, b は升、高さは px）
LINE_A, TOP_A, REAR_A = -0.10, -0.145, -0.285     # 口の面、上の奥行きの端、網の裾
HALF, BAR = 0.33, 21                            # 幅の半分、クロスバーの高さ
NET = (((192, 208, 192), 7, (224, 240, 224), 17), ((160, 176, 192), 5, (96, 112, 128), 12))     # 網の面と目（色・濃さ/32。夏, 雪）
FRAME = (((250, 251, 248), (176, 186, 190)), ((152, 162, 174), (84, 94, 108)))                  # 枠の明・暗（夏, 雪）。雪は地面に溶けない濃さ
WEAR = 21                                       # 口の前の土の濃さ（/32）

# ---- テント
ROOF_A = (-0.40, -0.05)                         # 屋根の奥行き
ROOFS = ((-0.43, -0.025), (0.025, 0.43))        # 2 張りの横の範囲
EAVE, RIDGE, VALANCE = 16, 23, 3
CLOTH = ((250, 250, 244), (222, 228, 236))
POLE = (((214, 220, 222), (128, 136, 142)), ((170, 178, 186), (96, 104, 116)))
BENCH = ((-0.37, -0.03), (0.03, 0.37))          # 前に並べる 2 脚の横の範囲
BENCH_A, BENCH_W, SEAT = 0.31, 0.065, 5
WOOD = (196, 158, 108)
SNOW = (246, 248, 253)
WORN_SNOW = (192, 192, 192)                    # 雪の上の踏み跡


def _fill(pts, size):
    """多角形の内側（size 四方の真偽）。Blender の Python に Pillow は無いので、行ごとに辺との交点の間を塗る。頂点は整数に切り捨て、縁を含む"""
    p = [(int(x), int(y)) for x, y in pts]
    on = np.zeros((size, size), bool)
    edges = list(zip(p, p[1:] + p[:1]))
    first, last = min(y for _, y in p), max(y for _, y in p)
    for y in range(first, last + 1):
        cross = []
        for (x0, y0), (x1, y1) in edges:
            if y0 == y1:
                if y == y0:
                    on[y, min(x0, x1):max(x0, x1) + 1] = True
            elif min(y0, y1) <= y <= max(y0, y1):
                x = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
                cross += [x] * (2 if y == max(y0, y1) and y < last else 1)      # 下の端は 2 回数え、次の辺と対にする
        cross.sort()
        for lo, hi in zip(cross[::2], cross[1::2]):
            on[y, int(np.floor(lo + 0.5)):int(np.ceil(hi - 0.5)) + 1] = True
    for i, (x, y) in enumerate(p):                                              # 上下の端の鋭い角は、隣の行の塗りの手前までつなぐ
        slopes = [(qx - x) / abs(qy - y) for qx, qy in (p[i - 1], p[(i + 1) % len(p)]) if qy != y]
        if y in (first, last) and len(slopes) == 2 and slopes[0] * slopes[1] > 0 and min(map(abs, slopes)) > 1:
            tip = x + min(slopes, key=abs) - np.sign(slopes[0])
            lo, hi = sorted((x, tip))
            on[y, int(np.floor(lo + 0.5)):int(np.ceil(hi - 0.5)) + 1] = True
    return on


class _Cell(G._Canvas):
    def __init__(self, layout, snow):
        super().__init__()
        self.layout, self.snow = layout, snow
        yy, xx = np.mgrid[0:CELL, 0:CELL] + 0.5
        u, v = (xx - G.CX) / 64, (yy - G.CY) / 32
        x, y = (u + v) / 2, (v - u) / 2
        (ax, bx), (ay, by) = G.TURNS[layout]
        self.a, self.b = ax * x + ay * y, bx * x + by * y       # 画素ごとの地面の座標
        self.inside = np.maximum(np.abs(x), np.abs(y))
        self.turn = np.array(G.TURNS[layout], float)

    def at(self, a, b, h=0):
        return G._screen(a, b, h, self.layout)

    def depth(self, a, b):
        return self.at(a, b)[1]

    def cover(self, pts):
        """(a, b, h) の多角形 → 画素ごとの覆う割合"""
        on = _fill([[c * SS for c in self.at(*p)] for p in pts], CELL * SS)
        return on.reshape(CELL, SS, CELL, SS).mean((1, 3))

    def face(self, pts, color, shade=True, grain=0.0):
        """不透明の面。明るさは面の向きと光で決める"""
        t = self.cover(pts)
        k = 1.0
        if shade:
            p = [np.append(self.turn @ np.array(q[:2], float), q[2] / 78) for q in pts[:3]]
            n = np.cross(p[1] - p[0], p[2] - p[0])
            n *= (np.sign(n[2]) if abs(n[2]) > 1e-9 else np.sign(n[0] + n[1])) / np.linalg.norm(n)   # 上か手前を向く
            k = 0.60 + 0.44 * max(n @ LIGHT, 0)
        tone = np.asarray(color, float) * np.array((k, k + (1 - k) * 0.03, k + (1 - k) * 0.20))      # 陰は少し青い
        if grain:
            tone = tone * (1 + grain * G._noise(9, 11, (CELL, CELL)))[..., None]
        self.lay(t, np.clip(tone, 0, 255))
        self.solid |= t > 0.5
        return t

    def box(self, a0, a1, b0, b1, h0, h1, color, top=None):
        """直方体の見える 3 面"""
        am = max((a0, a1), key=lambda a: self.depth(a, 0))
        bm = max((b0, b1), key=lambda b: self.depth(0, b))
        self.face([(am, b0, h0), (am, b1, h0), (am, b1, h1), (am, b0, h1)], color)
        self.face([(a0, bm, h0), (a1, bm, h0), (a1, bm, h1), (a0, bm, h1)], color)
        self.face([(a0, b0, h1), (a1, b0, h1), (a1, b1, h1), (a0, b1, h1)], top or color)

    def post(self, a, b, h0, h1, tone):
        """縦の 2px の柱。偶数の列から始める"""
        x, y = self.at(a, b)
        x = np.floor(x / 2) * 2
        h = np.arange(h0, h1 + 0.5, 0.5)
        for d in (0, 1):
            self.dot(np.full(h.shape, x + d), y - h, tone[d])

    def rod(self, p, q, tone, strength=None, snap=False):
        """斜めの 2px の棒。ゆるい線は縦に、急な線は横に 2px 重ねる"""
        (x0, y0), (x1, y1) = self.at(*p), self.at(*q)
        if snap:
            x0, x1 = (np.floor(v / 2) * 2 for v in (x0, x1))
        flat = abs(x1 - x0) >= abs(y1 - y0)
        if flat:
            lo, hi = sorted(((x0, y0), (x1, y1)))
            x = np.arange(np.floor(lo[0]), np.floor(hi[0]) + 2)
            y = np.floor(lo[1] + np.clip((x - lo[0]) / (hi[0] - lo[0]), 0, 1) * (hi[1] - lo[1]))
        else:
            lo, hi = sorted(((y0, x0), (y1, x1)))
            y = np.arange(np.floor(lo[0]), np.floor(hi[0]) + 1)
            x = np.floor(lo[1] + np.clip((y - lo[0]) / (hi[0] - lo[0]), 0, 1) * (hi[1] - lo[1]))
        for d in (1, 0):
            self.dot(x + (0 if flat else d), y + (d if flat else 0), tone[d], strength)
        return x, y

    def ground(self, shape, strength, color, seed, edge=0.55):
        """ふちがむらで消える地面の染み。shape は中心 1・縁 0"""
        size = (CELL, CELL)
        grain = 0.13 * G._noise(13, seed, size) + 0.09 * G._noise(4, seed + 1, size, 1.4)
        t = G._smooth(shape + grain, 0, edge) * (1 - G._smooth(self.inside, 0.42, 0.49))
        t = t * (1 + 0.10 * G._noise(5, seed + 2, size))
        self.lay(np.clip(t * strength / 32, 0, 0.9), color)

    def done(self, blend=False):
        """blend: 影と不透明が同じ 2x2 に入る所を濃い半透明にして、物のまわりの影に穴をあけない"""
        if blend:
            near = (G._blocks((self.alpha > 0.22) & ~self.solid) & G._blocks(self.solid).any(-1)[..., None]).any(-1)
            self.solid &= ~near.repeat(2, 0).repeat(2, 1)
        return G._pack(self.rgb, self.alpha, self.solid)


# ---------------------------------------------------------------- ゴール
def _net(c, pts):
    """網の 1 面。バックネットと同じく、面は 2x2 の単位、目は区画の最初の画素を通らない"""
    face, t0, knot_color, t1 = NET[c.snow]
    on = (G._blocks(c.cover(pts)).mean(-1) > 0.4).repeat(2, 0).repeat(2, 1)
    yy, xx = np.mgrid[0:CELL, 0:CELL]
    knot = ((xx + yy) % 4 == 1) | ((xx - yy) % 4 == 1)
    c.lay((on & ~knot) * t0 / 32, face)
    c.lay((on & knot) * t1 / 32, knot_color)


def _goal(layout, snow):
    c = _Cell(layout, snow)
    tone = FRAME[snow]
    # 口の前のすり減った土と、網の下の薄い影
    c.ground(1 - np.hypot((c.a - 0.05) / 0.27, c.b / 0.37), WEAR * (0.6 if snow else 1), WORN_SNOW if snow else G.TREAD, 40)
    under = np.minimum((c.a - REAR_A) / 0.05, (LINE_A + 0.05 - c.a) / 0.05)
    under = np.clip(np.minimum(under, (HALF + 0.02 - np.abs(c.b)) / 0.05), 0, 1)
    c.lay(under * 6 / 32, (64, 80, 96) if snow else (32, 48, 32))

    sides = sorted((-HALF, HALF), key=lambda b: c.depth(0, b))
    front = c.depth(1, 0) > c.depth(0, 0)                       # 口が手前を向くか

    top = LINE_A if front else TOP_A                            # 口が手前なら上の奥行きを省く（クロスバーの上に網と棒の端が突き出る）

    def side(b):
        _net(c, [(LINE_A, b, 0), (LINE_A, b, BAR), (top, b, BAR), (REAR_A, b, 0)])
        c.rod((LINE_A, b, 0), (REAR_A, b, 0), tone[::-1], 0.80)
        c.rod((top, b, BAR), (REAR_A, b, 0), tone, 0.80)
        if not front:
            c.rod((LINE_A, b, BAR), (TOP_A, b, BAR), tone, 0.94)

    def back():
        _net(c, [(top, -HALF, BAR), (top, HALF, BAR), (REAR_A, HALF, 0), (REAR_A, -HALF, 0)])
        c.rod((REAR_A, -HALF, 0), (REAR_A, HALF, 0), tone[::-1], 0.80)

    def mouth():
        for b in sides:
            c.post(LINE_A, b, 0, BAR, tone)
        x, y = c.rod((LINE_A, -HALF, BAR), (LINE_A, HALF, BAR), (tone[0], np.add(tone[0], tone[1]) / 2), snap=True)    # 明暗の差を縮め、1/2 で破線にしない
        if snow:
            for d in (1, 2):                                    # 雪も 2px（1/2 で破線にしない）
                c.dot(x, y - d, SNOW)

    side(sides[0])
    back()
    side(sides[1])
    mouth()                                                     # 口が奥でも枠は最後に描く（網の下にすると、枠が網の色に沈む）
    return c.done()


# ---------------------------------------------------------------- テントとベンチ
def _bench(c, a, b0, b1):
    w = BENCH_W / 2
    dark = (92, 88, 84)
    for b in sorted((b0 + 0.04, b1 - 0.04), key=lambda v: c.depth(0, v)):
        c.box(a - w * 0.7, a + w * 0.7, b - 0.012, b + 0.012, 0, SEAT - 1, dark)
    c.box(a - w, a + w, b0, b1, SEAT - 2, SEAT, WOOD)
    if c.snow:
        c.box(a - w, a + w, b0 + 0.005, b1 - 0.005, SEAT, SEAT + 1.5, SNOW)


def _canopy(c, b0, b1):
    """1 張り: 奥の脚 → 屋根 → 手前の脚 は呼ぶ側で並べる。ここは屋根と垂れ"""
    a0, a1 = ROOF_A
    mid = (a0 + a1) / 2
    cloth = CLOTH[c.snow]
    near_a = max(ROOF_A, key=lambda a: c.depth(a, 0))
    far_a = a0 + a1 - near_a
    near_b = max((b0, b1), key=lambda b: c.depth(0, b))
    low = EAVE - VALANCE

    def line(p, q, col, t, wide=False):
        d = (0, 0.012, 0) if wide else (0, 0, -1)
        c.lay(c.cover([p, q, np.add(q, d), np.add(p, d)]) * t * c.solid, col)

    c.face([(far_a, b0, EAVE), (far_a, b1, EAVE), (mid, b1, RIDGE), (mid, b0, RIDGE)], SNOW if c.snow else cloth)
    c.face([(a0, near_b, low), (a1, near_b, low), (a1, near_b, EAVE), (mid, near_b, RIDGE), (a0, near_b, EAVE)], cloth)
    c.face([(near_a, b0, EAVE), (near_a, b1, EAVE), (mid, b1, RIDGE), (mid, b0, RIDGE)], cloth)
    for f in (1 / 3, 2 / 3):                                    # 布の継ぎ目
        b = b0 + (b1 - b0) * f
        line((near_a, b, EAVE), (mid, b, RIDGE), (120, 132, 150), 0.16, wide=True)
    if c.snow:                                                  # 屋根の雪。軒の近くで布が少し出る
        n = 14
        wave = 0.14 + 0.07 * np.sin(np.arange(n + 1) * 1.9 + b0 * 9) + 0.04 * np.sin(np.arange(n + 1) * 4.1)
        edge = [(near_a + (mid - near_a) * w, b0 + (b1 - b0) * i / n, EAVE + (RIDGE - EAVE) * w + 1) for i, w in enumerate(wave)]
        c.face([(mid, b1, RIDGE + 1.5), (mid, b0, RIDGE + 1.5)] + edge, SNOW, shade=False)
    c.face([(near_a, b0, low), (near_a, b1, low), (near_a, b1, EAVE), (near_a, b0, EAVE)], cloth)
    # 軒の折り目（垂れの上の影）と、棟の明るい線
    line((near_a, b0, EAVE), (near_a, b1, EAVE), (120, 132, 150), 0.45)
    line((a0, near_b, EAVE), (a1, near_b, EAVE), (120, 132, 150), 0.35)
    line((mid, b0, RIDGE + 1), (mid, b1, RIDGE + 1), (255, 255, 252), 0.6)


def _tent(layout, snow):
    c = _Cell(layout, snow)
    a0, a1 = ROOF_A
    mid = (a0 + a1) / 2
    # 踏まれた地面（テントの下からベンチの前まで）と、屋根・ベンチの影
    c.ground(1 - np.hypot((c.a - 0.03) / 0.50, c.b / 0.50), 12 * (0.8 if snow else 1), WORN_SNOW if snow else G.TREAD, 50)
    shadow = (64, 80, 112) if snow else (32, 48, 32)
    sx, sy = 0.06, -0.02                                        # 影のずれ（地面の座標。光の反対）
    da, db = np.linalg.inv(c.turn) @ (sx, sy)

    def shade(al, ah, bl, bh, t, soft):
        d = np.minimum(np.minimum(c.a - al - da, ah + da - c.a), np.minimum(c.b - bl - db, bh + db - c.b))
        c.lay(G._smooth(d, -soft, soft) * t / 32 * (c.inside < 0.49), shadow)

    shade(a0, a1, ROOFS[0][0], ROOFS[1][1], 13, 0.03)
    shade(BENCH_A - 0.04, BENCH_A + 0.04, BENCH[0][0], BENCH[1][1], 9, 0.02)

    def tents():
        pole = POLE[snow]
        for b0, b1 in sorted(ROOFS, key=lambda r: c.depth(0, sum(r))):
            legs = sorted(((a, b) for a in (a0 + 0.012, a1 - 0.012) for b in (b0 + 0.012, b1 - 0.012)), key=lambda p: c.depth(*p))
            for a, b in legs[:3]:
                c.post(a, b, 0, EAVE - 1, pole)
            _bench(c, mid, b0 + 0.06, b1 - 0.06)
            c.post(*legs[3], 0, EAVE - 1, pole)
            _canopy(c, b0, b1)

    def benches():
        for b0, b1 in sorted(BENCH, key=lambda r: c.depth(0, sum(r))):
            _bench(c, BENCH_A, b0, b1)

    for part in ((tents, benches) if c.depth(1, 0) > c.depth(0, 0) else (benches, tents)):
        part()
    return c.done(blend=True)


# ---------------------------------------------------------------- 書き出し
def _sheet(name, draw):
    out = np.zeros((2 * CELL, 4 * CELL, 4), np.uint8)
    for layout in range(4):
        for snow in (0, 1):
            out[snow * CELL:(snow + 1) * CELL, layout * CELL:(layout + 1) * CELL] = draw(layout, snow)
    G._save(name, out)


def sheet_goal(name):
    """サッカーゴールのシート src/<name>.png"""
    _sheet(name, _goal)


def sheet_tent(name):
    """簡易テントとベンチのシート src/<name>.png"""
    _sheet(name, _tent)
