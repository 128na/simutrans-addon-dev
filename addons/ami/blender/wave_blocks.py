"""消波ブロックの船の停留所（#1650。catalog.WAVE_STOPS）: コンクリートの天端の前に、大きな四脚のブロックを 1 マスに 9 個積む。

- シートの並びと 16px の持ち上げは、岸壁の停留所の版（quay.sheet の "stop"）と同じ
- 版: mid は真っすぐ。left・right は出角の隣に置く端の版で、陸から海を向いて左・右の角の升へ 45 度まで張り出す
- 隣の升のブロックと天端も置いて一緒に描く。自分の持ち分（坂の菱形）の中は隣の物も描き、外は自分のブロックの画素だけを残す。
  真っすぐな所の積み方はどの版も同じなので、隣と絵がつながる（持ち分を暗い色で塗るだけだと、隣の壁と腕を消して暗い三角が並ぶ）
- 座標: t = 岸に沿う（東か北が正）、d = 陸の側の辺から水へ測る距離（升は 0〜10）。z=0 が水面、z=H が天端
"""
import math
import random

import bmesh
import bpy
import numpy as np
import quay
import sheetlib as R
from mathutils import Matrix, Vector
from sheetlib import core as C
from sheetlib.cells import _ground_mask, render_cell, spread_rows

SCALE, CELL, H, HALF = R.SCALE, R.CELL, C.H, C.TILE / 2
SIDES = "SENW"
AHEAD = {"left": (1, 1, -1, -1), "mid": (0, 0, 0, 0), "right": (-1, -1, 1, 1)}  # 版 → layout ごとの、張り出す t の向き
DEPTH = 2.3                 # 天端の奥行き
ARM = 2.15                  # 腕の長さ
COLS = ROWS = 3             # 岸に沿う数と奥行きの列の数
STEP = C.TILE / COLS
D0, D1 = DEPTH + 0.62 * ARM, 9.10   # 壁ぎわの列と水際の列の d
TILT, JITTER = (10, 36), 0.30       # 傾き（度）、位置の乱れ
TOP_OVER, FOOT = 0.70, 2.05         # 壁ぎわの列が天端より上へ出る量、水際の列の頂の高さ
UNDER_TONE = 0.58           # 隙間に見える下の段のブロックの明るさ
GAP = (54, 56, 56)          # ブロックの無い隙間の奥
LINE = 0.70                 # ブロックどうしの境の線の明るさ
FAN_LOW = 8.6               # 角の下の段の、天端の角からの距離の上限
SNOW_ROWS = (1.0, 0.55, 0.05)       # 雪の濃さ: 壁ぎわ・中・水際の列（間は直線でつなぐ）。水際は波をかぶるので、ほとんど載せない
SNOW_LOW = 0.45             # 下の段の雪の、上の段に対する割合
SNOW_Z = (1.20, 2.15)       # 雪が載り始める高さと、載りきる高さ
TOUCH = 0.04                # 天端へ食い込んでよい量
CRUMB = 16                  # これより小さい離れた画素のかたまりは消す（pak128 の画素数）
SPECK, SPECK_SCALE = 0.22, 4.0      # 骨材の粒の濃さと細かさ
TIDE_Z, TIDE_JITTER = 0.62, 0.60     # 水際の藻の帯の上の端の高さと、ブロックごとのずれの幅（水面が z=0）
TIDE_K = (0.52, 0.57, 0.43)          # 藻の帯の色の倍率


# ---------------------------------------------------------------- 積み方
def tetrapod():
    """中心が原点、1 本の腕が真上。(頂点, 面, 滑らかにする面の数)"""
    prof, n = ((0.36, 0.0), (0.262, 0.88), (0.245, 0.95), (0.195, 1.0)), 20
    verts, smooth, caps = [], [], []
    dirs = [Vector((0, 0, 1))] + [Vector((math.cos(a) * 0.943, math.sin(a) * 0.943, -0.333)) for a in (0, 2 * math.pi / 3, 4 * math.pi / 3)]
    for ax in dirs:
        q, b = Vector((0, 0, 1)).rotation_difference(ax), len(verts)
        for r, h in prof:
            verts += [q @ Vector((r * ARM * math.cos(2 * math.pi * i / n), r * ARM * math.sin(2 * math.pi * i / n), h * ARM)) for i in range(n)]
        for j in range(len(prof) - 1):
            smooth += [(b + j * n + i, b + j * n + (i + 1) % n, b + (j + 1) * n + (i + 1) % n, b + (j + 1) * n + i) for i in range(n)]
        caps.append(tuple(b + (len(prof) - 1) * n + i for i in range(n)))
    return verts, smooth + caps, len(smooth)


def _put(rnd, t, d, dist):
    """上の段の 1 個と、その下の段の 1 個。(t, d, z, yaw, tilt, tilt_dir, 明るさ, 上の段か)"""
    k = (dist - D0) / (D1 - D0)
    env = (H + TOP_OVER) * (1 - k) + FOOT * k
    tilt, yaw = math.radians(rnd.uniform(*TILT)), rnd.uniform(0, 2 * math.pi / 3)
    flip = rnd.random() < 0.35      # 3 本の腕が上の物を混ぜる
    if flip:
        tilt += math.pi
    # 水際の下の段は、腕の先だけが水面に出ると黒い塊に見えるので、胴まで水面に出す
    low = (t + STEP / 2, d + 0.2 * ARM - 0.2 * k, env - (1.50 - 0.35 * k) * ARM, rnd.uniform(0, 2), rnd.uniform(0, 0.6), rnd.uniform(0, 6.28), UNDER_TONE, False)
    return (t + rnd.uniform(-JITTER, JITTER), d + rnd.uniform(-JITTER, JITTER) * 0.7,
            env - ARM * (0.78 if flip else math.cos(tilt)) + rnd.uniform(-0.12, 0.12), yaw, tilt, rnd.uniform(0, 2 * math.pi), rnd.uniform(0.90, 1.08), True), low


def straight(side):
    rnd, out = random.Random(f"amid{side}"), []
    for row in range(ROWS):
        dist = D0 + (D1 - D0) * row / (ROWS - 1)
        for i in range(COLS):
            out += _put(rnd, -HALF + (i + (0.25 if row % 2 else 0.75)) * STEP, dist, dist)
    return out


def fan(side, g):
    """出角の升へ張り出す 45 度ぶん。g は張り出す t の向き"""
    rnd, out = random.Random(f"a{'ep' if (g > 0) == (side in 'SN') else 'em'}{side}"), []
    for row in range(ROWS):
        dist = D0 + (D1 - D0) * row / (ROWS - 1)
        n = max(1, round(dist * math.pi / 4 / STEP))
        for i in range(n):
            a = (i + 0.5) / n * math.pi / 4
            up, low = _put(rnd, g * (HALF + dist * math.sin(a)), dist * math.cos(a), dist)
            u, d = g * low[0] - HALF, low[1]
            pull = min(1.0, FAN_LOW / math.hypot(u, d))     # 下の段の腕の先だけが沖へ出ないよう、角へ寄せる
            out += [up, (g * (HALF + u * pull), d * pull, *low[2:])]
    return out


def _world(side):
    ox, oy = quay.OUT[side]
    return (lambda t, d: (t, oy * (d - HALF))) if oy else (lambda t, d: (ox * (d - HALF), t))


def place(block, side, g, shape):
    """升の中の位置（Vector）と、回した頂点。天端の上や中に腕が入る物は、向きを少し変え、残りは水の側へ離す"""
    t, d, z, yaw, tilt, td, *_ = block
    ox, oy = quay.OUT[side]
    world = _world(side)
    tilted = Matrix.Rotation(tilt, 3, Vector((math.cos(td), math.sin(td), 0)))

    def turned(extra):
        rot = tilted @ Matrix.Rotation(yaw + extra + math.atan2(oy, ox), 3, "Z")
        return [rot @ v for v in shape]

    def into(vs):
        """天端（出角では角まで続く）へ入る深さ"""
        worst = -9.0
        for v in vs:
            dd = d + v.x * ox + v.y * oy - DEPTH
            along = v.x if oy else v.y
            far = g * (t + along) - HALF - DEPTH if g else -99.0
            worst = max(worst, -max(dd, far))
        return worst

    best = turned(0)
    depth = into(best)
    if depth > TOUCH:
        for q in sorted(range(-60, 61, 6), key=abs):
            vs = turned(math.radians(q))
            e = into(vs)
            if e < depth - 0.02:
                best, depth = vs, e
            if depth <= TOUCH:
                break
    push = max(0.0, depth - TOUCH)
    corner = g and g * t > HALF     # 角では斜めに離す
    x, y = world(t + (g * push if corner else 0), d + push)
    return Vector((x, y, z)), best


def snow_amount(block, g, key):
    """1 個の雪の濃さ（0〜1）。天端から離れるほど薄く、1 個ずつ少し変える"""
    t, d = max(0.0, g * block[0] - HALF) if g else 0.0, block[1]
    k = (math.hypot(t, d) - D0) / (D1 - D0)
    base = float(np.interp(k, np.linspace(0, 1, ROWS), SNOW_ROWS))
    return base * random.Random(f"snow{key}").uniform(0.75, 1.0) * (1.0 if block[7] else SNOW_LOW)


# ---------------------------------------------------------------- 材質
def block_material(snow):
    """乾いた灰から水際の濡れた濃い灰へ。物の色（ob.color）で 1 個ずつ変える: RGB 模様のずれ、A 明るさ。
    雪の濃さは物の番号（pass_index。百分率）で渡す"""
    name = "ami_wave_block" + ("_snow" if snow else "")
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    bsdf = N["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.92

    def math_node(op, a, b=None):
        n = N.new("ShaderNodeMath")
        n.operation = op
        for s, v in zip(n.inputs, (a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                s.default_value = v
            else:
                L.new(v, s)
        return n.outputs[0]

    def ramp01(v, lo, hi):
        n = N.new("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP"
        L.new(v, n.inputs["Value"])
        n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = lo, hi
        return n.outputs["Result"]

    geo, info, tc = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeObjectInfo"), N.new("ShaderNodeTexCoord")
    pos, nor = N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Position"], pos.inputs[0])
    L.new(geo.outputs["Normal"], nor.inputs[0])
    shift, at = N.new("ShaderNodeVectorMath"), N.new("ShaderNodeVectorMath")
    shift.operation, at.operation = "SCALE", "ADD"
    L.new(info.outputs["Color"], shift.inputs[0])
    shift.inputs["Scale"].default_value = 37.0
    L.new(tc.outputs["Object"], at.inputs[0])
    L.new(shift.outputs[0], at.inputs[1])
    noise = N.new("ShaderNodeTexNoise")
    L.new(at.outputs[0], noise.inputs["Vector"])
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 1.1, 3.0
    blot = noise.outputs[0]
    # 高さの色。境は模様で少し揺らす
    z = math_node("ADD", pos.outputs["Z"], math_node("MULTIPLY", math_node("SUBTRACT", blot, 0.5), 0.9))
    r = N.new("ShaderNodeValToRGB")
    L.new(math_node("DIVIDE", z, 2.5), r.inputs[0])
    e = r.color_ramp.elements
    e[0].position, e[0].color = 0.06, (0.190, 0.198, 0.182, 1)
    e[1].position, e[1].color = 0.78, (0.470, 0.464, 0.446, 1)
    mid = e.new(0.34)
    mid.color = (0.350, 0.349, 0.331, 1)
    ao = N.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = 1.3
    shade = math_node("ADD", 0.50, math_node("MULTIPLY", ao.outputs["AO"], 0.53))
    grain = math_node("ADD", 0.93, math_node("MULTIPLY", blot, 0.14))
    tone = math_node("MULTIPLY", math_node("MULTIPLY", shade, grain), info.outputs["Alpha"])
    speck = N.new("ShaderNodeTexNoise")            # 骨材の粒（弱め。#1758）
    L.new(at.outputs[0], speck.inputs["Vector"])
    speck.inputs["Scale"].default_value, speck.inputs["Detail"].default_value = SPECK_SCALE, 1.0
    tone = math_node("MULTIPLY", tone, math_node("ADD", 1.0 - SPECK / 2, math_node("MULTIPLY", speck.outputs[0], SPECK)))
    col = N.new("ShaderNodeVectorMath")
    col.operation = "SCALE"
    L.new(r.outputs[0], col.inputs[0])
    L.new(tone, col.inputs["Scale"])
    # 水際の藻の帯（#1758）。上の端はブロックごとに高さをずらし、模様で少し揺らす（1 本の線にしない）
    rnd = N.new("ShaderNodeSeparateColor")
    L.new(info.outputs["Color"], rnd.inputs[0])
    top = math_node("ADD", TIDE_Z, math_node("MULTIPLY", math_node("SUBTRACT", rnd.outputs[1], 0.5), TIDE_JITTER))
    top = math_node("ADD", top, math_node("MULTIPLY", math_node("SUBTRACT", blot, 0.5), 0.5))
    green = math_node("SUBTRACT", 1.0, ramp01(math_node("SUBTRACT", pos.outputs["Z"], top), -0.12, 0.12))
    tide, mix_tide = N.new("ShaderNodeVectorMath"), N.new("ShaderNodeMix")
    tide.operation = "MULTIPLY"
    L.new(col.outputs[0], tide.inputs[0])
    tide.inputs[1].default_value = TIDE_K
    mix_tide.data_type = "VECTOR"
    L.new(green, mix_tide.inputs[0])
    L.new(col.outputs[0], mix_tide.inputs[4])
    L.new(tide.outputs[0], mix_tide.inputs[5])
    col = mix_tide
    col_out = mix_tide.outputs[1]
    if not snow:
        L.new(col_out, bsdf.inputs["Base Color"])
        return m
    # 雪: 上を向いた面の、天端に近い高い所だけに、まだらに載せる。腕が丸ごと白くなると、並べたときに同じ形のくり返しに見える
    fine = N.new("ShaderNodeTexNoise")
    L.new(at.outputs[0], fine.inputs["Vector"])
    fine.inputs["Scale"].default_value, fine.inputs["Detail"].default_value = 2.4, 2.0
    ragged = math_node("SUBTRACT", fine.outputs[0], 0.5)
    up = ramp01(math_node("ADD", nor.outputs["Z"], math_node("MULTIPLY", ragged, 1.1)), 0.62, 0.90)
    high = ramp01(math_node("ADD", pos.outputs["Z"], math_node("MULTIPLY", ragged, 1.2)), *SNOW_Z)
    amount = math_node("MULTIPLY", math_node("MULTIPLY", up, high), math_node("DIVIDE", info.outputs["Object Index"], 100.0))
    src = snow.node_tree.nodes
    pair = [q.color for q in next(n for n in src if n.type == "VALTORGB").color_ramp.elements]
    white = tuple((pair[0][i] + pair[-1][i]) / 2 for i in range(3))
    cover = N.new("ShaderNodeBsdfPrincipled")
    cover.inputs["Base Color"].default_value = (*white, 1)
    cover.inputs["Roughness"].default_value = 0.9
    cover.inputs["Emission Color"].default_value = (*white, 1)
    cover.inputs["Emission Strength"].default_value = 0.15
    mix = N.new("ShaderNodeMixShader")
    L.new(col_out, bsdf.inputs["Base Color"])
    L.new(amount, mix.inputs[0])
    L.new(bsdf.outputs[0], mix.inputs[1])
    L.new(cover.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], N["Material Output"].inputs["Surface"])
    return m


def _id_material(k):
    m = bpy.data.materials.get(f"ami_wave_id_{k}")
    if not m:
        m = bpy.data.materials.new(f"ami_wave_id_{k}")
        m.use_nodes = True
        N = m.node_tree.nodes
        em, v = N.new("ShaderNodeEmission"), k * 2 / 255
        v = v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
        em.inputs[0].default_value = (v, v, v, 1)
        m.node_tree.links.new(em.outputs[0], N["Material Output"].inputs["Surface"])
    return m


# ---------------------------------------------------------------- セル
def _cap(side, g, top):
    """天端と壁。隣の升まで続け、端の版では角を曲げる"""
    world, far, p = _world(side), 3 * HALF, quay.PAD
    if g:
        pts = [(-g * far, -p), (g * (HALF - p), -p), (g * (HALF - p), -far), (g * (HALF + DEPTH), -far), (g * (HALF + DEPTH), DEPTH), (-g * far, DEPTH)]
    else:
        pts = [(-far, -p), (far, -p), (far, DEPTH), (-far, DEPTH)]
    xy = [world(*q) for q in pts]
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(xy, xy[1:] + xy[:1])) < 0:
        xy.reverse()
    n = len(xy)
    cap = C.mesh_object("cap", [(x, y, z) for z in (0.0, H) for x, y in xy],
                        [tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], top)
    cap.data.materials.append(quay.wall_material(0.0, tide=False))
    for f in cap.data.polygons:
        f.material_index = 0 if f.normal.z > 0.9 else 1
    return cap


def _add_block(center, verts, faces, smooth, block, mat, key):
    ob = C.mesh_object("block", verts, faces, mat)
    ob.location = center
    for f in ob.data.polygons:
        f.use_smooth = f.index < smooth
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, -0.03 - center.z), plane_no=(0, 0, 1), clear_inner=True)
    bm.to_mesh(ob.data)
    bm.free()
    rnd = random.Random(key)
    ob.color = (1.0 if block[7] else 0.45, rnd.random(), rnd.random(), block[6])
    return ob


def _own_masks(side, g):
    """(天端を出してよい画素, 坂の画素)。坂は、端の版では角の坂の半分も入る"""
    world, (ox, oy) = _world(side), quay.OUT[side]

    def mark(mask, t, d, z):
        x, y = world(t, d)
        u = (CELL / 2 + (x + y) * 6.4 * SCALE).astype(int)
        v = (quay.CY + (x - y) * 3.2 * SCALE - z * 16 * SCALE / H).astype(int)
        mask[v, u] = True

    under = _ground_mask(lambda x, y: H * (1 - ((x * ox + y * oy) + HALF) / C.TILE), cy=quay.CY)
    dia = _ground_mask(None, cy=quay.CY - quay.LIFT)
    if g:
        a, k = np.meshgrid(np.linspace(0, math.pi / 4, 200 * SCALE), np.linspace(0, 1, 300 * SCALE))
        r = k * (10.2 - 0.9 * np.sin(2 * a))    # 水際の弧は、角の草が隠れるぎりぎりまで引いて、外の縁をブロックの形にする
        mark(under, g * (HALF + r * np.sin(a)), r * np.cos(a), H * np.maximum(0, 1 - r / 10))
        u, v = np.meshgrid(np.linspace(0, 1, 90 * SCALE), np.linspace(0, 1, 90 * SCALE))
        mark(dia, g * (HALF + u * v * DEPTH), u * DEPTH, np.full_like(u, H))
    if side in "SE":   # 本体の地面は描画の菱形より 1.5px 下なので、水の側の縁を延ばす
        base = under.copy()
        for k in range(1, 2 * SCALE + 1):
            under |= np.roll(base, k, 0)
    return dia, under


def draw_cell(name, layout, g, season, snow_material):
    """1 つの向きのセル（RGBA。アルファは 0 か 255）"""
    side = SIDES[layout]
    scene, world = bpy.context.scene, _world(side)
    C.clear_models()
    snow = snow_material() if season else None
    objs = [(_cap(side, g, snow or quay.top_material(name, layout, side)), 1)]
    shape, faces, smooth = tetrapod()
    mat = block_material(snow)
    # (積み方, 辺, 張り出す向き, ずらし, 自分の物か)
    mine, along = straight(side), Vector((*world(1, HALF), 0))
    groups = [(mine, side, 0, along * 0, True)]
    groups += [(mine, side, 0, along * C.TILE * s, False) for s in (-1, 1) if s != g]
    if g:
        groups.append((fan(side, g), side, g, along * 0, True))
        ox, oy = quay.OUT[side]
        near = next(s for s in SIDES if quay.OUT[s] == (round(along.x * g), round(along.y * g)))   # 角の向こうの辺
        ng = 1 if (ox + oy) > 0 else -1     # 向こうの辺から見た、この角の向き
        off = along * C.TILE * g - Vector((ox, oy, 0)) * C.TILE
        groups += [(straight(near), near, 0, off, False), (fan(near, ng), near, ng, off, False)]
    depth_of, own_ids, upper = np.full(128, -99.0), np.zeros(128, bool), np.zeros(128, bool)
    k = 2
    for blocks, s, sg, off, own in groups:
        for i, b in enumerate(blocks):
            c, vs = place(b, s, sg, shape)
            c = c + off
            if not own and max(abs(c.x), abs(c.y)) > HALF + (2.4 if g == 0 else 10) + ARM:
                continue
            ob = _add_block(c, vs, faces, smooth, b, mat, f"{s}{sg}{i}")
            ob.pass_index = round(100 * snow_amount(b, sg, f"{s}{sg}{i}"))
            objs.append((ob, k))
            depth_of[k], own_ids[k], upper[k] = c.x - c.y + c.z * 0.8, own, b[7]
            k += 1
    keep = scene.eevee.taa_render_samples, scene.render.filter_size, scene.render.dither_intensity
    cell = f"{name}_{layout}{'_snow' if season else ''}"
    scene.eevee.taa_render_samples = 48
    img = R.load_rgba8(render_cell(cell)).copy()
    for ob, n in objs:   # どの画素がどのブロックか
        for s in ob.material_slots:
            s.material = _id_material(n)
    scene.eevee.taa_render_samples, scene.render.filter_size, scene.render.dither_intensity = 1, 0.0, 0.0
    raw = R.load_rgba8(render_cell(cell + "_id"))
    scene.eevee.taa_render_samples, scene.render.filter_size, scene.render.dither_intensity = keep
    ids = np.where(raw[..., 3] >= 128, np.round(raw[..., 0] / 2).astype(int), 0)

    dia, under = _own_masks(side, g)
    seen = img[..., 3] > 0
    out_ok = own_ids[ids]
    if side in "SE":    # 下の段は、隣の升（岸壁の停留所のこともある）の天端と壁の上へは出さない
        dx, dy = round(along.x * 64 * SCALE), round((along.x - along.y) * 32 * SCALE)
        for s in {-1, 1} - {g}:
            face = np.roll(_ground_mask(None, cy=quay.CY - quay.LIFT), (s * dy, s * (dx or 64 * SCALE)), (0, 1))
            out_ok &= upper[ids] | ~spread_rows(face, down=quay.LIFT + 2 * SCALE)
    block = (ids >= 2) & seen & (under | out_ok)
    cap = (ids == 1) & seen & (dia | under)
    rgb = img[..., :3].astype(float)
    depth, edge = depth_of[ids], np.zeros(ids.shape, bool)
    for ax, s in ((0, 1), (0, -1), (1, 1), (1, -1)):    # 1 個ずつに分かれて見えるよう、奥の側の縁を 1 画素落とす
        o = np.roll(ids, s, ax)
        edge |= block & upper[ids] & upper[o] & (o != ids) & (np.roll(depth, s, ax) > depth)
    rgb[edge] *= LINE
    out = np.zeros((CELL, CELL, 4), np.uint8)
    out[under] = (*GAP, 255)
    mask = block | cap
    for t in (-HALF, HALF):   # 天端の角の先に残る暗い点を消す（隣の絵が塗る）
        x, y = world(t, 0)
        u, v = int(CELL / 2 + (x + y) * 6.4 * SCALE), int(quay.CY + (x - y) * 3.2 * SCALE - quay.LIFT)
        spot = np.zeros_like(mask)
        spot[v - 3 * SCALE:v + 4 * SCALE, u - 3 * SCALE:u + 3 * SCALE] = True
        out[spot & ~mask] = 0
    out[mask, :3] = np.clip(rgb[mask], 0, 255).astype(np.uint8)
    out[mask, 3] = 255
    _drop_crumbs(out)
    return out


def _drop_crumbs(cell):
    """本体から離れた数画素のかたまり（天端の角の先に残り、隣の地面の上に浮く。#1666）を消す"""
    left = set(zip(*(a.tolist() for a in np.nonzero(cell[..., 3]))))
    while left:
        stack = [left.pop()]
        blob = []
        while stack:
            v, u = stack.pop()
            blob.append((v, u))
            near = [(v + dv, u + du) for dv in (-1, 0, 1) for du in (-1, 0, 1) if (v + dv, u + du) in left]
            left.difference_update(near)
            stack += near
        if len(blob) < CRUMB * SCALE * SCALE:
            cell[tuple(zip(*blob))] = 0


def sheet(name, version, snow):
    """列 0..3 = layout（水が南・東・北・西）、行 0・1 = 夏・雪。列 4 はアイコンとカーソル（icons.py が書く）"""
    C.set_anchor(quay.CY)
    out = np.zeros((2 * CELL, 5 * CELL, 4), np.uint8)
    for season in (0, 1):
        for layout, g in enumerate(AHEAD[version]):
            out[season * CELL:(season + 1) * CELL, layout * CELL:(layout + 1) * CELL] = draw_cell(name, layout, g, season, snow)
    rgb, _ = R.finalize(out)
    R.save_rgb(R.sheet_path(f"{name}.png"), rgb)
