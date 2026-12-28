"""地中の送電線（275kV。#1523。ADR 0055）の坑口（電線をケーブルに替えて地下へ下ろす鉄塔と、洞道の口）と、洞道の way のシートを描く。

コンクリートとケーブルは Blender の場面（sheetlib のカメラ・光）で描き、鉄塔・がいし・電線・格子戸・手すりは power.py の線で重ねる。
線が立体に隠れるかは、画素ごとに視線を飛ばして決める。鉄塔の影は、カメラに写らない細い棒で落とす。
形・寸法・色は見本（#1524 の draw_solids.py の riser・under）。

座標は power.py と同じ（タイル 1 辺 = 10、z = 上。1 段 = H）。坑口は向き 0 = 南が低い坂（北の山へ潜る。dat の [n]）の形で書き、90 度ずつ反時計回りに回す（n → w → s → e）。
本体は坑口に 2 段の坂しか使わない（高さの係数が 2 の pak128。bauer/tunnelbauer.cc）。
"""
import math
import os

import bpy
import numpy as np
import power as K
import sheetlib as R
import wa_materials
from mathutils import Vector
from sheetlib.cells import cut_alpha, finalize
from sheetlib.core import SCALE, clear_models, set_anchor

TO_CAM = Vector((0.6124, -0.6124, 0.5)).normalized()
WALL, COPING, FLOOR, DARK = (184, 184, 176), (200, 200, 192), (168, 168, 160), (40, 40, 48)
CABLE = (40, 40, 48)
PHASES = ((168, 64, 56), (216, 216, 208), (64, 88, 152))         # 洞道の中のケーブル（外側から）
STRAIN = ((160, 168, 168), (112, 120, 128))                      # 横に張るがいし。上を向くケーブルの端（白）と紛れないように、灰色にする
HOLE = "power_hole"


def mat(rgb, snow, noise=0.05, grain=3.0):
    """明るさにむらのある材質。snow なら、上を向く面だけ雪になる"""
    name = "power_%02x%02x%02x_%d_%g_%g" % (*rgb, snow, noise, grain)
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    new, link = nt.nodes.new, nt.links.new
    geo, tex, ramp = new("ShaderNodeNewGeometry"), new("ShaderNodeTexNoise"), new("ShaderNodeValToRGB")
    tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = grain, 2.0
    link(geo.outputs["Position"], tex.inputs["Vector"])

    def lin(c, k):
        v = min(1.0, c / 255 * k)
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    for e, pos, k in zip(ramp.color_ramp.elements, (0.38, 0.62), (1 - noise, 1 + noise)):
        e.position, e.color = pos, (*(lin(c, k) for c in rgb), 1)
    link(tex.outputs["Fac"], ramp.inputs["Fac"])
    out = ramp.outputs["Color"]
    if snow:
        sep, gt, mix = new("ShaderNodeSeparateXYZ"), new("ShaderNodeMath"), new("ShaderNodeMix")
        link(geo.outputs["Normal"], sep.inputs[0])
        gt.operation, gt.inputs[1].default_value = "GREATER_THAN", 0.6
        link(sep.outputs["Z"], gt.inputs[0])
        mix.data_type = "RGBA"
        link(gt.outputs[0], mix.inputs["Factor"])
        link(out, mix.inputs[6])
        mix.inputs[7].default_value = (*R.SNOW_RGB, 1)
        out = mix.outputs[2]
    bsdf = nt.nodes["Principled BSDF"]
    if snow:                                                                   # 周りの雪の地面と同じ明るさまで持ち上げる
        lift = new("ShaderNodeMath")
        lift.operation, lift.inputs[1].default_value = "MULTIPLY", 0.17
        link(gt.outputs[0], lift.inputs[0])
        link(lift.outputs[0], bsdf.inputs["Emission Strength"])
        bsdf.inputs["Emission Color"].default_value = (0.9, 0.92, 1.0, 1)
    bsdf.inputs["Roughness"].default_value = 0.8
    link(out, bsdf.inputs["Base Color"])
    return m


def coat(ob, geo, snow):
    """コンクリートの部品 1 つに、むら・薄い雨だれ・地際の汚れ・型枠の継ぎ目を付ける（#1750。wa_materials._concrete）。雪の載る上の面には付けない"""
    m = ob.data.materials[0]
    wa_materials.coat(ob, ("flat", m.name), [geo], "concrete", wa_materials.Look(top=not snow), lambda _spec: m)


def hole():
    """透明に抜く材質（坂の地面に隠れる所）"""
    if HOLE in bpy.data.materials:
        return bpy.data.materials[HOLE]
    m = bpy.data.materials.new(HOLE)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    nt.links.new(nt.nodes.new("ShaderNodeHoldout").outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
    return m


class Model:
    """部品の置き場。座標は向き 0 の形で書き、turn（90 度単位、反時計回り）で回す。slope = (高い側の向き, 段) なら、その坂の地面に沿って傾ける"""
    def __init__(self, turn, snow, slope=None):
        self.turn, self.snow, self.slope, self.jobs, self.ghosts = turn, snow, slope, [], []
        self.cv = K.Canvas()

    def at(self, p):
        x, y, z = p
        for _ in range(self.turn):
            x, y = -y, x
        if self.slope:                       # 低い側の辺が z=0、高い側の辺が段の高さ。壁の面は垂直のまま上下にずらす
            d, lev = self.slope
            dx, dy = ARMS[d]
            z += lev * K.H * (x * dx + y * dy + 5) / 10
        return np.array([x, y, z], float)

    def mesh(self, verts, faces, m):
        return R.mesh_object("p", [tuple(self.at(v)) for v in verts], faces, m)

    def box(self, x0, x1, y0, y1, z0, z1, rgb, noise=0.05, grain=3.0, conc=False):
        geo = R.box((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, x1 - x0, y1 - y0, z1 - z0)
        ob = self.mesh(*geo, mat(rgb, self.snow, noise, grain))
        if conc:
            coat(ob, geo, self.snow)
        return ob

    def tube(self, a, b, r, rgb, n=14):
        a, b = Vector(a), Vector(b)
        u = (b - a).normalized()
        s = u.cross(Vector((0, 0, 1)) if abs(u.z) < 0.9 else Vector((1, 0, 0))).normalized()
        t = u.cross(s)
        ring = [s * math.cos(2 * math.pi * i / n) * r + t * math.sin(2 * math.pi * i / n) * r for i in range(n)]
        faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
        return self.mesh([a + q for q in ring] + [b + q for q in ring], faces, mat(rgb, self.snow, 0.03))

    def ghost(self, a, b, w):
        """影だけを落とす細い棒"""
        ob = self.tube(a, b, w / 2, (128, 128, 128), 4)
        ob.visible_camera = False
        self.ghosts.append(ob)

    def line(self, a, b, cols, bias=0.05):
        self.jobs.append(lambda: self.cv.line(self.at(a), self.at(b), cols, bias))


def gate_front(m, zb):
    """口の奥の暗がりと、鉄の格子の戸"""
    m.box(-1.3, 1.3, -2.6, -2.4, -0.2, zb - 0.7, DARK, 0.02)
    for i in range(4):
        x = -0.98 + 0.65 * i
        m.line((x, -2.7, 0.05), (x, -2.7, zb - 0.72), (K.STEEL[1],))
    m.line((-1.0, -2.7, 1.2), (1.0, -2.7, 1.2), (K.STEEL[1],))


def riser(m):
    """坑口。低い側に洞道の口、その上に、電線を受けてケーブルで下ろす鉄塔。電線の境の高さは地上の線と同じ（低い側の地面が基準）"""
    s, zb, ty = K.K275, 2.7, -1.2
    top = zb + 0.22

    def gz(y):
        return 2 * K.H * (y + 5) / 10
    # 坂の地面に埋まる所を抜く。口の前だけは、床の高さまで掘ってある
    for x0, x1, y0 in ((-5, -1.9, -5), (1.9, 5, -5), (-1.9, -1.45, -3.4), (1.45, 1.9, -3.4), (-1.45, 1.45, -2.4)):
        ob = m.mesh([(x0, y0, -3), (x1, y0, -3), (x1, 5, -3), (x0, 5, -3), (x0, y0, gz(y0)), (x1, y0, gz(y0)), (x1, 5, gz(5)), (x0, 5, gz(5))],
                    [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], hole())
        ob.visible_shadow = ob.visible_diffuse = False
    for x in (-1.98, 1.98):                                                    # 掘った所の両脇の低い壁
        m.box(x - 0.14, x + 0.14, -5.0, -3.0, -0.1, 0.85, WALL, conc=True)
    for x0, x1 in ((-2.3, -1.2), (1.2, 2.3)):                                  # 口の両脇の壁
        m.box(x0, x1, -3.4, 0.6, -0.2, zb, WALL, 0.07, 1.5, conc=True)
    m.box(-2.3, 2.3, -3.4, 0.6, zb - 0.7, zb, WALL, 0.07, 1.5, conc=True)
    m.box(-2.45, 2.45, -3.55, 0.7, zb, top, COPING, conc=True)
    m.box(-1.9, 1.9, -5.0, -2.4, 0.0, 0.06, FLOOR, conc=True)                             # 口の前の床
    gate_front(m, zb)

    def mast():
        p = m.at((0, ty, 0))
        K.tower(m.cv, K.replace(s, base=0.95), (p[0], p[1]), 0.0, (0,) if m.turn % 2 == 0 else (90,), lambda x, y: top, s.ins * 0.75, m.snow)
    m.jobs.append(mast)
    m.ghost((0, ty, top), (0, ty, 11.5), 0.6)
    for i, k in K.lines(s):                                                    # 低い側の境からの電線
        r = k * (s.off(i) if i is not None else 0.0)
        z = K.z_mast(s, i)
        pts = [np.array([r, ty - (5.0 + ty) * u, z - (z - K.z_edge(s, i)) * (1 - (1 - u) ** 2)]) for u in np.linspace(0, 1, 15)]
        for a, b in zip(pts, pts[1:]):
            m.line(a, b, K.W1 if i is None else s.wire, 0.0)
        if i is None:
            continue
        m.jobs.append(lambda pts=pts: K.strain(m.cv, s, [m.at(q) for q in pts], s.ins * 0.9, STRAIN))
        # 腕の先のケーブルの端（上向きの白いがいし管）と、胴に沿って下りるケーブル
        za, x, xi = s.arms[i] - s.ins * 0.75, k * (s.off(i) - 0.45), k * (0.24 + 0.14 * i)
        m.jobs.append(lambda x=x, za=za: K.string(m.cv, m.at((x, ty, za + 0.1)), m.at((x, ty, za + 0.95)), 0.7))
        m.line((x, ty, za + 0.95), (r, ty - 0.1, z), (K.WIRE,), 0.4)
        m.line((x, ty, za), (xi, ty - 0.35, za - 0.9), (CABLE,), 0.3)
        m.line((xi, ty - 0.35, za - 0.9), (xi, ty - 0.6, top), (CABLE,), 0.5)


ARMS = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}


def under(m, exits):
    """洞道の 1 マス（地下の表示でだけ見える）。床と両脇の壁、棚に載せた 3 本ずつのケーブル。奥（北・西）の壁は高く、手前の壁は低くして中を見せる"""
    e = 2.6
    floor, wall, rack = (152, 152, 144), (176, 176, 168), (120, 128, 128)

    def slab(x0, x1, y0, y1, z0, z1, rgb, grain=2.0):
        x0, x1, y0, y1 = *sorted((x0, x1)), *sorted((y0, y1))
        m.box(x0, x1, y0, y1, z0, z1, rgb, 0.05, grain)
    slab(-e, e, -e, e, -0.2, 0.0, floor)
    for d, (dx, dy) in ARMS.items():
        side = {"n": ("w", "e"), "s": ("w", "e"), "e": ("n", "s"), "w": ("n", "s")}[d]
        if d not in exits:                                                     # 閉じた辺の壁
            h = 1.7 if d in "nw" else 0.5
            if dx:
                slab(dx * e, dx * (e + 0.4), -e - 0.4, e + 0.4, -0.2, h, wall)
            else:
                slab(-e - 0.4, e + 0.4, dy * e, dy * (e + 0.4), -0.2, h, wall)
            continue
        slab(*((dx * e, dx * 5, -e, e) if dx else (-e, e, dy * e, dy * 5)), -0.2, 0.0, floor)
        for q in side:
            h, (qx, qy) = 1.7 if q in "nw" else 0.5, ARMS[q]
            slab(*((dx * e, dx * 5, qy * e, qy * (e + 0.4)) if dx else (qx * e, qx * (e + 0.4), dy * e, dy * 5)), -0.2, h, wall)
    ns, ew = [d for d in "ns" if d in exits], [d for d in "ew" if d in exits]
    main = "ns" if len(ns) == 2 else "ew" if len(ew) == 2 else None

    def tube(a, b, i):
        m.tube((*a, 0.42), (*b, 0.42), 0.17, PHASES[i])

    def racks(d, near):
        """腕 d の棚の受け（ケーブルの下の角材）"""
        dx, dy = ARMS[d]
        for t in near:
            for k in (-1, 1):
                a, b = k * 0.95, k * 2.5
                slab(*((dx * t - 0.14, dx * t + 0.14, a, b) if dx else (a, b, dy * t - 0.14, dy * t + 0.14)), 0.0, 0.26, rack)
    for d in exits:
        racks(d, (3.75, 1.25) if main and d in main else (3.75,))
    for i in range(3):
        for k in (-1, 1):
            a = k * (2.2 - 0.52 * i)
            if main:
                tube(*(((a, -5), (a, 5)) if main == "ns" else ((-5, a), (5, a))), i)
            elif len(exits) == 2:                                              # 曲がり: 同じ色どうしを角でつなぐ
                sx, sy = ARMS[ew[0]][0], ARMS[ns[0]][1]
                c = (a, a * sx * sy)
                tube((a, 5 * sy), c, i)
                tube(c, (5 * sx, c[1]), i)
                m.tube((*c, 0.25), (*c, 0.59), 0.17, PHASES[i])
            for d in [d for d in exits if main and d not in main]:             # 枝: 幹の手前の側の、同じ色のケーブルへつなぐ
                dx, dy = ARMS[d]
                end = 2.2 - 0.52 * i
                q = [((dx * t, a, z) if dx else (a, dy * t, z)) for t, z in ((5, 0.42), (3.0, 0.62), (end, 0.62))]  # 境では隣のマスと同じ高さ、幹の上へ持ち上げる
                m.tube(q[0], q[1], 0.17, PHASES[i])
                m.tube(q[1], q[2], 0.17, PHASES[i])


def draw(name, turn, snow, build, slope=None):
    """1 マスを描いて 256px の RGB を返す"""
    clear_models()
    scene = bpy.context.scene
    set_anchor(K.CY * SCALE)
    keep = scene.render.resolution_x, scene.render.resolution_y
    scene.render.resolution_x = scene.render.resolution_y = K.CELL
    m = Model(turn, snow, slope)
    build(m)
    scene.render.filepath = os.path.join(R.WORK, f"{name}.png")
    bpy.ops.render.render(write_still=True)
    im = R.load_rgba8(scene.render.filepath).copy()
    scene.render.resolution_x, scene.render.resolution_y = keep
    cut_alpha(im, 128)
    rgb, _ = finalize(im)
    solid = im[..., 3] > 0
    m.cv.rgb[solid] = rgb[solid]
    if m.jobs:
        for ob in m.ghosts:                                  # 影だけの棒は視線をさえぎらない
            ob.hide_viewport = True
        deps = bpy.context.evaluated_depsgraph_get()
        deps.update()
        m.cv.block = lambda p: scene.ray_cast(deps, Vector(p) + TO_CAM * 0.12, TO_CAM)[0]
        for job in m.jobs:
            job()
    print(f"[draw] {name}", flush=True)
    return m.cv.rgb


def tunnel_sheet(name):
    """列 = 坂の高い側 n・w・s・e、行 0・1 = 夏・雪。行 2 はアイコン（列 0）・カーソル（列 1）・空のセル（列 2）"""
    K.save_cells(name, {(snow, t): draw(f"{name}_{t}_{snow}", t, bool(snow), riser) for t in range(4) for snow in (0, 1)}, 3, 4)


# 洞道のマス: ami_dat.py の POWER_UNDER_KEYS と同じ並び
UNDER_CELLS = {(0, 0): "ns", (0, 1): "ew", (0, 2): "ne", (0, 3): "nw", (0, 4): "se", (0, 5): "sw", (0, 6): "nse", (0, 7): "new",
               (1, 0): "nsw", (1, 1): "sew", (1, 2): "nsew"}


def under_sheet(name):
    """行 0・1 = 洞道、行 2・3 = 坂の洞道（列 = 1 段の高い側 n・w・s・e、2 段の n・w・s・e）。地下に雪は無いので、行 3 は行 2 と同じ絵"""
    cells = {rc: draw(f"{name}_{exits}", 0, False, lambda m, exits=exits: under(m, exits)) for rc, exits in UNDER_CELLS.items()}
    for lev in (1, 2):
        for i, d in enumerate("nwse"):
            exits = "ns" if d in "ns" else "ew"
            im = draw(f"{name}_{exits}_up{d}{lev}", 0, False, lambda m: under(m, exits), (d, lev))
            cells[2, 4 * lev - 4 + i] = cells[3, 4 * lev - 4 + i] = im
    K.save_cells(name, cells, 4, 8)
