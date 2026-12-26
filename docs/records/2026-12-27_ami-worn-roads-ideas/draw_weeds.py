"""歩道と路側の草のシートを描く（#1533）。Blender の中で動く。

    xvfb-run -a blender -b --factory-startup --python-exit-code 1 --python draw_weeds.py -- <種類> [<セルの名前>,...]
        種類: road_many_snow（雪の行の見本）、side_many・side_few（歩道）、road_many・road_few（車道の路肩）

出力は sheets/<種類>.png（256px のセル、4 行 × 10 列。並びと offset は歩道の柵の way-object の奥の絵と同じ）。片側だけの版は、
同じ種（たね）で辺を絞って描く（<種類>:nw・<種類>:se → sheets/<種類>_back.png・_front.png）。

- 草は辺に沿って置く。株の間隔・大きさ・色は少しずつ変え、いちばん大きい株と小さい株の差を狭くする（目立つ株を作らない）
- つながる向きの端（マスの境）から KEEP だけ内に置き、株が境で切れないようにする。境をまたぐ物は無い
- way-object に雪の絵は無いので、枯れ葉を混ぜた、雪の上でも浮きにくいくすんだ緑にする
"""
import math
import os
import random
import sys
import time

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "..", "..", "tools", "blender"), os.path.join(HERE, "..", "..", "..", "addons", "ami", "blender")]
import render  # noqa: E402,F401  AMI の設定（置き場など）を読む
import sheetlib as R  # noqa: E402
from sheetlib import greenery as G  # noqa: E402
from sheetlib import riverbed as B  # noqa: E402
from sheetlib import sidewalk as W  # noqa: E402
from sheetlib.cells import ROAD_CY, cut_alpha, exits_of, load_rgba8, make_sheet, render_cell, save_rgba  # noqa: E402
from sheetlib.core import TILE, apply_slope, clear_models, set_anchor  # noqa: E402

HALF = TILE / 2
KEEP = 0.22                       # マスの境から株の中心まで
RISE = 10
GREENS = [(96, 134, 54), (110, 146, 60), (84, 120, 50), (122, 152, 68), (104, 136, 52)]
DRY = [(132, 134, 76), (122, 126, 66)]
MOSS = [(82, 106, 50), (94, 116, 56)]
SNOW_GREENS = [(150, 138, 98), (136, 124, 86), (166, 154, 114), (128, 122, 82)]      # 雪の上に先だけ出る枯れ草
SEED = {"n": 11, "e": 23, "s": 37, "w": 53}

# pitch = 株の間隔、fill = 株のある割合、h = 草丈、r = 株の半径、deep = 内へ広がる幅、joints = 辺ごとの目地の筋の数、run = 筋の長さ、low = 地を這う草の量、dry = 枯れ葉の割合
KINDS = {
    "side_many": dict(z=W.SIDEWALK_H + W.PAVING_TH, u0=0.34, pitch=0.44, fill=0.88, h=(0.30, 0.62), r=(0.22, 0.34), deep=0.42, joints=13, run=(0.5, 2.1), dry=0.10, low=0.30),
    "side_few": dict(z=W.SIDEWALK_H + W.PAVING_TH, u0=0.34, pitch=0.62, fill=0.52, h=(0.24, 0.46), r=(0.17, 0.26), deep=0.22, joints=6, run=(0.3, 0.9), dry=0.0, low=0.16),
    "road_many": dict(z=0.02, u0=0.16, pitch=0.36, fill=0.94, h=(0.30, 0.66), r=(0.22, 0.36), deep=0.95, joints=0, dry=0.12, low=0.75),
    "road_few": dict(z=0.02, u0=0.14, pitch=0.52, fill=0.62, h=(0.24, 0.46), r=(0.17, 0.27), deep=0.48, joints=0, dry=0.0, low=0.30),
}
# 雪の絵を持てる種類（路面軌道の道具）で作るときの、雪の行の見本。株を減らし、地を這う草は雪に埋める
KINDS["road_many_snow"] = dict(KINDS["road_many"], pitch=0.60, fill=0.62, h=(0.28, 0.50), r=(0.15, 0.22), low=0.0, dry=0.0)


def at(side, t, u):
    v = (HALF - u) * (1 if side in "ne" else -1)
    return (t, v) if side in "ns" else (v, t)


def tuft(m, r, x, y, z, rad, h, dry):
    """低い株: 暗い足元、葉の塊、上へ出る葉"""
    base = r.choice(GREENS)
    m.dab(Vector((x, y, z + 0.02)), rad * 0.95, B.mul(base, 0.50), 1.05, 0.90, flat=0.55)
    n = max(3, int(rad * 17))
    for i in range(n):
        a = 2 * math.pi * (i + r.uniform(-0.35, 0.35)) / n
        q = rad * r.uniform(0.25, 0.85)
        k = r.uniform(0.25, 0.62)
        lit = 0.80 + 0.42 * k - 0.12 * math.cos(a - math.pi / 4)
        m.dab(Vector((x + math.cos(a) * q, y + math.sin(a) * q, z + h * k)), 0.15 * r.uniform(0.85, 1.15), B.mul(r.choice((base, base, r.choice(GREENS))), lit), 1.12, 0.76, flat=0.8)
    for i in range(r.randint(2, 3)):
        s = r.uniform(-1, 1)
        col = r.choice(DRY) if r.random() < dry * 2 else B.mul(base, 1.12)
        px, py = x + s * rad * 0.35, y + s * rad * 0.35
        pts = [Vector((px, py, z + h * 0.2)), Vector((px, py, z + h * 0.7)) + B.RIGHT * s * 0.10, Vector((px, py, z + h * r.uniform(0.95, 1.2))) + B.RIGHT * s * 0.26]
        m.ribbon(pts, (0.22, 0.20, 0.13), [B.mul(col, 0.72), B.mul(col, 0.98), B.mul(col, 1.14)])


def mat_dab(m, r, x, y, z, rad):
    """地を這う低い草（株の間と、株の内側へ薄れる所）"""
    c = r.choice(MOSS + GREENS[:2])
    m.dab(Vector((x, y, z + 0.03)), rad, B.mul(c, r.uniform(0.84, 1.0)), 1.08, 0.84, flat=0.62)


def edge(m, k, side, exits, corner):
    """辺 1 本。corner は、同じように草の生える隣の辺（角で重なりすぎないように止める）"""
    r = random.Random(SEED[side] * 1009 + len(exits))
    ends = "we" if side in "ns" else "sn"
    lo = -HALF + (KEEP if ends[0] in exits else k["u0"])
    hi = HALF - (KEEP if ends[1] in exits else k["u0"])
    n = max(1, round((hi - lo) / k["pitch"]))
    for i in range(n):
        t = lo + (hi - lo) * (i + 0.5 + r.uniform(-0.30, 0.30)) / n
        big = r.random()
        has = r.random() < k["fill"]
        u = k["u0"] + k["deep"] * r.random() ** 2.2
        if has:
            q = 1 - 0.45 * (u - k["u0"]) / max(k["deep"], 0.01)
            x, y = at(side, t, u)
            tuft(m, r, x, y, k["z"], (k["r"][0] + (k["r"][1] - k["r"][0]) * big) * q, (k["h"][0] + (k["h"][1] - k["h"][0]) * big) * q, k["dry"])
    if k["fill"] > 0.8:                                        # 続く端には、どのマスでも同じ中くらいの株を境の上に置き、境ごとの切れ目を消す
        for s, d in ((-1, ends[0]), (1, ends[1])):
            if d in exits:
                x, y = at(side, s * HALF, k["u0"] + 0.12)
                tuft(m, random.Random(5), x, y, k["z"], sum(k["r"]) / 2, sum(k["h"]) / 2, 0)
    for i in range(int((hi - lo) / 0.34 * k["low"] * 2)):       # 地を這う草。辺ほど多い
        t, u = r.uniform(lo, hi), 0.06 + k["deep"] * 1.35 * r.random() ** 1.7
        x, y = at(side, t, u)
        mat_dab(m, r, x, y, k["z"], r.uniform(0.15, 0.24))


def corners(m, k, exits):
    """交差点の角（両どなりが口）に、辺の草の続きを小さく置く"""
    for a, b, sx, sy in (("n", "e", 1, 1), ("n", "w", -1, 1), ("s", "e", 1, -1), ("s", "w", -1, -1)):
        if a in exits and b in exits:
            r = random.Random(ord(a) * 7 + ord(b))
            for i in range(3 if k["fill"] > 0.8 else 2):
                q, w = 0.22 + 0.42 * r.random(), 0.22 + 0.42 * r.random()
                tuft(m, r, sx * (HALF - q), sy * (HALF - w), k["z"], k["r"][0], k["h"][0], 0)


def runners(m, k, side, exits):
    """目地を伝って、縁の草から敷石の内へ伸びる短い筋。縁から離れた単独の点は作らない（1 マスごとの点の並びに見えるため）。
    先ほど細く、敷石の灰に近い色にする"""
    r = random.Random(401 + SEED[side] + len(exits))
    n = k["joints"]
    for i in range(n):
        t = round((-HALF + TILE * (i + 0.5 + r.uniform(-0.42, 0.42)) / n) / 0.28) * 0.28
        if abs(t) > HALF - 0.5:
            continue
        long, u, side_at = r.uniform(*k["run"]), k["u0"] + 0.2, r.uniform(0.35, 0.8)
        turn = r.choice((-1, 0, 1, 1)) * r.uniform(0.35, 0.8) if long > 0.9 else 0
        c = B.mul(r.choice(MOSS), r.uniform(0.92, 1.04))
        dots = [(t, u + 0.19 * j, j * 0.19 / long) for j in range(int(long / 0.19) + 1)]
        dots += [(t + math.copysign(0.19 * (j + 1), turn), u + long * side_at, side_at + 0.1 * j) for j in range(int(abs(turn) / 0.19))]
        for tt, uu, f in dots:
            x, y = at(side, tt + r.uniform(-0.02, 0.02), uu)
            m.dab(Vector((x, y, k["z"] + 0.03)), 0.155 - 0.045 * min(f, 1), B.mix(c, (106, 110, 92), 0.55 * min(f, 1)), 1.06, 0.88, flat=0.72)


def diag(m, k, arg):
    """斜め（半マス）: 斜辺の側と、角の側の端"""
    cx, cy = (1 if "e" in arg else -1), (1 if "n" in arg else -1)
    r = random.Random(700 + sum(map(ord, arg)))
    ax, ay, s2 = -cy, cx, math.sqrt(0.5)                      # 斜辺の向きと、道の内への向き (cx, cy)
    length, n = 2 * HALF / s2, None
    n = round(length / k["pitch"])
    for i in range(n):
        t = -length / 2 + length * (i + 0.5 + r.uniform(-0.3, 0.3)) / n
        d = 0.16 + k["deep"] * 0.7 * r.random() ** 2.2
        if abs(t) > length / 2 - 0.35 - d or r.random() > k["fill"]:
            continue
        big = r.random()
        tuft(m, r, (ax * t + cx * d) * s2, (ay * t + cy * d) * s2, k["z"], k["r"][0] + (k["r"][1] - k["r"][0]) * big, k["h"][0] + (k["h"][1] - k["h"][0]) * big, k["dry"])
    for i in range(int(length / 0.34 * k["low"] * 2)):
        t, d = r.uniform(-length / 2 + 0.6, length / 2 - 0.6), 0.08 + k["deep"] * r.random() ** 1.7
        if abs(t) < length / 2 - 0.3 - d:
            mat_dab(m, r, (ax * t + cx * d) * s2, (ay * t + cy * d) * s2, k["z"], r.uniform(0.15, 0.24))
    for i in range(2):
        q, w = 0.25 + 0.4 * r.random(), 0.25 + 0.4 * r.random()
        tuft(m, r, cx * (HALF - q), cy * (HALF - w), k["z"], k["r"][0], k["h"][0], 0)


def build(kind, name, exits, slope, use):
    k = KINDS[kind]
    clear_models()
    m = G.Plants(False)
    if name.startswith("diag_"):
        diag(m, k, name[5:])
    else:
        closed = [d for d in "nwse" if d not in exits]
        if kind.startswith("road") and len(exits) == 1:        # 道の行き止まりは直線と同じ絵なので、端は開けておく
            closed = [d for d in closed if d not in {"n": "s", "s": "n", "e": "w", "w": "e"}[exits]]
        if kind.startswith("road") and not exits:
            closed, exits = [], "nsew"
        for side in closed:
            if side in use:
                if k["joints"]:
                    runners(m, k, side, exits)
                edge(m, k, side, exits, closed)
        if kind.startswith("road") and use == "nsew":
            corners(m, k, exits)
    if not m.v:
        return False
    m.build("weeds")
    if slope:
        for ob in list(bpy.data.objects):
            if ob.type == "MESH":
                apply_slope(ob, slope)
    return True


SUMMER = list(GREENS)


def main():
    for arg in sys.argv[sys.argv.index("--") + 1:]:
        t0 = time.time()
        GREENS[:] = SNOW_GREENS if arg.startswith("road_many_snow") else SUMMER
        kind, _, rest = arg.partition(":")
        only = rest.split(",")[1:] if "," in rest else []
        use = rest.split(",")[0] or "nsew"
        out = kind + {"nsew": "", "nw": "_back", "se": "_front"}[use]
        R.setup_scene()
        set_anchor(ROAD_CY)
        sc = bpy.context.scene
        sc.eevee.taa_render_samples = 16
        sc.eevee.use_raytracing = sc.eevee.use_shadows = False      # 頂点の色のまま出すので、光の計算は要らない（1 枚が速くなる）
        for ob in [o for o in bpy.data.objects if o.type == "LIGHT"]:
            ob.hide_render = True
        sc.render.use_border, sc.render.use_crop_to_border = True, False
        sc.render.border_min_x, sc.render.border_max_x = 60 / 256, 196 / 256
        sc.render.border_min_y, sc.render.border_max_y = 1 - 170 / 256, 1 - 60 / 256
        os.makedirs(R.WORK, exist_ok=True)
        jobs = dict(W._jobs())
        if kind.startswith("road"):
            jobs.update({(2, i): (f"diag_{a}", a, None) for i, a in enumerate(("sw", "nw", "ne", "se"))})
        cells = {}
        for pos, (name, exits, slope) in jobs.items():
            if only and name not in only or not build(kind, name, exits, slope, use):
                continue
            cname = f"weeds_{out}_{name}"
            path = render_cell(cname)
            im = load_rgba8(path).copy()
            cut_alpha(im, W.FENCE_ALPHA)
            save_rgba(path, im)
            W._own(cname, slope, RISE)
            cells[pos] = path
        os.makedirs(os.path.join(HERE, "sheets"), exist_ok=True)
        make_sheet(cells, 4, 10, os.path.join(HERE, "sheets", out + ".png"))
        print(f"[weeds] {out} {len(cells)} 枚 {time.time() - t0:.0f} 秒", flush=True)


main()
