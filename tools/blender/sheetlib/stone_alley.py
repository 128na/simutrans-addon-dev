"""幅の狭い石段の路地の way（道路の属性。AMI。#2099、ADR 0076）のシート。

タイルを G 刻みの格子に切り、升ごとに高さと色を決めて、段・石・縁石のメッシュを作る。色は面の向きの陰影まで決めて、発光の材質で描く。
- 両脇は何も描かず、ゲームの地面を見せる（坂の升は地面の明るさが違うので、縁に地面の色を描き込まない）
- 坂は 1 段も 2 段も石段。段の境は 10/n の間隔で、升の両端は踏面の半分にする: 踏面の高さが升の端で隣の平地とそろい（境に線が出ない）、
  坂が続くと半分どうしが 1 つの踏面になる
- 手すりは坂の奥側（北か西）の 1 本だけで、奥の絵に描き込む。升の両端に柱を立てる（坂の端で横棒が切れて見えない）
- 夜の光は半透明の発光色（docs/reference/pak-image-color.md の 6 章）。way の絵は 1 枚なので、光の画素の下に透けるのは石でなく地面になる。
  地面の草と混ざって石の灰に近くなる色と段を使い、昼は石と見分けにくくする
並び・持ち分・つなぎの辺は歩道のシート（sidewalk.py の _jobs）と同じ。
"""
import math
import os

import bpy
import numpy as np

from sheet_rows import SIDEWALK_SNOW_ROWS

from . import sheetlib as _s
from .cells import _BAYER, ROAD_CY, _ground_mask, dither_alpha, load_rgba8, make_sheet, render_cell, save_rgba, spread_rows, widen_columns
from .core import CELL, PX_PER_UNIT, SCALE, SPECIAL, TILE, TRANSPARENT, H, clear_models, set_anchor
from .sidewalk import FENCE_RISE, STAIR_AXIS, _jobs

G, PAD = 0.05, 0.6             # 格子の刻みと、タイルの外へ延ばす量（持ち分で切る）
HALF_W = 2.25                  # 路地の半幅（縁石の外の縁まで。タイルの 45%）
CURB = 0.40                    # 縁石の幅
FILLET = 1.0                   # T 字・十字の内の角の丸み
STEPS = {"up": 5, "up2": 8}    # 1 升の段の数（1 段の坂・2 段の坂）
FLAT_ROWS, CURVE_ROWS = 8, 6   # 平らな升の石の列の数
Z_STONE, Z_KERB = 0.08, 0.17   # 踏面と縁石の上面の高さ
NOSE = 0.22                    # 段鼻の明るい帯の幅
JOINT = 0.075                  # 目地の幅の半分
ROUND = 0.32                   # 石の角の丸み
BEND = 0.055                   # 石ごとの、列の境の前後のずれ（段の線が石の継ぎ目で折れる）

STONE, STONE_VAR, STONE_WARM = (163, 155, 138), 12, 7
JOINT_RGB = (100, 96, 76)
NOSE_RGB = (194, 187, 170)
RISER_RGB = (80, 74, 63)
KERB_RGB, KERB_SIDE = (152, 145, 129), (92, 87, 75)
SNOW_SIDE, SNOW_RISER = (196, 199, 214), (150, 155, 176)

RAIL_TOP, RAIL_SIDE = (92, 68, 48), (58, 43, 32)
RAIL_H, RAIL_T, RAIL_W = 0.95, 0.20, 0.16   # 手すりの高さ（縁石の上面から）・横棒の太さ（縦・横）
POST_W = 0.17
POSTS = (0.10, 2.5, 5.0, 7.5, 9.90)         # 柱の位置（坂を上る向き。升の両端は必ず柱）
LAMPS = (2.5, 7.5)                          # 足元の灯を付ける柱（坂が続いても 5 ごとに並ぶ）

GLOW = SPECIAL["window_lit1"][0]            # 石に落ちる光（昼は薄い藤色。草と混ざると石の灰になる。夜は黄）
LENS = SPECIAL["window_lit2"][0]            # 灯（昼は暗い灰、夜は黄）
LENS_LEVEL = 28                             # 灯の濃さ（31 段）
GLOW_IN, GLOW_R = 0.70, (1.55, 2.0)         # 光の中心（手すりから内へ）と、半径（坂の向き・横）
GLOW_SUMMER = (13, 17)                     # 夏の光の、縁と中心の段。強くすると昼に藤色、弱くすると草の緑が見える
GLOW_SNOW = 7.4                            # 雪の光のいちばん濃い所の段

UPZ = PX_PER_UNIT * math.sin(math.radians(60))   # 高さ 1 が画面で上へ何画素か
KX = PX_PER_UNIT * math.sin(math.radians(45))    # x + y が 1 で横へ何画素か（縦は x − y が 1 でこの半分）
DIRS = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}


def _lin(c):
    c = np.clip(np.asarray(c, float) / 255, 0, 1)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _material():
    m = bpy.data.materials.get("stone_alley_vc")
    if m is None:
        m = bpy.data.materials.new("stone_alley_vc")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        a, e, o = (nt.nodes.new(k) for k in ("ShaderNodeVertexColor", "ShaderNodeEmission", "ShaderNodeOutputMaterial"))
        a.layer_name = "col"
        nt.links.new(a.outputs[0], e.inputs[0])
        nt.links.new(e.outputs[0], o.inputs[0])
    return m


def _quads(v, col):
    """v: (n,4,3) の四角、col: (n,3) の画面の色"""
    n = len(v)
    me = bpy.data.meshes.new("stone_alley")
    me.vertices.add(4 * n)
    me.vertices.foreach_set("co", v.reshape(-1).astype(np.float32))
    me.loops.add(4 * n)
    me.loops.foreach_set("vertex_index", np.arange(4 * n, dtype=np.int32))
    me.polygons.add(n)
    me.polygons.foreach_set("loop_start", np.arange(0, 4 * n, 4, dtype=np.int32))
    me.update(calc_edges=True)
    at = me.color_attributes.new("col", "FLOAT_COLOR", "CORNER")
    at.data.foreach_set("color", np.repeat(np.c_[_lin(col), np.ones(n)], 4, 0).reshape(-1).astype(np.float32))
    me.materials.append(_material())
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("stone_alley", me))


# ---------------------------------------------------------------- 路地の形
def _field(name, exits, x, y):
    """(縁石の外の縁からの距離 e〔内が負〕, 道に沿う位置 0〜10, 横の位置)"""
    r = HALF_W
    ns, ew = (y + 5, x), (x + 5, y)
    if name == "single":
        q = 0.5
        a, b = np.abs(x) - r + q, np.abs(y) - r + q
        return np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - q, *ns
    if name.startswith("curve"):
        cx, cy = 5 * (1 if "e" in exits else -1), 5 * (1 if "n" in exits else -1)
        rho = np.hypot(x - cx, y - cy)
        th = np.arctan2(np.abs(x - cx), np.abs(y - cy)) / (math.pi / 2) * 10
        return np.abs(rho - 5) - r, th, rho - 5
    u, v = np.abs(x) - r, np.abs(y) - r
    if len(exits) == 1:
        ax, ay = DIRS[exits]
        return np.maximum(u if ay else v, -(x * ax + y * ay) - r), *(ns if ay else ew)
    if set(exits) == {"n", "s"}:
        return u, *ns
    if set(exits) == {"e", "w"}:
        return v, *ew
    hx = np.where(x > 0, "e" in exits, "w" in exits)
    hy = np.where(y > 0, "n" in exits, "s" in exits)
    both = np.where((u < FILLET) & (v < FILLET), FILLET - np.hypot(FILLET - u, FILLET - v), np.minimum(u, v))
    e = np.where(hx & hy, both, np.where(hy, u, v))
    if {"n", "s"} <= set(exits):
        pick = hx & (np.abs(x) > np.maximum(np.abs(y), 1.25))
    else:
        pick = ~(hy & (np.abs(y) > np.maximum(np.abs(x), 1.25)))
    return e, np.where(pick, ew[0], ns[0]), np.where(pick, ew[1], ns[1])


def _stones(s, p, n, stair, seed, bend=BEND):
    """石の並び → (石の明るさのむら, 色味のむら〔-1〜1〕, 目地からの距離, 列の番号, 列の手前の境から, 列の奥の境まで)。
    stair なら境は (k + 0.5) * 10 / n で、列は 0〜n（両端は踏面の半分。隣の升の坂とつながるので、同じ石にする）"""
    rng = np.random.default_rng(seed)
    rows = n + 1 if stair else n
    if stair:
        b = (np.arange(n) + 0.5) * TILE / n
    else:
        b = np.linspace(0, TILE, n + 1)[1:-1] + rng.uniform(-0.16, 0.16, n - 1)
        s = np.mod(s, TILE)
    half, m_max = HALF_W - CURB, 4
    cut, mid, count = np.full((rows, m_max + 1), 99.0), np.zeros((rows, m_max)), np.zeros(rows, int)
    for k in range(rows):
        m = 4 - (k + seed) % 2
        c = np.linspace(-half, half, m + 1)
        c[1:-1] += rng.uniform(-0.26, 0.26, m - 1)
        mid[k, :m], count[k] = (c[1:] + c[:-1]) / 2, m
        c[[0, -1]] = -99, 99            # 縁石との境の目地は縁石の側で描く（内の角の丸みで、石の外が全部目地の色にならないように）
        cut[k, :m + 1] = c
    t1, t2, off, tilt = (rng.uniform(-1, 1, (rows, m_max)) for _ in range(4))
    if stair:
        cut[-1], mid[-1], count[-1], t1[-1], t2[-1] = cut[0], mid[0], count[0], t1[0], t2[0]
    col = lambda k: np.clip((p[..., None] >= cut[k]).sum(-1) - 1, 0, count[k] - 1)
    low = np.full(s.shape, -99.0 if stair else 0.0)
    high = np.full(s.shape, 99.0 if stair else TILE)
    row = np.zeros(s.shape, int)
    for i, pos in enumerate(b, 1):      # 列 i-1 と i の境。列 i の石ごとに少し前後し、少し傾く
        j = col(i)
        line = pos + bend * (off[i, j] + 0.9 * tilt[i, j] * (p - mid[i, j]))
        after = s >= line
        low, row = np.where(after, line, low), np.where(after, i, row)
        high = np.where(~after & (high > line), line, high)
    j = np.zeros(s.shape, int)
    for k in range(rows):
        j = np.where(row == k, col(k), j)
    du = np.minimum(s - low, high - s)
    dv = np.minimum(p - cut[row, j], cut[row, j + 1] - p)
    dj = np.where((du < ROUND) & (dv < ROUND), ROUND - np.hypot(ROUND - du, ROUND - dv), np.minimum(du, dv))
    return t1[row, j], t2[row, j], dj, row, s - low, high - s


def _slope_of(stair):
    if not stair:
        return lambda x, y: np.zeros_like(x)
    (ax, ay), rise, _n = stair
    return lambda x, y: rise * np.clip(ax * x + ay * y + 5, 0, 10) / 10


def _build_ground(name, exits, stair, snow):
    """石と縁石。stair は (上がる向き, 高さ, 段の数)。snow は雪の色の範囲（下限, 上限）か None"""
    size = int(round((TILE + 2 * PAD) / G))
    c = -5 - PAD + (np.arange(size) + 0.5) * G
    x, y = np.meshgrid(c, c, indexing="ij")
    e, s, p = _field(name, exits, x, y)
    slope = _slope_of(stair)
    grain = np.random.default_rng(5).normal(0, 1, (size // 3 + 2,) * 2).repeat(3, 0).repeat(3, 1)[:size, :size, None]
    if stair:
        (ax, ay), rise, n = stair
        s = ax * x + ay * y + 5
        away = ax > 0 or ay < 0        # 手前へ上る坂は蹴上げが見えず、踏面の奥の側が次の段に隠れる
        seed = 11 + n + 2 * list(STAIR_AXIS.values()).index((ax, ay))
    else:
        n, seed = (CURVE_ROWS if name.startswith("curve") else FLAT_ROWS), 8 + sum(map(ord, name)) % 7
    t1, t2, dj, k, u, ahead = _stones(s, p, n, bool(stair), seed, 0.0 if snow and stair else BEND)   # 雪の段は、蹴上げの線が途切れて見えるので折らない
    t1, t2, joint = t1[..., None], t2[..., None], dj < JOINT
    if snow:
        lo, hi = (np.array(v, float) for v in snow)
        col = lo + (hi - lo) * 0.42 + 1.6 * t1 + 1.2 * grain
        col = np.where(joint[..., None], col - (12, 11, 8), col)
    else:
        col = np.array(STONE, float) + STONE_VAR * t1 + STONE_WARM * t2 * np.array([1, .2, -.9]) + 2.2 * grain
        col = col * (0.90 + 0.10 * np.clip(dj / 0.3, 0, 1))[..., None]      # 丸み: 目地の近くを暗く
        col = np.where(joint[..., None], np.array(JOINT_RGB, float), col)
    z = np.full(x.shape, Z_STONE)
    if stair:
        z = rise * k / n + Z_STONE
        gap = joint & (u > 0.14) & (np.minimum(u, ahead) > JOINT)            # 石と石の継ぎ目（段鼻の帯にも細く出す）
        nose = (u < NOSE)[..., None]
        nc = np.array(snow[1] if snow else NOSE_RGB, float) + (0 if snow else 8) * t1
        col = np.where(nose, np.where(gap[..., None] & (not snow), nc * 0.80, nc), col)
        # 段の奥の影。手前へ上る坂は、次の段に隠れない所まで寄せて、段の境の線にする
        hidden = rise / n * UPZ / KX if away else 0.0
        dark = ahead < hidden + (0.26 if away else 0.14)
        shade = (SNOW_RISER if away else lo - 12) if snow else col * (0.52 if away else 0.74)
        col = np.where(dark[..., None], shade, col)
    # 縁石: 外の縁は石ごとに少し出入りする
    pitch = TILE / 11
    kn = np.floor(np.mod(s, TILE) / pitch)
    h1, h2 = np.sin(kn * 12.9 + np.sign(p) * 3.3), np.sin(kn * 7.7 + np.sign(p) * 1.9)
    keep = e <= 0.055 * h2 - 0.02
    kerb = keep & (e > -CURB)
    ks = np.mod(s, pitch)
    kj = (np.minimum(ks, pitch - ks) < 0.055) | (e < -CURB + 0.06)
    if snow:
        kc = hi + 0.8 * grain - 2
        kc = np.where((e < -CURB + 0.08)[..., None], lo - (6, 6, 4), kc)
    else:
        kc = np.array(KERB_RGB, float) + 10 * h1[..., None] + 2 * grain
        kc = kc + (np.array([112., 122, 84]) - kc) * (0.30 * (h2 > 0.72))[..., None]   # ところどころの苔
        kc = np.where(kj[..., None], kc * 0.76, kc)
    col = np.where(kerb[..., None], kc, col)
    flat = ~kerb & bool(stair)
    z = np.where(kerb, Z_KERB, z)
    # 升の四隅の高さ（踏面は平ら、縁石は坂なり）
    x0, x1, y0, y1 = x - G / 2, x + G / 2, y - G / 2, y + G / 2
    hz = lambda X, Y: np.where(flat, z, z + slope(X, Y))
    z00, z10, z11, z01 = hz(x0, y0), hz(x1, y0), hz(x1, y1), hz(x0, y1)
    q = lambda *pts: np.stack([np.stack(pt, -1) for pt in pts], -2)
    vs, cs = [q((x0, y0, z00), (x1, y0, z10), (x1, y1, z11), (x0, y1, z01))[keep]], [col[keep]]
    # 縦の面: 南向き（画面の左下）と東向き（右下）。隣の升より高い所に張る
    for face in "se":
        lo_a, lo_b = np.full(x.shape, -9.), np.full(x.shape, -9.)
        if face == "s":
            lo_a[:, 1:], lo_b[:, 1:], nk = z01[:, :-1], z11[:, :-1], np.pad(keep, ((0, 0), (1, 0)))[:, :-1]
            A, B, za, zb = (x0, y0), (x1, y0), z00, z10
        else:
            lo_a[:-1], lo_b[:-1], nk = z00[1:], z01[1:], np.pad(keep, ((0, 1), (0, 0)))[1:]
            A, B, za, zb = (x1, y0), (x1, y1), z10, z11
        lo_a, lo_b = np.where(nk, lo_a, slope(*A)), np.where(nk, lo_b, slope(*B))
        sel = keep & ((za - lo_a > 1e-3) | (zb - lo_b > 1e-3))
        light = 1.0 if snow else 1.06 if face == "s" else 0.92
        fc = np.array(SNOW_SIDE if snow else KERB_SIDE, float) * light * np.ones(x.shape + (1,))
        if stair and ((face == "s" and ay > 0) or (face == "e" and ax < 0)):
            rc = np.array(SNOW_RISER if snow else RISER_RGB, float) * light + (0 if snow else 7) * t2
            fc = np.where(flat[..., None], rc, fc)
        vs.append(q((*A, za), (*B, zb), (*B, np.minimum(lo_b, zb)), (*A, np.minimum(lo_a, za)))[sel])
        cs.append(fc[sel])
    _quads(np.concatenate(vs), np.concatenate(cs))


# ---------------------------------------------------------------- 手すりと夜の光
def _rail_line(stair):
    """手すりの線: 坂を上る向きの位置 t → (x, y, 縁石の上面の高さ)。奥側（南北の坂は西、東西の坂は北）"""
    (ax, ay), rise, _n = stair
    side = HALF_W - CURB / 2
    off = (-side, 0) if ay else (0, side)
    return lambda t: (ax * (t - 5) + off[0], ay * (t - 5) + off[1], rise * min(max(t, 0), 10) / 10 + Z_KERB)


def _build_rail(stair):
    at = _rail_line(stair)
    top, side = np.array(RAIL_TOP, float), np.array(RAIL_SIDE, float)
    (ax, ay), _rise, _n = stair
    w = np.array([abs(ay), abs(ax)]) * RAIL_W / 2
    vs, cs = [], []
    for a, b in ((-0.05, 0.0), (0.0, 10.0), (10.0, 10.05)):
        (xa, ya, za), (xb, yb, zb) = at(a), at(b)
        za, zb = za + RAIL_H, zb + RAIL_H
        near = (w[0], -w[1])          # 画面の手前の側（東か南）
        vs += [[(xa - w[0], ya - w[1], za), (xb - w[0], yb - w[1], zb), (xb + w[0], yb + w[1], zb), (xa + w[0], ya + w[1], za)],
               [(xa + near[0], ya + near[1], za - RAIL_T), (xb + near[0], yb + near[1], zb - RAIL_T), (xb + near[0], yb + near[1], zb), (xa + near[0], ya + near[1], za)]]
        cs += [top, side]
    d = POST_W / 2
    for t in POSTS:
        px, py, pz = at(t)
        z1 = pz + RAIL_H - 0.02
        vs += [[(px - d, py - d, pz), (px + d, py - d, pz), (px + d, py - d, z1), (px - d, py - d, z1)],
               [(px + d, py - d, pz), (px + d, py + d, pz), (px + d, py + d, z1), (px + d, py - d, z1)]]
        cs += [(top + side) / 2, side]
    _quads(np.array(vs, float), np.array(cs, float))


def _lights(im, stone, stair, snow):
    """足元の灯と、石に落ちる光 → [(画素の真偽, 色, アルファ)]。im には灯の笠を描き足す。stone は石の見えている画素"""
    at, (ax, ay) = _rail_line(stair), stair[0]
    inward = (1, 0) if ay else (0, -1)
    yy, xx = np.mgrid[0:CELL, 0:CELL] + 0.5
    lens, pool = np.zeros((CELL, CELL), bool), np.zeros((CELL, CELL))
    to_px = lambda x, y, z: (CELL / 2 + KX * (x + y), ROAD_CY + KX / 2 * (x - y) - UPZ * z)
    rise = stair[1] / TILE
    for t in LAMPS:
        x, y, z = at(t)
        px, py = to_px(x + inward[0] * 0.17, y + inward[1] * 0.17, z + 0.30)
        k, cx, cy = SCALE, int(round(px)), int(round(py))
        box = (slice(cy, cy + 2 * k), slice(cx - k, cx + k))
        lens[box] = True
        im[cy - k:cy, cx - k:cx + k] = (*RAIL_SIDE, 255)
        # 光の中心からのずれを、坂の面の上の (坂の向き a, 横 b) に戻す
        gx, gy = to_px(x + inward[0] * GLOW_IN, y + inward[1] * GLOW_IN, z)
        A = (KX * (ax + ay), KX / 2 * (ax - ay) - UPZ * rise)
        B = (KX * (inward[0] + inward[1]), KX / 2 * (inward[0] - inward[1]))
        det = A[0] * B[1] - A[1] * B[0]
        dx, dy = xx - gx, yy - gy
        a, b = (dx * B[1] - dy * B[0]) / det, (A[0] * dy - A[1] * dx) / det
        r = np.hypot(a / GLOW_R[0], b / GLOW_R[1])
        pool = np.maximum(pool, np.where(r < 1, 0.5 + 0.5 * np.cos(math.pi * r), 0))
    rgb = im[..., :3].astype(float)
    tread = stone & ~lens & (rgb.mean(-1) > (200 if snow else 120))         # 蹴上げと目地は光らせない（夜も段と読める）
    if snow:
        alpha = dither_alpha(pool * GLOW_SNOW)
    else:
        tiled = np.tile(_BAYER, (CELL // 4, CELL // 4))
        lv = np.floor(GLOW_SUMMER[0] + (GLOW_SUMMER[1] - GLOW_SUMMER[0]) * pool + tiled).astype(int)
        lv[lv == 16] = 15                                                   # 8・16・24 段は本体の計算が粗い
        alpha = np.where(np.clip(pool * 1.7 - 0.12, 0, 1) > tiled, 255 - 8 * (31 - lv), 0).astype(np.uint8)
    return [(tread & (alpha > 0), GLOW, alpha), (lens, LENS, np.full((CELL, CELL), 255 - 8 * (31 - LENS_LEVEL), np.uint8))]


# ---------------------------------------------------------------- セルとシート
def _shot(cname, mask, threshold):
    im = load_rgba8(render_cell(cname)).copy()
    im[..., 3] = np.where((im[..., 3] >= threshold) & mask, 255, 0)
    return im


def _stair(name):
    """坂の名前（up12・up2_9 など）→ (上がる向き, 高さ, 段の数)"""
    kind, two = name.rsplit("_", 1)[-1].replace("up", ""), name.startswith("up2_")
    return STAIR_AXIS[kind], (2 if two else 1) * H, STEPS["up2" if two else "up"]


def _cell(cname, name, exits, slope, snow):
    """1 セルを描く → (PNG のパス, 夜の光)"""
    stair = _stair(name) if slope else None
    own = _ground_mask(slope, None, ROAD_CY)
    clear_models()
    _build_ground(name, exits, stair, snow)
    im = _shot(cname + "_ground", spread_rows(own, up=SCALE), 128)
    lights = []
    if stair:
        clear_models()
        _build_rail(stair)
        rail = _shot(cname + "_rail", widen_columns(spread_rows(own, up=FENCE_RISE)), 105)
        on = rail[..., 3] > 0
        stone = (im[..., 3] > 0) & ~on
        im[on] = rail[on]
        lights = _lights(im, stone, stair, snow)
    path = os.path.join(_s.WORK, cname + ".png")
    save_rgba(path, im)
    return path, lights


def stone_alley_sheet(sheet, snow, label="S", style="road"):
    """石段の路地のシート。夏の絵は行 0〜3、雪の絵は SIDEWALK_SNOW_ROWS 下。アイコン（0,0）とカーソル（0,1）は仮の絵。
    snow は雪の上面の色の範囲（下限の RGB, 上限の RGB）。歩道の雪の坂（snow_slope）と同じ範囲にすると、夜の雪の色もそろう"""
    set_anchor(ROAD_CY)
    cells, glows = {}, {}
    for tint, dr in ((None, 0), (snow, SIDEWALK_SNOW_ROWS)):
        for (r, c), (name, exits, slope) in _jobs().items():
            cells[(r + dr, c)], glows[(r + dr, c)] = _cell(f"{sheet}_{'snow_' if tint else ''}{name}", name, exits, slope, tint)
    clear_models()
    stair = _stair("up2_12")
    _build_ground("up2_12", "ns", stair, None)
    _build_rail(stair)
    cells[(0, 0)] = _s.render_icon(sheet + "_icon", 0.62, shift=(0.0, 0.12), label=label, style=style)
    cells[(0, 1)] = cells[(0, 2)]
    path = os.path.join(_s.SRC, sheet + ".png")
    make_sheet(cells, 2 * SIDEWALK_SNOW_ROWS, 10, path)
    out = load_rgba8(path).copy()      # make_sheet は半透明を残さないので、夜の光は書いたシートに足す
    out[(out[..., :3] == np.array(TRANSPARENT, np.uint8)).all(-1), 3] = 0
    for (r, c), lights in glows.items():
        cell = out[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL]
        for where, rgb, alpha in lights:
            cell[where] = np.dstack([np.full_like(alpha, v) for v in rgb] + [alpha])[where]
    save_rgba(path, out)
