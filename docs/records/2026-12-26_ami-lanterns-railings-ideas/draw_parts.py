"""石灯籠・和風の街灯・欄干・柵の案の部品を描く（#1526）。Blender の中で動く。シートに組むのは assemble.py（Blender の外）。

    blender -b --factory-startup --python-exit-code 1 --python <このフォルダ>/draw_parts.py -- <出力の置き場> [名前…]
        名前: kasuga yukimi andon gas（灯）、stone wood（柵。stone:ns,curve_nw のようにセルを絞れる）。無ければ全部

灯はマスの真ん中に 1 本だけ描く（柱は坂でも傾けないので、どのセルでも同じ絵を画素の単位でずらして置ける）。
柵は奥の辺（b）と手前の辺（f）を分けて、セルごとに描く。どちらも、影は別の PNG（白 = 影）に書く。
途中の絵は、動かしたフォルダの下の work/ に書かれる（リポジトリの外で動かす）。カメラ・光・縮尺は sheetlib のまま（128px のタイル、セルは 256px）。
"""
import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "..", "..")
sys.path[:0] = [os.path.join(REPO, "addons", "ami", "blender"), os.path.join(REPO, "tools", "blender")]
import median_lights as ML  # noqa: E402
import sheetlib as R  # noqa: E402,F401
from mathutils import Vector, geometry  # noqa: E402
from sheetlib import cells as C  # noqa: E402
from sheetlib import core  # noqa: E402
from sheetlib import sidewalk as S  # noqa: E402

N, HALF = C.CELL, core.TILE / 2
Z0 = S.SIDEWALK_H + S.PAVING_TH          # 足元 = 敷石の上面
LIGHT = Vector((0.5417, 0.5417, -0.6428))
SHADOW_LEN = 0.42                        # 影の長さ（広場の小物と同じ）
RIGHT = Vector((1, 1, 0)).normalized()   # 画面の横の向き


# ---------------------------------------------------------------- 材質
def _stone(name, rgb, k=0.86, scale=2.6):
    """石。弱いまだら（暗い側は k 倍）。粒ではなく 3〜4px の広いむらにする"""
    return lambda: core.noisy_material(name, tuple(v * k for v in rgb), rgb, scale=scale, rough=0.95, ramp=(0.42, 0.58), world=True)


GRANITE = _stone("li_granite", (0.62, 0.60, 0.545))
GRANITE_DK = _stone("li_granite_dk", (0.31, 0.305, 0.27))        # 笠・台（雨の当たる所。わずかに暗い）
RAIL_ST = _stone("li_rail", (0.66, 0.64, 0.585), 0.90)
RAIL_ST_LO = _stone("li_rail_lo", (0.36, 0.35, 0.315), 0.90)       # 地覆と束（足元の湿り）
WOOD = lambda: core.material("li_wood", (0.150, 0.078, 0.038), 0.8)
WOOD_ROOF = lambda: core.material("li_wood_roof", (0.105, 0.085, 0.072), 0.85)
LOG = lambda: core.noisy_material("li_log", (0.185, 0.115, 0.066), (0.245, 0.158, 0.094), scale=2.2, rough=0.9, ramp=(0.42, 0.58), world=True)
LOG_CUT = lambda: core.material("li_log_cut", (0.64, 0.49, 0.31), 0.9)   # 柱の頭の切り口
IRON = lambda: core.material("li_iron", (0.022, 0.024, 0.027), 0.40)
GLOW = lambda: core.material("li_glow", (0.4, 0.4, 0.45), special="window_dark")   # 夜に橙に光る口・ガラス
PAPER = lambda: core.material("li_paper", (0.7, 0.7, 0.7), special="window_lit1")  # 行灯の紙


# ---------------------------------------------------------------- 形
def turned(rings, n=6, lift=0.0, at=(0, 0)):
    """縦の軸のまわりの形。rings = [(高さ, 半径)]。lift は、外側の輪の角だけを持ち上げる量（笠の反り）。n=6 は面の 1 つがカメラを向く"""
    a0 = math.pi / 4 if n == 4 else -math.pi / 4 + math.pi / n   # 四角はマスの辺に沿わせる
    rmax = max(r for _, r in rings)
    m = 2 if lift else 1                 # 反りがあるときは、辺の真ん中にも点を置く（角だけ上げる）
    vs = []
    for h, r in rings:
        for i in range(n * m):
            a = a0 + 2 * math.pi * i / (n * m)
            corner = i % m == 0
            rr = r if corner else r * math.cos(math.pi / n)
            up = lift * (r / rmax) ** 3 if corner else 0.0
            vs.append(Vector((at[0] + rr * math.cos(a), at[1] + rr * math.sin(a), h + up)))
    n *= m
    fs = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(rings) - 1) for i in range(n)]
    return vs, fs + [tuple(range(n))[::-1], tuple(range((len(rings) - 1) * n, len(rings) * n))]


def box(x0, x1, y0, y1, z0, z1):
    v, f = core.box((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, x1 - x0, y1 - y0, z1 - z0)
    return [Vector(p) for p in v], f


def cube(w, z0, z1, x=0.0, y=0.0):
    return box(x - w / 2, x + w / 2, y - w / 2, y + w / 2, z0, z1)


def windows(r, z0, z1, frac, n=6, mat=GLOW):
    """火袋の、カメラに見える 3 面の火口（面より少し出した板）"""
    out = []
    ap = r * math.cos(math.pi / n)
    for k in (-1, 0, 1):
        a = -math.pi / 4 + 2 * math.pi * k / n
        d, t = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        w = r * 2 * math.sin(math.pi / n) * frac / 2
        c = d * (ap + 0.012)
        vs = [c + t * s * w + Vector((0, 0, z)) for s, z in ((-1, z0), (1, z0), (1, z1), (-1, z1))]
        out.append((mat, (vs, [(0, 1, 2, 3)])))
    return out


def kasuga():
    """春日灯籠: 六角の基礎・節のある竿・中台・火袋・反った笠・宝珠"""
    return [(GRANITE_DK, turned([(0, 0.47), (0.20, 0.47), (0.24, 0.36), (0.34, 0.30)])),
            (GRANITE, turned([(0.32, 0.20), (0.78, 0.185)], 12)),
            (GRANITE_DK, turned([(0.76, 0.27), (0.90, 0.27)], 12)),
            (GRANITE, turned([(0.88, 0.185), (1.30, 0.20)], 12)),
            (GRANITE_DK, turned([(1.24, 0.24), (1.38, 0.46)])),
            (GRANITE, turned([(1.38, 0.50), (1.52, 0.50)])),
            (GRANITE, turned([(1.50, 0.40), (2.30, 0.40)])),
            *windows(0.40, 1.58, 2.18, 0.76),
            (GRANITE_DK, turned([(2.24, 0.56), (2.27, 0.76), (2.38, 0.76), (2.52, 0.46), (2.70, 0.19)], lift=0.13)),
            (GRANITE, turned([(2.66, 0.19), (2.74, 0.22), (2.79, 0.14), (2.90, 0.19), (3.02, 0.14), (3.14, 0.03)], 12))]


def yukimi():
    """背の低い灯籠: 開いた脚・広い笠（雪見灯籠の形）"""
    out = []
    for k in range(4):
        a = math.pi / 2 * k
        d = Vector((math.cos(a), math.sin(a), 0))
        out.append((GRANITE, ML._tube([d * 0.60, d * 0.56 + Vector((0, 0, 0.26)), d * 0.36 + Vector((0, 0, 0.52))], 0.13)))
    return out + [
        (GRANITE, turned([(0.44, 0.42), (0.52, 0.60), (0.66, 0.60)])),
        (GRANITE, turned([(0.64, 0.43), (1.40, 0.43)])),
        *windows(0.43, 0.72, 1.28, 0.76),
        (GRANITE_DK, turned([(1.34, 0.72), (1.36, 0.98), (1.47, 0.98), (1.62, 0.60), (1.78, 0.21)], lift=0.08)),
        (GRANITE, turned([(1.74, 0.20), (1.82, 0.23), (1.87, 0.15), (1.97, 0.19), (2.08, 0.13), (2.17, 0.03)], 12))]


def andon():
    """木の柱に四角い行灯。石の沓石、柱を挟む腕木、紙を張った枠、浅い板屋根"""
    w, z0, z1 = 0.74, 1.76, 2.72
    out = [(GRANITE_DK, cube(0.52, 0, 0.20)), (WOOD, cube(0.235, 0.18, z0 + 0.02)),
           (WOOD, box(-0.34, 0.34, -0.09, 0.09, z0 - 0.20, z0 - 0.04)), (WOOD, box(-0.09, 0.09, -0.34, 0.34, z0 - 0.20, z0 - 0.04)),
           (WOOD, cube(w + 0.12, z0 - 0.04, z0 + 0.10)), (WOOD, cube(w - 0.04, z0 + 0.08, z1)), (WOOD, cube(w + 0.06, z1 - 0.09, z1 + 0.02))]
    e, p = w / 2 - 0.018, 0.095 / 2
    for sx in (-1, 1):
        for sy in (-1, 1):
            out.append((WOOD, cube(0.10, z0 + 0.08, z1, sx * (e - p), sy * (e - p))))
    a, zz0, zz1 = w / 2 - 0.095, z0 + 0.12, z1 - 0.10
    out.append((PAPER, box(-a, a, -w / 2 - 0.004, -w / 2 + 0.05, zz0, zz1)))
    out.append((PAPER, box(w / 2 - 0.05, w / 2 + 0.004, -a, a, zz0, zz1)))
    b, r2 = 0.52, math.sqrt(2)
    out.append((WOOD_ROOF, turned([(z1 + 0.01, b * r2), (z1 + 0.09, b * r2), (z1 + 0.33, 0.13 * r2)], 4)))
    out.append((WOOD, cube(0.24, z1 + 0.30, z1 + 0.42)))
    return out


def gas():
    """黒い鉄の柱にガス灯風の灯具。八角の根巻き・輪・はしご掛け・上の開いた四角のガラス・笠と頂の飾り"""
    z0, z1, r2 = 2.44, 3.12, math.sqrt(2)
    lo, hi = 0.25, 0.43
    out = [(IRON, turned([(0, 0.33), (0.16, 0.33), (0.20, 0.25), (0.52, 0.22), (0.60, 0.13)], 8)),
           (IRON, turned([(0.55, 0.125), (2.36, 0.115)], 12)), (IRON, turned([(1.20, 0.18), (1.32, 0.18)], 12)),
           (IRON, ML._tube([RIGHT * -0.44 + Vector((0, 0, 2.10)), RIGHT * 0.44 + Vector((0, 0, 2.10))], 0.085)),
           (IRON, turned([(2.24, 0.13), (2.38, 0.30), (2.46, 0.30)], 12)),
           (GLOW, turned([(z0, lo * r2), (z1, hi * r2)], 4))]
    for sx, sy in ((-1, -1), (1, -1), (1, 1)):    # 見える 3 本の縦の枠
        out.append((IRON, ML._tube([Vector((sx * lo, sy * lo, z0)), Vector((sx * hi, sy * hi, z1))], 0.060, 6)))
    return out + [(IRON, turned([(z1 - 0.02, 0.51 * r2), (z1 + 0.07, 0.51 * r2), (z1 + 0.25, 0.20 * r2), (z1 + 0.33, 0.17 * r2)], 4)),
                  (IRON, turned([(z1 + 0.30, 0.10), (z1 + 0.40, 0.13), (z1 + 0.56, 0.03)], 10))]


LAMPS = {"kasuga": kasuga, "yukimi": yukimi, "andon": andon, "gas": gas}

# ---------------------------------------------------------------- 柵
IN = 0.36          # タイルの辺から柵の中心まで
PAD = 0.6          # 隣の柵へ続く端で外へ延ばす量（持ち分で切る）
OPP = {"n": "s", "s": "n", "e": "w", "w": "e"}


def _edge(kind, side, sides, exits):
    """辺 side に沿う柵。端は、隣の辺にも柵があれば角の柱、歩道が続けば隣へ延ばし、続かなければ親柱で止める"""
    along_x, sign = side in "ns", 1 if side in "ne" else -1
    c = HALF - IN
    lo, hi = ("w", "e") if along_x else ("s", "n")
    ends = {}
    for d, s in ((lo, -1), (hi, 1)):
        ends[s] = ("corner", c) if d in sides else ("go", HALF + PAD) if d in exits else ("stop", HALF - IN)
    t0, t1 = -ends[-1][1], ends[1][1]
    out = []

    def bar(mat, a, b, w, z0, z1):
        q = (a, b, sign * c - w / 2, sign * c + w / 2)
        out.append((mat, box(*(q if along_x else (q[2], q[3], q[0], q[1])), z0, z1)))

    def at(t):
        return (t, sign * c) if along_x else (sign * c, t)

    big = [s * ends[s][1] for s in (-1, 1) if ends[s][0] != "go"]
    keep = lambda t, gap: t0 - 1e-6 <= t <= t1 + 1e-6 and all(abs(t - b) >= gap for b in big)
    if kind == "stone":
        bar(RAIL_ST_LO, t0, t1, 0.30, 0, 0.10)                     # 地覆
        bar(RAIL_ST, t0, t1, 0.29, 0.68, 0.92)                     # 笠木
        for t in (-25 / 6, -5 / 6, 5 / 6, 25 / 6):                 # 束: 柱と合わせて 5/3 おき（マスをまたいでも等間隔）
            if keep(t, 0.7):
                bar(RAIL_ST_LO, t - 0.12, t + 0.12, 0.20, 0.08, 0.70)
        for t, w, h in [(t, 0.50, 1.08) for t in (-2.5, 2.5)] + [(t, 0.60, 1.18) for t in big]:
            x, y = at(t)
            out.append((RAIL_ST, cube(w, 0, h, x, y)))
            out.append((RAIL_ST, turned([(h - 0.01, w * 0.70), (h + 0.11, 0.09)], 4, at=(x, y))))
    else:
        for z in (0.30, 0.80):
            p = [Vector((*at(t), z)) for t in (t0, t1)]
            out.append((LOG, ML._tube(p, 0.120, 8)))
        for t in [k for k in (-3.75, -1.25, 1.25, 3.75) if keep(k, 0.9)] + big:
            r, h = (0.21, 1.16) if t in big else (0.18, 1.08)
            x, y = at(t)
            out.append((LOG, turned([(0, r), (h, r)], 10, at=(x, y))))
            out.append((LOG_CUT, turned([(h - 0.005, r * 0.98), (h + 0.05, r * 0.72)], 10, at=(x, y))))
    return out


# ---------------------------------------------------------------- 描く
def _raster(polys):
    """画面の座標の凸の多角形を塗った真偽の配列"""
    yy, xx = np.mgrid[0:N, 0:N] + 0.5
    out = np.zeros((N, N), bool)
    for p in polys:
        area = sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))
        s = 1 if area > 0 else -1
        m = np.ones((N, N), bool)
        for i in range(len(p)):
            (x0, y0), (x1, y1) = p[i], p[(i + 1) % len(p)]
            m &= s * ((x1 - x0) * (yy - y0) - (y1 - y0) * (xx - x0)) >= 0
        out |= m
    return out


def shadows(parts, slope=None):
    polys = []
    clamp = lambda t: max(-HALF, min(HALF, t))
    for _m, (vs, _f) in parts:
        pts = [(v.x + LIGHT.x * v.z * SHADOW_LEN / -LIGHT.z, v.y + LIGHT.y * v.z * SHADOW_LEN / -LIGHT.z) for v in vs]
        hull = [pts[i] for i in geometry.convex_hull_2d(pts)]
        if len(hull) >= 3:
            polys.append([(N / 2 + (x + y) * ML.KX, N / 2 + (x - y) * ML.KY - (Z0 + (slope(clamp(x), clamp(y)) if slope else 0)) * ML.KZ)
                          for x, y in hull])
    return _raster(polys)


def draw(name, parts, slope=None, samples=16):
    """(RGBA。不透明か透明だけ, 特別な色の番号〔1 = 橙の口、2 = 紙〕)"""
    core.clear_models()
    for i, (mat, (vs, fs)) in enumerate(parts):
        ob = core.mesh_object(f"p{i}", [v + Vector((0, 0, Z0)) for v in vs], fs, mat())
        core.recalc_normals(ob)
        if slope:
            core.apply_slope(ob, slope)
    bpy.context.scene.eevee.taa_render_samples = samples
    path = C.render_cell(name)
    im = C.load_rgba8(path).copy()
    on = im[..., 3] >= 128
    im[..., :3], _ = C.finalize(np.dstack([im[..., :3], np.full((N, N), 255, np.uint8)]))
    code = np.zeros((N, N), np.uint8)
    mask = path[:-4] + "_mask.png"
    if os.path.exists(mask):
        m = C.load_rgba8(mask)
        for v, key in ((1, "window_dark"), (2, "window_lit1")):
            code[(m[..., 3] >= 128) & on & (abs(m[..., 0].astype(int) - C._code(C.MASK_NAMES.index(key))) < 6)] = v
    im[..., 3] = np.where(on, 255, 0)
    im[~on] = 0
    return im, code


def save(path, im, extra):
    """絵と、影・番号の絵（R = 影、G = 番号 × 100）を書く"""
    C.save_rgba(path + ".png", im)
    C.save_rgb(path + "_x.png", np.dstack([extra[0].astype(np.uint8) * 255, extra[1] * 100, np.zeros((N, N), np.uint8)]).astype(np.uint8))


def fence_cells(kind, out, only):
    for (r, c), (name, exits, slope) in S._jobs().items():
        if only and name not in only:
            continue
        for ver, tag in (("back", "b"), ("front", "f")):
            sides = S.fence_sides(name, ver)
            parts = [p for d in sides for p in _edge(kind, d, sides, exits)]
            if not parts:
                continue
            im, code = draw(f"{kind}_{name}_{tag}", parts, slope)
            base = C._ground_mask(slope, None, C.ROAD_CY)
            own = S.spread_rows(base, up=13)
            if slope:
                own = S.widen_columns(own)
            im[~own] = 0
            # 北・東の辺の影は縁石の外へ落ち、1px の点が残るだけなので描かない
            inward = [p for d in sides if d in "sw" for p in _edge(kind, d, sides, exits)]
            sh = shadows(inward, slope) & S.spread_rows(base, up=2) & (im[..., 3] == 0)
            save(os.path.join(out, f"{kind}_{r}_{c}_{tag}"), im, (sh, code))


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    out = args[0]
    os.makedirs(out, exist_ok=True)
    core.setup_scene()
    core.set_anchor(C.ROAD_CY)
    for a in args[1:] or [*LAMPS, "stone", "wood"]:
        name, _, only = a.partition(":")
        if name in LAMPS:
            parts = LAMPS[name]()
            im, code = draw(name, parts, samples=32)
            save(os.path.join(out, name), im, (shadows(parts) & (im[..., 3] == 0), code))
        else:
            fence_cells(name, out, only.split(",") if only else None)
        print(f"[parts] {name}", flush=True)


main()
