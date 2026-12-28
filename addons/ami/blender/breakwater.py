"""胸壁つきの岸壁（外海の側。直線の船の停留所・出角・入り隅の建物）と、小さな灯台（1×1 の名所の建物）。#1646。

胸壁（wall_sheet）:
- 天端・水に面した壁・柵を隠す画素・シートの並びは岸壁（quay.py）のまま。水際の物（車止め・係船柱・防舷材）だけを、波返しの胸壁に替える
- 断面 WALL は、d = 水際の線から外（海）へ測る距離（負は内）と、z = 天端からの高さ。上の端が海へ張り出す
- 直線の端はタイルの辺でまっすぐ切る。隣も胸壁なら断面どうしが合い、普通の岸壁なら断面の切り口が見える。角は 45 度の留めで合わせる
- 入り隅の絵は、両隣の壁の間に残る四角（張り出しは両隣の壁が持つ）
- 壁を舗装から見分ける線は 2 本: 上の面の陸側の角（EDGE）と、奥の辺の壁の足元（FOOT）。どちらも画面で約 1px
- 影は隣の壁の分も落とす（絵に出ない延長 _caster）。無いと、タイルの境で影が三角に欠ける

灯台（tower_sheet）:
- 足元は岸壁の天端と同じ舗装。列 = layout（扉の向き。0 = 南、1 = 東、2 = 北、3 = 西）、行 0・1 = 夏・雪の奥の絵、行 2・3 = 夏・雪の灯（手前の絵。半透明）
- 赤と緑の光る色は昼も夜も同じ色（本体の表）なので、そのまま塗ると昼も光って見える。灯は半透明で重ね、下のガラスの色を先に逆向きに直しておく。
  昼は重ねた後がガラスの色になり、夜は下のガラスだけが暗くなって灯の色が残る
- 夜の灯の明るさは、昼の色の同じ成分（赤い灯なら R）を超えられない（超える濃さで重ねると、昼も赤・緑に光る）。レンズはその上限まで使ってある。
  夜に目立たせるには、昼に明るい周り（灯器の枠・丸屋根の縁・回廊）へも照り返し GLOW を重ね、光る面を広げる
"""
import math

import bpy
import numpy as np
import sheetlib as R
from mathutils import Matrix, Vector
from sheetlib import cells as C
from sheetlib import core

import fishing as F
import quay
import weathered_concrete as W

HALF = core.TILE / 2

# ---------------------------------------------------------------- 胸壁
# 断面: (d, z, 次の点までの面)。sea = 海の側、top = 上の面、edge = 上の面の陸側の角、land = 陸の側。高さ 1.6 が約 12.5px。
# 海の側の下半分をくぼませると、角で岸壁の縁の画素が欠け、pak の柵が覗く
WALL = ((0.00, 0.00, "sea"), (0.00, 0.86, "sea"), (0.05, 1.06, "sea"), (0.16, 1.24, "sea"), (0.31, 1.36, "sea"), (0.33, 1.57, "top"),
        (-0.29, 1.61, "edge"), (-0.42, 1.57, "land"), (-0.72, 0.00, "sea"))
WALL_SNOW = ((0.33, 1.56), (0.30, 1.70), (-0.14, 1.73), (-0.20, 1.60))   # 上の面の雪。陸側の角は残す（白い天端に溶けない）
FOOT = ((-0.70, 0.0), (-0.70, 0.012), (-1.04, 0.012), (-1.04, 0.0))      # 奥の辺の足元の影の線
WALL_K = {"sea": 0.97, "top": 1.14, "edge": 0.62, "land": 0.86}         # 面の色（天端に対する倍率）
FOOT_K, FOOT_SNOW = 0.38, (0.46, 0.48, 0.56)
GRIME, GRIME_H, STREAK = 0.24, 0.75, 0.16   # 足元の汚れ（割合・高さ）と、縦の面の雨だれ
REACH = 3.0                  # 影だけを落とす延長の長さ


def _wall_material(face, zt):
    """胸壁の面の材質。雪の絵でも夏と同じ（打ち継ぎ目の位置が季節で変わらない。上面の雪は WALL_SNOW が覆う）"""
    name, rgb = f"ami_breakwater_{face}_{'stop' if zt else 'low'}", tuple(v * WALL_K[face] for v in quay.TOP)
    look = dict(rough=0.92, streak=STREAK if face in ("sea", "land") else 0.0, grime=GRIME, grime_z=(zt, zt + GRIME_H))
    if face in ("top", "edge"):
        return W.material(name, rgb, quay.AMP, W.flat, **look)
    return W.material(name, rgb, quay.AMP, lambda: W.wall(False), zb=zt - quay.H, **look)


def _prism(side, prof, t0, t1, z0):
    """断面 prof を辺 side に沿って t0(d) から t1(d) まで延ばした形。面は断面の並び、最後の 2 枚が両端"""
    along_x, sign = side in "SN", 1 if side in "NE" else -1

    def at(t, d, z):
        out = sign * (HALF + d)
        return Vector((t, out, z + z0) if along_x else (out, t, z + z0))
    n = len(prof)
    verts = [at(t(d), d, z) for t in (t0, t1) for d, z in prof]
    return verts, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n)), tuple(range(n, 2 * n))[::-1]]


def _solid(side, prof, t0, t1, z0, mats, faces=None):
    """_prism の物。faces は面ごとの mats の番号（両端は 0）"""
    verts, polys = _prism(side, prof, t0, t1, z0)
    ob = core.mesh_object("breakwater", verts, polys, mats[0])
    for m in mats[1:]:
        ob.data.materials.append(m)
    if faces and len(ob.data.polygons) == len(polys):
        for p, k in zip(ob.data.polygons, [*faces, 0, 0]):
            p.material_index = k
    core.recalc_normals(ob)
    return ob


def _caster(side, sign, zt, mat):
    """隣のタイルへ続く壁の、影だけを落とす延長"""
    ob = _solid(side, [(d, z) for d, z, _ in WALL], lambda d: sign * HALF, lambda d: sign * (HALF + REACH), zt, [mat])
    ob.visible_camera = False
    return ob


def wall_parts(kind, sides, zt, snow):
    """quay.draw_cell に渡す水際の物: 水の側 sides の胸壁"""
    names = ["sea", "top", "edge", "land"]
    mats = [_wall_material(f, zt) for f in names]
    foot = [core.material("ami_breakwater_foot_snow", FOOT_SNOW, 0.95) if snow else core.material("ami_breakwater_foot", tuple(v * FOOT_K for v in quay.TOP), 0.95)]
    layers = [([(d, z) for d, z, _ in WALL], mats, [names.index(f) for _, _, f in WALL])]
    if snow:
        layers.append((WALL_SNOW, [snow], None))
    obs = []
    for side in sides:
        lo, hi = ("W", "E") if side in "SN" else ("S", "N")
        for prof, ms, faces in layers + ([(FOOT, foot, None)] if side in "NW" else []):
            if kind == "inner":                              # 角から内へ、留めまで
                sign = 1 if hi in sides else -1
                prof = [(min(d, 0.0), z) for d, z in prof]
                span = (lambda d, s=sign: s * (HALF + d)), (lambda d, s=sign: s * HALF)
            else:
                span = tuple((lambda d, s=s, m=float(e in sides): s * (HALF + m * d)) for s, e in ((-1, lo), (1, hi)))
            obs.append(_solid(side, prof, *span, zt, ms, faces))
        obs += [_caster(side, s, zt, mats[0]) for s, e in ((-1, lo), (1, hi)) if (e in sides) == (kind == "inner")]
    return obs


def wall_end_sheet(name, version, snow):
    """胸壁つきの岸壁の、出角の隣に置く端の版のシート（quay.end_sheet）"""
    quay.end_sheet(name, version, snow, wall_parts)


def wall_sheet(name, kind, snow, paving=None, stop=None):
    """胸壁つきの岸壁のシート。引数は quay.sheet と同じ。kind は stop・corner・inner。
    corner・inner は、柵を隠すために舗装（paving）と、胸壁つきの停留所の版（stop）のシートを読むので、その 2 つの後に描く"""
    quay.sheet(name, kind, snow, paving, stop, wall_parts)


# ---------------------------------------------------------------- 灯台
LAYOUTS = 4
SCALE_K = 1.25               # 塔の大きさの倍率（下の寸法に掛ける。全体で約 56px）
SHADOW_K = 0.60              # 影を落とす塔の高さの倍率（そのままだと升の右の角で切れる）
# 色（sRGB）: 塗り → (胴, 手すり, 灯の光る色, レンズの昼の色)。手すりは雪を載せない（細いので、白くすると消える）
PAINTS = {"red": ((190, 58, 46), (150, 46, 38), "light_red", (158, 92, 92)), "white": ((232, 232, 225), (176, 180, 178), "light_green", (92, 144, 112))}
CONCRETE_TOP, CONCRETE, CONCRETE_LOW = (206, 204, 197), (186, 184, 177), (164, 162, 155)
DOOR, FRAME = (70, 86, 96), (150, 152, 150)
PANE = (44, 56, 66)
GLASS = (112, 134, 146)      # 灯器のガラスの昼の色
SNOWLESS = {DOOR, PANE} | {p[1] for p in PAINTS.values()}
WEATHERED = {**{p[0]: name for name, p in PAINTS.items()}, **{c: "concrete" for c in (CONCRETE_TOP, CONCRETE, CONCRETE_LOW)}}
LENS, RIM = 21, 14           # 灯の濃さ（31 段のうちの段。レンズと、ガラスの縁の下限）
GLOW = (1.0, 1.0, 0.70)      # ガラスの縁・その外の 1 画素目・2 画素目の灯の濃さ（昼の色が変わらない上限に対する割合）
COARSE = (8, 16, 24)         # 本体の計算が粗い段。使わない


class Kit(F.Kit):
    """fishing の Kit と同じ置き方で、灯台の材質と、灯の部品を持つ"""

    def at(self, x, y, z=0.0, turn=0.0):
        return Kit(place=super().at(x, y, z, turn).m)

    def add(self, verts, faces, rgb, rough=0.7, smooth=False):
        special = rgb if isinstance(rgb, str) else None
        ob = super().add(verts, faces, GLASS if special else rgb, rough, smooth)
        core.recalc_normals(ob)
        if not special and tuple(rgb) in WEATHERED:
            ob["weather"] = WEATHERED[tuple(rgb)]
        ob["snowless"] = bool(special) or tuple(rgb) in SNOWLESS
        if special:
            ob.data.materials[0] = core.material("ami_lighthouse_" + special, F.linear(GLASS), 0.35, special=special)
        return ob


# ---------------------------------------------------------------- 塗装の古び（#1758）
# 胴は回廊からの雨だれ、赤は色あせ、窓と回廊の下に 1〜2 画素の赤さび、足元と台座は汚れ。高さは塔の寸法（SCALE_K を掛ける前）
AGE = dict(share=0.34, streak=0.30, fade=0.16, dirt=0.30)   # 筋の本数の割合・濃さ、色あせ、足元の汚れ
RUST_RGB, RUST_K = (0.20, 0.095, 0.035), 0.75


def weathered(mat, kind, layout):
    """材質 mat（雪を載せた後の物でもよい）の写しに、古びを掛けた材質。kind は red・white・concrete"""
    name = f"{mat.name}_w{kind[0]}{layout}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = mat.copy()
    m.name = name
    nt = m.node_tree
    shaders = [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]
    bsdf = next((n for n in shaders if n.name != "Principled BSDF"), shaders[0])   # 雪の材質では、元の色の方
    base = tuple(bsdf.inputs["Base Color"].default_value)[:3]

    def op(k, *args, clamp=False):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation, n.use_clamp = k, clamp
        for v, s in zip(args, n.inputs):
            if isinstance(v, (int, float)):
                s.default_value = v
            else:
                nt.links.new(v, s)
        return n.outputs[0]

    def ramp(v, a, b):
        return op("MULTIPLY", op("SUBTRACT", v, a), 1.0 / (b - a), clamp=True)

    def noise(x, y, z):
        v = nt.nodes.new("ShaderNodeCombineXYZ")
        for a, s in zip((x, y, z), v.inputs):
            if isinstance(a, (int, float)):
                s.default_value = a
            else:
                nt.links.new(a, s)
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1.0, 1.0
        nt.links.new(v.outputs[0], n.inputs["Vector"])
        return n.outputs["Fac"]

    def mix(fac, a, b):
        n = nt.nodes.new("ShaderNodeMix")
        n.data_type = "VECTOR"
        for v, s in ((fac, n.inputs[0]), (a, n.inputs[4]), (b, n.inputs[5])):
            if isinstance(v, (int, float, tuple)):
                s.default_value = v
            else:
                nt.links.new(v, s)
        return n.outputs[1]

    geo, pos = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], pos.inputs[0])
    z = op("MULTIPLY", pos.outputs["Z"], 1.0 / SCALE_K)
    turn = -math.radians(90 * layout)                                   # 扉の向きを南にした座標へ戻す
    x = op("SUBTRACT", op("MULTIPLY", pos.outputs["X"], math.cos(turn)), op("MULTIPLY", pos.outputs["Y"], math.sin(turn)))
    y = op("ADD", op("MULTIPLY", pos.outputs["X"], math.sin(turn)), op("MULTIPLY", pos.outputs["Y"], math.cos(turn)))
    angle = op("ARCTAN2", y, x)
    if kind == "concrete":
        k = op("ADD", 0.86, op("MULTIPLY", noise(op("MULTIPLY", x, 4.0), op("MULTIPLY", y, 4.0), op("MULTIPLY", z, 4.0)), 0.30))
        k = op("MULTIPLY", k, op("SUBTRACT", 1.0, op("MULTIPLY", ramp(z, 0.30, 0.02), AGE["dirt"])))
        col = mix(1.0, base, tuple(base))
        scale = nt.nodes.new("ShaderNodeVectorMath")
        scale.operation = "SCALE"
        nt.links.new(col, scale.inputs[0])
        nt.links.new(k, scale.inputs["Scale"])
        nt.links.new(scale.outputs[0], bsdf.inputs["Base Color"])
        return m
    column = op("FLOOR", op("MULTIPLY", angle, 1.0 / 0.19))             # 約 1px の筋
    white = nt.nodes.new("ShaderNodeTexWhiteNoise")
    white.noise_dimensions = "1D"
    nt.links.new(op("ADD", column, 40.5), white.inputs["W"])
    rnd = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(white.outputs["Color"], rnd.inputs[0])
    on = op("LESS_THAN", rnd.outputs[0], AGE["share"])
    length = op("ADD", 0.7, op("MULTIPLY", rnd.outputs[1], 2.0))
    depth = op("SUBTRACT", 3.80, z)
    streak = op("MULTIPLY", on, ramp(op("DIVIDE", depth, length), 1.0, 0.45))
    streak = op("MULTIPLY", streak, op("LESS_THAN", z, 3.80))
    k = op("SUBTRACT", 1.0, op("MULTIPLY", streak, AGE["streak"]))
    k = op("MULTIPLY", k, op("SUBTRACT", 1.0, op("MULTIPLY", ramp(z, 1.20, 0.55), AGE["dirt"])))
    col = mix(1.0, base, tuple(base))
    if kind == "red":                                                   # 色あせ
        patch = ramp(noise(op("MULTIPLY", angle, 1.6), op("MULTIPLY", z, 1.1), 7.0), 0.50, 0.66)
        col = mix(op("MULTIPLY", patch, AGE["fade"] * 2.2), col, (0.62, 0.20, 0.15))
    scale = nt.nodes.new("ShaderNodeVectorMath")
    scale.operation = "SCALE"
    nt.links.new(col, scale.inputs[0])
    nt.links.new(k, scale.inputs["Scale"])
    col = scale.outputs[0]

    def under(top, at, half, drop):                                     # 扉の向きの座標で、角度 at の窓の下
        d = op("ABSOLUTE", op("SUBTRACT", angle, at))
        return op("MULTIPLY", op("MULTIPLY", op("LESS_THAN", d, half), op("LESS_THAN", z, top)), op("GREATER_THAN", z, top - drop))
    rust = op("MAXIMUM", under(2.78, -math.pi / 2, 0.14, 0.34), under(1.93, 0.0, 0.14, 0.30))
    rust = op("MAXIMUM", rust, op("MULTIPLY", op("LESS_THAN", rnd.outputs[2], 0.30),
                                   op("MULTIPLY", op("LESS_THAN", z, 3.78), op("GREATER_THAN", z, 3.52))))
    col = mix(op("MULTIPLY", rust, RUST_K), col, RUST_RGB)
    nt.links.new(col, bsdf.inputs["Base Color"])
    return m


def _ring(k, z, r, thick, rgb, n=24):
    k.tube([(r * math.cos(a), r * math.sin(a), z) for a in (2 * math.pi * i / n for i in range(n + 1))], thick, rgb, 6)


def _posts(k, z0, z1, r, thick, rgb, n, turn):
    for i in range(n):
        a = math.radians(turn) + 2 * math.pi * i / n
        x, y = r * math.cos(a), r * math.sin(a)
        k.tube([(x, y, z0), (x, y, z1)], thick, rgb, 6)


def _opening(k, r, z, w, h, rgb, turn=0.0, hood=None):
    """胴（その高さの半径 r）の南の面に付けた扉・窓。turn で面を回す。hood は上のひさしの色"""
    q = k.at(0, 0, 0, turn)
    q.box(0, -r + 0.03, z - 0.05, w + 0.14, 0.14, h + 0.12, FRAME)
    q.box(0, -r, z, w, 0.14, h, rgb)
    if hood:
        q.box(0, -r - 0.05, z + h + 0.06, w + 0.24, 0.30, 0.09, hood)


def tower(k, body, rail, light):
    """円筒の胴、回廊の手すり、丸屋根の灯器"""
    up, o = (0, 0, 1), (0, 0, 0)
    k.lathe(o, up, ((1.24, 0), (1.24, 0.20)), CONCRETE_LOW, 32, smooth=False)
    k.lathe(o, up, ((0.98, 0.20), (0.98, 0.46)), CONCRETE, 32, smooth=False)
    k.box(0, -1.04, 0.20, 0.56, 0.30, 0.13, CONCRETE_TOP)                    # 扉へ上る段
    k.lathe(o, up, ((0.75, 0.46), (0.62, 4.00)), body, 32)
    k.lathe(o, up, ((0.79, 0.46), (0.79, 0.58)), body, 32, smooth=False)     # 胴の足元の帯
    _opening(k, 0.73, 0.50, 0.46, 0.86, DOOR, hood=body)
    _opening(k, 0.655, 2.80, 0.22, 0.36, PANE)
    _opening(k, 0.685, 1.95, 0.22, 0.36, PANE, 90)
    k.lathe(o, up, ((0.62, 3.76), (0.92, 4.08)), body, 32)                   # 回廊を受ける広がり
    k.lathe(o, up, ((0.98, 4.08), (0.98, 4.20)), body, 32, smooth=False)
    _posts(k, 4.18, 4.62, 0.90, 0.042, rail, 8, 22.5)
    _ring(k, 4.62, 0.90, 0.048, rail)
    k.lathe(o, up, ((0.46, 4.20), (0.46, 4.42)), body, 24)
    k.lathe(o, up, ((0.40, 4.42), (0.40, 5.04)), light, 24)                  # 灯器のガラス
    _posts(k, 4.42, 5.04, 0.41, 0.032, rail, 4, 0)                           # ガラスの枠。どの向きでも真ん中が空く
    dome = [(0.54 * math.cos(a), 5.10 + 0.36 * math.sin(a)) for a in (math.pi / 2 * i / 6 for i in range(6))]
    k.lathe(o, up, ((0.54, 5.02), *dome, (0.06, 5.46)), body, 28)
    k.ball(0, 0, 5.50, 0.09, body)
    k.tube([(0, 0, 5.50), (0, 0, 5.80)], 0.040, rail, 6)


def _tower_cell(cell, paint, layout, snow):
    """1 つの向きのセル（RGBA。アルファは 0 か 255）と、ガラスの画素、塔の画素"""
    core.clear_models()
    side = core.TILE + 2 * quay.PAD
    ground = core.mesh_object("ground", *core.box(0, 0, -0.5, side, side, 1.0), snow or quay.top_material("lighthouse", layout))
    body, rail, light, _ = PAINTS[paint]
    tower(Kit(place=Kit(layout).m @ Matrix.Scale(SCALE_K, 4)), body, rail, light)
    parts = [ob for ob in bpy.context.scene.objects if ob.type == "MESH" and ob is not ground]
    for ob in parts if snow else ():
        if not ob["snowless"]:
            ob.data.materials[0] = F.snow_capped(ob.data.materials[0], snow)
    for ob in parts:
        if "weather" in ob:
            ob.data.materials[0] = weathered(ob.data.materials[0], ob["weather"], layout)
    ground.hide_render = True
    path = C.render_cell(cell + "_own")
    own, mask = C.load_rgba8(path).copy(), C.load_rgba8(path[:-4] + "_mask.png")
    ground.hide_render = False
    for ob in parts:                                         # 影は、高さを縮めた塔で落とす
        ob.visible_camera = False
        ob.scale.z = SHADOW_K
    full = C.load_rgba8(C.render_cell(cell + "_ground")).astype(np.float32)
    dia, solid = C._ground_mask(None, None, quay.CY), own[..., 3] >= F.OBJ_ALPHA
    a = own[..., 3:].astype(np.float32) / 255
    img = np.where(dia[..., None], own * a + full * (1 - a) + 0.5, own).astype(np.uint8)
    img[..., 3] = np.where(dia | solid, 255, 0)
    code = C._code(C.MASK_NAMES.index(light))
    return img, solid & (mask[..., 3] >= 128) & (abs(mask[..., 0].astype(int) - code) < 6), solid


def _grow(m):
    """画素の集まり m を上下左右に 1 画素広げる"""
    return m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)


def _lamp(rgb, glass, solid, paint):
    """灯を重ねる画素の下の色を直した rgb と、手前の絵のセル（RGBA）、灯を重ねる画素。

    ガラスの中ほどの丸い所をレンズにし、ガラスの縁と、周りの 2 画素の塔（solid）に照り返しを付ける"""
    light, lens_rgb = np.array(core.SPECIAL[PAINTS[paint][2]][0], np.float32), np.array(PAINTS[paint][3], np.float32)
    ys, xs = np.nonzero(glass)
    cy, cx, ry, rx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2, np.ptp(ys) / 2 + 0.5, np.ptp(xs) / 2 + 0.5
    yy, xx = np.indices(glass.shape)
    lens = glass & (((yy - cy) / ry) ** 2 + ((xx - cx) / rx) ** 2 < 0.50)
    want = np.where(lens[..., None], lens_rgb, rgb.astype(np.float32))
    # 昼の色を変えずに重ねられる濃さの上限（下の色が 0〜255 に収まる濃さ）
    limit = 32 * np.minimum(want / light, (255 - want) / np.maximum(255 - light, 1e-3)).min(axis=-1)
    near = _grow(glass)
    share = np.select([glass, near & solid, _grow(near) & solid], GLOW, 0.0)
    level = np.minimum(limit * share, 31).astype(int)
    level = np.where(lens, LENS, np.where(glass, np.maximum(level, RIM), level))
    level -= np.isin(level, COARSE)
    lit = level > 0
    a = (level / 32)[..., None]
    front = np.zeros((*glass.shape, 4), np.uint8)
    rgb[lit] = np.clip((want - a * light) / (1 - a), 0, 255).astype(np.uint8)[lit]
    front[lit, :3] = light.astype(np.uint8)
    front[lit, 3] = (255 - 8 * (31 - level))[lit]
    return front, lit


def tower_sheet(name, paint, snow):
    """灯台のシート name を描く。paint は PAINTS の名前、snow は雪の材質を返す関数"""
    core.set_anchor(quay.CY)
    n = C.CELL
    out = np.zeros((4 * n, LAYOUTS * n, 4), np.uint8)
    out[..., :3] = core.TRANSPARENT
    for season in (0, 1):
        for layout in range(LAYOUTS):
            img, glass, solid = _tower_cell(f"{name}_{layout}{'_snow' if season else ''}", paint, layout, snow() if season else None)
            rgb, _ = C.finalize(img)
            lamp, lit = _lamp(rgb, glass, solid, paint)
            back, front = (out[r * n:(r + 1) * n, layout * n:(layout + 1) * n] for r in (season, season + 2))
            back[..., :3], back[..., 3] = rgb, 255
            front[lit] = lamp[lit]
            front[~lit, 3] = 255
    C.save_rgba(R.sheet_path(name + ".png"), out)
    print(f"[sheet] {name}")
