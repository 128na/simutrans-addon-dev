"""空港の滑走路の脇の吹き流し（#2092）のシート。1×1 の建物 ami_civic_airport_windsock。舗装も目印の円も無く、草地に物と影だけ。

- シートは列 = 向き、行 = 夏・雪。layout 0 = 筒が南へ流れる、1 = 東、2 = 北（+y = 画面の右上）、3 = 西。建てる欄の「南向き・東向き・北向き・西向き」と、地図を回したときの番号の動きに合わせる。Kit の 90 度回転（0 = 北、1 = 西、2 = 南、3 = 東）とは 2 つずれる
- 長さは単位（1 升 = 10）。画面では、高さ 1 = 7.8px、地面に沿う 1 = 横 6.4px・縦 3.2px
- 柱は 3 列（明・中・暗）。升の中心は画素の境なので、全体を画面で半画素だけ右へ寄せて、柱の中心を画素の真ん中に置く
- 筒の布は少し発光させる。北・西向きは陰の面や口の側が見えるので、発光を足して、縞の読みやすさを南・東向きにそろえる（GLOW）
- 影は、日の向きと濃さはほかの物と同じで、長さだけ縮める。柱が高く、そのままでは升の外へ出て切れるため、高さと筒の長さを縮めた形で落とす（SHADOW）
- 灯は柱の頭の赤い灯だけ（管制塔の航空障害灯と同じ特殊色）。どの向きでも同じ形になるように、画素を直に置く
- 布・柱には雪を積もらせず、雪の行は白い縞の縁を陰の色で囲う

確認用のシートは、アドオンのディレクトリで次を流す（work/2092/ に書く）:
    blender -b --factory-startup --python-exit-code 1 --python blender/airport_windsock.py
"""
import math
import os
import sys

if __name__ == "__main__":
    _HERE = os.path.dirname(os.path.abspath(__file__))
    sys.path[:0] = [_HERE, os.path.join(_HERE, "..", "..", "..", "tools", "blender")]

import bpy
import numpy as np
import sheetlib as R
from mathutils import Matrix, Vector
from sheetlib import core as C
from sheetlib.cells import SHADOW_ALPHA, SPECIAL, _ground_mask, render_cell, save_rgba

import catalog
import fishing as F
import heliport as H
import quay

NAME, LAYOUTS = catalog.AIRPORT_WINDSOCK, catalog.AIRPORT_WINDSOCK_LAYOUTS
CELL, CY = R.CELL, F.CY
RED_LAMP = SPECIAL["light_red"][0]

ORANGE, WHITE, INSIDE = (250, 104, 24), (250, 250, 244), (150, 56, 22)
STEEL, STEEL_DK, CONC, SNOW = (214, 220, 224), (104, 112, 120), (186, 186, 178), (236, 238, 248)
LAMP_SEAT = (72, 80, 88)

POLE, POLE_R = 6.7, 0.165                    # 柱の高さと半径
LENGTH, MOUTH, TAIL = 4.5, 0.58, 0.32        # 筒の長さ、口と先の半径
DROOP = (3, 25)                              # 口と先の垂れの角度
BASE_W, BASE_H = 1.15, 0.24
STRIPES, FINE, SIDES = 5, 4, 20              # 縞の数、縞 1 本の分割、筒の角の数
GLOW = (0.62, 0.36, 0.30, 0.30)              # 布の発光（Kit の回転ごと）
SHADOW = (0.37, 0.56)                        # 影を落とす形の、高さと筒の長さの倍率
HALF_PX = 0.5 / (2 * H.KX)                   # 画面で半画素右へ寄せる x・y の量


def windsock(k, glow, snow=False, length=LENGTH):
    """柱と筒。筒は +y へ流れる"""
    k = F.Kit(place=Matrix.Translation((HALF_PX, HALF_PX, 0)) @ k.m)

    def cloth(verts, faces, rgb):
        ob = k.add(verts, faces, rgb, smooth=True)
        ob.data.materials[0] = C.material("ami_windsock_%02x%02x%02x_%d" % (*rgb, round(glow * 100)), F.linear(rgb), 0.9, emit=glow)

    k.box(0, 0, 0, BASE_W, BASE_W, BASE_H, CONC)
    if snow:
        k.box(0, 0, BASE_H, BASE_W - 0.1, BASE_W - 0.1, 0.10, SNOW)
    k.tube([(0, 0, BASE_H), (0, 0, BASE_H + 0.40)], 0.27, STEEL_DK, 12)     # 根元の継ぎ手
    k.tube([(0, 0, BASE_H), (0, 0, POLE)], POLE_R, STEEL, 16)
    bpy.context.scene.objects[-1].data.materials[0] = C.material("ami_windsock_pole", F.linear(STEEL), 0.7, emit=0.14)   # 草に沈まない明るさ
    # 筒の中心線: 口から先へ、垂れの角度を増やしながら進む
    y0, n = 0.28, STRIPES * FINE
    z = POLE - MOUTH - 0.12
    at, pos = [], Vector((0, y0, z))
    for i in range(n + 1):
        t = i / n
        a = math.radians(DROOP[0] + (DROOP[1] - DROOP[0]) * t)
        r, up = MOUTH + (TAIL - MOUTH) * t, Vector((0, math.sin(a), math.cos(a)))
        at.append([pos + (Vector((1, 0, 0)) * math.cos(q) + up * math.sin(q)) * r for q in (2 * math.pi * j / SIDES for j in range(SIDES))])
        pos = pos + Vector((0, math.cos(a), -math.sin(a))) * (length / n)
    faces = [(i * SIDES + j, i * SIDES + (j + 1) % SIDES, (i + 1) * SIDES + (j + 1) % SIDES, (i + 1) * SIDES + j) for i in range(FINE) for j in range(SIDES)]
    for s in range(STRIPES):
        cloth([v for ring in at[s * FINE:(s + 1) * FINE + 1] for v in ring], faces, WHITE if s % 2 else ORANGE)
    for end in (at[0], at[-1]):                                             # 開いた口の中と、先の穴
        cloth(end, [tuple(range(SIDES))], INSIDE)
    k.tube(at[0] + at[0][:1], 0.055, STEEL, 6)                              # 口の枠と、柱への腕
    for dz in (-0.6, 0.6):
        k.tube([(0, 0, z + dz * MOUTH), (0, y0, z + dz * MOUTH)], 0.07, STEEL_DK, 6)


def shadow(part, rot):
    """升の中に収まる長さに縮めた影の画素。拾い方は fishing.draw_cell の grass と同じ"""
    C.clear_models()
    side = C.TILE + 2 * quay.PAD
    ground = C.mesh_object("ground", *C.box(0, 0, -0.5, side, side, 1.0), quay.shadow_ground())
    bare = R.load_rgba8(render_cell(part + "_bare")).copy()
    windsock(F.Kit(rot), 0.0, length=LENGTH * SHADOW[1])
    for ob in bpy.context.scene.objects:
        if ob.type == "MESH" and ob is not ground:
            ob.scale.z = SHADOW[0]
            ob.visible_camera = False
    cast = R.load_rgba8(render_cell(part + "_cast")).copy()
    return _ground_mask(None, None, CY) & (F._light(cast) < F._light(bare) * F.SHADOW_CUT)


def outlined(cell):
    """雪の行: 白い縞の、外に接する画素を陰の色にして、雪の地面から切り離す"""
    solid, rgb = cell[..., 3] == 255, cell[..., :3].astype(int)
    white = solid & (rgb.min(-1) > 150) & (np.ptp(rgb, -1) < 26)
    white[CY - 14:] = False                                                 # 足元の基礎と
    white[:, CELL // 2 - 1:CELL // 2 + 2] = False                           # 柱の 3 列は除く
    inner = np.ones_like(solid)
    for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
        inner &= np.roll(solid, step, axis)
    edge = white & ~inner
    out = cell.copy()
    out[edge, :3] = np.minimum(rgb[edge], (178, 184, 198))
    return out


def draw(layout, snow):
    """1 つのセル (RGBA) と、灯の画素"""
    part, rot = f"{NAME}_{layout}{'_snow' if snow else ''}", (layout + 2) % 4    # rot = Kit の回転
    C.clear_models()
    windsock(F.Kit(rot), GLOW[rot], snow)
    cell = R.load_rgba8(render_cell(part + "_own")).copy()
    solid = cell[..., 3] >= F.OBJ_ALPHA
    cell[..., 3] = np.where(solid, 255, 0)
    if snow:
        cell = outlined(cell)
    lit, top, cols = np.zeros(solid.shape, bool), round(CY - POLE * C.PX_PER_UNIT * math.sin(math.radians(60))), np.s_[CELL // 2 - 1:CELL // 2 + 2]
    cell[top, cols] = (*LAMP_SEAT, 255)                                     # 灯の台と、その上の 3 × 3 の灯
    cell[top - 3:top, cols] = (*RED_LAMP, 255)
    lit[top - 3:top, cols] = True
    cell[shadow(part, rot) & (cell[..., 3] == 0)] = (0, 0, 0, F.SNOW_SHADOW_ALPHA if snow else SHADOW_ALPHA)
    return cell, lit


def sheet(path):
    """列 = layout、行 0・1 = 夏・雪"""
    C.set_anchor(CY)
    out = np.zeros((2 * CELL, LAYOUTS * CELL, 4), np.uint8)
    lit = np.zeros(out.shape[:2], bool)
    for season in (0, 1):
        for layout in range(LAYOUTS):
            at = np.s_[season * CELL:(season + 1) * CELL, layout * CELL:(layout + 1) * CELL]
            out[at], lit[at] = draw(layout, season == 1)
    rgb, _ = R.finalize(out)
    rgb[lit] = RED_LAMP                                                     # finalize は特殊色をずらすので、その後に塗る
    save_rgba(path, np.dstack([rgb, np.where(out[..., 3] == 0, 255, out[..., 3])]))


if __name__ == "__main__":
    os.makedirs(R.WORK, exist_ok=True)
    C.setup_scene()
    sheet(os.path.join(os.path.dirname(_HERE), "work", "2092", NAME + ".png"))
