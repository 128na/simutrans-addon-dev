"""斜めの搭乗棟の脇の駐機場（AMI。#1935）: 曲がった誘導路の升に建つ停留所の地面と、固定橋つきの「隅の半分」。

位置は、pak128 の画面の px（駐機場の升の中心から。右・下が正）で書く。機体の絵が升の中心から大きくずれて止まるので、ゲームの画面で
測った機首と扉の位置に合わせる。機体が止まる所は本体が決め、機首が南・東へ出る向きは、北・西より半升先になる（だから 4 向きの値は、互いに回した値にならない）。

測った値（737-800・777-300 の pak128 の絵。L1・L2 は左の 1 番目・2 番目の扉）:
    39 機首 左: 737 機首 (-20,-19)・L1 x=-10・胴の下の縁 y=-16   777 機首 (-43,-17)・L1 x=-21・L2 x=3・下の縁 y=-12
    23 機首 下: 737 機首 (-32,25)・L1 y=19・胴の右の縁 x=-28     777 機首 (-32,41)・L1 y=29・L2 y=16・右の縁 x=-25
    38 機首 右: 737 機首 (40,16)・L1 x=30・胴の上の縁 y=10        777 機首 (56,14)・L1 x=35・L2 x=11・上の縁 y=7
    22 機首 上: 737 機首 (32,-10)・L1 y=-4・胴の左の縁 x=28       777 機首 (32,-20)・L1 y=-8・L2 y=4・左の縁 x=26
"""
import math
import os

import numpy as np

from . import airport as A, airport_diagonal as D, airport_large as L, airport_terminal as T, sheetlib as _s, station_building as SB
from .cells import GROUND_CY, ROAD_CY, finalize, load_rgba8, make_sheet, render_cell, save_rgb, save_rgba
from .core import CELL, PX_PER_UNIT, SCALE, clear_models, merge, mesh_object, prism, set_anchor
from .depot import BUILDING_DROP, building_ground

M = L.M
UX, UY = SB.UX / SCALE, SB.UY / SCALE                       # 1 単位の px（pak128。横・縦）
UZ = PX_PER_UNIT / SCALE * math.sqrt(3) / 2                 # 高さ 1 単位の px

# ---------------------------------------------------------------- 停留所の地面
DIAGONAL_STANDS = (22, 23, 30, 31, 38, 39, 46, 47)          # シートの列の、本体の配置の番号
STAND_CORNER = {22: "ne", 30: "ne", 38: "se", 46: "se", 23: "sw", 31: "sw", 39: "nw", 47: "nw"}      # つながる 2 辺
# 配置 → 機首の軸（画面の "x" 横・"y" 縦）、(737-800 の機首, 777-300 の機首)
STAND_NOSES = {22: ("y", (32, 25), (32, 41)), 30: ("y", (32, -10), (32, -20)), 38: ("x", (-20, 7), (-43, 9)), 46: ("x", (40, 16), (56, 14)),
               23: ("y", (-32, 25), (-32, 41)), 31: ("y", (-32, -10), (-32, -20)), 39: ("x", (-20, -19), (-43, -17)), 47: ("x", (40, -9), (56, -11))}
STOP_HALF, STOP_THICK = 0.16, 0.020                         # 停止線の長さと太さの半分（升）
STOP_KEEP = 0.4                                             # 升の中に残る長さがこの割合より短い停止線は描かない（黄色の点に見える）
BEND_R = 0.16                                               # 中心線の折れの丸み（升）


def _tile_uv(px):
    """画面の px → 升の座標 (u, v)"""
    s, q = px[0] / 64, px[1] / 32
    return 0.5 + (s + q) / 2, 0.5 - (s - q) / 2


def _on_centre_line(corner, u, v):
    """2 辺の真ん中から升の中心へ引いた線（折れを BEND_R で丸める）の上か"""
    a = v if corner[0] == "n" else 1 - v                    # つながる南北の辺からの距離
    b = u if corner[1] == "w" else 1 - u                    # つながる東西の辺からの距離
    c = 0.5 - BEND_R                                        # 丸みの中心
    if a > c and b > c:
        return abs(math.hypot(a - c, b - c) - BEND_R) < A.LINE
    return (abs(b - 0.5) < A.LINE and a <= c) or (abs(a - 0.5) < A.LINE and b <= c)


def _stop_lines(layout):
    """升の中に描く停止線: [(中心 (u, v), 線に沿う単位の向き)]"""
    axis, *noses = STAND_NOSES[layout]
    k = math.sqrt(0.5)
    along = (k, k) if axis == "x" else (k, -k)              # 機首が画面の横なら、線は画面の縦（升の北西 ↔ 南東）
    out = []
    for nose in noses:
        c = _tile_uv(nose)
        ts = np.linspace(-STOP_HALF, STOP_HALF, 81)
        if np.mean([0 < c[0] + along[0] * t < 1 and 0 < c[1] + along[1] * t < 1 for t in ts]) >= STOP_KEEP:
            out.append((c, along))
    return out


def diagonal_stand_colour(layout, stop=True):
    """曲がりの升の駐機場の、地面の色の関数"""
    corner, lines = STAND_CORNER[layout], _stop_lines(layout) if stop else ()

    def colour(_r, u, v):
        if _on_centre_line(corner, u, v):
            return A.YELLOW
        for (cu, cv), (du, dv) in lines:
            x, y = u - cu, v - cv
            if abs(x * du + y * dv) < STOP_HALF and abs(x * dv - y * du) < STOP_THICK:
                return A.YELLOW
        return A.apron_colour(u, v)
    return colour


def airport_diagonal_stand_sheet(sheet, stop=True, seasons=(False,)):
    """停留所の地面の線のシート（線のほかは透明）。セルは 128px（256 は 256px）で、列は DIAGONAL_STANDS の順、行は季節。立体が無いので、面の色を直に画素へ写す"""
    half, cy, ground = CELL // 4, ROAD_CY + BUILDING_DROP, building_ground()
    top = GROUND_CY + BUILDING_DROP + SCALE - CELL // 4     # 升の中心がセルの (64, 96) に来る行（下で 32px 足す）
    rows = []
    for snow in seasons:
        row = []
        for layout in DIAGONAL_STANDS:
            face = A.colour_face(diagonal_stand_colour(layout, stop))
            rgb = A._grained(A._face_rgb(face, snow, cy), face, snow, cy, cy)
            im = np.dstack([np.rint(rgb), np.full((CELL, CELL), 255)]).astype(np.uint8)
            colour = diagonal_stand_colour(layout, stop)
            im[~ground] = 0
            for r, c in zip(*np.nonzero(ground)):      # 舗装は描かない（下の way を見せる。描くと、隣の升からの固定橋を上書きする）
                u, v = _tile_uv(((c + 0.5 - CELL / 2) / SCALE, (r + 0.5 - GROUND_CY - BUILDING_DROP) / SCALE))
                if colour(None, u, v) != A.YELLOW:
                    im[r, c] = 0
            y0 = top - CELL // 8
            row.append(im[y0:y0 + CELL // 2, half:half + CELL // 2])
        rows.append(np.hstack(row))
    save_rgb(sheet, finalize(np.vstack(rows))[0])


# ---------------------------------------------------------------- 固定橋つきの隅の半分
# 向き → 駐機場の升の中心（隅の半分の升の中心から。px）、棟から機首へ向かう画面の向き、橋の屋根の中心線（向きと直角の px）、
# 丸い先の屋根の中心（px）、丸い先の半径（px）、脚の位置（壁から先までの割合）
BRIDGES = {
    0: ((0, 64), (0, 1), 21.0, (23.5, -10.0), 8.0, (0.33, 0.68)),      # 先はセルの下の端（升の中心の 1px 上）に収まる所まで
    1: ((128, 0), (1, 0), -8.5, (-11.5, -12.0), 9.0, (0.22, 0.50, 0.78)),
    2: ((0, -64), (0, -1), -18.0, (-19.5, 16.0), 7.5, (0.5,)),
    3: ((-128, 0), (-1, 0), 1.0, (32.0, 3.0), 8.0, (0.26, 0.60)),
}
CAB_M = (3.2, 4.95)                                         # 丸い先の下と上（m）
CAB_GLASS_M = (3.45, 4.15)
PANE = 1.0                                                  # 窓の桟の間（単位）
EDGE_ALPHA = 128                                            # 橋の輪郭を残す不透明度。升の中と外で同じにする（違うと、升の境で橋の太さが変わる）
WALL_BOX = (0.55, 0.12)                                     # 棟の壁の取り付きの白い箱: 壁から出る長さ・橋より広い幅（単位）


def bridge_objects(layout, snow):
    """棟の壁から機体の左の扉までの固定橋。断面は搭乗待合の固定橋（FIXED_BRIDGE_C・GATE_PARTS[1]）と同じ"""
    stand, way, lateral, disc, radius, legs = BRIDGES[layout]
    z0, z1 = L.GATE_PARTS[1][4:6]
    half = (L.FIXED_BRIDGE_C[1] - L.FIXED_BRIDGE_C[0]) / 2 * _s.TILE
    r = radius / PX_PER_UNIT * SCALE

    def world(px, z):
        """駐機場の升の中心からの px に高さ z（m）で見える点の、世界の (x, y)"""
        s, q = (px[0] + stand[0]) / UX, (px[1] + stand[1] + z * M * UZ) / UY
        return (s + q) / 2, (s - q) / 2

    tip = world(disc, CAB_M[1])
    d = np.array((1, -1) if way == (0, 1) else (1, 1) if way == (1, 0) else (-1, 1) if way == (0, -1) else (-1, -1)) * math.sqrt(0.5)
    n = np.array((-d[1], d[0]))
    on_axis = np.array(world((0, lateral) if way[0] else (lateral, 0), z1))
    side = float(on_axis @ n)                               # 橋の中心線（原点からの、直角の向きの距離）
    start = -_s.TILE * math.sqrt(0.5) + D.HW                # 棟の壁
    end = float(np.array(tip) @ d)
    parts = {}

    def bar(role, t0, t1, w0, w1, a, b):
        pts = [tuple(d * t + n * (side + w)) for t, w in ((t0, w0), (t1, w0), (t1, w1), (t0, w1))]
        parts.setdefault(role, []).append(prism(pts, a * M, b * M))

    def round_(role, rad, a, b, count=32):
        pts = [(tip[0] + rad * math.cos(2 * math.pi * i / count), tip[1] + rad * math.sin(2 * math.pi * i / count)) for i in range(count)]
        parts.setdefault(role, []).append(prism(pts, a * M, b * M))

    roof = z1 - L.ROOF_SLAB_M
    bar("bridge", start - 0.2, end, -half, half, z0, roof)
    bar("gate_roof", start - 0.2, end, -half, half, roof, z1)
    for w in (-half, half):
        bar("glass", start, end, w - 0.03, w + 0.03, *L.FIXED_BRIDGE_GLASS_M)
        bar("side_step", start, end - r * 0.6, w - 0.06, w + 0.06, z1 - 0.28, z1 + 0.04)      # 屋根の縁の明るい線
        for i in range(1, round((end - r - start) / PANE)):                                 # 窓の桟
            t = start + i * PANE
            bar("side_step", t - 0.08, t + 0.08, w - 0.05, w + 0.05, z0, roof)
    # 棟の壁の取り付き
    out, more = WALL_BOX
    bar("side_cab", start - 0.2, start + out, -half - more, half + more, z0 - 0.3, z1 - 0.3)
    bar("side_cab_roof", start - 0.2, start + out, -half - more, half + more, z1 - 0.3, z1 + 0.25)
    # 脚と、その上の継ぎ目の枠
    length = end - start
    for f in legs:
        t = start + f * length
        bar("leg", t - 0.12, t + 0.12, -half + 0.15, half - 0.15, 0, z0)
        bar("side_step", t - 0.09, t + 0.09, -half - 0.05, half + 0.05, z0 - 0.1, z1 + 0.05)
    # 丸い先の手前の蛇腹
    for g in (0.16, 0.42):
        bar("bellows", end - r - g - 0.07, end - r - g + 0.07, -half - 0.05, half + 0.05, z0 - 0.1, z1 + 0.1)
    # 丸い先: 白い胴・窓・灰の屋根と、中ほどの一段高い蓋。下は支柱
    b0, b1 = CAB_M
    round_("leg", 0.26, 0, b0)
    round_("side_cab", r, b0, b1 - 0.45)
    round_("glass", r + 0.03, *CAB_GLASS_M)
    round_("side_cab_roof", r + 0.03, b1 - 0.45, b1)
    round_("gate_roof", r * 0.74, b1, b1 + 0.18)
    return [mesh_object("airport_diagonal_bridge_" + role, *merge(geos), L._large_mat(role, snow)) for role, geos in parts.items()]


def draw_fill_bridge(name, _kind, layout, snow):
    """今の隅の半分の絵（変えない）に、棟に隠れない所だけの固定橋を重ねる"""
    path = D.draw(name, "concourse_diagonal_fill", layout, snow)
    im, mask = load_rgba8(path).copy(), SB._read_mask(path)
    clear_models()
    k = T.Kit(layout, snow)
    D.build_fill(k)
    for ob in k.objects():
        ob.is_holdout = True
    bridge_objects(layout, snow)
    over = load_rgba8(render_cell(name + "_bridge"))
    on = over[..., 3] >= EDGE_ALPHA
    im[on, :3], im[on, 3] = over[on, :3], 255
    mask[on] = SB._read_mask(path[:-4] + "_bridge.png")[on]
    save_rgba(path[:-4] + "_mask.png", mask)
    save_rgba(path, im)
    return path


T.DRAWERS["concourse_diagonal_fill_bridge"] = draw_fill_bridge      # 雪・アイコンの列も要るようになったら airport_terminal_sheet で描ける


def airport_diagonal_fill_bridge_sheet(sheet, seasons=(False,)):
    """固定橋つきの隅の半分のシート（列 = 向き 0〜3、行 = 季節）"""
    set_anchor(GROUND_CY + BUILDING_DROP)
    base = os.path.basename(sheet)[:-4]
    cells = {(i, layout): draw_fill_bridge(f"{base}_l{layout}_{'snow' if snow else 'summer'}", None, layout, snow)
             for i, snow in enumerate(seasons) for layout in range(4)}
    make_sheet(cells, len(seasons), 4, sheet)
