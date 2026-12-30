"""新交通の地上の軌道・橋・トンネルの坑口の見本（#1954）のシートを描く。本番の SHEETS には入れていない（入口は work/1954/render_sample.py）。

走行路・中央の通路・案内軌条・側壁は、高架の軌道（guideway.py の tile）の部品をそのまま使い、床版と桁だけを外して足元を足す。
座標・セル・列の並びは guideway.py と同じ（タイルの中心はセルの (128, 159)、dat の描画位置は -64,-64。z = 0 が way の高さ = 地上では地面）。
    地上   行 0 奥・行 1 手前。列は guideway.py の軌道と同じ 0〜22（23 アイコン・24 カーソル）
    橋     行 0 奥・行 1 手前。列 0・1 中間（南北・東西）・2〜5 1 段の上り（ramp の n・w・s・e）・6〜9 2 段の上り・10〜13 1 段の坂から（start）・
           14〜17 2 段の坂から・18 橋脚・19 空・20 アイコン・21 カーソル
    坑口   行 0 奥・行 1 手前。列 0〜3 が n・w・s・e（高い側）・4 アイコン・5 カーソル
地上の部品は地面より下に何も描かない（下げた面は手前の地面の上に出てしまう）。
"""
import math

import guideway as G
import guideway_dims as D
import numpy as np
import portal_turf
import ropeway
import ropeway_models as M
from mathutils import Vector
from sheetlib import core
from sheetlib.depot_model import _prism, box, ex_x, flat, mottled

H = core.H
LAP = G.LAP
rect, sweep = G.rect, G.sweep

# ---- 地上の足元（u = 軌道の中心からの距離）
EDGE_U = 4.92                 # 足元の外の縁
APRON = (4.0, 4.66)           # A: 側壁の外のコンクリートの犬走り
GUTTER = (4.22, 4.42)         # A: 犬走りの中の側溝
CURB_K = 0.52                 # B: 側壁を縁石にする高さの割合
FENCE_U = 4.56                # B: 柵の中心
FENCE_TOP = 1.02
POSTS = [-4.375 + 1.25 * i for i in range(8)]     # 柱の位置（升の辺を避けて半分ずらす）

APRON_M = mottled("gg_apron", (0.47, 0.46, 0.425), 0.05, 2.4, 0.14, stain_scale=0.6)
GUTTER_M = flat("gg_gutter", (0.17, 0.17, 0.16), 0.9)
LID_JOINT = flat("gg_lid_joint", (0.30, 0.295, 0.275), 0.9)
GRAVEL = mottled("gg_gravel", (0.33, 0.305, 0.265), 0.22, 5.5, 0.12, stain_scale=0.8)
GRAVEL_DARK = flat("gg_gravel_dark", (0.20, 0.185, 0.16), 0.9)
GRAVEL_LIGHT = flat("gg_gravel_light", (0.47, 0.45, 0.40), 0.9)
WEED = flat("gg_weed", (0.12, 0.33, 0.06), 0.9)
WEED_DRY = flat("gg_weed_dry", (0.30, 0.38, 0.12), 0.9)
FOOT = flat("gg_foot", (0.40, 0.385, 0.34), 0.9)          # 側壁の根元の土はね
FENCE = flat("gg_fence", (0.52, 0.58, 0.55), 0.6)         # 亜鉛めっきに薄い緑の柵
FENCE_POST = flat("gg_fence_post", (0.66, 0.71, 0.68), 0.6)

# ---- 橋の端・橋脚・坑口
RETAIN = mottled("gg_retain", (0.62, 0.61, 0.57), 0.04, 2.4, 0.10, streak=0.18, streak_scale=2.0)
RETAIN_JOINT = flat("gg_retain_joint", (0.36, 0.355, 0.33), 0.9)
RETAIN_FOOT = flat("gg_retain_foot", (0.36, 0.35, 0.30), 0.9)
COLUMN = mottled("gg_column", (0.84, 0.825, 0.775), 0.04, 2.4, 0.08, streak=0.16, streak_scale=2.0)
PORTAL = mottled("gg_portal", (0.66, 0.65, 0.61), 0.04, 2.4, 0.12, streak=0.24, streak_scale=2.4)
PORTAL_JOINT = flat("gg_portal_joint", (0.42, 0.415, 0.39), 0.9)
INNER = mottled("gg_inner", (0.40, 0.395, 0.37), 0.05, 2.4, 0.12, streak=0.12)
DEEP = flat("gg_deep", (0.018, 0.019, 0.021), 0.95)
GRASS = flat("gg_grass", (0.095, 0.375, 0.045), 0.95)
PLATE = flat("gg_plate", (0.05, 0.13, 0.30), 0.6)
LAMP = flat("gg_lamp", (0.90, 0.90, 0.95), 0.4, "light_white")
IN, OUT = 4.32, 5.0           # 坑口の内の面・外の面
LINTEL, TOP = 3.16, 2 * H     # まぐさの下面・屋根
PARAPET = 0.40

# 高架の軌道の部品のうち、床より下の物の材質（札 b の物だけを外す）
BELOW = {G.CONC, G.UNDER, G.FASCIA, G.EDGE, G.STREAK, G.STREAK_DARK, G.DRIP, G.SEAM}


def normal_front(tag, rot):
    """札 w:<外向きの角度>・f:<同> が画面の手前を向くか"""
    return tag[:2] in ("w:", "f:") and math.cos(math.radians(float(tag[2:]) + rot + 45)) > 0.3


def upper(col):
    """高架の軌道の列 col の、床より上の部品だけと、回す角度"""
    m, rot = G.tile(col, False)
    m.parts = {k: v for k, v in m.parts.items() if not (k[0] == "b" and k[1] in BELOW)}
    if 6 <= col < 14:           # 升の外の重ね（LAP）まで同じ傾きにする。高架は升の辺で折るので、長い面が短い轍より高くなり、坂の下で轍が埋もれる
        slope = (1 + (col - 6) // 4) * H / 10
        for (tag, _), geos in m.parts.items():
            for vs, _f in geos if tag != "x" else ():
                for v in vs:
                    v.z += (v.y + 5 - min(max(v.y + 5, 0), 10)) * slope
    return m, rot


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


def foot(m, line, s, a, b, style, seed):
    """側壁・縁石の外の足元"""
    length = math.dist(*line(s * 4.4))
    if style == "a":
        band(m, line, s, APRON[1] - 0.05, EDGE_U, 0.03, GRAVEL, a, b)
        band(m, line, s, *APRON, 0.07, APRON_M, a, b)
        band(m, line, s, *GUTTER, 0.075, GUTTER_M, a, b)
        band(m, line, s, D.HALF, D.HALF + 0.012, 0.11, FOOT, a, b)
        n = round(length / 1.25)
        for i in range(n):            # 側溝のふた（1 枚おきに見える継ぎ目）
            t = (i + 0.5) / n
            w = 0.36 / length
            band(m, line, s, *GUTTER, 0.082, LID_JOINT if i % 4 else APRON_M, 0, 0, (t - w, t + w), "thin")
    else:
        band(m, line, s, D.HALF - 0.05, EDGE_U, 0.04, GRAVEL, a, b)
        rnd = np.random.default_rng(seed)
        for _ in range(round(length * 5)):     # 砕石の濃淡の粒
            t, u, w = rnd.uniform(0.02, 0.98), rnd.uniform(4.06, 4.78), rnd.uniform(0.07, 0.12)
            band(m, line, s, u, u + w, 0.055, GRAVEL_DARK if rnd.random() < 0.55 else GRAVEL_LIGHT, 0, 0, (t, t + w / length), "thin")
    rnd = np.random.default_rng(seed + 50)
    for _ in range(round(length * (0.6 if style == "a" else 1.8))):      # 縁の草。まとまりを散らす
        t, r = rnd.uniform(0.05, 0.93), rnd.uniform(0.13, 0.24)
        u = EDGE_U - 2 * r if style == "a" or rnd.random() < 0.65 else 4.04
        band(m, line, s, u, u + r, rnd.uniform(0.10, 0.26), WEED if rnd.random() < 0.7 else WEED_DRY, 0, 0, (t, t + 1.6 * r / length))


def fence(m, line, normal, length, a=0.0, b=0.0):
    """柵: 細い柱と横の材 2 本。line は柵の中心の線（引数なし）"""
    tag = f"f:{normal}"
    ln = lambda u: [(x + u * math.cos(math.radians(normal)), y + u * math.sin(math.radians(normal))) for x, y in line]
    for z in (FENCE_TOP - 0.14, 0.50):
        m.add(tag, FENCE, sweep(ln, rect(-0.05, 0.05, z, z + 0.13), a, b))
    n = max(1, round(length / 1.25))
    for i in range(n):
        t, w = (i + 0.5) / n, 0.075 / length
        m.add(tag, FENCE_POST, sweep(ln, rect(-0.075, 0.075, 0, FENCE_TOP + 0.05), span=(t - w, t + w)))


def ground_tile(col, style):
    m, rot = upper(col)
    slope = 0 if not 6 <= col < 14 else (1 + (col - 6) // 4) * H / 10
    if style == "b":            # 側壁を低い縁石にする（坂はずらす前の高さに戻して縮める）
        for (tag, _), geos in m.parts.items():
            if tag.startswith("w:"):
                for vs, _f in geos:
                    for v in vs:
                        base = (v.y + 5) * slope
                        v.z = base + (v.z - base) * CURB_K
    p = M.Parts()
    for i, (line, s, normal, a, b) in enumerate(lines_of(col)):
        foot(p, line, s, a, b, style, 7 * i + 3)
        if style == "b":
            pts = line(s * FENCE_U)
            if 2 <= col < 6:
                pts = [pts[0], (pts[1][0], FENCE_U)]
            fence(p, pts, normal, math.dist(*pts), a, b)
    if 2 <= col < 6:            # 行き止まりの奥
        back = lambda u: [(-EDGE_U, u), (EDGE_U, u)]
        mat = APRON_M if style == "a" else GRAVEL
        edge = D.HALF - D.WALL      # 車止めの奥の床（高架は床版の上面が見える所）
        p.add("b", G.CONC, box(-edge, edge, G.STOP_Y - 0.2, G.END - D.WALL + 0.02, 0, 0.015))
        p.add("b", mat, sweep(back, rect(G.END - 0.02, EDGE_U, 0, 0.035)))
        if style == "b":
            fence(p, [(-FENCE_U, FENCE_U), (FENCE_U, FENCE_U)], 90, 2 * FENCE_U)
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
                corner_box(D.HALF, EDGE_U, 0.03 if style == "a" else 0.04, GRAVEL)
                if style == "a":
                    corner_box(D.HALF, APRON[1], 0.07, APRON_M)
                else:
                    c, e = FENCE_U, 5 + LAP
                    fence(p, [(sx * c, sy * c), (sx * e, sy * c)], 90 * sy, e - c)
                    fence(p, [(sx * c, sy * c), (sx * c, sy * e)], 0 if sx > 0 else 180, e - c)
    if slope:
        for geos in p.parts.values():
            for vs, _ in geos:
                for v in vs:
                    v.z += (v.y + 5) * slope
    for (tag, mat), geos in p.parts.items():
        m.add(tag, mat, *geos)
    return m, rot


class Stage(G._Stage):
    """柵（札 f）も影を落とさない（影が画素より細く、点線のむらになる）"""

    def _place(self, jobs):
        obs = super()._place(jobs)
        for (ob, _), tag in zip(obs, [t for parts, _r, _w in jobs for t, _m in parts.parts]):
            if tag.startswith("f:"):
                ob.visible_shadow = False
        return obs


def run(name, jobs):
    """jobs = {(行, 列): (部品, 回す角度, which)} を描いて {(行, 列): 絵} を返す"""
    with Stage(name) as st:
        return dict(zip(jobs, st.render(list(jobs.values()))))


def ground_cells(name, style, cols=range(23)):
    jobs = {}
    for col in cols:
        m, rot = ground_tile(col, style)
        jobs[0, col] = (m, rot, lambda t: t != "x")
        # 手前の絵: 柵はどの形でも、側壁は高架と同じく坂・角・分岐だけ
        near = lambda t, rot=rot, col=col: normal_front(t, rot) and (t[0] == "f" or col >= 6)
        if any(near(t) for t, _ in m.parts):
            jobs[1, col] = (m, rot, near)
    return run(name, jobs)


# ---------------------------------------------------------------- 橋
def yz(m, tag, mat, pts, u0, u1):
    """(y, z) の多角形を x の u0〜u1 に押し出し、両側に置く"""
    m.add(tag, mat, ex_x(pts, u0, u1), ex_x(pts, -u1, -u0))


def bridge_end(kind, steps):
    """橋の端（岸が南）。ramp は平らな地面から上る坂、start は北へ下る坂の上の平らな床"""
    m, _ = upper(6 + 4 * (steps - 1) if kind == "ramp" else 0)
    rise = steps * H
    f = (lambda y: rise * (y + 5) / 10) if kind == "ramp" else (lambda y: 0.0)
    g = (lambda y: 0.0) if kind == "ramp" else (lambda y: -rise * (y + 5) / 10)
    at = lambda d: -5 + 10 * d / rise       # 床から地面までが d になる y
    y0, e = at(D.SLAB), 5 + LAP
    # 床版の側面（地面より下は描かない）
    lo, hi = D.HALF - D.WALL, D.HALF
    yz(m, "b", G.FASCIA, [(-5, g(-5)), (y0, g(y0)), (e, f(e) - D.SLAB), (e, f(e)), (-5, f(-5))], lo, hi)
    yz(m, "b", G.EDGE, [(y0, f(y0) - D.SLAB), (e, f(e) - D.SLAB), (e, f(e) - D.SLAB + 0.09), (y0, f(y0) - D.SLAB + 0.09)], lo, hi + 0.006)
    # 擁壁: 床版の下を地面まで塞ぐ
    core_u = D.HALF - 0.10
    pts = [(-5, g(-5)), (e, g(e)), (e, f(e) - 0.03), (-5, f(-5) - 0.03)]
    m.add("b", RETAIN, ex_x(pts, -core_u, core_u))
    for y in (-2.5, 0.0, 2.5):
        if y > y0 + 0.3:
            yz(m, "b", RETAIN_JOINT, [(y - 0.06, g(y)), (y + 0.06, g(y)), (y + 0.06, f(y) - D.SLAB), (y - 0.06, f(y) - D.SLAB)], core_u, core_u + 0.012)
            for dy, k in ((0.24, 0.55), (-1.1, 0.35)):       # 目地の脇と床版の縁の下の雨だれ
                t = f(y + dy) - D.SLAB
                b = t + (g(y + dy) - t) * k
                yz(m, "b", G.DRIP, [(y + dy - 0.10, b), (y + dy + 0.10, b), (y + dy + 0.10, t), (y + dy - 0.10, t)], core_u, core_u + 0.008)
    ym = at(D.SLAB + 0.16)
    yz(m, "b", RETAIN_FOOT, [(ym, g(ym)), (e, g(e)), (e, g(e) + 0.16), (ym, g(ym) + 0.16)], core_u, core_u + 0.015)
    for s in (-1, 1):                   # 地上の軌道の砕石の縁を、擁壁の足元で細くして終える
        ring = [(s * core_u, -e), (s * EDGE_U, -e), (s * EDGE_U, -2.5), (s * (core_u + 0.1), 4.6), (s * core_u, 4.6)]
        m.add("b", GRAVEL, _prism([(x, y, g(y)) for x, y in ring], [(x, y, g(y) + 0.03) for x, y in ring]))
    # 橋の側の橋台: 擁壁より少し張り出した受けの柱形
    ya = 3.95
    if f(ya) - g(ya) > 1.2:
        yz(m, "b", G.PIER, [(ya, g(ya)), (e, g(e)), (e, f(e) - D.SLAB), (ya, f(ya) - D.SLAB)], core_u, core_u + 0.09)
    # 端の面（奥の岸から見える側）: 桁を受ける段と雨筋
    z0, z1 = g(5), f(5) - D.GIRDER
    if z1 - z0 > 0.6:
        m.add("b", G.PIER, box(-core_u - 0.09, core_u + 0.09, e, e + 0.02, z1 - 0.34, z1))
        for x, w, k in ((-2.7, 0.10, 0.6), (-1.2, 0.07, 0.4), (0.9, 0.11, 0.7), (2.5, 0.08, 0.5)):
            m.add("b", G.DRIP, box(x - w, x + w, e, e + 0.012, z1 - 0.34 - (z1 - z0 - 0.4) * k, z1 - 0.34))
    return m


def bridge_pillar():
    """橋脚の 1 段（同じ絵が積まれるので、頭と根元は付けない）。太さは高架の柱と同じ"""
    m, n, r = M.Parts(), 24, G.PILLAR_R
    turn = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    m.add("b", COLUMN, ([Vector((x, y, z)) for z in (0, H + 0.02) for x, y in turn],
                        [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]))
    for deg, w in ((-20, 0.07), (-62, 0.05)):
        t = math.radians(deg)
        x, y = (r + 0.012) * math.cos(t), (r + 0.012) * math.sin(t)
        m.add("b", G.PIER_WET, box(x - w, x + w, y - w, y + w, 0, H))
    return m


def bridge_cells(name):
    jobs = {}
    for col in (0, 1):
        m, rot = G.tile(col, False)
        jobs[0, col] = (m, rot, lambda t: t != "x")
    for i, (kind, steps) in enumerate((("ramp", 1), ("ramp", 2), ("start", 1), ("start", 2))):
        for k in range(4):
            m, rot = bridge_end(kind, steps), 90 * k
            jobs[0, 2 + 4 * i + k] = (m, rot, lambda t: t != "x")
            if kind == "ramp":
                jobs[1, 2 + 4 * i + k] = (m, rot, lambda t, rot=rot: normal_front(t, rot))
    jobs[0, 18] = (bridge_pillar(), 0, lambda t: True)
    return run(name, jobs)


# ---------------------------------------------------------------- 坑口
def portal():
    """口が南、丘の高い側が北。札 w:<角度> は側の壁、r は屋根・まぐさ・胸壁（いつも手前の絵にも入る）、b は中"""
    m, _ = upper(0)
    parts, m.parts = m.parts, {}
    for (tag, mat), geos in parts.items():
        if tag != "x":
            m.add("b" if tag[:2] == "w:" else tag, mat, *geos)
    f = -5.0
    m.add("b", INNER, box(-IN, IN, f - LAP, 5, -0.2, 0))
    m.add("b", DEEP, box(-IN, IN, 4.86, 4.98, 0, LINTEL))
    for s, tag in ((1, "w:0"), (-1, "w:180")):
        x0, x1 = sorted((s * (IN + 0.05), s * OUT))
        m.add(tag, PORTAL, box(x0, x1, f, 5, 0, TOP))
        a, b = sorted((s * IN, s * (IN + 0.05)))
        m.add("b", INNER, box(a, b, f + 0.02, 5, 0, LINTEL))
        a, b = sorted((s * (IN - 0.10), s * IN))
        for y in (-4.1, -2.7, -1.3):                # 中の足元の灯（奥の壁に並ぶ。これより高いとまぐさに隠れる）
            m.add("b", LAMP, box(a, b, y - 0.24, y + 0.24, 0.98, 1.18))
        m.add("b", PORTAL_JOINT, box(a, b, f + 0.3, 4.8, 1.50, 1.64))      # 中の壁のケーブル
        x0, x1 = sorted((s * OUT, s * (OUT + 0.012)))
        for y in (-2.5, 0.0):                       # 側の壁の目地
            m.add(tag, PORTAL_JOINT, box(x0, x1, y - 0.06, y + 0.06, 0, TOP))
        for y, k in ((-4.2, 0.6), (-1.7, 0.5), (0.9, 0.6)):
            m.add(tag, G.DRIP, box(x0, x1, y - 0.1, y + 0.1, TOP - 1.7 * k, TOP))
        x0, x1 = sorted((s * (OUT - 0.42), s * OUT))
        m.add("r", G.FASCIA, box(x0, x1, f, 5, TOP, TOP + 0.10))              # 屋根の脇の笠石
    m.add("r", PORTAL, box(-OUT, OUT, f, 5, LINTEL, TOP))
    m.add("r", GRASS, box(-OUT + 0.42, OUT - 0.42, f + 0.4, 5 + LAP, TOP, TOP + 0.06))
    # 口の縁取り・まぐさ・胸壁
    d = f - 0.05
    m.add("r", G.CAP, box(-IN - 0.20, IN + 0.20, d, f, LINTEL, LINTEL + 0.20))
    for s, tag in ((1, "w:0"), (-1, "w:180")):
        x0, x1 = sorted((s * IN, s * (IN + 0.20)))
        m.add(tag, G.CAP, box(x0, x1, d, f, 0, LINTEL + 0.02))
        x0, x1 = sorted((s * (IN + 0.21), s * OUT))
        m.add(tag, RETAIN_FOOT, box(x0, x1, f - 0.012, f, 0, 0.22))
    for x, w, k in ((-3.3, 0.09, 0.8), (-1.9, 0.07, 0.5), (2.2, 0.10, 0.9), (3.6, 0.07, 0.6)):
        m.add("r", G.DRIP, box(x - w, x + w, f - 0.012, f, TOP - 0.6 * k, TOP))
    m.add("r", PLATE, box(-0.75, 0.75, f - 0.07, f, LINTEL + 0.36, LINTEL + 0.72))
    m.add("r", PORTAL, box(-OUT, OUT, f, f + 0.42, TOP, TOP + PARAPET))
    m.add("r", PORTAL_JOINT, box(-OUT, OUT, f - 0.012, f, TOP - 0.05, TOP + 0.05))
    m.add("r", G.CAP, box(-OUT, OUT, f - 0.08, f + 0.50, TOP + PARAPET, TOP + PARAPET + 0.13))
    z = TOP + PARAPET + 0.13      # 胸壁の上の転落防止の柵
    m.add("f:270", FENCE, box(-OUT + 0.2, OUT - 0.2, f + 0.16, f + 0.26, z + 0.52, z + 0.65))
    for x in POSTS:
        m.add("f:270", FENCE_POST, box(x - 0.075, x + 0.075, f + 0.135, f + 0.285, z, z + 0.65))
    return m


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
    if rot < 180:                   # 口のある手前の辺は、隣の軌道とのすき間が出ないように 1 行広げる
        ok |= np.roll(ok, 1, axis=0)
    return ok


def portal_cells(name):
    jobs = {}
    for k in range(4):
        m, rot = portal(), 90 * k
        jobs[0, k] = (m, rot, lambda t: True)
        jobs[1, k] = (m, rot, lambda t, rot=rot: t == "r" or t[0] == "f" or normal_front(t, rot))
    cells = run(name, jobs)
    special = np.array(sorted(core.SPECIAL_COLORS)) if isinstance(next(iter(core.SPECIAL_COLORS)), tuple) else np.zeros((0, 3))
    yy, xx = np.mgrid[:core.CELL, :core.CELL] + 0.5
    s, t = (xx - ropeway.CX) / ropeway.KX, (yy - ropeway.CY) / ropeway.KY
    wx, wy = (s + t) / 2, (s - t) / 2       # 床の高さでの世界の座標
    for k in range(4):
        back, front = cells[0, k], cells[1, k]
        if k < 2:                   # 口の中は奥ほど暗くする（床の高さで測るので、壁は上ほど暗い）
            depth = wy + 5 if k == 0 else 5 - wx
            inside = (front[..., 3] == 0) & (back[..., 3] == 255) & (depth > 0)
            inside &= ~(back[..., None, :3] == special[None, None]).all(-1).any(-1)
            dark = 1 - 0.72 * np.clip(depth / 9, 0, 1) ** 0.8
            back[inside, :3] = (back[inside, :3] * dark[inside][:, None]).astype(np.uint8)
        for im in (back, front):
            im[~hull_mask(90 * k)] = 0
            v = im[..., :3].astype(int)
            grass = (im[..., 3] == 255) & (v[..., 1] - np.maximum(v[..., 0], v[..., 2]) >= portal_turf.GREEN)
            im[grass, :3] = portal_turf._tiled(portal_turf.turf_map(core.SCALE), im.shape)[grass]
    return cells
