"""車庫（building の depot）のシート（AMI。#112）。操車場など、ほかの 1 タイルの建物も building_sheet で描く（ADR 0008）。

本体は車庫を、道が 1 方向だけに出る平らな行き止まりのタイルに建てる。layout は道の出る向きで、0 = 南・1 = 東・2 = 北・3 = 西
（simtool.cc の tool_build_depot_t::tool_depot_aux）。building の絵のキーは [layout][y][x][高さ][動き][季節]
（descriptor/writer/building_writer.cc）。手前の絵（frontimage）は乗り物の後に描かれ、高さは 1 段だけ。
入口が手前の向き（layout 0・1）の奥の絵には、壁の内側の地面（コンクリート。船の車庫は水面）を、影を付けない平らな色で足す（#500）。
足さないと、戸口の奥に下の地面（草）が見える。下の way の行き止まりの絵が塗っている画素は抜くので、way は戸口の奥まで見える。
抜く形は、車庫の種類ごとに決めた way のシートから取る（AMI は pak128 のシートで、256 は 2 倍に拡大。_depot_way_pixels）。way のシートを描き直したら、車庫も描き直す。
入口が奥の向き（layout 2・3）の床は手前の絵に隠れて見えないので、描かない。

形は入口を南（Blender の -y）に置いて作り、layout ごとに Z 軸のまわりに 90 度ずつ回す（南 → 東 → 北 → 西）。
回した後に画面の手前に来る 2 面（南・東）の壁と屋根を手前の絵、奥の 2 面（北・西）の壁を奥の絵にする。
入口が手前（layout 0・1）なら、乗り物は手前の壁の開口から見え、屋根と壁に隠れる。入口が奥（layout 2・3）なら、手前は閉じた壁になる。

シートの並び（make_sheet。セルの位置は tools/blender/sheet_rows.py の定義で、dat を書く側も同じ物を読む）:
    列 0〜3: layout 0〜3
    行 0: 夏の奥の絵、行 1: 夏の手前の絵、行 2・3: 雪の奥・手前（dat の季節 [1]）
    列 4: 行 0 がアイコン、行 1 がカーソル（AMI の blender/icons.py が、描いた絵から作って書く。ここでは空けておく）
絵の位置: タイルの中心をセルの (CELL / 2, GROUND_CY + BUILDING_DROP) に置き、dat のオフセットは BUILDING_OFFSET（pak128 は -64,-96。256 は倍）。
pak128 のタイルの中心は (64, 95)（線路・踏切の絵と同じ。cells の GROUND_CY = 127 にオフセット -32）なので、上へ 191px の余白がある（256 は倍）。
BUILDING_OFFSET は tools/blender/sheet_rows.py の定義で、dat を書く側（addons/ami/blender/ami_dat.py の DEPOT_OFFSET）も同じ物を読む。ここでは、道路の車庫の下の縁の隙間を塞ぐ座標と、床から抜く way の絵を車庫のセルの座標に置くのに使う。
"""
import math
import os

import numpy as np
from mathutils import Vector

from sheet_dims import dim
# dat の offset（画素）・雪の絵の行のずらし・layout の数とアイコン・カーソルのセル。dat を書く側も同じ定義を読む（#302）
from sheet_rows import BUILDING_OFFSET, DEPOT_CURSOR_CELL, DEPOT_ICON_CELL, DEPOT_LAYOUTS, DEPOT_SNOW_ROW

from .cells import GROUND_CY, cut_alpha, load_rgba8, make_sheet, render_cell, save_rgba
from .core import CELL, H, SCALE, TILE, TRANSPARENT, clear_models, material, merge, mesh_object, set_anchor

BUILDING_DROP = 64 * SCALE          # 建物の絵のタイルの中心を、線路の絵（GROUND_CY）より何 px 下に置くか（上に余白を作る。画素の値なので pak の大きさに比例。#261 の D）
DEPOT_FRONT_SIDES = ("s", "e")            # 画面の手前に来る面（南・東）。この向きの壁は手前の絵にする
_DEPOT_SIDES = ("s", "e", "n", "w")
ALPHA_KEEP = 250                    # この不透明度より薄い輪郭の画素は捨てる（render_layers の _layer と同じ。縁に暗い点が出るため）

# ---- 寸法（タイル 1 辺 = 10。高さ 1 段は H ≈ 2.04 で、画面の 16px）
# 箱積み駅舎の箱 1 段（1 タイル × 高さ 2 段 = 32px。#140）に収める（2026-11-21、ユーザーの決定）:
# 外へ出る部品も含めてタイルの中、笠木の上面は 2 段（BOX_H）ちょうど
BOX_H = 2 * H              # 箱の高さ（32px）
WALL_T = dim("depot.wall_t", 0.3)  # 壁の厚み
OUTSET = dim("depot.outset", 0.1)  # 壁の外の面をタイルの端から内へ下げる量（帯・柱形・枠を、この中で外へ出す）
ROOF_T = 0.2               # 屋根の床版の厚み
PARAPET_H = 0.18           # 屋上の立ち上がり（屋根の面から笠木の上面まで）
COPING_T = 0.12            # 笠木の高さ（壁の上端の明るい縁）
BAND_H = 0.35              # 笠木の下の帯（プレーヤーカラー）の高さ
BAND_OUT = 0.03            # 帯を壁の面から出す量
FRAME_W = 0.2              # 入口の枠の幅
FRAME_OUT = 0.06           # 枠を壁の面から出す量
SHUTTER_H = 0.22           # 入口の上の、巻き上げたシャッターの帯の高さ（壁の面に張る）
SHUTTER_OUT = 0.02
WINDOW_H = 0.45            # 側壁の窓の高さ
WINDOW_GAP = 0.3           # 窓の上端から帯の下端まで
WINDOW_W = 1.0             # 窓 1 つの幅
WINDOW_STEP = 1.8          # 窓の間隔
WINDOW_OUT = 0.02          # 窓を壁の面から出す量
PILASTER_W = 0.3           # 壁の柱形（縦の帯）の幅
PILASTER_OUT = 0.06        # 柱形を壁の面から出す量
PLINTH_H = 0.35            # 足元の腰壁（タイルの端まで出す）の高さ
PLINTH_DROP = 0.13         # 腰壁を地面より下へ延ばす量（約 1px。2px にすると箱の六角形の外へ出る）。下の way の絵（道路は地面より 1px 下に描く。cells の ROAD_CY）が、
#                            建物の手前の下の縁から見えないようにする（行き止まりの道路の絵はタイル全体を塗る。#112 で見つけた）
DOOR_PX = 26               # 入口の高さ（px）。pak128 の車両の車体はいちばん高いもので 25px（#112 の記録）

_M_DEPOT_WALL = ("depot_wall", (0.74, 0.74, 0.72), 0.8)       # 外壁（明るい灰のパネル）
_M_DEPOT_PILASTER = ("depot_pilaster", (0.62, 0.62, 0.60), 0.8)
_M_DEPOT_COPING = ("depot_coping", (0.82, 0.82, 0.80), 0.7)   # 笠木
_M_DEPOT_INNER = ("depot_inner", (0.30, 0.30, 0.30), 0.9)      # 建物の中の面（入口から見える。屋根の影で暗い）
_M_DEPOT_ROOF = ("depot_roof", (0.40, 0.42, 0.44), 0.7)        # 屋上（防水の面）
_M_DEPOT_ROOF_SNOW = ("depot_roof_snow", (0.90, 0.93, 0.97), 0.9)
_M_DEPOT_FRAME = ("depot_frame", (0.50, 0.50, 0.48), 0.6)      # 入口の枠
_M_DEPOT_SHUTTER = ("depot_shutter", (0.42, 0.44, 0.46), 0.5)  # 巻き上げたシャッター
_M_DEPOT_BAND = ("depot_band", (0.35, 0.35, 0.35), 0.6)        # 帯（プレーヤーカラー。灰色の明暗が色の段になる）
_M_DEPOT_WINDOW = ("depot_window", (0.30, 0.36, 0.42), 0.2)    # 窓（夜に光る暗い窓）
_M_DEPOT_PLINTH = ("depot_plinth", (0.55, 0.55, 0.53), 0.9)    # 足元の腰壁
_M_DEPOT_FLOOR = ("depot_floor", (0.22, 0.22, 0.22), 0.9)      # 建物の中の床の範囲を取る板（色は _depot_paint_floor が塗り替える。#500）
DEPOT_FLOOR_RGB = (146, 146, 140)                              # 床の色（腰壁に近い明るい灰。影を付けない）
DEPOT_FLOOR_NOISE = (-6, -3, 0, 0, 3, 6)                       # 地面の肌（画素ごとの明るさの揺れ）


class DepotShape:
    """車庫の寸法。建物はタイル全体（外の面はタイルの端から OUTSET 内）で、高さは BOX_H。入口は -y の面。
    door_w は入口の幅、door_h は入口の高さ。windows は側壁に窓を並べるか。water なら中は床でなく水面（色は下の水路の絵から取る）"""

    def __init__(self, door_w, door_h, windows=True, water=False):
        self.water = water
        self.half_x = self.half_y = TILE / 2 - OUTSET
        self.wall_h = BOX_H
        self.door_w = door_w
        self.door_h = door_h
        self.windows = windows


def _depot_mat(spec, special=None):
    """材質の組 (名前, 色, 粗さ) か、(名前, 材質を返す関数)（まだらなど。精細化のラウンドの look の差し替え）"""
    if len(spec) == 2 and callable(spec[1]):
        return spec[1]()
    name, rgb, rough = spec
    return material(name, rgb, rough=rough, special=special)


def _look_mat(look, role, default):
    """look の "mat"（役 → 材質の組）で差し替えた材質の組。look が無ければ default"""
    return (look or {}).get("mat", {}).get(role, default)


def _depot_box(x0, x1, y0, y1, z0, z1):
    """軸に平行な箱（範囲で渡す）"""
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    return [Vector(p) for p in v], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def _depot_wall_parts(s, side, entry, look=None):
    """1 面の壁の部品（{(材質, 特殊色): [形]}）。side は入口を南に置いたときの面。entry なら入口を開ける。
    壁は南北の面が東西の端まで通り、東西の面はその間に入る（角で重ならない）。
    look は描き方の差し替え（精細化のラウンドの口。無ければ今の絵。キーは depot_sheet の説明）"""
    hx, hy, t = s.half_x, s.half_y, WALL_T
    top = s.wall_h
    band0 = top - COPING_T - BAND_H
    parts = {}
    look = look or {}
    m_wall = _look_mat(look, "wall", _M_DEPOT_WALL)
    m_frame = _look_mat(look, "frame", _M_DEPOT_FRAME)
    m_shutter = _look_mat(look, "shutter", _M_DEPOT_SHUTTER)
    m_pilaster = _look_mat(look, "pilaster", _M_DEPOT_PILASTER)
    m_coping = _look_mat(look, "coping", _M_DEPOT_COPING)
    m_window = _look_mat(look, "window", _M_DEPOT_WINDOW)
    door = look.get("door", {})
    win = look.get("window", {})

    def add(spec, geo, special=None):
        parts.setdefault((spec, special), []).append(geo)

    if side in ("s", "n"):
        y0, y1 = (-hy, -hy + t) if side == "s" else (hy - t, hy)
        out = -1 if side == "s" else 1  # 外の向き（y）
        yo = y0 if side == "s" else y1  # 外の面

        def face_box(xa, xb, z0, z1, d):
            a, b = sorted((yo, yo + out * d))
            return _depot_box(xa, xb, a, b, z0, z1)

        if entry:
            dw = s.door_w / 2
            add(m_wall, _depot_box(-hx, -dw, y0, y1, 0, top - COPING_T))
            add(m_wall, _depot_box(dw, hx, y0, y1, 0, top - COPING_T))
            add(m_wall, _depot_box(-dw, dw, y0, y1, s.door_h, top - COPING_T))
            if door:
                _depot_door_look(door, s, band0, m_frame, add, face_box)
            else:
                for x in (-dw - FRAME_W, dw):
                    add(m_frame, face_box(x, x + FRAME_W, 0, s.door_h + FRAME_W, FRAME_OUT))
                add(m_frame, face_box(-dw - FRAME_W, dw + FRAME_W, s.door_h, s.door_h + FRAME_W, FRAME_OUT))
                sh0 = s.door_h + FRAME_W
                if sh0 + SHUTTER_H <= band0:
                    add(m_shutter, face_box(-dw, dw, sh0, sh0 + SHUTTER_H, SHUTTER_OUT))
        else:
            add(m_wall, _depot_box(-hx, hx, y0, y1, 0, top - COPING_T))
        add(_M_DEPOT_BAND, face_box(-hx, hx, band0, top - COPING_T, BAND_OUT), "player1")
        for x in (-hx, hx - PILASTER_W):  # 四隅の柱形
            add(m_pilaster, face_box(x, x + PILASTER_W, 0, band0, PILASTER_OUT))
        add(m_coping, _depot_box(-hx, hx, y0, y1, top - COPING_T, top))
    else:
        x0, x1 = (hx - t, hx) if side == "e" else (-hx, -hx + t)
        out = 1 if side == "e" else -1
        xo = x1 if side == "e" else x0
        yi0, yi1 = -hy + t, hy - t  # 南北の壁の間

        def face_box(ya, yb, z0, z1, d):
            a, b = sorted((xo, xo + out * d))
            return _depot_box(a, b, ya, yb, z0, z1)

        add(m_wall, _depot_box(x0, x1, yi0, yi1, 0, top - COPING_T))
        add(_M_DEPOT_BAND, face_box(yi0, yi1, band0, top - COPING_T, BAND_OUT), "player1")
        n = max(1, round(2 * hy / 3.2))
        for k in range(1, n):  # 柱形を等間隔に（四隅は南北の面が持つ）
            y = -hy + (2 * hy - PILASTER_W) * k / n
            add(m_pilaster, face_box(y, y + PILASTER_W, 0, band0, PILASTER_OUT))
        if s.windows:
            ww, wh = win.get("w", WINDOW_W), win.get("h", WINDOW_H)
            wtop = band0 - win.get("gap", WINDOW_GAP)
            wout = win.get("out", WINDOW_OUT)
            if "ys" in win:
                ys = win["ys"]
            else:
                count = int((2 * hy - 1.0) // WINDOW_STEP)
                start = -WINDOW_STEP * (count - 1) / 2
                ys = [start + k * WINDOW_STEP for k in range(count)]
            for y in ys:
                add(m_window, face_box(y - ww / 2, y + ww / 2, wtop - wh, wtop, wout), "window_dark")
                if "frame" in win:  # 窓のまわりの枠（窓より少し大きく、窓の面より奥）
                    fm, fout, fspec = win["frame"]
                    add(fspec, face_box(y - ww / 2 - fm, y + ww / 2 + fm, wtop - wh - fm, wtop + fm, fout))
                if "bars" in win:  # 窓を縦に割る桟（窓の面より手前）
                    pitch, bw, bspec = win["bars"]
                    k = int(round(ww / pitch))
                    for j in range(1, k):
                        yb = y - ww / 2 + ww * j / k
                        add(bspec, face_box(yb - bw / 2, yb + bw / 2, wtop - wh, wtop, wout + 0.02))
        add(m_coping, _depot_box(x0, x1, yi0, yi1, top - COPING_T, top))
    return parts


def _depot_door_look(door, s, band0, m_frame, add, face_box):
    """入口の枠と巻き上げたシャッターの、look の "door" での描き方（精細化のラウンドの口）。キー（どれも無くてよい）:
    frame_w・frame_out（枠の幅・壁の面から出す量。腰壁の開き・敷居は FRAME_W のまま）、
    housing（(出す量, 材質): 入口の上の枠とシャッターの代わりに、帯の下の端までのシャッターの箱を置く）、
    stripes（(1 つの長さ, 材質): 枠を、枠の材質とこの材質の縞に割る）"""
    dw = s.door_w / 2
    fw, fo = door.get("frame_w", FRAME_W), door.get("frame_out", FRAME_OUT)
    housing = door.get("housing")
    jamb_top = s.door_h if housing else s.door_h + fw

    def bar(xa, xb, za, zb, out):
        stripes = door.get("stripes")
        if not stripes:
            add(m_frame, face_box(xa, xb, za, zb, out))
            return
        seg, spec = stripes
        vertical = (zb - za) > (xb - xa)
        a, b = (za, zb) if vertical else (xa, xb)
        n = max(1, int(round((b - a) / seg)))
        for i in range(n):
            c0, c1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
            box = face_box(xa, xb, c0, c1, out) if vertical else face_box(c0, c1, za, zb, out)
            add(spec if i % 2 else m_frame, box)

    for x in (-dw - fw, dw):
        bar(x, x + fw, 0, jamb_top, fo)
    if housing:
        out, spec = housing
        add(spec, face_box(-dw - fw, dw + fw, s.door_h, band0, out))
    else:
        bar(-dw - fw, dw + fw, s.door_h, s.door_h + fw, fo)
        sh0 = s.door_h + fw
        if sh0 + SHUTTER_H <= band0:
            add(_M_DEPOT_SHUTTER, face_box(-dw, dw, sh0, sh0 + SHUTTER_H, SHUTTER_OUT))


def _depot_inner(s):
    """建物の中の面（壁の内側に薄い板を張る。入口から見える所を暗くする）。面ごとに分ける"""
    hx, hy, t, e = s.half_x, s.half_y, WALL_T, 0.01
    return {"s": _depot_box(-hx + t, hx - t, -hy + t, -hy + t + e, 0, s.wall_h),
            "n": _depot_box(-hx + t, hx - t, hy - t - e, hy - t, 0, s.wall_h),
            "e": _depot_box(hx - t - e, hx - t, -hy + t, hy - t, 0, s.wall_h),
            "w": _depot_box(-hx + t, -hx + t + e, -hy + t, hy - t, 0, s.wall_h)}


def _depot_plinth(s, side, entry):
    """足元の腰壁。外の面はタイルの端（壁の面より OUTSET 外）で、地面より PLINTH_DROP 下から立ち上げる。入口の幅は開ける"""
    e, t = TILE / 2, OUTSET + WALL_T
    z0, z1 = -PLINTH_DROP, PLINTH_H
    if side in ("s", "n"):
        y0, y1 = (-e, -e + t) if side == "s" else (e - t, e)
        if entry:
            dw = s.door_w / 2 + FRAME_W
            return [_depot_box(-e, -dw, y0, y1, z0, z1), _depot_box(dw, e, y0, y1, z0, z1)]
        return [_depot_box(-e, e, y0, y1, z0, z1)]
    x0, x1 = (e - t, e) if side == "e" else (-e, -e + t)
    return [_depot_box(x0, x1, -e + t, e - t, z0, z1)]


def _depot_floor(s):
    """建物の中の床と、入口の敷居。地面の高さの水平な面。敷居はタイルの端まで延ばし、幅は腰壁の開き（入口と枠）に合わせる
    （壁の面で止めたり入口の幅にしたりすると、戸口の手前や枠の足元に地面が 1px 残る）"""
    hx, hy, t, dw = s.half_x, s.half_y, WALL_T, s.door_w / 2 + FRAME_W
    verts, faces = [], []
    for x0, x1, y0, y1 in ((-hx + t, hx - t, -hy + t, hy - t), (-dw, dw, -TILE / 2, -hy + t)):
        n = len(verts)
        verts += [Vector(p) for p in ((x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0))]
        faces.append(tuple(range(n, n + 4)))
    return verts, faces


def build_depot(s, snow, look=None):
    """入口を南に置いた車庫を作り、[(物, 面)] を返す。面は壁の面（s・e・n・w）か、屋根は "roof"、中の面は "inner_<面>"、床は "floor"。
    look は描き方の差し替え（depot_sheet の説明。無ければ今の絵）"""
    look = look or {}
    out = []
    floor = mesh_object("depot_floor", *_depot_floor(s), _depot_mat(_M_DEPOT_FLOOR))
    # カメラにだけ映す。ほかの面の明るさや影を変えない
    floor.visible_diffuse = floor.visible_glossy = floor.visible_transmission = floor.visible_shadow = False
    out.append((floor, "floor"))
    plinth = _depot_mat(_look_mat(look, "plinth", _M_DEPOT_PLINTH))
    for side in _DEPOT_SIDES:
        out.append((mesh_object(f"depot_{side}_plinth", *merge(_depot_plinth(s, side, side == "s")), plinth), side))
    for side in _DEPOT_SIDES:
        for (spec, special), geos in _depot_wall_parts(s, side, entry=side == "s", look=look).items():
            out.append((mesh_object(f"depot_{side}_{spec[0]}", *merge(geos), _depot_mat(spec, special)), side))
    inner = _depot_mat(_look_mat(look, "inner", _M_DEPOT_INNER))
    for side, geo in _depot_inner(s).items():
        if side == "s":
            # 入口の面の内側は、開口を残して張る
            dw = s.door_w / 2
            hx, hy, t, e = s.half_x, s.half_y, WALL_T, 0.01
            geo = merge([_depot_box(-hx + t, -dw, -hy + t, -hy + t + e, 0, s.wall_h),
                         _depot_box(dw, hx - t, -hy + t, -hy + t + e, 0, s.wall_h),
                         _depot_box(-dw, dw, -hy + t, -hy + t + e, s.door_h, s.wall_h)])
            # 開口の側面（壁の厚み）は入口の壁と一緒に描く（入口が手前なら手前の絵）
            jambs = merge([_depot_box(-dw - e, -dw, -hy, -hy + t, 0, s.door_h), _depot_box(dw, dw + e, -hy, -hy + t, 0, s.door_h),
                           _depot_box(-dw, dw, -hy, -hy + t, s.door_h - e, s.door_h)])
            out.append((mesh_object("depot_jamb", *jambs, inner), "s"))
        out.append((mesh_object(f"depot_inner_{side}", *geo, inner), "inner_" + side))
    # 平らな屋根: 壁の内側に床版を張り、上面は笠木の上面より PARAPET_H 下（屋上の立ち上がりが縁に見える）
    roof = _depot_mat(_look_mat(look, "roof_snow", _M_DEPOT_ROOF_SNOW) if snow else _look_mat(look, "roof", _M_DEPOT_ROOF))
    hx, hy, t = s.half_x, s.half_y, WALL_T
    z1 = s.wall_h - PARAPET_H
    z0 = z1 - ROOF_T
    if look.get("roof_drop"):  # 屋根を下げる（立ち上がりの中に屋上の設備を収める）。床版の下の面は入口より上に残す
        z1 -= look["roof_drop"]
        z0 = max(z1 - ROOF_T, min(z1 - 0.01, s.door_h + 0.02))
    out.append((mesh_object("depot_roof", *_depot_box(-hx + t, hx - t, -hy + t, hy - t, z0, z1), roof), "roof"))
    # 屋上の物: (夏の材質, 雪の材質, (x0, x1, y0, y1, z0, z1))。z は屋根の上面から。材質が None の季節は描かない
    for i, (spec, snow_spec, (x0, x1, y0, y1, za, zb)) in enumerate(look.get("roof_boxes", ())):
        spec = snow_spec if snow else spec
        if spec is not None:
            out.append((mesh_object(f"depot_roof_item{i}", *_depot_box(x0, x1, y0, y1, z1 + za, z1 + zb), _depot_mat(spec)), "roof"))
    if snow and look.get("roof_drifts"):  # 雪の吹きだまり: 立ち上がりの内側の 4 面に、屋根の上面から斜めに上がる雪の三角柱（暗い内側の面を覆う）
        run, h, spec = look["roof_drifts"]
        out.append((mesh_object("depot_roof_drift", *merge(_depot_drifts(hx - t, hy - t, z1, run, h)), _depot_mat(spec)), "roof"))
    return out


def _depot_drifts(ix, iy, z, run, h):
    """立ち上がりの内側の面（x = ±ix・y = ±iy）の 4 面に沿う三角柱。壁の際で高さ h、壁から run の所で屋根の上面 z に下りる"""
    geos = []
    for ang in (0.0, math.pi / 2, math.pi, -math.pi / 2):  # 北（+y）の面の形を z 軸のまわりに回す（回しても面の向きは外向きのまま）
        c, sn = math.cos(ang), math.sin(ang)
        half, wall = (ix, iy) if ang in (0.0, math.pi) else (iy, ix)

        def p(u, v, w):
            x, y = u, wall - v
            return Vector((x * c - y * sn, x * sn + y * c, z + w))
        verts = [p(-half, 0, 0), p(half, 0, 0), p(half, 0, h), p(-half, 0, h), p(-half, run, 0), p(half, run, 0)]
        geos.append((verts, [(0, 1, 5, 4), (0, 3, 2, 1), (4, 5, 2, 3), (0, 4, 3), (1, 2, 5)]))
    return geos


def _depot_world_side(side, layout):
    return _DEPOT_SIDES[(_DEPOT_SIDES.index(side) + layout) % 4]


def _depot_layer(tag, layout):
    """どの絵に入れるか（"front"・"back"・None = 描かない）。屋根は手前、壁は回した後の面が南・東なら手前で、北・西なら奥。
    中の面は、奥の壁の内側（入口から見える）だけを奥の絵に入れる。手前の壁の内側はカメラに背を向けているので描かない
    （描くと、薄い板の表の面が建物の床の範囲を覆い、入口から下の way が見えなくなった）。
    床は、入口が手前の向きだけ奥の絵に入れる（#500。床からは下の way の絵の形を抜く）"""
    if tag == "floor":
        return "back" if _depot_world_side("s", layout) in DEPOT_FRONT_SIDES else None
    if tag == "roof":
        return "front"
    if tag.startswith("inner_"):
        return None if _depot_world_side(tag[6:], layout) in DEPOT_FRONT_SIDES else "back"
    return "front" if _depot_world_side(tag, layout) in DEPOT_FRONT_SIDES else "back"


def _depot_cover_lower_edge(im):
    """手前の絵の、タイルの下の 2 辺で六角形の内側に残る 1px の隙間を、真上の画素（腰壁）で塞ぐ（pak128。#499）。
    道路の絵（タイル全体を塗り、地面より 1px 下に描く）が、腰壁の下に 1 列おきの点線で見えていた。
    塗るのは各列の六角形の中の一番下の画素だけで、六角形（addons/ami/checks/check_depot.py の HEX。画素の中心で判定）の外の点は残る。
    真上が透明な列（入口の開口）は塗らない"""
    dx, dy = BUILDING_OFFSET
    for x in range(128):  # タイルの 128px の座標。セルの座標は offset を引いた所
        edge = 96 + (x + 0.5) / 2 if x < 64 else 128 - (x + 0.5 - 64) / 2  # 下の 2 辺の、画素の中心の x での高さ
        cx, cy = x - dx, math.floor(edge - 0.5) - dy
        if im[cy, cx, 3] == 0 and im[cy - 1, cx, 3] == 255:
            im[cy, cx] = im[cy - 1, cx]


def _depot_way_pixels(ref):
    """下の way の絵（シートの 1 セル）を、車庫のセルの座標に置いた (画素の色, 塗っているか, 拡大して使ったか)。
    ref は (シートのパス, 行, 列, offset の x, y[, セルの画素数])。セルの画素数は省くと pak128 の 256 で、offset はそのシートの dat の値。
    描く大きさより小さい絵は拡大して使う（AMI の 256 は 128 の絵を使う。src256 の PNG はコミットしないので、描く順に依らないように）"""
    path, row, col, ox, oy = ref[:5]
    size = ref[5] if len(ref) > 5 else 256
    if size < 256 or size % 256 or CELL % size:
        raise ValueError(f"下の way のセルの画素数 {size} は、256 から {CELL} までの {CELL} の約数にする")
    cell = load_rgba8(path)[row * size:(row + 1) * size, col * size:(col + 1) * size]
    if cell.shape[:2] != (size, size):
        raise ValueError(f"{path} に {size}px のセル {row}.{col} が無い")
    painted = (cell[..., 3] > 0) & np.any(cell[..., :3] != np.array(TRANSPARENT, np.uint8), axis=2)
    ys, xs = np.nonzero(painted)
    up = CELL // size  # 読んだ絵を描く大きさにする倍率
    cx, cy = xs + ox - BUILDING_OFFSET[0] // up, ys + oy - BUILDING_OFFSET[1] // up  # タイルの座標を経て、車庫のセルの座標（読んだ絵の大きさ）
    rgb = np.zeros((size, size, 3), np.uint8)
    mask = np.zeros((size, size), bool)
    keep = (cx >= 0) & (cx < size) & (cy >= 0) & (cy < size)
    rgb[cy[keep], cx[keep]] = cell[ys[keep], xs[keep], :3]
    mask[cy[keep], cx[keep]] = True
    return (rgb.repeat(up, 0).repeat(up, 1), mask.repeat(up, 0).repeat(up, 1), up > 1)


def _depot_paint_floor(im, bare, way, water):
    """床の板だけで塗られた画素（bare = 板なしの絵では透明）を、平らな色に塗り替える。下の way が塗っている画素は抜く。
    水面の色は、下の水路の絵の色の中央値"""
    rgb, mask, upscaled = way
    floor = (im[..., 3] == 255) & (bare[..., 3] == 0)
    if upscaled and not water:
        # 256 の抜く形は 128 の絵の拡大で、256 の way の縁はそれより細かい。そのまま抜くと、縁に沿って下の地面が点々と透けた
        # （跨座式の桁。AMI #535）。抜く形を 1px 縮め（上下左右の隣も塗られた画素だけ残す）、床を way の縁に重ねる
        inner = mask.copy()
        for axis in (0, 1):
            for step in (1, -1):
                inner &= np.roll(mask, step, axis)
        mask = inner
    base = np.median(rgb[mask], axis=0) if water else np.array(DEPOT_FLOOR_RGB)
    noise = np.random.RandomState(500).randint(0, len(DEPOT_FLOOR_NOISE), (CELL // SCALE, CELL // SCALE))
    noise = np.array(DEPOT_FLOOR_NOISE)[noise].repeat(SCALE, 0).repeat(SCALE, 1)
    paint = floor & ~mask
    im[..., :3][paint] = np.clip(base + noise[..., None], 0, 255).astype(np.uint8)[paint]
    im[floor & mask] = bare[floor & mask]


def _depot_render_layer(name, obs, show, post=None):
    """show の物だけをカメラに映して描く（ほかの物は影だけ落とす。奥の壁の内側は屋根の影で暗くなる）。輪郭の薄い画素は捨てて、描いた絵に書き戻す
    （特殊色のマスク name_mask.png は render_cell が同じ映り方で描き、make_sheet が絵のパスから引く）。post は書き戻す前に絵を直す関数"""
    for ob in obs:
        ob.visible_camera = ob in show
    path = render_cell(name)
    im = load_rgba8(path).copy()
    cut_alpha(im, ALPHA_KEEP)
    if post:
        post(im)
    save_rgba(path, im)
    for ob in obs:
        ob.visible_camera = True
    return path


def building_sheet(sheet, build, work, layouts=DEPOT_LAYOUTS, snow=True, floor_post=None, post_front=None):
    """1 タイルの建物のシート。build(snow) は入口を南に置いた [(物, 面)] を返す。layout ごとに回して奥と手前を描く。
    work は描いたセルを置くディレクトリ。シートは sheet（パス）に書く。floor_post(im, bare, layout, snow) は床（面 "floor"）のある奥の絵を、
    post_front(im) は手前の絵を直す関数"""
    set_anchor(GROUND_CY + BUILDING_DROP)
    cells = {}
    seasons = (False, True) if snow else (False,)
    for si, is_snow in enumerate(seasons):
        for layout in range(layouts):
            clear_models()
            pairs = build(is_snow)
            obs = [ob for ob, _ in pairs]
            for ob in obs:
                ob.rotation_euler.z = math.radians(90 * layout)
            back = [ob for ob, tag in pairs if _depot_layer(tag, layout) == "back"]
            front = [ob for ob, tag in pairs if _depot_layer(tag, layout) == "front"]
            base = os.path.basename(sheet)[:-4]
            for row, (objs, suffix) in enumerate(((back, "b"), (front, "f"))):
                name = f"{base}_l{layout}_{'snow' if is_snow else 'summer'}_{suffix}"
                post = post_front if suffix == "f" else None
                floors = [ob for ob, tag in pairs if tag == "floor" and ob in objs]
                if floor_post and floors:
                    # 床の板なしで一度描いて、板だけで塗られる画素を知る
                    bare = load_rgba8(_depot_render_layer(name + "_bare", obs, [ob for ob in objs if ob not in floors])).copy()
                    post = lambda im, bare=bare, layout=layout, is_snow=is_snow: floor_post(im, bare, layout, is_snow)
                cells[(si * DEPOT_SNOW_ROW + row, layout)] = _depot_render_layer(name, obs, objs, post)
    # アイコン・カーソルのセルは空けておく（透明。AMI では blender/icons.py が書く）
    empty = np.zeros((CELL, CELL, 4), np.uint8)
    empty[..., :3] = TRANSPARENT
    empty_path = os.path.join(work, f"{os.path.basename(sheet)[:-4]}_empty.png")
    save_rgba(empty_path, empty)
    for cell in (DEPOT_ICON_CELL, DEPOT_CURSOR_CELL):
        cells[cell] = empty_path
    make_sheet(cells, 2 * len(seasons), layouts + 1, sheet)


# 車庫の種類ごとの入口の幅。箱の大きさは全部の種類で同じで、入口の高さも既定は同じ（DOOR_PX）。道路はバス・トラックが入る幅の広い入口
_DOOR_WIDTHS = {
    "rail": 3.4,
    "tram": 3.2,
    "road": 4.6,
    "monorail": 3.4,  # 跨座式モノレール（#113）。入口は線路と同じ（車体の幅は線路の車両と同じくらい）
    "maglev": 3.4,  # リニア（#371）。入口は線路と同じ
    "canal": 7.0,  # 船（#114）。pak128 の船は幅がタイルの大半あるので、入口を運河の水面に近い幅にする
    "narrow": 3.0,  # 狭軌（AMI #370）。狭い軌間に合わせて入口を少し狭める（見た目の選び方。線路の車両の幅でも出られた）
}
# 寸法の設定（depot.<種類>.door_w・door_h）はここで読む（dim は関数の中で呼ばない）
DEPOT_SHAPES = {
    kind: DepotShape(door_w=dim(f"depot.{kind}.door_w", w), door_h=dim(f"depot.{kind}.door_h", DOOR_PX * H / 16), water=kind == "canal")
    for kind, w in _DOOR_WIDTHS.items()
}


def depot_sheet(sheet, kind, work, way, look=None):
    """車庫のシート（kind は DEPOT_SHAPES のキー）。way(layout, snow) は床から抜く下の way の絵（_depot_way_pixels の ref。
    描く大きさの way のシートがあるアドオンは、ref の 6 つ目にそのセルの画素数を入れる）。
    look は描き方の差し替え（精細化のラウンドの口。無ければ今の絵。#998）。キー（どれも無くてよい）:
        mat         役 → 材質の組（_depot_mat の形）。役は wall・pilaster・coping・inner・roof・roof_snow・frame・shutter・window・plinth
        roof_drop   屋根の上面を下げる量（立ち上がりが深くなる。笠木の上面は BOX_H のまま）
        roof_boxes  屋上の物 [(夏の材質, 雪の材質, (x0, x1, y0, y1, z0, z1))]。入口を南に置いた座標で、z は屋根の上面から
        roof_drifts (奥行き, 高さ, 材質): 雪の版だけ、屋上の立ち上がりの内側の 4 面に雪の吹きだまり（_depot_drifts）
        window      側壁の窓: w・h・gap（帯の下端から窓の上端）・out・ys（窓の中心の並び）・frame（(はみ出し, 出す量, 材質)）・bars（(間隔, 幅, 材質)）
        door        入口の枠: _depot_door_look の説明"""
    s = DEPOT_SHAPES[kind]
    # 下の縁の隙間を塞ぐのは道路だけ（pak128。256 の絵は v1 では変えない）
    post = _depot_cover_lower_edge if kind == "road" and SCALE == 1 else None

    def floor_post(im, bare, layout, snow):
        _depot_paint_floor(im, bare, _depot_way_pixels(way(layout, snow)), s.water)

    building_sheet(sheet, lambda snow: build_depot(s, snow, look), work, floor_post=floor_post, post_front=post)
