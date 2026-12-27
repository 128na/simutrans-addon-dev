"""高架の下に建てる小さい建物（AMI の ami_viaduct_*。名所の建物 type=cur。#1183）のシート。店 2 種・改札口・駐輪場（屋根つき・屋根なし）を描く。

モデルは正面を -y（南）に置いて作り、layout ごとに Z で回す（0 = 正面が南、1 = 東、2 = 北、3 = 西。車庫と同じ）。
画面に見えるのは南と東の面なので、layout 1 は正面と西の側面、2 は背面と西の側面、3 は背面と東の側面が見える。
駐輪場は 0 = 列が東西に並ぶ、1 = 南北に並ぶ（2・3 は 0・1 と同じ絵）。
4〜7 は斜め（升の半分の三角）。外形は箱積みの 1 段で、升の端から端まで・高さ 32px（#1355・ADR 0042。下の「箱積みの 1 段に合わせた外形」）。
斜めの建物の無い半分は、歩道と同じれんが（雪では歩道の雪）で舗装する（#1460）。影は落とさない。
屋根なしの駐輪場（bicycle_open。#1399）だけは箱にせず、床は升の全面の舗装で、その外へは立っている物だけが出る（_fit_ground）。

描き方（精細化のラウンド 1 で選んだ組）: 床は歩道 ami_sidewalk_tile と同じれんが、部品は数を減らして大きく、
裏と脇は軒ごとに壁の材料を変え、夜は看板の帯・店の中の光と、足元へこぼれる光を出す。
昼に暗いガラス（win）は、夜に町の窓と同じ黄になる。

シートの並び（tools/blender/sheet_rows.py の VIADUCT_*）: 列 = layout、行 0 = 夏・行 1 = 雪（奥の絵）、
行 2 = 夏・行 3 = 雪の、足元へこぼれる光（手前の絵。半透明）。
右端の列の行 0・1 はアイコン・カーソル（ここでは空けておく）。絵の位置とオフセットは車庫と同じ。
"""
import math
import os

import bpy
import numpy as np

from sheet_rows import BUILDING_OFFSET, VIADUCT_CURSOR_CELLS, VIADUCT_ICON_CELLS, VIADUCT_LAYOUTS, VIADUCT_LIGHT_ROW, VIADUCT_SNOW_ROW

from . import tile_paving
from .cells import (GROUND_CY, _read_mask, _save_mask, dither_alpha, load_rgba8, make_sheet, put_glow, render_cell,
                    save_empty_cell, save_rgba, spread_rows)
from .core import CELL, H, SCALE, TILE, TRANSPARENT, Vector, clear_models, material, merge, mesh_object, noisy_material, set_anchor
from .depot import BUILDING_DROP, _depot_box, _depot_render_layer, building_ground

PX = H / 16                    # 画面の 1px に当たる高さ
E = TILE / 2                   # タイルの辺
PAVE_Z = 0.04                  # 舗装の上面
CLAD = 0.05                    # 下見板・波板の筋の出。その上に付ける窓と扉は、枠が筋に埋もれないようこの分だけ外へ出す


# ---------------------------------------------------------------- 材質
def _lin(h):
    """#RRGGBB → Blender の色（リニア）"""
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


# 役 → (色, 自分で光る割合, 夜に光る特殊色)。光る割合は、日陰になる東の面の色が沈みすぎないように底上げする分
_LIFT = 0.16
MATS = {
    "snow_thin": ("#b4b0ac", 0.30, None),      # 床へ吹き込んだ薄い雪（れんがの色が透ける。_drift）
    # 地面
    "asphalt": ("#77787a", 0.0, None), "line": ("#e4e4dc", 0.0, None), "tactile": ("#dcb93c", 0.1, None),
    # 屋根・設備
    "roof": ("#9b9b95", 0.0, None), "roof_b": ("#8e978f", 0.0, None), "roof_seam": ("#85867f", 0.0, None),
    "metal": ("#b9bdbf", _LIFT, None), "metal_d": ("#71777b", _LIFT, None), "silver": ("#d3d7d9", _LIFT, None),
    "dark": ("#33373b", _LIFT, None),
    # 軒の帯・柱型・立ち上がり（高架の床の側面に近い灰）
    "conc": ("#a6a6a1", _LIFT, None), "conc_l": ("#b4b4ae", _LIFT, None), "conc_d": ("#85857f", _LIFT, None),
    # 夜に光る面。lamp = 白（灯具・店の中・自動販売機）、glow・dim・win = 窓と同じ黄。軒の線は dim（昼は消えた灯の暗い灰。料金所の軒と同じ。#1419）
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
    "red_d": ("#8d2d22", 0.1, None), "orange_d": ("#a96318", 0.1, None), "yellow_d": ("#a98f28", 0.1, None), "leaf_d": ("#4c7c28", 0.1, None),
    "shade": ("#2e2824", 0.0, None), "roof_c": ("#a2a8a9", 0.0, None),
    "blue": ("#3f73b5", _LIFT, None), "tyre": ("#43474b", 0.1, None),
    # 屋根なしの駐輪場の雪: 自転車・台に積もった雪と、床の雪に残るタイヤの跡
    "cap": ("#f3f7fc", 0.3, None), "rut": ("#b9bfd0", 0.0, None),
    # 斜めの区画の白線（自転車の影が落ちて途切れて見えないよう、一部を自分で光らせる）
    "line_lit": ("#b4b4ac", 0.55, None),
}
# 舗装の色（日なたの画面の色）: 歩道 ami_sidewalk_tile の敷石・まぜ石・目地
# 舗装の下地の色。画面に出る舗装の画素は、描いた後に歩道の画素にする（tile_paving.lay。#1597）。残るのは、建物の縁の混ざりと影の濃さだけ
PAVING_UNDER = {"brick": "#938b7b", "brick_b": "#83807a", "brick_joint": "#746d61"}
# 屋根なしの床の雪: 歩道の雪の絵（AMI の render.py の ROAD_SNOW）と同じ材質の値と、その画面の色（_fit_ground が縁を埋める色）
SNOW_GROUND_RGB, SNOW_GROUND_AMP, SNOW_GROUND_SCREEN = (0.88, 0.86, 0.97), 0.10, "#e0dfe9"
# 屋根の雪（#1419）: 地面の雪（ゲームの画面で (224,224,240)〜(232,232,248)、粒あり）に近い色と粒。筋は、夏の屋根の継ぎ目の跡を 1 段だけ暗く残す
ROOF_SNOW = {"roof_snow": (0.86, 0.86, 1.0), "roof_snow_rib": (0.75, 0.75, 0.90)}
ROOF_SNOW_AMP = 0.08
GROUND_ROLES = (*PAVING_UNDER, "asphalt", "line", "tactile", "line_lit", "snow_ground", "snow_thin", "rut")   # 地面の役（光がこぼれる面）


def _paving_material(role):
    """日なたで PAVING_UNDER の色ちょうど、日陰で約 0.85 倍になる材質（一部を自分で光らせる。係数は、描いた舗装の明るさから出した）"""
    c = _lin(PAVING_UNDER[role])
    m = material(f"viaduct_{role}", tuple(v * 0.61 for v in c), rough=0.95)
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Emission Color"].default_value = (*c, 1)
    bsdf.inputs["Emission Strength"].default_value = 0.56
    return m


def _snow_ground_material():
    """歩道の雪の絵と同じ雪"""
    lo, hi = (tuple(min(1.0, v * (1 + a)) for v in SNOW_GROUND_RGB) for a in (-SNOW_GROUND_AMP, SNOW_GROUND_AMP))
    return noisy_material("viaduct_snow_ground", lo, hi, scale=60.0, rough=0.9, emit=0.15)


def _roof_snow_material(role):
    """屋根の雪（粒の座標は世界。板の大きさで粒が変わらない）"""
    lo, hi = (tuple(min(1.0, v * (1 + a)) for v in ROOF_SNOW[role]) for a in (-ROOF_SNOW_AMP, ROOF_SNOW_AMP))
    return noisy_material(f"viaduct_{role}", lo, hi, scale=6.0, rough=0.9, emit=0.24, world=True)


class Kit:
    """役ごとに形をためて、最後に 1 役 1 つの物にまとめる"""

    def __init__(self):
        self.parts = {}
        self.spills = []           # 夜に足元へこぼれる光（_spill_layer）
        self.move = None           # 足す頂点を移す関数（斜めの正面。_diag_front）
        self.spill_turn, self.spill_shift, self.spill_half = 0, 0.0, E   # 斜めの正面の、こぼれる光の向き・ずれ・間口の半分
        self.shadowless = {}       # 影を落とさない部品（役 → 形）。no_shadow が真の間に足した物
        self.no_shadow = False
        self.spill_fade = None     # 斜めの長い辺の外（建物の無い半分）へ、こぼれる光が消えるまでの奥行き（無ければ消さない）
        self.lift = 0.0            # 自分で光る割合に足す分（日の当たらない斜めの正面）
        self.tall = []             # tall_box で足した物（_check_height が除く）

    def spill(self, side, u0, u1, plane, reach=2.6, peak=9.0):
        """面 side（s・e・n・w）の間口 u0〜u1 から、plane（原点からの距離）より外の地面へこぼれる光。
        side が o のときは、(u0, u1) に立つ灯のまわりの丸い光（plane は使わない）"""
        self.spills.append((side, u0, u1, plane, reach, peak))

    def add(self, role, geo):
        if self.move:
            geo = ([self.move(v) for v in geo[0]], geo[1])
        (self.shadowless if self.no_shadow else self.parts).setdefault(role, []).append(geo)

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
        for role, geos, shadow in [(*i, True) for i in self.parts.items()] + [(*i, False) for i in self.shadowless.items()]:
            if role in PAVING_UNDER:
                mat = _paving_material(role)
            elif role == "snow_ground":
                mat = _snow_ground_material()
            elif role in ROOF_SNOW:
                mat = _roof_snow_material(role)
            else:
                rgb, emit, special = MATS[role]
                name = f"viaduct_{role}"
                if self.lift and emit == _LIFT and not role.startswith("conc"):
                    name, emit = name + "_lift", emit + self.lift
                mat = material(name, _lin(rgb), rough=0.85, emit=emit, special=special)
            verts, faces = merge(geos)
            ob = mesh_object(f"viaduct_{role}", verts, faces, mat)
            ob["ground"] = role in GROUND_ROLES
            if not shadow:
                ob.visible_shadow = False
            out.append(ob)
        return out


# ---------------------------------------------------------------- 共通の部品
def _pavement(k, layout, joint=0.13):
    """タイル全面のれんが（joint は目地の幅）。隣のマスと同じ並びで続く。モデルは layout ごとに回るので、並びは逆に回して敷き、どの向きでも歩道と同じ x の並びにする"""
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
                brick(role, x0, x1 - joint, -E + r * d, -E + (r + 1) * d - joint, PAVE_Z + 0.004)


def _near(layout):
    """layout で画面の手前（南・東）に来る、モデルの面"""
    return {0: "se", 1: "sw", 2: "nw", 3: "ne"}[layout]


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


# ---------------------------------------------------------------- 箱積みの 1 段に合わせた外形（#1355）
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
# 手前の升の屋根の奥の辺は、奥の升の高架の床に数画素重なる（在来線の単線の床の角）。奥の頂点からの線の傾きをわずかに変えて、
# 重なる所だけ下を通す（段で削ると、単独で建てたときに欠けに見える）。{配置: 辺の線の折れ点 (升の x, 最初の行)}。立ち上がりの線ごと下げる
ROOF_EDGE = {0: ((0, 64), (13, 60), (63, 33)), 1: ((64, 33), (113, 61), (127, 64)),
             4: ((0, 64), (8, 61), (14, 61), (63, 33), (64, 33), (113, 61), (119, 61), (127, 64))}
ROOF_EDGE[2], ROOF_EDGE[3] = ROOF_EDGE[0], ROOF_EDGE[1]
# 斜めの正面の両端: 隣の升との継ぎ目で、道路の高架の床の側面（行 65 まで）に重なる所を空ける（端からの列の数, 残す最初の行）。
# その下の 3 行は、立ち上がりの端の明るい画素が継ぎ目で点に見えるので、端から DIAG_CAP 列の色を内側の列にそろえる
DIAG_END = (3, 66)
DIAG_CAP = 6


def _is_diag(layout):
    return layout >= 4


def _diag_front(p):
    """南向きに作った正面（y = -E の面）を、斜めの升の長い辺へ移す"""
    c = math.sqrt(0.5)
    x, y = p[0], p[1] + E
    return Vector(((x - y) * c, (x + y) * c, p[2]))


def _ground_part(layout):
    """建物が使う地面の画素（bool）: 縦横は升の菱形、斜めはその半分の三角"""
    ground = building_ground()
    yy, xx = np.mgrid[0:CELL, 0:CELL]
    dx, dy = BUILDING_OFFSET
    if _is_diag(layout):
        if layout == 4:   # 長い辺は升の幅いっぱい（左右の角は、菱形だけだと 2 列ずつ欠けて、隣の升の正面との間があく）
            ground = ground | ((yy + dy >= 95 * SCALE) & (yy + dy < 96 * SCALE) & (xx + dx >= 0) & (xx + dx < 128 * SCALE))
        ground = ground & (yy + dy < 96 * SCALE, xx + dx < 64 * SCALE, yy + dy >= 96 * SCALE, xx + dx >= 64 * SCALE)[layout - 4]
    return ground


def _corner_part(layout):
    """斜め（4〜7）の升の、建物の無い半分の地面の画素（bool）。歩道のれんがで舗装する（#1460）。縦横は空"""
    if not _is_diag(layout):
        return np.zeros((CELL, CELL), bool)
    return building_ground() & ~_ground_part(layout)


def _box_floor(k, layout, snow):
    """床のれんが。斜めは建物の無い半分まで見えるので、目地の濃さを歩道にそろえ、雪ではその半分（モデルの (E, -E) の側）に歩道の雪を敷く"""
    _pavement(k, layout % 4, 0.22 if _is_diag(layout) else 0.13)
    if snow and _is_diag(layout):
        _prism(k, "snow_ground", [(-E, -E), (E, -E), (E, E)], 0, PAVE_Z + 0.008)


def _drift(k, side, half=E, corner=False):
    """開いた面 side（s・n・w・e）から床へ吹き込んだ雪（#1489）。升の辺から奥へ、雪の帯と、れんがの色の透ける薄い雪の帯。
    奥の縁の揺れは升の 1 辺が周期（隣の升と続く）。half は面の長さの半分（斜めの正面は DIAG_HALF。端は三角の中に収める）。
    corner は斜めの升の短い辺（w・n）: 建物の無い半分へ出ないよう、長い辺に近い端で細くする"""
    turn = {"s": lambda u, y: (u, y), "n": lambda u, y: (-u, -y), "e": lambda u, y: (-y, u), "w": lambda u, y: (y, -u)}[side]
    for role, z, base in (("snow_thin", 0.012, 2.5), ("snow_ground", 0.018, 1.5)):
        v, n = [], 80
        for i in range(n + 1):
            u = half * (2 * i / n - 1)
            a = 2 * math.pi * u / TILE
            d = min(base + 0.30 * math.sin(2 * a + base) + 0.22 * math.sin(5 * a + 2 * base) + 0.12 * math.sin(11 * a), half - abs(u) if half > E else (E - u if side == "w" else E + u) if corner else TILE)
            v += [Vector((*turn(u, -E), PAVE_Z + z)), Vector((*turn(u, -E + d), PAVE_Z + z))]
        k.add(role, (v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)]))


def _box_outline(layout):
    """外形の画素（bool）。奥の辺の上の 1 行は、奥の升の高架の床に線で重なるので空ける"""
    ground = _ground_part(layout)
    out = spread_rows(ground, up=BOX_PX * SCALE)
    out[1:] &= out[:-1].copy()
    return out


def _lower_roof_edge(im, mask, layout):
    """奥の辺を ROOF_EDGE の線まで下げる（立ち上がりの線の 3px を下へ写して、上を空ける）。斜めの両端も DIAG_END で空ける"""
    dx, dy = BUILDING_OFFSET
    xs, ys = zip(*ROOF_EDGE.get(layout, ((0, 0),)))
    for x in range(xs[0] * SCALE, (xs[-1] + 1) * SCALE if layout in ROOF_EDGE else 0):
        c = x - dx
        top = int(np.argmax(im[:, c, 3] > 0))
        n = int(np.interp(x / SCALE, xs, ys) * SCALE + 0.5) - dy - top
        if n <= 0:
            continue
        for a in (im, mask):
            a[top + n:top + n + 3 * SCALE, c] = a[top:top + 3 * SCALE, c].copy()
            a[top:top + n, c] = 0
    if layout == 4:
        n, y = DIAG_END[0] * SCALE, DIAG_END[1] * SCALE - dy
        cap, x0, x1 = DIAG_CAP * SCALE, -dx, 128 * SCALE - dx
        for a in (im, mask):
            a[y:y + 3 * SCALE, x0:x0 + cap] = a[y:y + 3 * SCALE, x0 + cap:x0 + cap + 1].copy()
            a[y:y + 3 * SCALE, x1 - cap:x1] = a[y:y + 3 * SCALE, x1 - cap - 1:x1 - cap].copy()
            a[:y, x0:x0 + n] = a[:y, x1 - n:x1] = 0


def _floor_only(name, obs):
    """床（ob["ground"]）だけを、建物も影も無しで描く。斜めの建物の無い半分に使う: 建物や自転車の影が落ちると、隣の歩道と色が続かず、点に残る。
    雪の床のタイヤの跡（rut）も描かない（升の半分で切れた跡の先が、点と短い線に残る）"""
    floor = [ob for ob in obs if ob["ground"] and ob.name != "viaduct_rut"]
    for ob in obs:
        ob.hide_render = ob not in floor
    path = _render(name, floor)
    for ob in obs:
        ob.hide_render = False
    im = load_rgba8(path).copy()
    os.remove(path)
    if os.path.exists(path[:-4] + "_mask.png"):
        os.remove(path[:-4] + "_mask.png")
    return im


def under_rgb():
    """舗装の下地の色（れんが, 雪。RGB）。描いた後に埋める画素の色で、tile_paving.lay が舗装とみなす"""
    return tuple([int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in (PAVING_UNDER["brick"], SNOW_GROUND_SCREEN))


def _lay_paving(name, path, obs, floor, src_dir, filled, copied=None, raise_back=True):
    """描いた絵の舗装の画素を、歩道の画素にする（tile_paving.lay。#1597）。filled は外形を埋めた画素、
    copied は床だけの絵を写した画素（斜めの升の建物の無い半分。屋根が重なる所は含めない）。
    obs の材質を差し替えるので、_ground_ids の後に呼ぶ。足元の光（_spill_layer）は置き換える前の絵の透け方で決めるので、その後に呼ぶ"""
    im, mask = load_rgba8(path).copy(), _read_mask(path)
    brick, snow = tile_paving.ids(name, obs)
    if copied is not None and copied.any():              # 床だけの絵を写した画素は、床だけの絵の番号で決める
        b, s = tile_paving.ids(name + "_floor", obs, only=[ob for ob in obs if ob["ground"] and ob.name != "viaduct_rut"])
        brick[copied], snow[copied] = b[copied], s[copied]
    tile_paving.lay(im, mask, src_dir, brick, snow, floor, [(0, 0)], filled, under_rgb(), raise_back)
    save_rgba(path, im)
    _save_mask(path, mask, im)


def _fit_outline(path, layout, snow, floor=None):
    """描いた絵を外形ちょうどにする: 外は捨て、輪郭の抜けた画素は隣の色で埋める（特殊色のマスクも同じ画素を写す）。
    (地面に接する縁で埋めた画素（_spill_layer が舗装として扱う）, 床だけの絵を写した画素) を返す"""
    im, mask, want = load_rgba8(path).copy(), _read_mask(path), _box_outline(layout)
    rest = _corner_part(layout) & ~want
    if rest.any():
        im[rest], mask[rest] = floor[rest], 0
    im[~(want | rest)] = 0
    mask[~(want | rest)] = 0
    filled = want & (im[..., 3] == 0)
    for _ in range(6 * SCALE):
        for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):     # 上・下・左・右の画素から
            todo = want & (im[..., 3] == 0)
            src, msrc = np.roll(im, step, axis), np.roll(mask, step, axis)
            todo &= src[..., 3] > 0
            im[todo], mask[todo] = src[todo], msrc[todo]
    if (want & (im[..., 3] == 0)).any():
        raise ValueError(f"{path}: 外形の中に埋まらない画素が残った")
    _lower_roof_edge(im, mask, layout)
    gap = rest & (im[..., 3] == 0)
    h = SNOW_GROUND_SCREEN if snow else PAVING_UNDER["brick"]
    im[gap] = [int(h[i:i + 2], 16) for i in (1, 3, 5)] + [255]
    filled |= gap
    save_rgba(path, im)
    _save_mask(path, mask, im)
    return filled & ~np.roll(want, -2 * SCALE, 0), rest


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


def _front_wall(k, role, x0, x1, y0, y1, z0=PAVE_Z, z1=2.7):
    """正面の壁の板。升の角では側面の壁より外へ出さない（側面の材料が角まで続く）"""
    lim = E * 2 if k.move else BOX_WALL - 0.03
    k.box(role, max(x0, -lim), min(x1, lim), y0, y1, z0, z1)


def _letters(k, side, plane, u0, u1, z0, z1):
    """看板の板と、読めない白い字の並び。板は昼は青みの灰、夜は窓と同じ黄に光り、字は夜に暗く抜ける（白く光らせると、夜にそこだけ目を引く。#1419）"""
    k.face("win", side, plane, u0, u1, z0, z1, 0.0, 0.1)
    m, edge = (z0 + z1) / 2, (u1 - u0) * 0.18                             # 字は中ほどだけ（板いっぱいに並べると、夜の光が点線に切れる）
    u, i = u0 + edge, 0
    while u + 0.3 < u1 - edge:
        w = (0.5, 0.34, 0.62)[i % 3]
        k.face("white", side, plane, u, min(u + w, u1 - edge), m - 0.085, m + 0.085, 0.01, 0.1)
        u, i = u + w + 0.26, i + 1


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
    k.face("dim", "e", p, -E, y1, 2.56, 2.7, 0.27)
    _letters(k, "e", p + 0.27, y0 + 0.5, y1 - 0.5, 2.86, 3.28)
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
        if k.move:                                                       # 斜めの正面には日よけと台の影が落ちないので、影の段を描く
            k.box(goods[(i * 3 + 1) % 4] + "_d", x + 0.1, x + w - 0.1, -4.73, -4.6, 0.5, 0.68)
    if k.move:
        k.box("shade", a, b, -4.86, -4.6, 1.5, 1.76)
        k.box("shade", a, b, -4.8, -4.6, PAVE_Z, 0.26)
    yl, zl = (-4.84, 1.36) if k.move else (-4.5, 1.16)
    k.box("dim", a, b, yl, yl + 0.1, zl, zl + (0.14 if k.move else 0.12))                          # 日よけの下の明かり
    n = int(round((x1 - x0) / 1.6)) * 2 + 1
    w = (x1 - x0 - 0.1) / n
    for i in range(n):                                                   # 縞の日よけと、前の垂れ
        role, x = "green" if i % 2 == 0 else "white", x0 + 0.05 + i * w
        k.slope(role, x, x + w, -4.98, 2.0, -4.35, 2.8, 0.06)
        k.box(role, x, x + w, -4.98, -4.92, 2.0 - (0.27 if i % 2 == 0 else 0.2), 1.99)
    k.box("green", x0, x1, -4.99, -4.6, 2.66, CORNICE_Z)                 # 看板: 緑の板に、丸と光る帯
    k.box("orange", x0 + 0.45, x0 + 1.05, -5.0, -4.9, 2.8, 3.28)
    _letters(k, "s", 5.0, x0 + 1.45, x1 - 0.7, 2.86, 3.28)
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
    if k.move:
        k.box("shade", a, b, -4.8, -4.6, 2.42, 2.56)                     # 看板の下の影
        k.box("shade", a + t, xd - t, yb - 0.38, yb - 0.3, 0.12, 0.3)      # 棚の台の影
    k.box("teal", x0, x1, -4.99, -4.6, 2.66, CORNICE_Z)                  # 看板
    k.box("dim", x0 + 0.1, x1, -5.0, -4.7, 2.56, 2.7)
    k.box("yellow", x0 + 0.45, x0 + 0.85, -5.0, -4.9, 2.84, 3.26)
    _letters(k, "s", 5.0, x0 + 1.15, x1 - 0.6, 2.86, 3.28)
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


def _box_roof(k, layout, snow, roofs=("roof", "roof_b"), ridge=True, seam=1.25, low=None, low_diag=None, units=(-3.3, -1.7, 2.6), units_diag=(-1.5, 0.2)):
    """軒の帯と屋根。立ち上がりの上面が外形の上の面。屋上の室外機は高架の床の真下（床と平行な中央の線）にだけ置く（そこだけ BOX_TOP を超えてよい）"""
    z, top = ROOF_Z, BOX_TOP
    diag = _is_diag(layout)
    line = z + 0.01
    if diag:
        _prism(k, "conc", _triangle(0, 0), CORNICE_Z, z - 0.1)
        _prism(k, roofs[0], _triangle(0.1, 0.1), z - 0.1, z)
        for a in ((-E, -E + 0.3, -E, E), (-E, E, E - 0.3, E)):
            k.box("conc_l", *a, z - 0.1, top)
        k.move = _diag_front
        k.box("conc_l", -DIAG_HALF, DIAG_HALF, -E, -E + 0.34, z - 0.1, top)
        depth, half = DIAG_HALF, DIAG_HALF
    else:
        k.box("conc", -E, E, -E, E, CORNICE_Z, z - 0.1)
        k.box(roofs[0], -E + 0.1, 0, -E + 0.1, E - 0.1, z - 0.1, z)
        k.box(roofs[1], 0, E - 0.1, -E + 0.1, E - 0.1, z - 0.1, z)
        for a in ((-E, E, -E, -E + 0.34), (-E, E, E - 0.34, E), (-E, -E + 0.3, -E, E), (E - 0.3, E, -E, E)) + (((-0.12, 0.12, -E, E),) if ridge else ()):
            k.box("conc_l", *a, z - 0.1, top)
        depth, half = TILE, E

    def limit(x):   # x の列で、屋根の面が終わる奥行き
        return -E + (depth - abs(x) - 0.3 if diag else depth - 0.36)

    if snow:
        if diag:
            k.move = None
            _prism(k, "roof_snow", _triangle(0.24, 0.42), z, z + 0.12)
            k.move = _diag_front
        else:
            for a, b in ((-E + 0.26, -0.18), (0.18, E - 0.26)) if ridge else ((-E + 0.26, E - 0.26),):
                k.box("roof_snow", a, b, -E + 0.44, E - 0.42, z, z + 0.12)
    n = int(half / seam)
    for i in range(-n, n + 1):                                           # 防水の継ぎ目（雪では、雪の面に残る浅い筋）
        x = i * seam
        if (not ridge or 0.1 < abs(x)) and abs(x) < half - 0.4 and limit(x) > -E + 0.6:
            if snow:
                k.box("roof_snow_rib", x - 0.07, x + 0.07, -E + 0.46, limit(x) - 0.12, z + 0.1, z + 0.125)
            else:
                k.box("roof_seam", x - 0.05, x + 0.05, -E + 0.34, limit(x), z, line)
    # 低い物（立ち上がりより低いので、どこに置いてもよい）: 点検口・換気の筒・配管
    if diag:
        low = ((-2.6, 1.3), (2.5, 1.2), (-4.4, 1.0)) if low_diag is None else low_diag
    elif low is None:
        low = (-3.6, 1.6), (3.4, 1.9), (-1.6, 8.0), (2.2, 8.2), (4.0, 7.6)
    for i, (x, d) in enumerate(low):
        s, y = (0.62, 0.42, 0.34)[i % 3], -E + d
        k.box("metal_d", x - s / 2 - 0.08, x + s / 2 + 0.08, y - s / 2 - 0.08, y + s / 2 + 0.08, z, z + 0.14)
        k.box("roof_snow" if snow else "metal", x - s / 2, x + s / 2, y - s / 2, y + s / 2, z, z + 0.22)
    mid = -E + depth / 2
    if not snow and not diag and ridge:
        k.box("metal_d", -E + 0.5, -0.5, mid + 1.9, mid + 2.02, z, z + 0.1)
        k.box("metal_d", 0.5, E - 0.5, mid + 1.9, mid + 2.02, z, z + 0.1)
    for x in units_diag if diag else units:               # 室外機
        k.tall_box("metal_d" if snow else "metal", x - 0.55, x + 0.55, mid - 0.4, mid + 0.4, z, z + 0.45, mid)
        if snow:
            k.tall_box("roof_snow", x - 0.4, x + 0.4, mid - 0.26, mid + 0.26, z + 0.45, z + 0.5, mid)
        else:
            k.tall_box("metal_d", x - 0.33, x + 0.33, mid - 0.24, mid + 0.24, z + 0.45, z + 0.46, mid)
    k.move = None


def _box_building(k, snow, layout, front, front_diag, sides, core=1.3, corners=("cream", "white"), **roof):
    """箱の外形の建物を組む。front(k)・front_diag(k) は正面（y = -E の面）の部品、sides は面（n・w・e）→ 壁を作る関数、
    core は正面の口の奥行き（ここから奥は躯体）、corners は正面の見えない向きで正面側の角に立てる柱の役（西・東）"""
    _box_floor(k, layout, snow)
    _box_roof(k, layout, snow, **roof)
    if _is_diag(layout):
        _prism(k, "conc_d", _triangle(E - BOX_WALL + 0.02, core + 0.06 if layout == 4 else 0.02), 0, CORNICE_Z)
        if layout == 4:
            k.move, k.spill_turn, k.spill_shift, k.spill_half = _diag_front, 45, E, DIAG_HALF
            k.lift = 0.2
            front_diag(k)
            _diag_ends(k)
            k.move = None
        else:
            for side in "nw":
                sides[side](k)
            _corner(k, -1, 1)
            _corner(k, -1, -1)
            _corner(k, 1, 1)
        return
    w = BOX_WALL - 0.02
    k.box("conc_d", -w, w, -E + core, w, 0, CORNICE_Z)
    near = _near(layout)
    if "s" in near:
        front(k)
    for side in "nwe":
        if side in near:
            sides[side](k)
    for x in (-1, 1):
        if "n" in near or ("e" if x > 0 else "w") in near:
            _corner(k, x, 1)
        if "s" not in near:
            _corner(k, x, -1, corners[x > 0])


def _diag_ends(k):
    """斜めの正面の両端: 上まで軒の帯と同じ灰（隣の升の床の側面に数画素かかる）"""
    for x in (-DIAG_HALF, DIAG_HALF - 0.36):
        k.box("conc", x, x + 0.36, -5.01, -4.6, 2.54, BOX_TOP)


def build_shop_a(k, snow, layout):
    """青果店とガラス張りの店"""
    def front(k):
        _front_awning(k, -E, 0)
        _front_glass(k, 0, E)

    def front_diag(k):
        _front_awning(k, -DIAG_HALF, -0.75)
        _front_bay(k, -0.75, 0.75)
        _front_glass(k, 0.75, DIAG_HALF)

    _box_building(k, snow, layout, front, front_diag, {"n": _back_wall, "w": _west_wall, "e": _east_wall})


# ---------------------------------------------------------------- 店 B: のれんの食べ物屋とシャッターの店
def _front_noren(k, x0, x1):
    """食べ物屋の正面: 木の看板と瓦の下屋の下に、格子の窓・のれんの口・赤い提灯・置き行灯"""
    yw, yb, zn = -4.68, -3.95, 1.98
    db = x1 - 0.5
    da = db - 2.2                                                        # のれんの口
    wa = x0 + 0.36
    _front_wall(k, "plaster", x0, da, yw, yb)
    _front_wall(k, "plaster", db, x1, yw, yb)
    _pier(k, "wood_d", x0, x0 + 0.24, yw)
    k.box("plaster", da, db, yw, yb, zn, 2.7)
    k.box("glow", da, db, yb - 0.04, yb, PAVE_Z, zn)
    k.box("wood", da + 0.2, db - 0.2, yb - 0.4, yb, PAVE_Z, 0.62)          # 奥のカウンター
    for x in (da - 0.22, db, x1 - 0.22):                               # 木の柱
        k.box("wood_d", x, x + 0.22, -4.86, yw, PAVE_Z, 2.5)
    a, b = wa, da - 0.34                                                 # 格子の窓と腰板
    k.box("wood", a, b, -4.78, yw, PAVE_Z, 0.72)
    k.box("wood_d", a, b, -4.84, yw, 0.72, 0.86)
    k.box("glow", a, b, -4.74, yw, 0.86, 1.86)
    n = max(3, int(round((b - a) / 0.52)))
    for i in range(n + 1):
        x = a + (b - a) * i / n
        k.box("wood_d", x - 0.08, x + 0.08, -4.82, yw, 0.8, 1.96)
    k.box("wood_d", a, b, -4.82, yw, 1.84, 1.98)
    w = (db - da) / 3                                                    # のれん: 3 枚の布に淡い印、上は竿
    for i in range(3):
        x = da + i * w
        k.box("indigo", x + 0.05, x + w - 0.05, -4.86, -4.8, 1.04, 1.94)
        k.box("indigo_l", x + w / 2 - 0.19, x + w / 2 + 0.19, -4.88, -4.8, 1.32, 1.68)
    k.box("wood_l", da - 0.1, db + 0.1, -4.9, -4.8, 1.9, 2.02)
    if k.move:                                                           # 下屋の影
        k.box("shade", x0, x1, -4.83, yw, 2.06, 2.24)
        k.box("shade", x0, da, -4.84, yw, PAVE_Z, 0.2)
    k.slope("tile_roof", x0, x1, -4.98, 2.24, -4.62, 2.66, 0.1)             # 瓦の下屋
    n = int(round((x1 - x0) / 0.4))
    for i in range(n):
        x = x0 + (i + 0.5) * (x1 - x0) / n
        k.slope("tile_roof_l", x - 0.08, x + 0.08, -4.99, 2.27, -4.62, 2.7, 0.1)
    k.box("wood_d", x0, x1, -4.98, -4.6, 2.66, CORNICE_Z)                 # 看板: 焦げ茶の板に、木の札と光る帯
    k.box("wood_l", x0 + 0.4, x1 - 0.4, -4.99, -4.9, 2.78, 3.32)
    k.box("indigo", x0 + 0.62, x0 + 1.14, -5.0, -4.9, 2.84, 3.26)
    _letters(k, "s", 5.0, x0 + 1.5, x1 - 0.7, 2.86, 3.28)
    for x in (da - 0.1, db + 0.1):                                       # 赤い提灯
        k.box("red_lamp", x - 0.22, x + 0.22, -4.99, -4.72, 1.24, 1.8)
        k.box("dark", x - 0.16, x + 0.16, -4.97, -4.74, 1.8, 1.92)
        k.box("dark", x - 0.16, x + 0.16, -4.97, -4.74, 1.12, 1.24)
    k.box("lamp", x0 + 0.5, x0 + 0.92, -4.98, -4.8, 0.26, 1.02)            # 置き行灯
    k.box("wood_d", x0 + 0.44, x0 + 0.98, -4.99, -4.78, PAVE_Z, 0.26)
    k.spill("s", x0 + 0.3, db, -yw)


def _vending(k, x, y=-4.6):
    """飲み物の自動販売機（正面に置く）: 光る見本の窓・色の帯・取り出し口"""
    k.box("white", x - 0.5, x + 0.5, y - 0.36, y + 0.2, PAVE_Z, 1.75)
    k.box("lamp", x - 0.38, x + 0.38, y - 0.38, y - 0.3, 0.92, 1.62)
    k.box("red", x - 0.51, x + 0.51, y - 0.37, y + 0.2, 0.46, 0.8)
    k.box("dark", x - 0.32, x + 0.32, y - 0.39, y - 0.3, 0.22, 0.42)


def _front_shutter(k, x0, x1):
    """半分シャッターの下りた店の正面: 色あせた看板、口の中の荷物、右に自動販売機"""
    yw, yb, zh, zs = -4.68, -3.8, 2.3, 1.2                               # 口の上端、シャッターの下端
    a, b = x0 + 0.36, x1 - 1.72
    _front_wall(k, "sage", x0, a, yw, yb)
    _front_wall(k, "sage", b, x1, yw + 0.3, yb)
    _pier(k, "sage", x1 - 0.26, x1, yw)
    k.box("sage", a, b, yw, yb, zh, 2.7)
    k.box("dark", a, b, yb - 0.05, yb, PAVE_Z, zh)                         # 明かりの消えた店内と、床の荷物
    k.box("wood_l", a + 0.3, a + 1.4, -4.4, yb, PAVE_Z, 0.72)
    k.box("wood", a + 0.3, a + 1.4, -4.42, yb, 0.3, 0.42)
    k.box("blue", a + 1.6, a + 2.3, -4.3, yb, PAVE_Z, 0.5)
    n = 4
    dz = (zh - zs) / n
    for i in range(n):                                                   # シャッター: 太い横の筋と、下端の板
        z = zs + i * dz
        k.box("shutter_d", a, b, yw + 0.02, yw + 0.1, z, z + dz * 0.42)
        k.box("shutter", a, b, yw - 0.02, yw + 0.1, z + dz * 0.42, z + dz)
    k.box("metal_d", a, b, yw - 0.06, yw + 0.1, zs - 0.14, zs)
    k.box("metal", a - 0.1, b + 0.1, -4.9, yw, zh, zh + 0.26)              # 巻き取りの箱
    for x in (a - 0.04, b + 0.04):
        k.box("metal", x - 0.09, x + 0.09, -4.76, yw, PAVE_Z, zh)
    if k.move:
        k.box("shade", a, b, -4.78, yw, zh - 0.13, zh)
        k.box("shade", b + 0.12, x1, -4.44, yw + 0.3, 2.4, 2.66)
    k.box("sage_d", x0, x1, -4.98, -4.6, 2.62, CORNICE_Z)                 # 色あせた看板: 枠と、はがれた跡
    k.box("faded", x0 + 0.3, x1 - 0.3, -4.99, -4.9, 2.76, 3.3)
    k.box("cream", x0 + 0.8, x0 + 2.3, -5.0, -4.9, 2.9, 3.14)
    k.box("cream", x1 - 1.6, x1 - 1.0, -5.0, -4.9, 2.76, 3.3)
    _vending(k, x1 - 0.9)
    k.spill("s", x1 - 1.4, x1 - 0.3, 4.95, 2.2)                          # 店は暗いままなので、光はその前だけ


def _front_crates(k, x0, x1):
    """斜めの正面の、2 軒の間のくぼみ: 積んだ瓶の箱と、品書きの板"""
    m = (x0 + x1) / 2
    k.box("plaster", x0, x1, -4.3, -3.7, PAVE_Z, 2.7)
    k.box("wood_d", x0, x1, -4.98, -4.6, 2.5, CORNICE_Z)
    k.box("cream", m - 0.45, m + 0.45, -5.0, -4.9, 2.74, 3.24)
    k.box("red", m - 0.2, m + 0.2, -5.0, -4.88, 2.8, 3.18)
    k.box("shade", x0, x1, -4.36, -4.3, 2.0, 2.5)
    k.box("wood", m - 0.55, m + 0.55, -4.4, -4.3, 1.22, 1.96)
    k.box("cream", m - 0.42, m + 0.42, -4.44, -4.3, 1.32, 1.86)
    for i, (role, dark) in enumerate((("yellow", "yellow_d"), ("red", "red_d"), ("yellow", "yellow_d"))):
        z, x = PAVE_Z + (i // 2) * 0.46 + (0 if i < 2 else 0), (m - 0.36, m + 0.36, m - 0.3)[i]
        k.box(role, x - 0.32, x + 0.32, -4.92, -4.4, z, z + 0.44)
        k.box(dark, x - 0.24, x + 0.24, -4.94, -4.9, z + 0.1, z + 0.26)


def _wall_yakiita(k, side, u0, u1):
    """食べ物屋の裏: 焼き板の縦張り（端は角の柱の中で止める）"""
    u0, u1 = max(u0, 0.1 - E), min(u1, E - 0.1)
    k.face("wood_d", side, BOX_WALL, u0, u1, PAVE_Z, CORNICE_Z, 0.0)
    _stripes(k, "wood", side, BOX_WALL, u0, u1, 0.1, CORNICE_Z - 0.1, 0.66, 0.17)
    k.face("conc_d", side, BOX_WALL, u0, u1, PAVE_Z, 0.3, 0.07)


def _wall_brick(k, side, u0, u1):
    """シャッターの店の裏: 緑がかった塗り壁と、れんが色の腰壁"""
    u0, u1 = max(u0, 0.1 - E), min(u1, E - 0.1)
    k.face("sage", side, BOX_WALL, u0, u1, PAVE_Z, CORNICE_Z, 0.0)
    k.face("sage_d", side, BOX_WALL, u0, u1, 3.16, CORNICE_Z, 0.03)
    k.face("rust", side, BOX_WALL, u0, u1, PAVE_Z, 1.45, 0.03)
    _boards(k, "faded", side, BOX_WALL, u0, u1, 0.2, 1.42, 0.4, 0.13)
    k.face("sage_d", side, BOX_WALL, u0, u1, 1.45, 1.6, 0.07)
    k.face("conc_d", side, BOX_WALL, u0, u1, PAVE_Z, 0.26, 0.07)


def _shop_b_back(k):
    p = BOX_WALL
    _wall_yakiita(k, "n", -E, 0)
    _door(k, "n", p + CLAD, -1.3, "wood_l", "wood", h=2.0)
    k.face("lamp", "n", p, -1.65, -0.95, 2.3, 2.46, 0.24)                # 勝手口の灯
    k.face("metal", "n", p, -3.6, -2.8, 2.2, 2.85, 0.24)                 # 換気の覆いと、上へ抜ける管
    k.face("metal_d", "n", p, -3.45, -2.95, 2.3, 2.55, 0.26)
    _pipe(k, "n", -3.2, 2.85)
    for i, role in enumerate(("yellow", "red")):                         # 瓶の箱
        k.face(role, "n", p, -4.35 + i * 0.05, -3.6 + i * 0.05, 0.06 + i * 0.44, 0.48 + i * 0.44, 0.26)
    k.face("blue", "n", p, -3.4, -2.75, PAVE_Z, 0.85, 0.26)              # ごみの缶
    k.face("metal_d", "n", p, -3.44, -2.71, 0.85, 0.97, 0.27)
    _wall_brick(k, "n", 0, E)
    _window(k, "n", p, 1.5, 1.9, 2.75, 1.5, "white_d", "dim", 1)
    _outdoor_unit(k, "n", 3.5)
    _pipe(k, "n", 2.65, role="metal_d")
    _pipe(k, "n", 4.4)
    _pilaster(k, "n", 0)


def _shop_b_west(k):
    p, m = BOX_WALL, 0.6
    k.face("plaster", "w", p, 0.1 - E, m, PAVE_Z, CORNICE_Z, 0.0)
    k.face("wood", "w", p, 0.1 - E, m, PAVE_Z, 0.8, 0.03)
    k.face("wood_d", "w", p, 0.1 - E, m, 0.8, 0.94, 0.07)
    k.face("wood_d", "w", p, 0.1 - E, m, 2.86, 3.0, 0.07)
    _window(k, "w", p, -2.9, 1.35, 2.4, 2.2, "wood_d", "glow", 3)
    k.face("wood_l", "w", p, -1.2, -0.4, 1.3, 2.3, 0.08)                 # 品書きの板
    k.face("cream", "w", p, -1.08, -0.52, 1.42, 2.18, 0.1)
    _wall_yakiita(k, "w", m, E)
    _window(k, "w", p + CLAD, 2.0, 1.75, 2.6, 1.2, "wood", bars=1)
    _outdoor_unit(k, "w", 3.6)
    _pipe(k, "w", 4.4)
    _pilaster(k, "w", m)


def _shop_b_east(k):
    p = BOX_WALL
    _wall_brick(k, "e", -E, E)
    _window(k, "e", p, -2.5, 1.9, 2.75, 2.2, "white_d", "dim", 2)
    _window(k, "e", p, 1.3, 1.9, 2.75, 1.4, "white_d", "win", 1)
    k.face("white_d", "e", p, -4.2, -3.75, 1.0, 1.7, 0.14)
    _outdoor_unit(k, "e", 2.9)
    _pipe(k, "e", 3.9, role="metal_d")
    _pilaster(k, "e", -0.2)


def build_shop_b(k, snow, layout):
    """のれんの食べ物屋とシャッターの店"""
    def front(k):
        _front_noren(k, -E, 0)
        _front_shutter(k, 0, E)

    def front_diag(k):
        _front_noren(k, -DIAG_HALF, -0.75)
        _front_crates(k, -0.75, 0.75)
        _front_shutter(k, 0.75, DIAG_HALF)

    _box_building(k, snow, layout, front, front_diag, {"n": _shop_b_back, "w": _shop_b_west, "e": _shop_b_east}, corners=("wood_d", "sage"),
                  roofs=("roof_b", "roof"), low=((-3.4, 1.4), (3.2, 2.2), (-2.0, 8.3), (3.6, 8.0)), units=(-2.6, 1.7, 3.3), units_diag=(-0.7, 1.0))


# ---------------------------------------------------------------- 改札口
def _tile_wall(k, side, u0, u1):
    """駅の壁: 白いタイルに青緑の腰壁。上は案内の帯と続く青緑の線"""
    u0, u1 = max(u0, 0.1 - E), min(u1, E - 0.1)
    k.face("white", side, BOX_WALL, u0, u1, PAVE_Z, CORNICE_Z, 0.0)
    k.face("teal", side, BOX_WALL, u0, u1, PAVE_Z, 0.95, 0.03)
    k.face("white_d", side, BOX_WALL, u0, u1, PAVE_Z, 0.3, 0.07)
    k.face("teal_d", side, BOX_WALL, u0, u1, 0.95, 1.08, 0.06)
    k.face("teal", side, BOX_WALL, u0, u1, 3.0, 3.22, 0.05)


def _station_sign(k, side, u0, u1):
    """案内の帯: 白い板に青緑の線、下の縁に明かり"""
    p = BOX_WALL
    k.face("white", side, p, u0, u1, 2.66, CORNICE_Z, 0.25)
    k.face("teal", side, p, u0, u1, 3.0, 3.22, 0.27)
    k.face("dim", side, p, u0, u1, 2.54, 2.7, 0.27)


def _front_gate(k, x0, x1):
    """改札口の正面: 左に券売機と時計、広い口に改札機、上から下がる案内板"""
    yw, yb = -4.68, -2.98
    a, b = x0 + 2.7, x1 - (2.9 if k.move else 0.42)                                           # 改札の間口
    _front_wall(k, "white", x0, a, yw, yb)
    _front_wall(k, "white", b, x1, yw, yb)
    k.box("teal", b, x1 - 0.3, yw - 0.03, yw, PAVE_Z, 0.95)
    if k.move:                                                           # 斜めは間口が広いので、右に駅員の窓口を足す
        k.box("teal_d", b, x1 - 0.3, yw - 0.05, yw, 0.95, 1.08)
        k.box("metal_d", b + 0.34, x1 - 0.5, yw - 0.06, yw, 1.2, 2.44)
        for i in range(2):
            w = (x1 - b - 1.1) / 2
            k.box("lamp", b + 0.46 + i * w, b + 0.36 + (i + 1) * w, yw - 0.09, yw, 1.32, 2.32)
        k.box("silver", b + 0.24, x1 - 0.4, yw - 0.26, yw, 1.1, 1.24)
        k.box("conc", b - 0.02, b + 0.3, -4.98, yw, PAVE_Z, 2.6)
        k.box("shade", a, b, yw - 0.02, yw + 0.1, 2.38, 2.54)
        k.box("shade", b + 0.3, x1 - 0.3, yw - 0.08, yw, PAVE_Z, 0.18)
    # 口の中: 明るい床、光る奥の壁と通路の口
    k.box("cream", a, b, -E, yb, PAVE_Z, 0.07)
    k.box("lamp", a, b, yb - 0.03, yb, 0.07, 2.7)
    k.box("glow", a, b, yb - 0.09, yb, 0.07, 1.35)
    k.box("dim", (a + b) / 2 - 0.4, (a + b) / 2 + 1.6, yb - 0.12, yb, 0.07, 2.5)
    k.box("tactile", b - 0.85, b - 0.55, -E, yb, PAVE_Z, 0.08)             # 誘導ブロック
    y0, y1, r, h = -4.6, -3.4, 0.33, 1.02                                # 改札機（手前の端の表示は、通れる = 緑、通れない = 赤）と間の扉
    n = int((b - a - 1.4) / 1.65) + 1
    xs = [a + 0.42 + i * 1.65 for i in range(n)]
    for i, x in enumerate(xs):
        k.box("silver", x - r, x + r, y0, y1, PAVE_Z, h)
        k.box("dark", x - r, x + r, y0 + 0.02, y1 - 0.02, h, h + 0.07)
        k.box("red_lamp" if i == n - 1 else "green_lamp", x - r * 0.66, x + r * 0.66, y0 - 0.04, y0 + 0.02, h - 0.52, h - 0.14)
        if k.move:
            k.box("shade", x - r, x + r, y0 - 0.02, y0, PAVE_Z, 0.18)
    for x, x2 in zip(xs, xs[1:]):
        k.box("yellow", x + r, x2 - r, y0 + 0.62, y0 + 0.7, 0.46, 0.72)
    m = (a + b) / 2                                                      # 案内板
    k.box("dark", m - 1.5, m + 1.4, yw - 0.1, yw + 0.02, 2.0, 2.54)
    k.box("yellow_lamp", m - 1.3, m + 1.2, yw - 0.13, yw, 2.1, 2.42)
    if k.move:
        k.box("shade", x0, a, yw - 0.03, yw, 2.4, 2.56)
    # 券売機 2 台（大きい画面）と、上の路線図
    k.box("teal_d", x0 + 0.36, a - 0.1, yw - 0.05, yw, PAVE_Z, 2.36)
    for x in (x0 + 0.9, x0 + 1.98):
        k.box("silver", x - 0.42, x + 0.42, yw - 0.2, yw, 0.12, 1.66)
        k.box("glass", x - 0.29, x + 0.29, yw - 0.22, yw, 0.84, 1.46)
        k.box("dark", x - 0.29, x + 0.29, yw - 0.22, yw, 0.4, 0.56)
    k.box("white", x0 + 0.5, a - 0.24, yw - 0.08, yw, 1.8, 2.24)
    # 案内の帯（夜は明かり）と大きい時計
    k.box("white", x0, x1, -4.98, -4.6, 2.66, CORNICE_Z)
    k.box("teal", x0, x1, -4.99, -4.7, 3.0, 3.22)
    k.box("dim", x0 + 1.5, x1, -5.0, -4.7, 2.54, 2.7)
    _letters(k, "s", 5.0, a + 0.9, b - 0.9, 2.86, 3.3)
    c = x0 + 0.92
    k.box("dark", c - 0.52, c + 0.52, -5.0, -4.6, 2.36, 3.4)
    k.box("white", c - 0.4, c + 0.4, -5.01, -4.9, 2.48, 3.28)
    k.box("dark", c - 0.07, c + 0.07, -5.02, -4.9, 2.86, 3.22)
    k.box("dark", c - 0.07, c + 0.32, -5.02, -4.9, 2.8, 2.93)
    _pier(k, "conc", x0, x0 + 0.3, -4.68)
    _pier(k, "conc", x1 - 0.3, x1, -4.68)
    k.spill("s", a, b, -yw, 3.2)


def _gate_back(k):
    """背面: ホームへ上がる口（明かりのついた突き当たりと段）、ガラスブロックの窓"""
    p, u0, u1, zs = BOX_WALL, 0.9, 3.5, 2.4
    _tile_wall(k, "n", -E, E)
    _station_sign(k, "n", -0.3, 4.66)
    k.face("metal_d", "n", p, u0 - 0.17, u1 + 0.17, PAVE_Z, zs + 0.14, 0.06)
    k.face("lamp", "n", p, u0, u1, 0.9, zs, 0.08)
    k.face("cream_d", "n", p, u0, u1, PAVE_Z, 0.9, 0.08)
    for i in range(3):                                                   # 奥へ上がる段
        z = PAVE_Z + (i + 1) * 0.29
        k.face("cream", "n", p, u0, u1, z - 0.1, z, 0.27 - i * 0.06)
        k.face("metal_d", "n", p, u0, u1, z - 0.29, z - 0.1, 0.25 - i * 0.06)
    for u in (u0 + 0.05, u1 - 0.05):                                      # 手すり
        k.face("silver", "n", p, u - 0.06, u + 0.06, 0.3, 1.5, 0.26)
    k.face("white_d", "n", p, -4.3, -1.3, 1.3, 2.62, 0.05)                 # ガラスブロック（白い目地が 1px 残る大きさで割る）
    for i in range(4):
        for j in range(2):
            k.face("win", "n", p, -4.14 + i * 0.71, -3.6 + i * 0.71, 1.44 + j * 0.57, 1.88 + j * 0.57, 0.07)
    _pipe(k, "n", -4.5, role="metal_d")
    _pilaster(k, "n", -0.6)
    k.spill("n", u0, u1, p, 2.2)


def _gate_west(k):
    """西の側面: 掲示の枠・ベンチ・室外機"""
    p = BOX_WALL
    _tile_wall(k, "w", -E, E)
    for u, role in ((-3.2, "orange"), (-1.5, "blue")):
        k.face("metal_d", "w", p, u - 0.68, u + 0.68, 1.2, 2.6, 0.06)
        k.face("white", "w", p, u - 0.54, u + 0.54, 1.32, 2.48, 0.08)
        k.face(role, "w", p, u - 0.54, u + 0.54, 1.76, 2.48, 0.1)
    k.face("wood_l", "w", p, -3.9, -0.8, 0.5, 0.64, 0.27)                 # ベンチ
    for u in (-3.6, -1.1):
        k.face("metal_d", "w", p, u - 0.08, u + 0.08, PAVE_Z, 0.5, 0.24)
    _window(k, "w", p, 1.6, 1.75, 2.6, 1.7, "metal_d", "win", 1)
    _outdoor_unit(k, "w", 3.5)
    _pipe(k, "w", 4.4)
    _pilaster(k, "w", 0.2)


def _gate_east(k):
    """東の側面: 正面から回り込む案内の帯と、駅員の窓口"""
    p = BOX_WALL
    _tile_wall(k, "e", -E, E)
    _station_sign(k, "e", -E, 0.4)
    _window(k, "e", p, -2.6, 1.25, 2.4, 2.9, "metal_d", "lamp", 2)
    k.face("silver", "e", p, -4.2, -1.0, 1.02, 1.16, 0.24)                # 窓口の台
    _window(k, "e", p, 2.0, 1.75, 2.6, 1.4, "metal_d", "win", 1)
    k.face("metal", "e", p, 3.3, 4.2, 1.3, 2.3, 0.12)                    # 配電の箱
    k.face("metal_d", "e", p, 3.42, 4.08, 1.9, 2.1, 0.14)
    _pipe(k, "e", 3.75, 2.3, role="metal")
    _pilaster(k, "e", 0.4)
    k.spill("e", -4.1, -1.2, p, 1.8)


def build_gate(k, snow, layout):
    """改札口"""
    _box_building(k, snow, layout, lambda k: _front_gate(k, -E, E), lambda k: _front_gate(k, -DIAG_HALF, DIAG_HALF),
                  {"n": _gate_back, "w": _gate_west, "e": _gate_east}, core=2.02, corners=("conc", "conc"), roofs=("roof", "roof"), ridge=False,
                  low=((-3.6, 1.6), (3.4, 1.9), (0.6, 8.2), (3.6, 7.8)), units=(-1.4, 0.4), units_diag=(-0.6, 1.1))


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


def _bike(k, x, y, role, basket, snow=False):
    """自転車 1 台（前輪は +y）: 2 つの輪・太い車体・サドル・ハンドルだけ。snow は、上を向く部品に雪を載せる（屋根なしの雪の絵）"""
    s, d = BIKE, 0.56 * BIKE
    _wheel(k, x, y - d, 0.4 * s, 0.14, 0.11 * s)
    _wheel(k, x, y + d, 0.4 * s, 0.14, 0.11 * s)
    k.box(role, x - 0.12, x + 0.12, y - d, y + d * 0.8, 0.42 * s, 0.6 * s)
    k.box(role, x - 0.12, x + 0.12, y + d * 0.62, y + d * 0.95, 0.42 * s, 1.02 * s)
    k.box(role, x - 0.12, x + 0.12, y - d * 0.5, y - d * 0.2, 0.55 * s, 0.86 * s)
    k.box("tyre", x - 0.16, x + 0.16, y - d * 0.75, y - d * 0.05, 0.86 * s, 0.98 * s)
    top = "cap" if snow else "metal"                                     # 雪は形を変えずに載せる（厚くすると、後ろの台の明かりの線を隠して夜に点線になる）
    k.box(top, x - 0.34, x + 0.34, y + d * 0.68, y + d * 0.9, 1.0 * s, 1.1 * s)
    if basket:
        k.box("wood_l", x - 0.26, x + 0.26, y + d * 1.0, y + d * 1.55, 0.72 * s, (0.9 if snow else 0.98) * s)
    if snow:
        k.box("cap", x - 0.17, x + 0.17, y - d * 0.77, y - d * 0.03, 0.96 * s, 1.07 * s)     # サドル
        if basket:
            k.box("cap", x - 0.26, x + 0.26, y + d * 1.0, y + d * 1.55, 0.9 * s, 0.98 * s)   # かごの中


BIKE_COLORS = ("red", "white", "blue", "silver", "orange", "teal")


def _bike_row(k, us, y, skip=(), shift=0, tilt=0, snow=False, ruts=False):
    """x に並ぶ自転車（前輪は +y）。us は並ぶ位置、y は車体の中心、skip は空き、tilt は斜めに停める角度（度）、
    ruts は雪の床に残るタイヤの跡（後輪の後ろ。長さは 1 台ごとに変える）"""
    outer = k.move or (lambda p: p)
    keep = k.move
    c, d = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    for i, u in enumerate(us):
        if i not in skip:
            k.move = lambda p, u=u: outer(Vector((u + p[0] * c - p[1] * d, y + p[0] * d + p[1] * c, p[2])))
            _bike(k, 0, 0, BIKE_COLORS[(i + shift) % 6], i % 2 == 0, snow)
            if ruts:
                k.box("rut", -0.08, 0.08, -1.75 - 0.3 * (i * 2 % 3), -1.1, 0, PAVE_Z + 0.012)
    k.move = keep


def _bikes(k, side, us, skip=(), shift=0, inset=1.9, tilt=0):
    """面 side（s・n・w・e）に前後を向けて並ぶ自転車の列。us は面に沿う位置、inset は升の辺から車体の中心まで、tilt は斜めに停める角度（度）"""
    outer = k.move
    turn = {"s": lambda x, y: (x, y), "n": lambda x, y: (-x, -y), "e": lambda x, y: (-y, x), "w": lambda x, y: (y, -x)}[side]

    def move(p):
        q = Vector((*turn(p[0], p[1]), p[2]))
        return outer(q) if outer else q

    k.move = move
    _bike_row(k, us, -E + inset, skip, shift, tilt)
    a, b = min(us) - 0.6, max(us) + 0.6
    k.box("metal", a, b, -E + inset + 1.72, -E + inset + 1.86, 0.5, 0.68)    # 前輪を挟む台
    k.box("line", a, b, -E + 0.36, -E + 0.6, PAVE_Z, PAVE_Z + 0.01)        # 区画の白線
    k.move = outer


def _shed_front(k, side, u0, u1, ends=()):
    """駐輪場の開いた面: 細い鉄の柱・軒下の明かり・青い案内の札。ends は両端をふさぐ壁の範囲"""
    def f(role, a, b, z0, z1, out, back=0.02):
        if side == "d":                                                  # 斜めの正面（k.move で長い辺へ移す）
            k.box(role, a, b, -(E - 0.28 + out), -(E - 0.28 - back), z0, z1)
        else:
            k.face(role, side, BOX_WALL, a, b, z0, z1, out, back)

    for a, b in ends:                                                    # 端の壁: 腰から下はコンクリート、上は明るい板と札
        f("white_d", a, b, PAVE_Z, CORNICE_Z, 0.0, 0.2)
        f("conc_d", a, b, PAVE_Z, 0.8, 0.08)
        m, w = (a + b) / 2, min(0.62, (b - a) / 2 - 0.1)
        f("indigo", m - w, m + w, 1.45, 2.65, 0.12)
        f("white", m - w * 0.55, m + w * 0.55, 1.7, 2.4, 0.14)
    f("metal_d", u0, u1, 3.2, CORNICE_Z, 0.26, 0.1)                       # 軒の下の鼻隠しと、その下の明かり
    f("dim", u0 + 0.3, u1 - 0.3, 3.0, 3.2, 0.24, 0.1)                     # 白（lamp）で光らせると、夜の場面でこの線だけ目を引く（#1419）


def build_bicycle(k, snow, layout):
    """屋根つきの駐輪場。箱の外形の屋根と角の柱の下に、自転車の列と、奥をふさぐ波板の壁"""
    _box_floor(k, layout, snow)
    if snow:                                                             # 開いた面から吹き込んだ雪。屋根の下の奥はれんがのまま
        for side in {4: "", 5: "w", 6: "wn", 7: "n"}[layout] if _is_diag(layout) else _near(layout):
            _drift(k, side, corner=_is_diag(layout))
        if layout == 4:
            k.move = _diag_front
            _drift(k, "s", DIAG_HALF)
            k.move = None
    _box_roof(k, layout, snow, roofs=("roof_c", "roof_c"), ridge=False, seam=0.7, units=(), units_diag=(),
              low=((-3.4, 1.5), (3.4, 1.9), (0.2, 8.2)), low_diag=((-2.6, 1.3), (2.5, 1.2)))
    k.lift = 0.12                                                        # 屋根の陰の自転車が沈みすぎないように
    w = BOX_WALL - 0.02
    if _is_diag(layout):
        if layout == 4:                                                  # 奥（短い 2 辺）は壁、長い辺が開く
            for side, u0, u1 in (("n", -w, w - 0.8), ("w", 0.8 - w, w)):
                k.face("shutter", side, w - 0.1, u0, u1, PAVE_Z, CORNICE_Z, 0.1)
                _stripes_in(k, side, w - 0.12, u0 + 0.9, u1 - 0.9)
            k.move, k.spill_turn, k.spill_shift, k.spill_half = _diag_front, 45, E, DIAG_HALF
            _bikes(k, "s", [(i - 2.5) * 1.45 for i in range(6)], (4,), 0, 1.9, -42)
            _shed_front(k, "d", -DIAG_HALF, DIAG_HALF, ((-DIAG_HALF, -4.7), (4.7, DIAG_HALF)))
            for x in (-DIAG_HALF, -4.7, 4.36, DIAG_HALF - 0.36):
                k.box("conc", x, x + 0.36, -5.0, -4.66, PAVE_Z, CORNICE_Z)
            _diag_ends(k)
            k.spill("s", -4.4, 4.4, 3.4, 3.4)
            k.move = None
        else:                                                            # 長い辺が壁、短い 2 辺が開く
            k.move = _diag_front
            k.box("shutter", 0.5 - DIAG_HALF, DIAG_HALF - 0.5, 0.2 - E, 0.3 - E, PAVE_Z, CORNICE_Z)
            for i in range(24):
                x = (i - 11.5) * 0.53
                k.box("shutter_d", x - 0.09, x + 0.09, 0.28 - E, 0.35 - E, 0.1, CORNICE_Z)
            k.move = None
            for side in {5: "n", 7: "w"}.get(layout, ""):                # 画面の奥になる短い辺もふさぐ
                k.face("shutter", side, w - 0.1, -w, w, PAVE_Z, CORNICE_Z, 0.1)
                _stripes_in(k, side, w - 0.12)
            _bikes(k, "w", [-(-1.5 + i * 1.45) for i in range(4)][::-1], (1,), 1, 1.7)
            _bikes(k, "n", [-(1.3 - i * 1.45) for i in range(3)], (), 3, 1.7)
            if layout != 7:
                _shed_front(k, "w", -E + 0.1, E - 0.1, ((-E + 0.2, -2.6),))
            if layout != 5:
                _shed_front(k, "n", -E + 0.1, E - 0.1, ((2.5, E - 0.2),))
            for x, y in ((-1, 1), (-1, -1), (1, 1)):
                _corner(k, x, y)
            _pilaster(k, "w", -2.5)
            _pilaster(k, "n", 2.4)
            k.spill("w", -2.4, 4.6, 3.2, 3.6)
            k.spill("n", -4.6, 2.3, 3.2, 3.6)
        return
    # 縦横: 列は x に並ぶ。奥の 2 面は波板の壁、手前の 2 面が開く
    near = _near(layout)
    for side in "nw" if layout == 0 else "ne":
        k.face("shutter", side, w - 0.1, -w, w, PAVE_Z, CORNICE_Z, 0.1)
        _stripes_in(k, side, w - 0.12)
    us = [(i - 2.5) * 1.45 for i in range(6)]
    _bikes(k, "s", us, (4,), 0, 2.0)
    outer, k.move = k.move, lambda p: Vector((p[0], p[1] + 5.4, p[2]))     # 奥の列（向きは手前と同じ）
    _bikes(k, "s", us, (1,), 2, 2.0)
    k.move = outer
    for side in near:
        _shed_front(k, side, -E + 0.1, E - 0.1)
        _pilaster(k, side, 0, 0.26)
        k.spill(side, -4.6, 4.6, 2.6, 4.4)
    for x in (-1, 1):
        for y in (-1, 1):
            _corner(k, x, y)


def _stripes_in(k, side, plane, u0=-E, u1=E):
    """奥の壁の内側の、波板の筋（u0〜u1 の間）"""
    for i in range(18):
        u = -4.5 + i * 0.53
        if not u0 < u < u1:
            continue
        a, b = (plane - 0.05, plane + 0.02)
        k.box("shutter_d", *((u - 0.09, u + 0.09, a, b) if side == "n" else (-b, -a, u - 0.09, u + 0.09) if side == "w" else (a, b, u - 0.09, u + 0.09)), 0.1, CORNICE_Z)


def _rack(k, x0, x1, y, glow, snow, w=0.05, low=0.44):
    """前輪を挟む台（y が中心）と脚・台の下の縁に沿う 1px の明かり。glow は明かりを付ける側（-1 = -y、1 = +y）、
    w は明かりの出（台が画面の縦に向く配置では、明かりの上の面しか見えないので、1px 分の幅が要る）、
    low は明かりの下端（奥の辺の台は後ろに床が無く、下の縁の半透明の画素が捨てられて点線になるので、その分下げる）"""
    k.box("metal", x0, x1, y - 0.075, y + 0.075, 0.5, 0.76)
    k.box("glow", x0 + 0.2, x1 - 0.2, *sorted((y + glow * 0.065, y + glow * (0.065 + w))), low, 0.56)
    for x in (x0 + 0.1, (x0 + x1) / 2, x1 - 0.1):
        k.box("metal", x - 0.09, x + 0.09, y - 0.075, y + 0.075, PAVE_Z, 0.6)
    if snow:
        k.box("cap", x0, x1, y - 0.075, y + 0.075, 0.76, 0.86)


def _low_lamp(k, x, y, snow):
    """隅の低い灯と、まわりの丸い光（背の高い灯は高架の床に当たる）"""
    k.box("metal_d", x - 0.15, x + 0.15, y - 0.15, y + 0.15, PAVE_Z, 0.7)
    top = 1.17 if snow else 1.05
    k.box("lamp", x - 0.15, x + 0.15, y - 0.15, y + 0.15, 0.7, top)
    if snow:                                                             # 白い頭が雪に溶けないよう、暗い笠を載せる
        k.box("metal_d", x - 0.17, x + 0.17, y - 0.17, y + 0.17, top, top + 0.1)
    k.spill("o", x, y, 0.0, 2.6, 9.0)


def build_bicycle_open(k, snow, layout):
    """屋根なしの駐輪場（#1399）。舗装の上に自転車の列と台、隅に低い灯。屋根が無いので、雪の絵は床と自転車に雪が積もる"""
    if snow:
        k.box("snow_ground", -E, E, -E, E, 0, PAVE_Z)
    else:
        _pavement(k, layout % 4, 0.22)             # 床が広く見えるので、目地の濃さを歩道にそろえる
    if _is_diag(layout):
        # 升の半分の三角の側だけに置く。台の両側から停める: 長い辺の側に 1 列、奥の角の側に 1〜2 台
        k.move, k.spill_turn, k.spill_shift, k.spill_half = _diag_front, 45, E, DIAG_HALF
        k.spill_fade = 0.9
        # （列が画面の縦になる向きでも 1 台ずつ見えるよう、間隔は縦横より広い）
        # d は長い辺からの奥行き（手前の列・台・奥の列）。4・6 は台を帯の中央に置き、交互に並べたときに台と明かりの線を同じ行にする。
        # 5・7 は高架の床が帯の中央の半分（d = 1.7〜5.2）を隠すので、奥の 2 台は床に隠れきる所まで寄せる（車輪の端だけが床の縁に残らない）
        d = (1.4, 2.75, 4.0) if layout in (5, 7) else (1.9, DIAG_HALF / 2, 5.0)
        _bike_row(k, [(i - 2) * 1.85 - 0.35 for i in range(5)], d[0] - E, (3,), 0, -42, snow, snow)
        k.no_shadow = layout == 7                  # 床に隠れた 2 台の影だけが、床の右の縁の外に残る（影は画面の右へ落ちる）
        _bike_row(k, (0.1, -1.55) if layout in (5, 7) else (-0.3,), d[2] - E, (), 5, 138, snow)   # 4・6 は角が狭いので 1 台
        k.no_shadow = False
        _rack(k, -3.5, 3.5, d[1] - E, 1 if layout == 6 else -1, snow, 0.1 if layout in (5, 7) else 0.05, 0.48)
        if not snow:
            k.box("line_lit", -5.6, 5.6, -E + 0.18, -E + 0.4, PAVE_Z, PAVE_Z + 0.02)
        # 灯は長い辺の両端。画面の手前の端には置かない（縦横と同じ理由）。奥の角にも置かない（並べると、隣のマスの端の灯と
        # 1px ずれて重なり、折れたり固まったりして見える）
        for x in {4: (-6.5, 6.5), 5: (6.5,), 6: (-6.5, 6.5), 7: (-6.5,)}[layout]:
            _low_lamp(k, x, 0.3 - E, snow)
        k.move = None
        return
    us = [(i - 2.5) * 1.45 for i in range(6)]
    for row, y in enumerate((-2.6, 3.025)):        # 奥の列は、車輪の下端も高架の床に隠れる所まで奥へ（手前だと黒い点が床の縁に並ぶ）。
        # 列の間は画面でちょうど 18 行（奥と手前の台・車輪が同じ画素の並びになる）
        skip = ((4,), (1,))[row]                   # 空き
        _bike_row(k, us, y, skip, row * 2, 0, snow, snow)
        _rack(k, -4.4, 4.4, y + 1.825, -1, snow, low=(0.44, 0.35)[row])
        if not snow:
            k.box("line", -4.6, 4.6, y - 1.95, y - 1.77, PAVE_Z, PAVE_Z + 0.01)   # 区画の白線
    # 手前の灯は列の画面の奥の端に置く: 光の輪が隣のマスへ出るので、後から描かれる手前のマスの側に置くと、輪がマスの境でまっすぐ切れる
    for x, y in ((-4.7, 4.7), (4.7, 4.7), (4.7 if layout == 1 else -4.7, -4.7)):
        _low_lamp(k, x, y, snow)


# ---------------------------------------------------------------- 描画
# こぼれる光の濃さの倍率。昼は灰色の半透明が残るので、草・雪の上で汚れに見えない濃さまで薄くする（雪は地が明るく目立つ）
SPILL_SUMMER, SPILL_SNOW = 0.8, 0.4


CENTER_Y = GROUND_CY + BUILDING_DROP + BOX_DROP   # タイルの中心を置く、セルの行


def _ground_ids(obs, path):
    """描いた絵のセルで、(地面が見えている画素, 物も地面も無い画素)。obs の材質を差し替えるので、絵を描いた後に呼ぶ"""
    scene = bpy.context.scene
    saved = scene.render.filter_size, scene.eevee.taa_render_samples
    scene.render.filter_size, scene.eevee.taa_render_samples = 0.01, 1
    for ob in obs:
        ob.data.materials[0] = material("viaduct_id_ground" if ob["ground"] else "viaduct_id_other", (0, 0, 0), emit=0.0)
    m = bpy.data.materials["viaduct_id_ground"].node_tree.nodes["Principled BSDF"]
    m.inputs["Emission Color"].default_value, m.inputs["Emission Strength"].default_value = (1, 1, 1, 1), 1.0
    ids = load_rgba8(render_cell(os.path.basename(path)[:-4] + "_ids")).copy()
    scene.render.filter_size, scene.eevee.taa_render_samples = saved
    return (ids[..., 3] >= 128) & (ids[..., 0] >= 200), ids[..., 3] < 128


SHADOW_FADE = 8                # 雪の向き 5 で、影を薄める幅（床の長い辺からの画素）


def _fade_shadow(im, ground):
    """雪の向き 5 の床の影を、長い辺（画面の右の縦の端）へ向けて雪の色まで薄める。影は右へ落ちるので、そのままだと床の端で
    縦 1 本にそろって切れ、灰色の縁に見える。雪の粒（影より明るい画素）は変えない"""
    snow = np.array([int(SNOW_GROUND_SCREEN[i:i + 2], 16) for i in (1, 3, 5)])
    edge = 64 * SCALE - BUILDING_OFFSET[0]                                # 床の右の端の次の列
    near = np.clip(1 - (edge - 1 - np.arange(CELL)) / (SHADOW_FADE * SCALE), 0, 1)[None, :, None]
    rgb = im[..., :3].astype(float)
    dark = ground & (im[..., 3] > 0) & (rgb.sum(-1) < snow.sum() - 24)
    im[..., :3][dark] = np.round(rgb + (snow - rgb) * near)[dark]


def _fit_ground(path, ids, snow, layout, floor=None):
    """屋根なしの絵の床を、本体の地面の菱形ちょうどにする。斜めは、建物の三角の外（_corner_part）に床だけの絵（floor）を写す。
    手順: 中で透明に残る画素（輪郭の半透明を
    捨てた所）は舗装か雪の色で埋め、外へ出た床は消す（立っている物は残す）。床は升の全面に描いてから切るので、三角の長い辺に半透明の縁は出ない。
    (埋めた画素（_spill_layer が舗装として扱う）, 床だけの絵を写した画素) を返す。斜めは、菱形の外へ出た車輪の輪郭の、捨てられて点線になった画素を、隣の暗い画素の色で埋める"""
    im, mask, want = load_rgba8(path).copy(), _read_mask(path), _ground_part(layout)
    if _is_diag(layout):
        src = im.copy()
        for r, c in zip(*np.nonzero(~want & ~ids[0] & ~ids[1] & (im[..., 3] == 0))):
            near = src[r - 1:r + 2, c - 1:c + 2].reshape(-1, 4)
            near = near[(near[:, 3] > 0) & (near[:, :3].max(1) < 80)]
            if len(near):
                im[r, c] = near[near[:, :3].sum(1).argmin()]
    rest = _corner_part(layout)
    gap = (want | rest) & (im[..., 3] == 0)
    h = SNOW_GROUND_SCREEN if snow else PAVING_UNDER["brick"]
    im[gap] = [int(h[i:i + 2], 16) for i in (1, 3, 5)] + [255]
    if snow and layout == 5:
        _fade_shadow(im, want & ids[0])
    keep = rest
    if rest.any():                                      # 建物の無い半分は影の無い床（自転車の影が点に残る）
        keep = rest & ids[0] & (floor[..., 3] > 0)          # 描画の菱形の外の下の縁は、上で舗装の色に埋めてある
        im[keep], mask[keep] = floor[keep], 0
    out = ~(want | rest) & ids[0]
    im[out], mask[out] = 0, 0
    save_rgba(path, im)
    _save_mask(path, mask, im)
    return gap, keep


def _spill_layer(k, ids, layout, path, snow, edge):
    """足元へこぼれる光だけの絵（手前の絵 frontimage にする）。色と段の混ぜ方は歩道の街灯（#1182）と同じ
    （cells の put_glow・dither_alpha）。タイルの中は舗装の見えている画素だけ、外は正面の側へこぼれた分だけに載せる。
    ids は _ground_ids の戻り値、edge は _fit_outline・_fit_ground が埋めた画素（舗装として扱う。除くと手前の辺に沿って暗い点線が残る）"""
    drawn = load_rgba8(path)[..., 3] > 0
    ground = ids[0] & drawn
    yy, xx = np.mgrid[0:CELL, 0:CELL] + 0.5
    s, q = (xx - CELL / 2) / (CELL / 40), (yy - CENTER_Y) / (CELL / 80)     # x + y、x − y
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
            u = y if side in "ew" else x
            d = {"s": -y, "n": y, "e": x, "w": -x}[side] - plane
            spread = np.clip(d, 0, None) * 0.25             # 離れるほど少し広がる
            off = np.clip(np.maximum(u0 - spread - u, u - u1 - spread), -0.5, 0.5)
            f = np.clip(d / reach, 0, 1)
            one = np.where((d > 0) & (np.abs(u) <= k.spill_half), (0.5 + 0.5 * np.cos(math.pi * f)) * (0.5 - off), 0) * peak
        v = np.maximum(v, one)
    if k.spill_fade:
        v *= np.clip(1 + (y + E) / k.spill_fade, 0, 1)
    v[~(ground | edge | ~drawn)] = 0
    v *= SPILL_SNOW if snow else SPILL_SUMMER
    alpha = dither_alpha(v)
    out = np.zeros((CELL, CELL, 4), np.uint8)
    put_glow(out, alpha, alpha > 0)
    return out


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


BUILDERS = {"shop_a": build_shop_a, "shop_b": build_shop_b, "gate": build_gate, "bicycle": build_bicycle, "bicycle_open": build_bicycle_open}


def _check_height(k, kind, snow):
    """外形より高い部品（高架の床に刺さる）があれば止める"""
    tall = {id(g) for g in k.tall}
    z, role = max((max(v[2] for v in g[0]), role) for role, geos in [*k.parts.items(), *k.shadowless.items()] for g in geos if id(g) not in tall)
    if z / PX > BOX_PX + 1e-6:
        raise ValueError(f"{kind} {'雪' if snow else '夏'}: {role} の高さ {z / PX:.2f}px が上限 {BOX_PX}px を超える")


def viaduct_sheet(sheet, work, kind):
    """高架下の建物のシート（kind は BUILDERS のキー）。work は途中のセルを置くディレクトリ"""
    set_anchor(CENTER_Y)
    base = os.path.basename(sheet)[:-4]
    layouts = VIADUCT_LAYOUTS[kind]
    cells, lights = {}, {}
    for si, snow in enumerate((False, True)):
        for layout in range(layouts):
            row = si * VIADUCT_SNOW_ROW
            if kind in ("bicycle", "bicycle_open") and layout in (2, 3):   # 列の並びは 180 度回しても同じ
                cells[(row, layout)] = cells[(row, layout - 2)]
                lights[(VIADUCT_LIGHT_ROW + row, layout)] = lights[(VIADUCT_LIGHT_ROW + row, layout - 2)]
                continue
            clear_models()
            k = Kit()
            BUILDERS[kind](k, snow, layout)
            _check_height(k, kind, snow)
            obs = k.objects()
            for ob in obs:
                ob.rotation_euler.z = math.radians(90 * (layout % 4))
            path = cells[(row, layout)] = _render(f"{base}_l{layout}_{'snow' if snow else 'summer'}_b", obs)
            floor = _floor_only(f"{base}_l{layout}_{'snow' if snow else 'summer'}_floor", obs)
            ids = _ground_ids(obs, path)                # obs の材質を差し替えるので、床だけの絵はこの前に描く
            if kind == "bicycle_open":
                edge, copied = _fit_ground(path, ids, snow, layout, floor)
            else:
                edge, copied = _fit_outline(path, layout, snow, floor)
            lights[(VIADUCT_LIGHT_ROW + row, layout)] = _spill_layer(k, ids, layout, path, snow, edge)
            _lay_paving(f"{base}_l{layout}_{'snow' if snow else 'summer'}_pave", path, obs, floor, os.path.dirname(sheet), edge, copied, raise_back=False)   # 外形（#1355）の外へは出さない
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
