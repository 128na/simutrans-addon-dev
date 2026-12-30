"""新交通の地上の軌道・橋・トンネルの坑口（ami_guideway_ground・_bridge・_tunnel。#1954）のシートを描く。

走行路・中央の通路・案内軌条・側壁は、高架の軌道（guideway.py の tile）の部品をそのまま使い、床版と桁だけを外して足元を足す。
擁壁・橋脚・坑口の材質は、線路と道路の橋・坑口の物（sheetlib の concrete_parts・bridge_parts）を使う。
座標は guideway.py と同じ（タイルの中心はセルの (128, 159)、dat の描画位置は -64,-64。z = 0 が way の高さ = 地上では地面）。
坑口だけは、書くときに LIFT だけ上げて、線路・道路の坑口と同じセルの中の位置（dat の描画位置 -64,-32）にそろえる（後処理と検査が、セルの中の位置で見る）。
どのシートも行 0 夏の奥・行 1 夏の手前・行 2 雪の奥・行 3 雪の手前。列:
    地上   guideway.py の軌道と同じ 0〜22（23 アイコン・24 カーソル）
    橋     0・1 中間（南北・東西）・2〜5 1 段の上り（ramp の n・w・s・e）・6〜9 2 段の上り・10〜13 1 段の坂から（start）・
           14〜17 2 段の坂から・18 橋脚・19 空・20 アイコン・21 カーソル
    坑口   0〜3 が n・w・s・e（高い側）・4 アイコン・5 カーソル
アイコンとカーソルのセルは空けておく（icons.py が書く）。地上の部品は地面より下に何も描かない（下げた面は手前の地面の上に出てしまう）。
"""
import math

import guideway as G
import guideway_dims as D
import numpy as np
import ropeway
import ropeway_models as M
from mathutils import Matrix, Vector
from sheetlib import bridge_parts, core
from sheetlib import concrete_parts as C
from sheetlib.depot_model import _prism, box, ex_x, flat, mottled

H = core.H
LAP = G.LAP
rect, sweep = G.rect, G.sweep

# ---- 地上の足元（u = 軌道の中心からの距離）
EDGE_U = 4.92                 # 足元の外の縁
APRON = (4.0, 4.66)           # 側壁の外のコンクリートの犬走り
GUTTER = (4.22, 4.42)         # 犬走りの中の側溝
SNOW_FOOT = 0.10              # 犬走りと砕石に積もる雪の上面
POSTS = [-4.375 + 1.25 * i for i in range(8)]     # 胸壁の柵の柱の位置（升の辺を避けて半分ずらす）

APRON_M = mottled("gg_apron", (0.47, 0.46, 0.425), 0.05, 2.4, 0.14, stain_scale=0.6)
GUTTER_M = flat("gg_gutter", (0.17, 0.17, 0.16), 0.9)
LID_JOINT = flat("gg_lid_joint", (0.30, 0.295, 0.275), 0.9)
GRAVEL = mottled("gg_gravel", (0.33, 0.305, 0.265), 0.22, 5.5, 0.12, stain_scale=0.8)
WEED = flat("gg_weed", (0.12, 0.33, 0.06), 0.9)
WEED_DRY = flat("gg_weed_dry", (0.30, 0.38, 0.12), 0.9)
FOOT = flat("gg_foot", (0.40, 0.385, 0.34), 0.9)          # 側壁の根元の土はね
FENCE = flat("gg_fence", (0.52, 0.58, 0.55), 0.6)         # 亜鉛めっきに薄い緑の柵
FENCE_POST = flat("gg_fence_post", (0.66, 0.71, 0.68), 0.6)

# ---- 橋の端・橋脚・坑口。gs_ の材質は、描くときに SURFACES の物（線路・道路の橋と坑口の材質）へ替える
_LOOK = C.portal_look()
RETAIN = flat("gs_retain", C.CONCRETE_PIER)       # 擁壁
COLUMN = flat("gs_column", C.CONCRETE)            # 橋脚
PORTAL = flat("gs_portal", C.CONCRETE)            # 坑口の躯体
FRAME = flat("gs_frame", C.CONCRETE_FRAME)        # 口の縁
STONE = flat("gs_stone", C.CONCRETE_COPING)       # 笠石・橋台の受け
STONE_SNOW = flat("gs_stone_snow", C.CONCRETE_COPING)     # 上を向いた面にだけ雪の載る笠石
SNOW_LINE = flat("gs_snow_line", C.SNOW_SHADE)    # 雪の上面と笠石の境の影
GRASS = flat("gs_grass", (0.095, 0.375, 0.045))     # 屋根の草と雪。描いた後に render.py が地面の粒へ塗り替える（portal_turf.py）
ROOF_SNOW = flat("gs_roof_snow", C.SNOW)
SURFACES = {
    RETAIN[1]: C.surface("guideway_retain", C.formwork(C.CONCRETE_PIER, panel=2.5, tone=0.03, line=0.14, mottle=0.12)),   # 橋台（bridge_parts）と同じ型枠に、橋脚のまだら
    COLUMN[1]: bridge_parts.PILLAR, PORTAL[1]: _LOOK.body, FRAME[1]: _LOOK.frame_mat, STONE[1]: _LOOK.stone,
    STONE_SNOW[1]: _LOOK.snow_stone, SNOW_LINE[1]: _LOOK.snow_line, GRASS[1]: _LOOK.top, ROOF_SNOW[1]: _LOOK.snow_top,
}
RETAIN_FOOT = flat("gg_retain_foot", (0.36, 0.35, 0.30), 0.9)
CABLE = flat("gg_cable", (0.42, 0.415, 0.39), 0.9)        # 坑口の中の壁のケーブル
INNER = mottled("gg_inner", (0.40, 0.395, 0.37), 0.05, 2.4, 0.12, streak=0.12)
DEEP = flat("gg_deep", (0.018, 0.019, 0.021), 0.95)
PLATE = flat("gg_plate", (0.05, 0.13, 0.30), 0.6)
IN, OUT = 4.12, 5.0           # 坑口の内の面・外の面
LINTEL, TOP = 3.16, 2 * H     # まぐさの下面・屋根
PARAPET = 0.40
LIFT = 32 * core.SCALE         # 坑口のセルを上げる画素
CAR_TOP = D.RUN_Z + 2.28        # 車両の屋根の縁の高さ
DAYLIGHT = 3.0                # 口から外の明るさが届く奥行き

# 高架の軌道の部品のうち、床より下の物の材質（札 b の物だけを外す）
BELOW = {G.CONC, G.UNDER, G.FASCIA, G.EDGE, G.STREAK, G.STREAK_DARK, G.DRIP, G.SEAM}


def normal_front(tag, rot):
    """札 w:<外向きの角度>・f:<同> が画面の手前を向くか"""
    return tag[:2] in ("w:", "f:") and math.cos(math.radians(float(tag[2:]) + rot + 45)) > 0.3


def slope_of(col):
    """列 col の坂の傾き"""
    return (1 + (col - 6) // 4) * H / 10 if 6 <= col < 14 else 0.0


def upper(col, snow=False):
    """高架の軌道の列 col の、床より上の部品だけと、回す角度"""
    m, rot = G.tile(col, False, snow)
    m.parts = {k: v for k, v in m.parts.items() if not (k[0] == "b" and k[1] in BELOW)}
    slope = slope_of(col)
    if slope:
        if rot >= 180:
            sink_handrail(m, rot, slope)
        # 坂の下の升の外の重ね（LAP）まで同じ傾きにする。高架は升の辺で折るので、長い面が短い轍より高くなり、坂の下で轍が埋もれる。
        # 上の端は折ったままにする（延ばすと、先に描かれた平らな升の上に重ねが乗り、上端が段になる）
        for (tag, _), geos in m.parts.items():
            for vs, _f in geos if tag != "x" else ():
                for v in vs:
                    v.z += min(v.y + 5, 0) * slope
    return m, rot


def sink_handrail(m, rot, slope):
    """手前へ上る坂（画面で床の奥行きが縮む）の、手前の側の手すりを案内軌条の高さへ下げる。床だけ縮んで高さは縮まないので、
    そのままだと手すりと案内軌条の間の溝が通路と同じ幅の帯に見え、通路が二重になる。升の辺では元の高さに戻して、隣の升につなぐ"""
    side = 1 if normal_front("w:0", rot) else -1
    u, w, z = G.HANDRAIL
    drop = (z - D.RUN_Z - 0.10) * slope / (2 * H / 10)
    geos = m.parts["thin", G.RAILING]
    geos[:] = [g for g in geos if g[0][0].x * side < 0]
    rail = sweep(lambda c: [(c, y) for y in (-5.0, -4.0, 4.0, 5.0)], rect(side * u - w, side * u + w, z - 2 * w, z), LAP, LAP)
    for v in rail[0]:
        v.z += min(max(v.y + 5, 0), 10) * slope - (drop if abs(v.y) < 4.5 else 0)
    geos.append(rail)


def miter(m, rot, slope):
    """坂の手前の絵の側壁。画面の手前を向く端を視線に沿って斜めに切り、端の面を見せない。手前の絵は隣の升の奥の絵より後に描かれるので、
    端の暗い面が隣の側壁の上に点になって出る"""
    out = M.Parts()
    height = lambda y: min(y + 5, 10) * slope
    for (tag, mat), geos in m.parts.items():
        cut = []
        for vs, fs in geos:
            vs = [Vector(v) for v in vs]
            for v in vs if normal_front(tag, rot) else ():
                end = math.copysign(1, v.y)
                if abs(v.y) >= 5 and normal_front(f"w:{90 * end}", rot):
                    y = v.y - end * max(D.HALF - abs(v.x), 0)
                    v.z += height(y) - height(v.y)
                    v.y = y
            cut.append((vs, fs))
        out.add(tag, mat, *cut)
    return out


# ---------------------------------------------------------------- 地上
def band(m, line, s, u0, u1, z, mat, a=LAP, b=LAP, span=None, tag="b"):
    m.add(tag, mat, sweep(line, rect(*sorted((s * u0, s * u1)), 0, z), a, b, span))


def lines_of(col):
    """列の形ごとの、足元を置く線: [(線, 側, 外向きの角度, 始めの重ね, 終わりの重ね, 線の長さの割合)]"""
    if col < 2 or 6 <= col < 14:
        return [(G.straight, 1, 0, LAP, LAP), (G.straight, -1, 180, LAP, LAP)]
    if col < 6:
        end = lambda u: [(u, -5.0), (u, EDGE_U)]
        return [(end, 1, 0, LAP, 0), (end, -1, 180, LAP, 0)]
    if col < 18:
        return [(G.corner, 1, 45, LAP, LAP), (G.corner, -1, 225, LAP, LAP)]
    return [] if col == 22 else [(G.across, 1, 90, LAP, LAP)]


def foot(m, line, s, a, b, snow, seed):
    """側壁の外の足元: 側溝の入った犬走りと砕石の縁。雪では全部に積もり、側溝の所だけくぼむ"""
    length = math.dist(*line(s * 4.4))
    if snow:
        band(m, line, s, D.HALF - 0.02, EDGE_U, SNOW_FOOT, G.SNOW, a, b)
        band(m, line, s, *GUTTER, SNOW_FOOT + 0.004, SNOW_LINE, a, b, tag="thin")
        return
    band(m, line, s, APRON[1] - 0.05, EDGE_U, 0.03, GRAVEL, a, b)
    band(m, line, s, *APRON, 0.07, APRON_M, a, b)
    band(m, line, s, *GUTTER, 0.075, GUTTER_M, a, b)
    band(m, line, s, D.HALF, D.HALF + 0.012, 0.11, FOOT, a, b)
    n = round(length / 1.25)
    for i in range(n):            # 側溝のふた（1 枚おきに見える継ぎ目）
        t = (i + 0.5) / n
        w = 0.36 / length
        band(m, line, s, *GUTTER, 0.082, LID_JOINT if i % 4 else APRON_M, 0, 0, (t - w, t + w), "thin")
    rnd = np.random.default_rng(seed + 50)
    for _ in range(round(length * 0.6)):      # 縁の草。まとまりを散らす
        t, r = rnd.uniform(0.05, 0.93), rnd.uniform(0.13, 0.24)
        u = EDGE_U - 2 * r
        band(m, line, s, u, u + r, rnd.uniform(0.10, 0.26), WEED if rnd.random() < 0.7 else WEED_DRY, 0, 0, (t, t + 1.6 * r / length))


def ground_tile(col, snow=False):
    m, rot = upper(col, snow)
    slope = slope_of(col)
    p = M.Parts()
    for i, (line, s, _normal, a, b) in enumerate(lines_of(col)):
        foot(p, line, s, a, b, snow, 7 * i + 3)
    if 2 <= col < 6:            # 行き止まりの奥
        back = lambda u: [(-EDGE_U, u), (EDGE_U, u)]
        edge = D.HALF - D.WALL      # 車止めの奥の床（高架は床版の上面が見える所）
        p.add("b", G.CONC, box(-edge, edge, G.STOP_Y - 0.2, G.END - D.WALL + 0.02, 0, 0.015))
        p.add("b", G.SNOW if snow else APRON_M, sweep(back, rect(G.END - 0.02, EDGE_U, 0, SNOW_FOOT if snow else 0.035)))
    if col >= 18:               # 分岐の隅
        for sx in (-1, 1):
            for sy in (-1, 1) if col == 22 else (-1,):
                def corner_box(lo, hi, z, mat, sx=sx, sy=sy):
                    x0, x1 = sorted((sx * lo, sx * (5 + LAP)))
                    y0, y1 = sorted((sy * lo, sy * hi))
                    p.add("b", mat, box(x0, x1, y0, y1, 0, z))
                    x0, x1 = sorted((sx * lo, sx * hi))
                    y0, y1 = sorted((sy * lo, sy * (5 + LAP)))
                    p.add("b", mat, box(x0, x1, y0, y1, 0, z))
                corner_box(D.HALF, EDGE_U, SNOW_FOOT if snow else 0.03, G.SNOW if snow else GRAVEL)
                if not snow:
                    corner_box(D.HALF, APRON[1], 0.07, APRON_M)
    if slope:
        for geos in p.parts.values():
            for vs, _ in geos:
                for v in vs:
                    v.z += min(v.y + 5, 10) * slope
    for (tag, mat), geos in p.parts.items():
        m.add(tag, mat, *geos)
    return m, rot


class Stage(G._Stage):
    """gs_ の材質を SURFACES の物へ替える。柵（札 f）も影を落とさない（影が画素より細く、点線のむらになる）"""

    def _place(self, jobs):
        obs = super()._place(jobs)
        for (ob, _), (tag, spec) in zip(obs, [k for parts, _r, _w in jobs for k in parts.parts]):
            if tag.startswith("f:"):
                ob.visible_shadow = False
            if spec[1] in SURFACES:     # 模様は面の向きを世界の座標で見るので、物を回さずに形を回しておく
                ob.data.materials[0] = SURFACES[spec[1]]()
                ob.data.transform(Matrix.Rotation(ob.rotation_euler.z, 4, "Z"))
                ob.rotation_euler.z = 0
        return obs


def run(name, jobs):
    """jobs = {(行, 列): (部品, 回す角度, which)} を描いて {(行, 列): 絵} を返す"""
    with Stage(name) as st:
        return dict(zip(jobs, st.render(list(jobs.values()))))


def ground_sheet(name):
    jobs = {}
    for snow in (False, True):
        for col in range(23):
            m, rot = ground_tile(col, snow)
            jobs[2 * snow, col] = (m, rot, lambda t: t != "x")
            near = lambda t, rot=rot: normal_front(t, rot)
            if col >= 6 and any(near(t) for t, _ in m.parts):     # 高架と同じく坂・角・分岐だけ
                jobs[2 * snow + 1, col] = (miter(m, rot, slope_of(col)) if slope_of(col) else m, rot, near)
    ropeway.write(name, 4, 25, run(name, jobs))


# ---------------------------------------------------------------- 橋
def yz(m, tag, mat, pts, u0, u1):
    """(y, z) の多角形を x の u0〜u1 に押し出し、両側に置く"""
    m.add(tag, mat, ex_x(pts, u0, u1), ex_x(pts, -u1, -u0))


def bridge_end(kind, steps, k, snow=False):
    """橋の端（岸が南。90 * k 度回して描く）。ramp は平らな地面から上る坂、start は北へ下る坂の上の平らな床"""
    m, _ = upper(6 + 4 * (steps - 1) + k if kind == "ramp" else 0, snow)
    rise = steps * H
    f = (lambda y: rise * min(y + 5, 10) / 10) if kind == "ramp" else (lambda y: 0.0)
    g = (lambda y: 0.0) if kind == "ramp" else (lambda y: -rise * (y + 5) / 10)
    at = lambda d: -5 + 10 * d / rise       # 床から地面までが d になる y
    y0, e = at(D.SLAB), 5 + LAP
    # 床版の側面（地面より下は描かない）
    lo, hi = D.HALF - D.WALL, D.HALF
    yz(m, "b", G.FASCIA, [(-5, g(-5)), (y0, g(y0)), (5, f(5) - D.SLAB), (e, f(e) - D.SLAB), (e, f(e)), (5, f(5)), (-5, f(-5))], lo, hi)
    yz(m, "b", G.EDGE, [(y0, f(y0) - D.SLAB), (5, f(5) - D.SLAB), (e, f(e) - D.SLAB), (e, f(e) - D.SLAB + 0.09), (5, f(5) - D.SLAB + 0.09), (y0, f(y0) - D.SLAB + 0.09)], lo, hi + 0.006)
    # 擁壁: 床版の下を地面まで塞ぐ
    core_u = D.HALF - 0.10
    m.add("b", RETAIN, ex_x([(-5, g(-5)), (e, g(e)), (e, f(e) - 0.03), (5, f(5) - 0.03), (-5, f(-5) - 0.03)], -core_u, core_u))
    ym = at(D.SLAB + 0.16)
    yz(m, "b", G.SNOW if snow else RETAIN_FOOT, [(ym, g(ym)), (e, g(e)), (e, g(e) + 0.16), (ym, g(ym) + 0.16)], core_u, core_u + 0.015)
    top = SNOW_FOOT if snow else 0.03
    for s in (-1, 1):                   # 地上の軌道の砕石の縁を、擁壁の足元で細くして終える
        ring = [(s * core_u, -e), (s * EDGE_U, -e), (s * EDGE_U, -2.5), (s * (core_u + 0.1), 4.6), (s * core_u, 4.6)]
        m.add("b", G.SNOW if snow else GRAVEL, _prism([(x, y, g(y)) for x, y in ring], [(x, y, g(y) + top) for x, y in ring]))
    # 橋の側の橋台: 擁壁より少し張り出した受けの柱形
    ya = 3.95
    if f(ya) - g(ya) > 1.2:
        yz(m, "b", STONE, [(ya, g(ya)), (e, g(e)), (e, f(e) - D.SLAB), (5, f(5) - D.SLAB), (ya, f(ya) - D.SLAB)], core_u, core_u + 0.09)
    # 端の面（奥の岸から見える側）: 桁を受ける段
    z0, z1 = g(5), f(5) - D.GIRDER
    if z1 - z0 > 0.6:
        m.add("b", STONE, box(-core_u - 0.09, core_u + 0.09, e, e + 0.02, z1 - 0.34, z1))
    return m


def bridge_pillar():
    """橋脚の 1 段（同じ絵が積まれるので、頭と根元は付けない）。太さは高架の柱と同じ"""
    m, n, r = M.Parts(), 24, G.PILLAR_R
    turn = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    m.add("b", COLUMN, ([Vector((x, y, z)) for z in (0, H + 0.02) for x, y in turn],
                        [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]))
    return m


def bridge_sheet(name):
    jobs = {}
    for snow in (False, True):
        r = 2 * snow
        for col in (0, 1):
            m, rot = G.tile(col, False, snow)
            jobs[r, col] = (m, rot, lambda t: t != "x")
        for i, (kind, steps) in enumerate((("ramp", 1), ("ramp", 2), ("start", 1), ("start", 2))):
            for k in range(4):
                m, rot = bridge_end(kind, steps, k, snow), 90 * k
                jobs[r, 2 + 4 * i + k] = (m, rot, lambda t: t != "x")
                if kind == "ramp":
                    jobs[r + 1, 2 + 4 * i + k] = (miter(m, rot, steps * H / 10), rot, lambda t, rot=rot: normal_front(t, rot))
        jobs[r, 18] = (bridge_pillar(), 0, lambda t: True)
    ropeway.write(name, 4, 22, run(name, jobs))


# ---------------------------------------------------------------- 坑口
def portal(k, snow=False):
    """口が南、丘の高い側が北。札 w:<角度> は側の壁、r は屋根・まぐさ・胸壁（いつも手前の絵にも入る）、b は中"""
    m, _ = upper(0, snow)
    parts, m.parts = m.parts, {}
    for (tag, mat), geos in parts.items():
        if tag != "x":
            m.add("b" if tag[:2] == "w:" else tag, mat, *geos)
    f = -5.0
    back = 5 + LAP if k < 2 else 5.35      # 口が奥を向くときは、手前の辺の 1 画素まで屋根を延ばす（辺で止めると、丘との境に地面が見える）
    stone = STONE_SNOW if snow else STONE
    m.add("b", INNER, box(-IN, IN, f - LAP, 5, -0.2, 0))
    m.add("b", DEEP, box(-IN, IN, 4.86, 4.98, 0, LINTEL))
    for s, tag in ((1, "w:0"), (-1, "w:180")):
        x0, x1 = sorted((s * (IN + 0.05), s * OUT))
        m.add(tag, PORTAL, box(x0, x1, f, 5, 0, TOP))
        a, b = sorted((s * IN, s * (IN + 0.05)))
        m.add("b", INNER, box(a, b, f + 0.02, 5, 0, LINTEL))
        a, b = sorted((s * (IN - 0.10), s * IN))
        m.add("b", CABLE, box(a, b, f + 0.3, 4.8, 1.50, 1.64))      # 中の壁のケーブル
        x0, x1 = sorted((s * (OUT - 0.42), s * OUT))
        m.add("r", stone, box(x0, x1, f, back, TOP, TOP + 0.10))              # 屋根の脇の笠石
        if snow:
            x0, x1 = sorted((s * (OUT - 0.42), s * (OUT - 0.60)))
            m.add("r", SNOW_LINE, box(x0, x1, f + 0.4, back, TOP, TOP + 0.07))
    m.add("r", PORTAL, box(-OUT, OUT, f, 5, LINTEL, TOP))
    m.add("r", ROOF_SNOW if snow else GRASS, box(-OUT + 0.42, OUT - 0.42, f + 0.4, back, TOP, TOP + 0.06))
    # 口の縁取り・まぐさ・胸壁
    d = f - 0.05
    m.add("r", FRAME, box(-IN - 0.20, IN + 0.20, d, f, LINTEL, LINTEL + 0.20))
    for s, tag in ((1, "w:0"), (-1, "w:180")):
        x0, x1 = sorted((s * IN, s * (IN + 0.20)))
        m.add(tag, FRAME, box(x0, x1, d, f, 0, LINTEL + 0.02))
    if k < 2:
        far_jamb(m, -1 if k == 0 else 1, f)
    m.add("r", PLATE, box(-0.75, 0.75, f - 0.07, f, LINTEL + 0.36, LINTEL + 0.72))
    m.add("r", PORTAL, box(-OUT, OUT, f, f + 0.42, TOP, TOP + PARAPET))
    m.add("r", stone, box(-OUT, OUT, f - 0.08, f + 0.50, TOP + PARAPET, TOP + PARAPET + 0.13))
    z = TOP + PARAPET + 0.13      # 胸壁の上の転落防止の柵
    m.add("f:270", FENCE, box(-OUT + 0.2, OUT - 0.2, f + 0.16, f + 0.26, z + 0.52, z + 0.65))
    for x in POSTS:
        m.add("f:270", FENCE_POST, box(x - 0.075, x + 0.075, f + 0.135, f + 0.285, z, z + 0.65))
    return m


def far_jamb(m, s, f):
    """口が手前を向くときの、奥の側の柱の面のうち、口から出てくる車両より高い所（手前の絵にも入る）。それより低い所は車両の側面が重なるので、奥の絵だけに置く"""
    def low(x):     # 奥の走行路の車両の屋根の縁が、口の面のどの高さに重なって見えるか
        return CAR_TOP - (abs(x) - D.TRACK - G.CAR_W) * 2 * ropeway.KY / ropeway.KZ
    for mat, a, b, y in ((PORTAL, IN, OUT, f - 0.004), (FRAME, IN, IN + 0.20, f - 0.054)):
        ring = [(s * a, low(a)), (s * b, low(b)), (s * b, LINTEL + 0.02), (s * a, LINTEL + 0.02)][::-s]      # 面の向きを左右でそろえる（逆だと、下の柱と明るさが違って斜めの境が出る）
        m.add("r", mat, _prism([(x, y, z) for x, z in ring], [(x, y + 0.02, z) for x, z in ring]))


def hull_mask(rot):
    """坂の面と、その上の箱（胸壁の柵まで）の画面での範囲。坂の面より下の床・壁を切り落とす"""
    a = math.radians(rot)
    pts = []
    for x in (-5, 5):
        for y, z in ((-5, 0), (5, TOP), (-5, TOP + 1.4), (5, TOP + 0.1)):
            pts.append(ropeway.screen((x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z)))
    pts = sorted(set((round(px, 4), round(py, 4)) for px, py in pts))

    def half(ps):
        out = []
        for p in ps:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    ring = half(pts) + half(pts[::-1])
    yy, xx = np.mgrid[:core.CELL, :core.CELL] + 0.5
    ok = np.ones((core.CELL, core.CELL), bool)
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        ok &= (x1 - x0) * (yy - y0) - (y1 - y0) * (xx - x0) >= -0.3 * math.hypot(x1 - x0, y1 - y0)
    return ok | np.roll(ok, 1, axis=0)       # 手前の辺は、隣の軌道・丘とのすき間が出ないように 1 行広げる


def _mouth(k, back, front, lit):
    """口の中を奥ほど暗くする。床は、口の線で外と同じ明るさから始め、DAYLIGHT の奥行きで日陰の色へ移す（屋根の影の縁を口の線に出すと、
    手前の升との境に斜めの直線が見える）。lit は屋根の無い所で描いた同じ床。奥行きは床の高さで測るので、壁は上ほど暗い"""
    yy, xx = np.mgrid[:core.CELL, :core.CELL] + 0.5
    s, t = (xx - ropeway.CX) / ropeway.KX, (yy - ropeway.CY) / ropeway.KY
    depth = np.maximum((s - t) / 2 + 5 if k == 0 else 5 - (s + t) / 2, 0)
    # 奥の側の柱の面（画面で口の外の列）は外の光のまま。手前の絵に入らない下の部分だけが暗くなると、柱に斜めの境が出る
    jamb = (xx - ropeway.CX) * (-1 if k == 0 else 1) > (5 + IN) * ropeway.KX
    inside = (front[..., 3] == 0) & (back[..., 3] == 255) & ~jamb
    rgb = back[..., :3].astype(float)
    near = np.clip(1 - depth / DAYLIGHT, 0, 1) * (lit[..., 3] == 255)
    rgb += (lit[..., :3] - rgb) * near[..., None]
    rgb *= (1 - 0.72 * np.clip(depth / 9, 0, 1) ** 0.8)[..., None]
    back[inside, :3] = rgb[inside].astype(np.uint8)


def tunnel_sheet(name):
    jobs = {}
    for snow in (False, True):
        for k in range(4):
            m, rot, r = portal(k, snow), 90 * k, 2 * snow
            jobs[r, k] = (m, rot, lambda t: True)
            jobs[r + 1, k] = (m, rot, lambda t, rot=rot: t == "r" or t[0] == "f" or normal_front(t, rot))
            if k < 2:
                jobs["lit", snow, k] = (upper(0, snow)[0], rot, lambda t: t != "x")
    cells = run(name, jobs)
    for snow in (False, True):
        for k in range(4):
            back, front = cells[2 * snow, k], cells[2 * snow + 1, k]
            if k < 2:
                _mouth(k, back, front, cells["lit", snow, k])
            for im in (back, front):
                im[~hull_mask(90 * k)] = 0
    ropeway.write(name, 4, 6, {at: np.roll(im, -LIFT, axis=0) for at, im in cells.items() if at[0] != "lit"})
