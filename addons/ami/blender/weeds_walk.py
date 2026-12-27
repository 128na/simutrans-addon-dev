"""草の生えた歩道の絵（#1517）。敷石の歩道（catalog.SIDEWALK）のシートに草を重ねて、少ない（sparse）・多い（dense）の版を描く。

Blender の形は作らない（numpy だけ。画像の読み書きは呼び出し側）。草の描き方は worn_road.py（路肩の草）、セルの並びと画素・地面の対応は
sheetlib の narrow_road.py と同じ。下地は渡されたシートだけから決まり、板の外の画素は変えない。下地の明るさはセルごとの中央値との差で
見るので、歩道の絵を直した後は、そのまま描き直せば草の位置は変わらずに下地だけが入れ替わる（目地の草だけは、新しい目地に沿って曲がる）。

- 縁の株: 縁石の内側。大きさと間はふぞろいにする。1 マスの中で草の重さが片寄ると、続けて敷いたときに 1 マスごとの塊が並んで見えるので、
  乱数の並びをいくつも作り、周期 1 マス・半マスの片寄りがいちばん小さい並びを選ぶ（even）
- 目地の草: 目地（まわりより暗い画素）をたどる短い草。広場・T 字などの縁の少ない面は、これを増やして普通の敷石と見分ける
- 雪: 雪から出た枯れ草だけ。数は夏の半分以下。細い茎は混ぜると雪に溶けて点になるので、画素に直接、1px の線で描く
"""
import numpy as np
import worn_road as W
from sheetlib import narrow_road as N

CELL, HALF, KEY = N.CELL, N.HALF, np.array(N.KEY)
TOP = 2.0                      # 敷石の上面の高さ（px）
STEPS = 8                      # 急坂（石段）の段の数
JOBS = {k: v for k, v in N.JOBS.items() if v[0] != "diag"}     # 歩道に斜めの絵は無い

# edge = 縁 1 辺の株の数、size = 株の大きさの範囲、mat = 株の脇の低い草の量、joint = 目地の草の数、run = その長さ（px）、
# low = 面の中の小さな株の数、soil = 縁の土ぼこりの濃さ、moss = 面のくすみの濃さ、dead = 枯れ草の株の大きさの範囲
LOOKS = {
    "sparse": dict(edge=6, size=(0.20, 0.74), mat=0.45, joint=7, run=(3, 7), low=0, soil=0.20, moss=0.05, dead=(0.15, 0.85)),
    "dense": dict(edge=11, size=(0.26, 0.96), mat=0.7, joint=13, run=(3, 9), low=2, soil=0.34, moss=0.11, dead=(0.12, 1.00)),
}
OPEN = {3: 1.5, 4: 2.2}        # つながる口の数 → 目地の草の倍率。縁の少ない面ほど増やす（暗い点の株は格子に見えるので置かない）
SNOW = 0.35                    # 雪の株の数（夏との比）

SOIL, MOSS = np.array((84, 78, 58)), np.array((74, 88, 50))
JOINT = np.array(((78, 106, 48), (86, 116, 50), (70, 98, 46), (92, 118, 58)))  # 目地の草。株より明るくする（暗いとひびに見える）
STEM = np.array(((150, 128, 84), (134, 112, 72), (164, 144, 100), (124, 106, 72)))   # 雪の上の茎。雪との差をつけるため worn_road.DEAD より暗い
ROOT, SHADE = np.array((98, 84, 58)), np.array((178, 180, 198))
# 縁の辺: (端 a, 端 b, 内への向き, a と b の側の口)
SIDES = {"n": ((-HALF, HALF), (HALF, HALF), (0, -1), "we"), "s": ((-HALF, -HALF), (HALF, -HALF), (0, 1), "we"),
         "e": ((HALF, -HALF), (HALF, HALF), (-1, 0), "sn"), "w": ((-HALF, -HALF), (-HALF, HALF), (1, 0), "sn")}


def place(x, y, slope):
    """敷石の上の点の画素。石段では、踏面の見える所（奥の段の蹴上げの足元）へ寄せる"""
    if slope and slope[2] == 2:
        gx, gy, _ = slope
        deep = 2 * HALF / STEPS
        t = gx * x + gy * y + HALF
        k = min(int(t / deep), STEPS - 1)
        faces = (gx, gy) in ((0, 1), (-1, 0))                  # 蹴上げが見える向き
        t2 = deep * (k + (0.80 if faces else 0.30))
        px, py = W.to_px(x + gx * (t2 - t), y + gy * (t2 - t), None)
        return px, py - 32 * (k + 1) / STEPS - TOP
    px, py = W.to_px(x, y, slope)
    return px, py - TOP


# ---------------------------------------------------------------- 置き場所

def even(r, count, sizes, shape, wide, tries):
    """辺に沿う株の位置（0〜1）と大きさ。間はふぞろいのまま、続けて敷いたときの 1 マスごとの片寄りが小さい並びを選ぶ"""
    best, low = None, 9e9
    for _ in range(tries):
        gap = r.gamma(shape, 1.0, count + 1) + wide
        gap[[0, -1]] *= 0.55
        at = np.cumsum(gap)[:-1] / gap.sum()
        size = sizes[0] + (sizes[1] - sizes[0]) * ((r.permutation(count) + r.random(count)) / count) ** 1.7   # 大小をどの辺にも混ぜる
        mass = size ** 1.5
        bias = sum(q * abs((mass * np.exp(2j * np.pi * f * at)).sum()) for f, q in ((1, 1.0), (2, 0.6))) / mass.sum()
        if bias < low:
            best, low = (at, size), bias
    return best


def edge_spots(kind, arg, exits, slope, k, name, snowy):
    """縁の株: [(根元, 大きさ, 内への向き, 辺に沿う向き)]"""
    out = []
    for d in "nwse":
        if d in exits:
            continue
        r = W._rng("walk", name, kind, arg, d, snowy)
        a, b, n = (np.array(v, float) for v in SIDES[d][:3])
        few = (1 if len(exits) > 1 else 0.8) * (SNOW if snowy else 1)
        count = max(1, int(round(k["edge"] * few + r.uniform(-0.45, 0.45))))
        look = (k["dead"], 1.1, 0.25, 6) if snowy else (k["size"], 1.2, 0.35, 80)   # 雪の少ない株は、そろえると植えた列に見える
        lo, hi = (0.25 if c in exits else 0.75 for c in SIDES[d][3])
        for f, size in zip(*even(r, count, *look)):
            deep = 0.30 + (2.5 * r.random() if snowy else 0.75 * r.random() ** 2.2)   # 雪の株は面の中へも散らす
            if d in "nw":                                      # 奥の縁: 葉先が板の外で切れないだけ内へ寄せる
                deep = max(deep, (1.2 + (3.2 + 4.0 * size if snowy else 1.4 + 2.4 * size)) / 6.4)
                if slope and slope[2] == 2 and slope[:2] in ((0, -1), (1, 0)):
                    deep += 0.75                               # 蹴上げの見えない石段の奥の縁は、板の端で草が点線に切れる
            out.append((a + (b - a) / 10 * (lo + (10 - lo - hi) * f) + n * deep, size, n, (b - a) / 10))
    return out


def spread(r, count, exits, tries=30):
    """面の中の点。続けて敷いても固まらないように、隣のマスへ折り返した距離で離す"""
    lim = {d: HALF - (0.35 if d in exits else 1.3) for d in "nsew"}
    pts = []
    for _ in range(count):
        best, far = None, -1
        for _ in range(tries):
            q = np.array((r.uniform(-lim["w"], lim["e"]), r.uniform(-lim["s"], lim["n"])))
            d = min((np.hypot(*((q - p + 5) % 10 - 5)) for p in pts), default=9) * r.uniform(0.55, 1)   # 並びすぎないように崩す
            if d > far:
                best, far = q, d
        pts.append(best)
    return pts


def joint_runs(lum, own, mid, spots, slope, run, key):
    """目地の草: [(画素の y の並び, x の並び, 乱数)]。暗い画素をたどるので、直線の筋にならず石の角で折れる"""
    out = []
    for i, p in enumerate(spots):
        r = W._rng("joint", *key, i)                           # 1 本ごとの乱数。1 本が下地で短くなっても、ほかの草は動かない
        cx, cy = (int(v) for v in place(*p, slope))
        if not own[cy - 4:cy + 5, cx - 5:cx + 6].all():
            continue
        win = lum[cy - 2:cy + 3, cx - 3:cx + 4]
        j, i0 = np.unravel_index(np.argmin(win), win.shape)
        path, way = [(cy - 2 + j, cx - 3 + i0)], r.choice((-1, 1))
        for _ in range(r.integers(run[0], run[1] + 1) - 1):
            y0, x0 = path[-1]
            near = [(y0 + a, x0 + b) for a in (-1, 0, 1) for b in (0, way) if (a or b) and (y0 + a, x0 + b) not in path]
            y1, x1 = min(near, key=lambda q: lum[q] + r.uniform(0, 7) + (5 if q[1] == x0 else 0))
            if lum[y1, x1] > mid + 4:
                break
            path.append((y1, x1))
        out.append((*np.array(path).T, r))
    return out


# ---------------------------------------------------------------- 草

def tuft(c, r, x, y, size):
    """歩道の低い株: 左右へ寝た細い葉。足元は暗く、日の当たる葉先を少し明るくして、丸い塊に見せない"""
    base = W.GREENS[r.integers(len(W.GREENS))].astype(float)
    w, h = 3.1 * size * r.uniform(0.8, 1.25) + 0.5, (1.4 + 2.7 * size) * r.uniform(0.8, 1.15)
    c.blob(x + 0.2, y - 0.1, w * 0.85, 0.45 + 0.35 * size, base * 0.55)
    n = int(4 + 7 * size)
    lean = r.uniform(-0.25, 0.25)
    for i in r.permutation(n):
        s = 2 * (i + r.uniform(0.1, 0.9)) / n - 1
        up = h * (1 - 0.6 * s * s) * r.uniform(0.45, 1.2)
        hue = r.random()
        col = W.STRAW[r.integers(2)] * 0.95 if hue < 0.03 else W.GREENS[r.integers(len(W.GREENS))] if hue < 0.45 else base
        lit = (1.0 - 0.17 * s) * r.uniform(0.82, 1.12)
        c.blade(x + 0.5 * w * s, y - 0.25 * r.random(), x + w * (1.25 * s + lean), y - up, 1.05, 0.72, col * 0.62 * lit, col * 1.24 * lit)


def stems(out, own, r, x, y, size):
    """雪から出た枯れ草: 根元から扇に開く 1px の茎。根元を暗く、右下に薄い影を置いて、雪の上の点でなく株に見せる。塗った画素を返す"""
    on = np.zeros(own.shape, bool)
    x, y = int(x), int(y)

    def put(px, py, col, f=1.0, mark=True):
        if own[py, px] and not (on[py, px] and f < 1):
            out[py, px] += (col - out[py, px]) * f
            on[py, px] |= mark

    n, h = 2 + int(round(2.8 * size + r.uniform(-0.3, 0.5))), 3.2 + 4.0 * size
    lean = r.uniform(-0.9, 0.9)
    tone = STEM[r.integers(len(STEM))]
    for i in range(n):
        s = 2 * (i + r.uniform(0.2, 0.8)) / n - 1
        dx, up = s * (1.3 + 2.2 * size) + lean, h * (1 - 0.35 * abs(s)) * r.uniform(0.60, 1.05)
        col = 0.5 * tone + 0.5 * STEM[r.integers(len(STEM))]
        k = max(int(round(up)), 2)
        for j in range(k):
            f = j / (k - 1)
            put(x + int(round(dx * f ** 1.3 + 0.5 * s)), y - j, col * (0.72 + 0.34 * f))
    half = int(round(0.8 * size))
    for i in range(-half, half + 1):
        put(x + i, y, ROOT * r.uniform(0.95, 1.2))
    for i in range(1, 3 + int(2 * size)):
        put(x + half + i, y + (i > 2), SHADE, 0.55 - 0.08 * i, False)
    return on


# ---------------------------------------------------------------- セルとシート

def paint(base, kind, arg, slope, snowy, name, specials):
    """1 セル（RGB）に草を重ねた絵"""
    k, own = LOOKS[name], (base != KEY).any(-1)
    exits = "" if kind == "single" else arg
    out, touched = base.astype(float), np.zeros(own.shape, bool)
    r = W._rng("leaf", name, kind, arg, slope, snowy)
    spots = edge_spots(kind, arg, exits, slope, k, name, snowy)
    if snowy:
        for (x, y), size in sorted(((place(*p, slope), size) for p, size, _, _ in spots), key=lambda q: q[0][1]):
            stems(out, own, r, x, y, size)
        touched = (out != base).any(-1)
    else:
        lum = np.where(own, base.astype(float).mean(-1), 999)
        mid = np.median(lum[own])
        x, y = W.ground(slope)
        x, y = x - TOP / 6.4, y + TOP / 6.4                    # 板の高さの分
        depth = np.full(own.shape, 9.0)                        # 縁からの深さ
        for d in "nsew":
            if d not in exits:
                a, _, n, _ = SIDES[d]
                depth = np.minimum(depth, (x - a[0]) * n[0] + (y - a[1]) * n[1])
        # 汚し: 縁石の内側にたまった土と、面の苔のくすみ（明るい縁石・蹴上げと、暗い影の線は残す）
        soft, fine = W.SOFT(x, y), W.SPOT(x, y)
        face = own & (np.abs(lum - mid) < 23)
        soil = k["soil"] * N.smooth(1.15, 0.25, depth + 0.22 * soft) * np.clip(0.65 + 0.35 * fine, 0, 1) * (depth > 0.2)
        moss = k["moss"] * N.smooth(0.2, 1.6, soft) * np.clip(0.8 + 0.4 * fine, 0, 1.4)
        out += (SOIL - out) * (soil * face)[..., None]
        out += (MOSS - out) * (moss * face)[..., None]
        touched |= face & (soil + moss > 0.03)
        many = OPEN.get(len(exits), 1)
        at = spread(W._rng("joints", name, kind, arg), int(round(k["joint"] * many)), exits)
        for i, (ys, xs, q) in enumerate(joint_runs(lum, own, mid, at, slope, k["run"], (name, kind, arg, slope))):
            col = JOINT[q.integers(len(JOINT))] * q.uniform(0.86, 1.04)
            keep = q.random(len(ys)) > 0.14
            f = q.uniform(0.65, 0.95, len(ys))
            for py, px, on, a in zip(ys, xs, keep, f):
                if on:
                    out[py, px] += (col - out[py, px]) * a
                    touched[py, px] = True
            if many > 1 and i % 2 == 0:                        # 広い面: 半分は根元に数画素の葉を足す。等倍でも草と分かり、縁の株よりは小さい
                side = q.choice((-1, 1))
                for j, i0, lit in ((0, 0, 0.80), (0, side, 0.92), (-1, 0, 1.12), (-1, -side, 1.0))[:q.integers(3, 5)]:
                    py, px = ys[0] + j, xs[0] + i0
                    out[py, px], touched[py, px] = col * lit, True
        c, items = W.Canvas(), []
        for p, size, n, along in spots:
            items.append((*place(*p, slope), size, tuft))
            for _ in range(r.poisson(k["mat"] * (0.6 + 1.6 * size))):    # 株の脇の低い草。縁に沿って広がる
                q = p + along * r.normal(0, 0.55) + n * r.uniform(-0.08, 0.38)
                if np.abs(q).max() < HALF - 0.15:
                    items.append((*place(*q, slope), 0.8 * size, W.creep))
        for p in spread(W._rng("low", name, kind, arg), 0 if len(exits) > 2 else k["low"], exits):   # 面の中の小さな株
            items.append((*place(*p, slope), r.uniform(0.15, 0.36), tuft))
        for sx, sy, size, draw in sorted(items, key=lambda q: (q[1], q[0])):
            draw(c, r, sx, sy, size)
        rgb, on = c.flat()
        on &= own
        out[on] = rgb[on]
        touched |= on
    res = base.copy()
    col = np.clip(np.rint(out), 0, 255).astype(np.uint8) & 0xF8    # ゲームの 8 段にそろえる
    res[touched] = N.avoid_special(col[touched], specials)
    return res


def make_sheet(name, ref, specials):
    """草の生えた歩道のシートを描く。

    name: LOOKS のキー（"sparse" 少ない・"dense" 多い）
    ref: 敷石の歩道のシート。uint8 の (行, 列, 3 か 4)、上の行が先。変えない
    specials: 避ける色 (r, g, b) の並び
    返り値: ref と同じ形の uint8。草の無い画素は ref のまま。(0,0)・(0,1) は空（icons.py が書く）
    """
    if ref.shape[0] < 2 * N.SNOW_ROWS * CELL or ref.shape[1] < 10 * CELL:
        raise ValueError(f"手本のシートが小さい: {ref.shape}")
    out = ref.copy()
    for col in (0, 1):
        N.cell_of(out, (0, col))[..., :3] = KEY
    for snowy in (False, True):
        for (row, col), (kind, arg, slope) in JOBS.items():
            cell = N.cell_of(out, (row + N.SNOW_ROWS * snowy, col))
            cell[..., :3] = paint(cell[..., :3].copy(), kind, arg, slope, snowy, name, specials)
    return out
