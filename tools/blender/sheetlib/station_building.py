"""都市の駅の建物（building の extension。AMI の ami_rail_station_*。#1455）のシート。
glass = ガラスの箱形（2×1）・vault = 大屋根（2×1）・colonnade = 庇と列柱（1×1）。文字の看板は付けず、駅のほかの施設にも見える建物にする。

モデルは正面を -y（南）、線路の側を +y に置いて作り、向き（layout）の回しは頂点に焼く（0 = 正面が南・1 = 東・2 = 北・3 = 西。車庫・木造の駅舎と同じ）。
2 マスの建物は 1 つの絵に描いてから、見えている物の位置（世界座標）でマスに分ける。描いた画素がどれか 1 つのマスにだけ入るので、
重ねると元の 1 枚に戻る（継ぎ目が出ない）。

壁・窓・屋根は、階の高さを渡す部品に分けてある。階数の多い建物は、storeys に渡す階の高さの並びを増やし、flat_roof の高さを上げて作る。

    storeys       面の階を下から順に塗る（塗り方は glass_storey・panel_storey・shop_storey など (k, side, plane, u0, u1, z0, z1) の関数）
    piers・band   面を縦に通る柱型・横に回る帯
    canopy        庇（縁・上の面・軒下の灯）
    flat_roof     パラペットのある平らな屋根    Vault   弧の屋根    hip_roof   頂部が明かり取りの寄せ棟

シートの並び（tools/blender/sheet_rows.py の STATION_BUILDING_*）: 列 = 向き順のマス、行 0・1 = 夏・雪（奥の絵）、
行 2・3 = 夏・雪の足元へこぼれる光（手前の絵。半透明）。右端の列の行 0・1 はアイコン・カーソル（ここでは空けておく）。
"""
import math
import os

import bpy
import level_greys
import numpy as np
import shared_parts
from mathutils import Vector

from sheet_rows import (STATION_BUILDING_COLS, STATION_BUILDING_LAYOUTS, STATION_BUILDING_LIGHT_ROW, STATION_BUILDING_LIT,
                        STATION_BUILDING_ROWS, STATION_BUILDING_SIZES, station_building_cell, station_building_tiles)

from . import tile_paving, viaduct as V
from .cells import ROAD_CY, _read_mask, apply_special, cut_alpha, dither_alpha, finalize, load_rgba8, put_glow, render_cell, save_rgba
from .core import CELL, ONLY, PX_PER_UNIT, SCALE, TRANSPARENT, clear_models, material, merge, mesh_object, noisy_material, set_anchor
from .depot import BUILDING_DROP, building_ground
from .station_parts import asked
from .vegetation import _blob_geo

E, PZ, PX = V.E, V.PAVE_Z, V.PX        # タイルの辺の半分・舗装の上面・画面の 1px（pak128）に当たる高さ
CY = ROAD_CY + BUILDING_DROP           # 1 マスのときのタイルの中心の行（舗装を、隣の歩道の絵と同じ端数で描く）
TOP_PX = 56                            # 地面からの高さの上限（pak128 の px）
UX, UY = PX_PER_UNIT * math.sqrt(.5), PX_PER_UNIT * math.sqrt(.5) / 2   # 1 単位の画素（横・縦）

# ---------------------------------------------------------------- 色（役 → (画面の色に近い値, 自分で光る割合)）
LIFT = 0.16                            # 日陰になる東の面の色が沈みすぎないように底上げする分
TONES = {
    "st_white": ("#e8ebed", 0.26), "st_wall": ("#d2d4d6", 0.26), "st_core": ("#bcc0c2", LIFT), "st_joint": ("#a4aaad", 0.26),
    "st_base": ("#7e8285", LIFT), "st_frame": ("#dfe3e4", LIFT), "st_dark": ("#4a5359", LIFT), "st_teal": ("#2a8b8c", LIFT),
    "st_sky": ("#9fb9c6", 0.30), "st_sky_l": ("#c6d8e0", 0.35), "st_pane": ("#7d96a3", 0.30), "st_spandrel": ("#6f8896", 0.30),      # 空を映すガラス（夜は灯らない）
    "st_roof": ("#8c9299", 0.0), "st_roof_seam": ("#6b7279", LIFT), "st_canopy": ("#8c9299", 0.30),
    "st_unit": ("#c3c7c9", LIFT), "st_unit_d": ("#6d757a", LIFT), "st_rim_snow": ("#9aa0a6", 0.2),
    "st_leaf_d": ("#35602c", LIFT), "st_leaf": ("#5c8b3b", LIFT), "st_leaf_l": ("#86ab55", LIFT), "st_leaf_snow": ("#eef0f8", 0.3),
    "st_stone": ("#a9a69c", LIFT), "st_wood": ("#9a6d45", LIFT), "st_tactile": ("#cdaf45", 0.35),
    "st_path": ("#b9bfd0", 0.32),                                # 雪かきした通り道（庇の影で黒い穴に見えないように底上げする）
}
_SKY, _FOLDED = shared_parts.STATION_SKYLIGHT, shared_parts.STATION_FOLDED
LINEAR = {     # 都市型の上屋（#1451）の屋根と同じ値
    "sk_roof": (_SKY["face"], 0), "sk_rib": (_SKY["rib"], 0), "sk_edge": (_SKY["edge"], 0), "sk_glass": (_SKY["glass"], 0),
    "sk_glass_snow": (_SKY["glass_snow"], 0),
    "fo_roof": (_FOLDED["face"], 0), "fo_rib": (_FOLDED["rib"], 0),
}
GROUND_ROLES = (*V.GROUND_ROLES, "st_tactile", "st_path")
# 庇の雪（#1489）: 建物の影に入る向きでも雪に見えるように、屋根の雪より色を下げて底上げを増やす（日なたの明るさはほぼ同じ）
SNOWS = {"st_canopy_snow": ((0.361, 0.361, 0.420), 1.62)}


def _material(role):
    if role in SNOWS:
        rgb, emit = SNOWS[role]
        lo, hi = (tuple(v * (1 + a) for v in rgb) for a in (-V.ROOF_SNOW_AMP, V.ROOF_SNOW_AMP))
        return noisy_material(f"station_{role}", lo, hi, scale=6.0, rough=0.9, emit=emit, world=True)
    if role in TONES:
        rgb, emit = TONES[role]
        return material(f"station_{role}", V._lin(rgb), rough=0.85, emit=emit)
    rgb, emit = LINEAR[role]
    return material(f"station_{role}", rgb, rough=0.75, emit=emit)


# ---------------------------------------------------------------- 形をためる物
class Kit(V.Kit):
    """向きの回しを頂点に焼き込む Kit（舗装・雪の模様を、回さない隣の絵とそろえる）。layout = 向き、tiles = 向き 0 の (横, 縦) のマスの数"""

    def __init__(self, layout, tiles, snow):
        super().__init__()
        self.layout, self.tiles, self.snow = layout, tiles, snow

    def turn(self, x, y):
        for _ in range(self.layout):
            x, y = -y, x
        return x, y

    def quad(self, role, side, plane, pts, out):
        """面 side に載る薄い多角形（pts は (u, z)）"""
        d = plane + out
        at = {"s": lambda u: (u, -d), "n": lambda u: (u, d), "e": lambda u: (d, u), "w": lambda u: (-d, u)}[side]
        self.add(role, ([Vector((*at(u), z)) for u, z in pts], [tuple(range(len(pts)))]))

    def objects(self):
        extra = {r: self.parts.pop(r) for r in list(self.parts) if r in TONES or r in LINEAR or r in SNOWS}
        obs = super().objects()
        for role, geos in extra.items():
            ob = mesh_object(f"station_{role}", *merge(geos), _material(role))
            ob["ground"] = role in GROUND_ROLES
            obs.append(ob)
        for ob in obs:
            for v in ob.data.vertices:
                v.co.x, v.co.y = self.turn(v.co.x, v.co.y)
            ob.data.update()
        return obs

    def top(self):
        """いちばん高い部品の (高さ px, 役)"""
        z, role = max((max(v[2] for v in g[0]), r) for r, gs in self.parts.items() for g in gs)
        return z / PX, role


def centres(tiles, layout):
    """マスの中心の世界座標を、シートの列の順（地図の y、x の小さい順。地図の y は世界の -y）に並べる。tiles = 向き 0 の (横, 縦) のマスの数"""
    out = []
    for i in range(tiles[0]):
        for j in range(tiles[1]):
            x, y = (2 * i - tiles[0] + 1) * E, (2 * j - tiles[1] + 1) * E
            for _ in range(layout):
                x, y = -y, x
            out.append((x, y))
    return sorted(out, key=lambda p: (-p[1], p[0]))


# ---------------------------------------------------------------- 地面と外まわり
def paving(k, clear=()):
    """敷地いっぱいの舗装（歩道と同じれんが。並びは世界座標でそろえる）。clear は雪かきした所（モデルの x0, x1, y0, y1）"""
    def world_box(role, x0, x1, y0, y1, z1):
        for _ in range(k.layout):
            x0, x1, y0, y1 = y0, y1, -x1, -x0
        k.box(role, x0, x1, y0, y1, 0, z1)
    w, d, j = 10 / 7, 10 / 14, 0.13
    for cx, cy in centres(k.tiles, k.layout):
        if k.snow:
            world_box("snow_ground", cx - E, cx + E, cy - E, cy + E, PZ + 0.02)
            continue
        world_box("brick_joint", cx - E, cx + E, cy - E, cy + E, PZ)
        for r in range(14):
            for c in range(-1, 7):
                x0, x1 = max(-E, -E + (c + (r % 2) / 2) * w), min(E, -E + (c + 1 + (r % 2) / 2) * w)
                if x1 - x0 > 0.2:
                    world_box("brick_b" if (r * 5 + c * 3) % 17 == 0 else "brick", cx + x0, cx + x1 - j, cy - E + r * d, cy - E + (r + 1) * d - j, PZ + 0.004)
    if k.snow:
        for a in clear:
            k.box("st_path", *a, 0, PZ + 0.03)


def tactile(k, x, y0, y1):
    """入口へ続く点字ブロック（雪の下では見えない）"""
    if not k.snow:
        k.box("st_tactile", x - 0.2, x + 0.2, y0, y1, 0, PZ + 0.02)


def planter(k, x0, x1, y0, y1, seed=1):
    """石の縁の植え込み"""
    k.box("st_stone", x0, x1, y0, y1, 0, 0.36)
    n = max(1, round((x1 - x0) / 0.62))
    r, ry = (x1 - x0) / n * 0.62, (y1 - y0) / 2
    for i in range(n):
        x, y = x0 + (x1 - x0) * (i + 0.5) / n, (y0 + y1) / 2
        k.add("st_leaf_d", _blob_geo(x, y, 0.62, r, ry, 0.44, seed + i, 0.08))
        k.add("st_leaf", _blob_geo(x, y, 0.80, r * 0.85, ry * 0.85, 0.36, seed + i + 20, 0.08))
        k.add("st_leaf_snow" if k.snow else "st_leaf_l", _blob_geo(x, y, 1.02, r * 0.6, ry * 0.6, 0.20, seed + i + 40, 0.08))


def bench(k, x, y):
    for a in (-0.62, 0.62):
        k.box("st_unit_d", x + a - 0.08, x + a + 0.08, y - 0.2, y + 0.2, 0, 0.4)
    k.box("cap" if k.snow else "st_wood", x - 0.85, x + 0.85, y - 0.26, y + 0.26, 0.4, 0.54)


# ---------------------------------------------------------------- 壁と窓（階の高さを渡す）
def storeys(k, side, plane, u0, u1, z0, heights, paint):
    """面の階を、z0 から上へ heights の高さで順に塗り、いちばん上の高さを返す。paint は 1 つの関数か、階ごとの関数の並び"""
    for i, h in enumerate(heights):
        (paint[i] if isinstance(paint, (list, tuple)) else paint)(k, side, plane, u0, u1, z0, z0 + h)
        z0 += h
    return z0


def band(k, side, plane, u0, u1, z0, z1, out=0.16, line=True):
    """面を横に通る白い帯と、その中の青緑の線"""
    k.face("st_white", side, plane, u0, u1, z0, z1, out)
    if line:
        k.face("st_teal", side, plane, u0, u1, z0 + 0.06, z0 + 0.22, out + 0.02)


def piers(k, side, plane, us, z0, z1, w=0.34, out=0.24):
    """面を縦に通る白い柱型"""
    for u in us:
        k.face("st_white", side, plane, u - w / 2, u + w / 2, z0, z1, out)


def corner_posts(k, x0, x1, y0, y1, z0, z1, w=0.42, out=0.16):
    """四隅の白い柱型（2 つの面の角を 1 本でふさぐ）"""
    for x, sx in ((x0, -1), (x1, 1)):
        for y, sy in ((y0, -1), (y1, 1)):
            a, b = sorted((x + sx * out, x + sx * (out - w)))
            c, d = sorted((y + sy * out, y + sy * (out - w)))
            k.box("st_white", a, b, c, d, z0, z1)


def curtain(k, side, plane, u0, u1, z0, z1, n, rows=(), pane="win", sky=None, frame="st_frame", w=0.17, sheen=()):
    """大きなガラスの面: 夜に灯る面・空を映す上の段（sky から上）・空を映して灯らない間（sheen = 間の番号）・桟"""
    k.face(pane, side, plane, u0, u1, z0, z1, 0.02)
    step = (u1 - u0) / n
    for i in sheen:
        k.face("st_pane", side, plane, u0 + i * step, u0 + (i + 1) * step, z0, z1, 0.03)
    if sky:
        k.face("st_sky", side, plane, u0, u1, sky, z1, 0.04)
    for i in range(n + 1):
        u = u0 + step * i
        k.face(frame, side, plane, max(u0, u - w / 2), min(u1, u + w / 2), z0, z1, 0.11)
    for z in rows:
        k.face(frame, side, plane, u0, u1, z - 0.07, z + 0.07, 0.10)


def glass_storey(bay=1.35, spandrel=0.36, sky=0.30, sheen=(), margin=0.1, sill="st_spandrel"):
    """一面のガラスの階: 下に床の段を隠すガラスの腰（sill。灯らない）、上に空を映す細い段。sheen は、空を映して灯らない間の番号"""
    def paint(k, side, plane, u0, u1, z0, z1):
        n = max(1, round((u1 - u0 - 2 * margin) / bay))
        curtain(k, side, plane, u0 + margin, u1 - margin, z0 + spandrel, z1, n, sky=z1 - sky if sky else None, sheen=[i for i in sheen if i < n])
        k.face(sill, side, plane, u0, u1, z0, z0 + spandrel, 0.07)
        k.face("st_frame", side, plane, u0, u1, z0 + spandrel - 0.07, z0 + spandrel + 0.07, 0.10)
    return paint


def panel_storey(windows=(), w=1.6, sill=1.1, head=2.35, step=1.45):
    """大判のパネルの壁の階: 目地と、windows（u の並び）の横長の窓"""
    def paint(k, side, plane, u0, u1, z0, z1):
        k.face("st_wall", side, plane, u0, u1, z0, z1, 0.0)
        n = max(1, round((u1 - u0) / step))
        for i in range(1, n):
            u = u0 + (u1 - u0) * i / n
            k.face("st_joint", side, plane, u - 0.06, u + 0.06, z0, z1, 0.02)
        for u in windows:
            V._window(k, side, plane, u, z0 + sill, z0 + head, w, "st_frame", bars=2 if w > 2 else 1)
    return paint


def shop_storey(bay=1.35, sky=0.62, sheen=(), base=0.34):
    """1 階の大きな窓: 石の腰・ガラス・空を映す上の段"""
    def paint(k, side, plane, u0, u1, z0, z1):
        n = max(1, round((u1 - u0) / bay))
        curtain(k, side, plane, u0, u1, z0 + base, z1, n, rows=(z1 - sky,), sky=z1 - sky, sheen=[i for i in sheen if i < n])
        k.face("st_base", side, plane, u0, u1, z0, z0 + base, 0.12)
        if z0 == 0:
            k.spill(side, u0, u1, plane + 0.12, reach=1.7, peak=5.0)       # 窓の光は、入口より弱く短い
    return paint


def entrance(k, side, plane, u0, u1, h, doors, head=0.55, fade=2.6):
    """明るい広い入口: 濃い枠の中に、引き戸 doors 組と欄間。中の灯りが見え、夜は足元へ光がこぼれる"""
    k.face("st_dark", side, plane, u0 - 0.2, u1 + 0.2, 0, h + 0.18, 0.06)
    k.face("lamp", side, plane, u0, u1, 0.1, h, 0.09)
    step = (u1 - u0) / doors
    for i in range(doors):
        a = u0 + step * i
        if i:
            k.face("st_dark", side, plane, a - 0.12, a + 0.12, 0, h, 0.16)
        k.face("st_dark", side, plane, a + step / 2 - 0.07, a + step / 2 + 0.07, 0, h - head, 0.13)
    k.face("st_dark", side, plane, u0, u1, h - head - 0.08, h - head + 0.08, 0.14)
    k.spill(side, u0, u1, plane + 0.1, reach=fade, peak=10.0)


def canopy(k, side, plane, u0, u1, z, d, th=0.36, line=True):
    """庇: 白い縁・灰の上面・軒の先の灯の列。z は下の面、d は壁からの出"""
    snow = k.snow
    k.face("st_white", side, plane, u0, u1, z, z + th, d)
    k.face("st_canopy_snow" if snow else "st_canopy", side, plane, u0 + 0.16, u1 - 0.16, z + th - 0.02, z + th + (0.13 if snow else 0.02), d - 0.18)
    if line:
        k.face("st_teal", side, plane, u0, u1, z + 0.03, z + 0.17, d + 0.03)
    k.face("dim", side, plane, u0 + 0.2, u1 - 0.2, z - 0.12, z, d - 0.03, back=0.2 - d)


def post(k, x, y, z1, w=0.34):
    """白い柱と石の根元"""
    k.box("st_white", x - w / 2, x + w / 2, y - w / 2, y + w / 2, 0, z1)
    k.box("st_base", x - w / 2 - 0.08, x + w / 2 + 0.08, y - w / 2 - 0.08, y + w / 2 + 0.08, 0, 0.28)


def clock(k, side, plane, u, z, r=0.74, out=0.2):
    """文字の無い丸い時計。盤は夜に光る。針は 4 時（10 時 10 分は、この大きさだと口の形に見える）"""
    def disc(role, radius, o):
        k.quad(role, side, plane, [(u + radius * math.cos(t), z + radius * math.sin(t)) for t in (2 * math.pi * i / 28 for i in range(28))], o)
    disc("st_white", r + 0.30, out)
    disc("st_dark", r + 0.15, out + 0.03)
    disc("lamp", r, out + 0.06)
    right = -1 if side in "nw" else 1                # 北・西の面は、外から見ると u が右から左へ増える
    for turn, length in ((0, 0.80), (120, 0.62)):   # 分針・時針（12 時から時計回りの角度）
        a = math.radians(turn)
        dx, dz = right * math.sin(a), math.cos(a)
        w = 0.10
        k.quad("st_dark", side, plane, [(u - dz * w, z + dx * w), (u + dz * w, z - dx * w),
                                        (u + dx * r * length + dz * w, z + dz * r * length - dx * w), (u + dx * r * length - dz * w, z + dz * r * length + dx * w)], out + 0.09)


# ---------------------------------------------------------------- 屋根
def units(k, items, z):
    """屋上の空調機（x, y, 幅, 奥行き, 高さ）: 明るい箱と、暗いファン"""
    for x, y, w, d, h in items:
        k.box("st_unit_d", x - w / 2 - 0.06, x + w / 2 + 0.06, y - d / 2 - 0.06, y + d / 2 + 0.06, z, z + 0.12)
        k.box("st_unit", x - w / 2, x + w / 2, y - d / 2, y + d / 2, z + 0.1, z + h)
        if k.snow:
            k.box("roof_snow", x - w / 2, x + w / 2, y - d / 2, y + d / 2, z + h, z + h + 0.12)
            continue
        n = max(1, round(w / 0.9))
        for i in range(n):
            c = x - w / 2 + w * (i + 0.5) / n
            k.box("st_unit_d", c - 0.27, c + 0.27, y - 0.27, y + 0.27, z + h, z + h + 0.02)


def skylights(k, x0, x1, y0, y1, z, n):
    """平らな屋根の明かり取り n 枚の列"""
    k.box("st_unit_d", x0 - 0.1, x1 + 0.1, y0 - 0.1, y1 + 0.1, z, z + 0.3)
    w = (x1 - x0) / n
    for i in range(n):
        k.box("sk_glass_snow" if k.snow else "st_sky_l", x0 + i * w + 0.07, x0 + (i + 1) * w - 0.07, y0, y1, z + 0.3, z + 0.34)


def flat_roof(k, x0, x1, y0, y1, z, parapet, step=1.55, t=0.30, over=0.08):
    """平らな屋根: 面・継ぎ目・まわりの白い立ち上がり（上の端は z + parapet）"""
    k.box("st_roof", x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, z - 0.1, z)
    if k.snow:
        k.box("roof_snow", x0 + t, x1 - t, y0 + t, y1 - t, z, z + 0.14)
    n = max(2, round((x1 - x0) / step))
    for i in range(1, n):
        x = x0 + (x1 - x0) * i / n
        k.box("roof_snow_rib" if k.snow else "st_roof_seam", x - 0.09, x + 0.09, y0 + t, y1 - t, z, z + (0.15 if k.snow else 0.02))
    low, high = z - 0.12, z + parapet
    for a in ((x0 - over, x1 + over, y0 - over, y0 + t), (x0 - over, x1 + over, y1 - t, y1 + over), (x0 - over, x0 + t, y0, y1), (x1 - t, x1 + over, y0, y1)):
        k.box("st_white", *a, low, high)


class Vault:
    """棟が y の向きの、弧の屋根。hw = 幅の半分、crown・eave = 棟と軒の高さ"""
    N = 36

    def __init__(self, k, hw, crown, eave):
        rise = crown - eave
        self.k, self.hw, self.crown, self.rad = k, hw, crown, (hw * hw + rise * rise) / (2 * rise)

    def z(self, x, d=0.0):
        """弧の高さ（d だけ下）"""
        return self.crown - d - (self.rad - math.sqrt(self.rad * self.rad - x * x))

    def _cuts(self, a, b):
        n = max(1, round(self.N * (b - a) / (2 * self.hw)))
        return [(a + (b - a) * i / n, a + (b - a) * (i + 1) / n) for i in range(n)]

    def shell(self, role, a, b, y0, y1, lo, hi):
        """弧に沿う板（lo・hi は弧からの高さ）"""
        for u, v in self._cuts(a, b):
            p = [(u, self.z(u) + lo), (v, self.z(v) + lo), (v, self.z(v) + hi), (u, self.z(u) + hi)]
            vs = [Vector((x, y, z)) for y in (y0, y1) for x, z in p]
            self.k.add(role, (vs, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]))

    def gable(self, role, side, plane, a, b, z0, d, out):
        """妻の、弧の d 下までの面。z0 は下の高さか、弧からの距離（負の値）"""
        for u, v in self._cuts(a, b):
            lo = [z0 if z0 >= 0 else self.z(q) + z0 for q in (u, v)]
            hi = [self.z(q, d) for q in (u, v)]
            if min(hi[0] - lo[0], hi[1] - lo[1]) > 0:
                self.k.quad(role, side, plane, [(u, lo[0]), (v, lo[1]), (v, hi[1]), (u, hi[0])], out)


def hip_roof(k, x0, x1, y0, y1, z0, z1, cut, seam=0.62):
    """寄せ棟（頂部を cut 四方の平らな面で切り、明かり取りを載せる）。流れに沿う継ぎ目つき"""
    snow = k.snow
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    hx, hy, c = (x1 - x0) / 2, (y1 - y0) / 2, cut / 2
    low = [Vector(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0))]
    high = [Vector(p) for p in ((cx - c, cy - c, z1), (cx + c, cy - c, z1), (cx + c, cy + c, z1), (cx - c, cy + c, z1))]
    k.add("roof_snow" if snow else "sk_roof", (low + high, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)]))

    def strip(role, p, q, w, lift):
        """p から q への細い板（屋根の面から lift だけ浮かす）"""
        d = (q - p)
        side = Vector((-d.y, d.x, 0)).normalized() * w / 2
        up = Vector((0, 0, lift))
        v = [p - side, p + side, q + side, q - side]
        k.add(role, (v + [a + up for a in v], [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]))
    for along, half, across in (("x", hx, hy), ("y", hy, hx)):
        n = round((2 * half - 0.4) / seam)
        for i in range(n):
            u = -half + 0.2 + (2 * half - 0.4) * (i + 0.5) / n
            t = min(1.0, (half - abs(u)) / (half - c))        # 隅の棟に当たるまで
            for s in (-1, 1):
                a, b = s * across, s * (across + (c - across) * t)
                p, q = ((cx + u, cy + a), (cx + u, cy + b)) if along == "x" else ((cx + a, cy + u), (cx + b, cy + u))
                strip("roof_snow_rib" if snow else "sk_rib", Vector((*p, z0)), Vector((*q, z0 + (z1 - z0) * t)), 0.17, 0.03)
    for p, q in zip(low, high):
        strip("roof_snow" if snow else "st_canopy", p, q, 0.24, 0.07)


# ---------------------------------------------------------------- glass: ガラスの箱形
def build_glass(k):
    """左は店のような窓と 2・3 階の横長のガラス、右は軒より高い白い門の中の吹き抜けのガラスと大きい庇"""
    x0, x1, yf, yb = -9.4, 9.4, -2.1, 4.25
    zc, floors, parapet = 3.05, (1.43, 1.43), 0.46       # 1 階の上の帯の下・上の階の高さ・立ち上がり
    zb = zc + 0.36
    F, B, X = -yf, yb, x1
    paving(k, [(3.1, 9.0, -4.4, yf), (4.4, 7.7, -5, -4.4)])
    k.box("st_core", x0 + 0.05, x1 - 0.05, yf + 0.05, yb - 0.05, 0, zb + sum(floors))
    # 正面
    px0, px1, yp = 2.8, 9.3, yf - 0.62                   # 白い門
    k.face("st_wall", "s", F, x0, x1, 0, zc, 0.0)
    storeys(k, "s", F, x0 + 0.4, px0 - 0.4, 0, (zc,), shop_storey(sheen=(1, 5)))
    top = storeys(k, "s", F, x0, px0, zb, floors, (glass_storey(sheen=(2, 6)), glass_storey(sheen=(0, 4))))
    band(k, "s", F, x0, x1, zc, zb)
    piers(k, "s", F, (-5.35, -1.3), 0, zc)
    corner_posts(k, x0, x1, yf, yb, 0, top)
    P = -yp
    k.box("st_core", px0 + 0.1, px1 - 0.1, yp + 0.3, yf + 1.5, 0, 6.6)
    entrance(k, "s", P - 0.3, px0 + 0.6, px1 - 0.6, 2.62, 3)
    curtain(k, "s", P - 0.3, px0 + 0.4, px1 - 0.4, zb - 0.1, 6.35, 5, rows=(zb + 1.43,), sky=5.75, sheen=(4,))
    for a, b in ((px0, px0 + 0.46), (px1 - 0.46, px1)):
        k.box("st_white", a, b, yp, yf + 1.5, 0, 7.02)
    k.box("st_white", px0, px1, yp, yf + 0.1, 6.35, 7.02)
    k.box("st_white", px0, px1, yf + 1.2, yf + 1.5, 6.35, 7.02)
    k.box("roof_snow" if k.snow else "st_roof", px0 + 0.4, px1 - 0.4, yf, yf + 1.3, 6.6, 6.82 if k.snow else 6.7)
    clock(k, "s", P - 0.3, (px0 + px1) / 2, 4.86, r=0.78)
    canopy(k, "s", P, px0 - 0.5, px1 + 0.45, 2.82, 1.75)
    canopy(k, "s", F, x0 + 0.1, px0 - 0.5, 2.82, 0.75, th=0.30)
    for x in (px0 - 0.15, px1 + 0.15):
        post(k, x, yp - 1.4, 2.82)
    # 線路の側
    storeys(k, "n", B, x0, x1, 0, (zc,), panel_storey((-7.5, -4.1, -0.6), w=2.1))
    k.face("st_base", "n", B, x0, x1, 0, 0.34, 0.08)
    entrance(k, "n", B, 2.6, 7.4, 2.35, 2, fade=1.6)
    canopy(k, "n", B, 2.0, 8.0, 2.62, 0.55, th=0.28, line=False)
    storeys(k, "n", B, x0, x1, zb, floors, (glass_storey(sheen=(3, 9)), glass_storey(sheen=(1, 6, 12))))
    band(k, "n", B, x0, x1, zc, zb)
    piers(k, "n", B, (-5.8, -2.35, 1.45), 0, zc)
    # 脇
    for side in "ew":
        storeys(k, side, X, yf, yb, 0, (zc,), panel_storey((2.45,), w=2.0))
        k.face("st_base", side, X, yf, yb, 0, 0.34, 0.08)
        storeys(k, side, X, yf + 0.3, 0.75, 0, (zc,), shop_storey(bay=1.3))
        storeys(k, side, X, yf, yb, zb, floors, (glass_storey(sheen=(1,)), glass_storey(sheen=(3,))))
        band(k, side, X, yf, yb, zc, zb)
        piers(k, side, X, (1.07,), 0, zc)
    # 屋根
    rz = top + 0.06
    flat_roof(k, x0, x1, yf, yb, rz, parapet)
    skylights(k, -5.6, -1.2, -0.6, 0.45, rz, 4)
    units(k, ((-7.5, 2.4, 1.9, 1.2, 0.62), (-4.9, 2.6, 1.9, 1.2, 0.62), (0.4, 2.5, 2.6, 1.2, 0.56), (4.6, 2.4, 1.9, 1.2, 0.62), (7.4, 2.1, 1.1, 1.1, 0.5)), rz)
    planter(k, -9.2, -6.3, -4.55, -3.85, 3)
    bench(k, -4.6, -4.1)
    planter(k, -3.0, -0.1, -4.55, -3.85, 11)
    tactile(k, (px0 + px1) / 2, -4.6, yp - 0.1)


# ---------------------------------------------------------------- vault: 大屋根
def build_vault(k):
    """弧の大屋根の下に一面のガラスの妻。真ん中に入口・庇・時計を置いた左右対称の形"""
    snow = k.snow
    v = Vault(k, 9.75, 7.0, 4.35)
    yf, yb, xw, th = -2.2, 4.2, 9.2, 0.30
    ya, yz = yf - 0.95, yb + 0.45                        # 屋根の前後の端
    zc, zb = 2.95, 3.32                                  # 1 階の上の帯
    F, n = -yf, 14
    bay = 2 * xw / n
    paving(k, [(-3.4, 3.4, -4.4, yf), (-1.8, 1.8, -5, -4.4)])
    for i in range(24):
        a, b = -xw + 2 * xw * i / 24, -xw + 2 * xw * (i + 1) / 24
        k.box("st_core", a, b, yf + 0.05, yb - 0.05, 0, min(v.z(a), v.z(b)) - th)
    for side, plane in (("s", F), ("n", yb)):
        front = side == "s"
        # 帯より上: 弧に沿って空を映す段、桟は縦に通す。太い柱型は 2 間おき
        v.gable("win", side, plane, -xw, xw, zb - 0.1, th, 0.02)
        for u in (3, 10) if front else (4, 11):
            v.gable("st_pane", side, plane, -xw + bay * u, -xw + bay * (u + 1), zb, th, 0.03)
        xs = 5 * bay
        v.gable("st_sky", side, plane, -xs, xs, -0.92, th, 0.04)
        for a, b in ((-xw, -xs), (xs, xw)):              # これより外は、灯る面が細い切れ端になるので全部を空の色にする
            v.gable("st_sky", side, plane, a, b, zb - 0.05, th, 0.04)
        v.gable("st_frame", side, plane, -xs, xs, -1.0, 0.86, 0.10)
        for i in range(n + 1):
            u, main = -xw + bay * i, i % 2 == 1
            w = 0.30 if main else 0.17
            u = max(-xw + w / 2, min(xw - w / 2, u))
            k.face("st_white" if main else "st_frame", side, plane, u - w / 2, u + w / 2, 0.0 if main else zb, min(v.z(u - w / 2), v.z(u + w / 2)) - th, 0.34 if main else 0.11)
        band(k, side, plane, -xw, xw, zc, zb, out=0.40)
    # 正面の 1 階: 両脇は大きな窓、真ん中に入口と深い庇
    storeys(k, "s", F, -xw + 0.1, -3 * bay, 0, (zc,), shop_storey(bay=bay, sheen=(1,)))
    storeys(k, "s", F, 3 * bay, xw - 0.1, 0, (zc,), shop_storey(bay=bay, sheen=(2,)))
    entrance(k, "s", F + 0.2, -2.55, 2.55, 2.5, 3)
    for a, b in ((-3 * bay, -2.7), (2.7, 3 * bay)):
        k.face("st_wall", "s", F, a, b, 0, zc, 0.2)
        k.face("st_base", "s", F, a, b, 0, 0.34, 0.26)
    canopy(k, "s", F + 0.2, -3.7, 3.7, 2.66, 1.75)
    for x in (-3.3, 3.3):
        post(k, x, yf - 1.6, 2.66)
    clock(k, "s", F, 0.0, 5.0, r=0.92, out=0.36)
    # 線路の側の 1 階
    storeys(k, "n", yb, -xw, xw, 0, (zc,), panel_storey((-7.23, -4.6, 4.6, 7.23), w=1.6, step=bay))
    k.face("st_base", "n", yb, -xw, xw, 0, 0.32, 0.08)
    entrance(k, "n", yb, -2.4, 2.4, 2.3, 2, fade=1.6)
    canopy(k, "n", yb, -3.0, 3.0, 2.5, 0.6, th=0.28, line=False)
    # 脇: 柱型の間に窓
    ez = v.z(xw) - th
    m = 4
    for side in "ew":
        k.face("st_wall", side, xw, yf, yb, 0, ez, 0.0)
        k.face("st_base", side, xw, yf, yb, 0, 0.32, 0.12)
        for i in range(m):
            a, b = yf + (yb - yf) * i / m + 0.3, yf + (yb - yf) * (i + 1) / m - 0.3
            k.face("win", side, xw, a, b, 1.0, 2.45, 0.03)
            k.face("st_sky", side, xw, a, b, 2.52, 3.25, 0.03)
            k.face("st_frame", side, xw, a, b, 2.42, 2.56, 0.05)
        piers(k, side, xw, [max(yf + 0.2, min(yb - 0.2, yf + (yb - yf) * i / m)) for i in range(m + 1)], 0, ez, w=0.4, out=0.2)
        k.face("sk_edge", side, xw, yf, yb, ez - 0.12, ez + 0.05, 0.3)
    # 大屋根: 灰の面、流れに直交する筋、明かり取り 3 本、白い妻の縁
    hw = v.hw
    v.shell("sk_edge", -hw, hw, ya + 0.05, yz - 0.05, -th, -0.04)
    v.shell("roof_snow" if snow else "sk_roof", -hw, hw, ya + 0.26, yz - 0.26, -0.05, 0.10 if snow else 0.0)
    m = 7
    for i in range(1, m):
        y = ya + (yz - ya) * i / m
        v.shell("roof_snow_rib" if snow else "sk_rib", -hw, hw, y - 0.08, y + 0.08, 0.0, 0.115 if snow else 0.03)
    for a, b in ((-5.6, -3.6), (-1.0, 1.0), (3.6, 5.6)):
        v.shell("sk_edge", a - 0.13, b + 0.13, ya + 0.75, yz - 0.75, 0.0, 0.12 if snow else 0.05)
        for i in range(m):
            y0 = max(ya + 0.85, ya + (yz - ya) * i / m + 0.10)
            y1 = min(yz - 0.85, ya + (yz - ya) * (i + 1) / m - 0.10)
            if y1 > y0:
                v.shell("sk_glass_snow" if snow else "sk_glass", a, b, y0, y1, 0.0, 0.135 if snow else 0.07)
    for y0, y1 in ((ya, ya + 0.30), (yz - 0.30, yz)):
        v.shell("st_rim_snow" if snow else "st_white", -hw, hw, y0, y1, -th - 0.06, 0.10)
    planter(k, -9.1, -6.2, -4.55, -3.85, 5)
    planter(k, 6.2, 9.1, -4.55, -3.85, 17)
    bench(k, -4.8, -4.1)
    bench(k, 4.8, -4.1)
    tactile(k, 0.0, -4.6, yf - 0.3)


# ---------------------------------------------------------------- colonnade: 庇と列柱
def build_colonnade(k):
    """三方を列柱と平らな庇が囲む低い棟の真ん中から、寄せ棟の高い広間が立ち上がる 2 段の形"""
    snow = k.snow
    bx, yf, yb = 3.45, -2.3, 4.2                         # 1 階の壁
    rx, ry0, ry1 = 4.85, -4.8, 4.75                      # 庇の端
    c0, c1 = 3.12, 3.56                                  # 庇の下と上
    F, B, X = -yf, yb, bx
    paving(k, [(-2.2, 2.2, -5, yf)])
    k.box("st_core", -bx + 0.05, bx - 0.05, yf + 0.05, yb - 0.05, 0, c0)
    # 1 階
    k.face("st_wall", "s", F, -bx, bx, 0, c0, 0.0)
    for a, b in ((-bx, -2.45), (2.45, bx)):
        storeys(k, "s", F, a, b, 0, (c0,), shop_storey(bay=1.0))
    entrance(k, "s", F, -2.2, 2.2, 2.55, 2, fade=2.3)
    for side in "ew":
        storeys(k, side, X, yf, yb, 0, (c0,), panel_storey((2.75,), w=1.7))
        k.face("st_base", side, X, yf, yb, 0, 0.32, 0.08)
        storeys(k, side, X, yf + 0.1, 1.2, 0, (c0,), shop_storey(bay=1.13, sheen=(1,)))
    storeys(k, "n", B, -bx, bx, 0, (c0,), panel_storey((-2.55, 2.55), w=1.1))
    k.face("st_base", "n", B, -bx, bx, 0, 0.32, 0.08)
    entrance(k, "n", B, -1.5, 1.5, 2.3, 1, fade=1.6)
    # 列柱
    for x in (-4.4, -2.2, 2.2, 4.4):
        post(k, x, -4.35, c0, 0.36)
    for x in (-4.4, 4.4):
        for y in (-1.45, 1.45, 4.3):
            post(k, x, y, c0, 0.36)
    # 平らな庇: 白い縁、継ぎ目のある灰の面、軒下の灯
    k.box("fo_roof", -rx + 0.1, rx - 0.1, ry0 + 0.1, ry1 - 0.1, c0 + 0.04, c1 - 0.10)
    if snow:
        k.box("roof_snow", -rx + 0.24, rx - 0.24, ry0 + 0.24, ry1 - 0.24, c1 - 0.10, c1 + 0.02)
    n = 15
    for i in range(n):
        x = -rx + 0.3 + (2 * rx - 0.6) * (i + 0.5) / n
        k.box("roof_snow_rib" if snow else "fo_rib", x - 0.12, x + 0.12, ry0 + 0.26, ry1 - 0.26, c1 - 0.12, c1 + (0.03 if snow else -0.05))
    t = 0.26
    for a in ((-rx, rx, ry0, ry0 + t), (-rx, rx, ry1 - t, ry1), (-rx, -rx + t, ry0, ry1), (rx - t, rx, ry0, ry1)):
        k.box("st_white", *a, c0, c1)
        k.box("st_teal", a[0] - 0.02, a[1] + 0.02, a[2] - 0.02, a[3] + 0.02, c0 + 0.04, c0 + 0.18)
    k.box("dim", -rx + 0.4, rx - 0.4, ry0 + 0.04, ry0 + 0.2, c0 - 0.12, c0)
    # 真ん中の高い広間: 四方のガラスと寄せ棟
    hx, hy0, hy1 = 2.75, -2.0, 3.5
    e = 5.48
    k.box("st_core", -hx + 0.05, hx - 0.05, hy0 + 0.05, hy1 - 0.05, c0, e + 0.1)
    for side, plane, u0, u1 in (("s", -hy0, -hx, hx), ("n", hy1, -hx, hx), ("e", hx, hy0, hy1), ("w", hx, hy0, hy1)):
        k.face("st_white", side, plane, u0, u1, c1 - 0.2, c1 + 0.34, 0.12)
        curtain(k, side, plane, u0 + 0.15, u1 - 0.15, c1 + 0.34, e, 4, sky=e - 0.42, sheen=(3,) if side in "ew" else ())
        piers(k, side, plane, (u0 + 0.15, u1 - 0.15), c1, e, w=0.32, out=0.16)
    if k.layout in (0, 1):                               # 正面の庇の先に立つ、時計の板。裏からは丸い板が屋根の陰に半分だけのぞくので、正面の見える向きだけ
        k.box("st_white", -1.15, 1.15, ry0 - 0.02, ry0 + 0.32, c0, c1 + 0.42)
        k.box("st_white", -0.8, 0.8, ry0 - 0.02, ry0 + 0.32, c1 + 0.42, c1 + 0.9)
        clock(k, "s", -ry0, 0.0, c1 + 0.52, r=0.62, out=0.06)
    o = 0.55
    a = (-hx - o, hx + o, hy0 - o, hy1 + o)
    k.box("st_rim_snow" if snow else "st_white", *a, e, e + 0.24)
    hip_roof(k, a[0] + 0.1, a[1] - 0.1, a[2] + 0.1, a[3] - 0.1, e + 0.24, 6.72, 1.7)
    cy = (hy0 + hy1) / 2
    k.box("st_white", -0.85, 0.85, cy - 0.85, cy + 0.85, 6.6, 6.94)
    k.box("sk_glass_snow" if snow else "sk_glass", -0.62, 0.62, cy - 0.62, cy + 0.62, 6.9, 7.0)
    tactile(k, 0.0, -4.6, yf - 0.1)


BUILDERS = {"glass": build_glass, "vault": build_vault, "colonnade": build_colonnade}


# ---------------------------------------------------------------- 描画
def _id_material(ground, axis):
    """赤 = 地面、緑 = 世界座標の axis（0 = x・1 = y）が正、青 = 物がある"""
    name = f"station_id_{int(ground)}_{axis}"
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    geo, sep, gt, comb, em = (nt.nodes.new(t) for t in ("ShaderNodeNewGeometry", "ShaderNodeSeparateXYZ", "ShaderNodeMath", "ShaderNodeCombineXYZ", "ShaderNodeEmission"))
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.0
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    nt.links.new(sep.outputs[axis], gt.inputs[0])
    comb.inputs[0].default_value, comb.inputs[2].default_value = float(ground), 1.0
    nt.links.new(gt.outputs[0], comb.inputs[1])
    nt.links.new(comb.outputs[0], em.inputs["Color"])
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m


def _shoot(name, obs, ident):
    """見た目の絵・特殊色の番号・地面とマスの番号（どの物が見えているか）の 3 枚を描く。番号の 2 枚は縁をぼかさない。
    ident(地面か) は、番号の絵に使う材質"""
    im = load_rgba8(render_cell(name)).copy()
    cut_alpha(im, 128)
    for o in obs:                                        # 影の無い床だけの絵（舗装の影の濃さを見る。tile_paving.lay。im と同じ設定で描く）
        o.hide_render = not o["ground"]
    floor = load_rgba8(render_cell(name + "_floor")).copy()
    cut_alpha(floor, 128)
    for o in obs:
        o.hide_render = False
    sc = bpy.context.scene
    saved = sc.render.filter_size, sc.eevee.taa_render_samples
    sc.render.filter_size, sc.eevee.taa_render_samples = 0.01, 1
    mask = _read_mask(render_cell(name + "_crisp")).copy()
    for o in obs:
        o.data.materials[0] = ident(o["ground"])
    ids = load_rgba8(render_cell(name + "_ids")).copy()
    sc.render.filter_size, sc.eevee.taa_render_samples = saved
    return im, mask, ids, floor


def _level(im, ground):
    """立っている物の灰色の段をそろえる（tools/blender/level_greys.py）。舗装・雪の地面は、隣の歩道・地面と同じ色のまま変えない。
    青だけ 1 段高い灰（藤色に見える）は、ゲームの段で赤だけ 1 段低い灰にする（上屋の屋根と同じ出方）。屋根の雪の青みは残す"""
    fixed = ground | (im[..., 3] == 0)
    rgb = level_greys.level_steps(level_greys.even_faces(im[..., :3], fixed), tidy=True)
    v = rgb.astype(int)
    lilac = ~fixed & (abs(v[..., 0] - v[..., 1]) <= 1) & (v[..., 2] - v[..., 1] >= 4) & (v[..., 2] - v[..., 1] <= 12) & (v[..., 1] < 200)
    g = (v[..., 1] >> 3 << 3) + 2
    for c, d in enumerate((-4, 0, 5)):
        rgb[..., c][lilac] = (g + d)[lilac]
    im[..., :3][~fixed] = rgb[~fixed]


def _fit(im, mask, ground, want, snow):
    """地面を、本体の地面の菱形（want）ちょうどにする: 外へ出た舗装は消し、中で透ける画素は真上の舗装の色で埋める。埋めた画素を返す"""
    out = ~want & ground
    im[out], mask[out] = 0, 0
    fill = V.SNOW_GROUND_SCREEN if snow else V.PAVING_UNDER["brick"]
    fill = [int(fill[i:i + 2], 16) for i in (1, 3, 5)] + [255]
    gap = want & (im[..., 3] == 0)
    for x in np.nonzero(want.any(0))[0]:                 # 舗装の板の側面（暗い 1 画素）は、2 つ上の舗装の色にする
        low = np.nonzero(want[:, x] & ~gap[:, x])[0]
        if len(low) and ground[low[-1], x]:
            up = [y for y in (low[-1] - 2 * SCALE, low[-1] - SCALE) if ground[y, x] and im[y, x, 3]]
            im[low[-1] - SCALE + 1:low[-1] + 1, x] = im[up[0], x] if up else fill
    for y, x in zip(*np.nonzero(gap)):                   # 上から順に、真上の色を写す
        up = im[y - 1, x]
        im[y, x] = up if up[3] and (ground[y - 1, x] or gap[y - 1, x]) else fill
    return gap


def _glow(k, floor, cy):
    """足元へこぼれる光の濃さ（アルファ）。考え方は viaduct の _spill_layer と同じで、見えている舗装（floor）だけに載せる。画面の奥の面の光は出さない"""
    n = floor.shape[0]                                    # 描いた絵の大きさ
    yy, xx = np.mgrid[0:n, 0:n] + 0.5
    s, q = (xx - n / 2) / UX, (yy - cy) / UY           # x + y、x − y（世界座標）
    wx, wy = (s + q) / 2, (s - q) / 2
    t = math.radians(-90 * k.layout)
    x, y = wx * math.cos(t) - wy * math.sin(t), wx * math.sin(t) + wy * math.cos(t)
    v = np.zeros((n, n))
    for side, u0, u1, plane, reach, peak in k.spills:
        if side not in V._near(k.layout):
            continue
        u = y if side in "ew" else x
        d = {"s": -y, "n": y, "e": x, "w": -x}[side] - plane
        spread = np.clip(d, 0, None) * 0.25               # 離れるほど少し広がる
        off = np.clip(np.maximum(u0 - spread - u, u - u1 - spread), -0.5, 0.5)
        v = np.maximum(v, np.where(d > 0, (0.5 + 0.5 * np.cos(math.pi * np.clip(d / reach, 0, 1))) * (0.5 - off), 0) * peak)
    v[~floor] = 0
    return dither_alpha(v * (V.SPILL_SNOW if k.snow else V.SPILL_SUMMER))


def _draw(name, kind, layout, snow, src_dir):
    """1 つの向き・季節を描き、マスごとの (奥の絵, 手前の光) の RGBA を、シートの列の順に返す"""
    size = STATION_BUILDING_SIZES[kind]
    tiles = size[0]
    clear_models()
    cy = CY - (tiles - 1) * 16 * SCALE                    # 2 マスの真ん中をセルに収める
    set_anchor(cy)
    k = Kit(layout, size, snow)
    BUILDERS[kind](k)
    top, role = k.top()
    if top > TOP_PX + 1e-6:
        raise ValueError(f"{name}: {role} の高さ {top:.2f}px が上限 {TOP_PX}px を超える")
    axis = layout % 2
    obs = k.objects()
    im, mask, ids, floor = _shoot(name, obs, lambda ground: _id_material(ground, axis))
    seen = ids[..., 3] >= 128
    ground, plus = seen & (ids[..., 0] > 128), seen & (ids[..., 1] > 128)
    pos = centres(size, layout)
    shift = [(round((x - y) * UY) + cy - CY, round((x + y) * UX)) for x, y in pos]     # 1 マスのセルから、描いた絵の中のマスへのずれ
    own = [np.roll(building_ground(), s, (0, 1)) for s in shift]
    want = np.any(own, axis=0)
    _level(im, ground)
    gap = _fit(im, mask, ground, want, snow)
    tile_paving.lay(im, mask, src_dir, *tile_paving.ids(name + "_pave", obs), floor, shift, gap, V.under_rgb())
    mask[im[..., 3] == 0] = 0
    # マスへ分ける: 見えている物の位置。輪郭だけの画素は隣から決める
    which = np.zeros(im.shape[:2], int)
    if tiles == 2:
        first = pos[0][axis] > 0                          # 1 つ目のマスが正の側か
        which = np.where(seen, np.where(plus == first, 0, 1), -1)
        which[gap] = np.where(own[0][gap], 0, 1)
        for _ in range(4 * SCALE):
            for ax, st in ((0, 1), (0, -1), (1, 1), (1, -1)):
                src = np.roll(which, st, ax)
                todo = (which < 0) & (im[..., 3] > 0) & (src >= 0)
                which[todo] = src[todo]
    if ((which < 0) & (im[..., 3] > 0)).any():
        raise ValueError(f"{name}: どのマスにも入らない画素がある")
    alpha = _glow(k, (ground | gap) & want, cy)
    res = []
    for i, s in enumerate(shift):
        cell, m, a = (np.where((which == i)[..., None] if q.ndim == 3 else which == i, q, 0) for q in (im, mask, alpha))
        cell, m, a = (np.roll(q, (-s[0], -s[1]), (0, 1)) for q in (cell, m, a))
        rgb, _ = finalize(cell)
        apply_special(rgb, cell, m)
        light = np.zeros((CELL, CELL, 4), np.uint8)
        put_glow(light, a, a > 0)
        res.append((np.dstack([rgb, np.where(cell[..., 3] > 0, 255, 0).astype(np.uint8)]), light))
    print(f"[draw] {name} 高さ {top:.1f}px（{role}） 透け {int((want & (im[..., 3] == 0)).sum())} 光 {[int((q[1][..., 3] > 0).sum()) for q in res]}")
    return res


def station_building_sheet(sheet, kind, draw=_draw):
    """都市の駅の建物のシート（kind は BUILDERS のキー）。draw は 1 つの向き・季節を描く関数（大きい建物は station_building_large.py の _draw）"""
    base = os.path.basename(sheet)[:-4]
    full = np.zeros((STATION_BUILDING_ROWS * CELL, STATION_BUILDING_COLS[kind] * CELL, 4), np.uint8)
    layouts, seasons = asked(STATION_BUILDING_LAYOUTS)
    lit = set()
    for snow in seasons:
        for layout in layouts:
            cells = draw(f"{base}_l{layout}_{'snow' if snow else 'summer'}", kind, layout, snow, os.path.dirname(sheet))
            for (x, y), (back, light) in zip(station_building_tiles(kind, layout), cells):
                if light[..., 3].any():
                    lit.add((layout, x, y))
                r, c = station_building_cell(kind, layout, x, y, int(snow))
                full[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL] = back
                r += STATION_BUILDING_LIGHT_ROW
                full[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL] = light
    if not ONLY and lit != STATION_BUILDING_LIT[kind]:
        raise ValueError(f"{base}: 光のあるマスが sheet_rows.STATION_BUILDING_LIT と違う（描いた絵: {sorted(lit)}）")
    full[full[..., 3] == 0] = (*TRANSPARENT, 255)
    save_rgba(sheet, full)
    print(f"[sheet] {sheet}{'（一部）' if ONLY else ''}")
