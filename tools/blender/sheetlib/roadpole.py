"""道路の片側に立つ電柱と、たるんだ電線の way-object のシート（AMI #662。飾りで、電化はしない）。

直線・坂・カーブ・分岐は、歩道の電柱（sidewalk.py の _pole_parts）の柱・腕木・電線を路面の高さに下ろして使う。
歩道の電柱に無い斜めのセルは、ここで作る:
- 線は斜めの経路と平行で、横へ d/√2（d は直線の柱の寄せ）。タイルの辺では直線の線と同じ位置（x = ∓d または y = ±d）を通る。
- 柱は 1 タイルおき（間隔 2 × TILE/√2。2026-12-13、ユーザーの決定）。立てるのは柱がタイルの角に寄るセルで、角のセルから 0.65 の所が
  どの辺にもなるので、辺での電線の高さの差は直線の電線と最大約 1.5px（中ほどのセルに立てると、辺がたるみの中央に来て約 3px ずれる）。
- 画面で縦の斜め（sw・ne）の側は、南北の道につながる側（西の側）にする（2026-12-13、ユーザーの決定）。東西の道とは側が逆になる。
"""
import math
import os

from mathutils import Vector

from . import sheetlib as _s
from . import sidewalk as _sw
from .cells import ROAD_CY, cut_alpha, load_rgba8, make_sheet, render_cell, save_own_mask, save_rgba, widen_columns
from .core import TILE, apply_slope, box, clear_models, make_material, mesh_object, set_anchor

# 斜めのセル: (行, 列) → (名前, つながる 2 辺, 奥（back）の版の柱を寄せる向き)。位置は way のシートの diagonal の並び
_ROAD_POLE_DIAG = {(2, 0): ("diag_sw", "sw", (-1, -1)), (2, 1): ("diag_nw", "nw", (-1, 1)),
                   (2, 2): ("diag_ne", "ne", (-1, -1)), (2, 3): ("diag_se", "se", (-1, 1))}
_MID = {"n": (0, 1), "e": (1, 0), "s": (0, -1), "w": (-1, 0)}
_PERIOD = 2 * TILE / math.sqrt(2)  # 斜めの柱の間隔（斜めの 2 タイル分の経路の長さ）


def _clip(p, u):
    """直線 p + u*s がタイル（辺の外へ POLE_PAD だけ広げた正方形）の中にある s の範囲。無ければ None"""
    half = TILE / 2 + _sw.POLE_PAD
    lo, hi = -math.inf, math.inf
    for a, d in ((p.x, u.x), (p.y, u.y)):
        t0, t1 = sorted(((-half - a) / d, (half - a) / d))
        lo, hi = max(lo, t0), min(hi, t1)
    return (lo, hi) if hi > lo else None


def _diag_wire(base, u, span, z, at, mat):
    """base を通る向き u の電線の、span の区間。たるみは柱の間隔 _PERIOD を 1 周期にする。at は base から見た柱の位置
    （このセルに柱が無いときは、隣のセルの柱）"""
    lo, hi = span
    wide, high = _sw.POLE_WIRE
    if u.x * u.y < 0:  # 画面で縦の斜め（sw・ne）
        wide = _sw.POLE_WIRE_UPRIGHT
    side = Vector((-u.y, u.x)) * (wide / 2)
    n = max(1, math.ceil((hi - lo) / TILE * _sw.POLE_SAG_SEGMENTS))
    verts, faces = [], []
    for i in range(n + 1):
        s = lo + (hi - lo) * i / n
        t = ((s - at) / _PERIOD) % 1.0
        zc = z - _sw.POLE_SAG * 4 * t * (1 - t)
        c = base + u * s
        for k, h in ((-1, -high / 2), (1, -high / 2), (1, high / 2), (-1, high / 2)):
            verts.append(Vector((c.x + side.x * k, c.y + side.y * k, zc + h)))
    for i in range(n):
        b = i * 4
        faces += [(b + k, b + (k + 1) % 4, b + 4 + (k + 1) % 4, b + 4 + k) for k in range(4)]
    faces += [(0, 3, 2, 1), (n * 4, n * 4 + 1, n * 4 + 2, n * 4 + 3)]
    return mesh_object("pole_wire", verts, faces, mat)


def _diag_parts(exits, back, variant):
    """斜めのセルの電線と、角に寄るセルなら柱と腕木"""
    a, b = exits
    mid = Vector((_MID[a][0] + _MID[b][0], _MID[a][1] + _MID[b][1])) * (TILE / 4)
    out = Vector(back).normalized() * (1 if variant == "back" else -1)
    pos = mid + out * (abs(_sw.pole_shift("back")[0]) / math.sqrt(2))
    u = Vector((_MID[b][0] - _MID[a][0], _MID[b][1] - _MID[a][1])).normalized()
    if u.x < 0:  # 同じ並びの 2 タイル（nw と se など）で向きをそろえる
        u = -u
    # 腕木の上の位置の向き。北・南の辺で直線の通信線（x の正の側へずれる）と合う向き
    across = Vector((u.y, -u.x)) if u.y > 0 else Vector((-u.y, u.x))
    has_pole = out.dot(mid) > 0
    pole, arm, wire = (make_material(m, p) for m, p in ((_sw._M_SW_POLE, "pole"), (_sw._M_SW_POLE_ARM, "pole_arm"),
                                                        (_sw._M_SW_POLE_WIRE, "pole_wire")))
    za = _sw.POLE_H - _sw.POLE_ARM_DOWN
    length, thick, arm_high = _sw.POLE_ARM
    if has_pole:
        low = _sw.POLE_H * 0.55
        mesh_object("pole_low", *box(pos.x, pos.y, low / 2, _sw.POLE_W, _sw.POLE_W, low), pole)
        mesh_object("pole_high", *box(pos.x, pos.y, low + (_sw.POLE_H - low) / 2, _sw.POLE_TOP_W, _sw.POLE_TOP_W,
                                      _sw.POLE_H - low), pole)
        mesh_object("pole_arm", *box(pos.x, pos.y, za, thick, length, arm_high, rot=math.atan2(u.y, u.x)), arm)
    at = 0.0 if has_pole else _PERIOD / 2
    zw = za + arm_high / 2 + _sw.POLE_WIRE[1] / 2
    for off, z in [(w, zw) for w in _sw.POLE_WIRE_X] + [(_sw.POLE_CABLE_OFF, _sw.POLE_CABLE_Z)]:
        base = pos + across * (off / math.sqrt(2))  # 斜めの線は辺を √2 倍の幅で横切るので、辺では直線の電線の間隔と同じになる
        span = _clip(base, u)
        if span:
            _diag_wire(base, u, span, z, at, wire)


def _level_parts(exits, slope, variant):
    """歩道の電柱の部品を、路面の高さ（歩道の敷石の分を下げる）に置いて坂に沿わせる。東西の通信線だけは柱の反対の脇
    （寄せ − POLE_CABLE_OFF）へ移す: 画面で横の斜め（nw・se）のセルは南北の辺の通信線に合わせてあり、東西の辺ではこの位置を通る"""
    drop = _sw.SIDEWALK_H + _sw.PAVING_TH
    cable_y = _sw.pole_shift(variant)[1] + _sw.POLE_CABLE_OFF
    for ob in _sw._pole_parts(exits, None, variant):
        ys = [v.co.y for v in ob.data.vertices]
        # 東西の通信線: y の幅が電線の太さだけで、中心が柱の通信線の位置にある
        move = max(ys) - min(ys) < _sw.POLE_WIRE[0] * 1.5 and abs((max(ys) + min(ys)) / 2 - cable_y) < 1e-3
        for v in ob.data.vertices:
            v.co.z -= drop
            if move:
                v.co.y -= 2 * _sw.POLE_CABLE_OFF
        if slope:
            apply_slope(ob, slope)


def _solid_alpha(path):
    """半透明の縁の画素を捨てる（柵・歩道の電柱と同じ）"""
    im = load_rgba8(path).copy()
    cut_alpha(im, _sw.FENCE_ALPHA)
    return im


def _level_cell(cname, exits, slope, variant):
    clear_models()
    _level_parts(exits, slope, variant)
    path = render_cell(cname)
    im = _solid_alpha(path)
    m = _sw._own(cname, slope, _sw.POLE_RISE)
    if slope:  # 坂: 持ち分を左右へ 1 列広げる（歩道の電柱と同じ）
        save_own_mask(os.path.join(_s.WORK, cname + "_own.png"), widen_columns(m))
    save_rgba(path, im)
    return path


def _diag_cell(cname, exits, back, variant):
    clear_models()
    _diag_parts(exits, back, variant)
    path = render_cell(cname)  # 持ち分で切らない（電線は形の側で辺で切ってある。柱と腕木は角からはみ出す）
    save_rgba(path, _solid_alpha(path))
    return path


def road_pole_sheet(sheet, variant, label="P", style="road", thin_wire=False):
    """道路の電柱の way-object のシート（#662）。variant（back・front）は柱を寄せる側。セルの並びは way のシートと同じで、
    分岐の絵と近い斜め（close）は持たない。dat は back の版が奥の絵（backimage。車両より先に描く）、front の版が手前の絵。
    アイコン（0,0）・カーソル（0,1）は仮の絵（AMI のアイコンは描かず、icons.py が書く）。
    thin_wire なら、書いたシートの電線を 1 画素の太さにする（歩道の電柱と同じ後処理 sidewalk.sidewalk_thin_wires。AMI #875）"""
    set_anchor(ROAD_CY)
    cells = {pos: _level_cell(f"{sheet}_{name}", exits, slope, variant) for pos, (name, exits, slope) in _sw._jobs().items()}
    cells.update({pos: _diag_cell(f"{sheet}_{name}", exits, back, variant)
                  for pos, (name, exits, back) in _ROAD_POLE_DIAG.items() if not _s.ONLY or name in _s.ONLY})
    clear_models()
    _level_parts("ns", None, variant)
    cells[(0, 0)] = _s.render_icon(sheet + "_icon", 0.5, shift=(-0.14, 0.2), label=label, style=style)
    cells[(0, 1)] = cells[(0, 2)]
    make_sheet(cells, 4, 10, os.path.join(_s.SRC, sheet + ".png"))
    if thin_wire:
        _sw.sidewalk_thin_wires(os.path.join(_s.SRC, sheet + ".png"))
