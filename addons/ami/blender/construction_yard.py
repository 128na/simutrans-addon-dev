"""工事現場の重機の区画（#2152）のシート。1×1 の建物で、版ごとに 1 枚: earth = 油圧ショベルとブルドーザー、crane = クローラークレーン、
roller = 締固めのローラーとダンプ。

- シートは列 = 向き（4）、行 0・1 = 夏・雪の奥の絵、行 2・3 = 夏・雪の投光器の光（手前の絵。半透明。worksite.py）
- 長さは単位（1 升 = 10）。高いものも足元は升の中に収め、隣の升の上にはみ出さない
- 足元は升の縁までの土の敷き。雪の行は敷きを描かず、機械の足元と通り道に踏み荒らした土を薄く残す（SPOTS と worksite.trampled）
- 会社名・文字・実在の会社の配色は描かない
- 部品の台・影・雪の積もり方は fishing.py の Kit と draw_cell（foot = grass）を使う

確認用のシートは、アドオンのディレクトリで次を流す（work/2152/ に書く。-- の後に版の名前を並べると、その版だけ）:
    blender -b --factory-startup --python-exit-code 1 --python blender/construction_yard.py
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
from sheetlib import core as C
from sheetlib.cells import _ground_mask, save_rgba
from mathutils import Vector

import fishing as F
import heliport as H
import worksite as W

LAYOUTS = 4
CELL = R.CELL

# ---------------------------------------------------------------- 色（sRGB）
YELLOW, YELLOW_DK = (244, 186, 36), (190, 136, 22)
ORANGE, ORANGE_DK = (226, 106, 38), (160, 70, 26)
RED, WHITE = (196, 62, 48), (232, 232, 226)
TRACK, TRACK_HI = (54, 54, 58), (112, 112, 116)
GLASS, FRAME = (92, 132, 160), (60, 64, 68)
STEEL, DARK = (150, 152, 156), (70, 72, 76)
BED, BED_DK = (92, 104, 116), (62, 72, 82)
CONE, POLE = (236, 100, 34), (168, 172, 176)
RUST = (150, 92, 62)
DRUM, DRUM_END = (206, 212, 220), (150, 156, 164)     # ローラーの胴は車体の黄色と差がつく明るい鋼
SOIL_Z = 0.03


def _ground(ob):
    ob["ground"] = True
    return ob


def soil(k, seed):
    """升の縁までの土の敷き（持ち分の外は sheet が切る。worksite.fit_ground）と、車の通ったあと"""
    q = W.GROUND_HALF
    ob = _ground(k.add([(-q, -q, SOIL_Z), (q, -q, SOIL_Z), (q, q, SOIL_Z), (-q, q, SOIL_Z)], [(0, 1, 2, 3)], W.SOIL))
    ob.data.materials[0] = R.noisy_material("ami_works_soil", F.linear(W.SOIL_DARK), F.linear(W.SOIL_LIGHT), scale=3.0, rough=0.95,
                                            ramp=(0.35, 0.65), world=True)
    for y in (-3.3, -2.7):
        _ground(k.add([(-4.2, y - 0.14, SOIL_Z + 0.01), (4.2, y - 0.14, SOIL_Z + 0.01), (4.2, y + 0.14, SOIL_Z + 0.01),
                       (-4.2, y + 0.14, SOIL_Z + 0.01)], [(0, 1, 2, 3)], W.SOIL_DARK))


def heap(k, x, y, r, h):
    """土の小さな山"""
    k.lathe((x, y, 0), (0, 0, 1), ((r, 0.0), (r * 0.65, h * 0.6), (0.12, h)), W.SOIL_LIGHT, 14, smooth=False)


def tracks(k, length, gauge, width=0.62, height=0.66):
    """履帯 2 本（長手は x）"""
    for s in (-1, 1):
        y = s * gauge
        k.box(0, y, 0.06, length, width, height, TRACK)
        for end in (-1, 1):
            k.tube([(end * length / 2, y - width / 2, 0.06 + height / 2), (end * length / 2, y + width / 2, 0.06 + height / 2)], height / 2, TRACK, 12)
        k.box(0, y + s * (width / 2 + 0.02), 0.28, length - 0.5, 0.06, 0.20, TRACK_HI)


def beam(k, p0, p1, r, rgb):
    k.tube([p0, p1], r, rgb, 4)


def excavator(k):
    """油圧ショベル。腕は +x"""
    tracks(k, 2.9, 0.78)
    k.box(0.0, 0.0, 0.74, 1.2, 1.1, 0.22, DARK)
    k.box(-0.35, 0.0, 0.94, 2.1, 1.8, 0.8, YELLOW)
    k.box(-1.5, 0.0, 0.94, 0.5, 1.8, 0.95, YELLOW_DK)                      # おもり
    k.box(0.25, 0.55, 1.74, 1.05, 0.7, 0.95, GLASS)                          # 運転席（手前の窓）
    k.box(0.25, 0.55, 2.69, 1.15, 0.8, 0.12, YELLOW)
    for x in (-0.28, 0.78):
        k.box(x, 0.55, 1.74, 0.10, 0.74, 0.95, FRAME)
    elbow, tip = (2.05, -0.3, 3.55), (3.45, -0.3, 1.35)
    beam(k, (0.55, -0.3, 1.7), elbow, 0.30, YELLOW)
    beam(k, elbow, tip, 0.22, YELLOW)
    beam(k, (1.1, -0.3, 1.75), (1.75, -0.3, 2.95), 0.09, STEEL)             # 油圧の棒
    k.box(3.55, -0.3, 0.55, 0.95, 0.9, 0.55, DARK)                           # バケット
    k.box(3.95, -0.3, 0.35, 0.28, 0.9, 0.3, STEEL)
    heap(k, 3.55, -0.3, 0.75, 0.55)


def bulldozer(k):
    """ブルドーザー。排土板は +x"""
    tracks(k, 2.5, 0.72)
    k.box(0.2, 0.0, 0.7, 2.1, 1.05, 0.75, ORANGE)                            # 機関の覆い
    k.box(-0.75, 0.0, 0.7, 0.9, 1.4, 0.55, ORANGE_DK)
    k.box(-0.7, 0.0, 1.25, 0.95, 1.1, 0.95, GLASS)
    k.box(-0.7, 0.0, 2.2, 1.15, 1.3, 0.14, ORANGE)
    for s in (-1, 1):
        k.box(-1.15, s * 0.55, 1.25, 0.1, 0.1, 0.95, FRAME)
    k.tube([(0.65, 0.3, 1.4), (0.65, 0.3, 2.35)], 0.11, DARK, 8)              # 煙突
    for s in (-1, 1):
        beam(k, (0.0, s * 1.02, 0.55), (1.95, s * 1.02, 0.55), 0.10, DARK)
    k.box(2.15, 0.0, 0.08, 0.28, 2.7, 1.1, STEEL)                            # 排土板
    k.box(2.0, 0.0, 1.08, 0.16, 2.7, 0.14, DARK)
    heap(k, 2.95, 0.2, 0.9, 0.6)


def cone(k, x, y):
    k.box(x, y, 0.0, 0.42, 0.42, 0.08, DARK)
    k.lathe((x, y, 0.08), (0, 0, 1), ((0.17, 0), (0.035, 0.62)), CONE, 10)
    k.lathe((x, y, 0.34), (0, 0, 1), ((0.118, 0), (0.094, 0.14)), WHITE, 10)


def mast(k, x, y, height=5.2):
    """投光器の柱と 2 灯。灯の面は夜も白い"""
    k.box(x, y, 0.0, 0.7, 0.7, 0.35, DARK)
    k.tube([(x, y, 0.3), (x, y, height)], 0.11, POLE, 8)
    k.box(x, y, height - 0.12, 0.18, 1.2, 0.12, DARK)
    for s in (-1, 1):
        k.box(x + 0.02, y + s * 0.45, height, 0.34, 0.52, 0.46, DARK)
        for dx, sx in ((0.22, 0.07), (-0.18, 0.06)):                        # 前後の両方に光る面（向きを変えても見える）
            lamp = k.add(*C.box(x + dx, y + s * 0.45, height + 0.23, sx, 0.40, 0.34, 0.0), WHITE)
            lamp["lamp"] = True
            lamp["snowless"] = True


def earth(k):
    excavator(k.at(-0.4, 1.9, 0, 0))
    bulldozer(k.at(0.2, -1.6, 0, 180))
    mast(k, -3.9, -0.2)
    for x, y in ((3.4, -3.4), (4.0, -2.3), (-3.6, -3.4)):
        cone(k, x, y)


def lattice(k, foot, head, wide=0.30, n=9):
    """ラチスのジブ。foot から head への 2 面の弦材と斜材"""
    a, b = Vector(foot), Vector(head)
    for s in (-1, 1):
        off0, off1 = Vector((0, s * wide, 0)), Vector((0, s * wide * 0.45, 0))
        low, high = a + off0, b + off1
        up0, up1 = Vector((-0.18, 0, 0.42)), Vector((-0.10, 0, 0.22))
        beam(k, tuple(low), tuple(high), 0.085, RED)
        beam(k, tuple(low + up0), tuple(high + up1), 0.085, RED)
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            p = low.lerp(high, t0) + (up0.lerp(up1, t0) if i % 2 else Vector((0, 0, 0)))
            q = low.lerp(high, t1) + (Vector((0, 0, 0)) if i % 2 else up0.lerp(up1, t1))
            beam(k, tuple(p), tuple(q), 0.055, RED if (i // 3) % 2 == 0 else WHITE)


def crane(k):
    """クローラークレーン。ジブは +x の上へ。足元は升の中"""
    m = k.at(-1.3, 0.35, 0, 0)
    tracks(m, 3.2, 1.05, 0.7, 0.72)
    m.box(-0.3, 0.0, 0.82, 2.3, 1.9, 0.95, WHITE)
    m.box(-0.3, 0.0, 1.1, 2.34, 1.94, 0.22, RED)
    m.box(-1.75, 0.0, 0.82, 0.65, 1.9, 1.15, DARK)                            # おもり
    m.box(0.55, 0.62, 1.77, 0.85, 0.64, 0.95, GLASS)
    m.box(0.55, 0.62, 2.72, 0.95, 0.74, 0.12, WHITE)
    head = (3.6, 0.0, 10.6)
    lattice(m, (0.8, -0.2, 1.75), head)
    for s in (-1, 1):                                                        # 支えの柱と、先へ張る索
        beam(m, (-0.9, s * 0.55 - 0.2, 1.75), (-1.25, -0.2, 4.4), 0.08, DARK)
    beam(m, (-1.25, -0.2, 4.4), head, 0.035, DARK)
    beam(m, (-1.25, -0.2, 4.4), (-1.9, -0.2, 1.9), 0.035, DARK)
    beam(m, head, (3.6, 0.0, 3.2), 0.035, DARK)
    m.box(3.6, 0.0, 2.75, 0.34, 0.34, 0.5, YELLOW)                           # フック
    for s in (-1, 1):
        beam(m, (3.6, 0.0, 2.8), (3.6, s * 1.15, 2.1), 0.03, DARK)
    m.box(3.6, 0.0, 1.75, 0.34, 2.9, 0.34, RUST)                             # つった鋼材
    for i in range(3):                                                       # 地面の鋼材
        k.box(1.6, -3.0 + 0.38 * i, 0.08, 3.6, 0.26, 0.26, RUST)
    for x in (0.4, 2.8):
        k.box(x, -2.62, 0.0, 0.3, 1.2, 0.08, DARK)
    mast(k, -3.9, -3.2)
    for x, y in ((3.9, -3.9), (3.9, 2.9)):
        cone(k, x, y)


def roller(k):
    """締固めのローラー。前が +x"""
    k.tube([(1.15, -1.0, 0.86), (1.15, 1.0, 0.86)], 0.86, DRUM, 20, ends=DRUM_END)
    k.tube([(1.15, -1.05, 0.86), (1.15, 1.05, 0.86)], 0.24, DARK, 10)
    for s in (-1, 1):
        k.box(1.15, s * 1.15, 0.9, 1.2, 0.18, 0.55, YELLOW)
        k.tube([(-1.1, s * 0.62, 0.62), (-1.1, s * 1.08, 0.62)], 0.62, TRACK, 14, ends=TRACK_HI)
    k.box(1.15, 0.0, 1.76, 1.0, 2.48, 0.16, YELLOW)
    k.box(-0.85, 0.0, 0.72, 1.9, 1.15, 0.85, YELLOW)
    k.box(-0.7, 0.0, 1.57, 0.5, 0.7, 0.45, DARK)                             # 運転席
    for x in (-1.25, -0.1):
        for s in (-1, 1):
            k.box(x, s * 0.55, 1.57, 0.08, 0.08, 1.15, FRAME)
    k.box(-0.68, 0.0, 2.72, 1.4, 1.35, 0.13, YELLOW)


def dump(k):
    """ダンプ。前（運転台）が +x"""
    for x in (-1.75, -0.65, 1.55):
        for s in (-1, 1):
            k.tube([(x, s * 0.72, 0.5), (x, s * 1.12, 0.5)], 0.5, TRACK, 14, ends=TRACK_HI)
    k.box(-0.1, 0.0, 0.55, 4.2, 1.0, 0.35, DARK)
    k.box(1.65, 0.0, 0.85, 1.25, 2.0, 1.35, WHITE)
    k.box(2.0, 0.0, 1.55, 0.6, 2.04, 0.55, GLASS)
    for s in (-1, 1):
        k.box(-0.95, s * 1.02, 0.95, 2.8, 0.14, 0.95, BED)
    k.box(0.4, 0.0, 0.95, 0.14, 2.1, 1.2, BED_DK)
    k.box(-2.33, 0.0, 0.95, 0.14, 2.1, 0.95, BED_DK)
    k.box(-0.95, 0.0, 0.95, 2.8, 2.0, 0.12, BED_DK)
    k.box(-0.95, 0.0, 1.05, 2.5, 1.8, 0.55, W.SOIL)
    heap(k.at(0, 0, 1.55, 0), -0.95, 0.0, 0.95, 0.55)


def rollers(k):
    roller(k.at(0.7, 1.9, 0, 0))
    dump(k.at(-0.3, -1.4, 0, 180))
    mast(k, -3.9, 1.2)
    for x, y in ((3.9, -3.3), (3.9, -0.2), (-3.6, -3.6)):
        cone(k, x, y)


KINDS = {"earth": earth, "crane": crane, "roller": rollers}
for _i, (_n, _f) in enumerate(KINDS.items()):
    F.KINDS[f"works_{_n}"] = lambda k, f=_f, seed=_i: (soil(k, seed), f(k))
    F.KINDS[f"works_{_n}_snow"] = _f


# 雪の上で土がのぞく所（向き 0 の地面の座標の (x, y, 半径 x, 半径 y)）: 機械の足元と通り道
SPOTS = {
    "earth": ((-0.4, 1.9, 2.4, 1.5), (0.2, -1.6, 2.3, 1.6), (3.4, -0.4, 1.3, 1.3), (1.2, 0.2, 2.6, 0.7)),
    "crane": ((-1.4, 0.35, 2.6, 2.0), (1.4, -2.7, 2.6, 1.0), (2.4, 0.4, 1.4, 1.3), (0.2, -1.2, 1.2, 1.6)),
    "roller": ((0.7, 1.9, 2.4, 1.4), (-0.4, -1.4, 2.8, 1.6), (1.9, 0.3, 1.0, 1.9), (-2.2, 0.3, 1.0, 1.9)),
}
SPREAD = {"earth": 1.85, "crane": 1.7, "roller": 1.75}                                             # SPOTS の半径の倍率。物の下に隠れる分を見込み、見える土が面の 3〜5 割になる大きさ


def _trample(cell, kind, layout, dia, seed):
    """雪のセルの、物の無い所（影を含む）の下に土を敷く。影は土の上に重ねる。返り値は土がのぞく割合"""
    x, y = W.ground_xy(dia)
    t = math.radians(-90 * layout)
    x, y = x * math.cos(t) - y * math.sin(t), x * math.sin(t) + y * math.cos(t)      # 向き 0 の座標へ戻す
    soil = np.where(dia, W.trampled(x, y, [(a, b, c * SPREAD[kind], d * SPREAD[kind]) for a, b, c, d in SPOTS[kind]], seed), 0.0)
    soil = np.where(cell[..., 3] == 255, 0.0, soil)
    a_soil = soil * W.SNOW_SOIL_ALPHA / 255
    a_top = cell[..., 3] / 255 * (cell[..., 3] < 255)                               # 影
    alpha = a_top + a_soil * (1 - a_top)
    on = (soil > 0) & (alpha > 0)
    cell[on, :3] = np.where((a_top > 0)[..., None], W.SNOW_SOIL_SHADE, W.SNOW_SOIL)[on]
    cell[on, 3] = np.clip(np.rint(alpha[on] * 255), 0, 255)
    return float((soil[dia] > 0.25).mean())


def _mask(name, key, cell, alpha=128):
    """draw_cell の直後の場面で、ob[key] の面が見えている不透明な画素（覆われ方が alpha 以上）。材質は戻す"""
    parts = [ob for ob in bpy.context.scene.objects if ob.type == "MESH" and not ob.hide_render]
    keep = [ob.data.materials[0] for ob in parts]
    for ob in parts:
        ob.data.materials[0] = F._lamp_material(bool(ob.get(key)))
    seen = (R.load_rgba8(F.render_cell(f"{name}_{key}"))[..., 3] >= alpha) & (cell[..., 3] == 255)
    for ob, m in zip(parts, keep):
        ob.data.materials[0] = m
    return seen


def _bare(name):
    """draw_cell の直後の場面で、敷き（ob["ground"]）を隠して描いた物だけのセル"""
    ground = [ob for ob in bpy.context.scene.objects if ob.type == "MESH" and ob.get("ground") and not ob.hide_render]
    for ob in ground:
        ob.hide_render = True
    bare = R.load_rgba8(F.render_cell(f"{name}_noground")).copy()
    for ob in ground:
        ob.hide_render = False
    return bare


def sheet(name, path):
    """版 name（KINDS の名前）のシート 1 枚"""
    C.set_anchor(F.CY)
    out = np.zeros((4 * CELL, LAYOUTS * CELL, 4), np.uint8)
    lit = np.zeros((2 * CELL, LAYOUTS * CELL), bool)
    dia = _ground_mask(None, None, F.CY)
    for season, tail in enumerate(("", "_snow")):
        for layout in range(LAYOUTS):
            part = f"works_{name}_{layout}{tail}"
            col = slice(layout * CELL, (layout + 1) * CELL)
            at = slice(season * CELL, (season + 1) * CELL), col
            out[at] = cell = F.draw_cell(part, f"works_{name}{tail}", "grass", layout, H.ROAD_SNOW() if season else None).copy()
            ground = _mask(part, "ground", cell)
            lit[at] = _mask(part, "lamp", cell)
            objects = (cell[..., 3] == 255) & ~ground
            if not season:
                W.fit_ground(out[at], _mask(part, "ground", cell, F.OBJ_ALPHA), dia, 41 + layout, _bare(part), F.OBJ_ALPHA)
            if season:
                print(f"[snow] {name} 向き {layout}: 土がのぞく割合 {_trample(out[at], name, layout, dia, 11 + layout):.0%}")
            out[(2 + season) * CELL:(3 + season) * CELL, col] = W.pool(dia, dia & ~objects)
    rgb, _ = R.finalize(out[:2 * CELL])
    rgb[lit] = W.LAMP_RGB                                        # finalize は特殊色をずらすので、その後に塗る
    alpha = np.where(out[:2 * CELL, :, 3] == 0, 255, out[:2 * CELL, :, 3])
    front = out[2 * CELL:]
    front[front[..., 3] == 0, :3] = rgb[0, 0]
    save_rgba(path, np.concatenate([np.dstack([rgb, alpha]), front]).astype(np.uint8))


if __name__ == "__main__":
    _OUT = os.path.join(os.path.dirname(_HERE), "work", "2152")
    os.makedirs(R.WORK, exist_ok=True)
    os.makedirs(_OUT, exist_ok=True)
    C.setup_scene()
    for _n in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(KINDS)):
        sheet(_n, os.path.join(_OUT, f"construction_yard_{_n}.png"))
