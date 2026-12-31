"""空港の燃料タンク（2×2 の名所の建物。向き 4。#2022）。

- 座標は敷地の中心が原点・1 升 10 単位（1 単位 = 2.64m）。+x が東（画面の右下）、-y が南（左下）。形は向き 0（積み込み場の屋根が南）で書く
- 積み込み場の屋根は敷地の外周の辺に寄せ、その辺だけ柵を開ける（道に向けて置くと、給油車が入れる）
- 升をまたぐ物は、升の境の鉛直な面で切った分だけを、その升の持ち分にする（色は全体の絵から取るので、継ぎ目が出ない）
- 足元はエプロンのシートの十字のセルに、堤の中の床・車の停まる枠・雪を描き足す
- 雪は、屋根・タンク・堤の上と敷地に載せる。車の通る所は薄くし、タイヤの跡を残す
- 夜に光るのは、積み込み場の屋根の下の灯の列・上屋の窓・投光器 1 本（ob["lamp"]）
"""
import math

import bmesh
import bpy
import numpy as np
import sheetlib as R
from mathutils import Matrix
from sheetlib import cells, core as C

import apron_vehicles as A
import fishing as F
import quay
import weathered_concrete as W

LAYOUTS, SIZE = 4, 2                         # 向きの数と、敷地の 1 辺の升の数

# ---------------------------------------------------------------- 寸法（単位）
BUND = (-9.2, 9.2, -4.9, 9.2)                # 防油堤の外の面（x0, x1, y0, y1）
WALL_T, WALL_H = 0.32, 0.46                  # 堤の厚さと高さ（1.2m）
TANKS = ((-4.75, 4.55, 2.55, 3.55), (3.05, 4.55, 2.55, 3.55), (6.1, -1.75, 1.75, 2.95))   # x, y, 半径, 高さ
TANK_Z = 0.14                                # タンクの基礎の高さ
COURSES = (0.25, 0.50, 0.75)                 # 胴の板の継ぎ目の高さ（胴の高さに対する割合）
STAIR_FROM, STAIR_SWEEP = -128, 122          # 回り階段の上り口と回る角度（度）。どの向きでも、画面で見える側（-135〜45 度）に置く
STAIR_W, STAIR_N = 0.42, 16
HOUSE_AT, HOUSE = (-5.9, -7.45), (4.3, 2.1, 1.45)     # ポンプの上屋の中心と、幅・奥行き・高さ
ROOF_AT, ROOF, ROOF_Z = (3.7, -7.6), (6.9, 3.3), 2.15  # 積み込み場の屋根の中心・大きさ・下の面の高さ
LAMP_H = 0.38                                # 屋根の縁の下の灯の高さ（画面で約 2 画素）
ISLANDS = (2.2, 5.2)                         # 積み込みの腕の x
BAY = (0.6, 6.8, -9.6, -7.75)                # 給油車の停まる枠
LIGHT_AT, LIGHT_H = (-2.55, -5.75), 3.3      # 投光器の柱
FENCE_AT, FENCE_H = 9.72, 0.72
GATE = (-1.6, 8.6)                           # 柵を開ける所（積み込み場の側の辺の x）

# ---------------------------------------------------------------- 色（sRGB）
SHELL, SEAM, TANK_ROOF, RIM = (225, 224, 216), (164, 169, 168), (208, 211, 207), (170, 176, 177)   # 胴は雪の地面より暗い、暖かい白
BASE = (150, 149, 143)
CONC, COPING, JOINT = (178, 175, 166), (204, 201, 191), (140, 137, 130)
STEP, RAIL, TOP_RAIL = (92, 99, 103), (212, 170, 66), (120, 128, 132)
PIPE, FLANGE, RED = (196, 201, 202), (128, 135, 138), (178, 62, 50)
FENCE = (138, 158, 147)
ROOF_TOP = (104, 124, 136)
FLOOR, FLOOR_SNOW, PAINT = np.array((157, 157, 151)), np.array((222, 218, 230)), np.array((206, 172, 84))


# ---------------------------------------------------------------- 部品
def tagged(fn, shadow=True, snow="roof"):
    """fn が作った物に印を付ける。細い物は、影が地面で輪や縞に見えるので落とさない"""
    before = set(bpy.context.scene.objects)
    fn()
    for ob in set(bpy.context.scene.objects) - before:
        ob.visible_shadow = shadow
        ob["snow"] = snow


def tank(k, x, y, r, h, layout):
    """縦置きのタンク"""
    q, z0, top = k.at(x, y, 0, -90 * layout), TANK_Z, TANK_Z + h             # 階段が画面のいつも同じ側に来るように、向きの分を戻す
    q.lathe((0, 0, 0), (0, 0, 1), ((r + 0.24, 0), (r + 0.24, z0)), BASE, 40)
    q.lathe((0, 0, z0), (0, 0, 1), ((r, 0), (r, h)), SHELL, 64)
    q.lathe((0, 0, z0), (0, 0, 1), ((r + 0.03, 0), (r + 0.03, 0.12)), RIM, 64)
    for f in COURSES:
        q.lathe((0, 0, z0 + h * f), (0, 0, 1), ((r + 0.012, 0), (r + 0.012, 0.12)), SEAM, 64)
    q.lathe((0, 0, top - 0.12), (0, 0, 1), ((r + 0.07, 0), (r + 0.07, 0.14)), RIM, 64)
    peak = r * 0.12
    q.lathe((0, 0, top), (0, 0, 1), ((r, 0), (0.25, peak)), TANK_ROOF, 64)
    q.lathe((0, 0, top + peak - 0.04), (0, 0, 1), ((0.24, 0), (0.24, 0.20)), FLANGE, 12)   # 通気の口
    end = math.radians(STAIR_FROM + STAIR_SWEEP)
    ex, ey = math.cos(end), math.sin(end)
    q.add([(ex * d - ey * s, ey * d + ex * s, top + 0.05 + peak * (1 - d / r)) for d, s in ((r - 0.1, -0.17), (r - 0.1, 0.17), (0.3, 0.17), (0.3, -0.17))],
          [(0, 1, 2, 3)], RIM)                                             # 階段の上から中央へ渡る歩み板
    hatch = end + math.radians(70)
    q.box(math.cos(hatch) * r * 0.62, math.sin(hatch) * r * 0.62, top, 0.42, 0.42, 0.28, FLANGE)

    def rail():
        def ring(z):
            return [((r - 0.04) * math.cos(t), (r - 0.04) * math.sin(t), z) for t in (2 * math.pi * i / 48 for i in range(49))]
        q.tube(ring(top + 0.42), 0.055, TOP_RAIL, 6)
        for px, py, z in ring(top)[:-1:4]:
            q.tube([(px, py, z), (px, py, z + 0.42)], 0.045, TOP_RAIL, 5)
    tagged(rail, shadow=False, snow="none")

    def at(i, d):
        t = math.radians(STAIR_FROM + STAIR_SWEEP * i / STAIR_N)
        return (r + d) * math.cos(t), (r + d) * math.sin(t), z0 + 0.10 + (h - 0.10) * i / STAIR_N

    def steps():
        for i in range(STAIR_N):
            low = [at(i, 0), at(i, STAIR_W), at(i + 1, STAIR_W), at(i + 1, 0)]
            z = low[0][2]
            q.add([(px, py, z + dz) for dz in (0, h / STAIR_N) for px, py, _ in low],
                  [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], STEP)
        q.tube([(px, py, z + 0.50) for px, py, z in (at(i, STAIR_W) for i in range(STAIR_N + 1))], 0.055, RAIL, 6)
    tagged(steps, shadow=False, snow="none")                                # 段の影は、胴の裾に白い点の並びを作る
    a = math.radians(STAIR_FROM - 22)                                       # 冷却の散水の立ち上がり。胴と同じ灰
    tagged(lambda: q.tube([((r + 0.07) * math.cos(a), (r + 0.07) * math.sin(a), z) for z in (0.1, top)], 0.045, RIM, 6), snow="none")


def bund(k):
    """防油堤。伸縮目地は 2.5 の倍数に置き、升の境をまたいで続ける"""
    x0, x1, y0, y1 = BUND
    t = WALL_T
    for a0, a1, b0, b1 in ((x0, x0 + t, y0, y1), (x1 - t, x1, y0, y1), (x0 + t, x1 - t, y0, y0 + t), (x0 + t, x1 - t, y1 - t, y1)):
        x, y, sx, sy = (a0 + a1) / 2, (b0 + b1) / 2, a1 - a0, b1 - b0
        k.box(x, y, 0, sx, sy, WALL_H - 0.08, CONC)
        k.box(x, y, WALL_H - 0.08, sx + 0.04, sy + 0.04, 0.08, COPING)
        along = sx > sy
        lo, hi = (a0, a1) if along else (b0, b1)
        for v in np.arange(-8.75, 9, 2.5):
            if lo + 0.4 < v < hi - 0.4:
                k.box(v if along else x, y if along else v, 0, 0.10 if along else sx + 0.02, sy + 0.02 if along else 0.10, WALL_H - 0.08, JOINT)


def fence(k):
    """外周の柵。支柱は約 1.25 おき"""
    e = FENCE_AT

    def draw():
        for x0, y0, x1, y1 in ((-e, -e, -e, e), (-e, e, e, e), (e, e, e, -e), (-e, -e, GATE[0], -e), (GATE[1], -e, e, -e)):
            n = max(1, round(math.hypot(x1 - x0, y1 - y0) / 1.25))
            for z in (0.30, FENCE_H):
                k.tube([(x0, y0, z), (x1, y1, z)], 0.045, FENCE, 6)
            for i in range(n + 1):
                k.box(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, 0, 0.11, 0.11, FENCE_H + 0.06, FENCE)
    tagged(draw, shadow=False, snow="none")


def pipe(k, pts, stands=()):
    k.tube(pts, 0.12, PIPE, 8)
    for x, y in stands:
        k.box(x, y, 0, 0.26, 0.26, 0.30, FLANGE)


def valve(k, x, y, z=0.42):
    """弁と赤いハンドル"""
    k.box(x, y, z - 0.17, 0.34, 0.34, 0.34, FLANGE)
    k.lathe((x, y, z + 0.17), (0, 0, 1), ((0.05, 0), (0.05, 0.12)), FLANGE, 6)
    tagged(lambda: k.lathe((x, y, z + 0.28), (0, 0, 1), ((0.18, 0), (0.18, 0.09)), RED, 10), snow="none")


def pipes(k):
    """奥の 2 基の前を通る母管と、手前の 1 基の管。堤を越えて上屋へ入る"""
    yh, ys = -0.35, -2.2
    for x, y, r, _ in TANKS[:2]:
        pipe(k, [(x + 0.5, y - r + 0.1, 0.42), (x + 0.5, yh, 0.42)])
        valve(k, x + 0.5, 1.1)

    def over(x):
        return [(x, BUND[2] + 0.6, 0.42), (x, BUND[2] + 0.5, 0.70), (x, BUND[2] - 0.3, 0.70), (x, HOUSE_AT[1] + 1.05, 0.70)]
    pipe(k, [(TANKS[1][0] + 0.5, yh, 0.42), (-6.2, yh, 0.42), *over(-6.2)], ((-2.6, yh), (-0.8, yh), (1.2, yh), (-6.2, -2.2)))
    pipe(k, [(TANKS[2][0] - 1.65, ys, 0.42), (-5.55, ys, 0.42), *over(-5.55)], ((-3.4, ys), (-1.4, ys), (0.8, ys)))
    valve(k, 3.1, ys)
    for x in (-6.2, -5.55):
        valve(k, x, -3.2)
    pipe(k, [(HOUSE_AT[0] + HOUSE[0] / 2, -7.0, 0.30), (ISLANDS[0] - 0.7, -7.0, 0.30)], ((-2.4, -7.0), (-0.6, -7.0)))


def over_steps(k, x, y, turn=0):
    """堤をまたぐ踏み段。(x, y) は堤の中心"""
    q = k.at(x, y, 0, turn)
    for s in (-1, 1):
        q.box(0, s * 0.62, 0, 0.72, 0.30, 0.18, FLANGE)
        q.box(0, s * 0.32, 0, 0.72, 0.32, 0.36, FLANGE)
    q.box(0, 0, WALL_H, 0.72, 0.42, 0.06, FLANGE)

    def rail():
        for sx in (-0.36, 0.36):
            q.tube([(sx, -0.72, 0.10), (sx, -0.72, 0.62), (sx, -0.2, 0.98), (sx, 0.2, 0.98), (sx, 0.72, 0.62), (sx, 0.72, 0.10)], 0.045, RAIL, 6)
    tagged(rail, shadow=False, snow="none")


def pump_house(k):
    """ポンプの上屋。長い 2 面にシャッター・窓 2 枚・戸、妻に窓 1 枚。窓は夜に灯る"""
    sx, sy, h = HOUSE
    q = k.at(*HOUSE_AT)
    q.box(0, 0, 0, sx, sy, h, A.WALL)
    q.box(0, 0, 0, sx + 0.05, sy + 0.05, 0.20, A.WALL_LOW)
    q.box(0, 0, h, sx + 0.36, sy + 0.36, 0.13, A.TRIM)
    q.box(0, 0, h + 0.13, sx + 0.22, sy + 0.22, 0.06, ROOF_TOP)
    q.box(sx * 0.24, 0, h + 0.19, 0.5, 0.5, 0.22, A.PALE)                    # 換気扇
    for turn, half in ((0, sy / 2), (180, sy / 2)):
        f = q.at(0, 0, 0, turn)
        f.box(-1.15, -half, 0, 1.55, 0.08, h * 0.74, A.GREY)                 # シャッター
        for i in range(1, 4):
            f.box(-1.15, -half, h * 0.18 * i, 1.55, 0.11, 0.05, A.MID)
        f.box(-1.15, -half - 0.02, h * 0.74, 1.75, 0.10, 0.06, A.TRIM)
        f.box(1.72, -half, 0, 0.46, 0.10, h * 0.68, (84, 104, 118))          # 戸
        for x in (0.17, 0.95):
            window(f, x, -half, 0.60)
    for turn in (90, -90):
        window(q.at(0, 0, 0, turn), 0, -sx / 2, 1.0)


def window(k, x, y, w):
    """枠と、夜に灯るガラス"""
    k.box(x, y, 0.56, w + 0.14, 0.08, 0.66, A.TRIM)
    A.lamp(k, x, y - 0.05, 0.63, w, 0.08, 0.52)


def loading(k, x, y):
    """給油車に積む腕と計量の箱"""
    k.box(x, y, 0, 1.5, 0.62, 0.14, COPING)
    k.box(x - 0.42, y, 0.14, 0.44, 0.40, 0.66, A.YELLOW)
    k.box(x - 0.42, y - 0.21, 0.46, 0.28, 0.04, 0.20, A.GLASS)
    k.tube([(x + 0.30, y, 0.14), (x + 0.30, y, 1.45), (x + 0.30, y - 0.95, 1.55), (x + 0.30, y - 0.95, 1.05)], 0.09, PIPE, 8)


def loading_bay(k):
    """積み込み場。平らな屋根の縁の下に、灯の列を 4 辺とも付ける（下の面は画面に見えないので、横から見える高さを持たせる）"""
    (cx, cy), (sx, sy), z = ROOF_AT, ROOF, ROOF_Z
    for x in ISLANDS:
        loading(k, x, cy + 0.65)
    for x in (cx - 3.0, cx + 3.0):
        for y in (cy - 1.35, cy + 1.35):
            k.box(x, y, 0, 0.20, 0.20, z, A.PALE)
    k.box(cx, cy, z, sx, sy, 0.22, A.TRIM)
    k.box(cx, cy, z + 0.22, sx - 0.3, sy - 0.3, 0.05, ROOF_TOP)
    for s in (-1, 1):
        for i in range(4):
            A.lamp(k, cx + (i - 1.5) * 1.62, cy + s * (sy / 2 - 0.10), z - LAMP_H, 1.30, 0.12, LAMP_H)
        for i in range(2):
            A.lamp(k, cx + s * (sx / 2 - 0.10), cy + (i - 0.5) * 1.50, z - LAMP_H, 0.12, 1.20, LAMP_H)


def floodlight(k, layout):
    """積み込み場の脇の投光器。2 灯を、どの向きでも画面で横に並べる"""
    x, y = LIGHT_AT

    def draw():
        k.box(x, y, 0, 0.40, 0.40, 0.18, CONC)
        k.tube([(x, y, 0.1), (x, y, LIGHT_H)], 0.075, TOP_RAIL, 8)
        q = k.at(x, y, LIGHT_H, 45 - 90 * layout)
        q.box(0, 0, -0.06, 1.1, 0.12, 0.10, TOP_RAIL)
        for s in (-1, 1):
            A.lamp(q, s * 0.36, 0, 0.04, 0.44, 0.26, 0.32)
            q.box(s * 0.36, 0, 0.36, 0.52, 0.34, 0.07, A.MID)
    tagged(draw, shadow=False, snow="none")


def hydrant(k, x, y):
    k.box(x, y, 0, 0.42, 0.30, 0.56, RED)
    k.box(x, y - 0.16, 0.16, 0.26, 0.04, 0.22, (232, 228, 218))


def put(k, layout):
    bund(k)
    for one in TANKS:
        tank(k, *one, layout)
    pipes(k)
    pump_house(k)
    loading_bay(k)
    over_steps(k, -1.6, BUND[2] + WALL_T / 2)
    over_steps(k, BUND[1] - WALL_T / 2, 2.6, 90)
    floodlight(k, layout)
    hydrant(k, -8.7, -5.6)
    hydrant(k, 8.6, -5.6)
    fence(k)


# ---------------------------------------------------------------- 地面
def floor(layout, off, rgb, ground, snow):
    """エプロンの色 rgb に、堤の中の床・車の停まる枠・汚れ・雪を描く。off は升の中心の、敷地の中心からのずれ"""
    n, g = R.CELL, W._grid()
    yy, xx = np.indices((n, n)) + 0.5
    a, b = (xx - n / 2) / (6.4 * R.SCALE), (yy - F.CY) / (3.2 * R.SCALE)
    x, y = (a + b) / 2 + off[0], (a - b) / 2 + off[1]
    at = tuple(np.floor((v + 5) / 10 * g.n).astype(int) % g.n for v in (y, x))   # まだらは回さない（升の辺で 1 周期なので、隣の升と続く）
    big, small = g.noise(81, 2.6)[at], g.noise(82, 0.5)[at]
    for _ in range(layout):                                                # 置いた向き（90 度ずつ）を戻す
        x, y = y, -x
    x0, x1, y0, y1 = BUND
    inside = (x > x0 + 0.1) & (x < x1 - 0.1) & (y > y0 + 0.1) & (y < y1 - 0.1)
    near = np.min([np.hypot(x - tx, y - ty) - r for tx, ty, r, _ in TANKS], axis=0)   # タンクの胴からの距離
    line = np.minimum(np.abs((x + 1.25) % 2.5 - 1.25), np.abs((y + 1.25) % 2.5 - 1.25))     # 堤の中の床の目地
    basin = FLOOR + (3.0 * big + 2.2 * small - 13 * (1 - W.ramp(near + 0.15 * big, 0.2, 1.1)) - 9 * (1 - W.ramp(line, 0.03, 0.12)))[..., None]
    # 車の通る所: 枠の中と、そこから柵の開いた辺まで
    bx0, bx1, by0, by1 = BAY
    lane = W.ramp(x, bx0 - 1.6, bx0 - 0.6) * (1 - W.ramp(x, bx1 + 0.5, bx1 + 1.3)) * (1 - W.ramp(y, by1 - 0.1, by1 + 0.5))
    track = W.tyres(y - (by0 + by1) / 2, 0.42, 0.10, 0.22) * lane
    drip = np.max([1 - W.ramp(np.hypot((x - i - 0.3) / 1.0, (y - by1 - 0.1) / 0.55) + 0.14 * small, 0.4, 1.0) for i in ISLANDS], axis=0)
    out = np.where(inside[..., None], basin, rgb.astype(float) - (13 * track + 12 * drip)[..., None])
    edge = np.abs(np.maximum(np.maximum(bx0 - x, x - bx1), np.maximum(by0 - y, y - by1)))
    out += (PAINT - out) * (0.85 * (1 - W.ramp(edge, 0.05, 0.15)))[..., None]
    if snow:
        deep = 0.93 - 0.10 * np.clip(big, 0, 2)
        thin = np.clip(0.34 + 0.14 * big, 0.12, 0.55) * (1 - 0.85 * track)
        cover = np.where(inside, deep - 0.55 * (1 - W.ramp(near + 0.12 * big, 0.25, 0.75)), deep * (1 - lane) + thin * lane)
        cover = np.clip(cover, 0, 1)[..., None]
        out = out * (1 - cover) + (FLOOR_SNOW + 2.5 * big[..., None]) * cover
    return np.where(ground[..., None], np.clip(np.rint(out), 0, 255), rgb).astype(np.uint8)


# ---------------------------------------------------------------- セル
def _own_pieces(parts):
    """升の中（±5）だけに切った写し"""
    out = []
    for ob in parts:
        me = ob.data.copy()
        if max(abs(c) for v in me.vertices for c in v.co[:2]) > 5:
            bm = bmesh.new()
            bm.from_mesh(me)
            for nx, ny in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(nx * 5, ny * 5, 0), plane_no=(nx, ny, 0), clear_outer=True)
            bm.to_mesh(me)
            bm.free()
        if len(me.polygons):
            piece = bpy.data.objects.new("own", me)
            bpy.context.scene.collection.objects.link(piece)
            out.append(piece)
        else:
            bpy.data.meshes.remove(me)
    return out


def _draw(part, name, layout, off, snow):
    """1 升の絵（RGBA。影は半透明の黒）と、灯の画素。snow は雪の材質（夏は None）"""
    def shot(tag):
        return R.load_rgba8(cells.render_cell(f"{part}_{tag}")).copy()
    C.clear_models()
    ground = C.mesh_object("ground", *C.box(0, 0, -0.5, 60, 60, 1.0), quay.shadow_ground())
    bare = shot("bare")

    def build(k):
        put(k, layout)
        for ob in bpy.context.scene.objects:
            if ob.type == "MESH" and ob is not ground and "snow" not in ob:
                ob["snow"] = "roof"
    A._kind(name, build, snow)(F.Kit(place=Matrix.Translation((-off[0], -off[1], 0)) @ Matrix.Rotation(math.radians(90 * layout), 4, "Z")))
    parts = [ob for ob in bpy.context.scene.objects if ob.type == "MESH" and ob is not ground]
    for ob in parts:                                                       # 物は影だけを落とす
        ob.visible_camera = False
    cast = shot("cast")
    for ob in parts:
        ob.visible_camera = True
    ground.hide_render = True
    full = shot("full")
    mine = _own_pieces(parts)
    for ob in parts:
        ob.hide_render = True
    solid = (shot("own")[..., 3] >= F.OBJ_ALPHA) & (full[..., 3] > 0)
    for ob in mine:
        bpy.data.objects.remove(ob, do_unlink=True)
    for ob in parts:
        ob.hide_render = False
    full[..., 3] = np.where(solid, 255, 0)
    dia = F._ground_mask(None, None, F.CY)
    full[dia & ~solid & (F._light(cast) < F._light(bare) * F.SHADOW_CUT)] = (0, 0, 0, F.SHADOW_ALPHA)
    return full, F.lamp_pixels(part, full)


def _close_edge(out, rgb, ground, item):
    """影の中で手前の縁の画素が 1 画素おきに明るく残ると、手前の道との境が点線に見える（#2033）。
    列ごとの一番下の地面の画素が日なたで、真上が影なら、縁の画素も影にする"""
    dim = np.round(rgb * (1 - F.SHADOW_ALPHA / 255)).astype(np.uint8)
    dark = ground & (item[..., 3] < 255) & (out[..., :3] == dim).all(-1)
    n = len(ground)
    x = np.nonzero(ground.any(0))[0]
    y = n - 1 - ground[::-1, x].argmax(0)                                  # 列ごとの一番下
    hit = dark[y - 1, x] & ~dark[y, x] & (item[y, x, 3] < 255)
    out[y[hit], x[hit], :3] = dim[y[hit], x[hit]]
    return out


def sheet(name, snow):
    """行 0・1 = 夏・雪、列 = layout * 4 + y * 2 + x（x は東、y は南）。layout 0〜3 = 積み込み場の屋根が南・東・北・西。snow は雪の材質を返す関数"""
    C.set_anchor(F.CY)
    n = R.CELL
    out = np.zeros((2 * n, LAYOUTS * SIZE * SIZE * n, 4), np.uint8)
    lit = np.zeros(out.shape[:2], bool)
    for season in (0, 1):
        rgb, solid = A._ground(season)
        for col in range(LAYOUTS * SIZE * SIZE):
            layout, (ty, tx) = col // (SIZE * SIZE), divmod(col % (SIZE * SIZE), SIZE)
            off = (tx - (SIZE - 1) / 2) * 10, ((SIZE - 1) / 2 - ty) * 10
            item, lamps = _draw(f"{name}_{season}_{col}", name, layout, off, snow() if season else None)
            at = slice(season * n, (season + 1) * n), slice(col * n, (col + 1) * n)
            lit[at] = lamps
            ground = floor(layout, off, rgb, solid, season)
            out[at] = _close_edge(A._compose(ground, solid, item), ground, solid, item)
    rgb, _ = R.finalize(out)
    rgb[lit] = F.LAMP                                                      # finalize は特殊色をずらすので、その後に塗る
    R.save_rgb(R.sheet_path(name + ".png"), rgb)
