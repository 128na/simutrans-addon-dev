"""コンクリートのダムの堤体（#2296）。4 段の崖の手前の升に並べる 1×1 の名所の建物（catalog.DAM_BUILDINGS）。

形は南向き（堤体は崖の手前で -y を向き、崖は +y 側）で作り、layout ごとに z 軸で回す（0 = 南、1 = 東、2 = 北、3 = 西を向く）。
端の版は、南向きの形で西の端（x = -5。堤体を正面から見て左）が left、東の端が right。回しても左右は変わらない。

部品は分けてある: face_material（面の材質）・face（傾いた面）・crest（天端の縁と持ち送り）・end_parts（端の側壁と崖の壁を覆う取り付け部）。
放流の升（spillway）と鉄管の升（penstocks と pad）は #2297。face と crest を使う。模様は升の 1 辺を周期にするので、並べた升でつながる。
"""
import math

import bpy
import numpy as np
import sheetlib as R
import weathered_concrete as W
from koban import lifted
from sheetlib import core as C
from sheetlib import station_parts as P
from sheetlib.canal import SCENIC_STYLE, _holdout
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

# 放流の升（#2297）。水路の幅と水面の高さ・色は景観の運河（ami_canal_scenic）に合わせる
WATER_X = HALF - SCENIC_STYLE["bank"]    # 足元の水面の半幅
WATER_Z = SCENIC_STYLE["water_z"]        # 足元の水面の高さ（地面より下）
CANAL_RGB = ((0.045, 0.086, 0.165), (0.125, 0.185, 0.320))   # 運河の水の暗い色と明るい色（render.py の CANAL_WATER_PAK128）
CHUTE_X = 4.2                    # 面を流れる水の半幅。外側は WATER_X までが導流壁
SILL_Z = 5.1                     # ゲートの敷居の高さ
GATE_Y, GATE_Z0, GATE_Z1 = 3.55, 5.5, 7.45   # 扉の面の位置と、下の端・上の端
PIER_X = ((-WATER_X, -3.85), (-0.38, 0.38), (3.85, WATER_X))   # ゲートの両脇と間の柱
BASIN_WALL = 0.45                # 足元の側壁の地面からの高さ
FLOW_WHITE, FLOW_STREAK = 0.42, 0.42     # 面の白さと筋の強さ（白を 0.62 まで上げると、等倍で灰色のコンクリートに溶ける）
FOAM_REACH = 2.0                 # 足元の泡が届く距離
SMOOTH_RGB, FOAM_RGB = (0.16, 0.26, 0.39), (0.88, 0.92, 0.95)   # ゲートを出たばかりの水と、泡
FOAM_EMIT = 0.20                 # 泡の白い所の底上げ（側壁の影の中でも白く見せる）
GATE_RGB, STEEL_RGB = (0.36, 0.095, 0.05), (0.16, 0.20, 0.23)   # 扉（運河の閘門と同じ赤茶）と巻き上げ機

# 鉄管の升（#2297）。台と管の値は発電所の建屋（hydro.py）と同じ
PIPE_X, PIPE_R = (-2.5, 0.0, 2.5), 0.38
PIPE_GAP = 0.26                  # 管の下の面と堤体の面のすき間
PIPE_END_Y = -4.3                # 管が台へ潜る所
PIPE = lifted("dam_pipe", (0.175, 0.255, 0.31), 0.10)
PIPE_RING = lifted("dam_pipe_ring", (0.47, 0.53, 0.56), 0.12)
PAD_X, PAD_Z = 3.5, 0.5          # 台の半幅と上の面の高さ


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


def crest(kind, layout, season, corbels=True):
    """天端の縁: 面から張り出す帯と、それを受ける持ち送り。雪は帯の上"""
    x0, x1 = span(kind)
    y = HALF - CREST
    mat = C.material("ami_dam_cope", COPE_RGB, 0.9)
    slab("cope", x0, x1, y - COPE_OUT, HALF, TOP_Z - COPE_H, TOP_Z, mat, layout)
    for i, cx in enumerate(CORBELS if corbels else ()):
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
        if season:
            slab("abut_snow", wx, wx + ABUT_T, -HALF - PAD, HALF, TOP_Z, TOP_Z + 0.08, snow_mat(), layout)


def plain(name, rgb, shade, rough=0.9, emit=0.0):
    """無地の材質。日陰の向きは面と同じだけ底上げする"""
    return C.material(f"ami_dam_{name}{'_sh' if shade else ''}", rgb, rough, emit=emit + (SHADE_EMIT if shade else 0.0))


def snow_mat():
    return C.material("ami_dam_snow", SNOW_RGB, 0.9, emit=0.15)


def on_face(z, out=0.0):
    """堤体の面の高さ z の点から、面に垂直に out だけ離れた点（y, z）。z は 0 より下でもよい（水路の底まで面を延ばす）"""
    dy, dz = HALF - CREST - FOOT_Y, TOP_Z
    k = math.hypot(dy, dz)
    return FOOT_Y + z * dy / dz - out * dz / k, z + out * dy / k


# ---------------------------------------------------------------- 放流の升
def _resample(path, step):
    path = np.array(path, float)
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(path, axis=0).T))])
    s = np.arange(0, d[-1] + step / 2, step)
    return s, np.interp(s, d, path[:, 0]), np.interp(s, d, path[:, 1])


def _mix(a, b, t):
    return a + (b - a) * t[..., None]


def water(layout, shade):
    """ゲートの下から面を落ちて、足元で泡になり、升の手前の端で運河の水の色になる 1 枚の水面（色は頂点に持つ）"""
    toe = on_face(WATER_Z, 0.14)
    path = [(GATE_Y + 0.3, SILL_Z + 0.36), (3.0, SILL_Z + 0.28), (2.62, SILL_Z + 0.05), on_face(SILL_Z - 0.55, 0.14), toe, (-HALF - 0.02, WATER_Z)]
    s, y, z = _resample(path, 0.05)
    x = np.linspace(-WATER_X, WATER_X, 220)
    g = W._grid()
    col = (((x + 5) / 10 * g.n).astype(int) % g.n)[None, :]

    def noise(seed, wx, wy, along):
        return g.noise(seed, wx, wy)[((along / 10 * g.n).astype(int) % g.n)[:, None], col]

    fall = (z > WATER_Z + 0.02)[:, None]
    drop = W.ramp(s, 0.5, 3.2)[:, None]                       # ゲートから離れるほど白い
    streak = 0.65 * noise(41, 0.42, 7.0, s) + 0.5 * noise(42, 0.20, 3.0, s)
    wake = np.exp(-(x / (0.30 + 0.10 * s[:, None])) ** 2) * (1 - W.ramp(s, 2.5, 7.0))[:, None]   # 間の柱の後ろの白い乱れ
    white = drop * (FLOW_WHITE + FLOW_STREAK * streak) + 0.45 * wake * (s[:, None] > 1.0)
    near = W.ramp(WATER_Z + 1.5 - z, 0.0, 1.4)[:, None]        # 落ち口のしぶき
    white = np.where(fall, np.maximum(white, near * (0.9 + 0.12 * streak)), 0)
    d = np.clip(toe[0] - y, 0, None)[:, None]
    lump = noise(43, 0.75, 0.9, s)
    boil = 1.30 - d / FOAM_REACH + 0.34 * lump + 0.20 * noise(44, 0.3, 0.3, s)
    trail = 0.55 * W.ramp(noise(45, 0.55, 2.6, s), 0.5, 1.5) * (1 - W.ramp(d, 1.8, 3.3))
    white = np.where(fall, white, np.maximum(np.clip(boil, 0, 1), trail) * (1 - W.ramp(d, 2.1, 3.1)))
    white = white * np.where(fall, 1, 1 - 0.38 * W.ramp(-noise(47, 0.5, 0.6, s), 0.2, 1.3))    # 泡の切れ目
    white = np.clip(white, 0, 1)
    lo, hi = (np.array(c) for c in CANAL_RGB)
    pool = _mix(lo, hi, W.ramp(noise(46, 0.42, 0.42, s), -0.8, 0.8))
    sheet_rgb = np.array(SMOOTH_RGB) * (1 + 0.14 * np.clip(streak, -1.5, 1.5))[..., None]
    rgb = _mix(np.where(fall[..., None], sheet_rgb, pool), np.array(FOAM_RGB), white)
    bump = np.where(fall, 0.05 * streak * drop, np.clip(0.16 + 0.16 * lump, 0, 0.5) * white)
    bump[-3:] = 0
    out = on_face(0, 1.0)
    ny, nz = np.where(fall[:, 0], out[0] - FOOT_Y, 0.0), np.where(fall[:, 0], out[1], 1.0)
    X = np.broadcast_to(x, bump.shape)
    v = np.stack([X, y[:, None] + bump * ny[:, None], z[:, None] + bump * nz[:, None]], -1).reshape(-1, 3)
    n = len(x)
    f = [(r * n + c, r * n + c + 1, (r + 1) * n + c + 1, (r + 1) * n + c) for r in range(len(s) - 1) for c in range(n - 1)]
    ob = C.mesh_object("water", v, f, water_material(shade))
    at = ob.data.attributes.new("water", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.dstack([rgb, white]).astype(np.float32).ravel())
    ob.data.shade_smooth()
    ob.rotation_euler.z = math.pi / 2 * layout


def water_material(shade):
    name = f"ami_dam_water{'_sh' if shade else ''}"
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        N, L = m.node_tree.nodes, m.node_tree.links
        at, bsdf = N.new("ShaderNodeAttribute"), N["Principled BSDF"]
        at.attribute_name = "water"
        bsdf.inputs["Roughness"].default_value = 0.35
        L.new(at.outputs["Color"], bsdf.inputs["Base Color"])
        L.new(at.outputs["Color"], bsdf.inputs["Emission Color"])
        glow = N.new("ShaderNodeMath")      # 白い所ほど明るくする（白さは色の alpha に入れてある）
        glow.operation = "MULTIPLY_ADD"
        L.new(at.outputs["Alpha"], glow.inputs[0])
        glow.inputs[1].default_value, glow.inputs[2].default_value = FOAM_EMIT, SHADE_EMIT if shade else 0.0
        L.new(glow.outputs[0], bsdf.inputs["Emission Strength"])
    return m


def earth(layout):
    """地面（holdout）。水路の外の、地面より下の形を隠す（運河の絵と同じ）"""
    for i, (x0, x1, y0, y1) in enumerate(((-15, -WATER_X, -15, 15), (WATER_X, 15, -15, 15), (-WATER_X, WATER_X, 0.3, 15))):
        slab(f"earth{i}", x0, x1, y0, y1, -0.03, -0.01, _holdout(), layout)


def spillway(layout, season, shade):
    deep = WATER_Z - 0.4
    mat = face_material("X", shade, season)
    full = [(HALF, deep), (HALF, TOP_Z), (HALF - CREST, TOP_Z), on_face(deep)]
    bay = [(HALF, deep), (HALF, TOP_Z), (HALF - CREST, TOP_Z), (HALF - CREST, SILL_Z), (3.0, SILL_Z), on_face(SILL_Z - 0.5), on_face(deep)]
    edges = [-HALF - PAD, *(x for p in PIER_X for x in p), HALF + PAD]
    for i, (x0, x1) in enumerate(zip(edges, edges[1:])):
        prism(f"face{i}", x0, x1, bay if i in (2, 4) else full, mat, layout)
    crest("mid", layout, season, corbels=False)

    concrete, steel = plain("pier", (0.53, 0.52, 0.48), shade), plain("hoist", STEEL_RGB, shade, 0.6, 0.06)
    under = TOP_Z - COPE_H
    head = 3.4 if layout >= 2 else 2.95      # 柱の頭の前の端。面が奥を向く向きでは引っ込める（天端の向こうに頭が出ない）
    for i, (x0, x1) in enumerate(PIER_X):
        prism(f"pier{i}", x0, x1, [(4.5, 3.6), (4.5, under), (head, under), (head - 0.2, under - 0.25), on_face(SILL_Z - 0.9, 0.3 if i == 1 else 0.45), on_face(SILL_Z - 1.3)], concrete, layout)
        if season:
            slab(f"pier_snow{i}", x0, x1, head, HALF - CREST - COPE_OUT, under, under + 0.10, snow_mat(), layout)
            nose = [(head, under), (head - 0.2, under - 0.25), on_face(SILL_Z - 0.9, 0.3 if i == 1 else 0.45)]
            prism(f"nose_snow{i}", x0, x1, [(y - 0.07, z + 0.05) for y, z in nose] + nose[::-1], snow_mat(), layout)
    gate, rib = plain("gate", GATE_RGB, shade, 0.6, 0.10), plain("gate_rib", tuple(0.55 * c for c in GATE_RGB), shade, 0.6)
    for i, (x0, x1) in enumerate(((PIER_X[0][1], PIER_X[1][0]), (PIER_X[1][1], PIER_X[2][0]))):
        slab(f"gate{i}", x0, x1, GATE_Y, GATE_Y + 0.25, GATE_Z0, GATE_Z1, gate, layout)
        for k in range(3):
            z = GATE_Z0 + 0.05 + k * 0.62
            slab(f"gate_rib{i}{k}", x0, x1, GATE_Y - 0.10, GATE_Y, z, z + 0.13, rib, layout)
        slab(f"deck{i}", x0, x1, GATE_Y - 0.12, HALF - CREST, under - 0.16, under, concrete, layout)
        if season:
            slab(f"deck_snow{i}", x0, x1, GATE_Y - 0.12, HALF - CREST - COPE_OUT, under, under + 0.08, snow_mat(), layout)
        if layout >= 2:      # 面が奥を向く向きでは、巻き上げ機の頭だけが天端の向こうに出るので置かない
            continue
        cx = (x0 + x1) / 2
        slab(f"hoist{i}", cx - 0.62, cx + 0.62, GATE_Y - 0.02, GATE_Y + 0.40, under, TOP_Z - 0.10, steel, layout)
        if season:
            slab(f"hoist_snow{i}", cx - 0.62, cx + 0.62, GATE_Y - 0.02, GATE_Y + 0.40, TOP_Z - 0.10, TOP_Z - 0.01, snow_mat(), layout)

    wall = plain("basin", (0.53, 0.52, 0.48), shade, emit=0.12)
    top = on_face(SILL_Z - 0.7, 0.45)
    low = on_face(BASIN_WALL - 0.25, 0.45)
    for i, sx in enumerate((-1, 1)):
        a, b = sorted((sx * CHUTE_X, sx * WATER_X))
        prism(f"chute{i}", a, b, [on_face(SILL_Z - 0.7), top, low, (low[0], deep), on_face(deep)], concrete, layout)
        a, b = sorted((sx * WATER_X, sx * (WATER_X + 0.30)))
        line = [(0.5, BASIN_WALL), (-HALF + 1.0, BASIN_WALL), (-HALF, 0.04)]
        prism(f"basin{i}", a, b, [(0.5, deep), *line, (-HALF, deep)], wall, layout)
        if season:
            prism(f"basin_snow{i}", a, b, [(y, z + 0.09) for y, z in line] + line[::-1], snow_mat(), layout)
            a, b = sorted((sx * CHUTE_X, sx * WATER_X))
            prism(f"chute_snow{i}", a, b, [top, (top[0] - 0.07, top[1] + 0.05), (low[0] - 0.07, low[1] + 0.05), low], snow_mat(), layout)
    water(layout, shade)
    earth(layout)


# ---------------------------------------------------------------- 鉄管の升
def tube(name, x, path, r, mat, layout, a0=0.0, a1=2 * math.pi, n=24):
    """(y, z, 向きの角) の列に沿う太さ r の管。a0〜a1 を狭めると、その範囲の殻だけ（管の上の雪）"""
    v, f = [], []
    for y, z, t in path:
        for i in range(n):
            a = a0 + (a1 - a0) * i / (n if a1 - a0 > 6.28 else n - 1)
            v.append((x + r * math.cos(a), y + r * math.sin(a) * math.cos(t), z + r * math.sin(a) * math.sin(t)))
    for k in range(len(path) - 1):
        f += [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for i in range(n)]
    f += [tuple(range(n)), tuple(range((len(path) - 1) * n, len(path) * n))]
    ob = C.mesh_object(name, v, f, mat)
    ob.rotation_euler.z = math.pi / 2 * layout


def _bend(points, radius=0.75, n=7):
    """折れ線の角を丸め、(y, z, 向きの角) の列にする"""
    P2 = [np.array(p, float) for p in points]
    out = [P2[0]]
    for a, b, c in zip(P2, P2[1:], P2[2:]):
        u, w = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b)
        cut = min(radius, 0.48 * np.linalg.norm(a - b), 0.48 * np.linalg.norm(c - b))
        for t in np.linspace(0, 1, n):
            out.append((1 - t) ** 2 * (b + u * cut) + 2 * t * (1 - t) * b + t * t * (b + w * cut))
    out.append(P2[-1])
    res = []
    for i, p in enumerate(out):
        d = out[min(i + 1, len(out) - 1)] - out[max(i - 1, 0)]
        res.append((p[0], p[1], math.atan2(d[0], -d[1])))
    return res


def pad(layout, season, shade):
    """管の下の台。発電所の建屋の台と同じ値（あとで建屋の側の共通の関数に差し替える）"""
    slab("pad", -PAD_X, PAD_X, -HALF, 0.0, -0.05, PAD_Z, plain("pad", (0.40, 0.39, 0.36), shade), layout)
    if season:
        slab("pad_snow", -PAD_X, PAD_X, -HALF, 0.0, PAD_Z, PAD_Z + 0.10, snow_mat(), layout)
        return
    for i, x in enumerate((-PAD_X, PAD_X - 0.28)):
        slab(f"pad_curb{i}", x, x + 0.28, -HALF, 0.0, PAD_Z, PAD_Z + 0.06, plain("pad_curb", (0.56, 0.55, 0.51), shade), layout)


def penstocks(layout, season, shade):
    off = PIPE_R + PIPE_GAP
    flat_z = PAD_Z + PIPE_R + 0.10
    dy = on_face(0, off)
    foot = on_face(flat_z - dy[1], off)
    head = on_face(6.55, off)
    path = _bend([(HALF - 1.0, head[1] + 0.12), head, foot, (PIPE_END_Y, flat_z), (PIPE_END_Y, 0.1)])
    pipe, ring = P.make(PIPE), P.make(PIPE_RING)
    block = plain("anchor", (0.56, 0.55, 0.51), shade)
    t = math.atan2(-(HALF - CREST - FOOT_Y), TOP_Z)
    for i, x in enumerate(PIPE_X):
        tube(f"pipe{i}", x, path, PIPE_R, pipe, layout)
        for k, z in enumerate((5.75, 4.55, 3.35, 2.15)):        # 斜面の継ぎ輪
            a, b = on_face(z - 0.08, off), on_face(z + 0.08, off)
            tube(f"ring{i}{k}", x, [(*b, t), (*a, t)], PIPE_R + 0.09, ring, layout)
        for k, y in enumerate((-2.0, -3.2)):                   # 台の上の継ぎ輪
            tube(f"ring_f{i}{k}", x, [(y + 0.08, flat_z, -math.pi / 2), (y - 0.08, flat_z, -math.pi / 2)], PIPE_R + 0.09, ring, layout)
        for k, (z, h, w, up) in enumerate(((6.70, 0.95, 0.70, 1.16), (3.95, 0.60, 0.72, 0.70), (1.55, 0.60, 0.72, 0.70))):   # 固定台（中心の高さ・長さ・半幅・面からの厚み）
            if k == 0 and layout >= 2:      # 面が奥を向く向きでは、いちばん上の台の頭だけが天端の向こうに出るので置かない
                continue
            lo, hi = z - h / 2, z + h / 2
            prism(f"anchor{i}{k}", x - w, x + w, [on_face(hi, -0.1), on_face(hi, up), on_face(lo, up), on_face(lo, -0.1)], block, layout)
            if season:
                for sx in (-1, 1):
                    a, b = sorted((x + sx * w, x + sx * PIPE_R * 0.9))
                    prism(f"anchor_snow{i}{k}{sx}", a, b, [on_face(hi, 0), on_face(hi + 0.10, 0), on_face(hi + 0.10, up), on_face(hi, up)], snow_mat(), layout)
        slab(f"thrust{i}", x - 0.66, x + 0.66, foot[0] - 0.75, 0.3, 0.3, flat_z + 0.12, block, layout)   # 足元の曲がりを押さえる台
        slab(f"sink{i}", x - 0.60, x + 0.60, PIPE_END_Y - 0.55, PIPE_END_Y + 0.50, 0.3, PAD_Z + 0.16, block, layout)   # 台へ潜る口
        if season:
            tube(f"pipe_snow{i}", x, path[1:-3], PIPE_R + 0.06, snow_mat(), layout, math.radians(-124), math.radians(-56), 12)
            slab(f"thrust_snow{i}", x - 0.66, x + 0.66, foot[0] - 0.75, 0.3, flat_z + 0.12, flat_z + 0.20, snow_mat(), layout)
    pad(layout, season, shade)


def parts(kind, layout, season):
    shade = layout in (1, 2)
    if kind == "spill":
        spillway(layout, season, shade)
        return
    face(kind, layout, season, shade)
    crest(kind, layout, season)
    if kind == "pipes":
        penstocks(layout, season, shade)
    elif kind != "mid":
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
