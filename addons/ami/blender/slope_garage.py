"""坂の下の段に建てる名所の建物（#2106）: 石積みに掘り込んだ車庫と玄関階段。1×1 で、奥の辺（向き 0 で y = +5）の向こうが高い地面。

    garage = 2 段（32px）の石積み用。掘り込み車庫と玄関階段    steps = 1 段（16px）用。玄関階段と門柱だけ
壁の面いっぱいに石積みを描き直し、車庫と階段はその面の開口の奥に作る（手前に箱を張り出させない）。奥の部品が画面で見えるのは開口の中だけ。
階段は下の半分が手前に出て、上は石積みに切り込む。切り込みの先は、上の段の地面の縁で隠れる。
石の色は、本体が描く石積み（pak128）と続いて見えるように、描いた後に画面の画素で塗る（masonry）。明暗だけを Blender の絵から取る。
絵は「升の地面の菱形を、壁の高さまで持ち上げた範囲」で切る（_volume）。上の段の庭と隣の升へは 1 画素も出ない。

座標は wa_parts.py と同じ（1 マス = 10、正面は -y）。水平 1 = 横 6.4px、高さ 1 = 7.8px。
シート: 列 = 向き（正面が南・東・北・西）、行 = 夏・雪。名前と kind の表は catalog.SLOPE_BUILDINGS。
夜の灯りは、車庫の天井の灯と門柱の表札の灯だけ（LAMP）。昼は暗い灰、夜は黄になる特別な色の点で、昼の見た目は変わらない。描き方は render.py（試し描きは SHEET_ONLY=0,1,snow）。
"""
import math
import os
import random

import bpy
import level_greys
import numpy as np
import sheetlib as R
import wa_parts
from mathutils import Matrix
from sheetlib import depot as D
from sheetlib import depot_model as M
from sheetlib import parking
from sheetlib import station_parts as P
from sheetlib.cells import GROUND_CY, _srgb_to_linear, cut_alpha, finalize, save_rgba
from sheetlib.core import CELL, SCALE, SPECIAL, TRANSPARENT, clear_models, merge, mesh_object, recalc_normals, set_anchor
from sheetlib.core import H as LEVEL
from sheetlib.depot_model import box, ex_x, flat, mottled

LAYOUTS = 4
LEVELS = {"garage": 2, "steps": 1}

BACK = 5.0                         # 壁の面
FACE = 4.92                        # 描き直す石積みの面
LOW = -0.15                        # 壁の下の端（地面の 1px 下から立ち上げる）
OUT = 1.0                          # 道の側の辺に届く舗装を、辺の外へ延ばして描く量（_volume で切る）

STONE = flat("sg_stone", (0.40, 0.40, 0.40), 0.95)                       # 石積み。色は masonry が塗る
FRAME = mottled("sg_frame", (0.60, 0.585, 0.54), 0.05, 2.0, 0.10)        # 開口の枠・笠石
FRAME_DK = flat("sg_frame_dk", (0.30, 0.29, 0.265), 0.9)                 # 枠の下の影
COPING = flat("sg_coping", (0.43, 0.41, 0.36), 0.9)                       # 袖壁の笠石（踏み面より 1 段暗くして、段を目立たせる）
TREAD = flat("sg_tread", (0.66, 0.64, 0.58), 0.9)                        # 段の踏み面
RISER = flat("sg_riser", (0.27, 0.26, 0.235), 0.95)                      # 段の蹴上げ
INSIDE = flat("sg_inside", (0.070, 0.067, 0.064), 0.95)                   # 車庫の中の壁
INSIDE_FLOOR = flat("sg_inside_floor", (0.17, 0.165, 0.155), 0.95)
SLAT = flat("sg_slat", (0.56, 0.60, 0.62), 0.7)                          # シャッター
SLAT_DK = flat("sg_slat_dk", (0.27, 0.30, 0.32), 0.7)
DRIVE = mottled("sg_drive", (0.49, 0.465, 0.405), 0.05, 2.2, 0.10)        # 出入り口のコンクリート
DRIVE_JOINT = flat("sg_drive_joint", (0.29, 0.275, 0.24), 0.95)
GRATE = flat("sg_grate", (0.10, 0.10, 0.10), 0.8)
KERB = flat("sg_kerb", (0.56, 0.545, 0.50), 0.9)
BED = mottled("sg_bed", (0.115, 0.165, 0.060), 0.10, 2.4, 0.08)          # 植え込みの地面（下草）
POST = mottled("sg_post", (0.72, 0.69, 0.60), 0.04, 2.0, 0.06)           # 門柱
LAMP = flat("sg_lamp", (0.075, 0.075, 0.075), 0.9)                       # 夜の灯。画素は描いた後に LAMP_COLOUR にする
LAMP_COLOUR = SPECIAL["window_lit2"][0]                                  # 昼 #4D4D4D（暗い車庫の中と表札に紛れる）・夜は黄
LEAVES = tuple(flat(f"sg_leaf_{i}", c, 0.9) for i, c in enumerate(((0.040, 0.125, 0.026), (0.090, 0.250, 0.042), (0.205, 0.400, 0.075))))
FLOWER = flat("sg_flower", (0.36, 0.36, 0.70), 0.9)                      # あじさい
CAR = (222, 224, 226)                                                    # 車は、暗い車庫の中で形の出る白
CAR_SCALE = 1.22                   # 駐車場の車より大きくする（開口に対して小さく見え、車と読めない）


# ---------------------------------------------------------------- 形
def calm(k, mat, *geos):
    """影を落とさない部品。壁の面・車庫の箱・段に使う（本体の壁と家は影を落とさないので、壁の影が道に出ると、この升だけ暗く沈む）"""
    k.m.add("calm", mat, *geos)


def panel(k, top, holes):
    """石積みの面。holes = [(x0, x1, 開口の上の端)]"""
    x = -5.0
    for a, b, z in holes:
        calm(k, STONE, box(x, a, FACE, BACK, LOW, top))
        if z < top:
            calm(k, STONE, box(a, b, FACE, BACK, z, top))
        x = b
    calm(k, STONE, box(x, 5.0, FACE, BACK, LOW, top))


def garage(k, a, b, top):
    """掘り込み車庫: 枠・半分上げたシャッター・中の車。a〜b と top は開口"""
    w = 0.30
    calm(k, FRAME, box(a - w, a, FACE - 0.10, BACK, LOW, top), box(b, b + w, FACE - 0.10, BACK, LOW, top), box(a - w, b + w, FACE - 0.16, BACK, top, top + 0.36))
    calm(k, FRAME_DK, box(a - w, b + w, FACE - 0.04, BACK, top - 0.02, top))
    if k.snow:
        k.add(P.SNOW, box(a - w, b + w, FACE - 0.16, FACE, top + 0.36, top + 0.44))
    if k.layout > 1:                                              # 壁の裏から見る向き。奥は高い地面の中なので作らない
        calm(k, INSIDE, box(a, b, BACK - 0.03, BACK, 0, top))
        return
    deep, low = BACK + 2.2, top - 0.80
    calm(k, INSIDE, box(a - 0.02, a, BACK, deep, 0, top), box(b, b + 0.02, BACK, deep, 0, top), box(a, b, deep, deep + 0.02, 0, top), box(a, b, BACK, deep, top, top + 0.02))
    calm(k, INSIDE_FLOOR, box(a, b, FACE, deep, -0.05, 0.01))
    y, n = BACK + 0.22, 3
    k.add(SLAT_DK, box(a, b, y, y + 0.05, low, top))
    k.add(SLAT, *(box(a, b, y - 0.05, y, low + 0.10 + (top - low) * i / n, low + (top - low) * (i + 0.72) / n) for i in range(n)))
    calm(k, FRAME_DK, box(a, b, y - 0.08, y + 0.05, low - 0.06, low + 0.06))
    c = (a + b) / 2                                               # 天井から下げた灯。シャッターの下の端のすぐ下に、横長にのぞく
    k.add(LAMP, box(c - 0.50, c + 0.50, y - 0.02, y + 0.04, low - 0.33, low - 0.06))
    x, y = c, BACK + 0.12 + parking.SHAPES["kei"].length / 2 * CAR_SCALE
    kit = parking.Kit(k.layout)
    kit.turn = kit.turn @ Matrix.Translation((x, y, 0)) @ Matrix.Scale(CAR_SCALE, 4) @ Matrix.Translation((-x, -y, 0))
    parking.draw_car(kit, parking.Car("kei", CAR), x, y, 90, False, random.Random(1))


def stairs(k, a, b, y0, top, n, tread, cheek=0.30):
    """玄関階段（a〜b は段の幅、y0 は最初の段）。両脇の袖壁は石積みで、段に沿って上がり、壁の面に当たって終わる"""
    rise = top / n
    end = BACK + (2.0 if k.layout < 2 else 0.0)
    for i in range(n):
        y, z = y0 + tread * i, rise * (i + 1)
        if y >= end:
            break
        calm(k, RISER, box(a, b, y, end, z - rise - (0.1 if i == 0 else 0), z - 0.10))
        calm(k, P.SNOW if k.snow else TREAD, box(a, b, y - 0.04, end, z - 0.10, z))
    if k.layout < 2:                                              # 切り込みの両側の石積み
        calm(k, STONE, box(a - 0.02, a, BACK, end, 0, top), box(b, b + 0.02, BACK, end, 0, top))
    f = lambda y: (y - y0) / tread * rise + rise + 0.18
    y1 = y0 - 0.30
    for u in (a - cheek, b):
        k.add(STONE, ex_x([(y1, LOW), (FACE, LOW), (FACE, f(FACE)), (y1, f(y1))], u, u + cheek))
        k.add(P.SNOW if k.snow else COPING, ex_x([(y1 - 0.06, f(y1) - 0.02), (FACE, f(FACE)), (FACE, f(FACE) + 0.15), (y1 - 0.06, f(y1) + 0.13)], u - 0.04, u + cheek + 0.04))


def post(k, x, y, h, plate=False):
    """門柱と、夜に灯る表札"""
    r = 0.27
    k.add(POST, box(x - r, x + r, y - r, y + r, -0.05, h))
    k.add(P.SNOW if k.snow else FRAME_DK, box(x - r - 0.05, x + r + 0.05, y - r - 0.05, y + r + 0.05, h, h + 0.13))
    if plate:
        k.add(LAMP, box(x - 0.15, x + 0.15, y - r - 0.03, y - r, h - 0.52, h - 0.20), box(x + r, x + r + 0.03, y - 0.15, y + 0.15, h - 0.52, h - 0.20))


def drive(k, a, b):
    """車庫の前のコンクリート。目地と、開口の前の側溝のふた。幅のまま道の縁まで届く。雪では通路と同じく、両脇に雪を残して雪かきする"""
    e, c = -5.0 - OUT, (a + b) / 2
    if k.snow:
        k.ground(P.SNOW_OPEN, box(a, b, e, FACE, -0.05, 0.0))
        a, b = a + 0.28, b - 0.28
    k.ground(DRIVE, box(a, b, e, FACE, -0.05, 0.005))
    k.ground(DRIVE_JOINT, *(box(a, b, y - 0.07, y + 0.07, -0.04, 0.015) for y in (-3.4, -0.75, 1.9)), box(c - 0.05, c + 0.05, e, 4.2, -0.04, 0.015))
    k.ground(GRATE, box(a + 0.1, b - 0.1, 4.28, 4.52, -0.04, 0.02))


def path(k, c, half, y1):
    """階段の前の敷石。雪では両脇に雪を残す"""
    if k.snow:
        k.ground(P.SNOW_OPEN, box(c - half, c + half, -5.0 - OUT, y1, -0.05, 0.0))
        half -= 0.28
    k.path(c, half, -5.0 - OUT, y1)


def shrub(k, x, y, r, h, seed):
    """刈り込んだ低木。左上（光の側）へ寄せた明るい玉を重ねる（station_house.bush より明るい葉。小さい株が草地に黒く沈まない）"""
    blob = wa_parts._blob_geo
    k.add(LEAVES[0], blob(x, y, h * 0.45, r, r, h * 0.50, seed, 0.06))
    k.add(LEAVES[1], blob(x - r * 0.08, y - r * 0.06, h * 0.60, r * 0.92, r * 0.92, h * 0.44, seed + 1, 0.10))
    k.add(LEAVES[2], blob(x - r * 0.30, y - r * 0.12, h * 0.80, r * 0.58, r * 0.58, h * 0.28, seed + 2, 0.12))
    if k.snow:
        k.add(P.SNOW, blob(x, y, h * 0.86, r * 0.78, r * 0.78, h * 0.24, seed + 3, 0.08))


def bed(k, x0, x1, y0, y1, plants):
    """縁石つきの植え込み。plants = [(x, y, 半径, 高さ, 花)]"""
    t = 0.16
    if y0 < -4.5:                                                 # 道の側の縁石は道の縁まで（間に草の線を残さない）。地面の板にして、升の外を切る
        k.ground(P.SNOW if k.snow else KERB, box(x0, x1, -5.0 - OUT, y0 + t, -0.05, 0.03))
    k.add(P.SNOW if k.snow else KERB, box(x0, x1, y0, y0 + t, -0.05, 0.14), box(x0, x1, y1 - t, y1, -0.05, 0.14), box(x0, x0 + t, y0, y1, -0.05, 0.14), box(x1 - t, x1, y0, y1, -0.05, 0.14))
    k.ground(P.SNOW_OPEN if k.snow else BED, box(x0, x1, y0, y1, -0.05, 0.03))
    for i, (x, y, r, h, flower) in enumerate(plants):
        shrub(k, x, y, r, h, 11 + i * 5)
        if flower and not k.snow:
            rnd = random.Random(i)
            for j in range(11):
                t_, q = j * 2.4, r * rnd.uniform(0.25, 0.80)
                k.add(FLOWER, wa_parts._blob_geo(x + q * math.cos(t_), y + q * math.sin(t_), h * (1.02 - 0.32 * (q / r) ** 2), 0.17, 0.17, 0.13, j, 0.05))


def build_garage(k, top):
    a, b, z = 0.55, 3.35, 2.72                                    # 車庫の開口
    s0, s1, y0 = -3.55, -1.65, 2.35                               # 階段の幅と、最初の段
    panel(k, top, [(s0, s1, top), (a, b, z)])
    garage(k, a, b, z)
    stairs(k, s0, s1, y0, top, 12, 0.36)
    drive(k, a - 0.25, b + 0.25)
    c = (s0 + s1) / 2
    path(k, c, 0.85, y0)
    post(k, s0 - 0.17, y0 - 0.55, 1.20, plate=True)
    # 通路と出入り口の間: 2 列の低木。壁ぎわを高く、道の側を低くする
    bed(k, c + 0.85, a - 0.27, -4.85, 4.85, [(-0.72, 4.05, 0.72, 1.50, False), (-0.22, 2.95, 0.52, 0.92, True), (-1.02, 2.45, 0.58, 1.05, False), (-0.27, 1.70, 0.55, 0.90, False),
                                            (-1.16, 1.10, 0.55, 0.85, True), (-0.30, 0.45, 0.56, 0.95, False), (-1.18, -0.15, 0.56, 0.82, False), (-0.30, -0.90, 0.54, 0.80, True),
                                            (-1.18, -1.45, 0.56, 0.85, False), (-0.30, -2.20, 0.56, 0.86, False), (-1.16, -2.75, 0.52, 0.74, True), (-0.30, -3.45, 0.54, 0.76, False), (-1.10, -4.10, 0.52, 0.70, False)])
    bed(k, c - 1.95, c - 0.85, -4.85, 1.20, [(c - 1.40, y, 0.52, h, f) for y, h, f in ((0.55, 0.90, False), (-0.50, 0.78, True), (-1.50, 0.86, False), (-2.50, 0.76, False), (-3.40, 0.70, True), (-4.25, 0.66, False))])


def build_steps(k, top):
    s0, s1, y0 = -1.15, 1.05, 3.65
    panel(k, top, [(s0, s1, top)])
    stairs(k, s0, s1, y0, top, 6, 0.36)
    c = (s0 + s1) / 2
    path(k, c, 0.95, y0)
    for x in (s0 - 0.17, s1 + 0.17):
        post(k, x, y0 - 0.60, 1.35, plate=x > 0)
    # 壁ぎわの植え込み（低木と、袖壁の脇のあじさい）と、通路の両脇
    bed(k, -4.75, s0 - 0.42, 3.35, 4.85, [(-4.10, 4.15, 0.62, 1.10, False), (-3.05, 4.10, 0.68, 1.35, False), (-2.10, 4.10, 0.55, 0.95, True)])
    bed(k, s1 + 0.42, 4.75, 3.35, 4.85, [(2.05, 4.10, 0.55, 0.95, False), (3.05, 4.10, 0.62, 1.10, True), (4.10, 4.15, 0.68, 1.35, False)])
    row = ((1.75, 0.92, False), (0.75, 0.80, True), (-0.25, 0.88, False), (-1.30, 0.78, False), (-2.30, 0.86, True), (-3.30, 0.76, False), (-4.25, 0.72, False))
    for g in (-1, 1):
        x = c + g * 1.52
        bed(k, x - 0.57, x + 0.57, -4.85, 2.45, [(x, y, 0.54, h, f == (g > 0)) if i % 2 else (x, y, 0.54, h, False) for i, (y, h, f) in enumerate(row)])


BUILD = {"garage": build_garage, "steps": build_steps}


# ---------------------------------------------------------------- 石の色
# 面ごとの (色の組, 縦の暗い筋の列, 弱い筋の列, 明るい筋の列)。列は升の辺の左の端から数え、16px が周期。
# 本体の石積みの画面（日なた = 左下を向く面、日陰 = 右下を向く面）の平均と散らばりに合わせた値で、模様はここで作る
_LIT = ([(150, 126, 104), (138, 131, 111), (162, 131, 104), (128, 117, 98), (154, 142, 122), (174, 156, 131), (140, 110, 90), (118, 108, 92), (174, 143, 107)], (2, 3), (11, 12), ())
_SHADE = ([(92, 77, 63), (84, 76, 64), (97, 80, 62), (75, 65, 53), (94, 86, 74), (106, 93, 77), (84, 65, 52), (66, 57, 47), (91, 74, 59)], (3, 4), (), (12, 13))


def masonry(face):
    """石積みの絵（高さ CELL × 幅 64 × SCALE の色）。1〜3px の石を横に並べ、段ごとにずらす"""
    colours, dark, faint, light = (_LIT, _SHADE)[face]
    rnd = random.Random(2106 + face)
    out = np.zeros((CELL, 64, 3))
    for y in range(CELL):
        x = 0
        while x < 64:
            n, c = rnd.choice((1, 1, 1, 2, 2)), rnd.choice(colours)
            v = rnd.uniform(0.88, 1.12)
            out[y, x:x + n] = np.array(c) * v
            x += n
        for i in range(64):
            j = i % 16
            if j in dark:
                out[y, i] *= rnd.uniform(0.50, 0.68)
            elif j in faint:
                out[y, i] *= rnd.uniform(0.76, 0.94)
            elif j in light:
                out[y, i] = np.array((176, 156, 130) if j == light[0] else (126, 108, 88)) * rnd.uniform(0.86, 1.10)
    return out.repeat(SCALE, 0).repeat(SCALE, 1)


def _lay(im, stone, east):
    """石の画素を masonry の色で塗る。段は面の下の辺に沿って傾く。明暗（影）は描いた絵の灰色から取る"""
    yy, xx = np.mgrid[0:CELL, 0:CELL]
    lum = im[..., :3].astype(float).mean(-1)
    for face, on in enumerate((stone & ~east, stone & east)):
        if not on.any():
            continue
        rows = (yy - xx // 2 if face == 0 else yy + xx // 2) % CELL
        ref = np.percentile(lum[on], 80)
        k = np.clip(lum / ref, 0.50, 1.06)[..., None]
        im[on, :3] = np.clip(masonry(face)[rows, xx % (64 * SCALE)] * k, 0, 255)[on]


# ---------------------------------------------------------------- 描く
def _id_material(code):
    """赤 = 種類（0 = ほか・64 = 灯・128 = 地面・255 = 石）、緑 = 右下（世界の東）を向く面"""
    name = f"sg_id_{code}"
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        sep, gt, mix, e = (nt.nodes.new("ShaderNode" + t) for t in ("SeparateXYZ", "Math", "CombineXYZ", "Emission"))
        nt.links.new(nt.nodes.new("ShaderNodeNewGeometry").outputs["True Normal"], sep.inputs[0])
        gt.operation = "GREATER_THAN"
        gt.inputs[1].default_value = 0.5
        nt.links.new(sep.outputs["X"], gt.inputs[0])
        mix.inputs["X"].default_value = _srgb_to_linear(code / 255)
        nt.links.new(gt.outputs[0], mix.inputs["Y"])
        nt.links.new(mix.outputs[0], e.inputs["Color"])
        nt.links.new(e.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
    return m


def _volume(levels):
    """絵を残す画素: 本体の地面の菱形を、壁の高さまで持ち上げた範囲。上の端は、上の段の地面の下の縁とちょうど接する"""
    own = D.building_ground()
    return own, np.any([np.roll(own, -i, 0) for i in range(16 * levels * SCALE + 1)], axis=0)


def _draw(name, kind, layout, snow):
    clear_models()
    set_anchor(GROUND_CY + D.BUILDING_DROP)
    m = M.Model(snow, D.DepotShape(2.0, 2.0))
    k = wa_parts.Builder(m, layout, wa_parts.KAWARA, wa_parts.CREAM)
    BUILD[kind](k, LEVEL * LEVELS[kind])
    for i, ((tag, spec), geos) in enumerate(m.parts.items()):
        ob = mesh_object(f"sg_{i}", *merge(geos), P.make(spec))
        recalc_normals(ob)
        ob.visible_shadow = tag not in ("ground", "calm")
        ob.rotation_euler.z = math.radians(90 * layout)
        ob["code"] = 128 if tag == "ground" else 255 if spec is STONE else 64 if spec is LAMP else 0
    im = M._shoot(os.path.join(R.WORK, name + ".png"))
    cut_alpha(im, D.ALPHA_KEEP)
    sc, sun = bpy.context.scene, bpy.data.lights["sun"]
    keep = sc.eevee.taa_render_samples, sc.render.filter_size
    sc.eevee.taa_render_samples, sc.render.filter_size, sun.use_shadow = 1, 0.01, False
    for ob in sc.objects:
        if ob.type == "MESH":
            ob.data.materials[0] = _id_material(ob.get("code", 0))
    ids = M._shoot(os.path.join(R.WORK, name + "_id.png"))
    sc.eevee.taa_render_samples, sc.render.filter_size, sun.use_shadow = *keep, True
    seen = ids[..., 3] >= 128
    _lay(im, seen & (ids[..., 0] > 200), ids[..., 1] > 128)
    own, volume = _volume(LEVELS[kind])
    im[~volume] = 0
    floor = own.copy()                                            # 地面の板は、本体の地面の菱形ちょうどに切る
    if layout < 2:                                                # 壁のある奥の辺だけは残す（描画の菱形は本体の地面より 1.5px 上で、切ると敷居に草の線が出る）
        half = slice(CELL // 2, None) if layout == 0 else slice(None, CELL // 2)
        for i in range(1, 3 * SCALE + 1):
            floor[:, half] |= np.roll(own, -i, 0)[:, half]
    im[seen & (abs(ids[..., 0].astype(int) - 128) < 40) & ~floor] = 0
    rgb, _ = finalize(im)
    rgb = level_greys.level_steps(rgb, tidy=True)
    lamp = seen & (abs(ids[..., 0].astype(int) - 64) < 30) & (im[..., 3] > 0)
    rgb[lamp] = LAMP_COLOUR
    print(f"[draw] {name} 灯 {int(lamp.sum())} 画素", flush=True)
    return np.dstack([rgb, im[..., 3]])


def sheet(name, kind):
    """シート name を描く"""
    out = np.zeros((2 * CELL, LAYOUTS * CELL, 4), np.uint8)
    layouts, seasons = P.asked(LAYOUTS)
    for snow in seasons:
        for layout in layouts:
            pic = _draw(f"{name}_l{layout}_{'snow' if snow else 'summer'}", kind, layout, snow)
            out[int(snow) * CELL:(int(snow) + 1) * CELL, layout * CELL:(layout + 1) * CELL] = pic
    out[out[..., 3] == 0, :3] = TRANSPARENT
    save_rgba(R.sheet_path(name + ".png"), out)
    print(f"[sheet] {name}")
