"""設定値・シーン・材質・形の部品（箱・掃引・経路）・基準面と部品の型・形を切る/傾ける操作（共通の描画の道具 sheetlib の一部。tools/README.md）。"""
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Callable
import json
import math
import os
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Vector

import sheet_dims
import sheet_settings
from .layout_colors import layout_rgb


ROOT = os.getcwd()  # アドオンのディレクトリ（入口はそこで動かす）

# pak128 以外の大きさ（sheet_settings.SUFFIX が空でない）は、出力先を分ける（work256・src256）。pak128 の絵・途中のセルと混ざらず、同時に描いても名前がぶつからない
# SHEET_WORK・SHEET_SRC は描き方の試し（#1319）で途中のセルとシートを分けるための上書き。指定が無ければ従来どおり
WORK = os.environ.get("SHEET_WORK") or os.path.join(ROOT, "work" + sheet_settings.SUFFIX)

SRC = os.environ.get("SHEET_SRC") or os.path.join(ROOT, "src" + sheet_settings.SUFFIX)


# アドオンが入口で登録するシートの設定（アドオンごとの値。tools/README.md）。キーは対象のシート名ではなく、描き分けの名前。
# 共通の描画が名前で引くもの: TRACK_PROFILES["new"]（トンネルの描画）、ROAD_PROFILES["street"]・["expressway"]（道路の部品の選択）
TRACK_PROFILES = {}

ROAD_PROFILES = {}

# 描き分けの辞書（TRACK_PROFILES・ROAD_PROFILES の値）に書けるキー。描く側（sheetlib.py の track_sheet・road_sheet・tunnel_sheet など）が
# 読むキーの全部で、読むキーを足すときはここにも足す。綴りの違うキーは黙って既定値になるので、check_profile_keys で止める
TRACK_PROFILE_KEYS = frozenset("""
    anchor
    badge
    bake_walls
    band
    bed_fills
    body_inset
    bridge_dress
    cell_fills
    close
    cull_diag_wall_ends
    curve_cells
    curve_end_stubs
    cy
    datums
    diag_curve_cells
    diag_curves
    diag_replace
    diag_widths
    elev_body
    floor_skirt
    end_from_edge
    ex_proto
    ex_switches
    fill_back_band
    front_row
    groups
    junction_no_shadow
    label
    lower
    mat_skin
    cat_mast
    mono_gate
    mono_gate_ends
    only
    parts
    pier_box
    piers
    ramp_body_under_base
    replace
    rise
    sheet
    skin
    snow
    fill_open
    snow_groups
    snow_skin
    solid
    spill
    starts
    switches
    tall_pad
    track_parts
    wall_icon_keep
    wall_label
    wall_only
    wall_sheet
    wall_corners_drop
    wall_stubs_keep_side
    wall_stubs_min
    wall_foot
    walls
    write_walls""".split())

ROAD_PROFILE_KEYS = frozenset("""
    bake_walls
    band
    base_mat
    body_d
    body_inset
    body_mat
    bridge
    bridge_dress
    center
    corner_arcs
    curve
    curve_cells
    drive_left
    edge_line
    elev_body
    elevated
    ex_switches
    expressway
    front_row
    groups
    label
    lane_line
    lower
    mat_skin
    median_near
    only
    open_cross
    open_tee
    parts
    paved_edge
    pier_box
    piers
    prefix
    priority_cross
    rise
    road_curb
    sheet
    skin
    snow_recess
    snow_skin
    solid
    starts
    strip
    style
    surface_trial
    switch_diag
    switch_ruts
    switches
    wall_foot
    wall_label
    wall_only
    wall_sheet
    walls
    write_walls""".split())


def check_profile_keys():
    """登録した描き分けの全部に、知らないキー（TRACK_PROFILE_KEYS・ROAD_PROFILE_KEYS に無いもの）があれば止める。
    アドオンの入口が登録の後に呼び、track_sheet・road_sheet も描く前に呼ぶ（入口の後で足した描き分けのため）"""
    bad = [f"{table}[{name!r}]: {' '.join(sorted(set(prof) - allowed))}"
           for table, profiles, allowed in (("TRACK_PROFILES", TRACK_PROFILES, TRACK_PROFILE_KEYS),
                                            ("ROAD_PROFILES", ROAD_PROFILES, ROAD_PROFILE_KEYS))
           for name, prof in profiles.items() if set(prof) - allowed]
    if bad:
        raise SystemExit("[profile] 知らないキー（綴りを確かめる。新しいキーは sheetlib/core.py の一覧にも足す）:\n  " + "\n  ".join(bad))
    for name, prof in TRACK_PROFILES.items():
        widths = prof.get("diag_widths", {})
        if set(widths) - {"gauge", "bed"} or any(not isinstance(v, (int, float)) or not v > 0 for v in widths.values()):
            raise SystemExit(f"[profile] TRACK_PROFILES[{name!r}] の diag_widths は gauge・bed の正の倍率: {widths}")
    sheet_dims.check()  # 寸法の設定の知らないキー（この時点で、描き分けの登録までの寸法は読み終わっている）


def baked_walls(prof):
    """描き分けのキー "bake_walls" が真のとき、track_sheet・road_sheet が使う。壁を way-object に分ける描き分け（wall_sheet）を写して、壁を way の絵に両側とも焼き込む版（欄干）にする。元の辞書は変えない。
    高架で手前の壁を車両の前に描くには、呼ぶ側で front_row（sheet_rows.WAY_FRONT_ROW）を足す。無ければ奥の絵に重なる。
    橋には front_row を足さない（橋の dat は手前の絵を持たず、雪の行が 4 行下に固定なので、雪の絵がずれる）"""
    prof = {k: v for k, v in prof.items() if k not in ("wall_sheet", "write_walls", "wall_only")}
    prof["walls"] = "both"
    if "groups" in prof and "wall" not in prof["groups"]:  # groups を省いた描き分けは、全部のまとまりを描く
        prof["groups"] = prof["groups"] + ("wall",)
    return prof


# pak の大きさ（sheet_settings.PAK_SIZE。既定は pak128）に対する倍率。画素で書いた値（pak128 で測ったもの）には SCALE を掛ける。
# SCALE が 1 のとき、この倍率を掛けた式は掛けない式と同じ値（整数の 1 を掛けるだけ）なので、pak128 の絵は変わらない
SCALE = sheet_settings.SCALE

CELL = 256 * SCALE              # 1セルの画素数（iss と同じ。pak128 で 256）

TILE = 10.0                     # Blender上のタイル1辺

# タイル菱形が 128x64px（pak128。SCALE 倍）になる正投影の幅（CELL = タイル対角線2本分）
ORTHO = 2 * TILE * math.sqrt(2)

PX_PER_UNIT = CELL / ORTHO

# 高さ1段 = 16px（pak128。SCALE 倍）。Z方向は sin60° 倍で画面に映る。世界の単位での高さは大きさによらない
H = 16 * SCALE / (PX_PER_UNIT * math.sin(math.radians(60)))


TRANSPARENT = (231, 255, 255)   # #E7FFFF

ALPHA_THRESHOLD = 25            # iss と同じ: これ未満は透過色にする

# 細い部品（Part.thin）を、高さのある部品の層で残す不透明度（これ以上覆われた画素を不透明にする。cells.render_layers）
THIN_ALPHA = 128

# 特殊色（Simutrans 本体 descriptor/image.cc の rgbtab と同じ順）。makeobj は RGB が完全に一致した画素だけを特殊色にする
def _hex(*v):
    return [((x >> 16) & 255, (x >> 8) & 255, x & 255) for x in v]


SPECIAL = {
    # プレーヤーカラー（会社の色に置き換わる）。8段階の明るさ
    "player1": _hex(0x244B67, 0x395E7C, 0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xB0D2FF),
    "player2": _hex(0x7B5803, 0x8E6F04, 0xA18605, 0xB49D07, 0xC6B408, 0xD9CB0A, 0xECE20B, 0xFFF90D),
    # 夜に光る色
    "window_dark": _hex(0x57656F),    # 暗い窓。夜は黄色っぽく光る
    "window_light": _hex(0x7F9BF1),   # 明るい窓。夜は青っぽく光る
    "light_yellow": _hex(0xFFFF53),
    "light_red": _hex(0xFF211D),
    "light_green": _hex(0x01DD01),
    "grey1": _hex(0x6B6B6B),          # 夜も暗くならない灰色（メニュー用）
    "grey2": _hex(0x9B9B9B),
    "grey3": _hex(0xB3B3B3),
    "grey4": _hex(0xC9C9C9),
    "grey5": _hex(0xDFDFDF),
    "light_white": _hex(0xE3E3FF),    # 昼はほぼ白、夜は黄色っぽく光る
    "window_lit1": _hex(0xC1B1D1),    # 窓。夜は黄色く光る
    "window_lit2": _hex(0x4D4D4D),    # 窓。夜は黄色く光る
    "light_purple": _hex(0xFF017F),
    "light_blue": _hex(0x0101FF),
}

# 影の材質の印（material の special に渡す）。特殊色ではなく、make_sheet が影の見せ方（SHADOW_STYLE）に置き換える画素の印（#693）
SHADOW_MASK = "shadow"
SPECIAL_COLORS = {c for colors in SPECIAL.values() for c in colors}

assert len(SPECIAL_COLORS) == 31


# ---------------------------------------------------------------- シーン設定

EEVEE_IDS = ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE")  # 優先順。4.2〜4.5 は _NEXT、4.1 以前は BLENDER_EEVEE（5.x は BLENDER_EEVEE に戻ると見られるが未確認）


def pick_eevee(identifiers):
    """使える描画エンジンの識別子の中から EEVEE を選ぶ（EEVEE_IDS の先頭が優先）。無ければ止める"""
    for ident in EEVEE_IDS:
        if ident in identifiers:
            return ident
    raise RuntimeError(f"EEVEE の識別子が見つからない（Blender {bpy.app.version_string}、候補 {EEVEE_IDS}、この版にあるもの {sorted(identifiers)}）")


def engine_ids(render):
    """この Blender が持つ描画エンジンの識別子の集合"""
    return {e.identifier for e in render.bl_rna.properties["engine"].enum_items}


def setup_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _BOOL_CACHE.clear()  # 工場出荷状態に戻すとテンプレートのメッシュも消える（Boolean の使い回し。#557）
    _BOOL_CACHE_VERTS[0] = 0
    scene = bpy.context.scene
    r = scene.render
    r.engine = pick_eevee(engine_ids(r))
    r.resolution_x = r.resolution_y = CELL
    r.resolution_percentage = 100
    r.film_transparent = True
    r.filter_size = 1.0
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    scene.eevee.taa_render_samples = 16
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"

    world = bpy.data.worlds.new("world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.45, 0.47, 0.5, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.55
    scene.world = world

    # sis と同じ向き: 正投影・X60°・Z45°。原点がセル中央に映るように置く
    cam_data = bpy.data.cameras.new("cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ORTHO
    cam = bpy.data.objects.new("cam", cam_data)
    cam.rotation_euler = (math.radians(60), 0, math.radians(45))
    forward = cam.rotation_euler.to_matrix() @ Vector((0, 0, -1))
    cam.location = -forward * 60
    cam_data.clip_end = 200
    scene.collection.objects.link(cam)
    scene.camera = cam

    # 光は画面の左上（南西）から。左手前の面が明るく、右手前の面が暗くなる
    sun_data = bpy.data.lights.new("sun", "SUN")
    sun_data.energy = 2.2
    sun_data.angle = math.radians(2)
    sun = bpy.data.objects.new("sun", sun_data)
    sun.rotation_euler = (math.radians(50), 0, math.radians(-45))
    scene.collection.objects.link(sun)
    return scene


# 描き方の試し（#1319）。SHEET_STILL=ee3（Eevee で 3 倍）・cy3（Cycles で 3 倍。CPU・48 サンプル）。指定が無ければ使わない
STILL = os.environ.get("SHEET_STILL")
STILL_K = 3


def render_still():
    """scene.render.filepath へ色の絵を 1 枚描く。STILL が無ければ bpy.ops.render.render のまま。
    STILL があれば、今の描き方の等倍と 3 倍の 2 枚を描き、色は 3 倍を面積平均で縮めた絵、不透明度は等倍の絵から取る
    （輪郭とすき間の位置を変えない）。縮めた不透明度と等倍の差は、隣の <名前>_still.json に残す"""
    scene = bpy.context.scene
    r = scene.render
    if not STILL:
        bpy.ops.render.render(write_still=True)
        return
    if STILL not in ("ee3", "cy3"):
        raise SystemExit(f"[still] SHEET_STILL は ee3・cy3: {STILL}")
    path, size, engine, t0 = r.filepath, r.resolution_x, r.engine, time.time()
    bpy.ops.render.render(write_still=True)
    one = _pixels(path)
    big_path = path[:-4] + "_big.png"
    r.filepath = big_path
    r.resolution_x = r.resolution_y = size * STILL_K
    threads = r.threads_mode
    if STILL == "cy3":
        r.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = 48
        scene.cycles.use_denoising = False
        r.threads_mode, r.threads = "FIXED", 4
    try:
        bpy.ops.render.render(write_still=True)
    finally:
        r.engine, r.resolution_x, r.resolution_y, r.filepath, r.threads_mode = engine, size, size, path, threads
    big = _pixels(big_path)
    os.remove(big_path)
    a = big[..., 3:4]
    part = (size, STILL_K, size, STILL_K, -1)
    alpha = a.reshape(part).mean((1, 3))
    rgb = (big[..., :3] * a).reshape(part).mean((1, 3)) / np.maximum(alpha, 1e-6)
    out = one.copy()
    out[..., :3] = np.where(alpha >= 1.0, rgb, one[..., :3])
    img = bpy.data.images.new("still", size, size, alpha=True)
    img.pixels.foreach_set((out / 255).astype(np.float32).ravel())
    img.filepath_raw, img.file_format = path, "PNG"
    img.save()
    bpy.data.images.remove(img)
    on1, on3 = one[..., 3] >= ALPHA_THRESHOLD, alpha[..., 0] >= ALPHA_THRESHOLD
    with open(path[:-4] + "_still.json", "w", encoding="utf8") as f:
        json.dump({"drawn": int(on1.sum()), "gained": int((on3 & ~on1).sum()), "lost": int((on1 & ~on3).sum()),
                   "seconds": round(time.time() - t0, 2)}, f)


def _pixels(path):
    """PNG を float の 0〜255（下の行から）で読む"""
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return (px * 255).reshape(h, w, 4)


def set_anchor(tile_center_y):
    """タイル中心をセルの何px目に映すか（dat のオフセットと対応）。"""
    bpy.context.scene.camera.data.shift_y = (tile_center_y - CELL / 2) / CELL


def noisy_material(name, rgb_a, rgb_b, scale=40.0, rough=0.8, emit=0.0, spec=None, ramp=(0.35, 0.65), world=False):
    """2色をノイズで混ぜた材質（石畳・アスファルトのまだら模様）。emit は明るさの底上げ。
    ramp は色の段の位置（ノイズの値がここより下で rgb_a、上で rgb_b）。ノイズの値はほとんど 0.4〜0.6 に入るので、
    狭めるほど 2 色に分かれて粒がはっきりする（AMI の道路の路面は 0.47〜0.53。docs/records/2026-11-20_ami-road-refine-round1.md）。
    world が真なら、ノイズの座標を世界座標（Geometry の Position）にする。偽（既定）は板ごとの座標で、粒の大きさが板の大きさで変わる
    （小さな板では粒が平均されて板全体がくすむ）。world の Scale は 1 単位あたりの値（#873。docs/reference/render-tools-quirks.md の 8.2.4）"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale * SCALE  # 模様の細かさは物の座標で決まるので、pak の大きさに比例させる（呼ぶ所は掛けない。#298。SCALE 1 は同じ値）
    noise.inputs["Detail"].default_value = 2.0
    if world:
        nt.links.new(nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"], noise.inputs["Vector"])
    ramp_lo, ramp_hi = ramp
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = ramp_lo
    ramp.color_ramp.elements[0].color = (*rgb_a, 1)
    ramp.color_ramp.elements[1].position = ramp_hi
    ramp.color_ramp.elements[1].color = (*rgb_b, 1)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    if spec is not None:
        bsdf.inputs["Specular IOR Level"].default_value = spec  # 照り返し（空の色の映り込み）の強さ
    if emit:
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit
    return m


def brick_material(name, rgb, mortar, scale):
    """敷石の材質: Blender の Brick テクスチャ（物の座標。タイルをまたいでも目地がそろう）。rgb は敷石の色（もう一方の敷石は 0.85 倍）、
    mortar は目地の色、scale は Brick の Scale（AMI の歩道は 0.6 で、敷石が約 6 x 3px）"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = scale
    br.inputs["Color1"].default_value = (*rgb, 1)
    br.inputs["Color2"].default_value = (*(x * 0.85 for x in rgb), 1)
    br.inputs["Mortar"].default_value = (*mortar, 1)
    br.inputs["Mortar Size"].default_value = 0.03
    nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.9
    return m


def tiled_concrete_material(name, rgb, amp, grain, stain=0.0, stain_scale=0.35, joint=None, rough=0.8,
                            tint=None, streak=0.0, streak_scale=3.0, streak_stretch=0.12, grime=0.0, grime_z=(0.0, 1.0),
                            grime_flat=False):
    """コンクリートの面の材質（AMI の線路の基盤・高架の躯体。#78）: rgb を中心に ±amp のまだら（grain は pak128 での部品の座標 1 単位あたりの細かさ。中で SCALE を掛ける）に、
    大きなしみ（stain_scale の細かさ、最大 stain だけ暗く）を掛ける。joint=(間隔, 幅, 色の倍率) を渡すと、x・y が間隔の半分ずれた所ごとに
    縦横の暗い線を引く（タイルの辺には置かない）。
    模様はタイルの 1 辺（TILE）を周期にし、タイルの辺で必ずつながる（x・y をそれぞれ円に巻いた 4 次元のノイズ。円の半径を TILE/2π にして、
    ノイズの尺度を部品の座標と同じにする）。縦の面だけ、4 つ目の座標に高さも足し、高さ方向にも変わる（上を向いた面は x・y だけで決まり、坂の上の辺でもつながる）。座標は Object（部品の原点はどれも 0）
    汚し（ウェザリング。#154）: 既定では掛けない。
      tint: 色に掛ける倍率 (r, g, b)。素材の色味を物ごとに少しずらす
      streak: 雨だれ。縦の面だけ、縦に長い筋（横は streak_scale の細かさ、縦はその streak_stretch 倍に伸ばす）で最大 streak だけ暗くする。
        筋も x・y はタイルの 1 辺を周期にするので、タイルの辺でつながる
      grime: 地際の汚れ。高さ（Object の z）が grime_z=(下, 上) の上から下へ行くほど暗くし、下の端で 1 − grime 倍
      grime_flat: 汚れの高さを、坂を当てる前の z にする（坂で持ち上げた側の脚が薄くならず、隣の平らなタイルの半分と同じ明るさになる。#659）"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    if tint is not None:
        rgb = tuple(x * t for x, t in zip(rgb, tint))
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    bsdf = N["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(N.new("ShaderNodeTexCoord").outputs["Object"], sep.inputs["Vector"])

    def op(kind, a, b=None):
        n = N.new("ShaderNodeMath")
        n.operation = kind
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]

    rad = TILE / (2 * math.pi)
    ax, ay = (op("MULTIPLY", sep.outputs[c], 2 * math.pi / TILE) for c in ("X", "Y"))
    comb = N.new("ShaderNodeCombineXYZ")
    L.new(op("MULTIPLY", op("COSINE", ax), rad), comb.inputs["X"])
    L.new(op("MULTIPLY", op("SINE", ax), rad), comb.inputs["Y"])
    L.new(op("MULTIPLY", op("COSINE", ay), rad), comb.inputs["Z"])
    # 縦の面（橋の端の坂の躯体など）だけ、4 つ目の座標に高さ（z）を足す（足さないと縦の縞になった。#78）。重みは 1 − 2|法線の z|
    # （0 より下は 0）で、上を向いた面（平らな面と坂の面。法線の z は 0.9 より上）には足さない。坂の上の辺は隣の平らなタイルと
    # 高さが違うので、上の面に足すと模様が辺で切れる。x・y の周期は変わらない
    nsep = N.new("ShaderNodeSeparateXYZ")
    L.new(N.new("ShaderNodeNewGeometry").outputs["Normal"], nsep.inputs["Vector"])
    wz = op("MAXIMUM", op("SUBTRACT", 1.0, op("MULTIPLY", op("ABSOLUTE", nsep.outputs["Z"]), 2.0)), 0.0)
    w = op("ADD", op("MULTIPLY", op("SINE", ay), rad), op("MULTIPLY", sep.outputs["Z"], wz))

    def noise(scale, detail, w_in=None):
        n = N.new("ShaderNodeTexNoise")
        n.noise_dimensions = "4D"
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        L.new(comb.outputs["Vector"], n.inputs["Vector"])
        L.new(w if w_in is None else w_in, n.inputs["W"])
        return n.outputs["Fac"]

    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (*(x * (1 - amp) for x in rgb), 1)
    ramp.color_ramp.elements[1].position = 0.65
    ramp.color_ramp.elements[1].color = (*(x * (1 + amp) for x in rgb), 1)
    # 粒は画素の細かさで決めるので、pak の大きさに比例させる（noisy_material と同じ。呼ぶ所は掛けない。#355。SCALE 1 は同じ値）。
    # しみ・雨だれは物の大きさの模様なので掛けない（タイルに対する大きさを 128 と同じにする）。座標を円に巻いているので、
    # Scale を変えてもタイルの 1 辺の周期は変わらない
    L.new(noise(grain * SCALE, 2.0), ramp.inputs["Fac"])
    col = ramp.outputs["Color"]
    k = None  # 色に掛ける倍率（しみ・継ぎ目）
    if stain:
        # しみ: ノイズの値が 0.5 より上の所ほど暗く（0.5 で 1、0.65 で 1 − stain）
        t = op("MULTIPLY", op("MAXIMUM", op("SUBTRACT", noise(stain_scale, 1.0), 0.5), 0.0), 1 / 0.15)
        k = op("SUBTRACT", 1.0, op("MULTIPLY", op("MINIMUM", t, 1.0), stain))
    if joint:
        period, width, dark = joint

        def line(s):  # s が period の半分の奇数倍から ±width/2 に入れば 1
            f = op("FRACT", op("DIVIDE", op("ADD", s, period / 2), period))
            return op("LESS_THAN", op("MINIMUM", f, op("SUBTRACT", 1.0, f)), width / 2 / period)
        on = op("MAXIMUM", line(sep.outputs["X"]), line(sep.outputs["Y"]))
        jk = op("SUBTRACT", 1.0, op("MULTIPLY", on, 1 - dark))
        k = jk if k is None else op("MULTIPLY", k, jk)
    if streak:
        # 雨だれ: 4 つ目の座標の高さを streak_stretch 倍に縮めたノイズ（縦に長い筋）。0.5 より上の所ほど暗く（0.62 で 1 − streak）。重みは縦の面だけ（wz）
        ws = op("ADD", op("MULTIPLY", op("SINE", ay), rad), op("MULTIPLY", sep.outputs["Z"], streak_stretch))
        t = op("MINIMUM", op("MULTIPLY", op("MAXIMUM", op("SUBTRACT", noise(streak_scale, 0.0, ws), 0.5), 0.0), 1 / 0.12), 1.0)
        sk = op("SUBTRACT", 1.0, op("MULTIPLY", op("MULTIPLY", t, wz), streak))
        k = sk if k is None else op("MULTIPLY", k, sk)
    if grime:
        lo, hi = grime_z
        z = sep.outputs["Z"]
        if grime_flat:
            m[SLOPE_DZ] = True
            dz = N.new("ShaderNodeAttribute")
            dz.attribute_name = SLOPE_DZ
            z = op("SUBTRACT", z, dz.outputs["Fac"])
        g = op("MINIMUM", op("MAXIMUM", op("DIVIDE", op("SUBTRACT", hi, z), hi - lo), 0.0), 1.0)
        gk = op("SUBTRACT", 1.0, op("MULTIPLY", g, grime))
        k = gk if k is None else op("MULTIPLY", k, gk)
    if k is not None:
        mix = N.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        kc = N.new("ShaderNodeCombineColor")
        for ch in ("Red", "Green", "Blue"):
            L.new(k, kc.inputs[ch])
        L.new(col, mix.inputs["A"])
        L.new(kc.outputs["Color"], mix.inputs["B"])
        col = mix.outputs["Result"]
    L.new(col, bsdf.inputs["Base Color"])
    return m


def lattice_concrete_material(name, cell, rib, period=2.5, width=0.5, soft=0.18, amp=0.03, grain=6.0, bump=0.8, rough=0.85, weather=None, rot45=False, offset=0.0,
                              face_grain=None, side_joint=None, cap=None):  # rot45: False・True・"mirror"（下の説明）
    """法枠（格子状のリブ）つきの法面の材質（AMI の盛土。#675）。上を向いた面（傾斜面。法線の z が大きい）だけに、タイルの辺（物の座標で period の
    整数倍）に中心を置く幅 width のリブ（出っ張った枠）を置き、リブの色は rib、枠の中のブロックは cell（±amp のまだら）。period を TILE の約数
    （TILE / 4 など）にすると、タイルの辺と枠の線がそろう。リブの高さの分布を Bump の高さに入れて凹凸の陰影を付ける（出っ張りは明るく、縁に影）。
    縦の面（法線の z が小さい）は枠を置かず cell の無地（side_joint を渡すと縦目地が入る）。soft はリブの縁の幅（物の座標の単位。ぼかさないと凹凸が 1 画素の線になる）
    weather（#804。既定は掛けない）: 汚しの辞書。block（升ごとの明暗 ±）・stain（しみの暗さ）・streak（雨だれの暗さ。streak_scale・streak_stretch）。
    高さ（地際）に頼る汚し（地際の暗さ・苔）は作らない: 盛土は段に重ねられ、同じ絵がどの段にも使われて絵は接地の段を知らないので、各段の下端ごとに繰り返してしまう（#804）
    rot45（#852。斜めのセル用。"mirror" は北東-南西の帯用に枠の軸を東西に鏡にする）: 枠の軸を 45 度回し、北西-南東の帯（斜辺に沿う向き = v、横切る向き = u）に平行・垂直にする。
    period は TILE / sqrt2 を偶数で割った値（隣の斜めのタイルへのずれが升の偶数個）にする。升の番号は隣の斜めのタイルへの平行移動で変わらない形で巻く
    offset（#939。既定 0。rot45 でないときだけ）: 枠の座標に足すずれ。1 タイルの升が奇数のとき period / 2 を渡すと、タイルの辺にリブが来る
    次の 3 つ（#939 の精細化のラウンド 1。既定はどれも掛けない）は、汚しの後の色と Bump の高さに足す:
    face_grain: 升の面（上を向いた面のリブの無い所）だけの細かい粒。辞書 amp（明暗 ±）・scale（ノイズの Scale。SCALE 倍する）・bump（高さに足す量）
    side_joint: 縦の面（上を向いていない面）の縦目地。辞書 period（面に沿う水平の座標の間隔）・width（幅）・dark（暗さ）。目地は凹ませる（高さ −0.6）
    cap: 天端の帯。辞書 top（天端の高さ）・depth（天端からの帯の高さ）・color。坂を当てる前の高さ（SLOPE_DZ を引く）で、平らな面（箱の上）を除いて
    帯の色に替え、高さに 1 を足す"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    bsdf = N["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(N.new("ShaderNodeTexCoord").outputs["Object"], sep.inputs["Vector"])

    def op(kind, a, b=None, clamp=False):
        n = N.new("ShaderNodeMath")
        n.operation = kind
        n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]

    def rib_h(s):  # s の座標がリブの中心（period の整数倍）に近いほど 1。縁は soft で落とす
        f = op("FRACT", op("DIVIDE", s, period))
        d = op("MULTIPLY", op("MINIMUM", f, op("SUBTRACT", 1.0, f)), period)  # 最も近いリブの中心までの距離
        return op("MULTIPLY", op("SUBTRACT", width / 2 + soft / 2, d), 1.0 / soft, clamp=True)

    nsep = N.new("ShaderNodeSeparateXYZ")
    L.new(N.new("ShaderNodeNewGeometry").outputs["Normal"], nsep.inputs["Vector"])
    up = op("MULTIPLY", op("SUBTRACT", op("ABSOLUTE", nsep.outputs["Z"]), 0.4), 4.0, clamp=True)  # 上を向いた面だけ 1
    assert rot45 in (False, True, "mirror"), "rot45 は False・True・'mirror'"
    if rot45:   # 枠の軸: u = (x + y) / sqrt2（帯を横切る向き）、v = (x - y) / sqrt2（斜辺に沿う向き）
        sx = op("MULTIPLY", sep.outputs["X"], -1.0) if rot45 == "mirror" else sep.outputs["X"]   # 北東-南西の帯は x を鏡にして同じ式を使う
        ax = op("MULTIPLY", op("ADD", sx, sep.outputs["Y"]), math.sqrt(0.5))
        ay = op("MULTIPLY", op("SUBTRACT", sx, sep.outputs["Y"]), math.sqrt(0.5))
        _n = TILE / math.sqrt(2) / period   # 隣の斜めのタイルへのずれ（TILE / sqrt2）の升の数。偶数なら下の (iu+iv, iu-iv) の 4 巻きで境がそろう
        assert abs(_n - round(_n)) < 1e-6 and round(_n) % 2 == 0, "rot45 の period は TILE / sqrt2 を偶数で割った値"
    else:
        ax, ay = sep.outputs["X"], sep.outputs["Y"]
        if offset:
            ax, ay = op("ADD", ax, offset), op("ADD", ay, offset)
        wrap_x = max(1, round(TILE / period))
    h = op("MULTIPLY", op("MAXIMUM", rib_h(ax), rib_h(ay)), up)
    noise = N.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = grain * SCALE
    noise.inputs["Detail"].default_value = 2.0
    L.new(N.new("ShaderNodeTexCoord").outputs["Object"], noise.inputs["Vector"])
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (*(x * (1 - amp) for x in cell), 1)
    ramp.color_ramp.elements[1].position = 0.65
    ramp.color_ramp.elements[1].color = (*(x * (1 + amp) for x in cell), 1)
    L.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    w = weather or {}
    cell_col = ramp.outputs["Color"]

    def mul_color(a, k):  # 色 a にスカラー k を掛ける
        mx = N.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.blend_type = "MULTIPLY"
        mx.inputs["Factor"].default_value = 1.0
        kc = N.new("ShaderNodeCombineColor")
        for ch in ("Red", "Green", "Blue"):
            L.new(k, kc.inputs[ch])
        L.new(a, mx.inputs["A"])
        L.new(kc.outputs["Color"], mx.inputs["B"])
        return mx.outputs["Result"]

    def blot(scale, detail, lo, span, vec=None, w_in=None):  # ノイズが lo より上の所を span の幅で 0〜1 に立ち上げる
        n = N.new("ShaderNodeTexNoise")
        n.noise_dimensions = "4D" if w_in is not None else "3D"
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        if vec is not None:
            L.new(vec, n.inputs["Vector"])
        else:
            L.new(N.new("ShaderNodeTexCoord").outputs["Object"], n.inputs["Vector"])
        if w_in is not None:
            L.new(w_in, n.inputs["W"])
        return op("MULTIPLY", op("SUBTRACT", n.outputs["Fac"], lo), 1.0 / span, clamp=True)

    # 注: Geometry の法線は世界座標、sep は物の座標。盛土の絵は物を回さずに描くので同じ向き（wz・up と同じ混ぜ方）
    if w.get("block"):
        # ブロックごとの明暗のむら（#804）: 枠の升（period 四方）ごとに白色雑音で決めた倍率 1 ± block を、ブロックの色だけに掛ける。
        # 升の番号はタイルの 1 辺で巻く（隣のタイルの絵と升の並びがそろう）
        idx = N.new("ShaderNodeCombineXYZ")
        fls = [op("FLOOR", op("ADD", op("DIVIDE", src, period), 1e-4)) for src in (ax, ay)]

        def wrap(fl, cells):  # 升の番号を cells で巻く
            return op("SUBTRACT", fl, op("MULTIPLY", op("FLOOR", op("DIVIDE", fl, float(cells))), float(cells)))
        if rot45:
            # 隣の斜めのタイルは (u, v) が (±2 升, ±2 升) ずれる。(iu + iv, iu - iv) を 4 で巻くと、この平行移動で番号が変わらず、
            # 境をまたぐ 1 つの升が両側で同じ明暗になる（iu・iv を別々に巻くと食い違う。#852 のレビュー）
            keys = (("X", op("ADD", fls[0], fls[1])), ("Y", op("SUBTRACT", fls[0], fls[1])))
            for axis, k in keys:
                L.new(wrap(k, 4), idx.inputs[axis])
        else:
            for axis, fl in (("X", fls[0]), ("Y", fls[1])):
                L.new(wrap(fl, wrap_x), idx.inputs[axis])
        wn = N.new("ShaderNodeTexWhiteNoise")
        wn.noise_dimensions = "3D"
        L.new(idx.outputs["Vector"], wn.inputs["Vector"])
        bk = op("ADD", 1.0, op("MULTIPLY", op("SUBTRACT", wn.outputs["Value"], 0.5), 2.0 * w["block"]))
        cell_col = mul_color(cell_col, bk)
    mix = N.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    L.new(h, mix.inputs["Factor"])
    L.new(cell_col, mix.inputs["A"])
    mix.inputs["B"].default_value = (*rib, 1)
    col = mix.outputs["Result"]
    # 汚し（ウェザリング。#804）: 暗くする倍率 k に、しみ・雨だれを掛ける
    k = None

    def dark(t, amount):  # t（0〜1）の所を amount だけ暗くする倍率
        return op("SUBTRACT", 1.0, op("MULTIPLY", t, amount))
    if w.get("stain"):
        k = dark(blot(w.get("stain_scale", 0.35), 1.0, 0.5, 0.15), w["stain"])
    if w.get("streak"):
        # 雨だれ: 面の水平な法線の向き（下る向き）に垂直な座標 u の 1 次元のノイズ（下る向きには変わらないので筋になる）。
        # 平らな面（水平成分が 0）には掛けない。u はタイルの 1 辺で巻くので、辺に平行な法面ではタイルの辺でつながる
        nxs, nys = nsep.outputs["X"], nsep.outputs["Y"]
        hxy = op("SQRT", op("ADD", op("MULTIPLY", nxs, nxs), op("MULTIPLY", nys, nys)))
        inv = op("DIVIDE", 1.0, op("MAXIMUM", hxy, 1e-3))
        ux, uy = op("MULTIPLY", nxs, inv), op("MULTIPLY", nys, inv)
        u = op("SUBTRACT", op("MULTIPLY", sep.outputs["X"], uy), op("MULTIPLY", sep.outputs["Y"], ux))
        along = op("ADD", op("MULTIPLY", sep.outputs["X"], ux), op("MULTIPLY", sep.outputs["Y"], uy))
        au = op("MULTIPLY", u, 2 * math.pi / TILE)
        rad = TILE / (2 * math.pi)
        cv = N.new("ShaderNodeCombineXYZ")
        L.new(op("MULTIPLY", op("COSINE", au), rad), cv.inputs["X"])
        L.new(op("MULTIPLY", op("SINE", au), rad), cv.inputs["Y"])
        t = blot(w.get("streak_scale", 3.0), 0.0, 0.5, 0.12, vec=cv.outputs["Vector"],
                 w_in=op("MULTIPLY", along, w.get("streak_stretch", 0.12)))
        sk = dark(op("MULTIPLY", t, op("MULTIPLY", hxy, 3.0, clamp=True)), w["streak"])
        k = sk if k is None else op("MULTIPLY", k, sk)
    if k is not None:
        col = mul_color(col, k)
    # #939 の粒・縦目地・天端の帯（既定は掛けない）。汚しの後の色に、粒と目地の倍率 kd を掛け、天端の帯を混ぜる。高さ hgt は Bump に入れる
    hgt, kd = h, None

    def kmul(x):
        nonlocal kd
        kd = x if kd is None else op("MULTIPLY", kd, x)
    if face_grain:
        g = face_grain
        n = N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = g["scale"] * SCALE
        n.inputs["Detail"].default_value = 0.0
        L.new(N.new("ShaderNodeTexCoord").outputs["Object"], n.inputs["Vector"])
        t = op("MULTIPLY", op("SUBTRACT", n.outputs["Fac"], 0.5), 4.0)  # 0.5 の上下を 4 倍に立てて −1〜1
        t = op("MINIMUM", op("MAXIMUM", t, -1.0), 1.0)
        face = op("MULTIPLY", up, op("SUBTRACT", 1.0, hgt, clamp=True))  # 升の面だけ（リブ・縦の面には掛けない）
        kmul(op("ADD", 1.0, op("MULTIPLY", op("MULTIPLY", t, face), g["amp"])))
        hgt = op("ADD", hgt, op("MULTIPLY", op("MULTIPLY", t, g["bump"]), face))
    if side_joint:
        j = side_joint
        side = op("SUBTRACT", 1.0, up)
        # 縦の面の、面に沿う水平の座標（雨だれの u と同じ: 水平の法線に垂直な向き）
        nxs, nys = nsep.outputs["X"], nsep.outputs["Y"]
        inv = op("DIVIDE", 1.0, op("MAXIMUM", op("SQRT", op("ADD", op("MULTIPLY", nxs, nxs), op("MULTIPLY", nys, nys))), 1e-3))
        s = op("SUBTRACT", op("MULTIPLY", sep.outputs["X"], op("MULTIPLY", nys, inv)), op("MULTIPLY", sep.outputs["Y"], op("MULTIPLY", nxs, inv)))
        f = op("FRACT", op("DIVIDE", s, j["period"]))
        dd = op("MULTIPLY", op("MINIMUM", f, op("SUBTRACT", 1.0, f)), j["period"])
        jsoft = 0.06
        jt = op("MULTIPLY", op("SUBTRACT", j["width"] / 2 + jsoft / 2, dd), 1.0 / jsoft, clamp=True)
        jt = op("MULTIPLY", jt, side)
        kmul(dark(jt, j["dark"]))
        hgt = op("SUBTRACT", hgt, op("MULTIPLY", jt, 0.6))
    if kd is not None:
        col = mul_color(col, kd)
    if cap:
        m[SLOPE_DZ] = True  # apply_slope が坂で持ち上げた高さを書く（坂のセルでも天端からの高さで帯を引く）
        dz = N.new("ShaderNodeAttribute")
        dz.attribute_name = SLOPE_DZ
        z = op("SUBTRACT", sep.outputs["Z"], dz.outputs["Fac"])
        notflat = op("MULTIPLY", op("SUBTRACT", 0.985, op("ABSOLUTE", nsep.outputs["Z"])), 60.0, clamp=True)  # 平らな面（箱の上）は除く
        band = op("MULTIPLY", op("SUBTRACT", z, cap["top"] - cap["depth"]), 1.0 / 0.03, clamp=True)
        mx = N.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        L.new(op("MULTIPLY", band, notflat), mx.inputs["Factor"])
        L.new(col, mx.inputs["A"])
        mx.inputs["B"].default_value = (*cap["color"], 1)
        col = mx.outputs["Result"]
        hgt = op("ADD", hgt, op("MULTIPLY", band, notflat))
    L.new(col, bsdf.inputs["Base Color"])
    bp = N.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.35
    L.new(hgt, bp.inputs["Height"])
    L.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


SLOPE_DZ = "slope_dz"  # 坂で持ち上げた高さを書く頂点の属性（height_bands・tiled_concrete_material・lattice_concrete_material の cap を使う材質にだけ付く）
SLOPE_DZ_REDO = "slope_dz_redo"  # 切り抜きの後に SLOPE_DZ を書き直す材質の印（redo_slope_dz）


def height_bands(make, name, stops, redo=False):
    """材質を返す関数 make の色に、高さ（坂を当てる前の z）で決まる倍率を掛けた材質を返す関数。stops は (高さの下限, 倍率) の昇順（#373 の笠木）。
    坂の形は apply_slope が持ち上げた高さを頂点の属性 SLOPE_DZ に書くので、それを引く（属性の無い平らな形では 0）。
    redo=True で、タイルに切り抜いた後にその属性を書き直す（redo_slope_dz。#1221。付けない材質は、坂の高い側の端 1px が上の帯の色になる）"""
    def build():
        m = make().copy()
        m.name = name
        m[SLOPE_DZ] = True
        if redo:
            m[SLOPE_DZ_REDO] = True
        nt = m.node_tree
        N, L = nt.nodes, nt.links
        bsdf = N["Principled BSDF"]
        src = bsdf.inputs["Base Color"].links[0].from_socket
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(N.new("ShaderNodeTexCoord").outputs["Object"], sep.inputs["Vector"])
        dz = N.new("ShaderNodeAttribute")
        dz.attribute_name = SLOPE_DZ
        flat = N.new("ShaderNodeMath")
        flat.operation = "SUBTRACT"
        L.new(sep.outputs["Z"], flat.inputs[0])
        L.new(dz.outputs["Fac"], flat.inputs[1])
        lo, hi = stops[0][0], stops[-1][0] + 1.0
        mr = N.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = lo, hi
        L.new(flat.outputs[0], mr.inputs["Value"])
        cr = N.new("ShaderNodeValToRGB")
        cr.color_ramp.interpolation = "CONSTANT"
        el = cr.color_ramp.elements
        while len(el) < len(stops):
            el.new(0.5)
        for e, (z, f) in zip(el, stops):
            e.position = (z - lo) / (hi - lo)
            e.color = (f, f, f, 1)
        L.new(mr.outputs["Result"], cr.inputs["Fac"])
        mix = N.new("ShaderNodeVectorMath")
        mix.operation = "MULTIPLY"
        L.new(src, mix.inputs[0])
        L.new(cr.outputs["Color"], mix.inputs[1])
        L.new(mix.outputs[0], bsdf.inputs["Base Color"])
        return m

    return lambda: bpy.data.materials[name] if name in bpy.data.materials else build()


# 材質の名前による差し替え（material() に渡す名前 → 材質を返す関数）。シートを描く関数（track_sheet・road_sheet・tunnel_sheet・pier_sheet）が、
# 描き分けの辞書の "mat_skin" を named_materials で描くあいだだけ入れる。壁・基盤・躯体・橋脚は形を作る関数の中で material(*組) を
# 呼ぶので、部品の名前の skin では届かない（AMI の道路一式のコンクリートの質感。docs/records/2026-11-20_ami-road-refine-production.md）。
# 差し替えた材質には元と別の名前を付ける（同じプロセスで後に描くシートが、名前で同じ材質を拾わないように）
_MAT_SKIN = {}


@contextmanager
def named_materials(table):
    """with の中だけ、material() の名前による差し替え（table。None・空なら何もしない）を入れる。"""
    global _MAT_SKIN
    prev, _MAT_SKIN = _MAT_SKIN, dict(table or {})
    try:
        yield
    finally:
        _MAT_SKIN = prev


# 実行のモード（sheet_settings.py。環境変数で決まる）
LAYOUT = sheet_settings.LAYOUT
ONLY = sheet_settings.ONLY


def material(name, rgb, rough=0.8, metal=0.0, emit=0.0, special=None):
    """special に SPECIAL の名前を渡すと、その材質が見えている画素を特殊色にする（render_cell と make_sheet で処理）。
    プレーヤーカラーは光の当たり方で8段階のどれかを選ぶので、rgb は灰色にしておくと明暗がそのまま段階になる。"""
    if LAYOUT:
        return layout_material(name)
    if name in _MAT_SKIN:
        return _MAT_SKIN[name]()
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    if special:
        assert special in SPECIAL or special == SHADOW_MASK, special
        m["special"] = special
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emit:
        bsdf.inputs["Emission Color"].default_value = (*rgb, 1)
        bsdf.inputs["Emission Strength"].default_value = emit
    return m


def mesh_object(name, verts, faces, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.validate()
    me.update()
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def clear_models():
    for ob in list(bpy.context.scene.objects):
        if ob.type == "MESH" and not ob.name.startswith("clip"):
            bpy.data.objects.remove(ob, do_unlink=True)


# ---------------------------------------------------------------- 形状

def box(cx, cy, cz, sx, sy, sz, rot=0.0):
    """中心・寸法・Z回転で直方体の頂点と面を返す。"""
    c, s = math.cos(rot), math.sin(rot)
    verts = []
    for dz in (-0.5, 0.5):
        for dx, dy in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)):
            x, y = dx * sx, dy * sy
            verts.append(Vector((cx + x * c - y * s, cy + x * s + y * c, cz + dz * sz)))
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return verts, faces


def merge(parts):
    verts, faces = [], []
    for v, f in parts:
        base = len(verts)
        verts += v
        faces += [tuple(i + base for i in face) for face in f]
    return verts, faces


class MiterPath(list):
    """折れ線の角を、断面の幅を保ったまま折る経路（sweep がマイターで押し出す）。ふつうの経路は、角の前後の向きの平均で断面を向けるので、
    90° の角では横幅が 1/√2 に細る。L 字の道路（AMI の生活道路のカーブ。#259）のように、角を直角に折りたい経路だけ、これで渡す"""


def _miter_normal(path, i):
    """MiterPath の頂点 i の断面の横向き（単位ベクトル）と、横幅の倍率（角の外側で 1/cos(折れ角の半分)）"""
    ns = []
    if i > 0:
        t = (path[i] - path[i - 1]).normalized()
        ns.append(Vector((t.y, -t.x, 0)))
    if i < len(path) - 1:
        t = (path[i + 1] - path[i]).normalized()
        ns.append(Vector((t.y, -t.x, 0)))
    if len(ns) == 1:
        return ns[0], 1.0
    m = (ns[0] + ns[1]).normalized()
    return m, 1.0 / m.dot(ns[0])


def sweep(path, profile):
    """平面上の折れ線 path に沿って断面 profile(u=横, v=高さ) を押し出す。"""
    rings = []
    for i, p in enumerate(path):
        if isinstance(path, MiterPath):
            n, scale = _miter_normal(path, i)
            rings.append([Vector((p.x, p.y, 0)) + n * (u * scale) + Vector((0, 0, v)) for u, v in profile])
            continue
        a = path[max(i - 1, 0)]
        b = path[min(i + 1, len(path) - 1)]
        t = (b - a).normalized()
        n = Vector((t.y, -t.x, 0))
        rings.append([Vector((p.x, p.y, 0)) + n * u + Vector((0, 0, v)) for u, v in profile])
    k = len(profile)
    verts = [v for ring in rings for v in ring]
    faces = []
    for i in range(len(rings) - 1):
        for j in range(k):
            j2 = (j + 1) % k
            faces.append((i * k + j, i * k + j2, (i + 1) * k + j2, (i + 1) * k + j))
    faces.append(tuple(reversed(range(k))))
    last = (len(rings) - 1) * k
    faces.append(tuple(last + j for j in range(k)))
    return verts, faces


def along(path, step, offset):
    """path 上に step 間隔で (位置, 向き角) を並べる。"""
    out = []
    seg_lens = [(path[i + 1] - path[i]).length for i in range(len(path) - 1)]
    s = offset
    total = sum(seg_lens)
    while s < total:
        acc = 0.0
        for i, L in enumerate(seg_lens):
            if acc + L >= s:
                t = (s - acc) / L
                p = path[i].lerp(path[i + 1], t)
                d = path[i + 1] - path[i]
                out.append((p, math.atan2(d.y, d.x)))
                break
            acc += L
        s += step
    return out


# 経路をタイルの辺からどれだけ外へ延ばすか。形を切り抜く幅（CLIP_PAD）より十分長くする。
# 同じ長さだと、車道を抜く型の端が切り抜きの縁と重なる。カーブでは型の端がわずかに斜めなので、
# 縁石が細いくさびの形で残り、直線とのつなぎ目に灰色の点線が出た
PATH_EXT = 1.5


def straight(a, b, ext=PATH_EXT):
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    return [a - d * ext, b + d * ext]


def arc(center, start_deg, end_deg, radius=TILE / 2, n=24, ext=PATH_EXT):
    c = Vector(center)
    pts = []
    for i in range(n + 1):
        t = math.radians(start_deg + (end_deg - start_deg) * i / n)
        pts.append(c + Vector((math.cos(t), math.sin(t))) * radius)
    # 端は円の接線の向きに延ばす（多角形の最後の辺の向きだと、辺に対して少し斜めになる）
    sgn = 1 if end_deg > start_deg else -1
    tan = lambda deg: Vector((-math.sin(math.radians(deg)), math.cos(math.radians(deg)))) * sgn
    return [pts[0] - tan(start_deg) * ext] + pts + [pts[-1] + tan(end_deg) * ext]


# ---- 組み立て: 道は「部品」の集まりで、部品はどれかの「基準面」に乗る。
# 描画位置のずれ（下げ幅）は部品ではなく基準面が持つ。同じ基準面の部品は必ず一緒に動くので、
# 部品を足しても（車止め・側壁・さび・雪など）、乗る基準面を選べば位置は決まる。
#   bed:  路盤の面。道床・側壁・橋脚など、地面に置く物
#   rail: 走行面。まくらぎ・レール・車止めなど、軌道に付く物


@dataclass(frozen=True)
class Datum:
    """基準面の描画位置。drop は平地の画面で何 px 下に描くか。
    ground は、そのうち「地面の上での位置のずれ」にあたる px（残りは、形の高さや基準位置を打ち消す分）。"""
    drop: int = 0
    ground: int = 0


# solid の部品の形が避ける、ほかの経路の通り道: [(経路, 通り道の半幅)]。assemble が、solid の部品の形を作る直前に入れる
AVOID = []
# solid の部品の形に、タイルが行き止まりの端（way-object のつながる向きが 1 つだけ。隣のタイルに同じ壁が無い）かを渡す。assemble が AVOID と同じ時に入れる
DEAD_END = [False]


@dataclass(frozen=True)
class Part:
    """部品。shape(path, k) は経路に沿った形（頂点, 面）を返す（無ければ None）。k は横幅の倍率。
    datum: 乗る基準面。width: 横幅の倍率をどれに合わせるか（widths のキー）。
    group: 部品のまとまり（body: 本体、structure: 立体パーツ、weathering: 汚れ、snow: 雪 など。assemble の groups で選ぶ）"""
    name: str
    datum: str
    width: str
    material: tuple
    shape: Callable
    group: str = "body"
    where: str = "path"  # path: 経路に沿う。end: 経路の始点（行き止まりの端）に置く。assemble(ends=True) のときだけ作る
    tall: bool = False   # 高さのある部品。タイルちょうどに切り、持ち分を上へ広げた層として別に描く（render_layers）
    ground: bool = False  # 坂のタイルだけで作り、坂を当てた後に地面（z=0）より下を切り上げる（坂の下を埋める躯体）
    corridor: float = 0.0  # 分岐・十字で、ほかの経路の通り道（中心からこの幅）に入る部分を削る（側壁が線路を横切らないように）
    # 道路の部品（where="tile"・"line"）。tile はタイルに 1 枚の板で、shape(tile, k) を受ける。line は白線 1 本ごとで、shape(path, u, lw, k)
    carve: Callable = None  # tile の板から、全部の経路に沿って車道を抜く。carve(tile, k) は抜く半幅（k を掛ける前）
    transfer: bool = False  # 抜いた切り口に型の材質を移す（縁石の立ち上がり）
    thick: float = 0.0      # 側壁の厚み（corridor で後の経路の壁を削る幅に足す。0 は線路の WALL_W）
    front: bool = False     # 高さのある部品を、位置に関わらず手前の絵（車両より後に描く）に描く（架線の梁・トロリ線。render_layers）
    thin: bool = False      # 1px ほどの細い部品。高さのある部品の層で、半透明の画素を THIN_ALPHA 以上なら残す（架線の線。render_layers）
    widen: bool = False     # 斜めのタイルで角の先まで切り残し（WIDEN_PAD。assemble）、高さのある部品の層で持ち分を左右へ 1 列広げて描く
                            # （タイルの角をまたいで隣の斜めのタイルとつながる架線の梁。render_layers）
    junction: object = None  # 経路が 2 本以上のセル（分岐・十字）で、この部品の代わりに使う Part（無ければそのまま）
    corridor_top: float = 3.0  # corridor で削る型の上端の高さ。これより高い部品では、部品より上にする
    solid: bool = False  # 切り抜き（clip_to_tile）と通り道の削り（corridor）の boolean をしない部品（葉の房など、重なった閉じた塊を多数含む形。
                         # boolean が壊れる）。形の側で、タイルの外と、ほかの経路の通り道（core.AVOID）を避けて作る（植栽。#693）


def layout_material(name):
    """レイアウト検証用モードの材質: name の色で、光の当たり方に関わらず一様に光る（影・明暗で部品の境が消えない）。"""
    mname = "layout_" + name
    if mname in bpy.data.materials:
        return bpy.data.materials[mname]
    m = bpy.data.materials.new(mname)
    m.use_nodes = True
    rgb = layout_rgb(name)
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0, 0, 0, 1)
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    bsdf.inputs["Emission Color"].default_value = (*rgb, 1)
    bsdf.inputs["Emission Strength"].default_value = 1.0
    return m


def make_material(spec, part=None):
    """部品の材質: material() の引数の組か、材質を返す関数（まだらの材質など）。
    レイアウト検証用モードでは、部品の名前（part。無ければ材質の名前）で色を決める。"""
    if LAYOUT:
        return layout_material(part if part is not None else (spec[0] if not callable(spec) else "unnamed"))
    return spec() if callable(spec) else material(*spec)

# 雪の絵（dat の image[..][1]）で差し替える材質。道床とまくらぎに雪が積もり、レールは見える
SNOW_RGB = (0.90, 0.93, 0.97)  # 雪の上面の色（線路の雪の明るい側・屋根・ホームなど）
_SNOW = ("snow", SNOW_RGB, 0.9)

# ballast_fill はまくらぎの間を埋めた砕石（AMI の在来線。#56）。道床と同じ雪にする
SNOW_SKIN = {"ballast": _SNOW, "ballast_fill": _SNOW, "sleeper": ("snow_sleeper", (0.80, 0.84, 0.90), 0.9), "base": _SNOW}

FLAT = {"bed": Datum(), "rail": Datum(), "slab_bed": Datum(), "tram_bed": Datum()}


def _side(path, u):
    """経路の始点で、進む向きに直角な向きへ u。"""
    d = (path[1] - path[0]).normalized()
    return Vector((d.y, -d.x)) * u


def datum_move(datum, slope=None, div=1):
    """基準面を画面で drop px 下に描くための、形の動かし方（坂を当てる前に足すベクトル）。動かし方はここだけで決める。
    画面で n px 下 = 地面の上で手前（カメラ側）へ動かしてから坂の高さを当てる（面に沿って動かす）。
    どの基準面も同じやり方で動かすので、坂でもレール・まくらぎは道床の上に乗ったまま（高さを変えずに動かすと埋もれる）。
    坂では手前へ動くと高さも変わり、同じ量を動かしても画面の下げ幅が平地の c 倍になる（c: 手前上がりの坂は 1 より小さい）。
    下げ幅 n のうち
      ground（地面の上での位置のずれ）: 平地と同じ量を動かす。画面の下げ幅は c 倍になるが、
        マップの上で同じ位置なので、タイルの辺で平らな隣の絵と同じ点を通る
      残り（形の高さ・基準位置を打ち消す分。高さは坂でも画面の縦に同じだけ見える）: 画面でちょうどその px になるよう c で割り戻す
    全部を割り戻すと、どの坂でもレールは道床の中ほどに来るが、帯全体が辺で 0.5px（急坂）ずれ、急坂と十字の継ぎ目で道床の縁に 1px の段が出た。
    div は下げ幅を割る数。画面で横向きの斜め（nw・se）は 2: 絵を下げることはマップ上で南東へずらすことと同じで、
    直線は辺を横切る点が辺に沿ってずれる。横向きの斜めは半分だけずらすと、両端で直線と同じ点を通る
    （縦向きの斜めはずらしても線が動かない）"""
    d = datum.drop // div
    if not d:
        return None
    cam = bpy.context.scene.camera
    rot = cam.rotation_euler.to_matrix()  # matrix_world は作った直後だと更新されていない
    up, fwd = rot @ Vector((0, 1, 0)), rot @ Vector((0, 0, -1))
    toward = -Vector((fwd.x, fwd.y, 0)).normalized()
    g = (slope(toward.x, toward.y) - slope(0, 0)) if slope else 0.0  # 手前へ 1 動いたときの高さの変化
    c = (toward.dot(up) + g * up.z) / toward.dot(up)
    px = toward * (cam.data.ortho_scale / CELL) / -toward.dot(up)  # 平地で画面の 1px 下にあたる動き
    ground = datum.ground if slope else 0
    return px * ((d - ground) / c + ground)


def open_ends(ob, pad):
    """タイルの境で切った切り口の面を取る。切り口の面は壁の側面より暗く映り、隣のタイルの壁との境に縦線で見えた。
    行き止まりの端（タイルの中にある端）の面は残る。"""
    lim = TILE / 2 + pad
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    dead = [f for f in bm.faces if any(all(abs(v.co[a] - s * lim) < 1e-4 for v in f.verts) for a in (0, 1) for s in (1, -1))]
    bmesh.ops.delete(bm, geom=dead, context="FACES")
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()


def _extent_centre(ob):
    """物の範囲（頂点の最小と最大）の中心。頂点の多さに左右されない。"""
    vs = [v.co for v in ob.data.vertices]
    if not vs:
        return Vector((0, 0, 0))
    return Vector([(min(v[i] for v in vs) + max(v[i] for v in vs)) / 2 for i in range(3)])


def _in_tile(a, b):
    """線分 a-b のうちタイルの中の部分の両端（無ければ None）。"""
    t0, t1 = 0.0, 1.0
    d = b - a
    for i in (0, 1):
        for s in (1, -1):
            p, q = s * d[i], TILE / 2 - s * a[i]
            if abs(p) < 1e-12:
                if q < 0:
                    return None
            elif p > 0:
                t1 = min(t1, q / p)
            else:
                t0 = max(t0, q / p)
    return (a + d * t0, a + d * t1) if t0 < t1 else None


def path_centre(paths):
    """経路の中心線のうち、タイルの中の部分の中心（長さで重みを付ける）。部品の数や頂点の多さに左右されない。"""
    total, c = 0.0, Vector((0, 0))
    for path in paths:
        for a, b in zip(path, path[1:]):
            seg = _in_tile(a.to_2d(), b.to_2d())
            if seg:
                n = (seg[1] - seg[0]).length
                total += n
                c += (seg[0] + seg[1]) / 2 * n
    return (c / total if total else c).to_3d()


# 手前/奥を決める向き。カメラは南東にあるので南東が手前。北東と南西は奥行きが同じなので、iss と同じく東寄りを手前にする
NEAR_AXIS = Vector((1.0, -0.5, 0.0)).normalized()
NEAR_MARGIN = 0.3  # 測る点から axis の向きにこれより離れた部品を手前にする


def near_camera(obs, frame):
    """高さのある部品のうち、手前の側にあるもの。frame は (axis, origin)（cells.near_frame）。
    部品の範囲の中心が、origin から axis の向きに NEAR_MARGIN より離れていれば手前。
    行き止まりの端の壁（outward）は位置ではなく、線路の外へ向く向きで決める（タイル幅の壁は、残す側の削りで範囲が左右へ寄る）。
    本体の部品の頂点から測ると、頂点の多い部品を足すだけで手前と奥が入れ替わった（スラブ軌道の締結装置。2026-11-19）
    印 near_side のある部品（帯の道路の側壁。sheetlib の mark_strip_walls。#1089）は、位置ではなくその印で決める"""
    axis, origin = frame
    def near(ob):
        if "near_side" in ob:
            return bool(ob["near_side"])
        if "outward" in ob:
            return Vector(ob["outward"]).dot(axis) > 0
        centre = Vector(ob["near_centre"]) if "near_centre" in ob else _extent_centre(ob)
        return (centre - origin).to_2d().dot(axis.to_2d()) > NEAR_MARGIN
    return [ob for ob in obs if ob.get("tall") and near(ob)]


def apply_slope(ob, slope):
    """坂の高さ slope(x, y) を形に当てる。タイルの外（隣と重ねて描く部分）は、辺の高さのまま平らに延ばす。
    傾きの式をそのまま外へ延ばすと、重ねた部分が隣の平らな面より下（上）にずれて、
    付け根で白線・縁石・道床に段差が出る。辺の上で折れるように、先に辺の位置で面を切っておく。"""
    half = TILE / 2
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for co, no in (((half, 0, 0), (1, 0, 0)), ((-half, 0, 0), (1, 0, 0)),
                   ((0, half, 0), (0, 1, 0)), ((0, -half, 0), (0, 1, 0))):
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no)
    clamp = lambda t: max(-half, min(half, t))
    dz = bm.verts.layers.float.new(SLOPE_DZ) if any(m and SLOPE_DZ in m for m in ob.data.materials) else None
    for v in bm.verts:
        z = slope(clamp(v.co.x), clamp(v.co.y))
        v.co.z += z
        if dz is not None:
            v[dz] = z
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()


def redo_slope_dz(ob, slope):
    """切り抜き（Boolean）で新しくできた頂点は SLOPE_DZ が 0 になるので、apply_slope と同じ式で書き直す。印 SLOPE_DZ_REDO のある材質だけ（#1221）"""
    attr = ob.data.attributes.get(SLOPE_DZ)
    if attr is None or not any(m and SLOPE_DZ_REDO in m for m in ob.data.materials):
        return
    half = TILE / 2
    for v, a in zip(ob.data.vertices, attr.data):
        a.value = slope(max(-half, min(half, v.co.x)), max(-half, min(half, v.co.y)))


_clippers = {}


# 形はタイルより少し大きく切り抜いておく（タイルの端の画素も、隣とつながった形で描くため）。
# どの画素を残すかは render_cell の「持ち分マスク」で決める
CLIP_PAD = 0.6

# 斜めのタイルで Part.widen の部品（架線の梁）を切り抜く余白（タイルの角の先まで残す。assemble）
WIDEN_PAD = 0.3


def clip_to_tile(ob, pad=CLIP_PAD):
    """タイルの範囲（xy: ±TILE/2）より pad だけ大きく切り抜く。高さのある部品（側壁など）は pad=0 でタイルちょうどに切る
    （持ち分を上へ広げるので、はみ出した分が奥のタイルの絵の上に出てしまう）。"""
    _clipper = _clippers.get(pad)
    if _clipper is None or _clipper.name not in bpy.data.objects:
        v, f = box(0, 0, 0, TILE + 2 * pad, TILE + 2 * pad, 60)
        me = bpy.data.meshes.new("clip")
        me.from_pydata([tuple(x) for x in v], [], f)
        _clipper = _clippers[pad] = bpy.data.objects.new("clip", me)
        _clipper.hide_render = True
        bpy.context.scene.collection.objects.link(_clipper)
    mod = ob.modifiers.new("clip", "BOOLEAN")
    mod.operation = "INTERSECT"
    mod.solver = "EXACT"
    mod.object = _clipper
    _apply_modifier(ob, mod)


# ---- Boolean の結果の使い回し（#557）
# 同じプロセスの中で、削られる形・削る形・位置・設定が前の呼びと同じなら、前の結果のメッシュを写す（Boolean が描き出しの時間の中心）。
# 材質は名前で付け直す。入力に見慣れない属性（坂の高さ SLOPE_DZ など）・親・拘束・ほかのモディファイアがあるときは使い回さない。
# SHEET_BOOL_CACHE=0 で切る（前後の比べ用）
_BOOL_CACHE = {}
_BOOL_CACHE_VERTS = [0]
_BOOL_CACHE_MAX_VERTS = 3_000_000
BOOL_STATS = {"hit": 0, "miss": 0, "skip": 0}
_PLAIN_ATTRS = {"position", ".edge_verts", ".corner_vert", ".corner_edge", "material_index", "sharp_face", "sharp_edge",
                ".select_vert", ".select_edge", ".select_poly"}


def _mesh_sig(ob):
    """形（頂点・辺・面・材質の番号と枠・位置と向きと拡大率）の指紋。使い回せない形は None"""
    import hashlib
    me = ob.data
    if ob.parent is not None or ob.constraints or len(me.vertices) == 0:
        return None
    if me.shape_keys is not None or ob.vertex_groups or any(s.link != "DATA" for s in ob.material_slots):
        return None
    for a in me.attributes:
        if a.name not in _PLAIN_ATTRS:
            return None
    if me.uv_layers or me.color_attributes:
        return None
    h = hashlib.blake2b(digest_size=16)
    n, ne, npoly, nl = len(me.vertices), len(me.edges), len(me.polygons), len(me.loops)
    co = np.empty(n * 3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    ev = np.empty(ne * 2, dtype=np.int32)
    me.edges.foreach_get("vertices", ev)
    ls = np.empty(npoly, dtype=np.int32)
    me.polygons.foreach_get("loop_start", ls)
    lt = np.empty(npoly, dtype=np.int32)
    me.polygons.foreach_get("loop_total", lt)
    mi = np.empty(npoly, dtype=np.int32)
    me.polygons.foreach_get("material_index", mi)
    sm = np.empty(npoly, dtype=np.bool_)
    me.polygons.foreach_get("use_smooth", sm)
    lv = np.empty(nl, dtype=np.int32)
    me.loops.foreach_get("vertex_index", lv)
    es = np.empty(ne, dtype=np.bool_)
    me.edges.foreach_get("use_edge_sharp", es)
    h.update(np.array([n, ne, npoly, nl], dtype=np.int64).tobytes())
    for arr in (co, ev, ls, lt, mi, sm, lv, es):
        h.update(arr.tobytes())
        h.update(b"|")
    mats = tuple(m.name if m else "" for m in me.materials)
    tr = (tuple(ob.matrix_basis[i][j] for i in range(4) for j in range(4)), ob.rotation_mode,
          tuple(ob.delta_location), tuple(ob.delta_rotation_euler), tuple(ob.delta_scale))
    return (h.digest(), mats, tr, bool(ob.hide_viewport))


def _bool_key(ob, mod):
    if mod.type != "BOOLEAN" or len(ob.modifiers) != 1 or mod.operand_type != "OBJECT":
        return None
    cutter = mod.object
    if cutter is None or cutter.modifiers or cutter.type != "MESH":
        return None
    a = _mesh_sig(ob)
    b = _mesh_sig(cutter)
    if a is None or b is None:
        return None
    return (a, b, mod.operation, mod.solver, mod.use_self, mod.use_hole_tolerant, mod.double_threshold, mod.material_mode,
            mod.show_viewport)


def _apply_modifier(ob, mod):
    """モディファイアを適用する。bpy.ops.object.modifier_apply の代わり
    （ops は呼ぶたびにシーン全体の更新が走り、物が多いほど遅い）。評価した形を新しいメッシュにして差し替える"""
    key = _bool_key(ob, mod) if os.environ.get("SHEET_BOOL_CACHE", "1") != "0" else None
    if key is None:
        BOOL_STATS["skip"] += 1
    else:
        hit = _BOOL_CACHE.get(key)
        mats = None
        if hit is not None:
            tmpl, names = hit
            mats = [bpy.data.materials.get(nm) if nm else None for nm in names]
            if any(m is None and nm for m, nm in zip(mats, names)) or len(tmpl.materials) != len(names):
                mats = None  # 名前の材質が無い・枠の数が合わないときは使い回さず、評価し直す
        if mats is not None:
            me = tmpl.copy()
            for i, m in enumerate(mats):  # 添字で代入する（materials.clear() は面ごとの材質の番号を 0 に潰す）
                me.materials[i] = m
            BOOL_STATS["hit"] += 1
            old = ob.data
            ob.modifiers.remove(mod)
            ob.data = me
            bpy.data.meshes.remove(old)
            return
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    if key is not None:
        BOOL_STATS["miss"] += 1
        if _BOOL_CACHE_VERTS[0] + len(me.vertices) > _BOOL_CACHE_MAX_VERTS:
            for tmpl, _ in _BOOL_CACHE.values():
                bpy.data.meshes.remove(tmpl)
            _BOOL_CACHE.clear()
            _BOOL_CACHE_VERTS[0] = 0
        stale = _BOOL_CACHE.pop(key, None)  # 材質が消えて当たりを捨てた後の置き換え。古いテンプレートを残さない
        if stale is not None:
            _BOOL_CACHE_VERTS[0] -= len(stale[0].vertices)
            bpy.data.meshes.remove(stale[0])
        tmpl = me.copy()
        tmpl.name = "boolcache"
        tmpl.use_fake_user = True
        _BOOL_CACHE[key] = (tmpl, [m.name if m else "" for m in me.materials])
        _BOOL_CACHE_VERTS[0] += len(me.vertices)
    old = ob.data
    ob.modifiers.remove(mod)
    ob.data = me
    bpy.data.meshes.remove(old)


def boolean(ob, cutter, op="DIFFERENCE", transfer=False, use_self=True):
    """use_self は、削る形（や削られる形）が自分自身と重なっていても正しく抜く設定（遅い）。
    形が自分と重ならないと分かっているときだけ False にする"""
    mod = ob.modifiers.new("bool", "BOOLEAN")
    mod.operation = op
    mod.solver = "EXACT"
    mod.object = cutter
    mod.use_self = use_self
    if transfer:
        mod.material_mode = "TRANSFER"
    _apply_modifier(ob, mod)


def prism(pts, z0=-1.0, z1=1.0):
    """平面の多角形 pts を z0〜z1 に押し出した柱の頂点と面。"""
    n = len(pts)
    verts = [Vector((x, y, z0)) for x, y in pts] + [Vector((x, y, z1)) for x, y in pts]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return verts, faces


def corner_piece(corner, r, n=12):
    """タイルの角 corner の歩道を、四角から半径 r の扇形にするために抜く部分（四角 - 扇形）。"""
    cx, cy = corner
    sx, sy = math.copysign(1, cx), math.copysign(1, cy)
    pts = [(cx - sx * r, cy), (cx - sx * r, cy - sy * r), (cx, cy - sy * r)]
    a0 = math.atan2(-sy, 0)
    a1 = math.atan2(0, -sx)
    if a1 - a0 > math.pi:
        a1 -= 2 * math.pi
    if a0 - a1 > math.pi:
        a1 += 2 * math.pi
    for i in range(1, n):
        t = a0 + (a1 - a0) * i / n
        pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return prism(pts)


# 斜めのタイルで残す範囲: 中心を通る線と、残す角の頂点を通る線（どちらも経路に平行）の間の帯。
# 隣の斜めのタイルは、この帯の続きを描く。角の線で切るのは、その先（隣の草地のタイル）にある歩道が、
# 高さがあるので画面では上へずれて、この菱形の角に入り込むため。
# 帯の縁は、画面では菱形の頂点を通る横（se・nw）か縦（sw・ne）の線になる。この線で正確に切るのは
# 持ち分マスク（_ground_mask の side）の側で行い、形のほうは帯より DIAG_OVERFILL だけ広く残しておく。
# 形の側で切ると、道路の絵は地面より1px 下に描き、歩道の上面は高さの分だけ上へずれるので、縁が頂点の行から
# 1〜2px ずれる。縁の内側に寄せる（以前の DIAG_CUT_INSET）と、今度は直線の舗装の角（頂点の行まである）と段になった
DIAG_OVERFILL = 0.6


# 斜めのタイルで残す画面の半分（帯の範囲）。nw は上、se は下、sw は左、ne は右
DIAG_HALF = {"diag_nw": "top", "diag_se": "bottom", "diag_sw": "left", "diag_ne": "right"}


def half_tile(path, over=DIAG_OVERFILL):
    """斜めのタイルで残す範囲（経路が切り取る角の側の帯）を、少し広げた箱。Simutrans は残りを隣のタイルに描く。
    over は中心線を越えて広げる幅（近い斜めは 2 片を 1 枚に描くので 0 にして、片どうしを重ねない）"""
    mid = (path[0] + path[-1]) / 2
    u = Vector((mid.x, mid.y)).normalized()
    ang = math.atan2(u.y, u.x)
    far = TILE / 2 * math.sqrt(2)  # 中心から角の頂点を通る線まで
    lo, hi = -over, far + DIAG_OVERFILL
    c = (lo + hi) / 2
    return box(u.x * c, u.y * c, 0, hi - lo, 60, 80, rot=ang)


def recalc_normals(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


def tile_dashes(path, counts=(4, 3), frac=0.5):
    """2点の経路 path（直線か斜め。タイルの中心の近くを通る）を、区切りがタイルの辺にそろう破線に分ける。
    タイルの中の長さ（直線は TILE、斜めは TILE/√2）を counts（直線, 斜め）本に割り、タイルの辺がすき間の中ほどに来る位置に線を置く。
    経路のタイルの外へ延びた部分も同じ周期で続ける（隣のタイルの絵と同じ所で切れる）"""
    a, b = Vector(path[0]), Vector(path[-1])
    d = (b - a).normalized()
    axis = abs(d.x) < 1e-6 or abs(d.y) < 1e-6
    span = TILE if axis else TILE / math.sqrt(2)
    period = span / counts[0 if axis else 1]
    c0 = a + d * (-a.dot(d))  # 経路の上でタイルの中心にいちばん近い点（直線は中心、斜めは斜めの部分の中ほど）
    ta, tb = (a - c0).dot(d), (b - c0).dot(d)
    out = []
    # mid は j が増えるほど負の側へ寄るので、tb（正の端）が j の小さい側、ta（負の端）が大きい側になる
    j0 = math.floor((span / 2 - tb) / period - 0.5) - 1
    j1 = math.ceil((span / 2 - ta) / period - 0.5) + 1
    for j in range(j0, j1 + 1):
        mid = span / 2 - (j + 0.5) * period  # 線の中心。辺（span / 2）から半周期ずつずれる
        s0, s1 = max(mid - period * frac / 2, ta), min(mid + period * frac / 2, tb)
        if s1 > s0:
            out.append([c0 + d * s0, c0 + d * s1])
    return out


def dashes(path, dash=0.6, period=1.6):
    """2点の経路 path を点線の短い経路に分ける。"""
    a, b = path[0], path[-1]
    d = (b - a).normalized()
    out, t, L = [], period / 2, (b - a).length
    while t < L:
        out.append([a + d * t, a + d * min(t + dash, L)])
        t += period
    return out
