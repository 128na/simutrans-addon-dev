"""傷んだ路面と路肩の草の絵（#1517）。一般道路の上に重ねる路面軌道の道具の way（catalog.ROAD_WEARS）のシートを、画素の逆投影で塗る。

Blender の形は作らない（numpy だけ。画像の読み書きは呼び出し側）。セルの並び・画素と地面の対応は sheetlib の narrow_road.py と同じ。
塗るのは傷みと草の画素だけで、残りは透明（下の道路がそのまま見える）。手本のシート（一般道路）から、白線の画素と舗装の色を読む。

- 雪の絵のひびは、手本の除雪された路面の中だけに描き、雪の手前で薄くして終わらせる（#1607）。1 マスの絵のひびは夏の絵の中央の小さな範囲だけで、雪の絵には描かない
- 薄れた白線: 白線の画素を、舗装の色へ細かいむらで近づける。1 マスに数か所の大きな切れ目を作ると、続けて敷いたときに中央線が破線に見える。
  むらは画面で数 px の細かさだけにして、線は薄いまま続かせる
- ひび: 道に沿う細い線。直線の長いひびは周期 10（1 マス）の揺れにして、マスの境をまたいで続かせる（境ごとの切れ目を作らない）
- 路肩の砂と縁の欠け: 外の縁ほど濃い、砂と土。雪の絵では路肩が雪なので描かない
- 草: 白線の外の路肩だけ。株の大きさと間をふぞろいにし、帯にしない。雪の絵は、数を減らした枯れ草の茎
- 半透明の物（#1674。catalog の see_through）は路面も白線も描かず、ひびと縁の明るい線だけを半透明で描く。どの道路にも重ねられるように、
  道の中心から REACH 以内（pak128 の土の道の半幅が約 2.8）に収める。濃さは 32 分の段（画面の色が緑に寄らない段を選ぶ。docs/reference/pak-image-color.md）
- 1 タイルだけの絵（[-]）は、下の道路がどの形か分からない（直線の道路に 1 マスだけ重ねると出る）ので、どの形でも合う物（車線の中のひびと、
  四隅の草）だけを描く。白線は触らない。斜め・曲がりの道に 1 マス重ねたときは、夏の絵の中央のひびが道の外へ出ることがある
"""
import zlib

import numpy as np
from sheetlib import narrow_road as N

CELL, HALF, KEY = N.CELL, N.HALF, N.KEY
COLS = 15                      # 一般道路のシートと同じ列の数（列 10〜14 は分岐の絵）
LINE = 3.37                    # 路側線の中心（道の中心からの距離）
RISE = 7                       # 草がタイルの上へはみ出してよい画素の数
S = 4                          # 草を描く細かさ（1 画素を S×S の点で塗る）

# セル → (形, 向き, 坂)。narrow_road の並びに、近い斜めと分岐の絵を足す（向きは道路の dat の並びと同じ）
JOBS = dict(N.JOBS)
JOBS.update({(2, 4): ("close", "nw se", None), (2, 9): ("close", "sw ne", None)})
JOBS.update({(_r, 10 + _i): ("junction", _a, None) for _r in (2, 3) for _i, _a in enumerate(("nse", "new", "nsw", "sew", "nsew"))})

# paint = 残る白線の濃さの平均、rough = そのむら、chip = 塗料がほぼ剝げた粒の割合、long = 続くひびの位置、short = 短いひびの数、
# cross = 横切るひびの数、sand = 路肩の砂の濃さ、bite = 縁の欠けの深さ（地面の長さ）
WEAR = {
    "light": dict(paint=0.74, rough=0.10, chip=0.05, long=(-0.62,), short=3, cross=0, sand=0.30, bite=0.22),
    "heavy": dict(paint=0.47, rough=0.13, chip=0.13, long=(-0.70, 2.15), short=6, cross=1, sand=0.50, bite=0.50),
}
# n = 辺 1 本（10）の株の数、size = 株の大きさの範囲、tip = 交差点などの角の株の数
WEEDS = {
    "sparse": dict(n=8, size=(0.35, 0.95), tip=2),
    "dense": dict(n=14, size=(0.40, 1.15), tip=3),
}
SNOW_WEEDS = 0.38              # 雪の絵の株の数（夏との比）

# 半透明のひび: WEAR と同じ long・short・cross。main・hair・lip・short_lip は濃さの段（n/32）。
# 淡い汚れの面は置かない（段の粗い面が、灰の道で点々の模様に見えた）。
# 重い版に横切るひび（cross）と枝（branch）は置かない（くの字の頭と横棒がつながり、路面表示の矢印に見えた）。
# 短いひびの横の位置（lanes）は、長いひびから離す（重なると三角の形になる。3.5 は描かない）。長いひびのうねり（wave）も小さくする（くの字に曲がると矢印に見える）
CRACKS = {
    "light": dict(long=(-0.62,), short=3, cross=0, main=13, hair=10, lip=7, short_lip=0),
    "heavy": dict(long=(-0.70, 1.60), short=8, cross=0, branch=0, wave=0.09, lanes=(-2.15, 3.5, 0.45, -1.45, 1.05, 3.5, 2.4, 3.5), main=13, hair=10, lip=19, short_lip=14),
}
REACH = 2.5                       # 半透明の物を置く、道の中心からの距離
END_REACH = 2.0                   # 行き止まりで、道のつながらない側へ出る距離（土の道・里道の端は丸い）
GLINT = (160, 160, 160)           # ひびの縁の明るい線の色（RGB343 で無彩色になる値）
SNOW_SEE = 0.5                    # 雪の絵の濃さ（夏との比）
CRACK, HAIR, LIP = 16, 24, 56         # 続くひび・短いひび・ひびの下の縁の明るさ
# 1 マスの絵のひびを置く範囲（地面の |X|・|Y| の上限）。直線（南北・東西）・T 字・十字の車線の中に入る大きさ
SINGLE_BOX = 2.0
SNOW_EDGE = 90                        # 雪の絵の手本で、これより明るい画素（道の中心より外）は雪とそのぼかし
FADE = (1, 3)                         # (描かない段, 濃さが戻る段)。1 段は雪の縁から縦 1px・横 3px で、2 段は描かず、次の 2 段を 1/3・2/3 にする
PAINT = np.array((226, 224, 214))                # すり減った塗料（新しい白よりわずかに黄ばむ）
SOIL = np.array(((92, 82, 62), (108, 98, 74), (78, 70, 54)))
GREENS = np.array(((66, 98, 38), (76, 110, 42), (58, 88, 36), (84, 116, 46), (70, 100, 44)))
STRAW = np.array(((132, 128, 74), (118, 116, 66)))
DEAD = np.array(((160, 146, 114), (142, 128, 100), (176, 164, 134), (152, 142, 116)))


def _rng(*key):
    """名前ごとに決まる乱数（どの機械でも同じ）"""
    return np.random.default_rng(zlib.crc32(repr(key).encode()))


def _fine(seed, near, far):
    """画面で near〜far px の周期のむら"""
    return N.make_noise(seed, 1 / far, 1 / near, N.screen_wave, 36)


GRIT = _fine(1517, 2.4, 6.5)     # 白線の擦れ
SPOT = _fine(1518, 2.4, 5.0)     # 塗料の剝げた粒・砂の粒
SOFT = _fine(1519, 7, 22)        # 砂のたまり・縁の欠け
SOFT2 = _fine(1520, 5, 14)


def ground(slope):
    """セルの画素の地面の座標（256×256 の X, Y）"""
    s = N.SUB
    return tuple(v.reshape(CELL, s, CELL, s).mean((1, 3)) for v in N.unproject(slope, (0, CELL, 0, CELL)))


def to_px(x, y, slope):
    z = 0.0
    if slope:
        gx, gy, k = slope
        z = 16 * k * (0.5 + (gx * x + gy * y) / 10)
    return 128 + 6.4 * (x + y), 128 + 3.2 * (x - y) - z


def _corner(arg):
    return (1 if "e" in arg else -1), (1 if "n" in arg else -1)


# ---------------------------------------------------------------- 路肩の縁

def edges(kind, arg):
    """舗装の外の縁: [(端 a, 端 b, 内への向き, a の端が隣へ続くか, b の端が続くか)] と、角の先 [(角, 内への向き)]"""
    side = {"n": ((-HALF, HALF), (HALF, HALF), (0, -1), "w", "e"), "s": ((-HALF, -HALF), (HALF, -HALF), (0, 1), "w", "e"),
            "e": ((HALF, -HALF), (HALF, HALF), (-1, 0), "s", "n"), "w": ((-HALF, -HALF), (-HALF, HALF), (1, 0), "s", "n")}
    r2 = np.sqrt(0.5)
    if kind in ("diag", "close"):
        lines, tips = [], []
        for a in arg.split():
            cx, cy = _corner(a)
            lines.append(((-cy * HALF, cx * HALF), (cy * HALF, -cx * HALF), (cx * r2, cy * r2), False, False))
            tips.append(((cx * HALF, cy * HALF), (-cx, -cy)))
        return lines, tips
    exits = {"straight": arg, "end": "ns" if arg in "ns" else "ew", "single": "nsew"}.get(kind, arg)
    lines = [(*side[d][:3], side[d][3] in exits, side[d][4] in exits) for d in "nwse" if d not in exits]
    tips = [((sx * HALF, sy * HALF), (-sx, -sy)) for a, b, sx, sy in (("n", "e", 1, 1), ("n", "w", -1, 1), ("s", "e", 1, -1), ("s", "w", -1, -1))
            if a in exits and b in exits]
    return lines, tips


def edge_depth(kind, arg, x, y):
    """舗装の外の縁からの深さ（縁が 0）"""
    lines, tips = edges(kind, arg)
    far = np.full(x.shape, 9.0)
    for a, _, n, _, _ in lines:
        d = (x - a[0]) * n[0] + (y - a[1]) * n[1]
        far = np.minimum(far, np.where(d > -0.02, np.maximum(d, 0), 9.0) if kind == "close" else np.maximum(d, 0))
    for c, _ in tips:
        far = np.minimum(far, np.hypot(x - c[0], y - c[1]))
    return far


# ---------------------------------------------------------------- ひび

def _road_point(kind, arg, t, v):
    """道に沿う位置 t（-5〜5）と横の位置 v の地面の座標"""
    if kind == "curve":
        cx, cy = _corner(arg)
        a, r = (t + HALF) / 10 * np.pi / 2, HALF + v
        return cx * (HALF - r * np.cos(a)), cy * (HALF - r * np.sin(a))
    if kind == "diag":
        cx, cy = _corner(arg)
        p, q = (HALF + v) / 2, t / 2
        return cx * (HALF - p - q), cy * (HALF - p + q)
    return (v, t) if arg in ("ns", "n", "s") else (t, v)


def crack_lines(kind, arg, k, name):
    """1 セルのひび（道の座標の折れ線 (t の並び, v の並び)）"""
    r = _rng(name, "crack", kind, "ns" if arg in ("n", "s") else "ew" if arg in ("e", "w") else arg)
    out = []
    through = kind in ("straight", "end")
    for v0 in k["long"]:
        t = np.linspace(-HALF, HALF, 61)
        if not through:
            t = t[8:-8]
        wave = sum(r.uniform(0.4, 1) / h ** 0.8 * np.sin(2 * np.pi * (h * t / 10 + r.random())) for h in (2, 3, 5, 7, 11))
        out.append((t, v0 + k.get("wave", 0.20) * wave))
    lanes = np.array(k.get("lanes", (-2.5, 2.3, 0.85, -1.75, 1.6, -2.95, 2.95, -1.2)))
    r.shuffle(lanes)
    n = k["short"]
    slots = r.permutation(n)
    for i in range(n):
        size, mid = r.uniform(1.6, 4.2), -4.4 + 8.8 * (slots[i] + r.uniform(0.15, 0.85)) / n
        t = np.linspace(max(-4.7, mid - size / 2), min(4.7, mid + size / 2), max(4, int(size / 0.4)))
        v = lanes[i] + r.uniform(-0.15, 0.15) + np.cumsum(r.uniform(-0.09, 0.09, len(t))) + r.uniform(-0.05, 0.05) * (t - mid)
        out.append((t, v))
        if r.random() < k.get("branch", 0.35):                 # 斜めに分かれる枝
            j, s = r.integers(1, len(t) - 1), r.choice((-1, 1))
            bt = t[j] + r.choice((-1, 1)) * np.linspace(0, r.uniform(0.8, 1.4), 4)
            out.append((bt, v[j] + s * np.linspace(0, r.uniform(0.3, 0.5), 4) + np.r_[0, r.uniform(-0.06, 0.06, 3)]))
    for i in range(k["cross"]):                                # 横切る短いひび。車線の中だけで、線はまたがない
        t0, v0 = -3.4 + 6.8 * (i + r.uniform(0.1, 0.9)) / k["cross"], r.choice((-1, 1)) * r.uniform(1.2, 2.1)
        w = r.uniform(0.8, 1.4)
        v = np.linspace(v0 - w / 2, v0 + w / 2, 5)
        out.append((t0 + np.cumsum(r.uniform(-0.2, 0.2, 5)), v))
    return out


def crack_mask(kind, arg, slope, k, name):
    """ひびの画素: (全部, そのうち続くひび)"""
    on, main = np.zeros((CELL, CELL), bool), np.zeros((CELL, CELL), bool)
    if kind in ("junction", "single"):                         # 交差点は両方の向きのひびを、半分ずつ混ぜる
        few = dict(k, long=(), short=max(2, k["short"] - 1))
        ways = [("straight", "ew", q) for q in crack_lines(kind, arg + "e", few, name)[::2]]
        ways += [("straight", "ns", q) for q in crack_lines(kind, arg + "n", few, name)[1::2]]
    elif kind == "close":
        ways = [("diag", a, q) for a in arg.split() for q in crack_lines("diag", a, k, name)]
    else:
        ways = [(kind, arg, q) for q in crack_lines(kind, arg, k, name)]
    for kd, a, (t, v) in ways:
        keep = np.abs(v) < 3.1
        gx, gy = _road_point(kd, a, t, v)
        if kind == "single":                                   # 下の道の形が分からないので、中央の小さな範囲だけ（#1607）
            keep &= (np.abs(gx) <= SINGLE_BOX) & (np.abs(gy) <= SINGLE_BOX)
        px, py = to_px(gx[keep], gy[keep], slope)
        for x0, y0, x1, y1 in zip(px[:-1], py[:-1], px[1:], py[1:]):
            n = max(1, int(np.ceil(max(abs(x1 - x0), abs(y1 - y0)))))
            f = np.arange(n + 1) / n
            at = np.floor(y0 + (y1 - y0) * f).astype(int), np.floor(x0 + (x1 - x0) * f).astype(int)
            on[at] = True
            if len(t) > 40:                                    # crack_lines の続くひび（点が多い）
                main[at] = True
    return on, main


# ---------------------------------------------------------------- 路面の傷み

def shifted(a, j, i):
    return np.roll(a, (j, i), (0, 1))


def pavement(rgb, plain):
    """線の画素に、まわりの舗装の色を借りる: (色, 借りられた画素)"""
    pave, got = rgb.astype(float), plain.copy()
    for j, i in ((3, 0), (-3, 0), (4, 1), (-4, -1), (5, 0), (-5, 0), (0, 5), (0, -5), (7, 0), (-7, 0), (0, 8), (0, -8)):
        ok = shifted(plain, j, i) & ~got
        pave[ok] = shifted(rgb, j, i)[ok]
        got |= ok
    return pave, got


def snow_fade(lum, own, far):
    """雪の絵のひびの濃さ（0〜1）。雪（道の中心から離れた明るい画素）の縁で 0、離れるほど 1。far = 道の中心からの距離"""
    room = ~(own & (lum > SNOW_EDGE) & (far > 1.5))
    depth = np.zeros(lum.shape)
    for _ in range(FADE[0] + FADE[1]):
        for j, i in ((1, 0), (-1, 0), (0, 1), (0, -1), (0, 2), (0, -2)):
            room = room & shifted(room, j, i)
        depth += room
    return np.clip((depth - FADE[0]) / FADE[1], 0, 1)


def paint_wear(out, ref, kind, arg, slope, snowy, k, name):
    """路面の傷みを out（RGBA）に塗る"""
    own = (ref[..., :3] != KEY).any(-1)
    x, y = ground(slope)
    rgb = ref[..., :3].astype(int)
    lum = rgb.mean(-1)
    depth = edge_depth(kind, arg, x, y)
    plain = own & (lum <= 52)
    grit, spot = GRIT(x, y), SPOT(x, y)

    def put(sel, col):
        out[sel, :3] = np.clip(np.rint(col[sel] if np.ndim(col) == 3 else col), 0, 255)
        out[sel, 3] = 255

    if kind != "single":
        line = own & (lum > 56)
        if snowy:                                              # 路肩の雪と、そのぼかしに掛かる路側線は触らない
            line &= (depth > 2.1) & (kind == "junction" or road_distance(kind, arg, x, y) < 2.6)
        pave, got = pavement(rgb, plain)
        dark = np.minimum(pave.mean(-1), 80)                   # 線でない所（地の色など）は使わないので、割り算だけ通す
        share = np.clip((lum - dark) / (255 - dark), 0, 1)    # もとの線の濃さ（縁の混ざった画素は薄いまま）
        left = np.clip(k["paint"] + k["rough"] * grit, 0.16, 0.95)
        left = np.where(spot > np.quantile(spot[own], 1 - k["chip"]), 0.45 * left, left)
        put(line & got, pave + (PAINT - pave) * (share * left)[..., None])
    if not snowy and kind != "single":
        soft, soft2 = SOFT(x, y), SOFT2(x, y)
        # 路肩にたまった砂: 外の縁ほど濃い。粒で散らす
        dust = k["sand"] * N.smooth(1.25, 0.05, depth + 0.16 * soft) * np.clip(0.62 + 0.30 * spot, 0, 1)
        sel = plain & (dust > 0.09)
        put(sel, rgb + (SOIL[1] - rgb) * dust[..., None])
        # 縁の欠け: 舗装の端が浅く欠けて土が出る
        bite = k["bite"] * N.smooth(-0.35, 1.3, soft2 + 0.35 * soft)
        col = SOIL[np.clip(((spot + 1.4) / 0.95).astype(int), 0, 2)]
        put(own & (depth < bite) & (bite > 0.07), col.astype(float))
    if snowy and kind == "single":                             # 雪の曲がり・斜めの道に重ねると、どこに描いても雪に出る（#1607）
        return
    crack, main = crack_mask(kind, arg, slope, k, name)
    crack &= own & (lum <= 100)
    if snowy:
        crack &= plain
    fade = None
    if snowy:
        fade = snow_fade(lum, own, road_distance(kind, arg, x, y))
        crack &= fade > 0
    main_lip = shifted(main, 1, 0)                             # 明るい縁は続くひびだけ。短いひびに付けると、模様の並びが目立つ
    lip = shifted(crack, 1, 0) & ~crack & plain & main_lip & (grit > -0.2)
    shade = np.full(ref.shape[:2] + (3,), float(LIP))
    line = np.where(main & (grit > -0.7), CRACK, HAIR)[..., None] * np.ones(3)
    if fade is not None:                                       # 下の路面の色へ寄せて薄くする
        shade = rgb + (shade - rgb) * fade[..., None]
        line = rgb + (line - rgb) * fade[..., None]
    put(lip, shade)
    put(crack, line)


# ---------------------------------------------------------------- 半透明のひび

def alpha_of(level):
    """濃さの段（32 分の level）になる PNG のアルファ。0 は透明"""
    level = np.asarray(level)
    return np.where(level > 0, 255 - (31 - level) * 8 - 3, 0)


def paint_cracks(out, ref, kind, arg, slope, snowy, k, name):
    """半透明のひびを out（RGBA）に塗る"""
    if snowy and kind == "single":                             # 雪の曲がり・斜めの道に重ねると、どこに描いても雪に出る（#1607）
        return
    own = (ref[..., :3] != KEY).any(-1)
    x, y = ground(slope)
    lum = ref[..., :3].astype(int).mean(-1)
    dist = road_distance(kind, arg, x, y)
    inside = own & (dist < REACH)
    if kind == "end":
        inside &= {"n": y > -END_REACH, "s": y < END_REACH, "e": x > -END_REACH, "w": x < END_REACH}[arg]
    grit, soft, soft2 = GRIT(x, y), SOFT(x, y), SOFT2(x, y)
    scale = 1.0
    if snowy:
        fade = snow_fade(lum, own, dist)
        inside &= fade > 0
        scale = SNOW_SEE * fade

    def put(sel, color, level):
        level = np.rint(np.asarray(level) * scale * np.ones(sel.shape)).astype(int)
        level = np.where(np.isin(level, (8, 16, 24)), level + 1, level)   # この 3 段は本体が粗い近似で混ぜる
        sel = sel & (level > 0)
        out[sel, :3] = color
        out[sel, 3] = alpha_of(level)[sel]

    crack, main = crack_mask(kind, arg, slope, k, name)
    crack &= inside & (~main | (soft2 > -0.25))                # 長いひびは切れ切れにする（続けて敷くと 1 本の黒い線になる）
    lip = shifted(crack, 1, 0) & ~crack & inside & (grit > -0.2)
    long_lip = lip & shifted(main, 1, 0)
    put(lip & ~long_lip, GLINT, k["short_lip"])
    put(long_lip, GLINT, k["lip"])
    put(crack, (0, 0, 0), np.where(main & (grit > -0.7), k["main"], k["hair"]))


# ---------------------------------------------------------------- 草

class Canvas:
    """S 倍の細かさで草の葉を重ねる板"""

    def __init__(self):
        self.rgb = np.zeros((CELL * S, CELL * S, 3))
        self.on = np.zeros((CELL * S, CELL * S), bool)

    def _box(self, x0, y0, x1, y1):
        a, b = max(int(np.floor(x0 * S)), 0), min(int(np.ceil(x1 * S)) + 1, CELL * S)
        c, d = max(int(np.floor(y0 * S)), 0), min(int(np.ceil(y1 * S)) + 1, CELL * S)
        yy, xx = np.mgrid[c:d, a:b]
        return (slice(c, d), slice(a, b)), (xx + 0.5) / S, (yy + 0.5) / S

    def blob(self, x, y, rx, ry, col):
        sl, xx, yy = self._box(x - rx, y - ry, x + rx, y + ry)
        hit = ((xx - x) / rx) ** 2 + ((yy - y) / ry) ** 2 <= 1
        self.rgb[sl][hit] = col
        self.on[sl] |= hit

    def blade(self, x0, y0, x1, y1, w0, w1, low, high):
        """根元 (x0, y0) から先 (x1, y1) への葉。太さと色は先へ向かって変わる"""
        w = max(w0, w1)
        sl, xx, yy = self._box(min(x0, x1) - w, min(y0, y1) - w, max(x0, x1) + w, max(y0, y1) + w)
        dx, dy = x1 - x0, y1 - y0
        f = np.clip(((xx - x0) * dx + (yy - y0) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
        hit = np.hypot(xx - x0 - f * dx, yy - y0 - f * dy) <= (w0 + (w1 - w0) * f) / 2
        self.rgb[sl][hit] = (low + (high - low) * f[..., None])[hit]
        self.on[sl] |= hit

    def flat(self):
        """(色, 塗る画素)"""
        n = self.on.reshape(CELL, S, CELL, S).sum((1, 3))
        rgb = (self.rgb * self.on[..., None]).reshape(CELL, S, CELL, S, 3).sum((1, 3)) / np.maximum(n, 1)[..., None]
        return rgb, n >= 0.42 * S * S


def tuft(c, r, x, y, size, tall):
    """夏の株: 暗い足元から、左右へ開く葉。日は左（南西）から当たる"""
    base = GREENS[r.integers(len(GREENS))].astype(float)
    w = 2.9 * size * r.uniform(0.8, 1.25)
    h = tall * r.uniform(0.75, 1.1)
    c.blob(x, y - 0.35, w * 0.95, 0.55 + 0.5 * size, base * 0.52)
    n = int(4 + 7 * size)
    for i in r.permutation(n):
        s = 2 * (i + r.uniform(0.1, 0.9)) / n - 1              # -1 左 〜 1 右
        up = h * (1 - 0.55 * s * s) * r.uniform(0.6, 1.1)
        col = (STRAW[r.integers(2)] if r.random() < 0.07 else base if r.random() < 0.65 else GREENS[r.integers(len(GREENS))]) * (1.05 - 0.13 * s)
        c.blade(x + 0.55 * w * s, y - 0.1 - 0.3 * r.random(), x + w * s * r.uniform(0.9, 1.3), y - up, 1.25, 0.75, col * 0.66, col * 1.20)


def creep(c, r, x, y, size):
    """株の脇の、地を這う低い草"""
    base = GREENS[r.integers(len(GREENS))] * r.uniform(0.78, 0.98)
    c.blob(x, y, 1.0 + 1.1 * size * r.random(), 0.55 + 0.35 * r.random(), base)


def dead_tuft(c, r, x, y, size, tall):
    """雪の上に先だけ出た枯れ草: 開いた細い茎が数本。同じ形に見えないよう、本数・傾き・長さを大きく変える"""
    n = r.integers(2, 4 + int(5 * size))
    lean = r.uniform(-0.8, 0.8)
    for i in range(n):
        s = r.uniform(-1, 1)
        col = DEAD[r.integers(len(DEAD))].astype(float)
        up = tall * r.uniform(0.45, 1.05)
        c.blade(x + 1.6 * size * s, y - 0.1 + 0.5 * r.random(), x + 2.7 * size * s + lean * up * 0.6, y - up, 0.85, 0.7, col * 0.92, col * 1.08)


def weed_spots(kind, arg, k, name, snowy):
    """株の根元 [(X, Y, 大きさ)]。辺の縁に沿って、間をふぞろいに置く"""
    lines, tips = edges(kind, arg)
    few = SNOW_WEEDS if snowy else 1.0
    out = []
    if kind == "single":
        lines = []
    for i, (a, b, n, go_a, go_b) in enumerate(lines):
        r = _rng(name, "weed", kind, "ns" if arg in ("n", "s") else "ew" if arg in ("e", "w") else arg, i, snowy)
        a, b, n = (np.array(v, float) for v in (a, b, n))
        length = np.hypot(*(b - a))
        share = 0.5 if kind == "close" else 1                  # 近い斜めの中央の帯は、2 本の道の草が同じ所に生える
        count = max(2, int(round(k["n"] * few * share * length / 10)))
        gap = r.gamma(2.6, 1.0, count + 1) + (4.5 if snowy else 1.1)  # ふぞろいの間。大きく固めると、続けて敷いたときに 1 マスに 1 群れの点が並ぶ
        at = np.cumsum(gap)[:-1] / gap.sum()
        lo, hi = 0.34 if go_a else 0.6, 0.34 if go_b else 0.6
        sizes = k["size"][0] + (k["size"][1] - k["size"][0]) * r.random(count) ** 1.7
        for f, size in zip(at, sizes):
            p = a + (b - a) / length * (lo + (length - lo - hi) * f) + n * (0.15 + 1.10 * r.random() ** (0.9 if snowy else 1.8))   # 雪の少ない草は、縁に並べると点線に見えるので散らす
            out.append((*p, size))
    for i, (p, n) in enumerate(tips):
        r = _rng(name, "tip", kind, arg, i, snowy)
        count = r.integers(1, k["tip"] + 1) if not snowy else r.integers(0, 2)
        for _ in range(count):
            q, w = r.uniform(0.25, 0.95, 2)
            out.append((p[0] + n[0] * q, p[1] + n[1] * w, k["size"][0] + 0.3 * r.random()))
    return [q for q in out if beyond_line(kind, arg, np.array(q[0]), np.array(q[1]), 0.25)]


def road_distance(kind, arg, x, y):
    """道の中心からの距離（交差点は近い方の道、近い斜めは近い方の斜め）"""
    if kind == "close":
        return np.minimum(*(N.distance("diag", a, x, y)[0] for a in arg.split()))
    if kind == "single":
        return np.minimum(np.abs(x), np.abs(y))
    if kind == "end":                                          # 一般道路の行き止まりは、端まで直線と同じ絵
        kind, arg = "straight", "ns" if arg in "ns" else "ew"
    return N.distance(kind, arg, x, y)[0]


def beyond_line(kind, arg, x, y, margin):
    """路側線の外（線の中心から margin より外）か。交差点の角の線は、タイルの角を中心にした弧なので、縁からの深さでも見る"""
    out = road_distance(kind, arg, x, y) > LINE + margin
    if kind in ("junction", "single"):
        out &= edge_depth(kind, arg, x, y) < HALF - LINE - margin
    return out


def paint_weeds(out, ref, kind, arg, slope, snowy, k, name):
    """路肩の草を out（RGBA）に塗る"""
    own = (ref[..., :3] != KEY).any(-1)
    c, r = Canvas(), _rng(name, "leaf", kind, arg, slope, snowy)
    spots = [(*to_px(px, py, slope), px, py, size) for px, py, size in weed_spots(kind, arg, k, name, snowy)]
    for sx, sy, px, py, size in sorted(spots, key=lambda q: q[1]):
        # 画面の手前の路肩では、草丈の分だけ道の側へ重なる。白線に掛からない高さで止める
        room = 9.0
        for up in np.arange(1.0, 7.0, 0.5):
            gx, gy = px - up / 6.4, py + up / 6.4              # 画面で up px 上の地面
            if not beyond_line(kind, arg, np.array(gx), np.array(gy), 0.25) and abs(gx) <= HALF and abs(gy) <= HALF:
                room = up - 0.5
                break
        if room < 1.2:
            continue
        if snowy:
            dead_tuft(c, r, sx, sy, size, min(room, 2.2 + 2.6 * size))
            continue
        for _ in range(r.integers(0, 4)):
            creep(c, r, sx + r.uniform(-4.5, 4.5) * size, sy + r.uniform(-0.8, 0.6), size)
        tuft(c, r, sx, sy, size, min(room, 1.6 + 3.3 * size))
    rgb, on = c.flat()
    x, y = ground(slope)
    # 持ち分: タイルの画素と、その上へ RISE 画素。横と下の隣のタイルへは出さない。白線とその内側（斜めの端では隣のタイルの車線）に掛からない
    area = own.copy()
    for j in range(1, RISE + 1):
        area |= shifted(own, -j, 0)
    area &= beyond_line(kind, arg, x, y, 0.25)
    on &= area
    out[on, :3] = np.clip(np.rint(rgb[on]), 0, 255)
    out[on, 3] = 255


# ---------------------------------------------------------------- シート

def make_sheet(wear, weeds, ref, specials, see_through=False):
    """傷みと草のシートを描く。

    wear: WEAR（see_through なら CRACKS）のキーか None（傷みなし）。weeds: WEEDS のキーか None（草なし）
    ref: 手本のシート（一般道路）。uint8 の (行, 列, 3 か 4)、上の行が先
    specials: 避ける色 (r, g, b) の並び
    返り値: uint8 の (8 行, COLS 列, 4)。行 0〜3 が夏、4〜7 が雪。透ける所は KEY の色でアルファ 255（半透明の物の画素はアルファ 1〜254）。(0,0)・(0,1) は空（icons.py が書く）
    """
    out = np.zeros((2 * N.SNOW_ROWS * CELL, COLS * CELL, 4), np.uint8)
    if ref.shape[0] < out.shape[0] or ref.shape[1] < out.shape[1]:
        raise ValueError(f"手本のシートが小さい: {ref.shape}")
    for snowy in (False, True):
        for (row, col), (kind, arg, slope) in JOBS.items():
            pos = (row + N.SNOW_ROWS * snowy, col)
            base, cell = N.cell_of(ref, pos), np.zeros((CELL, CELL, 4), np.uint8)
            if wear and see_through:
                paint_cracks(cell, base, kind, arg, slope, snowy, CRACKS[wear], wear)
            elif wear:
                paint_wear(cell, base, kind, arg, slope, snowy, WEAR[wear], wear)
            if weeds:
                paint_weeds(cell, base, kind, arg, slope, snowy, WEEDS[weeds], weeds)
            cell[..., :3] &= 0xF8                              # ゲームの 8 段にそろえる
            cell[..., :3] = N.avoid_special(cell[..., :3], specials)
            N.cell_of(out, pos)[:] = cell
    out[out[..., 3] == 0] = (*KEY, 255)
    return out
