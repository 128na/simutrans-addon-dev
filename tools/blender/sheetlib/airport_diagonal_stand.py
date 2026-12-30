"""斜めの搭乗棟の脇の駐機場（AMI。#1935）: 曲がった誘導路の升に建つ停留所の地面の線と、固定橋つきの「隅の半分」。

位置は、pak128 の画面の px（駐機場の升の中心から。右・下が正）で書く。機体の絵が升の中心から大きくずれて止まるので、ゲームの画面で
測った機首と扉の位置に合わせる。機体が止まる所は本体が決め、機首が南・東へ出る向きは、北・西より半升先になる（だから 4 向きの値は、互いに回した値にならない）。

測った値（737-800・777-300 の pak128 の絵。L1・L2 は左の 1 番目・2 番目の扉）:
    39 機首 左: 737 機首 (-20,-19)・L1 x=-10・胴の下の縁 y=-16   777 機首 (-43,-17)・L1 x=-21・L2 x=3・下の縁 y=-12
    23 機首 下: 737 機首 (-32,25)・L1 y=19・胴の右の縁 x=-28     777 機首 (-32,41)・L1 y=29・L2 y=16・右の縁 x=-25
    46 機首 右: 737 機首 (40,16)・L1 x=30・胴の上の縁 y=10        777 機首 (56,14)・L1 x=35・L2 x=11・上の縁 y=7
    30 機首 上: 737 機首 (32,-10)・L1 y=-4・胴の左の縁 x=28       777 機首 (32,-20)・L1 y=-8・L2 y=4・左の縁 x=26
"""
import math
import os

import numpy as np

from sheet_rows import AIR_DIAGONAL_STAND_CURSOR_CELL, AIR_DIAGONAL_STAND_ICON_CELL, AIR_DIAGONAL_STAND_LAYOUTS

from . import airport as A, airport_diagonal as D, airport_large as L, airport_terminal as T, sheetlib as _s, station_building as SB
from .cells import ROAD_CY, load_rgba8, make_sheet, render_cell, save_empty_cell, save_rgba
from .core import CELL, PX_PER_UNIT, SCALE, clear_models, make_material, merge, mesh_object, prism
from .depot import BUILDING_DROP, building_ground

M = L.M
UX, UY = SB.UX / SCALE, SB.UY / SCALE                       # 1 単位の px（pak128。横・縦）
UZ = PX_PER_UNIT / SCALE * math.sqrt(3) / 2                 # 高さ 1 単位の px

# ---------------------------------------------------------------- 停留所の地面
# 本体の配置の番号 → (入る辺の中点, 機首の向き, 横棒の位置)。画面の px で、横棒の位置は機首の向きの座標（上下なら y・左右なら x）。
# 横棒は 737-800 の前輪（機首から約 6px）の所。そのままだと升の角で切れる 22・23・46・47 は、棒が升に収まる所まで手前に寄せる。
# 30・39 は、前輪の所に固定橋の丸い先が重なるので、その手前で止める
STAND_LEADS = {
    22: ((32, -16), (0, 1), 10), 23: ((-32, -16), (0, 1), 10), 30: ((32, 16), (0, -1), 3), 31: ((-32, 16), (0, -1), -4),
    38: ((32, 16), (-1, 0), -14), 39: ((32, -16), (-1, 0), 2), 46: ((-32, 16), (1, 0), 21), 47: ((-32, -16), (1, 0), 21),
}
STAND_COLUMNS = (*AIR_DIAGONAL_STAND_LAYOUTS, "ns", "ew")          # シートの列。ns・ew は直線の升（南北・東西の誘導路）の中心線だけの絵
STOP_HALF, STOP_THICK = 0.10, 0.022                        # 横棒の長さと太さの半分（升）
LINE_COVER = 0.35                                           # 線が画素のこの割合より多くを覆えば描く（縁の画素は、下の舗装と混ざった色）


def stand_line(column):
    """列の絵の、黄色の線の上かを返す関数 (u, v) → bool"""
    if column in ("ns", "ew"):
        return lambda u, v: abs((u if column == "ns" else v) - 0.5) < A.LINE
    (ex, ey), (dx, dy), stop = STAND_LEADS[column]
    sx, sy = 64 * math.sqrt(2), 32 * math.sqrt(2)           # 画面の横・縦の、1 升の長さの px（対角の向き）

    def on(u, v):
        x, y = 64 * (u - v), 32 * (u + v - 1)
        if dx:
            ahead, across = (stop - x) * dx / sx, abs(y - ey) / sy
        else:
            ahead, across = (stop - y) * dy / sy, abs(x - ex) / sx
        return (ahead > 0 and across < A.LINE) or (abs(ahead) < STOP_THICK and across < STOP_HALF)
    return on


def _stand_cell(column, snow):
    """線だけの絵（RGBA）。舗装は描かない（下の way を見せる。描くと、隣の升からの固定橋を上書きする）"""
    on, cy = stand_line(column), ROAD_CY + BUILDING_DROP
    face = A.colour_face(lambda _r, u, v: A.YELLOW if on(u, v) else A.apron_colour(u, v))
    iu, iv = A._face_index(cy)
    cover = (face.mat == A.YELLOW)[iv, iu].reshape(CELL, A.FACE_SS, CELL, A.FACE_SS).mean((1, 3))
    ground = building_ground()
    ground |= np.roll(ground, -SCALE, 0)                    # 奥の 2 辺は way が 1px 上から始まる（T.close_upper と同じ）。隣の線との間をあけない
    im = np.zeros((CELL, CELL, 4), np.uint8)
    lit = ground & (cover >= LINE_COVER)
    im[lit, :3], im[lit, 3] = A._face_rgb(face, snow, cy)[lit], 255
    return im


def airport_diagonal_stand_sheet(sheet):
    """停留所の地面の線のシート。セルと升の位置は大型の駐機場と同じ。列 = STAND_COLUMNS・アイコンとカーソル（空）、行 0 = 夏・行 1 = 雪"""
    base = os.path.basename(sheet)[:-4]
    cells = {}
    for snow in (False, True):
        for i, column in enumerate(STAND_COLUMNS):
            path = os.path.join(_s.WORK, f"{base}_{'snow_' if snow else ''}{column}.png")
            save_rgba(path, _stand_cell(column, snow))
            cells[(int(snow), i)] = path
    cells[AIR_DIAGONAL_STAND_ICON_CELL] = cells[AIR_DIAGONAL_STAND_CURSOR_CELL] = save_empty_cell(_s.WORK, base)
    make_sheet(cells, 2, len(STAND_COLUMNS) + 1, sheet)


# ---------------------------------------------------------------- 固定橋つきの隅の半分
# 向き → 駐機場の升の中心（隅の半分の升の中心から。px）、棟から機首へ向かう画面の向き、橋の屋根の中心線（向きと直角の px）、
# 丸い先の屋根の中心（px）、丸い先の半径（px）、脚の位置（壁から先までの割合）
BRIDGES = {
    0: ((0, 64), (0, 1), 21.0, (23.5, -10.0), 8.0, (0.33, 0.68)),      # 先はセルの下の端（升の中心の 1px 上）に収まる所まで
    1: ((128, 0), (1, 0), -8.5, (-11.5, -12.0), 9.0, (0.22, 0.50, 0.78)),
    2: ((0, -64), (0, -1), -18.0, (-19.5, 23.0), 7.5, (0.5,)),
    3: ((-128, 0), (-1, 0), -3.0, (32.0, -1.0), 8.0, (0.26, 0.60)),
}
CAB_M = (3.2, 4.95)                                         # 丸い先の下と上（m）
CAB_GLASS_M = (3.45, 4.15)
PANE = 1.0                                                  # 窓の桟の間（単位）
PLANE_REACH = 59                                            # 向き 3 で機首（777 の先の 2px 先まで）が来る、セルの左端からの幅（px）
EDGE_ALPHA = 128                                            # 橋の輪郭を残す不透明度。升の中と外で同じにする（違うと、升の境で橋の太さが変わる）
SHADOW_ALPHA = 72                                           # 升の外へ出る橋の影（黒）の不透明度。升の中の影（A._shade の約 0.72 倍）と同じ暗さ。64〜71 は使わない（T.STOP_SHADOW_ALPHA）
SHADOW_DARK = 0.70                                          # 日なたのこの割合より暗ければ影（影の芯は 0.62、縁は 0.71〜0.89。縁の値の中に置くと、縁が 1px おきに出入りする）
SHADOW_REACH = 40.0                                         # 影を見る板の、升の中心からの広さ（単位）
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
    if layout != 3:                       # 向き 3 は丸い先が胴体の上に描かれるので、支柱を立てると胴体を突き抜けて見える（橋の脚で支える）
        round_("leg", 0.26, 0, b0)
    round_("side_cab", r, b0, b1 - 0.45)
    round_("glass", r + 0.03, *CAB_GLASS_M)
    round_("side_cab_roof", r + 0.03, b1 - 0.45, b1)
    round_("gate_roof", r * 0.74, b1, b1 + 0.18)
    return [mesh_object("airport_diagonal_bridge_" + role, *merge(geos), L._large_mat(role, snow)) for role, geos in parts.items()]


def _bridge_shadow(name, building, bridge, axis):
    """橋だけが平らな地面に落とす影の画素（bool）。棟に隠れる所は除く。axis は橋の通る画素の軸（0 = 縦・1 = 横）"""
    w, z = SHADOW_REACH, A.PLANE_Z
    mesh_object("airport_plate", [(-w, -w, z), (w, -w, z), (w, w, z), (-w, w, z)], [(0, 1, 2, 3)], make_material(A._PLATE_MAT))
    for ob in building:
        ob.visible_shadow = False
    for ob in bridge:
        ob.visible_camera = False
    lum = load_rgba8(render_cell(name + "_shadow")).astype(float)
    on, lum = lum[..., 3] > 128, lum[..., :3].mean(-1)
    dark = on & (lum < SHADOW_DARK * np.percentile(lum[on], 95))
    near = sum(np.roll(dark, i, axis).astype(int) for i in range(-3, 4))
    return on & (near >= 4)                                 # 橋に沿う 7px の多数決で、縁の 1px おきのぎざぎざと枠の細いとげをならす


def _shade_ground(im, shadow, snow):
    """影を地面に足す: 自分の升の日なたの舗装は棟の影と同じ色にし、升の外は黒を置く（半透明は airport_terminal_sheet が付ける）"""
    face, cy = A.colour_face(lambda _r, u, v: A.apron_colour(u, v)), ROAD_CY + BUILDING_DROP
    rgb = A._face_rgb(face, snow, cy)
    lit, dim = (A._grained(c, face, snow, cy, cy) for c in (rgb, A._shade(rgb)))
    ground = building_ground()
    sunny = ground & (im[..., :3] == np.rint(lit)).all(-1)
    edge = ~ground & np.roll(sunny, -1, 0) & (im == np.roll(im, -1, 0)).all(-1)      # T.close_upper が 1px 下から写した画素
    out, edge = shadow & (im[..., 3] == 0), edge & shadow
    on = shadow & sunny
    im[on, :3] = np.rint(dim)[on]
    im[edge] = np.roll(im, -1, 0)[edge]
    im[out] = (0, 0, 0, 255)


def draw_fill_bridge(name, _kind, layout, snow):
    """今の隅の半分の絵（変えない）に、固定橋の地面の影と、棟に隠れない所だけの固定橋を重ねる"""
    path = D.draw(name, "concourse_diagonal_fill", layout, snow)
    im, mask = load_rgba8(path).copy(), SB._read_mask(path)
    clear_models()
    k = T.Kit(layout, snow)
    D.build_fill(k)
    building = k.objects()
    for ob in building:
        ob.is_holdout = True
    bridge = bridge_objects(layout, snow)
    over = load_rgba8(render_cell(name + "_bridge"))
    over_mask = SB._read_mask(path[:-4] + "_bridge.png")
    shadow = _bridge_shadow(name, building, bridge, layout % 2)
    if layout == 3:                       # 向き 3 は隅の半分が機体の後に描かれるので、機首の上に掛かる所には影を置かない
        shadow[:, :PLANE_REACH * SCALE] = False
    _shade_ground(im, shadow, snow)
    on = over[..., 3] >= EDGE_ALPHA
    im[on, :3], im[on, 3] = np.maximum(over[on, :3], 1), 255      # 真っ黒は影の印に使う
    mask[on] = over_mask[on]
    save_rgba(path[:-4] + "_mask.png", mask)
    save_rgba(path, im)
    return path


KIND = "concourse_diagonal_fill_bridge"
T.DRAWERS[KIND] = draw_fill_bridge


def airport_terminal_sheet(sheet, kind):
    """空港の建物のシート（airport_terminal.py の物）。固定橋つきの隅の半分は、升の外の影（黒）に半透明を付けて書き直す"""
    T.airport_terminal_sheet(sheet, kind)
    if kind == KIND:
        im = load_rgba8(sheet).copy()
        im[(im[..., :3] == 0).all(-1), 3] = SHADOW_ALPHA
        save_rgba(sheet, im)
