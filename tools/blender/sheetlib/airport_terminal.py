"""地方空港の建物（AMI。#1692）のシート: 旅客ターミナルのビル 6 物・管制塔（地方空港の物と大型空港の高い物）・搭乗待合と固定橋・貨物上屋（#2020）。どれも 1 升・4 向きで、奥の絵だけ。

モデルは駐機場の側を -y（南）に置いて作り、向き（layout）の回しは頂点に焼く（0 = 駐機場が南・1 = 東・2 = 北・3 = 西。大型の駐機場の向きと同じ）。
搭乗待合だけは、固定橋がいつも西（向き 0・2）か北（向き 1・3）の辺に来るように、向き 1・2 を左右に裏返す（mirrored）。
部品（窓の面・入口・植え込みなど）は station_building.py、固定橋は airport_large.py（駐機場の側の固定橋と同じ形と材質）を使う。

寸法は m で決め、M を掛けて単位にする（1 升 = 26.4m = 10）。ターミナルのビルは、どれも 4 面を仕上げて単独で建つ。隣り合わせると x = ±5 で面が続く:
階の線・軒の線・屋根の筋をそろえ、側面を PAD だけ延ばす（隣が後から描かれて、端の面を隠す）。角の棟（corner）は 18m 角で、西（-x）の隣は駐機場が南の列、
南（-y）の隣は駐機場が西の列（駐機場を内に抱く L 字）。地面は、道の側（y > WALK_Y）が歩道 ami_sidewalk_tile の画素、残りがエプロンの舗装（どちらも隣の way と目地が続く）。

シートの並び（tools/blender/sheet_rows.py の AIR_BUILDING_*）: 列 = 向き 0〜3、行 0 = 夏・行 1 = 雪。右端の列はアイコン・カーソル（ここでは空けておく）。

夜: 窓は間ごとに 3 段（ROOMS）。明るい部屋（win。夜は黄）・うす暗い部屋（at_dim。昼も夜も同じ灰で、夜の壁より少し明るい）・灯らない間（st_pane）。
入口・軒の灯・壁の灯は特殊色の白。地面の画素は特殊色にしない（影の舗装を夜も暗くならない灰にすると、夜に四角い明るい面に見える。#1692）。
"""
import math
import os

import bpy
import numpy as np

from sheet_rows import AIR_BUILDING_APRON_KINDS, AIR_BUILDING_CURSOR_CELL, AIR_BUILDING_ICON_CELL, AIR_BUILDING_LAYOUTS, AIR_BUILDING_ROWS

from . import airport as A, airport_large as L, sheetlib as _s, station_building as SB, tile_paving, viaduct as V
from .cells import GROUND_CY, ROAD_CY, cut_alpha, load_rgba8, make_sheet, render_cell, save_empty_cell, save_rgba
from .core import CELL, SCALE, SRC, clear_models, make_material, mesh_object, set_anchor
from .depot import ALPHA_KEEP, BUILDING_DROP, building_ground
from .depot_model import _prism, ex_x
from .station_building import UX, UY, entrance, planter, post
from .station_parts import asked

M = L.M                            # 1m（単位）
E = 5.0                            # 升の辺の半分
PAD = 0.06                         # 隣の部品へ延ばす量
FRONT = 4.85                       # 駐機場の側の壁（-y）。枠と帯は、ここから升の辺まで
BACK_Y = -E + 18 * M               # 建物の奥行き 18m
BACK = BACK_Y - 0.12               # 道の側の壁（+y）
WALK_Y = BACK_Y                    # ここから道の側の地面は歩道
Z1, Z2, ZT = 5.0 * M, 9.5 * M, 10.0 * M      # 1 階の上・屋根の面・立ち上がりの上
V.MATS["at_dim"] = ("#6b6b6b", 0.2, "grey1")      # うす暗い部屋の窓（夜も同じ灰）
SB.TONES.update({
    "at_wall": ("#dddcd6", 0.24), "at_panel": ("#c3c5c4", 0.22), "at_joint": ("#b3b4b1", 0.22), "at_plinth": ("#85888a", 0.16),
    "at_roof": ("#a6b1bc", 0.0), "at_rib": ("#c0cbd6", 0.0), "at_metal": ("#8d959d", 0.16), "at_shutter": ("#a3a9ae", 0.18), "at_shutter_d": ("#81888e", 0.18),
    "at_deck": ("#b08d66", 0.12), "at_deck_d": ("#8f6f4e", 0.12), "at_rail": ("#b7cbd2", 0.34),
    "at_solar": ("#2f4566", 0.16), "at_solar_l": ("#7f93ab", 0.16), "at_cab": ("#47636f", 0.22), "at_cab_l": ("#8fb0bd", 0.32), "at_mast": ("#c9cdd0", 0.3), "at_rim": ("#aeb4c0", 0.25),      # at_rim = 雪の屋根と白い立ち上がりの境の影
    "at_shade_snow": ("#b4bcd6", 0.25),      # at_shade_snow = 雪の床の日陰（地面の雪の影の色に寄せた、青みの薄い灰）
})


class Kit(SB.Kit):
    """mirror なら左右（x）を裏返して足す"""

    def __init__(self, layout, snow, mirror=False):
        super().__init__(layout, (1, 1), snow)
        self.mirror = mirror
        self.ghosts = []           # 地面へ影だけを落とす、隣の升へ続く棟（モデルの座標の、床の四角）。airport_concourse.py が足す

    def box(self, role, x0, x1, y0, y1, z0, z1):
        if self.mirror:
            x0, x1 = -x1, -x0
        super().box(role, x0, x1, y0, y1, z0, z1)


# ---------------------------------------------------------------- 部品
ROOMS = {"w": "win", "d": "at_dim", "o": "st_pane"}      # 窓の間の種類 → 役


def curtain(k, side, plane, u0, u1, z0, z1, n, rows=(), sky=None, rooms="w", w=0.17):
    """桟で n 間に割ったガラス。rooms は間ごとの ROOMS の字（足りなければくり返す。rows で段に割るときは、下の段からの並び）。
    sky から上は空を映す段。ガラスと空の段は重ねない（重ねると、上の辺に下のガラスの色が点で出る）"""
    step = (u1 - u0) / n
    cuts = [z0, *rows, z1]
    for f, (a, b) in enumerate(zip(cuts, cuts[1:])):
        plan = rooms if isinstance(rooms, str) else rooms[f]
        top = min(b, sky) if sky else b
        for i in range(n):
            k.face(ROOMS[plan[i % len(plan)]], side, plane, u0 + i * step, u0 + (i + 1) * step, a, top, 0.03)
    if sky:
        k.face("st_sky", side, plane, u0, u1, sky, z1, 0.03)
    for i in range(n + 1):
        u = u0 + step * i
        k.face("st_frame", side, plane, max(u0, u - w / 2), min(u1, u + w / 2), z0, z1, 0.11)
    for z in rows:
        k.face("st_frame", side, plane, u0, u1, z - 0.07, z + 0.07, 0.10)


def wall_lamps(k, side, plane, us, z):
    """壁の灯（2px）。昼は白い壁に紛れ、夜に光る"""
    for u in us:
        k.face("lamp", side, plane, u - 0.17, u + 0.17, z - 0.21, z, 0.10)


def near_end(k):
    """長い辺の両端（e・w）のうち、画面の手前に来る方"""
    return "e" if k.layout in (0, 3) else "w"


def rim(k, x0, x1, y0, y1, z, h, t, sides):
    """雪の屋根と立ち上がりの境の影の線（無いと、屋根と縁が 1 枚の白に見える）"""
    if k.snow:
        w = 0.16
        for s, a in (("s", (x0, x1, y0 + t, y0 + t + w)), ("n", (x0, x1, y1 - t - w, y1 - t)), ("w", (x0 + t, x0 + t + w, y0, y1)), ("e", (x1 - t - w, x1 - t, y0, y1))):
            if s in sides:
                k.box("at_rim", *a, z, h)


def roof(k, x0, x1, y0, y1, z, top, sides="sn", ribs=9, t=0.2, edge=False):
    """金物の平らな屋根。sides の辺だけに白い立ち上がりを付ける（隣のビルへ続く辺には付けない）。edge なら、筋を升の境（±5）にも置く: 単独では屋根の端の縁に、並べると続きの筋に見える"""
    k.box("at_roof", x0, x1, y0, y1, z - 0.1, z)
    if k.snow:
        k.box("roof_snow", x0, x1, y0 + t, y1 - t, z, z + 0.1)
    for x in [-E + 2 * E * i / ribs for i in range(ribs + 1)] if edge else [x0 + (x1 - x0) * (i + 0.5) / ribs for i in range(ribs)]:
        if not x0 - 0.01 <= x <= x1 + 0.01:
            continue
        k.box("roof_snow_rib" if k.snow else "at_rib", x - 0.085, x + 0.085, y0 + t, y1 - t, z, z + (0.11 if k.snow else 0.02))
    for s, a in (("s", (x0, x1, y0, y0 + t)), ("n", (x0, x1, y1 - t, y1)), ("w", (x0, x0 + t, y0, y1)), ("e", (x1 - t, x1, y0, y1))):
        if s in sides:
            k.box("st_white", *a, z - 0.12, top)
    rim(k, x0, x1, y0, y1, z, z + 0.13, t, sides)


def eave(k, side, plane, u0, u1, z1, d, th=0.3):
    """隣へ続く庇（上の面の高さが z1）: 白い縁・灰の上面・軒の灯"""
    k.face("st_white", side, plane, u0, u1, z1 - th, z1 - 0.03, d)
    k.face("st_canopy_snow" if k.snow else "at_roof", side, plane, u0, u1, z1 - 0.06, z1, d - 0.16)
    k.face("dim", side, plane, u0, u1, z1 - th - 0.12, z1 - th, d - 0.04, back=0.2 - d)


def shutter(k, side, plane, u, w, z1):
    """荷さばきのシャッター: 白い枠・横の筋"""
    k.face("st_white", side, plane, u - w / 2 - 0.16, u + w / 2 + 0.16, 0, z1 + 0.16, 0.05)
    k.face("at_shutter", side, plane, u - w / 2, u + w / 2, 0, z1, 0.08)
    for i in range(1, 4):
        z = z1 * i / 4
        k.face("at_shutter_d", side, plane, u - w / 2, u + w / 2, z - 0.06, z + 0.06, 0.09)


def ground_floor(k, side, plane, x0=-E, x1=E):
    """1 階の壁と腰"""
    k.face("at_wall", side, plane, x0 - PAD, x1 + PAD, 0, Z1, 0.0)
    k.face("at_plinth", side, plane, x0 - PAD, x1 + PAD, 0, 0.2, 0.06)


def end_wall(k, side, z1, upper=True):
    """列の端の面（単独・隣が低い棟・渡り廊下のときに見える。同じ高さの隣は、これを隠す）: 1・2 階の窓、通用口、パネルの目地。u は奥行き（駐機場の側が負）"""
    k.face("at_plinth", side, E, -FRONT, BACK, 0, 0.2, PAD + 0.02)
    k.face("at_joint", side, E, -0.62, -0.5, 0.2, z1, PAD + 0.015)
    k.face("st_white", side, E, -FRONT, BACK, Z1 - 0.18, Z1, PAD + 0.02)
    curtain(k, side, E + PAD, -4.1, -1.1, 0.55, 1.42, 3, sky=1.16, rooms="dwd")
    k.face("st_dark", side, E + PAD, 0.22, 0.88, 0, 1.02, 0.03)
    k.face("at_metal", side, E + PAD, 0.30, 0.80, 0, 0.94, 0.05)
    wall_lamps(k, side, E + PAD, (0.55,), 1.42)
    if upper:
        curtain(k, side, E + PAD, -4.1, -1.1, Z1 + 0.22, Z2 - 0.38, 3, sky=Z2 - 0.68, rooms="wwo")
        curtain(k, side, E + PAD, -0.05, 1.1, Z1 + 0.42, Z2 - 0.48, 1, sky=Z2 - 0.74, rooms="d")


def end_walls(k, z1, upper=True):
    for side in "ew":
        end_wall(k, side, z1, upper)
    if upper:                                          # 屋根の端の白い縁（手前の端だけ。奥の端に付けると、隣の屋根の上に線が出る）
        a, b = (E, E + 0.12) if near_end(k) == "e" else (-E - 0.12, -E)
        k.box("st_white", a, b, -FRONT, BACK, Z2 - 0.3, Z2 + 0.03)


def units(k, items, z):
    SB.units(k, items, z)


def apron_lights(k):
    """駐機場の側の、1 階の帯の下の灯の線（昼は帯の影に見え、夜にほんのり光る）"""
    k.face("dim", "s", FRONT, -4.7, 4.7, Z1 - 0.35, Z1 - 0.2, 0.15)      # 帯（出 0.13）より出す。引くと、上から見て帯に隠れる


def louvre_yard(k, x0, x1, y0, y1, z):
    """目隠しの羽板で囲った空調機の置き場（内は暗く、上の口から機械が見える）"""
    h, t = 0.72, 0.12
    k.box("at_roof" if not k.snow else "roof_snow", x0, x1, y0, y1, z, z + 0.12)
    units(k, [(x0 + (x1 - x0) * (i + 0.5) / 3, (y0 + y1) / 2, 0.95, y1 - y0 - 0.75, 0.55) for i in range(3)], z + 0.1)
    for a in ((x0, x1, y0, y0 + t), (x0, x1, y1 - t, y1), (x0, x0 + t, y0, y1), (x1 - t, x1, y0, y1)):
        k.box("at_metal", *a, z, z + h)
        k.box("cap" if k.snow else "at_panel", *a, z + h - 0.12, z + h + (0.04 if k.snow else 0))


def vents(k, xs, y, z):
    """換気筒の列"""
    for x in xs:
        k.box("at_metal", x - 0.13, x + 0.13, y - 0.13, y + 0.13, z, z + 0.42)
        k.box("cap" if k.snow else "at_panel", x - 0.22, x + 0.22, y - 0.22, y + 0.22, z + 0.42, z + 0.54)


def penthouse(k, x0, x1, y0, y1, z, h):
    """屋上へ出る階段の塔屋: 白い壁・灰の屋根・扉と小窓"""
    k.box("at_wall", x0, x1, y0, y1, z - 0.05, z + h)
    for side, plane, u in (("s", -y0, (x0 + x1) / 2), ("e", x1, (y0 + y1) / 2), ("n", y1, (x0 + x1) / 2), ("w", -x0, (y0 + y1) / 2)):
        if side in "sn":
            k.face("at_metal", side, plane, u - 0.32, u + 0.32, z + 0.05, z + 0.8, 0.04)
        else:
            k.face("at_dim", side, plane, u - 0.45, u + 0.45, z + 0.45, z + 0.78, 0.04)
    k.box("st_white", x0 - 0.12, x1 + 0.12, y0 - 0.12, y1 + 0.12, z + h, z + h + 0.16)
    k.box("roof_snow" if k.snow else "at_roof", x0 + 0.04, x1 - 0.04, y0 + 0.04, y1 - 0.04, z + h + 0.1, z + h + (0.24 if k.snow else 0.19))


def body(k):
    """10m のビルの芯と、上下の帯（隣と続く）"""
    k.box("at_wall", -E - PAD, E + PAD, -FRONT + 0.02, BACK - 0.02, 0, Z2 - 0.05)
    for side, plane in (("s", FRONT), ("n", BACK)):
        ground_floor(k, side, plane)
        k.face("at_wall", side, plane, -E - PAD, E + PAD, Z1, Z2, 0.0)
        k.face("st_white", side, plane, -E - PAD, E + PAD, Z2 - 0.34, ZT, 0.13)
    k.face("st_white", "s", FRONT, -E - PAD, E + PAD, Z1 - 0.2, Z1 + 0.06, 0.13)
    end_walls(k, Z2 - 0.3)
    roof(k, -E - PAD, E + PAD, -E + 0.02, BACK + 0.12, Z2, ZT, edge=True)


# ---------------------------------------------------------------- ターミナル
def build_annex(k):
    """別館: 2 階は升の端から端までの横長のガラス。屋上は明かり取りと空調機"""
    body(k)
    curtain(k, "s", FRONT, -E, E, Z1 + 0.22, Z2 - 0.34, 9, sky=Z2 - 0.68, rooms="wwoodwwdw")
    for x in (-10 / 3, 10 / 3):
        shutter(k, "s", FRONT, x, 2.0, 1.16)
    apron_lights(k)
    curtain(k, "s", FRONT, -1.45, 1.45, 0.62, 1.32, 3, sky=1.12, rooms="dwo")
    curtain(k, "n", BACK, -E, E, Z1 + 0.42, Z2 - 0.42, 9, sky=Z2 - 0.70, rooms="dowwdoowd")
    curtain(k, "n", BACK, -4.6, 4.6, 0.2, 1.42, 7, sky=1.14, rooms="wwwdwwo")
    eave(k, "n", BACK, -E - PAD, E + PAD, Z1, 2 * M + 0.12)
    louvre_yard(k, -4.1, -0.1, -2.6, -0.3, Z2)
    SB.skylights(k, 1.4, 4.0, -3.6, -2.8, Z2, 2)
    SB.skylights(k, 1.4, 4.0, -1.7, -0.9, Z2, 2)
    vents(k, (0.9, 1.9, 2.9, 3.9), 0.75, Z2)
    planter(k, -3.6, -0.8, 4.1, 4.75, 3)
    planter(k, 0.8, 3.6, 4.1, 4.75, 11)


def build_annex_solar(k):
    """別館の屋上違い: 2 階の窓を白い柱型で 3 つに割り、壁の板をはさむ。屋上は太陽光の板"""
    body(k)
    for side, plane, z0 in (("s", FRONT, Z1 + 0.22), ("n", BACK, Z1 + 0.42)):
        for i, x in enumerate((-10 / 3, 0, 10 / 3)):
            curtain(k, side, plane, x - 1.2, x + 1.2, z0, Z2 - 0.40, 2, sky=Z2 - 0.70, rooms=("ww", "do", "wd")[i] if side == "s" else ("od", "ww", "dd")[i])
        for x in (-E, -E / 3, E / 3, E):
            a, b = max(x - 0.44, -E - PAD), min(x + 0.44, E + PAD)
            k.face("at_panel", side, plane, a, b, Z1 + 0.06, Z2 - 0.34, 0.05)
    shutter(k, "s", FRONT, -10 / 3, 2.0, 1.16)
    apron_lights(k)
    curtain(k, "s", FRONT, -1.2, 4.55, 0.2, 1.36, 5, sky=1.08, rooms="wwdow")
    curtain(k, "n", BACK, -4.6, 0.6, 0.2, 1.42, 4, sky=1.14, rooms="wdww")
    entrance(k, "n", BACK, 1.7, 4.0, 1.2, 1, head=0.34)
    eave(k, "n", BACK, -E - PAD, E + PAD, Z1, 2 * M + 0.12)
    for y in (-4.1, -2.75, -1.4):
        for x in (-4.3, -1.3, 1.7):
            k.slope("at_solar_l", x, x + 2.6, y, Z2 + 0.08, y + 0.95, Z2 + 0.30, 0.06)
            k.slope("roof_snow" if k.snow else "at_solar", x + 0.1, x + 2.5, y + 0.1, Z2 + 0.13, y + 0.87, Z2 + 0.31, 0.04)
    units(k, ((-3.4, 0.75, 1.5, 0.9, 0.45), (3.3, 0.75, 1.5, 0.9, 0.45)), Z2)
    planter(k, -4.2, -0.6, 4.1, 4.75, 21)


def build_main(k):
    """本館: 両面に白い門形の枠の吹き抜けのガラス、道の側に車寄せの庇、屋上に吹き抜けの明かり取り（越屋根）"""
    body(k)
    g = 3.2
    for side, plane in (("s", FRONT), ("n", BACK)):
        for a, b in ((-E, -g - 0.3), (g + 0.3, E)):
            curtain(k, side, plane, a, b, Z1 + 0.22, Z2 - 0.34, 1, sky=Z2 - 0.68, rooms="d" if a < 0 else "w")
        curtain(k, side, plane, -g, g, 0.18, Z2 - 0.18, 6, rows=(Z1 - 0.05, (Z1 + Z2) / 2 + 0.1), sky=Z2 - 0.62, rooms=("w", "wwdwww", "wdwwdw"))
        for a, b in ((-g - 0.32, -g), (g, g + 0.32)):
            k.face("st_white", side, plane, a, b, 0, ZT, 0.15)
        k.face("st_white", side, plane, -g - 0.32, g + 0.32, Z2 - 0.2, ZT, 0.15)
        for x in (-4.25, 4.25):
            curtain(k, side, plane, x - 0.5, x + 0.5, 0.2, 1.4, 1, sky=1.1, rooms="w" if x < 0 else "d")
    entrance(k, "s", FRONT, -1.0, 1.0, 1.1, 1, head=0.32)
    entrance(k, "n", BACK, -2.1, 2.1, 1.12, 2, head=0.32)
    # 車寄せの庇: 出 4m・上の面の高さ 4m
    y1, z = BACK_Y + 4 * M, 4 * M
    k.box("st_white", -4.3, 4.3, BACK, y1, z - 0.26, z - 0.03)
    k.box("st_canopy_snow" if k.snow else "at_roof", -4.14, 4.14, BACK, y1 - 0.16, z - 0.06, z + (0.08 if k.snow else 0))
    for i in range(7):
        x = -3.6 + 1.2 * i
        k.box("roof_snow_rib" if k.snow else "at_rib", x - 0.08, x + 0.08, BACK + 0.1, y1 - 0.2, z, z + (0.09 if k.snow else 0.02))
    k.box("dim", -4.1, 4.1, y1 - 0.2, y1 - 0.04, z - 0.37, z - 0.26)
    for x in (-4.0, -2.6, 2.6, 4.0):
        post(k, x, y1 - 0.24, z - 0.2, 0.28)
    # 越屋根: 吹き抜けの上の、横から光の入る低い屋根（上端 11.8m）
    zm = Z2 + 2.3 * M
    k.box("at_wall", -2.7, 2.7, -3.3, 0.1, Z2 - 0.05, zm - 0.2)
    for side, plane, a, b in (("s", 3.3, -2.7, 2.7), ("n", 0.1, -2.7, 2.7), ("e", 2.7, -3.3, 0.1), ("w", 2.7, -3.3, 0.1)):
        curtain(k, side, plane, a + 0.1, b - 0.1, Z2 + 0.24, zm - 0.22, 7 if side in "sn" else 4, rooms="wdwwdww")
    roof(k, -2.85, 2.85, -3.45, 0.25, zm - 0.08, zm, sides="snew", ribs=5)
    for x in (-3.9, 3.9):
        units(k, ((x, -3.2, 1.2, 1.2, 0.5), (x, 0.1, 1.2, 1.2, 0.5)), Z2)
    planter(k, -4.7, -3.2, 4.15, 4.75, 5)
    planter(k, 3.2, 4.7, 4.15, 4.75, 9)


def build_deck(k):
    """低い棟: 1 階の上が展望デッキ（木の床・手すり・望遠鏡・日よけ）。左右対称"""
    k.box("at_wall", -E - PAD, E + PAD, -FRONT + 0.02, BACK - 0.02, 0, Z1 - 0.05)
    for side, plane in (("s", FRONT), ("n", BACK)):
        ground_floor(k, side, plane)
        k.face("st_white", side, plane, -E - PAD, E + PAD, Z1 - 0.2, Z1 + 0.06, 0.13)
    end_walls(k, Z1 - 0.18, upper=False)
    apron_lights(k)
    curtain(k, "s", FRONT, -4.4, 4.4, 0.2, 1.42, 8, sky=1.12, rooms="wwdoodww")
    curtain(k, "n", BACK, -4.6, -1.5, 0.2, 1.42, 3, sky=1.14, rooms="dww")
    curtain(k, "n", BACK, 1.5, 4.6, 0.2, 1.42, 3, sky=1.14, rooms="wwd")
    entrance(k, "n", BACK, -0.9, 0.9, 1.2, 1, head=0.34)
    eave(k, "n", BACK, -E - PAD, E + PAD, Z1, 2 * M + 0.12)
    # デッキ
    x0, x1, y0, y1, h = -E, E, -E + 0.02, BACK, Z1 + 1.1 * M
    k.box("roof_snow" if k.snow else "at_roof", x0, x1, y0, y1, Z1 - 0.1, Z1)
    k.box("roof_snow" if k.snow else "at_deck", x0 + 0.15, x1 - 0.15, y0 + 0.15, 0.1, Z1, Z1 + 0.03)
    if not k.snow:
        for i in range(1, 6):
            y = y0 + 0.15 + 4.95 * i / 6
            k.box("at_deck_d", x0 + 0.15, x1 - 0.15, y - 0.06, y + 0.06, Z1 + 0.02, Z1 + 0.04)
    for a in ((x0, x1, y0, y0 + 0.12), (x0, x1, y1 - 0.12, y1), (x0, x0 + 0.12, y0, y1), (x1 - 0.12, x1, y0, y1)):
        k.box("at_rail", *a, Z1, h - 0.13)
        k.box("st_white", *a, h - 0.13, h)
    for x in (-2.9, 2.9):
        k.box("at_metal", x - 0.08, x + 0.08, -4.42, -4.26, Z1, Z1 + 0.42)      # 望遠鏡
        k.box("st_dark", x - 0.15, x + 0.15, -4.6, -4.1, Z1 + 0.42, Z1 + 0.62)
        if k.snow:
            k.box("cap", x - 0.15, x + 0.15, -4.6, -4.1, Z1 + 0.62, Z1 + 0.72)
        k.box("cap" if k.snow else "st_white", x - 0.8, x + 0.8, -2.5, -2.2, Z1 + 0.15, Z1 + 0.27)   # 長椅子
        units(k, ((x + math.copysign(0.7, x), 0.95, 1.4, 0.9, 0.45),), Z1)
    t = Z1 + 2.6 * M                                                            # 日よけ
    for x in (-1.6, 1.6):
        for y in (-0.9, 1.1):
            k.box("st_white", x - 0.09, x + 0.09, y - 0.09, y + 0.09, Z1, t)
    # 雪では屋根の影を落とさず、日陰の色の板を床に敷く: 落とした影は濃い灰で、柱とつながった壁に見える（#2042）
    top = Kit(k.layout, k.snow) if k.snow else k
    top.box("st_white", -1.95, 1.95, -1.25, 1.4, t, t + 0.16)
    top.box("roof_snow" if k.snow else "at_roof", -1.8, 1.8, -1.1, 1.25, t + 0.15, t + (0.26 if k.snow else 0.18))
    top.box("dim", -1.7, 1.7, -1.2, -1.0, t - 0.12, t)                          # 日よけの軒下の灯
    if k.snow:
        dx = dy = CS_SUN * (t - Z1)                                             # 影は日の向き（世界の +x・+y）へずれる
        for _ in range(k.layout):                                               # Kit.turn の逆
            dx, dy = dy, -dx
        k.box("at_shade_snow", -1.95 + dx, 1.95 + dx, -1.25 + dy, 1.4 + dy, Z1 + 0.02, Z1 + 0.04)      # 床の板（上面 Z1 + 0.03）より上に出す
        own = k.objects

        def objects():
            obs, no_cast = own(), top.objects()
            for ob in no_cast:
                ob.visible_shadow = False
            return obs + no_cast
        k.objects = objects
    planter(k, -4.2, -1.9, 4.1, 4.75, 31)
    planter(k, 1.9, 4.2, 4.1, 4.75, 37)


def build_corner(k):
    """角の棟: 18m 角の 2 階建て。西（-x）と南（-y）の面が隣の列の端とそろい、北と東が道の側（庇と歩道）"""
    lo, hi = -E - PAD, BACK
    k.box("at_wall", lo, hi - 0.02, lo, hi - 0.02, 0, Z2 - 0.05)
    for side in "ne":
        k.face("at_wall", side, BACK, lo, hi, 0, Z2, 0.0)
        k.face("at_plinth", side, BACK, lo, hi, 0, 0.2, 0.06)
        k.face("st_white", side, BACK, lo, hi + 0.13, Z2 - 0.34, ZT, 0.13)
        curtain(k, side, BACK, -E, 1.3, Z1 + 0.42, Z2 - 0.42, 6, sky=Z2 - 0.70, rooms="wdwwod" if side == "n" else "dwwodw")
        curtain(k, side, BACK, -4.6, -1.3, 0.2, 1.42, 3, sky=1.14, rooms="wwd")
        entrance(k, side, BACK, -0.75, 1.05, 1.2, 1, head=0.34)
        eave(k, side, BACK, lo, BACK + 2 * M + 0.12, Z1, 2 * M + 0.12)
    for side in "sw":
        end_wall(k, side, Z2 - 0.3)
        if side in ("s", "sw", "w", "")[k.layout]:                             # 画面の手前に来る端の、屋根の白い縁（end_walls と同じ）
            a = (-FRONT, BACK, -E - 0.12, -E) if side == "s" else (-E - 0.12, -E, -FRONT, BACK)
            k.box("st_white", *a, Z2 - 0.3, Z2 + 0.03)
    roof(k, lo, BACK + 0.12, lo, BACK + 0.12, Z2, ZT, sides="ne", edge=True)
    penthouse(k, -1.7, 0.7, -1.5, 0.7, Z2, 1.05)
    k.box("st_unit_d", -4.1, -2.5, -1.2, 0.4, Z2, Z2 + 0.14)                    # 受水槽
    k.box("at_panel", -4.0, -2.6, -1.1, 0.3, Z2 + 0.14, Z2 + 0.85)
    k.box("at_joint", -4.02, -2.58, -1.12, 0.32, Z2 + 0.46, Z2 + 0.52)
    k.box("roof_snow" if k.snow else "at_roof", -4.0, -2.6, -1.1, 0.3, Z2 + 0.85, Z2 + (0.97 if k.snow else 0.88))
    units(k, ((-3.2, -3.4, 1.7, 1.2, 0.5), (-0.6, -3.4, 1.7, 1.2, 0.5)), Z2)
    planter(k, -4.2, -1.4, 4.1, 4.75, 41)
    for y in (-3.8, -2.4):                                                     # 東の植え込みは、短い物を縦に並べる
        planter(k, 4.1, 4.75, y - 0.33, y + 0.33, 43 + round(y))


CORRIDOR = -2.55, -0.65             # 渡り廊下の幅（奥行きの向き。5m）


def build_corridor(k):
    """渡り廊下: 2 階だけの細い棟。階の線と軒の線は隣のビルと同じ。下は柱だけで通れる"""
    y0, y1 = CORRIDOR
    x0, x1 = -E - PAD, E + PAD
    k.box("at_wall", x0, x1, y0, y1, Z1 - 0.18, Z2 - 0.05)
    for side, plane in (("s", -y0), ("n", y1)):
        k.face("st_white", side, plane, x0, x1, Z1 - 0.2, Z1 + 0.06, 0.1)
        k.face("st_white", side, plane, x0, x1, Z2 - 0.34, ZT, 0.1)
        curtain(k, side, plane, -E, E, Z1 + 0.22, Z2 - 0.34, 9, sky=Z2 - 0.68, rooms="wdwwdwwdw")
        k.face("dim", side, plane, -4.6, 4.6, Z1 - 0.3, Z1 - 0.2, -0.05, back=-0.25)
    for side in "ew":                                                          # 端の窓（単独か、隣が低い棟のとき）
        k.face("st_white", side, E, y0, y1, Z1 - 0.2, Z1 + 0.06, PAD + 0.02)
        curtain(k, side, E + PAD, y0 + 0.25, y1 - 0.25, Z1 + 0.22, Z2 - 0.38, 2, sky=Z2 - 0.68, rooms="d")
    roof(k, x0, x1, y0 - 0.1, y1 + 0.1, Z2, ZT, edge=True)
    a, b = (E, E + 0.12) if near_end(k) == "e" else (-E - 0.12, -E)
    k.box("st_white", a, b, y0, y1, Z2 - 0.3, Z2 + 0.03)
    for x in (-3.3, 3.3):
        for y in (y0 + 0.22, y1 - 0.22):
            post(k, x, y, Z1 - 0.18, 0.3)
        k.box("at_metal", x - 0.12, x + 0.12, y0, y1, Z1 - 0.36, Z1 - 0.18)


# ---------------------------------------------------------------- 管制塔
def _octagon(apothem, z):
    r = apothem / math.cos(math.pi / 8)
    return [(r * math.cos(math.pi / 8 + math.pi / 4 * i), r * math.sin(math.pi / 8 + math.pi / 4 * i), z) for i in range(8)]


def _octa(k, role, a0, z0, a1, z1):
    k.add(role, _prism(_octagon(a0, z0), _octagon(a1, z1)))


def build_tower(k, shaft=20):
    """事務所（2 階 8m）・6m 角の胴（上端 shaft m）・八角の管制室（4m）と屋根（1m）"""
    h, zo, zs = 6 * M, 8 * M, shaft * M
    zm = zo / 2
    k.box("at_wall", -h, h, -h, h, 0, zo - 0.15)
    for side in "snew":
        k.face("at_plinth", side, h, -h, h, 0, 0.2, 0.06)
        k.face("st_white", side, h, -h - 0.1, h + 0.1, zm - 0.08, zm + 0.12, 0.1)
        curtain(k, side, h, -h + 0.3, h - 0.3, zm + 0.38, zo - 0.34, 4, sky=zo - 0.6, rooms="dwwo" if side in "sn" else "oddw")
        if side != "n":
            curtain(k, side, h, -h + 0.3, h - 0.3, 0.5, zm - 0.2, 4, sky=zm - 0.44, rooms="wdod" if side == "s" else "ddwo")
    curtain(k, "n", h, 0.75, h - 0.3, 0.5, zm - 0.2, 1, sky=zm - 0.44)
    entrance(k, "n", h, -1.6, 0.2, 1.1, 1, head=0.32)
    k.face("st_white", "n", h, -2.0, 0.6, 1.24, 1.42, 0.75)
    if k.snow:
        k.face("st_canopy_snow", "n", h, -1.95, 0.55, 1.42, 1.52, 0.7)
    roof(k, -h - 0.1, h + 0.1, -h - 0.1, h + 0.1, zo - 0.14, zo, sides="snew", ribs=5)
    units(k, ((-1.72, -0.2, 0.8, 1.4, 0.4),), zo - 0.14)
    # 胴: 縦に通る窓と、薄い目地
    s = 3 * M
    k.box("at_wall", -s, s, -s, s, zo - 0.2, zs)
    n = round((shaft - 8) / 3.5)
    for side in "snew":
        for i in range(1, n):
            z = zo + (zs - zo) * i / n
            k.face("at_joint", side, s, -s, s, z - 0.06, z + 0.06, 0.01)
        k.face("st_frame", side, s, -0.38, 0.38, zo + 0.2, zs - 0.35, 0.03)
        for i in range(n):                                        # 階段の窓: 階ごとに灯る・うす暗いを替える
            a, b = (zo + 0.3 + (zs - zo - 0.75) * (i + d) / n for d in (0, 1))
            k.face("win" if i % 3 == 1 else "at_dim", side, s, -0.24, 0.24, a + (0.07 if i else 0), b - 0.07, 0.05)
    # 管制室: 開いた台・外へ傾くガラス・張り出した屋根
    z4, zr = zs + 4 * M, zs + 5 * M
    a = 4.5 * M
    _octa(k, "at_panel", s + 0.05, zs - 0.4, a - 0.12, zs)
    _octa(k, "st_white", a, zs, a, zs + 0.38)
    _octa(k, "at_cab", a - 0.30, zs + 0.38, a - 0.06, z4)
    _octa(k, "at_cab_l", a - 0.125, zs + 1.02, a - 0.03, z4)
    for i in range(8):                                            # 計器の明かり: ガラスの下に、面ごとに短い青の線（夜もうす暗い室内に、青だけ残る）
        t = math.pi / 4 * i
        ca, sa, q = math.cos(t), math.sin(t), a - 0.19
        k.add("glass", _prism(*[[(ca * d - sa * u, sa * d + ca * u, z) for d, u in ((q, -0.42), (q + 0.05, -0.42), (q + 0.05, 0.42), (q, 0.42))] for z in (zs + 0.66, zs + 0.83)]))
    lo, hi = _octagon(a - 0.28, zs + 0.38), _octagon(a - 0.03, z4)
    for p, q in zip(lo, hi):                                      # 角の細い桟
        w = 0.055
        k.add("st_frame", _prism([(p[0] + dx * w, p[1] + dy * w, p[2]) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
                                 [(q[0] + dx * w, q[1] + dy * w, q[2]) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]))
    _octa(k, "st_white", a + 0.02, z4, a + 0.02, z4 + 0.17)
    _octa(k, "roof_snow" if k.snow else "at_roof", a - 0.12, z4 + 0.17, 0.62, zr)
    # アンテナ（3m まで）と航空障害灯
    k.box("at_mast", -0.08, 0.08, -0.08, 0.08, zr - 0.1, zr + 2.7 * M)
    k.box("at_mast", -0.42, 0.42, -0.06, 0.06, zr + 0.5, zr + 0.6)
    k.box("red_lamp", -0.1, 0.1, -0.1, 0.1, zr + 2.7 * M - 0.12, zr + 2.7 * M + 0.1)
    k.box("st_stone", -E, E, WALK_Y - 0.09, WALK_Y + 0.09, 0, 0.1)      # エプロンと歩道の境の縁石
    planter(k, 1.2, 4.4, 3.3, 3.95, 7)
    planter(k, -4.4, -2.6, 3.3, 3.95, 13)


# ---------------------------------------------------------------- 大型空港の高い管制塔（#2008）
# 屋根の頂 60m、頂の灯の上端 63.5m（1 枚のセルに入る高さの上限に近い。これより上げると灯が切れる）。向きを変えても見え方がそろうように、軸と頂は 90 度ごとに同じ形、入口は南北の両方に置く
SB.TONES.update({
    "tt_conc": ("#dfddd5", 0.20), "tt_conc_b": ("#d5d3cb", 0.20), "tt_joint": ("#b9b7af", 0.18), "tt_streak": ("#c9c7be", 0.18),
    "tt_under": ("#a7aaab", 0.26), "tt_louvre": ("#7f888f", 0.18), "tt_deck": ("#9aa1a6", 0.18),
    "tt_glass": ("#4b626e", 0.22), "tt_glass_l": ("#86a9b7", 0.32), "tt_glass_h": ("#b9d2dc", 0.36),
    "tt_roof_b": ("#9aa5b0", 0.0), "tt_roof_c": ("#b0bbc5", 0.0),
})
TALL_SHAFT = ((7.6, 3.75), (20, 3.05), (32, 2.6), (39, 2.5), (42, 2.75), (44.5, 3.3), (46.5, 4.05), (48, 4.85), (49, 5.45))   # 軸の (高さ, 面までの半径)。m
TALL_LAMP_Z = 29.8                 # 軸の中ほどの航空障害灯の高さ（m）


def _ring_pts(n, a):
    """n 角形の頂点（単位）。a は面までの半径（m）"""
    r = a * M / math.cos(math.pi / n)
    return [(r * math.cos(math.pi / n * (2 * i + 1)), r * math.sin(math.pi / n * (2 * i + 1))) for i in range(n)]


def _ngon(k, role, n, a0, z0, a1, z1):
    """n 角の錐台（m）"""
    k.add(role, _prism([(x, y, z0 * M) for x, y in _ring_pts(n, a0)], [(x, y, z1 * M) for x, y in _ring_pts(n, a1)]))


def _hoop(k, role, n, a, t, z0, z1):
    """外の面が a、厚さ t の輪（m）"""
    p, q = _ring_pts(n, a), _ring_pts(n, a - t)
    for i in range(n):
        j = (i + 1) % n
        quad = (q[i], p[i], p[j], q[j])
        k.add(role, _prism([(x, y, z0 * M) for x, y in quad], [(x, y, z1 * M) for x, y in quad]))


def _panel(k, role, n, i, a0, z0, a1, z1, u0, u1, out=0.06, frac=False):
    """n 角の錐台の面 i に貼る板（m）。u は面の中心から（frac なら面の半幅に対する比）。面 0 が東、反時計回り"""
    t = 2 * math.pi * i / n
    c, s, rings = math.cos(t), math.sin(t), []
    for a, z in ((a0, z0), (a1, z1)):
        h = a * math.tan(math.pi / n) if frac else 1.0
        rings.append([((c * d - s * u) * M, (s * d + c * u) * M, z * M) for d, u in ((a - 0.12, u0 * h), (a + out, u0 * h), (a + out, u1 * h), (a - 0.12, u1 * h))])
    k.add(role, _prism(*rings))


def _tall_mast(k, x, y, z0, z1, w=0.2, bars=()):
    k.box("at_mast", (x - w) * M, (x + w) * M, (y - w) * M, (y + w) * M, z0 * M, z1 * M)
    for z, h in bars:
        k.box("at_mast", (x - h) * M, (x + h) * M, (y - 0.14) * M, (y + 0.14) * M, z * M, (z + 0.26) * M)


def _tall_office(k):
    """2 階建て 8m の事務所。入口と庇は道の側と駐機場の側の両方（どの向きでも 1 つが手前に見える）。屋根の面の高さを返す"""
    x1, y0, y1, h, zt = 7.4 * M, -7.6 * M, 5 * M, 4 * M, 8 * M
    doors = {"n": (-1.9, 0.5), "s": (-0.5, 1.9)}       # 外から見て同じ位置（北の面は u が右から左へ増える）
    k.box("at_wall", -x1, x1, y0, y1, 0, zt - 0.15)
    for side, plane, a, b, up, low in (("s", -y0, -x1, x1, "wdwwow", "wd"), ("n", y1, -x1, x1, "wowwdw", "dw"), ("e", x1, y0, y1, "wwdow", "dwwow"), ("w", x1, y0, y1, "wodww", "wowwd")):
        k.face("at_plinth", side, plane, a, b, 0, 0.2, 0.06)
        k.face("st_white", side, plane, a - 0.1, b + 0.1, h - 0.08, h + 0.12, 0.1)
        curtain(k, side, plane, a + 0.3, b - 0.3, h + 0.42, zt - 0.34, len(up), sky=zt - 0.6, rooms=up)
        if side not in doors:
            curtain(k, side, plane, a + 0.3, b - 0.3, 0.42, h - 0.34, len(low), sky=h - 0.6, rooms=low)
            continue
        u0, u1 = doors[side]
        for s0, s1 in ((a + 0.3, u0 - 0.45), (u1 + 0.45, b - 0.3)):
            if s1 - s0 > 0.7:
                curtain(k, side, plane, s0, s1, 0.42, h - 0.34, max(1, round(s1 - s0)), sky=h - 0.6, rooms=low)
        entrance(k, side, plane, u0, u1, 1.1, 1, head=0.32)
        k.face("st_white", side, plane, u0 - 0.4, u1 + 0.4, 1.24, 1.42, 0.75)
        k.face("st_canopy_snow" if k.snow else "at_roof", side, plane, u0 - 0.3, u1 + 0.3, 1.40, 1.52 if k.snow else 1.44, 0.65)
    roof(k, -x1 - 0.1, x1 + 0.1, y0 - 0.1, y1 + 0.1, zt - 0.14, zt, sides="snew", ribs=6)
    return zt - 0.14


def _tall_shaft(k):
    """打ち放しの軸とラッパの形の持ち送り。縁に段が出ないように、目地は面と同じ半径の輪にし、窓と灯は輪郭に来ない東西南北の面だけに置く"""
    n, prof = 16, TALL_SHAFT

    def at(z):
        for (za, a), (zb, b) in zip(prof, prof[1:]):
            if z <= zb:
                return a + (b - a) * (z - za) / (zb - za)
        return prof[-1][1]
    lifts = [7.6 + 3.2 * j for j in range(11)] + [42]              # 打ち継ぎ 1 回ごとの、わずかな濃淡
    for j, (za, zb) in enumerate(zip(lifts, lifts[1:])):
        z = za + (0.26 if j else 0)
        if j:
            _ngon(k, "tt_joint", n, at(za), za, at(z), z)
        cuts = [z, *(q for q, _ in prof if z < q < zb), zb]
        for a, b in zip(cuts, cuts[1:]):
            _ngon(k, "tt_conc_b" if j % 3 == 1 else "tt_conc", n, at(a), a, at(b), b)
    for (za, a), (zb, b) in zip(prof[4:], prof[5:]):
        _ngon(k, "tt_conc", n, a, za, b, zb)
    for i in range(0, n, 2):                                       # ラッパの下の細い筋
        for za, zb in ((39, 42), (42, 44.5), (44.5, 46.5), (46.5, 48), (48, 49)):
            _panel(k, "tt_streak", n, i, at(za), za, at(zb), zb, -0.14, 0.14, 0.05)
    _ngon(k, "st_white", n, 4.05, 7.6, 4.05, 8.3)                  # 屋根との取り合いの白い輪
    for j in (0, 1, 2, 3, 4, 5, 7, 8, 9):                          # らせん階段の小窓: 1 段ごとに、南北の面と東西の面を替える（6 は、すぐ上の灯と重なるので空ける）
        z = lifts[j] + 1.0
        for i in ((12, 4) if j % 2 else (0, 8)):
            _panel(k, "st_frame", n, i, at(z), z - 0.2, at(z + 1.7), z + 1.7, -0.52, 0.52, 0.05)
            _panel(k, "at_dim" if j == 3 else "win", n, i, at(z), z, at(z + 1.5), z + 1.5, -0.34, 0.34, 0.09)
    z = TALL_LAMP_Z
    for i in (0, 4, 8, 12):                                        # 航空障害灯（四方。どの向きからも 2 つ見える）
        _panel(k, "at_metal", n, i, at(z), z - 0.3, at(z), z, -0.42, 0.42, 0.42)
        _panel(k, "red_lamp", n, i, at(z), z, at(z), z + 0.66, -0.36, 0.36, 0.36)


def _tall_cab(k):
    """機器室・点検の通路・八角の管制室・屋根・アンテナ。管制室のガラスは、下の段が夜に帯で灯り（win）、上の段が空を映して灯らない"""
    n = 8
    _ngon(k, "st_white", n, 5.5, 49, 5.5, 49.6)
    _ngon(k, "at_panel", n, 5.3, 49.6, 5.3, 52.6)
    for i in range(n):
        for j in range(4):
            u = -0.72 + 0.48 * j
            _panel(k, "win" if j == 1 + i % 2 else "tt_louvre", n, i, 5.3, 50.3, 5.3, 52.0, u - 0.17, u + 0.17, 0.07, True)
    _ngon(k, "st_white", n, 5.75, 52.45, 5.75, 52.9)               # 点検の通路と手すり
    _ngon(k, "roof_snow" if k.snow else "tt_deck", n, 5.5, 52.9, 5.5, 52.96)
    _hoop(k, "at_rail", n, 5.75, 0.16, 52.9, 53.65)
    _hoop(k, "st_white", n, 5.75, 0.2, 53.65, 54.0)
    a0, a1, g, z1 = 4.1, 5.4, 53.7, 58.2                           # 外へ傾くガラス
    _ngon(k, "st_white", n, a0 + 0.12, 52.9, a0 + 0.12, g)
    _ngon(k, "tt_glass", n, a0, g, a1, z1)

    def at(z):
        return a0 + (a1 - a0) * (z - g) / (z1 - g)
    low, top = g + 0.9, z1 - 1.35                                  # 計器の卓（暗い）・灯る帯・空を映す段の境
    for i in range(n):
        for j in range(3):
            u0, u1 = -1 + 2 * j / 3, -1 + 2 * (j + 1) / 3
            _panel(k, "win", n, i, at(low), low, at(top), top, u0, u1, 0.03, True)
            _panel(k, "tt_glass_h" if j == 2 * (i % 2) else "tt_glass_l", n, i, at(top), top, a1, z1, u0, u1, 0.03, True)
        for j in range(4):
            u, w = -1 + 2 * j / 3, 0.05 if 0 < j < 3 else 0.07
            _panel(k, "st_frame", n, i, a0, g, a1, z1, max(-1, u - w), min(1, u + w), 0.05, True)
    a = 5.7                                                        # 屋根: 白い厚い縁と、一段内の金物の勾配
    _ngon(k, "tt_under", n, a - 0.5, 58.08, a - 0.1, 58.2)
    _ngon(k, "st_white", n, a, 58.2, a, 59.0)
    if k.snow:
        _ngon(k, "at_rim", n, a - 0.3, 59.0, a - 0.3, 59.12)
    _ngon(k, "roof_snow" if k.snow else "at_roof", n, a - 0.55, 59.0, 1.5, 60.0)
    if not k.snow:
        for i in range(1, n, 2):
            _panel(k, "tt_roof_b" if i % 4 == 1 else "tt_roof_c", n, i, a - 0.55, 59.02, 1.5, 60.02, -0.96, 0.96, 0.0, True)
    _ngon(k, "at_panel", n, 1.4, 59.6, 1.4, 60.0)
    _tall_mast(k, 0, 0, 60, 63.2, bars=((61.3, 1.4), (62.3, 0.9)))
    k.box("red_lamp", -0.27 * M, 0.27 * M, -0.27 * M, 0.27 * M, 62.95 * M, 63.55 * M)
    for x, y, h in ((-2.9, 0.4, 62.0), (0.4, 2.9, 61.5), (2.7, -1.5, 61.7)):
        _tall_mast(k, x, y, 59, h, 0.13)


def build_tower_tall(k):
    """大型空港の高い管制塔: 2 階の事務所・打ち放しの丸い軸・ラッパの形の持ち送り・八角の機器室と管制室"""
    z = _tall_office(k)
    units(k, ((-2.05, -1.9, 0.9, 1.1, 0.42), (-2.05, -0.5, 0.9, 1.1, 0.42)), z)
    SB.skylights(k, 1.75, 2.45, -2.3, 0.6, z, 1)
    _tall_shaft(k)
    _tall_cab(k)
    planter(k, 1.15, 2.75, 2.2, 2.75, 7)                           # 壁ぎわの植え込み（地面は升いっぱいのエプロンの舗装で、縁石は無い）
    planter(k, -2.75, -1.15, -3.75, -3.2, 13)


# ---------------------------------------------------------------- 搭乗待合
LOUNGE_X1, LOUNGE_Y0, LOUNGE_H = -E + 14 * M, E - 12 * M, 7 * M


def build_lounge(k, side_to=None):
    """待合: 1 階は荷さばき、2 階は駐機場を向いた大きなガラス。固定橋の側（-x）とターミナルの側（+y）の辺に寄せる。橋は _draw が足す"""
    x0, x1, y0, y1, h = -E + 0.1, LOUNGE_X1 - 0.12, LOUNGE_Y0 + 0.12, E - 0.1, LOUNGE_H
    zf = 3.0 * M
    k.box("at_wall", x0, x1, y0, y1, 0, h - 0.2)
    faces = (("s", -y0, x0, x1), ("n", y1, x0, x1), ("e", x1, y0, y1), ("w", -x0, y0, y1))
    for i, (side, plane, a, b) in enumerate(faces):
        k.face("at_plinth", side, plane, a, b, 0, 0.18, 0.05)
        k.face("st_white", side, plane, a, b, zf - 0.1, zf + 0.12, 0.09)
        k.face("st_white", side, plane, a, b, h - 0.36, h - 0.02, 0.09)
        curtain(k, side, plane, a + 0.12, b - 0.12, zf + 0.12, h - 0.36, 5 if side in "sn" else 4, sky=h - 0.62, rooms=("wwdwo", "dowwd", "wwdw", "odww")[i])
    shutter(k, "s", -y0, -0.75, 1.3, 0.86)
    for u in (y0 + 1.1, y0 + 3.1):
        for side, plane in (("e", x1), ("w", -x0)):
            curtain(k, side, plane, u - 0.55, u + 0.55, 0.42, 0.9, 1, rooms="d" if u < y0 + 2 else "w")
    curtain(k, "n", y1, x0 + 0.5, x1 - 0.5, 0.42, 0.9, 4, rooms="dwod")
    wall_lamps(k, "s", -y0, (-0.75,), zf - 0.13)
    roof(k, x0 - 0.08, x1 + 0.08, y0 - 0.08, y1 + 0.08, h - 0.14, h, sides="snew", ribs=6)
    units(k, ((-3.3, 3.3, 1.5, 1.1, 0.42), (-1.2, 3.3, 1.5, 1.1, 0.42)), h - 0.14)
    if side_to:
        side_walkway(k, side_to, x0, x1, zf, h)


WALKWAY_Y = (0.85, 2.35)           # 横の通路の奥行きの範囲（モデルの y）。中心へ寄せて、先端の棟の丸い壁にも当たるようにする（外へ寄せると壁の手前で 2〜3px すく）
WALKWAY_END = E + 3.2 * M + 0.05   # 通路の先（升の中心から）: 隣の搭乗棟の壁（幅 20m）まで届く


def side_walkway(k, side_to, x0, x1, zf, h):
    """右・左の版（#1934）: 待合の体から隣の搭乗棟の壁まで、2 階の高さの通路。side_to は固定橋の先（-y）を向いて右か左か"""
    final = -1 if side_to == "right" else 1             # 向き -y の右手は -x
    s = -final if k.mirror else final                  # Kit が裏返す分を戻す
    wall = x1 if s > 0 else x0
    u0, u1 = sorted((wall - s * 0.05, s * WALKWAY_END))
    y0, y1 = WALKWAY_Y
    z0, z1 = zf - 0.1, h - 0.3
    k.box("at_wall", u0, u1, y0, y1, z0, z1)
    for side, plane in (("s", -y0), ("n", y1)):
        k.face("st_white", side, plane, u0, u1, z0, z0 + 0.22, 0.09)
        n = max(1, round((u1 - u0) / 0.95))
        curtain(k, side, plane, u0 + 0.1, u1 - 0.1, zf + 0.22, z1 - 0.18, n, sky=z1 - 0.42, rooms="wdwow")
    k.box("at_roof", u0, u1, y0 - 0.08, y1 + 0.08, z1, z1 + 0.1)
    for a, b in ((y0 - 0.08, y0 + 0.14), (y1 - 0.14, y1 + 0.08)):
        k.box("st_white", u0, u1, a, b, z1 - 0.12, z1 + 0.16)
    if k.snow:
        k.box("roof_snow", u0, u1, y0 + 0.14, y1 - 0.14, z1, z1 + 0.18)
    if u1 - u0 > 3.0:                                  # 通路が長くなる向きは脚で支える
        cx = s * (E - 1.2)
        k.box("at_metal", cx - 0.18, cx + 0.18, (y0 + y1) / 2 - 0.18, (y0 + y1) / 2 + 0.18, 0, z0)


# ---------------------------------------------------------------- 貨物上屋（#2020）
CS_YF, CS_YB = -E + 4.0 * M, -E + 18.4 * M     # 駐機場の側の壁・道の側の壁（奥行き 14.4m）
CS_YC = (CS_YF + CS_YB) / 2
CS_EDGE = -E + 0.35 * M                        # 駐機場の側の庇の先
CS_EAVE, CS_RISE = 7.35 * M, 0.26              # 軒の高さ・屋根の勾配
CS_TOP = CS_EAVE + CS_RISE * (CS_YB - CS_YF) / 2   # 棟
CS_VENT_W, CS_VENT_Z = 0.50, CS_TOP + 0.30     # 越屋根の半幅・上端
CS_FLOOR = 1.1 * M                             # 荷受けの床の高さ
CS_BAYS = (-3.75, -1.25, 1.25, 3.75)           # 6.6m ごとの間。並べても同じ間隔で続く
CS_POSTS = (-5.0, -2.5, 0.0, 2.5, 5.0)
CS_CANOPIES = (("s", -CS_YF, 6.75 * M, CS_YF - CS_EDGE), ("n", CS_YB, 6.2 * M, 2.7 * M))      # 庇: 面・面の位置・上の面の高さ・出
CS_SUN = 0.84                                  # 日なたの影が、高さ 1 につき世界の +x・+y へずれる量（tan 50° / √2。core.py の sun）
SB.TONES.update({      # 生成りの壁・青いシャッター・青緑の屋根
    "cs_wall": ("#d5ccb6", 0.24), "cs_joint": ("#bfb59e", 0.22), "cs_pier": ("#e4ddca", 0.30), "cs_shut": ("#85aec6", 0.32), "cs_slat": ("#648ea9", 0.28),
    "cs_roof": ("#5d8086", 0.0), "cs_rib": ("#7da0a5", 0.0), "cs_groove": ("#4b6b71", 0.0), "cs_shade": ("#46646a", 0.0), "cs_shade_rib": ("#5b7b80", 0.0), "cs_shade_snow": ("#b2b4c6", 0.25),
    "cs_conc": ("#a3a39d", 0.20), "cs_conc_l": ("#bfbfb8", 0.22), "cs_rubber": ("#3a3f43", 0.14), "cs_yellow": ("#d2aa38", 0.32), "cs_line": ("#dcdedb", 0.30), "cs_beam": ("#737d85", 0.20),
})


def _cs_clip(a, b):
    return max(a, -E - PAD), min(b, E + PAD)


def _cs_siding(k, side, plane, u0, u1, z0, z1, step=0.625):
    """角波の外壁: 面と、縦の薄い筋"""
    k.face("cs_wall", side, plane, u0, u1, z0, z1, 0.0)
    u = -E + step * (int((u0 + E) / step) + 1)
    while u < u1 - 0.1:
        k.face("cs_joint", side, plane, u - 0.055, u + 0.055, z0, z1, 0.012)
        u += step


def _cs_shutter(k, u, gap=0.0, w=1.76, h=4.4 * M):
    """駐機場の側の大きなシャッター。間の柱は明るくして、1 枚ずつの戸に見せる。gap を渡すと、その高さまで開いている（中の灯りは夜に点く）"""
    k.face("cs_beam", "s", -CS_YF, u - w / 2 - 0.10, u + w / 2 + 0.10, 0, h + 0.14, 0.04)
    k.face("win", "s", -CS_YF, u - w / 2, u + w / 2, 0, h, 0.05)
    k.face("cs_shut", "s", -CS_YF, u - w / 2, u + w / 2, gap, h, 0.08)
    if gap:
        k.face("cs_yellow", "s", -CS_YF, u - w / 2, u + w / 2, gap, gap + 0.11, 0.10)
    z = gap + 0.36
    while z < h:
        k.face("cs_slat", "s", -CS_YF, u - w / 2, u + w / 2, z - 0.06, z + 0.06, 0.09)
        z += 0.36


def _cs_dock(k, u, opened=False):
    """トラックの荷受け口: 黒いゴムの囲い・床の高さから上の扉・黄色い当て"""
    z1 = CS_FLOOR + 2.7 * M
    k.face("cs_rubber", "n", CS_YB, u - 0.80, u + 0.80, CS_FLOOR - 0.05, z1 + 0.24, 0.24)
    k.face("win" if opened else "cs_shut", "n", CS_YB, u - 0.54, u + 0.54, CS_FLOOR, z1, 0.26)
    for i in () if opened else (1, 2):
        z = CS_FLOOR + (z1 - CS_FLOOR) * i / 3
        k.face("cs_slat", "n", CS_YB, u - 0.54, u + 0.54, z - 0.05, z + 0.05, 0.27)
    k.face("cs_conc_l", "n", CS_YB, u - 0.6, u + 0.6, CS_FLOOR - 0.12, CS_FLOOR + 0.02, 0.36)
    for s in (-1, 1):
        k.face("cs_yellow", "n", CS_YB, u + s * 0.62 - 0.1, u + s * 0.62 + 0.1, 0.08, CS_FLOOR - 0.12, 0.32)


def _cs_platform(k, u):
    """高い床の荷受け口: 張り出した床・段・シャッター"""
    y, z1 = CS_YB, CS_FLOOR + 2.7 * M
    k.box("cs_conc", u - 1.0, u + 0.72, y, y + 0.72, 0, CS_FLOOR - 0.06)
    k.box("cs_conc_l", u - 1.0, u + 0.72, y, y + 0.76, CS_FLOOR - 0.10, CS_FLOOR)
    k.box("cs_yellow", u - 1.0, u + 0.72, y + 0.72, y + 0.79, CS_FLOOR - 0.11, CS_FLOOR + 0.01)
    for i in range(3):
        k.box("cs_conc_l", u + 0.72 + 0.12 * i, u + 0.86 + 0.12 * i, y, y + 0.6, 0, CS_FLOOR * (3 - i) / 4)
    k.face("cs_beam", "n", y, u - 0.92, u + 0.66, CS_FLOOR, z1 + 0.12, 0.04)
    k.face("cs_shut", "n", y, u - 0.82, u + 0.56, CS_FLOOR, z1, 0.07)
    for i in (1, 2):
        z = CS_FLOOR + (z1 - CS_FLOOR) * i / 3
        k.face("cs_slat", "n", y, u - 0.82, u + 0.56, z - 0.05, z + 0.05, 0.08)


def _cs_canopy(k, side, plane, z1, d, th=0.17):
    """金物の庇: 白い縁・筋のある上面・片持ちの梁。軒の灯の線は付けない（向き 1 だけ、縁の下に 1px の点線で出る）"""
    u0, u1 = -E - PAD, E + PAD
    k.face("st_white", side, plane, u0, u1, z1 - th, z1 - 0.02, d)
    k.face("st_canopy_snow" if k.snow else "cs_roof", side, plane, u0, u1, z1 - 0.06, z1 + (0.05 if k.snow else 0), d - 0.13)
    for i in () if k.snow else range(17):
        a, b = _cs_clip(-E + 0.625 * i - 0.075, -E + 0.625 * i + 0.075)
        k.face("cs_rib", side, plane, a, b, z1 - 0.05, z1 + 0.02, d - 0.15)
    for x in CS_POSTS:
        a, b = _cs_clip(x - 0.09, x + 0.09)
        k.face("cs_beam", side, plane, a, b, z1 - th - 0.16, z1 - th, d - 0.3)


def _cs_end(k, side):
    """妻の面（同じ物が隣に並ぶと隠れる）: 腰・横長の高窓・通用口・雨どい・換気の羽板。u は奥行き"""
    out, u0 = E + PAD, CS_YB - 0.9
    _cs_siding(k, side, E, CS_YF, CS_YB, 0, CS_EAVE - 0.02)
    k.face("cs_conc", side, E, CS_YF, CS_YB, 0, CS_FLOOR * 0.7, PAD + 0.02)
    curtain(k, side, out, CS_YF + 0.7, CS_YC + 0.75, 1.25, 1.72, 4, rooms="dwod", w=0.13)
    k.face("st_white", side, out, u0 - 0.38, u0 + 0.38, 0, 1.02, 0.02)
    k.face("cs_beam", side, out, u0 - 0.28, u0 + 0.28, 0, 0.94, 0.04)
    k.face("st_white", side, out, u0 - 0.52, u0 + 0.52, 1.12, 1.20, 0.34)
    wall_lamps(k, side, out, (u0,), 1.44)
    for u in (CS_YF + 0.12, CS_YB - 0.12):
        k.face("st_white", side, out, u - 0.07, u + 0.07, 0, CS_EAVE - 0.02, 0.06)
    for i in (-1, 0, 1):
        k.face("cs_beam", side, out, CS_YC - 0.62, CS_YC + 0.62, CS_EAVE + 0.10 + 0.17 * i, CS_EAVE + 0.20 + 0.17 * i, 0.03)


def _cs_roof(k, flat):
    """ゆるい切妻と、棟の換気の越屋根。越屋根と手前の端の破風は flat（影を落とさない Kit）に足す: 日は並びに斜めに当たるので、
    落とすと影が升の境で切れる。越屋根の影は、日陰の側の屋根に同じ幅の暗い帯で描く（隣と続き、端でもまっすぐ終わる）"""
    x0, x1, o = -E - PAD, E + PAD, 0.16                      # o = 軒の出
    near = (E, E + 0.12) if near_end(k) == "e" else (-E - 0.12, -E)
    lee = 1 if k.layout in (0, 3) else -1                    # 世界の +x・+y を向く屋根の面（モデルの y の符号）
    for s, yw in ((-1, CS_YF), (1, CS_YB)):
        def plate(kit, role, a, b, dz, t, ya, yb=CS_YC):
            """軒の側 ya から棟の側 yb への板（法線の向きをそろえるため、奥の側は断面を逆に回す）"""
            za, zb = (CS_TOP - CS_RISE * abs(y - CS_YC) + dz for y in (ya, yb))
            q = [(ya, za - t), (yb, zb - t), (yb, zb), (ya, za)]
            kit.add(role, ex_x(q if s < 0 else q[::-1], a, b))
        ye = yw + s * o
        inner = ye - s * 0.10
        band = CS_YC + s * (CS_VENT_W + 0.72), CS_YC + s * (CS_VENT_W - 0.05)
        plate(k, "cs_roof", x0, x1, 0.10, 0.10, ye)
        if k.snow:
            plate(k, "roof_snow", x0, x1, 0.19, 0.09, inner)
            if s == lee:
                plate(flat, "cs_shade_snow", x0, x1, 0.225, 0.02, *band)
        elif s == lee:
            plate(flat, "cs_shade", x0, x1, 0.125, 0.02, *band)
        for i in range(17):
            x = -E + 0.625 * i
            a, b = _cs_clip(x - 0.085, x + 0.085)
            if k.snow:
                plate(k, "roof_snow_rib", a, b, 0.21, 0.09, inner)
                continue
            plate(k, "cs_rib", a, b, 0.145, 0.05, ye)
            if s == lee:
                plate(flat, "cs_shade_rib", a, b, 0.155, 0.02, *band)
            if i < 16:
                plate(k, "cs_groove", x + 0.235, x + 0.39, 0.108, 0.02, ye)
        ze = CS_EAVE - CS_RISE * o
        k.box("st_white", x0, x1, *sorted((ye, ye + s * 0.10)), ze - 0.06, ze + 0.13)      # 軒どい
        plate(flat, "st_white", *near, 0.17, 0.30, ye)                                    # 破風
    y0, y1, z = CS_YC - CS_VENT_W, CS_YC + CS_VENT_W, CS_VENT_Z
    flat.box("cs_beam", x0, x1, y0, y1, CS_TOP - 0.1, z)
    for i in range(9):
        a, b = _cs_clip(-E + 1.25 * i - 0.09, -E + 1.25 * i + 0.09)
        flat.box("st_white", a, b, y0 - 0.04, y1 + 0.04, CS_TOP - 0.1, z)
    flat.box("st_white", x0, x1, y0 - 0.16, y1 + 0.16, z, z + 0.10)
    flat.box("roof_snow" if k.snow else "cs_rib", x0, x1, y0 - 0.06, y1 + 0.06, z + 0.08, z + (0.20 if k.snow else 0.13))


def _cs_ghost(k, x0, x1, y0, y1, z0, z1):
    """隣の升の同じ棟の影を、地面にだけ落とす（k.ghosts）。_draw は上端を ZT にそろえるので、上端が z1 の箱と同じ影になるように、
    箱を ZT - z1 だけ持ち上げ、その分だけ日の来る方（世界の -x・-y）へずらす"""
    up = ZT - z1
    dx = dy = -CS_SUN * up
    for _ in range(k.layout):                                # Kit.turn の逆
        dx, dy = dy, -dx
    k.ghosts.append([(x + dx, y + dy, z0 + up) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])


def _cs_neighbour(k, cast):
    """日の来る方の隣に続く棟の影。地面の影は k.ghosts、庇と壁に掛かる影は cast（影だけを落とす Kit）が持つ。
    単独か列の端でも、隣があるときの影になる（並べたときに升の境で切れないことを優先する）"""
    s = -1 if k.layout in (0, 1) else 1                      # 日の来る端（世界の -x か -y）の、モデルの x の符号
    a, b = sorted((s * E, s * 3 * E))
    _cs_ghost(k, a, b, CS_YF, CS_YB, 0, CS_EAVE)
    _cs_ghost(k, a, b, CS_YC - CS_VENT_W, CS_YC + CS_VENT_W, 0, CS_VENT_Z)
    if k.layout == 3:                                        # 道の側の庇の影は升の辺の 1px 手前で終わる。辺に明るい線が残らないように、地面の影だけを延ばす
        y = CS_YB + CS_CANOPIES[1][3]
        _cs_ghost(k, -3 * E, 3 * E, y - 0.1, y + 0.5, CS_CANOPIES[1][2] - 0.17, CS_CANOPIES[1][2])
    for side, plane, z, d in CS_CANOPIES:
        y0, y1 = sorted((-plane, -plane - d) if side == "s" else (plane, plane + d))
        _cs_ghost(k, a, b, y0, y1, z - 0.17, z)
        if k.layout in (0, 2):                               # 日の来る端が奥: 隣の庇が、この升の壁に落とす影
            cast.box("st_white", *sorted((s * (E + PAD), s * (E + 3))), y0, y1, z - 0.17, z)
        elif side == ("s" if k.layout == 1 else "n"):        # 日の来る端が手前: 隣の壁が、日陰の側の庇に落とす影。妻の面に掛からない三角の板だけを立てる
            w = (CS_EAVE - z) / (CS_SUN * math.sqrt(2))
            y, t = -plane if side == "s" else plane, -1 if side == "s" else 1
            q = [(y + t * 0.02, z + 0.06), (y + t * w, z + 0.06), (y + t * 0.02, CS_EAVE)]
            cast.add("st_white", ex_x(q if t > 0 else q[::-1], *sorted((s * (E + PAD), s * (E + PAD + 0.05)))))


def build_cargo_shed(k):
    """空港の貨物上屋: ゆるい切妻の平屋。駐機場の側は大きなシャッターと深い庇、道の側はトラックの荷受け口。横に並べると 1 棟に続き、両端は妻の面で閉じる"""
    flat, cast = Kit(k.layout, k.snow), Kit(k.layout, k.snow)
    x0, x1 = -E - PAD, E + PAD
    k.add("cs_wall", ex_x([(CS_YF + 0.02, 0), (CS_YB - 0.02, 0), (CS_YB - 0.02, CS_EAVE), (CS_YC, CS_TOP), (CS_YF + 0.02, CS_EAVE)], x0, x1))
    for side, plane in (("s", -CS_YF), ("n", CS_YB)):
        _cs_siding(k, side, plane, x0, x1, 0, CS_EAVE - 0.05)
    k.face("cs_conc", "s", -CS_YF, x0, x1, 0, 0.22, 0.03)
    k.face("cs_conc", "n", CS_YB, x0, x1, 0, CS_FLOOR, 0.05)
    for side in "ew":
        _cs_end(k, side)
    _cs_roof(k, flat)
    for i, u in enumerate(CS_BAYS):
        _cs_shutter(k, u, gap=2.3 * M if i == 1 else 0.0)
        _cs_platform(k, u) if i == 3 else _cs_dock(k, u, opened=i == 1)
    for x in CS_POSTS:                                       # 柱型と、柱を守る黄色い杭と、柱の灯
        a, b = _cs_clip(x - 0.26, x + 0.26)
        k.face("cs_pier", "s", -CS_YF, a, b, 0.22, 4.4 * M + 0.14, 0.09)
        a, b = _cs_clip(x - 0.09, x + 0.09)
        k.box("cs_yellow", a, b, CS_YF - 0.44, CS_YF - 0.26, 0, 0.44)
        a, b = _cs_clip(x - 0.15, x + 0.15)
        k.face("lamp", "s", -CS_YF, a, b, 1.12, 1.30, 0.13)
        if not k.snow:                                       # トラックの止まる枠
            a, b = x - 0.075, x + 0.075                      # 升の辺の線も全幅で描く。升で切ると、列の端だけ半分の太さになる（#2033）
            k.box("cs_line", a, b, CS_YB + 1.1, E - 0.25, 0, 0.015)
    for c in CS_CANOPIES:
        _cs_canopy(k, *c)
    _cs_neighbour(k, cast)
    own = k.objects

    def objects():
        obs, no_cast, only = own(), flat.objects(), cast.objects()
        for ob in no_cast:
            ob.visible_shadow = False
        for ob in only:
            ob["shadow_only"], ob.visible_camera = True, False
        return obs + no_cast + only
    k.objects = objects


# 停留所の版（lounge_stop）の地面の影の濃さ。夏は 64〜71 にしない（本体が 1/4 の専用の計算で色を切り捨て、舗装の灰色が緑になる。#1934）
STOP_SHADOW_ALPHA, STOP_SHADOW_ALPHA_SNOW = 72, 48
BUILDERS = {
    "main": build_main, "annex": build_annex, "annex_solar": build_annex_solar, "deck": build_deck, "corner": build_corner, "corridor": build_corridor,
    "tower": build_tower, "tower_tall": build_tower_tall, "lounge": build_lounge, "lounge_stop": build_lounge,
    "cargo_shed": build_cargo_shed,
    "lounge_stop_right": lambda k: build_lounge(k, "right"), "lounge_stop_left": lambda k: build_lounge(k, "left"),   # _stop は舗装を持たない（下のエプロンの way を見せる）
}                                  # 大型空港の棟（concourse*）は airport_concourse.py と airport_diagonal.py が足す
DRAWERS = {}                       # _draw と違う描き方をする種類 → 関数（斜めの棟。airport_diagonal.py が足す）
# ---------------------------------------------------------------- 描く
def _model_xy(layout):
    """画素 → その地面の点の、モデルの (x, y)。駐機場の側が y の負"""
    yy, xx = np.mgrid[0:CELL, 0:CELL] + 0.5
    s, q = (xx - CELL / 2) / UX, (yy - (GROUND_CY + BUILDING_DROP)) / UY
    x, y = (s + q) / 2, (s - q) / 2
    for _ in range(layout):
        x, y = y, -x
    return x, y


def _ground(name, plates, solids, layout, snow, walk, corner=False, lit=95):
    """升の地面（歩道とエプロンの舗装。立体の影つき）の RGB と、影の画素。walk が真なら、道の側を歩道にする。
    lit は、日なたの明るさを読む百分位（升のほとんどが影になる棟は、95 だと影の明るさを読んで影が消える）"""
    for ob in solids:
        ob.visible_camera = False
    lum = load_rgba8(render_cell(name + "_plate")).astype(float)
    for ob in solids:
        ob.visible_camera = not ob.get("shadow_only")
    face, cy = A.colour_face(lambda _r, u, v: A.apron_colour(u, v)), ROAD_CY + BUILDING_DROP
    rgb = A._face_rgb(face, snow, cy)
    on, lum = lum[..., 3] > 128, lum[..., :3].mean(-1)
    dark = on & (lum < 0.80 * np.percentile(lum[on], lit))
    rgb[dark] = A._shade(rgb[dark])
    rgb = A._grained(rgb, face, snow, cy, cy)
    if walk:
        tiles = tile_paving.field((CELL, CELL), SRC, "snow" if snow else "brick", (0, 0))[0].astype(float)
        tiles[dark] *= (0.76, 0.79, 0.85) if snow else A.SHADOW_K
        x, y = _model_xy(layout)
        at = (np.maximum(x, y) if corner else y) > WALK_Y
        rgb[at] = tiles[at]
    return rgb, dark


def _crisp_mask(name, path):
    """特殊色の番号の絵を、縁をぼかさずに描き直す（ぼかすと、窓と軒の灯の境に別の特殊色の点が出る）"""
    sc = bpy.context.scene
    saved = sc.render.filter_size, sc.eevee.taa_render_samples
    sc.render.filter_size, sc.eevee.taa_render_samples = 0.01, 1
    crisp = render_cell(name + "_crisp")
    sc.render.filter_size, sc.eevee.taa_render_samples = saved
    if os.path.exists(crisp[:-4] + "_mask.png"):
        soft, mask = load_rgba8(path[:-4] + "_mask.png"), load_rgba8(crisp[:-4] + "_mask.png").copy()
        mask[soft[..., 3] < 150] = 0                       # 半分ほどしか覆わない縁の画素は、描いた色のままにする
        save_rgba(path[:-4] + "_mask.png", mask)


def close_upper(im):
    """大型空港の棟（#1768）: 升の奥の 2 辺の絵を、エプロンの絵と同じ行まで 1px 上へ延ばす。building_ground() は奥の辺がエプロンより 1px 低く、
    そのままだと隣のエプロンとの境に、この升の草が点線に出る。建物が辺に掛かる所も写す（そこも草が出る）。地方空港の建物には掛けない（絵を変えない）"""
    for x in range(128):
        row, col = 96 + (95 - x // 2 if x < 64 else 64 + (x - 64) // 2), CELL // 2 - 64 + x
        if not im[row, col, 3] and im[row + 1, col, 3] == 255:
            im[row, col] = im[row + 1, col]


def _draw(name, kind, layout, snow):
    """1 つの向き・季節の絵を描き、パスを返す（特殊色の番号の絵は render_cell が _mask.png に書く）"""
    clear_models()
    lounge = kind.startswith("lounge")
    stop = kind.startswith("lounge_stop")
    mirror = lounge and layout in (1, 2)
    k = Kit(layout, snow, mirror=mirror)
    BUILDERS[kind](k)
    solids = k.objects()
    if lounge:
        solids += L.fixed_bridge_objects(L.STAND_SIDES[layout], snow, lounge=(LOUNGE_Y0 + E) / (2 * E))
        if layout in (0, 1):                           # 駐機場の升の奥の辺に寄せたゲートの影
            solids += L._stand_objects(L.STAND_SIDES[layout], snow, 1 + L.DOOR_SHIFT[L.STAND_SIDES[layout]], ghost=True)
    w = E + 0.5                                        # 影を見る板。升より広くして、升の縁の画素まで影を拾う（色は _ground が塗る）
    plates = [mesh_object("airport_plate", [(-w, -w, A.PLANE_Z), (w, -w, A.PLANE_Z), (w, w, A.PLANE_Z), (-w, w, A.PLANE_Z)], [(0, 1, 2, 3)], make_material(A._PLATE_MAT))]
    ghosts = []
    for q in k.ghosts:
        base = [(*k.turn(v[0], v[1]), v[2]) for v in q]
        ghosts.append(mesh_object("airport_ghost", *_prism(base, [(x, y, ZT) for x, y, _ in base]), make_material(A._PLATE_MAT)))
    rgb, shadow = _ground(name, plates, solids + ghosts, layout, snow, kind not in AIR_BUILDING_APRON_KINDS, kind == "corner", 99.5 if ghosts else 95)
    for ob in plates:
        ob.visible_camera = False
    for ob in ghosts:                                  # 影は地面の絵だけに要る。棟の端の面と屋根は、単独で建つときの明るさで描く
        ob.hide_render = True
    path = render_cell(name)
    top = load_rgba8(path).copy()
    if not lounge:
        _crisp_mask(name, path)
        # 待合は、駐機場の絵と固定橋の色をそろえるため、段をそろえない（駐機場の絵もそろえていない）
        SB._level(top, np.zeros(top.shape[:2], bool))
    a = top[..., 3:] / 255.0
    ground = building_ground()
    im = np.dstack([np.rint(top[..., :3] * a + rgb * (1 - a)), np.full((CELL, CELL), 255)]).astype(np.uint8)
    out = top.copy()
    cut_alpha(out, ALPHA_KEEP if lounge else 128)
    if stop:                                           # 舗装は描かず、影だけを半透明で残す（下の way の舗装が暗く見える）
        cast = shadow & ground & (out[..., 3] == 0)
        out[cast] = (0, 0, 0, 255)                      # 濃さは airport_terminal_sheet が付ける
        im = out
    else:
        im = np.where(ground[..., None], im, out)
    mask = SB._read_mask(path)
    if kind.startswith("concourse") or kind == "tower_tall":
        close_upper(im)
    im[:, :CELL // 2 - 64 * SCALE] = 0                 # 升の幅の外は出さない
    im[:, CELL // 2 + 64 * SCALE:] = 0
    mask[im[..., 3] == 0] = 0
    save_rgba(path[:-4] + "_mask.png", mask)
    save_rgba(path, im)
    return path


def airport_terminal_sheet(sheet, kind):
    """空港の建物のシート（kind は BUILDERS のキー）"""
    set_anchor(GROUND_CY + BUILDING_DROP)
    base = os.path.basename(sheet)[:-4]
    layouts, seasons = asked(AIR_BUILDING_LAYOUTS)
    cells = {(int(snow), layout): DRAWERS.get(kind, _draw)(f"{base}_l{layout}_{'snow' if snow else 'summer'}", kind, layout, snow) for snow in seasons for layout in layouts}
    cells[AIR_BUILDING_ICON_CELL] = cells[AIR_BUILDING_CURSOR_CELL] = save_empty_cell(_s.WORK, base)
    make_sheet(cells, AIR_BUILDING_ROWS, AIR_BUILDING_LAYOUTS + 1, sheet)
    if kind.startswith("lounge_stop"):                       # シートは不透明の RGB なので、影（黒）の半透明を付けて書き直す（行 0 は夏・行 1 は雪）
        im = load_rgba8(sheet).copy()
        dark = (im[..., :3] == 0).all(-1)
        for snow, alpha in enumerate((STOP_SHADOW_ALPHA, STOP_SHADOW_ALPHA_SNOW)):
            row = slice(snow * CELL, (snow + 1) * CELL)
            im[row, :, 3][dark[row]] = alpha
        save_rgba(sheet, im)
