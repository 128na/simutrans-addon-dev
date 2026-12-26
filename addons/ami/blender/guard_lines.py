"""山道のガードレールと落石防護柵（#1511。road_guards.py）の、柵の線（位置・外向き・支柱）を決める。Blender も Pillow も使わない。

座標は sheetlib と同じ（タイルの 1 辺 10、中心が原点、+x = 東 = 画面の右下、+y = 北 = 画面の右上）。
柵は経路から U の位置に立つ（道路の壁 ami_wall_road_* の厚みの中）。斜めは 1/√2 倍で、タイルの辺で直線の柵と同じ点を通る。
どの柵が奥の版・手前の版かは、道路の壁と同じ（曲がりも 1 本を分けない）。T字は枝の無い側の 1 本と、枝の角の短い柵。十字は四隅の短い柵だけ。
行き止まりは道を塞がず、柵の端を袖で止める。
"""
import math

HALF = 5.0
U = 4.70            # 経路から柵の中心まで（道路の壁は 4.55〜4.95）
PITCH = 2.5         # 支柱の間隔。タイルの辺から半分の所に始まり、辺の上には立てない
PAD = 0.12          # つながる端で、タイルの外へ延ばす量（切り口が縦線に見えないように。道路の壁は 0.15）
END = 0.9           # 行き止まりの絵で、閉じた辺から柵の端までの距離
ELL_R = 1.6         # L 字の外側の角の丸み
H = 16 / (256 / (20 * math.sqrt(2)) * math.sin(math.radians(60)))   # 高さ 1 段（core.H と同じ）

_RISE = {"12": lambda x, y: y + HALF, "9": lambda x, y: HALF - x, "3": lambda x, y: HALF - y, "6": lambda x, y: x + HALF}
SLOPES = {f"{pre}{d}": (lambda x, y, n=n, f=f: n * H * f(x, y) / (2 * HALF)) for pre, n in (("up", 1), ("up2_", 2)) for d, f in _RISE.items()}
# セル（行, 列）→ 名前。並びは道路の壁のシートと同じ。曲がり（行 2 の列 5〜8）は、曲がりの形を持つシートだけ（curve_cells）
CELLS = {(0, 2): "ns", (0, 3): "ew", (0, 5): "s", (0, 6): "w", (0, 7): "n", (0, 8): "e", (0, 9): "single",
         (1, 0): "up12", (1, 1): "up9", (1, 2): "up3", (1, 3): "up6",
         (1, 5): "up2_12", (1, 6): "up2_9", (1, 7): "up2_3", (1, 8): "up2_6",
         (2, 0): "diag_sw", (2, 1): "diag_nw", (2, 2): "diag_ne", (2, 3): "diag_se",
         (3, 5): "nse", (3, 6): "new", (3, 7): "nsw", (3, 8): "sew", (3, 9): "nsew"}
AXIS = (1.0, -0.98)     # 手前の向き（画面の真下に近い。真横の柵は右が手前）
VEC = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}
LOW = "sw"              # 反射材: この辺の側から数えて 1 本目に付ける（隣のマスとちょうど 1 本おきになる）


def curve_cells(shape):
    """曲がりの形（arc・ell・None）→ 足すセル"""
    return {(2, 5 + i): f"{shape}_{d}" for i, d in enumerate(("sw", "nw", "ne", "se"))} if shape else {}


def is_near(n):
    return n[0] * AXIS[0] + n[1] * AXIS[1] > 0


class Line:
    """1 本の柵。pts = [(x, y)]、nrm = 外向き（道路から離れる向き）、posts = [(x, y, 外向き, 反射材を付けるか)]、
    near = 手前の版の柵か、ends = 始点・終点が柵の端か、ghosts = 隣のマスの支柱（影だけが要る。posts と同じ形）、
    level = 画面で横の斜めか（隣との境の列で切る）、snap = 支柱を画素の列に合わせるか"""

    def __init__(self, pts, nrm, near, n_posts, ends=(False, False), flags=None, inset=(None, None)):
        self.pts, self.nrm, self.near, self.ends, self.pad = pts, nrm, near, ends, PAD
        self.ghosts, self.level, self.snap = [], False, False
        acc = [0.0]
        for a, b in zip(pts, pts[1:]):
            acc.append(acc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        self.acc, self.length = acc, acc[-1]
        self.posts = []
        if n_posts:
            a, b = (v if v is not None else self.length / n_posts / 2 for v in inset)
            step = (self.length - a - b) / (n_posts - 1) if n_posts > 1 else 0
            flags = flags or [k % 2 == 0 for k in range(n_posts)]
            self.posts = [(*self.at(a + step * k), flags[k]) for k in range(n_posts)]

    def at(self, s):
        """始点から s の所の (x, y, 外向き)"""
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
            if self.ends[at_end] or not self.pad:
                continue
            i, j = (-1, -2) if at_end else (0, 1)
            d = (p[i][0] - p[j][0], p[i][1] - p[j][1])
            m = math.hypot(*d)
            q = (p[i][0] + d[0] / m * self.pad, p[i][1] + d[1] / m * self.pad)
            if at_end:
                p.append(q)
                n.append(n[-1])
            else:
                p.insert(0, q)
                n.insert(0, n[0])
        return p, n

    def runs(self):
        """奥の絵と手前の絵に分けた区間 [(手前か, pts, nrm)]。境の点は両方に入れて切れ目を作らない"""
        p, n = self.padded()
        out, cur = [], None
        for i in range(len(p) - 1):
            f = is_near((n[i][0] + n[i + 1][0], n[i][1] + n[i + 1][1]))
            if cur is None or cur[0] != f:
                cur = [f, [p[i]], [n[i]]]
                out.append(cur)
            cur[1].append(p[i + 1])
            cur[2].append(n[i + 1])
        return out


def _straight(side, closed=None):
    """辺 side に沿う直線。closed は行き止まりの閉じた辺"""
    n = VEC[side]
    d = (abs(n[1]), abs(n[0]))      # 南西から北東へ
    t0, t1, ends, inset = -HALF, HALF, (False, False), (None, None)
    if closed and closed in LOW:
        t0, ends, inset = -HALF + END, (True, False), (0.12, PITCH / 2)
    elif closed:
        t1, ends, inset = HALF - END, (False, True), (PITCH / 2, 0.12)
    pts = [(n[0] * U + d[0] * t, n[1] * U + d[1] * t) for t in (t0, t1)]
    return Line(pts, [n, n], side in "se", 4, ends, None, inset)


def _diag(pair):
    """斜め: 2 辺の中点を結ぶ経路の両側。長さがタイルの対角線の柵と、角をかすめる短い柵の 2 本"""
    a, b = VEC[pair[0]], VEC[pair[1]]
    m = ((a[0] + b[0]) * HALF / 2, (a[1] + b[1]) * HALF / 2)
    r = math.sqrt(0.5)
    o = ((a[0] + b[0]) * r, (a[1] + b[1]) * r)          # 角の側へ
    u = (r, -r) if o[0] * o[1] > 0 else (r, r)          # 前者は画面で縦、後者は画面で横
    pitch, short = HALF * 2 / r / 6, (HALF - U) / r         # 支柱の間隔と、短い柵の長さ
    gap = (pitch - short) / 2                               # 長い柵の端から、いちばん近い支柱まで
    out = []
    for sg in (1, -1):
        n = (o[0] * sg, o[1] * sg)
        c = (m[0] + n[0] * U * r, m[1] + n[1] * U * r)
        lo, hi = -99.0, 99.0                            # タイルの中にある範囲
        for k in (0, 1):
            t = sorted(((-HALF - c[k]) / u[k], (HALF - c[k]) / u[k]))
            lo, hi = max(lo, t[0]), min(hi, t[1])
        # 角をかすめる短い柵には支柱を立てない。長い柵の支柱 6 本が、隣のマスまで通して等間隔（1 周期 14.1 の 1/6）になるように端を空ける
        # 画面で縦の斜めは支柱が縦に詰まって見えるので、反射材を 3 本に 1 本にする
        ln = Line([(c[0] + u[0] * t, c[1] + u[1] * t) for t in (lo, hi)], [n, n], n[0] - n[1] * 0.5 > 0, 6 if hi - lo > 3 else 0,
                  flags=[k % 3 == 1 for k in range(6)] if u[1] < 0 else None, inset=(gap, gap))
        ln.pad = 0.5    # 画面で縦の斜めは、直線との角に 2px のすき間が出るので長く重ねる。横の斜めは、描いた後に境の列で切る（level）
        out.append(ln)
    if u[1] > 0:
        # 画面で横の斜めは、支柱の影が柵に沿って右へ落ちる。隣のマスの支柱も置かないと、マスの境に影の無い明るい切れ端ができる
        for ln in out:
            far = gap if ln.length < 3 else gap + short     # 短い柵は長い柵のすぐ隣、長い柵は短い柵をはさんだ先
            p0, n = ln.pts[0], ln.nrm[0]
            ln.ghosts = [(p0[0] + u[0] * s, p0[1] + u[1] * s, n, f) for s, f in ((-far, False), (ln.length + far, True))]
            ln.level = ln.snap = True
    return out


def _turn(pair, ell):
    """曲がり。中心はつながる 2 辺の間の角。外側は 1 周り、内側は角の 1 点に寄る"""
    a, b = VEC[pair[0]], VEC[pair[1]]
    c = ((a[0] + b[0]) * HALF, (a[1] + b[1]) * HALF)
    n0, n1 = (-b[0], -b[1]), (-a[0], -a[1])     # 外側の、a の辺と b の辺での外向き
    low = [e in LOW for e in pair]
    flags = {(True, False): [1, 0, 1, 0, 1, 0], (False, True): [0, 1, 0, 1, 0, 1],
             (False, False): [0, 1, 0, 0, 1, 0], (True, True): [1, 0, 1, 0, 0, 1]}[tuple(low)]
    big = HALF + U

    def bend(o, r, steps, sign=1):
        """点 o を中心に半径 r で n0 から n1 へ回る点と外向き"""
        for i in range(steps + 1):
            t = math.pi / 2 * i / steps
            n = (n0[0] * math.cos(t) + n1[0] * math.sin(t), n0[1] * math.cos(t) + n1[1] * math.sin(t))
            yield (o[0] + n[0] * r, o[1] + n[1] * r), (n[0] * sign, n[1] * sign)
    if ell:
        q = (c[0] + (n0[0] + n1[0]) * (big - ELL_R), c[1] + (n0[1] + n1[1]) * (big - ELL_R))   # 丸みの中心
        run = [((c[0] + n0[0] * big, c[1] + n0[1] * big), n0), *bend(q, ELL_R, 8), ((c[0] + n1[0] * big, c[1] + n1[1] * big), n1)]
        flags = flags[:3] + [0, 1] + flags[3:] if low[0] == low[1] else [bool(low[0]) ^ bool(k % 2) for k in range(8)]
    else:
        run = list(bend(c, big, 24))
    near = (n0[0] + n1[0]) - (n0[1] + n1[1]) * 0.5 > 0
    outer = Line([p for p, _ in run], [n for _, n in run], near, len(flags), flags=[bool(f) for f in flags])
    outer.snap = True
    # 内側: 半径 HALF - U の小さい弧。直線の側の支柱がすぐ脇にあるので、支柱は立てない
    run = list(bend(c, HALF - U, 6, -1))
    return [outer, Line([p for p, _ in run], [n for _, n in run], not near, 0)]


def _corner(sx, sy, near):
    """枝の角（sx, sy = ±1）の短い柵: 隣の 2 マスから来る柵を、角の支柱 1 本で受ける。near が None（十字の画面の左右の角）なら、
    南北の辺の側と東西の辺の側で版が分かれるので、半分ずつの 2 本を返す"""
    p, ns, ew = (sx * U, sy * U), ((sx * U, sy * HALF), (sx, 0)), ((sx * HALF, sy * U), (0, sy))
    mid = (p, (sx, sy))
    make = lambda seq, v, at: Line([q for q, _ in seq], [n for _, n in seq], v, 1, flags=[False], inset=(at, 0))
    if near is None:
        return [_one_pad(make((ns, mid), sx > 0, HALF - U), 1), _one_pad(make((ew, mid), sy < 0, HALF - U), 1)]
    return [make((ns, mid, ew), near, HALF - U)]


def _one_pad(line, end):
    """end の側（1 は終点）を延ばさない（角の支柱で終わる）。袖は付けない"""
    p, n = line.padded()
    keep = slice(0, -1) if end else slice(1, None)
    line.padded = lambda: (p[keep], n[keep])
    return line


def lines(name):
    """セルの名前 → 柵の一覧"""
    if name in SLOPES:
        return [_straight(s) for s in ("we" if name[-1] in "23" else "ns")]
    if name in ("ns", "ew"):
        return [_straight(s) for s in ("we" if name == "ns" else "ns")]
    if name in VEC:
        closed = {"n": "s", "s": "n", "e": "w", "w": "e"}[name]
        return [_straight(s, closed) for s in ("we" if name in "ns" else "ns")]
    if name in ("single", "nsew"):
        return _corner(-1, 1, False) + _corner(1, 1, None) + _corner(-1, -1, None) + _corner(1, -1, True)
    if len(name) == 3:                              # T字: 枝の無い側の 1 本と、枝の側の 2 つの角
        closed = next(d for d in "nsew" if d not in name)
        n = VEC[closed]
        far = closed in "se"                        # 閉じた側が手前なら、枝の角は奥の版
        corners = [(-n[0], k) for k in (1, -1)] if n[0] else [(k, -n[1]) for k in (1, -1)]
        return [_straight(closed)] + [ln for c in corners for ln in _corner(*c, not far)]
    kind, pair = name.split("_")
    return _diag(pair) if kind == "diag" else _turn(pair, kind == "ell")


def height(name):
    """セルの地面の高さ（タイルの外は辺の高さのまま。core.apply_slope と同じ）"""
    f = SLOPES.get(name)
    clamp = lambda v: max(-HALF, min(HALF, v))
    return (lambda x, y: f(clamp(x), clamp(y))) if f else (lambda x, y: 0.0)
