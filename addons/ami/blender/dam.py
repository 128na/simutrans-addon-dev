"""コンクリートのダムの堤体（#2296）。4 段の崖の手前の升に並べる 1×1 の名所の建物（catalog.DAM_BUILDINGS）。

形は南向き（堤体は崖の手前で -y を向き、崖は +y 側）で作り、layout ごとに z 軸で回す（0 = 南、1 = 東、2 = 北、3 = 西を向く）。
端の版は、南向きの形で西の端（x = -5。堤体を正面から見て左）が left、東の端が right。回しても左右は変わらない。

部品は分けてある: face_material（面の材質）・face（傾いた面）・crest（天端の縁と持ち送り）・end_parts（端の側壁と崖の壁を覆う取り付け部）。
放流の升・鉄管の升（#2297）も face と crest を使う。模様は升の 1 辺を周期にするので、並べた升でつながる。
"""
import math

import bpy
import numpy as np
import sheetlib as R
import weathered_concrete as W
from sheetlib import core as C
from sheetlib.cells import render_cell

SCALE, CELL, H, HALF = R.SCALE, R.CELL, C.H, C.TILE / 2
CY = 128 * SCALE                 # タイルの菱形の中心を映す行（dat のオフセット -64,-32）
LAYOUTS = 4
TOP_Z = 4 * H                    # 天端の高さ（4 段の崖）
CREST = 0.75                     # 天端の縁の奥行き
FOOT_Y = HALF - 0.55 * C.TILE    # 裾の位置（升の下 55% まで張り出す）
PAD = 0.08                       # 隣の升とつながる端を延ばす量
END_W = 0.9                      # 端の側壁の厚み
END_RISE = 0.7                   # 端の側壁の裾を面より手前へ出す量
ABUT_T = 0.12                    # 取り付け部の壁（崖に貼るコンクリート）の厚み
COPE_H = 0.55                    # 天端の縁の厚み
COPE_OUT = 0.28                  # 天端の縁の面からの張り出し
CORBELS = (-3.75, -1.25, 1.25, 3.75)   # 持ち送り（天端の縁を受ける小さい出っ張り）の x。升の辺をまたがない
SHADE_EMIT = 0.16                # 日陰の向き（東・北）の底上げ（発光は色の何倍か）

# 面の色と模様（2 案を比べて B。#2296）。dv は明るさの差（ゲームの色の段は 8 きざみ）
BASE = (158, 154, 142)           # 面の地の色（sRGB）
LIFT_DV, TONE_DV = -24, 9        # 打ち継ぎの線の濃さ、打ち継ぎ層ごとの濃淡の幅
STREAK_DV, WET_DV = -26, -28     # 天端から垂れる水の跡と、裾の濡れた帯の濃さ
JOINT_DV, WHITE_DV = -22, 22     # 升の辺の縦の目地と、白い染み（エフロ）の濃さ
COPE_RGB = (0.50, 0.49, 0.45)    # 天端の縁（線形の反射率）
SNOW_RGB = (0.78, 0.81, 0.87)


def _picture(side, snow):
    """面の模様（線形の色。横は升の x、縦は高さ 0〜TOP_Z）。side は端の側壁と取り付け部（打ち継ぎの線と水の跡を弱くする）"""
    g = W._grid()
    z = (g.y + 5) / 10 * TOP_Z
    rng = np.random.default_rng(2296)
    weak = 0.5 if side else 1.0
    dv = 4.0 * g.noise(21, 2.4, 2.4) + 3.0 * g.noise(22, 0.45, 0.45)
    lift = TOP_Z / 6
    band = np.clip((z / lift).astype(int), 0, 5)
    dv += TONE_DV * weak * rng.uniform(-1, 1, 6)[band]
    m = np.mod(z, lift)
    dv += weak * (LIFT_DV * (m < 0.14) + 7 * ((m >= 0.14) & (m < 0.30)))
    dv += JOINT_DV * (np.abs(np.abs(g.x) - HALF) < 0.09)
    # 天端から垂れる水の跡。長さと濃さは x ごとに違う
    length = 3.2 + 2.6 * np.tanh(g.noise(23, 1.3, 40.0))
    depth = TOP_Z - z
    run = (1 - W.ramp(depth, length * 0.3, length)) * W.ramp(g.noise(24, 0.55, 9.0), 0.8, 2.2)
    dv += STREAK_DV * weak * run * np.clip(0.8 + 0.35 * g.noise(27, 2.0, 40.0), 0.3, 1.2)
    # 裾の濡れた帯（上の端はゆるく上下させてぼかす）
    wet = 1 - W.ramp(z + 0.12 * g.noise(25, 3.4, 30.0), 0.40, 1.50)
    dv += (WET_DV * 0.5 if snow else WET_DV) * wet
    white = W.ramp(g.noise(26, 0.5, 2.6), 1.2, 2.0) * (m < 0.9) * (m > 0.2) * (band > 1)
    dv += WHITE_DV * weak * white
    rgb = W._lin(BASE) * W._k(dv)[..., None]
    if not snow:
        rgb = rgb * (1 - wet[..., None] * (1 - np.array((0.96, 1.0, 0.94))))
    return np.clip(rgb, 0, 1)


def _image(name, side, snow):
    im = bpy.data.images.get(name)
    if im is None:
        pic = _picture(side, snow)
        n = pic.shape[0]
        im = bpy.data.images.new(name, n, n, float_buffer=True, is_data=True)
        im.pixels.foreach_set(np.dstack([pic, np.ones((n, n))]).astype(np.float32).ravel())
        im.pack()
    return im


def face_material(axis, shade, snow, side=False):
    """面の材質。axis は模様の横を Object の X・Y のどちらに沿わせるか（側壁の面は Y・side）。shade は日陰の向きの底上げ"""
    tag = f"{'_side' if side else ''}{'_snow' if snow else ''}"
    name = f"ami_dam_face_{axis}{tag}{'_sh' if shade else ''}"
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    bsdf = N["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.9
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(N.new("ShaderNodeTexCoord").outputs["Object"], sep.inputs["Vector"])
    uv, tex = N.new("ShaderNodeCombineXYZ"), N.new("ShaderNodeTexImage")
    for out, value, scale, add in (("X", sep.outputs[axis], 1 / 10, 0.5), ("Y", sep.outputs["Z"], 1 / TOP_Z, 0.0)):
        mul, plus = N.new("ShaderNodeMath"), N.new("ShaderNodeMath")
        mul.operation, plus.operation = "MULTIPLY", "ADD"
        L.new(value, mul.inputs[0])
        mul.inputs[1].default_value = scale
        L.new(mul.outputs[0], plus.inputs[0])
        plus.inputs[1].default_value = add
        L.new(plus.outputs[0], uv.inputs[out])
    tex.image = _image(f"ami_dam_pic{tag}", side, snow)
    L.new(uv.outputs[0], tex.inputs["Vector"])
    L.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if shade:
        L.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = SHADE_EMIT
    return m


def face_profile(rise=0.0):
    """断面（y, z）。崖の側の下から、天端の奥・天端の手前・裾の順（反時計回り）"""
    return [(HALF, 0.0), (HALF, TOP_Z), (HALF - CREST, TOP_Z), (FOOT_Y - rise, 0.0)]


def prism(name, x0, x1, profile, mat, layout):
    """断面 profile を x0〜x1 へ押し出した立体を置き、layout の向きへ回す（材質は回す前の座標を使う）"""
    n = len(profile)
    v = [(x, y, z) for x in (x0, x1) for y, z in profile]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    f += [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    ob = C.mesh_object(name, v, f, mat)
    ob.rotation_euler.z = math.pi / 2 * layout
    return ob


def slab(name, x0, x1, y0, y1, z0, z1, mat, layout):
    return prism(name, x0, x1, [(y1, z0), (y1, z1), (y0, z1), (y0, z0)], mat, layout)


def span(kind):
    """面の横の範囲（端の升の外側は延ばさない）"""
    return (-HALF if kind == "left" else -HALF - PAD), (HALF if kind == "right" else HALF + PAD)


def face(kind, layout, season, shade):
    x0, x1 = span(kind)
    prism("face", x0, x1, face_profile(), face_material("X", shade, season), layout)


def crest(kind, layout, season):
    """天端の縁: 面から張り出す帯と、それを受ける持ち送り。雪は帯の上"""
    x0, x1 = span(kind)
    y = HALF - CREST
    mat = C.material("ami_dam_cope", COPE_RGB, 0.9)
    slab("cope", x0, x1, y - COPE_OUT, HALF, TOP_Z - COPE_H, TOP_Z, mat, layout)
    for i, cx in enumerate(CORBELS):
        if x0 <= cx - 0.3 and cx + 0.3 <= x1:
            slab(f"corbel{i}", cx - 0.22, cx + 0.22, y - COPE_OUT, y, TOP_Z - COPE_H - 0.75, TOP_Z - COPE_H, mat, layout)
    if season:
        slab("cope_snow", x0, x1, y - COPE_OUT, HALF - 0.05, TOP_Z, TOP_Z + 0.10, C.material("ami_dam_snow", SNOW_RGB, 0.9, emit=0.15), layout)


def end_parts(kind, layout, season, shade):
    """端の版の側壁と、端の升の崖の側に残る土台の茶色の壁を覆う取り付け部。後者は内側がカメラ（南東）を向く向きでだけ置く（手前に置くと面を隠す）"""
    sx = -HALF if kind == "left" else HALF - END_W
    prism("end", sx, sx + END_W, face_profile(END_RISE), face_material("Y", shade, season, True), layout)
    nx = 1 if kind == "left" else -1
    ax, ay = [(nx, 0), (0, nx), (-nx, 0), (0, -nx)][layout]
    if ax - ay > 0:
        wx = -HALF if kind == "left" else HALF - ABUT_T
        prism("abut", wx, wx + ABUT_T, [(HALF, -0.1), (HALF, TOP_Z), (-HALF - PAD, TOP_Z), (-HALF - PAD, -0.1)], face_material("Y", shade, season, True), layout)


def parts(kind, layout, season):
    shade = layout in (1, 2)
    face(kind, layout, season, shade)
    crest(kind, layout, season)
    if kind != "mid":
        end_parts(kind, layout, season, shade)


def draw_cell(name, kind, layout, season):
    C.clear_models()
    parts(kind, layout, season)
    img = R.load_rgba8(render_cell(f"{name}_{layout}{'_snow' if season else ''}")).copy()
    img[..., 3] = np.where(img[..., 3] >= 128, 255, 0)
    return img


def sheet(name, kind):
    """列 = layout（向き）、行 = 夏・雪"""
    C.set_anchor(CY)
    out = np.zeros((2 * CELL, LAYOUTS * CELL, 4), np.uint8)
    for season in (0, 1):
        for layout in range(LAYOUTS):
            out[season * CELL:(season + 1) * CELL, layout * CELL:(layout + 1) * CELL] = draw_cell(name, kind, layout, season)
    rgb, _ = R.finalize(out)
    R.save_rgb(R.sheet_path(f"{name}.png"), rgb)
