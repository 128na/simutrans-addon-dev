"""シートの組み立て（線路・道路・トンネル・アイコン）と、入口から呼ぶ run_targets（共通の描画の道具 sheetlib の一部。tools/README.md）。"""
from dataclasses import dataclass, replace
from typing import Callable
import math
import os
import sys

import bmesh
import bpy
import numpy as np
import shared_parts
from mathutils import Vector
import run_checks
from sheet_dims import dim
from sheet_rows import (  # 行の並びの唯一の定義（dat を書く側も同じ物を読む。#302）
    EMBANKMENT_SNOW_ROWS as _EMB_SNOW_ROW,
    PIER_GATE_FRONT_ROW,
    TUNNEL_BROAD,
    TUNNEL_BROAD_ROWS,
    WALL_FRONT_ROW,
    way_snow_rows,
)

from .core import (  # noqa: F401
    ALPHA_THRESHOLD,
    _extent_centre,
    edge_bend,
    CELL,
    CLIP_PAD,
    LAYOUT,
    DIAG_HALF,
    DIAG_OVERFILL,
    FLAT,
    H,
    MiterPath,
    NEAR_AXIS,
    ONLY,
    ORTHO,
    PATH_EXT,
    PX_PER_UNIT,
    SCALE,
    ROAD_PROFILES,
    SNOW_SKIN,
    SRC,
    TILE,
    TRACK_PROFILES,
    TRANSPARENT,
    WORK,
    shared_dir,
    apply_slope,
    arc,
    boolean,
    box,
    baked_walls,
    check_profile_keys,
    clear_models,
    clip_to_tile,
    datum_move,
    make_material,
    material,
    merge,
    mesh_object,
    named_materials,
    near_camera,
    recalc_normals,
    set_anchor,
    setup_scene,
    straight,
    sweep,
)
from .embankment_parts import EMBANKMENT_DIAG_MAT, EMBANKMENT_DIAG_MIRROR_MAT, EMBANKMENT_MAT, align_lattice, clip_poly, paved_top  # noqa: F401
from .track_parts import (  # noqa: F401
    BED_FILLS,
    bed_fill_shape,
    SwitchBranch,
    switch_cut_axes,
    DIAG_BALLAST,
    DIAG_RAIL,
    TRACK_EXTRAS,
    TRACK_PARTS,
    TRACK_SNOW_WEAR_SKIN,
    TRACK_WEAR_SKIN,
)
from .catenary_parts import (  # noqa: F401
    CAT_MAST_FILLS,
    CAT_POLE_TOP,
    CAT_RISE,
    is_catenary,
)
from .wall_parts import (  # noqa: F401
    BASE_H,
    ELEV_BODY_D,
    ELEV_BODY_DIAG_INSET,
    ELEV_BODY_INSET,
    ELEV_STEPS,
    PIER_ACROSS_K,
    PIER_CAP_ACROSS,
    pier_cap_mesh,
    PIER_END_INSET,
    PIER_FOOT,
    PIER_RISE,
    PIER_SIZE,
    PIER_TOP_OVERLAP,
    PIER_GATE_BEAM_D,
    PIER_GATE_BEAM_EMBED,
    PIER_GATE_POST,
    _M_PIER_BEAM,
    _M_PIER_POST,
    WALL_H,
    WALL_U,
    _M_ELEV_BODY,
    _M_PIER,
    PIER_L,
    PIER_W,
    TALL_PAD,
    _M_BASE,
    _M_WALL,
)
from .road_parts import (  # noqa: F401
    _M_CURB,
    CURB_W,
    DIAG_EDGE,
    EDGE_LINE,
    LINE_W,
    CENTER_DASHES_WIDE,
    CENTER_GAP,
    LANE_LINE,
    PAVED_HALF,
    skip_dash_stub,
    EDGE_CURB_CORNER_R,
    EXPWY_WALL_H,
    EXPWY_WALL_U,
    EXPWY_WALL_W,
    ROAD_CUT_Z,
    ROAD_DIAG,
    ROAD_HW,
    ROAD_PARTS,
    ROAD_SNOW_ASPHALT_RECESS,
    ROAD_SNOW_GROUPS,
    ROAD_SNOW_SKIN,
    SNOW_LAYERS,
    STOP_LINE_D,
    STOP_LINE_SPAN,
    EDGE_CORNER_R,
    SWITCH_RUT_ARCS,
    SWITCH_DIAG_EDGES,
    WearPath,
)
from .assemble import (  # noqa: F401
    RoadTile,
    _beyond_prisms,
    DIAG_OPEN_HALF,
    DIAG_OPEN_UNDERCUT,
    _diag_open_cut,
    assemble,
    build_base,
    trim_base_ends,
    build_start_body,
)
from .monorail_parts import monorail_gate_fills
from .road_ex import EX_TEES, center_paths, edge_lines, make_arm
from .cells import (  # noqa: F401
    GROUND_CY,
    ROAD_CY,
    _ground_mask,
    _junction,
    cut_alpha,
    near_frame,
    exits_of,
    load_rgba8,
    make_sheet,
    note_read,
    render_cell,
    render_layers,
    save_empty_cell,
    save_rgba,
    spread_rows,
)


def _heal_snow_edge(path):
    """256 の雪の行き止まりのセル: 雪の板の切り口（影の色）が手前の縁に半画素ぶんのぞき、1 画素おきの点線になる。
    列の一番下の画素が暗く、その上 2 画素が雪なら、すぐ上の色で塗る（形は変えない。AMI #1269）"""
    img = load_rgba8(path).copy()
    lum = img[..., :3].astype(int).sum(axis=2) / 3
    for x in range(img.shape[1]):
        ys = np.nonzero(img[:, x, 3] >= ALPHA_THRESHOLD)[0]  # これ未満は finalize で透過色になる
        if not len(ys):
            continue
        b = ys[-1]
        if b >= 2 and lum[b, x] < 190 and lum[b - 1, x] > 200 and lum[b - 2, x] > 200:
            img[b, x] = img[b - 1, x]
    save_rgba(path, img)


def _heal_deck_edge(img, own, sides):
    """高架・橋の道路の雪のセル（RGBA の img。own は持ち分の真偽）: 閉じた手前の辺（sides。s・e）に同じ床を並べたとき、隣の床に隠れない
    縁の画素を、すぐ上の雪の色で塗った絵を返す（形は変えない）。雪の板と床の側面が半分ずつの画素で、隣の床の奥の縁の 2:1 の段から
    1 列おきにのぞき、雪の上の灰色の点線に見えた（AMI #1314）。塗るのは、隠れる所のすぐ上 SCALE 行の、真上が雪の画素だけ"""
    out = img.copy()
    solid = own & (img[..., 3] >= ALPHA_THRESHOLD)  # これ未満は finalize で透過色になる
    dy, w = CELL // 8, CELL // 4  # 隣のタイルのずれ
    for side in sides:
        cover = np.zeros_like(solid)  # 隣の床が隠す画素
        if side == "s":
            cover[dy:, :-w] = solid[:-dy, w:]
        else:
            cover[dy:, w:] = solid[:-dy, :-w]
        for x in np.nonzero((cover & solid).any(axis=0))[0]:
            top = int(np.argmax(cover[:, x]))
            for y in range(max(top - SCALE, 1), top):
                above, here = (out[y - 1, x, :3].astype(int).sum() / 3, out[y, x, :3].astype(int).sum() / 3)
                if solid[y, x] and solid[y - 1, x] and above > 200 and here < above - 10:
                    out[y, x, :3] = out[y - 1, x, :3]
    return out


def _near_closed(name):
    """直線・坂・分岐・行き止まり・橋の端のセルの、つながらない手前の辺（s・e の文字列）"""
    exits = exits_of(name)
    if name.startswith(("ramp", "start")):  # 名前は橋の伸びる向きだけ。way は反対の辺からつながる
        exits = "ns" if exits in "ns" else "ew"
    return "".join(d for d in "se" if d not in exits)


def _heal_wall_top(path):
    """256 の線路の行き止まりの手前の絵: 端の壁の上の面が半画素しか残らず、外の面が日陰の向きでは 1 画素おきの明るい点線になる。
    列の一番上の画素がすぐ下の 2 画素より明るければ、すぐ下の色で塗る（形は変えない。AMI #1269）。
    架線つきの壁では、架線の部品の上端の数画素も同じ扱いになる"""
    img = load_rgba8(path).copy()
    lum = img[..., :3].astype(int).sum(axis=2) / 3
    for x in range(img.shape[1]):
        ys = np.nonzero(img[:, x, 3] >= ALPHA_THRESHOLD)[0]
        if not len(ys):
            continue
        t = ys[0]
        if t + 2 < img.shape[0] and (img[t + 1:t + 3, x, 3] >= ALPHA_THRESHOLD).all() and lum[t, x] > lum[t + 1, x] + 20 and lum[t, x] > lum[t + 2, x] + 20:
            img[t, x] = img[t + 1, x]
    save_rgba(path, img)


def _thin_asphalt(t, k):
    """256 の雪の絵の路面の板（上面は元と同じ 0、厚み 0.004）"""
    return box(0, 0, -0.002, *t.size, 0.004)


def build_road(paths, lines, slope=None, scale=1.0, clip=True, size=TILE + 4, corners=(), half=None, hw=ROAD_HW,
               sidewalk=True, curb_w=CURB_W, half_over=DIAG_OVERFILL, groups=None, skin=None, datums=FLAT, div=1, ends=False,
               wear_paths=None, prof=None, tall_pad=None, open_paths=(), bands=None):
    """道路を部品（ROAD_PARTS）の組み立てで作る。paths は車道の中心線（複数で分岐・十字）、lines は (path, u)・(path, u, "dash")
    （分岐の口の点線）・(path, u, "cdash")（中央線の破線。区切りはタイルの辺）の白線。路側線でない線には必ず印（"center"・"cdash"・
    "cdash_wide"・"lane"・"stop"）を付ける（印の無い線と "dash" は路側線とみなし、描き分けの edge_line が偽なら引かない）。
    corners は角を丸くする扇形の中心（歩道はタイルの角）、half は斜めのタイルで残す半分を決める経路。
    prof は道路の描き分け（ROAD_PROFILES の値の辞書。groups・skin を使う）。無ければ sidewalk で ROAD_PROFILES の "street"（歩道あり）か
    "expressway"（歩道なし）を引く（blender-poc が登録する名前）。sidewalk=False は歩道・縁石を作らず、タイル全面をアスファルトにする
    （groups・skin を渡すとそちらが優先）。
    wear_paths を渡すと、路面の痛み（group "weathering"）を paths ではなくそちらに沿って作る（交差点の右左折、行き止まりの手前で止める跡）。
    路肩の雪も wear_paths に沿って抜く。bands（無くてよい）は、雪の抜き方は変えずに、走行跡だけを別の経路に描くときの経路。
    open_paths は、路肩の帯（road_parts の shoulder_parts）を抜く経路（RoadTile。無ければ paths）。
    prof の "parts" に group "weathering" の部品があれば、ROAD_PARTS の同じ名前の部品と置き換える（road_parts の wear_band_parts）。
    tall_pad（無くてよい）は assemble に渡す、高さのある部品（壁）をタイルの辺の外へ残す幅"""
    if prof is None:
        prof = ROAD_PROFILES["street" if sidewalk else "expressway"]
    groups = groups or prof["groups"]
    if not prof.get("edge_line", True):
        # 路側線を引かない（#552）。残すのは中央線（"center"・"cdash"・"cdash_wide"）・車線の境（"lane"）・停止線（"stop"）で、
        # ほか（印の無い実線と "dash" の口の点線）は路側線
        lines = [line for line in lines if line[2:] and line[2] != "dash"]
    if prof.get("strip"):
        hw = hw * prof["strip"]["edge"] / EDGE_LINE  # 路肩の雪の抜き幅は、路側線の位置に比例させる（帯は通常の道路の半分の幅）
    tile = RoadTile(paths, lines, corners or (), size if isinstance(size, tuple) else (size, size), hw, curb_w, open_paths,
                    wear_paths or ())
    # 車線の倍率: 斜め（scale が 1 でない）は直線の 1/√2（タイルの辺で直線の車線と同じ点を通る）
    widths = {"road": scale, "lane": 1.0 if scale == 1.0 else DIAG_EDGE}
    skin = dict(prof["skin"], **(skin or {}))
    # 舗装の端（paved_edge）と、その縁石（road_curb）。半幅は車道の型と同じ倍率（斜めは直線の 1/√2）
    paved = PAVED_HALF * (hw / ROAD_HW) * widths["road"] if prof.get("paved_edge") else None
    if prof.get("road_curb"):
        if paved is None:
            raise SystemExit("[road_sheet] road_curb は paved_edge と一緒に使う")
        groups = tuple(groups) + ("edge_curb",)
        if "curb" in skin:  # 雪の絵・色の差し替えは歩道の縁石と同じ
            skin.setdefault("edge_curb", skin["curb"])
    if paved is not None:
        # 雪の絵は路面の板を内で切り、切り口の縦の面（影の色の暗い 1 行になる）を雪の板で隠す（snow_recess と同じ。#360）
        paved = (paved, paved - (ROAD_SNOW_ASPHALT_RECESS if "snow" in groups else 0.0))
    main = groups if wear_paths is None else tuple(g for g in groups if g != "weathering")
    own = {p.name: p for p in prof.get("parts", ()) if p.group == "weathering"}
    parts = tuple(own.get(p.name, p) for p in ROAD_PARTS) + tuple(p for p in prof.get("parts", ()) if p.group != "weathering")
    if "snow" in groups and SCALE > 1:
        # 256 の雪の絵は路面の板を薄くする。厚いと、手前の縁で切り口の縦の面（影の色）が雪の板の下に出て、点線・細い暗い線になる
        # （AMI #1269。128 の絵は変えない）
        parts = tuple(replace(p, shape=_thin_asphalt) if p.name == "asphalt" else p for p in parts)
    obs = assemble(parts, paths, datums, slope, clip, widths, div, main, ends,
                   skin=skin, tile=tile, half=half, half_over=half_over, paved=paved,
                   **({} if tall_pad is None else {"tall_pad": tall_pad}))
    if prof.get("strip"):
        # 側壁（#1089）は、初めから帯の中に立つ形なので切らない
        tall, obs = [ob for ob in obs if ob.get("tall")], [ob for ob in obs if not ob.get("tall")]
        if len(paths) == 1 and len(paths[0]) == 2 and scale == 1.0:
            obs = _cut_to_strip(obs, paths[0], prof["strip"], slope)
        else:
            obs = _keep_strips(obs, paths, prof["strip"], 1.0 if scale == 1.0 else DIAG_EDGE)
        obs += mark_strip_walls(tall, paths)
    if wear_paths is not None and "weathering" in groups:
        # 斜めの直線の走行跡（WearPath.diag）は、斜めのセルと同じ幅の倍率で別に組む
        bands = wear_paths if bands is None else bands
        straight_w = [p for p in bands if not getattr(p, "diag", False)]
        diag_w = [p for p in bands if getattr(p, "diag", False)]
        for ps, wd in ((straight_w, widths), (diag_w, {"road": ROAD_DIAG, "lane": DIAG_EDGE})):
            if ps:
                # 走行跡は舗装の中に置く寸法にする（paved_edge でも削らない）
                obs += assemble(parts, ps, datums, slope, clip, wd, div, ("weathering",), skin=skin, half=half,
                                half_over=half_over)
    return obs


# 高速道路（SIS_E_RG1-1_01S に合わせる）: 白線の位置は一般道と同じで、歩道が無くタイル全面がアスファルト
# 画面で横向きになる斜めに直交する向きの 1 が、画面の縦で何px か（64/√2/10 ≈ 4.5px）
DIAG_PX = 64 * SCALE / math.sqrt(2) / TILE

# 画面で横向きになる斜めの中央線を、半画素（0.5px）ずらす量。線の画面での太さ（LINE_W × DIAG_PX = 0.68px × SCALE）が奇数の画素に収まる
# pak128 は、線の中心を画素の行の中心に置くための半画素。偶数の画素（SCALE が偶数）は行の境に置くので、ずらさない（#261。確かめたのは SCALE 1・2 だけ。3 以上は太さが 0.68px × SCALE で偶奇だけで足りるか未確認）
DIAG_HALF_PX = 0.5 if SCALE % 2 else 0.0
DIAG_CENTER_SHIFT = DIAG_HALF_PX / DIAG_PX

# 斜めの道路の経路をタイルの辺の中点からどれだけ外へ延ばすか（車道・縁石の型と白線）
DIAG_EXT = 8.0

# 高架・橋の道路の基盤を、路面の板（厚み 0.04）の下へ下げる量。上面が路面と同じ高さだと重なって基盤の色が出た（2026-11-14、ゲームで確認）。
# 躯体・桁も同じだけ下げる。道路用の橋脚（pier_sheet の top_drop）も同じ値で上端を合わせる
ROAD_BASE_DROP = 0.05

# 高架の道路の斜めの、壁のある側の床の側面で残す深さ（壁の外の面で。画面で約 2px）
ROAD_DIAG_LIP = 0.22


def _road_diag_cuts(kept, path):
    """高架の道路の斜めの、(基盤, 躯体) から削る形（build_base の extra_cut）。
    床の側面が縦だと、斜めに並べた奥の線の側面が手前の線の路面にかぶる（敷く順で出たり消えたりする。#1140）。
    壁の無い側は線路の高架と同じ切り口（_diag_open_cut）、壁のある側は壁の外の面から ROAD_DIAG_LIP だけ残して下を中心線へ寄せる"""
    base, body = _diag_open_cut(kept, path), _diag_open_cut(kept, path, inset=ELEV_BODY_DIAG_INSET)
    # _diag_open_cut は壁の無い側を削るので、壁のある側を削るには反対の側の壁だけを渡す
    inset = DIAG_OPEN_HALF - (EXPWY_WALL_U + EXPWY_WALL_W) * DIAG_EDGE - DIAG_OPEN_UNDERCUT * ROAD_DIAG_LIP
    for name, other in (("wallL", "wallR"), ("wallR", "wallL")):
        if any(w["pname"] == name for w in kept):
            cut = _diag_open_cut([{"pname": other}], path, inset=inset)
            base += cut
            body += cut
    return base, body


def _paint_road_end_sides(obs):
    """高架の道路の斜めでないセルの、南（画面の左下）の辺の床の切り口を、手前の側面と同じ暗さにする。
    切り口は光が当たって明るく、斜めの薄い床との境で白い三角に見える（#1140）"""
    mat = material("road_elev_end", tuple(0.36 * c for c in _M_BASE[1]))
    for ob in obs:
        if not ob.name.startswith(("base", "elev_body")):
            continue
        ob.data.materials.append(mat)
        for f in ob.data.polygons:
            if f.normal.y < -0.9:
                f.material_index = len(ob.data.materials) - 1


WEAR_BAND_STOP = 4.2  # 帯だけの走行跡（road_parts の wear_band_parts）を交差点の口で止める所（タイルの中心から。停止線 STOP_LINE_D の外の縁）
ELL_RUT_RADIUS = 3.5  # 生活道路の L 字のカーブの轍の、角の丸めの半径（#682）


SNOW_EDGE_H = 0.0125  # 雪の板（路肩の雪 snowbank・まだらの雪 slush）の上面の高さ（road_parts の SNOW_LAYERS の下面 + 厚みの最大）
_ROAD_SNOW_PARTS = tuple(n for n, *_ in SNOW_LAYERS)  # 道路の路肩の雪の部品の名前
SNOW_EDGE_W = 0.15    # 帯の外の縁で、雪の板の切り口を斜めにする幅（_cut_to_strip）
STRIP_WALL = "strip_wall"  # 帯の道路の側壁の部品の group（road_parts の side_wall_parts）


def strip_wall_u(strip):
    """帯の道路の側壁の、帯の中心から壁の内側の面まで（#1089）。帯の縁との間は、通常の道路の側壁とタイルの端との間と同じにする
    （帯の外の縁はタイルの端なので、外の側の壁は通常の道路の壁と同じ位置に立つ）"""
    return strip["half"] - (TILE / 2 - EXPWY_WALL_U)


def mark_strip_walls(tall, paths):
    """帯の道路の側壁に、帯の手前の側か奥の側かの印 near_side を付ける（near_camera が読む）。自分の経路から見た側で決める:
    帯はタイルの中心から寄っているので、T 字・十字をタイルの中心から測ると、内の側の壁の前後が逆になる"""
    for ob in tall:
        if ob.get("pname") in ("wallL", "wallR"):
            path = paths[ob["pi"]]
            d = path[-1] - path[0]
            right = Vector((d.y, -d.x)).dot(NEAR_AXIS.to_2d()) > 0
            ob["near_side"] = right == (ob["pname"] == "wallR")
    return tall


def drop_strip_arm_walls(obs, name, paths):
    """帯の道路の T 字・十字の側壁のうち、腕のある辺の側の壁を消す（#1089）。残るのは T 字の枝の無い辺の壁だけ。
    隣のタイルの帯は手前・奥のどちらの寄せでも入ってくる。両方の寄せを合わせた幅はタイルの幅いっぱいなので、腕の側には、
    どの寄せの路面もふさがない壁の置き場が無い（自分の寄せの分だけ開けると、壁がずれた枝の路面を横切り、短い切れ端が柱のように立った）"""
    for ob in [ob for ob in obs if ob.get("pname") in ("wallL", "wallR")]:
        path = paths[ob["pi"]]
        d = (path[-1] - path[0]).normalized()
        n = Vector((d.y, -d.x)) * (1 if ob["pname"] == "wallR" else -1)  # 経路から壁へ向く向き
        if any(n.dot(Vector(STRIP_ARMS[a])) > 0.5 for a in name):
            obs.remove(ob)
            bpy.data.objects.remove(ob, do_unlink=True)


STRIP_CELLS = ("ns", "ew", "s", "w", "n", "e", "up12", "up9", "up3", "up6", "up2_12", "up2_9", "up2_3", "up2_6")


def strip_jobs(jobs, strip, half, walls=False):
    """road_sheet のセルの一覧から、片側 1 車線の帯（prof["strip"]。side・half・edge）の直線・坂・行き止まりのセルを残し、経路を帯の中心へ寄せる
    （つながりなしの single はそのまま残す）。
    帯の端と路側線の位置は、寄せた経路からの距離（half・edge）。front は手前（カメラ NEAR_AXIS の +x・-y の側）、back は奥の側へ寄せる。
    南北の向きは横が x（+u が東）、東西の向きは横が y（+u が南）。残さない側の路面は build_road が切る（_cut_to_strip）
    walls は側壁の版（#1089）: 行き止まりの経路を、閉じた側の端の壁の内側から始まる元の経路のまま寄せる"""
    sgn = {"front": 1, "back": -1}[strip["side"]]
    shift = half - strip["half"]
    full = {job[0]: job[1][0] for job in jobs.values() if job[0] in ("ns", "ew")}
    out = {}
    for pos, job in jobs.items():
        name, paths, _lines, slope = job[:4]
        if name == "single":
            out[pos] = job
        if name not in STRIP_CELLS:
            continue
        # 行き止まり（s・w・n・e）は、夏の絵が直線と同じ（タイルいっぱいの帯）なので、雪の板の削りも直線と同じ経路にする（半分の経路だと、
        # 経路の先の雪の板が帯の外にずれた黒い塊になる）
        p = full["ns" if name in ("s", "n") else "ew"] if name in ("s", "w", "n", "e") and not walls else paths[0]
        off = Vector((sgn * shift, 0.0)) if abs(p[0].x - p[-1].x) < 1e-6 else Vector((0.0, -sgn * shift))
        moved = [v + off for v in p]
        out[pos] = (name, [moved], [(moved, -strip["edge"]), (moved, strip["edge"])], slope)
    return out


# 帯の道路の、直線でない形（#1088）
STRIP_ARMS = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}


def strip_shift(strip, half):
    """帯の中心の、タイルの中心からのずれ (南北の辺の x, 東西の辺の y)。front は東・南（+x・-y）、back は西・北"""
    sgn = {"front": 1, "back": -1}[strip["side"]]
    return sgn * (half - strip["half"]), -sgn * (half - strip["half"])


def strip_shape_jobs(strip, half):
    """帯の道路の、T 字・十字のセル（位置 → (名前, 経路, 白線, 坂)）。辺を通る点は直線の帯と同じ（strip_shift）。
    カーブは斜めのセル（strip_diag_paths）と同じ絵なので、ここでは作らず、呼ぶ側が斜めのセルを写して使う
    T 字・十字: 南北の帯と東西の帯を重ね、T 字は無い側を本線の帯で止める。交わる所には白線を通さない"""
    cx, cy = strip_shift(strip, half)
    e, reach = strip["edge"], half + PATH_EXT
    corner = Vector((cx, cy))

    def edge(a):
        """腕 a の、タイルの辺の外の点"""
        d = Vector(STRIP_ARMS[a])
        return Vector((cx, d.y * reach)) if a in "ns" else Vector((d.x * reach, cy))

    out = {}

    def lines(arms):
        """腕 arms の白線。交わる四角（帯の中心から ±e）の辺は、腕の無い側だけ引く"""
        segs = []
        w = LINE_W / 2
        for a, d in STRIP_ARMS.items():
            d = Vector(d)
            n = Vector((d.y, -d.x))
            if a in arms:
                end = edge(a)
                segs += [[corner + d * (e - w) + n * (s * e), end + n * (s * e)] for s in (1, -1)]
            else:
                segs.append([corner + d * e - n * (e + w), corner + d * e + n * (e + w)])
        return [(seg, 0.0) for seg in segs]

    for pos, name in (((3, 5), "nse"), ((3, 6), "new"), ((3, 7), "nsw"), ((3, 8), "sew"), ((3, 9), "nsew")):
        ns = [edge("s") if "s" in name else corner, edge("n") if "n" in name else corner]
        ew = [edge("w") if "w" in name else corner, edge("e") if "e" in name else corner]
        out[pos] = (name, [ns, ew], lines(name), None)
    return out


def strip_diag_paths(strip, half):
    """帯の道路の斜めのセルの経路（位置 → (名前, 経路)）。カーブのセルも同じ絵を使う。辺を通る点（#1088）:
    南北の辺は、どの向きも直線の帯と同じ寄せた点。東西の辺は、北西・南東（画面で横）は直線と同じ寄せた点、北東・南西（画面で縦）は
    反対の側へ寄せた点（front なら back の東西の直線の点）。車は北東・南西へ曲がると帯の寄せの反対の側へ移るので、東西の側を反対の
    道路の直線で受けると、車線と帯がつながる。どちらも階段は 1 本の直線に並び、直線との境に段差が出ない"""
    out = {}
    cx, cy = strip_shift(strip, half)
    for pos, a, b, k in (((2, 0), "s", "w", -1), ((2, 1), "n", "w", 1), ((2, 2), "n", "e", -1), ((2, 3), "s", "e", 1)):
        pa = Vector((cx, STRIP_ARMS[a][1] * half))
        pb = Vector((STRIP_ARMS[b][0] * half, cy * k))
        out[pos] = (f"diag_{a}{b}", straight(pa, pb, ext=DIAG_EXT))
    return out


def _keep_strips(obs, paths, strip, k=1.0):
    """道路の部品から、帯（経路 paths から横に half × k）の中だけを残す（直線でない形。直線は _cut_to_strip）。
    雪の板の切り口は、_cut_to_strip と同じく外へ幅 SNOW_EDGE_W の斜面にする"""
    h, big = strip["half"] * k, 20.0
    square = [(-h, -big), (h, -big), (h, big), (-h, big)]
    w, H = SNOW_EDGE_W, SNOW_EDGE_H
    sloped = [(-h - w, -big), (h + w, -big), (h + w, 0.0), (h, H), (h, big), (-h, big), (-h, H), (-h - w, 0.0)]
    cutters = {}
    for snow, profile in ((False, square), (True, sloped)):
        # 十字・T 字の 2 本の帯は型が重なるので、1 本ずつ外を削らずに、重なったまま use_self で残す
        cut = mesh_object("stripkeep", *merge([sweep(p, profile) for p in paths]), material(*_M_BASE))
        recalc_normals(cut)
        cut.hide_render = True
        cutters[snow] = cut
    for ob in list(obs):
        snow = ob.get("pname", "") in _ROAD_SNOW_PARTS
        boolean(ob, cutters[snow], op="INTERSECT", use_self=len(paths) > 1)
        if not ob.data.polygons:
            obs.remove(ob)
            bpy.data.objects.remove(ob, do_unlink=True)
    for cut in cutters.values():
        bpy.data.objects.remove(cut, do_unlink=True)
    return obs


def _cut_to_strip(obs, path, strip, slope=None):
    """道路の部品（板・白線）から、帯（path の中心から横に half）の外を削る。残るのは帯の中だけ。slope（坂のセル）があれば、型の頂点も同じ坂で傾ける
    （雪の板の切り口の斜面が、傾いた板の上面に合うように）"""
    ns = abs(path[0].x - path[-1].x) < 1e-6
    c = path[0].x if ns else path[0].y
    h, big = strip["half"], 20.0

    def prism(sign, slant):
        """帯の外（横に h より外）の型。slant があれば、板の切り口を幅 slant の斜面にする（薄い雪の板の切り口の縦の面が、
        手前の辺で影の色の点線に見えるため。斜面なら上を向いて明るく見える。板の高さは SNOW_EDGE_H 以下）"""
        w, H = slant, SNOW_EDGE_H
        poly = [(h, big), (h + big, big), (h + big, -big), (h + w, -big), (h + w, 0.0), (h, H)] if slant else \
            [(h, big), (h + big, big), (h + big, -big), (h, -big)]  # 高さも大きく取る（坂のセルは板が傾いて高い所にある）
        # 断面を、タイルの外（±big）と辺の上（±TILE/2）の 4 つに置く。坂の高さはタイルの外で辺の高さのまま平ら（apply_slope）なので、
        # 辺の上に断面があれば、型の面が板と同じ折れ方になる
        stations = (-big, -TILE / 2, TILE / 2, big)
        verts = []
        for end in stations:
            for u, z in poly:
                lat = c + sign * u
                x, y = (lat, end) if ns else (end, lat)
                cx, cy = max(-TILE / 2, min(TILE / 2, x)), max(-TILE / 2, min(TILE / 2, y))
                verts.append(Vector((x, y, z + (slope(cx, cy) if slope else 0.0))))
        n = len(poly)
        faces = [tuple(range(n)), tuple(range(len(stations) * n - 1, (len(stations) - 1) * n - 1, -1))]
        for k in range(len(stations) - 1):
            faces += [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for i in range(n)]
        cut = mesh_object("stripcut", verts, faces, material(*_M_BASE))
        recalc_normals(cut)
        return cut
    cutters = {(sign, slant): prism(sign, slant) for sign in (1, -1) for slant in (0.0, SNOW_EDGE_W)}
    for ob in list(obs):
        slant = SNOW_EDGE_W if ob.get("pname", "") in _ROAD_SNOW_PARTS else 0.0
        for sign in (1, -1):
            boolean(ob, cutters[(sign, slant)], use_self=False)
        if not ob.data.polygons:
            obs.remove(ob)
            bpy.data.objects.remove(ob, do_unlink=True)
    for cut in cutters.values():
        bpy.data.objects.remove(cut, do_unlink=True)
    return obs


def road_sheet(style="street"):
    """道路のシート（中身は _road_sheet）。描くあいだだけ、描き分けの "mat_skin"（無くてよい）で材質を名前で差し替える（core の named_materials）"""
    check_profile_keys()
    with named_materials(ROAD_PROFILES[style].get("mat_skin")):
        _road_sheet(style)


def _road_sheet(style="street"):
    """道路のシート。style は ROAD_PROFILES の名前。プロファイルのキーのうち、無くてよいもの:
    snow_skin: 雪の絵の材質の差し替え（部品の名前 → 材質）。ROAD_SNOW_SKIN（歩道・縁石と路肩の雪 snowbank）に重ねる。坑口（tunnel_sheet）も使う
    mat_skin: 材質の名前（material() に渡す名前）→ 材質を返す関数。壁・基盤・躯体・橋脚など、部品の名前の skin で届かない材質を替える
        （road_sheet が core の named_materials で入れる。坑口も使う）
    lane_line・paved_edge・road_curb と center の "double": 片側 2 車線の形（tools/README.md の「片側 2 車線の道路の形」。#525）
    center: 中央線の種類。"solid"（実線。既定）・"dash"（破線。区切りはタイルの辺。tile_dashes）・"dash_wide"（広い破線。#257）・None（中央線なし）
    edge_line: 偽なら路側線を引かない（直線・曲がり・斜め・分岐の口の点線・角の円弧・坑口・アイコンの全部。#552）。既定は真
    switches: 真なら分岐の絵（OTRP の switch 画像。dat の image[nse1]〜image[nsew2]）を行 2・3 の列 10〜14 に描く（シートは 15 列）。
        expressway（歩道なし）の道路だけ。絵の中身は下の switch_lines
    priority_cross: 真なら十字の分岐の絵（nsew1・nsew2。固定の道具・詳細ダイアログでだけ選べる）を、優先道路のある十字にする
        （nsew1 は南北が優先、nsew2 は東西が優先。下の priority_lines）。無ければ、nsew1 は南北の中央線と点線、nsew2 は線なし
    open_cross: 真なら通常の十字（nsew）を、交差点の中に白線を通さない開いた十字にする
        （どちらも優先道路に見せない）。無ければ、東西の中央線と両側の点線（高速道路の十字の作り）
    strip: 片側 1 車線の帯の道路（AMI #802）。{side: "front"|"back", half: 帯の半幅, edge: 路側線の位置（帯の中心から）}。経路を帯の中心へ寄せ
        （strip_jobs）、帯の外の路面と雪の板を削る（_cut_to_strip）。走行跡は描かない。カーブ・T 字・十字・斜めは strip_shape_jobs・strip_diag_paths
        （#1088）。分岐の絵・近い斜めは描かない。側壁の way-object（#1089）は、walls・wall_sheet・wall_only と一緒に、"parts" に
        side_wall_parts(STRIP_WALL, strip_wall_u(strip)) を足し、"groups" に STRIP_WALL を入れる。側壁は帯の両側に立ち、手前・奥は
        自分の経路から見た側で決める（mark_strip_walls）。T 字・十字は、枝の無い辺の壁だけを残す（drop_strip_arm_walls）
    open_tee: 真なら通常の T字を、開いた十字と同じ見た目にする（交差点の中の線は枝の無い側の実線だけ。open_cross が要る。#525）
    corner_arcs: 真なら分岐の絵（T字・十字・1・2・優先道路の十字）で、隣り合う腕の路側線を角で円弧（EDGE_CORNER_R）でつなぐ
    switch_diag: 真なら switch_ruts の轍の枝を、カーブでなく斜めの直線にする（線路の diag_curves と同じ。高速道路だけ。#205）
    curve: expressway（歩道なし）の道路で、カーブのセル（行 2 の列 5〜8）を描く形（#259）。"arc" は 4 分の 1 の円弧（路面軌道と同じ。
        タイルの角を中心に半径がタイルの半分）、"ell" は 2 辺の中点から中心まで直線で来て、中心で直角に折れる L 字（MiterPath）。
        無ければ描かず、dat の image[sw] などは斜めのセルを指す（高速道路・幹線道路。壁・基盤・高架・橋は、この版では持たない）
    ex_switches: 真なら分岐の追加画像（ex 画像。Y字分岐を行 0、三方分岐を行 1 の列 10〜13。#210）の白線と轍を描く（road_ex.py。
        expressway と switches が真のプロファイルが前提。シートの幅 15 列と T字・十字の白線の部品を使う）。
        経路は元の T字・十字と同じ。腕の形は curve（"arc" は円弧、"ell" は T字・十字の白線、無ければ斜めの直線）に合わせる
    switch_ruts: 真なら T字の分岐の絵の 1・2 を、どちらも「1」と同じ T字の白線にし、走行跡（轍）を直進と右左折のカーブ 1 本だけにする
        （カーブは下の SWITCH_RUT_ARCS）。1 と 2 の違いは轍だけ
    drive_left: priority_cross の停止線の通行の側。真（既定）なら左側通行、偽なら右側通行（停止線が進入する車線の反対の半分へ移る）
    以下は壁を way-object に分ける版（AMI の道路の壁・高架・橋。ADR 0003）で使う。線路の track_sheet の同じ名前のキーと同じ意味:
    wall_sheet: 壁を way の絵に焼き込まず、この名前の way-object のシートに分ける（奥の絵 4 行 → 手前の絵 4 行。雪の行は無い）
    write_walls: 偽なら壁を way の絵から分けるが、壁のシートは書かない（高架・橋。壁は地上と同じ way-object を重ねる）
    wall_only: way のシートを書かず、壁のシートだけを書く（雪の絵も描かない）
    elev_body: 基盤の下に躯体を足す（深さ body_d、壁のある側は壁の外の面から body_inset 内で止める、材質 body_mat。
        既定は高架の ELEV_BODY_D・ELEV_BODY_INSET・_M_ELEV_BODY。橋の桁は body_inset=0 と桁の材質）
    curve_cells: カーブのセル（2, 5〜8）も斜めの形で描き、タイルの半分で切らない（壁の無い側をタイルの端まで。地上の基盤の版・高架）
    snow_recess: 真なら雪の絵だけ、路面の板（asphalt）を壁の外の面より ROAD_SNOW_ASPHALT_RECESS 内で切り、切り口を路肩の雪の板で隠す
        （AMI の道路の地上の基盤の版。#360）
    lower と solid を両方持つ橋は、平らなセルだけ持ち分を下へ広げる（端の坂と坂から始まる端は広げない。track_sheet と同じ）"""
    prof = ROAD_PROFILES[style]
    if prof.get("bake_walls"):
        prof = baked_walls(prof)
    expwy = prof.get("expressway", False)
    prefix, groups = prof["prefix"], prof["groups"]
    half = TILE / 2
    N, S, E, W, O = (0, half), (0, -half), (half, 0), (-half, 0), (0, 0)
    arc_sw = arc((-half, -half), 0, 90)
    arc_nw = arc((-half, half), -90, 0)
    arc_ne = arc((half, half), 180, 270)
    arc_se = arc((half, -half), 90, 180)
    sn, we = straight(S, N), straight(W, E)
    center_kind = prof.get("center", "solid")
    if center_kind not in ("solid", "double", "dash", "dash_wide", None):
        raise SystemExit(f"[road_sheet] {style}: center は solid・double・dash・dash_wide・None のどれか: {center_kind}")
    lane_line = prof.get("lane_line", False)
    if (prof.get("paved_edge") or prof.get("road_curb")) and (walls_ := prof.get("walls")):
        raise SystemExit(f"[road_sheet] {style}: paved_edge・road_curb は壁の無い地上の道路だけ（walls={walls_}）")
    # 形を作っていない組み合わせは、崩れた絵を出さずに止める（#525）
    if (prof.get("paved_edge") or prof.get("road_curb")) and not expwy:
        raise SystemExit(f"[road_sheet] {style}: paved_edge・road_curb は expressway の描き分けだけ")
    if (center_kind == "double" or lane_line or prof.get("paved_edge")) and (
            prof.get("switch_diag") or prof.get("ex_switches")):
        raise SystemExit(f"[road_sheet] {style}: double・lane_line・paved_edge は switch_diag・ex_switches を false にする")
    if prof.get("open_tee") and not (expwy and prof.get("open_cross")):
        raise SystemExit(f"[road_sheet] {style}: open_tee は expressway で open_cross の描き分けだけ")
    if lane_line and prof.get("curve"):
        raise SystemExit(f"[road_sheet] {style}: lane_line は curve の無い描き分けだけ（曲がりの破線は未対応）")

    def center(p, u=0.0, k=1.0):
        """中央線（無しなら空）。破線は区切りをタイルの辺にそろえる。広い破線（dash_wide。高速道路。線が長くすき間も広い。CENTER_DASHES_WIDE・CENTER_DASH_FRAC_WIDE）"""
        # lane_line なら、中央線の両側に車線の境の破線も引く（#525）。k は横の距離の倍率（斜めのセル）
        lanes = [(p, u + s * LANE_LINE * k, "lane") for s in (-1, 1)] if lane_line else []
        if center_kind is None:
            return lanes
        if center_kind == "double":
            return [(p, u - CENTER_GAP * k, "center"), (p, u + CENTER_GAP * k, "center")] + lanes
        if center_kind == "dash_wide":
            return [(p, u, "cdash_wide")] + lanes
        return ([(p, u, "cdash")] if center_kind == "dash" else [(p, u, "center")]) + lanes

    both = lambda p: [(p, -EDGE_LINE)] + center(p) + [(p, EDGE_LINE)]  # 両側の白線と中央線
    # 行き止まり: 車道は奥の歩道の手前（両脇の歩道と同じ幅を残す）まで
    end = lambda d: [-Vector(d).normalized() * ROAD_HW, Vector(d) * 1.12]
    sides = lambda p: [(p, -EDGE_LINE), (p, EDGE_LINE)]
    drive_left = prof.get("drive_left", True)
    # 十字の形で描く分岐の絵の名前 → 形の元の名前（持ち分・壁の選び方・走行跡は十字と同じにする）

    corner_r = EDGE_CORNER_R if prof.get("corner_arcs") else 0.0
    E_ = EDGE_LINE
    reach = half + PATH_EXT  # 腕の白線をタイルの辺の外まで延ばす

    def arm_edge(a, s):
        """腕 a（タイルの中心から見た単位ベクトル）の、s の側（a に直角な単位ベクトル）の路側線。角の円弧の端からタイルの辺の外まで"""
        a, s = Vector(a), Vector(s)
        return ([a * (E_ + corner_r) + s * E_, a * reach + s * E_], 0.0)

    def corner_arc(a, b, n=12):
        """腕 a と腕 b（隣り合う 2 本）のあいだの角の路側線（4 分の 1 の円弧）。corner_r が 0 なら無し"""
        if not corner_r:
            return []
        a, b = Vector(a), Vector(b)
        c = (a + b) * (E_ + corner_r)
        pts = [c - a * corner_r * math.cos(t) - b * corner_r * math.sin(t)
               for t in (math.pi / 2 * i / n for i in range(n + 1))]
        # t=0 で c - a r = b(E+r) + a E（腕 b の、a の側の路側線の端）、t=π/2 で a(E+r) + b E（腕 a の、b の側の路側線の端）
        return [(pts, 0.0)]

    def corner(a, b):
        """角の円弧と、その両側の腕の路側線"""
        return corner_arc(a, b) + [arm_edge(a, b), arm_edge(b, a)]

    def mouth_dash(m, s):
        """道路（軸 m）の s の側の路側線のうち、s の向きの腕の口を渡る点線（口の幅 = その腕の両側の路側線のあいだ）"""
        m, s = Vector(m), Vector(s)
        return ([s * E_ - m * E_, s * E_ + m * E_], 0.0, "dash")

    def arm_center(a, start=None):
        """腕 a の中央線。start（タイルの中心からの距離）からタイルの辺の外まで。始まりを省いた破線は、短い切れ端を除く（skip_dash_stub）"""
        a = Vector(a)
        d = E_ + corner_r if start is None else start
        if start is None and center_kind == "dash":
            d = skip_dash_stub(d)
        return center([a * d, a * reach])

    AX = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}

    def priority_lines(main):
        """優先道路のある十字の白線。main は優先道路の向き（"ns" か "ew"）。優先道路は中央線を交差点の中も通し、路側線は
        交差点の口を点線で渡す（高速道路の十字の点線と同じ）。従道路は、2 つの口の進入する車線（半分）に停止線を引き、
        中央線を停止線からタイルの辺まで引く。停止線の位置・幅は STOP_LINE_*（road_parts）"""
        p, cross_dirs = (sn, ((1, 0), (-1, 0))) if main == "ns" else (we, ((0, 1), (0, -1)))
        if prof.get("corner_arcs"):
            # 優先道路の路側線は、角の円弧の端までを実線、口を点線にする。従道路の路側線は円弧で優先道路の路側線へつなぐ
            m = Vector((0, 1)) if main == "ns" else Vector((1, 0))
            out = center(p)
            for a in cross_dirs:
                out += [mouth_dash(m, a)] + corner(a, m) + corner(a, -m)
        else:
            out = center(p) + [(p, -EDGE_LINE, "dash"), (p, EDGE_LINE, "dash")]
        for a in cross_dirs:
            a = Vector(a)
            d = -a  # 口から交差点へ進入する向き
            side = Vector((-d.y, d.x))  # 進入する向きの左。左側通行では進入する車線の側
            if not drive_left:
                side = -side
            c = a * STOP_LINE_D
            out.append(([c, c + side * STOP_LINE_SPAN], 0.0, "stop"))
            out += center([c, a * (half + PATH_EXT)])
        return out
    NE_, NW_, SE_, SW_ = (half, half), (-half, half), (half, -half), (-half, -half)
    jobs = {
        # セル位置は線路と同じ（行, 列）。最後の要素は歩道の角を丸くするタイルの角
        (0, 2): ("ns", [sn], both(sn), None),
        (0, 3): ("ew", [we], both(we), None),
        (0, 5): ("s", [end(S)], sides(end(S)), None),
        (0, 6): ("w", [end(W)], sides(end(W)), None),
        (0, 7): ("n", [end(N)], sides(end(N)), None),
        (0, 8): ("e", [end(E)], sides(end(E)), None),
        # 単独のタイル（どこにもつながらない）は SIS と同じく十字と同じ形
        (0, 9): ("single", [sn, we], [], None, (NE_, NW_, SE_, SW_)),
        (1, 0): ("up12", [sn], both(sn), lambda x, y: H * (y + half) / TILE),
        (1, 1): ("up9", [we], both(we), lambda x, y: H * (half - x) / TILE),
        (1, 2): ("up3", [sn], both(sn), lambda x, y: H * (half - y) / TILE),
        (1, 3): ("up6", [we], both(we), lambda x, y: H * (x + half) / TILE),
        (1, 5): ("up2_12", [sn], both(sn), lambda x, y: 2 * H * (y + half) / TILE),
        (1, 6): ("up2_9", [we], both(we), lambda x, y: 2 * H * (half - x) / TILE),
        (1, 7): ("up2_3", [sn], both(sn), lambda x, y: 2 * H * (half - y) / TILE),
        (1, 8): ("up2_6", [we], both(we), lambda x, y: 2 * H * (x + half) / TILE),
        (2, 5): ("curve_sw", [arc_sw], both(arc_sw), None),
        (2, 6): ("curve_nw", [arc_nw], both(arc_nw), None),
        (2, 7): ("curve_ne", [arc_ne], both(arc_ne), None),
        (2, 8): ("curve_se", [arc_se], both(arc_se), None),
        # 分岐: 直線の中央線と、枝の無い側の白線だけを引く
        (3, 5): ("nse", [sn, straight(O, E)], [(sn, 0.0, "center"), (sn, -EDGE_LINE)], None, (NE_, SE_)),
        (3, 6): ("new", [we, straight(O, N)], [(we, 0.0, "center"), (we, EDGE_LINE)], None, (NE_, NW_)),
        (3, 7): ("nsw", [sn, straight(O, W)], [(sn, 0.0, "center"), (sn, EDGE_LINE)], None, (NW_, SW_)),
        (3, 8): ("sew", [we, straight(O, S)], [(we, 0.0, "center"), (we, -EDGE_LINE)], None, (SE_, SW_)),
        (3, 9): ("nsew", [sn, we], [], None, (NE_, NW_, SE_, SW_)),
    }
    if expwy:
        # 高速道路: 行き止まりも直線と同じ絵。分岐は枝の側の路側線を点線にする
        # （経路の右が +u。南→北の経路は +u が東、西→東の経路は +u が南）。
        # 十字と単独のタイルは東西の中央線と両側の点線。カーブは dat で斜めの絵を使う（SIS と同じ）ので描かない
        dash = lambda p, u: (p, u, "dash")
        cross = center(we) + [dash(we, -EDGE_LINE), dash(we, EDGE_LINE)]
        # T字: (本線, 枝の無い側の路側線の横位置, 枝の側)。経路の右が +u（南→北は +u が東、西→東は +u が南）
        tees = {"nse": (sn, -EDGE_LINE, EDGE_LINE), "new": (we, EDGE_LINE, -EDGE_LINE),
                "nsw": (sn, EDGE_LINE, -EDGE_LINE), "sew": (we, -EDGE_LINE, EDGE_LINE)}
        tee = lambda n: center(tees[n][0]) + [(tees[n][0], tees[n][1]), dash(tees[n][0], tees[n][2])]
        # 枝の向きと、本線の軸（T字の名前 → (枝, 本線の軸)）
        tee_axes = {"nse": ("e", "n"), "new": ("n", "e"), "nsw": ("w", "n"), "sew": ("s", "e")}

        def tee_lines(n, mouth=True):
            """corner_arcs の T字の白線: 本線の中央線と、枝の無い側の実線（通り抜ける道路の路側線はそのまま）。枝の側は、
            本線の路側線を角の円弧の端まで実線にし、円弧で枝の路側線へつなぐ。mouth なら枝の口を点線で渡す（通常の T字）、
            偽なら渡さない（「1」の渡り口。枝の先はすぐ隣の道路）"""
            b, m = (Vector(AX[k]) for k in tee_axes[n])
            out = center(tees[n][0]) + [(tees[n][0], tees[n][1])] + corner(b, m) + corner(b, -m)
            return out + ([mouth_dash(m, b)] if mouth else [])
        if prof.get("corner_arcs"):
            tee = tee_lines
        if prof.get("open_cross"):
            # 開いた十字（2026-11-19、ユーザーの決定）: 交差点の中に走行車線を横切る白線を引かない（どちらも優先道路に見せない）。
            # 腕の路側線は角まで（corner_arcs なら円弧でつなぐ）、中央線は腕の口まで
            cross = []
            for a, b in (("n", "e"), ("e", "s"), ("s", "w"), ("w", "n")):
                cross += corner(AX[a], AX[b])
            for a in "nesw":
                cross += arm_center(AX[a])
        if prof.get("open_tee"):
            def tee(n):
                """開いた十字と同じ見た目の T字（#525）: 枝の無い側の実線、2 つの角の路側線、3 本の腕の口までの中央線（と車線の線）"""
                branch, main = tee_axes[n]
                back = {"n": "s", "s": "n", "e": "w", "w": "e"}[main]
                out = [(tees[n][0], tees[n][1])] + corner(AX[branch], AX[main]) + corner(AX[branch], AX[back])
                for a in (branch, main, back):
                    out += arm_center(AX[a])
                return out
        jobs.update({
            (0, 5): ("s", [sn], both(sn), None),
            (0, 6): ("w", [we], both(we), None),
            (0, 7): ("n", [sn], both(sn), None),
            (0, 8): ("e", [we], both(we), None),
            (0, 9): ("single", [sn, we], cross, None),
            (3, 5): ("nse", [sn], tee("nse"), None),
            (3, 6): ("new", [we], tee("new"), None),
            (3, 7): ("nsw", [sn], tee("nsw"), None),
            (3, 8): ("sew", [we], tee("sew"), None),
            (3, 9): ("nsew", [sn, we], cross, None),
        })
        for pos in ((2, 5), (2, 6), (2, 7), (2, 8)):
            del jobs[pos]
        curve_kind = prof.get("curve")
        if curve_kind not in (None, "arc", "ell"):
            raise SystemExit(f"[road_sheet] {style}: curve は arc・ell・None のどれか: {curve_kind}")
        if curve_kind == "arc":
            curve_paths = {"curve_sw": arc_sw, "curve_nw": arc_nw, "curve_ne": arc_ne, "curve_se": arc_se}
        elif curve_kind == "ell":
            # L 字: 2 辺の中点から中心まで直線で来て、中心で直角に折れる。辺の外へは円弧・直線と同じ PATH_EXT だけ延ばす
            def ell_path(a, b):
                a, b = Vector(a), Vector(b)
                return MiterPath([a + a.normalized() * PATH_EXT, Vector((0, 0)), b + b.normalized() * PATH_EXT])
            curve_paths = {"curve_sw": ell_path(S, W), "curve_nw": ell_path(N, W), "curve_ne": ell_path(N, E),
                           "curve_se": ell_path(S, E)}
        else:
            curve_paths = {}
        for (pos, (cname_, path_)) in zip(((2, 5), (2, 6), (2, 7), (2, 8)), curve_paths.items()):
            jobs[pos] = (cname_, [path_], both(path_), None)
        if prof.get("switches"):
            # 分岐の絵（OTRP の switch 画像）。行 2 の列 10〜14 が「1」（本体の nw=false）、行 3 が「2」（nw=true）。並びは nse・new・nsw・sew・nsew
            # （線路の track_sheet と同じ）。道路の自動選択（本体の weg_t::select_switch_road_image）は、T字の枝の側の隣も T字（sew は十字も）で、
            # 本線の両隣が分岐でないときに「1」を選ぶ。道路を 2 本隣り合わせに並べて渡り口でつないだ形で、枝の先はすぐ隣の道路。
            #   1: 渡り口。枝の側の路側線を描かない（隣の道路とのあいだを開ける）。十字の 1 は南北を優先（南北の中央線を通し、東西の口を点線）
            #   2: 優先の無い交差点（固定の道具で選んだときだけ出る）。交差点の中の中央線と、枝の側の路側線を描かない。十字の 2 は線なし
            #   （switch_ruts・priority_cross で下のとおり置き換える）
            switch_lines = {
                "nse": ([(sn, -EDGE_LINE)] + center(sn), [(sn, -EDGE_LINE)]),  # corner_arcs なら下で置き換える
                "new": ([(we, EDGE_LINE)] + center(we), [(we, EDGE_LINE)]),
                "nsw": ([(sn, EDGE_LINE)] + center(sn), [(sn, EDGE_LINE)]),
                "sew": ([(we, -EDGE_LINE)] + center(we), [(we, -EDGE_LINE)]),
                "nsew": (center(sn) + [dash(sn, -EDGE_LINE), dash(sn, EDGE_LINE)], []),
            }
            if prof.get("corner_arcs"):
                for base_name in ("nse", "new", "nsw", "sew"):
                    switch_lines[base_name] = (tee_lines(base_name, mouth=False), switch_lines[base_name][1])
            if prof.get("switch_diag"):
                # 斜めにつながる枝（高速道路。#205）: 轍だけでなく枝の側の路側線も、角の円弧でなく斜めの直線にする。
                # 1 と 2 は枝の曲がる角が違うので白線も違う（SWITCH_RUT_ARCS の角）。斜めの路側線は斜めのセルと同じ位置（経路から
                # EDGE_LINE / √2。タイルの辺で直線の路側線と同じ点を通る）。本線の枝の側の路側線は斜めの内側の線とぶつかる所までで折れ、
                # 内側の線で枝の口の辺へ向かう。外側の線は本線の辺の端から枝の口の辺へ。中央線は本線だけ
                def diag_tee_lines(n, corner):
                    ea, eb = SWITCH_DIAG_EDGES[corner]
                    main_axis = "ns" if n in ("nse", "nsw") else "ew"
                    if ea not in main_axis:
                        ea, eb = eb, ea
                    a, b = Vector(AX[ea]), Vector(AX[eb])  # a: 本線の端の向き、b: 枝の向き
                    ext = lambda p0, p1: p1 + (p1 - p0).normalized() * PATH_EXT
                    mid = a * (half - 2 * E_) + b * E_  # 本線の枝の側の路側線が斜めの内側の線とぶつかる点
                    mouth = b * half - a * E_
                    far = -a * reach + b * E_
                    out = center(tees[n][0]) + [(tees[n][0], tees[n][1])]
                    out.append(([far, mid, ext(mid, mouth)], 0.0))
                    o0, o1 = a * half + b * E_, b * half + a * E_
                    out.append(([o0 + (o0 - o1).normalized() * PATH_EXT, ext(o0, o1)], 0.0))
                    return out
                for base_name in ("nse", "new", "nsw", "sew"):
                    switch_lines[base_name] = tuple(diag_tee_lines(base_name, SWITCH_RUT_ARCS[base_name + k]) for k in "12")
            elif prof.get("switch_ruts"):
                # T字の 1・2 はどちらも「1」の白線（枝の無い側は実線、渡り口の点線なし）。違いは轍（走行跡）だけ（下の wear）
                for base_name in ("nse", "new", "nsw", "sew"):
                    switch_lines[base_name] = (switch_lines[base_name][0], switch_lines[base_name][0])
            if prof.get("priority_cross"):
                # 十字の分岐の絵は優先道路のある十字（2026-11-19、ユーザーの決定）。自動では出ず、固定の道具・詳細ダイアログでだけ選ぶ。
                # 本体の選択肢（feature/switch-image-override の gui/ground_info.cc）は、値 1「十字（左右が直進）」が nsew2、
                # 値 2「十字（上下が直進）」が nsew1。nsew1 は南北、nsew2 は東西を優先する（前からの nsew1 の南北優先に合わせた）
                switch_lines["nsew"] = (priority_lines("ns"), priority_lines("ew"))
            for col, (base_name, (lines1, lines2)) in enumerate(switch_lines.items()):
                paths = [sn, we] if base_name == "nsew" else [sn if "ns" in base_name else we]
                jobs[(2, 10 + col)] = (f"{base_name}1", paths, lines1, None)
                jobs[(3, 10 + col)] = (f"{base_name}2", paths, lines2, None)
    if expwy and prof.get("paved_edge"):
        # 舗装の端がある道路は、分岐・分岐の絵の路面を枝の経路まで作る（本線だけだと、枝の舗装が舗装の端で切れる。#525）
        branched = {"nse": [sn, straight(O, E)], "new": [we, straight(O, N)], "nsw": [sn, straight(O, W)],
                    "sew": [we, straight(O, S)]}
        for pos_, job in list(jobs.items()):
            base_name = job[0].rstrip("12")
            if base_name in branched:
                jobs[pos_] = (job[0], branched[base_name], *job[2:])
    if prof.get("road_curb") and EDGE_CURB_CORNER_R > 0:
        # 縁石の角を丸める（#552）: T字は枝の側の 2 つ、十字と単独のタイルは 4 つ。分岐の絵（1・2）も元の形と同じ。
        # 扇形の中心は、舗装の端から半径の分だけ角の側。タイルの辺を超える半径は、隣のタイルの舗装の端とつながらない
        c = PAVED_HALF + EDGE_CURB_CORNER_R
        if c > half + 1e-6:
            raise SystemExit(f"[road_sheet] {style}: road.edge_curb_corner_r はタイルの半幅 - road.paved_half まで")
        if c > half - 1e-6:
            c = half
        ne, nw, se, sw = (c, c), (-c, c), (c, -c), (-c, -c)
        # 角を抜く順（西→東、南→北）は pak256 の差し替えと同じにする（順が違うと、雪の絵の画素がわずかに変わる）
        round_at = {"nse": (se, ne), "new": (nw, ne), "nsw": (sw, nw), "sew": (sw, se),
                    "nsew": (sw, nw, se, ne), "single": (sw, nw, se, ne)}
        for pos_, job in list(jobs.items()):
            base_name = job[0].rstrip("12")
            if base_name in round_at:
                jobs[pos_] = (*job[:4], round_at[base_name])
    walls = prof.get("walls")
    wall_sheet, write_walls, wall_only =prof.get("wall_sheet"), prof.get("write_walls", True), prof.get("wall_only", False)
    if walls:
        # 側壁の版: 分岐は枝の経路も通す（壁を枝の口で開ける。白線はそのまま）。行き止まりは、閉じた側の辺の手前に端の壁を立てる
        # （経路の始点を壁の内側に置く。端の壁は経路の始点の奥に立つ）
        jobs.update({
            (3, 5): ("nse", [sn, straight(O, E)], jobs[(3, 5)][2], None),
            (3, 6): ("new", [we, straight(O, N)], jobs[(3, 6)][2], None),
            (3, 7): ("nsw", [sn, straight(O, W)], jobs[(3, 7)][2], None),
            (3, 8): ("sew", [we, straight(O, S)], jobs[(3, 8)][2], None),
        })
        if wall_sheet or prof.get("bake_walls"):
            # 壁を way-object に分ける版と、壁を焼き込む版（bake_walls。#1832）の分岐の絵も、元の T字・十字と同じ経路（枝つき）で壁・基盤・躯体を作る（白線だけが違う）。
            # 本線だけの経路にすると、枝の口に壁があるものとして床と躯体が削られ、焼き込む版では枝の口に壁が立つ。blender-poc の壁の版は分岐の絵を持たない
            tee_paths = {"nse": [sn, straight(O, E)], "new": [we, straight(O, N)], "nsw": [sn, straight(O, W)],
                         "sew": [we, straight(O, S)], "nsew": [sn, we]}
            for pos_, job in list(jobs.items()):
                base_name = job[0].rstrip("12")
                if pos_[1] >= 10 and base_name in tee_paths:
                    jobs[pos_] = (job[0], tee_paths[base_name], *job[2:])
        for pos, name, closed, open_ in (((0, 5), "s", N, S), ((0, 6), "w", E, W), ((0, 7), "n", S, N), ((0, 8), "e", W, E)):
            d = Vector(open_).normalized()
            p_end = [Vector(closed).normalized() * EXPWY_WALL_U, Vector(open_) + d * PATH_EXT]
            # 壁を way-object に分ける版は、白線も端の壁の内側の面（経路の始点）で止める。タイルの辺まで引くと、壁と別に描いた way の絵で
            # 白線の端が壁の下の縁から 1px 出て、明るい点に見えた（AMI の道路の高架の行き止まり、2026-11-19、ゲームで確認）。
            # 壁を焼き込む版は壁の外側を削る型で消えるので変えない
            jobs[pos] = (name, [p_end], both(p_end if wall_sheet else (sn if name in "ns" else we)), None)
    if "ledge" in prof.get("groups", ()):
        # 点検用の縁石（group "ledge"。AMI の地下の道路。#570）: T字の枝の経路も通し、枝の口で縁石を切る（側壁と同じ。corridor の削りは
        # 経路が 2 本以上のときだけ働く。本線だけの経路では、本線の縁石が枝の口をふさいだ）。分岐の絵（1・2）も同じ
        ledge_tees = {"nse": [sn, straight(O, E)], "new": [we, straight(O, N)], "nsw": [sn, straight(O, W)],
                      "sew": [we, straight(O, S)]}
        for pos_, job in list(jobs.items()):
            base_name = job[0].rstrip("12")
            if base_name in ledge_tees:
                jobs[pos_] = (job[0], ledge_tees[base_name], *job[2:])
    # prof["ex_switches"]（無くてよい）: 分岐の追加画像（ex 画像。OTRP の絵の番号 26〜35。docs/reference/way-switch-images.md の 9.4。#210）を、
    # 線路の track_sheet の ex_switches と同じセルに描く。dat のキーが無いので、AMI は別に作った pak から絵を継ぎ足す（addons/ami/pack/ex_graft.py）。
    #   行 0 の列 10〜13: Y字分岐（26〜29。T字 nse・new・nsw・sew の順。根元が東・北・西・南）。T字のタイルに出る。轍は根元と両隣をつなぐ 2 本だけ（直進なし）
    #   行 1 の列 10〜13: 三方分岐（31〜34）。十字のタイルに出る。根元の軸を通る直線と、根元と両隣をつなぐ 2 本
    # 経路（路面・壁・基盤・持ち分）は元の T字・十字と同じ。変えるのは白線と轍だけ。白線の形は road_ex.py（腕の形は道路のカーブに合わせる。
    # 生活道路の L 字は T字・十字の白線と同じ形になるので、T字・十字の白線を使う）。セルの名前の最後の _ の後ろが元の T字・十字（exits_of・near_frame・select_walls が読む）
    ex_wear = {}
    if prof.get("ex_switches"):
        shape = prof.get("curve") or "diag"
        arc_of = {"sw": arc_sw, "nw": arc_nw, "ne": arc_ne, "se": arc_se}
        for col, (base_name, (root, corners)) in enumerate(EX_TEES.items()):
            through = sn if root in "ns" else we
            y_name, three_name = f"y_{base_name}", f"three{root}_nsew"
            if shape == "ell":
                y_lines, three_lines = tee_lines(base_name, mouth=False), cross
                y_wear = [arc_of[c] for c in corners]
                three_wear = [through] + y_wear
            else:
                arms = []
                for c in corners:
                    # 画面で横向きの斜め（se・nw）は、白線と中央線を 1 行に収める（build_diag と同じ）
                    snap = c in ("se", "nw")
                    d_edge = (math.floor(EDGE_LINE * DIAG_EDGE * DIAG_PX) + DIAG_HALF_PX) / DIAG_PX if snap else None
                    arms.append((make_arm(c, "arc" if shape == "arc" else "diag", DIAG_EXT, d_edge),
                                 {"se": DIAG_CENTER_SHIFT, "nw": -DIAG_CENTER_SHIFT}.get(c, 0.0) if shape == "diag" else 0.0))
                arm_list = [a for a, _ in arms]
                shifts = [shift for _, shift in arms] + [0.0]
                # 中央線・腕と腕の間の線は、根元から各腕へ進む車の通り道を横切らないよう、分かれ切った所から先だけに引く（road_ex.py）
                centers = lambda through_: [ln for i, run in center_paths(arm_list, through_) for ln in center(run, shifts[i])]
                y_lines = centers(None) + edge_lines(arm_list)
                three_lines = centers((through, EDGE_LINE)) + edge_lines(arm_list, (through, EDGE_LINE))
                y_wear = [a.wear for a in arm_list]
                three_wear = [through] + y_wear
            jobs[(0, 10 + col)] = (y_name, jobs[(3, 5 + col)][1], y_lines, None)
            jobs[(1, 10 + col)] = (three_name, jobs[(3, 9)][1], three_lines, None)
            ex_wear[y_name], ex_wear[three_name] = y_wear, three_wear
    # 斜めの経路はタイルの外まで十分に延ばす。45° の向きでは型の端の角が内側に入り込み、
    # 延長が短い（2.5）とタイルの端の近くで縁石が削り残されて、つなぎ目に切り欠きが出た
    diag = {
        (2, 0): ("diag_sw", straight(S, W, ext=DIAG_EXT)),
        (2, 1): ("diag_nw", straight(N, W, ext=DIAG_EXT)),
        (2, 2): ("diag_ne", straight(N, E, ext=DIAG_EXT)),
        (2, 3): ("diag_se", straight(S, E, ext=DIAG_EXT)),
    }
    # prof["curve_cells"]（無くてよい）: カーブのセル（2, 5〜8）も斜めの形で描く（線路の基盤の版の curve_cells と同じ。dat の image[sw] などが
    # このセルを指す）。斜めのセルはタイルの半分で切るので、並べた車線の直角の曲がりで、内側の線のカーブのタイルとの間に三角のすき間が出た
    # （AMI の道路の高架の複線。2026-11-19、ゲームで確認）
    curve_cells = ({(2, 5): "curve_sw", (2, 6): "curve_nw", (2, 7): "curve_ne", (2, 8): "curve_se"}
                   if prof.get("curve_cells") else {})
    if "only" in prof:
        jobs = {k_: v for k_, v in jobs.items() if v[0] in prof["only"]}
        diag = {}
        curve_cells = {}
    if prof.get("strip"):
        # 片側 1 車線の帯の版（AMI #802・#1088）: 帯を中心から片側へ寄せて描く。分岐の絵は描かない。近い斜めも描かない
        jobs = {**strip_jobs(jobs, prof["strip"], half, bool(walls)), **strip_shape_jobs(prof["strip"], half)}
        diag, curve_cells = strip_diag_paths(prof["strip"], half), {}
    if wall_only:
        # 壁の way-object は分岐の絵を持たない（壁は通常の T字・十字と同じ）
        jobs = {k_: v for k_, v in jobs.items() if k_[1] < 10}
    if ONLY:
        # 試しに描く（SHEET_ONLY=y_nse,threee_nsew など。track_sheet と同じ。斜め・カーブのセルは描かない）
        jobs = {k_: v for k_, v in jobs.items() if v[0] in ONLY + ("ns",)}
        diag = {}
        curve_cells = {}
    # 走行跡の経路: 分岐・十字は直進に右左折のカーブを足す。行き止まりは中ほどから開いた側へ（閉じた側の手前で止める。WearPath.fade）
    wear = {"nse": [sn, arc_ne, arc_se], "new": [we, arc_nw, arc_ne], "nsw": [sn, arc_nw, arc_sw], "sew": [we, arc_sw, arc_se],
            "nsew": [sn, we, arc_sw, arc_nw, arc_ne, arc_se]}
    for d_name, open_ in (("s", S), ("w", W), ("n", N), ("e", E)):
        dv = Vector(open_).normalized()
        wear[d_name] = [WearPath([-dv * 1.0, Vector(open_) + dv * PATH_EXT], fade=True)]
    # 生活道路の L 字のカーブ（curve が "ell"）の轍は、L 字の車線に平行なまま角だけ半径 ELL_RUT_RADIUS で丸める（#682。半径は轍の帯の外縁（最大 2.65）より大きく。油の帯も同じ経路。
    # 直角に折れると不自然。見本は A 円弧 r5・B 丸め r3.5・C 丸め r2.8 から B を選んだ。路面・縁石・白線は L 字のまま）
    if prof.get("curve") == "ell":
        def _fillet(sx, sy, r):
            # 垂直の腕（x=0）の辺の中点 → 角を半径 r で丸める → 水平の腕の辺の中点。sx・sy は角の向き（e=+1・w=-1、n=+1・s=-1）
            a0 = 0.0 if sx < 0 else 180.0
            c = Vector((sx * r, sy * r))
            pts = [c + Vector((math.cos(math.radians(a0 + 90.0 * sx * sy * i / 16)), math.sin(math.radians(a0 + 90.0 * sx * sy * i / 16)))) * r
                   for i in range(17)]
            return [Vector((0, sy * (half + PATH_EXT)))] + pts + [Vector((sx * (half + PATH_EXT), 0))]
        for cname_, sx_, sy_ in (("curve_sw", -1, -1), ("curve_nw", -1, 1), ("curve_ne", 1, 1), ("curve_se", 1, -1)):
            wear[cname_] = [_fillet(sx_, sy_, ELL_RUT_RADIUS)]
    if prof.get("switch_ruts"):
        # T字の分岐の絵の轍: 直進と、枝とつなぐカーブ 1 本（SWITCH_RUT_ARCS の向き）
        arcs = {"sw": arc_sw, "nw": arc_nw, "ne": arc_ne, "se": arc_se}
        for sname, corner_name in SWITCH_RUT_ARCS.items():
            if prof.get("switch_diag"):
                # 高速道路: 斜めにつながる枝の轍はカーブでなく、線路と同じ直線（斜めのセルと同じ経路。#205）
                a_, b_ = (AX[c] for c in SWITCH_DIAG_EDGES[corner_name])
                branch = WearPath(straight(tuple(Vector(a_) * half), tuple(Vector(b_) * half), ext=DIAG_EXT), diag=True)
            else:
                branch = arcs[corner_name]
            wear[sname] = [sn if sname[:2] == "ns" else we, branch]
    wear.update(ex_wear)
    # 走行跡を帯だけで描く道路（road_parts の wear_band_parts）: T字の枝の帯は腕の口で止め、十字のタイルは全面を
    # 帯と同じ色で塗る（塗らないと、車線の暗い地だけが残り、暗い塊に見えた）。行き止まりは閉じた側の辺まで通す。T字の通常の絵は通り抜ける道と枝の口、
    # 分岐の絵（1・2・Y字）は枝の経路に、角の内の側の帯だけ（反対の側の帯は通り抜ける道の帯と交わって網目になる。1 と 2 の違いは曲がる向き）。路肩の雪の抜き方は wear のままなので、帯の経路を分けて持つ
    bands, open_paths = {}, {}
    # 帯の道路（strip）は走行跡が無く、経路が片側へ寄っているので、中心の経路で作ると路肩の帯が車線に乗る（#1217 のレビュー）。路肩は経路（tile.paths）で抜く
    if not prof.get("strip") and any(p.group == "weathering" for p in prof.get("parts", ())):
        stub = lambda a: [Vector(AX[a]) * WEAR_BAND_STOP, Vector(AX[a]) * reach]

        def inner(path):
            """枝とつなぐ経路 path の、曲がる角の内の側だけに帯を描く経路（両端がタイルの辺の中点を通るので、角は両端の外の側にある）"""
            a, b = Vector(path[0]), Vector(path[-1])
            t, mid = b - a, (a + b) / 2
            return WearPath(path, diag=getattr(path, "diag", False), sides=(1 if t.y * mid.x - t.x * mid.y > 0 else -1,))
        branch_of = {"nse": "e", "new": "n", "nsw": "w", "sew": "s"}
        for name, *_ in jobs.values():
            base = _junction(name.rpartition("_")[2])
            if base in ("nsew", "single"):
                bands[name] = [WearPath(sn, fill=TILE / 2 + CLIP_PAD)]  # 口の手前で止めると、隣り合う十字の境に車線の色が小さい菱形で残る（#1217）。辺ちょうどだと手前の縁の画素が車線の色に寄る
            elif name in ("s", "w", "n", "e"):
                bands[name] = [sn if name in "ns" else we]
            elif base in branch_of:
                if name == base:
                    bands[name] = [sn if "ns" in base else we, stub(branch_of[base])]
                else:
                    bands[name] = [p if p is sn or p is we else inner(p) for p in wear[name]]
                # 路肩の帯は白線の外なので、白線が沿う経路で抜く: Y字は 2 本の腕だけ、斜めにつながる枝は斜めの経路、ほかはまっすぐ来る枝
                main = sn if "ns" in base else we
                if name in ex_wear and prof.get("curve") != "ell":
                    open_paths[name] = ex_wear[name]
                else:
                    diags = [p for p in wear.get(name, ()) if getattr(p, "diag", False)]
                    open_paths[name] = [main] + (diags or [straight(O, dict(n=N, s=S, e=E, w=W)[branch_of[base]])])
    # 坂のタイルから始まる橋の端（Start・Start2）: 平らな橋の絵の下に、坂の地面までの躯体を足す（線路の橋と同じ）。
    # 本体の slope_t::north は南が高い坂で、そのとき Start[N] が使われる（東西も同じく、名前と反対の側が高い）
    grounds = {}
    if prof.get("starts"):
        high = {"n": lambda x, y: (half - y) / TILE, "s": lambda x, y: (y + half) / TILE,
                "e": lambda x, y: (half - x) / TILE, "w": lambda x, y: (x + half) / TILE}
        for j, d in enumerate("nsew"):
            for col, steps, pre in ((j, 1, "start"), (5 + j, 2, "start2")):
                p_ = sn if d in "ns" else we
                jobs[(3, col)] = (f"{pre}_{d}", [p_], both(p_), None)
                grounds[f"{pre}_{d}"] = (lambda f, n: lambda x, y: n * H * (f(x, y) - 1))(high[d], steps)
    # 道路は SIS・pak128 標準と同じく、地面の菱形より 1px 下に描く（ROAD_CY）。持ち分も同じだけ下げる（下の _ground_mask）
    set_anchor(ROAD_CY)
    cells = {}
    # 行の並びは線路と同じ: 奥の絵 4 行 →（手前の絵 4 行。側壁の版）→ 雪の奥の絵 4 行 →（雪の手前の絵 4 行）。白線は雪に隠れるので描かない
    block = way_snow_rows("front_row" in prof)
    variants = [(0, "", {}, groups), (block, "_snow", dict(ROAD_SNOW_SKIN, **prof.get("snow_skin", {})), groups + ROAD_SNOW_GROUPS)]
    wcells = {}
    if wall_only:
        variants = variants[:1]  # way-object には雪の絵が無い
    k = DIAG_EDGE / ROAD_DIAG  # 経路からの距離の倍率（scale=ROAD_DIAG を掛けると直線の 1/√2）

    def shoot(pos, row0, cname, name, paths, slope, obs, side=None):
        """組み立てた 1 タイルを描いてシートのセルに置く。側壁の版は、残す壁を選び、壁を別の層（奥の絵・手前の絵）で描く。"""
        if walls:
            kl = DIAG_EDGE if name.startswith("diag_") else 1.0
            kept = select_walls(obs, name, paths, walls, median_near=prof.get("median_near", False))
            strip_u = strip_wall_u(prof["strip"]) if prof.get("strip") and name != "single" else EXPWY_WALL_U
            trim_end_walls(kept, paths, kl, None, strip_u, EXPWY_WALL_W, ROAD_CUT_Z)
            # 路面・白線・走行跡・路肩の雪も、残した壁の外側を削る（基盤と同じ型）。斜めでは壁が経路から約 3.2 にあり、
            # タイルの角（3.54）までの路面が壁の外へはみ出して見えた（2026-11-15、ゲームで確認）
            # 型の柱は坂の高さまで伸ばす（ROAD_CUT_Z）。路面は坂を当てた後なので、-2〜2 では橋の端の坂（高さ H〜2H）の
            # 上の方が削れずに残り、壁の手前に路面が出て躯体にかぶさった（2026-11-15、ゲームで確認）
            recess = row0 == block and prof.get("snow_recess", False)
            # L 字のカーブ（生活道路）の雪の絵（recess）では、角の内側の柱を角で止める。越えると、もう一方の脚のタイルの辺に沿って
            # 壁の外の面からタイルの辺までの帯が削られ、路肩の雪の板がその帯の分だけ欠けた（下の inner では路面の板が帯の分だけ欠け、
            # 地面が透ける点線になった。#378）。温帯の絵と高架は、帯で削れた今の絵のまま変えない
            beyond = _beyond_prisms(kept, paths, kl, EXPWY_WALL_U, EXPWY_WALL_W, ROAD_CUT_Z, ell_inner_stop=recess)
            # prof["snow_recess"]（無くてよい。AMI の道路の地上の基盤の版）: 雪の絵だけ、路面の板（asphalt）を ROAD_SNOW_ASPHALT_RECESS
            # だけ内で切る（#360）。同じ所で切ると、路肩の雪の板（厚み 0.0115）の下に路面の板（厚み 0.04）の切り口の縦の面が影の色で出て、
            # タイルの手前の縁に暗い 1 行（256）ができた。内へ寄せると雪の板が張り出して切り口を隠す（その下は透明）。温帯の絵は変えない
            # 寄せるのは壁の厚みの側（ww）: 横の壁の外の面（wu + ww。斜めは倍率 kl が掛かり 0.1 × kl）と、行き止まりの端の壁（endw）の
            # 外の面（経路の端から ww）が両方とも内へ寄る。タイルの端に立つ端の壁（endw_edge。線路だけ）は ww を使わないので寄らない
            inner = _beyond_prisms(kept, paths, kl, EXPWY_WALL_U, EXPWY_WALL_W - ROAD_SNOW_ASPHALT_RECESS, ROAD_CUT_Z,
                                   ell_inner_stop=True) if recess else None
            if beyond:
                def cutters_of(pieces):
                    # 抜く形（壁の外側の角柱）は 1 つずつ順に抜く（まとめると自己交差して use_self が要り遅い。assemble._carve と同じ）
                    out = []
                    for piece in pieces:
                        c = mesh_object("roadcut", *merge([piece]), material(*_M_BASE))
                        recalc_normals(c)
                        out.append(c)
                    return out
                cutters = cutters_of(beyond)
                inner_cutters = cutters_of(inner) if inner else []
                for ob in [ob for ob in obs if not ob.get("tall") and not ob.get("pname", "").startswith("pier")]:
                    for cutter in (inner_cutters if inner_cutters and ob.get("pname") == "asphalt" else cutters):
                        boolean(ob, cutter, use_self=False)
                    if not ob.data.polygons:
                        obs.remove(ob)
                        bpy.data.objects.remove(ob, do_unlink=True)
                for c in cutters + inner_cutters:
                    bpy.data.objects.remove(c, do_unlink=True)
            if slope and prof.get("bridge"):
                # 端の坂の躯体は、assemble が上面を地面より少し上（0.02）に止めるので、坂の下の端で路面（上面 0）より上に出て
                # 路面にはみ出して見えた（2026-11-15、ゲームで確認）。上面を路面の少し下に下げる
                for ob in [ob for ob in obs if ob.get("pname") == "rampbody"]:
                    for v in ob.data.vertices:
                        h = slope(v.co.x, v.co.y)
                        v.co.z = min(v.co.z, h - 0.06) if v.co.z > 0.01 else min(0.0, h - 0.08)
            if prof.get("elevated") or prof.get("bridge"):
                if walls in ("back", "center") and name.startswith("diag_"):
                    # back・center の斜めは橋脚を描かない（線路の高架と同じ。手前の front の線の橋脚で足りる）
                    for ob in [ob for ob in obs if ob.name.startswith("pier")]:
                        obs.remove(ob)
                        bpy.data.objects.remove(ob, do_unlink=True)
                diag_elev = prof.get("elevated") and side  # 斜めのセル（side がある）
                base_cut, body_cut = _road_diag_cuts(kept, paths[0]) if diag_elev else (None, None)
                # 基盤: 路面の下の板。残した壁の外側を削り、壁の無い側はタイルの端まで埋める（並べた車線の基盤とつながる）
                base = build_base(kept, paths, kl, FLAT["bed"], slope, 1, prof.get("base_mat", _M_BASE), wu=EXPWY_WALL_U,
                                  ww=EXPWY_WALL_W, extra_cut=base_cut)
                # 路面の板（厚み 0.04）の下に入れる。上面が路面と同じ高さだと重なって基盤の灰色が出た（2026-11-14、ゲームで確認）
                for v in base.data.vertices:
                    v.co.z -= ROAD_BASE_DROP
                obs.append(base)
                if prof.get("elev_body"):
                    # 躯体（高架）・桁（橋）: 基盤の下の板。基盤と同じ決め方で削り、壁のある側は壁の外の面から body_inset 内で止める
                    body = build_base(kept, paths, kl, FLAT["bed"], slope, 1, prof.get("body_mat", _M_ELEV_BODY),
                                      wu=EXPWY_WALL_U - prof.get("body_inset", ELEV_BODY_INSET), ww=EXPWY_WALL_W, z0=-BASE_H,
                                      depth=prof.get("body_d", ELEV_BODY_D), name="elev_body", extra_cut=body_cut)
                    for v in body.data.vertices:
                        v.co.z -= ROAD_BASE_DROP
                    obs.append(body)
                if prof.get("elevated") and not side and "s" in exits_of(name):
                    _paint_road_end_sides(obs)
                if name in grounds:
                    obs.append(build_start_body(paths[0], grounds[name], FLAT["bed"], _M_BASE, u=EXPWY_WALL_U + EXPWY_WALL_W))
                if prof.get("bridge_dress"):  # 橋の桁と、端の台の桁座（track_sheet と同じ。#1220）
                    prof["bridge_dress"](obs, paths[0], "start" if name in grounds else "ramp" if slope else None, slope, grounds.get(name))
                if name in grounds:
                    slope = grounds[name]  # 持ち分を、坂の地面まで下へ広げる
        lower, solid = prof.get("lower", 0), prof.get("solid", False)
        if solid and (slope or name in grounds):
            # 地面に接する橋の端（端の坂・坂から始まる端）では持ち分を下へ広げない（坂の低い側で地面より下の基盤・躯体が描かれる。
            # track_sheet と同じ）。blender-poc の橋は lower を持たないので変わらない
            lower = 0
        if wall_sheet and any(ob.get("tall") for ob in obs):
            # 壁を way-object に分ける版: 本体（壁なし）は way のシート、壁は way-object のシート（夏の絵だけ）へ
            body_path, wback, wfront = render_layers(cname, obs, True, exits_of(name), slope, ROAD_CY, 0, prof.get("rise", WALL_RISE), solid, lower,
                                                     side=side, separate=True, tall_layers=row0 == 0 and write_walls,
                                                     frame=near_frame(name, paths), wall_foot=prof.get("wall_foot", 0))
            cells[(pos[0] + row0, pos[1])] = body_path
            if wback:
                wcells[pos] = wback
            if wfront:
                wcells[(pos[0] + WALL_FRONT_ROW, pos[1])] = wfront
        elif any(ob.get("tall") for ob in obs):
            # 手前の絵を持たない物（front_row が無い）は、高さのある部品を奥の絵に重ねる（線路と同じ。#532）
            cells[(pos[0] + row0, pos[1])], front = render_layers(cname, obs, "front_row" in prof, exits_of(name), slope, ROAD_CY, 0,
                                                                  WALL_RISE, solid, lower, side=side,
                                                                  frame=near_frame(name, paths), wall_foot=prof.get("wall_foot", 0))
            if front:
                cells[(pos[0] + row0 + prof["front_row"], pos[1])] = front
        else:
            cells[(pos[0] + row0, pos[1])] = render_cell(cname, exits_of(name), slope=slope, side=side, cy=ROAD_CY, solid=solid,
                                                         lower=lower)

    for row0, suffix, skin, grp in variants:
        kw = dict(sidewalk=not expwy, groups=grp, skin=skin, prof=prof)
        cn = lambda name: prefix + suffix.lstrip("_") + ("_" if suffix else "") + name
        for pos, (name, paths, lines, slope, *rest) in jobs.items():
            clear_models()
            if prof.get("strip") and name == "single":
                # つながりなしは、帯にせずタイル全面の黒い四角（白線なし。#1088）。雪の絵の路肩の雪は元の高速道路と同じ
                # 側壁の版（#1089）は、通常の道路の壁の 1 タイルと同じ角の柱（黒い四角はタイル全面なので、壁の位置も通常の道路と同じ）
                single_kw = dict(kw, prof=dict(prof, strip=None), groups=tuple("wall" if g == STRIP_WALL else g for g in grp if g != "shoulder"))
                shoot(pos, row0, cn(name), name, paths, slope, build_road(paths, [], wear_paths=[], **single_kw))
                continue
            # 壁を way-object に分ける版の坂: 壁をタイルの外へ長めに残す（track_sheet と同じ。坂の上がった側の端で壁の最後の列が欠ける）
            obs = build_road(paths, lines, slope, corners=rest[0] if rest else (), ends=name in ("s", "w", "n", "e"),
                             wear_paths=[] if prof.get("strip") else wear.get(name, wear.get(_junction(name), paths if name in bands else None)),  # 帯の道路は走行跡なし（#802）
                             tall_pad=SLOPE_WALL_PAD if wall_sheet and slope else None, bands=bands.get(name), open_paths=open_paths.get(name, ()), **kw)
            if prof.get("strip") and len(paths) > 1:
                drop_strip_arm_walls(obs, name, paths)
            shoot(pos, row0, cn(name), name, paths, slope, obs)
            if SCALE > 1 and "snow" in grp and name in ("s", "w", "n", "e"):
                _heal_snow_edge(cells[(pos[0] + row0, pos[1])])
            if (prof.get("elevated") or prof.get("bridge")) and "snow" in grp:
                deck = cells[(pos[0] + row0, pos[1])]
                # 壁を焼き込む版（bake_walls）は render_layers が重ねた <名前>_full.png を返し、持ち分マスクは重ねる前の本体の物を読む（#1832）
                own = deck.removesuffix(".png").removesuffix("_full") + "_own.png"
                save_rgba(deck, _heal_deck_edge(load_rgba8(deck), load_rgba8(own)[..., 0] >= 128, _near_closed(name)))

        def strip_diag_lines(name, path):
            """帯の道路の斜めの、2 本の路側線の横位置（経路から）。画面で横向き（nw・se）は、中心からの距離を画素の行の中心に寄せて 1 行に収める。
            タイルの中心から角の頂点までは画面で整数の画素なので、隣り合う nw と se で行がそろうよう、nw の側から測る。
            画面で縦向き（ne・sw）は、線の中心を画素の列の境に寄せる（線は約 2 列。半端な位置では灰色の列が付いて 3 列に見えた。#1088）"""
            e = prof["strip"]["edge"] * DIAG_EDGE
            mid = (path[0] + path[-1]) / 2
            if name not in ("diag_nw", "diag_se"):
                px = 64 * SCALE / TILE  # 画面の横の位置は (x + y) × px
                t = (path[-1] - path[0]).normalized()
                along = t.y - t.x  # 経路の右（+u）へ 1 進むときの x + y の増え方
                return sorted((round((mid.x + mid.y + s * prof["strip"]["edge"]) * px) / px - mid.x - mid.y) / along for s in (-1, 1))
            nw = Vector((-1, 1)).normalized()
            t = (path[-1] - path[0]).normalized()
            right = Vector((t.y, -t.x)).dot(nw)  # 経路の右（+u）が北西なら 1、南東なら -1
            base = mid.dot(nw)
            return [(((math.floor((base + s * e) * DIAG_PX - 0.05) + DIAG_HALF_PX) / DIAG_PX) - base) * right for s in (-1, 1)]

        def build_diag(name, path, over=DIAG_OVERFILL, cut_half=True):
            """斜めのタイル 1 枚を組み立てる。cut_half なら Simutrans の斜めの絵と同じく角の側の半分だけを残す（カーブのセルは偽）"""
            # 画面で横向きになる斜め（se・nw）は、中央線がちょうど画素の行の境に乗り、2行に分かれて灰色に見える。
            # 半画素ずらして1行に収める（どちらも南東の側へ。sweep の +u は se で南東、nw で北西）
            c = {"diag_se": DIAG_CENTER_SHIFT, "diag_nw": -DIAG_CENTER_SHIFT}.get(name, 0.0) / ROAD_DIAG
            e = EDGE_LINE * k
            if name in ("diag_se", "diag_nw"):
                # 路側の白線も、経路（画素の行の境）からの距離を「整数 + 0.5」px に丸めて1行に収める（約 0.3px 内へ）。
                # 縦向きの斜め（sw・ne）はそのままで列に収まる。両方を同時に収める EDGE_LINE は無い
                e = (math.floor(EDGE_LINE * DIAG_EDGE * DIAG_PX) + DIAG_HALF_PX) / DIAG_PX / ROAD_DIAG
            lines = [(path, -e)] + center(path, c, k) + [(path, e)]
            if prof.get("strip"):
                lines = [(path, u / ROAD_DIAG) for u in strip_diag_lines(name, path)]
            return build_road([path], lines, scale=ROAD_DIAG,
                              half=path if cut_half else None, hw=ROAD_HW * k, curb_w=CURB_W * DIAG_EDGE, half_over=over, **kw)

        for pos, (name, path) in diag.items():
            clear_models()
            obs = build_diag(name, path)
            shoot(pos, row0, cn(name), name, [path], None, obs, side=DIAG_HALF[name])
            if prof.get("strip"):
                # カーブは斜めと同じ絵（元の高速道路と同じ。strip_diag_paths）
                cells[(pos[0] + row0, pos[1] + 5)] = cells[(pos[0] + row0, pos[1])]
        for pos, name in curve_cells.items():
            # カーブのセルを斜めの形で描く（prof["curve_cells"]）。斜めのセルとの違いは、タイルの半分で切らないことだけ。
            # 路面・基盤・躯体は、壁の無い側をタイルの端まで延ばす（壁のある側は _beyond_prisms と基盤の決め方で壁の外の面で止まる）
            d_name = name.replace("curve_", "diag_")
            clear_models()
            path = next(p for n, p in diag.values() if n == d_name)
            obs = build_diag(d_name, path, cut_half=False)
            shoot(pos, row0, cn(name), d_name, [path], None, obs)
        if walls or ONLY or prof.get("strip"):  # SHEET_ONLY のときは斜めのセルを描かない（diag が空）ので、斜めを使う近い斜めも描かない（帯の道路も持たない）
            # 側壁の版は近い斜めの絵を持たない（線路と同じ。本体が分け合うタイルに 2 本の way を置き、back と front を組み合わせられる）
            continue
        # 近い斜め（diagonal[close1]・[close2]）: 1 タイル空けて並べた斜め 2 本が分け合う十字のタイル。
        # 絵があると分け合うタイルは十字 1 本の way になる（壁の無い線路と同じ）。斜めの 2 片をそのまま 1 枚に描き、持ち分は菱形全体。
        # 片は中心線で切って重ねない（重ねると歩道の面が二重になる）
        for pos, name, pair in (((2, 4), "close1", ("diag_nw", "diag_se")), ((2, 9), "close2", ("diag_ne", "diag_sw"))):
            clear_models()
            for d in pair:
                build_diag(d, next(p for n, p in diag.values() if n == d), over=0.0)
            cells[(pos[0] + row0, pos[1])] = render_cell(cn(name), exits_of(name), cy=ROAD_CY)

    if prof.get("piers"):
        # 橋脚: 橋の下の地面のタイルに立つ柱（高さ 1 段）。道を横切る向きに、両側の壁の下まで長い。(2, 0) が南北の橋、(2, 1) が東西の橋
        # prof["pier_box"]（無くてよい）: (道を横切る向きの長さ, 道に沿う向きの長さ, 材質)。無ければ POC の橋の柱
        set_anchor(128 * SCALE)
        across, along, pmat = prof.get("pier_box", (2 * EXPWY_WALL_U, PIER_W, _M_BASE))
        for col, (sx, sy) in enumerate(((across, along), (along, across))):
            clear_models()
            mesh_object("pier", *box(0, 0, H / 2, sx, sy, H), material(*pmat))
            cells[(2, col)] = render_cell(f"{prof['sheet']}_pier{col}")
        set_anchor(ROAD_CY)

    # アイコン: 道路を大きく斜めに通し、左上に最高速度を書く
    clear_models()
    long = straight((0, -12), (0, 12), ext=0.6)
    build_road([long], both(long), clip=False, size=(TILE, 26), sidewalk=not expwy, groups=groups, prof=prof)
    # 線路のシリーズと同じ型: 背景の色（道路・高速道路）、左上の最高速度、右下の印（側壁の版 S・B・C・F）、下の帯（高架・橋）
    badge = ICON_BADGE[walls] if walls and not prof.get("bridge") else None
    cells[(0, 0)] = render_icon(prefix + "icon", 0.5, shift=(-0.14, 0.2), label=prof["label"], style=prof["style"], badge=badge,
                                band=prof.get("band"))
    # カーソル: 南北の直線の絵（壁は版のとおり）の上に、アイコンと同じ色の札と最高速度
    clear_models()
    obs = build_road([sn], both(sn), sidewalk=not expwy, groups=groups, prof=prof)
    if walls:
        select_walls(obs, "ns", [sn], walls, median_near=prof.get("median_near", False))
    cells[(0, 1)] = render_cursor(prefix + "cursor", prof["label"], prof["style"])
    if not wall_only:
        make_sheet(cells, 2 * block, 15 if prof.get("switches") else 10, os.path.join(SRC, prof["sheet"] + ".png"))
    if wall_sheet and write_walls:
        # 壁の way-object のアイコン（仮の絵。道路と同じ絵に、印と文字を書く）とカーソル（直線の壁）
        clear_models()
        build_road([long], both(long), clip=False, size=(TILE, 26), sidewalk=not expwy, groups=groups, prof=prof)
        wcells[(0, 0)] = render_icon(wall_sheet + "_icon", 0.5, shift=(-0.14, 0.2), label=prof.get("wall_label", "W"),
                                     style=prof["style"], badge=badge)
        ns = wcells.get((0, 2)) or wcells.get((WALL_FRONT_ROW, 2))  # front の版の直線は手前の絵だけ
        if ns:
            wcells[(0, 1)] = ns
        make_sheet(wcells, 2 * WALL_FRONT_ROW, 15 if any(c >= 10 for _, c in wcells) else 10, os.path.join(SRC, wall_sheet + ".png"))


# ---------------------------------------------------------------- 各アドオン

ICON_BADGE = {"both": "S", "back": "B", "center": "C", "front": "F"}  # アイコンの右下の印（single / back / center / front）

# 壁を設定で今より高くした分は、行数を足す（設定が無ければ 0）
WALL_RISE = 11 * SCALE + max(0, math.ceil(max(WALL_H - 1.2, EXPWY_WALL_H - 1.1) * 7.84 * SCALE))  # 側壁の高さ（画面の px。持ち分を上へ広げる行数）

# 壁を way-object に分ける版（TRACK_PROFILES の wall_sheet）の、壁のシートの行の並び: 奥の絵（dat の backimage）4 行 → 手前の絵（frontimage）4 行。
# セルの位置は way のシートと同じ。way-object には雪の絵が無いので、雪の行は無い
# （WALL_FRONT_ROW は tools/blender/sheet_rows.py の定義。dat を書く側も同じ物を読む）
# その版の坂のセルで、壁をタイルの辺の外へ残す幅（高さのある部品の TALL_PAD の代わり）
SLOPE_WALL_PAD = TALL_PAD * 2
FLAT_FILL_H = 0.004  # 高架の分岐の絵で、道床を消した所に敷く薄い板の厚さ（#676）

# datums: 基準面ごとの下げ幅（Datum(drop, ground)）。絵の基準位置は両方とも BALLAST_DY（地面の菱形より 1px 上 = 旧の位置）。
# ground: 下げ幅のうち、地面の上での位置のずれにあたる px（datum_move）。新は道床の輪郭が地面の菱形の中心線より 1px 下
# （道床を 2px 下げ、基準位置 BALLAST_DY が 1px 上）。レールも同じ 1px（4px 下げ、うち 3px はレールの高さと基準位置の分）。
# 坂のタイルだけに効く（平地は c = 1 で、下げ幅はそのまま）
# spill: 持ち分を手前の2辺へ何行はみ出させるか（_ground_mask）。新は pak128 標準の Rail_100 と同じく 1 行。
# Rail_100 は自分の菱形の上の1行を描かないので、はみ出さないと、こちらが奥・Rail_100 が手前の継ぎ目に草の線が出た
# 新は走行面（レールとまくらぎ）を 4px、路盤（道床）を 2px 下げる。
# 道床を下げないと、直線でレールが道床の下寄りに見えた（上の余白 約 11px・下 約 6px）。Rail_100 は道床の中心がレールより約 1px 下。
# 道床を 4px 下げると、画面で縦向きの斜め（sw・ne）は辺で直線と同じ点を通る位置が無く、道床の角に段が出た。2px では段は出なかった
BALLAST_DY = -1 * SCALE


def is_median(ob):
    """中央分離帯の部品（road_parts の median_*）か"""
    return str(ob.get("pname", "")).startswith("median")


def select_walls(obs, name, paths, side, origin=None, median_near=False):
    """側壁のバリエーション（複線以上を並べて作るとき用）: back はカメラから遠い側の壁だけ、front は近い側の壁だけ、center は無し。
    残さない壁は消して obs から外し、残した壁（高さのある部品）を返す。行き止まりの端の壁は、壁のある版ならいつも残す。
    手前/奥の測り方は near_frame。origin を渡すと、その点から測る。
    架線の部品（catenary_parts）は壁に数えない: 柱は壁と同じ決め方で残すか消し（center は無し）、梁・トロリ線はいつも残す。
    返すのは壁だけ（基盤・端の壁の削りに使う）"""
    near = near_camera(obs, near_frame(name, paths, origin))
    keep = {"both": lambda ob: True, "center": lambda ob: False,
            "front": lambda ob: ob in near, "back": lambda ob: ob not in near}[side]
    # 中央分離帯（road_parts の median_*。AMI #118）は側壁ではない: 版に関わらず奥の側の 1 本だけを残し、残した壁（基盤・端の壁の
    # 削りに使う）にも数えない。手前の側の分は消す（手前のタイルの、奥の側壁の位置に立つ）。1 タイル（single のセル）は十字と同じ経路で
    # 作るので、通り道で削った角の切れ端が点で残った。1 タイルには分離帯を立てない
    # median_near なら逆に、手前の側の 1 本を残す（奥の側壁と組む back_divider。4 車線の直角の曲がりの内側の角で、分離帯が手前の側に要る。AMI #498）
    medians = [ob for ob in obs if is_median(ob)]
    for ob in [ob for ob in medians if (ob in near) != median_near or name == "single"]:
        obs.remove(ob)
        bpy.data.objects.remove(ob, do_unlink=True)
    walls = [ob for ob in obs if ob.get("tall") and not is_catenary(ob) and not is_median(ob)]
    kept = [ob for ob in walls if ob.name.startswith("endw") or keep(ob)]
    poles = [ob for ob in obs if ob.get("tall") and is_catenary(ob) and ob["pname"].startswith("cat_pole")]
    for ob in [ob for ob in walls if ob not in kept] + [ob for ob in poles if not keep(ob)]:
        obs.remove(ob)
        bpy.data.objects.remove(ob, do_unlink=True)
    return kept


def _through_paths(paths):
    """T字・十字の経路のうち、タイルの辺から反対の辺へ通り抜ける直線（南北・東西）。"""
    return [p for p in paths if all(abs(v.x) < 1e-6 for v in p) or all(abs(v.y) < 1e-6 for v in p)]


def trim_end_walls(kept, paths, k, move, wu=None, ww=None, zr=(-2, 2)):
    """行き止まりの端の壁から、残した側壁の外側を削る（側壁のある側は側壁で止まる）。move は路盤の基準面の動き。zr は _beyond_prisms と同じ"""
    end_walls = [ob for ob in kept if ob.name.startswith("endw")]
    sides = _beyond_prisms([ob for ob in kept if not ob.name.startswith("endw")], paths, k, wu, ww, zr, ref_move=move)
    if not (end_walls and sides):
        return
    cutter = mesh_object("endcut", *merge(sides), material(*_M_WALL))
    recalc_normals(cutter)
    if move is not None:
        for v in cutter.data.vertices:
            v.co += move
    for ob in end_walls:
        boolean(ob, cutter)
    bpy.data.objects.remove(cutter, do_unlink=True)


def drop_wall_stubs(kept, shortest, keep_side=False):
    """側壁（wallL・wallR）の、x・y 方向の幅がどちらも shortest より小さい切れを消す。分岐・十字で相手の経路の通り道を抜いた残りは、タイルの辺まで
    0.4 ほどしか無く、隣の直線の壁の端に重なって暗い欠片に見える（角をつなぐ壁は長く、残る）。AMI の線路の壁（旧描画位置 #1006、新描画位置 #1259）。
    keep_side が真なら、削った部品の手前と奥の分け方は、削る前の中心で決める（新描画位置。削ると中心がずれて入れ替わった）"""
    for ob in kept:
        if ob.get("pname") not in ("wallL", "wallR"):
            continue
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        seen, gone = set(), []
        for first in bm.verts:
            if first in seen:
                continue
            island, stack = [], [first]
            seen.add(first)
            while stack:
                v = stack.pop()
                island.append(v)
                for other in (e.other_vert(v) for e in v.link_edges):
                    if other not in seen:
                        seen.add(other)
                        stack.append(other)
            if max(max(v.co[i] for v in island) - min(v.co[i] for v in island) for i in (0, 1)) < shortest:
                gone += island
        if keep_side and gone:
            ob["near_centre"] = list(_extent_centre(ob))  # 削ると中心がずれて手前と奥が入れ替わる（near_camera が読む。#1259）
        bmesh.ops.delete(bm, geom=gone, context="VERTS")
        bm.to_mesh(ob.data)
        bm.free()


def drop_corner_walls(obs, kept, paths, side):
    """分岐・十字の角をつなぐ側壁のうち、画面で縦向きの経路（北と東・南と西をつなぐ。平面の向きで x + y が変わらない）の物を消す。
    真横から見えるので壁の面は写らず、上面だけが 1px 幅の明るい縦線になって、床の上に浮いて見えた（AMI の線路の壁。#1297）。
    物ごと消すので、手前と奥の分け方（near_camera）には響かない。side が back・front（片側の壁の版）のときだけ消す"""
    if side not in ("back", "front"):
        return
    for ob in [ob for ob in kept if ob.get("pname") in ("wallL", "wallR")]:
        d = paths[ob["pi"]][-1] - paths[ob["pi"]][0]
        if abs(d.x + d.y) < 1e-6 * d.length:
            obs.remove(ob)
            kept.remove(ob)
            bpy.data.objects.remove(ob, do_unlink=True)


def trim_catenary(obs, kept, paths, k, move):
    """架線の梁から、残した側壁の外側を削る（壁のある側は壁の外の面で止まり、壁の無い側はタイルの端まで延びて隣の線の梁とつながる）。
    削る型は trim_end_walls と同じ（_beyond_prisms）で、高さを坂（急坂で 2 段）の上の梁まで広げる。
    低いと急坂で梁の上の部分が型からはみ出し、削った形が壊れてタイルいっぱいの塊になった"""
    beams = [ob for ob in obs if is_catenary(ob) and ob["pname"] == "cat_beam"]
    sides = [ob for ob in kept if ob["pname"] in ("wallL", "wallR")]
    if not (beams and sides):
        return
    cut = _beyond_prisms(sides, paths, k, zr=(-2, CAT_POLE_TOP + 2 * H + 4), ref_move=move)
    if not cut:
        return
    cutter = mesh_object("catcut", *merge(cut), material(*_M_WALL))
    recalc_normals(cutter)
    if move is not None:
        for v in cutter.data.vertices:
            v.co += move
    for ob in beams:
        boolean(ob, cutter)
    bpy.data.objects.remove(cutter, do_unlink=True)


def track_skin(groups, snow=False):
    """線路の材質の差し替え: 雪（SNOW_SKIN）と、汚れを使う版のまくらぎのくすみ・雪の上の汚れ。"""
    wear = "weathering" in groups
    if snow:
        return dict(SNOW_SKIN, **(TRACK_SNOW_WEAR_SKIN if wear else {}))
    return dict(TRACK_WEAR_SKIN) if wear else None


def track_profile_skin(prof, groups, snow=False):
    """描き分けの材質: track_skin の結果に、夏の絵は prof["skin"]、雪の絵は prof["snow_skin"]（どちらも無くてよい）を重ねる。"""
    return dict(track_skin(groups, snow) or {}, **prof.get("snow_skin" if snow else "skin", {})) or None


def track_body_parts(prof):
    """線路の本体の部品。prof["track_parts"]（無くてよい）があれば TRACK_PARTS を丸ごと置き換える。アイコンの線路もこの部品で描く。"""
    return tuple(prof.get("track_parts", TRACK_PARTS))


def track_sheet_parts(prof):
    """シートに描く部品: 本体 + prof["parts"]（無くてよい。追加の部品）+ TRACK_EXTRAS。
    prof["replace"]（無くてよい）: 部品の名前 → 差し替える部品（形だけを変える。名前は同じにして、材質の差し替えと汚れの色をそのまま使う）"""
    swap = prof.get("replace", {})
    return tuple(swap.get(p.name, p) for p in track_body_parts(prof) + tuple(prof.get("parts", ())) + TRACK_EXTRAS)


def track_own_exits(prof, name):
    """track_sheet が持ち分（render_cell・render_layers）に渡すつながる辺。
    prof["fill_back_band"]（無くてよい）が真なら空（""）を渡し、つながる奥の辺の上の帯も塗る（cells._ground_mask_direct の #354 の
    分岐を通さない）。路面軌道は道路と同じタイルに重なり、道路がつながらない辺で塗った道路の端を、軌道の帯で覆う（#365）"""
    return "" if prof.get("fill_back_band") else exits_of(name)


# 斜めの部分の横幅の倍率（Part.width → 倍率）
DIAG_WIDTHS = {"gauge": DIAG_RAIL, "bed": DIAG_BALLAST}


def _trim_bend_leg(ob, name, reach, side):
    """prof["curve_bend"] の curve_sw・curve_ne の側壁から、東西の隣につながる直線の部分（辺から reach まで）を切る。back・front の版だけに使う:
    この 2 つの角では、残した壁が東西の隣では壁の無い側に来るので、直線の部分が壁の小さいかけらで残る（南北の隣とは同じ側でつながる。#1882）"""
    sg = -1 if name == "curve_sw" else 1
    ob["bend_trim"] = True  # 基盤の削りも合わせる（assemble の _beyond_prisms）
    if side == "front":  # 角の内側の床の縁は、曲げる前の線のまま。壁と一緒に寄せると、高架で北隣の橋脚の端が縁の外に 2px のぞいた
        ob["bend_base_out"] = reach
    ob["near_centre"] = list(_extent_centre(ob))  # 手前/奥の分け方は切る前の範囲で決める
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(sg * (TILE / 2 - reach) + ob["mv"][0], 0, 0),
                           plane_no=(sg, 0, 0), clear_outer=True)
    bm.to_mesh(ob.data)
    bm.free()


def _split_bend_leg(ob, name, reach):
    """prof["curve_bend"] の curve_sw・curve_ne の、手前の絵に入る側壁から、東西の隣につながる直線の部分を折れ点で切り、切る前の写しを
    奥の絵の物として返す。両側に壁のある版（single）だけに使う: この部分は東西の隣では奥の壁（奥の絵）につながる。手前の絵に入れたままだと、
    curve_ne では車両の屋根の上に幅 1px の縦線が、curve_sw ではチューブのガラスの上に壁の色の小片が出た（#1882）。
    写しは切らない: 折れ点で 2 つに分けると、境の列がどちらの絵でも半透明になって捨てられ、壁の上端に幅 1px のすき間が出た"""
    sg = -1 if name == "curve_sw" else 1
    ob["near_centre"] = list(_extent_centre(ob))  # 残りの部分は、切る前の範囲で決めた手前の絵のまま
    leg = ob.copy()
    leg.data = ob.data.copy()
    leg["near_side"] = False
    for c in ob.users_collection:
        c.objects.link(leg)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(sg * (TILE / 2 - reach) + ob["mv"][0], 0, 0),
                           plane_no=(sg, 0, 0), clear_outer=True)
    bm.to_mesh(ob.data)
    bm.free()
    return leg


def _curve_end_stubs(prof, parts, side, slope, skin):
    """prof["curve_end_stubs"]（無くてよい。壁の延長の長さ）: curve_sw のセルに、西の辺でつながる隣の直線（東西）の壁を
    少し延ばして足す（AMI のリニア。#418）。隣の直線・行き止まりのセルは壁の東の端の切り口（壁の中の暗い面）がカメラを向き、
    このカーブは画面で縦向きで壁を真横から見るので隠せず、角に暗い縦の筋が出た。後から描くこのセルの絵で覆う
    （手前の壁の延長は手前の絵、奥の壁の延長は奥の絵）。延長の先の端の面は消し、裏面を描かない（cull_diag_wall_ends と
    一緒に使う）ので、口は透明になる。延長が長いと先が東の角の外の縁にはみ出す（0.3 以上は 256 で暗い列が出た）。
    ほかのセルには足さない: curve_ne は延長なしで筋が無く、北の辺に足すと内側に暗い 1 列が出た。画面で横向きの
    curve_nw・curve_se は自分の壁が隣の端を覆い、足すと壁に帯が出た。斜めのセルは、隣が斜めのタイルでも直線でも同じセルで、
    足すと斜めの並びの中に壁の欠片が出た"""
    inward = Vector((1, 0))
    edge = Vector((-TILE / 2, 0))
    path = [edge - inward * PATH_EXT, edge + inward * prof["curve_end_stubs"]]
    obs = assemble([p for p in parts if p.name in ("wallL", "wallR")], [path], prof["datums"], slope, groups=("wall",), skin=skin)
    select_walls(obs, "ew", [path], side)  # 版（back・front・center）の壁の残し方は直線と同じ
    near = near_camera(obs, near_frame("ew", [path]))  # 手前の絵か奥の絵かも直線と同じ（カーブの経路から測ると手前の壁が奥になる）
    for ob in obs:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bm.normal_update()
        cap = [f for f in bm.faces if f.normal.dot(inward.to_3d()) > 0.9]
        bmesh.ops.delete(bm, geom=cap, context="FACES_ONLY")
        bm.to_mesh(ob.data)
        bm.free()
        ob["front"], ob["cull_back"] = ob in near, True  # 奥の壁の延長は奥の絵（車両の上に描かない）
    return obs


def track_sheet(profile="new"):
    """線路のシート（中身は _track_sheet）。描くあいだだけ、描き分けの "mat_skin"（無くてよい）で材質を名前で差し替える
    （core の named_materials。road_sheet と同じ。AMI の線路の基盤・高架の躯体のコンクリート。#78）"""
    check_profile_keys()
    with named_materials(TRACK_PROFILES[profile].get("mat_skin")):
        _track_sheet(profile)


def _track_sheet(profile="new"):
    prof = TRACK_PROFILES[profile]
    if prof.get("bake_walls"):
        prof = baked_walls(prof)
    # prof["mono_gate"]（無くてよい）: 跨座式の高架の版の柱を、片側の脚と腕（cell_fills）でなく門型にする（#525）
    cell_fills = prof.get("cell_fills", ())
    # prof["mono_gate_ends"]（無くてよい。mono_gate と一緒に）: 直線の門を両端に置く（#550）
    if prof.get("mono_gate_ends") and not prof.get("mono_gate"):
        raise SystemExit(f"[profile] {profile}: mono_gate_ends は mono_gate と一緒に使う")
    if prof.get("mono_gate"):
        if prof.get("band") != "elevated" or not any(p.name == "mono_beam" for p in prof.get("track_parts", ())):
            raise SystemExit(f"[profile] {profile}: mono_gate は跨座式の高架の版（band='elevated' で桁が mono_beam）だけ")
        cell_fills = monorail_gate_fills(ends=bool(prof.get("mono_gate_ends")))
    # prof["cat_mast"]（無くてよい）: 壁の無い線路の架線の、片側の柱と腕を足す（#525）。持ち分は柱の上端まで広げる
    if prof.get("cat_mast"):
        groups = prof.get("groups", ())
        if "catenary" not in groups or "catenary_support" in groups or "wall" in groups:
            raise SystemExit(f"[profile] {profile}: cat_mast は groups に 'catenary' を入れ、'catenary_support'・'wall' を入れない版だけ")
        # walls（側壁の版の残し方）は手前の側の柱を消し、wall_sheet が無いと架線が way のシートに焼き込まれる
        if prof.get("walls") or not prof.get("wall_sheet"):
            raise SystemExit(f"[profile] {profile}: cat_mast は wall_sheet を指定し、'walls' を指定しない版だけ")
        cell_fills = tuple(cell_fills) + CAT_MAST_FILLS
        prof = dict(prof, rise=max(prof.get("rise", 0), CAT_RISE))
    half = TILE / 2
    N, S, E, W, O = (0, half), (0, -half), (half, 0), (-half, 0), (0, 0)
    up = lambda f: (lambda x, y: f(x, y))
    # 隣り合う2辺をつなぐカーブ（中心はその2辺が交わる角）
    arc_sw = arc((-half, -half), 0, 90)
    arc_nw = arc((-half, half), -90, 0)
    arc_ne = arc((half, half), 180, 270)
    arc_se = arc((half, -half), 90, 180)
    jobs = {
        # セル位置は iss の線路 dat と同じ（行, 列）
        (0, 2): ("ns", [straight(S, N)], None),
        (0, 3): ("ew", [straight(W, E)], None),
        (0, 5): ("s", [[Vector(O), Vector(S) + Vector((0, -PATH_EXT))]], None),
        (0, 6): ("w", [[Vector(O), Vector(W) + Vector((-PATH_EXT, 0))]], None),
        (0, 7): ("n", [[Vector(O), Vector(N) + Vector((0, PATH_EXT))]], None),
        (0, 8): ("e", [[Vector(O), Vector(E) + Vector((PATH_EXT, 0))]], None),
        (0, 9): ("single", [[Vector((0, -1.8)), Vector((0, 1.8))]], None),
        (1, 0): ("up12", [straight(S, N)], up(lambda x, y: H * (y + half) / TILE)),
        (1, 1): ("up9", [straight(W, E)], up(lambda x, y: H * (half - x) / TILE)),
        (1, 2): ("up3", [straight(S, N)], up(lambda x, y: H * (half - y) / TILE)),
        (1, 3): ("up6", [straight(W, E)], up(lambda x, y: H * (x + half) / TILE)),
        (1, 5): ("up2_12", [straight(S, N)], up(lambda x, y: 2 * H * (y + half) / TILE)),
        (1, 6): ("up2_9", [straight(W, E)], up(lambda x, y: 2 * H * (half - x) / TILE)),
        (1, 7): ("up2_3", [straight(S, N)], up(lambda x, y: 2 * H * (half - y) / TILE)),
        (1, 8): ("up2_6", [straight(W, E)], up(lambda x, y: 2 * H * (x + half) / TILE)),
        (2, 0): ("diag_sw", [straight(S, W, ext=2.5)], None),
        (2, 1): ("diag_nw", [straight(N, W, ext=2.5)], None),
        (2, 2): ("diag_ne", [straight(N, E, ext=2.5)], None),
        (2, 3): ("diag_se", [straight(S, E, ext=2.5)], None),
        # 近い斜め（本体の diagonal[close1]・[close2]）: 1 タイル空けて並べた斜め 2 本が 1 つのタイル（十字）に入るときの絵。
        # close1 は北西と南東の角の 2 片、close2 は北東と南西の角の 2 片（本体 way_desc_t::get_close_diagonal_image_id）
        (2, 4): ("close1", [straight(N, W, ext=2.5), straight(S, E, ext=2.5)], None),
        (2, 9): ("close2", [straight(N, E, ext=2.5), straight(S, W, ext=2.5)], None),
        (2, 5): ("curve_sw", [arc_sw], None),
        (2, 6): ("curve_nw", [arc_nw], None),
        (2, 7): ("curve_ne", [arc_ne], None),
        (2, 8): ("curve_se", [arc_se], None),
        # 分岐（T字）: 直線 + 枝の方向へ両側から入るカーブ。どちら側へ分かれても線がつながって見える
        # 十字: 直線2本 + 4方向のカーブ（斜めの線路が集まる交点にも使われる）
        (3, 5): ("nse", [straight(S, N), arc_se, arc_ne], None),
        (3, 6): ("new", [straight(W, E), arc_nw, arc_ne], None),
        (3, 7): ("nsw", [straight(S, N), arc_sw, arc_nw], None),
        (3, 8): ("sew", [straight(W, E), arc_sw, arc_se], None),
        (3, 9): ("nsew", [straight(S, N), straight(W, E), arc_sw, arc_nw, arc_ne, arc_se], None),
    }
    # 分岐の絵（OTRP の switch 画像。dat の image[nse1]〜image[nsew2]）: まくらぎとレールを、直線 + 片側のカーブにする。
    # 道床（bed_fills の部品）も同じ経路の肩の幅だけにする（線路の無い向きに敷かない。#676）。側壁・基盤は元の T字・十字と同じ
    # （片側のカーブだけで組むと、カーブの内側に丸い壁が立ち、隣とつながらない）。
    # 行 2 の列 10〜14 が「1」（本体の nw=false）、行 3 の列 10〜14 が「2」（nw=true）。並びは nse・new・nsw・sew・nsew。
    # どちらのカーブかは本体の weg_t::select_switch_image から: nse は東の隣が北西のカーブ（北へ分かれる）とき 2 で、
    # このタイルの中では南–東のカーブを通る。十字の 1 は北西–南東が直進（南西・北東のカーブ）、2 は北東–南西が直進
    switch_arcs = {"nse": (arc_ne, arc_se), "new": (arc_ne, arc_nw), "nsw": (arc_sw, arc_nw), "sew": (arc_sw, arc_se),
                   "nsew": ((arc_sw, arc_ne), (arc_nw, arc_se))}
    if prof.get("switches", True):
        for col, (base_name, arcs) in enumerate(switch_arcs.items()):
            lines = [straight(S, N), straight(W, E)] if base_name == "nsew" else [straight(S, N) if "ns" in base_name else straight(W, E)]
            full = next(v[1] for v in jobs.values() if v[0] == base_name)
            for k, a in enumerate(arcs):
                rails = lines + (list(a) if base_name == "nsew" else [a])
                if prof.get("ex_proto") == "crossover":
                    # 試作 2: 渡り線の中央の十字。直線 2 本だけの交差（カーブなし）を十字の 1・2 に入れる。T字は通常のまま
                    if base_name == "nsew":
                        rails = [straight(S, N), straight(W, E)]
                elif prof.get("ex_proto"):
                    # 試作: ex 画像の形を 1・2 の枠で見る。T字の 1 は Y字（両側のカーブだけ、直線なし）、2 は通常のまま。
                    # 十字の 1・2 は三方分岐（東西の直線 + 東へ開く／西へ開く両側のカーブ）
                    if base_name == "nsew":
                        rails = [straight(W, E)] + ([arc_ne, arc_se] if k == 0 else [arc_nw, arc_sw])
                    elif k == 0:
                        rails = list(arcs)
                jobs[(2 + k, 10 + col)] = (f"{base_name}{k + 1}", full, None, rails)
    # prof["ex_switches"]（無くてよい）: 分岐の追加画像（ex 画像。OTRP の絵の番号 26〜35。docs/reference/way-switch-images.md の 9.4）の走行面を描く。
    # dat のキーが無いので、AMI は別に作った pak から絵を継ぎ足す（addons/ami/pack/ex_graft.py）。並びは T字の nse・new・nsw・sew（根元が東・北・西・南）:
    #   行 0 の列 10〜13: Y字分岐（26〜29）。T字のタイルに出る。走行面は根元と両隣をつなぐ 2 本のカーブだけ（直線なし）。道床はその 2 本の肩の幅だけ（#676）、壁・基盤は T字のまま
    #   行 1 の列 10〜13: 三方分岐（31〜34）。十字のタイルに出る（番号は T字の枠）。走行面は根元を通る直線と、根元と両隣をつなぐ 2 本のカーブ。
    #     道床は 3 本の経路の肩の幅だけ（#676）、壁・基盤・持ち分は十字（T字で描くと 4 本目の腕がふさがる）
    # 十字の枠の 30・35 番は自動では使われないので描かない（dat では通常の十字のセルを指す）。セルの名前の最後の _ の後ろが元の T字・十字で、
    # つながる辺（exits_of）と手前/奥の向き（near_frame）はそこから決まる
    if prof.get("ex_switches"):
        cross = next(v[1] for v in jobs.values() if v[0] == "nsew")
        for col, (base_name, root) in enumerate((("nse", "e"), ("new", "n"), ("nsw", "w"), ("sew", "s"))):
            tee = next(v[1] for v in jobs.values() if v[0] == base_name)
            arcs = list(switch_arcs[base_name])
            jobs[(0, 10 + col)] = (f"y_{base_name}", tee, None, arcs)
            through = straight(W, E) if root in "ew" else straight(S, N)
            jobs[(1, 10 + col)] = (f"three{root}_nsew", cross, None, [through] + arcs)
    # prof["end_from_edge"]（無くてよい）: 行き止まりのレールの終点を、閉じた側のタイルの端からタイル 1 辺のこの割合の所にする
    # （無ければタイルの中心。車止め・まくらぎ・汚れの帯は終点＝経路の始点に合わせて動く）
    if "end_from_edge" in prof:
        back = TILE * (0.5 - prof["end_from_edge"])
        for pos, (name, paths, slope, *rest) in list(jobs.items()):
            if name in ("s", "w", "n", "e"):
                p0, p1 = paths[0]
                jobs[pos] = (name, [[p0 - (p1 - p0).normalized() * back, p1]], slope, *rest)
    # dat オフセット -64,-32 と対応。持ち分は地面の菱形のまま（新描画位置は絵が 4px 下だが、持ち分を 4 行下げると、
    # 手前のタイルへはみ出した 2〜4 行目を手前の地面が消し、どのつなぎ目にも草の線が出た）
    # prof["anchor"]・prof["cy"]（無くてよい）: 絵の基準位置と持ち分の菱形の中心。路面軌道（道路の上に重ねる）は道路と同じ ROAD_CY
    cy = prof.get("cy", GROUND_CY)
    anchor = prof.get("anchor", 128 * SCALE + BALLAST_DY)
    set_anchor(anchor)
    cells = {}
    parts = track_sheet_parts(prof)
    # prof["bed_fills"]（無くてよい）: 分岐のすき間を埋める層。部品の名前 → (上面の半幅, 板の下面の高さ, 板の上面の高さ)。書いた順に埋める。
    # 無ければ道床（BED_FILLS）。指定した名前の部品が無いときは、埋める層が黙って消えないように止める
    bed_fills = prof.get("bed_fills", BED_FILLS)
    missing = [n for n in prof.get("bed_fills", ()) if not any(p.name == n for p in parts)]
    if missing:
        raise SystemExit(f"[track_sheet] {profile}: bed_fills の部品が無い: {' '.join(missing)}")
    # prof["diag_curves"]（無くてよい）: pak128 標準の線路と同じく、カーブを斜めの絵で表す。カーブのセルは描かず（dat が斜めのセルを指す）、
    # T字・十字・分岐の絵のカーブを、同じ 2 辺をつなぐ斜めの直線にする。斜めの部分は斜めのセルと同じ幅・下げ幅で作り、隣の斜めのタイルとつなぐ
    # 壁の版でも使える: 直線と斜めの部分を 1 回の assemble で組み、斜めの部分だけ横幅の倍率と下げ幅を変える（path_opts）ので、
    # 壁の添字（pi）・分岐の通り道の削り（corridor）・基盤の削り（_beyond_prisms）が全部の経路で合う
    diag_of = {}
    # prof["diag_curve_cells"]（無くてよい）: カーブのセルだけを斜めの直線にし、T字・十字・分岐の絵のカーブは弧のままにする
    # （AMI のリニアの way。重ねるガイド・チューブは diag_curves で、カーブは斜めの形が元。弧の壁は切り口の面が縦の線で出た。#418）
    if prof.get("diag_curves") or prof.get("diag_curve_cells"):
        diag_paths = {id(arc_sw): ("diag_sw", straight(S, W, ext=2.5)), id(arc_nw): ("diag_nw", straight(N, W, ext=2.5)),
                      id(arc_ne): ("diag_ne", straight(N, E, ext=2.5)), id(arc_se): ("diag_se", straight(S, E, ext=2.5))}
        swap = lambda ps: [diag_paths[id(p)][1] if id(p) in diag_paths else p for p in ps]
        # prof["curve_cells"]（無くてよい）: カーブのセルも斜めの形で描く（基盤の版。dat の image[sw] などがこのセルを指す）。
        # 斜めのセルとの違いは、基盤の壁の無い側を削らないことだけ（_diag_open_cut は近い斜めの分け合うタイル用）。
        # 複線の直角の曲がりでは、内側の線のカーブのタイルの外側半分が、外側の線の直線の基盤とつながる（削ると草の三角が残った）
        fresh = {"curve_sw": (S, W), "curve_nw": (N, W), "curve_ne": (N, E), "curve_se": (S, E)}
        keep_curves = prof.get("curve_cells") or prof.get("diag_curve_cells") or prof.get("curve_bend")
        jobs = {k: ((v[0], [straight(*fresh[v[0]], ext=2.5)], v[2]) if v[0].startswith("curve_") else
                    (v[0], swap(v[1]), v[2], *[swap(r) for r in v[3:]]) if prof.get("diag_curves") else v)
                for k, v in jobs.items() if keep_curves or not v[0].startswith("curve_")}
        # prof["curve_bend"]（無くてよい。辺から折れ点までの長さ）: カーブのセルを、辺から直線で入って 45 度に折れる形（edge_bend）にする。
        # 基準面の下げ（bed 2px）で直線は辺を横切る点が辺に沿って動くが、画面で縦向きの斜め（sw・ne）は自分の線の上を滑るだけで動かず、
        # 直線のセルとの継ぎ目に左右逆向きの 2px の段が出た。直線の部分は隣の直線のセルと同じ点を通る（#1882）
        if prof.get("curve_bend"):
            jobs = {k: (v[0], [edge_bend(*fresh[v[0]], prof["curve_bend"])], v[2]) if v[0] in fresh else v for k, v in jobs.items()}
        diag_of = {id(p): n for n, p in diag_paths.values()}
    if "only" in prof:
        jobs = {k: v for k, v in jobs.items() if v[0] in prof["only"]}
    if ONLY:
        jobs = {k: v for k, v in jobs.items() if v[0] in ONLY + ("ns",)}  # ns はカーソルにも使うのでいつも描く
    if "walls" in prof or not prof.get("close", True):
        # prof["close"]（無くてよい。既定は真）: 偽なら近い斜めの絵を描かない（跨座式モノレール。手本の iss の dat に近い斜めのキーが無い）。
        # 側壁・高架の版は近い斜めの絵を持たない。本体は、近い斜めの絵が無い way の近い斜めを「1 タイルに 2 本の way」で作るので、
        # 奥の線を back、手前の線を front の版にでき、2 本の間に壁が立たない（絵があると十字 1 本の way になり、両方が同じ版になる）
        jobs = {k: v for k, v in jobs.items() if not v[0].startswith("close")}
    # 坂のタイルから始まる橋の端（Start・Start2）: 平らな橋の絵の下に、坂の地面までの躯体を足す。
    # 本体の slope_t::north は南が高い坂で、そのとき Start[N] が使われる（東西も同じく、名前と反対の側が高い）
    grounds = {}
    if prof.get("starts"):
        high = {"n": lambda x, y: (half - y) / TILE, "s": lambda x, y: (y + half) / TILE,
                "e": lambda x, y: (half - x) / TILE, "w": lambda x, y: (x + half) / TILE}
        for j, d in enumerate("nsew"):
            for col, steps, pre in ((j, 1, "start"), (5 + j, 2, "start2")):
                jobs[(3, col)] = (f"{pre}_{d}", [straight(S, N) if d in "ns" else straight(W, E)], None)
                grounds[f"{pre}_{d}"] = (lambda f, n: lambda x, y: n * H * (f(x, y) - 1))(high[d], steps)
    groups = prof.get("groups", ("body",))
    # 雪の絵は下の 4 行に同じ並びで置く（dat の image[..][1]）。汚れは、雪の絵では雪の上の汚れ（灰色）に差し替える
    # 行の並び: 奥の絵 4 行 →（手前の絵 4 行）→ 雪の奥の絵 4 行 →（雪の手前の絵 4 行）
    block = way_snow_rows("front_row" in prof)
    # prof["diag_widths"]（無くてよい）: 斜めの部分の横幅の倍率を替える（Part.width の名前 → 倍率。指定の無い名前は DIAG_WIDTHS のまま。#532）
    diag_widths = {**DIAG_WIDTHS, **prof.get("diag_widths", {})}
    # prof["wall_sheet"]（無くてよい）: 壁を way の絵に焼き込まず、この名前の way-object のシートに分ける（AMI の基盤の版と壁。ADR 0003）。
    # way のシートには壁を除いた本体（基盤は壁の位置で止まる）を、壁のシートには壁だけを描く
    wall_sheet = prof.get("wall_sheet")
    # prof["write_walls"]（無くてよい。既定は真）: 偽なら、壁を way の絵から分けるが、壁の way-object のシートは書かない
    # （高架の版。壁は地上の版と同じ way-object を重ねるので、高架の対象では描かない。壁の層も描かない）
    write_walls = prof.get("write_walls", True)
    wcells = {}
    # prof["skin"]（無くてよい）は夏の絵だけ、prof["snow_skin"]（無くてよい）は雪の絵だけの材質の差し替え（部品の名前 → 材質）。
    # prof["snow_groups"]（無くてよい）は雪の絵だけで足す部品のまとまり
    variants = [(0, "", track_profile_skin(prof, groups), groups)]
    if prof.get("snow"):
        variants.append((block, "_snow", track_profile_skin(prof, groups, snow=True), groups + prof.get("snow_groups", ())))
    for row0, suffix, skin, grp in variants:
        for pos, (name, paths, slope, *rails) in jobs.items():
            clear_models()
            # 画面で横向きの斜め（nw・se）は下げ幅を半分にする（datum_move の div）。斜めは横幅も細くする。
            # diag_curves のカーブのセル（curve_cells）は斜めのセルと同じ形
            shape = name.replace("curve_", "diag_") if diag_of and name.startswith("curve_") and not prof.get("curve_bend") else name
            div = 2 if shape in ("diag_nw", "diag_se", "close1") else 1
            widths = diag_widths if shape.startswith(("diag_", "close")) else None
            # 架線の柱・梁（catenary_support）は経路ごとには作らない（分岐・十字に経路ごとの門を作らない。トロリ線は通常の絵では全部の経路、分岐の絵では走行面の経路）。
            # 分岐・十字は下で、通り抜ける直線にだけ作る
            cell_grp = grp if len(paths) == 1 else tuple(g for g in grp if g != "catenary_support")
            kw = dict(widths=widths, div=div, groups=cell_grp, ends=name in ("s", "w", "n", "e"), skin=skin)
            if prof.get("wall_sheet") and slope:
                # 壁を way-object に分ける版の坂: 壁をタイルの外へ長めに残す。坂では基準面の動きが平地と違い、
                # 上がった側の端の最後の列が欠けて、隣の平らなタイルの壁との間に 1px のすき間が出た（持ち分は render_layers で 1 列広げる）
                kw["tall_pad"] = SLOPE_WALL_PAD
            elif "tall_pad" in prof:
                # prof["tall_pad"]（無くてよい）: 高さのある部品を辺より長く残す余白（既定 TALL_PAD。跨座式の桁は 0.05: 角で端面が外へ出ないように。#375）
                kw["tall_pad"] = prof["tall_pad"]

            def build(ps, pths, fill=True):
                # fill: True=凸包の埋めを足す、False=足さない、"flat"=埋めだけを、床の高さの薄い板にして返す（高架の分岐の絵。#676）
                # diag_curves の斜めの部分は、斜めのセルと同じ幅・下げ幅で組む（同じ assemble の中で、経路ごとに変える）
                # prof["diag_replace"]（無くてよい）: 斜めの部分だけ部品を差し替える（部品の名前 → 部品。ラダー軌道の分岐の側のまくらぎ。AMI #67）
                opts = {i: (diag_widths, 2 if diag_of[id(p)] in ("diag_nw", "diag_se") else 1, prof.get("diag_replace", {}))
                        for i, p in enumerate(pths) if id(p) in diag_of}
                # 分岐の絵の走行面（fill が偽で呼ぶ）の斜めの枝には、本線の軸の印を付ける。path_opts は添字なので、付け替えても効く
                axes = switch_cut_axes(name)
                built = pths if fill or not axes else [SwitchBranch(p, axes) if id(p) in diag_of else p for p in pths]
                out = [] if fill == "flat" else assemble(ps, built, prof["datums"], slope, **dict(kw, path_opts=opts or None))
                # prof["cell_fills"]（無くてよい）: セルの経路全部から作る部品。(部品, make) の組で、make(経路の一覧) が形（path, k → 形）か
                # None を返す。部品の基準面の部品が ps にあるときだけ作る（分岐の絵の走行面の組には入れない）。路面軌道の T字のすき間埋め
                for fpart, make in cell_fills if fill != "flat" else ():
                    if not any(p.datum == fpart.datum for p in ps):
                        continue
                    fshape = make(pths)
                    if fshape is not None:
                        out += assemble([replace(fpart, shape=fshape)], pths[:1], prof["datums"], slope, **dict(kw, path_opts=None))
                for pname, spec in bed_fills.items() if opts and fill else ():  # fill が偽: 分岐の絵の道床は経路の肩の幅だけ（経路の間を埋めない。#676）
                    layer = next((p for p in ps if p.name == pname), None)
                    if layer is None:
                        continue
                    # 直線と斜めの層の間にできる三角のすき間を、層の上面の凸包で埋める（pak128 標準の T字・十字と同じ）。
                    # 部品の名前のままにして、材質の差し替えとレイアウト検証用モードの色をそのまま使う
                    k_diag = diag_widths.get(layer.width, 1.0)
                    if fill == "flat":
                        spec = (spec[0], spec[1], spec[1] + FLAT_FILL_H)
                    # prof["fill_open"]（無くてよい）: 埋めの板は上の面だけにする（bed_fill_shape の sides。AMI #1248）
                    sides = not prof.get("fill_open")
                    fill_part = replace(layer, shape=bed_fill_shape(pths, {i: k_diag for i in diag_of}, spec, sides))
                    out += assemble([fill_part], pths[:1], prof["datums"], slope, **dict(kw, widths=None))
                return out
            if rails:
                # 分岐の絵: 走行面（rail の基準面の部品）と、架線の線（まとまり catenary: トロリ線・ちょう架線・ドロッパ）だけを分岐の経路で作る
                # （線路の無い向きの上に線が残らないように。1・2 の絵も、分岐の追加画像〔ex_switches のセル〕も同じ。AMI #1565）。
                # 柱・梁（catenary_support）は通り抜ける直線にだけ作る（cell_grp と下の _through_paths）
                # prof["switch_wires_all"]（無くてよい）: 1・2 の分岐の絵の架線の線を、T字・十字と同じに全部の経路へ張る（AMI #1614。
                # dat がこのセルを指さない物で、配っている絵と同じに描くため。分岐の追加画像のセルは走行面の経路のまま）
                wires_all = prof.get("switch_wires_all") and not name.startswith(("y_", "three"))
                on_rails = lambda p: p.datum == "rail" or (p.group == "catenary" and not wires_all)
                # 道床の層（bed_fills の部品）も走行面の経路（直線 + 斜め）の肩の幅だけに敷く。線路の無い向きには敷かず、
                # 経路の間のすき間も埋めない（凸包の埋めは T字・十字・分岐の絵 1・2 の外の通常のセルだけ。#676）
                on_bed = lambda p: p.name in bed_fills and p.group == "body"
                obs = (build([p for p in parts if not on_rails(p) and not on_bed(p)], paths)
                       + build([p for p in parts if on_rails(p) or on_bed(p)], rails[0], fill=False))
                if prof.get("elev_body"):
                    # 高架は、道床を消した所に出る基盤の上面が周りの道床より明るく浮くので、その所だけ道床と同じ色の薄い板
                    # （高さ FLAT_FILL_H）を敷く。外側の帯（基盤の上面のまま）と道床の高さは変えない（#676）
                    obs += build([p for p in parts if on_bed(p)], paths, fill="flat")
            else:
                obs = build(parts, paths)
            if "catenary_support" in grp and len(paths) > 1:
                # T字・十字（分岐の絵・ex 画像のセルも）の柱・梁・吊り金具は、通り抜ける直線の経路にだけ、直線のセルと同じ形で作る。
                # 柱は版の壁の側だけ（select_walls）に立ち、梁は壁の無い側へタイルの端まで延びて、渡り線の上を横切る。
                # 無いと、渡り線の T字のタイルは線だけになり、画面で縦向きの斜めの線が線路の間に立つ細い柱に見えた（AMI #101）
                obs += assemble([p for p in parts if p.group == "catenary_support"], _through_paths(paths),
                                prof["datums"], slope, **dict(kw, groups=("catenary_support",)))
            if slope and prof.get("ramp_body_under_base"):
                # 端の坂の躯体（rampbody）の上面を、基盤の上面（坂の面）より少し下へ下げる（道路の road_sheet と同じ）。assemble は上面を
                # 地面より 0.02 上に止めるので、坂の低い端で、手前へ動かした基盤（上面は坂の面の高さ）より上に出た。道床・壁の外の
                # 角に躯体の上面がのぞき、雪の絵では雪にならない灰色の小片に見えた（AMI #44。夏は基盤と同じ灰色で見えない）
                for ob in [ob for ob in obs if ob.get("pname") == "rampbody"]:
                    for v in ob.data.vertices:
                        h = slope(v.co.x, v.co.y)
                        v.co.z = min(v.co.z, h - 0.06) if v.co.z > 0.01 else min(0.0, h - 0.08)
            side = prof.get("walls", "both")
            # 行き止まりの終点をタイルの中心から動かした版（end_from_edge）は、経路の中心が開いた側へ寄り、側壁の手前/奥の判定が
            # ずれる（タイルの端まで延ばした手前の側壁が奥の絵になる）。手前/奥をタイルの中心から測る
            origin = Vector((0, 0, 0)) if "end_from_edge" in prof and name in ("s", "w", "n", "e") else None
            kept = select_walls(obs, name, paths, side, origin=origin)
            if side in ("back", "center") and name.startswith("diag_"):
                # back・center の斜めは橋脚を描かない。手前にいつも front の線があり、その橋脚で足りる。
                # 描くと、画面で横向きの斜めでは柱の上が手前の線の床に重なって暗い点線に見えた
                for ob in [ob for ob in obs if ob.name.startswith("pier")]:
                    obs.remove(ob)
                    bpy.data.objects.remove(ob, do_unlink=True)
            if prof.get("curve_bend") and name in ("curve_sw", "curve_ne") and prof.get("cull_diag_wall_ends"):
                for ob in kept:  # 画面で縦向きの斜めの側壁と同じく、切り口から見える裏面を描かない（横幅の倍率では見分けられない）
                    ob["cull_back"] = True
                    if side in ("back", "front"):
                        _trim_bend_leg(ob, name, prof["curve_bend"], side)
                    elif side == "both" and near_camera([ob], near_frame(name, paths, origin)):
                        obs.append(_split_bend_leg(ob, name, prof["curve_bend"]))
            mask_slope = slope
            kb = (widths or {}).get("bed", 1.0)
            trim_end_walls(kept, paths, kb, datum_move(prof["datums"]["bed"], slope, div))
            if "catenary_support" in grp:
                trim_catenary(obs, kept, paths, kb, datum_move(prof["datums"]["bed"], slope, div))
            if "base" in grp:
                bmat = (skin or {}).get("base", _M_BASE)
                # prof["elev_body"]（無くてよい）: 高架の躯体（桁）を基盤の下に足す。基盤と同じ決め方で、壁のある側は壁の外の面から
                # ELEV_BODY_INSET 内で止め（床の縁が見える）、壁の無い側はタイルの端まで（並べた線の躯体とつながる）
                body_kw = dict(z0=-BASE_H, depth=ELEV_BODY_D, name="elev_body", wu=WALL_U - prof.get("body_inset", ELEV_BODY_INSET))
                if "body_inset" in prof:
                    # 床の縁にそろえた桁（#1328）は、升の外の余りが線の端と斜めの角から突き出すので、升ちょうどか、ごくわずか外で切る
                    body_kw["pad"] = 0.0 if name.startswith(("diag_", "curve_")) else 0.05
                if name == "single":
                    # 1 タイルだけの軌道: 線路も壁も置かず、タイル全面の基盤だけにする（高架のすき間を埋める景観用）
                    for ob in obs:
                        bpy.data.objects.remove(ob, do_unlink=True)
                    obs = [build_base([], paths, kb, prof["datums"]["bed"], slope, div, bmat)]
                    if prof.get("elev_body"):
                        obs.append(build_base([], paths, kb, prof["datums"]["bed"], slope, div, _M_ELEV_BODY, **body_kw))
                else:
                    open_cut = _diag_open_cut(kept, paths[0]) if name.startswith("diag_") else None
                    obs.append(build_base(kept, paths, kb, prof["datums"]["bed"], slope, div, bmat, extra_cut=open_cut))
                    # prof["trim_base_ends"]（無くてよい）: 平らな直線・斜め・カーブの基盤の、線路が抜ける 2 辺の切り口を切る（AMI #2003）
                    if prof.get("trim_base_ends") and not slope and (name in ("ns", "ew") or name.startswith(("diag_", "curve_"))):
                        trim_base_ends(obs[-1], paths[0], bmat)
                    if prof.get("elev_body"):
                        # 斜めの壁の無い側は、基盤と同じ下ほど中心線へ寄る切り口にし、路盤の面の高さで近い斜めの 2 本の真ん中より内を通す。
                        # 縦に切ると、奥の線の躯体の切り口（カメラを向く暗い面）が手前の線の床の上に三角に出た（2026-11-18、ゲームで確認）
                        body_cut = (_diag_open_cut(kept, paths[0], inset=ELEV_BODY_DIAG_INSET)
                                    if name.startswith("diag_") else None)
                        obs.append(build_base(kept, paths, kb, prof["datums"]["bed"], slope, div, _M_ELEV_BODY, extra_cut=body_cut,
                                              **body_kw))
                if name in grounds:
                    obs.append(build_start_body(paths[0], grounds[name], prof["datums"]["bed"], _M_BASE))
                    mask_slope = grounds[name]  # 持ち分を、坂の地面まで下へ広げる
            if prof.get("bridge_dress"):
                # prof["bridge_dress"]（無くてよい）: 橋の躯体を、桁と端の台の桁座に差し替える関数（bridge_parts の bridge_dress。#1220）
                prof["bridge_dress"](obs, paths[0], "start" if name in grounds else "ramp" if slope else None, slope, grounds.get(name))
            if "curve_end_stubs" in prof and name == "curve_sw":
                obs += _curve_end_stubs(prof, parts, side, slope, skin)
            if len(paths) > 1:
                # prof["junction_no_shadow"]（無くてよい）: 経路が 2 本以上のセル（T字・十字と、その分岐・ex 画像の絵）では、
                # この名前の部品は影を落とさない。跨座式の桁は、曲がりの桁の影が直線の桁の側面に暗い三角で出た（AMI #535）
                for ob in obs:
                    if ob.get("pname") in prof.get("junction_no_shadow", ()):
                        ob.visible_shadow = False
            if wall_sheet and len(paths) > 1 and "wall_stubs_min" in prof:
                drop_wall_stubs(kept, prof["wall_stubs_min"], prof.get("wall_stubs_keep_side", False))  # 基盤の切り抜きの後（基盤の絵は変えない）
            if wall_sheet and len(paths) > 1 and prof.get("wall_corners_drop"):
                drop_corner_walls(obs, kept, paths, side)  # 同じく基盤の切り抜きの後。両側の壁の版（both）の角は残す（#1297）
            cname = f"{prof['sheet']}{suffix}_{name}"
            # 持ち分を下へ広げる行数（prof["lower"]。高架の躯体）。地面に接する橋の端（solid の坂・坂から始まる端）では広げない。
            # 坂の低い側では、基盤・躯体が地面より下にあり、広げると地面の下の部分が描かれて、隣の地上の線路の上に帯（基盤の端の面）と、
            # 手前の壁の下に三角が出た（AMI の橋。2026-11-18、ユーザーの確認用の保存データ）。坂の躯体・Start の躯体は solid・grounds で地面まで描く
            lower = 0 if prof.get("solid") and (slope or name in grounds) else prof.get("lower", 0)
            own_exits = track_own_exits(prof, name)
            # prof["slope_spill"]（無くてよい。既定は spill）: 坂のタイルだけ spill を替える。spill 0 の線路は、拡大・縮小の表示で
            # 坂の下の端に地面の色の線が出た（AMI の旧描画位置。#1961）。平らなタイルの絵は変えない
            spill = prof.get("slope_spill", prof["spill"]) if slope else prof["spill"]
            if wall_sheet and any(ob.get("tall") for ob in obs):
                # 壁を way-object に分ける版: 本体（壁なし）は way のシート、壁は way-object のシート（夏の絵だけ）へ
                body, wback, wfront = render_layers(cname, obs, True, own_exits, mask_slope, cy, spill, prof.get("rise", WALL_RISE),
                                                    prof.get("solid", False), lower, separate=True,
                                                    tall_layers=row0 == 0 and write_walls,
                                                    frame=near_frame(name, paths, origin),
                                                    cull_diag_wall_ends=prof.get("cull_diag_wall_ends", False),
                                                    wall_foot=prof.get("wall_foot", 0))
                cells[(pos[0] + row0, pos[1])] = body
                if wback:
                    wcells[pos] = wback
                if wfront:
                    wcells[(pos[0] + WALL_FRONT_ROW, pos[1])] = wfront
            elif any(ob.get("tall") for ob in obs):
                # 手前の絵を持たない物（front_row が無い）は、高さのある部品を手前と奥に分けず、奥の絵に重ねる（跨座式の桁。#375）
                cells[(pos[0] + row0, pos[1])], front = render_layers(cname, obs, "front_row" in prof, own_exits, mask_slope, cy,
                                                                      spill, prof.get("rise", WALL_RISE), prof.get("solid", False),
                                                                      lower, frame=near_frame(name, paths, origin),
                                                                      cull_diag_wall_ends=prof.get("cull_diag_wall_ends", False),
                                                                      wall_foot=prof.get("wall_foot", 0))
                if front:
                    cells[(pos[0] + row0 + prof["front_row"], pos[1])] = front
            else:
                cells[(pos[0] + row0, pos[1])] = render_cell(cname, own_exits, slope=mask_slope, cy=cy, spill=spill,
                                                             solid=prof.get("solid", False), lower=lower)

    if prof.get("piers"):
        # 橋脚: 橋の下の地面のタイルに立つ柱（高さ 1 段）。線路の向きに直角に長い。(2, 0) が南北の橋、(2, 1) が東西の橋
        # prof["pier_box"]（無くてよい）: (線路を横切る向きの長さ, 線路に沿う向きの長さ, 材質)。無ければ POC の橋の柱（PIER_L × PIER_W、壁の材質）
        set_anchor(128 * SCALE)
        across, along, pmat = prof.get("pier_box", (PIER_L, PIER_W, _M_WALL))
        for col, (sx, sy) in enumerate(((across, along), (along, across))):
            clear_models()
            mesh_object("pier", *box(0, 0, H / 2, sx, sy, H), material(*pmat))
            cells[(2, col)] = render_cell(f"{prof['sheet']}_pier{col}")
        set_anchor(anchor)

    # 確認用: タイル菱形そのもの（基準位置の検証に使う。シートには入れない）
    set_anchor(128 * SCALE)
    clear_models()
    v, f = box(0, 0, -0.001, TILE, TILE, 0.002)
    mesh_object("tile", v, f, material("tile", (0.5, 0.5, 0.5)))
    render_cell("check_tile_flat")
    for ob in bpy.context.scene.objects:
        if ob.type == "MESH" and ob.name == "tile":
            for vert in ob.data.vertices:
                vert.co.z += H * (vert.co.y + TILE / 2) / TILE
    render_cell("check_tile_up12")

    # アイコン: 線路を大きく斜めに通し、左上に最高速度を書く
    clear_models()
    assemble(track_body_parts(prof), [straight((0, -12), (0, 12), ext=0.6)], clip=False)
    if profile == "trial":
        cells[(0, 0)] = render_icon("track_trial_icon", 0.5, shift=(-0.14, 0.2), label="100", style="track", badge="T")
        # カーソル: 直線の絵の上に、最高速度を書く（アイコンと同じ色の札）
        clear_models()
        assemble(parts, [straight(S, N)], prof["datums"], groups=groups, skin=track_skin(groups))
        cells[(0, 1)] = render_cursor("track_trial_cursor", "100", "track")
    elif prof.get("wall_only"):
        pass  # way のシートを書かない版（下）
    elif "walls" in prof or "band" in prof:
        # 側壁のバリエーションは右下の印（S・B・C・F）、橋は下の帯で区別する
        # prof["badge"]（無くてよい）: 右下の印。無ければ版（walls）の印。None で印なし（橋）
        cells[(0, 0)] = render_icon(prof["sheet"] + "_icon", 0.5, shift=(-0.14, 0.2), label=prof.get("label", "100"), style="track",
                                    badge=prof.get("badge", ICON_BADGE.get(prof.get("walls"))), band=prof.get("band"))
        cells[(0, 1)] = cells[(0, 2)]
    else:
        # 一時ファイルの名前はシートごとに分ける（render_parallel で同時に描くと、同じ名前の一時ファイルを取り合って別のシートのアイコンが入った。2026-11-21）
        cells[(0, 0)] = render_icon(prof.get("sheet", "track") + "_icon", 0.5, shift=(-0.14, 0.2), label=prof.get("label", "100"))
        cells[(0, 1)] = cells[(0, 2)]  # カーソルは ns と同じ絵

    rows = block * (2 if prof.get("snow") else 1)
    # prof["wall_only"]（無くてよい）: way のシートを書かず、壁の way-object のシートだけを書く（架線つきの壁。way は基盤の版と同じ絵なので、
    # 基盤の版の対象が書く。prof["sheet"] は作業ファイル（work/）の名前にだけ使うので、基盤の版と別の名前にする）
    if not prof.get("wall_only"):
        make_sheet(cells, rows, 15 if any(c >= 10 for _, c in cells) else 10, os.path.join(SRC, prof["sheet"] + ".png"))
    if wall_sheet and write_walls:
        # 壁の way-object のアイコン（仮の絵。way と同じ絵に、印と W を書く）とカーソル（直線の奥の壁）
        clear_models()
        assemble(track_body_parts(prof), [straight((0, -12), (0, 12), ext=0.6)], clip=False)
        if SCALE > 1 and prof.get("walls"):  # 壁のある版だけ（路面軌道の架線は壁が無い）
            for col in (5, 6, 7, 8):  # 行き止まり（s・w・n・e）の手前の絵
                if (WALL_FRONT_ROW, col) in wcells:
                    _heal_wall_top(wcells[(WALL_FRONT_ROW, col)])
        wcells[(0, 0)] = render_icon(wall_sheet + "_icon", 0.5, shift=(-0.14, 0.2), label=prof.get("wall_label", "W"), style="track",
                                     badge=ICON_BADGE.get(prof.get("walls")), keep=prof.get("wall_icon_keep", False))
        ns = wcells.get((0, 2)) or wcells.get((WALL_FRONT_ROW, 2))  # front の版の直線は手前の絵だけ
        ns = ns or wcells.get((0, 5))  # 側壁の無い版（center）は、行き止まりの端の壁の絵をカーソルにする
        if ns:
            wcells[(0, 1)] = ns
        make_sheet(wcells, 2 * WALL_FRONT_ROW, 15 if any(c >= 10 for _, c in wcells) else 10, os.path.join(SRC, wall_sheet + ".png"))


def _pier_jobs():
    """橋脚のシートのセル: (行, 列) → (名前, [(中心, 向き), ...], 坂)。セルの位置は線路の way と同じ（行 0〜3）。
    中心と向きは単柱の橋脚（pier_sheet）の柱の位置。門型（pier_gate_sheet）は名前と坂だけを使う"""
    half = TILE / 2
    N, S, E, W, O = (Vector((0, half)), Vector((0, -half)), Vector((half, 0)), Vector((-half, 0)), Vector((0, 0)))
    NS, EW = N - S, E - W
    mid = lambda a, b: ((a + b) / 2, b - a)  # 斜め: 2 辺の中点を結ぶ経路の中ほどと向き
    up = lambda n, f: (lambda x, y: n * H * f(x, y) / TILE)
    jobs = {  # (行, 列): (名前, [(中心, 向き), ...], 坂)
        (0, 2): ("ns", [(O, NS)], None), (0, 3): ("ew", [(O, EW)], None),
        (0, 5): ("s", [(O, NS)], None), (0, 6): ("w", [(O, EW)], None),
        (0, 7): ("n", [(O, NS)], None), (0, 8): ("e", [(O, EW)], None), (0, 9): ("single", [(O, NS)], None),
        (2, 0): ("diag_sw", [mid(S, W)], None), (2, 1): ("diag_nw", [mid(N, W)], None),
        (2, 2): ("diag_ne", [mid(N, E)], None), (2, 3): ("diag_se", [mid(S, E)], None),
        (2, 4): ("close1", [mid(N, W), mid(S, E)], None), (2, 9): ("close2", [mid(N, E), mid(S, W)], None),
        (3, 5): ("nse", [(O, NS)], None), (3, 6): ("new", [(O, EW)], None), (3, 7): ("nsw", [(O, NS)], None),
        (3, 8): ("sew", [(O, EW)], None), (3, 9): ("nsew", [(O, NS)], None),
    }
    for n, base in ((1, 0), (2, 5)):
        pre = "up" if n == 1 else "up2_"
        jobs[(1, base)] = (f"{pre}12", [(O, NS)], up(n, lambda x, y: y + half))
        jobs[(1, base + 1)] = (f"{pre}9", [(O, EW)], up(n, lambda x, y: half - x))
        jobs[(1, base + 2)] = (f"{pre}3", [(O, NS)], up(n, lambda x, y: half - y))
        jobs[(1, base + 3)] = (f"{pre}6", [(O, EW)], up(n, lambda x, y: x + half))
    if ONLY:
        jobs = {k: v for k, v in jobs.items() if v[0] in ONLY + ("ns",)}
    return jobs


def _pier_top_bottom():
    """橋脚の上端（高架の躯体の下面より PIER_TOP_OVERLAP 上）と下端（地面より PIER_FOOT 下）"""
    return ELEV_STEPS * H - BASE_H - ELEV_BODY_D + PIER_TOP_OVERLAP, -PIER_FOOT


def _pier_place(ob, datums, name, slope):
    """橋脚の形を高架の床と同じ基準面で動かし、坂を当てる（単柱・門型で共通）。
    close1 は nw と se の 2 本で、どちらも画面で横向きの斜め（div 2）。close2 は縦向き（div 1）"""
    div = 2 if name in ("diag_nw", "diag_se", "close1") else 1
    move = datum_move(datums["bed"], slope, div)
    if move is not None:
        for v in ob.data.vertices:
            v.co += move
    if slope:
        apply_slope(ob, slope)


def _pier_rows(depth):
    """高さ depth が画面で占める行数（切り上げて 1 行の余り）"""
    return math.ceil(depth * PX_PER_UNIT * math.sin(math.radians(60))) + 1


def _pier_cell(cname, slope, cy=GROUND_CY, below=0):
    """橋脚のセルを描き、持ち分（地面の菱形を上へ PIER_RISE 行広げた範囲）で切る。輪郭の半透明の画素は捨てる。
    cy は菱形の中心の行（道路用の橋脚は道路と同じ ROAD_CY）。below は下へも広げる行数（下の段の橋脚につなぐ脚は地面より下まで描く）"""
    img = load_rgba8(render_cell(cname)).copy()
    m = _ground_mask(slope, None, cy)
    cut_alpha(img, 250, spread_rows(m, up=PIER_RISE, down=below))
    path = os.path.join(WORK, cname + "_full.png")
    save_rgba(path, img)
    return path


def _pier_cap(c, d, k, col_across, top, datums, name, slope):
    """橋脚の頭の梁（#525。寸法のキー pier.cap_across があるときだけ）。k は柱の斜めの倍率で、梁の長さも同じだけ縮める"""
    if PIER_CAP_ACROSS is None:
        return
    ob = mesh_object("pier_cap", *pier_cap_mesh(c, d, PIER_CAP_ACROSS * k, col_across, top - PIER_TOP_OVERLAP, top), material(*_M_PIER))
    _pier_place(ob, datums, name, slope)


def _pier_spots(name, c, d):
    """橋脚の柱の中心。寸法のキー pier.end_inset があるときだけ、直線と坂は線の向きの両端の 2 本（#525）。ほかの形は中央のまま"""
    if PIER_END_INSET is None or not (name in ("ns", "ew") or name.startswith("up")):
        return [c]
    k = d.normalized() * (TILE / 2 - PIER_SIZE / 2 - PIER_END_INSET)
    return [c + k, c - k]


# 端に立てる脚（pier_sheet の end_legs。AMI #659）の切り口に下から敷く写しのずらし（画素。奥の側へ）。半透明の画素を捨てるので、
# 隣のタイルの半分との間に 1px のすき間が出る。値は pak256 が同じ直しに使う値（pak256 #499）で、128 でも同じ値で線が消えた
_PIER_UNDER_SHIFT = {"x": -2, "y": 2}  # 経路の向き → 横（縦は上へ 1）


def _pier_exits(name, d):
    """端に立てる脚の形を作る、セルのつながる辺。斜め（近い斜めを含む）と 1 タイルは空（中央の柱のまま）"""
    if name.startswith("up"):
        return "ns" if abs(d.y) > abs(d.x) else "ew"
    return name if set(name) <= set("nsew") else ""


def _pier_box_body(c, d, along, across, z0, z1, edge=None):
    """橋脚の形と材質の既定（箱）。pier_sheet の body と同じ引数: 中心、線に沿う向き、沿う長さ、横切る長さ、下端と上端の高さ、
    edge は隣のタイルの半分と合わせる側（d の向きなら 1、無ければ None）"""
    return (*box(c.x, c.y, (z1 + z0) / 2, along, across, z1 - z0, rot=math.atan2(d.y, d.x)), material(*_M_PIER))


def _pier_end_cell(cname, exits, slope, datums, cy, top, across, foot=0.0, body=_pier_box_body):
    """端に立てる脚のセル（AMI #659）: つながる辺に沿う向きの長さが半分の脚（隣のタイルの半分と合わさって境に 1 本になる）。
    行き止まりは閉じた端にも全部の長さの脚。中央の柱は置かない。
    柱は基準面で動かさず（地面の菱形とずれて下端が欠ける）上端だけを同じ分下げ、下端は地面の高さで止める（pak256 #499）。
    foot は地面より下へ伸ばす長さ（下の段の橋脚につなぐ脚。下端も上端と同じ分下げる）"""
    drop = datums["bed"].drop / (PX_PER_UNIT * math.sin(math.radians(60)))
    top -= drop
    bottom = -(foot + drop) if foot else 0.0
    below = _pier_rows(-bottom) if foot else 0
    half = TILE / 2
    dirs = {"n": Vector((0, 1)), "s": Vector((0, -1)), "e": Vector((1, 0)), "w": Vector((-1, 0))}
    legs = [(dirs[e] * (half - PIER_SIZE / 4), dirs[e], PIER_SIZE / 2, 1) for e in exits]
    closed = [(-dirs[exits] * (half - PIER_SIZE / 2), -dirs[exits], PIER_SIZE, None)] if len(exits) == 1 else []

    def render(part, name, behind=()):
        """part の脚を描く。behind の脚は写さず影も落とさず、part を隠す所だけを抜く"""
        clear_models()
        for leg in (*part, *behind):
            c, d, size, edge = leg
            make = getattr(body, "closed_end", body) if leg in closed else body  # 閉じた端の脚だけの色（AMI #1269）
            ob = mesh_object("pier", *make(c, d, size, across, bottom, top, edge))
            _pier_place(ob, FLAT, name, slope)
            if leg in behind:
                ob.is_holdout, ob.visible_shadow = True, False
        return _pier_cell(name, slope, cy, below)

    path = render(legs + closed, cname)
    img = load_rgba8(path).copy()
    by_axis = {axis: [g for g in legs if (abs(g[1].x) > abs(g[1].y)) == (axis == "x")] for axis in _PIER_UNDER_SHIFT}
    if body is not _pier_box_body and all(by_axis.values()):
        # T字・十字の角: 直交する脚の影が切り口の脇の面に落ちると、隣のタイルの半分（影が無い）との境に暗い縦の筋が出る（#1220）。
        # 向きごとに分けて描いて重ね、向きの境で落ちる半透明の画素だけを、まとめて描いた絵で埋める
        for axis, other in (("x", "y"), ("y", "x")):
            alone = load_rgba8(render(by_axis[axis], f"{cname}_{axis}_lit", by_axis[other]))
            img = np.where(alone[..., 3:4] > 0, alone, img)
    for axis, dx in _PIER_UNDER_SHIFT.items():
        part = by_axis[axis]
        if part:
            under = np.roll(load_rgba8(render(part, f"{cname}_{axis}")), (-1, dx), axis=(0, 1))
            img = np.where(img[..., 3:4] > 0, img, under)
    save_rgba(path, img)
    return path


def pier_sheet(sheet, datums, label="P", across=PIER_SIZE * PIER_ACROSS_K, anchor=128 * SCALE + BALLAST_DY, cy=GROUND_CY, top_drop=0.0,
               diag_k=1.0, style="track", mat_skin=None, end_legs=False, single_side=None, to_lower_pier=False, body=None, shadow=None):
    """橋脚の way のシート（中身は _pier_sheet）。mat_skin（無くてよい）は描くあいだだけの材質の名前による差し替え（road_sheet と同じ）。
    body（無くてよい）は柱の形と材質を作る関数（引数は _pier_box_body と同じ、戻り値は 頂点, 面, 材質。concrete_parts.pier_body）。
    渡すと mat_skin は使わず、柱の頭の梁（pier.cap_across）も付けない。
    shadow（無くてよい）は書いたシートに影を足す関数（#1328。elev_looks.pier_shadow）"""
    with named_materials(mat_skin):
        _pier_sheet(sheet, datums, label, across, anchor, cy, top_drop, diag_k, style, end_legs, single_side, to_lower_pier, body, shadow)


def _pier_sheet(sheet, datums, label="P", across=PIER_SIZE * PIER_ACROSS_K, anchor=128 * SCALE + BALLAST_DY, cy=GROUND_CY, top_drop=0.0,
                diag_k=1.0, style="track", end_legs=False, single_side=None, to_lower_pier=False, body=None, shadow=None):
    """高架の真下の地面のタイルに敷く、橋脚の way のシート（AMI。ADR 0003）。セルの位置は線路の way と同じ（行 0〜3）。
    柱は経路の中ほど（直線・行き止まり・T字・十字はタイルの中心、斜めは斜めの部分の中ほど）の下に、線路を横切る向きに長く立つ。
    T字・十字は通り抜ける線（T字）・南北の線（十字）の向き。近い斜めの分け合うタイル（close1・close2）は 2 本の柱。
    寸法の pier.end_inset を書くと直線と坂は両端の 2 本、pier.cap_across を書くと柱の頭に梁が付く。
    上端は高架の躯体の下面（地面から ELEV_STEPS 段 − BASE_H − ELEV_BODY_D）より PIER_TOP_OVERLAP 上で、躯体に隠れる。
    高架の床と同じ基準面（datums["bed"]）で動かし、坂は高架と同じく地面の坂を当てる（本体の高架は地面の坂を引き継ぐ）。
    持ち分は地面の菱形を上へ PIER_RISE 行広げた範囲で、輪郭の半透明の画素は捨てる（高さのある部品の層と同じ）。
    anchor・cy は絵の基準位置と持ち分の菱形の中心（既定は線路の way と同じ。道路用の橋脚は道路の ROAD_CY）、
    top_drop は上端を下げる量（道路の高架は基盤を路面の板の下へ ROAD_BASE_DROP 下げてあり、躯体の下面もその分低い）。
    diag_k は斜め（近い斜めを含む）の柱の横切る向きの長さの倍率（道路は斜めの幅が直線の 1/√2）。style はアイコンの背景。
    end_legs が真なら、直線・坂・行き止まり・T字・十字は柱をタイルの端に立てる（_pier_end_cell。AMI #659）。
    single_side を渡すと、1 タイル（single）の柱を、沿う向き・横切る向きとも一辺 single_side の正四角柱にする（AMI #660）。
    柱の頭の梁（pier.cap_across）の沿う向きは PIER_SIZE のままなので、併用すると柱と形が合わない。
    to_lower_pier が真なら高架属性の橋脚（AMI #661。2 層の高架の下の段に敷く）: 脚を床の厚みの分だけ地面（このタイルの高さ）より
    下へ伸ばし、真下の地面の橋脚の上端に PIER_TOP_OVERLAP だけ重ねて 1 本の柱にする"""
    top, bottom = _pier_top_bottom()
    top -= top_drop
    capped, body = body is None, body or _pier_box_body
    foot = BASE_H + ELEV_BODY_D + top_drop if to_lower_pier else 0.0
    below = 0
    if foot:
        bottom = -foot
        below = _pier_rows(foot + datums["bed"].drop / (PX_PER_UNIT * math.sin(math.radians(60))))
    set_anchor(anchor)  # 線路の way と同じ（dat のオフセット -64,-32）
    cells, feet = {}, {}  # feet は影を落とす足元（shadow だけが使う）
    for pos, (name, piers, slope) in _pier_jobs().items():
        clear_models()
        exits = _pier_exits(name, piers[0][1]) if end_legs else ""
        if exits:
            half, to = TILE / 2, {"n": Vector((0, 1)), "s": Vector((0, -1)), "e": Vector((1, 0)), "w": Vector((-1, 0))}
            feet[pos] = ([(to[e] * (half - PIER_SIZE / 4), to[e], PIER_SIZE / 2, across) for e in exits]
                         + [(-to[e] * (half - PIER_SIZE / 2), to[e], PIER_SIZE, across) for e in exits if len(exits) == 1], slope, name)
            cells[pos] = _pier_end_cell(f"{sheet}_{name}", exits, slope, datums, cy, top, across, foot, body)
            continue
        ac = across * (diag_k if name.startswith(("diag_", "close")) else 1.0)
        along = PIER_SIZE
        if name == "single" and single_side:
            along = ac = single_side
        feet[pos] = ([(c, d, along, ac) for c, d in piers], slope, name)
        for c, d in ((s, d) for c0, d in piers for s in _pier_spots(name, c0, d)):
            ob = mesh_object("pier", *body(c, d, along, ac, bottom, top))
            _pier_place(ob, datums, name, slope)
            if capped:
                _pier_cap(c, d, ac / across, ac, top, datums, name, slope)
        cells[pos] = _pier_cell(f"{sheet}_{name}", slope, cy, below)
    # アイコンとカーソルの仮の絵（配る絵は AMI の blender/icons.py が書き直す）: 直線の柱に、文字と高架の帯。カーソルは南北の直線の柱
    clear_models()
    mesh_object("pier", *body(Vector((0, 0)), Vector((1, 0)), PIER_SIZE, across, bottom, top))
    if capped and PIER_CAP_ACROSS is not None:
        mesh_object("pier_cap", *pier_cap_mesh(Vector((0, 0)), Vector((1, 0)), PIER_CAP_ACROSS, across, top - PIER_TOP_OVERLAP, top),
                    material(*_M_PIER))
    cells[(0, 0)] = render_icon(sheet + "_icon", 0.5, shift=(-0.14, 0.2), label=label, style=style, band="elevated")
    cells[(0, 1)] = cells[(0, 2)]
    make_sheet(cells, 4, 10, os.path.join(SRC, sheet + ".png"))
    if shadow:
        shadow(os.path.join(SRC, sheet + ".png"), feet, cy)


# 盛土の way（AMI。#123）: 1 タイルの全面を楔にした法面。高い側の辺は高架と同じ高さ（ELEV_STEPS 段）で、反対の辺は地面。
# 名前 → 高さの割合 f(x, y)（0 = 地面、1 = 高架の高さ）。側（side）は front（法面が手前の南・東を向き、高い側が北・西）と back（逆）
EMB_OVERLAP = 0.25  # つながる辺で隣のタイルへ延ばす長さ（約 2px。持ち分の外は切られる）
# 盛土の way の、つながらない辺を外へ延ばす長さ（#818）。段を重ねた帯の境は互いに脚をつながず、境の辺の半透明の画素を捨てる分（_pier_cell）が
# 両側で抜けて 1px の地面の線になる。盛土の建物（EMBANKMENT_BUILDING_LIP #373）と同じ考えで、面の延長上に少し延ばす
EMB_SEAM_LIP = 0.06
# 斜めのセル（_emb_diag_solid）の斜辺を、帯の外へ（斜辺に垂直に）延ばす長さ（#1045）。斜辺は画面で縦の線で、高架 center と並べると斜辺の側の
# 縁が 1px 足りず、地面の緑が縦の線に見えた。斜辺の垂直方向の 1 単位は画面で約 12.8px（x と y それぞれ 1 ずつ動く）
EMB_DIAG_LIP = 0.08
# 閉じた斜め用の版（open_top）の斜面の頂の稜線を持ち上げる高さ（画面の画素。#1049）。H は 16px 分の高さなので、1px は H / (16 * SCALE)
EMB_TOP_LIFT_PX = 1.0
# 横に並ぶ斜め（diagc_nw）の奥の絵の、上の平らな面を手前の 2 辺で外へ出す長さ（画面で約 1px。#1352）
EMB_TOP_EAVE = 0.3
# 横に並ぶ斜めの手前の絵で、隣り合う縁石の切れ目を継ぐ帯（_emb_stair_tip）の、帯の線に沿う長さの半分（x・y それぞれ。画面で約 5px。#1396）
EMB_TIP_HALF = 0.4
# （雪の絵の行のずらし _EMB_SNOW_ROW は tools/blender/sheet_rows.py の EMBANKMENT_SNOW_ROWS。dat を書く側も同じ物を読む）


def _emb_inner(c, side):
    """曲がりの角 c が内の角（低い角だけが地面）か"""
    return c == "se" if side == "front" else c in ("nw", "ne", "sw")


def _emb_crease(name, side):
    """上が平らなセルの、平らな面と法面の境を決める一次式（段。値が ELEV_STEPS の線が境。paved_top に渡す）。箱（法面の無いセル）は None"""
    if not name.startswith("corner_"):
        return None
    f = [_EDGE[_OPPOSITE[d]] for d in name[len("corner_"):]]   # 低い角の向かいの 2 辺（高い辺）の向き
    return lambda p: ELEV_STEPS * sum((p[0] * dx + p[1] * dy) / TILE + 0.5 for dx, dy in f)


def _emb_stair_top():
    """横に並ぶ斜め（diagc_nw）の奥の絵の、上の平らな面の多角形（#1352）。延ばした頂点をつなぐと境が折れて縁石の太さがそろわないので、
    タイルを延ばした四角を境の直線で切って作る。手前の 2 辺は EMB_TOP_EAVE だけ外へ出し、手前の絵の縁の隙間から側面の明るい色が点線に見えないようにする"""
    a, b = -TILE / 2, TILE / 2
    west, east, south, north = a - EMB_OVERLAP, b + EMB_TOP_EAVE, a - EMB_TOP_EAVE, b + EMB_OVERLAP
    z = H * ELEV_STEPS + 0.01   # 法面の延ばした頂点が境を越えて同じ高さに来るので、少し上に置く
    f = _emb_crease("corner_nw", "back")
    return clip_poly([(x, y, z) for x, y in ((west, south), (east, south), (east, north), (west, north))], lambda p: f(p) - ELEV_STEPS)


def _emb_stair_solid(side, piece, top, closed):
    """横に並ぶ斜め（diagonal[nw]・[se]）のセルの塊（頂点, 面）と、上の平らな面の多角形（無ければ None）（#1396）。形は曲がり（_emb_solid）と同じだが、
    front の斜面は帯の全体で 1 枚の平面（高さが y - x だけで決まり、画面では横一線）なので、つなぎ目の延ばしを帯の線（北東-南西）に沿わせ、
    延ばした点も平面に置く。_emb_solid の延ばし方（タイルの軸に沿わせ、高さ 0 の点は 0 のまま、上は切る）だと、升ごとに端の約 3 点が平面を外れ、
    縁石・法枠の横の線・下の縁が 1px ずれた。
    closed は上の縁を、稜線を持ち上げる（#1049）代わりに、平面のまま EMB_TOP_LIFT_PX だけ上へ延ばす（傾きが変わると、枠の線が隣の升とずれる）。
    描く面が無い向き（back の se、_closed の back）は呼ばない"""
    half, o, lip = TILE / 2, EMB_OVERLAP, EMB_SEAM_LIP
    if side == "back":   # nw。裏へ下る斜面は真横を向き、延ばした分だけが縁の上に 1 行出たので作らない。手前の 2 辺の側面だけ
        return (*_emb_curtain([(-half - o, -half), (half, -half), (half, half + o)], (lip, -lip), top), _emb_stair_top())

    def edge(cx, cy, d=0.0):
        """(cx, cy) を通る帯の線の両端。d は斜面を登る向きへずらす長さ（y - x の増分）"""
        return [(cx + k * o - d / 2, cy + k * o + d / 2) for k in (-1, 1)]
    over = EMB_TOP_LIFT_PX * TILE / (32 * SCALE * 2) if closed else 0.0   # 平面は y - x が TILE 増えると画面で 64px 上がる
    if piece == "nw":   # 下の縁はタイルの対角線、上は北西の角
        (a, b), (d, c), base = [(-half - o, -half - o), (half + o, half + o)], edge(-half, half, over), 0.0
    else:   # se: 下は南東の角、上の縁は対角線
        (a, b), (d, c), base = edge(half, -half), [(k * (half + o) - over / 2, k * (half + o) + over / 2) for k in (-1, 1)], 1.0
    verts = [Vector((x, y, top * (base + (y - x) / TILE))) for x, y in (a, b, c, d)]
    faces = [(0, 1, 2, 3)]
    if closed or piece == "nw":
        return verts, faces, None
    walls, quads = _emb_curtain([(half + o, half), (-half, half), (-half, -half - o)], (-lip, lip), top)
    faces += [tuple(i + len(verts) for i in q) for q in quads]
    square = [(x, y, top) for x, y in ((-half - lip, -half - o), (half + o, -half - o), (half + o, half + lip), (-half - lip, half + lip))]
    return verts + walls, faces, clip_poly(square, lambda p: p[1] - p[0])


def _emb_curtain(path, lip, top):
    """つながらない 2 辺の側面（頂点, 面）。path は底の折れ線の 3 点（上から見て反時計回り。真ん中がタイルの角）、lip は上の辺を外へ出すずれ
    （底は出さない。_emb_solid と同じ）。両端の点は、その辺に垂直な向きだけを出す"""
    (ax, ay), (bx, by), (cx, cy) = path
    dx, dy = lip
    out = lambda p, q, r: (r[0], r[1] + dy) if p[1] == q[1] else (r[0] + dx, r[1])   # 辺 p-q の端 r
    upper = [out((ax, ay), (bx, by), (ax, ay)), (bx + dx, by + dy), out((bx, by), (cx, cy), (cx, cy))]
    return ([Vector((x, y, z)) for z, line in ((-0.05, path), (top, upper)) for x, y in line], [(k, k + 1, k + 4, k + 3) for k in (0, 1)])


def _emb_stair_tip():
    """横に並ぶ斜め（diagc_nw）の手前の絵の、高い角の先に置く縁石: (境の一次式, 多角形)。paved_top に渡す。隣り合う 2 つの se の縁石は、
    タイルの角で先が細って切れるので、稜線の奥の、se の縁石と同じ帯で継ぐ（#1352・#1396。稜線より手前に掛けると、そこだけ縁石が太る）。
    奥に敷石を約 1px 足す（縁石だけだと細く、輪郭の半透明の画素として全部捨てられる）"""
    d, z = CURB_W * math.sqrt(2) + 0.3, ELEV_STEPS * H
    x, y, k = -TILE / 2, TILE / 2, EMB_TIP_HALF
    return (lambda p: ELEV_STEPS * (p[1] - p[0]) / TILE,
            [(x - k, y - k, z), (x + k, y + k, z), (x + k - d / 2, y + k + d / 2, z), (x - k - d / 2, y - k + d / 2, z)])


def _emb_height(name, side, pyramid=False):
    """盛土のセルの高さの割合の関数。直線・行き止まり・坂は直線の楔（front は北・西が高い）。
    曲がり（corner_<角>）は台の角: 外の角は、隣の 2 つの楔の高い辺が会う角だけが高い面（f_a + f_b − 1）、
    内の角は、その逆で低い角だけが地面の面（f_a + f_b）。どちらも 0〜1 で切り、斜めの稜線で折れる（iss の法面の八角形の角と同じ）。
    front の内の角は se、back の内の角は nw。ne・sw は front と back が会う角で、盛り上げた台の角（外の角）にも
    窪みの角（内の角）にもなるので、front は外の角、back は内の角を描く（台の角には front を、窪みの角には back を後から敷く）。
    T字・十字・1 タイルは上が平らな箱"""
    half = TILE / 2
    f = {"n": lambda x, y: (y + half) / TILE, "s": lambda x, y: (half - y) / TILE,
         "e": lambda x, y: (x + half) / TILE, "w": lambda x, y: (half - x) / TILE}
    hi_ns, hi_ew = ("w", "n") if side == "front" else ("e", "s")
    if name in ("ns", "n", "s", "up12", "up3", "up2_12", "up2_3"):
        return f[hi_ns]
    if name in ("ew", "e", "w", "up9", "up6", "up2_9", "up2_6"):
        return f[hi_ew]
    if name.startswith("corner_"):
        c = name[len("corner_"):]
        if _emb_inner(c, side):   # 低い角 c の向かいの 2 辺が高い
            a, b = (_OPPOSITE[c[0]], _OPPOSITE[c[1]])
            if pyramid:   # 四角錐の版: 低い角 c が頂点の逆さの錐（2 つの楔の高い方。谷の稜線は対角線）
                return lambda x, y: max(f[a](x, y), f[b](x, y))
            return lambda x, y: min(1.0, f[a](x, y) + f[b](x, y))
        if pyramid:   # 四角錐の版: 高い角 c が頂点の錐（2 つの楔の低い方。稜線は対角線）。辺の高さは今の形と同じ
            return lambda x, y: min(f[c[0]](x, y), f[c[1]](x, y))
        return lambda x, y: max(0.0, f[c[0]](x, y) + f[c[1]](x, y) - 1.0)
    return lambda x, y: 1.0


def _emb_solid(hfun, top, exits="", open_floor=False, lip=0.0, open_top=False, lip_plane=False, plane_overlap=False, tops=None):
    """高さ top * hfun(x, y) の面を上に持つ、タイル 1 枚の塊（頂点, 面）。面は 2×2 の升を中心の点で 4 つの三角に割るので、
    タイルの 2 本の対角線が辺になり、角の面の稜線で正しく折れる。底は地面より少し下（坂の当てで沈まないように）。
    つながる辺（exits）には側面を作らない（隣のタイルの盛土が続くので見えず、作るとつなぎ目に細い線が出た）。
    open_floor は高さ 0 の面と底を作らない（地面を見せる）、lip は上の面の辺をタイルの外へ延ばす長さ（隣との境に側面の暗い色が出ないように。
    盛土の建物 #373 と way #675 が使う。アイコンは既定のまま）。lip は exits の辺には掛けない（そこは EMB_OVERLAP）。
    lip_plane は延ばした点の高さを hfun で決め直す（面の傾きを変えない。way #818。建物は従来どおり高さを保つ）。
    plane_overlap は EMB_OVERLAP で延ばした点の高さも hfun で決め直す（#852。既定は辺の元の点の高さのままで、斜めの面では延ばした縁が面から
    最大 2.5%（約 0.8px）ずれ、法枠の線がつなぎ目で 1px 上下にずれた。直線の楔は延ばす向きに高さが変わらないので、どちらでも同じ）。
    tops に一覧を渡すと、高い辺の高さの平らな面を面から外し、多角形（(x, y, z) の一覧）にしてそこへ足す（別の材質で作る。paved_top。#1352）"""
    half, n = TILE / 2, 2
    step = TILE / n
    verts, faces, idx = [], [], {}
    high = set()   # 高い辺の高さの点（延ばす前の位置で決める。延ばした点は下がることがある）

    def v(x, y, z):
        verts.append(Vector((x, y, z)))
        return len(verts) - 1

    def at(x, y):   # つながる辺の点は外へ EMB_OVERLAP ずらす（隣のタイルの絵と重ねて、つなぎ目に 1px の透けが出ないように）。
        is_high = hfun(x, y) > 1.0 - 1e-6
        hx, hy = x, y   # 高さは辺の元の点で決め、辺の断面のまま延ばす（隣の楔と高さが合う）
        x += EMB_OVERLAP * ((x >= half - 1e-6 and "e" in exits) - (x <= -half + 1e-6 and "w" in exits))
        y += EMB_OVERLAP * ((y >= half - 1e-6 and "n" in exits) - (y <= -half + 1e-6 and "s" in exits))
        if plane_overlap and hfun(hx, hy) > 1e-9:   # 延ばした点の高さで決める（斜めの面の延長上に置く）。高さ 0 の点は 0 のまま（描かない面が膨らむ）
            hx, hy = x, y
        i = v(x, y, top * min(1.0, max(0.0, hfun(hx, hy))))
        if is_high:
            high.add(i)
        return i

    for i in range(n + 1):
        for j in range(n + 1):
            idx[(i, j)] = at(-half + i * step, -half + j * step)
    for i in range(n):
        for j in range(n):
            c = at(-half + (i + 0.5) * step, -half + (j + 0.5) * step)
            a, b, d, e = idx[(i, j)], idx[(i + 1, j)], idx[(i + 1, j + 1)], idx[(i, j + 1)]
            faces += [(a, b, c), (b, d, c), (d, e, c), (e, a, c)]   # 上から見て反時計回り
    # 外周（上から見て反時計回り）と、その真下の底の点
    ring = [(i, 0) for i in range(n)] + [(n, j) for j in range(n)] + [(i, n) for i in range(n, 0, -1)] + \
           [(0, j) for j in range(n, 0, -1)]
    side_of = "s" * n + "e" * n + "n" * n + "w" * n   # 外周の辺 k がタイルのどの辺か
    bottom = -0.05
    low = [v(verts[idx[k]].x, verts[idx[k]].y, bottom) for k in ring]
    for k in range(len(ring)):
        t0, t1 = idx[ring[k]], idx[ring[(k + 1) % len(ring)]]
        b0, b1 = low[k], low[(k + 1) % len(ring)]
        if side_of[k] not in exits and (verts[t0].z > 1e-6 or verts[t1].z > 1e-6):   # 高さ 0 の辺には側面を作らない
            if open_top and t0 in high and t1 in high:   # 平らな面を作らないので、その縁の側面も作らない
                continue
            faces.append((b0, b1, t1, t0))   # 外を向く側面
    faces.append(tuple(reversed(low)))   # 底（下を向く）
    if open_floor:
        faces = [f for f in faces if not all(verts[i].z < 1e-6 for i in f)]
    lift_ids, flat_faces = set(), []
    if tops is not None:
        flat_faces = [f for f in faces if high.issuperset(f)]
        faces = [f for f in faces if f not in flat_faces]
    if open_top:   # 高い辺の高さの平らな面（3 点とも top）も作らない（#800。閉じた斜めで曲がり 2 枚の平らな面がかぶる）
        flat = [f for f in faces if high.issuperset(f)]
        faces = [f for f in faces if f not in flat]
        # 残った面と、消した平らな面の両方に使われる点（斜面の頂の稜線）。下で EMB_TOP_LIFT_PX だけ持ち上げる（#1049）
        lift_ids = {i for f in faces for i in f if i in high} & {i for f in flat for i in f}
    if lip:
        for p in verts:
            if p.z > bottom + 0.01:
                dx = lip * ((p.x >= half - 1e-6 and "e" not in exits) - (p.x <= -half + 1e-6 and "w" not in exits))
                dy = lip * ((p.y >= half - 1e-6 and "n" not in exits) - (p.y <= -half + 1e-6 and "s" not in exits))
                if (dx or dy) and lip_plane:   # 面の延長上に置く（傾きを変えない。高さは延ばした位置の hfun で決める。曲がりの hfun は 0〜1 で切れている）
                    p.z = top * hfun(p.x + dx, p.y + dy)
                p.x += dx
                p.y += dy
    for i in lift_ids:   # 斜面の頂の稜線を画面で 1px 持ち上げる（#1049。平らな面が無いので、頂の縁の端が 1 行ぶん欠け、高架 center の下端との間に地面が見えた）
        verts[i].z += EMB_TOP_LIFT_PX * H / (16 * SCALE)
    if tops is not None:
        tops += [[tuple(verts[i]) for i in f] for f in flat_faces]
    return verts, faces


def _emb_diag_solid(side, piece, top):
    """斜めのセル（diag_sw・diag_ne。#801）: 半タイルの三角（斜辺はタイルの北西-南東の対角線）を 1 枚の平面で上に持つ塊（頂点, 面）。
    本体は、曲がりが反対向きの曲がりに続くとき（北西-南東の階段）だけ斜めの絵を使う。sw と ne のタイルが交互に並び、
    斜辺の側の辺が互いに 1 本の線で、反対側の頂点が 1 点でつながる斜面の帯になる。
    高さの割合は、帯を横切る向きに 0〜1 で直線に変わる（s = (x + y) / TILE。斜辺で 0、sw の頂点で -1、ne の頂点で +1）:
    front は北東の線が高い（sw は 1 + s、ne は s）、back は南西の線が高い（sw は -s、ne は 1 - s）。
    つながる辺（sw は西・南、ne は北・東）には側面を作らず EMB_OVERLAP だけ延ばす（_emb_solid と同じ）。斜辺の側面は画面で縦の線になる。
    斜辺の 2 点は、斜辺に垂直に帯の外へ EMB_DIAG_LIP 延ばす（#1045。高架 center と並べたとき、斜辺の縁の 1px の隙間から地面が見えた）"""
    half, t = TILE / 2, TILE
    if piece == "sw":
        pts, exits = [(-half, half), (-half, -half), (half, -half)], "sw"   # 北西・南西・南東（上から見て反時計回り）
        f = (lambda s: 1.0 + s) if side == "front" else (lambda s: -s)
        hyp = 2   # 斜辺は点 2 → 点 0
    else:
        pts, exits = [(-half, half), (half, -half), (half, half)], "ne"    # 北西・南東・北東
        f = (lambda s: s) if side == "front" else (lambda s: 1.0 - s)
        hyp = 0   # 斜辺は点 0 → 点 1
    verts, faces = [], []
    for k, (x, y) in enumerate(pts):
        # 斜辺の両端は、斜辺の線に沿って隣の斜めのタイルへ延ばす（北西の端は北西へ、南東の端は南東へ）。_emb_solid の延ばし方だと、
        # 斜辺の端が片方の脚の側へだけずれて斜辺が折れ、タイルの境で帯の縁に 1px の欠けが出た
        dx = EMB_OVERLAP * ((x >= half - 1e-6 and "e" in exits) - (x <= -half + 1e-6 and "w" in exits))
        dy = EMB_OVERLAP * ((y >= half - 1e-6 and "n" in exits) - (y <= -half + 1e-6 and "s" in exits))
        if (x, y) == (-half, half):    # 北西の角
            dx, dy = -EMB_OVERLAP, EMB_OVERLAP
        elif (x, y) == (half, -half):  # 南東の角
            dx, dy = EMB_OVERLAP, -EMB_OVERLAP
        if k in (hyp, (hyp + 1) % 3):   # 斜辺の 2 点は、斜辺に垂直に帯の外へ EMB_DIAG_LIP 延ばす（sw は北東へ、ne は南西へ。#1045）
            sign = 1 if piece == "sw" else -1
            dx += sign * EMB_DIAG_LIP
            dy += sign * EMB_DIAG_LIP
        # 高さは延ばした後の位置で決める（平面がそのまま延びて、隣のタイルの平面と継ぎ目で一致する。元の点で決めて頂点だけ動かすと、
        # 三角が傾いて継ぎ目に約 5% の段が出る。上は切らない（角が最大約 5% 高架の高さを超えるが持ち分で切られる）、下は地面で止める）
        z = top * max(0.0, f((x + dx + y + dy) / t))
        verts.append(Vector((x + dx, y + dy, z)))
    faces.append((0, 1, 2))
    bottom = -0.05
    low = [Vector((p.x, p.y, bottom)) for p in verts]
    a, b = hyp, (hyp + 1) % 3
    if verts[a].z > 1e-6 or verts[b].z > 1e-6:
        verts += low
        faces.append((a + 3, b + 3, b, a))   # 斜辺の外向きの側面
    return verts, faces


def _emb_jobs():
    """盛土のシートのセル: (行, 列) → (名前, 坂)。並びは橋脚のシートと同じ（曲がりは行 2 の列 0〜3。斜めの絵 diag_sw・diag_ne は行 2 の列 5・6。nw・se の斜めのキーは、曲がりと同じ形で法枠だけ違う diagc_nw・diagc_se（行 2 の列 7・8。#852））"""
    half = TILE / 2
    up = lambda n, g: (lambda x, y: n * H * g(x, y) / TILE)
    jobs = {(0, 2): ("ns", None), (0, 3): ("ew", None), (0, 5): ("s", None), (0, 6): ("w", None), (0, 7): ("n", None),
            (0, 8): ("e", None), (0, 9): ("single", None),
            (2, 0): ("corner_sw", None), (2, 1): ("corner_nw", None), (2, 2): ("corner_ne", None), (2, 3): ("corner_se", None),
            (2, 5): ("diag_sw", None), (2, 6): ("diag_ne", None),   # 北西-南東の階段の斜めの絵（#801）
            (2, 7): ("diagc_nw", None), (2, 8): ("diagc_se", None),   # 北東-南西の階段の斜めの絵（#852）: 形は曲がり（corner_nw・corner_se）と同じで、法枠だけ帯に平行・垂直
            (3, 5): ("nse", None), (3, 6): ("new", None), (3, 7): ("nsw", None), (3, 8): ("sew", None), (3, 9): ("nsew", None)}
    for n, base in ((1, 0), (2, 5)):
        pre = "up" if n == 1 else "up2_"
        jobs[(1, base)] = (f"{pre}12", up(n, lambda x, y: y + half))
        jobs[(1, base + 1)] = (f"{pre}9", up(n, lambda x, y: half - x))
        jobs[(1, base + 2)] = (f"{pre}3", up(n, lambda x, y: half - y))
        jobs[(1, base + 3)] = (f"{pre}6", up(n, lambda x, y: x + half))
    if ONLY:
        jobs = {k: v for k, v in jobs.items() if v[0] in ONLY + ("ns",)}
    return jobs


def _emb_close_diag_seam(path):
    """横向きの斜め（diagonal[nw]）の奥の絵の継ぎ目を塞ぐ（#1293）。画面で横に並ぶ同じ絵の間の升（se）は絵が無いので、
    持ち分の菱形に入らない左右の端の列と、直線の下端との間の 1 行が地面のまま残った。端の列は隣の列の写しで埋め、
    上の辺は、いちばん低い列だけを 1 行上へ伸ばす。pak128 だけ（大きいほうの持ち分は端の列まで届き、隙間も線も出ない）"""
    img = load_rgba8(path).copy()
    opaque = img[..., 3] > 0
    cols = np.flatnonzero(opaque.any(axis=0))
    left, right = CELL // 2 - 64, CELL // 2 + 63
    img[:, left:cols[0]] = img[:, cols[0]:cols[0] + 1]
    img[:, cols[-1] + 1:right + 1] = img[:, cols[-1]:cols[-1] + 1]
    opaque = img[..., 3] > 0
    tops = {int(x): int(np.argmax(opaque[:, x])) for x in np.flatnonzero(opaque.any(axis=0))}
    lowest = max(tops.values())
    level = CELL // 2 - 33 * SCALE   # 曲がりの上端の行（_emb_level_top と同じ）。ここまで届いている列は伸ばさない（縁石が太り、奥へはみ出す。#1352）
    for x, y in tops.items():
        if y == lowest and y > level:
            img[y - 1, x] = img[y, x]
    save_rgba(path, img)


# 高い辺の上端が画面で横一線になる曲がり（#1293）。奥は北西の角（_closed は斜めのキーも同じセルを指すので掛けない）、手前は南西・北東の角
_EMB_LEVEL_TOPS = {"back": ("corner_nw",), "front": ("corner_sw", "corner_ne")}


def _emb_level_top(path, cover):
    """曲がりの上端の 1px の横線を消す（#1293）。上端は画面で横一線（pak128 で 95 行目）だが、つながる辺を延ばした分（EMB_OVERLAP）が
    延ばした点の所だけ 1〜2px 上へ山形に出て、全幅に届かない行が線に見えた（奥の角では、見えないはずの裏の斜面が出る）。その行を持ち分から外す。
    cover は上端を 1 行だけ全幅で上へ延ばす: 上端に枠の無い平らな面（通常の奥の角）では、隣の直線の辺の枠が 1 行だけ残って暗い線に見えるので覆う。
    左右の直線の間の谷（真ん中の列）は地面なので延ばさない"""
    img = load_rgba8(path).copy()
    row, mid, gap = CELL // 2 - 33 * SCALE, CELL // 2, 2 // SCALE
    img[:row, :, 3] = 0
    if cover:
        keep = np.r_[0:mid - gap, mid + gap:CELL]
        img[row - 1, keep] = img[row, keep]
    save_rgba(path, img)


def _emb_trim_stair_apex(path):
    """横に並ぶ斜めの手前の絵（diagc_se）の、敷石の三角の先の行を消す（#1396）。奥の絵（diagc_nw）を隣に並べると、この行は奥の縁石と同じ行で、
    後から描く敷石の先（pak128 で 2px）が縁石の線を切っていた。塗り替えずに消すので、奥に別の物があるときも縁石の色の点は出ない"""
    img = load_rgba8(path).copy()
    img[:CELL // 2 - 64 * SCALE, :, 3] = 0   # 奥の縁石の行（_emb_close_diag_seam の level）を、隣のタイルの分（32 行）上げた行まで
    save_rgba(path, img)


def _emb_fill_back_corner(path, ns_path, ew_path):
    """輪の奥の角（back の corner_se）の縦の隙間を塞ぐ（#1293。pak128 だけ）。手前の左右の直線は、持ち分の菱形の端の 1 列に画素を持たないので、
    2 枚が会う真ん中の 2 列が地面のまま残る。直線の端の列（左は ns の右端、右は ew の左端）を、画面で続く位置（32 行下）に写す。
    大きいほうの持ち分は端の列まで届くので要らない"""
    img = load_rgba8(path).copy()
    mid = CELL // 2
    for col, src, end in ((mid - 1, ns_path, -1), (mid, ew_path, 0)):
        wedge = load_rgba8(src)
        x = np.flatnonzero((wedge[..., 3] > 0).any(axis=0))[end]
        y = np.flatnonzero(wedge[:, x, 3] > 0)
        img[y + 32, col] = wedge[y, x]
    save_rgba(path, img)


def embankment_sheet(sheet, side, label="盛", mat_skin=None, snow_skin=None, closed=False, pyramid=False, *, paving, snow):
    """盛土の way のシート（AMI。#123）。side は front・back。行 0〜3 が夏の絵、行 4〜7 が雪の絵（_EMB_SNOW_ROW）。
    closed は閉じた斜め用の版（#800）のシートで、曲がり（corner_*）と横に並ぶ斜め（diagc_*。#1396）のセルだけを、高い辺の高さの平らな面とその縁の側面を作らずに描く
    （閉じた斜めの中心のタイルで曲がり 2 枚の平らな面がかぶらないように。ほかのセルとアイコンは通常のシートを dat が指す）。
    pyramid は角を四角錐にした版（#853。ADR 0027）のシートで、曲がり（corner_*）の 4 セルだけを、外の角は高い角が頂点の錐、内の角は低い角が頂点の逆さの錐に描く
    （辺の高さは通常の物と同じで、隣の直線の楔とつながる。ほかのセルは通常のシートを dat が指し、アイコン・カーソルは icons.py が書く）。
    高い辺は高架と同じ高さ（ELEV_STEPS 段）で、地面のタイルに敷くので基準面は動かさない（絵の基準位置と持ち分は地面の菱形）。
    坂は地形の坂を当てる（高架は地形の坂を引き継ぐので、楔の上の辺も地形に沿って上がる）。持ち分は橋脚と同じ（_pier_cell）。
    mat_skin・snow_skin は夏・雪の絵の材質の名前による差し替え（"embankment" → 材質を返す関数）。
    paving・snow は上端の平らな面（箱・内の角。#1352）の敷石の材質と、雪の絵の敷石・縁石の材質（embankment_building_sheet の同じ引数と同じ物を渡す）"""
    top = ELEV_STEPS * H
    fill = side == "back" and not closed and SCALE == 1   # _closed は斜めのキーも角のセルを指し、斜めの間に柱が立つので塞がない
    set_anchor(GROUND_CY)
    cells = {}
    for row0, skin, tag, on_top in ((0, mat_skin, "", (paving, _M_CURB)), (_EMB_SNOW_ROW, snow_skin, "_snow", (snow, snow))):
        with named_materials(skin):
            paths = {}
            for (r, c), (name, slope) in _emb_jobs().items():
                own = not (closed or pyramid) or name.startswith("corner_") or (closed and name.startswith("diagc_"))   # この版のシートに載せるセル
                if not own and not (fill and name in ("ns", "ew")):   # 四角錐の版の直線は、角の隙間を塞ぐ元に描くだけ
                    continue
                clear_models()
                gname = "corner_" + name[len("diagc_"):] if name.startswith("diagc_") else name   # diagc_*（#852）は曲がりと同じ形
                flat = []
                stair = name.startswith("diagc_") and (side == "front" or (name == "diagc_nw" and not closed))   # 横に並ぶ斜めで、描く面のある物
                if stair:
                    *geom, poly = _emb_stair_solid(side, gname[-2:], top, closed)
                    flat = [poly] if poly else []
                elif name.startswith("diag_"):
                    geom = _emb_diag_solid(side, name[len("diag_"):], top)
                else:   # _closed の北西・南東の角の plane_overlap は、斜めのキーもこのセルを指していたときの物（#1352。今の斜めは diagc_*）。曲がりの絵を変えないように残す
                    geom = _emb_solid(_emb_height(gname, side, pyramid), top, exits_of(gname), open_floor=True, open_top=closed, lip=EMB_SEAM_LIP, lip_plane=True,
                                      plane_overlap=closed and name in ("corner_nw", "corner_se"), tops=None if closed else flat)
                tops = [(_emb_crease(gname, side), poly) for poly in flat]
                if name == "diagc_nw" and side == "front" and not closed:
                    tops = [_emb_stair_tip()]
                if tops:
                    paved_top(tops, ELEV_STEPS, *on_top)
                ob = mesh_object("embankment", *geom, material(*(EMBANKMENT_DIAG_MIRROR_MAT if name.startswith("diagc_") else EMBANKMENT_DIAG_MAT if name.startswith("diag_") else EMBANKMENT_MAT)))
                if slope:
                    apply_slope(ob, slope)
                if not name.startswith("diag") and not slope:   # 斜めのセルは縦の面も含めて 1 つの材質で枠がそろっている。坂（2 段の坂は面が 45 度へ下る）は、平らな所・1 段の坂と同じく枠をタイルの軸に沿わせる（#1396）
                    align_lattice(ob)
                paths[name] = path = _pier_cell(f"{sheet}{tag}_{name}", slope)
                if side == "back" and name == "diagc_nw" and not closed and SCALE == 1:
                    _emb_close_diag_seam(path)
                if side == "front" and name == "diagc_se" and not closed:
                    _emb_trim_stair_apex(path)
                if name in _EMB_LEVEL_TOPS[side] and not (closed and side == "back"):
                    _emb_level_top(path, side == "back" and not pyramid)
                if own:
                    cells[(row0 + r, c)] = path
            if fill and {"corner_se", "ns", "ew"} <= paths.keys():
                _emb_fill_back_corner(paths["corner_se"], paths["ns"], paths["ew"])
    if closed or pyramid:
        make_sheet(cells, 2 * _EMB_SNOW_ROW, 10, os.path.join(SRC, sheet + ".png"))
        return
    # アイコン（仮の絵。AMI は描かず、icons.py が書く）: 直線の楔。カーソルは南北の直線
    with named_materials(mat_skin):
        clear_models()
        mesh_object("embankment", *_emb_solid(_emb_height("ns", side), top, "ns"), material(*EMBANKMENT_MAT))
        cells[(0, 0)] = render_icon(sheet + "_icon", 0.5, shift=(-0.14, 0.2), label=label, style="tram")
    cells[(0, 1)] = cells[(0, 2)]
    make_sheet(cells, 2 * _EMB_SNOW_ROW, 10, os.path.join(SRC, sheet + ".png"))


_EDGE = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}
_OPPOSITE = {"n": "s", "s": "n", "e": "w", "w": "e"}
# 斜めのセル → 経路の外側の角（近い斜めの分け合うタイルは 2 本分）
_DIAG_CORNERS = {"diag_sw": ("sw",), "diag_nw": ("nw",), "diag_ne": ("ne",), "diag_se": ("se",),
                 "close1": ("nw", "se"), "close2": ("ne", "sw")}


def _gate_parts(name):
    """門型の橋脚のセルの柱と梁: ([(柱の角, 中心 x, y)], [(梁の辺, 梁)])。梁は ("box", 中心 x, y, 長さ x, 長さ y) か ("arm", 先端 x, y)。
    直線・坂・T字・十字: 経路が出る手前の辺（南・東）ごとに、その辺に沿う門（辺の両端の角に柱、柱の間に辺に沿う梁）。柱は辺に面を合わせる。
    奥の辺（北・西）の門は奥のタイルの手前の門が兼ねる（継ぎ目ごとに門が 1 つ。両側のタイルが描くと背中合わせの 2 つになる）。
    行き止まりは閉じた側の辺にも門を立てる（床の端を支える）。
    1 タイル（single）は南北の線と同じく北と南の辺。
    斜め: 経路の内側（タイルの中心）に柱を 1 本立て、経路を横切る向きに、外側の角の近く（柱の中心と同じ距離）まで片持ちの梁を出す。
    近い斜めの分け合うタイル（close1・close2）は、中心の柱を 2 本の斜めで分け合い、梁を両側へ出す"""
    q = TILE / 2 - PIER_GATE_POST / 2   # 柱の中心の、タイルの中心からの距離
    if name in _DIAG_CORNERS:
        arms = [(c, ("arm", (1 if "e" in c else -1) * q, (1 if "n" in c else -1) * q)) for c in _DIAG_CORNERS[name]]
        return [("c", 0.0, 0.0)], arms
    exits = "ns" if name == "single" else exits_of(name)
    edges = [e for e in exits if e in "se"]
    if len(exits) == 1:
        edges.append(_OPPOSITE[exits])
    elif name == "single":
        edges = ["n", "s"]
    posts, beams = {}, []
    for e in edges:
        dx, dy = _EDGE[e]
        if dx:   # 東西の辺: 南北に沿う梁
            posts.update({"n" + e: (dx * q, q), "s" + e: (dx * q, -q)})
            beams.append((e, ("box", dx * q, 0.0, PIER_GATE_POST, TILE)))
        else:
            posts.update({e + "e": (q, dy * q), e + "w": (-q, dy * q)})
            beams.append((e, ("box", 0.0, dy * q, TILE, PIER_GATE_POST)))
    return sorted((k, x, y) for k, (x, y) in posts.items()), beams


# 門型の橋脚のシートの手前の絵（frontimage）の行。奥の絵（image）の行 0〜3 の下（壁の way-object の WALL_FRONT_ROW と同じ並び）
# （手前の絵の行のずらし PIER_GATE_FRONT_ROW は tools/blender/sheet_rows.py の定義。dat を書く側も同じ物を読む）
# 斜めのタイルで、中心の柱を手前の絵にも描くセル（柱が経路より手前にある。ほかの斜めは同じ奥行きか奥なので奥の絵だけ）
_GATE_CENTER_FRONT = ("diag_nw",)


def pier_gate_sheet(sheet, datums, label="G", mat_skin=None):
    """門型の橋脚の way のシート（中身は _pier_gate_sheet）。mat_skin（無くてよい）は描くあいだだけの材質の名前による差し替え
    （pier_sheet と同じ）。柱と梁の材質の名前は角・辺ごとに pier_post_<角>・pier_beam_<辺>（_gate_parts の角と辺）"""
    with named_materials(mat_skin):
        return _pier_gate_sheet(sheet, datums, label)


def _pier_gate_sheet(sheet, datums, label="G"):
    """門型の橋脚の way のシート（AMI。#18 の追加）。セルの位置・高さ・基準面・坂・持ち分は単柱の橋脚（pier_sheet）と同じ。
    柱と梁の置き方は _gate_parts。梁と柱の上端は躯体の下面より PIER_GATE_BEAM_EMBED 上（躯体に食い込む）で、梁の深さは PIER_GATE_BEAM_D
    （躯体の下面より下に見えるのは PIER_GATE_BEAM_SHOW）。
    作りは iss の橋脚 5・6（../refs/iss/src/util/pier/ground/pier.dat の iss_wsg_pier5・6）に合わせる: 奥の絵（image）は全部の柱と梁、
    手前の絵（frontimage。乗り物の後に描く）は奥の角（北西）の柱と、経路より奥の中心の柱を除いたもの。手前の絵は行 PIER_GATE_FRONT_ROW〜"""
    _top, bottom = _pier_top_bottom()
    top = ELEV_STEPS * H - BASE_H - ELEV_BODY_D + PIER_GATE_BEAM_EMBED
    btop, bbot = top, top - PIER_GATE_BEAM_D
    set_anchor(128 * SCALE + BALLAST_DY)

    def build(name):
        """[(形, 手前の絵にも描くか)]"""
        posts, beams = _gate_parts(name)
        # 部品の名前は角・辺ごとに分ける（レイアウト検証用モードで、どの柱・梁がどのタイルのものか見分ける）
        obs = [(mesh_object("pier_post", *box(x, y, (top + bottom) / 2, PIER_GATE_POST, PIER_GATE_POST, top - bottom),
                            material(f"{_M_PIER_POST[0]}_{k}", _M_PIER_POST[1])), k not in ("c", "nw") or name in _GATE_CENTER_FRONT)
               for k, x, y in posts]
        for side, b in beams:
            if b[0] == "box":
                v, f = box(b[1], b[2], (btop + bbot) / 2, b[3], b[4], btop - bbot)
            else:
                # 斜めの片持ちの梁: 中心の柱の中心から先端の点 (x, y) まで、柱の太さの幅（先端は柱の中心と同じ距離）
                x, y = b[1], b[2]
                v, f = box(x / 2, y / 2, (btop + bbot) / 2, math.hypot(x, y), PIER_GATE_POST, btop - bbot, rot=math.atan2(y, x))
            obs.append((mesh_object("pier_beam", v, f, material(f"{_M_PIER_BEAM[0]}_{side}", _M_PIER_BEAM[1])), True))
        return obs

    cells = {}
    for pos, (name, _piers, slope) in _pier_jobs().items():
        clear_models()
        obs = build(name)
        for ob, _front in obs:
            _pier_place(ob, datums, name, slope)
        for front, row in ((False, 0), (True, PIER_GATE_FRONT_ROW)):
            for ob, f in obs:
                ob.hide_render = front and not f
            cells[(pos[0] + row, pos[1])] = _pier_cell(f"{sheet}_{name}{'_front' if front else ''}", slope)
    # アイコン（仮の絵）: 南北の直線の門に、文字と高架の帯。カーソルは南北の直線（手前の絵）
    clear_models()
    build("ns")
    cells[(0, 0)] = render_icon(sheet + "_icon", 0.5, shift=(-0.14, 0.2), label=label, style="track", band="elevated")
    cells[(0, 1)] = cells[(PIER_GATE_FRONT_ROW, 2)]
    make_sheet(cells, 2 * PIER_GATE_FRONT_ROW, 10, os.path.join(SRC, sheet + ".png"))


ICON = 32

ICON_SS = 4  # 4倍の大きさで描いて縮小し、輪郭をなめらかにする

LABEL_FONT = "C:/Windows/Fonts/arialbd.ttf"  # 無ければ Blender 標準の字体

ICON_BG = ((0, 196, 96), (0, 112, 56))  # iss のアイコンに合わせた緑（左上→右下）

# アイコンのシリーズ: 背景色は waytype で決める（左上→右下）。文字は左上に最高速度、右下に種類の印（badge）、
# 下の帯（band）は地上/高架などの構造の違い。同じ決まりで並べると、ツールバーで種類の違いが色・数字・印で分かる
ICON_STYLES = {
    "track": {"bg": ICON_BG},
    "road": {"bg": ((96, 132, 196), (40, 64, 120))},
    "expressway": {"bg": ((70, 90, 190), (24, 30, 96))},
    "tram": {"bg": ((196, 150, 0), (120, 84, 0))},
}

# 下の帯（地上は帯なし）。（上端, 下端, 色）の並びで、アイコンの高さに対する比。帯は下の 4px ほどにとどめ、右下の印を隠さない
#   高架: 灰色の床と、その下の橋脚 2 本 / 橋: 灰色の床と、その下の水色 / トンネル: 暗い帯
ICON_BANDS = {
    "elevated": [(0.875, 0.9375, 0.0, 1.0, (205, 205, 210)), (0.9375, 1.0, 0.18, 0.30, (205, 205, 210)),
                 (0.9375, 1.0, 0.70, 0.82, (205, 205, 210))],
    "bridge": [(0.875, 0.9375, 0.0, 1.0, (205, 205, 210)), (0.9375, 1.0, 0.0, 1.0, (70, 150, 230))],
    "tunnel": [(0.875, 1.0, 0.0, 1.0, (40, 34, 30))],
}


def add_label(text, x, y, height, color=(1, 1, 1), align="LEFT", res=ICON):
    """カメラの手前に文字を置く。x, y は 0〜1 の画面位置（左上が0）、height も画面比。res は絵の一辺の px（影を 1px ずらす）。"""
    sc = bpy.context.scene
    cam = sc.camera
    scale = cam.data.ortho_scale
    rot = cam.rotation_euler.to_matrix()
    right, up, fwd = rot @ Vector((1, 0, 0)), rot @ Vector((0, 1, 0)), rot @ Vector((0, 0, -1))
    shift = Vector((cam.data.shift_x, cam.data.shift_y))
    obs = []
    # 影（右下に1px）→ 白文字の順に重ねる
    px = scale / res
    for dx, dy, color, depth in ((px, -px, (0.0, 0.18, 0.08), 9.0), (0, 0, color, 10.0)):
        cu = bpy.data.curves.new("label", "FONT")
        cu.body = text
        cu.size = height * scale / 0.72  # 大文字の高さが height になるように
        cu.align_y = "TOP"
        cu.align_x = align
        if os.path.exists(LABEL_FONT):
            cu.font = bpy.data.fonts.load(LABEL_FONT, check_existing=True)
        ob = bpy.data.objects.new("label", cu)
        m = bpy.data.materials.new("label")
        m.use_nodes = True
        nodes = m.node_tree.nodes
        nodes.clear()
        em = nodes.new("ShaderNodeEmission")
        em.inputs[0].default_value = (*color, 1)
        outn = nodes.new("ShaderNodeOutputMaterial")
        m.node_tree.links.new(em.outputs[0], outn.inputs[0])
        cu.materials.append(m)
        ob.location = (cam.location + fwd * depth
                       + right * ((x - 0.5 + shift.x) * scale + dx)
                       + up * ((0.5 - y + shift.y) * scale + dy))
        ob.rotation_euler = cam.rotation_euler
        sc.collection.objects.link(ob)
        obs.append(ob)
    return obs


# render_icon・render_cursor が仮の絵を描くか。描いた後にアイコン・カーソルを自分で書く入口（AMI の blender/render.py が
# blender/icons.py を流すとき）は skip_placeholder_icons を呼んで、描く所を 1 つにする（#753）。呼ばない入口（blender-poc は
# この絵がそのままアイコン。pak256 は AMI の render を import して使う）は今までどおり描く
_PLACEHOLDER_ICONS = True


def skip_placeholder_icons():
    """この後の render_icon・render_cursor は、描かずに空のセルを返す。呼んだ入口が、アイコン・カーソルを後で書くこと。"""
    global _PLACEHOLDER_ICONS
    _PLACEHOLDER_ICONS = False


def _empty_cell(name):
    """透明なセル（アイコン・カーソルを後で書くセルの場所を取る）"""
    return save_empty_cell(WORK, name)


def render_cursor(name, label, style, base=None):
    """今のモデル（1タイル分の絵）をカーソルにする（skip_placeholder_icons の後は空のセル）。タイルの上に、アイコンと同じ背景色の札と文字を足す。
    選んでいる物が何かは札の色（waytype）と文字（最高速度など）で分かる。
    base（RGBA の配列）を渡すと、モデルの代わりにその絵に札を足す（文字だけを空の場面で描く。トンネルの重ね絵）。"""
    if not _PLACEHOLDER_ICONS:
        return _empty_cell(name)
    c0, c1 = ICON_STYLES[style]["bg"]
    if base is not None:
        clear_models()
    labels = add_label(label, 0.5, 0.325, 0.045, align="CENTER", res=CELL)
    rgba = load_rgba8(render_cell(name if base is None else name + "_text")).copy()
    for ob in labels:
        bpy.data.objects.remove(ob, do_unlink=True)
    # 札: 文字の後ろの角丸でない四角（文字は不透明な所だけ上に残す）
    text = rgba[76:100, 96:160].copy()
    if base is not None:
        rgba = base.copy()
    yy = np.linspace(0, 1, 18)[:, None, None]
    plate = (np.array(c0) * (1 - yy) + np.array(c1) * yy).astype(np.uint8) * np.ones((18, 44, 1), np.uint8)
    rgba[79:97, 106:150, :3] = plate
    rgba[79:97, 106:150, 3] = 255
    a = text[..., 3:4].astype(np.float32) / 255
    rgba[76:100, 96:160, :3] = (text[..., :3] * a + rgba[76:100, 96:160, :3] * (1 - a)).astype(np.uint8)
    path = os.path.join(WORK, name + "_cell.png")
    save_rgba(path, rgba)
    return path


def render_icon(name, zoom, shift=(0.0, 0.0), label=None, style=None, badge=None, band=None, keep=False):
    """今のモデルをアイコンにする。背景を塗り、文字を重ね、セルの左上 32x32 に置く。
    style は ICON_STYLES の名前（背景色）、badge は右下の短い印、band は ICON_BANDS の名前（下の帯）。
    skip_placeholder_icons の後は空のセル。keep が真なら、その後も描く（どの dat も指さず、後で書かれないセル）。"""
    if not (_PLACEHOLDER_ICONS or keep):
        return _empty_cell(name)
    sc = bpy.context.scene
    cam = sc.camera.data
    saved = (cam.shift_x, cam.shift_y)
    size = ICON * ICON_SS
    sc.render.resolution_x = sc.render.resolution_y = size
    cam.ortho_scale = TILE * math.sqrt(2) * zoom
    cam.shift_x, cam.shift_y = shift
    labels = add_label(label, 0.07, 0.07, 0.44) if label else []
    if badge:
        labels += add_label(badge, 0.93, 0.52 if band else 0.62, 0.30, color=(1.0, 0.9, 0.2), align="RIGHT")
    big = load_rgba8(render_cell(name)).astype(np.float32) / 255
    for ob in labels:
        bpy.data.objects.remove(ob, do_unlink=True)
    sc.render.resolution_x = sc.render.resolution_y = CELL
    cam.ortho_scale = ORTHO
    cam.shift_x, cam.shift_y = saved

    # 背景のグラデーションに重ねる
    t = (np.add.outer(np.arange(size), np.arange(size)) / (2 * size - 2))[..., None]
    c0, c1 = (np.array(c, np.float32) / 255 for c in (ICON_STYLES[style]["bg"] if style else ICON_BG))
    bg = c0 * (1 - t) + c1 * t
    a = big[..., 3:4]
    rgb = big[..., :3] * a + bg * (1 - a)
    if band:  # 帯は絵の上に重ねる（下に敷くと道の絵に隠れる）
        for y0, y1, x0, x1, color in ICON_BANDS[band]:
            rgb[int(size * y0):int(size * y1), int(size * x0):int(size * x1)] = np.array(color, np.float32) / 255
    small = rgb.reshape(ICON, ICON_SS, ICON, ICON_SS, 3).mean(axis=(1, 3))
    icon = np.concatenate([small, np.ones((ICON, ICON, 1), np.float32)], axis=2)
    cell = np.zeros((CELL, CELL, 4), np.uint8)
    cell[:ICON, :ICON] = (icon * 255 + 0.5).astype(np.uint8)
    path = os.path.join(WORK, name + "_cell.png")
    save_rgba(path, cell)
    return path


def icon_gallery():
    """アイコンのシリーズの見本（work/icon_gallery.png）。同じ線路・道路の絵で、背景色・数字・印・帯だけを変えて並べる。"""
    samples = [("track", "100", None, None), ("track", "160", None, "elevated"), ("track", "80", "T", "tunnel"),
               ("tram", "60", None, None), ("road", "50", None, None), ("road", "50", None, "elevated"),
               ("expressway", "120", None, None), ("expressway", "120", None, "elevated")]
    tiles = []
    for i, (style, label, badge, band) in enumerate(samples):
        clear_models()
        if style in ("track", "tram"):
            assemble(TRACK_PARTS, [straight((0, -12), (0, 12), ext=0.6)], clip=False)
        else:
            build_road([straight((0, -12), (0, 12), ext=0.6)], [], clip=False, size=(TILE, 26), sidewalk=style == "road")
        cell = load_rgba8(render_icon(f"gallery{i}", 0.5, shift=(-0.14, 0.2), label=label, style=style, badge=badge, band=band))
        tiles.append(cell[:ICON, :ICON].repeat(6, 0).repeat(6, 1))
        tiles.append(np.full((ICON * 6, 6, 4), 255, np.uint8))
    save_rgba(os.path.join(WORK, "icon_gallery.png"), np.concatenate(tiles[:-1], 1))


# ---- トンネル（obj=tunnel）: 坂のタイルに置く坑口。奥の絵 = 線路と暗い内側、手前の絵 = 坑口の躯体（車両を隠す。clearance を渡すと、車両に覆いかぶさる所だけ）
# 手本（pak128 標準の rail_100_tunnel、iss の tunnel_surface）と同じ作り: 躯体はタイル全体を覆う箱で、屋根は丘の上面（2 段）と同じ高さ。
# 口は低い側の辺にあり、幅も高さもタイルいっぱいに近い（128jp の大きめの車両も通る）
TUNNEL_FACE = 0.0                       # 低い側の辺から坑口の面までの距離

TUNNEL_BORE = (dim("tunnel.bore_half", 3.4), dim("tunnel.bore_h", 2 * H - 0.6))        # 穴の半幅と高さ（屋根の厚み 0.6 を残す）

TUNNEL_EXPWY_BORE = dim("tunnel.expressway_bore_half", EXPWY_WALL_U - 0.1)  # 高速道路の坑口の穴の半幅（側壁の内側まで）

TUNNEL_HOOD = (dim("tunnel.hood_half", TILE / 2), dim("tunnel.hood_h", 2 * H))         # 躯体の半幅と高さ

TUNNEL_RISE = 36 * SCALE + max(0, math.ceil((TUNNEL_HOOD[1] - 2 * H) * 7.84 * SCALE))  # 躯体の高さ（画面の px。持ち分を上へ広げる行数）


def tunnel_sheet(kind="track", profile="new", sheet=None, label="100", road_profile="expressway", mat_skin=None, clearance=None,
                 slope_cut=False, broad=None, dress=None):
    """坑口のシート（中身は _tunnel_sheet）。道路の坑口は、描くあいだだけ道路の描き分けの "mat_skin"（無くてよい）で材質を名前で差し替える。
    線路の坑口は引数 mat_skin（無くてよい）で差し替える（線路の描き分けの mat_skin は基盤の板の材質も替えるので使わない。#83）。
    clearance は車両の通る空間の (半幅, 高さ)（描く道具の単位。m は UNIT_M で割る）。渡すと、奥の絵に坑口の全体を描き、
    手前の絵からは車両の空間より奥に見える躯体（穴の奥の壁・口の奥の側の柱）を抜く（#546）。渡さなければ手前の絵は躯体の全部。
    slope_cut=True は、躯体を坂の面で切って、坂より下の躯体をどちらの絵にも描かない（穴を通して見える奥の側の壁は残す。clearance が要る）。
    中の way の高さを描き分けの "anchor" に合わせる直し（モノレール・常電導リニア）は、引数に関係なく効く。
    broad は、隣どうしに並べた坑口を 1 つの広い坑口につなげる絵（dat の backimage・frontimage の l・r・m のキー。#1102）を足す辞書。
    渡すとシートは 16 行（TUNNEL_BROAD の順に 4 行ずつ。最初の 4 行は渡さないときと同じ）になる。clearance が要る。キーはどれも無くてよい:
      dark_floor: 口の中の床を暗くする。(床の RGB, 夏, 雪) の組で、夏と雪はそれぞれ (いちばん奥の明るさの倍率, そこまでの奥行き)。線路だけ
      middle: 両側に隣のある坑口（m）の中に足す物を場面に置く関数 middle(高い側の向き, 雪か)。道路だけ。
        (物, 横の位置) を返すと、その物の、横の位置より奥の側の画素を手前の絵にも描く（奥の側の車線の車両を隠す。_raise_middle）
    dress（無くてよい）は躯体に部品を足す関数 dress(d, 口が手前を向くか, 雪か, 穴の半幅, 穴の高さ, 躯体の高さ, sides)（concrete_parts の
    dress_portal。#1215）。隣の升の側に置いた物の一覧を返す"""
    check_profile_keys()
    if broad is not None and clearance is None:
        raise ValueError("tunnel_sheet: broad には clearance が要ります")
    if slope_cut and clearance is None:
        raise ValueError("tunnel_sheet: slope_cut には clearance が要ります")
    rp = (ROAD_PROFILES[road_profile] if isinstance(road_profile, str) else road_profile) if kind == "expressway" else {}
    with named_materials(rp.get("mat_skin") if kind == "expressway" else mat_skin):
        _tunnel_sheet(kind, profile, sheet, label, road_profile, clearance, slope_cut, broad, dress)


_TUNNEL_PLATES = ("", "m")  # 口の上の名板を描く添字（2 マスの口には付けない）

_TUNNEL_MOUTH_SEEN = ("n", "w")  # 口の面が手前を向く坑口
_TUNNEL_DRAWN_FIRST = {"n": -1, "w": 1}  # 口の面が手前を向く坑口で、本体が自分より先に描く隣（画面の奥）のある側（TUNNEL_BROAD の ±1）


def _holdout_material():
    mat = bpy.data.materials.new("tunnel_holdout")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    mat.node_tree.links.new(nodes.new("ShaderNodeHoldout").outputs[0], out.inputs[0])
    return mat


def _slope_cutter(d, sink=0.02):
    """坂の面（d の反対の辺で 0、d の辺で 2H）より sink だけ下を抜く形"""
    tx, ty = -d.y, d.x
    verts = []
    for s in (-TILE / 2 - 0.2, TILE / 2 + 0.2):
        top = 2 * H * (s + TILE / 2) / TILE - sink
        for t in (-TILE, TILE):
            for z in (-2.0, top):
                verts.append((s * d.x + t * tx, s * d.y + t * ty, z))
    return verts, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def _shade_mouth(path, d, cy, dark, reach):
    """奥の絵を、口の面から奥へ行くほど暗くする（奥行き reach で明るさ dark 倍）。奥行きは床の高さの面で測るので、隣のマスと続く"""
    im = load_rgba8(path).copy()
    yy, xx = np.mgrid[0:CELL, 0:CELL] + 0.5
    a, b = (xx - CELL / 2) / (64 * SCALE / TILE), (yy - cy) / (32 * SCALE / TILE)
    depth = (a + b) / 2 * d.x + (a - b) / 2 * d.y + TILE / 2
    k = 1 - (1 - dark) * np.clip(depth / reach, 0, 1)
    im[..., :3] = (im[..., :3] * k[..., None] + 0.5).astype(np.uint8)
    save_rgba(path, im)


def _neighbour_copies(obs, n, sides, sink=0.002):
    """隣のタイルの同じ物（メッシュは共有）。重なる縁では自分の物を上にするため、sink だけ下げる"""
    out = []
    for s in sides:
        for o in obs:
            c = o.copy()
            c.location = o.location + Vector((n.x * s * TILE, n.y * s * TILE, -sink))
            bpy.context.scene.collection.objects.link(c)
            out.append(c)
    return out


def _open_sides(ob, n, sides):
    """隣と接する側の切り口の面を取る。材質の座標（板ごとの座標）が変わらないよう、元の箱の角に点だけ残す"""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for s in sides:
        faces = [f for f in bm.faces if all(abs((v.co.x * n.x + v.co.y * n.y) * s - TILE / 2) < 1e-3 for v in f.verts)]
        bmesh.ops.delete(bm, geom=faces, context="FACES_ONLY")
    for x in (-TILE / 2, TILE / 2):
        for y in (-TILE / 2, TILE / 2):
            for z in (0.0, TUNNEL_HOOD[1]):
                bm.verts.new((x, y, z))
    bm.to_mesh(ob.data)
    bm.free()


def _clear_snow_side(obs, n, sides):
    """道路の坑口の雪（路肩の雪とまだら）を、sides の側だけ取る"""
    for ob in obs:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        for s in sides:
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(n.x * s, n.y * s, 0), clear_outer=True)
        bm.to_mesh(ob.data)
        bm.free()


def _neighbour_roofs(c, length, rot, n, sides):
    """広い坑口の隣の躯体: 両側の柱を抜いた形（屋根と口の上の壁だけ）。自分の躯体の写しだと、隣の外側の柱が境に立つ"""
    roof = mesh_object("roof", *box(c.x, c.y, TUNNEL_HOOD[1] / 2, length, 2 * TUNNEL_HOOD[0], TUNNEL_HOOD[1], rot=rot), material(*_M_WALL))
    bore = mesh_object("bore", *box(0, 0, TUNNEL_BORE[1] / 2 - 0.5, 30, 2 * TILE, TUNNEL_BORE[1] + 1.0, rot=rot), material(*_M_WALL))
    boolean(roof, bore)
    bpy.data.objects.remove(bore, do_unlink=True)
    clip_to_tile(roof, 0.0)
    _open_sides(roof, n, (1, -1))
    copies = _neighbour_copies([roof], n, sides, sink=0.0)
    bpy.data.objects.remove(roof, do_unlink=True)
    return copies


def _drop_neighbour_ground(cells):
    """広い坑口の奥の絵から、先に描かれる隣が自分の絵で塗る地面の画素を抜く（#1102）。
    坑口は坂のタイルなので、本体は奥の絵も物の段でマスごとに描く（docs/reference/way-addon.md の「坑口の絵の重なり順」）。隣の列の地面を
    描いたままだと、先に描かれた隣の列の車両をマスの境で縦に切る。抜くのは、奥の絵だけが塗る（手前の絵には無い）画素のうち、
    隣になりうる絵の全部も奥の絵だけで塗り、色がそのどれか 1 つに近い（RGB のどの差も 40 以下）画素（自分の柱や、隣が塗らない所は残す）"""
    rows = TUNNEL_BROAD_ROWS
    yy, xx = np.mgrid[0:CELL, 0:CELL]
    for name, side in _TUNNEL_DRAWN_FIRST.items():
        col = {"n": 2, "w": 5}[name]
        # 自分のセルの (x, y) は、先に描かれる隣（n は左上、w は右上の隣）のセルの (x + dx, y + dy)
        sx, sy = xx - side * 64 * SCALE, yy + 32 * SCALE
        inside = (sx >= 0) & (sx < CELL) & (sy < CELL)
        sx, sy = np.clip(sx, 0, CELL - 1), np.clip(sy, 0, CELL - 1)
        for season in (0, 2):
            pics = {bt: (load_rgba8(cells[(r + season, col)]).copy(), load_rgba8(cells[(r + season + 1, col)])) for bt, r in rows.items()}
            ground = {bt: (b[..., 3] >= 128) & (f[..., 3] < 128) for bt, (b, f) in pics.items()}  # 奥の絵だけが塗る画素
            for bt, sides in TUNNEL_BROAD.items():
                if side not in sides:
                    continue
                back = pics[bt][0]
                drop, near = ground[bt] & inside, np.zeros((CELL, CELL), bool)
                for other in (o for o, sd in TUNNEL_BROAD.items() if -side in sd):
                    drop &= ground[other][sy, sx]
                    near |= np.abs(pics[other][0][sy, sx, :3].astype(int) - back[..., :3]).max(-1) <= 40
                back[drop & near, 3] = 0
                save_rgba(cells[(rows[bt] + season, col)], back)


_PORTAL_CORNER = {"s": (64, 65, 96), "e": (191, 190, 96)}  # 口が奥を向く坑口の、丘の側の隅の画素: (列, 隣の列, 行)。pak128


def _fill_corner(path, name):
    """口が奥を向く坑口の、丘の側の辺の端の 1 画素を、隣の画素の色で塗る（#1215）。升の角は面が画素の半分に満たず透明になり、並べた坑口の
    升の境ごとに坂の地面が見えて、雪では黒い点になった。隣の画素が透明な絵（部品の無い絵）は変えない"""
    x, inner, y = _PORTAL_CORNER[name]
    im = load_rgba8(path).copy()
    if im[y, inner, 3] >= 128 and im[y, x, 3] < 128:
        im[y, x] = im[y, inner]
        save_rgba(path, im)


def _raise_middle(back_path, front_path, mask, d, cy, across):
    """奥の絵にある m の中の物（柱。mask はその画素）のうち、奥の側の車線の車両に重なる所を、手前の絵にも描く（#1102）。
    分ける線は道に沿った線で、床の高さで測った横の位置が across（手前の側が正）より奥の画素が手前の絵に入る"""
    back, front = load_rgba8(back_path), load_rgba8(front_path).copy()
    yy, xx = np.mgrid[0:CELL, 0:CELL] + 0.5
    a, b = (xx - CELL / 2) / (64 * SCALE / TILE), (yy - cy) / (32 * SCALE / TILE)
    v = (a + b) / 2 * abs(d.y) - (a - b) / 2 * abs(d.x)  # 手前の側（画面の下）が正
    move = mask & (v < across) & (back[..., 3] >= 128) & (front[..., 3] < 128)
    front[move] = back[move]
    save_rgba(front_path, front)


def _split_portal(cell, back_path, own, d, name, bore_w, clearance, slope_cut, sides=(), copies=()):
    """坑口の躯体（場面にある物）を、奥の絵（back_path に重ねる）と手前の絵（返すパス）に分ける。
    own は持ち分（真偽の配列）、d は高い側の向き、name は向きの名前（"n" など）。
    sides は隣に坑口のある側（TUNNEL_BROAD）、copies は場面に置いた隣の躯体（#1102）。"""
    hood = bpy.data.objects["hood"]
    mat = hood.data.materials[0]
    rot = math.atan2(d.y, d.x)
    half, height = clearance
    bodies = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.hide_render]
    whole = load_rgba8(render_cell(f"{cell}_whole"))
    solid = whole[..., 3] >= 128
    # 車両の通る空間: 口の外へタイルの半分だけ延ばす（口から出る車両が、口の奥の側の柱の手前を通る）
    # 隣に坑口があれば、隣の車両の空間も置く
    lanes = [(-TILE / 4 * d.x + d.y * s * TILE, -TILE / 4 * d.y - d.x * s * TILE) for s in (0, *sides)]
    space = mesh_object("space", *merge([box(x, y, height / 2, 1.5 * TILE, 2 * half, height, rot=rot) for x, y in lanes]), mat)
    space.data.materials[0] = _holdout_material()
    behind = solid & (load_rgba8(render_cell(f"{cell}_behind"))[..., 3] < 128)  # 車両の空間が躯体より手前の画素
    bpy.data.objects.remove(space, do_unlink=True)

    through = np.zeros_like(solid)  # 口が手前の向きで、穴を通して見える画素（slope_cut で使う）
    if slope_cut and name in _TUNNEL_MOUTH_SEEN:
        for s in (-TILE / 2 + 0.01, -TILE / 2 + 0.01 + TUNNEL_FACE):
            plate = mesh_object("mouth", *box(s * d.x, s * d.y, TUNNEL_BORE[1] / 2, 0.01, 2 * bore_w, TUNNEL_BORE[1], rot=rot), mat)
            for o in bodies:
                o.hide_render = True
            through |= load_rgba8(render_cell(f"{cell}_mouth"))[..., 3] >= 128
            for o in bodies:
                o.hide_render = False
            bpy.data.objects.remove(plate, do_unlink=True)
    if slope_cut:
        wedge = mesh_object("slope_cutter", *_slope_cutter(d), mat)
        boolean(hood, wedge)
        bpy.data.objects.remove(wedge, do_unlink=True)
    front = load_rgba8(render_cell(f"{cell}_front")).copy()
    mine = np.ones_like(solid)
    if sides:  # 自分のタイルの躯体が少しでも掛かる画素（隣の躯体は隣の絵が描く）
        for o in copies:
            o.hide_render = True
        mine = load_rgba8(render_cell(f"{cell}_mine"))[..., 3] > 0
        for o in copies:
            o.hide_render = False
    shown = front[..., 3] >= 128
    cut_alpha(front, 128, own & ~behind & mine)
    kept = front[..., 3] >= 128
    front_path = os.path.join(WORK, f"{cell}_front_full.png")
    save_rgba(front_path, front)

    back = load_rgba8(back_path).copy()
    if slope_cut:
        # 穴を通して見える奥の側の壁は、坂の面より下でも描く（抜くと、暗い壁が三角に覗いた）
        moved = own & ((behind & shown) | (solid & through & ~kept))
        left = shown & ~behind  # 切った後も手前に残る画素（持ち分を掛ける前。持ち分の外を抜いた所の種にしない）
        gone = solid & ~left & ~moved
        # 奥の壁の縁は躯体より 1〜2 画素はみ出すので、抜いた所の周りも透かす（残すと坂の上に細い線が出る）
        for _ in range(2):
            gone = gone | np.roll(gone, 1, 0) | np.roll(gone, -1, 0) | np.roll(gone, 1, 1) | np.roll(gone, -1, 1)
        gone &= ~left & ~moved & ~through
        back[..., 3] = np.where(gone, 0, back[..., 3])
    else:
        moved = own & solid & ~kept
    back[moved | kept] = whole[moved | kept]  # 奥の絵は坑口の全体（手前の絵の画素も持つ）
    back[moved | kept, 3] = 255
    # 隣の躯体の画素は奥の絵にも残さない（奥の絵は本体が坂の縁で切り抜かないので、屋根の奥の縁に 1 画素の出っ張りが出る）
    back[solid & ~mine, 3] = 0
    save_rgba(back_path, back)
    return front_path


def _tunnel_sheet(kind="track", profile="new", sheet=None, label="100", road_profile="expressway", clearance=None, slope_cut=False, broad=None,
                  dress=None):
    """坑口 4 方向（kind: track・expressway）。profile は kind="track" のときの線路の描き分け（TRACK_PROFILES の名前。部品の差し替え replace と夏の材質 skin も使う）、
    road_profile は kind="expressway" のときの道路の描き分け（ROAD_PROFILES の名前か、その値の辞書。groups・skin・label・style を使う）、
    sheet はシート名（無ければ track_tunnel・expressway_tunnel）、label はアイコンの最高速度。pak128 では坑口は 2 段の坂にしか置けない（本体の tunnelbauer）。BackImage[N] は北が高い坂（南から入る）。シートは 行 0: 奥の絵、行 1: 手前の絵、行 2・3: 雪。
    broad（tunnel_sheet の説明）を渡すと、行 4〜15 に広い坑口の l・r・m が同じ 4 行の並びで続く。"""
    half = TILE / 2
    N, S, E, W = (0, half), (0, -half), (half, 0), (-half, 0)
    dirs = {  # 名前: (列, 経路, 高い側の向き, 坂の高さ)
        "n": (2, straight(S, N), Vector((0, 1)), lambda x, y: 2 * H * (y + half) / TILE),
        "s": (3, straight(S, N), Vector((0, -1)), lambda x, y: 2 * H * (half - y) / TILE),
        "e": (4, straight(W, E), Vector((1, 0)), lambda x, y: 2 * H * (x + half) / TILE),
        "w": (5, straight(W, E), Vector((-1, 0)), lambda x, y: 2 * H * (half - x) / TILE),
    }
    expwy = kind == "expressway"
    prof = None if expwy else TRACK_PROFILES[profile]  # 道路の坑口は線路の描き分けを使わない
    road_prof = (ROAD_PROFILES[road_profile] if isinstance(road_profile, str) else road_profile) if expwy else None
    if road_prof is not None:
        # 坑内は路面の板がタイル全面にある前提（床を置かない）なので、舗装の端では削らない（#525）
        road_prof = {k: v for k, v in road_prof.items() if k not in ("paved_edge", "road_curb")}
    parts = None if expwy else track_sheet_parts(prof)
    # 高速道路: iss の都市高速の坑口（tunnel/road。タイルいっぱいの箱と口の上の名板）が手本。穴は両側の壁の内側まで広げる。
    # 道路は地面の菱形より 1px 下に描く（ROAD_CY）。持ち分も同じだけ下げ、隣の道路と同じく spill は 0
    bore_w = TUNNEL_EXPWY_BORE if expwy else TUNNEL_BORE[0]
    cy, spill = (ROAD_CY, 0) if expwy else (GROUND_CY, prof["spill"])
    # 道路の作業ファイルの名前と白線: sheet を渡したとき（AMI の道路）は sheet を名前にし、中央線は道路の描き分けの center
    # （None は無し・"dash" は破線。road_sheet と同じ）。渡さない blender-poc の高速道路は今までどおり（名前は expwy_tunnel、中央線は実線）
    pre = (sheet or "expwy_tunnel") if expwy else (sheet or "tunnel")
    if expwy and sheet:
        ck = road_prof.get("center", "solid")
        road_lines = lambda p: [(p, -EDGE_LINE)] + ([] if ck is None else [(p, 0.0, {"dash": "cdash", "dash_wide": "cdash_wide"}.get(ck, "center"))]) + [(p, EDGE_LINE)]
    else:
        road_lines = lambda p: [(p, -EDGE_LINE), (p, 0.0, "center"), (p, EDGE_LINE)]
    anchor = ROAD_CY if expwy else 128 * SCALE + BALLAST_DY
    set_anchor(anchor)
    # 中の way の描き分けの基準位置が躯体と違うとき（跨座式モノレール・常電導リニアは "anchor" が地面の高さ）は、way だけをその分下げる。
    # 合わせないと隣の地上の桁と段になる。床・暗い壁・躯体は動かさない（動かすと躯体の脇からのぞく。#546）
    way_drop = 0.0 if expwy else (prof.get("anchor", anchor) - anchor) * H / (16 * SCALE)
    cells = {}
    a0, a1 = -half + TUNNEL_FACE, half  # 坑口の面と、躯体の奥の端（経路に沿った位置）
    snow = dict(ROAD_SNOW_SKIN, **road_prof.get("snow_skin", {})) if expwy else SNOW_SKIN  # 雪の絵の材質は road_sheet と同じ
    dark_floor = (broad or {}).get("dark_floor")
    middle = (broad or {}).get("middle")
    portals = [("", ())] if broad is None else list(TUNNEL_BROAD.items())
    for row0, skin, bt, sides in [(4 * i + r, sk, b, sd) for i, (b, sd) in enumerate(portals) for r, sk in ((0, None), (2, snow))]:
        for name, (col, path, d, slope) in dirs.items():
            cell = f"{pre}{'_snow' if skin else ''}_{name}{bt}"
            floor_rgb, (mouth_k, mouth_reach) = (dark_floor[0], dark_floor[2 if skin else 1]) if dark_floor and sides else (None, (None, None))
            rot = math.atan2(d.y, d.x)
            c = d * ((a0 + a1) / 2)
            # 持ち分: 坂の面だけ。上へは躯体の高さだけ広げる。坂の面より下（高い側の辺の下の面や、そこから覗く穴の中）は
            # 手前の丘のタイルに隠れる所なので描かない（描くと、口が奥を向いた坑口で穴の中が丘の上にはみ出した）
            # 手前の 2 辺は線路と同じだけ広げる（spill。0 だと口の辺で隣の線路との間に 1 画素おきのすき間が出た）
            m = _ground_mask(slope, None, cy, spill)
            m = spread_rows(m, up=TUNNEL_RISE)

            def shot(suffix):
                img = load_rgba8(render_cell(f"{cell}{suffix}")).copy()
                cut_alpha(img, 128, m)
                path_ = os.path.join(WORK, f"{cell}{suffix}_full.png")
                save_rgba(path_, img)
                return path_

            # 奥の絵: 平らな線路（坂に切り込む）と、穴の内側の暗い床と壁
            clear_models()
            m_dark = material("tunnel_dark", (0.015, 0.015, 0.015))
            n = Vector((d.y, -d.x))
            if expwy:
                # 道路は路面の板がタイル全面にあるので床は要らない。雪の絵は路肩だけに雪（道路のシートと同じ）
                grp = road_prof["groups"]
                build_road([path], road_lines(path), sidewalk=False, skin=skin, prof=road_prof,
                           groups=grp + ROAD_SNOW_GROUPS if skin else grp)
            else:
                # 線路の本体と同じく汚れを入れる（雪の絵は雪の上の汚れ）
                grp = prof["groups"]
                tskin = track_profile_skin(prof, grp, snow=bool(skin))  # 夏・雪の材質の差し替えは track_sheet と同じ
                assemble(parts, [path], prof["datums"], groups=grp, skin=tskin)
                if way_drop:
                    for o in bpy.context.scene.objects:
                        if o.type == "MESH" and not o.name.startswith("clip"):  # clip は残して使い回す切り抜きの形
                            o.location.z -= way_drop
                # 穴の内側: 床（基盤と同じ材質）と暗い左右の壁だけを置く（線路は床の上に見える。箱で埋めると線路まで隠れた）
                # 床はタイルの幅いっぱい（躯体の下は隠れる。口の辺では、隣の側壁つきの線路の基盤と 1 行重なってすき間を埋める）
                floor_mat = ("tunnel_floor_dark", floor_rgb, 0.95) if floor_rgb else (tskin or {}).get("base", _M_BASE)
                floor = mesh_object("floor", *box(c.x, c.y, 0.005, a1 - a0, TILE, 0.01, rot=rot), material(*floor_mat))
                # 基盤と同じ基準面（bed）に乗せる。動かさないと、隣の線路の基盤より 2px 上で止まり、辺に 1 行のすき間が出た
                mv = datum_move(prof["datums"]["bed"])
                if mv is not None:
                    floor.location += mv
                clip_to_tile(floor)
                # floor_skirt: この基準面まで下げた床をもう 1 枚足す（#649）。基準面を動かさない（datums が FLAT の）床は
                # 手前の辺の下の 1 行に届かず、地面が見えた。上の床に隠れるので、変わるのは手前の辺の行だけ（画素が増え、辺の半透明だった画素は色も変わる）
                if prof.get("floor_skirt") is not None:
                    skirt = mesh_object("floor_skirt", *box(c.x, c.y, 0.005, a1 - a0, TILE, 0.01, rot=rot), material(*floor_mat))
                    skirt.location += datum_move(prof["floor_skirt"])
                    clip_to_tile(skirt)
            if sides:
                obs = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.name.startswith("clip") and not o.hide_render]
                # 列の間の路肩の雪を取る（6 車線の路面表示 lane6 は列の間も除雪する）。l・r の絵は 2 本と 3 本で共通なので、2 本並べた口では
                # 列の間の雪が口の手前で切れて黒い路面になる（#1102。ユーザーの決定、2026-12-23）
                banks = [o for o in obs if expwy and o.get("pname", "") in _ROAD_SNOW_PARTS]
                _clear_snow_side(banks, n, sides)
                _neighbour_copies([o for o in obs if o not in banks], n, sides)
            raised = middle(d, bool(skin)) if middle and bt == "m" else None
            inner = []
            for s in (1, -1):
                if s in sides:
                    continue
                q = c + n * (s * (bore_w + 0.05))
                # 長さはタイルの辺まで（辺の手前で止めると、隣の側壁の上の縁に 1 画素おきのすき間が出た）
                inner.append(box(q.x, q.y, TUNNEL_BORE[1] / 2, a1 - a0, 0.1, TUNNEL_BORE[1], rot=rot))
            if inner:
                dark = mesh_object("dark", *merge(inner), m_dark)
                clip_to_tile(dark, 0.0)
            cells[(row0, col)] = shot("_back")
            if floor_rgb:
                _shade_mouth(cells[(row0, col)], d, cy, mouth_k, mouth_reach)
            if raised:  # 奥の側の車両を隠す物（手前の絵にも描く。口が奥を向く向きでは、躯体に隠れるので要らない）
                raised_ob, across = raised
                for o in bpy.context.scene.objects:
                    o.hide_render = o.hide_render or (o.type == "MESH" and o is not raised_ob)
                raised_mask = load_rgba8(shot("_raised"))[..., 3] >= 128
            # 手前の絵: 坑口の躯体（面から奥の辺まで）。穴を抜く
            clear_models()
            hood = mesh_object("hood", *box(c.x, c.y, TUNNEL_HOOD[1] / 2, a1 - a0, 2 * TUNNEL_HOOD[0], TUNNEL_HOOD[1], rot=rot),
                               material(*_M_WALL))
            lo, hi = -(TILE if -1 in sides else bore_w), (TILE if 1 in sides else bore_w)  # 隣のある側は、柱を残さず境の外まで抜く
            q = n * ((lo + hi) / 2)
            bore = mesh_object("bore", *box(q.x, q.y, TUNNEL_BORE[1] / 2 - 0.5, 30, hi - lo, TUNNEL_BORE[1] + 1.0, rot=rot),
                               material(*_M_WALL))
            boolean(hood, bore)
            bpy.data.objects.remove(bore, do_unlink=True)
            clip_to_tile(hood, 0.0)
            copies = []
            if sides:
                _open_sides(hood, n, sides)
                copies = _neighbour_roofs(c, a1 - a0, rot, n, sides)
            if dress:
                copies += dress(d, name in _TUNNEL_MOUTH_SEEN, bool(skin), bore_w, TUNNEL_BORE[1], TUNNEL_HOOD[1], sides)
            if expwy and bt in _TUNNEL_PLATES:
                # 口の上の名板（iss の坑口と同じ橙色の板）。面から少し手前に出す
                q = d * (a0 - 0.06)
                plate = mesh_object("plate", *box(q.x, q.y, TUNNEL_BORE[1] + 0.3, 0.12, 2.2, 0.4, rot=rot),
                                    material("tunnel_plate", (0.85, 0.55, 0.12)))
                clip_to_tile(plate, 0.3)
            if clearance is None:
                cells[(row0 + 1, col)] = shot("_front")
            else:
                extra = (sides, copies) if sides else ()
                cells[(row0 + 1, col)] = _split_portal(cell, cells[(row0, col)], m, d, name, bore_w, clearance, slope_cut, *extra)
                if dress and SCALE == 1 and name in _PORTAL_CORNER:
                    for r in (row0, row0 + 1):
                        _fill_corner(cells[(r, col)], name)
                if raised and name in _TUNNEL_MOUTH_SEEN:
                    _raise_middle(cells[(row0, col)], cells[(row0 + 1, col)], raised_mask, d, cy, across)
    if broad is not None:
        _drop_neighbour_ground(cells)
    clear_models()
    long = straight((0, -12), (0, 12), ext=0.6)
    if expwy:
        build_road([long], road_lines(long), clip=False, size=(TILE, 26), sidewalk=False, prof=road_prof)
        cells[(0, 0)] = render_icon(f"{pre}_icon", 0.5, shift=(-0.14, 0.2), label=road_prof["label"], style=road_prof["style"],
                                    band="tunnel")
    else:
        assemble(track_body_parts(prof), [long], clip=False)
        cells[(0, 0)] = render_icon(f"{sheet}_icon" if sheet else "track_tunnel_icon", 0.5, shift=(-0.14, 0.2), label=label, style="track",
                                    band="tunnel")
    # カーソル: 口が手前を向いた坑口（BackImage[N]）の奥の絵に手前の絵（躯体）を重ねた 1 枚
    back, front = load_rgba8(cells[(0, 2)]), load_rgba8(cells[(1, 2)])
    cursor = np.where(front[..., 3:] >= 128, front, back)
    if expwy:
        # 道路のシリーズは、カーソルにアイコンと同じ色の札と最高速度を足す
        cells[(0, 1)] = render_cursor(f"{pre}_cursor", road_prof["label"], road_prof["style"], base=cursor)
    else:
        cells[(0, 1)] = os.path.join(WORK, f"{pre}_cursor.png")
        save_rgba(cells[(0, 1)], cursor)
    make_sheet(cells, 4 * len(portals), 6, os.path.join(SRC, (sheet or ("expressway" if expwy else "track") + "_tunnel") + ".png"))


def run_targets(sheets, default_targets):
    """入口から呼ぶ。sheets は {対象名: 描く関数}、default_targets は対象を渡されなかったときの既定。
    `--` の後の引数を対象名として読み、LAYOUT・ONLY のときは出力先を work/ に替える。
    知らない対象名・名前でない引数・描く対象が 0 件は、失敗で止める（run_checks.py。#573）"""
    global SRC
    targets = run_checks.render_targets(sys.argv, sheets, default_targets)
    if LAYOUT:
        import shutil
        dbg = os.path.join(shared_dir(WORK), "layout")
        os.makedirs(dbg, exist_ok=True)
        for f in os.listdir(SRC):
            if f.endswith(".dat"):
                shutil.copy(os.path.join(SRC, f), dbg)
        SRC = dbg
    elif ONLY:
        SRC = os.path.join(shared_dir(WORK), "only")
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(SRC, exist_ok=True)
    setup_scene()
    print(f"[info] ortho={ORTHO:.4f} px/unit={PX_PER_UNIT:.4f} height_step={H:.4f}")
    for name, draw in sheets.items():  # 登録した順に描く（対象の指定順ではない）
        if name in targets:
            shared_parts.begin(name, partial=bool(ONLY or LAYOUT))
            draw()


def sheet_path(name):
    """シートの出力先（src/<name>。LAYOUT・ONLY のときは work/ 以下）。入口が自前のシートを書くときに使う"""
    return os.path.join(SRC, name)
