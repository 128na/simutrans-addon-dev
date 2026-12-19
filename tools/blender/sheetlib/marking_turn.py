"""4 車線どうし（#850）・6 車線どうし（#858）の十字の中心の印「右左折の方向」（日本の道路標示 111）の形。

右折する車の動線（円弧）から、菱形・縞・矢印 4 本を決める。座標は交差点の中心が原点（x 東・y 北）、1 = 1 m（AMI のタイル 1 辺 10）。
左側通行。南の腕から北へ入る右折を基準に、90 度ずつ反時計回りに回して E・N・W の進入を作る（矢印は反時計回り）。
bpy を使わない（marking.py が板にする）。板は凸の多角形だけ（marking.py の emit はタイルの範囲で凸の多角形を切り抜く）。

規則（経過と未確認の点は addons/ami/docs/objects/marking.md の「右左折の方向」）:
- 動線: x = X_IN の直線を北へ、半径 R の弧で y = Y_OUT の出る側の内の車線へ。R は弧が中心の出口の辺 x = H で終わる値（R = H - X_IN）。
- 矢印: 動線の上。頭の先は動線が中心に最も近い点、尾は動線に沿って ARROW_LEN だけ手前。
- 菱形: 4 本の動線を中心の側へ d だけ寄せた同心の弧で囲む。d は「矢印との間 >= ARROW_CLEAR」かつ「動線との間 >= PATH_CLEAR」の最小値
- 縞: 向き STRIPE_ANG、幅 = すき間 = STRIPE_W_RATIO × 頂点までの平均距離。菱形の中いっぱいに並べ、両端は枠の中心線まで伸ばして枠とつなぐ。
- 枠: 外形の点列の辺ごとの四角と、頂点の外側のくさびを埋める四角（角に段を作らない）。"""
import math

H = 10.0                  # 中心の半分の大きさ（タイル 1 辺の 10 = 中心の四角 20 の半分）
X_IN = 0.0                # 入る側の右折車線（腕の軸の上）
Y_OUT = 3.315             # 出る側の内の車線の中心（軸から。MARKING_W4_LANE 5 と MARKING_W4_BAND 1.63 の中ほど）
# 4 車線の値は上の H・X_IN・Y_OUT。6 車線（#858。中心 3×3 = 30 四方）の値は車線の数をキーにした表（4 車線は上の値）:
#   H = 15、X_IN = -1.685（右折車線は分離帯のタイルの入る側の半分 V 0〜3.37 の中心。marking.md の「6 車線の作りと理由」）、
#   Y_OUT = 5.0（出る側の内の車線。路側線 3.37 と 6.63 の中ほど）。ユーザーが 2026-12-19 に決めた（#858）
LANES = {
    4: (H, X_IN, Y_OUT),
    6: (15.0, -1.685, 5.0),
}
LINE_W = 0.15             # 菱形の枠の太さ（図は 0.15〜0.20）
ARROW_SHAFT = 0.45        # 矢印の軸（図は 0.15。AMI の腕の矢印と同じく誇張し、#900 で腕の矢印の軸 0.45 にそろえた。前は 0.3）
ARROW_HEAD_W = 0.84       # 矢じりの幅（図は 0.45。#900 で、腕の矢じりを太くした倍率 1.0 → 1.4 と同じだけ 0.6 から広げた）
ARROW_HEAD_LEN = 1.2
ARROW_LEN = 2.7           # 頭の先から尾まで
ARROW_CLEAR = 0.5         # 矢印と菱形の枠の間（図は 0.5〜1.0）
PATH_CLEAR = 0.75         # 動線と菱形の枠の間（車が踏まない）
STRIPE_ANG = 64.0         # 縞の向き（数学の角度。北の軸から時計回りに 26 度。PDF の図の実測）
STRIPE_W_RATIO = 0.162    # 縞の幅 = すき間（頂点までの距離に対する比。PDF の図の実測）


def _rot(p, k):
    x, y = p
    for _ in range(k % 4):
        x, y = -y, x
    return (x, y)


class _Turn:
    def __init__(self, h, x_in, y_out):
        self.H, self.X_IN, self.Y_OUT = h, x_in, y_out
        self.R = h - x_in
        self.C = (x_in + self.R, y_out - self.R)

    def P(self, phi):
        return (self.C[0] - self.R * math.cos(phi), self.C[1] + self.R * math.sin(phi))

    def heading(self, phi):
        return (math.sin(phi), math.cos(phi))

    def phi_closest(self):
        return math.atan2(-self.C[1], self.C[0])

    def pts(self, n=120):
        return [self.P(math.pi / 2 * i / n) for i in range(n + 1)]


def _circ_inter(c1, r1, c2, r2):
    dx, dy = c2[0] - c1[0], c2[1] - c1[1]
    d = math.hypot(dx, dy)
    a = (r1 * r1 - r2 * r2 + d * d) / (2 * d)
    h = math.sqrt(max(r1 * r1 - a * a, 0))
    mx, my = c1[0] + a * dx / d, c1[1] + a * dy / d
    return [(mx + h * dy / d, my - h * dx / d), (mx - h * dy / d, my + h * dx / d)]


def _arc(c, r, p0, p1, n=48):
    a0 = math.atan2(p0[1] - c[1], p0[0] - c[0])
    a1 = math.atan2(p1[1] - c[1], p1[0] - c[0])
    d = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
    return [(c[0] + r * math.cos(a0 + d * i / n), c[1] + r * math.sin(a0 + d * i / n)) for i in range(n + 1)]


def _seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    ln = dx * dx + dy * dy
    t = 0 if ln == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ln))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def _contains(poly, p):
    x, y = p
    c = False
    for i in range(len(poly)):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % len(poly)]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    return c


def _arrow(turn):
    """矢印 1 本（南の進入）の、凸の板の並び: 軸の弧を細かく割った四角と、矢じりの三角"""
    R = turn.R
    s_tip = turn.phi_closest() * R
    s_base = s_tip - ARROW_HEAD_LEN
    s_tail = s_tip - ARROW_LEN

    def at(s):
        if s >= 0:
            return turn.P(s / R), turn.heading(s / R)
        return (turn.X_IN, turn.C[1] + s), (0.0, 1.0)

    n = 24
    left, right = [], []
    for i in range(n + 1):
        s = s_tail + (s_base - s_tail) * i / n
        (x, y), (hx, hy) = at(s)
        w = ARROW_SHAFT / 2
        left.append((x - hy * w, y + hx * w))
        right.append((x + hy * w, y - hx * w))
    quads = [[left[i], left[i + 1], right[i + 1], right[i]] for i in range(n)]
    (x, y), (hx, hy) = at(s_base)
    w = ARROW_HEAD_W / 2
    tip, _ = at(s_tip)
    head = [(x - hy * w, y + hx * w), tip, (x + hy * w, y - hx * w)]
    return quads + [head]


def _diamond(turn, d):
    """動線を d だけ中心へ寄せた 4 つの弧で囲んだ菱形。(外形の点列, 頂点 4 つ, 4 つの円 (中心, 半径))"""
    cs = [_rot(turn.C, k) for k in range(4)]
    r = turn.R + d
    verts = [min(_circ_inter(cs[k], r, cs[(k + 1) % 4], r), key=lambda p: math.hypot(*p)) for k in range(4)]
    # verts[k] は進入 k と k+1 の間の頂点。進入 k の弧は verts[k-1] から verts[k] まで
    out = []
    for k in range(4):
        out += _arc(cs[k], r, verts[(k - 1) % 4], verts[k])[:-1]
    return out, verts, [(c, r) for c in cs]


def _clearance(outline, polys):
    best = 1e9
    for poly in polys:
        for p in outline:
            if _contains(poly, p):
                return -1.0
            for i in range(len(poly)):
                best = min(best, _seg_dist(p, poly[i], poly[(i + 1) % len(poly)]))
    return best - LINE_W / 2


def _build(lanes):
    turn = _Turn(*LANES[lanes])
    base = _arrow(turn)
    arrows = [[[_rot(p, k) for p in poly] for poly in base] for k in range(4)]
    flat = [poly for a in arrows for poly in a]
    path = [_rot(p, k) for k in range(4) for p in turn.pts(60)]

    def ok(d):
        outline = _diamond(turn, d)[0]
        pd = min(math.hypot(p[0] - q[0], p[1] - q[1]) for p in outline[::2] for q in path)
        return _clearance(outline, flat) >= ARROW_CLEAR and pd >= PATH_CLEAR - 1e-3
    lo, hi = 0.0, 4.0
    for _ in range(30):
        m = (lo + hi) / 2
        if ok(m):
            hi = m
        else:
            lo = m
    d = hi
    outline, verts, circles = _diamond(turn, d)
    return turn, arrows, d, outline, verts, circles


STRIPE_MIN_LEN = 0.2      # これより短い縞の切れ端は捨てる


def _stripe_region(verts, circles):
    """縞を敷く範囲（枠の中心線の内）の判定と、境の点が当たった円の番号を返す関数"""
    quad = [verts[3], verts[0], verts[1], verts[2]]   # S, E, N, W の順

    def inside(p):
        for i in range(4):
            u, v = quad[i], quad[(i + 1) % 4]
            if (v[0] - u[0]) * (p[1] - u[1]) - (v[1] - u[1]) * (p[0] - u[0]) < 0:
                return False
        return all(math.hypot(p[0] - c[0], p[1] - c[1]) >= r for c, r in circles)

    def hit(p):
        return min(range(4), key=lambda k: abs(math.hypot(p[0] - circles[k][0][0], p[1] - circles[k][0][1]) - circles[k][1]))
    return inside, hit


def _line_span(inside, s, n, t, lim):
    """縞に沿う線（縞に垂直な位置 s）が範囲の内にある区間 (t0, t1)。無ければ None。端は二分法で詰める"""
    step = 0.01
    ts = [-lim + step * i for i in range(int(2 * lim / step) + 1)]

    def at(x):
        return (s * n[0] + x * t[0], s * n[1] + x * t[1])
    ins = [inside(at(x)) for x in ts]
    runs = []
    i = 0
    while i < len(ins):
        if ins[i]:
            j = i
            while j + 1 < len(ins) and ins[j + 1]:
                j += 1
            runs.append((i, j))
            i = j + 1
        else:
            i += 1
    if not runs:
        return None
    assert len(runs) == 1, "縞の線が範囲を 2 回以上横切る"
    i, j = runs[0]
    assert 0 < i and j < len(ts) - 1

    def edge(x_in, x_out):
        for _ in range(50):
            xm = (x_in + x_out) / 2
            if inside(at(xm)):
                x_in = xm
            else:
                x_out = xm
        return x_in
    return edge(ts[i], ts[i - 1]), edge(ts[j], ts[j + 1])


def _stripe_piece(inside, hit, verts, s0, s1, n, t, lim):
    """縞に垂直な位置 s0〜s1 の帯を範囲で切った凸の板。両端は枠の中心線の上（両縁で別々に詰める）。
    両縁の端が別の円に当たる（頂点をまたぐ）ときは、間に頂点を挟む。
    片方の縁しか範囲に入らない（頂点の先の縞）ときは、その縁の区間と頂点の三角形（図の「両端は三角形」）。
    (板, 縁の長さの長い方) か None"""
    sp0 = _line_span(inside, s0, n, t, lim)
    sp1 = _line_span(inside, s1, n, t, lim)

    def at(s, x):
        return (s * n[0] + x * t[0], s * n[1] + x * t[1])

    def between(p, q):
        i, j = hit(p), hit(q)
        if i == j:
            return []
        assert (i - j) % 4 in (1, 3), "縞の端が向かい合う弧に当たる"
        # 円 k と k+1 の間の頂点は verts[k]
        k = i if (i + 1) % 4 == j else j
        return [verts[k]]
    if sp0 is None and sp1 is None:
        return None
    if sp0 is None or sp1 is None:
        s, sp = (s0, sp0) if sp1 is None else (s1, sp1)
        p0, p1 = at(s, sp[0]), at(s, sp[1])
        v = between(p0, p1)
        if not v:
            return None   # 同じ弧を 2 回切る（凸にならない）。今の寸法では起きない
        poly = [p0] + v + [p1] if sp1 is None else [v[0], p0, p1]
        return poly, sp[1] - sp[0]
    a0, a1 = at(s0, sp0[0]), at(s0, sp0[1])
    b0, b1 = at(s1, sp1[0]), at(s1, sp1[1])
    poly = [a0] + between(a0, b0) + [b0, b1] + between(b1, a1) + [a1]
    return poly, max(sp0[1] - sp0[0], sp1[1] - sp1[0])


def _sagitta(poly, circles):
    """板の辺の上の点が、枠の中心線（円）より外（円の内）へ出る量の最大"""
    worst = 0.0
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]
        for j in range(21):
            u = j / 20
            x, y = p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u
            for c, r in circles:
                worst = max(worst, r - math.hypot(x - c[0], y - c[1]))
    return worst


def _stripes(outline, verts, circles):
    """縞の板。向き STRIPE_ANG、幅 = すき間。中心はすき間。両端は枠の中心線まで伸ばし、枠の帯の下に隠す（縞と枠がつながる）"""
    a = sum(math.hypot(*v) for v in verts) / 4
    w = STRIPE_W_RATIO * a
    lim = 2 * a
    inside, hit = _stripe_region(verts, circles)
    th = math.radians(STRIPE_ANG)
    n = (math.sin(th), -math.cos(th))   # 縞に垂直
    t = (math.cos(th), math.sin(th))    # 縞に沿う
    out = []
    m = 0
    while w / 2 + 2 * w * m < a * 1.6:
        for sgn in (1, -1):
            s0 = w / 2 + 2 * w * m if sgn > 0 else -(1.5 * w + 2 * w * m)
            s1 = s0 + w
            piece = _stripe_piece(inside, hit, verts, s0, s1, n, t, lim)
            if piece is None or piece[1] < STRIPE_MIN_LEN:
                continue
            # 端の弦は枠の弧より外（枠の帯の側）へ出るだけで、内へは入らない。出る量は枠の半幅の内（今の寸法で 1cm 以下）
            assert _sagitta(piece[0], circles) <= LINE_W / 2
            out.append(piece[0])
        m += 1
    return out


def _frame(outline):
    """枠の太さ LINE_W の帯。外形の点列の辺ごとの四角と、向きが 1 度以上変わる点（頂点）の外側のくさびを埋める凸の四角形"""
    w = LINE_W / 2
    quads = []
    m = len(outline)
    for i in range(m):
        p, q = outline[i], outline[(i + 1) % m]
        dx, dy = q[0] - p[0], q[1] - p[1]
        ln = math.hypot(dx, dy)
        if ln < 1e-9:
            continue
        nx, ny = -dy / ln * w, dx / ln * w
        quads.append([(p[0] - nx, p[1] - ny), (q[0] - nx, q[1] - ny), (q[0] + nx, q[1] + ny), (p[0] + nx, p[1] + ny)])
    for i in range(m):
        o, p, q = outline[i - 1], outline[i], outline[(i + 1) % m]
        d1 = (p[0] - o[0], p[1] - o[1])
        d2 = (q[0] - p[0], q[1] - p[1])
        l1, l2 = math.hypot(*d1), math.hypot(*d2)
        if l1 < 1e-9 or l2 < 1e-9:
            continue
        n1 = (-d1[1] / l1, d1[0] / l1)   # 左の法線
        n2 = (-d2[1] / l2, d2[0] / l2)
        cr = d1[0] * d2[1] - d1[1] * d2[0]
        dot = n1[0] * n2[0] + n1[1] * n2[1]
        if dot > math.cos(math.radians(1.0)):
            continue
        s = -w if cr > 0 else w             # 曲がる向きの外側
        k = s / (1 + dot)
        miter = (p[0] + k * (n1[0] + n2[0]), p[1] + k * (n1[1] + n2[1]))
        quads.append([p, (p[0] + s * n1[0], p[1] + s * n1[1]), miter, (p[0] + s * n2[0], p[1] + s * n2[1])])
    return quads


_FIGS = {}


def figure(lanes=4):
    """中心が原点の板（凸の多角形の並び）。(枠, 縞, 矢印)。車線の数（4 か 6）ごとに計算は 1 回だけ"""
    if lanes not in _FIGS:
        turn, arrows, d, outline, verts, circles = _build(lanes)
        _FIGS[lanes] = dict(frame=_frame(outline), stripes=_stripes(outline, verts, circles), arrows=[p for a in arrows for p in a],
                            d=d, verts=verts, outline=outline, turn=turn)
    return _FIGS[lanes]
