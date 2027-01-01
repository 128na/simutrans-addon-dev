"""鉄道の信号扱所（#2124）のシート。1×1 の建物。1 階は窓の少ない機器室、2 階は線路側と両脇に連続窓、外階段つき。

- シートは列 = 向き、行 = 夏・雪。layout 0〜3 = 線路側（連続窓の正面）が南・東・北・西（fishing.py と同じ。作りは正面が -y の layout 0 だけで書く）
- 見える側面は、layout 0 = 正面と右の妻（外階段）、1 = 正面と左の妻、2 = 背面と左の妻、3 = 背面と右の妻。外階段は右の妻から背面の踊り場へ回し、正面の見えない向きにも手がかりを残す
- 長さは単位（1 升 = 10）。画面では、高さ 1 = 7.8px、地面に沿う 1 = 横 6.4px・縦 3.2px。庇は、出の 0.82 倍の高さだけ下の壁を隠すので、窓の上の端はそれより低い所まで延ばす
- 夜の灯り: 窓ガラスの画素を特殊色で塗る（ob["lamp"]）。夜はどれも同じ黄で、昼は下が LAMP（青みの灰）、庇の陰の上の段が LAMP_DIM（暗い灰）。窓の方立と、窓ぎわの制御盤の影は普通の色
- 壁の色は WALLS の 2 案。部品の台・影・雪の積もり方は fishing.py の Kit と draw_cell（foot = grass）、足元の砂利は rail_material_yard.py を使う（雪の行は砂利を描かない）

確認用のシートは、アドオンのディレクトリで次を流す（work/2124/signal_box.png。-- の後に A・B を並べると、壁の色ごとに signal_box_A.png・_B.png）:
    blender -b --factory-startup --python-exit-code 1 --python blender/signal_box.py
"""
import os
import sys

if __name__ == "__main__":
    _HERE = os.path.dirname(os.path.abspath(__file__))
    sys.path[:0] = [_HERE, os.path.join(_HERE, "..", "..", "..", "tools", "blender")]

import numpy as np
import sheetlib as R
from sheetlib import core as C
from sheetlib.cells import SPECIAL, save_rgba

import fishing as F
import heliport as H
from rail_material_yard import gravel

LAYOUTS = 4
CELL = R.CELL
LAMP_DIM = SPECIAL["window_lit2"][0]                            # 庇の陰になるガラスの上の段

# ---------------------------------------------------------------- 色（sRGB）
# 壁・1 階の壁（少し沈める）・目地と雨だれ
WALLS = {"A": ((236, 226, 198), (222, 211, 182), (190, 178, 150)),   # 薄いクリーム
         "B": ((197, 201, 201), (180, 185, 186), (146, 152, 154))}   # 明るい灰
DEFAULT = "A"
SLAB, SLAB_DK = (230, 230, 224), (150, 150, 146)                # 庇・床の帯の縁と、その下の面
ROOF, ROOF_LINE = (150, 158, 152), (126, 134, 130)              # 屋上の防水と継ぎ目
ROOF_TONES = (1.0, 0.95, 1.03, 0.97, 1.01)                      # 防水の帯ごとの色の差
ROOF_STAIN = 0.91                                               # 雨染みの濃い所（帯の色に掛ける）
PLINTH = (122, 120, 116)
FRAME, MULLION = (58, 66, 70), (244, 246, 244)                  # 窓の枠と方立
GLASS = (62, 78, 90)                                            # 灯らない窓
DESK = (66, 78, 76)                                             # 窓ぎわの制御盤
DOOR, DOOR_DK = (98, 128, 120), (64, 84, 80)
LOUVER, LOUVER_DK = (168, 172, 170), (92, 98, 98)
STEP, STRINGER, RAIL = (162, 166, 164), (78, 92, 90), (78, 92, 90)
TREAD, UNDER = (226, 228, 220), (204, 190, 160)                 # 階段の踏板（踊り場より明るく）と、階段の下の陰になる壁
UNIT, UNIT_DK = (214, 216, 210), (84, 90, 92)
PIPE, CONC = (176, 174, 164), (172, 170, 162)

# ---------------------------------------------------------------- 寸法
X0, X1, Y0, Y1 = -4.0, 3.0, -2.5, 2.1                           # 建物の外の面
FLOOR, TOP = 2.55, 5.05                                         # 2 階の床・庇の下の面
SILL, HEAD, SHADE_Z = 3.16, 4.78, 4.16                          # 連続窓の下・上の端と、庇の陰の境
EAVE, SLAB_H = 0.55, 0.34
WALL_EMIT = 0.16
STAIR_W = 0.95


def side(k, name):
    """壁の面の台: x が面に沿い（外から見て右が +）、-y が外。(台, 面の長さ)"""
    cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2
    return {"front": (k.at(cx, Y0, 0, 0), X1 - X0), "right": (k.at(X1, cy, 0, 90), Y1 - Y0),
            "back": (k.at(cx, Y1, 0, 180), X1 - X0), "left": (k.at(X0, cy, 0, 270), Y1 - Y0)}[name]


def panel(f, u0, u1, z0, z1, d, rgb, lamp=None):
    """壁の面から d だけ出た板"""
    ob = f.add(*C.box((u0 + u1) / 2, -d / 2, (z0 + z1) / 2, u1 - u0, d, z1 - z0, 0.0), rgb)
    ob["snowless"] = True
    if lamp:
        ob["lamp"] = lamp
    return ob


def ribbon(f, u0, u1, n, desks=()):
    """方立で n 枚に区切った連続窓。desks は制御盤の影の見える枚の番号"""
    panel(f, u0 - 0.10, u1 + 0.10, SILL - 0.12, HEAD + 0.06, 0.05, FRAME)
    panel(f, u0, u1, SILL, SHADE_Z, 0.07, F.LAMP, "glass")
    panel(f, u0, u1, SHADE_Z, HEAD, 0.07, LAMP_DIM, "dim")
    w = (u1 - u0) / n
    for i in desks:
        panel(f, u0 + w * i + 0.1, u0 + w * (i + 1) - 0.1, SILL, SILL + 0.34, 0.08, DESK)
    for i in range(n + 1):
        u, t = u0 + w * i, 0.065                                # 画面で 1px 弱。太いと、連続窓でなく 1 枚ずつの窓に見える
        panel(f, u - t, u + t, SILL - 0.02, HEAD, 0.11, MULLION)
    panel(f, u0 - 0.16, u1 + 0.16, SILL - 0.24, SILL - 0.06, 0.20, SLAB)        # 窓台


def window(f, u, w, z0, z1, lamp=None):
    panel(f, u - w / 2 - 0.12, u + w / 2 + 0.12, z0 - 0.12, z1 + 0.12, 0.06, FRAME)
    panel(f, u - w / 2, u + w / 2, z0, z1, 0.09, F.LAMP if lamp else GLASS, lamp)
    panel(f, u - 0.07, u + 0.07, z0, z1, 0.12, MULLION)
    panel(f, u - w / 2 - 0.16, u + w / 2 + 0.16, z0 - 0.26, z0 - 0.10, 0.15, SLAB)


def louver(f, u, w, z0, z1):
    """換気口の羽根板"""
    panel(f, u - w / 2 - 0.08, u + w / 2 + 0.08, z0 - 0.08, z1 + 0.08, 0.06, LOUVER)
    z = z0
    while z < z1 - 0.05:
        panel(f, u - w / 2, u + w / 2, z, z + 0.13, 0.08, LOUVER_DK)
        z += 0.27


def door(f, u, w, z, h=1.85, leaves=1, pane=False):
    panel(f, u - w / 2 - 0.12, u + w / 2 + 0.12, z, z + h + 0.12, 0.06, DOOR_DK)
    for i in range(leaves):
        a = u - w / 2 + w * i / leaves
        panel(f, a + 0.04, a + w / leaves - 0.04, z + 0.05, z + h, 0.10, DOOR)
    if pane:
        panel(f, u - 0.22, u + 0.22, z + 1.05, z + 1.55, 0.13, F.LAMP, "glass")


def railing(k, pts, h=0.95, posts=()):
    """手すり: 上の棒・中の棒・支柱"""
    for dz, r in ((h, 0.085), (h * 0.5, 0.055)):
        k.tube([(x, y, z + dz) for x, y, z in pts], r, RAIL, 6)
    for x, y, z in posts:
        k.tube([(x, y, z), (x, y, z + h)], 0.07, RAIL, 6)


def stair(k):
    """右の妻に沿って奥へ上がり、背面へ回る踊り場に着く外階段"""
    x0, x1 = X1 + 0.06, X1 + 0.06 + STAIR_W
    ya, yb = Y0 - 0.15, 1.25                                    # 上り口と、踊り場の手前の端
    n = 7                                                       # 1 段が画面で横 4px・高さ 2px。細かくすると段の形が消えて柵に見える
    run, rise, t = (yb - ya) / n, FLOOR / (n + 1), 0.15
    for i in range(n):
        y, z = ya + run * (i + 0.5), rise * (i + 1)
        k.box((x0 + x1) / 2 + 0.03, y, z - t, STAIR_W + 0.06, run, t, TREAD)     # 踏板は側桁より外へ出し、横からも段々に見せる
        low = max(0.0, z - t - 0.36)
        k.box((x0 + x1) / 2, y, low, STAIR_W - 0.02, run, z - t - low, STRINGER)  # 段の下をふさぐ（すき間の日が壁に点々と落ちないように）
    for x in (x0 + 0.03, x1 - 0.03):                            # 側桁。上の端は踏板の下に納める
        v = [(x + s * 0.05, y, z) for s in (-1, 1) for y, z in ((ya, 0), (yb, FLOOR - 0.72), (yb, FLOOR - 0.28), (ya, 0.08))]
        k.add(v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], STRINGER)
    k.add([(X1 + 0.03, y, z) for y, z in ((Y0, 0.0), (Y1, 0.0), (Y1, FLOOR - 0.24), (yb, FLOOR - 0.24), (Y0, 0.2))], [(0, 1, 2, 3, 4)], UNDER)
    y1, bx = Y1 + 1.05, 1.35                                    # 踊り場: 妻の角から背面の扉の前まで
    for cx, cy, sx, sy in (((x0 + x1) / 2, (yb + y1) / 2, STAIR_W, y1 - yb), ((bx + x0) / 2, (Y1 + y1) / 2 + 0.03, x0 - bx, y1 - Y1 - 0.06)):
        k.box(cx, cy, FLOOR - 0.20, sx, sy, 0.20, STEP)
    k.box((bx + x1) / 2, y1 - 0.03, FLOOR - 0.26, x1 - bx, 0.10, 0.24, STRINGER)
    k.box(x1 - 0.03, (yb + y1) / 2, FLOOR - 0.26, 0.10, y1 - yb, 0.24, STRINGER)
    for x in (bx + 0.1, x1 - 0.1):
        k.tube([(x, y1 - 0.1, 0), (x, y1 - 0.1, FLOOR - 0.2)], 0.11, STRINGER, 8)
    xr, yr = x1 - 0.05, y1 - 0.05
    rise_pts = [(xr, ya + (yb - ya) * t, FLOOR * t + 0.1 * (1 - t)) for t in (0.04, 0.36, 0.68)]
    k.tube([(x, y, z + 0.95) for x, y, z in (rise_pts[0], (xr, yb, FLOOR))], 0.075, RAIL, 6)      # 段の所は上の棒だけ。中の棒を通すと踏板が隠れる
    for x, y, z in rise_pts[::2]:
        k.tube([(x, y, z), (x, y, z + 0.95)], 0.06, RAIL, 6)
    path = [(xr, yb, FLOOR), (xr, yr, FLOOR), (bx + 0.05, yr, FLOOR), (bx + 0.05, Y1 + 0.1, FLOOR)]
    railing(k, path, posts=path[:3] + [((xr + bx) / 2, yr, FLOOR)])


def roof(k, snow):
    """張り出した平屋根と、屋上の設備。雪の行は防水が隠れるので、色むらを付けない"""
    cx, cy, sx, sy = (X0 + X1) / 2, (Y0 + Y1) / 2, X1 - X0 + 2 * EAVE, Y1 - Y0 + 2 * EAVE
    k.box(cx, cy, TOP, sx - 0.16, sy - 0.16, 0.10, SLAB_DK)
    k.box(cx, cy, TOP + 0.08, sx, sy, SLAB_H - 0.08, SLAB)
    z, t = TOP + SLAB_H, 0.26
    k.box(cx, cy, z - 0.02, sx - 2 * t, sy - 2 * t, 0.04, ROOF)
    if not snow:
        w = (sx - 2 * t) / len(ROOF_TONES)
        for i, tone in enumerate(ROOF_TONES):                   # 防水の帯。帯ごとの色の差に、大きくぼけた雨染みを重ねる
            ob = k.add(*C.box(cx - sx / 2 + t + w * (i + 0.5), cy, z + 0.01, w, sy - 2 * t, 0.03, 0.0), ROOF)
            ob.data.materials[0] = R.noisy_material(f"ami_signal_box_roof_{i}", F.linear(F.shade(ROOF, tone * ROOF_STAIN)), F.linear(F.shade(ROOF, tone * 1.04)),
                                                    scale=0.55, rough=0.9, ramp=(0.38, 0.58), world=True)
    for i in range(1, 5):
        k.box(cx - sx / 2 + t + (sx - 2 * t) * i / 5, cy, z, 0.10, sy - 2 * t, 0.05, ROOF_LINE)
    for s in (-1, 1):                                           # 低い立ち上がり
        k.box(cx, cy + s * (sy - t) / 2, z - 0.02, sx, t, 0.14, SLAB)
        k.box(cx + s * (sx - t) / 2, cy, z - 0.02, t, sy - 2 * t, 0.14, SLAB)
    # 室外機 2 台・換気の筒・無線の空中線
    for x in (-2.35, -0.95):
        k.box(x, 0.85, z, 1.0, 0.72, 0.12, UNIT_DK)
        k.box(x, 0.85, z + 0.12, 1.08, 0.70, 0.66, UNIT)
        fan = k.at(x, 0.85)
        for s in (-1, 1):
            fan.lathe((0.0, s * 0.35, z + 0.45), (0, s, 0), ((0.25, 0.0), (0.25, 0.03)), UNIT_DK, 14, smooth=False)
    k.tube([(1.0, 1.2, z), (1.0, 1.2, z + 0.5)], 0.22, LOUVER, 10)
    k.lathe((1.0, 1.2, z + 0.48), F.UP, ((0.36, 0), (0.36, 0.12), (0.08, 0.26)), LOUVER, 10)
    k.tube([(2.45, 1.45, z), (2.45, 1.45, z + 0.5)], 0.13, UNIT_DK, 8)
    k.tube([(2.45, 1.45, z + 0.4), (2.45, 1.45, z + 1.7)], 0.07, LOUVER, 6)


def body(k, wall):
    """躯体・窓・扉"""
    upper, lower, line = wall
    cx, cy, sx, sy = (X0 + X1) / 2, (Y0 + Y1) / 2, X1 - X0, Y1 - Y0
    for z0, z1, rgb in ((0, FLOOR, lower), (FLOOR, TOP, upper)):
        ob = k.add(*C.box(cx, cy, (z0 + z1) / 2, sx, sy, z1 - z0, 0.0), rgb)
        ob["snowless"] = True
        bsdf = ob.data.materials[0].node_tree.nodes["Principled BSDF"]      # 日陰の妻でも壁の色が沈まないように、わずかに発光させる
        bsdf.inputs["Emission Color"].default_value = (*F.linear(rgb), 1.0)
        bsdf.inputs["Emission Strength"].default_value = WALL_EMIT
    for name in ("front", "right", "back", "left"):
        f, n = side(k, name)
        h = n / 2
        panel(f, -h - 0.06, h + 0.06, 0, 0.32, 0.07, PLINTH)
        panel(f, -h - 0.10, h + 0.10, FLOOR - 0.14, FLOOR + 0.10, 0.12, SLAB)   # 床の帯
        panel(f, -h - 0.02, h + 0.02, FLOOR - 0.24, FLOOR - 0.14, 0.03, line)   # 帯の下の陰
    f, n = side(k, "front")
    ribbon(f, -n / 2 + 0.34, n / 2 - 0.34, 7, (1, 2, 4, 5))
    door(f, 2.15, 1.35, 0.1, leaves=2)
    panel(f, 1.35, 2.95, 2.06, 2.18, 0.42, SLAB)                # 扉の小さな庇
    louver(f, 0.35, 0.95, 0.85, 1.75)
    window(f, -1.15, 0.72, 1.15, 1.80)
    louver(f, -2.60, 0.95, 0.85, 1.75)
    f, n = side(k, "left")
    ribbon(f, -n / 2 + 0.34, n / 2 - 0.34, 4, (2,))
    louver(f, 1.15, 0.95, 0.85, 1.75)
    window(f, -0.85, 0.72, 1.15, 1.80)
    f, n = side(k, "right")
    ribbon(f, -n / 2 + 0.34, n / 2 - 0.95, 3, (1,))
    f, n = side(k, "back")                                      # 外から見て右が -x
    door(f, -2.62, 0.95, FLOOR + 0.05, 1.75, pane=True)
    panel(f, -3.25, -1.95, FLOOR + 1.98, FLOOR + 2.10, 0.50, SLAB)
    window(f, -0.55, 0.95, 3.55, 4.40, "glass")
    window(f, 1.95, 1.25, 3.55, 4.40, "glass")
    door(f, -0.45, 0.95, 0.1)
    panel(f, -0.60, -0.30, 2.06, 2.26, 0.20, F.LAMP, "glass")   # 扉の上の小さな灯
    louver(f, 1.15, 0.95, 0.85, 1.75)
    louver(f, 2.55, 0.95, 0.85, 1.75)
    f.tube([(3.25, -0.14, 0.1), (3.25, -0.14, TOP)], 0.085, PIPE, 8)            # 雨どい


def yard(k):
    """足元: 線路側のケーブルの溝のふたと、背面の室外機・配電の箱"""
    for i in range(9):
        k.box(-4.0 + 1.0 * i, -3.85, 0, 0.92, 0.62, 0.13, CONC)
    k.box(-3.1, -3.15, 0, 0.9, 0.55, 0.14, PLINTH)
    k.box(-3.1, -3.15, 0.14, 0.82, 0.48, 1.05, UNIT)
    k.box(-3.1, -3.15, 1.19, 0.92, 0.58, 0.09, LOUVER)
    k.box(-3.1, -3.40, 0.28, 0.06, 0.03, 0.80, UNIT_DK)
    k.box(-2.9, 2.75, 0, 1.2, 0.62, 0.14, PLINTH)
    k.box(-2.9, 2.75, 0.14, 1.10, 0.55, 0.85, UNIT)
    k.lathe((-2.9, 3.03, 0.57), (0, 1, 0), ((0.29, 0), (0.29, 0.03)), UNIT_DK, 14, smooth=False)


def build(k, wall, snow):
    if not snow:
        gravel(k, 11)
    body(k, WALLS[wall])
    stair(k)
    roof(k, snow)
    yard(k)


def lamps(part, cell):
    """(光る色, 画素) の組。昼の色の違う 2 種類のガラスを、1 つずつ描いて取る"""
    import bpy
    kinds = {ob.name: ob.get("lamp") for ob in bpy.context.scene.objects if ob.get("lamp")}
    out = []
    for kind, rgb in (("glass", F.LAMP), ("dim", LAMP_DIM)):
        for name, own in kinds.items():
            bpy.data.objects[name]["lamp"] = kind if own == kind else ""
        out.append((rgb, F.lamp_pixels(f"{part}_{kind}", cell)))
    return out


def sheet(path, wall=DEFAULT):
    """シート 1 枚。列 = layout（正面が南・東・北・西）、行 0・1 = 夏・雪"""
    C.set_anchor(F.CY)
    out, lit = np.zeros((2 * CELL, LAYOUTS * CELL, 4), np.uint8), []
    for season in (0, 1):
        kind = f"signal_box_{wall}_{season}"
        F.KINDS[kind] = lambda k, s=season: build(k, wall, s)
        for layout in range(LAYOUTS):
            at = slice(season * CELL, (season + 1) * CELL), slice(layout * CELL, (layout + 1) * CELL)
            part = f"{kind}_{layout}"
            out[at] = cell = F.draw_cell(part, kind, "grass", layout, H.ROAD_SNOW() if season else None)
            lit += [(at, rgb, mask) for rgb, mask in lamps(part, cell)]
    rgb, _ = R.finalize(out)
    for at, color, mask in lit:                                 # finalize は特殊色をずらすので、その後に塗る
        rgb[at][mask] = color
    save_rgba(path, np.dstack([rgb, np.where(out[..., 3] == 0, 255, out[..., 3])]))


if __name__ == "__main__":
    _OUT = os.path.join(os.path.dirname(_HERE), "work", "2124")
    os.makedirs(R.WORK, exist_ok=True)
    os.makedirs(_OUT, exist_ok=True)
    C.setup_scene()
    _WALLS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for _w in _WALLS or [None]:
        sheet(os.path.join(_OUT, f"signal_box_{_w}.png" if _w else "signal_box.png"), _w or DEFAULT)
