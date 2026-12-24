"""盛土の建物の版（AMI #372・#1139）のシート（共通の描画の道具 sheetlib の一部。tools/README.md）。

盛土の way（sheetlib の embankment_sheet）と同じ楔を、type=cur の 1x1・1x2 の建物の絵にする。直線と外の角（EMBANKMENT_BUILDING_LAYOUTS）は
way の形の式（_emb_height・_emb_solid）をそのまま使う。坂の脇・内の角・1 段の直線（#1139）は、傾いた平面を高さ 0〜上端で切った形（_solid）で、
外へ向かう傾きを直線と同じ 1 タイルで 2 段にそろえるので、直線・外の角・way と並べても面と法枠の線が続く。
建物は隣とつながらないので、側面はどの辺にも作る。
上端の高さの平らな面（内の角と 2 段の坂の脇の切り）は法枠でなく、歩道の見た目（敷石と、法面との境の縁石。_top。#1172）。
シートは 2 行（夏・雪）で、列は sheet_rows の embankment_building_cells（1x1 は layout の数、1x2 はその 2 倍）。
"""
import os

import numpy as np
from mathutils import Vector
from sheet_rows import EMBANKMENT_BUILDING_LAYOUT_COUNT, embankment_building_cells  # dat を書く側も同じ定義を読む

from . import sheetlib as _s
from .cells import CELL, GROUND_CY, SCALE, _ground_mask, cut_alpha, load_rgba8, make_sheet, render_cell, save_rgba, spread_rows
from .core import H, TILE, WORK, clear_models, make_material, material, mesh_object, named_materials, set_anchor
from .road_parts import CURB_W, _M_CURB

# layout 順の (way の形の名前, 側)。地図を右へ 90 度回すと layout が (l + 3) % 4 になる（本体の gebaeude.cc の rotate_layout）ので、
# 法面の向き（直線）は 南・東・北・西、台の高い角（外の角）は 北西・南西・南東・北東 の順にする
EMBANKMENT_BUILDING_LAYOUTS = {
    "straight": (("ew", "front"), ("ns", "front"), ("ew", "back"), ("ns", "back")),
    # 外の角（高いのがその角だけ）になる側: nw・sw・ne は front、se は back（_emb_height の内の角は front の se と back の nw・ne・sw）
    "corner": (("corner_nw", "front"), ("corner_sw", "front"), ("corner_se", "back"), ("corner_ne", "front")),
}
assert all(len(_v) == EMBANKMENT_BUILDING_LAYOUT_COUNT for _v in EMBANKMENT_BUILDING_LAYOUTS.values()), "盛土の建物の向きの数が layout の数と違う"

# layout 0〜3 の坂が下る向き（南・東・北・西。Blender は北が +y）
_DOWN = ((0, -1), (1, 0), (0, 1), (-1, 0))
# 坂の先（下の端）で道路の縁に残す高さ（段。画面で約 1.5px）。0 にすると、先の数画素で道路の側の擁壁の色が見えた（#1139）
_TOE = 0.09
# 手前（南・東）へ下る絵の、下の端を隣のタイルへ延ばす長さと、持ち分を広げる画素（どちらも #1139）。平らな道路は自分の菱形の上の 1 行を描かず、
# 奥のタイルのはみ出しに任せる（cells.py の ROAD_CY）ので、延ばさないと法面と道路の間に草の線が出る
_FOOT_LIP = 0.45
_FOOT_ROWS = 1


def _ramp(high, length):
    """坂の道路の縁の高さ（段）。上の端が high、length タイル先の下の端が _TOE。(定数, 下る向きの傾き)"""
    return high, (_TOE - high) / length


# 種類 → (上端の段, [(定数, 下る向き u の傾き, 外の向き v の傾き), …])。高さ（段）は、平面の高い方を 0〜上端で切った物。
# u は坂の上のタイルの上の辺が 0・タイル 1 枚で 1、v は道路の縁が 0・外の縁が 1
_PLANES = {
    "ramp_fill": (2, [(*_ramp(2, 2), -2)]),                              # 外が低い: 道路の縁から外へ下る
    "ramp_edge": (2, [(*_ramp(2, 2), -2), (2, -2, 0)]),                  # 外が低く上の側が崖: 崖に沿う直線と谷でつながる
    "ramp_cut": (2, [(2, -1, 2)]),                                       # 外が高い: 道路の縁から外へ上る
    "ramp1_fill": (1, [(*_ramp(1, 1), -2)]),
    "ramp1_cut": (1, [(*_ramp(1, 1), -2), (-1, 0, 2), (1, -2, 0)]),      # 道路の縁・外の崖・上の側の崖からそれぞれ下る
    "inner": (2, [(2, -2, 2)]),                                          # 上の側と外の側が崖。低いのは道路の側の下の角だけ
    "low": (1, [(1, -2, 0)]),
}


def _clip(poly, g):
    """多角形 poly を g(p) >= 0 の側だけ残す"""
    out = []
    for p, q in zip(poly, poly[1:] + poly[:1]):
        a, b = g(p), g(q)
        if a >= 0:
            out.append(p)
        if a > 0 > b or a < 0 < b:
            t = a / (a - b)
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def _area(poly):
    """多角形の面積"""
    return abs(sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, poly[1:] + poly[:1]))) / 2


def _in_tile(poly):
    """多角形のうち、タイルの内側の分"""
    half = TILE / 2
    for a in (0, 1):
        for sign in (1, -1):
            poly = _clip(poly, lambda p: half - sign * p[a])
    return poly


def _solid(fns, top, lips):
    """高さ（段）min(top, max(fns)) の面と、タイルの縁の縦の面（頂点, 面, 上端の平らな面）。fns は一次式。高さ 0 以下の所は作らない（地面が見える）。
    上端の平らな面は面に入れず、(その面の一次式, 多角形) の一覧で返す（歩道の見た目で別に作る。_top）。
    lips は (西, 東, 南, 北) の辺を外へ延ばす長さ。面は延長上に置く（傾きを変えない）"""
    half = TILE / 2
    x0, x1, y0, y1 = -half - lips[0], half + lips[1], -half - lips[2], half + lips[3]
    square = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    polys = []
    for i, f in enumerate(fns):
        part = square
        for j, other in enumerate(fns):
            if j != i:
                part = _clip(part, lambda p: f(p) - other(p))
        polys += [(_clip(_clip(part, f), lambda p: top - f(p)), None), (_clip(part, lambda p: f(p) - top), f)]
    verts, faces, tops = [], [], []

    def add(p, z):
        verts.append(Vector((p[0], p[1], z)))
        return len(verts) - 1

    for poly, crease in polys:
        edges = list(zip(poly, poly[1:] + poly[:1]))
        if len(poly) < 3 or abs(sum(p[0] * q[1] - q[0] * p[1] for p, q in edges)) < 1e-6:
            continue
        z = [H * min(top, max(0.0, *(f(p) for f in fns))) for p in poly]
        if crease is None or _area(_in_tile(poly)) < 1e-3:   # 上端がタイルの外の延ばし（lips）だけの物は法枠のまま
            faces.append(tuple(add(p, h) for p, h in zip(poly, z)))
        else:
            tops.append((crease, poly))
        for i, (p, q) in enumerate(edges):
            j = (i + 1) % len(poly)
            on_edge = any(abs(p[a] - c) < 1e-6 and abs(q[a] - c) < 1e-6 for a, c in ((0, x0), (0, x1), (1, y0), (1, y1)))
            if on_edge and max(z[i], z[j]) > 1e-6:
                faces.append((add(p, -0.05), add(q, -0.05), add(q, z[j]), add(p, z[i])))
    return verts, faces, tops


def _plane(layout, side, tile, c, gu, gv):
    """_PLANES の 1 枚を、タイルの座標の式にする。side は下る人から見て右 +1・左 -1、tile は坂の上のマス 0・下のマス 1"""
    dx, dy = _DOWN[layout]
    ox, oy = dy * side, -dx * side
    return lambda p: c + gu * ((p[0] * dx + p[1] * dy) / TILE + 0.5 + tile) + gv * ((p[0] * ox + p[1] * oy) / TILE + 0.5)


def _part(kind, layout, tile, lip):
    """#1139 の種類の 1 タイルの形（_solid の値）と、上端の段と、持ち分を手前へ広げる向き（_cell の foot）"""
    base, _, side = kind.rpartition("_")
    if side not in ("left", "right"):
        base, side = kind, "right"
    top, planes = _PLANES[base]
    last = tile == (len(embankment_building_cells(kind)) // EMBANKMENT_BUILDING_LAYOUT_COUNT) - 1
    toe = last and layout in (0, 1) and base in ("ramp_fill", "ramp_edge", "ramp1_fill", "ramp1_cut")   # 坂の先が手前の辺にある
    lips = [lip] * 4
    if toe:
        lips[2 if layout == 0 else 1] = _FOOT_LIP
    fns = [_plane(layout, 1 if side == "right" else -1, tile, *p) for p in planes]
    return _solid(fns, top, lips), top, "toe" if toe else None


def _top(tops, top, paving, curb):
    """上端の平らな面を歩道の見た目にする: 法面との境（多角形の、面の一次式が上端に等しい辺）から幅 CURB_W を縁石、残りを敷石にする。
    隣のマスとの境には縁を引かない（並べた上の面がつながる）。面の高さは変えない（輪郭が変わらない）"""
    half = TILE / 2
    for name, spec, part in (("top_curb", curb, -1), ("top_paving", paving, 1)):
        verts, faces = [], []
        for f, poly in tops:
            # f は一次式なので、勾配の大きさで割ると境の直線からの距離になる
            grad = np.hypot(f((1, 0)) - f((0, 0)), f((0, 1)) - f((0, 0)))
            piece = _clip(poly, lambda p: part * ((f(p) - top) / grad - CURB_W))
            if len(piece) >= 3:
                faces.append(tuple(range(len(verts), len(verts) + len(piece))))
                verts += [Vector((p[0], p[1], H * top)) for p in piece]
        if not faces:
            continue
        # まだらの粒の大きさは物の外形で決まるので、使わない頂点を四隅に足して、歩道の敷石の板とおおよそ同じ 1 タイルの大きさにする
        verts += [Vector((x, y, H * top)) for x in (-half, half) for y in (-half, half)]
        mesh_object(name, verts, faces, make_material(spec, name))


def _foot(verts, faces, layout, lip):
    """直線の下端（高さ 0 の辺）の先と、その辺の両端の外に、同じ傾きの細い面を足す（手前の道路との間の草の線と、並べた継ぎ目の
    草の点を埋める。もとの面は動かさない）"""
    dx, dy = _DOWN[layout]
    half, top = TILE / 2, _s.ELEV_STEPS * H
    end = half + lip
    # (下る向きの範囲, 辺に沿う範囲)。両端も下端から先だけ（上まで延ばすと、並びの端に画素が飛び出す）
    for (d0, d1), (w0, w1) in (((lip, _FOOT_LIP), (-end, end)), ((0, _FOOT_LIP), (-end - _FOOT_LIP, -end)), ((0, _FOOT_LIP), (end, end + _FOOT_LIP))):
        n = len(verts)
        for d in (d0, d1):
            for w in (w0, w1):
                verts.append(Vector((dx * (half + d) - dy * w, dy * (half + d) + dx * w, -(d - lip) * top / TILE)))
        faces.append((n, n + 2, n + 3, n + 1))


def _cell(cname, layout, foot, snow=False):
    """way と同じ持ち分（地面の菱形を上へ広げた列）で切る。foot は手前へ下る絵の下の端を隣のタイルへはみ出させる形:
    "edge" は下の辺（菱形の手前の 2 辺の片方）を _FOOT_ROWS 行と、その辺の両端を辺に沿って 2 列・1 行、
    "toe" は菱形を下る向きへ 2 列・1 行ずらした分（途中の 1 行・2 列だけの分も）。
    snow（雪の絵）の "edge" は、菱形の左の角の外へは出さない: 角の画素は、先に描かれる左手前のタイルの物（鉄道ホーム）の上に灰色の点で
    出た（AMI #1314）。並べた継ぎ目は隣の盛土の下の角の画素が埋め、列の端は地面も雪で見えない"""
    if foot is None:
        return _s._pier_cell(cname, None)
    img = load_rgba8(render_cell(cname)).copy()
    own = _ground_mask(None, None, GROUND_CY)
    keep = spread_rows(own, up=_s.PIER_RISE)
    if foot == "edge":
        more = _ground_mask(None, None, GROUND_CY, spill=_FOOT_ROWS * SCALE)
        half = np.arange(CELL) < CELL // 2
        keep = keep | (more & (half if layout == 0 else ~half))
        # 辺の両端。菱形の左右の角の列は持ち分の外なので、並べた継ぎ目に 2 画素ほどの草の点が出ていた
        shifts = ((1, 0), (0, -2), (1, 2), (-1, -2)) if layout == 0 else ((1, 0), (0, 2), (1, -2), (-1, 2))
    else:
        x = -2 if layout == 0 else 2
        shifts = ((1, x), (1, 0), (0, x))
    for dy, dx in shifts:
        for k in range(1, SCALE + 1):
            keep = keep | np.roll(own, (dy * k, dx * k), axis=(0, 1))
    if snow and foot == "edge":
        keep[:, :CELL // 4] = False
    cut_alpha(img, 250, keep)
    path = os.path.join(WORK, cname + "_full.png")
    save_rgba(path, img)
    return path


def embankment_building_sheet(sheet, kind, mat_skin, snow_skin, lip, paving, snow):
    """盛土の建物のシート。高さ 0 の面と底は描かない。lip は _emb_solid のもの（値は呼ぶ側のアドオンが持つ。render.py）。kind は EMBANKMENT_BUILDING_LAYOUTS のキーか、
    _PLANES のキー（坂の脇は後ろに _left・_right）。mat_skin・snow_skin は embankment_sheet と同じ。
    paving・snow は上端の平らな面の敷石の材質と、雪の絵の敷石・縁石の材質（sidewalk_sheet の同じ引数と同じ物を渡す）"""
    top = _s.ELEV_STEPS * H
    set_anchor(GROUND_CY)
    cols = embankment_building_cells(kind).values()
    per = len(cols) // EMBANKMENT_BUILDING_LAYOUT_COUNT
    cells = {}
    for row, skin, tag, on_top in ((0, mat_skin, "", (paving, _M_CURB)), (1, snow_skin, "_snow", (snow, snow))):
        with named_materials(skin):
            for col in cols:
                layout, tile = divmod(col, per)
                clear_models()
                if kind in EMBANKMENT_BUILDING_LAYOUTS:
                    tops = None
                    geom = _s._emb_solid(_s._emb_height(*EMBANKMENT_BUILDING_LAYOUTS[kind][layout]), top, open_floor=True, lip=lip)
                    foot = "edge" if kind == "straight" and layout in (0, 1) else None
                    if foot:
                        _foot(*geom, layout, lip)
                else:
                    (verts, faces, tops), level, foot = _part(kind, layout, tile, lip)
                    geom = verts, faces
                mesh_object("embankment", *geom, material(*_s.EMBANKMENT_MAT))
                if tops:
                    _top(tops, level, *on_top)
                cells[(row, col)] = _cell(f"{sheet}{tag}_{col}", layout, foot, snow=bool(tag))
    make_sheet(cells, 2, len(cols), os.path.join(_s.SRC, sheet + ".png"))
