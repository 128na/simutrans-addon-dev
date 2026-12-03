"""種（最初の look.blend を作る。1 回だけ流す）:

  D:/bin/blender/blender.exe -b --factory-startup --python-exit-code 1 --python addons/ami/v2lab/seed_look.py

look.blend は人が触るファイル（材質・光・描画の質）。これを流し直すと人の変更が消えるので、
look.blend が有るときは止まる（作り直すときは look.blend を消してから流す）。
色は今の AMI の在来線（ami_rail_ballast）に近い値から始める。
模様はタイルの 1 辺を周期にする（ノードのグループ v2_tile_coord。タイルの辺でつながる。way-addon.md の 2 章）。
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

if os.path.exists(C.LOOK_BLEND):
    raise SystemExit(f"{C.LOOK_BLEND} が有る。作り直すなら消してから流す（人の変更が消える）")

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def tile_coord_group():
    """物の座標（線路の向きが x）を、x がタイルの 1 辺で一周する 4D の座標に直すノードのグループ。
    出力 Vector（円の上の x・y と、線路の横の y）と W（高さ z）を Noise の 4D に渡すと、模様がタイルの辺でつながる"""
    g = bpy.data.node_groups.new("v2_tile_coord", "ShaderNodeTree")
    g.interface.new_socket("Vector", in_out="OUTPUT", socket_type="NodeSocketVector")
    g.interface.new_socket("W", in_out="OUTPUT", socket_type="NodeSocketFloat")
    n, lk = g.nodes, g.links
    tc = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ")
    lk.new(tc.outputs["Object"], sep.inputs[0])
    theta = n.new("ShaderNodeMath")
    theta.operation = "MULTIPLY"
    theta.inputs[1].default_value = 2 * math.pi / C.TILE_M
    lk.new(sep.outputs["X"], theta.inputs[0])
    r = C.TILE_M / (2 * math.pi)  # 円の半径（線路の向きの模様の大きさを、ほぼそのまま保つ）
    cos = n.new("ShaderNodeMath")
    cos.operation = "COSINE"
    sin = n.new("ShaderNodeMath")
    sin.operation = "SINE"
    lk.new(theta.outputs[0], cos.inputs[0])
    lk.new(theta.outputs[0], sin.inputs[0])
    rc = n.new("ShaderNodeMath")
    rc.operation = "MULTIPLY"
    rc.inputs[1].default_value = r
    rs = n.new("ShaderNodeMath")
    rs.operation = "MULTIPLY"
    rs.inputs[1].default_value = r
    lk.new(cos.outputs[0], rc.inputs[0])
    lk.new(sin.outputs[0], rs.inputs[0])
    comb = n.new("ShaderNodeCombineXYZ")
    lk.new(rc.outputs[0], comb.inputs["X"])
    lk.new(rs.outputs[0], comb.inputs["Y"])
    lk.new(sep.outputs["Y"], comb.inputs["Z"])
    out = n.new("NodeGroupOutput")
    lk.new(comb.outputs[0], out.inputs["Vector"])
    lk.new(sep.outputs["Z"], out.inputs["W"])
    return g


TILE_COORD = tile_coord_group()


def grain_material(name, dark, light, scale, rough=0.9, contrast=(0.35, 0.65), bump=0.0):
    """2 色のまだら（周期の合う 4D の Noise）。scale は 1m あたりの模様の細かさ"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    n, lk = nt.nodes, nt.links
    bsdf = n["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    grp = n.new("ShaderNodeGroup")
    grp.node_tree = TILE_COORD
    grp.location = (-900, 0)
    noise = n.new("ShaderNodeTexNoise")
    noise.noise_dimensions = "4D"
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 2.0
    noise.location = (-650, 0)
    lk.new(grp.outputs["Vector"], noise.inputs["Vector"])
    lk.new(grp.outputs["W"], noise.inputs["W"])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.location = (-400, 0)
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = contrast
    ramp.color_ramp.elements[0].color = (*dark, 1)
    ramp.color_ramp.elements[1].color = (*light, 1)
    lk.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    lk.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    if bump > 0:
        b = n.new("ShaderNodeBump")
        b.location = (-200, -250)
        b.inputs["Strength"].default_value = bump
        lk.new(noise.outputs["Fac"], b.inputs["Height"])
        lk.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def plain_material(name, rgb, rough=0.6, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    return m


# 材質の枠（名前は common.MATERIALS。shape.py が名前で引く）。色は線形の値
grain_material("v2_ballast", (0.12, 0.11, 0.10), (0.36, 0.34, 0.31), scale=6.0, bump=0.3)
grain_material("v2_ballast_side", (0.10, 0.09, 0.08), (0.30, 0.28, 0.26), scale=6.0, bump=0.3)
grain_material("v2_sleeper", (0.55, 0.54, 0.52), (0.68, 0.67, 0.65), scale=3.0, rough=0.8)
plain_material("v2_rail_head", (0.80, 0.80, 0.82), rough=0.35, metal=0.9)
plain_material("v2_rail_side", (0.28, 0.17, 0.11), rough=0.8)

# 光（今の AMI の core.setup_scene と同じ向き: 画面の左上から）
sun_d = bpy.data.lights.new("sun", "SUN")
sun_d.energy = 2.2
sun_d.angle = math.radians(2)
sun = bpy.data.objects.new("sun", sun_d)
sun.rotation_euler = (math.radians(50), 0, math.radians(-45))
scene.collection.objects.link(sun)

world = bpy.data.worlds.new("world")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.45, 0.47, 0.5, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.55
scene.world = world

# 描画の質（人が触ってよい）。エンジン・サンプル数・filter_size
r = scene.render
r.engine = "BLENDER_EEVEE_NEXT"
r.filter_size = 1.0
scene.eevee.taa_render_samples = 16

# 形の見本（GEN）を入れておく（開いたときに形が見える。描くたびに作り直す）
import shape  # noqa: E402

shape.build("ew")

bpy.ops.wm.save_as_mainfile(filepath=C.LOOK_BLEND, compress=True)
print(f"[seed_look] {C.LOOK_BLEND} を作った")
