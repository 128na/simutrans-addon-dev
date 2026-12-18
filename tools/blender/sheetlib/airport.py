"""空港の way（air。誘導路・誘導路の路肩・エプロン）のシート（AMI。ADR 0025）。

元は pak256（128-bit-net/pak256）の `objects/airport/draw_airport_large.py`（MIT。同じ著作者）の形の関数。
地面に塗る印だけで、絵は平らな板（舗装・路肩・黄色の線）。縮尺は pak256 と同じ（1 升 = 26.4m。sheet_dims.UNIT_M = 2.64 の 10 単位）。
形は「升の中の点 (u, v) → 色（舗装・路肩・黄色・無し）」の関数で決め、升を細かい格子で見て、同じ色が続く所を 1 枚の四角にまとめる。
u は東、v は南（pak256 と同じ）。つながる辺（n/s/e/w）は way の絵のキーと同じ（cells.exits_of）。

- 大型の誘導路（taxiway）: 3 升の幅の中央の升。幅 44m のうち、中央の升の 26.4m が舗装、両脇の 8.8m ずつは路肩の升が受け持つ。
  直線は黄色の中心線、曲がりは弧（つながる 2 辺の角を中心に半径 0.5 升の黄色の線）、T 字・十字は中心から辺へ線。
  行き止まりと単独は丸めず、升の辺で平らに切る（ユーザーの指示 2026-12-18。pak256 は丸める）。
- 誘導路の路肩（shoulder。side は back = 北・西の脇、front = 南・東の脇）: 舗装を中央の升の側の辺に寄せる路肩の帯（幅 8.8m）。
  内の隅（曲がり）は、つながる向きの反対の 2 辺に帯を敷き、半径 0.30 升の丸みでつなぐ。

- 大型の滑走路（runway。#830）: 3 升の幅の中央の升。舗装 45m。真っすぐは白の中心の破線、端の升（つながる辺が 1 つ）は横断帯・末端の線・番号
  （西の端 09・東の端 27・北の端 18・南の端 36。3×5 の字の表を升の中の色の関数に写した）。滑走路の路肩（rw_shoulder。4 種: 東西の北・南、南北の西・東）は、
  舗装を中央の升の側へ寄せた帯（幅 16.8m。うち 9.3m が滑走路の舗装、残りが路肩）。端の升は横断帯・末端の線・縁の線が続く。
  内の隅は、滑走路の側を滑走路の路肩の幅、もう一方を誘導路の路肩の幅で敷く。

- エプロン（apron。#829）: 升いっぱいのコンクリートの舗装に、1/3 升ごとの目地。誘導線付き（apron_line）は、誘導路と同じ形の黄色の線を重ねる。

斜めの絵・坂の絵は持たない（air の道は坂に敷けない。pak256 の空港と同じ）。雪の絵は、舗装・路肩・線の色を雪の色にしたもの
（路肩は雪、舗装は雪をかぶった暗い色、黄色の線は薄れた色）。
"""
import math
import os

from sheet_rows import SIDEWALK_SNOW_ROWS  # 雪の絵の行のずらし（歩道と同じ。dat を書く側も同じ定義を読む）

from . import sheetlib as _s
from .cells import ROAD_CY, _ground_mask, exits_of, make_sheet, render_cell, save_own_mask, spread_rows
from .core import ONLY, TILE, clear_models, make_material, mesh_object, named_materials, noisy_material, set_anchor

N, E, S, W = 1, 2, 4, 8
_BIT = {"n": N, "e": E, "s": S, "w": W}
ARMS = (N, E, S, W)
OPP = {N: S, S: N, E: W, W: E}

RW_IN = 9.3 / 26.4  # 路肩の升に入る滑走路の舗装の幅（45m − 26.4m の半分。升）
RW_W = 16.8 / 26.4  # 滑走路の路肩の升の舗装の幅（60m − 26.4m の半分。升）
TX_W = 8.8 / 26.4  # 誘導路の路肩の升に入る舗装の幅（誘導路の舗装 44m − 26.4m の半分。升）
FILLET = 0.30       # 内の隅の丸みの半径（升）
LINE = 0.014        # 黄色の線の幅の半分（升）

GRID = 200          # 升を縦横に分ける数（1 区画 = 0.05 単位。128 では 1px 未満）
PLANE_Z = 0.02      # 板の高さ（地面の上）

ASPHALT, SHOULDER, YELLOW, WHITE = "asphalt", "shoulder", "yellow", "white"
CONCRETE, JOINT = "concrete", "joint"  # エプロンの舗装と、コンクリートの目地（#829）
JOINTS = 3  # 目地は 1/3 升ごと（約 8.8m。pak256 と同じ）
JOINT_W = 0.012  # 目地の幅の半分（升）
# 材質（線形の RGB）。夏は pak256 の色（舗装 78,78,82・路肩 152,150,144・線 232,196,48）に合わせる。
# 雪: 路肩は雪の色（歩道・道路と同じ _SNOW に近い値）、舗装は雪をかぶって明るい青灰、線は薄れた黄
_RGB = {
    False: {ASPHALT: (0.077, 0.077, 0.084), SHOULDER: (0.314, 0.305, 0.287), YELLOW: (0.807, 0.552, 0.030)},
    True: {ASPHALT: (0.50, 0.54, 0.60), SHOULDER: (0.90, 0.93, 0.97), YELLOW: (0.62, 0.50, 0.16)},
}
# エプロン（コンクリート。pak256 は 170,168,160・目地 146,144,138）。雪は舗装より明るい雪をかぶった灰色、目地はその少し暗い色
_RGB[False].update({CONCRETE: (0.402, 0.392, 0.352), JOINT: (0.288, 0.279, 0.254)})
_RGB[True].update({CONCRETE: (0.66, 0.70, 0.76), JOINT: (0.50, 0.54, 0.60)})
# 滑走路の白線・番号（#830。pak256 は 228,228,224）。雪は雪の路肩（0.90 台）より明るい白（舗装の青灰の上で読めるように）
_RGB[False][WHITE] = (0.776, 0.776, 0.745)
_RGB[True][WHITE] = (0.97, 0.98, 1.00)


def arms(r):
    return [b for b in ARMS if r & b]


def dist_from(side, u, v):
    """side の辺からの距離（升）"""
    return {N: v, S: 1 - v, W: u, E: 1 - u}[side]


def is_corner(r):
    a = arms(r)
    return len(a) == 2 and r not in (N | S, E | W)


def taxiway_colour(r, u, v):
    """大型の誘導路の中央の升の色。r はつながる辺の和"""
    a_ = arms(r)
    if not a_:
        return ASPHALT  # 単独は升いっぱいの舗装（丸めない。道路の端と同じに平らに切る）
    if len(a_) == 1:
        b = a_[0]
        t = dist_from(b, u, v)
        c = u if b in (N, S) else v
        if t <= 0.5:
            return YELLOW if abs(c - 0.5) < LINE else ASPHALT
        return ASPHALT  # 行き止まりは升の辺で平らに切る（丸めない。pak256 は丸める）
    if is_corner(r):
        cu = 1.0 if r & E else 0.0
        cv = 0.0 if r & N else 1.0
        rho = math.hypot(u - cu, v - cv)
        if rho > 1.0 + TX_W:
            return None  # 外の角を丸める
        if rho > 1.0:
            return SHOULDER  # 外側の路肩の幅だけ弧を広げる（路肩の端の升とつながる。pak256 #613）
        return YELLOW if abs(rho - 0.5) < LINE else ASPHALT
    if r == N | S:
        return YELLOW if abs(u - 0.5) < LINE else ASPHALT
    if r == E | W:
        return YELLOW if abs(v - 0.5) < LINE else ASPHALT
    for b in a_:  # T 字・十字: 中心から、つながる辺へ線
        t = dist_from(b, u, v)
        c = u if b in (N, S) else v
        if t <= 0.5 and abs(c - 0.5) < LINE:
            return YELLOW
    return ASPHALT


def _inner_side(side, axis_ns):
    """真っすぐの路肩で、舗装を寄せる辺（中央の升の側）。back = 北・西の脇の升、front = 南・東の脇の升"""
    if side == "back":
        return E if axis_ns else S
    return W if axis_ns else N


def shoulder_colour(side, r, u, v):
    """誘導路の路肩の升の色。端は升の辺で直角に切る"""
    a_ = arms(r)
    if is_corner(r):
        s1, s2 = OPP[a_[0]], OPP[a_[1]]
        a, b = dist_from(s1, u, v), dist_from(s2, u, v)
        paved = a < TX_W or b < TX_W or (a < TX_W + FILLET and b < TX_W + FILLET and
                                         (a - (TX_W + FILLET)) ** 2 + (b - (TX_W + FILLET)) ** 2 >= FILLET ** 2)
        return SHOULDER if paved else None
    if not a_:
        return None
    if len(a_) >= 3:
        axis_ns = (r & (N | S)) == (N | S)
    else:
        axis_ns = bool(r & (N | S))
    return SHOULDER if dist_from(_inner_side(side, axis_ns), u, v) < TX_W else None


def outer_colour(side, r, u, v):
    """誘導路の曲がりの外側の路肩の端（pak256 #613）。つながる向きが 1 つの升で、曲がりの升は、その升の脇にある（腕の先は路肩の 1 升目）。
    曲がりの内側の角を中心に、半径 1 升 + 路肩の幅の弧で、路肩の帯（中央の升の側の辺から TX_W）をつなぐ。
    つながる向きが 1 つでない升は、ふつうの誘導路の路肩と同じ"""
    a_ = arms(r)
    if len(a_) != 1:
        return shoulder_colour(side, r, u, v)
    a = a_[0]
    axis_ns = a in (N, S)
    inner = _inner_side(side, axis_ns)  # 中央の升の側の辺
    if axis_ns:
        cu, cv = (2.0 if inner == E else -1.0), (0.0 if a == N else 1.0)
    else:
        cu, cv = (1.0 if a == E else 0.0), (2.0 if inner == S else -1.0)
    if dist_from(inner, u, v) < TX_W and math.hypot(u - cu, v - cv) <= 1.0 + TX_W:
        return SHOULDER
    return None


# ---- 大型の滑走路（#830。pak256 の runway_colour・number_colour・shoulder_colour の rwsh） ----

# 3 × 5 の数字（上の行から。1 = 塗る）。滑走路の番号 09・27・18・36 に要る字だけ
DIGITS = {
    "0": ["111", "101", "101", "101", "111"],
    "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"],
    "3": ["111", "001", "111", "001", "111"],
    "6": ["111", "100", "111", "101", "111"],
    "7": ["111", "001", "010", "010", "010"],
    "8": ["111", "101", "111", "101", "111"],
    "9": ["111", "101", "111", "001", "111"],
}
NUMBER = {W: "09", E: "27", N: "18", S: "36"}  # 端の升の開いた辺 → 着く向きの番号（磁方位の 10 度単位。北が 360）
LEFT = {W: N, E: S, N: E, S: W}                 # 着く向きから見た左の辺（開いた辺 → 左の辺）
NUM_T0, NUM_T1 = 0.70, 0.95                      # 番号の下と上（開いた辺からの距離。升）
NUM_W, NUM_GAP = 0.13, 0.05                      # 1 字の幅、字の間（升）


def number_colour(open_side, u, v):
    """端の升の番号。字の下が開いた辺（末端）の側、上が滑走路の中の側"""
    t = dist_from(open_side, u, v)
    if not NUM_T0 <= t < NUM_T1:
        return None
    left = dist_from(LEFT[open_side], u, v)
    x0 = 0.5 - NUM_W - NUM_GAP / 2
    for i, ch in enumerate(NUMBER[open_side]):
        lx = left - (x0 + i * (NUM_W + NUM_GAP))
        if 0 <= lx < NUM_W:
            col = int(lx / NUM_W * 3)
            row = 4 - int((t - NUM_T0) / (NUM_T1 - NUM_T0) * 5)
            if DIGITS[ch][row][col] == "1":
                return WHITE
    return None


def runway_colour(r, u, v):
    """大型の滑走路の中央の升の色"""
    a_ = arms(r)
    if not a_:
        return ASPHALT if abs(u - 0.5) < 0.4 and abs(v - 0.5) < 0.4 else None
    through_ns = (r & (N | S)) == (N | S)
    through_ew = (r & (E | W)) == (E | W)
    if len(a_) == 1:
        side = OPP[a_[0]]
        t = dist_from(side, u, v)
        c = u if side in (N, S) else v
        if 0.12 <= t < 0.55 and 0.04 <= c < 0.96 and int((c - 0.04) / 0.0767) % 2 == 0:
            return WHITE  # 横断帯
        if 0.60 <= t < 0.66:
            return WHITE  # 末端の線
        return number_colour(side, u, v) or ASPHALT
    if (through_ns or (not through_ew and r & (N | S))) and abs(u - 0.5) < 0.02 and (v * 3) % 1 < 0.5:
        return WHITE  # 中心の破線
    if (through_ew or (not through_ns and r & (E | W))) and abs(v - 0.5) < 0.02 and (u * 3) % 1 < 0.5:
        return WHITE
    for b in a_:  # 脇の誘導路へ出る黄色の線（T 字）
        if (b in (N, S) and through_ew) or (b in (E, W) and through_ns):
            t = dist_from(b, u, v)
            c = u if b in (N, S) else v
            if t < 0.5 and abs(c - 0.5) < LINE:
                return YELLOW
    return ASPHALT


def rw_shoulder_colour(axis, side, r, u, v):
    """滑走路の路肩の升の色。axis は "ns"・"ew"（滑走路の向き）、side は back（北・西）か front（南・東）"""
    a_ = arms(r)
    if is_corner(r):
        # 内の隅: つながる向きの反対の 2 辺に帯を敷き、丸みでつなぐ。滑走路の側（物の向きで決まる辺）は滑走路の路肩の幅、もう一方は誘導路の路肩の幅
        s1, s2 = OPP[a_[0]], OPP[a_[1]]
        if s2 in ((E, W) if axis == "ns" else (N, S)):
            s1, s2 = s2, s1
        w1, w2 = RW_W, TX_W
        a, b = dist_from(s1, u, v), dist_from(s2, u, v)
        paved = a < w1 or b < w2 or (a < w1 + FILLET and b < w2 + FILLET and
                                     (a - (w1 + FILLET)) ** 2 + (b - (w2 + FILLET)) ** 2 >= FILLET ** 2)
        if not paved:
            return None
        if a < RW_IN:
            if RW_IN - 0.045 <= a < RW_IN - 0.015 and b >= w2:
                return WHITE  # 縁の線（誘導路の路肩の帯で切れる）
            return ASPHALT
        return SHOULDER
    if not a_:
        return None
    d = dist_from(_inner_side(side, axis == "ns"), u, v)
    if d >= RW_W:
        return None
    end = len(a_) == 1
    t = dist_from(OPP[a_[0]], u, v) if end else 1.0  # 開いた端からの距離
    if d < RW_IN:
        if end and 0.12 <= t < 0.55 and d < RW_IN - 0.05 and int((d + 0.01) / 0.07) % 2 == 0:
            return WHITE  # 横断帯（ピアノの鍵盤）
        if end and 0.60 <= t < 0.66:
            return WHITE  # 末端の線
        if RW_IN - 0.045 <= d < RW_IN - 0.015 and (not end or t >= 0.60):
            return WHITE  # 縁の線
        return ASPHALT
    return SHOULDER


def apron_colour(u, v):
    """エプロンの舗装（升いっぱい）。目地を 1/3 升ごとに入れる（pak256 の apron_colour）"""
    for t in (u, v):
        f = (t * JOINTS) % 1
        if f < JOINT_W or f > 1 - JOINT_W:
            return JOINT
    return CONCRETE


def apron_line_colour(r, u, v):
    """誘導線付きのエプロン: エプロンの舗装に、大型の誘導路と同じ形の黄色の線を重ねる。どこにもつながらない升は線なし"""
    if r and taxiway_colour(r, u, v) == YELLOW:
        return YELLOW
    return apron_colour(u, v)


KINDS = {
    "runway": lambda side: (lambda r, u, v: runway_colour(r, u, v)),
    "rw_shoulder": lambda side: (lambda r, u, v: rw_shoulder_colour(side[0], side[1], r, u, v)),  # side は (axis, side)
    "apron": lambda side: (lambda r, u, v: apron_colour(u, v)),
    "apron_line": lambda side: (lambda r, u, v: apron_line_colour(r, u, v)),
    "outer": lambda side: (lambda r, u, v: outer_colour(side, r, u, v)),
    "taxiway": lambda side: (lambda r, u, v: taxiway_colour(r, u, v)),
    "shoulder": lambda side: (lambda r, u, v: shoulder_colour(side, r, u, v)),
}


def mesh_of(colour_fn, r):
    """色の関数 → {色: (頂点, 面)}。格子の行ごとに同じ色が続く所を 1 枚の四角にまとめる（板の上面だけ）"""
    out = {}
    g = GRID
    for j in range(g):
        v = (j + 0.5) / g
        y1 = (0.5 - j / g) * TILE
        y0 = (0.5 - (j + 1) / g) * TILE
        i = 0
        while i < g:
            c = colour_fn(r, (i + 0.5) / g, v)
            k = i + 1
            while k < g and colour_fn(r, (k + 0.5) / g, v) == c:
                k += 1
            if c is not None:
                x0, x1 = (i / g - 0.5) * TILE, (k / g - 0.5) * TILE
                verts, faces = out.setdefault(c, ([], []))
                n = len(verts)
                verts += [(x0, y0, PLANE_Z), (x1, y0, PLANE_Z), (x1, y1, PLANE_Z), (x0, y1, PLANE_Z)]
                faces.append((n, n + 1, n + 2, n + 3))
            i = k
    return out


# 質感: 各色を、色の幅（暗い色・明るい色）をノイズで混ぜた材質にする（AMI の道路の路面と同じ noisy_material。粒とむら）。
# 幅は基準の色の倍率（暗い色・明るい色。舗装は大きめ、路肩・黄線は小さめ。AMI の道路の路面は 2.2 倍の幅）。粒の細かさ 60 は AMI の道路と同じ
_GRAIN = {WHITE: (0.88, 1.08), ASPHALT: (0.55, 1.55), SHOULDER: (0.78, 1.25), YELLOW: (0.85, 1.10), CONCRETE: (0.80, 1.20), JOINT: (0.85, 1.10)}


def _material(snow, c):
    rgb = _RGB[snow][c]
    k_lo, k_hi = _GRAIN[c]
    lo, hi = tuple(x * k_lo for x in rgb), tuple(min(1.0, x * k_hi) for x in rgb)
    name = "airport_" + ("snow_" if snow else "") + c
    return lambda: noisy_material(name, lo, hi, scale=60, rough=0.9, ramp=(0.42, 0.58))


def _build(colour_fn, r, snow):
    for c, (verts, faces) in mesh_of(colour_fn, r).items():
        mesh_object("airport_" + c, verts, faces, make_material(_material(snow, c), c))


# セル（行, 列）→ 名前。位置は歩道・線路の way と同じ（ami_dat.py の IMAGES）。斜め・坂は無い
_CELLS = {
    (0, 2): "ns", (0, 3): "ew", (0, 5): "s", (0, 6): "w", (0, 7): "n", (0, 8): "e", (0, 9): "single",
    (2, 5): "curve_sw", (2, 6): "curve_nw", (2, 7): "curve_ne", (2, 8): "curve_se",
    (3, 5): "nse", (3, 6): "new", (3, 7): "nsw", (3, 8): "sew", (3, 9): "nsew",
}
AIRPORT_RISE = 2  # 持ち分を上へ広げる行数（板は薄い。縁の画素の余り）


def _jobs():
    jobs = dict(_CELLS)
    if ONLY:
        jobs = {k: v for k, v in jobs.items() if v in ONLY + ("ns",)}
    return jobs


def _mask_of(name):
    r = 0
    for ch in exits_of(name):
        r |= _BIT[ch]
    return r


def _own(cname):
    m = spread_rows(_ground_mask(None, None, ROAD_CY), up=AIRPORT_RISE)
    save_own_mask(os.path.join(_s.WORK, cname + "_own.png"), m)


def airport_sheet(sheet, kind, side=None, label="A", style="road"):
    """空港の way のシート。夏の絵は行 0〜3、雪の絵は行 SIDEWALK_SNOW_ROWS 下。アイコン（0,0）・カーソル（0,1。南北の直線）は仮の絵。
    kind は "runway"（大型の滑走路）・"rw_shoulder"（滑走路の路肩。side は (axis, side) = ("ew", "back") など）・"taxiway"（大型の誘導路）・"shoulder"（誘導路の路肩。side は "back"・"front"）・"outer"・"apron"（エプロン）・"apron_line"（誘導線付きのエプロン）"""
    fn = KINDS[kind](side)
    with named_materials(None):
        set_anchor(ROAD_CY)  # 道路・歩道と同じ（dat のオフセット -64,-32）
        cells = {}
        for is_snow, dr in ((False, 0), (True, SIDEWALK_SNOW_ROWS)):
            for (row, col), name in _jobs().items():
                cname = f"{sheet}_{'snow_' if is_snow else ''}{name}"
                clear_models()
                _build(fn, _mask_of(name), is_snow)
                cells[(row + dr, col)] = render_cell(cname)
                _own(cname)
        clear_models()
        _build(fn, N | S, False)
        cells[(0, 0)] = _s.render_icon(sheet + "_icon", 0.5, shift=(-0.14, 0.2), label=label, style=style)
        cells[(0, 1)] = cells[(0, 2)]
        make_sheet(cells, 2 * SIDEWALK_SNOW_ROWS, 10, os.path.join(_s.SRC, sheet + ".png"))
