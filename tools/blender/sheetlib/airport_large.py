"""大型の駐機場（type=stop）と 3×3 の格納庫（type=extension の建物と、口の升の type=depot の車庫）のシート（AMI。ADR 0032・#1046・#1057）。

空港の way の色の関数（apron_colour・LINE・YELLOW など）は airport.py にあり、ここはそれを読む（import の向きは airport_large → airport。逆はしない）。
airport.py の後半にあった物を、中身を変えずにここへ移した（#1079）。移した名前は `sheetlib.airport` からは読めない。
`sheetlib` の名前（airport で始まるもの）は `sheetlib/__init__.py` が両方から出す。
"""
import os

import numpy as np
from sheet_rows import (  # 雪の絵の行のずらし（歩道と同じ。dat を書く側も同じ定義を読む）
    AIR_STAND_CURSOR_CELL,
    AIR_STAND_ICON_CELL,
    AIR_STAND_LAYOUTS,
    AIR_STAND_SNOW_ROW,
    DEPOT_CURSOR_CELL,
    DEPOT_ICON_CELL,
    DEPOT_LAYOUTS,
    DEPOT_SNOW_ROW,
    HANGAR_COLS,
    HANGAR_CURSOR_CELL,
    HANGAR_FRONT_ROW,
    HANGAR_ICON_CELL,
    HANGAR_MOUTH,
    HANGAR_SIZE,
    HANGAR_SNOW_ROWS,
)

from . import sheetlib as _s
from .airport import LINE, M_PER_TILE, YELLOW, _build, _floor_material, _render_on_pavement, apron_colour, colour_face, mesh_of
from .cells import GROUND_CY, ROAD_CY, cut_alpha, load_rgba8, make_sheet, save_rgba
from .core import (
    CELL,
    ONLY,
    TILE,
    TRANSPARENT,
    clear_models,
    make_material,
    merge,
    mesh_object,
    named_materials,
    set_anchor,
)
from .depot import ALPHA_KEEP, BUILDING_DROP, _depot_box, _depot_render_layer

# ---------------------------------------------------------------------------------------------------------------
# 大型の駐機場（type=stop）と 3×3 の格納庫（type=extension の建物と、口の升の type=depot の車庫）。#1046。
# 元は pak256 の draw_airport_large.py の「大型の駐機場（停留所とエプロン）と格納庫」（stand_ground・stand_gate・wide_tile。MIT。同じ著作者）。
# 形と寸法（m）は pak256 と同じで、Blender の立体で描き直した（pak256 は 2D の面）。1 升 = 26.4m = TILE。
# - 駐機場: 1 升の中だけ。舗装はエプロン（apron_colour。つながり方で変わらない）に、誘導の黄線と胴の真ん中が止まる所の印、
#   脇の奥の辺（線が南北なら西、東西なら北）に低いゲートと搭乗橋。全部を奥の絵（飛行機の下。翼の下に入るので低い）にする。
# - 格納庫: 3×3 を 1 つの立体で組み、升ごとに、その升の物だけをカメラに映して描く（ほかの升の物は影だけ落とす。depot の _depot_render_layer）。
#   奥の絵は床と奥の壁（北・西）、手前の絵は屋根と手前の壁（南・東）。口の升（HANGAR_MOUTH）の口の側の壁は、高さ HANGAR_DOOR_M から上だけ。
#   口の升の絵は建物のシートに描かず、車庫（bay）のシートに描く（本体は絵の無い升に建物を建てない。pak256 の docs/airport.md）。
#   升の間でつながる壁・屋根・筋は、隣の升へ HANGAR_PAD だけ延ばす（升ごとに縁の画素を捨てるので、延ばさないと継ぎ目に 1px の隙間が出る）。
# 雪の絵は、駐機場の舗装はエプロンの雪の絵と同じ（除雪した舗装の目地に雪。airport.py の _snow）、ゲート・搭乗橋の屋根と格納庫の屋根は雪の色。格納庫の床は屋根の下なので夏の舗装のまま。
# 細部（#1057 の精細化ラウンド 1）: 格納庫の外の面の縦の継ぎ目と足元の巾木・棟の天窓の帯・換気塔 1 本・口の枠（_hangar_trim_parts）、
#   ゲートの両脇の窓と搭乗橋の蛇腹（_stand_objects）。雪の絵の天窓は雪色にせず（枠は暗い灰・ガラスは薄い青灰）、換気塔は笠の上にだけ薄い雪。
# ---------------------------------------------------------------------------------------------------------------
M = TILE / M_PER_TILE      # 1m（単位）
STAND_SIDES = ("s", "e", "n", "w")  # 向き 0〜3 のつながる辺（車庫の layout と同じ）
STAND_MARK_HALF = 0.16     # 止まる所の印の横の半分の幅（升）
GATE_PARTS = (             # (奥の辺からの距離 c0, c1, 辺に沿う位置 a0, a1, 下 m, 上 m, 役)。pak256 の stand_gate
    (0.02, 0.16, 0.30, 0.62, 0.0, 5.0, "gate"),
    (0.16, 0.36, 0.40, 0.48, 3.2, 4.6, "bridge"),     # 搭乗橋
    (0.33, 0.37, 0.41, 0.47, 0.0, 3.2, "leg"),        # 搭乗橋の脚
)
ROOF_SLAB_M = 0.6          # ゲート・搭乗橋の屋根の板の厚み（m。上面の色を分ける）
GLASS_M = (2.0, 3.8)       # ゲートの、駐機場の側の面の窓の帯の下と上（m）
HANGAR_H_M = 20.0          # 格納庫の高さ（m）。777-300ER の尾の高さ約 18.5m より高い（pak256）
HANGAR_DOOR_M = 17.0       # 口の開く高さ（m）
HANGAR_WALL_T = 0.30       # 壁の厚み（単位）
HANGAR_ROOF_T = 0.30       # 屋根の板の厚み（単位）
HANGAR_RIBS = 6            # 屋根の筋（1 升を 6 つに分ける線。pak256）
HANGAR_RIB_W = 0.18        # 筋の幅（単位。画面で約 1.5px）
HANGAR_RIB_H = 0.06        # 筋の高さ（単位）
HANGAR_PAD = 0.12          # 升の間でつながる物を隣の升へ延ばす量（単位。画面で約 1px）
# 格納庫と駐機場の細部（#1057 の精細化ラウンド 1 でユーザーが選んだ組: 壁の縦の継ぎ目・足元の巾木・天窓の帯と換気塔 1 本・口の枠・
# ゲートの両脇の窓と搭乗橋の蛇腹。記録は docs/records/2026-12-21_ami-airport-large-refine-round1.md）
HANGAR_SEAMS = 8           # 外の面（南・東）の縦の継ぎ目: 1 升を 8 つに分けた板の境（画面で横に 8px おき・幅 1〜2px）
HANGAR_SEAM_W = 0.13       # 継ぎ目の幅（単位）
HANGAR_SEAM_OUT = 0.02     # 継ぎ目を壁の面から出す量（単位）
HANGAR_PLINTH_M = 2.0      # 足元の巾木の高さ（m）
HANGAR_PLINTH_OUT = 0.026  # 巾木を壁の面から出す量（単位）


def _lin(rgb8):
    """sRGB の 0〜255 → 線形の RGB"""
    out = []
    for c in rgb8:
        s = c / 255
        out.append(s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4)
    return tuple(out)


_SNOW_ROOF = ("airport_snow_roof", (0.90, 0.93, 0.97), 0.9)
SKY_FRAME_SNOW = (0.30, 0.31, 0.33)    # 雪の絵の天窓の枠（線形。雪より暗い灰。#1057）
SKY_GLASS_SNOW = (0.45, 0.50, 0.58)    # 雪の絵の天窓のガラス（線形。薄い青灰）
VENT_SNOW = (0.74, 0.78, 0.84)         # 雪の絵の換気塔の笠の上の雪（屋根の筋の雪と同じ。屋根の雪より少し暗く、縁が分かる）
_LARGE_MATS = {  # 役 → (夏の材質, 雪の材質)。色は pak256 の GATE・GATE_ROOF・BRIDGE・BRIDGE_ROOF・DARK・HANGAR_WALL・HANGAR_ROOF・HANGAR_RIB
    "gate": (("airport_gate", _lin((190, 184, 170)), 0.7),) * 2,
    "gate_roof": (("airport_gate_roof", _lin((120, 128, 138)), 0.7), _SNOW_ROOF),
    "bridge": (("airport_bridge", _lin((176, 182, 190)), 0.6),) * 2,
    "bridge_roof": (("airport_bridge_roof", _lin((150, 156, 166)), 0.6), _SNOW_ROOF),
    "leg": (("airport_bridge_leg", _lin((40, 42, 48)), 0.6),) * 2,
    "glass": (("airport_gate_glass", (0.035, 0.05, 0.07), 0.2),) * 2,
    "wall": (("airport_hangar_wall", _lin((176, 182, 190)), 0.7),) * 2,
    "roof": (("airport_hangar_roof", _lin((120, 128, 138)), 0.7), _SNOW_ROOF),
    "rib": (("airport_hangar_rib", _lin((150, 156, 166)), 0.6), ("airport_snow_rib", (0.74, 0.78, 0.84), 0.9)),
    # 細部（#1057）。継ぎ目は壁の 0.55 倍、巾木・口の枠は暗い灰
    "seam": (("airport_hangar_seam", (0.2387, 0.2574, 0.2833), 0.7),) * 2,
    "plinth": (("airport_hangar_plinth", (0.17, 0.18, 0.19), 0.8),) * 2,
    "door_frame": (("airport_hangar_door_frame", (0.14, 0.145, 0.155), 0.7),) * 2,
    # 天窓の帯（明るい枠の上に暗いガラス）。雪の絵は枠を雪より暗い灰、ガラスを薄い青灰にする（雪色にすると、口が東・西の向きで帯が
    # 屋根の雪の筋と平行になって消え、端の点だけが残った。#1057）
    "skylight_frame": (("airport_hangar_skylight_frame", (0.62, 0.63, 0.64), 0.7), ("airport_snow_skylight_frame", SKY_FRAME_SNOW, 0.7)),
    "skylight_glass": (("airport_hangar_skylight_glass", (0.05, 0.07, 0.10), 0.2), ("airport_snow_skylight_glass", SKY_GLASS_SNOW, 0.4)),
    # 換気塔（箱・4 面の羽板・笠）。笠は夏も雪も箱の色で、雪の絵は笠の上に薄い雪を載せる（笠ごと雪色にすると、上面が屋根の雪に
    # 溶けて羽板だけが V 字に残り、凹んで見えた。#1057）
    "vent": (("airport_hangar_vent", (0.30, 0.31, 0.33), 0.6),) * 2,
    "vent_louver": (("airport_hangar_vent_louver", (0.09, 0.09, 0.10), 0.6),) * 2,
    "vent_snow": (None, ("airport_snow_vent", VENT_SNOW, 0.9)),
    "bellows": (("airport_bridge_ring", (0.05, 0.055, 0.065), 0.6),) * 2,   # 搭乗橋の蛇腹の輪
}


def _large_mat(role, snow):
    spec = _LARGE_MATS[role][1 if snow else 0]
    return make_material(spec, role)


def _ubox(u0, u1, v0, v1, z0, z1):
    """升の座標（u は東、v は南。升の数）と高さ（単位）の範囲の箱。升 (0, 0) の真ん中がメッシュの原点"""
    return _depot_box((u0 - 0.5) * TILE, (u1 - 0.5) * TILE, (0.5 - v1) * TILE, (0.5 - v0) * TILE, z0, z1)


def _skylight_boxes():
    """棟（口を南に置いて真ん中の列 u = 1.5、筋に沿う）の天窓の帯: 枠（幅 2.6m・高さ 0.2 単位）の上にガラス（幅 2m・0.06 単位）。
    [(u0, u1, v0, v1, z0, z1, 夏の材質, 雪の材質)]。座標は升（口を南に置いた 3×3）、z は屋根の上面から（単位）"""
    frame, glass = _LARGE_MATS["skylight_frame"], _LARGE_MATS["skylight_glass"]
    fw, gw = 1.3 * M / TILE, 1.0 * M / TILE
    return ((1.5 - fw, 1.5 + fw, 0.15, 2.85, 0.0, 0.20) + frame,
            (1.5 - gw, 1.5 + gw, 0.17, 2.83, 0.20, 0.26) + glass)


def _vent_boxes(cu, cv):
    """換気塔: 4m 角・高さ 3m の箱、4 面に暗い羽板、上に笠（箱より少し広い）。雪の絵は笠の上に薄い雪（0.02 単位）。並びの形は _skylight_boxes と同じ"""
    body, louver, snow = _LARGE_MATS["vent"], _LARGE_MATS["vent_louver"], _LARGE_MATS["vent_snow"]
    s = 2.0 * M / TILE       # 半分の幅（升）
    top = 3.0 * M
    o = 0.02 / TILE          # 羽板を面から出す量（升）
    m = 0.25 / TILE          # 羽板の端を角から離す量（升）
    c = 0.004                # 笠を箱より広げる量（升）
    out = [(cu - s, cu + s, cv - s, cv + s, 0.0, top - 0.06) + body,
           (cu - s - c, cu + s + c, cv - s - c, cv + s + c, top - 0.06, top) + body,
           (cu - s - c, cu + s + c, cv - s - c, cv + s + c, top, top + 0.02) + snow]
    za, zb = 0.30, top - 0.30
    out += [(cu - s + m, cu + s - m, cv + s, cv + s + o, za, zb) + louver,    # 南
            (cu - s + m, cu + s - m, cv - s - o, cv - s, za, zb) + louver,    # 北
            (cu + s, cu + s + o, cv - s + m, cv + s - m, za, zb) + louver,    # 東
            (cu - s - o, cu - s, cv - s + m, cv + s - m, za, zb) + louver]    # 西
    return tuple(out)


HANGAR_ROOF_BOXES = _skylight_boxes() + _vent_boxes(2.5, 0.5)   # 屋根の上の物（天窓の帯と、口を南に置いて北東の升の真ん中の換気塔 1 本）


def _door_frame():
    """口の枠（口の升 (1, 2)、口の面 v = 3）: 上の梁（口の高さ 17m の下 1.2m）と両脇の柱（幅 1.5m）。[(u0, u1, v0, v1, z0, z1)]。
    壁の内側から口の面の外 0.026 単位まで。柱は開口を両脇 1.5m ずつ狭め、梁は開口の高さを 17m → 15.8m にする（見た目だけ。dat は変えない）"""
    t = HANGAR_WALL_T / TILE
    out_v = HANGAR_SIZE + 0.026 / TILE
    v0 = HANGAR_SIZE - t - 0.001
    door_top = HANGAR_DOOR_M * M
    pw = 1.5 * M / TILE
    return ((1.0, 1.0 + pw, v0, out_v, 0.0, door_top),
            (2.0 - pw, 2.0, v0, out_v, 0.0, door_top),
            (1.0, 2.0, v0, out_v, door_top - 1.2 * M, door_top))


HANGAR_DOOR_FRAME = _door_frame()
# 搭乗橋の蛇腹: 橋（c 0.16〜0.36・a 0.40〜0.48・3.2〜4.6m）を巻く暗い輪 5 本（幅 0.012 升、橋より 0.003 升太い）。
# (c0, c1, a0, a1, 下 m, 上 m, 夏の材質, 雪の材質)。c・a は GATE_PARTS と同じ（奥の辺からの距離・辺に沿う位置）
BRIDGE_BELLOWS = tuple((c - 0.006, c + 0.006, 0.397, 0.483, 3.1, 4.7) + _LARGE_MATS["bellows"] for c in (0.19, 0.225, 0.26, 0.295, 0.33))


def _plate_objects(colour_fn, u0, u1, v0, v1):
    """色の関数（r, u, v → 色）の板を、升の座標の範囲 [u0, u1] × [v0, v1] に引き伸ばして置いた物の並び（格納庫の床）"""
    out = []
    for c, (verts, faces) in mesh_of(colour_fn, 0).items():
        vs = [((u0 + (x / TILE + 0.5) * (u1 - u0) - 0.5) * TILE, (0.5 - (v0 + (0.5 - y / TILE) * (v1 - v0))) * TILE, z) for x, y, z in verts]
        out.append(mesh_object("airport_" + c, vs, faces, make_material(_floor_material(c), c)))
    return out


def _along_across(side, u, v):
    """つながる辺からの距離 along と、辺に沿う位置 across（pak256 の along_across）"""
    return {"s": (1 - v, u), "n": (v, u), "e": (1 - u, v), "w": (u, v)}[side]


def _ref_along(side):
    """胴の真ん中（車両の基準点）が止まる所（つながる辺からの距離）。本体は経路の最後の升で、北・西へ向かう（南・東から入る）と升の真ん中、
    南・東へ向かう（北・西から入る）と出口の辺で止める（vehicle/simvehicle.cc の hop。pak256 の ref_along）"""
    return 0.5 if side in ("s", "e") else 1.0


def stand_colour(side):
    """駐機場の地面の色の関数: エプロンの舗装に、誘導の黄線（升の真ん中を通り、つながる辺へ）と止まる所の印"""
    ra = _ref_along(side)
    cut = (ROAD_CY - GROUND_CY) * 8 / CELL   # 板の色は下へ写す（paint_drop）ので、出口の辺の印は、切れる分だけ奥へ太くする

    def colour(_r, u, v):
        a, c = _along_across(side, u, v)
        if abs(c - 0.5) < LINE:
            return YELLOW
        if abs(c - 0.5) < STAND_MARK_HALF and (abs(a - ra) < LINE if ra < 1.0 else a > 1.0 - 2 * LINE - cut):
            return YELLOW
        return apron_colour(u, v)
    return colour


def _spec_objects(prefix, items, snow, make_geo):
    """[(…形の値…, 夏の材質, 雪の材質)] を材質ごとにまとめた物の並び。材質が None の季節は描かない"""
    groups = {}
    for item in items:
        spec = item[-1] if snow else item[-2]
        if spec is not None:
            groups.setdefault(spec, []).append(make_geo(item[:-2]))
    return [mesh_object(f"{prefix}_{spec[0]}", *merge(geos), make_material(spec, spec[0])) for spec, geos in groups.items()]


def _stand_objects(side, snow):
    """駐機場の 1 升の立体（ゲート・搭乗橋）"""
    obs = []
    edge_u = side in ("s", "n")  # 線が南北なら、ゲートは西の辺（c は u）。東西なら北の辺（c は v）

    def box(c0, c1, a0, a1, z0, z1):
        return _ubox(c0, c1, a0, a1, z0, z1) if edge_u else _ubox(a0, a1, c0, c1, z0, z1)

    parts = {}
    for c0, c1, a0, a1, z0, z1, role in GATE_PARTS:
        z0, z1 = z0 * M, z1 * M
        if role == "leg":
            parts.setdefault(role, []).append(box(c0, c1, a0, a1, z0, z1))
            continue
        top = z1 - ROOF_SLAB_M * M
        parts.setdefault(role, []).append(box(c0, c1, a0, a1, z0, top))
        parts.setdefault(role + "_roof", []).append(box(c0, c1, a0, a1, top, z1))
    # ゲートの窓の帯: 駐機場の側の面（c = 0.16）と両脇の面（a = a0・a1。#1057）。同じ高さで、面から少し出す
    c0, c1, a0, a1 = GATE_PARTS[0][:4]
    parts["glass"] = [box(c1 - 0.004, c1 + 0.004, a0 + 0.02, a1 - 0.02, GLASS_M[0] * M, GLASS_M[1] * M)]
    for a in (a0, a1):
        parts["glass"].append(box(c0 + 0.02, c1 - 0.02, a - 0.004, a + 0.004, GLASS_M[0] * M, GLASS_M[1] * M))
    for role, geos in parts.items():
        obs.append(mesh_object("airport_" + role, *merge(geos), _large_mat(role, snow)))
    obs += _spec_objects("airport_gate", BRIDGE_BELLOWS, snow, lambda g: box(g[0], g[1], g[2], g[3], g[4] * M, g[5] * M))
    return obs


def _empty_cell(base):
    empty = np.zeros((CELL, CELL, 4), np.uint8)
    empty[..., :3] = TRANSPARENT
    path = os.path.join(_s.WORK, f"{base}_empty.png")
    save_rgba(path, empty)
    return path


def airport_stand_sheet(sheet):
    """大型の駐機場（停留所）のシート。列 = 向き 0〜3、行 0 = 夏・行 AIR_STAND_SNOW_ROW = 雪。アイコン・カーソルのセルは空（AMI の blender/icons.py が書く）"""
    base = os.path.basename(sheet)[:-4]
    with named_materials(None):
        set_anchor(GROUND_CY + BUILDING_DROP)
        cells = {}
        for si, snow in enumerate((False, True)):
            for layout, side in enumerate(STAND_SIDES):
                if ONLY and f"r{layout}" not in ONLY:
                    continue
                clear_models()
                colour = stand_colour(side)
                plates = _build(colour, 0)
                _stand_objects(side, snow)
                path = _render_on_pavement(f"{base}_{'snow_' if snow else ''}r{layout}", plates, colour_face(colour), snow,
                                           GROUND_CY + BUILDING_DROP, shadow=True, paint_drop=ROAD_CY - GROUND_CY)
                im = load_rgba8(path).copy()
                cut_alpha(im, ALPHA_KEEP)   # 輪郭の薄い画素は捨てる（_depot_render_layer と同じ）
                save_rgba(path, im)
                cells[(si * AIR_STAND_SNOW_ROW, layout)] = path
        clear_models()
        empty = _empty_cell(base)
        for cell in (AIR_STAND_ICON_CELL, AIR_STAND_CURSOR_CELL):
            cells[cell] = empty
        make_sheet(cells, 2 * AIR_STAND_SNOW_ROW, AIR_STAND_LAYOUTS + 1, sheet)


def _hangar_rot(layout, u0, u1, v0, v1):
    """口を南に置いた 3×3 の座標（升）の範囲を、向き layout（口が南・東・北・西）へ回した範囲"""
    c = HANGAR_SIZE / 2
    pts = []
    for u, v in ((u0, v0), (u1, v1)):
        du, dv = u - c, v - c
        for _ in range(layout):
            du, dv = dv, -du
        pts.append((du + c, dv + c))
    (a, b), (e, f) = pts
    return min(a, e), max(a, e), min(b, f), max(b, f)


def _hangar_trim_parts(layout, snow, lo, hi, h, wt, bottom_of):
    """格納庫の細部（#1057）: 外の面の継ぎ目と巾木、屋根の上の物、口の枠。[(物, (x, y), 層)]（_hangar_parts の説明）。
    lo・hi は升の始め・終わり（隣へ延ばす）、h は屋根の上面、wt は壁の上端、bottom_of(tile, 面) はその升の面の壁の下端"""
    n = HANGAR_SIZE
    side = STAND_SIDES[layout]
    mouth = HANGAR_MOUTH[layout]
    out = []
    inf = float("inf")

    def lo_c(k):  # 升 k に入れる範囲（外の辺は切らない。外へ出る縁の物を残す）
        return lo(k) if k > 0 else -inf

    def hi_c(k):
        return hi(k) if k < n - 1 else inf

    def add(groups, tile, layer):
        for spec, geos in groups.items():
            if geos:
                out.append((mesh_object(f"hangar_{spec[0]}", *merge(geos), make_material(spec, spec[0])), tile, layer))

    # 外の面（南・東）の縦の継ぎ目と足元の巾木。出す量は壁の面から 0.026 以内（単位）。夏も雪も描く
    seam, plinth = _LARGE_MATS["seam"][0], _LARGE_MATS["plinth"][0]
    o_seam, o_band = HANGAR_SEAM_OUT / TILE, HANGAR_PLINTH_OUT / TILE
    e = 0.001  # 飾りの箱の奥の面（壁の中に隠す）
    for y in range(n):
        for x in range(n):
            tile = (x, y)
            groups = {}
            faces = []
            if y == n - 1:   # 南の面: 辺に沿う座標は u、面の外は v = n
                faces.append(("s", x, lambda a, b, oo, z0, z1: _ubox(a, b, n - e, n + oo, z0, z1)))
            if x == n - 1:   # 東の面: 辺に沿う座標は v、面の外は u = n
                faces.append(("e", y, lambda a, b, oo, z0, z1: _ubox(n - e, n + oo, a, b, z0, z1)))
            for face, k, fbox in faces:
                b0 = bottom_of(tile, face)
                if b0 >= wt:
                    continue
                # 東の面の北の端は壁と同じ v = 厚み から（北の角は北の壁〔奥の絵〕が持つ。0 から延ばすと手前の絵の輪郭が 2px 出た）
                f0 = lo(k) if k > 0 else (HANGAR_WALL_T / TILE if face == "e" else 0.0)
                f1 = hi(k) if k < n - 1 else n + o_band   # 南東の角は、もう一方の面の巾木の厚みまで延ばす
                for j in range(HANGAR_SEAMS):   # 継ぎ目は分けた板の境（升の境には置かない）
                    s = k + (j + 0.5) / HANGAR_SEAMS
                    groups.setdefault(seam, []).append(fbox(s - HANGAR_SEAM_W / 2 / TILE, s + HANGAR_SEAM_W / 2 / TILE, o_seam, b0, wt))
                if b0 == 0.0:   # 口の升の口の面は壁が上だけなので、巾木は無い
                    groups.setdefault(plinth, []).append(fbox(f0, f1, o_band, 0.0, HANGAR_PLINTH_M * M))
            add(groups, tile, "front")

    # 屋根の上の物（口を南に置いた座標で書き、向きに回す。升ごとに切って、その升の手前の絵へ）。z は屋根の上面から
    for u0, u1, v0, v1, z0, z1, summer, snow_spec in HANGAR_ROOF_BOXES:
        spec = snow_spec if snow else summer
        if spec is None:
            continue
        a0, a1, b0, b1 = _hangar_rot(layout, u0, u1, v0, v1)
        for y in range(n):
            for x in range(n):
                ua, ub = max(a0, lo_c(x)), min(a1, hi_c(x))
                va, vb = max(b0, lo_c(y)), min(b1, hi_c(y))
                if ub - ua > 1e-6 and vb - va > 1e-6:
                    add({spec: [_ubox(ua, ub, va, vb, h + z0, h + z1)]}, (x, y), "front")

    # 口の枠（口を南に置いた座標。口の升だけに入れる。口が南・東なら手前の絵、北・西なら奥の絵）。z は地面から（単位）
    groups = {}
    mx, my = mouth
    spec = _LARGE_MATS["door_frame"][1 if snow else 0]
    for u0, u1, v0, v1, z0, z1 in HANGAR_DOOR_FRAME:
        a0, a1, b0, b1 = _hangar_rot(layout, u0, u1, v0, v1)
        ua, ub = max(a0, lo_c(mx)), min(a1, hi_c(mx))
        va, vb = max(b0, lo_c(my)), min(b1, hi_c(my))
        if ub - ua > 1e-6 and vb - va > 1e-6:
            groups.setdefault(spec, []).append(_ubox(ua, ub, va, vb, z0, z1))
    add(groups, mouth, "front" if side in ("s", "e") else "back")
    return out


def _hangar_parts(layout, snow):
    """3×3 の格納庫の全部の物: [(物, (x, y), "back" | "front")]。座標は升 (0, 0) の真ん中が原点。口の升の物（車庫の絵）も含む"""
    side = STAND_SIDES[layout]
    mouth = HANGAR_MOUTH[layout]
    n = HANGAR_SIZE
    t = HANGAR_WALL_T / TILE   # 壁の厚み（升）
    p = HANGAR_PAD / TILE      # 隣の升へ延ばす量（升）
    h = HANGAR_H_M * M
    out = []

    def lo(k):  # 升 k の始め（中の境なら隣の升へ延ばす）
        return k - p if k > 0 else k

    def hi(k):
        return k + 1 + p if k < n - 1 else k + 1

    for y in range(n):
        for x in range(n):
            tile = (x, y)
            # 床（屋根の下なので雪の絵も夏の舗装）。中の境は隣の升へ延ばす（口から見える床の継ぎ目に隙間を出さない）
            for ob in _plate_objects(lambda _r, u, v: apron_colour(u, v), lo(x), hi(x), lo(y), hi(y)):
                out.append((ob, tile, "back"))

            def bottom(face):
                return HANGAR_DOOR_M * M if tile == mouth and face == side else 0.0

            # 壁は屋根の板の下まで（屋根の板の縁の面と壁の外の面が同じ面に重なると、ちらつく）
            wt = h - HANGAR_ROOF_T
            walls = {"back": [], "front": []}
            if y == 0:  # 北の壁（東西の端まで通す）
                walls["back"].append(_ubox(lo(x), hi(x), 0, t, bottom("n"), wt))
            if x == 0:  # 西の壁（北・南の壁の間）
                walls["back"].append(_ubox(0, t, t if y == 0 else lo(y), n - t if y == n - 1 else hi(y), bottom("w"), wt))
            if y == n - 1:  # 南の壁（東西の端まで通す）
                walls["front"].append(_ubox(lo(x), hi(x), n - t, n, bottom("s"), wt))
            if x == n - 1:  # 東の壁
                walls["front"].append(_ubox(n - t, n, t if y == 0 else lo(y), n - t if y == n - 1 else hi(y), bottom("e"), wt))
            for layer, geos in walls.items():
                if geos:
                    out.append((mesh_object("hangar_wall", *merge(geos), _large_mat("wall", snow)), tile, layer))
            roof = _ubox(lo(x), hi(x), lo(y), hi(y), h - HANGAR_ROOF_T, h)
            out.append((mesh_object("hangar_roof", *roof, _large_mat("roof", snow)), tile, "front"))
            ribs = []
            for k in range(1, HANGAR_RIBS):  # 筋は口の向きに沿う（隣の升と続く）
                f = k / HANGAR_RIBS
                w = HANGAR_RIB_W / TILE / 2
                if side in ("s", "n"):
                    ribs.append(_ubox(x + f - w, x + f + w, lo(y), hi(y), h, h + HANGAR_RIB_H))
                else:
                    ribs.append(_ubox(lo(x), hi(x), y + f - w, y + f + w, h, h + HANGAR_RIB_H))
            out.append((mesh_object("hangar_rib", *merge(ribs), _large_mat("rib", snow)), tile, "front"))
    out += _hangar_trim_parts(layout, snow, lo, hi, h, h - HANGAR_ROOF_T,
                              lambda tile, face: HANGAR_DOOR_M * M if tile == mouth and face == side else 0.0)
    return out


def _hangar_render(base, layout, snow, tiles, put):
    """3×3 の格納庫を組み、tiles の升ごとに奥と手前の絵を描く。put(x, y, front, path) でセルに置く"""
    clear_models()
    parts = _hangar_parts(layout, snow)
    obs = [ob for ob, _, _ in parts]
    for x, y in tiles:
        for ob in obs:  # 描く升の真ん中を原点（カメラの基準）へ
            ob.location = (-x * TILE, y * TILE, 0.0)
        for front, layer in enumerate(("back", "front")):
            show = [ob for ob, tile, lay in parts if tile == (x, y) and lay == layer]
            name = f"{base}_{'snow_' if snow else ''}r{layout}_{x}_{y}_{layer[0]}"
            put(x, y, front, _depot_render_layer(name, obs, show))


def airport_hangar_sheet(sheet):
    """3×3 の格納庫の建物のシート。列 = 向き * 3 + x、行 = y（奥）・HANGAR_FRONT_ROW + y（手前）、雪は HANGAR_SNOW_ROWS 下。口の升は空"""
    base = os.path.basename(sheet)[:-4]
    with named_materials(None):
        set_anchor(GROUND_CY + BUILDING_DROP)
        cells = {}
        for si, snow in enumerate((False, True)):
            for layout in range(len(STAND_SIDES)):
                if ONLY and f"r{layout}" not in ONLY:
                    continue
                tiles = [(x, y) for y in range(HANGAR_SIZE) for x in range(HANGAR_SIZE) if (x, y) != HANGAR_MOUTH[layout]]

                def put(x, y, front, path, si=si, layout=layout):
                    cells[(si * HANGAR_SNOW_ROWS + front * HANGAR_FRONT_ROW + y, layout * HANGAR_SIZE + x)] = path
                _hangar_render(base, layout, snow, tiles, put)
        clear_models()
        empty = _empty_cell(base)
        for cell in (HANGAR_ICON_CELL, HANGAR_CURSOR_CELL):
            cells[cell] = empty
        make_sheet(cells, 2 * HANGAR_SNOW_ROWS, HANGAR_COLS + 1, sheet)


def airport_hangar_bay_sheet(sheet):
    """3×3 の格納庫の口の升に置く車庫のシート。並びは車庫と同じ（列 = layout 0〜3、行 0・1 = 夏の奥・手前、行 2・3 = 雪）。
    絵は格納庫の口の升の 1 升分（建物は 4 つの向きとも屋根と手前の壁が飛行機の上。pak256 #529）"""
    base = os.path.basename(sheet)[:-4]
    with named_materials(None):
        set_anchor(GROUND_CY + BUILDING_DROP)
        cells = {}
        for si, snow in enumerate((False, True)):
            for layout in range(DEPOT_LAYOUTS):
                if ONLY and f"r{layout}" not in ONLY:
                    continue

                def put(x, y, front, path, si=si, layout=layout):
                    cells[(si * DEPOT_SNOW_ROW + front, layout)] = path
                _hangar_render(base, layout, snow, [HANGAR_MOUTH[layout]], put)
        clear_models()
        empty = _empty_cell(base)
        for cell in (DEPOT_ICON_CELL, DEPOT_CURSOR_CELL):
            cells[cell] = empty
        make_sheet(cells, 2 * DEPOT_SNOW_ROW, DEPOT_LAYOUTS + 1, sheet)
