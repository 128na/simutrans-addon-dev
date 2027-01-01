"""新交通（ami_guideway_*。#1702）の高架の軌道と車両のシートを描く。1 マスに上下 2 本の走行路が入る。寸法は guideway_dims.py（高架駅と同じ値）。

タイルの中心はセルの (128, 159) で、dat の描画位置は -64,-64（pak128 の画素。256 は倍。ロープウェイと同じ）。並び:
    軌道  行 0 夏の奥（全部の部品を持つ）・行 1 夏の手前（手前の側壁の、床より上だけ。車両の足元に重なる）・行 2 雪の奥・行 3 雪の手前。列はロープウェイの索と同じ（ami_dat.ROPEWAY_WAY_COLS）:
          0 ns・1 ew・2 s・3 e・4 n・5 w・6〜9 1 段の坂（北・西・南・東が上）・10〜13 2 段の坂・14 sw・15 nw・16 ne・17 se・
          18 nse・19 nsw・20 new・21 sew・22 nsew・23 アイコン・24 カーソル
    車両  行 0。列 0〜7 が n・w・s・e・nw・sw・se・ne
手前を向く側壁の無い列の行 1・3 は空。アイコンとカーソルのセルは空けておく（icons.py が書く）。
雪: 側壁の上・中央の通路・走行路の外の隙間・車止めに積もり、走行路は除雪して地の色が出る。車両に雪の絵は無い。

形は南北の軌道・南の行き止まり・南西の角・南に枝の出る T 字を描いて回す。線の横の座標 u は、南北の軌道では x、角では南西の隅が負。
"""
import math

import bpy
import guideway_dims as D
import ropeway
import ropeway_models as M
from mathutils import Vector
from sheetlib import core
from sheetlib.depot_model import _prism, box, flat, mottled

# ---- 軌道の寸法（高架駅と共有しない物。座標は guideway_dims.py と同じ）
RUN_W = 0.92              # 走行路の半幅。両脇に暗い溝を残す
GUIDE = (1.05, 0.06)      # 案内軌条の中心（同）と半幅
WALK = 0.74               # 中央の通路の半幅
SLATS = 12                # 通路の格子の横板の数（1 マス）
HANDRAIL = (0.88, 0.05, 0.40)   # 手すりの中心・太さの半分・上面の高さ。太くすると面に見える
GIRDER_W = (1.7, 2.3)     # 桁の下と上の半幅。手前の床版の縁に隠れる幅
END = 4.2                 # 行き止まりの床の端
STOP_Y = 3.4              # 車止め
LAP = 0.06                # 隣のマスへ重ねる長さ（継ぎ目の透け防止）
PILLAR_R = 0.62           # 柱の半径。6 車線道路の右折車線の横の細い分離帯に立つように、足元は広げない
STEP = core.H             # 高さ 1 段

# ---- 高架駅（#1703）と共有する材質。駅が import して同じ物を使える
RUN = mottled("gw_run", (0.66, 0.65, 0.615), 0.03, 2.0, 0.10, stain_scale=0.45)             # 走行路
RUN_WET = mottled("gw_run_wet", (0.36, 0.36, 0.35), 0.04, 2.0, 0.16, stain_scale=0.45)      # 走行路（雪。溶けて濡れた地の色）
GROOVE = flat("gw_groove", (0.125, 0.13, 0.135), 0.9)      # 走行路の間と外の溝
GUIDE_RAIL = flat("gw_guide", (0.27, 0.33, 0.41), 0.6)     # 案内軌条
GRATE = flat("gw_grate", (0.10, 0.11, 0.115), 0.8)        # 中央の通路の床
SLAT = flat("gw_slat", (0.142, 0.154, 0.160), 0.8)        # 通路の格子の横板。床との差を大きくすると線路の枕木に見え、轍より強くなる
RAILING = flat("gw_railing", (0.40, 0.42, 0.44), 0.7)      # 手すり
CAP = flat("gw_cap", (0.92, 0.91, 0.87), 0.8)              # 側壁の天端
FASCIA = mottled("gw_fascia", (0.70, 0.69, 0.65), 0.03, 2.4, 0.06, streak=0.14, streak_scale=2.0)   # 側壁の面
DRIP = mottled("gw_drip", (0.56, 0.55, 0.51), 0.05, 2.4, 0.06, streak=0.16, streak_scale=3.0)       # 側壁の継ぎ目の下の雨だれ
SEAM = flat("gw_seam", (0.36, 0.355, 0.34), 0.9)           # 側壁の継ぎ目
EDGE = flat("gw_edge", (0.47, 0.46, 0.43), 0.9)            # 床版の下の縁（水切り）の陰
SNOW = flat("gw_snow", core.SNOW_RGB, 0.9)                 # 側壁の上・通路・溝の雪

# ---- 軌道だけの材質
CONC = mottled("gw_conc", (0.56, 0.55, 0.515), 0.04, 2.4, 0.04)
UNDER = flat("gw_under", (0.42, 0.41, 0.39), 0.85)
PIER = mottled("gw_pier", (0.84, 0.825, 0.775), 0.04, 2.4, 0.08, streak=0.20, streak_scale=2.0, grime=0.22, grime_z=(-2 * core.H, -2 * core.H + 1.3))
STOP = flat("gw_stop", (0.42, 0.10, 0.06), 0.7)
# ---- 汚し（#1730）。升は同じ絵の繰り返しなので、濃さのむらは升の両端をそろえて継ぎ目を出さない
RUT_U = 0.48              # 轍（タイヤの跡）の中心（走行路の中心から）
RUT_HALF, RUT_CORE_HALF, RUT_SOFT = 0.20, 0.09, 0.07      # 轍の帯・濃い芯の半幅と、縁をぼかす帯の幅
RUT_RGB = (0.30, 0.30, 0.29)        # 轍の中ほどの濃さ（高架駅の制動の黒ずみの端と同じ）
RUT_LEVELS = (-2, -1, 0, 1, 2)      # 濃さのむらの段
RUT_STEP = 0.050                    # むらの 1 段
RUN_RGB = (0.66, 0.65, 0.615)       # 走行路の色
RUT_SNOW = flat("gw_rut_snow", (0.23, 0.235, 0.235), 0.6)    # 雪: 除雪した走行路の、濡れて黒い 2 本
SHINE = flat("gw_guide_shine", (0.62, 0.66, 0.70), 0.5)     # 案内軌条の当たり面
OIL = flat("gw_guide_oil", (0.09, 0.085, 0.075), 0.7)       # 案内軌条の脇の油
JOINT = flat("gw_joint", (0.36, 0.355, 0.34), 0.9)          # 走行路の横の継ぎ目
JOINT_DRIP = flat("gw_joint_drip", (0.56, 0.55, 0.52), 0.9)
STREAK = flat("gw_streak", (0.38, 0.365, 0.31), 0.9)        # 側壁の水の跡
STREAK_DARK = flat("gw_streak_dark", (0.26, 0.25, 0.22), 0.9)
PIER_WET = flat("gw_pier_wet", (0.34, 0.325, 0.28), 0.9)
RUST = flat("gw_rust", (0.165, 0.125, 0.10), 0.9)             # 通路の格子の錆の染み
GAP = flat("gw_gap", (0.04, 0.045, 0.05), 0.9)              # 格子の下へ抜ける暗がり
BOGIE = flat("gwc_bogie", (0.045, 0.045, 0.05), 0.8)


def _mix(a, b, f):
    return tuple(x + (y - x) * f for x, y in zip(a, b))


def _rut_mat(name, rgb):
    return mottled(name, rgb, 0.03, 2.0, 0.10, stain_scale=0.45)


def _rut_tones(level):
    """濃さの段 level の (ぼかしの縁, 帯, 芯) の材質。交わる所は段を使わず RUT_CROSS"""
    band = tuple(c - level * RUT_STEP for c in RUT_RGB)
    return (_rut_mat(f"gw_rut_soft{level}", _mix(band, RUN_RGB, 0.55)), _rut_mat(f"gw_rut{level}", band),
            _rut_mat(f"gw_rut_core{level}", tuple(c * 0.82 for c in band)))


RUT_TONES = {level: _rut_tones(level) for level in RUT_LEVELS}
RUT_CROSS = _rut_mat("gw_rut_cross", _mix(RUT_RGB, RUN_RGB, 0.5))     # 分岐の交わる所は半分の濃さ
SNOW_Z = 0.14             # 床の雪の上面。手すり（下面 0.30）と案内軌条（0.22）より低く
SNOW_IN = 0.96            # 中央の雪の半幅（手すりの足元まで。走行路との間の溝は残す）
SNOW_OUT = D.TRACK + GUIDE[0] + GUIDE[1]    # 外の雪の内の縁（外の案内軌条の外）

# ---------------------------------------------------------------- 線と断面
def straight(u):
    return [(u, -5.0), (u, 5.0)]


def across(u):
    return [(-5.0, u), (5.0, u)]


def corner(u):                    # 南の辺から西の辺へ
    return [(u, -5.0), (-5.0, u)]


def dead_end(u):
    return [(u, -5.0), (u, END)]


def _extend(pts, a, b):
    """折れ線の両端を、線の向きのまま a・b だけ延ばす（向きを変えると、斜めの続きの継ぎ目に明るさの違う縦線が出る）"""
    def out(p, q, d):
        k = d / math.dist(p, q)
        return p[0] + (p[0] - q[0]) * k, p[1] + (p[1] - q[1]) * k
    return [out(pts[0], pts[1], a)] + pts[1:-1] + [out(pts[-1], pts[-2], b)]


def sweep(line, section, a=0, b=0, span=None):
    """断面 [(u, z)] を線 line(u) に沿って押し出す。a・b は端を延ばす長さ、span は線の途中の割合 (t0, t1) の間だけのとき"""
    rails = []
    for u, z in section:
        pts = line(u)
        if span:
            (x0, y0), (x1, y1) = pts[0], pts[-1]
            pts = [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t) for t in span]
        else:
            pts = _extend(pts, a, b)
        rails.append([Vector((x, y, z)) for x, y in pts])
    n, m = len(section), len(rails[0])
    vs = [rails[i][k] for k in range(m) for i in range(n)]
    fs = [tuple(range(n)), tuple(range(n * (m - 1), n * m))[::-1]]
    fs += [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(m - 1) for i in range(n)]
    return vs, fs


def rect(u0, u1, z0, z1):
    return [(u0, z0), (u1, z0), (u1, z1), (u0, z1)]


# ---------------------------------------------------------------- 部品。札: b 奥の絵・w:<外向きの角度> 側壁・x 影だけ落とす物・thin 影を落とさない細い線
def deck(m, line, a, b, tag="b"):
    m.add(tag, CONC, sweep(line, rect(-D.HALF, D.HALF, -D.SLAB, 0), a, b))
    lo, hi = GIRDER_W
    m.add(tag, UNDER, sweep(line, [(-lo, -D.GIRDER), (lo, -D.GIRDER), (hi, -D.SLAB), (-hi, -D.SLAB)], a, b))


def track(m, line, c, a, b):
    """走行路 1 本。c は中心の u"""
    run(m, line, c, a, b)
    for s in (-1, 1):
        u = c + s * GUIDE[0]
        m.add("thin", GUIDE_RAIL, sweep(line, rect(u - GUIDE[1], u + GUIDE[1], 0, D.RUN_Z + 0.10), a, b))
        m.add("thin", SHINE, sweep(line, rect(u - 0.05, u + 0.05, D.RUN_Z + 0.10, D.RUN_Z + 0.115), a, b))
        o = c + s * (GUIDE[0] - 0.16)
        m.add("thin", OIL, sweep(line, rect(o - 0.05, o + 0.05, D.RUN_Z, D.RUN_Z + 0.008), a, b))


def run(m, line, c, a, b, lift=0.0, cross=False):
    """走行路の明るい帯と轍。lift は、分岐で重なる 2 本の高さをずらす量。cross は交わる所（轍を薄くする）"""
    m.add("b", RUN_WET if m.snow else RUN, sweep(line, rect(c - RUN_W, c + RUN_W, 0, D.RUN_Z + lift), a, b))
    z = D.RUN_Z + lift
    for s in (-1, 1):
        u = c + s * RUT_U
        if m.snow:
            m.add("b", RUT_SNOW, sweep(line, rect(u - 0.15, u + 0.15, z, z + 0.004), a, b))
        elif cross:
            m.add("b", RUT_CROSS, sweep(line, rect(u - RUT_HALF, u + RUT_HALF, z, z + 0.004), a, b))
        else:
            rut(m, line, u, z, a, b, (c > 0) * 2 + (s > 0))


def rut(m, line, u, z, a, b, lane):
    """轍 1 本。濃さは線の長さ方向に 0.3〜1 升の長さで移り、両端は中ほどの濃さ（段 0）。lane で 4 本の位相を変える"""
    n = 12
    pts = lambda v: _extend(line(v), a, b)
    for i in range(n):
        t = (i + 0.5) / n
        wave = math.sin(2 * math.pi * t) * (1 if lane in (0, 3) else -1) + math.sin(4 * math.pi * t) * (0.8 if lane < 2 else -0.8)
        level = 0 if i in (0, n - 1) else max(-2, min(2, round(wave * 1.6)))
        soft, band, core_ = RUT_TONES[level]
        span = (i / n, (i + 1) / n)
        for k, (mat, half) in enumerate(((soft, RUT_HALF + RUT_SOFT), (band, RUT_HALF), (core_, RUT_CORE_HALF))):
            m.add("b", mat, sweep(pts, rect(u - half, u + half, z, z + 0.003 + 0.002 * k), span=span))


def joint(m, c):
    """直線の升の中ほどの、走行路の横の継ぎ目（側壁の継ぎ目と同じ位置）と、その下の薄い雨だれ"""
    z = D.RUN_Z
    m.add("thin", JOINT_DRIP, sweep(straight, rect(c - RUN_W, c + RUN_W, z, z + 0.001), span=(0.506, 0.534)))
    m.add("thin", JOINT, sweep(straight, rect(c - RUN_W, c + RUN_W, z, z + 0.011), span=(0.497, 0.506)))


def grating(m, line, a, b):
    """通路の床と格子の横板（雪では横板が埋まる）"""
    m.add("b", GRATE, sweep(line, rect(-WALK, WALK, 0, 0.10), a, b))
    if not m.snow:
        n = max(1, round(SLATS * math.dist(line(0)[0], line(0)[-1]) / 10))
        for i in range(n):
            m.add("thin", SLAT, sweep(line, rect(-WALK, WALK, 0.10, 0.12), span=((i + 0.25) / n, (i + 0.75) / n)))
        if n >= 6:      # 抜けた暗がりと錆・油の染み（升ごとに同じ位置なので、小さく左右を違える）
            for i, u0, u1, mat in ((2, -0.55, 0.10, GAP), (n - 4, 0.15, 0.50, RUST), (7, -0.40, -0.10, OIL)):
                if i < n:
                    t = (0.75, 1.20) if mat is GAP else (0.20, 0.80)
                    m.add("thin", mat, sweep(line, rect(u0, u1, 0.10, 0.125), span=(min(1, (i + t[0]) / n), min(1, (i + t[1]) / n))))


def walkway(m, line, a, b):
    """走行路の間と外の暗い溝・中央の低い通路（格子の床）・両脇の細い手すり"""
    edge = D.HALF - D.WALL
    m.add("b", GROOVE, sweep(line, rect(-edge, edge, 0, 0.02), a, b))
    grating(m, line, a, b)
    u, w, z = HANDRAIL
    for s in (-u, u):
        m.add("thin", RAILING, sweep(line, rect(s - w, s + w, z - 2 * w, z), a, b))
    if m.snow:
        m.add("b", SNOW, sweep(line, rect(-SNOW_IN, SNOW_IN, 0, SNOW_Z), a, b))
        for s in (-1, 1):
            snow_edge(m, line, s, a, b)


def snow_edge(m, line, side, a, b):
    """走行路と側壁の間に残る雪"""
    m.add("b", SNOW, sweep(line, rect(*sorted((side * SNOW_OUT, side * (D.HALF - D.WALL))), 0, SNOW_Z), a, b))


def wall(m, line, side, normal, a, b, joint=True, tag=None):
    """側壁と、その外の面。side = ±1（u の向き）、normal は外向きの角度（度）。手前の絵に入るかは、回した後の向きで決まる（_is_front）"""
    lo, hi = sorted((side * D.HALF, side * (D.HALF - D.WALL)))
    up, down = tag or f"w:{normal}", tag or "b"
    m.add(down, FASCIA, sweep(line, rect(lo, hi, -D.SLAB + 0.09, 0), a, b))
    m.add(down, EDGE, sweep(line, rect(lo, hi, -D.SLAB, -D.SLAB + 0.09), a, b))
    m.add(up, FASCIA, sweep(line, rect(lo, hi, 0, D.WALL_TOP - 0.08), a, b))
    m.add(up, SNOW if m.snow else CAP, sweep(line, rect(lo, hi, D.WALL_TOP - 0.08, D.WALL_TOP), a, b))
    if joint and not m.snow:      # 下の縁の水の跡の帯と、継ぎ目の下の濃い跡
        m.add(down, STREAK, sweep(line, rect(lo - 0.008, hi + 0.008, -D.SLAB, -D.SLAB + 0.17)))
        m.add(down, STREAK_DARK, sweep(line, rect(lo - 0.010, hi + 0.010, -D.SLAB, 0), span=(0.555, 0.62)))
    if joint:                     # 桁の継ぎ目（柱の上）と、その下の雨だれ
        for t0, t1, z0 in ((0.470, 0.494, -D.SLAB + 0.09), (0.506, 0.542, -D.SLAB + 0.09)):
            m.add(down, DRIP, sweep(line, rect(lo - 0.006, hi + 0.006, z0, 0), span=(t0, t1)))
        for t, z0, z1 in ((up, 0, D.WALL_TOP - 0.08), (down, -D.SLAB, 0)):
            m.add(t, SEAM, sweep(line, rect(lo - 0.012, hi + 0.012, z0, z1), span=(0.494, 0.506)))


def beyond(m, edges):
    """隣のマスの続き（影だけを落とす。写さない）"""
    lines = {"s": lambda u: [(u, -5 - LAP), (u, -9)], "n": lambda u: [(u, 5 + LAP), (u, 9)],
             "w": lambda u: [(-5 - LAP, u), (-9, u)], "e": lambda u: [(5 + LAP, u), (9, u)]}
    for e in edges:
        for s in (-1, 1):
            wall(m, lines[e], s, 0, 0, 0, joint=False, tag="x")
        deck(m, lines[e], 0, 0, "x")


def pier(m, at, ang, slope, rot=0):
    """中央の細い 1 本柱と、桁を受ける小さい頭。slope は坂の地面の傾き（柱の根元を合わせる）"""
    n, (cx, cy), top, ground = 24, at, -D.GIRDER + 0.05, -D.GROUND_STEPS * STEP
    turn = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
    m.add("b", PIER, _prism([(cx + PILLAR_R * x, cy + PILLAR_R * y, ground + PILLAR_R * y * slope) for x, y in turn],
                            [(cx + PILLAR_R * x, cy + PILLAR_R * y, top - 0.3) for x, y in turn]))
    for deg, w in ((-20, 0.07), (-52, 0.05), (-75, 0.04)):      # 頭の下の雨筋（画面の手前を向く面）
        t = math.radians(deg - rot)      # 升ごと rot 度回して描くので、引いておく
        px, py = cx + (PILLAR_R + 0.012) * math.cos(t), cy + (PILLAR_R + 0.012) * math.sin(t)
        m.add("b", PIER_WET, box(px - w, px + w, py - w, py + w, ground + 0.1 - deg * 0.01, top - 0.85))
    c, s = math.cos(ang), math.sin(ang)

    def slab(w0, w1, d, z0, z1):
        return _prism(*[[(cx + p * c - q * s, cy + p * s + q * c, z) for p, q in ((-w, -d), (w, -d), (w, d), (-w, d))] for w, z in ((w0, z0), (w1, z1))])
    m.add("b", PIER, slab(PILLAR_R, 1.9, 0.6, top - 0.85, top - 0.3), slab(1.9, 1.9, 0.6, top - 0.3, top))


def corner_outside(m):
    """角の外側の縁"""
    wall(m, corner, 1, 45, LAP, LAP)


# ---- 分岐（#2160）。線路と同じつなぎ方: まっすぐの走行路と、隣り合う辺を斜めに結ぶ走行路。座標は南の辺に枝のある T 字
def diag_sw(u):                    # 南の辺から西の辺へ（角の走行路と同じ線）
    return corner(u)


def diag_se(u):                    # 南の辺から東の辺へ（西の線の左右を返し、面の向きがそろうように端も逆にする）
    return [(5.0, u), (-u, -5.0)]


def diag_ne(u):                    # diag_sw を 180 度回した線
    return [(-u, 5.0), (5.0, -u)]


def diag_nw(u):
    return [(-5.0, -u), (u, 5.0)]


# 斜めの側壁: 隅 (x の向き, y の向き) -> (線, 外向きの角度)
CHAMFERS = {(-1, -1): (diag_sw, 225), (1, -1): (diag_se, 315), (1, 1): (diag_ne, 45), (-1, 1): (diag_nw, 135)}
KEEP = 1.6                         # 同じ辺の点から分かれる走行路の線を、辺からこの長さまでは切らない
_FAR = [(99.0, 99.0), (99.0, 98.0)]   # 自分の走行路の代わり（番号をそろえる）


def _seg_dist(p, a, b):
    ax, ay, bx, by = a[0], a[1], b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - ax) * bx + (p[1] - ay) * by) / (bx * bx + by * by)))
    return math.hypot(p[0] - ax - bx * t, p[1] - ay - by * t)


def _spans(line, others, margin, short=0.02, keep=()):
    """線 line(両端の 2 点)のうち、ほかの走行路の中心線 others から margin より離れている区間を (t0, t1) で返す。
    線の端につかない区間は、割合が short 以下なら返さない。
    keep は (点, 走行路の番号) で、その点から KEEP 以内はその走行路に当たっていても残す（同じ辺の点から分かれる走行路どうし）"""
    (x0, y0), (x1, y1) = line
    n, out, start = 240, [], None
    for i in range(n + 1):
        t = i / n
        p = (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
        free = all(_seg_dist(p, *o) >= margin or any(j == k and math.dist(p, q) < KEEP for q, k in keep) for j, o in enumerate(others))
        if free and start is None:
            start = t
        if start is not None and (not free or i == n):
            end = t if free else (i - 1) / n
            if end - start > (0.02 if start == 0 or end == 1 else short):
                out.append((start, end))
            start = None
    return out


RAIL_STOP = 0.4                    # 斜めの案内軌条を、枝の無い辺の側壁の手前で止める長さ
FRONT_TRIM = 0.08                  # 画面の下の角の短い壁の右端を詰める量（画面の横の位置 x + y で測る）


def _front_cut(line, rot):
    """斜めの側壁 line が画面の下の角に来るとき（rot は升を回す角度）の、右端を画面で縦に切った線。
    升の辺で切ると笠の角が隣の側壁より右へ出て、段に見える"""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def across_screen(p):
        return p[0] * (c + s) + p[1] * (c - s)

    k = max((0, 1), key=lambda i: across_screen(line(-D.HALF)[i]))
    limit = across_screen(line(-D.HALF)[k]) - FRONT_TRIM

    def cut(u):
        pts = list(line(u))
        p, q = pts[k], pts[1 - k]
        t = (across_screen(p) - limit) / (across_screen(p) - across_screen(q))
        pts[k] = (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
        return pts
    return cut


def junction(m, cross, switch=None, rot=0):
    """東西の軌道に南の枝（cross なら北も）。switch は分岐の絵: T 字は斜めに入る側 "w"・"e"、十字は 1（南西と北東）・2（北西と南東）"""
    ends = (LAP, LAP)
    straights = [across] + ([straight] if cross else [])
    if cross:
        diags = {None: (diag_sw, diag_se, diag_ne, diag_nw), 1: (diag_sw, diag_ne), 2: (diag_nw, diag_se)}[switch]
    else:
        diags = {None: (diag_sw, diag_se), "w": (diag_sw,), "e": (diag_se,)}[switch]
    lanes = [(line, c) for line in straights + list(diags) for c in (-D.TRACK, D.TRACK)]
    center = [_extend(line(c), *ends) for line, c in lanes]
    edge = D.HALF - D.WALL

    # 床版と桁。南（cross なら北も）の枝と、斜めの壁の内の三角の隅を足す
    deck(m, across, LAP, LAP)
    arms = "sn" if cross else "s"
    for e in arms:
        sy = -1 if e == "s" else 1
        arm = lambda u, sy=sy: [(u, sy * D.HALF), (u, sy * (5.0 + LAP))] if sy > 0 else [(u, sy * (5.0 + LAP)), (u, sy * D.HALF)]
        deck(m, arm, 0, 0)
        for sx in (-1, 1):            # 隅の床は、床の帯の縁（側壁の内の面）から斜めの側壁の下まで
            ends_x, ends_y = (sx * 5.0, sy * D.HALF), (sx * D.HALF, sy * 5.0)
            line, normal = CHAMFERS[sx, sy]
            if (normal + rot) % 360 == 315:      # 下の角の床は、切った側壁の端に合わせる
                front = _front_cut(line, rot)(-D.HALF)
                near = lambda p: min(front, key=lambda q: math.dist(p, q))
                ends_x, ends_y = near(ends_x), near(ends_y)
            pts = [(sx * edge, sy * edge), (sx * 5.0, sy * edge), ends_x, ends_y, (sx * edge, sy * 5.0)]
            if sx * sy < 0:
                pts.reverse()
            m.add("b", CONC, _prism([(x, y, -D.SLAB) for x, y in pts], [(x, y, -0.001) for x, y in pts]))
            m.add("b", GROOVE, _prism([(x, y, 0) for x, y in pts], [(x, y, 0.019) for x, y in pts]))
    m.add("b", GROOVE, box(-5 - LAP, 5 + LAP, -edge, edge, 0, 0.02))
    for e in arms:
        sy = -1 if e == "s" else 1
        y0, y1 = sorted((sy * edge, sy * (5 + LAP)))
        m.add("b", GROOVE, box(-edge, edge, y0, y1, 0, 0.02))
    if not m.snow:               # 床の横の筋。筋が無いと、走行路の間の床が濃い三角に見える
        for i in range(SLATS):
            x = -5 + (i + 0.25) * 10 / SLATS
            m.add("thin", SLAT, box(x, x + 5 / SLATS, -edge, edge, 0.02, 0.022))
    if m.snow:                   # 走行路より少し低く敷き、走行路の上は除雪した地の色を出す
        top = D.RUN_Z - 0.01
        m.add("b", SNOW, box(-5 - LAP, 5 + LAP, -edge, edge, 0.02, top))
        for e in arms:
            sy = -1 if e == "s" else 1
            y0, y1 = sorted((sy * edge, sy * (5 + LAP)))
            m.add("b", SNOW, box(-edge, edge, y0, y1, 0.02, top))

    # 走行路の帯と轍。轍は交わる所も通して引き、走行路が 1 本ずつ読めるようにする
    n_straight = 2 * len(straights)
    for i, (line, c) in enumerate(lanes):
        m.add("b", RUN_WET if m.snow else RUN, sweep(line, rect(c - RUN_W, c + RUN_W, 0, D.RUN_Z), *ends))
        z = D.RUN_Z + 0.0002 * i
        for s in (-1, 1):
            u = c + s * RUT_U
            if m.snow:
                m.add("b", RUT_SNOW, sweep(line, rect(u - 0.15, u + 0.15, z, z + 0.004), *ends))
            elif i < n_straight:
                rut(m, line, u, z, *ends, (c > 0) * 2 + (s > 0))
            else:
                for k, (mat, half) in enumerate(zip(RUT_TONES[0], (RUT_HALF + RUT_SOFT, RUT_HALF, RUT_CORE_HALF))):
                    m.add("b", mat, sweep(line, rect(u - half, u + half, z, z + 0.003 + 0.002 * k), *ends))

    # 案内軌条は、ほかの走行路の上を横切る所だけを切る。同じ辺の点から分かれる所は、まっすぐの側（無い辺では斜めの 1 本）だけを残す。
    # 斜めの軌条は升の辺で止める（延ばすと、隣の側壁の上に筋が掛かる）
    for i, (line, c) in enumerate(lanes):
        cut = lambda v, line=line, e=ends if i < n_straight else (0, 0): _extend(line(v), *e)
        others = [o if j != i else _FAR for j, o in enumerate(center)]
        keep = []
        for q in center[i]:
            shared = [j for j, o in enumerate(others) if any(math.dist(q, r) < 0.2 for r in o)]
            if i < n_straight or not any(j < n_straight or j < i for j in shared):
                keep += [(q, j) for j in shared]
        for s in (-1, 1):
            u = c + s * GUIDE[0]
            if not cross and i >= n_straight:      # 枝の無い辺の側壁まで来る軌条は、壁の手前で止める（壁の上に点が出る）
                near = [-RAIL_STOP if p[1] > D.TRACK else 0 for p in (line(u)[0], line(u)[-1])]
                cut = lambda v, line=line, e=near: _extend(line(v), *e)
            for span in _spans(cut(u), others, RUN_W + GUIDE[1], 0.14, keep):
                m.add("thin", GUIDE_RAIL, sweep(cut, rect(u - GUIDE[1], u + GUIDE[1], 0, D.RUN_Z + 0.10), span=span))
                m.add("thin", SHINE, sweep(cut, rect(u - 0.05, u + 0.05, D.RUN_Z + 0.10, D.RUN_Z + 0.115), span=span))

    # 中央の通路は、升の辺から走行路に当たる手前まで（升の中ほどの格子は残さない）
    u, w, z = HANDRAIL
    walks = [("w", lambda v: [(-5.0 - LAP, v), (0.0, v)]), ("e", lambda v: [(5.0 + LAP, -v), (0.0, -v)])]
    walks += [("s", lambda v: [(v, -5.0 - LAP), (v, 0.0)])] + ([("n", lambda v: [(-v, 5.0 + LAP), (-v, 0.0)])] if cross else [])
    for _edge, walk in walks:
        stops = []
        for s in (-u, u):
            spans = _spans(walk(s), center, RUN_W + w)
            t = spans[0][1] if spans and spans[0][0] == 0 else 0.0
            stops.append(t)
            if t:
                m.add("thin", RAILING, sweep(walk, rect(s - w, s + w, z - 2 * w, z), span=(0, t)))
        t = min(stops)
        if t > 0.04:
            def stub(v, walk=walk, t=t):
                (x0, y0), (x1, y1) = walk(v)
                return [(x0, y0), (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)]
            grating(m, stub, 0, 0)
            if m.snow:
                m.add("b", SNOW, sweep(stub, rect(-SNOW_IN, SNOW_IN, 0, SNOW_Z)))

    # 側壁: 枝の両脇は斜め、枝の無い辺はまっすぐ
    chamfers = [(CHAMFERS[k][0], -1, CHAMFERS[k][1]) for k in ([(-1, -1), (1, -1)] + ([(1, 1), (-1, 1)] if cross else []))]
    for line, side, normal in chamfers:
        front = (normal + rot) % 360 == 315                # 端は升の辺ちょうど（延ばすと隣の側壁より突き出す）
        wall(m, _front_cut(line, rot) if front else line, side, normal, 0, 0, joint=False)
    if not cross:
        wall(m, across, 1, 90, 0, 0, joint=False)     # 端を隣へ延ばすと、手前では端の面が点に見える
        if m.snow:
            snow_edge(m, across, 1, LAP, LAP)
    beyond(m, "swen" if cross else "swe")


# 分岐の絵の列（25〜29 が「1」、30〜34 が「2」。並びは nse・new・nsw・sew・nsew）-> (元の T 字・十字の列, junction の switch)。
# 「1」「2」の向きは線路の分岐の絵と同じ（docs/reference/way-switch-images.md の 9.2）。枝を南にそろえた座標での側に直してある
SWITCH_COLS = {25: (18, "e"), 26: (20, "w"), 27: (19, "e"), 28: (21, "w"), 29: (22, 1),
               30: (18, "w"), 31: (20, "e"), 32: (19, "w"), 33: (21, "e"), 34: (22, 2)}


def _chord(y, slope):
    """坂の高さ。重ね（LAP）の端から端までの 1 本の直線にする。升の辺で折ると、端の点しか持たない長い面（走行路など）が、短く区切った轍や
    継ぎ目より坂の下で高くなり、轍が埋もれて明るい四角に見える（#1954）"""
    return min(max((y + 5 + LAP) / (10 + 2 * LAP), 0), 1) * 10 * slope


def sink_handrail(m, rot, slope, ramp):
    """手前へ上る坂（画面で床の奥行きが縮む）の、手前の側の手すりを案内軌条の高さへ下げる。床だけ縮んで高さは縮まないので、
    そのままだと手すりと案内軌条の間の溝が通路と同じ幅の帯に見え、通路が二重になる。升の辺では元の高さに戻して、隣の升につなぐ。
    ramp(y, 傾き) は坂の高さ"""
    side = 1 if _is_front("w:0", rot) else -1
    u, w, z = HANDRAIL
    drop = (z - D.RUN_Z - 0.10) * slope / (2 * STEP / 10)
    geos = m.parts["thin", RAILING]
    geos[:] = [g for g in geos if g[0][0].x * side < 0]
    rail = sweep(lambda c: [(c, y) for y in (-5.0, -4.0, 4.0, 5.0)], rect(side * u - w, side * u + w, z - 2 * w, z), LAP, LAP)
    for v in rail[0]:
        v.z += ramp(v.y, slope) - (drop if abs(v.y) < 4.5 else 0)
    geos.append(rail)


def tile(col, pillar, snow=False, ramp=_chord):
    """列 col の (部品, 回す角度)。ramp(y, 傾き) は坂の高さ"""
    m = M.Parts(snow)
    slope, rot, at, ang = 0.0, 0, (0, 0), 0.0
    if col < 2 or 6 <= col < 14:
        rot = 90 * (col if col < 2 else (col - 6) % 4)
        slope = 0 if col < 2 else (1 + (col - 6) // 4) * STEP / 10
        deck(m, straight, LAP, LAP)
        for c in (-D.TRACK, D.TRACK):
            track(m, straight, c, LAP, LAP)
            if not snow:
                joint(m, c)
        walkway(m, straight, LAP, LAP)
        wall(m, straight, 1, 0, LAP, LAP)
        wall(m, straight, -1, 180, LAP, LAP)
        beyond(m, "sn")
    elif col < 6:
        rot = 90 * (col - 2)
        deck(m, dead_end, LAP, 0)
        for c in (-D.TRACK, D.TRACK):
            track(m, lambda u: [(u, -5.0), (u, STOP_Y)], c, LAP, 0)
            m.add("b", STOP, box(c - 0.7, c + 0.7, STOP_Y - 0.1, STOP_Y + 0.15, 0, 0.5))
            if snow:
                m.add("b", SNOW, box(c - 0.7, c + 0.7, STOP_Y - 0.1, STOP_Y + 0.15, 0.5, 0.6))
        if snow:                  # 車止めの奥
            m.add("b", SNOW, box(D.WALL - D.HALF, D.HALF - D.WALL, STOP_Y + 0.15, END - D.WALL, 0, SNOW_Z))
        walkway(m, lambda u: [(u, -5.0), (u, STOP_Y)], LAP, 0)
        wall(m, dead_end, 1, 0, LAP, 0)
        wall(m, dead_end, -1, 180, LAP, 0)
        wall(m, lambda u: [(-D.HALF, u + END - D.HALF), (D.HALF, u + END - D.HALF)], 1, 90, 0, 0, joint=False)
        beyond(m, "s")
    elif col < 18:
        rot = -90 * (col - 14)
        at, ang = (-2.5, -2.5), math.radians(45)
        deck(m, corner, LAP, LAP)
        for c in (-D.TRACK, D.TRACK):
            track(m, corner, c, LAP, LAP)
        walkway(m, corner, LAP, LAP)
        wall(m, corner, -1, 225, LAP, LAP)
        corner_outside(m)
        beyond(m, "sw")
    else:
        base, switch = SWITCH_COLS.get(col, (col, None))
        rot = 0 if base == 22 else 90 * ropeway.JUNCTIONS[base][1]
        junction(m, base == 22, switch, rot)
    if slope:                     # 坂: 南の辺から北の辺へ持ち上げる
        for (tag, _), geos in m.parts.items():
            height = _chord if tag == "x" else ramp      # 隣のマスの続き（影だけ）は、升の外で平ら
            for vs, _ in geos:
                for v in vs:
                    v.z += height(v.y, slope)
    if pillar:
        p = M.Parts()
        pier(p, at, ang, slope, rot)
        for (tag, mat), geos in p.parts.items():
            for vs, _ in geos:
                for v in vs:
                    v.z += 5 * slope
            m.add(tag, mat, *geos)
    return m, rot


def _is_front(tag, rot):
    """側壁が画面の手前（南・東・南東）を向くか"""
    return tag.startswith("w:") and math.cos(math.radians(float(tag[2:]) + rot + 45)) > 0.3


class _Stage(ropeway.Stage):
    """細い線の影を落とさず（影が画素より細く、点線のむらになる）、空の明るさを sky 倍にする（白い車体の日陰の側が灰色に沈まないように）"""

    def __init__(self, name, sky=1.0):
        super().__init__(name)
        self.sky = sky

    def _place(self, jobs):
        obs = super()._place(jobs)
        for (ob, _), tag in zip(obs, [tag for parts, _r, _w in jobs for tag, _m in parts.parts]):
            ob.visible_shadow = tag != "thin"
        return obs

    def _render(self, jobs):
        sky = bpy.context.scene.world.node_tree.nodes["Background"].inputs[1]
        saved = sky.default_value
        sky.default_value = saved * self.sky
        try:
            return super()._render(jobs)
        finally:
            sky.default_value = saved


def way_sheet(name, pillar=True):
    """軌道の way のシート。pillar=False は柱の無い版（交差点の上など）で、ほかは同じ絵"""
    jobs, where = [], []
    # 分岐の列は後ろにまとめる（描く順が変わると雪の粒が変わり、直線などの画素が動く）
    for cols, snow in ((c, s) for c in (range(23), SWITCH_COLS) for s in (False, True)):
        for col in cols:
            m, rot = tile(col, pillar, snow)
            if 6 <= col < 14 and rot >= 180:      # 南と東が上の坂
                sink_handrail(m, rot, (1 + (col - 6) // 4) * STEP / 10, _chord)
            jobs.append((m, rot, lambda t: t != "x"))         # 奥の絵は手前の側壁も持つ（2 枚の境に透けが出ない）
            where.append((2 * snow, col))
            if any(_is_front(t, rot) for t, _ in m.parts):
                jobs.append((m, rot, lambda t, rot=rot: _is_front(t, rot)))
                where.append((2 * snow + 1, col))
    with _Stage(name) as st:
        ropeway.write(name, 4, 35, dict(zip(where, st.render(jobs))))


# ---------------------------------------------------------------- 車両（+y が前。前後は同じ形で、灯だけ前が白・後ろが赤）
WHITE = flat("gwc_white", (0.93, 0.935, 0.94), 0.45)
SHADE = flat("gwc_shade", (0.60, 0.62, 0.64), 0.5)
BAND = flat("gwc_band", (0.02, 0.30, 0.36), 0.5)
SKIRT = flat("gwc_skirt", (0.13, 0.135, 0.15), 0.8)
ROOF = flat("gwc_roof", (0.80, 0.815, 0.83), 0.6)
UNIT = flat("gwc_unit", (0.62, 0.635, 0.65), 0.6)
PANE = flat("gwc_pane", (0.10, 0.13, 0.155), 0.3, "window_dark")     # 側の窓（夜は黄）
SCREEN = flat("gwc_screen", (0.06, 0.06, 0.06), 0.3, "window_lit2")  # 正面の窓（昼は暗い灰、夜は黄）
MASK = flat("gwc_mask", (0.085, 0.085, 0.085), 0.4)     # 正面の窓の上下の黒い縁（昼は窓と続いて大きい窓に見え、夜は光らない）
HEAD = flat("gwc_head", (0.9, 0.9, 0.95), 0.4, "light_white")
TAIL = flat("gwc_tail", (0.75, 0.03, 0.03), 0.4, "light_red")
CAR_LENGTH = 8            # dat の length
CAR_W = 0.875             # 車体の半幅（0.175 マス）
CAR_GAP = 0.26            # 連結部のすき間（1 両の長さから引く）
CAR_SKY = 1.6             # 車両を描くときの空の明るさの倍率
PANE_Z = (1.12, 1.76)     # 側の窓の高さ


def car():
    m, half, z = M.Parts(), CAR_LENGTH / 16 * 10 / 2 - CAR_GAP / 2, D.RUN_Z

    def ring(k, back, h):
        """k は幅の割合、back は正面を後ろへ倒す量"""
        a, b, e = CAR_W * k, half - back, 0.22
        return [(a, -b + e, z + h), (a, b - e, z + h), (a - e, b, z + h), (-a + e, b, z + h),
                (-a, b - e, z + h), (-a, -b + e, z + h), (-a + e, -b, z + h), (a - e, -b, z + h)]
    levels = [(0.90, 0.10, 0.20), (0.90, 0.10, 0.42), (1.0, 0, 0.42), (1.0, 0, 0.74), (1.0, 0, 0.98), (1.0, 0, PANE_Z[0]),
              (0.99, 0.08, PANE_Z[1]), (0.97, 0.15, 2.02), (0.80, 0.32, 2.20)]
    sides = [SKIRT, SHADE, WHITE, BAND, WHITE, PANE, WHITE, ROOF]
    ends = [SKIRT, SHADE, WHITE, BAND, MASK, SCREEN, MASK, ROOF]
    rings = [ring(*lv) for lv in levels]
    for mat, geo in M.loft(rings, lambda k, i: (sides if i in (0, 4) else ends)[k]).items():
        m.add("b", mat, geo)
    m.add("b", ROOF, M.cap(rings[-1]))
    lo, hi = PANE_Z
    for s in (-1, 1):
        def side(y0, y1, z0, z1, d):
            x0, x1 = sorted((s * (CAR_W - 0.05), s * (CAR_W + d)))
            return box(x0, x1, y0, y1, z + z0, z + z1)
        for y in (-half * 0.5, half * 0.5):      # 扉: 窓の両脇に広い柱
            m.add("b", WHITE, side(y - 0.50, y - 0.27, lo, hi + 0.04, 0.02), side(y + 0.27, y + 0.50, lo, hi + 0.04, 0.02))
        m.add("b", WHITE, side(-0.10, 0.10, lo, hi + 0.04, 0.02), side(-half + 0.2, -half + 0.42, lo, hi + 0.04, 0.02), side(half - 0.42, half - 0.2, lo, hi + 0.04, 0.02))
        for y, lamp in ((half, HEAD), (-half, TAIL)):
            y0, y1 = sorted((y - math.copysign(0.05, y), y + math.copysign(0.012, y)))
            x0, x1 = sorted((s * 0.20, s * 0.47))      # 車体の角から離す（連結部のすき間に灯が点々と見えないように）
            m.add("lamp", lamp, box(x0, x1, y0, y1, z + 0.50, z + 0.68))
    m.add("b", UNIT, box(-0.55, 0.55, -half * 0.62, half * 0.62, z + 2.15, z + 2.36))      # 屋根の空調と、その筋
    for y in (-half * 0.4, 0.0, half * 0.4):
        m.add("b", SHADE, box(-0.57, 0.57, y - 0.07, y + 0.07, z + 2.15, z + 2.38))
    for s in (-1, 1):              # 床下の台車
        x0, x1 = sorted((s * (CAR_W - 0.16), s * (CAR_W + 0.03)))
        for y in (-half * 0.62, half * 0.62):
            m.add("b", BOGIE, box(x0, x1, y - 0.42, y + 0.42, z - 0.02, z + 0.40))
    return m


def car_sheet(name):
    m = car()
    with _Stage(name, CAR_SKY) as st:
        # 画面で真横を向く 2 つ（sw・ne）は、灯の厚みだけが縦の線に見えるので写さない
        cells = st.render([(m, rot, lambda t, rot=rot: t != "lamp" or rot not in (135, 315)) for rot in (0, 90, 180, 270, 45, 135, 225, 315)])
    ropeway.write(name, 1, 8, {(0, c): im for c, im in enumerate(cells)})
