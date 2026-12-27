"""参道の鳥居（#1504。catalog.SIDEWALK_TORII）のシートを描く: 朱塗りの明神系 red・石の明神 stone・素木の神明系 wood。

歩道の way（waytype=water）の版で、敷石は ami_sidewalk のシートを指し、鳥居は frontimage（手前の絵）に出す（dat は ami_dat.py の
sidewalk_torii_dat_text）。シートは行 0 の列 0 がアイコン、列 1 がカーソル（icons.py が書く）、列 2〜5 が鳥居:
南北の道、東西の道、南北の道の雪、東西の道の雪。坂の絵は平らな絵を上へずらして使う（dat のオフセット）。
local の座標は plaza_items と同じ（x = 道を横切る向き、−y = 正面、z = 敷石の上面から）。特定の神社の写しにせず、扁額に字は入れない。
"""
import math

import bpy
import numpy as np
import plaza_items as P
import sheetlib as R
import sidewalk_lights as SL
from mathutils import Vector
from sheetlib import cells as C
from sheetlib import core

N = C.CELL
PILLAR_PX = 19.5          # 柱の中心の、マスの中心からの横のずれ（128 の画面の px。.5 なので両方の柱が同じ画素の割れ方になる）
KX = 6.4                  # local の x の 1 が画面の横で何 px か
PX = PILLAR_PX / KX
PILLAR_PX_ROAD = 25.5      # 道路用の標識（#1595）の柱の横のずれ。40 km/h の道の路側線（±3.4）の外に立つ
PX_ROAD = PILLAR_PX_ROAD / KX
SIGN_STRETCH = 0.78       # 柱の間を広げた分のうち、笠木の端を延ばす割合（端がマス（±5）からはみ出さない長さ）
FIRST_COLUMN = 2          # 鳥居の絵の始まりの列（列 0・1 はアイコンとカーソル）
BLOB_MIN = 28             # これより小さい半透明の切れ端（影）は消す（1 倍の px 数）


def _flat(n, rgb, rough=0.7, emit=0.0):
    return lambda: core.material("torii_" + n, rgb, rough=rough, emit=emit)


def _grain(n, a, b, sc, emit=0.0):
    return lambda: core.noisy_material("torii_" + n, a, b, scale=sc, rough=0.9, emit=emit, world=True)


RED = _flat("red", (0.80, 0.085, 0.028), 0.55, 0.10)
BLACK = _flat("black", (0.030, 0.030, 0.036), 0.5)
GOLD = _flat("gold", (0.78, 0.50, 0.10), 0.5, 0.15)
BASE = _grain("base", (0.40, 0.39, 0.37), (0.50, 0.49, 0.46), 2.2)
STONE = _grain("stone", (0.62, 0.61, 0.57), (0.76, 0.75, 0.70), 2.2, 0.10)
STONE_D = _grain("stone_d", (0.40, 0.40, 0.38), (0.50, 0.49, 0.46), 2.2, 0.03)   # 笠木の陰になる島木・額束
PLATE = _flat("plate", (0.17, 0.18, 0.18), 0.9)
WOOD = _grain("wood", (0.60, 0.38, 0.19), (0.74, 0.50, 0.27), 1.6, 0.06)
WOOD_END = _flat("wood_end", (0.80, 0.60, 0.36), 0.8, 0.06)
ROPE = _grain("rope", (0.62, 0.45, 0.17), (0.80, 0.62, 0.28), 3.0, 0.10)
PAPER = _flat("paper", (0.92, 0.92, 0.90), 0.9, 0.12)
SNOW = _flat("snow", core.SNOW_RGB, 0.9, 0.16)


class Scene(P._Scene):
    """影を敷石の幅の中に切る（隣のマスの地面へは落とさない）"""

    def shadows(self):
        lim = core.TILE / 2 - 0.25
        out = []
        for vs, _f in super().shadows():
            for ax in (0, 1):
                for s in (1, -1):
                    new = []
                    for a, b in zip(vs, vs[1:] + vs[:1]):
                        da, db = lim - s * a[ax], lim - s * b[ax]
                        if da >= 0:
                            new.append(a)
                        if da * db < 0:
                            new.append(a.lerp(b, da / (da - db)))
                    vs = new
                    if not vs:
                        break
                if not vs:
                    break
            if len(vs) >= 3:
                out.append((vs, [tuple(range(len(vs)))]))
        return out

def beam(half, sec, rise=0.0, slant=0.0, full=4.4, n=32):
    """x に沿う梁。sec = 断面 [(y, z)]。rise = 端（x = full）での反りの高さ、slant = 上ほど長くする量（断面の上端で）"""
    z0, z1 = min(z for _y, z in sec), max(z for _y, z in sec)
    verts = []
    for i in range(n + 1):
        t = 2 * i / n - 1
        for y, z in sec:
            x = t * (half + slant * (z - z0) / (z1 - z0))
            verts.append(Vector((x, y, z + rise * abs(x / full) ** 2.6)))
    m = len(sec)
    faces = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n) for j in range(m)]
    return verts, faces + [tuple(range(m)), tuple(range(n * m, (n + 1) * m))]

def rect(d, z0, z1):
    return [(-d / 2, z0), (d / 2, z0), (d / 2, z1), (-d / 2, z1)]

def roof(d, z0, z1, eave):
    """笠木の断面: 両側へ下がる浅い屋根の形"""
    return [(-d / 2, z0), (d / 2, z0), (d / 2, z0 + eave), (0, z1), (-d / 2, z0 + eave)]

def cap(d, z0, z1, eave, th):
    """笠木の上の雪: 屋根の面に沿い、角を丸めた厚み th"""
    w = d / 2 + 0.02
    return [(-w, z0 + eave - 0.03), (w, z0 + eave - 0.03), (w, z0 + eave + th * 0.7), (w * 0.55, z1 + th * 0.85), (0, z1 + th),
            (-w * 0.55, z1 + th * 0.85), (-w, z0 + eave + th * 0.7)]

def pillar(x0, x1, z0, z1, r0, r1, n=24):
    """傾き（転び）つきの丸柱。x0・r0 = 下、x1・r1 = 上"""
    verts = [Vector((x + r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z))
             for x, r, z in ((x0, r0, z0), (x1, r1, z1)) for i in range(n)]
    return verts, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n)), tuple(range(n, 2 * n))]

def turned(x, rings):
    return SL._turned(Vector((x, 0, 0)), rings, n=24)

def myojin(sc, k, snow, stone, px=PX, only=None):
    """px = 柱の横のずれ。only = -1・1 なら、その側の柱だけ（奥の柱を切り分ける型紙。#1595）"""
    body = STONE if stone else RED
    lean = 0.14                                   # 転び（上ほど内へ。画面で約 1px）
    r0, r1 = (0.31, 0.27) if stone else (0.285, 0.265)
    nuki, top = (2.66, 3.02), 3.62                # 貫の下端・上端、柱の上端
    shim, kasa, depth = (0.36, 0.40, 0.86) if stone else (0.34, 0.34, 0.84)
    half, rise = (4.00, 0.30) if stone else (4.05, 0.40)
    full = 4.4 * (half + SIGN_STRETCH * (px - PX)) / half     # 反りは長さに合わせる（way の版は 4.4 のまま）
    half, out = half + SIGN_STRETCH * (px - PX), px - PX
    for s in ((-1, 1) if only is None else (only,)):
        at = lambda z: s * (px - lean * z / top)
        if stone:
            sc.add(BASE, turned(s * px, [(0, 0.56), (0.10, 0.56), (0.24, 0.42), (0.26, 0.30)]), k)
        else:
            sc.add(BASE, turned(s * px, [(0, 0.52), (0.12, 0.52), (0.16, 0.44)]), k)
            sc.add(BLACK, pillar(at(0.1), at(0.62), 0.1, 0.62, 0.335, 0.335), k)
            sc.add(RED, turned(at(top), [(top - 0.13, 0.30), (top - 0.08, 0.38), (top + 0.01, 0.38)]), k)   # 台輪
        sc.add(body, pillar(at(0.1), at(top), 0.1, top, r0, r1), k)
        if snow:                                  # 亀腹に積もった雪
            sc.add(SNOW, turned(s * px, [(0.0, 0.62), (0.13, 0.60), (0.26, 0.40), (0.30, 0.30)]), k, shadow=False)
    if only is not None:
        return
    sc.add(body, beam(3.72 + out, rect(0.30, *nuki)), k)
    z1 = top + shim
    sc.add(STONE_D if stone else body, beam(half - 0.30, rect(0.52, top, z1 + 0.01), rise, 0.12, full), k)            # 島木
    sc.add(STONE if stone else BLACK, beam(half, roof(depth, z1, z1 + kasa, kasa * 0.55), rise, 0.18, full), k)  # 笠木
    # 額束と扁額（文字は入れない）
    sc.box(STONE_D if stone else body, -0.17, 0.17, -0.13, 0.13, nuki[1], top + 0.02, k)
    w, a, b = 0.40, nuki[1] - 0.06, top + 0.12
    sc.box(STONE if stone else GOLD, -w, w, -0.44, -0.28, a, b, k, shadow=False)
    sc.box(PLATE if stone else BLACK, -w + 0.16, w - 0.16, -0.47, -0.40, a + 0.14, b - 0.14, k, shadow=False)
    if snow:
        sc.add(SNOW, beam(half + 0.17, cap(depth, z1, z1 + kasa, kasa * 0.55, 0.17), rise, full=full), k, shadow=False)
        for s in (-1, 1):                         # 貫の上（柱の外と、柱と扁額の間）
            for x0, x1 in ((3.30 + out, 3.70 + out), (0.50, 2.62 + out)):
                sc.box(SNOW, *sorted((s * x0, s * x1)), -0.16, 0.16, nuki[1] - 0.01, nuki[1] + 0.12, k, shadow=False)
    if stone:
        shimenawa(sc, k, snow, px)

def shimenawa(sc, k, snow, px=PX):
    """柱の間のしめ縄（中ほどが太い）と紙垂"""
    y, z, sag, half = -0.36, 2.50, 0.34, px - 0.12
    n = 24
    line = lambda t: Vector((t * half, y, z - sag * (1 - t * t)))
    verts, m = [], 10
    for i in range(n + 1):
        t = 2 * i / n - 1
        r = 0.115 + 0.075 * (1 - t * t)
        verts += [line(t) + Vector((0, r * math.cos(2 * math.pi * j / m), r * math.sin(2 * math.pi * j / m))) for j in range(m)]
    faces = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n) for j in range(m)]
    sc.add(ROPE, (verts, faces + [tuple(range(m)), tuple(range(n * m, (n + 1) * m))]), k, shadow=False)
    for s in (-1, 1):
        sc.add(ROPE, turned(s * (px - 0.1), [(z - 0.11, 0.37), (z + 0.11, 0.37)]), k, shadow=False)
    for t in (-0.60, -0.20, 0.20, 0.60):
        p = line(t)
        for dx, za, zb in ((-0.06, 0.12, 0.36), (0.08, 0.34, 0.60)):   # 段ちがいの 2 枚で折れを見せる
            sc.box(PAPER, p.x + dx - 0.13, p.x + dx + 0.13, y - 0.05, y + 0.01, p.z - zb, p.z - za, k, shadow=False)

def shinmei(sc, k, snow, px=PX, only=None):
    """素木の神明系: 反りの無い丸太の笠木、柱の外へ出ない貫、額なし。px・only は myojin と同じ"""
    top, r = 3.92, 0.27
    kasa = 4.15 + SIGN_STRETCH * (px - PX)
    for s in ((-1, 1) if only is None else (only,)):
        sc.add(BASE, turned(s * px, [(0, 0.46), (0.07, 0.46), (0.10, 0.40)]), k)
        sc.add(WOOD, pillar(s * px, s * px, 0.05, top, r, r - 0.02), k)
        if snow:
            sc.add(SNOW, turned(s * px, [(0.0, 0.56), (0.10, 0.52), (0.20, 0.36), (0.22, 0.28)]), k, shadow=False)
    if only is not None:
        return
    sc.add(WOOD, beam(px, rect(0.24, 2.86, 3.20)), k)
    R, zc = 0.32, top + 0.20
    ring = lambda q, a0=0.0, a1=2 * math.pi, n=20: [(q * math.cos(a0 + (a1 - a0) * i / n), zc + q * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n)]
    sc.add(WOOD, beam(kasa, ring(R)), k)
    for s in (-1, 1):                             # 木口（明るい切り口）
        v, f = beam(0.02, ring(R - 0.03))
        sc.add(WOOD_END, ([p + Vector((s * kasa, 0, 0)) for p in v], f), k, shadow=False)
    if snow:
        sc.add(SNOW, beam(kasa + 0.01, ring(R + 0.10, math.radians(12), math.radians(180), 14)), k, shadow=False)
        sc.box(SNOW, -px + 0.26, px - 0.26, -0.14, 0.14, 3.19, 3.31, k, shadow=False)


def _build(kind, k, snow, px=PX, only=None):
    sc = Scene()
    if kind == "wood":
        shinmei(sc, k, snow, px, only)
    else:
        myojin(sc, k, snow, kind == "stone", px, only)
    return sc


def _render(tag, sc):
    im = P._render(tag, sc)
    for blob in SL._blobs((im[..., 3] > 0) & (im[..., 3] < 255)):  # 笠木と貫のすき間に覗く影の切れ端は、汚れに見えるので消す
        if blob.sum() < BLOB_MIN * core.SCALE ** 2:
            im[blob] = 0
    return im


def sign_sheet(name, kind, road):
    """鳥居の標識（#1595）のシート name を描く。列 2〜5 が image[0]〜[3]（北 = 南北の道の手前、南 = 南北の道の奥、
    西 = 東西の道の奥、東 = 東西の道の手前。obj/roadsign.cc の calc_image は 奥の絵を車両の下、手前の絵を上に描く）。
    列 6・7 は分けない全体の絵（南北・東西）で、行き止まりの北と東の frontimage が使う（ami_dat.sign_torii_dat_text）。
    まず鳥居の全体を描き、奥の柱だけを描いた型紙と色が合う画素と、影を、奥へ分ける（重ねると全体の絵に戻る）"""
    core.set_anchor(C.ROAD_CY)
    eevee = bpy.context.scene.eevee
    samples, eevee.taa_render_samples = eevee.taa_render_samples, P.SAMPLES
    px = PX_ROAD if road else PX
    out = np.zeros((N, (FIRST_COLUMN + 6) * N, 4), np.uint8)
    out[...] = (*core.TRANSPARENT, 255)
    for k in range(2):
        whole = _render(f"{name}_{k}", _build(kind, k, False, px))
        # 奥の柱: 画面で上に写る側
        stencils = [P._render(f"{name}_{k}_{n}", _build(kind, k, False, px, s)) for n, s in enumerate((-1, 1))]
        far = min(stencils, key=lambda im: np.nonzero(im[..., 3] == 255)[0].mean())
        same = (far[..., 3] == 255) & (np.abs(whole[..., :3].astype(int) - far[..., :3].astype(int)).max(axis=2) <= 6)
        back = (whole[..., 3] > 0) & (same | (whole[..., 3] < 255))
        front = (whole[..., 3] > 0) & ~back
        columns = (1, 0) if k == 0 else (2, 3)            # (奥, 手前) の image の番号
        for c, mask in zip(columns, (back, front)):
            x = (FIRST_COLUMN + c) * N
            out[:, x:x + N][mask] = whole[mask]
        x = (FIRST_COLUMN + 4 + k) * N
        out[:, x:x + N][whole[..., 3] > 0] = whole[whole[..., 3] > 0]
    eevee.taa_render_samples = samples
    C.save_rgba(R.sheet_path(name + ".png"), out)
    print(f"[sheet] {name}")


def sheet(name, kind):
    """シート name を描く"""
    core.set_anchor(C.ROAD_CY)
    eevee = bpy.context.scene.eevee
    samples, eevee.taa_render_samples = eevee.taa_render_samples, P.SAMPLES
    out = np.zeros((N, (FIRST_COLUMN + 4) * N, 4), np.uint8)
    out[...] = (*core.TRANSPARENT, 255)
    for c in range(4):
        im = _render(f"{name}_{c}", _build(kind, c % 2, c >= 2))
        im[im[..., 3] == 0] = (*core.TRANSPARENT, 255)
        out[:, (FIRST_COLUMN + c) * N:(FIRST_COLUMN + c + 1) * N] = im
    eevee.taa_render_samples = samples
    C.save_rgba(R.sheet_path(name + ".png"), out)
    print(f"[sheet] {name}")
