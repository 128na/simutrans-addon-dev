"""和風の歩道の灯（#1506。catalog.SIDEWALK_WA_LAMPS）のシートを描く: 春日形の石灯籠（kasuga）と行灯の街灯（andon）。

立てる辺・足元・シートの並びは歩道の低い街灯（sidewalk_lights.py）と同じ（奥の絵は行 0〜3、手前の絵は FENCE_FRONT_ROW 下）。
灯は坂でも傾かないので、マスの真ん中に 1 本だけ描き（lamp）、画素の単位でずらして置く（put）。どのセルでも同じ絵になる。
別の物（石の欄干など）に載せるときも lamp と put・clear_around を使う。

- 石灯籠の火口: 特別な色に橙が無いので 2 枚を重ねる。奥の絵に window_dark（不透明）、手前の絵に light_red（3 段の半透明）。昼は暗い灰、夜は淡い橙
- 行灯の紙: 旅館の行灯・障子（wa_parts.SHOJI）と同じ light_white の 1 枚。描いた後に warm_paper.py で夜の色を橙寄りにする（#1580）
- 光の輪: いつも奥の絵。window_lit1 の半透明で、昼は雪の上でもほとんど見えない。奥の絵の灯のまわり 1px は空ける（縮小の画面では、区画に半透明の特別な色が
  あると区画の全部がその色になり、柱が途切れる）
- 影: いつも手前の絵。奥の絵の光の輪と重なっても、両方が見える
形・寸法・色は案の組（docs/records/2026-12-26_ami-lanterns-railings-ideas.md。#1526）。
"""
import math
from collections import namedtuple

import bpy
import median_lights as ML
import numpy as np
import sheetlib as R
import sidewalk_lights as SL
from mathutils import Vector, geometry
from sheetlib import cells as C
from sheetlib import core
from sheetlib import sidewalk as S
from sheetlib import station_parts as P
from warm_paper import warm

LIGHT = Vector((0.5417, 0.5417, -0.6428))  # 影の落ちる向き
SHADOW_LEN = 0.42                          # 影の長さの倍率（広場の小物と同じ）
SHADOW_TONE = (76, 44)                     # 影の不透明度 (中, 縁の 1px)
POOL = (6.6, 2.9)                          # 光の輪: いちばん明るい所の段と半径
POOL_COLOR = core.SPECIAL["window_lit1"][0]
FIRE = (core.SPECIAL["window_dark"][0], core.SPECIAL["light_red"][0], 3)   # 火口: 奥の色・手前の色・手前の段


# ---------------------------------------------------------------- 材質
def _stone(name, rgb, k=0.86):
    """石。暗い側が k 倍の、3〜4px の広いむら"""
    return lambda: core.noisy_material(name, tuple(v * k for v in rgb), rgb, scale=2.6, rough=0.95, ramp=(0.42, 0.58), world=True)


GRANITE = _stone("wl_granite", (0.62, 0.60, 0.545))
GRANITE_DK = _stone("wl_granite_dk", (0.31, 0.305, 0.27))      # 台と、笠の軒の縁
GRANITE_TOP = _stone("wl_granite_top", (0.70, 0.68, 0.615), 0.92)   # 笠の上面。敷石より明るくして、等倍で輪郭を出す
WOOD = lambda: core.material("wl_wood", (0.150, 0.078, 0.038), 0.8)
WOOD_ROOF = lambda: core.material("wl_wood_roof", (0.105, 0.085, 0.072), 0.85)
FLAME = lambda: core.material("wl_flame", (0.4, 0.4, 0.45), special="window_dark")
PAPER = lambda: P.make(P.LAMP)


# ---------------------------------------------------------------- 形（足元の中心が原点）
def _turned(rings, n=6, lift=0.0):
    """縦の軸のまわりの形。rings = [(高さ, 半径)]。lift は外側の輪の角だけを持ち上げる量（笠の反り）。
    カメラの反対側の角は持ち上げない（笠の向こうから 1px の歯がのぞく）。n=6 は面の 1 つがカメラを向く"""
    a0 = math.pi / 4 if n == 4 else -math.pi / 4 + math.pi / n     # 四角はマスの辺に沿わせる
    rmax = max(r for _, r in rings)
    m = 2 if lift else 1                   # 反りがあるときは辺の真ん中にも点を置く
    k = n * m
    verts = []
    for h, r in rings:
        for i in range(k):
            a, corner = a0 + 2 * math.pi * i / k, i % m == 0
            up = lift * (r / rmax) ** 3 if corner and math.cos(a) - math.sin(a) > -0.5 else 0.0
            rr = r if corner else r * math.cos(math.pi / n)
            verts.append(Vector((rr * math.cos(a), rr * math.sin(a), h + up)))
    faces = [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for j in range(len(rings) - 1) for i in range(k)]
    return verts, faces + [tuple(range(k))[::-1], tuple(range((len(rings) - 1) * k, len(rings) * k))]


def _box(x0, x1, y0, y1, z0, z1):
    v, f = core.box((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, x1 - x0, y1 - y0, z1 - z0)
    return [Vector(p) for p in v], f


def _cube(w, z0, z1, x=0.0, y=0.0):
    return _box(x - w / 2, x + w / 2, y - w / 2, y + w / 2, z0, z1)


def _fire(r, z0, z1, frac, n=6):
    """火袋の、カメラに見える 3 面の火口（面より少し出した板）。左右の面の外側の端だけ 2 割内へ寄せる
    （寄せないと 128 で端が画素の中心に重なり、右の縁にだけ火の画素が 2 つ出て「▸」に見える。#1506）"""
    out = []
    for k in (-1, 0, 1):
        a = -math.pi / 4 + 2 * math.pi * k / n
        d, t = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        w, c = r * math.sin(math.pi / n) * frac, d * (r * math.cos(math.pi / n) + 0.012)
        out.append((FLAME, ([c + t * s * w * (0.8 if s == k else 1) + Vector((0, 0, z)) for s, z in ((-1, z0), (1, z0), (1, z1), (-1, z1))], [(0, 1, 2, 3)])))
    return out


def kasuga():
    """春日灯籠: 六角の基礎・節のある竿・中台・火袋・角の反った笠・宝珠"""
    return [(GRANITE_DK, _turned([(0, 0.47), (0.20, 0.47), (0.24, 0.36), (0.34, 0.30)])),
            (GRANITE, _turned([(0.32, 0.20), (0.78, 0.185)], 12)),
            (GRANITE_DK, _turned([(0.76, 0.27), (0.90, 0.27)], 12)),
            (GRANITE, _turned([(0.88, 0.185), (1.30, 0.20)], 12)),
            (GRANITE_DK, _turned([(1.24, 0.24), (1.38, 0.46)])),
            (GRANITE, _turned([(1.38, 0.50), (1.52, 0.50)])),
            (GRANITE, _turned([(1.50, 0.40), (2.30, 0.40)])),
            *_fire(0.40, 1.58, 2.18, 0.76),
            (GRANITE_DK, _turned([(2.24, 0.56), (2.27, 0.76), (2.38, 0.76)], lift=0.13)),
            (GRANITE_TOP, _turned([(2.38, 0.76), (2.52, 0.46), (2.70, 0.19)], lift=0.13)),
            (GRANITE, _turned([(2.66, 0.19), (2.74, 0.22), (2.79, 0.14), (2.90, 0.19), (3.02, 0.14), (3.14, 0.03)], 12))]


def andon():
    """行灯の街灯: 石の沓石、木の柱、柱を挟む腕木、紙を張った四角い枠、浅い板屋根"""
    w, z0, z1, r2 = 0.74, 1.76, 2.72, math.sqrt(2)
    out = [(GRANITE_DK, _cube(0.52, 0, 0.20)), (WOOD, _cube(0.235, 0.18, z0 + 0.02)),
           (WOOD, _box(-0.34, 0.34, -0.09, 0.09, z0 - 0.20, z0 - 0.04)), (WOOD, _box(-0.09, 0.09, -0.34, 0.34, z0 - 0.20, z0 - 0.04)),
           (WOOD, _cube(w + 0.12, z0 - 0.04, z0 + 0.10)), (WOOD, _cube(w - 0.04, z0 + 0.08, z1)), (WOOD, _cube(w + 0.06, z1 - 0.09, z1 + 0.02))]
    e = w / 2 - 0.018 - 0.095 / 2
    out += [(WOOD, _cube(0.10, z0 + 0.08, z1, sx * e, sy * e)) for sx in (-1, 1) for sy in (-1, 1)]
    a, p0, p1 = w / 2 - 0.095, z0 + 0.12, z1 - 0.10
    return out + [(PAPER, _box(-a, a, -w / 2 - 0.004, -w / 2 + 0.05, p0, p1)), (PAPER, _box(w / 2 - 0.05, w / 2 + 0.004, -a, a, p0, p1)),
                  (WOOD_ROOF, _turned([(z1 + 0.01, 0.52 * r2), (z1 + 0.09, 0.52 * r2), (z1 + 0.33, 0.13 * r2)], 4)),
                  (WOOD, _cube(0.24, z1 + 0.30, z1 + 0.42))]


SHAPES = {"kasuga": kasuga, "andon": andon}

# ---------------------------------------------------------------- 1 本を描く
# マスの真ん中に立てた 1 本の絵: im = RGBA（不透明か透明だけ）、fire = 火口の画素、shadow = 影の画素
Lamp = namedtuple("Lamp", "im fire shadow")


def _inside(poly):
    """画面の座標の凸の多角形の中にある画素"""
    yy, xx = np.mgrid[0:C.CELL, 0:C.CELL] + 0.5
    edges = list(zip(poly, poly[1:] + poly[:1]))
    sign = 1 if sum(a[0] * b[1] - b[0] * a[1] for a, b in edges) > 0 else -1
    return np.logical_and.reduce([sign * ((b[0] - a[0]) * (yy - a[1]) - (b[1] - a[1]) * (xx - a[0])) >= 0 for a, b in edges])


def _shadow(parts, slope=None):
    """地面（slope があれば坂の面。タイルの外は辺の高さのまま）に落ちる影の画素"""
    out = np.zeros((C.CELL, C.CELL), bool)
    k = SHADOW_LEN / -LIGHT.z
    clamp = lambda t: max(-core.TILE / 2, min(core.TILE / 2, t))
    z = lambda x, y: SL.Z0 + (slope(clamp(x), clamp(y)) if slope else 0.0)
    for _mat, (verts, _faces) in parts:
        pts = [(v.x + LIGHT.x * v.z * k, v.y + LIGHT.y * v.z * k) for v in verts]
        hull = [pts[i] for i in geometry.convex_hull_2d(pts)]
        if len(hull) >= 3:
            out |= _inside([(C.CELL / 2 + (x + y) * ML.KX, C.CELL / 2 + (x - y) * ML.KY - z(x, y) * ML.KZ) for x, y in hull])
    for _ in range(2):                     # 部品ごとの形を重ねた縁の 1px の歯をならす（3×3 の過半数）
        q = np.pad(out, 1).astype(int)
        out = sum(q[dy:dy + C.CELL, dx:dx + C.CELL] for dy in range(3) for dx in range(3)) >= 5
    return out


def lamp(kind):
    """灯 kind（kasuga・andon）を 1 本描く。先に core.set_anchor(C.ROAD_CY) を呼んでおく"""
    parts = SHAPES[kind]()
    core.clear_models()
    for i, (mat, (verts, faces)) in enumerate(parts):
        core.recalc_normals(core.mesh_object(f"wl{i}", [v + Vector((0, 0, SL.Z0)) for v in verts], faces, mat()))
    eevee = bpy.context.scene.eevee
    keep, eevee.taa_render_samples = eevee.taa_render_samples, 32
    path = C.render_cell(f"wa_lamp_{kind}")
    eevee.taa_render_samples = keep
    im = C.load_rgba8(path).copy()
    on = im[..., 3] >= 128
    im[..., :3], _ = C.finalize(np.dstack([im[..., :3], np.full(on.shape, 255, np.uint8)]))
    fire = np.zeros_like(on)
    mask = C.load_rgba8(path[:-4] + "_mask.png")
    for name in ("window_dark", "light_white"):
        m = on & (mask[..., 3] >= 128) & (abs(mask[..., 0].astype(int) - C._code(C.MASK_NAMES.index(name))) < 6)
        im[m, :3] = core.SPECIAL[name][0]
        if name == "window_dark":
            fire = m
    im[..., 3] = np.where(on, 255, 0)
    im[~on] = 0
    return Lamp(im, fire, _shadow(parts) & ~on)


# ---------------------------------------------------------------- 置く
def _near(m, d):
    """m と、そのまわり d 画素"""
    q = np.pad(m, d)
    n = m.shape[0]
    return np.logical_or.reduce([q[dy:dy + n, dx:dx + n] for dy in range(2 * d + 1) for dx in range(2 * d + 1)])


def _put_pool(back, foot, slope, pool):
    peak, radius = pool
    light = SL._pool(foot, slope, peak, radius)
    m = (light[..., 3] > back[..., 3]) & (back[..., 3] < 255)
    back[m, :3], back[m, 3] = POOL_COLOR, light[m, 3]


def _put_shadow(cell, m):
    """影。縁の 1px は薄くする"""
    inner = np.logical_and.reduce(SL._sides(m, core.SCALE))
    core_ = inner | (m & ~np.logical_or.reduce(SL._sides(inner, core.SCALE)))
    m = m & (cell[..., 3] == 0)
    cell[m, :3] = 0
    cell[m, 3] = np.where(core_, *SHADOW_TONE)[m]


def put(back, front, one, foot, slope, near, pool=POOL, shadow=True):
    """灯 one（lamp の戻り値）を、セルの奥の絵 back と手前の絵 front に 1 本置く。foot = 足元 (x, y)、slope = 坂の高さ（平らなら None）、
    near = 灯を手前の絵に入れるか、pool = 光の輪（段, 半径。None なら無し）、shadow = 影を置くか。置き終えたら clear_around を呼ぶ"""
    x, y = foot
    lift = slope(x, y) if slope else 0.0
    move = (round((x - y) * ML.KY - lift * ML.KZ), round((x + y) * ML.KX))
    im, fire, shade = (np.roll(a, move, (0, 1)) for a in one)
    if pool:
        _put_pool(back, foot, slope, pool)
    on = im[..., 3] == 255
    body = on & ~fire
    dst = front if near else back
    dst[body] = im[body]
    base, over, level = FIRE
    back[fire] = (*base, 255)
    front[fire] = (*over, 7 + 8 * level)
    if shadow:
        _put_shadow(front, shade & ~on & (back[..., 3] < 255))


def clear_around(back):
    """奥の絵の不透明な画素のまわり 1px の光の輪を空ける（手前の絵の柱は、輪と別の絵なので途切れない）"""
    back[_near(back[..., 3] == 255, core.SCALE) & (back[..., 3] < 255) & (back[..., :3] == POOL_COLOR).all(-1)] = 0


def sheet(name, kind, version):
    """シート name を描く。kind は kasuga・andon、version は back・front。アイコンとカーソルのセルは icons.py が書く"""
    core.set_anchor(C.ROAD_CY)
    one = lamp(kind)
    n = C.CELL
    out = np.zeros((2 * SL.FRONT * n, 10 * n, 4), np.uint8)
    for (r, c), (cname, _exits, slope) in S._jobs().items():
        back, front = (out[q * n:(q + 1) * n, c * n:(c + 1) * n] for q in (r, r + SL.FRONT))
        for side in S.fence_sides(cname, version):
            o = SL.OUTWARD[side]
            put(back, front, one, (o[0] * SL.EDGE, o[1] * SL.EDGE), slope, side in "se")
        clear_around(back)
    out[out[..., 3] == 0] = (*core.TRANSPARENT, 255)
    C.save_rgba(R.sheet_path(name + ".png"), warm(out))
    print(f"[sheet] {name}")
