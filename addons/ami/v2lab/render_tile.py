"""描く（Blender の中で流す）: look.blend の見た目で、セルを SUPER 倍の大きさで描く。

  blender -b addons/ami/v2lab/look.blend --python-exit-code 1 --python addons/ami/v2lab/render_tile.py -- [--flat]

開いている Blender のテキストエディタから流してもよい（その時の、保存していない見た目で描く）。

持ち分（v2lab/README.md の「持ち分」）:
- 形は shape.py が GEN に作り直す。
- 見た目（材質・光・描画エンジン・サンプル数・filter_size）は look.blend のまま使う。
- ゲームの決まり（カメラ・解像度・基準点・透明の背景・出力の形式・色の変換）は、ここで毎回かけ直す。
  .blend でカメラを動かしても、絵の位置は変わらない。

出力（v2lab/work/raw/）: <セル>[_snow].png（レールのほかの全部）と <セル>_thin.png（細い部品だけ。ほかの物は holdout にして影は残す）。
look_dump.json に材質・光・描画の設定を書き出す（何を変えたかを差分で読む）。
--flat は材質を平らな色（common.FLAT_COLORS、光によらない）に替えて描く（寸法を測るとき。raw_flat/ に書く）。
"""
import importlib
import json
import math
import os
import sys
import time

import bpy
from mathutils import Vector

_here = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else None
if _here is None or not os.path.exists(os.path.join(_here, "common.py")):
    _here = os.path.dirname(bpy.data.filepath)
if _here not in sys.path:
    sys.path.insert(0, _here)

import common as C  # noqa: E402
import shape  # noqa: E402

importlib.reload(shape)  # 開いたままの Blender で流し直すとき（common は shape が読み直す）

CAM = "v2_cam"


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = a[a.index("--only") + 1] if "--only" in a else ""
    return {"flat": "--flat" in a, "only": only}


def cells_of(only):
    """--only は、セルの名前の前の部分をカンマで並べる（例: d_ は斜めの全部）。空なら全部"""
    keys = [k for k in only.split(",") if k]
    got = [c for c in C.CELLS if not keys or any(c.startswith(k) for k in keys)]
    if not got:
        raise SystemExit(f"--only {only} に当たるセルが無い（{', '.join(C.CELLS)}）")
    return got


def enforce_game_rules(scene):
    """ゲームが決める設定をかけ直す（.blend の値を上書きする）"""
    r = scene.render
    r.resolution_x = r.resolution_y = C.CELL * C.SUPER
    r.resolution_percentage = 100
    r.pixel_aspect_x = r.pixel_aspect_y = 1
    r.film_transparent = True
    r.use_border = False
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    r.image_settings.color_depth = "8"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    scene.display_settings.display_device = "sRGB"

    old = bpy.data.objects.get(CAM)
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    cd = bpy.data.cameras.get(CAM) or bpy.data.cameras.new(CAM)
    cd.type = "ORTHO"
    cd.ortho_scale = C.ORTHO_M
    cd.clip_start, cd.clip_end = 0.1, 500
    # タイルの中心（原点）を ANCHOR の画素に映す。shift はセルの幅に対する割合（+ で絵が下へ動く）
    cd.shift_x = 0.0
    cd.shift_y = (C.ANCHOR[1] - C.CELL / 2) / C.CELL
    cam = bpy.data.objects.new(CAM, cd)
    cam.rotation_euler = (math.radians(60), 0, math.radians(45))
    forward = cam.rotation_euler.to_matrix() @ Vector((0, 0, -1))
    cam.location = -forward * 150
    scene.collection.objects.link(cam)
    scene.camera = cam
    # GEN 以外の描ける物（人が置いた見本の物など）は描かない。光は残す
    for ob in scene.objects:
        if ob.type in {"MESH", "CURVE", "SURFACE", "META", "FONT"} and not any(c.name == shape.GEN for c in ob.users_collection):
            ob.hide_render = True


def flat_material(name, rgb):
    m = bpy.data.materials.get("flat_" + name) or bpy.data.materials.new("flat_" + name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb, 1)
    em.inputs["Strength"].default_value = 1.0
    nt.links.new(em.outputs[0], out.inputs[0])
    return m


def holdout_material():
    m = bpy.data.materials.get("v2_holdout") or bpy.data.materials.new("v2_holdout")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    ho = nt.nodes.new("ShaderNodeHoldout")
    nt.links.new(ho.outputs[0], out.inputs[0])
    return m


def snow_material(m):
    """雪の絵の材質。SNOW_BASES でなければそのまま"""
    if m.name not in C.SNOW_BASES:
        return m
    snow = bpy.data.materials.get(m.name + "_snow")
    if snow is None:
        raise SystemExit(f"look.blend に材質 {m.name}_snow が無い（add_materials.py で足す）")
    return snow


def swap(parts, fn):
    """部品ごとの材質の枠を fn(物, 元の材質) に替える。戻すための控えを返す"""
    saved = []
    for ob in parts:
        mats = list(ob.data.materials)
        saved.append((ob, mats))
        for i, m in enumerate(mats):
            ob.data.materials[i] = fn(ob, m)
    return saved


def restore(saved):
    for ob, mats in saved:
        for i, m in enumerate(mats):
            ob.data.materials[i] = m


def render_to(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def _sock_value(s):
    v = getattr(s, "default_value", None)
    if v is None:
        return None
    try:
        return [round(x, 4) for x in v]
    except TypeError:
        return round(v, 4) if isinstance(v, float) else v


def dump_look(scene, path):
    """材質・光・空・描画の設定をテキストに書き出す（つながっていない入力の値と、つなぎ）"""
    d = {"materials": {}, "lights": {}, "world": None, "render": {}}
    for name in C.MATERIALS:
        m = bpy.data.materials.get(name)
        if m is None:
            d["materials"][name] = None
            continue
        if not m.use_nodes:
            d["materials"][name] = {"diffuse_color": list(m.diffuse_color)}
            continue
        nodes = {}
        for n in m.node_tree.nodes:
            nodes[n.name] = {"type": n.bl_idname,
                             "inputs": {s.name: _sock_value(s) for s in n.inputs if not s.is_linked and _sock_value(s) is not None}}
        links = sorted(f"{lk.from_node.name}.{lk.from_socket.name} -> {lk.to_node.name}.{lk.to_socket.name}" for lk in m.node_tree.links)
        d["materials"][name] = {"nodes": nodes, "links": links}
    for ob in scene.objects:
        if ob.type == "LIGHT":
            L = ob.data
            d["lights"][ob.name] = {"type": L.type, "energy": round(L.energy, 4), "color": [round(x, 4) for x in L.color],
                                    "rotation_deg": [round(math.degrees(a), 2) for a in ob.rotation_euler],
                                    "angle_deg": round(math.degrees(getattr(L, "angle", 0.0)), 3),
                                    "hide_render": ob.hide_render}
    w = scene.world
    if w is not None and w.use_nodes and "Background" in w.node_tree.nodes:
        bg = w.node_tree.nodes["Background"]
        d["world"] = {"color": _sock_value(bg.inputs[0]), "strength": _sock_value(bg.inputs[1])}
    r = scene.render
    d["render"] = {"engine": r.engine, "filter_size": round(r.filter_size, 3)}
    if r.engine.startswith("BLENDER_EEVEE"):
        d["render"]["taa_render_samples"] = scene.eevee.taa_render_samples
    elif r.engine == "CYCLES":
        d["render"]["cycles_samples"] = scene.cycles.samples
    with open(path, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, sort_keys=True)


def main():
    opt = args()
    scene = bpy.context.scene
    enforce_game_rules(scene)
    sub = "raw_flat" if opt["flat"] else "raw"
    out = os.path.join(C.WORK, sub)
    os.makedirs(out, exist_ok=True)
    if not opt["flat"]:
        dump_look(scene, os.path.join(C.WORK, "look_dump.json"))
    hold = holdout_material()
    t0 = time.time()
    cells = cells_of(opt["only"])
    for cell in cells:
        parts = shape.build(cell)
        saved = None
        if opt["flat"]:
            saved = swap(parts, lambda ob, m: flat_material(m.name, C.FLAT_COLORS.get(m.name, (1, 1, 1))))
        # レールは細い部品の層だけで描く（全部の層にも描くと、覆いが半分に満たない隣の画素へ色がにじむ）
        for season in ("",) if opt["flat"] else ("", "_snow"):
            snowed = swap(parts, lambda ob, m: snow_material(m)) if season else None
            for ob in parts:
                ob.hide_render = bool(ob.get("v2_rail"))
            render_to(os.path.join(out, f"{cell}{season}.png"))
            for ob in parts:
                ob.hide_render = False
            # 細い部品だけの層: ほかの物を holdout にする（透明になるが、落とす影は残る。way-addon.md の 8.2.1）
            s2 = swap(parts, lambda ob, m: m if ob.get("v2_thin") else hold)
            render_to(os.path.join(out, f"{cell}{season}_thin.png"))
            restore(s2)
            if snowed:
                restore(snowed)
        if saved:
            restore(saved)
    print(f"[render_tile] {len(cells)} セル（{'flat' if opt['flat'] else 'look'}）を {time.time() - t0:.1f} 秒で描いた: {out}")


main()
