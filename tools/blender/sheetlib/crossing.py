"""踏切（crossing。線路 × 道路）のシート（AMI。#111）。

本体は踏切のタイルで、道路と線路の way の絵の上に、踏切の奥の絵（乗り物より前に描く）と手前の絵（乗り物の後に描く）を重ねる
（obj/crossing.cc の calc_image。踏切は way より後に並ぶ: dataobj/objlist.cc の PRI_CROSSING）。
奥の絵は pak128 の踏切と同じくタイル全面を描き、下の way の絵（道床が路面の上に出る）を隠す:
    道路の直線の絵（道路の way のシートのセルを写し、停止線のあいだの中央線を消す）→ 停止線 → 線路に沿う踏板（ゴム）と、レールの頭・溝
    → 奥の側の遮断機・警報機
手前の絵は、手前の側の遮断機・警報機だけ。
遮断機・警報機は日本式の第 1 種踏切（黄黒の遮断かん、黄黒の柱に X 字の標識と赤い 2 灯）で、道路の左側（左側通行）に線路を挟んで 2 基。
奥・手前は線路で分ける（東西の線路は南の側、南北の線路は東の側が手前。docs/reference/way-addon.md の 2 章の「手前/奥」）。
車は踏切のタイルの外（隣の道路のタイル）で止まるので、タイルの上を通る列車に合わせる。

シートの並び（make_sheet。列と雪の行は tools/blender/sheet_rows.py の定義で、dat を書く側も同じ物を読む）:
    列 0: 道路が南北（dat の [ns]）で開いた絵、列 1: 同じ向きで閉じた絵、列 2・3: 道路が東西（[ew]）の開いた絵・閉じた絵
    行 0: 夏の奥の絵、行 1: 夏の手前の絵、行 2・3: 雪の奥・手前（dat の [1]）
dat の [ns]・[ew] は waytype[0]（道路）の向き（本体は waytype[1] の線路が南北のとき [ew] の絵を使う。crossing_desc.h の get_background と
boden/grund.cc の crossing_t の作り方）。
"""
import hashlib
import math
import os

import bpy
import numpy as np
from mathutils import Vector
from sheet_dims import dim

# 列・雪の絵の行のずらし（夏の奥・手前が行 0・1）。dat を書く側も同じ定義を読む（#302）
from sheet_rows import CROSSING_COLS, CROSSING_SNOW_ROW, NARROW_RAIL_CROSSING_COLS, WAY_SNOW_ROWS

from . import core as _core
from . import sheetlib as _s
from .cells import GROUND_CY, ROAD_CY, SPECIAL_NAMES, _code, _ground_mask, cut_alpha, load_rgba8, make_sheet, render_cell, save_rgba, spread_rows
from .core import (
    CELL,
    PATH_EXT,
    PX_PER_UNIT,
    TILE,
    TRANSPARENT,
    box,
    clear_models,
    clip_to_tile,
    datum_move,
    make_material,
    mesh_object,
    set_anchor,
    straight,
    sweep,
)
from .road_parts import _M_LINE, EDGE_LINE, LINE_TOP, LINE_W
from .sidewalk import SIDEWALK_RISE
from .track_parts import RAIL_IN, RAIL_OUT, RAIL_Z0, RAIL_Z1

# ---- 踏板（線路に沿ってタイルの端から端まで。道路の路面の上に重ねる）
PANEL_HALF = dim("crossing.panel_half", 1.25)  # 踏板の半幅（経路の中心から。レールの外側 0.52 の外へ約 0.7。iss・pak128 の踏切の板と同じくらい）
FLANGE_W = dim("crossing.flange_w", 0.10)  # レールの内側の溝（車輪のフランジの通り道）の幅
_M_PANEL = ("crossing_panel", (0.075, 0.075, 0.08), 0.9)         # ゴムの踏板（黒灰。光が当たって画面では約 0.2 の灰）
_M_FLANGE = ("crossing_flange", (0.01, 0.01, 0.01), 0.9)          # 溝
_M_RAIL_HEAD = ("crossing_rail", (0.92, 0.91, 0.88), 0.4)   # レールの頭（車輪で磨かれた鋼。AMI の線路の RAIL_HEAD_RGB と同じ色）
_M_PANEL_SNOW = ("crossing_panel_snow", (0.80, 0.83, 0.88), 0.9)  # 雪の絵の踏板（踏まれた雪で、道床の雪より少し暗い）

# ---- 遮断機・警報機（寸法はタイル 1 辺 = 10。道路の車道の半幅は 3.6、路側の白線は 3.37）
POST_SIDE = dim("crossing.post_side", 4.2)  # 柱の、道路の中心からの距離（路側の白線の外）
POST_TRACK = dim("crossing.post_track", 2.4)  # 柱の、線路の中心からの距離（線路の道床の半幅 1.9 の外）
POST_W, POST_H = 0.12, dim("crossing.post_h", 3.0)  # 警報機の柱の太さと高さ
POST_STRIPE = 0.3          # 柱の黄黒の縞の長さ
SIGN_Z = dim("crossing.sign_z", 2.75 + (POST_H - 3.0))  # X 字の標識の中心の高さ（指定が無ければ柱の高さに追従）
SIGN_L, SIGN_W, SIGN_T = 1.3, 0.22, 0.04  # X 字の板の長さ・幅・厚み
SIGN_ANGLE = 30            # X 字の板の傾き（水平から、度）
LAMP_Z = dim("crossing.lamp_z", 2.15 + (POST_H - 3.0))  # 赤い灯の高さ（指定が無ければ柱の高さに追従）
LAMP_GAP = 0.32            # 2 灯の、柱の中心からの横の距離
LAMP_SIZE = 0.2            # 灯の大きさ
LAMP_PLATE = (0.95, 0.34, 0.04)  # 灯の背板（横・縦・厚み）
GATE_IN = dim("crossing.gate_in", 0.35)  # 遮断機の箱の、柱から道路の側への距離
GATE_BOX = (0.3, 0.3, 0.85)  # 遮断機の箱（横・奥行き・高さ）
ARM_W = 0.1                # 遮断かんの太さ
ARM_LEN = dim("crossing.arm_len", POST_SIDE - GATE_IN - 0.3)  # 遮断かんの長さ（閉じると道路の中心の手前 0.3 まで、進む側の車線をふさぐ）
ARM_STRIPE = 0.4           # 遮断かんの黄黒の縞の長さ
_M_YELLOW = ("crossing_yellow", (0.95, 0.75, 0.05), 0.6)
_M_BLACK = ("crossing_black", (0.05, 0.05, 0.05), 0.6)
_M_BOX = ("crossing_box", (0.45, 0.45, 0.43), 0.7)
_M_PLATE = ("crossing_plate", (0.04, 0.04, 0.04), 0.7)
_M_LAMP_OFF = ("crossing_lamp_off", (0.30, 0.04, 0.04), 0.4)
_M_LAMP_ON = ("crossing_lamp_on", (1.00, 0.10, 0.05), 0.4, 0.0, 3.0)  # 閉じた絵（点灯）。光らせて暗い面でも赤く見せる
# lamp_glow（#1385）の点灯: 灯の見えている画素を、夜も暗くならない特殊色 light_red（昼も同じ #FF211D）にする（_glow_pixels）
_M_LAMP_GLOW = ("crossing_lamp_glow", *_M_LAMP_ON[1:], "light_red")
GATE_ALPHA = 128           # 遮断機・警報機の層で残す画素の不透明度（細い部品の輪郭を消しすぎない。架線の THIN_ALPHA と同じ）

# 道路の向き → (線路の経路, [(柱の位置, 道路の側への向き a, 向かってくる車の側への向き f, 手前の絵か)])
# 柱は、道路を進む車の左側（左側通行）で、線路の手前に立つ。南北の道路: 南から来る車は西の側、北から来る車は東の側
_ASSEMBLIES = {
    "ns": (("w", "e"), [((-POST_SIDE, -POST_TRACK), (1, 0), (0, -1), True),
                        ((POST_SIDE, POST_TRACK), (-1, 0), (0, 1), False)]),
    "ew": (("s", "n"), [((-POST_TRACK, POST_SIDE), (0, -1), (-1, 0), False),
                        ((POST_TRACK, -POST_SIDE), (0, 1), (1, 0), True)]),
}
_TILE_EDGE = {"n": (0, TILE / 2), "s": (0, -TILE / 2), "e": (TILE / 2, 0), "w": (-TILE / 2, 0)}


# ---- 停止線（#462）。踏切のタイルの 2 つの道路の口に、向かってくる車の車線（道路の中心線から路側線の中心まで）に引く。
# 位置はタイルの端、太さは iss の踏切（refs/iss の crossing_rear.png の停止線。距離 4.65〜5.0）と同じ（2026-12-03、ユーザーの決定）。
# 停止線のあいだには中央線を引かない（路側線は残す。同じ決定）
STOP_D = dim("crossing.stop_d", 4.75)  # 停止線の中心の、タイルの中心からの距離
STOP_W = dim("crossing.stop_w", 0.5)  # 停止線の幅


def _stop_lines(assemblies):
    """停止線。柱ごとに 1 本: f（向かってくる車の側）へ距離 d の所に、道路の中心線から柱の側（-a）へ引く。
    柱は車の左側に立つので、停止線は進入する車線に引かれる（左側通行）"""
    d, w = STOP_D, STOP_W
    white = make_material(_M_LINE, "road_line")
    obs = []
    for _, a, f, _ in assemblies:
        a, f = Vector((*a, 0.0)), Vector((*f, 0.0))
        c = f * d - a * (EDGE_LINE / 2)
        sx, sy = (w, EDGE_LINE) if f.x else (EDGE_LINE, w)
        obs.append(mesh_object("crossing_stop_line", *box(c.x, c.y, LINE_TOP / 2, sx, sy, LINE_TOP), white))
    return obs


# 中央線を消す帯の半幅（白線の半幅 0.075 と、縁のぼけ）。指定が無ければ road.line_w の半分の増減に追従する
CENTER_ERASE_HALF = dim("crossing.center_erase_half", 0.3 + (LINE_W - 0.15) / 2)
# 白線の明るさのしきい値を取る帯（中心線からの距離。消す帯の外側で、同じだけ動く）。この帯の路面の RGB の最大値より明るければ白線とみなす。
# 路面の明るさは道路の種類で違う（幹線道路・高速道路は暗い）ので、固定の値では白線の縁のぼけが残る
CENTER_ERASE_REF = (0.35 + (CENTER_ERASE_HALF - 0.3), 0.55 + (CENTER_ERASE_HALF - 0.3))


def _erase_center(cell, road_dir, half_len):
    """写した道路のセル（pak128 で 1 の長さが横 6.4px・縦 3.2px）から、停止線のあいだ（タイルの中心から道路の向きに
    half_len まで）の中央線を消す。白い画素を、道路を横切る向きに 2px（SCALE 倍）ずつ離れた路面の画素で埋める。路側線は残す"""
    scale = CELL // 256
    yy, xx = np.mgrid[0:CELL, 0:CELL]
    a = (xx + 0.5 - CELL / 2) / (6.4 * scale)
    b = (yy + 0.5 - CELL / 2) / (3.2 * scale)
    u, v = (a + b) / 2, (b - a) / 2
    across, along, step_x = (u, v, 2) if road_dir == "ns" else (v, u, -2)
    level = cell[..., :3].max(axis=-1)
    ref = (np.abs(across) >= CENTER_ERASE_REF[0]) & (np.abs(across) < CENTER_ERASE_REF[1]) & (np.abs(along) < half_len) & (cell[..., 3] > 0)
    bright = level > level[ref].max()
    todo = bright & (cell[..., 3] > 0) & (np.abs(across) < CENTER_ERASE_HALF) & (np.abs(along) < half_len)
    out = cell.copy()
    for y, x in zip(*np.nonzero(todo)):
        for k in (1, -1, 2, -2, 3, -3):
            sy, sx = y + k * scale, x + k * step_x * scale
            if not bright[sy, sx] and cell[sy, sx, 3] > 0:
                out[y, x] = cell[sy, sx]
                break
        else:
            raise SystemExit(f"[crossing] 中央線を埋める路面の画素が無い（{road_dir} {x},{y}）")
    return out


def _strip(path, u0, u1, z, th, mat, name):
    """経路に沿う、横 u0〜u1・上面 z・厚み th の帯"""
    return mesh_object(name, *sweep(path, [(u0, z - th), (u1, z - th), (u1, z), (u0, z)]), mat)


def _srgb(x):
    return x ** (1 / 2.2)


def _snow_edge_material(d, s0, s1, off=0.0, steps=6, rubber=_M_PANEL, snow=_M_PANEL_SNOW):
    """除雪した車道の踏板（ゴム）から路肩の雪の踏板へ、線路に沿う位置 |s| が s0 から s1 にかけて色を移す材質（#915）。
    s は物の座標（頂点の位置）を線路の向き d に射した値から、基準面で動かした分 off を引いた値で、上面も側面も同じ s で同じ色になる。
    色は画面の明るさ（sRGB に近い 1/2.2 乗）でゴムと雪のあいだを等分した段で置き、段のあいだは線形につなぐ"""
    name = f"crossing_panel_snow_edge_{d.x:+.0f}{d.y:+.0f}_{s0:.2f}_{s1:.2f}_{off:.4f}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = (d.x, d.y, 0.0)
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Object"], dot.inputs[0])
    sub = nt.nodes.new("ShaderNodeMath")
    sub.operation = "SUBTRACT"
    sub.inputs[1].default_value = off
    nt.links.new(dot.outputs["Value"], sub.inputs[0])
    ab = nt.nodes.new("ShaderNodeMath")
    ab.operation = "ABSOLUTE"
    nt.links.new(sub.outputs["Value"], ab.inputs[0])
    rng = nt.nodes.new("ShaderNodeMapRange")
    rng.clamp = True
    rng.inputs["From Min"].default_value = s0
    rng.inputs["From Max"].default_value = s1
    nt.links.new(ab.outputs["Value"], rng.inputs["Value"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    el = ramp.color_ramp.elements
    a, b = rubber[1], snow[1]
    for i in range(steps + 1):
        t = i / steps
        rgb = [(_srgb(x) * (1 - t) + _srgb(y) * t) ** 2.2 for x, y in zip(a, b)]
        e = el[i] if i < len(el) else el.new(t)
        e.position = t
        e.color = (*rgb, 1)
    nt.links.new(rng.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = _M_PANEL[2]
    return m


def _rail_line(sg, rail, inner, snow, look):
    """歩道・細い道の踏切のレール脇の暗い線の (横の範囲, 材質の組)。sg は +1 が手前のレール。夏は内側の溝。
    look に snow_side（材質の組）があれば、雪の絵では線路の雪の絵に合わせて、どちらのレールも手前の側にその色で引く（#1963。
    way は手前に見えるレールの側面を線に描くので、手前のレールでは溝の反対側になり、隣の線路のタイルとの継ぎ目で 2px の段に見えた）"""
    side = look.get("snow_side") if snow else None
    if side is None:
        return sorted((sg * inner, sg * rail[0])), _M_FLANGE
    if sg < 0:
        return sorted((sg * inner, sg * rail[0])), side
    return (rail[1], rail[1] + rail[0] - inner), side


def _taper_strip(d, pts, z, th, mat, name):
    """線路の向き d に沿う、厚み th・上面 z の帯。pts は (s, u0, u1) の並び（s の順）で、横の範囲を s ごとに変えられる（間は直線でつなぐ）"""
    n = Vector((d.y, -d.x, 0.0))  # sweep と同じ横の向き
    d3 = Vector((d.x, d.y, 0.0))
    verts, faces = [], []
    for s, u0, u1 in pts:
        p = d3 * s
        verts += [p + n * u0 + Vector((0, 0, z - th)), p + n * u1 + Vector((0, 0, z - th)),
                  p + n * u1 + Vector((0, 0, z)), p + n * u0 + Vector((0, 0, z))]
    for i in range(len(pts) - 1):
        a, b = 4 * i, 4 * (i + 1)
        faces += [(a + k, a + (k + 1) % 4, b + (k + 1) % 4, b + k) for k in range(4)]
    last = 4 * (len(pts) - 1)
    faces += [(3, 2, 1, 0), (last, last + 1, last + 2, last + 3)]
    return mesh_object(name, verts, faces, mat)


def _deck(track_path, snow, datums, rail, flange_w=None, snow_clear=None, snow_edge=None, panel_look=None):
    """踏板とレールの頭・溝。rail はレールの頭の横の範囲（経路の中心からの内側・外側）と上面の高さ。
    踏板の上面はレールの頭と同じ高さ。線路の way のレールと同じ基準面（datums["rail"]）で動かし、タイルの外を切る。
    flange_w は溝の幅（None なら FLANGE_W）。snow_clear（None なら無し）を渡すと、雪の絵の踏板を、線路に沿う位置 |s| がこの値までの所
    （車道）だけ夏のゴムにし、外（路肩）は雪の踏板のままにする（除雪した車道。踏板を線路に沿って 3 本に分けるので、路肩の側面も雪の色）。
    snow_edge（None なら無し。snow_clear と一緒に渡す）は (s0, s1, g0, g1) で、雪の絵の踏板を 3 本に分けず 1 枚にし、|s| が s0 から s1 にかけて
    ゴムから雪の踏板の色へ移す（_snow_edge_material。写した道路の雪の絵の、車道の黒から路肩の白へのぼかしに合わせる）。溝は |s| が g0 まで flange_w、
    g1 から外は FLANGE_W（雪の路肩では溝が雪で埋まり、ラウンド 1 より前の細い線のまま）で、あいだは幅を直線で細める（#915 の欠点 1・2）
    panel_look（None なら無地のゴム）は踏板の見た目の辞書: mat（踏板の材質の組）・snow（無くてよい。雪の踏板の材質の組）・joint（線路を横切る目地の (間隔, 幅, 材質の組)。タイルの中心から
    半間隔ずらして並べ、タイルの辺には置かない）・edge（無くてよい。踏板の両縁の帯の (幅, 材質の組)）・
    side（無くてよい。側面の材質の組）・flat（無くてよい。真なら板を薄くし、側面も側面の目地も作らない。外側を _paint_ramp の傾斜でつなぐとき。#1348）。
    目地は側面にも下ろす（flat なら上面だけ）。雪の絵では、除雪した所だけに引く"""
    look = panel_look or {}
    flat = look.get("flat", False)
    m_panel, m_snow = look.get("mat", _M_PANEL), look.get("snow", _M_PANEL_SNOW)
    flange_w = FLANGE_W if flange_w is None else flange_w
    top = rail[2]
    panel_th = 0.02 if flat else top + 0.3  # 踏板の厚み
    joint_th, over = (0.02, 0.0) if flat else (0.3, 0.01)  # 目地の厚みと、側面へ出す量
    groove = None  # 溝の幅を s で変えるとき (g0, g1)
    if snow and snow_clear is not None and snow_edge is not None:
        d = (track_path[1] - track_path[0]).normalized()
        move = datum_move(datums["rail"])
        off = move.to_2d().dot(d) if move is not None else 0.0  # 基準面で動かした分（物の座標の s がずれる）
        s0, s1, g0, g1 = snow_edge
        mat = make_material(m_snow, "crossing_panel") if _core.LAYOUT else _snow_edge_material(d, s0, s1, off, rubber=m_panel, snow=m_snow)
        obs = [_strip(track_path, -PANEL_HALF, PANEL_HALF, top, panel_th, mat, "crossing_panel")]
        groove = (g0, g1)
    elif snow and snow_clear is not None:
        d = (track_path[1] - track_path[0]).normalized()
        s0, s1 = track_path[0].dot(d), track_path[1].dot(d)
        rubber, snow_m = make_material(m_panel, "crossing_panel"), make_material(m_snow, "crossing_panel")
        obs = [_strip([d * a, d * b], -PANEL_HALF, PANEL_HALF, top, panel_th, m, "crossing_panel")
               for (a, b), m in (((s0, -snow_clear), snow_m), ((-snow_clear, snow_clear), rubber), ((snow_clear, s1), snow_m))]
    else:
        panel = make_material(m_snow if snow else m_panel, "crossing_panel")
        obs = [_strip(track_path, -PANEL_HALF, PANEL_HALF, top, panel_th, panel, "crossing_panel")]
    if look:
        d = (track_path[1] - track_path[0]).normalized()
        reach = TILE / 2 if not snow else (snow_edge[0] if snow_edge else snow_clear or 0.0)  # 雪の絵は除雪した所まで
        if "side" in look and reach and not flat:  # 踏板の側面（日陰の側が青く沈むので、色を別に持つ）
            for u0, u1 in ((-PANEL_HALF - 0.005, -PANEL_HALF), (PANEL_HALF, PANEL_HALF + 0.005)):
                obs.append(_taper_strip(d, [(-reach, u0, u1), (reach, u0, u1)], top, 0.3, make_material(look["side"], "crossing_panel"), "crossing_side"))
        if "edge" in look and reach:
            w, spec = look["edge"]
            for u0, u1 in ((-PANEL_HALF, w - PANEL_HALF), (PANEL_HALF - w, PANEL_HALF)):
                obs.append(_taper_strip(d, [(-reach, u0, u1), (reach, u0, u1)], top + 0.001, 0.01, make_material(spec, "crossing_edge"), "crossing_edge"))
        period, w, spec = look["joint"]
        n = int(TILE / 2 / period + 1)
        for s in (period * (i + 0.5) for i in range(-n, n)):
            if abs(s) + w / 2 >= min(reach, TILE / 2 - 0.01):
                continue
            for u0, u1 in ((-PANEL_HALF - over, -rail[1]), (flange_w - rail[0], rail[0] - flange_w), (rail[1], PANEL_HALF + over)):
                obs.append(_taper_strip(d, [(s - w / 2, u0, u1), (s + w / 2, u0, u1)], top + 0.0015, joint_th, make_material(spec, "crossing_joint"), "crossing_joint"))
    for side in (-1, 1):
        head = sorted((side * rail[0], side * rail[1]))
        flange = sorted((side * (rail[0] - flange_w), side * rail[0]))
        obs.append(_strip(track_path, *head, top + 0.002, 0.01, make_material(_M_RAIL_HEAD, "rail_head"), "rail_head"))
        if groove is None:
            obs.append(_strip(track_path, *flange, top + 0.002, 0.01, make_material(_M_FLANGE, "crossing_flange"),
                              "crossing_flange"))
            continue
        d = (track_path[1] - track_path[0]).normalized()
        sa, sb = track_path[0].dot(d), track_path[1].dot(d)
        g0, g1 = groove
        pts = [(s, *sorted((side * (rail[0] - w), side * rail[0])))
               for s, w in ((sa, FLANGE_W), (-g1, FLANGE_W), (-g0, flange_w), (g0, flange_w), (g1, FLANGE_W), (sb, FLANGE_W))]
        obs.append(_taper_strip(d, pts, top + 0.002, 0.01, make_material(_M_FLANGE, "crossing_flange"), "crossing_flange"))
    move = datum_move(datums["rail"])
    for ob in obs:
        if move is not None:
            for v in ob.data.vertices:
                v.co += move
        clip_to_tile(ob)
    return obs


def _hash01(*key):
    """整数の組から決まる 0〜1 の値（板ごとの色のばらつき。描くたびに同じ）"""
    n = 0
    for k in key:
        n = (n * 7919 + k * 104729 + 12345) % 1000003
    return (n * 48271 % 1000003) / 1000003


def _board_deck(track_path, snow, datums, rail, flange_w, look):
    """細い道の踏切の木の踏板（#1331）。板はレールと平行に並べ、道の幅だけに置く（外は線路の way の道床とレールが見える）。
    look は辞書: half（板を敷く長さの半分。線路に沿う）・gap（板のあいだの透き間の幅）・inner / outer（レールのあいだ・レールの外側 1 本あたりの板の枚数）・
    wide（踏板の半幅）・tones（板の色の組。板ごとに 1 つ選ぶ）・dark（透き間と木口の色）・
    snow（雪の絵で板に載る雪の (色, 車輪の通る |s|, その半幅, 車輪の所の雪の割合, ほかの所の割合)）・snow_side（無くてよい。雪の絵のレール脇の線の材質の組。_rail_line）"""
    d = (track_path[1] - track_path[0]).normalized()
    half, gap, wide = look["half"], look["gap"], look["wide"]
    flange_w = FLANGE_W if flange_w is None else flange_w
    top = rail[2]
    obs = []

    def put(pts, z, th, spec, name):
        obs.append(_taper_strip(d, pts, z, th, make_material(spec, name), name))

    put([(-half, -wide, wide), (half, -wide, wide)], top - 0.03, 0.03, look["dark"], "crossing_board_gap")
    inner = rail[0] - flange_w
    spans = [(-inner, inner, look["inner"]), (-wide, -rail[1], look["outer"]), (rail[1], wide, look["outer"])]
    row = 0
    for u0, u1, count in spans:
        step = (u1 - u0) / count
        for i in range(count):
            row += 1
            a, b = u0 + step * i + (gap / 2 if i else 0), u0 + step * (i + 1) - (gap / 2 if i < count - 1 else 0)
            joint = half * (0.5 * _hash01(row, 3) - 0.25) + half * (0.3 if row % 2 else -0.3)  # 板の継ぎ目（隣の列とずらす）
            for part, (s0, s1) in enumerate(((-half, joint - gap / 2), (joint + gap / 2, half))):
                tone = int(_hash01(row, part, 11) * len(look["tones"]))
                name, rgb, rough = look["tones"][tone]
                if not snow:
                    put([(s0, a, b), (s1, a, b)], top, 0.03, (name, rgb, rough), "crossing_board")
                    continue
                snow_rgb, wheel, wheel_w, least, most = look["snow"]
                n = max(1, round((s1 - s0) / 0.2))
                for k in range(n):
                    sa, sb = s0 + (s1 - s0) * k / n, s0 + (s1 - s0) * (k + 1) / n
                    bare = math.exp(-((abs((sa + sb) / 2) - wheel) / wheel_w) ** 2)
                    t = min(1.0, max(0.0, most + (least - most) * bare + 0.16 * (_hash01(row, part, k) - 0.5)))
                    t = round(t * 16) / 16
                    mixed = tuple((_srgb(x) * (1 - t) + _srgb(y) * t) ** 2.2 for x, y in zip(rgb, snow_rgb))
                    put([(sa, a, b), (sb, a, b)], top, 0.03, (f"{name}_snow{int(t * 16)}", mixed, rough), "crossing_board")
    for sgn in (-1, 1):
        head = sorted((sgn * rail[0], sgn * rail[1]))
        flange, m_flange = _rail_line(sgn, rail, inner, snow, look)
        put([(-half, *head), (half, *head)], top + 0.002, 0.01, _M_RAIL_HEAD, "rail_head")
        put([(-half, *flange), (half, *flange)], top + 0.002, 0.01, m_flange, "crossing_flange")
    move = datum_move(datums["rail"])
    if move is not None:
        for ob in obs:
            for v in ob.data.vertices:
                v.co += move
    return obs


def _keep_near_track(cell, road_dir, across_half, along_half):
    """写した道路のセルを、線路の近くの舗装（道の中心から across_half・線路の中心から along_half まで）だけ残して透明にする。
    外は、下に描かれる道路と線路の way の絵がそのまま見える。道の向きの端は少しうねらせる"""
    scale = CELL // 256
    yy, xx = np.mgrid[0:CELL, 0:CELL]
    a = (xx + 0.5 - CELL / 2) / (6.4 * scale)
    b = (yy + 0.5 - CELL / 2) / (3.2 * scale)
    x, y = (a + b) / 2, (a - b) / 2
    across, along = (x, y) if road_dir == "ns" else (y, x)
    end = along_half + 0.16 * np.sin(across * 2.1 + 0.6) + 0.10 * np.sin(across * 4.7 + 2.0 * np.sign(along))
    out = cell.copy()
    out[(np.abs(across) > across_half) | (np.abs(along) > end), 3] = 0
    return out


# 傾斜の面の向き（道路の向き → (手前の面, 奥の面)）。画面では s が左下、e が右下、n が右上、w が左上を向く
_RAMP_FACES = {"ns": ("s", "n"), "ew": ("e", "w")}


def _paint_ramp(cell, road_dir, snow, datums, rail, top_half, look, snow_edge=None):
    """写した道路のセルに、踏板の縁（線路の中心から top_half。レールの頭の高さ）から路面へ下る傾斜を塗る（#1348。線路を横切る断面で台形）。
    形は画面の位置から直に求める: 上端は踏板と同じ基準面（datums["rail"]）と高さ、下端は路面（ROAD_CY）で、あいだは直線。
    色は、下地の道路の画素に面の向きごとの明るさを掛け、傾斜の色へ寄せる（路面のむら・路側線・雪の境がそのまま傾斜の上を通る）。
    look は辞書:
      foot（傾斜の下端の、線路の中心からの距離）・rgb（傾斜の色。画面の 0〜255）・mix（傾斜の色へ寄せる割合の (下端, 上端)）・
      gain（面の向き s・e・n・w → 明るさの倍率）・snow_gain（雪の絵の倍率。無ければ gain）・
      snow_mix（雪の絵で mix に掛ける割合。無ければ、snow_edge の (s0, s1) で路肩へ向けて 0 にする）・
      keep_lines（真なら、下地の白線を傾斜の色へ寄せない）・half（傾斜を付ける長さの半分。線路に沿う。無ければタイルの端まで）・
      grain（画素ごとの明るさのむら。割合）・snow_grain（雪の絵のむら。無ければ grain）"""
    scale = CELL // 256
    sub = 4  # 1 画素を sub × sub に分けて縁をなめらかにする
    n = CELL * sub
    yy, xx = np.mgrid[0:n, 0:n]
    a = ((xx + 0.5) / sub - CELL / 2) / (6.4 * scale)
    b = ((yy + 0.5) / sub - CELL / 2) / (3.2 * scale)
    x, y = (a + b) / 2, (a - b) / 2
    across, along = (-y, x) if road_dir == "ns" else (x, y)  # across は手前が正、along は線路に沿う
    per = 6.4 * scale  # 画面で 1px 下がる = 手前へ 1/per
    top_drop = (datums["rail"].drop - rail[2] * PX_PER_UNIT * math.sin(math.radians(60))) / per
    foot_drop = (ROAD_CY - GROUND_CY) / per
    foot, half = look["foot"], look.get("half")
    out = cell.astype(np.float32)
    base = out[..., :3].copy()
    level = base.max(axis=-1)
    opaque = cell[..., 3] > 0
    keep = np.zeros((CELL, CELL), np.float32)
    if look.get("keep_lines") and not snow:
        ref = float(np.median(level[opaque]))
        keep = np.clip((level - ref - 25) / 60, 0, 1)
    mean = lambda v: v.reshape(CELL, sub, CELL, sub).mean(axis=(1, 3))  # noqa: E731
    s_mid = mean(np.abs(along))
    mix0, mix1 = look["mix"]
    fade = 1.0
    if snow and "snow_mix" in look:
        fade = look["snow_mix"]
    elif snow and snow_edge is not None:
        fade = 1 - np.clip((s_mid - snow_edge[0]) / (snow_edge[1] - snow_edge[0]), 0, 1)
    gains = look.get("snow_gain", look["gain"]) if snow else look["gain"]
    grain = 1.0
    grain_k = look.get("snow_grain", look.get("grain", 0)) if snow else look.get("grain", 0)
    if grain_k:
        cells = np.random.default_rng(1348).random((CELL // scale, CELL // scale))
        grain = 1 + grain_k * (np.kron(cells, np.ones((scale, scale))) * 2 - 1)
    for sgn, face in zip((1, -1), _RAMP_FACES[road_dir]):
        hi, lo = sgn * top_half + top_drop, sgn * foot + foot_drop
        t = (across - lo) / (hi - lo)  # 下端 0、上端 1
        inside = (t >= 0) & (t <= 1.5) & (across * sgn > 0)  # 上端は踏板の下まで塗る（踏板が後で隠す）
        if half is not None:
            inside &= np.abs(along) <= half + 0.12 * np.sin(across * 5.0 + 0.7 * sgn)
        w = mean(inside.astype(np.float32))
        k = (mix0 + (mix1 - mix0) * np.clip(mean(t), 0, 1)) * fade * (1 - keep)
        rgb = base + (np.array(look["rgb"], np.float32) - base) * k[..., None]
        rgb = np.clip(rgb * (gains[face] * grain * np.ones((CELL, CELL)))[..., None], 0, 255)
        rgb = np.where(keep[..., None] > 0, rgb + (base - rgb) * keep[..., None], rgb)
        w = np.where(opaque, w, 0)[..., None]
        out[..., :3] = out[..., :3] * (1 - w) + rgb * w
    return (out + 0.5).astype(np.uint8)


def _blend_track_ends(back, road_dir, track_cell, s0, s1):
    """雪の奥の絵の、線路に沿うタイルの両端（線路に沿う位置 |s| が s0 から s1）を、線路の way の雪の絵へなじませる（#1348）。s1 から外は way の画素そのまま。
    踏切はレールの内側の溝を暗い線で、way はレールの側面を茶の線で描くので、手前のレールでは線がレールの頭の反対側に来て、
    隣の線路のタイルとの継ぎ目で 2px ほどの段に見えた。道床の雪の縁の線も踏切のタイルで途切れていた"""
    scale = CELL // 256
    yy, xx = np.mgrid[0:CELL, 0:CELL]
    a = (xx + 0.5 - CELL / 2) / (6.4 * scale)
    b = (yy + 0.5 - CELL / 2) / (3.2 * scale)
    along = np.abs(a + b if road_dir == "ns" else a - b) / 2
    t = np.clip((along - s0) / (s1 - s0), 0, 1)
    w = (t * t * (3 - 2 * t) * (track_cell[..., 3] > 0) * (back[..., 3] > 0))[..., None]
    out = back.copy()
    out[..., :3] = (back[..., :3] * (1 - w) + track_cell[..., :3] * w + 0.5).astype(np.uint8)
    return out


# ---- 歩道の踏切（#1373）。歩行者専用なので、車道の幅の踏板・停止線は無く、狭い踏板・点字ブロック・車止めの柵を置く
WALK_Z = 0.12  # 歩道の敷石の上面を GROUND_CY で描くときの高さ（敷石の高さ 0.25 から、歩道の絵の 1px の下げ〔ROAD_CY〕を引いた値）


def _walk_slip(m, height):
    """歩道の踏板を、線路に沿う向きにずらす量。m は基準面の動きの線路に沿う成分、height は踏板の上面の、歩道の面からの高さ。踏板は基準面の分だけ
    画面で下に描かれ、端の線が歩道の面の直線から外れて皿のようにくぼんで見えるので、直線の上へ戻す（帯は線路に平行なので、レールとの位置は変わらない）"""
    return -m + math.copysign(height * PX_PER_UNIT * math.sin(math.radians(60)) / (6.4 * CELL / 256), m)


def _walk_deck(track_path, snow, datums, rail, flange_w, look):
    """歩道の踏切の踏板（#1373）。歩道の幅いっぱいに置き、線路の前後は下の歩道の way の絵がそのまま見える。look は辞書:
      half（踏板の長さの半分。線路に沿う）・wide（平らな踏板の半幅）・foot（擦り付けの下端の、線路の中心からの距離 (奥, 手前)）・
      apron（擦り付けの外に続く舗装の先 (奥, 手前)）・gap（目地の幅）・dark（目地の色）・
      bands（範囲 inner・outer・ramp・apron の名前 → (1 枚の長さ, 色の組)）・
      tactile（点字ブロック: near・far（帯の (始まり, 終わり)。線路の中心から）・half（長さの半分）・pitch（粒の間隔の半分。128 で 2px = 0.3125）・
      rgb（(明るい色, 暗い色)））・kerb（(縁石の線の外の端, 色)。half からそこまでを縁石の色にし、歩道の縁石の線を線路の上でつなぐ）・
      snow（(人の通る帯の半幅, 帯の雪の割合, 外の雪の割合)）・snow_bands（範囲の名前（bands と tactile・dark）→ 雪の割合に掛ける数）・
      snow_mat（(雪の色, 発光の強さ)。歩道の雪の材質と同じ値）・snow_side（無くてよい。雪の絵のレール脇の線の材質の組。_rail_line）
    タイルの外の分は切らない（_walk_mask が画素で切る。形を切ると、基準面の動きの分だけ片端が短くなる）"""
    d = (track_path[1] - track_path[0]).normalized()
    d3, n3 = Vector((d.x, d.y, 0)), Vector((d.y, -d.x, 0))  # n3 は手前が正
    move, top = datum_move(datums["rail"]) or Vector((0, 0, 0)), rail[2]
    flange_w = FLANGE_W if flange_w is None else flange_w
    half, wide, gap, foot, apron = (look[k] for k in ("half", "wide", "gap", "foot", "apron"))
    edge, kerb_rgb = look["kerb"]
    snow_rgb, snow_emit = look["snow_mat"]
    on_deck = move + d3 * _walk_slip(move.dot(d3), top - WALK_Z) + Vector((0, 0, top))
    obs = []

    def at(s, u, lift):
        """踏板の表面の点。±wide まではレールの頭の高さ、foot で歩道の高さ、その外は歩道の高さで平ら"""
        sg = 1 if u > 0 else -1
        end = foot[sg > 0]
        if abs(u) <= wide:
            p = n3 * u + on_deck
        elif abs(u) >= end:
            p = n3 * u + Vector((0, 0, WALK_Z))
        else:
            p = (n3 * sg * wide + on_deck).lerp(n3 * sg * end + Vector((0, 0, WALK_Z)), (abs(u) - wide) / (end - wide))
        return p + d3 * s + Vector((0, 0, lift))

    def slab(s0, s1, u0, u1, lift, th, name, rgb, skew=0.0, emit=0.0):
        """skew は u が 1 増えるごとに s を動かす量（斜めの板）"""
        upper = [at(s + skew * u, u, lift) for s, u in ((s0, u0), (s0, u1), (s1, u1), (s1, u0))]
        faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        obs.append(mesh_object("crossing_walk", [p - Vector((0, 0, th)) for p in upper] + upper, faces,
                               make_material((f"crossing_walk_{name}", rgb, 0.9, 0.0, emit), "crossing_panel")))

    def piece(s0, s1, u0, u1, lift, th, name, rgb, key, skew=0.0, thin=1.0):
        """1 枚の板。雪の絵では、人の通る中央ほど雪が薄い。thin は雪の割合に掛ける数"""
        if not snow:
            slab(s0, s1, u0, u1, lift, th, name, rgb, skew)
            return
        w, least, most = look["snow"]
        n = 1 if skew else max(1, round((s1 - s0) / 0.2))
        for i in range(n):
            a, b = s0 + (s1 - s0) * i / n, s0 + (s1 - s0) * (i + 1) / n
            t = most + (least - most) * math.exp(-(((a + b + skew * (u0 + u1)) / 2) / w) ** 4) + 0.12 * (_hash01(key, i, 5) - 0.5)
            t = round(min(1.0, max(0.0, t * thin)) * 16) / 16
            slab(a, b, u0, u1, lift, th, f"{name}_snow{int(t * 16)}",
                 tuple((_srgb(x) * (1 - t) + _srgb(y) * t) ** 2.2 for x, y in zip(rgb, snow_rgb)), skew, snow_emit * t)

    inner = rail[0] - flange_w
    thin = look["snow_bands"]
    for i, (u0, u1) in enumerate(((-foot[0], -wide), (-wide, wide), (wide, foot[1]))):  # 目地に見える下地。端まで出すと、1px に満たない暗い線が点線になる
        piece(-half + 0.12, half - 0.12, u0, u1, -0.03, 0.05, "dark", look["dark"], 800 + i, thin=thin.get("dark", 1.0))
    spans = {"inner": [(-inner, inner)], "outer": [(-wide, -rail[1]), (rail[1], wide)],
             "ramp": [(-foot[0], -wide), (wide, foot[1])], "apron": [(-apron[0], -foot[0]), (foot[1], apron[1])]}
    row = 0
    for band, (length, tones) in look["bands"].items():
        n = max(1, round(2 * half / length))
        for u0, u1 in spans[band]:
            row += 1
            for i in range(n):  # 舗装（apron）は薄く。厚みがあると、歩道と接する端の側面が雪の絵で点線に見えた
                s0, s1 = -half + 2 * half * i / n, -half + 2 * half * (i + 1) / n
                tone = int(_hash01(row, i, 11) * len(tones))
                piece(s0 + (gap / 2 if i else 0), s1 - (gap / 2 if i < n - 1 else 0), u0, u1, 0.0, 0.004 if band == "apron" else 0.03, f"{band}{tone}", tones[tone], row * 10 + i, thin=thin.get(band, 1.0))
    for sg in (-1, 1):  # 縁石の線。レールと溝の所は空ける
        s0, s1 = sorted((sg * half, sg * edge))
        for u0, u1 in ((-apron[0], -foot[0]), (-foot[0], -wide), (-wide, -rail[1]), (-inner, inner), (rail[1], wide), (wide, foot[1]), (foot[1], apron[1])):
            slab(s0, s1, u0, u1, 0.0, 0.004, "kerb_snow" if snow else "kerb", snow_rgb if snow else kerb_rgb, emit=snow_emit if snow else 0.0)
    tac = look["tactile"]
    # 粒は画面で縦の列にする（skew。画面の横の位置が u によらない）。列の境が画素の境に載るので、縁のぼけで混ざらずに残る
    skew = 1.0 if d.x else -1.0
    n = round(2 * tac["half"] / tac["pitch"])
    for sg, (u0, u1) in ((-1, tac["far"]), (1, tac["near"])):
        a, b = sorted((sg * u0, sg * u1))
        first = round((-tac["half"] - skew * (a + b) / 2) / tac["pitch"])  # 帯の中央で道の中央に来る列から始める
        for i in range(first, first + n):
            piece(tac["pitch"] * i, tac["pitch"] * (i + 1), a, b, 0.006, 0.02, f"tactile{i % 2}", tac["rgb"][i % 2], 700 + i, skew, thin.get("tactile", 1.0))
    for sg in (-1, 1):
        for (u0, u1), spec, part in ((*_rail_line(sg, rail, inner, snow, look), "crossing_flange"),
                                     (sorted((sg * rail[0], sg * rail[1])), _M_RAIL_HEAD, "rail_head")):
            ob = _taper_strip(d, [(-edge, u0, u1), (edge, u0, u1)], top + 0.004, 0.01, make_material(spec, part), part)
            for v in ob.data.vertices:
                v.co += on_deck - Vector((0, 0, top))
            obs.append(ob)
    return obs


def _car_stops(a, f, look):
    """歩道の踏切の車止め（#1373。逆 U 字の柵）。a・f は _assembly と同じ向き。look は辞書: dist（線路の中心からの距離）・
    at（道の中心から a の向きへの位置の並び）・size（(幅, 高さ, 太さ)）・body・band（柵と反射の帯の色）"""
    a, f = Vector((*a, 0.0)), Vector((*f, 0.0))
    body, band = (make_material((f"crossing_stop_{k}", look[k], 0.55), "crossing_box") for k in ("body", "band"))
    w, h, th = look["size"]
    rot = math.atan2(a.y, a.x)
    obs = []
    for t in look["at"]:
        c = f * look["dist"] + a * t
        for sg in (-1, 1):
            q = c + a * sg * (w - th) / 2
            obs.append(mesh_object("crossing_car_stop", *box(q.x, q.y, WALK_Z + h / 2, th, th, h, rot=rot), body))
            obs.append(mesh_object("crossing_car_stop", *box(q.x, q.y, WALK_Z + h * 0.55, th + 0.02, th + 0.02, 0.17, rot=rot), band))
        obs.append(mesh_object("crossing_car_stop", *box(c.x, c.y, WALK_Z + h - th / 2, w, th, th, rot=rot), body))
        obs.append(mesh_object("crossing_car_stop", *box(c.x, c.y, WALK_Z + h * 0.40, w - th, th * 0.8, th * 0.8, rot=rot), body))
    return obs


def _walk_mask(deck_mask):
    """歩道の踏板の持ち分。道路の持ち分（deck_mask）を上へ SIDEWALK_RISE（sidewalk.py）行広げる。歩道の直線の絵の持ち分と同じ。縁石の上面は奥の辺で
    タイルの菱形より上へ出て、奥の隣の線路に重なるので、広げないと線路を横切る縁石が踏板の奥に残る（#1373）"""
    return spread_rows(deck_mask, up=SIDEWALK_RISE)


def _second_gate(a, f, closed, side, arm_len, arm=None):
    """歩道の踏切の、警報機の無い側の遮断機（#1373。箱と遮断かんだけ）。a・f は _assembly と同じ向き。side は道の中心から箱の中心まで、
    遮断かんは道の中央へ向けて倒れ、警報機の側の遮断かんと合わせて歩道の全幅をふさぐ。arm は閉じた遮断かんの見た目（_closed_arm）"""
    a, f = Vector((*a, 0.0)), Vector((*f, 0.0))
    g = f * POST_TRACK + a * side  # 警報機の柱は道の中心から −a の側にある
    w, d, h = GATE_BOX
    obs = [mesh_object("crossing_box", *box(g.x, g.y, h / 2, w, d, h, rot=math.atan2(a.y, a.x)), make_material(_M_BOX, "crossing_box"))]
    if closed and arm is not None:
        return obs + _closed_arm(g + Vector((0, 0, h)), -a, arm_len, arm)
    stripes = (make_material(_M_YELLOW, "crossing_yellow"), make_material(_M_BLACK, "crossing_black"))
    return obs + _boxes_along(g + Vector((0, 0, h - ARM_W / 2)), -a if closed else (0, 0, 1), arm_len, ARM_W, 0, stripes, "crossing_arm", ARM_STRIPE)


def _move_posts(assemblies, side):
    """_ASSEMBLIES の柱を、道路の中心から side の距離へ寄せる（線路からの距離は変えない）"""
    return [((pos[0] if a[0] == 0 else -a[0] * side, pos[1] if a[1] == 0 else -a[1] * side), a, f, front) for pos, a, f, front in assemblies]


def _boxes_along(p0, d, length, w, n_from, mats, name, seg):
    """p0 から向き d へ長さ length の角材を、seg ごとに mats を交互に使う箱に分けて作る（黄黒の縞）"""
    d = Vector(d).normalized()
    n = max(1, round(length / seg))
    step = length / n
    rot = math.atan2(d.y, d.x) if abs(d.z) < 0.5 else 0.0
    obs = []
    for i in range(n):
        c = Vector(p0) + d * step * (i + 0.5)
        sx, sy, sz = (step, w, w) if abs(d.z) < 0.5 else (w, w, step)
        obs.append(mesh_object(name, *box(c.x, c.y, c.z, sx, sy, sz, rot=rot), mats[(i + n_from) % 2]))
    return obs


def _closed_arm(top, d, length, look):
    """閉じた遮断かん（#1424）。top は遮断機の箱の上面の中心、d は倒れる向き。先端から黄・黒の順に縞を割り、余りは箱の側に置く。
    look は辞書: w（太さ）・yellow と black（縞の長さ）・mats（黄と黒の材質。無ければ遮断機の柱と同じ）"""
    d = Vector(d).normalized()
    w = look["w"]
    rot = math.atan2(d.y, d.x)
    mats = look.get("mats", (_M_YELLOW, _M_BLACK))
    obs, end, i = [], length, 0
    while end > 1e-6:
        start = max(0.0, end - look[("yellow", "black")[i % 2]])
        c = Vector(top) + d * (start + end) / 2 - Vector((0, 0, w / 2))
        obs.append(mesh_object("crossing_arm", *box(c.x, c.y, c.z, end - start, w, w, rot=rot), make_material(mats[i % 2], mats[i % 2][0])))
        end, i = start, i + 1
    return obs


def _assembly(pos, a, f, closed, lamp=None, arm_len=None, grade=1, sign=None, arm=None):
    """遮断機と警報機 1 基。pos は柱の位置、a は道路の側（遮断かんの向き）、f は向かってくる車の側（標識・灯の面の向き）。
    lamp は赤い灯の (大きさ, 柱の中心からの横の距離, 背板の (横, 縦, 厚み), 背板の材質)。None なら LAMP_SIZE・LAMP_GAP・LAMP_PLATE・_M_PLATE。
    arm_len は遮断かんの長さ（None なら ARM_LEN）。
    grade は踏切の種別（#1348）: 1 は遮断機・警報機あり、3 は遮断機の箱と遮断かんが無い、4 は標識の柱だけ（灯と背板も無い）。
    sign は X 字の標識の (板の長さ, 板の幅, 黒い縞の始まり, 終わり, 傾き)。縞は板の中央からの距離、傾きは水平から度。None なら SIGN_L・SIGN_W の黄色の板
    arm は閉じた遮断かんの見た目（_closed_arm）。None なら ARM_W・ARM_STRIPE。開いた遮断かんには効かない"""
    if grade not in (1, 3, 4):
        raise SystemExit(f"[crossing] grade は 1・3・4 のどれか: {grade}")
    arm_len = ARM_LEN if arm_len is None else arm_len
    lamp_size, lamp_gap, lamp_plate, m_plate = lamp if lamp is not None else (LAMP_SIZE, LAMP_GAP, LAMP_PLATE, _M_PLATE)
    yellow, black = make_material(_M_YELLOW, "crossing_yellow"), make_material(_M_BLACK, "crossing_black")
    stripes = (yellow, black)
    p, a, f = Vector((*pos, 0.0)), Vector((*a, 0.0)), Vector((*f, 0.0))
    obs = _boxes_along(p, (0, 0, 1), POST_H, POST_W, 0, stripes, "crossing_post", POST_STRIPE)
    # X 字の標識: 道路の側の向き a と縦の面（f に直角）に、2 枚の板を ±SIGN_ANGLE 傾けて交差させる
    face = math.atan2(a.y, a.x)
    for sgn in (-1, 1):
        t = math.radians(SIGN_ANGLE if sign is None else sign[4]) * sgn
        if sign is None:
            v, fc = box(0, 0, 0, SIGN_L, SIGN_T, SIGN_W)
            bars = [([Vector((x.x * math.cos(t), x.y, x.x * math.sin(t) + x.z * math.cos(t))) for x in v], fc, yellow)]
        else:  # 中央と両端が黄色で、腕の途中 (b0〜b1) が黒。柱より厚くして、交わりを柱の縞で隠さない
            length, width, b0, b1 = sign[:4]
            bars = []
            for x0, x1, m in ((-length / 2, -b1, yellow), (-b1, -b0, black), (-b0, b0, yellow), (b0, b1, black), (b1, length / 2, yellow)):
                v, fc = box((x0 + x1) / 2, 0, 0, x1 - x0, POST_W + SIGN_T, width)
                bars.append(([Vector((x.x * math.cos(t) - x.z * math.sin(t), x.y, x.x * math.sin(t) + x.z * math.cos(t))) for x in v], fc, m))
        for rx, fc, m in bars:
            verts = [Vector((q.x * math.cos(face) - q.y * math.sin(face), q.x * math.sin(face) + q.y * math.cos(face), q.z))
                     + p + Vector((0, 0, SIGN_Z)) for q in rx]
            obs.append(mesh_object("crossing_sign", verts, fc, m))
    if grade == 4:
        return obs
    # 赤い灯: 黒い背板と、その両面（向かってくる側と反対の側）に 2 灯
    plate = make_material(m_plate, "crossing_plate")
    c = p + Vector((0, 0, LAMP_Z))
    obs.append(mesh_object("crossing_plate", *box(c.x, c.y, c.z, lamp_plate[0], lamp_plate[2], lamp_plate[1], rot=face), plate))
    lamp_m = make_material(_M_LAMP_ON if closed else _M_LAMP_OFF, "crossing_lamp")
    for side in (-1, 1):
        for face_sgn in (-1, 1):
            q = c + a * side * lamp_gap + f * face_sgn * (lamp_plate[2] / 2 + 0.03)
            obs.append(mesh_object("crossing_lamp", *box(q.x, q.y, q.z, lamp_size, lamp_size, lamp_size, rot=face), lamp_m))
    if grade == 3:
        return obs
    # 遮断機の箱と遮断かん（閉じると道路の側へ水平、開くと真上）
    g = p + a * GATE_IN
    bx = make_material(_M_BOX, "crossing_box")
    obs.append(mesh_object("crossing_box", *box(g.x, g.y, GATE_BOX[2] / 2, GATE_BOX[0], GATE_BOX[1], GATE_BOX[2], rot=face), bx))
    pivot = g + Vector((0, 0, GATE_BOX[2] - ARM_W / 2))
    if closed and arm is not None:
        obs += _closed_arm(g + Vector((0, 0, GATE_BOX[2])), a, arm_len, arm)
    elif closed:
        obs += _boxes_along(pivot, a, arm_len, ARM_W, 0, stripes, "crossing_arm", ARM_STRIPE)
    else:
        obs += _boxes_along(pivot, (0, 0, 1), arm_len, ARM_W, 0, stripes, "crossing_arm", ARM_STRIPE)
    return obs


def _layer(cname, obs_on, all_obs, mask=None, alpha=0):
    """all_obs のうち obs_on だけを描いた層（RGBA）。mask（無くてよい）の外と、不透明度が alpha 未満の画素は透明にする"""
    for ob in all_obs:
        ob.hide_render = ob not in obs_on
    img = load_rgba8(render_cell(cname)).copy()
    if alpha:
        cut_alpha(img, alpha, mask)
    else:  # 半透明は残して、mask の外だけ透明にする
        keep = img[..., 3] > 0
        if mask is not None:
            keep &= mask
        img[..., 3] = np.where(keep, img[..., 3], 0)
    return img


def _glow_pixels(img, mask):
    """点灯した灯の画素（真偽の配列）。img は層の絵、mask は render_cell の特殊色のマスク（灯だけが light_red）。
    縁の背板と混ざった暗い画素は入れない（赤くて明るい画素だけ。#1385 で見本の形を選んだ条件）"""
    lamp = (mask[..., 3] > 0) & (np.abs(mask[..., 0].astype(np.int32) - _code(SPECIAL_NAMES.index("light_red"))) <= 2)
    r, g, b = (img[..., k].astype(np.int32) for k in range(3))
    return lamp & (img[..., 3] > 0) & (r >= 190) & (r - g >= 75) & (g - b <= 50)


def _layer_glow(cname, img):
    """_layer が描いた層の、点灯した灯の画素。灯の無い層（マスクが無い）は全部 False"""
    path = os.path.join(_s.WORK, cname + "_mask.png")
    return _glow_pixels(img, load_rgba8(path)) if os.path.exists(path) else np.zeros(img.shape[:2], bool)


def _write_glow(path, sel):
    """make_sheet が読む特殊色のマスク（path の横の _mask.png）を、sel の画素を light_red にして書く。sel が空なら前のマスクを消す"""
    mask_path = path[:-4] + "_mask.png"
    if not sel.any():
        if os.path.exists(mask_path):
            os.remove(mask_path)
        return
    mask = np.zeros((*sel.shape, 4), np.uint8)
    mask[sel] = (_code(SPECIAL_NAMES.index("light_red")), 0, 0, 255)
    save_rgba(mask_path, mask)


def _over_clear(dst, src):
    """_over と同じで、下地が透明な画素は上の色のまま写す（縁の画素に、下地の隠れた色を混ぜない）。下地の無い歩道の踏切に使う（#1373）"""
    out = _over(dst, src)
    clear = dst[..., 3] == 0
    out[clear] = src[clear]
    return out


def _over(dst, src):
    """dst の上に src を重ねる（どちらも RGBA の uint8）"""
    a = src[..., 3:4].astype(np.float32) / 255
    out = dst.astype(np.float32)
    out[..., :3] = src[..., :3] * a + out[..., :3] * (1 - a)
    out[..., 3:4] = np.maximum(out[..., 3:4], src[..., 3:4])
    return (out + 0.5).astype(np.uint8)


# 踏切のシートの横に書く、写した道路のセルの控え（#130）。行ごとに「道路のシート 行 列 sha256」。
# sha256 は、セルの画素を上の行から RGB の 3 バイトずつ並べたもの。道路のシートを描き直して踏切を描き直し忘れると、
# アドオンの検査（AMI では check_crossing.py）が、今の道路のシートと合わないことで見つける
ROAD_STAMP_SUFFIX = ".road_cells.txt"


def _road_cell(road_png, row, col, stamp=None):
    """道路の way のシート（src/ の完成した RGB のシート）の 1 セルを RGBA で。透過色（#E7FFFF）を透明にする。
    stamp（list）を渡すと、写したセルの控えの行を足す"""
    sheet = load_rgba8(road_png)
    cell = sheet[row * CELL:(row + 1) * CELL, col * CELL:(col + 1) * CELL].copy()
    if stamp is not None:
        digest = hashlib.sha256(np.ascontiguousarray(cell[..., :3]).tobytes()).hexdigest()
        stamp.append(f"{os.path.basename(road_png)} {row} {col} {digest}")
    clear = np.all(cell[..., :3] == np.array(TRANSPARENT, np.uint8), axis=-1)
    cell[..., 3] = np.where(clear, 0, 255)
    return cell


RAIL_SNOW_MAX = 206  # 雪の線路のセルで、レールとみなす緑の上限（道床の上面は 212 前後。rail_crossing_sheet）
BED_OWN_MIN = 0.25   # 2 本の道床の境の画素を下の線路の物にする割合（狭軌の肩の線を下の線路の道床に残さない）


def _bed_owner(cname, path, over_path, bed, over_bed, move):
    """2 本の道床を高さどおりに重ねたとき、下の way（線路）の道床が見える画素のうち、上に描く way の道床の絵が覆っている所（真偽の配列）。
    上面どうしが重なる所は、上に描く way の物にする。覆われていない所は way の絵がそのまま見えるので入れない（木まくらぎの線路も
    同じ踏切を使うので、広く写すと雪から出たまくらぎが交差の升だけ消える）。形だけを赤と緑で描いて、色で読む"""
    clear_models()
    under = mesh_object("bed_under", *bed(path, 1.0), make_material(("crossing_bed_under", (1.0, 0.0, 0.0), 1.0), "bed_under"))
    over = mesh_object("bed_over", *over_bed(over_path, 1.0), make_material(("crossing_bed_over", (0.0, 1.0, 0.0), 1.0), "bed_over"))
    for ob, m, dz in ((under, move[0], 0.0), (over, move[1], 0.002)):
        for v in ob.data.vertices:
            v.co += (m or Vector((0, 0, 0))) + Vector((0, 0, dz))
        clip_to_tile(ob)
    img = _layer(cname, [under, over], [under, over]).astype(np.int32)
    covered = _layer(cname + "_over", [over], [under, over])[..., 3] > 0
    return covered & (img[..., 0] >= BED_OWN_MIN * (img[..., 0] + img[..., 1]))


def _snow_rail_crossing(track_png, cell_pos, owner, rail_mask, stamp):
    """雪の平面交差の 1 セル。前後の線路の雪のセルから、道床の見える所（owner）とレール（rail_mask の近くの暗い画素）だけを写す（#1414）"""
    cell = _road_cell(track_png, *cell_pos, stamp)
    near = rail_mask.copy()
    near[1:] |= rail_mask[:-1]
    near[:-1] |= rail_mask[1:]
    keep = owner | (near & (cell[..., 1] <= RAIL_SNOW_MAX))
    cell[..., 3] = np.where(keep, cell[..., 3], 0)
    return cell


def rail_crossing_sheet(sheet, datums, rail, reach, side_rgb, snow=None):
    """線路 × 線路の平面交差のシート（#663。狭軌が線路を横切る）。本体は 2 本の way の絵の上に踏切の絵を重ねるので、上に描かれる way の道床に
    隠れる下の way のレール（側面と頭頂面）だけを描き直す。レールを切る溝は描かない。道床とまくらぎは 2 本の way の絵のまま。
    rail は下の way のレール (内側, 外側, 上面)、reach は描き直す長さ（タイルの中心から。上の way の道床の半幅より少し長く）、side_rgb は側面の色。
    シートは 2 列（snow を渡さなければ 1 行、渡せば雪の行を足す）で、列 0 が上の way が南北（下の way は東西）、列 1 が上の way が東西。dat の waytype[0] は番号の小さい下の way（線路）なので、
    列 0 を [ew]、列 1 を [ns] が指す（tools/blender/sheet_rows.py の NARROW_RAIL_CROSSING_COLS）。行 0 は夏の絵。
    snow を渡さなければ雪の絵も行 0 を指す（1 行だけ）。snow は雪の絵の辞書（#1414）: over_bed（上の way の道床の形）・
    tracks（下の線路ごとの (way のシートのファイル名, 道床の形, 道床の基準面の名前)。雪の絵は行 1 から、この並びで 1 行ずつ）。
    道床の形は (経路, 横幅の倍率) → (頂点, 面)。レールと道床を線路の雪の直線のセルから写すので、線路のシートの後に描く。
    写したセルは踏切と同じ控え（ROAD_STAMP_SUFFIX）に書く"""
    set_anchor(GROUND_CY)  # 線路の way と同じ（dat のオフセット -64,-32）
    side = make_material(("rail_side", side_rgb, 0.6), "rail_side")
    head = make_material(_M_RAIL_HEAD, "rail_head")
    move = datum_move(datums["rail"])
    cells, stamp = {}, []
    for over_dir, under_dir, under_axis in (("ns", "ew", ("w", "e")), ("ew", "ns", ("s", "n"))):
        if _core.ONLY and over_dir not in _core.ONLY:
            continue
        col = NARROW_RAIL_CROSSING_COLS[under_dir]
        unit = Vector(_TILE_EDGE[under_axis[1]]).normalized()
        path = straight(-unit * reach, unit * reach, 0)
        clear_models()
        obs = []
        for s in (-1, 1):
            u0, u1 = sorted((s * rail[0], s * rail[1]))
            obs.append(_strip(path, u0, u1, rail[2] + 0.002, rail[2] - RAIL_Z0, side, "rail_side"))
            obs.append(_strip(path, u0 + 0.01, u1 - 0.01, rail[2] + 0.004, 0.004, head, "rail_head"))
        for ob in obs:
            if move is not None:
                for v in ob.data.vertices:
                    v.co += move
            clip_to_tile(ob)
        img = _layer(f"{sheet}_{over_dir}", obs, obs, alpha=100)
        path_png = os.path.join(_s.WORK, f"{sheet}_{over_dir}_full.png")
        save_rgba(path_png, img)
        cells[(0, col)] = path_png
        if not snow:
            continue
        over_unit = Vector(_TILE_EDGE[{"e": "n", "n": "e"}[under_axis[1]]]).normalized()
        half = TILE / 2
        for i, (track_png, bed, datum) in enumerate(snow["tracks"]):
            owner = _bed_owner(f"{sheet}_{over_dir}_bed{i}", straight(-unit * half, unit * half), straight(-over_unit * half, over_unit * half),
                               bed, snow["over_bed"], (datum_move(datums[datum]), datum_move(datums["bed"])))
            src_col = {"ns": 2, "ew": 3}[under_dir]
            cell = _snow_rail_crossing(os.path.join(_core.SRC, track_png), (WAY_SNOW_ROWS, src_col), owner, img[..., 3] > 0, stamp)
            path_png = os.path.join(_s.WORK, f"{sheet}_{over_dir}_snow{i}_full.png")
            save_rgba(path_png, cell)
            cells[(1 + i, col)] = path_png
    make_sheet(cells, 1 + (len(snow["tracks"]) if snow else 0), 2, os.path.join(_s.SRC, sheet + ".png"))
    if stamp:
        with open(os.path.join(_s.SRC, sheet + ROAD_STAMP_SUFFIX), "w", encoding="utf8", newline="\n") as f:
            f.write("\n".join(stamp) + "\n")


def crossing_sheet(sheet, road_sheet, datums, rail=(RAIL_IN, RAIL_OUT, RAIL_Z1), road_cells=None, road_snow_rows=WAY_SNOW_ROWS,
                   flange_w=None, lamp=None, snow_clear=None, snow_edge=None, panel=None, post_side=None, arm_len=None, lines=True, boards=None, approach=None,
                   ramp=None, grade=1, sign=None, snow_track=None, walk=None, stops=None, gate2=None, lamp_glow=False, arm=None):
    """踏切のシート。road_sheet は道路の way のシートのファイル名（src/ の中。先に描いておく）で、その直線のセル（road_cells。
    既定は道路の向き → (行, 列) が ns: (0, 2)・ew: (0, 3)。雪は road_snow_rows 行下）を奥の絵の下地に写す。
    datums は線路の way の基準面（レールと踏板を datums["rail"] で動かし、隣の線路のタイルのレールとつなぐ）。
    rail はレールの頭の横の範囲と上面の高さ (内側, 外側, 上面)。踏板の上面もこの高さにする。線路の way のレールの値を渡す
    （既定は sheetlib の track_parts の値。アドオンがレールの寸法を変えたら、その値を渡さないと踏板とレールがずれる）。
    flange_w（溝の幅）・lamp（赤い灯の大きさと背板。_assembly）・snow_clear（雪の絵の車道を除雪した形。_deck）は、
    None なら今までの絵（モジュールの定数。寸法の設定 crossing.flange_w も効く）。AMI は精細化のラウンド 1（#915）の値を渡す。
    snow_edge（snow_clear と一緒に渡す。除雪の端をぼかす形と、溝を路肩で細くする範囲。_deck）・panel（踏板の色・目地・縁。_deck の panel_look）も、None なら今までの絵。
    細い道の踏切（#1331）の引数。どれも既定なら今までの絵: post_side（柱の、道路の中心からの距離。None なら POST_SIDE）・arm_len（遮断かんの長さ）・
    lines（False なら停止線を引かず、中央線も消さない。白線の無い道）・boards（木の踏板の辞書。渡すと _deck の代わりに _board_deck で描く。
    snow_clear・snow_edge・panel は使わない）・approach（(道の中心から, 線路の中心から) の範囲だけ道路のセルを残す。_keep_near_track）
    #1348 の引数。これも既定なら今までの絵: ramp（踏板の縁から路面へ下る傾斜の辞書。_paint_ramp。踏板の側面は、panel では flat を渡して消す）・
    grade（踏切の種別 1・3・4）・sign（X 字の標識の大きさと縞。どちらも _assembly）・
    snow_track（(線路の way のシートのファイル名, s0, s1)。雪の絵のタイルの両端を、その way の雪の直線のセルへなじませる。_blend_track_ends）
    #1373（歩道の踏切）の引数。既定なら今までの絵: walk（歩道の踏板の辞書。_walk_deck。渡すと道路のセルを写さず、踏板の外は透明にする。road_sheet は None。
    lines・boards・approach・ramp・snow_track は使わない）・stops（車止めの辞書。_car_stops。柱ごとに、その柱と同じ奥・手前の絵に入る）・
    gate2（警報機の無い側の遮断機の (道の中心からの距離, 遮断かんの長さ)。_second_gate）。何も写さないので、控え（ROAD_STAMP_SUFFIX）も書かない。
    lamp_glow（#1385。True なら閉じた絵の点灯した灯の画素を特殊色 light_red にして、夜も光らせる。_glow_pixels。既定は今までの絵）
    arm（#1424。閉じた遮断かんの太さ・縞・色の辞書。_closed_arm。開いた絵は変わらない。既定は今までの絵）"""
    if len(rail) != 3:
        raise SystemExit(f"[crossing] rail は (内側, 外側, 上面) の 3 つ（#129）: {rail}")
    road_cells = road_cells or {"ns": (0, 2), "ew": (0, 3)}
    road_png = None if walk is not None else os.path.join(_core.SRC, road_sheet)  # 書き出し先（_s.SRC）は SHEET_ONLY・LAYOUT で替わるが、道路は src/ から読む
    if road_png is not None and not os.path.exists(road_png):
        raise SystemExit(f"[crossing] 道路のシートが無い（先に描く）: {road_png}")
    set_anchor(GROUND_CY)  # 線路の way と同じ（dat のオフセット -64,-32）。道路のセルは同じオフセットなので画素をそのまま写す
    deck_mask = _ground_mask(None, cy=ROAD_CY)  # 踏板は道路の路面と同じ持ち分
    if walk is not None:
        deck_mask = _walk_mask(deck_mask)
    cells = {}
    stamp = []
    for snow in (False, True):
        for road_dir, (ends, assemblies) in _ASSEMBLIES.items():
            if _core.ONLY and road_dir not in _core.ONLY:
                continue
            if post_side is not None:
                assemblies = _move_posts(assemblies, post_side)
            track_path = straight(Vector(_TILE_EDGE[ends[0]]), Vector(_TILE_EDGE[ends[1]]), PATH_EXT)
            r, c = road_cells[road_dir]
            if walk is not None:
                base, over = np.zeros((CELL, CELL, 4), np.uint8), _over_clear
            else:
                base, over = _road_cell(road_png, r + (road_snow_rows if snow else 0), c, stamp), _over
            if lines and walk is None:
                base = _erase_center(base, road_dir, STOP_D)
            if approach is not None:
                base = _keep_near_track(base, road_dir, *approach)
            if ramp is not None:
                base = _paint_ramp(base, road_dir, snow, datums, rail, PANEL_HALF if boards is None else boards["wide"], ramp, snow_edge)
            for closed in (False, True):
                clear_models()
                # 足した引数は位置で渡す（_deck を差し替えて (track_path, *args) で受ける使い手がある。pak256 の ami_way_blender.py の trim_deck）
                if walk is not None:
                    deck = _walk_deck(track_path, snow, datums, rail, flange_w, walk)
                elif boards is not None:
                    deck = _board_deck(track_path, snow, datums, rail, flange_w, boards)
                else:
                    deck = _deck(track_path, snow, datums, rail, flange_w, snow_clear, snow_edge, *(() if panel is None else (panel,)))
                # 足した引数は、既定なら渡さない（_assembly を差し替えて (pos, a, f, closed, lamp) で受ける使い手がある。pak256 の ami_way_crossing.py）
                extra = () if grade == 1 and sign is None and arm_len is None else (arm_len,) if grade == 1 and sign is None else (arm_len, grade, sign)
                if arm is not None:
                    extra = (arm_len, grade, sign, arm)
                parts = [(_assembly(pos, a, f, closed, lamp, *extra), front) for pos, a, f, front in assemblies]
                if gate2 is not None:
                    parts = [(obs + _second_gate(a, f, closed, *gate2, **({} if arm is None else {"arm": arm})), front) for (obs, front), (_, a, f, _) in zip(parts, assemblies)]
                if stops is not None:
                    for obs, _ in parts:  # 警報機の影を車止めに落とさない（1 つだけ暗く沈んで、別の物に見えた）
                        for ob in obs:
                            ob.visible_shadow = False
                    parts = [(obs + _car_stops(a, f, stops), front) for (obs, front), (_, a, f, _) in zip(parts, assemblies)]
                if lamp_glow and closed:  # 閉じた絵の灯だけ。開いた絵の消えた灯は変えない
                    for obs, _ in parts:
                        for ob in obs:
                            if ob.name.startswith("crossing_lamp"):
                                ob.data.materials[0] = make_material(_M_LAMP_GLOW, "crossing_lamp")
                all_obs = deck + [ob for obs, _ in parts for ob in obs]
                tag = f"{sheet}_{'snow_' if snow else ''}{road_dir}_{'closed' if closed else 'open'}"
                # 停止線は写した道路のセルと同じ位置（ROAD_CY。道路は地面より 1px 下）で描く。後の層に写らないように隠す
                back = base
                if lines and walk is None:
                    stop = _stop_lines(assemblies)
                    set_anchor(ROAD_CY)
                    back = _over(base, _layer(tag + "_stop", stop, all_obs + stop, deck_mask))
                    set_anchor(GROUND_CY)
                    for ob in stop:
                        ob.hide_render = True
                back = over(back, _layer(tag + "_deck", deck, all_obs, deck_mask))
                if snow and snow_track is not None:
                    way_png, s0, s1 = snow_track
                    way_col = {"ns": 3, "ew": 2}[road_dir]  # 線路は道路と直角（直線のセルは ns が列 2、ew が列 3）
                    way_cell = _road_cell(os.path.join(_core.SRC, way_png), WAY_SNOW_ROWS, way_col, stamp if not closed else None)  # 開閉で同じセル
                    back = _blend_track_ends(back, road_dir, way_cell, s0, s1)
                gates = _layer(tag + "_back", [ob for obs, fr in parts if not fr for ob in obs], all_obs, alpha=GATE_ALPHA)
                back = over(back, gates)
                front = _layer(tag + "_front", [ob for obs, fr in parts if fr for ob in obs], all_obs, alpha=GATE_ALPHA)
                glow = {"back": _layer_glow(tag + "_back", gates), "front": _layer_glow(tag + "_front", front)} if lamp_glow else {}
                col = CROSSING_COLS[(road_dir, closed)]
                row = CROSSING_SNOW_ROW if snow else 0
                for dr, img, kind in ((0, back, "back"), (1, front, "front")):
                    path = os.path.join(_s.WORK, f"{tag}_{kind}_full.png")
                    save_rgba(path, img)
                    if kind in glow:
                        _write_glow(path, glow[kind])
                    cells[(row + dr, col)] = path
    make_sheet(cells, 2 * CROSSING_SNOW_ROW, 4, os.path.join(_s.SRC, sheet + ".png"))
    if walk is None:
        with open(os.path.join(_s.SRC, sheet + ROAD_STAMP_SUFFIX), "w", encoding="utf8", newline="\n") as f:
            f.write("".join(line + "\n" for line in stamp))
