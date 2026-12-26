"""ガードレールと落石よけの、柵の線（位置・外向き・支柱）を決める（#1530）。Blender にも Pillow にも頼らない。

座標は sheetlib と同じ（タイルの 1 辺 10、中心が原点、+x = 東 = 画面の右下、+y = 北 = 画面の右上）。
柵は経路から U の位置に立つ（道路の壁 ami_wall_road_* の厚みの中）。斜めは 1/√2 倍で、タイルの辺で直線の柵と同じ点を通る。
"""
import math

HALF = 5.0
U = 4.70            # 経路から柵の中心まで（道路の壁は 4.55〜4.95）
PITCH = 2.5         # 支柱の間隔。タイルの辺から半分の所に始まり、辺の上には立てない
PAD = 0.12          # つながる端で、タイルの外へ延ばす量（切り口が縦線に見えないように。道路の壁は 0.15）
END = 0.9           # 端の絵で、閉じた辺から柵の端までの距離
ELL_R = 1.6         # L 字の外側の角の丸み
H = 16 / (256 / (20 * math.sqrt(2)) * math.sin(math.radians(60)))   # 高さ 1 段

SLOPES = {"up12": lambda x, y: H * (y + 5) / 10, "up9": lambda x, y: H * (5 - x) / 10,
          "up3": lambda x, y: H * (5 - y) / 10, "up6": lambda x, y: H * (x + 5) / 10}
# セル（行, 列）→ 名前。道路のシートと同じ位置。L 字だけは列 10〜13（道路のシートでは円弧と同じ位置にあり、ここでは 1 枚に両方を持つ）
CELLS = {(0, 2): "ns", (0, 3): "ew", (0, 5): "s", (0, 6): "w", (0, 7): "n", (0, 8): "e",
         (1, 0): "up12", (1, 1): "up9", (1, 2): "up3", (1, 3): "up6",
         (2, 0): "diag_sw", (2, 1): "diag_nw", (2, 2): "diag_ne", (2, 3): "diag_se",
         (2, 5): "arc_sw", (2, 6): "arc_nw", (2, 7): "arc_ne", (2, 8): "arc_se",
         (2, 10): "ell_sw", (2, 11): "ell_nw", (2, 12): "ell_ne", (2, 13): "ell_se"}
AXIS = (1.0, -0.98)     # 手前の向き（画面の真下に近い。真横の柵は右が手前）
VEC = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}
LOW = "sw"              # 反射材: この辺の側から数えて 1 本目に付ける（隣のマスとちょうど 1 本おきになる）


def is_near(n):
    return n[0] * AXIS[0] + n[1] * AXIS[1] > 0


class Line:
    """1 本の柵。pts = [(x, y)]、nrm = 外向き（道路から離れる向き）、posts = [(x, y, 外向き, 反射材を付けるか)]、
    near = 手前の版の柵か（版の分け方は道路の壁と同じで、曲がりも 1 本を分けない）、ends = 始点・終点が柵の端か"""

    def __init__(self, pts, nrm, near, n_posts, ends=(False, False), flags=None, inset=(None, None)):
        self.pts, self.nrm, self.near, self.ends, self.pad = pts, nrm, near, ends, PAD
        acc = [0.0]
        for a, b in zip(pts, pts[1:]):
            acc.append(acc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        self.acc, self.length = acc, acc[-1]
        a = inset[0] if inset[0] is not None else self.length / n_posts / 2
        b = inset[1] if inset[1] is not None else self.length / n_posts / 2
        step = (self.length - a - b) / (n_posts - 1) if n_posts > 1 else 0
        flags = flags or [k % 2 == 0 for k in range(n_posts)]
        self.posts = [(*self.at(a + step * k), flags[k]) for k in range(n_posts)]

    def at(self, s):
        for i in range(len(self.pts) - 1):
            if s <= self.acc[i + 1] or i == len(self.pts) - 2:
                t = (s - self.acc[i]) / max(1e-9, self.acc[i + 1] - self.acc[i])
                p = tuple(a + (b - a) * t for a, b in zip(self.pts[i], self.pts[i + 1]))
                n = tuple(a + (b - a) * t for a, b in zip(self.nrm[i], self.nrm[i + 1]))
                m = math.hypot(*n)
                return p[0], p[1], (n[0] / m, n[1] / m)

    def padded(self):
        """つながる端を pad だけ延ばした (pts, nrm)"""
        p, n = list(self.pts), list(self.nrm)
        for at_end in (0, 1):
            if self.ends[at_end]:
                continue
            i, j = (0, 1) if not at_end else (-1, -2)
            d = (p[i][0] - p[j][0], p[i][1] - p[j][1])
            m = math.hypot(*d)
            q = (p[i][0] + d[0] / m * self.pad, p[i][1] + d[1] / m * self.pad)
            if at_end:
                p.append(q), n.append(n[-1])
            else:
                p.insert(0, q), n.insert(0, n[0])
        return p, n

    def runs(self):
        """奥の絵と手前の絵に分けた区間 [(手前か, pts, nrm)]。境の点は両方に入れて切れ目を作らない"""
        p, n = self.padded()
        out, cur = [], None
        for i in range(len(p) - 1):
            mid = (n[i][0] + n[i + 1][0], n[i][1] + n[i + 1][1])
            f = is_near(mid)
            if cur is None or cur[0] != f:
                cur = [f, [p[i]], [n[i]]]
                out.append(cur)
            cur[1].append(p[i + 1]), cur[2].append(n[i + 1])
        return out


def _straight(side, closed=None):
    """辺 side に沿う直線。closed は行き止まりの閉じた辺（端の絵）"""
    n = VEC[side]
    d = (abs(n[1]), abs(n[0]))      # 南西から北東へ
    t0, t1 = -HALF, HALF
    ends = (False, False)
    inset = (None, None)
    if closed:
        if closed in LOW:
            t0, ends, inset = -HALF + END, (True, False), (0.12, PITCH / 2)
        else:
            t1, ends, inset = HALF - END, (False, True), (PITCH / 2, 0.12)
    pts = [(n[0] * U + d[0] * t, n[1] * U + d[1] * t) for t in (t0, t1)]
    return Line(pts, [n, n], side in "se", 4, ends, None, inset)


def _diag(pair):
    """斜め: 2 辺の中点を結ぶ経路の両側。長さがタイルの対角線の柵と、角をかすめる短い柵の 2 本"""
    a, b = VEC[pair[0]], VEC[pair[1]]
    out = []
    m = ((a[0] + b[0]) * HALF / 2, (a[1] + b[1]) * HALF / 2)
    r = math.sqrt(0.5)
    o = ((a[0] + b[0]) * r, (a[1] + b[1]) * r)          # 角の側へ
    u = (abs(o[1]), -o[0] * o[1] / abs(o[1]) if o[1] else 0)
    u = (r, -r) if o[0] * o[1] > 0 else (r, r)
    for sg in (1, -1):
        n = (o[0] * sg, o[1] * sg)
        c = (m[0] + n[0] * U * r, m[1] + n[1] * U * r)
        # タイルの中にある範囲
        lo, hi = -99.0, 99.0
        for k in (0, 1):
            t = sorted(((-HALF - c[k]) / u[k], (HALF - c[k]) / u[k]))
            lo, hi = max(lo, t[0]), min(hi, t[1])
        pts = [(c[0] + u[0] * t, c[1] + u[1] * t) for t in (lo, hi)]
        near = n[0] * 1.0 + n[1] * -0.5 > 0
        # 角をかすめる柵には支柱を立てない（長い柵の支柱 6 本で、斜めの 1 周期 14.1 が等間隔になる）
        # 画面で縦の斜めは支柱が縦に詰まって見えるので、反射材を 3 本に 1 本にする
        ln = Line(pts, [n, n], near, 6, flags=[k % 3 == 1 for k in range(6)] if u[1] < 0 else None)
        if u[1] < 0:
            ln.pad = 0.5        # 画面で縦の斜めは、直線との角に 2px のすき間が出るので長く重ねる
        if hi - lo < 3:
            ln.posts = []
        out.append(ln)
    return out


def _turn(pair, ell):
    """曲がり。中心はつながる 2 辺の間の角。外側は 1 周り、内側は角の 1 点に寄る"""
    a, b = VEC[pair[0]], VEC[pair[1]]
    c = ((a[0] + b[0]) * HALF, (a[1] + b[1]) * HALF)
    # 辺 a の上の点から始めて辺 b の上の点で終わる
    out = []
    n0, n1 = (-b[0], -b[1]), (-a[0], -a[1])     # 外側の、a の辺と b の辺での外向き
    low = [e in LOW for e in pair]
    flags = {(True, False): [1, 0, 1, 0, 1, 0], (False, True): [0, 1, 0, 1, 0, 1],
             (False, False): [0, 1, 0, 0, 1, 0], (True, True): [1, 0, 1, 0, 0, 1]}[tuple(low)]
    big = HALF + U
    pts, nrm = [], []
    if not ell:
        for i in range(25):
            t = math.pi / 2 * i / 24
            n = (n0[0] * math.cos(t) + n1[0] * math.sin(t), n0[1] * math.cos(t) + n1[1] * math.sin(t))
            pts.append((c[0] + n[0] * big, c[1] + n[1] * big)), nrm.append(n)
        cnt = 6
    else:
        q = (c[0] + (n0[0] + n1[0]) * (big - ELL_R), c[1] + (n0[1] + n1[1]) * (big - ELL_R))   # 丸みの中心
        pts.append((c[0] + n0[0] * big, c[1] + n0[1] * big)), nrm.append(n0)
        for i in range(9):
            t = math.pi / 2 * i / 8
            n = (n0[0] * math.cos(t) + n1[0] * math.sin(t), n0[1] * math.cos(t) + n1[1] * math.sin(t))
            pts.append((q[0] + n[0] * ELL_R, q[1] + n[1] * ELL_R)), nrm.append(n)
        pts.append((c[0] + n1[0] * big, c[1] + n1[1] * big)), nrm.append(n1)
        cnt = 8
        flags = flags[:3] + [0, 1] + flags[3:] if low[0] == low[1] else [bool(low[0]) ^ bool(k % 2) for k in range(8)]
    o = (n0[0] + n1[0], n0[1] + n1[1])
    near = o[0] * 1.0 + o[1] * -0.5 > 0
    out.append(Line(pts, nrm, near, cnt, flags=[bool(f) for f in flags]))
    # 内側: 半径 HALF - U の小さい弧
    r = HALF - U
    pts, nrm = [], []
    for i in range(7):
        t = math.pi / 2 * i / 6
        n = (n0[0] * math.cos(t) + n1[0] * math.sin(t), n0[1] * math.cos(t) + n1[1] * math.sin(t))
        pts.append((c[0] + n[0] * r, c[1] + n[1] * r)), nrm.append((-n[0], -n[1]))
    ln = Line(pts, nrm, not near, 1, flags=[False])
    ln.posts = []       # 直線の側の支柱がすぐ脇にある
    out.append(ln)
    return out


def lines(name):
    """セルの名前 → 柵の一覧"""
    if name in SLOPES:
        return [_straight(s) for s in ("we" if name in ("up12", "up3") else "ns")]
    if name in ("ns", "ew"):
        return [_straight(s) for s in ("we" if name == "ns" else "ns")]
    if name in "nsew":
        closed = {"n": "s", "s": "n", "e": "w", "w": "e"}[name]
        return [_straight(s, closed) for s in ("we" if name in "ns" else "ns")]
    kind, pair = name.split("_")
    return _diag(pair) if kind == "diag" else _turn(pair, kind == "ell")


def height(name):
    f = SLOPES.get(name)
    if not f:
        return lambda x, y: 0.0
    c = lambda v: max(-HALF, min(HALF, v))
    return lambda x, y: f(c(x), c(y))


def project(x, y, z):
    """地面の上の点 → セルの中の画素（道路の絵と同じ。タイルの中心が (128, 128)）"""
    return 128 + (x + y) * 6.4, 128 + (x - y) * 3.2 - z * 256 / (20 * math.sqrt(2)) * math.sin(math.radians(60))
