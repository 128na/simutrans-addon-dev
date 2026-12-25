"""高架の下に建てる小さい建物（AMI の ami_viaduct_*。名所の建物 type=cur。#1183）のシート。店 2 種・改札口・駐輪場を描く。

モデルは正面を -y（南）に置いて作り、layout ごとに Z で回す（0 = 正面が南、1 = 東、2 = 北、3 = 西。車庫と同じ）。
画面に見えるのは南と東の面なので、layout 1 は正面と西の側面、2 は背面と西の側面、3 は背面と東の側面が見える。
駐輪場は 2 つだけ（0 = 列が東西に並ぶ、1 = 南北に並ぶ）。
shop_a（BOXED の種類）は、外形を箱積みの 1 段（升の端から端まで・高さ 32px）に合わせ、斜めの 4〜7 も持つ（#1355。下の「箱積みの 1 段に合わせた外形」）。

描き方（精細化のラウンド 1 で選んだ組）: 床は歩道 ami_sidewalk_tile と同じれんが、部品は数を減らして大きく、
裏と脇は軒ごとに壁の材料を変え、夜は看板の帯・店の中の光と、足元へこぼれる光を出す。
昼に暗いガラス（win）は、夜に町の窓と同じ黄になる。

BOXED でない種類の高さは、高架の床の下面（地面から約 27px）に当たらない TOP_PX まで。高架の床は、タイルの手前の辺から 27px より上を隠すので、
正面は手前の辺に寄せ、屋根の雪は辺から 28px より上に見える所だけに載せる（_snow_inset。高架の下で白い線が出ない）。

シートの並び（tools/blender/sheet_rows.py の VIADUCT_*）: 列 = layout、行 0 = 夏・行 1 = 雪（奥の絵）、
行 2 = 夏・行 3 = 雪の、足元へこぼれる光（手前の絵。半透明）。
右端の列の行 0・1 はアイコン・カーソル（ここでは空けておく）。絵の位置とオフセットは車庫と同じ。
"""
import math
import os

import bpy
import numpy as np

from sheet_rows import BUILDING_OFFSET, VIADUCT_CURSOR_CELLS, VIADUCT_ICON_CELLS, VIADUCT_LAYOUTS, VIADUCT_LIGHT_ROW, VIADUCT_SNOW_ROW

from .cells import (GROUND_CY, _ground_mask, _read_mask, _save_mask, dither_alpha, load_rgba8, make_sheet, put_glow, render_cell,
                    save_empty_cell, save_rgba, spread_rows)
from .core import CELL, H, SCALE, TILE, TRANSPARENT, Vector, clear_models, material, merge, mesh_object, set_anchor
from .depot import BUILDING_DROP, _depot_box, _depot_render_layer, building_ground

PX = H / 16                    # 画面の 1px に当たる高さ
GROUND_PX_PER_UNIT = 32 / TILE  # 地面で辺から 1 単位奥へ入ると、画面で上がる px
TOP_PX = 26                    # 屋根・看板を含む高さの上限
DECK_HIDE_PX = 28              # 高架の床が隠し始める高さ（27px）に 1px の余裕
E = TILE / 2                   # タイルの辺
PAVE_Z = 0.04                  # 舗装の上面
X0, XM, X1 = -4.7, 0.0, 4.7    # 2 軒の左右の壁と境（両脇は隣の店との細い路地）
YB = 4.6                       # 背面の壁
CLAD = 0.05                    # 下見板・波板の筋の出。その上に付ける窓と扉は、枠が筋に埋もれないようこの分だけ外へ出す


# ---------------------------------------------------------------- 材質
def _lin(h):
    """#RRGGBB → Blender の色（リニア）"""
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


# 役 → (色, 自分で光る割合, 夜に光る特殊色)。光る割合は、日陰になる東の面の色が沈みすぎないように底上げする分
_LIFT = 0.16
MATS = {
    # 地面
    "asphalt": ("#77787a", 0.0, None), "line": ("#e4e4dc", 0.0, None), "tactile": ("#dcb93c", 0.1, None),
    # 屋根・設備
    "roof": ("#9b9b95", 0.0, None), "roof_b": ("#8e978f", 0.0, None), "roof_seam": ("#85867f", 0.0, None),
    "metal": ("#b9bdbf", _LIFT, None), "metal_d": ("#71777b", _LIFT, None), "silver": ("#d3d7d9", _LIFT, None),
    "dark": ("#33373b", _LIFT, None), "snow": ("#f3f7fc", 0.1, None),
    # 軒の帯・柱型・立ち上がり（高架の床の側面に近い灰）
    "conc": ("#a6a6a1", _LIFT, None), "conc_l": ("#b4b4ae", _LIFT, None), "conc_d": ("#85857f", _LIFT, None),
    # 夜に光る面
    "lamp": ("#e3e3ff", 0.6, "light_white"), "glow": ("#c1b1d1", 0.4, "window_lit1"), "dim": ("#4d4d4d", 0.2, "window_lit2"),
    "win": ("#57656f", 0.2, "window_dark"), "glass": ("#7f9bf1", 0.4, "window_light"), "red_lamp": ("#ff211d", 0.4, "light_red"),
    "green_lamp": ("#01dd01", 0.4, "light_green"), "yellow_lamp": ("#ffff53", 0.4, "light_yellow"),
    # 店の壁・看板・品物
    "cream": ("#dccfae", _LIFT, None), "cream_d": ("#b39c78", _LIFT, None), "white": ("#e2e2dc", _LIFT, None), "white_d": ("#b4b6b4", _LIFT, None),
    "wood": ("#8a5d3a", _LIFT, None), "wood_d": ("#583a27", _LIFT, None), "wood_l": ("#c69a66", _LIFT, None), "plaster": ("#d3c4a4", _LIFT, None),
    "sage": ("#a9b7a4", _LIFT, None), "sage_d": ("#7f8f7e", _LIFT, None), "tile_roof": ("#4c5560", _LIFT, None), "tile_roof_l": ("#6b7582", _LIFT, None),
    "green": ("#2f7d4d", _LIFT, None), "teal": ("#2a8b8c", _LIFT, None), "teal_d": ("#1d6468", _LIFT, None), "indigo": ("#33477f", _LIFT, None), "indigo_l": ("#c5cde0", _LIFT, None),
    "shutter": ("#bcc7ce", _LIFT, None), "shutter_d": ("#6d7b86", _LIFT, None), "rust": ("#a8714a", _LIFT, None), "faded": ("#c98f6b", _LIFT, None),
    "red": ("#c8402f", _LIFT, None), "orange": ("#ec9130", _LIFT, None), "yellow": ("#ecd04a", _LIFT, None), "leaf": ("#6fae3c", _LIFT, None),
    "blue": ("#3f73b5", _LIFT, None), "tyre": ("#43474b", 0.1, None),
}
# 舗装の色（日なたの画面の色）: 歩道 ami_sidewalk_tile の敷石・まぜ石・目地
PAVING = {"brick": "#938b7b", "brick_b": "#83807a", "brick_joint": "#746d61"}


def _paving_material(role):
    """日なたで PAVING の色ちょうど、日陰で約 0.85 倍になる材質（一部を自分で光らせる。係数は、描いた舗装の明るさから出した）"""
    c = _lin(PAVING[role])
    m = material(f"viaduct_{role}", tuple(v * 0.61 for v in c), rough=0.95)
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Emission Color"].default_value = (*c, 1)
    bsdf.inputs["Emission Strength"].default_value = 0.56
    return m


class Kit:
    """役ごとに形をためて、最後に 1 役 1 つの物にまとめる"""

    def __init__(self):
        self.parts = {}
        self.front_limit = None    # hide_front
        self.spills = []           # 夜に足元へこぼれる光（_spill_layer）
        self.move = None           # 足す頂点を移す関数（斜めの正面。_diag_front）
        self.spill_turn, self.spill_shift, self.spill_half = 0, 0.0, E   # 斜めの正面の、こぼれる光の向き・ずれ・間口の半分
        self.lift = 0.0            # 自分で光る割合に足す分（日の当たらない斜めの正面）
        self.tall = []             # tall_box で足した物（_check_height が除く）

    def spill(self, side, u0, u1, plane, reach=2.6, peak=9.0):
        """面 side（s・e・n）の間口 u0〜u1 から、plane（原点からの距離）より外の地面へこぼれる光。
        side が o のときは、(u0, u1) に立つ灯のまわりの丸い光（plane は使わない）"""
        self.spills.append((side, u0, u1, plane, reach, peak))

    def hide_front(self, layout, yf):
        """正面が画面の奥を向く layout では、この後に足す物のうち、正面の壁（y = yf）より前へ出る物（看板・庇・店先の物）を捨てる。
        建物に隠れきらず、角の外や床の向こうに切れ端がのぞいて、宙の点や三角に見えるため"""
        self.front_limit = None if "s" in _near(layout) else yf - 0.001

    def add(self, role, geo):
        if self.front_limit is not None and min(v[1] for v in geo[0]) < self.front_limit:
            return
        if self.move:
            geo = ([self.move(v) for v in geo[0]], geo[1])
        self.parts.setdefault(role, []).append(geo)

    def box(self, role, x0, x1, y0, y1, z0, z1):
        self.add(role, _depot_box(x0, x1, y0, y1, z0, z1))

    def tall_box(self, role, x0, x1, y0, y1, z0, z1, mid):
        """屋根より高い箱。高架の床に隠れる中央の線（y = mid）のそばで、床の上へ 3px までに限る"""
        if max(abs(y0 - mid), abs(y1 - mid)) > 0.6 or z1 / PX > BOX_PX + 3:
            raise ValueError(f"{role}: 屋上の物が高架の床の中央から外れるか、高すぎる")
        self.box(role, x0, x1, y0, y1, z0, z1)
        self.tall.append(self.parts[role][-1])

    def face(self, role, side, plane, u0, u1, z0, z1, out, back=0.02):
        """面 side（s・e・n・w）の壁（原点から plane の位置）に付く板。u は面に沿う座標（s・n は x、e・w は y）、out は壁から出す量"""
        a, b = plane - back, plane + out
        if side == "s":
            self.box(role, u0, u1, -b, -a, z0, z1)
        elif side == "n":
            self.box(role, u0, u1, a, b, z0, z1)
        elif side == "e":
            self.box(role, a, b, u0, u1, z0, z1)
        else:
            self.box(role, -b, -a, u0, u1, z0, z1)

    def slope(self, role, x0, x1, y0, z0, y1, z1, t):
        """x に沿って一様な傾いた板（手前の下の縁 (y0, z0) から奥の上の縁 (y1, z1)）。庇・下屋・陳列台"""
        v = [Vector(p) for x in (x0, x1) for p in ((x, y0, z0), (x, y1, z1), (x, y1, z1 - t), (x, y0, z0 - t))]
        self.add(role, (v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]))

    def cheek(self, role, x0, x1, pts):
        """庇の端をふさぐ三角の板。pts は (y, z) の 3 点"""
        v = [Vector((x, y, z)) for x in (x0, x1) for y, z in pts]
        self.add(role, (v, [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)]))

    def objects(self):
        out = []
        for role, geos in self.parts.items():
            if role in PAVING:
                mat = _paving_material(role)
            else:
                rgb, emit, special = MATS[role]
                name = f"viaduct_{role}"
                if self.lift and emit == _LIFT and not role.startswith("conc"):
                    name, emit = name + "_lift", emit + self.lift
                mat = material(name, _lin(rgb), rough=0.85, emit=emit, special=special)
            verts, faces = merge(geos)
            ob = mesh_object(f"viaduct_{role}", verts, faces, mat)
            ob["ground"] = role in PAVING or role in ("asphalt", "line", "tactile")
            out.append(ob)
        return out


# ---------------------------------------------------------------- 共通の部品
def _pavement(k, layout):
    """タイル全面のれんが。隣のマスと同じ並びで続く。モデルは layout ごとに回るので、並びは逆に回して敷き、どの向きでも歩道と同じ x の並びにする"""
    def brick(role, x0, x1, y0, y1, z):
        for _ in range(layout):    # 時計回りに 90 度
            x0, x1, y0, y1 = y0, y1, -x1, -x0
        k.box(role, x0, x1, y0, y1, 0, z)

    brick("brick_joint", -E, E, -E, E, PAVE_Z)
    w, d = TILE / 7, TILE / 14
    for r in range(14):
        for c in range(-1, 7):
            x0, x1 = -E + (c + (r % 2) / 2) * w, -E + (c + 1 + (r % 2) / 2) * w
            x0, x1 = max(x0, -E), min(x1, E)
            if x1 - x0 > 0.2:
                role = "brick_b" if (r * 5 + c * 3) % 17 == 0 else "brick"
                brick(role, x0, x1 - 0.13, -E + r * d, -E + (r + 1) * d - 0.13, PAVE_Z + 0.004)


def _snow_inset(z):
    """高さ z の屋根で、雪が高架の床に隠れるために要る、タイルの手前の辺からの距離"""
    return max(0.0, (DECK_HIDE_PX - z / PX) / GROUND_PX_PER_UNIT)


def _near(layout):
    """layout で画面の手前（南・東）に来る、モデルの面"""
    return {0: "se", 1: "sw", 2: "nw", 3: "ne"}[layout]


def _roof(k, x0, x1, y0, y1, top, snow, layout, role, wall, drop=0.22, t=0.2):
    """平らな屋根: 立ち上がり（上面の高さ top）と、drop だけ低い屋根の面。雪は手前の 2 辺から離して載せる"""
    z = top - drop
    k.box(role, x0, x1, y0, y1, z - 0.1, z)
    for a, b, c, d in ((x0, x1, y0, y0 + t), (x0, x1, y1 - t, y1), (x0, x0 + t, y0, y1), (x1 - t, x1, y0, y1)):
        k.box(wall, a, b, c, d, z - 0.1, top)
    if not snow:
        n = max(2, int(round((x1 - x0) / 1.5)))
        for i in range(1, n):  # 防水の継ぎ目
            x = x0 + (x1 - x0) * i / n
            k.box("roof_seam", x - 0.05, x + 0.05, y0 + t, y1 - t, z, z + 0.004)
        return
    ins, near = _snow_inset(z + 0.1), _near(layout)
    sx0 = max(x0 + t, -E + ins) if "w" in near else x0 + t
    sx1 = min(x1 - t, E - ins) if "e" in near else x1 - t
    sy0 = max(y0 + t, -E + ins) if "s" in near else y0 + t
    sy1 = min(y1 - t, E - ins) if "n" in near else y1 - t
    k.box("snow", sx0, sx1, sy0, sy1, z, z + 0.1)


def _roof_box(k, role, x, z0, z1, snow, sx, sy):
    """屋上の箱。高架の床の両側の縁からのぞかないよう、y は屋根の中央（0）に置く。
    雪は上面より一回り小さく載せて、箱の縁を残す（全面に載せると屋根の雪に溶けて、影だけが残って見えた）"""
    k.box(role, x - sx / 2, x + sx / 2, -sy / 2, sy / 2, z0, z1)
    if snow:
        k.box("snow", x - sx / 2 + 0.16, x + sx / 2 - 0.16, -sy / 2 + 0.16, sy / 2 - 0.16, z1, z1 + 0.04)


def _roof_unit(k, x, z, snow, sx=1.1, sy=0.8, h=0.42):
    """屋上の室外機（上面にファン）。雪の屋根では明るい胴が溶けるので、暗い金属の色にする"""
    _roof_box(k, "metal_d" if snow else "metal", x, z, z + h, snow, sx, sy)
    if not snow:
        k.box("metal_d", x - sx * 0.3, x + sx * 0.3, -sy * 0.3, sy * 0.3, z + h, z + h + 0.01)


def _door(k, side, plane, u, role, frame, w=0.95, h=1.85):
    """勝手口: 枠・扉・小窓"""
    k.face(frame, side, plane, u - w / 2 - 0.12, u + w / 2 + 0.12, PAVE_Z, h + 0.13, 0.03)
    k.face(role, side, plane, u - w / 2, u + w / 2, PAVE_Z, h, 0.05)
    k.face("win", side, plane, u - 0.24, u + 0.24, h - 0.75, h - 0.28, 0.07)


def _window(k, side, plane, u, z0, z1, w, frame, pane="win", bars=1):
    """枠つきの窓"""
    k.face(frame, side, plane, u - w / 2 - 0.14, u + w / 2 + 0.14, z0 - 0.13, z1 + 0.13, 0.03)
    k.face(pane, side, plane, u - w / 2, u + w / 2, z0, z1, 0.05)
    for i in range(1, bars + 1):
        c = u - w / 2 + w * i / (bars + 1)
        k.face(frame, side, plane, c - 0.07, c + 0.07, z0, z1, 0.07)


def _stripes(k, role, side, plane, u0, u1, z0, z1, step, w):
    """壁の縦の筋（波板・板張り）"""
    n = int(round((u1 - u0) / step))
    for i in range(n):
        u = u0 + (i + 0.5) * (u1 - u0) / n
        k.face(role, side, plane, u - w / 2, u + w / 2, z0, z1, CLAD)


def _boards(k, role, side, plane, u0, u1, z0, z1, step=0.52, w=0.14, out=CLAD):
    """壁の横の筋（れんが・下見板）"""
    z = z0 + step / 2
    while z < z1:
        k.face(role, side, plane, u0, u1, z - w / 2, z + w / 2, out)
        z += step


def _shell(k, wall, x0, x1, yf, top, opening, depth, back=None, back_depth=0.0):
    """店 1 軒の躯体。opening = (x0, x1, z) の口を正面に開け、depth だけ奥に店の中の壁を置く。back・back_depth は背面の口（同じ形）"""
    z = top - 0.35  # 屋根の面（_roof）より下で止める
    k.box(wall, x0, x1, yf + depth, YB - back_depth, 0, z)
    for hole, y0, y1 in ((opening, yf, yf + depth), (back, YB - back_depth, YB)):
        if hole:
            a, b, h = hole
            k.box(wall, x0, a, y0, y1, 0, z)
            k.box(wall, b, x1, y0, y1, 0, z)
            k.box(wall, a, b, y0, y1, h, z)


# ---------------------------------------------------------------- 箱積みの 1 段に合わせた外形（#1355。BOXED の種類）
# 外形は、地面の菱形を画面で BOX_PX 上へ伸ばした六角形（hakozumi.md の 2.2）。壁の上（CORNICE_Z から上）はコンクリートの帯で、
# どの向き・どのマスでも同じ高さ・同じ色にして、隣のマス・高架の床の側面と線をつなげる。看板は床の側面（上の 5px）に隠れない CORNICE_Z より下に置く。
# layout 4〜7 は斜め: タイルの半分の三角（隣の升の三角とつながって、幅がタイルの半分の帯になる）。正面は長い辺で、
# 4 = 画面の下（南東）、5 = 右（北東）、6 = 上、7 = 左を向く（4 を 90 度ずつ回す）。5〜7 の正面は画面に見えないので作らない。
BOX_PX = 32
BOX_TOP = BOX_PX * PX
CORNICE_Z = 3.42
ROOF_Z = BOX_TOP - 0.25        # 屋根の面（まわりの立ち上がりより 2px 低い）
BOX_WALL = E - 0.28            # 壁の面。柱型と軒の帯だけが升の辺まで出る
BOX_DROP = 1.5 * SCALE         # 描画の菱形を、本体の地面の菱形（building_ground）に合わせて下げる画素
DIAG_HALF = E * math.sqrt(2)   # 斜めの正面（長い辺）の長さの半分 = 三角の奥行き
# 高架の床の角（在来線の単線）に、手前の升の屋根の奥の角が重なる列。{升の x: 残す最初の行}。隣の列はなだらかに戻す（単独で建てたときに切れ込みに見えない）
BOX_NOTCH = {False: {**{x: 60 for x in range(10, 14)}, 14: 59, 15: 58, 16: 57,
                     104: 54, 105: 54, 106: 55, 107: 55, 108: 57, 109: 57, 110: 58, 111: 58, 112: 60, **{x: 61 for x in range(113, 119)}},
             True: {(x if left else 127 - x): y for left in (True, False)
                    for x, y in (*((x, 61) for x in range(6, 15)), (15, 60), (16, 60), (17, 59), (18, 58), (19, 57), (20, 55))}}

def _is_diag(layout):
    return layout >= 4


def _diag_front(p):
    """南向きに作った正面（y = -E の面）を、斜めの升の長い辺へ移す"""
    c = math.sqrt(0.5)
    x, y = p[0], p[1] + E
    return Vector(((x - y) * c, (x + y) * c, p[2]))


def _box_outline(layout):
    """外形の画素（bool）。奥の辺の上の 1 行は、奥の升の高架の床に線で重なるので空ける"""
    ground = building_ground()
    yy, xx = np.mgrid[0:CELL, 0:CELL]
    dx, dy = BUILDING_OFFSET
    if _is_diag(layout):
        if layout == 4:   # 長い辺は升の幅いっぱい（左右の角は、菱形だけだと 2 列ずつ欠けて、隣の升の正面との間があく）
            ground = ground | ((yy + dy >= 95 * SCALE) & (yy + dy < 96 * SCALE) & (xx + dx >= 0) & (xx + dx < 128 * SCALE))
        ground = ground & (yy + dy < 96 * SCALE, xx + dx < 64 * SCALE, yy + dy >= 96 * SCALE, xx + dx >= 64 * SCALE)[layout - 4]
    out = spread_rows(ground, up=BOX_PX * SCALE)
    out[1:] &= out[:-1].copy()
    if layout <= 4:
        for x, y in BOX_NOTCH[_is_diag(layout)].items():
            out[:y * SCALE - dy, x * SCALE - dx:(x + 1) * SCALE - dx] = False
    return out


def _fit_outline(path, layout):
    """描いた絵を外形ちょうどにする: 外は捨て、輪郭の抜けた画素は隣の色で埋める（特殊色のマスクも同じ画素を写す）。
    地面に接する縁で埋めた画素を返す（_spill_layer が舗装として扱う）"""
    im, mask, want = load_rgba8(path).copy(), _read_mask(path), _box_outline(layout)
    im[~want] = 0
    mask[~want] = 0
    filled = want & (im[..., 3] == 0)
    for _ in range(6 * SCALE):
        for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):     # 上・下・左・右の画素から
            todo = want & (im[..., 3] == 0)
            src, msrc = np.roll(im, step, axis), np.roll(mask, step, axis)
            todo &= src[..., 3] > 0
            im[todo], mask[todo] = src[todo], msrc[todo]
    if (want & (im[..., 3] == 0)).any():
        raise ValueError(f"{path}: 外形の中に埋まらない画素が残った")
    save_rgba(path, im)
    _save_mask(path, mask, im)
    return filled & ~np.roll(want, -2 * SCALE, 0)


def _prism(k, role, pts, z0, z1):
    """多角形（上から見て反時計回り）の柱"""
    n = len(pts)
    v = [Vector((x, y, z)) for z in (z0, z1) for x, y in pts]
    k.add(role, (v, [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]))


def _triangle(leg, front):
    """斜めの升の三角を、2 つの短い辺から leg、長い辺から front だけ縮めた形"""
    a, d = E - leg, front * math.sqrt(2)
    return [(-a, d - a), (a - d, a), (-a, a)]


def _pilaster(k, side, u, w=0.34):
    k.face("conc", side, E, u - w / 2, u + w / 2, PAVE_Z, CORNICE_Z, 0.0, back=0.34)


def _corner(k, x, y, role="conc"):
    """升の角の柱。x・y は角の側（-1・1）"""
    w = 0.34
    k.box(role, *sorted((x * E, x * (E - w))), *sorted((y * E, y * (E - w))), PAVE_Z, CORNICE_Z)


def _pier(k, role, x0, x1, yb):
    """正面の口の脇の柱と、奥の壁までの仕切り。升の角では、仕切りを側面の壁より外へ出さない"""
    k.box(role, x0, x1, -4.99, -4.68, PAVE_Z, 2.7)
    lim = E * 2 if k.move else BOX_WALL - 0.03
    k.box(role, max(x0, -lim), min(x1, lim), -4.68, yb + 0.1, PAVE_Z, 2.7)


def _outdoor_unit(k, side, u, z=0.1, w=1.15, h=0.86):
    """壁ぎわの室外機: 明るい胴と、暗いファン"""
    p = BOX_WALL
    k.face("metal", side, p, u - w / 2, u + w / 2, z, z + h, 0.25)
    k.face("dark", side, p, u - w * 0.36, u + w * 0.14, z + 0.16, z + h - 0.16, 0.265)
    k.face("metal_d", side, p, u + w * 0.24, u + w * 0.4, z + 0.16, z + h - 0.16, 0.265)


def _pipe(k, side, u, z0=PAVE_Z, z1=CORNICE_Z, role="metal"):
    k.face(role, side, BOX_WALL, u - 0.07, u + 0.07, z0, z1, 0.2)


def _wall_wood(k, side, u0, u1):
    """青果店の裏: 下見板の壁（端は角の柱の中で止める）"""
    u0, u1 = max(u0, 0.1 - E), min(u1, E - 0.1)
    k.face("wood", side, BOX_WALL, u0, u1, PAVE_Z, CORNICE_Z, 0.0)
    _boards(k, "wood_d", side, BOX_WALL, u0, u1, 0.1, CORNICE_Z - 0.1)
    k.face("conc_d", side, BOX_WALL, u0, u1, PAVE_Z, 0.3, 0.07)


def _wall_metal(k, side, u0, u1):
    """ガラス張りの店の裏: 波板の壁（端は角の柱の中で止める）"""
    u0, u1 = max(u0, 0.1 - E), min(u1, E - 0.1)
    k.face("shutter", side, BOX_WALL, u0, u1, PAVE_Z, CORNICE_Z, 0.0)
    _stripes(k, "shutter_d", side, BOX_WALL, u0, u1, 0.1, CORNICE_Z, 0.52, 0.17)
    k.face("white_d", side, BOX_WALL, u0, u1, PAVE_Z, 0.34, 0.07)


def _back_wall(k):
    """背面（北）: 左右の半分で壁の材料が変わる。窓・勝手口・室外機・配管"""
    p = BOX_WALL
    _wall_wood(k, "n", -E, 0)
    _window(k, "n", p + CLAD, -1.45, 1.75, 2.6, 1.5, "cream", bars=1)
    _outdoor_unit(k, "n", -3.5)
    _pipe(k, "n", -4.4)
    k.face("metal_d", "n", p, -3.75, -3.05, 2.3, 2.8, 0.2)             # 換気の覆い
    _wall_metal(k, "n", 0, E)
    _window(k, "n", p + CLAD, 1.35, 1.9, 2.6, 1.3, "white", bars=1)
    _door(k, "n", p + CLAD, 3.55, "teal_d", "white", h=2.0)
    k.face("lamp", "n", p, 3.2, 3.9, 2.3, 2.46, 0.24)                  # 勝手口の灯
    _pipe(k, "n", 2.45, role="metal_d")
    _pilaster(k, "n", 0)


def _west_wall(k):
    """青果店の側面（西）: 手前は塗り壁と勝手口、奥は下見板"""
    p = BOX_WALL
    k.face("cream", "w", p, -E, -0.4, PAVE_Z, CORNICE_Z, 0.0)
    k.face("cream_d", "w", p, -E, -0.4, PAVE_Z, 0.5, 0.02)
    _door(k, "w", p, -2.1, "green", "wood_d", h=2.0)
    k.face("green", "w", p, -2.8, -1.4, 2.3, 2.46, 0.26)               # 勝手口の庇
    k.face("orange", "w", p, -4.2, -3.3, 1.35, 2.25, 0.06)             # 貼り紙
    k.face("cream", "w", p, -4.05, -3.45, 1.7, 1.9, 0.08)
    _wall_wood(k, "w", -0.4, E)
    _window(k, "w", p + CLAD, 1.2, 1.75, 2.6, 1.5, "cream", bars=1)
    _outdoor_unit(k, "w", 3.3)
    _pipe(k, "w", 4.3)
    k.face("metal", "w", p, 3.3, 3.42, 0.9, 2.3, 0.12)
    _pilaster(k, "w", -0.3)


def _east_wall(k):
    """ガラス張りの店の側面（東）: 正面から回り込む看板とガラス、奥は波板"""
    p, y0, y1 = BOX_WALL, -E + 0.34, -1.2
    k.face("dark", "e", p, y0, y1, PAVE_Z, 2.6, 0.0)
    k.face("white", "e", p, y0, y1, PAVE_Z, 0.34, 0.1)
    k.face("lamp", "e", p, y0 + 0.1, y1 - 0.12, 0.42, 2.0, 0.03)
    k.face("win", "e", p, y0 + 0.1, y1 - 0.12, 2.0, 2.5, 0.03)
    for i, role in enumerate(("teal", "yellow", "red")):               # 窓ぎわの棚
        k.face(role, "e", p, y0 + 0.25 + i * 1.05, y0 + 1.0 + i * 1.05, 0.42, 0.95, 0.05)
    k.face("dark", "e", p, (y0 + y1) / 2 - 0.07, (y0 + y1) / 2 + 0.07, 0.34, 2.6, 0.08)
    k.face("teal", "e", p, -E, y1, 2.66, CORNICE_Z, 0.25)
    k.face("lamp", "e", p, -E, y1, 2.56, 2.7, 0.27)
    k.face("lamp", "e", p, y0 + 0.5, y1 - 0.5, 2.9, 3.18, 0.27)
    _wall_metal(k, "e", y1, E)
    _window(k, "e", p + CLAD, 0.6, 1.9, 2.6, 1.4, "white", bars=1)
    _outdoor_unit(k, "e", 2.6)
    _pipe(k, "e", 3.8, role="metal_d")
    k.face("white_d", "e", p, 3.95, 4.45, 1.1, 1.8, 0.14)              # 計器の箱
    _pilaster(k, "e", y1)
    k.spill("e", y0, y1, p, 2.4)


def _front_awning(k, x0, x1):
    """青果店の正面（y = -E の面。間口 x0〜x1）: 升の辺にそろえた看板の下に縞の日よけ、その奥の 1 段入った所に陳列台と棚"""
    yw, a, b = -3.8, x0 + 0.36, x1 - 0.2
    k.box("cream_d", a, b, yw, yw + 0.1, 0, 2.7)
    goods = ("yellow", "red", "leaf", "orange")
    n = max(3, int((b - a) / 1.15))
    w = (b - a) / n
    for i in range(n):                                                   # 奥の棚
        k.box(goods[(i + 1) % 4], a + i * w + 0.12, a + (i + 1) * w - 0.12, yw - 0.18, yw, 1.02, 1.36)
    k.box("wood_l", a, b, yw - 0.22, yw, 0.93, 1.02)
    n = int(round((b - a) / 1.12))
    w = (b - a) / n
    k.box("wood_d", a, b, -4.66, -3.95, PAVE_Z, 0.42)                    # 店先の陳列台
    for i in range(n):
        x = a + i * w
        k.slope("wood_l", x, x + w, -4.7, 0.5, -3.95, 0.86, 0.12)
        k.slope(goods[(i * 3 + 1) % 4], x + 0.1, x + w - 0.1, -4.66, 0.64, -4.0, 1.04, 0.14)
    zl = 1.36 if k.move else 1.16
    k.box("lamp", a, b, -4.5, -4.4, zl, zl + 0.12)                          # 日よけの下の明かり
    n = int(round((x1 - x0) / 1.6)) * 2 + 1
    w = (x1 - x0 - 0.1) / n
    for i in range(n):                                                   # 縞の日よけと、前の垂れ
        role, x = "green" if i % 2 == 0 else "white", x0 + 0.05 + i * w
        k.slope(role, x, x + w, -4.98, 2.0, -4.35, 2.8, 0.06)
        k.box(role, x, x + w, -4.98, -4.92, 2.0 - (0.27 if i % 2 == 0 else 0.2), 1.99)
    k.box("green", x0, x1, -4.99, -4.6, 2.66, CORNICE_Z)                 # 看板: 緑の板に、丸と光る帯
    k.box("orange", x0 + 0.45, x0 + 1.05, -5.0, -4.9, 2.8, 3.28)
    k.box("lamp", x0 + 1.45, x1 - 0.7, -5.0, -4.9, 2.88, 3.18)
    _pier(k, "cream", x0, a, yw)
    _pier(k, "cream", b, x1, yw)
    k.spill("s", a, b, 4.66)


def _front_glass(k, x0, x1):
    """ガラス張りの店の正面: 看板の帯の下に、明るい店の中と自動ドア"""
    yg, yb, zg = -4.62, -3.75, 2.56
    a, b = x0 + 0.24, x1 - 0.36
    xd = b - 1.75                                                        # 自動ドアの左の柱
    k.box("white", a, b, yg, yb, PAVE_Z, 0.12)
    k.box("lamp", a, b, yb, yb + 0.05, 0.1, 2.7)
    for x in (a, b - 0.04):
        k.box("glow", x, x + 0.04, yg + 0.06, yb, 0.12, zg)
    k.box("wood", a + 0.1, xd, yb - 0.36, yb, 0.12, 0.34)
    roles, w = ("red", "yellow", "blue", "leaf"), 0.8
    for i in range(int((xd - a - 0.1) / w)):
        k.box(roles[i % 4], a + 0.1 + i * w, a + 0.06 + (i + 1) * w, yb - 0.34, yb, 0.34, 0.78 + 0.14 * (i % 2))
    t = 0.08
    n = max(2, int(round((xd - a) / 1.35)))
    for x in [a + (xd - a) * i / n for i in range(n + 1)] + [b]:
        k.box("dark", x - t, x + t, yg - 0.02, yg + 0.06, PAVE_Z, zg)
    k.box("dark", a, xd, yg - 0.02, yg + 0.05, PAVE_Z, 0.22)
    k.box("win", a + t, b - t, yg, yg + 0.04, 1.86, zg)
    k.box("dark", xd, b, yg - 0.02, yg + 0.05, 1.7, 1.88)
    k.box("metal_d", xd, b, -4.98, yg, PAVE_Z, PAVE_Z + 0.03)             # 入口の敷物
    k.box("teal", x0, x1, -4.99, -4.6, 2.66, CORNICE_Z)                  # 看板
    k.box("lamp", x0 + 0.1, x1, -5.0, -4.7, 2.56, 2.7)
    k.box("yellow", x0 + 0.45, x0 + 0.85, -5.0, -4.9, 2.84, 3.26)
    k.box("lamp", x0 + 1.15, x1 - 0.6, -5.0, -4.9, 2.9, 3.2)
    _pier(k, "white", x0, a, yb)
    _pier(k, "white", b, x1, yb)
    k.box("wood_d", a + 0.05, a + 0.45, -4.95, -4.68, PAVE_Z, 0.32)       # 鉢植え
    k.box("green", a, a + 0.5, -4.97, -4.68, 0.32, 0.8)
    k.spill("s", a, b, -yg, 3.0)


def _front_bay(k, x0, x1):
    """斜めの正面の、2 軒の間のくぼみ: 飲み物の自動販売機と、上に小さい看板"""
    m = (x0 + x1) / 2
    k.box("cream_d", x0, x1, -4.3, -3.7, PAVE_Z, 2.7)
    k.box("conc_d", x0, x1, -4.99, -4.6, 2.5, CORNICE_Z)
    k.box("white", x0 + 0.12, x1 - 0.12, -5.0, -4.9, 2.74, 3.24)
    k.box("red", m - 0.22, m + 0.22, -5.0, -4.88, 2.8, 3.18)
    k.box("white", m - 0.5, m + 0.5, -4.85, -4.3, PAVE_Z, 1.75)
    k.box("lamp", m - 0.38, m + 0.38, -4.88, -4.8, 0.92, 1.62)
    k.box("red", m - 0.51, m + 0.51, -4.87, -4.3, 0.46, 0.8)
    k.box("dark", m - 0.32, m + 0.32, -4.89, -4.8, 0.22, 0.42)
    k.spill("s", x0 + 0.1, x1 - 0.1, 4.85, 2.2)


def _box_roof(k, layout, snow):
    """軒の帯と屋根。立ち上がりの上面が外形の上の面。屋上の室外機は高架の床の真下（床と平行な中央の線）にだけ置く（そこだけ BOX_TOP を超えてよい）"""
    z, top = ROOF_Z, BOX_TOP
    diag = _is_diag(layout)
    line = z + 0.01
    if diag:
        _prism(k, "conc", _triangle(0, 0), CORNICE_Z, z - 0.1)
        _prism(k, "roof", _triangle(0.1, 0.1), z - 0.1, z)
        for a in ((-E, -E + 0.3, -E, E), (-E, E, E - 0.3, E)):
            k.box("conc_l", *a, z - 0.1, top)
        k.move = _diag_front
        k.box("conc_l", -DIAG_HALF, DIAG_HALF, -E, -E + 0.34, z - 0.1, top)
        depth, half = DIAG_HALF, DIAG_HALF
    else:
        k.box("conc", -E, E, -E, E, CORNICE_Z, z - 0.1)
        k.box("roof", -E + 0.1, 0, -E + 0.1, E - 0.1, z - 0.1, z)
        k.box("roof_b", 0, E - 0.1, -E + 0.1, E - 0.1, z - 0.1, z)
        for a in ((-E, E, -E, -E + 0.34), (-E, E, E - 0.34, E), (-E, -E + 0.3, -E, E), (E - 0.3, E, -E, E), (-0.12, 0.12, -E, E)):
            k.box("conc_l", *a, z - 0.1, top)
        depth, half = TILE, E

    def limit(x):   # x の列で、屋根の面が終わる奥行き
        return -E + (depth - abs(x) - 0.3 if diag else depth - 0.36)

    if snow:
        if diag:
            k.move = None
            _prism(k, "snow", _triangle(0.24, 0.42), z, z + 0.12)
            k.move = _diag_front
        else:
            for a, b in ((-E + 0.26, -0.18), (0.18, E - 0.26)):
                k.box("snow", a, b, -E + 0.44, E - 0.42, z, z + 0.12)
    else:
        n = int(half / 1.25)
        for i in range(-n, n + 1):                                       # 防水の継ぎ目
            x = i * 1.25
            if 0.1 < abs(x) < half - 0.4 and limit(x) > -E + 0.6:
                k.box("roof_seam", x - 0.05, x + 0.05, -E + 0.34, limit(x), z, line)
    # 低い物（立ち上がりより低いので、どこに置いてもよい）: 点検口・換気の筒・配管
    low = ((-2.6, 1.3), (2.5, 1.2), (-4.4, 1.0)) if diag else ((-3.6, 1.6), (3.4, 1.9), (-1.6, 8.0), (2.2, 8.2), (4.0, 7.6))
    for i, (x, d) in enumerate(low):
        s, y = (0.62, 0.42, 0.34)[i % 3], -E + d
        k.box("metal_d", x - s / 2 - 0.08, x + s / 2 + 0.08, y - s / 2 - 0.08, y + s / 2 + 0.08, z, z + 0.14)
        k.box("snow" if snow else "metal", x - s / 2, x + s / 2, y - s / 2, y + s / 2, z, z + 0.22)
    mid = -E + depth / 2
    if not snow and not diag:
        k.box("metal_d", -E + 0.5, -0.5, mid + 1.9, mid + 2.02, z, z + 0.1)
        k.box("metal_d", 0.5, E - 0.5, mid + 1.9, mid + 2.02, z, z + 0.1)
    for x in ((-1.5, 0.2) if diag else (-3.3, -1.7, 2.6)):               # 室外機
        k.tall_box("metal_d" if snow else "metal", x - 0.55, x + 0.55, mid - 0.4, mid + 0.4, z, z + 0.45, mid)
        if snow:
            k.tall_box("snow", x - 0.4, x + 0.4, mid - 0.26, mid + 0.26, z + 0.45, z + 0.5, mid)
        else:
            k.tall_box("metal_d", x - 0.33, x + 0.33, mid - 0.24, mid + 0.24, z + 0.45, z + 0.46, mid)
    k.move = None


def build_shop_a(k, snow, layout):
    """青果店とガラス張りの店（箱の外形）"""
    _pavement(k, layout % 4)
    _box_roof(k, layout, snow)
    if _is_diag(layout):
        _prism(k, "conc_d", _triangle(E - BOX_WALL + 0.02, 1.36 if layout == 4 else 0.02), 0, CORNICE_Z)
        if layout == 4:
            k.move, k.spill_turn, k.spill_shift, k.spill_half = _diag_front, 45, E, DIAG_HALF
            k.lift = 0.2
            _front_awning(k, -DIAG_HALF, -0.75)
            _front_bay(k, -0.75, 0.75)
            _front_glass(k, 0.75, DIAG_HALF)
            for x in (-DIAG_HALF, DIAG_HALF - 0.36):                      # 両端は上まで軒の帯と同じ灰（隣の升の床の側面に数画素かかる）
                k.box("conc", x, x + 0.36, -5.01, -4.6, 2.54, BOX_TOP)
            k.move = None
        else:
            _back_wall(k)
            _west_wall(k)
            _corner(k, -1, 1)
            _corner(k, -1, -1)
            _corner(k, 1, 1)
        return
    w = BOX_WALL - 0.02
    k.box("conc_d", -w, w, -3.7, w, 0, CORNICE_Z)
    near = _near(layout)
    if "s" in near:
        _front_awning(k, -E, 0)
        _front_glass(k, 0, E)
    if "n" in near:
        _back_wall(k)
    if "w" in near:
        _west_wall(k)
    if "e" in near:
        _east_wall(k)
    for x in (-1, 1):
        if "n" in near or ("e" if x > 0 else "w") in near:
            _corner(k, x, 1)
        if "s" not in near:
            _corner(k, x, -1, "white" if x > 0 else "cream")


# ---------------------------------------------------------------- 店 B: のれんの食べ物屋とシャッターの店
def _shop_noren(k, snow, layout):
    top, yf = 2.9, -4.35
    da, db = -2.75, -0.45      # のれんの口
    k.hide_front(layout, yf)
    _shell(k, "plaster", X0, XM, yf, top, (da, db, 1.95), 0.7)
    _roof(k, X0, XM, yf, YB, top, snow, layout, "roof", "wood_d")
    k.face("glow", "s", -(yf + 0.7), da, db, 0, 1.95, 0.03)
    k.box("wood_l", da, db, yf, yf + 0.7, PAVE_Z, 0.07)
    # 木の柱と腰板
    for x in (X0 + 0.1, da - 0.1, db + 0.1, XM - 0.12):
        k.face("wood_d", "s", -yf, x - 0.1, x + 0.1, PAVE_Z, 2.3, 0.08)
    # 太い格子の窓
    k.face("wood", "s", -yf, X0 + 0.2, da - 0.2, PAVE_Z, 0.75, 0.05)
    k.face("glow", "s", -yf, X0 + 0.25, da - 0.25, 0.85, 1.85, 0.04)
    for i in range(3):
        x = X0 + 0.45 + i * 0.52
        k.face("wood_d", "s", -yf, x - 0.1, x + 0.1, 0.75, 1.95, 0.08)
    # のれん: 3 枚の布に、淡い印。上は竿
    w = (db - da) / 3
    for i in range(3):
        x = da + i * w
        k.box("indigo", x + 0.06, x + w - 0.06, yf - 0.16, yf - 0.1, 0.92, 1.92)
        k.box("indigo_l", x + w / 2 - 0.2, x + w / 2 + 0.2, yf - 0.18, yf - 0.1, 1.22, 1.62)
    k.box("wood_l", da - 0.1, db + 0.1, yf - 0.2, yf - 0.08, 1.88, 2.0)
    # 瓦の下屋
    k.slope("tile_roof", X0, XM - 0.03, -4.72, 2.2, yf, 2.46, 0.1)
    for i in range(12):
        x = X0 + 0.2 + i * 0.39
        k.slope("tile_roof_l", x - 0.07, x + 0.07, -4.73, 2.24, yf, 2.5, 0.1)
    # 木の看板と、それを照らす明かり
    k.face("wood_l", "s", -yf, -3.9, -0.75, 2.46, 2.88, 0.12)
    k.face("wood_d", "s", -yf, -3.2, -1.45, 2.58, 2.78, 0.14)
    k.face("lamp", "s", -yf, -3.75, -0.9, 2.52, 2.62, 0.16)
    # 赤い提灯
    for x in (da - 0.12, db + 0.14):
        k.box("red_lamp", x - 0.2, x + 0.2, -4.86, -4.5, 1.23, 1.75)
        k.box("dark", x - 0.16, x + 0.16, -4.82, -4.54, 1.75, 1.88)
        k.box("dark", x - 0.16, x + 0.16, -4.82, -4.54, 1.11, 1.23)
    # 店先: 置き行灯（赤い提灯の真下と、建物の角の外へのぞく端を避けた位置）。のれんの下から見える店の中の光
    k.box("lamp", X0 + 0.5, X0 + 0.92, -4.92, -4.62, 0.25, 1.05)
    k.box("wood_d", X0 + 0.46, X0 + 0.96, -4.94, -4.6, PAVE_Z, 0.25)
    k.box("glow", da + 0.1, db - 0.1, yf + 0.24, yf + 0.28, 0.42, 1.0)
    k.spill("s", X0 + 0.25, db, -yf)
    # 背面と西の側面: 焼き板の縦張りと、勝手口・格子窓
    for y in (yf + 0.1, YB - 0.1):
        k.face("wood_d", "w", -X0, y - 0.1, y + 0.1, PAVE_Z, 2.65, 0.06)
    for side, plane, u0, u1 in (("n", YB, X0, XM), ("w", -X0, 0.2, YB)):
        k.face("wood_d", side, plane, u0, u1, PAVE_Z, 2.62, 0.03)
        _stripes(k, "wood", side, plane, u0, u1, 0.1, 2.5, 0.68, 0.16)
    k.face("wood_l", "n", YB, -1.75, -0.65, PAVE_Z, 1.95, 0.06)
    k.face("wood", "w", -X0, yf, 0.2, PAVE_Z, 0.8, 0.03)
    _window(k, "w", -X0, -2.4, 1.1, 1.95, 1.7, "wood_d", "glow", 2)
    # 屋上の排気の筒（笠つき）と室外機
    k.box("metal", -3.3, -2.5, -0.4, 0.4, top - 0.22, 3.12)
    _roof_box(k, "metal_d", -2.9, 3.12, 3.22, snow, 1.0, 1.0)
    _roof_unit(k, -1.3, top - 0.22, snow)


def _vending(k, x):
    """飲み物の自動販売機（正面に置く）: 光る見本の窓・色の帯・取り出し口"""
    k.box("white", x - 0.45, x + 0.45, -4.95, -4.5, PAVE_Z, 1.6)
    k.box("lamp", x - 0.35, x + 0.35, -4.97, -4.9, 0.8, 1.48)
    k.box("red", x - 0.46, x + 0.46, -4.96, -4.5, 0.42, 0.72)
    k.box("dark", x - 0.3, x + 0.3, -4.97, -4.9, 0.22, 0.42)


def _shop_shutter(k, snow, layout):
    top, yf = 3.15, -4.45
    a, b, zh, zs = XM + 0.3, 3.35, 2.25, 1.2   # 口の左右・上端、シャッターの下端
    k.hide_front(layout, yf)
    _shell(k, "sage", XM, X1, yf, top, (a, b, zh), 0.8)
    _roof(k, XM, X1, yf, YB, top, snow, layout, "roof_b", "sage_d")
    # 中: 明かりの消えた店内（光る色にすると、荷物の脇にすき間の光だけが残る）と、床の荷物 1 つ
    k.face("dark", "s", -(yf + 0.8), a, b, 0, zh, 0.03)
    k.box("asphalt", a, b, yf, yf + 0.8, PAVE_Z, 0.07)
    k.box("wood_l", 1.0, 2.2, yf + 0.25, yf + 0.7, PAVE_Z, 0.7)
    # 半分下りたシャッター: 太い横の筋と、下端の板
    dz = (zh - zs) / 3
    for i in range(3):
        z = zs + i * dz
        k.box("shutter_d", a, b, yf + 0.04, yf + 0.12, z, z + dz * 0.4)
        k.box("shutter", a, b, yf, yf + 0.12, z + dz * 0.4, z + dz)
    k.box("metal_d", a, b, yf - 0.03, yf + 0.12, zs - 0.13, zs)
    k.face("metal", "s", -yf, a - 0.12, b + 0.12, zh, zh + 0.22, 0.14)   # 巻き取りの箱
    for x in (a - 0.06, b + 0.06):
        k.face("metal", "s", -yf, x - 0.08, x + 0.08, PAVE_Z, zh, 0.05)
    # 色あせた看板: 枠と、はがれた跡
    k.face("white_d", "s", -yf, XM + 0.2, X1 - 0.1, 2.54, 3.1, 0.1)
    k.face("faded", "s", -yf, XM + 0.32, X1 - 0.22, 2.64, 3.0, 0.13)
    k.face("cream", "s", -yf, 1.2, 2.5, 2.75, 2.9, 0.15)
    k.face("cream", "s", -yf, 3.2, 3.7, 2.64, 3.0, 0.15)
    # 右の壁の自動販売機。店は暗いままなので、光はその前だけ
    _vending(k, 4.05)
    k.spill("s", 3.6, 4.5, 4.95, 2.0)
    # 背面と東の側面: れんが色の腰壁と窓
    for side, plane, u0, u1 in (("n", YB, XM, X1), ("e", X1, yf, YB)):
        k.face("sage_d", side, plane, u0, u1, PAVE_Z, 0.5, 0.03)
        k.face("rust", side, plane, u0, u1, PAVE_Z, 1.45, 0.04)
        _boards(k, "faded", side, plane, u0, u1, 0.1, 1.45, 0.4, 0.12, 0.06)
    _window(k, "n", YB, 1.3, 1.65, 2.25, 1.3, "white_d", "win", 1)
    _window(k, "e", X1, 2.2, 1.65, 2.25, 2.0, "white_d", "dim", 1)
    _roof_box(k, "metal_d", 2.4, top - 0.22, top + 0.02, snow, 0.8, 0.8)


def build_shop_b(k, snow, layout):
    _pavement(k, layout)
    _shop_noren(k, snow, layout)
    _shop_shutter(k, snow, layout)


# ---------------------------------------------------------------- 改札口
def _sign_band(k, side, plane, u0, u1):
    """駅の案内の帯: 白い板に青緑の太い線、下に明かり"""
    k.face("white", side, plane, u0, u1, 2.56, 3.12, 0.12)
    k.face("teal", side, plane, u0, u1, 2.68, 2.92, 0.14)
    k.face("lamp", side, plane, u0, u1, 2.42, 2.74, 0.17)


def build_gate(k, snow, layout):
    top, yf, hz = 3.15, -4.55, 2.42
    a, b = -2.35, X1 - 0.3      # 改札の間口
    u0, u1, zs, ds = 0.9, 3.4, 2.3, 0.6  # 背面の、ホームへ上がる口の左右・上端・奥行き
    _pavement(k, layout)
    k.hide_front(layout, yf)
    _shell(k, "white", X0, X1, yf, top, (a, b, hz), 1.9, (u0, u1, zs), ds)
    _roof(k, X0, X1, yf, YB, top, snow, layout, "roof", "white_d")
    # 間口の中: 明るい床・光る奥の壁と、通路の口
    p = -(yf + 1.9)
    k.box("cream", a, b, yf, yf + 1.9, PAVE_Z, 0.07)
    k.face("lamp", "s", p, a, b, 0.07, hz, 0.03)
    k.face("dim", "s", p, 0.3, 2.3, 0.07, hz, 0.05)
    k.face("glow", "s", p, a, b, 0.07, 1.3, 0.09)
    k.box("tactile", b - 0.85, b - 0.55, -E, yf + 1.9, PAVE_Z, 0.08)   # 誘導ブロック
    # 幅の広い改札機 3 台（手前の端の表示は、通れる = 緑、通れない = 赤）と、間の扉。右端は幅の広い通路
    y0, y1, r, h = yf + 0.12, yf + 1.35, 0.33, 1.0
    xs = (a + 0.45, a + 2.1, a + 3.75)
    for x, role in zip(xs, ("green_lamp", "green_lamp", "red_lamp")):
        k.box("silver", x - r, x + r, y0, y1, PAVE_Z, h)
        k.box("dark", x - r, x + r, y0 + 0.02, y1 - 0.02, h, h + 0.07)
        k.box(role, x - r * 0.66, x + r * 0.66, y0 - 0.03, y0 + 0.03, h - 0.52, h - 0.14)
    for x, x2 in zip(xs, xs[1:]):
        k.box("yellow", x + r, x2 - r, yf + 0.75, yf + 0.83, 0.45, 0.7)
    # 間口の上から下がる案内板。改札機との間に奥の壁の光が帯で見える高さ（低いと、すき間の光が点に残る）
    k.box("dark", -0.7, 2.0, yf - 0.06, yf + 0.06, 1.94, 2.42)
    k.box("yellow_lamp", -0.5, 1.8, yf - 0.09, yf, 2.04, 2.34)
    # 左の壁: 大きい画面の券売機 2 台
    k.face("teal_d", "s", -yf, X0 + 0.15, a - 0.15, PAVE_Z, 2.0, 0.05)
    for x in (-4.0, -3.05):
        k.face("silver", "s", -yf, x - 0.38, x + 0.38, 0.12, 1.7, 0.1)
        k.face("glass", "s", -yf, x - 0.26, x + 0.26, 0.85, 1.5, 0.12)
    # 案内の帯（夜は箱の明かり）と大きい時計。正面の帯は時計の右から始める（左に残る切れ端が、夜に離れた点に見える）。
    # 脇の帯は画面の手前の角から半分だけ回す。奥の角まで回すと、幅の狭い高架の向こうに端の光だけが出る。奥の面には描かない
    near = _near(layout)
    v0, v1 = (yf, 0.6) if "s" in near else (-0.6, YB)
    for side, plane, a0, a1 in (("s", -yf, -3.05, X1), ("n", YB, X0, X1), ("w", X1, v0, v1), ("e", X1, v0, v1)):
        if side in near and not (side == "w" and "s" in near):   # 西の脇は、正面の帯と時計で切れる。隣の建物との境に端だけが点で残る
            _sign_band(k, side, plane, a0, a1)
    k.face("dark", "s", -yf, -4.35, -3.05, 2.05, 3.2, 0.2)
    k.face("white", "s", -yf, -4.19, -3.21, 2.19, 3.06, 0.22)
    k.face("dark", "s", -yf, -3.78, -3.62, 2.6, 2.98, 0.24)
    k.face("dark", "s", -yf, -3.78, -3.36, 2.52, 2.66, 0.24)
    # 裏と脇: 青緑のタイルの腰壁
    for side, plane, a0, a1 in (("n", YB, X0, u0), ("n", YB, u1, X1), ("w", -X0, yf, YB), ("e", X1, yf, YB)):
        k.face("white_d", side, plane, a0, a1, PAVE_Z, 0.4, 0.03)
        k.face("teal", side, plane, a0, a1, PAVE_Z, 0.85, 0.035)
        k.face("white", side, plane, a0, a1, 0.85, 1.0, 0.04)
    _window(k, "e", X1, -2.9, 0.95, 2.05, 2.4, "metal_d", "lamp", 1)       # 駅員の窓口
    # 背面: ホームへ上がる口。くぼみの中に、暗い側壁と奥へ上がる段。光るのは突き当たりの上半分だけ（くぼみが深いと、光が口の上端に隠れて切れ端になる）
    for x in (u0, u1 - 0.05):
        k.box("metal_d", x, x + 0.05, YB - ds, YB, PAVE_Z, zs)
    k.face("metal_d", "n", YB - ds, u0, u1, PAVE_Z, zs, 0.02)
    k.face("lamp", "n", YB - ds, u0, u1, 1.05, zs, 0.04)
    n, dz = 3, 0.25
    for i in range(n):
        y1, z = YB - 0.05 - i * (ds - 0.1) / n, PAVE_Z + (i + 1) * dz
        k.box("cream_d", u0, u1, YB - ds, y1, PAVE_Z, z)
        k.box("metal_d", u0, u1, y1, y1 + 0.02, z - dz, z - 0.08)            # 段の影
    k.face("metal_d", "n", YB, u0 - 0.15, u0, PAVE_Z, zs + 0.12, 0.04)       # 口の枠
    k.face("metal_d", "n", YB, u1, u1 + 0.15, PAVE_Z, zs + 0.12, 0.04)
    k.face("metal_d", "n", YB, u0, u1, zs, zs + 0.12, 0.04)
    # ガラスブロックの壁
    k.face("white", "n", YB, -4.16, -1.5, 1.12, 2.2, 0.05)                 # 白い目地（1px）が残る大きさで割る
    for i in range(4):
        for j in range(2):
            k.face("win", "n", YB, -4.0 + i * 0.63, -3.53 + i * 0.63, 1.24 + j * 0.51, 1.62 + j * 0.51, 0.06)
    # 西の側面: 掲示の枠
    k.face("metal_d", "w", -X0, -3.15, -1.65, 0.8, 1.95, 0.04)
    k.face("white", "w", -X0, -3.05, -1.75, 0.9, 1.85, 0.06)
    k.face("orange", "w", -X0, -3.05, -1.75, 1.2, 1.85, 0.08)
    k.spill("s", a, b, -yf, 3.2)
    k.spill("n", u0, u1, YB, 2.2)
    k.spill("e", -4.1, -1.7, X1, 1.8)
    _roof_unit(k, 1.2, top - 0.22, snow, 1.4, 0.9, 0.3)
    _roof_unit(k, 2.9, top - 0.22, snow, 1.4, 0.9, 0.3)
    _roof_box(k, "metal_d", -2.3, top - 0.22, top + 0.04, snow, 1.0, 1.0)


# ---------------------------------------------------------------- 駐輪場
BIKE = 1.25                    # 自転車の大きさの倍率（等倍で 1 台ずつ分かる大きさ）


def _wheel(k, x, y, r, t, w):
    """自転車の車輪（x に薄い輪）"""
    n = 10
    ring = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
    v = [Vector((x + sx * t / 2, y + rr * c, PAVE_Z + r + rr * s)) for sx in (-1, 1) for rr in (r, r - w) for c, s in ring]
    f = []
    for i in range(n):
        j = (i + 1) % n
        a, b, c, d = 0, n, 2 * n, 3 * n
        f += [(a + i, a + j, b + j, b + i), (c + i, d + i, d + j, c + j), (a + i, c + i, c + j, a + j), (b + i, b + j, d + j, d + i)]
    k.add("tyre", (v, f))


def _bike(k, x, y, role, basket):
    """自転車 1 台（前輪は +y）: 2 つの輪・太い車体・サドル・ハンドルだけ"""
    s, d = BIKE, 0.56 * BIKE
    _wheel(k, x, y - d, 0.4 * s, 0.14, 0.11 * s)
    _wheel(k, x, y + d, 0.4 * s, 0.14, 0.11 * s)
    k.box(role, x - 0.12, x + 0.12, y - d, y + d * 0.8, 0.42 * s, 0.6 * s)
    k.box(role, x - 0.12, x + 0.12, y + d * 0.62, y + d * 0.95, 0.42 * s, 1.02 * s)
    k.box(role, x - 0.12, x + 0.12, y - d * 0.5, y - d * 0.2, 0.55 * s, 0.86 * s)
    k.box("tyre", x - 0.16, x + 0.16, y - d * 0.75, y - d * 0.05, 0.86 * s, 0.98 * s)
    k.box("metal", x - 0.34, x + 0.34, y + d * 0.68, y + d * 0.9, 1.0 * s, 1.1 * s)
    if basket:
        k.box("wood_l", x - 0.26, x + 0.26, y + d * 1.0, y + d * 1.55, 0.72 * s, 0.98 * s)


def build_bicycle(k, snow, layout):
    """屋根の無い駐輪場。6 台ずつの 2 列を x に並べる。雪の絵も夏と同じ（高架の下に雪は積もらず、地面の雪は床に隠せない）"""
    _pavement(k, layout)
    colors, n, pitch = ("red", "white", "blue", "silver", "orange", "teal"), 6, 1.45
    for row, y in enumerate((-2.6, 3.0)):          # 奥の列は、車輪の下端も高架の床に隠れる所まで奥へ（手前だと黒い点が床の縁に並ぶ）
        # 区画の白線と、前輪を挟む台
        k.box("line", -4.6, 4.6, y - 1.95, y - 1.77, PAVE_Z, PAVE_Z + 0.01)
        k.box("metal", -4.4, 4.4, y + 1.75, y + 1.9, 0.5, 0.68)
        k.box("glow", -4.2, 4.2, y + 1.71, y + 1.76, 0.44, 0.56)   # 台の下の縁に沿う明かり（1px）
        for x in (-4.3, 0, 4.3):
            k.box("metal", x - 0.09, x + 0.09, y + 1.75, y + 1.9, PAVE_Z, 0.6)
        for i in range(n):
            if (i, row) not in ((4, 0), (1, 1)):   # 空き
                _bike(k, (i - (n - 1) / 2) * pitch, y, colors[(i + row * 2) % n], i % 2 == 0)
    # 隅の低い灯（背の高い灯は高架の床に当たる）。手前の灯は列の画面の奥の端に置く: 光の輪が隣のマスへ出るので、
    # 後から描かれる手前のマスの側に置くと、輪がマスの境でまっすぐ切れる
    for x, y in ((-4.7, 4.7), (4.7, 4.7), (4.7 if layout == 1 else -4.7, -4.7)):
        k.box("metal_d", x - 0.15, x + 0.15, y - 0.15, y + 0.15, PAVE_Z, 0.7)
        k.box("lamp", x - 0.15, x + 0.15, y - 0.15, y + 0.15, 0.7, 1.05)
        k.spill("o", x, y, 0.0, 2.6, 9.0)


# ---------------------------------------------------------------- 描画
# こぼれる光の濃さの倍率。昼は灰色の半透明が残るので、草・雪の上で汚れに見えない濃さまで薄くする（雪は地が明るく目立つ）
SPILL_SUMMER, SPILL_SNOW = 0.8, 0.4


def _center_y(kind):
    """タイルの中心を置く、セルの行"""
    return GROUND_CY + BUILDING_DROP + (BOX_DROP if kind in BOXED else 0)


def _spill_layer(k, obs, kind, layout, path, snow, edge):
    """足元へこぼれる光だけの絵（手前の絵 frontimage にする）。色と段の混ぜ方は歩道の街灯（#1182）と同じ
    （cells の put_glow・dither_alpha）。タイルの中は舗装の見えている画素だけ、外は正面の側へこぼれた分だけに載せる。
    edge は _fill_edge が埋めた画素（舗装として扱う。除くと手前の辺に沿って暗い点線が残る）"""
    scene = bpy.context.scene
    saved = scene.render.filter_size, scene.eevee.taa_render_samples
    scene.render.filter_size, scene.eevee.taa_render_samples = 0.01, 1
    for ob in obs:
        ob.data.materials[0] = material("viaduct_id_ground" if ob["ground"] else "viaduct_id_other", (0, 0, 0), emit=0.0)
    m = bpy.data.materials["viaduct_id_ground"].node_tree.nodes["Principled BSDF"]
    m.inputs["Emission Color"].default_value, m.inputs["Emission Strength"].default_value = (1, 1, 1, 1), 1.0
    ids = load_rgba8(render_cell(os.path.basename(path)[:-4] + "_ids")).copy()
    scene.render.filter_size, scene.eevee.taa_render_samples = saved
    drawn = load_rgba8(path)[..., 3] > 0
    ground = (ids[..., 3] >= 128) & (ids[..., 0] >= 200) & drawn
    yy, xx = np.mgrid[0:CELL, 0:CELL] + 0.5
    s, q = (xx - CELL / 2) / (CELL / 40), (yy - _center_y(kind)) / (CELL / 80)     # x + y、x − y
    wx, wy = (s + q) / 2, (s - q) / 2
    t = math.radians(-90 * layout - k.spill_turn)
    x, y = wx * math.cos(t) - wy * math.sin(t), wx * math.sin(t) + wy * math.cos(t) - k.spill_shift
    v = np.zeros((CELL, CELL))
    for side, u0, u1, plane, reach, peak in k.spills:
        if side != "o" and side not in _near(layout % 4):       # 画面の奥の面。建物の角の外から、隣の物の上に漏れる
            continue
        if side == "o":                                     # 灯のまわりの丸い光（u0・u1 = 足元）。隣のマスの上にも載せる
            r = np.hypot(x - u0, y - u1) / reach
            one = np.where(r < 1, 0.5 + 0.5 * np.cos(math.pi * r), 0) * peak
        else:
            u = y if side == "e" else x
            d = {"s": -y, "n": y, "e": x}[side] - plane
            spread = np.clip(d, 0, None) * 0.25             # 離れるほど少し広がる
            off = np.clip(np.maximum(u0 - spread - u, u - u1 - spread), -0.5, 0.5)
            f = np.clip(d / reach, 0, 1)
            one = np.where((d > 0) & (np.abs(u) <= k.spill_half), (0.5 + 0.5 * np.cos(math.pi * f)) * (0.5 - off), 0) * peak
        v = np.maximum(v, one)
    v[~(ground | edge | ~drawn)] = 0
    v *= SPILL_SNOW if snow else SPILL_SUMMER
    alpha = dither_alpha(v)
    out = np.zeros((CELL, CELL, 4), np.uint8)
    put_glow(out, alpha, alpha > 0)
    return out


def _fill_edge(path):
    """タイルの菱形の中で、まだ透明な画素をれんがの色で埋める。輪郭の半透明の画素は _depot_render_layer が捨てる（ALPHA_KEEP）ので、
    全面に舗装を敷いても、手前の辺に沿って 1 画素おきに地面の草が見えた（1 マス約 68 画素。#1183）。
    描画の菱形だけでは、本体の地面のいちばん下の 1 行が残り、手前が道路のときに点線が出た（building_ground。#1305）。埋めた画素を返す"""
    im = load_rgba8(path).copy()
    gap = ((np.asarray(_ground_mask(None, cy=GROUND_CY + BUILDING_DROP)) > 0) | building_ground()) & (im[..., 3] == 0)
    h = PAVING["brick"]
    im[gap] = [int(h[i:i + 2], 16) for i in (1, 3, 5)] + [255]
    save_rgba(path, im)
    return gap


def _render(name, obs):
    """1 セルを描く。特殊色のマスクは、縁をぼかさずに描き直して差し替える（光る面どうしが 1px の幅で隣り合うので、
    ぼかすと番号が混ざって別の光の色になる）"""
    path = _depot_render_layer(name, obs, obs)
    scene = bpy.context.scene
    saved = scene.render.filter_size, scene.eevee.taa_render_samples
    scene.render.filter_size, scene.eevee.taa_render_samples = 0.01, 1
    crisp = render_cell(name + "_crisp")
    scene.render.filter_size, scene.eevee.taa_render_samples = saved
    if os.path.exists(crisp[:-4] + "_mask.png"):
        os.replace(crisp[:-4] + "_mask.png", path[:-4] + "_mask.png")
    os.remove(crisp)
    return path


BOXED = ("shop_a",)            # 箱の外形で描く種類（#1355）
BUILDERS = {"shop_a": build_shop_a, "shop_b": build_shop_b, "gate": build_gate, "bicycle": build_bicycle}


def _check_height(k, kind, snow):
    """高架の床に刺さる高さ（TOP_PX を超える部品）があれば止める"""
    limit = BOX_PX if kind in BOXED else TOP_PX
    tall = {id(g) for g in k.tall}
    z, role = max((max(v[2] for v in g[0]), role) for role, geos in k.parts.items() for g in geos if id(g) not in tall)
    if z / PX > limit + 1e-6:
        raise ValueError(f"{kind} {'雪' if snow else '夏'}: {role} の高さ {z / PX:.2f}px が上限 {limit}px を超える")


def viaduct_sheet(sheet, work, kind):
    """高架下の建物のシート（kind は BUILDERS のキー）。work は途中のセルを置くディレクトリ"""
    set_anchor(_center_y(kind))
    base = os.path.basename(sheet)[:-4]
    layouts = VIADUCT_LAYOUTS[kind]
    cells, lights = {}, {}
    for si, snow in enumerate((False, True)):
        for layout in range(layouts):
            clear_models()
            k = Kit()
            BUILDERS[kind](k, snow, layout)
            _check_height(k, kind, snow)
            obs = k.objects()
            for ob in obs:
                ob.rotation_euler.z = math.radians(90 * (layout % 4))
            path = cells[(si * VIADUCT_SNOW_ROW, layout)] = _render(f"{base}_l{layout}_{'snow' if snow else 'summer'}_b", obs)
            edge = _fit_outline(path, layout) if kind in BOXED else _fill_edge(path)
            lights[(VIADUCT_LIGHT_ROW + si * VIADUCT_SNOW_ROW, layout)] = _spill_layer(k, obs, kind, layout, path, snow, edge)
    empty_path = save_empty_cell(work, base)
    for cell in (VIADUCT_ICON_CELLS[kind], VIADUCT_CURSOR_CELLS[kind]):
        cells[cell] = empty_path
    make_sheet(cells, VIADUCT_LIGHT_ROW, layouts + 1, sheet)
    # 光だけの行を足し、アルファつきで書き直す（make_sheet は半透明を残さない）
    out = np.zeros((2 * VIADUCT_LIGHT_ROW * CELL, (layouts + 1) * CELL, 4), np.uint8)
    out[:VIADUCT_LIGHT_ROW * CELL] = load_rgba8(sheet)
    for (r, c), im in lights.items():
        out[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL] = im
    out[out[..., 3] == 0] = (*TRANSPARENT, 255)
    save_rgba(sheet, out)
