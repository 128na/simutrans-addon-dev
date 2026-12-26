"""歩道・広場の小物（#1456。catalog.PLAZA_ITEMS）のシートを描く: 時計つきの案内板 clock・ベンチ bench・幅の広い案内板 board。

歩道の way（waytype=water）に置く roadsign で、もう一度押すと向きが変わる（dat は ami_dat.py の plaza_item_dat_text）。
シートの行 0 の列 0〜3 が image[0]〜[3]（北・南・西・東）。1 マスに出る絵は 1 枚で、影も同じ絵に半透明で入れる。
  - 列 0（北）と列 3（東）: 南（画面の左手前）を向く。押した 1 回目に出る
  - 列 1（南）と列 2（西）: 東（画面の右手前）を向く。もう一度押すと出る
  - 列 2・3 は東西に続く道（と一部の曲がり・T 字）で出る。道の縁の街路樹（手前）と真ん中の灯に隠れないように、SIDE_SHIFT だけ東へずらす。
    広場の中で出る列 0・1 はマスの真ん中
光る面（文字盤と地図）は、画面の px に合わせた図 MAP16・MAP24・_HANDS を塗る。ベンチの形は bench_parts.py。
"""
import math

import bpy
import median_lights as ML
import numpy as np
import sheetlib as R
import sidewalk_lights as SL
from bench_parts import METAL, WOOD, bench_parts
from mathutils import Matrix, Vector, geometry
from sheet_rows import ROADSIGN_ICON_CELL
from sheetlib import cells as C
from sheetlib import core

S = core.SCALE
CLOCK_PX = 13 * S                  # 時計の文字盤の直径（画面の px。縁を含む。奇数）
CLOCK_TOP = 4.45                   # 時計の上端の高さ
BOARD_TOP = 2.28                   # 案内板の面の上端の高さ
BENCH_PITCH = 5.0                  # ベンチの間隔（1 マスに 2 脚。隣のマスへ続けても等間隔）
SIDE_SHIFT = {"clock": 20, "bench": 0, "board": 16}  # 列 2・3 を東へずらす量（128 の画面の横の px。縦は半分。偶数）
SHADOW_LEN = 0.42                  # 影の長さ（光の角度どおりなら 1）
SHADOW_A = (84, 44)                # 影の不透明度（中・縁の 1px）。街路樹と同じ（#1421）
LIGHT = Vector((0.5417, 0.5417, -0.6428))
Z0 = SL.Z0                         # 足元 = 敷石の上面
N = C.CELL
SAMPLES = 64                       # 細い金物のちらつきを抑える（ほかのシートは 16）

M_METAL = lambda: core.material("plaza_metal", METAL, rough=0.45)
M_WOOD = lambda: core.material("plaza_wood", WOOD, rough=0.75)
M_BASE = lambda: core.material("plaza_base", (0.36, 0.355, 0.34), rough=0.9)
M_FACE = lambda: core.material("plaza_face", (0.8, 0.8, 0.9), special="light_white")     # 時計の文字盤
M_PANEL = lambda: core.material("plaza_panel", (0.8, 0.8, 0.8), special="window_lit1")   # 案内板の面
M_SHADOW = lambda: core.material("plaza_shadow", (0.016, 0.019, 0.017), special=core.SHADOW_MASK)
CODE = {n: C._code(i) for i, n in enumerate(C.MASK_NAMES)}

LIT = core.SPECIAL["light_white"][0]
RIM = (34, 40, 54)                 # 文字盤の縁の内側の 1px と、案内板の地図の縁
# 縮小では、区画に特殊色が 1 画素でもあると区画の全部がその色になる（#1498）。夜に光る特殊色は面の中だけに置き、
# 縁・針・道・見出しの隣は普通の色にする。g・b は特殊色（夜に、黄みの街区・青い水面として光る）。ほかは普通の色で夜は暗い。
# 現在地の赤 R も普通の色（特殊色だと縮小で大きな赤い塊になる）
PAL = {"N": (24, 56, 112), "W": (232, 236, 240), "F": RIM, "L": (224, 224, 216), "G": (96, 152, 80), "h": (184, 168, 152), "c": (112, 160, 216),
       "g": core.SPECIAL["window_lit1"][0], "b": core.SPECIAL["window_light"][0], "R": (232, 40, 32), "d": (24, 28, 40)}
# 案内板の面（列と行 = 128 の画面の px）。上は「案内」の帯、下は街区の地図と現在地の赤い点。実在の駅・会社の物は写さない
MAP16 = ["NNNNNNNNNNNNNNNN",
         "NWNWWWWWNWWWNNNN",
         "NNNNNNNNNNNNNNNN",
         "FGGGLhhhhLhhhLhF",
         "FGGGLgggLLggLLgF",
         "FGGGLgggLLggLLgF",
         "FLLLLLLLLLLLLLLF",
         "FggLLLRRLLggLGGF",
         "FggLLLRRLLggLGGF",
         "FcccccLLLLhhLGGF",
         "FFFFFFFFFFFFFFFF"]
MAP24 = ["NNNNNNNNNNNNNNNNNNNNNNNN",
         "NWNWWWWWNWWWNNNNNNNNNWWN",
         "NNNNNNNNNNNNNNNNNNNNNNNN",
         "FGGGGLhhhhhLhhhhLhhhLhhF",
         "FGGGGLggggLLgggLLggLLggF",
         "FGGGGLggggLLgggLLggLLggF",
         "FLLLLLLLLLLLLLLLLLLLLLLF",
         "FggLLcbbbbbcLRRLLggLLGGF",
         "FggLLcbbbbbcLRRLLggLLGGF",
         "FhhhLcccccccLLLLLhhhLGGF",
         "FFFFFFFFFFFFFFFFFFFFFFFF"]
_HANDS = {(0, 0): "d", (0, -1): "d", (0, -2): "d", (0, -3): "d", (1, 0): "d", (2, 1): "d",
          **{p: "W" for p in ((-1, 0), (-1, -1), (-1, -2), (-1, -3), (1, -1), (1, -2), (1, -3), (0, 1), (1, 1), (2, 0))}}  # 文字盤の中心からの px → 色。W は針の両わき


class _Scene:
    """部品の並び。local の座標（x = 左右、−y = 正面）を k×90° 回して pos に置く"""

    def __init__(self):
        self.parts, self.panels = [], []

    def add(self, mat, geo, k=0, pos=(0, 0), shadow=True):
        m = Matrix.Rotation(k * math.pi / 2, 4, "Z")
        self.parts.append((mat, [m @ Vector(v) + Vector((*pos, Z0)) for v in geo[0]], geo[1], shadow))

    def box(self, mat, x0, x1, y0, y1, z0, z1, k=0, pos=(0, 0), shadow=True):
        self.add(mat, core.box((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, x1 - x0, y1 - y0, z1 - z0), k, pos, shadow)

    def shadows(self):
        """部品ごとに、足元の面へ光の向きに落とした影（凸包）"""
        ground = Z0 + 0.02
        out = []
        for _mat, vs, _f, on in self.parts:
            if not on:
                continue
            pts = []
            for v in vs:
                h = max(0.0, v.z - ground) * SHADOW_LEN / -LIGHT.z
                pts.append((v.x + LIGHT.x * h, v.y + LIGHT.y * h))
            hull = [pts[i] for i in geometry.convex_hull_2d(pts)]
            if len(hull) >= 3:
                out.append(([Vector((x, y, ground)) for x, y in hull], [tuple(range(len(hull)))]))
        return out


def _pole(sc, pos, top):
    up = lambda z: Vector((0, 0, z))
    sc.add(M_BASE, core.box(0, 0, 0.07, 0.86, 0.86, 0.22), 0, pos)
    sc.add(M_METAL, SL._turned(up(0), [(0.1, 0.27), (0.42, 0.27), (0.52, 0.16)]), 0, pos)
    sc.add(M_METAL, ML._tube([up(0.4), up(top)], 0.150, n=12), 0, pos)


def _clock(sc, pos):
    """丸い時計。文字盤はカメラの向き（マスの角の向き）。画面で丸く見えるように、縦の半径を伸ばす"""
    rx, rz = CLOCK_PX / 2 / (ML.KX * math.sqrt(2)), CLOCK_PX / 2 / ML.KZ
    cz = CLOCK_TOP - rz
    n = 40
    ring = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
    r2 = math.sqrt(0.5)
    out, side = Vector((r2, -r2, 0)), Vector((r2, r2, 0))

    def drum(y0, y1, s):
        vs = [side * (c * rx * s) + out * y + Vector((0, 0, cz + q * rz * s)) for y in (y0, y1) for c, q in ring]
        return vs, [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    sc.add(M_METAL, drum(-0.20, 0.20, 1.0), 0, pos)
    sc.add(M_FACE, drum(0.18, 0.215, 0.86), 0, pos, shadow=False)
    sc.panels.append(("clock", Vector((*pos, Z0 + cz)) + out * 0.215))


def _board(sc, k, pos, art, posts=False):
    """両面の案内板。art の列・行が 128 の画面の 1px"""
    w, h = len(art[0]) * S / ML.KX, len(art) * S / ML.KZ
    z1 = BOARD_TOP
    z0 = z1 - h
    f, top = 1.05 * S / ML.KX, z1 + 1.2 * S / ML.KZ
    sc.box(M_METAL, -w / 2 - f, w / 2 + f, -0.17, 0.17, z0 - S / ML.KZ, top, k, pos)
    sc.box(M_PANEL, -w / 2, w / 2, -0.20, 0.20, z0, z1, k, pos, shadow=False)
    if posts:
        for s in (-1, 1):
            x = s * (w / 2 + f / 2)
            sc.box(M_METAL, x - 0.12, x + 0.12, -0.13, 0.13, 0, top, k, pos)
            sc.box(M_BASE, x - 0.30, x + 0.30, -0.34, 0.34, 0, 0.14, k, pos)
    m = Matrix.Rotation(k * math.pi / 2, 4, "Z")
    sc.panels.append(("board", m @ Vector((-w / 2, -0.20, 0)) + Vector((*pos, Z0 + z1)), k, art))


def _centre():
    """マスの真ん中を、柱の中心が画素の中心に来るようにずらした位置（柱と文字盤の幅が奇数の px）"""
    t = 0.5 / ML.KX
    return t / 2, t / 2


def _make(kind, k):
    sc = _Scene()
    if kind == "bench":
        for s in (-1, 1):
            pos = (s * BENCH_PITCH / 2, 0.0) if k == 0 else (0.0, s * BENCH_PITCH / 2)
            for mat, x0, x1, sec in bench_parts():
                sc.box({"metal": M_METAL, "wood": M_WOOD}[mat], x0, x1, *sec, k, pos)
    elif kind == "clock":
        p = _centre()
        _pole(sc, p, CLOCK_TOP - 0.7)
        _board(sc, k, p, MAP16)
        _clock(sc, p)
    else:
        _board(sc, k, (0, 0), MAP24, posts=True)
    return sc


def _to_px(v):
    return N / 2 + (v.x + v.y) * ML.KX, N / 2 + (v.x - v.y) * ML.KY - v.z * ML.KZ


def _paint(im, code, panel):
    """光る面に図を塗る（im を書き換える）。code は特殊色のマスクの番号"""
    yy, xx = np.mgrid[0:N, 0:N]
    if panel[0] == "clock":
        cx, cy = _to_px(panel[1])
        u, v = (np.floor_divide(xx - math.floor(cx), S), np.floor_divide(yy - math.floor(cy), S))
        hit = (abs(code - CODE["light_white"]) < 6) & (abs(u) <= 8) & (abs(v) <= 8)
        im[hit, :3] = LIT
        im[hit & ~np.logical_and.reduce(SL._sides(hit, S)), :3] = RIM
        for (a, b), c in _HANDS.items():
            im[hit & (u == a) & (v == b), :3] = PAL[c]
        return
    _t, o, k, art = panel
    sx, sy = _to_px(o)
    col = np.floor_divide(xx - round(sx), S)
    row = np.floor((yy + 0.5 - (sy + (xx + 0.5 - sx) * (-0.5 if k else 0.5))) / S).astype(int)
    hit = abs(code - CODE["window_lit1"]) < 6
    pix = np.array([[PAL[c] for c in r] for r in art], np.uint8)
    im[hit, :3] = pix[np.clip(row, 0, len(art) - 1)[hit], np.clip(col, 0, len(art[0]) - 1)[hit]]


def _shadow_alpha(sh):
    """影のマスク → 不透明度。縁の 1px だけ薄くする（1〜2px の細い影は薄くしない）"""
    inner = sh & np.logical_and.reduce(SL._sides(sh, S))
    by = np.logical_or.reduce(SL._sides(inner, S))
    return np.where(sh, np.where(inner | ~by, *SHADOW_A), 0).astype(np.uint8)


def _render(name, sc):
    """物と影を重ねた 1 セルの RGBA（影は半透明の黒）"""
    core.clear_models()
    for i, (mat, vs, fs, _s) in enumerate(sc.parts):
        core.recalc_normals(core.mesh_object(f"p{i}", vs, fs, mat()))
    path = C.render_cell(name)
    im = C.load_rgba8(path).copy()
    on = im[..., 3] >= 128
    im[..., :3], _ = C.finalize(np.dstack([im[..., :3], np.full((N, N), 255, np.uint8)]))
    if sc.panels:
        mask = C.load_rgba8(path[:-4] + "_mask.png")
        code = np.where(mask[..., 3] >= 128, mask[..., 0].astype(int), -99)
        for p in sc.panels:
            _paint(im, code, p)
    core.clear_models()
    for i, (vs, fs) in enumerate(sc.shadows()):
        core.mesh_object(f"s{i}", vs, fs, M_SHADOW())
    sh = C.load_rgba8(C.render_cell(name + "_sh"))[..., 3] >= 128
    for blob in SL._blobs(sh & ~on):         # ほかの物に隠れて切れ端だけ残った影（宙の短い線）を消す
        if blob.sum() < 10 * S * S:
            sh &= ~blob
    im[~on] = 0
    im[~on, 3] = _shadow_alpha(sh)[~on]
    im[on, 3] = 255
    return im


def sheet(name, kind):
    """シート name を描く。アイコンとカーソルのセルは空（icons.py が書く）"""
    core.set_anchor(C.ROAD_CY)
    eevee = bpy.context.scene.eevee
    samples, eevee.taa_render_samples = eevee.taa_render_samples, SAMPLES
    faces = [_render(f"{name}_{k}", _make(kind, k)) for k in (0, 1)]
    eevee.taa_render_samples = samples
    d = SIDE_SHIFT[kind] * S
    out = np.zeros((2 * N, (ROADSIGN_ICON_CELL[1] + 1) * N, 4), np.uint8)
    for c, (k, move) in enumerate(((0, 0), (1, 0), (1, d), (0, d))):
        out[:N, c * N:(c + 1) * N] = np.roll(faces[k], (move // 2, move), (0, 1))
    out[out[..., 3] == 0] = (*core.TRANSPARENT, 255)
    C.save_rgba(R.sheet_path(name + ".png"), out)
    print(f"[sheet] {name}")
