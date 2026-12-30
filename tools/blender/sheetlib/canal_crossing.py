"""水路の踏切（crossing。線路・道路 × 運河）のシート（AMI。#117）。跳ね橋（2 枚の桁が両岸から跳ね上がる）。
AMI は #680 で配布から外し、#1056 で描き直して戻した（pak128 の運河の上に敷く）。pak256 の tools/ami_way.py も自分の運河の物を描くのに読む。

本体は踏切のタイルで、2 本の way（運河と、線路か道路）の絵の上に、踏切の奥の絵（乗り物より前）と手前の絵（乗り物の後）を重ねる
（obj/crossing.cc の calc_image）。奥の絵は線路×道路の踏切（crossing.py）と同じくタイル全面を描き、下の way の絵を隠す:
    運河の直線の絵（運河の way のシートのセルをそのまま写す）→ 橋の床（下ろした桁か、岸の固定の部分）→ 奥の側の跳ね上げた桁
手前の絵は、閉じた絵（船が通る）の手前の側の跳ね上げた桁だけ。開いた絵（線路・道路の乗り物が通る）の手前の絵は空。
本体は waytype[0]（線路・道路）の乗り物が通るときに開き、waytype[1]（運河）の船が来ると閉じる（dataobj/crossing_logic.cc）。
狭軌は水路が waytype[0] になるので、dat は下ろした桁の列を closedimage、上げた桁の列を openimage に指す（ami_dat.py）。

橋の床:
- 道路: 床の板（タイルの幅いっぱい）と、床の縁の下の桁、両側の欄干。路面は、その道路の way のシートの直線のセルを写す
  （線路×道路の踏切と同じ。写したセルの sha256 を控えに書き、アドオンの検査が描き直し忘れを見つける）
- 線路: 鋼の床の板に、まくらぎとレール（線路の 4 種で共通の 1 枚）。レールは線路の way と同じ基準面（datums["rail"]）と
  横の範囲・高さで、隣の線路のタイルのレールとつなぐ
桁は岸（水面の縁 CANAL_BANK の位置）を軸に、タイルの中心へ向かって半分ずつ。開いた絵は 2 枚を下ろし、閉じた絵は RAISE_DEG 起こす。
奥・手前は運河で分ける（東西の運河は南の岸、南北の運河は東の岸が手前。船は閉じた桁の間を通る）。

シートの並び（crossing.py と同じ。dat を書く側は addons/ami/blender/ami_dat.py）:
    列 0: 線路・道路が南北（dat の [ns]）で開いた絵、列 1: 同じ向きで閉じた絵、列 2・3: 東西（[ew]）の開いた絵・閉じた絵
    行 0: 夏の奥の絵、行 1: 夏の手前の絵、行 2・3: 雪の奥・手前（dat の [1]）
"""
import math
import os

import numpy as np
from mathutils import Vector
from sheet_rows import CROSSING_COLS, CROSSING_SNOW_ROW  # 踏切の列と雪の行。dat を書く側も同じ定義を読む

from . import core as _core
from . import sheetlib as _s
from .canal import CANAL_BANK, CANAL_SNOW_ROWS
from .cells import GROUND_CY, ROAD_CY, cut_alpha, make_sheet, save_rgba
from .core import TILE, _SNOW, box, clear_models, clip_to_tile, datum_move, make_material, mesh_object, set_anchor
from .crossing import GATE_ALPHA, ROAD_STAMP_SUFFIX, _layer, _over, _road_cell
from .deck_track import DECK_LOOK, SLEEPER, deck_top, deck_track

# ---------------------------------------------------------------- 寸法（タイル 1 辺 = 10）
CANAL_CROSSING_HINGE = TILE / 2 - CANAL_BANK  # 桁の軸の、タイルの中心からの距離（水面の縁）
RAISE_DEG = 78                 # 閉じた絵で桁を起こす角度（水平から）
ROAD_DECK_HALF = TILE / 2 - 0.15  # 道路の床の半幅（運河の笠石の外の縁まで）
RAIL_DECK_HALF = 1.6           # 線路の床の半幅
CANAL_CROSSING_RAIL_DECK_HALF = RAIL_DECK_HALF  # sheetlib の再輸出は canal_crossing で始まる名前だけなので、呼ぶ側（render.py）向けの別名
CANAL_CROSSING_SLEEPER_LEN = SLEEPER[0]  # 同じく、線路の床のまくらぎの長さ
DECK_T = 0.08                  # 床の板の厚み
# 床の縁の下の桁の深さ（床の板の下から）。桁の下端を運河の水面（CANAL_WATER_Z = −0.45）より上に置く（水面に食い込んで見えないように。
# 2026-11-22、#117 のユーザーの確認）。道路は下端が −0.28。線路は基準面（datums["rail"]）で画面の下へ動くので、さらに浅くする
GIRDER_D = {"road": 0.20, "rail": 0.10}
GIRDER_W = 0.18                # 桁の幅
RAILING_H = 0.8                # 欄干の高さ（床から）
RAILING_W = 0.06               # 欄干の柱・手すりの太さ
RAILING_POST = 1.1             # 欄干の柱の間隔
RAILING_ALPHA = 64             # 起こした桁の欄干で残す画素の不透明度（_solid_railing）
JOINT_W = 0.08                 # 桁の継ぎ目（軸と、2 枚が出会う中心）の線の幅
_M_DECK = ("canal_crossing_deck", (0.30, 0.31, 0.32), 0.7)       # 床の板（鋼。灰色）
_M_DECK_SNOW = _SNOW
_M_GIRDER = ("canal_crossing_girder", (0.20, 0.33, 0.45), 0.6)   # 桁（青灰の塗装の鋼。道路の橋の桁の青に寄せた）
_M_RAILING = ("canal_crossing_railing", (0.85, 0.86, 0.86), 0.5)  # 欄干（白）
_M_JOINT = ("canal_crossing_joint", (0.04, 0.04, 0.04), 0.8)     # 継ぎ目
_M_ASPHALT = ("canal_crossing_asphalt", (0.035, 0.036, 0.04), 0.9)  # 起こした桁の路面（道路）
# canal_crossing_sheet の口（既定は使わない。AMI は #1067 の精細化のラウンド 1 の組を render.py から渡す）:
# under_grid: 起こした奥の桁の裏の横桁と縦桁（間隔・幅・深さ〔縁の桁の深さに対する割合〕・色）。縦桁は桁の両端から UNDER_GRID_INSET 内へ止める
# （起こした桁の先で、裏の物が桁の外形の外へのぞかないように）。手前の側の桁は裏が見えないので足さない
UNDER_GRID = dict(step=1.1, width=0.10, depth=0.6, rgb=(0.13, 0.135, 0.14))
UNDER_GRID_INSET = 0.2
# face_lines: 起こした道路の桁の表の白線（写した道路の白線 248,249,251 に近くなる色。2026-12-21 に src/ で測った）
FACE_LINE_RGB = (0.86, 0.87, 0.885)
# 線路の床の材質（色は deck_track の DECK_LOOK。転車台と共通）
_M_SLEEPER = ("canal_crossing_sleeper", *DECK_LOOK["sleeper"])
_M_SLEEPER_SNOW = ("canal_crossing_sleeper_snow", *DECK_LOOK["sleeper_snow"])
_M_RAIL = ("canal_crossing_rail", *DECK_LOOK["rail_head"])
_M_RAIL_SIDE = ("canal_crossing_rail_side", *DECK_LOOK["rail_side"])

# 線路・道路の向き → (運河のセル（直線）、手前の岸の向き（線路・道路の経路の座標 s の符号）)
# 南北の線路・道路は東西の運河を渡り、手前は南の岸（s < 0）。東西の線路・道路は南北の運河を渡り、手前は東の岸（s > 0）
CANAL_CROSSING_DIRS = {"ns": ((0, 3), -1), "ew": ((0, 2), 1)}


def _to_xyz(way_dir, u, s, z):
    """経路の座標（u: 横、s: 経路に沿う向き、z: 高さ）→ タイルの座標。南北の経路は s = y、東西の経路は s = x"""
    return Vector((u, s, z)) if way_dir == "ns" else Vector((s, -u, z))


class _Part:
    """経路の座標で作る直方体の集まり（跳ね上げる桁は、作った後に軸のまわりに回す）"""

    def __init__(self):
        self.items = []  # (頂点の list（経路の座標）, 面, 材質, 名前)

    def box(self, u0, u1, s0, s1, z0, z1, mat, name):
        v, f = box((u0 + u1) / 2, (s0 + s1) / 2, (z0 + z1) / 2, abs(u1 - u0), abs(s1 - s0), abs(z1 - z0))
        self.items.append(([Vector(p) for p in v], f, mat, name))

    def box_at(self, c, mat, name):
        """中心と寸法 (u, s, z, 横, 沿う向き, 高さ) の直方体（deck_track の部品）"""
        v, f = box(*c)
        self.items.append(([Vector(p) for p in v], f, mat, name))

    def raised(self, hinge, z_h, deg):
        """軸（s = hinge、高さ z_h）のまわりに、タイルの中心の側を deg 起こした写し"""
        c = -1 if hinge > 0 else 1  # 軸からタイルの中心への向き
        t = math.radians(deg)
        out = _Part()
        for verts, f, mat, name in self.items:
            nv = []
            for p in verts:
                d, z = (p.y - hinge) * c, p.z - z_h
                d2, z2 = d * math.cos(t) - z * math.sin(t), d * math.sin(t) + z * math.cos(t)
                nv.append(Vector((p.x, hinge + c * d2, z_h + z2)))
            out.items.append((nv, f, mat, name))
        return out

    def build(self, way_dir, move=None, clip=True):
        obs = []
        for verts, f, mat, name in self.items:
            vs = [_to_xyz(way_dir, p.x, p.y, p.z) + (move if move is not None else Vector()) for p in verts]
            ob = mesh_object(name, vs, f, mat)
            if clip:
                clip_to_tile(ob, pad=0)
            obs.append(ob)
        return obs


def _railings(part, half, s0, s1, z, mat, sides=(-1, 1)):
    """床の縁（横 ±half）の欄干: 柱と手すり"""
    n = max(1, round(abs(s1 - s0) / RAILING_POST))
    for side in sides:
        u = side * (half - RAILING_W)
        part.box(u - RAILING_W / 2, u + RAILING_W / 2, s0, s1, z + RAILING_H - RAILING_W, z + RAILING_H, mat, "canal_crossing_railing_top")
        part.box(u - RAILING_W / 2, u + RAILING_W / 2, s0, s1, z + RAILING_H * 0.5 - RAILING_W / 2, z + RAILING_H * 0.5 + RAILING_W / 2,
                 mat, "canal_crossing_railing_mid")
        for i in range(n + 1):
            s = s0 + (s1 - s0) * i / n
            s = min(max(s, min(s0, s1) + RAILING_W / 2), max(s0, s1) - RAILING_W / 2)
            part.box(u - RAILING_W / 2, u + RAILING_W / 2, s - RAILING_W / 2, s + RAILING_W / 2, z, z + RAILING_H, mat,
                     "canal_crossing_railing_post")


def _leaf(kind, hinge, snow, rail, top, under_grid=False, marks=None, m_railing=_M_RAILING, m_girder=_M_GIRDER,
          rail_half=RAIL_DECK_HALF, sleeper_len=None):
    """1 枚の桁（軸 s = hinge からタイルの中心 s = 0 まで）を、下ろした形で。経路の座標の _Part を返す。
    下ろした形の床の上面は top（道路は地面の高さ 0、線路はまくらぎの下面）。
    under_grid が真なら裏に横桁と縦桁（UNDER_GRID）を足す。marks（_road_marks の帯の一覧）を渡すと、道路の路面の板の上に白線を足す。
    裏の格子と白線は、下ろした絵では床の板と縁の桁・写した道路のセルに隠れ、起こした絵でだけ見える"""
    s0, s1 = sorted((hinge, 0.0))
    p = _Part()
    half = ROAD_DECK_HALF if kind == "road" else rail_half
    deck = make_material(_M_DECK_SNOW if snow and kind == "rail" else _M_DECK, "canal_crossing_deck")
    girder = make_material(m_girder, "canal_crossing_girder")
    p.box(-half, half, s0, s1, top - DECK_T, top, deck, "canal_crossing_deck")
    for side in (-1, 1):
        u = side * (half - GIRDER_W / 2)
        p.box(u - GIRDER_W / 2, u + GIRDER_W / 2, s0, s1, top - DECK_T - GIRDER_D[kind], top - DECK_T, girder, "canal_crossing_girder")
    _railings(p, half, s0, s1, top, make_material(m_railing, "canal_crossing_railing"))
    if kind == "road":
        # 起こした桁で見える路面（下ろした絵では、写した道路のセルが上に乗る）
        p.box(-half + RAILING_W * 2, half - RAILING_W * 2, s0, s1, top - 0.005, top + 0.002,
              make_material(_M_ASPHALT, "canal_crossing_asphalt"), "canal_crossing_road")
    else:
        _rails(p, s0, s1, snow, rail, top, sleeper_len)
    if under_grid:
        # 裏の横桁と縦桁（床の板の下面から、縁の桁より浅く）
        zb, ug = top - DECK_T, half - GIRDER_W
        g = UNDER_GRID
        m = make_material(("canal_crossing_under_beam", g["rgb"], 0.7), "canal_crossing_girder")
        d, w = GIRDER_D[kind] * g["depth"], g["width"]
        k = max(1, round(abs(s1 - s0) / g["step"]))
        for i in range(k):
            s = s0 + (s1 - s0) * (i + 0.5) / k
            p.box(-ug, ug, s - w / 2, s + w / 2, zb - d, zb, m, "canal_crossing_under_beam")
        for u in ((-half / 3, half / 3) if kind == "road" else (0.0,)):
            p.box(u - w / 2, u + w / 2, s0 + UNDER_GRID_INSET, s1 - UNDER_GRID_INSET, zb - d * 0.8, zb, m, "canal_crossing_under_stringer")
    if kind == "road" and marks:
        # 白線（起こした桁の路面の板の横の範囲の中だけ。幅 0.6 を超える帯〔雪の路肩〕は線でないので外す）
        u_in = half - RAILING_W * 2
        m = make_material(("canal_crossing_face_line", FACE_LINE_RGB, 0.6), "canal_crossing_road")
        for u0, u1, spans in marks:
            if u1 - u0 > 0.6:
                continue
            u0, u1 = max(u0, -u_in), min(u1, u_in)
            for a, b in spans:
                a, b = max(a, s0), min(b, s1)
                if b - a > 0.02 and u1 > u0:
                    p.box(u0, u1, a, b, top + 0.002, top + 0.006, m, "canal_crossing_face_line")
    return p


def _road_marks(road_png, snow, snow_rows):
    """写した道路のシートの南北の直線のセル (0, 2)（雪は snow_rows 下）の白い所を、経路の座標（u, s）の帯の一覧
    [(u0, u1, [(s0, s1), …]), …] にする。セルの画素は、今のカメラ（道路と同じ基準位置 ROAD_CY）で地面（z = 0）の点を写した位置から読む。
    道路の白線を変えたら、水路の踏切も描き直す（白線の位置をここで読むため）"""
    import bpy
    from bpy_extras.object_utils import world_to_camera_view

    from .cells import load_rgba8
    from .core import CELL
    r = snow_rows if snow else 0
    cell = load_rgba8(road_png)[r * CELL:(r + 1) * CELL, 2 * CELL:3 * CELL].astype(np.float32)
    scene = bpy.context.scene
    cam = scene.camera
    bpy.context.view_layer.update()   # 作った直後のカメラは位置の行列がまだ古い（夏の 1 回目で全幅が白と読めた）

    def white(u, s):
        v = world_to_camera_view(scene, cam, _to_xyz("ns", u, s, 0.0))
        x, y = int(v.x * CELL), int((1 - v.y) * CELL)
        if not (0 <= x < CELL and 0 <= y < CELL):
            return False
        p = cell[y, x]
        return p[3] > 0 and p[:3].mean() > (170 if snow else 150) and (p[:3].max() - p[:3].min()) < 40

    us = [round(-ROAD_DECK_HALF + 0.01 + 0.02 * i, 4) for i in range(int(2 * ROAD_DECK_HALF / 0.02))]
    ss = [round(-4.9 + 0.1 * j, 4) for j in range(99)]
    frac = [sum(white(u, s) for s in ss) / len(ss) for u in us]
    runs, start, prev = [], None, None
    for u, f in zip(us + [None], frac + [0.0]):
        if f > 0.2 and start is None:
            start = u
        elif f <= 0.2 and start is not None:
            runs.append((start - 0.01, prev + 0.01))
            start = None
        prev = u
    out = []
    for u0, u1 in runs:
        on = [white((u0 + u1) / 2, s) for s in ss]
        spans, st, ps = [], None, None
        for s, w in zip(ss + [None], on + [False]):
            if w and st is None:
                st = s
            elif not w and st is not None:
                spans.append((st - 0.05, ps + 0.05))
                st = None
            ps = s
        out.append((u0, u1, spans))
    return out


def _rails(p, s0, s1, snow, rail, top, sleeper_len=None):
    """まくらぎとレール（deck_track の部品。転車台と共通）。
    レールは、線路の way のレールと同じ横の範囲 rail[0]〜rail[1] と上面の高さ rail[2]"""
    sl = make_material(_M_SLEEPER_SNOW if snow else _M_SLEEPER, "canal_crossing_sleeper")
    head, side = make_material(_M_RAIL, "rail_head"), make_material(_M_RAIL_SIDE, "canal_crossing_rail_side")
    sleepers, rails = deck_track(s0, s1, top, rail, sleeper_len)
    for c in sleepers:
        p.box_at(c, sl, "canal_crossing_sleeper")
    for web, rail_head in rails:
        p.box_at(web, side, "canal_crossing_rail_web")
        p.box_at(rail_head, head, "rail_head")


def _bank(kind, snow, rail, top, sign, rail_half=RAIL_DECK_HALF, sleeper_len=None):
    """岸の固定の部分（軸 s = sign·HINGE からタイルの辺の外まで）。線路は床の板・まくらぎ・レール、道路は無し（道路の way の絵が見える）"""
    p = _Part()
    if kind != "rail":
        return p
    s0, s1 = sorted((sign * CANAL_CROSSING_HINGE, sign * (TILE / 2 + 0.6)))
    deck = make_material(_M_DECK_SNOW if snow else _M_DECK, "canal_crossing_deck")
    p.box(-rail_half, rail_half, s0, s1, top - DECK_T, top, deck, "canal_crossing_deck")
    _rails(p, s0, s1, snow, rail, top, sleeper_len)
    return p


def _joints(kind, top, rail_half=RAIL_DECK_HALF):
    """下ろした桁の継ぎ目（2 本の軸と中心）の線"""
    p = _Part()
    half = ROAD_DECK_HALF if kind == "road" else rail_half
    mat = make_material(_M_JOINT, "canal_crossing_joint")
    z = top + (0.004 if kind == "road" else 0.0)
    for s in (-CANAL_CROSSING_HINGE, 0.0, CANAL_CROSSING_HINGE):
        p.box(-half + RAILING_W * 2, half - RAILING_W * 2, s - JOINT_W / 2, s + JOINT_W / 2, z - 0.01, z + 0.006, mat,
              "canal_crossing_joint")
    return p


def _mask(obs, all_obs, tag):
    """obs を描いた画素（不透明度 1 以上）の真偽の配列"""
    return _layer(tag, obs, all_obs)[..., 3] > 0


# 奥の辺の上で埋める段の数（pak128 の画素。使う所で SCALE を掛ける）。景観の運河の笠石は 1px、歩道の縁石は 3px、踏切の絵より高い（#1240・#1258）
FAR_EDGE_ROWS = 3


def _fill_far_edge(img, way_dir, road=None):
    """奥の絵の奥の縁（道路が入ってくる側の菱形の辺。南北は右上、東西は左上）の上 FAR_EDGE_ROWS px が透けている画素を、道路の向きに
    手前の画素（k 段上なら 2k px 手前）で埋める（#1240・#1258）。踏切の奥の絵の下には、このタイル自身の water の way の絵（景観の運河か
    歩道）が描かれる。その奥の縁は踏切の絵より高く、透けた所に線が出た（運河の笠石は白い点線、歩道の縁石は灰色の 2px の線）。
    道路の向き（画面の傾き 2:1）に沿って写すので、白線や路側は続く。2 段目より上は road（道路の直線のセル）から写す。踏切の絵から
    写すと、欄干の端や床の継ぎ目の画素まで上へ写り、隣の升の道路の上に点が出た（road を渡さなければ img から写す）"""
    n = img.shape[0]
    out = img.copy()
    for x in range(n // 4, 3 * n // 4):
        if (x < n // 2) == (way_dir == "ns"):
            continue  # 南北は右の半分、東西は左の半分だけ
        mx = x if way_dir == "ns" else n - 1 - x
        y = (mx + n // 4) // 2
        if img[y + 1, x, 3] == 0:
            continue
        for k in range(FAR_EDGE_ROWS * _s.SCALE):
            sx = x - 2 * (k + 1) if way_dir == "ns" else x + 2 * (k + 1)
            src = img if k < _s.SCALE or road is None else road
            if img[y - k, x, 3] == 0 and src[y + 1, sx, 3] > 0:
                out[y - k, x, :3] = src[y + 1, sx, :3]
                out[y - k, x, 3] = img[y + 1, x, 3]
    return out


def _solid_railing(layer, body):
    """起こした桁の層の、桁の本体（body の層）の外にある欄干の画素を、RAILING_ALPHA 以上なら不透明にする（#1398・#1403）。欄干は 1px より細く、
    ほかと同じしきい値（GATE_ALPHA）で切ると手すりが点線に切れる。色は変えない"""
    layer[..., 3] = np.where((body[..., 3] == 0) & (layer[..., 3] >= RAILING_ALPHA), 255, layer[..., 3])
    return layer


def _paint_deck_edge(back, road, kind):
    """下ろした桁の絵で、写した道路のセルの外に残った画素（手前は床の下の桁の側面、奥は下地に写した運河の水面）を、同じ列でいちばん近い
    道路の画素の色で塗る（#1297）。歩道の上や雪では、床の縁の暗い青灰の線に見えた。欄干と継ぎ目を重ねる前に呼ぶ。塗るのは色だけで、
    不透明度は変えない（外形も、升の外へ出る画素の数も同じ）"""
    if kind != "road":
        return back
    out = back.copy()
    solid = road[..., 3] > 0
    for x in np.nonzero(solid.any(axis=0))[0]:
        rows = np.nonzero(solid[:, x])[0]
        ys = np.nonzero((back[:, x, 3] > 0) & ~solid[:, x])[0]
        near = rows[np.abs(ys[:, None] - rows[None, :]).argmin(axis=1)]
        out[ys, x, :3] = road[near, x, :3]
    return out


def canal_crossing_sheet(sheet, canal_sheet, kind, datums=None, rail=None, road_sheet=None, snow_rows=CANAL_SNOW_ROWS, cut_edges=False,
                         under_grid=False, face_lines=False, railing_rgb=None, girder_rgb=None, deck_half=None, sleeper_len=None):
    """水路の踏切のシート。kind は "road"（road_sheet の道路の直線のセルを床の路面に写す）か "rail"（共通の線路の床）。
    canal_sheet は運河の way のシートのファイル名（src/ の中。先に描いておく）で、その直線のセルを奥の絵の下地に写す。
    datums・rail は線路の way の基準面とレール (内側, 外側, 上面)（kind が rail のとき。crossing.py と同じ渡し方）。
    cut_edges が真なら、縁の半透明を切り（AMI の絵。#1056）、道路は奥の辺の上を埋め（_fill_far_edge）、下ろした桁の縁の
    線を床の色にする（_paint_deck_edge）。pak256 の道路の跳ね橋も
    cut_edges を渡すので、pak256 が AMI_COMMIT を上げると埋めた絵になる。pak256 の線路の跳ね橋も cut_edges と road_sheet を渡すが、
    その road は岸だけを残した線路のセルなので、縁の線は塗らない（塗ると床が縦じまになる）。
    次の 4 つも既定は今までの絵のまま（AMI は #1067 の精細化のラウンド 1 の組を渡す）:
    under_grid が真なら、起こした奥の桁の裏に横桁と縦桁（UNDER_GRID）。face_lines が真なら（道路だけ。road_sheet が要る）、起こした
    道路の桁の表に、写した道路の白線を形で描く（白線の位置は写した道路の南北の直線のセルから読む）。railing_rgb・girder_rgb は欄干・
    床の縁の桁の色（None は _M_RAILING の白・_M_GIRDER の青灰）。どれも形（不透明な画素の外形）を変えない。
    deck_half・sleeper_len は線路の床の半幅とまくらぎの長さ（None は在来線の値。狭軌の跳ね橋 #1952 が渡す）"""
    if kind not in ("road", "rail"):
        raise SystemExit(f"[canal_crossing] kind は road か rail: {kind}")
    if kind == "rail" and (datums is None or rail is None or len(rail) != 3):
        raise SystemExit("[canal_crossing] 線路の床には datums と rail（内側, 外側, 上面）が要る")
    if face_lines and (kind != "road" or not road_sheet):
        raise SystemExit("[canal_crossing] face_lines は道路（road_sheet を渡したとき）だけ")
    m_railing = _M_RAILING if railing_rgb is None else ("canal_crossing_railing_" + "_".join(f"{c:.3f}" for c in railing_rgb),
                                                        tuple(railing_rgb), _M_RAILING[2])
    m_girder = _M_GIRDER if girder_rgb is None else ("canal_crossing_girder_" + "_".join(f"{c:.3f}" for c in girder_rgb),
                                                     tuple(girder_rgb), _M_GIRDER[2])
    rail_half = RAIL_DECK_HALF if deck_half is None else deck_half
    marks = {}  # 雪か → 写した道路の白線の帯（_road_marks。最初に使うときに読む）
    canal_png = os.path.join(_core.SRC, canal_sheet)
    road_png = os.path.join(_core.SRC, road_sheet) if road_sheet else None
    for p in (canal_png, road_png):
        if p is not None and not os.path.exists(p):
            raise SystemExit(f"[canal_crossing] 写すシートが無い（先に描く）: {p}")
    # 道路は道路・運河と同じ位置（ROAD_CY）、線路はレールを隣の線路のタイルとつなぐので線路と同じ位置（GROUND_CY）。どちらも dat は -64,-32
    set_anchor(ROAD_CY if kind == "road" else GROUND_CY)
    move = datum_move(datums["rail"]) if kind == "rail" else None
    top = 0.0 if kind == "road" else deck_top(rail)
    cells, stamp = {}, []
    for snow in (False, True):
        for way_dir, (canal_cell, near) in CANAL_CROSSING_DIRS.items():
            if _core.ONLY and way_dir not in _core.ONLY:
                continue
            r, c = canal_cell
            base = _road_cell(canal_png, r + (snow_rows if snow else 0), c, stamp)
            road = None
            if road_png:
                rr, rc = {"ns": (0, 2), "ew": (0, 3)}[way_dir]
                road = _road_cell(road_png, rr + (snow_rows if snow else 0), rc, stamp)
            for closed in (False, True):
                clear_models()
                tag = f"{sheet}_{'snow_' if snow else ''}{way_dir}_{'closed' if closed else 'open'}"
                if face_lines and snow not in marks:
                    marks[snow] = _road_marks(road_png, snow, snow_rows)
                # 裏の格子は奥の側の桁（-near）だけ（閉じた絵で裏が見えるのは奥の桁だけ。手前の桁に足すと、起こした根元で外形の外へ出た）
                leaves = {sgn: _leaf(kind, sgn * CANAL_CROSSING_HINGE, snow, rail, top, under_grid=under_grid and sgn == -near,
                                     marks=marks.get(snow), m_railing=m_railing, m_girder=m_girder,
                                     rail_half=rail_half, sleeper_len=sleeper_len) for sgn in (-1, 1)}
                if closed:
                    leaves = {sgn: lf.raised(sgn * CANAL_CROSSING_HINGE, top - DECK_T - GIRDER_D[kind], RAISE_DEG)
                              for sgn, lf in leaves.items()}
                # 起こした桁はタイルで切らない（#1398・#1403）。レール・床・欄干は軸より上にあるので外へ倒れ、線路は基準面の下げ（move）も足されて
                # タイルの辺の外へ出る。切ると根元が無くなり、線路は桁が水面の上に浮き、道路は欄干が途中で切れる。外へ出た根元は隣のタイルの端に重なる
                far = leaves[-near].build(way_dir, move, clip=not closed)
                near_obs = leaves[near].build(way_dir, move, clip=not closed)
                banks = [ob for sgn in (-1, 1) for ob in _bank(kind, snow, rail, top, sgn, rail_half, sleeper_len).build(way_dir, move)]
                joints = _joints(kind, top, rail_half).build(way_dir, move) if not closed else []
                bank_area = []
                if road is not None and closed:
                    # 道路の路面を写す範囲: 岸（軸の外）だけ。運河の絵で隠した道路の way の絵を写し直す
                    pb = _Part()
                    for sgn in (-1, 1):
                        s0, s1 = sorted((sgn * CANAL_CROSSING_HINGE, sgn * (TILE / 2 + 1)))
                        pb.box(-TILE, TILE, s0, s1, -0.02, 0.0, make_material(_M_JOINT, "canal_crossing_joint"), "road_bank")
                    bank_area = pb.build(way_dir)
                all_obs = far + near_obs + banks + joints + bank_area
                railing = lambda obs: [ob for ob in obs if "railing" in ob.name]
                body = lambda obs: [ob for ob in obs if "railing" not in ob.name]
                back = base
                if closed:
                    if road is not None:
                        rd = road.copy()
                        rd[..., 3] = np.where(_mask(bank_area, all_obs, tag + "_bankmask"), rd[..., 3], 0)
                        back = _over(back, rd)
                    back = _over(back, _layer(tag + "_bank", banks, all_obs))
                    far_img, front = _layer(tag + "_far", far, all_obs), _layer(tag + "_front", near_obs, all_obs)
                    if cut_edges:
                        far_img = _solid_railing(far_img, _layer(tag + "_far_body", body(far), all_obs))
                        front = _solid_railing(front, _layer(tag + "_front_body", body(near_obs), all_obs))
                    back = _over(back, far_img)
                else:
                    # 下ろした桁: 床の板・桁・まくらぎ・レール → （道路は）写した路面 → 継ぎ目 → 欄干
                    back = _over(back, _layer(tag + "_deck", body(far + near_obs) + banks, all_obs))
                    if road is not None:
                        back = _over(back, road)
                        if cut_edges:
                            back = _paint_deck_edge(back, road, kind)
                    back = _over(back, _layer(tag + "_joint", joints, all_obs))
                    back = _over(back, _layer(tag + "_railing", railing(far + near_obs), all_obs))
                    front = np.zeros_like(base)
                col = CROSSING_COLS[(way_dir, closed)]
                row = CROSSING_SNOW_ROW if snow else 0
                # 縁の半透明を残すと、シートの透過色（#E7FFFF）と混ざって、ゲームで水色の点の列になる（タイルの辺で切った床の板・欄干の端。
                # #1056 の見本で見つけた）。踏切の遮断機と同じしきい値で、残す画素を不透明に、ほかを透明にする
                if cut_edges:
                    cut_alpha(back, GATE_ALPHA)
                    cut_alpha(front, GATE_ALPHA)
                    if road is not None:
                        back = _fill_far_edge(back, way_dir, road)
                for dr, img, part in ((0, back, "back"), (1, front, "front")):
                    path = os.path.join(_s.WORK, f"{tag}_{part}_full.png")
                    save_rgba(path, img)
                    cells[(row + dr, col)] = path
    make_sheet(cells, 2 * CROSSING_SNOW_ROW, 4, os.path.join(_s.SRC, sheet + ".png"))
    with open(os.path.join(_s.SRC, sheet + ROAD_STAMP_SUFFIX), "w", encoding="utf8", newline="\n") as f:
        f.write("".join(line + "\n" for line in stamp))

