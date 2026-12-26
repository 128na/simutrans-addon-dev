"""屋根つきのバス停・タクシー乗り場（AMI の ami_stop_shelter_*。building の type=stop・waytype=road。#1454）のシート。
名前が shelter_stop・SHELTER_STOP で始まるものだけを出す。

形は 3 案: flat = 片持ちの平屋根、vault = かまぼこ屋根と縦格子、wood = 木造の待合小屋。どれもバス（丸い板の標柱）とタクシー（黄色い行灯の標柱と屋根の看板）の 2 種類。
道路の片側の路肩（路側線の外。v = 3.45〜5）に収める。道路は way の絵なので、ここでは描かない。

座標: u = 停まる車の進む向き（左側通行）、v = 道の中心から上屋の側への距離、z = 上（1 単位 ≈ 1 m。pak128 の画面で高さ 1 ≈ 7.8px）。
シートの並び（セルの位置は tools/blender/sheet_rows.py の SHELTER_STOP_*。dat を書く側も同じ物を読む）:
    列 0・1: 行 0 がアイコン・カーソル（AMI の blender/icons.py が書く。ここでは空けておく）
    列 2〜5: 奥の側の南北・奥の側の東西・手前の側の南北・手前の側の東西
    行 0・1: 夏の奥・手前の絵、行 2・3: 雪の奥・手前の絵
上屋が画面の手前の側（列 4・5）は、車両の下になる物（床・ベンチ・地面の影と光）だけを奥の絵に、ほかを手前の絵に描く。

夜の灯り: 軒の灯具は高架下の店の軒と同じ #4D4D4D（昼は暗い灰、夜は窓と同じ黄）、標柱の行灯と丸板の白は #E3E3FF。
床には照り返しを置かない: 床は不透明で、奥の側では光を手前の絵に分けると通る車両に重なるので、料金所のような半透明の光は使えない。
敷石の画素を夜も暗くならない灰（#6B6B6B）に替える手は、市松の点々のざらつきに見えた（#1454）。床の無い版だけが、舗装の上に半透明の光を持つ。
"""
import math

import numpy as np
from mathutils import Vector

from sheet_rows import SHELTER_STOP_COLS, SHELTER_STOP_ROWS, SHELTER_STOP_SNOW_ROW

from . import station_parts as P
from .cells import ROAD_CY, cut_alpha, dither_alpha, load_rgba8, make_sheet, put_glow, render_cell, save_rgba
from .core import CELL, SCALE, TRANSPARENT, clear_models, merge, mesh_object, recalc_normals, set_anchor
from .depot_model import LIT, box, ex_x, flat

# 足元に薄い乗り場の床（歩道と同じ敷石と縁石）を敷くか。False は路肩の舗装の上に直に建てる版
SHELTER_FLOOR = True
FLOOR_H = 0.14           # 床の高さ（画面で約 1px）
FLOOR_H_SNOW = 0.02      # 雪の床の高さ。厚みがあると、並びの端の面が雪の上に短い灰色の線で見える
FLOOR_V = (3.62, 5.0)    # 床の道の側の縁とタイルの縁。路側線（3.37 まで）に、手前の側で持ち上がる分も入れて掛からない位置
FLOOR_CURB = 0.22        # 縁石の幅
FLOOR_BEVEL = 0.35       # タイルの縁を斜めに落とす幅

VIEWS = {2: ((0, 1), False), 3: ((1, 0), False), 4: ((0, -1), True), 5: ((-1, 0), True)}   # 列 → (u の世界の向き, 手前の側か)
ALPHA = 128              # 輪郭の画素を残す不透明度
SHADE = 96               # 床の無い版の足元の影（黒の半透明）のアルファ

# 平屋根（flat）の屋根の (面, 継ぎ目)。#1451 の色が決まったら合わせる
FLAT_ROOF_RGB = ((0.50, 0.53, 0.55), (0.33, 0.355, 0.375))

STEEL = flat("shelter_steel", (0.10, 0.105, 0.115), 0.5)
FASCIA = flat("shelter_fascia", (0.055, 0.058, 0.065), 0.5)
ALU = flat("shelter_alu", (0.60, 0.62, 0.64), 0.5)
ROOF_A = flat("shelter_roof_a", FLAT_ROOF_RGB[0], 0.6)
SEAM_A = flat("shelter_seam_a", FLAT_ROOF_RGB[1], 0.6)
SEAT = flat("shelter_seat", (0.52, 0.29, 0.12), 0.8)
ARCH = flat("shelter_arch", (0.16, 0.33, 0.37), 0.35)
LATTICE = flat("shelter_lattice", (0.30, 0.155, 0.07), 0.8)
PLANK = flat("shelter_plank", (0.31, 0.185, 0.095), 0.9)
PLANK_DK = flat("shelter_plank_dk", (0.17, 0.095, 0.048), 0.9)
STONE = flat("shelter_stone", (0.36, 0.355, 0.33), 0.9)
KAWARA = flat("shelter_kawara", (0.20, 0.225, 0.26), 0.6)
KAWARA_RIB = flat("shelter_kawara_rib", (0.075, 0.087, 0.108), 0.6)
KAWARA_CAP = flat("shelter_kawara_cap", (0.36, 0.38, 0.41), 0.6)
WHITE = flat("shelter_white", (0.85, 0.86, 0.85), 0.6)
BLUE = flat("shelter_blue", (0.03, 0.15, 0.50), 0.6)
AMBER = flat("shelter_amber", (0.90, 0.43, 0.015), 0.6)
BLACK = flat("shelter_black", (0.03, 0.03, 0.035), 0.6)
SEAT_B = flat("shelter_seat_b", (0.16, 0.27, 0.36), 0.6)
EAVE = flat("shelter_eave", (0.075, 0.075, 0.075), 0.5, "window_lit2")   # 軒の灯具（高架下の店・料金所の軒と同じ色）
CURB = flat("shelter_curb", (0.40, 0.395, 0.38), 0.9)
GLOW = {"shelter_white": 0.25, "shelter_blue": 0.30, "shelter_amber": 0.25, "snow": 0.22}   # 標識の面だけ、日陰の向きでも色が分かるように少し底上げする
SNOW, LAMP = P.SNOW, P.LAMP


class Kit:
    """部品の入れ物。near = 上屋が画面の手前の側。layer が "back" の部品は、手前の側でも奥の絵に描く"""

    def __init__(self, near, snow):
        self.near, self.snow, self.layer, self.parts = near, snow, "main", {}

    def add(self, mat, *geos):
        self.parts.setdefault((self.layer, mat), []).extend(geos)

    def box(self, mat, u0, u1, v0, v1, z0, z1):
        self.add(mat, box(u0, u1, v0, v1, z0, z1))

    def along(self, mat, pts, u0, u1):
        """(v, z) の多角形を道の向きに押し出す"""
        self.add(mat, ex_x(pts, u0, u1))

    def bench(self, u0, u1, v, seat=SEAT):
        self.layer = "back"
        for u in (u0 + 0.35, u1 - 0.35):
            self.box(STEEL, u - 0.12, u + 0.12, v - 0.18, v + 0.18, 0, 0.40)
        self.box(seat, u0, u1, v - 0.27, v + 0.27, 0.40, 0.56)
        if self.snow:   # 吹き込んだ雪は座面の端だけ
            self.box(SNOW, u0, u0 + (u1 - u0) * 0.42, v - 0.27, v + 0.27, 0.56, 0.66)
        self.layer = "main"

    def lamp(self, spans, v_far, v_near, z, h=0.24):
        """軒の下の灯具。カメラに近い軒の内側に吊る"""
        a = v_near if self.near else v_far
        d = -0.16 if self.near else 0.16
        for u0, u1 in spans:
            self.box(EAVE, u0, u1, *sorted((a, a + d)), z - h, z)


def _bus_pole(k, u=3.22, v=4.15):
    """丸い板と時刻表の板の標柱。板は進む向きに直角（どの向きでも片面がカメラに見える）"""
    top = 2.46
    k.box(STEEL, u - 0.12, u + 0.12, v - 0.12, v + 0.12, 0.10, top - 0.4)
    k.box(STONE, u - 0.24, u + 0.24, v - 0.30, v + 0.30, 0, 0.16)
    k.box(STEEL, u - 0.10, u + 0.10, v - 0.44, v + 0.44, 0.62, 1.40)      # 時刻表の枠と紙
    k.box(WHITE, u - 0.14, u + 0.14, v - 0.32, v + 0.32, 0.74, 1.28)
    r, zc = 0.54, top - 0.38
    disc = [(v + r * math.cos(math.pi * i / 12), zc + r * math.sin(math.pi * i / 12)) for i in range(24)]
    k.along(BLUE, disc, u - 0.10, u + 0.10)
    q = 0.40                                                              # 丸の下半分は白（夜に光る）、上半分と縁は青
    k.along(LAMP, [(v + q * math.cos(math.pi * i / 10), zc + 0.05 + q * math.sin(math.pi * i / 10)) for i in range(10, 21)], u - 0.14, u + 0.14)
    if k.snow:
        k.box(SNOW, u - 0.16, u + 0.16, v - 0.28, v + 0.28, top + 0.10, top + 0.24)


def _taxi_pole(k, u=3.22, v=4.15):
    """縦長の黄色い行灯の標柱（中の白い窓が夜に光る）"""
    w, d = 0.42, 0.17
    k.box(STONE, u - 0.26, u + 0.26, v - 0.46, v + 0.46, 0, 0.16)
    k.box(AMBER, u - d, u + d, v - w, v + w, 0.16, 2.22)
    k.box(BLACK, u - d - 0.03, u + d + 0.03, v - w - 0.02, v + w + 0.02, 1.78, 1.98)
    k.box(LAMP, u - d - 0.03, u + d + 0.03, v - w + 0.22, v + w - 0.22, 0.72, 1.50)
    k.box(SNOW if k.snow else BLACK, u - d - 0.04, u + d + 0.04, v - w - 0.03, v + w + 0.03, 2.22, 2.40 if k.snow else 2.30)


def _roof_plate(k, u, v_far, v_near, z):
    """タクシーの看板: カメラに近い軒の上の黄色い板"""
    v = v_near - 0.08 if k.near else v_far + 0.08
    k.box(AMBER, u - 0.95, u + 0.95, v - 0.08, v + 0.08, z, z + 0.50)
    k.box(BLACK, u - 0.95, u + 0.95, v - 0.09, v + 0.09, z + 0.44, z + 0.54)


# ---------------------------------------------------------------- 3 案の形。返すのは、タクシーの看板を立てる所 (u, 道の側の軒, 外の軒, 高さ)
def _flat(k):
    """片持ちの薄い平屋根。柱は外の端に 2 本"""
    u0, u1, vi, vo, z = -3.5, 2.15, (3.72 if k.near else 3.44), 4.95, (1.80 if k.near else 2.08)
    k.box(FASCIA, u0, u1, vi, vo, z, z + 0.17)
    k.box(ROOF_A, u0 + 0.12, u1 - 0.12, vi + 0.12, vo - 0.12, z + 0.17, z + 0.20)
    if k.snow:
        k.box(SNOW, u0 + 0.10, u1 - 0.10, vi + 0.10, vo - 0.10, z + 0.17, z + 0.36)
    else:
        for i in range(1, 4):
            u = u0 + (u1 - u0) * i / 4
            k.box(SEAM_A, u - 0.08, u + 0.08, vi + 0.12, vo - 0.12, z + 0.17, z + 0.21)
    for u in (-2.55, 1.20):
        k.box(STEEL, u - 0.15, u + 0.15, 4.60, 4.90, 0, z)
        k.along(STEEL, [(4.75, z - 0.42), (4.75, z), (vi + 0.25, z), (vi + 0.25, z - 0.10)], u - 0.11, u + 0.11)
        k.box(STONE, u - 0.24, u + 0.24, 4.51, 4.97, 0, 0.12)
    k.lamp([(-1.35, 0.0) if k.near else (-1.95, 0.60)], vi + 0.05, vo - 0.05, z, 0.28 if k.near else 0.24)
    k.bench(-2.0, 0.65, 4.45)
    return -0.68, vi, vo, z + 0.17


def _vault(k):
    """かまぼこ型の屋根と、背面の縦格子"""
    u0, u1, vi, vo, z = -3.5, 2.15, (3.68 if k.near else 3.44), 4.96, (1.50 if k.near else 1.86)
    half, rise = (vo - vi) / 2, 0.46
    vm = (vi + vo) / 2

    def curve(lift, n=12):
        r = (half * half + rise * rise) / (2 * rise)
        a = math.asin(half / r)
        return [(vm + (r + lift) * math.sin(-a + 2 * a * i / n), z + rise - r + (r + lift) * math.cos(-a + 2 * a * i / n)) for i in range(n + 1)]

    def band(mat, lo, hi, a, b):
        k.along(mat, curve(lo) + curve(hi)[::-1], a, b)
    band(ARCH, 0, 0.08, u0 + 0.05, u1 - 0.05)
    if k.snow:
        k.along(SNOW, curve(0.08)[2:-2] + curve(0.24)[2:-2][::-1], u0 + 0.10, u1 - 0.10)
    for i in range(5):   # 骨の弧（両端は太い）
        u = u0 + 0.10 + (u1 - u0 - 0.20) * i / 4
        w = 0.11 if i in (0, 4) else 0.08
        band(ALU, -0.04, 0.12 if not k.snow or i in (0, 4) else 0.05, u - w, u + w)
    for v in (vi + 0.06, vo - 0.06):   # 軒の桁
        k.box(ALU, u0, u1, v - 0.07, v + 0.07, z - 0.12, z + 0.06)
    for u in (-3.30, -0.675, 1.95):
        k.box(ALU, u - 0.13, u + 0.13, 4.74, 4.98, 0, z)
    k.box(LATTICE, -3.30, 1.95, 4.80, 4.92, 1.06, 1.22)
    k.box(LATTICE, -3.30, 1.95, 4.80, 4.92, 0.14, 0.32)
    n = 8                # 縦格子: 画面で 4px おき（間の 1.6px から向こうが見える）
    for i in range(n):
        u = -0.675 + 0.625 * (i - 3.5)
        k.box(LATTICE, u - 0.17, u + 0.17, 4.82, 4.90, 0.2, 1.1)
    if k.near:               # 灯具とベンチは格子と屋根に隠れるので、格子の上のすき間に漏れる灯りだけ
        for a in (-3.17, -0.545):
            k.box(EAVE, a, a + 2.36, 4.82, 4.90, 1.22, z - 0.12)
    else:
        k.lamp([(-2.75, -1.25), (-0.10, 1.40)], vi, vo, z - 0.12)
        k.bench(-2.1, 0.75, 4.42, SEAT_B)
    return -0.68, vi + 0.02, vo - 0.02, z + (0.36 if k.near and k.snow else 0.16)    # 手前の側の雪では、看板が屋根の雪に埋もれない高さにする


def _wood(k):
    """木造の待合小屋: 板張りの壁と、桟瓦の切妻屋根（棟は道の向き）"""
    u0, u1, vi, vo = -3.5, 2.05, (3.66 if k.near else 3.44), 5.0
    ze, zr = (1.24, 1.74) if k.near else (1.74, 2.26)
    vm = (vi + vo) / 2
    a, b, wi, wo = u0 + 0.35, u1 - 0.35, vi + 0.28, 4.84     # 壁の外の面
    k.box(STONE, a - 0.06, b + 0.06, wo - 0.18, wo + 0.06, 0, 0.14)      # 土台は壁の下だけ（中の床は空けて、灯りを落とす）
    for x in (a, b - 0.14):
        k.box(STONE, x - 0.06, x + 0.20, wi - 0.04, wo, 0, 0.14)
    k.box(PLANK, a, b, wo - 0.12, wo, 0.14, ze + 0.12)      # 背面の壁
    top = [(wi, ze + 0.02), (wo, ze + 0.02), (vm, zr - 0.02)]
    for x0, x1 in ((a, a + 0.14), (b - 0.14, b)):            # 両脇の壁は奥の半分だけで、道の側は開ける
        k.along(PLANK, [(vm - 0.10, 0.14), (wo, 0.14), (wo, ze), (vm - 0.10, ze)], x0, x1)
        k.along(PLANK, top, x0, x1)
        k.box(PLANK_DK, x0 - 0.02, x1 + 0.02, wi, wi + 0.24, 0.14, ze + 0.05)
        k.box(PLANK_DK, x0 - 0.02, x1 + 0.02, wo - 0.2, wo + 0.02, 0.14, ze)
        k.box(PLANK_DK, x0 - 0.02, x1 + 0.02, wi, wo, ze - 0.10, ze + 0.06)
    k.box(PLANK_DK, a, b, wi, wi + 0.16, ze - 0.14, ze + 0.06)   # 道の側の桁
    n = 8
    for i in range(1, n):                                    # 板の目地
        u = a + (b - a) * i / n
        k.box(PLANK_DK, u - 0.05, u + 0.05, wo - 0.10, wo + 0.015, 0.14, ze)
    k.box(PLANK_DK, a, b, wo - 0.1, wo + 0.03, 0.14, 0.30)
    for c in (-1.95, 0.50):                                  # 背面の窓（夜に灯る）
        k.box(PLANK_DK, c - 0.58, c + 0.58, wo, wo + 0.04, ze - 0.80, ze - 0.20)
        for s in (-1, 1):
            k.box(LIT, c + s * 0.25 - 0.18, c + s * 0.25 + 0.18, wo, wo + 0.07, ze - 0.68, ze - 0.30)

    def slope(mat, lo, hi, x0, x1, t0=0.0, t1=1.0):
        for e in (vi, vo):
            p = [(e + (vm - e) * t, ze + (zr - ze) * t) for t in (t0, t1)]
            k.along(mat, [(p[0][0], p[0][1] + lo), (p[1][0], p[1][1] + lo), (p[1][0], p[1][1] + hi), (p[0][0], p[0][1] + hi)], x0, x1)
    slope(KAWARA, 0, 0.12, u0, u1)
    if k.snow:
        slope(SNOW, 0.10, 0.27, u0 + 0.06, u1 - 0.06, 0.14, 1.0)
    else:
        m = 9
        for i in range(m + 1):                               # 桟瓦の筋（画面で 4px おき）
            u = u0 + 0.08 + (u1 - u0 - 0.16) * i / m
            slope(KAWARA_RIB, 0.10, 0.17, u - 0.09, u + 0.09)
        k.box(KAWARA_CAP, u0 - 0.03, u1 + 0.03, vm - 0.13, vm + 0.13, zr + 0.06, zr + 0.26)
    if not k.near:                                           # 手前の側の灯りは背面の窓
        k.lamp([(-1.5, 0.1)], vi + 0.06, vo, ze)
        k.bench(-2.6, 1.15, 4.32)
    return -0.72, vi + 0.04, vo - 0.04, ze + 0.08


DESIGNS = {"flat": _flat, "vault": _vault, "wood": _wood}


def _floor(k):
    """乗り場の床。タイルの端から端まで敷き、続けて置いた隣の床とつながる"""
    v0, v1 = FLOOR_V
    h = FLOOR_H_SNOW if k.snow else FLOOR_H
    k.layer = "floor"
    # タイルの縁は斜めに落とす: 切り立てると、隣の歩道との境に、手前の側では暗い点線が、奥の側では歩道の縁石の線の欠けが出る
    k.along("paving", [(v0 + FLOOR_CURB, 0), (v1, 0), (v1 - FLOOR_BEVEL, h), (v0 + FLOOR_CURB, h)], -5, 5)
    k.box("snow" if k.snow else CURB, -5, 5, v0, v0 + FLOOR_CURB, 0, h)
    k.layer = "main"


# ---------------------------------------------------------------- 描画
def _build(design, kind, near, snow, direction, ground):
    """部品を置く。戻り値は ([(物, 層)], 進む向き, 上屋の側の向き)"""
    k = Kit(near, snow)
    u, vi, vo, z = DESIGNS[design](k)
    if ground:
        _floor(k)
    if kind == "taxi":
        _taxi_pole(k)
        _roof_plate(k, u, vi, vo, z)
    else:
        _bus_pole(k)
    du = Vector((*direction, 0))
    dv = Vector((-du.y, du.x, 0))        # 進む向きの左
    out = []
    for i, ((layer, spec), geos) in enumerate(k.parts.items()):
        vs, fs = merge(geos)
        if isinstance(spec, str):        # 床の敷石と雪は、呼ぶ側の歩道の材質
            mat = ground["snow" if snow else spec]()
        else:
            mat = P.make(spec)
            if spec[1] in GLOW:
                node = mat.node_tree.nodes["Principled BSDF"]
                node.inputs["Emission Color"].default_value = (*spec[2], 1)
                node.inputs["Emission Strength"].default_value = GLOW[spec[1]]
        ob = mesh_object(f"p{i}", [du * p[0] + dv * p[1] + Vector((0, 0, p[2])) for p in vs], fs, mat)
        recalc_normals(ob)
        out.append((ob, layer))
    return out, du, dv


def _render(name, obs, layers):
    """layers の層の部品だけを映す（ほかは影だけを落とす）"""
    for ob, layer in obs:
        ob.visible_camera = layer in layers
    path = render_cell(name)
    im = load_rgba8(path).copy()
    cut_alpha(im, ALPHA)
    save_rgba(path, im)
    return path


def _ground_uv(du, dv):
    """セルの画素 → 地面の (u, v)"""
    yy, xx = np.mgrid[0:CELL, 0:CELL] + 0.5
    s, t = (xx - CELL / 2) / (6.4 * SCALE), (yy - ROAD_CY) / (3.2 * SCALE)    # x + y, x - y
    x, y = (s + t) / 2, (s - t) / 2
    return x * du.x + y * du.y, x * dv.x + y * dv.y


def _light(cell, du, dv, snow, near):
    """床の無い版の足元: 空いた画素に、半透明の影と軒の灯りの照り返しを置く"""
    u, v = _ground_uv(du, dv)
    clear = cell[..., 3] == 0
    edge = 4.0 if near else 4.30     # 手前の側は、ベンチの下から光が点で覗かないように影を広げる
    shade = clear & (np.abs(u + 0.65) < 2.85) & (v > edge) & (v < 4.80)
    cell[shade] = (0, 0, 0, SHADE)
    a = dither_alpha(np.clip(1 - ((u + 0.65) / 3.3) ** 2 - ((v - 4.2) / 1.5) ** 2, 0, 1) * (8 if snow else 15))
    put_glow(cell, a, clear & ~shade & (v > 3.50) & (v <= edge) & (a > 0))


def shelter_stop_sheet(sheet, design, kind, path, paving, snow):
    """design は DESIGNS のキー、kind は "bus" か "taxi"。paving・snow は床の敷石と雪の材質を作る関数（歩道と同じ物を渡す）"""
    ground = {"paving": paving, "snow": snow} if SHELTER_FLOOR else None
    set_anchor(ROAD_CY)  # 道路と同じ（dat のオフセット -64,-32）
    cells, lights = {}, {}
    for season in (0, 1):
        for col, (direction, near) in VIEWS.items():
            clear_models()
            obs, du, dv = _build(design, kind, near, bool(season), direction, ground)
            row, base = season * SHELTER_STOP_SNOW_ROW, f"{sheet}_{season}_{col}"
            back = ("floor", "back") if near else ("floor", "back", "main")
            cells[(row, col)] = _render(base + "_b", obs, back)
            if not ground:
                lights[(row, col)] = du, dv, near
            if near:
                cells[(row + 1, col)] = _render(base + "_f", obs, ("main",))
    make_sheet(cells, SHELTER_STOP_ROWS, SHELTER_STOP_COLS, path)
    im = load_rgba8(path).copy()
    im[(im[..., :3] == np.array(TRANSPARENT, np.uint8)).all(axis=2), 3] = 0
    for (row, col), (du, dv, near) in lights.items():
        _light(im[row * CELL:(row + 1) * CELL, col * CELL:(col + 1) * CELL], du, dv, row > 0, near)
    save_rgba(path, im)
