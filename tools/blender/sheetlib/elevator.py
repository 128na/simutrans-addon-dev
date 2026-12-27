"""歩行者デッキのエレベーター棟（AMI の ami_deck_elevator_*。名所の建物 type=cur。#1453）のシート。ガラスの籠（glass）と灰色の壁（wall）。

1 マスの建物で、歩行者デッキ（ami_sidewalk_elev。床は 2 段上）の隣のマスに建て、短い渡りの床でデッキへつなぐ。
モデルは地上の扉を -y（南）、デッキへ出る上の扉を +y（北）に置いて作り、layout ごとに 90 度ずつ回す（地上の扉の向きは高架下の建物 viaduct と同じ並び）:
  layout 0 = 扉が南・デッキが北、1 = 扉が東・デッキが西、2 = 扉が北・デッキが南、3 = 扉が西・デッキが東
layout 0・1 はデッキの手前に、2・3 は奥に描かれる（足元と地上の扉はデッキに隠れる）。

渡りの床の断面と柵は、デッキの絵（wall_parts・sidewalk）と同じ寸法・材質。描く位置の端数もデッキ（ROAD_CY）にそろえる。
口の両脇の柵は、隣のマスのデッキの柵の線に重ねて立てる。隣のデッキの柵は反対側だけの版（ami_wall_sidewalk_front・_back）にして口を空ける。
layout 0・1 は、渡りの床を境の先まで伸ばして、口を横切るデッキの縁石を覆う。2・3 はデッキが後から描かれるので覆えない（縁石の線が残る）。

シートの並び（tools/blender/sheet_rows.py の DECK_ELEVATOR_*）: 列 = layout、行 0 = 夏・行 1 = 雪（奥の絵）、
行 2 = 夏・行 3 = 雪の、地上の扉からこぼれる光（手前の絵。半透明。扉が画面に見える layout 0・1 だけ）。
名所の道具にしか出ないので、アイコン・カーソルは持たない。
"""
import math
import os

import bpy
import level_greys
import numpy as np

from sheet_rows import DECK_ELEVATOR_LAYOUTS, DECK_ELEVATOR_LIGHT_ROW, DECK_ELEVATOR_LIT_LAYOUTS, DECK_ELEVATOR_SNOW_ROW

from . import sidewalk as S
from . import viaduct as V
from .cells import ROAD_CY, cut_alpha, load_rgba8, make_sheet, render_cell, save_rgba
from .core import CELL, H, TRANSPARENT, Vector, brick_material, clear_models, make_material, material, merge, mesh_object, noisy_material, set_anchor
from .depot import BUILDING_DROP
from .road_parts import CURB_W, SIDEWALK_H, _M_CURB
from .sheetlib import ROAD_BASE_DROP
from .wall_parts import BASE_H, ELEV_BODY_D, _M_BASE, _M_ELEV_BODY

# ---------------------------------------------------------------- 色（屋根・柱の灰色を、ほかの上屋の色に合わせるときは、ここだけ直す）
LIFT = 0.16                    # 自分で光る割合（日陰になる東の面の色が沈みすぎないように底上げする分）
PALETTE = {
    "ev_roof": ("#8c9299", 0.0), "ev_roof_edge": ("#6b7279", LIFT),       # 屋根の面・屋根の縁と庇
    "ev_steel": ("#7d858b", LIFT), "ev_steel_l": ("#a4abb0", LIFT),       # 柱・枠、明るい枠
    "ev_panel": ("#b5b7b8", LIFT), "ev_panel_b": ("#a7aaaa", LIFT), "ev_joint": ("#888b8c", LIFT),   # 壁のパネル・段違いのパネル・目地
    "ev_base": ("#76787a", LIFT),                                         # 足元の立ち上がり
    "ev_door": ("#c6cccf", LIFT), "ev_door_line": ("#60686d", LIFT), "ev_frame": ("#4f575c", LIFT),   # 扉・合わせ目・三方枠
    "ev_far": ("#a3b6bf", 0.30), "ev_far_b": ("#8ea3ad", 0.30),           # ガラスごしに見える奥の面（上・下）
    "ev_car": ("#dfe3e4", 0.25), "ev_car_d": ("#8a9297", LIFT), "ev_cable": ("#5a6268", LIFT),       # かご・かごの床と天井・ロープ
    "ev_sign": ("#2f5fa8", 0.2),
}
GLASS = ("#c4dbe6", 0.20)      # 手前のガラスの色と濃さ

H2 = 2 * H                                # デッキの床の段
FLOOR = H2 + SIDEWALK_H + S.PAVING_TH     # デッキの敷石の上面
E = V.E
HALF = 1.7                                # 棟の幅の半分
TOP = FLOOR + 3.0                         # 壁の上の端（屋根の下）
BR = 1.5                                  # 渡りの床の幅の半分
YC = 0.9                                  # 棟の中心の y（渡りの床の側へ寄せる）


class Kit(V.Kit):
    """向きの回しを頂点に焼き込む Kit（敷石・雪の模様を、回さないデッキの絵とそろえる）と、材質を関数で渡す役"""

    def __init__(self, layout):
        super().__init__()
        self.layout = layout

    def objects(self):
        extra = {r: self.parts.pop(r) for r in list(self.parts) if r in MATERIALS}
        obs = super().objects()
        for role, geos in extra.items():
            verts, faces = merge(geos)
            ob = mesh_object(f"elevator_{role}", verts, faces, MATERIALS[role]())
            ob["ground"] = role == "ground_tactile"
            if role.startswith("glass") or (self.layout == 1 and role.startswith("deck_")):   # layout 1 の渡りは棟の裏で、影だけが壁の角に欠けのように出る
                ob.visible_shadow = False
            if role == "glass_shade":      # 影だけを落とす（カメラには写らない）
                ob.visible_shadow, ob.visible_camera = True, False
            obs.append(ob)
        a = math.radians(90 * self.layout)
        c, s = round(math.cos(a)), round(math.sin(a))
        for ob in obs:
            for v in ob.data.vertices:
                x, y = v.co.x, v.co.y
                v.co.x, v.co.y = c * x - s * y, s * x + c * y
            ob.data.update()
        return obs


def _glass(name="elevator_glass", spec=GLASS):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    em, tr, mix = (nt.nodes.new(t) for t in ("ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    em.inputs["Color"].default_value = (*V._lin(spec[0]), 1)
    mix.inputs["Fac"].default_value = spec[1]
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    else:
        m.blend_method = "BLEND"
    return m


def _lit_paving(emit=0.5):
    """デッキの敷石と同じ材質。棟の影の中に入る短い床が穴に見えないよう、一部を自分で光らせる"""
    m = brick_material("elevator_paving", (0.30, 0.295, 0.28), (0.12, 0.12, 0.115), 0.6)
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    nt.links.new(bsdf.inputs["Base Color"].links[0].from_socket, bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = emit
    return m


SNOW_RGB, SNOW_AMP = (0.88, 0.86, 0.97), 0.10     # render.py の ROAD_SNOW と同じ値


def _tone(role):
    rgb, emit = PALETTE[role]
    return lambda: material(f"elevator_{role}", V._lin(rgb), rough=0.85, emit=emit)


MATERIALS = {
    **{role: _tone(role) for role in PALETTE},
    "glass_shade": lambda: make_material(_M_BASE), "glass": _glass, "glass_hi": lambda: _glass("elevator_glass_hi", ("#f2f8fb", 0.45)),
    "deck_paving": _lit_paving,
    **{role: lambda: material("elevator_tactile", V._lin("#cdaf45"), rough=0.85, emit=0.35) for role in ("ground_tactile", "deck_tactile")},
    "deck_curb": lambda: make_material(_M_CURB), "deck_base": lambda: make_material(_M_BASE),
    "deck_body": lambda: make_material(_M_ELEV_BODY), "deck_fence": lambda: make_material(S._M_FENCE),
    "deck_snow": lambda: noisy_material("elevator_deck_snow", tuple(x * (1 - SNOW_AMP) for x in SNOW_RGB),
                                        tuple(min(1.0, x * (1 + SNOW_AMP)) for x in SNOW_RGB), scale=60.0, rough=0.9, emit=0.15),
}


# ---------------------------------------------------------------- 部品
def ground(k, snow):
    if snow:
        k.box("snow_ground", -E, E, -E, E, 0, V.PAVE_Z)
    else:
        V._pavement(k, k.layout)


def fence_run(k, along, c, t0, t1, posts):
    """デッキの柵と同じ寸法の柵。along = x なら y = c の線、y なら x = c の線"""
    z = FLOOR

    def piece(a, b, z0, z1, t):
        if along == "x":
            k.box("deck_fence", a, b, c - t / 2, c + t / 2, z0, z1)
        else:
            k.box("deck_fence", c - t / 2, c + t / 2, a, b, z0, z1)
    piece(t0, t1, z + S.FENCE_H - S.FENCE_TOP_H, z + S.FENCE_H, S.FENCE_RAIL_W)
    piece(t0, t1, z + S.FENCE_MID[0], z + S.FENCE_MID[0] + S.FENCE_MID[1], S.FENCE_RAIL_W)
    for p in posts:
        piece(p - S.FENCE_POST / 2, p + S.FENCE_POST / 2, z, z + S.FENCE_H, S.FENCE_POST)


def bridge(k, snow, y0):
    """渡りの床: 棟の面 y0 から隣のマスの境（y = E）まで。断面はデッキ（ami_sidewalk_elev）と同じ。
    口の両脇の柵は、隣のマスのデッキの柵の線（境から FENCE_IN 内側）に重ねて立てる"""
    drop = ROAD_BASE_DROP
    y1 = E
    if k.layout in (0, 1):                 # デッキより後に描かれる向き: 口を横切るデッキの縁石を、同じ敷石（雪）で覆う
        k.box("deck_snow" if snow else "deck_paving", -BR + CURB_W, BR - CURB_W, E, E + CURB_W + 0.04, FLOOR - 0.02, FLOOR)
    k.box("deck_snow" if snow else "deck_curb", -BR, BR, y0, y1, H2 - drop, H2 + SIDEWALK_H)
    k.box("deck_snow" if snow else "deck_paving", -BR + CURB_W, BR - CURB_W, y0, y1, H2 + SIDEWALK_H, FLOOR)
    k.box("deck_base", -BR, BR, y0, y1, H2 - drop - BASE_H, H2 - drop)
    k.box("deck_body", -BR + 0.3, BR - 0.3, y0, y1, H2 - drop - BASE_H - ELEV_BODY_D, H2 - drop - BASE_H)
    line = E + S.FENCE_IN
    side = BR - 0.12
    for sx in (-1, 1):
        n = max(1, round((line - y0) / 1.3))
        fence_run(k, "y", sx * side, y0, line, [y0 + (line - y0) * i / n for i in range(1, n + 1)])
        a, b = sorted((sx * side, sx * E))
        fence_run(k, "x", line, a, b, [sx * 3.75, sx * side])


def door(k, side, plane, z, w=1.7, h=2.0, light=True):
    """2 枚の引き戸・三方枠・合わせ目・上の灯・右の操作盤"""
    k.face("ev_frame", side, plane, -w / 2 - 0.2, w / 2 + 0.2, z, z + h + 0.22, 0.06)
    k.face("ev_door", side, plane, -w / 2, w / 2, z, z + h, 0.10)
    k.face("ev_door_line", side, plane, -0.07, 0.07, z, z + h, 0.12)
    for u in (-w / 4, w / 4):          # 扉の窓（夜は窓と同じ黄）
        k.face("win", side, plane, u - 0.17, u + 0.17, z + 0.75, z + h - 0.3, 0.12)


def canopy(k, side, plane, z, snow, w=1.5, out=0.85):
    """小さい庇と、軒の下の灯"""
    k.face("ev_roof_edge", side, plane, -w, w, z, z + 0.20, out)
    k.face("roof_snow" if snow else "ev_roof", side, plane, -w + 0.06, w - 0.06, z + 0.20, z + (0.34 if snow else 0.23), out - 0.06)
    k.face("lamp", side, plane, -0.55, 0.55, z - 0.13, z, out - 0.35)


def sign(k, side, plane, u, z, s=0.62):
    """昇降機の印（青い板に白い上下の三角と見える 2 つの点）"""
    k.face("ev_sign", side, plane, u - s / 2, u + s / 2, z, z + s * 1.25, 0.08)
    k.face("white", side, plane, u - 0.13, u + 0.13, z + 0.12, z + 0.32, 0.10)
    k.face("white", side, plane, u - 0.13, u + 0.13, z + 0.46, z + 0.66, 0.10)


def roof(k, x0, x1, y0, y1, z, snow, over=0.3, th=0.26, unit=True):
    k.box("ev_roof_edge", x0 - over, x1 + over, y0 - over, y1 + over, z, z + th)
    top = "roof_snow" if snow else "ev_roof"
    t = 0.16 if snow else 0.04
    k.box(top, x0 - over + 0.1, x1 + over - 0.1, y0 - over + 0.1, y1 + over - 0.1, z + th, z + th + t)
    if unit:    # 昇降路の頂部の点検口（低い箱）
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        k.box("ev_steel_l", cx - 0.6, cx + 0.6, cy - 0.6, cy + 0.6, z + th, z + th + 0.32)
        if snow:
            k.box("roof_snow", cx - 0.6, cx + 0.6, cy - 0.6, cy + 0.6, z + th + 0.32, z + th + 0.44)


def glass_box(k, yc, z0, z1, car, bands, snow, posts=0.13):
    """ガラスの昇降路。奥の 2 面は不透明の淡い色（ガラスごしの遠くの面）、手前の 2 面は薄い色の透ける板。中にかごとロープ"""
    h = HALF
    x0, x1, y0, y1 = -h, h, yc - h, yc + h
    near = V._near(k.layout)
    mid = z0 + (z1 - z0) * 0.45
    for side in "senw":
        far = side not in near
        for za, zb, role in ((z0, mid, "ev_far_b"), (mid, z1, "ev_far")) if far else ((z0, z1, "glass"),):
            {"s": lambda: k.box(role, x0, x1, y0, y0 + 0.03, za, zb), "n": lambda: k.box(role, x0, x1, y1 - 0.03, y1, za, zb),
             "e": lambda: k.box(role, x1 - 0.03, x1, y0, y1, za, zb), "w": lambda: k.box(role, x0, x0 + 0.03, y0, y1, za, zb)}[side]()
    p = posts
    for x in (x0, x1):
        for y in (y0, y1):
            k.box("ev_steel", x - p, x + p, y - p, y + p, z0, z1)
    for z, t in bands:
        for y in (y0, y1):
            k.box("ev_steel", x0, x1, y - p, y + p, z, z + t)
        for x in (x0, x1):
            k.box("ev_steel", x - p, x + p, y0, y1, z, z + t)
    # かご（床は car）: 腰から下は板、上は明るい中（夜に光る）
    c = h - 0.42
    k.box("ev_car_d", -c, c, yc - c, yc + c, car - 0.22, car)
    k.box("ev_car", -c, c, yc - c, yc + c, car, car + 0.72)
    k.box("lamp", -c + 0.05, c - 0.05, yc - c + 0.05, yc + c - 0.05, car + 0.72, car + 1.85)
    k.box("ev_car_d", -c, c, yc - c, yc + c, car + 1.85, car + 2.1)
    w = h - 0.05      # かごの上と下から抜ける日で、影の中に白い線が出るのをふさぐ
    k.box("glass_shade", -w, w, yc - w, yc + w, car + 2.1, z1)
    x, y = ((1, 0), (0, -1), (-1, 0), (0, 1))[k.layout % 4]      # 回した後に画面の右下を向く面（日の抜ける側）の内側の板
    k.box("glass_shade", *sorted((x * w - abs(y) * w, x * (w - 0.05) + abs(y) * w)),
          *(yc + v for v in sorted((y * w - abs(x) * w, y * (w - 0.05) + abs(x) * w))), car - 0.3, car + 2.2)
    if car - z0 > 1:
        k.box("glass_shade", -w, w, yc - w, yc + w, z0, car - 0.22)
    for x in (-c, c):
        for y in (yc - c, yc + c):
            k.box("ev_car_d", x - 0.08, x + 0.08, y - 0.08, y + 0.08, car, car + 1.9)
    for a, b in ((0, -c), (0, c), (-c, 0), (c, 0)):      # かごの窓の中ほどの桟
        k.box("ev_car_d", a - 0.08, a + 0.08, yc + b - 0.08, yc + b + 0.08, car + 0.7, car + 1.9)
    if car - z0 > 1:
        for u in (-0.45, 0.45):      # かごの下の案内レール（手前の面に寄せて、ガラスごしに見せる）
            k.box("ev_cable", u - 0.1, u + 0.1, yc - 0.1, yc + 0.1, z0, car - 0.2)
        k.box("ev_car_d", -0.7, 0.7, yc - 0.7, yc + 0.7, z0, z0 + 0.3)      # 緩衝器の台
    for side in near:      # ガラスの照り返し（斜めの筋）
        for u, w in ((-1.05, 0.34), (-0.5, 0.14)):
            shine(k, side, yc, u, w, max(z0 + 0.6, z1 - 5.2), z1 - 0.3)


def shine(k, side, yc, u, w, z0, z1, lean=0.22):
    """手前のガラスの面に載る、上ほど右へ寄る細い板"""
    d = HALF + 0.02
    du = min((z1 - z0) * lean, HALF * 0.9 - u - w)
    pts = [(u, z0), (u + w, z0), (u + w + du, z1), (u + du, z1)]
    at = {"s": lambda a, o: (a, yc - o), "n": lambda a, o: (-a, yc + o), "e": lambda a, o: (o, yc + a), "w": lambda a, o: (-o, yc - a)}[side]
    v = [Vector((*at(a, d), z)) for a, z in pts]
    k.add("glass_hi", (v, [(0, 1, 2, 3)]))


def tactile(k, snow, yc):
    """点字ブロック: 地上の扉の前と、渡りの床の上の扉の前（雪の下では見えない）"""
    if snow:
        return
    if k.layout in DECK_ELEVATOR_LIT_LAYOUTS:      # 扉が裏に回る向きでは、棟の角から数画素だけのぞくので置かない
        k.box("ground_tactile", -0.85, 0.85, yc - HALF - 1.55, yc - HALF - 1.0, 0, V.PAVE_Z + 0.02)
    k.box("deck_tactile", -0.85, 0.85, yc + HALF + 0.45, yc + HALF + 0.9, FLOOR - 0.02, FLOOR + 0.02)


def spills(k, yc):
    """地上の扉からこぼれる光"""
    k.spill("s", -1.0, 1.0, HALF - yc, reach=2.8, peak=9.0)


def build_glass(k, snow, yc):
    """ガラスの籠"""
    k.box("ev_base", -HALF - 0.12, HALF + 0.12, yc - HALF - 0.12, yc + HALF + 0.12, 0, 0.36)
    zf = FLOOR
    glass_box(k, yc, 0.36, TOP, zf, ((0.36, 0.14), (2.42, 0.18), (zf - 0.36, 0.36), (TOP - 0.22, 0.22)), snow)
    front, back = HALF - yc, HALF + yc
    door(k, "s", front + 0.13, 0.05)
    canopy(k, "s", front, 2.45, snow)
    sign(k, "s", front + 0.1, 1.32, 1.15)
    door(k, "n", back + 0.13, zf)
    canopy(k, "n", back, zf + 2.3, snow, out=0.7)
    roof(k, -HALF, HALF, yc - HALF, yc + HALF, TOP, snow)
    spills(k, yc)


def panel_body(k, yc, z0, z1, rows, slit=True):
    """灰の壁: 大判のパネル（段ごとに 2 枚、段違いの色）と横の目地、脇の面の縦の細窓"""
    h = HALF
    k.box("ev_panel", -h, h, yc - h, yc + h, z0, z1)
    n = len(rows) - 1
    for i in range(n):
        za, zb = rows[i], rows[i + 1]
        for side, plane, off in (("s", h - yc, 0), ("n", h + yc, 0), ("e", h, yc), ("w", h, yc)):
            if i % 2:
                k.face("ev_panel_b", side, plane, off - h, off + h, za, zb, 0.02)
            if i:
                k.face("ev_joint", side, plane, off - h, off + h, za - 0.06, za + 0.06, 0.03)
    if slit:
        for side in "ew":
            k.face("ev_frame", side, h, yc - 0.42, yc + 0.42, z0 + 0.55, z1 - 0.5, 0.05)
            z = z0 + 0.68
            m = max(2, round((z1 - z0) / 1.35))
            step = (z1 - 0.62 - z) / m
            for i in range(m):   # 細窓は約 1.3 ごとに割る（夜に 1 本の黄色い棒にしない）
                k.face("win", side, h, yc - 0.27, yc + 0.27, z + i * step, z + (i + 1) * step - 0.16, 0.08)


def build_wall(k, snow, yc):
    """灰色の壁"""
    k.box("ev_base", -HALF - 0.1, HALF + 0.1, yc - HALF - 0.1, yc + HALF + 0.1, 0, 0.42)
    zf = FLOOR
    panel_body(k, yc, 0.42, TOP, (0.42, 1.72, 3.02, zf, zf + 1.5, TOP))
    front, back = HALF - yc, HALF + yc
    door(k, "s", front, 0.05)
    canopy(k, "s", front, 2.45, snow)
    sign(k, "s", front, 1.32, 1.15)
    k.face("ev_frame", "s", front, -0.42, 0.42, zf - 0.35, TOP - 0.5, 0.05)     # 地上の扉の上の細窓
    for i in range(3):
        a = zf - 0.22 + i * (TOP - 0.4 - zf) / 3
        k.face("win", "s", front, -0.27, 0.27, a, a + (TOP - 0.4 - zf) / 3 - 0.16, 0.08)
    door(k, "n", back, zf)
    canopy(k, "n", back, zf + 2.3, snow, out=0.7)
    roof(k, -HALF, HALF, yc - HALF, yc + HALF, TOP, snow, over=0.12, th=0.34)
    spills(k, yc)


BUILDERS = {"glass": build_glass, "wall": build_wall}


# ---------------------------------------------------------------- 描画
def _render(name, obs):
    """見た目の絵（縁は半分以上覆われた画素だけ残す）と、特殊色のマスク（縁をぼかさず、手前のガラスを外して描く）"""
    path = render_cell(name)
    im = load_rgba8(path).copy()
    cut_alpha(im, 128)
    save_rgba(path, im)
    scene = bpy.context.scene
    saved = scene.render.filter_size, scene.eevee.taa_render_samples
    scene.render.filter_size, scene.eevee.taa_render_samples = 0.01, 1
    glass = [ob for ob in obs if ob.name.startswith("elevator_glass")]
    for ob in glass:
        ob.hide_render = True
    crisp = render_cell(name + "_crisp")
    for ob in glass:
        ob.hide_render = False
    scene.render.filter_size, scene.eevee.taa_render_samples = saved
    os.replace(crisp[:-4] + "_mask.png", path[:-4] + "_mask.png")
    os.remove(crisp)
    return path


def _level(path, floor):
    """立っている物の灰色の段をそろえる（パネル・屋根が桃色や緑に寄らないように。tools/blender/level_greys.py）。舗装・雪の地面は変えない"""
    im = load_rgba8(path).copy()
    fixed = floor | (im[..., 3] == 0)
    rgb = level_greys.level_steps(level_greys.even_faces(im[..., :3], fixed), tidy=True)
    im[..., :3][~fixed] = rgb[~fixed]
    save_rgba(path, im)


def deck_elevator_sheet(sheet, kind):
    """エレベーター棟のシート（kind は BUILDERS のキー）"""
    set_anchor(ROAD_CY + BUILDING_DROP)      # 描く位置の端数を、デッキの絵（ROAD_CY）と同じにする
    base = os.path.basename(sheet)[:-4]
    out, lights = {}, {}
    for si, snow in enumerate((False, True)):
        row = si * DECK_ELEVATOR_SNOW_ROW
        for layout in range(DECK_ELEVATOR_LAYOUTS):
            clear_models()
            k = Kit(layout)
            ground(k, snow)
            BUILDERS[kind](k, snow, YC)
            tactile(k, snow, YC)
            bridge(k, snow, YC + HALF)
            obs = k.objects()
            path = out[(row, layout)] = _render(f"{base}_l{layout}_{'snow' if snow else 'summer'}_b", obs)
            name = f"{base}_l{layout}_{'snow' if snow else 'summer'}"
            floor = V._floor_only(name + "_floor", obs)
            ids = V._ground_ids(obs, path)
            edge, _ = V._fit_ground(path, ids, snow, layout)
            if layout in DECK_ELEVATOR_LIT_LAYOUTS:
                lights[(DECK_ELEVATOR_LIGHT_ROW + row, layout)] = V._spill_layer(k, ids, layout, path, snow, edge)
            _level(path, ids[0])
            V._lay_paving(name + "_pave", path, obs, floor, os.path.dirname(sheet), edge)
    make_sheet(out, DECK_ELEVATOR_LIGHT_ROW, DECK_ELEVATOR_LAYOUTS, sheet)
    # 光だけの行を足し、アルファつきで書き直す（make_sheet は半透明を残さない）
    full = np.zeros((2 * DECK_ELEVATOR_LIGHT_ROW * CELL, DECK_ELEVATOR_LAYOUTS * CELL, 4), np.uint8)
    full[:DECK_ELEVATOR_LIGHT_ROW * CELL] = load_rgba8(sheet)
    for (r, c), im in lights.items():
        full[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL] = im
    full[full[..., 3] == 0] = (*TRANSPARENT, 255)
    save_rgba(sheet, full)
