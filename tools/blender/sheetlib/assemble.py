"""部品を経路ごとに組み立てる（assemble）。基盤・行き止まりの躯体・斜めの切り口（共通の描画の道具 sheetlib の一部。tools/README.md）。"""
from dataclasses import dataclass
from typing import Callable
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

from .core import (  # noqa: F401
    AVOID,
    _extent_centre,
    DEAD_END,
    EdgeBendPath,
    CLIP_PAD,
    DIAG_OVERFILL,
    FLAT,
    PATH_EXT,
    TILE,
    WIDEN_PAD,
    _miter_normal,
    apply_slope,
    redo_slope_dz,
    boolean,
    box,
    clip_to_tile,
    corner_piece,
    dashes,
    datum_move,
    half_tile,
    make_material,
    material,
    merge,
    mesh_object,
    open_ends,
    prism,
    recalc_normals,
    sweep,
    tile_dashes,
)
from .wall_parts import (  # noqa: F401
    BASE_H,
    TALL_PAD,
    WALL_U,
    WALL_W,
)
from .road_parts import (  # noqa: F401
    CENTER_DASHES,
    CENTER_DASHES_WIDE,
    CENTER_DASH_FRAC,
    CENTER_DASH_FRAC_WIDE,
    LINE_W,
    STOP_LINE_W,
)


@dataclass
class RoadTile:
    """道路の 1 タイル分の作り（where="tile"・"line" の部品が受ける）。paths は車道の中心線、lines は (path, u) か (path, u, "dash") の白線。
    corners は角を丸くする扇形の中心（歩道はタイルの角）、size は板の大きさ（アイコンは道路に沿った帯）、hw・curb_w は車道の半幅と縁石の上面の幅"""
    paths: list
    lines: list = ()
    corners: tuple = ()
    size: tuple = (TILE + 4, TILE + 4)
    hw: float = 0.0
    curb_w: float = 0.0
    open_paths: list = ()  # 路肩の帯（group "shoulder"）を抜く経路。無ければ paths（分岐は枝の経路も入れ、枝の口をふさがない）
    turns: list = ()  # 右左折の経路（走行跡と同じ）。路肩の雪は、これにも沿って抜く（高速道路の分岐の口を雪でふさがない）

    def line_paths(self):
        """白線を (経路, 横位置, 幅) に開く。点線（"dash"。分岐の口の路側線）は SIS に合わせて太め（約2px の四角）の短い経路に分ける。
        破線（"cdash"。中央線）は実線と同じ幅で、区切りをタイルの辺にそろえる（tile_dashes）"""
        out = []
        for path, u, *kind in self.lines:
            if kind and kind[0] == "dash":
                out += [(d, u, LINE_W * 2) for d in dashes(path, dash=0.45)]
            elif kind and kind[0] == "stop":
                out.append((path, u, STOP_LINE_W))
            elif kind and kind[0] == "lane":
                # 車線の境の破線（#525）。直線は中央線の破線と同じ周期と位相。折れ線（カーブ・分岐の腕）は道のりで同じ周期に切る
                # （曲がり・分かれ道の形は pak256 の規格で未定）
                cut = tile_dashes(path, CENTER_DASHES, CENTER_DASH_FRAC) if len(path) == 2 else _polyline_dashes(path)
                out += [(d, u, LINE_W) for d in cut]
            elif kind and kind[0] == "cdash":
                out += [(d, u, LINE_W) for d in tile_dashes(path, CENTER_DASHES, CENTER_DASH_FRAC)]
            elif kind and kind[0] == "cdash_wide":
                out += [(d, u, LINE_W) for d in tile_dashes(path, CENTER_DASHES_WIDE, CENTER_DASH_FRAC_WIDE)]
            else:
                out.append((path, u, LINE_W))
        return out


def _polyline_dashes(path):
    """折れ線の経路を、道のりで直線の破線と同じ周期（1 タイルの辺を CENTER_DASHES[0] 本）に分ける。"""
    period = TILE / CENTER_DASHES[0]
    pts = [Vector(p) for p in path]
    out, t = [], 0.0  # t は経路の始点からの道のり
    start, end = period * (1 - CENTER_DASH_FRAC) / 2, period * (1 + CENTER_DASH_FRAC) / 2  # 1 周期の中の線の範囲
    for a, b in zip(pts[:-1], pts[1:]):
        length = (b - a).length
        if length < 1e-9:
            continue
        for j in range(int((t - end) // period), int((t + length) // period) + 1):
            s0, s1 = max(j * period + start, t), min(j * period + end, t + length)
            if s1 - s0 > 1e-6:
                piece = [a.lerp(b, (s0 - t) / length), a.lerp(b, (s1 - t) / length)]
                if out and (out[-1][-1] - piece[0]).length < 1e-6:
                    out[-1].append(piece[1])
                else:
                    out.append(piece)
        t += length
    return out


DIAG_TURN_K = 2 / math.sqrt(10)  # road_parts の ROAD_DIAG と同じ値（assemble は road_parts を読まない）


def _carve(ob, tile, w, k, transfer, mat, turns=(), paths=None):
    """板 ob から、車道の型（全部の経路に沿った半幅 w の帯 + 角を丸くする扇形の残り）を抜く。turns は、ほかに抜く経路（右左折）。
    paths は、tile.paths の代わりに抜く経路。"""
    prof = [(-w * k, -1.0), (w * k, -1.0), (w * k, 1.0), (-w * k, 1.0)]
    # 斜めの直線の右左折（WearPath.diag。高速道路の分岐の枝）は、斜めのセルと同じ横幅の倍率（road_parts の ROAD_DIAG）で抜く
    dprof = [(-w * k * DIAG_TURN_K, -1.0), (w * k * DIAG_TURN_K, -1.0), (w * k * DIAG_TURN_K, 1.0), (-w * k * DIAG_TURN_K, 1.0)]
    geo = [sweep(p, dprof if getattr(p, "diag", False) else prof) for p in [*(paths or tile.paths), *turns]]
    # 角を丸くする: 歩道の角の四角から扇形を除いた部分も抜く
    # corners の点は扇形の中心で、半径はそこから抜く半幅 w の帯の縁まで。歩道の角はタイルの角（半径 TILE / 2 - w）、舗装の端の縁石の
    # 角（road_curb。#552）は内寄りの点。帯が中心より外まで届く部品（幅の広い雪の層）は、角に抜く所が無い
    geo += [corner_piece(c, abs(c[0]) - w) for c in tile.corners if abs(c[0]) > w]
    # 型は 1 つずつ順に抜く。まとめて 1 つの形にすると、分岐・十字で帯どうしが重なって自己交差になり、use_self=True（遅い）が要る。
    # 1 つの帯・扇形は自分と重ならないので use_self=False で足り、結果は同じ絵で速い
    for g in geo:
        cutter = mesh_object("cut", *merge([g]), mat)
        cutter.hide_render = True
        # sweep の面の向きは経路の向きで変わるので、外向きにそろえる（Boolean が効かなくなる）
        recalc_normals(cutter)
        boolean(ob, cutter, transfer=transfer, use_self=False)
        bpy.data.objects.remove(cutter, do_unlink=True)


def _trim_outside(obs, tile, w):
    """平らな物（高さのある部品を除く）から、全部の経路に沿った半幅 w の帯の外を削る。消えた物は外して返す。"""
    if not obs:
        return obs
    mat = obs[0].data.materials[0]
    # 型は「大きな板から帯を抜いた残り」。板の厚みは、帯の型（_carve。z -1〜1）が貫く厚みにする
    outside = mesh_object("outside", *box(0, 0, 0.0, tile.size[0] + 8, tile.size[1] + 8, 1.0), mat)
    outside.hide_render = True
    _carve(outside, tile, w, 1.0, False, mat)
    out = []
    for ob in obs:
        boolean(ob, outside, use_self=False)
        if ob.data.polygons:
            out.append(ob)
        else:
            bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.objects.remove(outside, do_unlink=True)
    return out


def _part_objects(part, widths, skin, tile):
    """部品の物を作る（作った順に (番号, 物) を返す）。tile は道路の板・白線の部品が受ける RoadTile。"""
    k = widths.get(part.width, 1.0)
    mat = make_material(skin.get(part.name, part.material), part.name)
    if part.where == "tile":
        ob = mesh_object(part.name, *part.shape(tile, k), mat)
        if part.carve:
            _carve(ob, tile, part.carve(tile, k), k, part.transfer, mat, tile.turns if part.group == "snow" else (),
                   tile.open_paths if part.group == "shoulder" else None)
        return [(0, ob)]
    if part.where == "line":
        return [(i, mesh_object(f"{part.name}{i}", *part.shape(path, u, lw, k), mat))
                for i, (path, u, lw) in enumerate(tile.line_paths())]
    raise ValueError(part.where)


def assemble(parts, paths, datums=FLAT, slope=None, clip=True, widths=None, div=1, groups=("body",), ends=False, skin=None,
             tile=None, half=None, half_over=None, path_opts=None, tall_pad=TALL_PAD, paved=None):
    """部品を経路ごとに作り、乗っている基準面の分だけ動かし、slope(x,y)->z で傾け、タイルの外を切り落とす。
    widths は横幅の倍率（Part.width → 倍率。無いものは 1）。ends は経路の始点が行き止まりの端か（where="end" の部品を作る）。
    skin は材質の差し替え（部品の名前 → 材質。雪など）。
    道路: tile（RoadTile）を渡すと、where="tile" の板と "line" の白線を先に作る（板・白線・経路の部品の順）。
    half は斜めのタイルで残す半分を決める経路（切り抜いた後に、角の側の帯だけを残す。half_over は中心線を越えて残す幅）。
    tall_pad は高さのある部品をタイルの辺の外へ残す幅。
    paved（無くてよい）は (舗装の半幅, 路面の板の半幅)（経路の横幅の倍率を掛けた後）。これより外を、坂を当てる前に削る（道路の paved_edge。#525）。
    path_opts（無くてよい）は経路の添字 → (widths, div) か (widths, div, 差し替え)。その経路だけ横幅の倍率と下げ幅を変える（カーブを斜めの絵で表す T字・十字の
    斜めの部分。diag_curves）。差し替え（部品の名前 → 部品）があれば、その経路だけ部品を差し替える（ラダー軌道の分岐の側のまくらぎ。AMI #67）。1 回の組み立てで全部の経路を作るので、部品の添字（pi）と分岐の通り道の削り（corridor）は全部の経路で合う"""
    skin = skin or {}
    widths = widths or {}
    path_opts = path_opts or {}
    moves = {k: datum_move(d, slope, div) for k, d in datums.items()}
    # 経路ごとの横幅の倍率と動かし方（path_opts に無い経路はセルの widths・div）
    widths_of = [path_opts[i][0] if i in path_opts else widths for i in range(len(paths))]
    moves_of = [{k: datum_move(d, slope, path_opts[i][1]) for k, d in datums.items()} if i in path_opts else moves
                for i in range(len(paths))]
    obs = []
    for part in parts:
        if tile is not None and part.where in ("tile", "line") and part.group in groups:
            for i, ob in _part_objects(part, widths, skin, tile):
                obs += _place(ob, part, i, paths, widths, moves)
    swaps_of = [path_opts[i][2] if i in path_opts and len(path_opts[i]) > 2 else {} for i in range(len(paths))]
    for i, path in enumerate(paths):
        for part in parts:
            part = swaps_of[i].get(part.name, part)
            if part.junction is not None and len(paths) > 1:
                part = part.junction
            if part.where in ("tile", "line") or part.group not in groups or (part.where == "end" and not ends)                     or (part.ground and not slope):
                continue
            if part.solid:  # 形の側で、ほかの経路の通り道を避ける（boolean で削らない）
                DEAD_END[0] = bool(ends)
                kj = lambda j: widths_of[j].get(part.width, 1.0)
                AVOID[:] = [(paths[j], part.corridor * kj(j) + 0.1) for j in range(len(paths)) if j != i] if part.corridor else []
            elif AVOID:
                AVOID[:] = []  # solid の部品の後に、古い値を残さない
            geo = part.shape(path, widths_of[i].get(part.width, 1.0))
            if geo is None:
                continue
            ob = mesh_object(f"{part.name}{i}", *geo, make_material(skin.get(part.name, part.material), part.name))
            obs += _place(ob, part, i, paths, widths_of[i], moves_of[i], widths_of if path_opts else None)
            if path_opts and obs and obs[-1] is ob:
                ob["diag"] = i in path_opts
    if paved is not None:
        w, w_asphalt = paved  # 舗装の端と、路面の板（asphalt）の端
        slab = [ob for ob in obs if ob.get("pname") == "asphalt"]
        obs = _trim_outside([ob for ob in obs if ob.get("pname") != "asphalt"], tile, w) + _trim_outside(slab, tile, w_asphalt)
    for ob in obs:
        if slope:
            apply_slope(ob, slope)
            if ob.get("ground"):
                for v in ob.data.vertices:
                    # 底は地面に、上面は地面より少し上に（厚みが 0 になると切り抜きで形が消える）
                    v.co.z = 0.0 if v.co.z < -10 else max(v.co.z, 0.02)
        if clip and not ob.get("solid"):
            # 斜めの部分（path_opts）の壁は、タイルの辺の外へ残さない。経路をタイルの外へ長く延ばしてあり、辺の外に残った壁の切れ端が
            # 直線の壁の上へ 2px はみ出した（T字・十字の直線の側の壁。AMI #16 の指摘）。隣は直線のタイルで、その壁が辺まで来る
            pad = (0.0 if ob.get("diag") else tall_pad) if ob.get("tall") else CLIP_PAD
            if ob.get("widen") and ob.get("k", 1.0) < 0.99:
                # 斜めのタイルの架線の梁は、タイルの角を通って隣の斜めのタイルの梁とつながる。角でちょうど切ると、角の手前で
                # 梁の幅が楔形に細って消え、隙間が見えた（2026-11-18）。角の先まで残し、どこまで描くかは持ち分（左右へ 1 列広げる）で決める
                pad = max(pad, WIDEN_PAD)
            clip_to_tile(ob, pad)
            if slope:
                redo_slope_dz(ob, slope)
            if ob.get("tall"):
                open_ends(ob, pad)
    if half is not None:
        keeper = mesh_object("half", *half_tile(half, DIAG_OVERFILL if half_over is None else half_over),
                             material("road_curb", (0.62, 0.61, 0.59)))
        keeper.hide_render = True
        for ob in obs:
            if not ob.get("solid"):  # 房の多い植栽（Part.solid）は boolean で切らない
                boolean(ob, keeper, op="INTERSECT")
        bpy.data.objects.remove(keeper, do_unlink=True)
    bases = {(ob["pname"], ob["pi"]): ob for ob in obs}
    for ob in obs:
        base = bases.get((ob["follow"], ob["pi"])) if "follow" in ob else None
        if base is not None:
            ob["near_centre"] = list(_extent_centre(base))
    return obs


def _place(ob, part, i, paths, widths, moves, widths_of=None):
    """作った物に印を付け、分岐で通り道を削り、基準面の分だけ動かす。返すのは [物]（削って消えたら []）。
    widths_of（無くてよい）は経路ごとの横幅の倍率。あれば、ほかの経路の通り道の幅はその経路の倍率で決める"""
    ob["pname"], ob["pi"], ob["cut"] = part.name, i, False
    ob["k"] = widths.get(part.width, 1.0)
    mixed = widths_of is not None
    # 経路ごとに倍率を変えた組み立て（斜めの部分のある T字・十字）では、削られたかをタイルの中の面積で見る。
    # 斜めの部分の経路はタイルの外へ長く延ばしてあり、タイルの外だけで削られた直線の壁まで「削られた」になって、基盤が壁の外へ出た
    measure = _tile_area if mixed else (lambda o: sum(f.area for f in o.data.polygons))
    ob["solid"] = part.solid
    area = measure(ob) if part.corridor and len(paths) > 1 and not part.solid else 0.0
    if part.corridor and len(paths) > 1 and not part.solid:
        # ほかの経路の通り道に入る部分を削る。残るのは、通り道の集まりの外側の縁に立つ壁だけ。
        # 経路どうしが接する所（タイルの辺の近く）では、二つの経路の壁が同じ位置に重なる。先の経路の壁を残し、
        # 後の経路の壁は、先の経路の壁の位置まで含めて削る（重なった切れ端が、奥/手前の版で余分な壁として残った）
        kj = lambda j: (widths_of[j] if widths_of else widths).get(part.width, 1.0)
        narrow = lambda j: part.corridor * kj(j) - 0.02
        wide = lambda j: (part.corridor + (part.thick or WALL_W)) * kj(j) + 0.02
        top = part.corridor_top
        band = lambda w: [(-w, -1.0), (w, -1.0), (w, top), (-w, top)]
        others = [j for j in range(len(paths)) if j != i]
        if mixed and part.tall:
            # 壁は、ほかの経路のうちタイルの中でこの壁の側にあるものの通り道でだけ削る。斜めの部分の経路はタイルの外へ長く
            # 延ばしてあり、その通り道が反対側の壁の端まで削って、切れ端が 1px の縦線で残った（T字の直線の側の壁。AMI #16 の指摘）
            others = [j for j in others if _on_side(paths[j], paths[i], ob)]
        # 他の経路の通り道は 1 本ずつ順に削る。まとめて 1 つの形にすると、分岐・十字で帯どうしが重なって自己交差になり、
        # use_self=True（遅い）が要る。1 本の帯は自分と重ならないので use_self=False で足り、結果は同じ絵で速い（2026-11-17）
        geo = [[sweep(paths[j], band(wide(j) if j < i else narrow(j)))] for j in others]
        if mixed:
            # 経路の中心線の凸包（タイルの中）も削る。直線と斜めの部分の間（道床の凸包で埋めた所）に、直線の壁の切れ端が残った
            hull = _centre_hull(paths)
            if len(hull) >= 3:
                geo.append([prism(hull, -1.0, top)])
        for g in geo:
            cutter = mesh_object("corridor", *merge(g), make_material(part.material, part.name))
            recalc_normals(cutter)
            boolean(ob, cutter, use_self=False)
            bpy.data.objects.remove(cutter, do_unlink=True)
            if not ob.data.polygons:
                break
        if not ob.data.polygons:
            bpy.data.objects.remove(ob, do_unlink=True)
            return []
        ob["cut"] = measure(ob) < area * 0.98  # 通り道で一部が削られた壁
    # 動かすのは坂を当てて切り抜く前（切り抜きの余白より動く量が大きいので、後だと端が欠ける）
    move = moves[part.datum]
    if move is not None:
        for v in ob.data.vertices:
            v.co += move
    ob["mv"] = tuple(move) if move is not None else (0.0, 0.0, 0.0)  # 基盤の削りを、この物の動きに合わせるため（build_base）
    ob["tall"] = part.tall
    ob["ground"] = part.ground
    ob["front"] = part.front
    ob["thin"] = part.thin
    ob["widen"] = part.widen
    if part.follow:
        ob["follow"] = part.follow
    if part.where == "end":
        out = paths[i][0] - paths[i][1]  # 行き止まりの端の壁: 線路の外へ向く向き（near_camera）
        ob["outward"] = (out.x, out.y, 0.0)
    return [ob]


def _tile_area(ob):
    """物のうち、タイルの中（高さのある部品の切り抜きと同じ範囲）にある部分の面積。写しを切り抜いて測る。"""
    cp = ob.copy()
    cp.data = ob.data.copy()
    bpy.context.scene.collection.objects.link(cp)
    clip_to_tile(cp, TALL_PAD)
    area = sum(f.area for f in cp.data.polygons)
    me = cp.data
    bpy.data.objects.remove(cp, do_unlink=True)
    bpy.data.meshes.remove(me)
    return area


def _on_side(other, path, ob, eps=1e-3):
    """経路 other のタイルの中の部分が、経路 path から見て物 ob（path の壁）と同じ側にあるか。
    ob が path の中心線の上にあるとき（側が決まらない）は真"""
    a, b = path[0], path[-1]
    d = b - a
    side = lambda x, y: d.x * (y - a.y) - d.y * (x - a.x)
    vs = ob.data.vertices
    cx, cy = sum(v.co.x for v in vs) / len(vs), sum(v.co.y for v in vs) / len(vs)
    s = side(cx, cy)
    if abs(s) < eps:
        return True
    return any(side(x, y) * s > eps * abs(s) for x, y in _clip_points([other]))


def _clip_points(paths):
    """経路の中心線をタイルの四角で切った線分の端点（(x, y) の並び）。"""
    lim = TILE / 2
    pts = []
    for path in paths:
        for a, b in zip(path[:-1], path[1:]):
            d = b - a
            t0, t1 = 0.0, 1.0
            ok = True
            for p, q in ((-d.x, a.x + lim), (d.x, lim - a.x), (-d.y, a.y + lim), (d.y, lim - a.y)):
                if abs(p) < 1e-12:
                    if q < 0:
                        ok = False
                    continue
                r = q / p
                if p < 0:
                    t0 = max(t0, r)
                else:
                    t1 = min(t1, r)
            if ok and t0 <= t1:
                pts += [(a.x + d.x * t, a.y + d.y * t) for t in (t0, t1)]
    return pts


def _centre_hull(paths):
    """経路の中心線のうちタイルの中の部分の、凸包の頂点（反時計回りの (x, y)）。"""
    lim = TILE / 2
    pts = []
    for path in paths:
        for a, b in zip(path[:-1], path[1:]):
            # 線分をタイルの四角で切る（Liang-Barsky）
            d = b - a
            t0, t1 = 0.0, 1.0
            ok = True
            for p, q in ((-d.x, a.x + lim), (d.x, lim - a.x), (-d.y, a.y + lim), (d.y, lim - a.y)):
                if abs(p) < 1e-12:
                    if q < 0:
                        ok = False
                    continue
                r = q / p
                if p < 0:
                    t0 = max(t0, r)
                else:
                    t1 = min(t1, r)
            if ok and t0 <= t1:
                pts += [(a.x + d.x * t, a.y + d.y * t) for t in (t0, t1)]
    pts = sorted(set((round(x, 6), round(y, 6)) for x, y in pts))
    if len(pts) < 3:
        return pts
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def _arc_circle(path):
    """カーブの経路の中心と半径（経路の中ほどの 3 点を通る円）。"""
    a, b, c = (Vector((q.x, q.y)) for q in (path[1], path[len(path) // 2], path[-2]))
    d = 2 * (a.x * (b.y - c.y) + b.x * (c.y - a.y) + c.x * (a.y - b.y))
    ux = (a.length_squared * (b.y - c.y) + b.length_squared * (c.y - a.y) + c.length_squared * (a.y - b.y)) / d
    uy = (a.length_squared * (c.x - b.x) + b.length_squared * (a.x - c.x) + c.length_squared * (b.x - a.x)) / d
    centre = Vector((ux, uy))
    return centre, (a - centre).length


def _beyond_prisms(walls, paths, k, wu=None, ww=None, zr=(-2, 2), ref_move=None, ell_inner_stop=False):
    """残した壁それぞれの「外側」を表す柱の集まり（基盤や端の壁から削る型）。wu・ww は壁の位置と厚み（既定は線路）。
    zr は柱の高さの範囲。坂を当てた後の物を削るときは、坂の高さまで広げる（ROAD_CUT_Z）。
    経路ごとに倍率を変えて組み立てた壁（assemble の path_opts。印 "diag" が付く）は、壁の物の横幅の倍率（k）を使う
    （T字・十字の斜めの部分は倍率が違う。diag_curves）。
    ref_move（無くてよい）は削られる物の動き。そうした壁の動き（mv）と違えば、柱をその差だけずらす（斜めの部分は下げ幅が半分）。
    ell_inner_stop: 真なら L 字の角の内側の壁の柱を角で止める（下の L 字の節。雪の路面の板を内へ寄せて削るときだけ。#378）"""
    ww = ww or WALL_W
    cut = []
    for w in walls:
        mixed = "diag" in w
        uw = ((wu or WALL_U) + ww) * (w["k"] if mixed else k)
        path = [Vector((q.x, q.y)) for q in paths[w["pi"]]]
        s = -1 if w["pname"] == "wallL" else 1
        shift = None
        if ref_move is not None and mixed:
            dv = Vector(w["mv"]) - Vector(ref_move)
            shift = dv if dv.length > 1e-6 else None
        if w["pname"].startswith("endw"):  # 行き止まりの端の壁の奥
            d = (path[1] - path[0]).normalized()
            n, p0 = Vector((d.y, -d.x)), path[0] - d * ww
            if w["pname"] == "endw_edge":  # 端の壁がタイルの端に立つ（end_wall_at_edge）: 奥はタイルの外
                # 削られる物（基盤）は削った後に基準面の分だけ動き、タイルより余白 CLIP_PAD だけ大きく切り抜かれる。壁は動いた後に
                # タイルの辺で切られる。動きがタイルの外向き（カメラの側を向く端）だと、基盤だけが動いた分（在来線の bed で約 0.31）
                # 壁の外の面より外に残り、端の面の下に薄い板が出た（#44 の 7 番。2026-11-20）。外向きに動く分だけ内で削る
                out = max(0.0, -Vector(ref_move).to_2d().dot(d)) if ref_move is not None else 0.0
                p0 = path[0] - d * (_reach_edge(path) - out)
            pts = [p0 + n * 30, p0 - n * 30, p0 - n * 30 - d * 30, p0 + n * 30 - d * 30]
        elif isinstance(paths[w["pi"]], EdgeBendPath):  # カーブのセルの折れ線（#1882）
            off = [q + Vector((n.x, n.y)) * s * uw for q, (n, _) in ((path[i], _miter_normal(paths[w["pi"]], i)) for i in range(4))]
            d0, d1 = (path[1] - path[0]).normalized(), (path[3] - path[2]).normalized()
            # 東西の直線の部分の壁を切った版（sheetlib の _trim_bend_leg）は、その部分に沿って削らず、斜めの線の延長で削る
            free = [bool(w.get("bend_trim")) and abs(d.x) > abs(d.y) for d in (d0, d1)]
            if (Vector((d0.y, -d0.x)) * s).dot(d1) > 0:  # 角の内側: 外側の範囲は 1 つの凸形
                dm = (off[2] - off[1]).normalized()
                if w.get("bend_base_out"):  # 斜めの線を、曲げる長さだけ外（曲げない斜めの線）へ戻し、全部をその 1 本の線で削る
                    a, b = (q + (d1 if free[0] else -d0) * w["bend_base_out"] for q in (off[1] - dm * 40, off[2] + dm * 40))
                    n = Vector((dm.y, -dm.x)) * s * 40
                    cut.append(prism([(q.x, q.y) for q in (a, b, b + n, a + n)], *zr))
                    continue
                a, b = off[1] - (dm if free[0] else d0) * 40, off[2] + (dm if free[1] else d1) * 40
                cut.append(prism([(q.x, q.y) for q in (a, off[1], off[2], b, a + b - (off[1] + off[2]) / 2)], *zr))
            else:  # 角の外側: 3 本の線それぞれの外側の和
                for p0, p1, skip in zip(off[:-1], off[1:], (free[0], False, free[1])):
                    if skip:
                        continue
                    d = (p1 - p0).normalized()
                    n = Vector((d.y, -d.x)) * s
                    # 画面で縦向きの斜めは、壁と基盤の外の面が同じ列に来て、基盤の縁だけが壁の外へ 1px のぞく。0.5px 分だけ内で削る
                    trim = n * (BEND_BASE_TRIM if d.x * d.y < -1e-6 else 0.0)
                    a, b = p0 - d * 30 - trim, p1 + d * 30 - trim
                    cut.append(prism([(q.x, q.y) for q in (a, b, b + n * 40, a + n * 40)], *zr))
            continue
        elif len(path) == 3:  # L 字（MiterPath の経路。2 辺の中点 → 中心 → 辺の中点。#260）: 2 本の直線として、それぞれの外側を削る
            # （始点と終点を結ぶ斜めの直線で削ると、タイルの半分が消える）
            for i, (p0, p1) in enumerate(((path[0], path[1]), (path[1], path[2]))):
                d = (p1 - p0).normalized()
                n = Vector((d.y, -d.x)) * s
                a, b = p0 - d * 30, p1 + d * 30
                # 角の内側の壁の柱は角（中心）を越えて延び、もう一方の脚の、壁の外の面より外（タイルの辺までの帯と余白）を削る。
                # 帯の幅はタイルの辺と壁の外の面の差（道路で 0.05）だけで、ふだんは見えない（高架の躯体は、この帯で辺の側面が
                # 削られた形が今の絵）。雪の絵で路面の板だけを内へ寄せて削る（#360）と帯が 1 画素の幅になり、256 の角のタイルの辺に
                # 地面が透ける点線が出た（#378）。ell_inner_stop のときは、内側の柱をもう一方の脚の壁の外の面（中心から uw）で止める。
                # 外側の壁は角を越えて延ばす（角の外側の三角を削る）
                other = (path[2] - path[1]) if i == 0 else (path[0] - path[1])
                if ell_inner_stop and n.dot(other) > 0:
                    if i == 0:
                        b = p1 - d * uw
                    else:
                        a = p0 + d * uw
                cut.append(prism([(q.x, q.y) for q in (a + n * uw, b + n * uw, b + n * 40, a + n * 40)], *zr))
            continue
        elif len(path) > 4:  # カーブ
            c, r = _arc_circle(path)
            m = len(path) // 2
            tn = (path[m + 1] - path[m - 1]).normalized()
            inner = (c - path[m]).dot(Vector((tn.y, -tn.x)) * s) > 0
            ring = lambda rad: [c + Vector((math.cos(a), math.sin(a))) * rad for a in
                                (2 * math.pi * i / 64 for i in range(64))]
            if inner:
                cut.append(prism([(q.x, q.y) for q in ring(r - uw)], *zr))
            elif not w["cut"]:
                a, b = ring(r + uw), ring(40.0)
                # 4 個の大きな柱にまとめる（64 個の薄い柱を 1 つずつ抜くと、路面が扇形に欠け、白線の脇に細いすき間が出た。#260）
                for q0 in range(0, 64, 16):
                    idx = list(range(q0, q0 + 17))
                    poly = [a[i % 64] for i in idx] + [b[i % 64] for i in reversed(idx)]
                    cut.append(prism([(q.x, q.y) for q in poly], *zr))
            continue
        else:  # 直線・斜め
            d = (path[-1] - path[0]).normalized()
            n = Vector((d.y, -d.x)) * s
            # T字・十字の斜めの部分（カーブの代わり）の、タイルの角の側の壁は、カーブの内側の壁と同じく、いつも外側を削る。
            # 端が直線の通り道でわずかに削られて cut になるが、外側（タイルの角）にはほかの線路が無い
            corner = mixed and w["diag"] and ((path[0] + path[-1]) / 2).dot(n) > 0.5
            if w["cut"] and not corner:
                continue
            a, b = path[0] - d * 30, path[-1] + d * 30
            pts = [a + n * uw, b + n * uw, b + n * 40, a + n * 40]
        verts, faces = prism([(q.x, q.y) for q in pts], *zr)
        if shift is not None:
            verts = [Vector(v) + shift for v in verts]
        cut.append((verts, faces))
    return cut


BEND_BASE_TRIM = 0.06  # カーブのセルの折れ線（EdgeBendPath）の、画面で縦向きの斜めの基盤を壁の外の面より内で削る幅（pak128 で約 0.5px）


def _reach_edge(path):
    """経路の始点から、経路の逆向きにタイルの端までの距離（行き止まりの経路。bed_to_edge_shape と同じ求め方）。"""
    d = (path[1] - path[0]).normalized()
    return (TILE / 2 + Vector((path[0].x, path[0].y)).dot(d.to_2d())) / max(abs(d.x), abs(d.y))


# 斜めの基盤の、壁の無い側の幅（中心線から）。近い斜め（1 タイルずらした斜め 2 本、間隔は TILE / √2）の真ん中まで
DIAG_OPEN_HALF = TILE / (2 * math.sqrt(2))

DIAG_OPEN_UNDERCUT = 3.0  # 切り口の傾き（高さ 1 あたり中心線へ寄る幅）。基盤の厚み BASE_H で約 1 寄る


def _diag_open_cut(walls, path, inset=0.0):
    """斜めの基盤のうち、壁の無い側で、中心線から DIAG_OPEN_HALF より外を削る柱。
    タイルの角まで塗ると、近い斜めの隣の線のレールを隠し、角が隣の線の壁の外へ三角に突き出す（2026-11-14、ゲームで確認）。
    inset は高架の躯体用（切り口を DIAG_OPEN_HALF より inset だけ内へずらす。傾きは基盤と同じ DIAG_OPEN_UNDERCUT）"""
    sides = {-1 if w["pname"] == "wallL" else 1 for w in walls if w["pname"] in ("wallL", "wallR")}
    p0, p1 = Vector((path[0].x, path[0].y)), Vector((path[-1].x, path[-1].y))
    d = (p1 - p0).normalized()
    cut = []
    for s in (-1, 1):
        if s in sides:
            continue
        n = Vector((d.y, -d.x)) * s
        a, b = p0 - d * 30, p1 + d * 30
        # 切り口は下ほど中心線へ寄る斜め（上面の縁は DIAG_OPEN_HALF のまま）。縦に切ると、奥の線の切り口の側面（暗い）が
        # 手前の線の床の上に線で見えた（2026-11-14、ゲームで確認）。下向きの面はカメラから見えない
        lo, hi = DIAG_OPEN_HALF - inset - 2 * DIAG_OPEN_UNDERCUT, DIAG_OPEN_HALF - inset + 2 * DIAG_OPEN_UNDERCUT
        verts = [Vector((q.x, q.y, -2)) for q in (a + n * lo, b + n * lo, b + n * 40, a + n * 40)]
        verts += [Vector((q.x, q.y, 2)) for q in (a + n * hi, b + n * hi, b + n * 40, a + n * 40)]
        faces = [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]
        cut.append((verts, faces))
    return cut


def build_base(walls, paths, k, datum, slope, div, mat, clip=True, extra_cut=None, wu=None, ww=None, z0=0.0, depth=BASE_H,
               name="base", pad=CLIP_PAD):
    """基盤（道床の下の板。上面が路盤の面、厚み BASE_H は橋で側面に見える）を作る。
    タイル全面の板から、残した壁の外側だけを削る。壁のない側はタイルの端まで埋まるので、
    - 並べた線路の基盤とつながる（直線・斜め・直角カーブの内側と外側）
    - 分岐・十字で、基盤が壁を突き抜けない（壁の外側は必ず削られる）
    - 壁が 1 枚も無ければタイル全面になる（中線、1 タイルだけの軌道）
    walls は残した壁の物（assemble が pname・pi・cut を付けている）。通り道で一部が削られた直線の壁は、
    削られた先に線路があるので外側を削らない（カーブの内側の壁の外側は、ほかの通り道に重ならないのでいつも削る）。
    z0・depth・name は高架の躯体用（板の上面を z0 に置き、厚みを depth にする。名前で部品を見分ける）"""
    plate = mesh_object(name, *box(0, 0, z0 - depth / 2, TILE + 8, TILE + 8, depth), material(*mat))
    plate["tall"] = False
    move = datum_move(datum, slope, div)
    cut = _beyond_prisms(walls, paths, k, wu, ww, ref_move=move) + (extra_cut or [])
    if cut:
        cutter = mesh_object("basecut", *merge(cut), material(*mat))
        recalc_normals(cutter)
        boolean(plate, cutter)
        bpy.data.objects.remove(cutter, do_unlink=True)
    if move is not None:
        for v in plate.data.vertices:
            v.co += move
    if slope:
        apply_slope(plate, slope)
    if clip:
        clip_to_tile(plate, pad)
    if slope:
        redo_slope_dz(plate, slope)  # 坂で高さを書き直す印のある材質（高架の側面の段。#1328）だけ
    return plate


# trim_base_ends で切らずに残す上の面の厚み
BASE_END_LIP = 0.03


def trim_base_ends(ob, path, mat):
    """基盤 ob の、経路が抜ける 2 辺（path の始点と終点がある辺）の切り口を、上の面の下だけタイルの境ちょうどで切る。
    build_base はタイルより CLIP_PAD だけ大きく切るので、切り口の暗い面が角の縁の外へ 2〜5 画素の点に見えた（AMI #2003）。
    上の面（厚み BASE_END_LIP）は残す（上の面まで切ると、升の継ぎ目に 1 画素の点線が出た）。ほかの 2 辺も切らない
    （壁の無い版の床の側の辺。切ると並べた線の継ぎ目に点線が出た）"""
    top = max(v.co.z for v in ob.data.vertices) - BASE_END_LIP
    cut = []
    for end in (path[0], path[-1]):
        axis = 0 if abs(end.x) > abs(end.y) else 1
        center = [0.0, 0.0, top - 30]
        center[axis] = math.copysign(TILE / 2 + 20, end[axis])
        size = [TILE * 3, TILE * 3, 60]
        size[axis] = 40
        cut.append(box(*center, *size))
    cutter = mesh_object("endcut", *merge(cut), material(*mat))
    recalc_normals(cutter)
    boolean(ob, cutter)
    bpy.data.objects.remove(cutter, do_unlink=True)


def build_start_body(path, ground, datum, mat, u=None):
    """坂のタイルから始まる橋の端（Start）の躯体: 平らな基盤の下を、坂の地面まで埋める。
    ground(x, y) は基盤の面から見た地面の高さ（0 以下）。経路（タイルの辺から辺へ、軸に平行）に沿って一次式であること
    （地面が基盤の下面の高さを横切る点を 1 つだけ足すため）。"""
    d = (path[-1] - path[0]).normalized()
    half = TILE / 2
    # タイルの辺に頂点を置く（辺の外は地面の高さを辺のまま延ばす）
    pts = [path[0], path[0] + d * PATH_EXT, path[-1] - d * PATH_EXT, path[-1]]
    cl = lambda v: max(-half, min(half, v))
    floor_z = -BASE_H - 0.02  # 下の縁は基盤の下面より上へ出さない
    # 地面が基盤の下面の高さを横切る点にも頂点を置く。辺の頂点だけだと、高い側の辺で下の縁が基盤の下面に止まり、
    # 下の縁がその分（BASE_H、画面で約 3px）だけ坂より緩く傾いた（2 段の坂の 45 度の縁が 43.8 度。AMI #90）
    tile_pts = pts[1:3]
    ga, gb = (ground(cl(p.x), cl(p.y)) for p in tile_pts)
    if (ga - floor_z) * (gb - floor_z) < 0:
        pts.insert(2, tile_pts[0].lerp(tile_pts[1], (floor_z - ga) / (gb - ga)))
    u = u or WALL_U + WALL_W
    ob = mesh_object("startbody", *sweep(pts, [(-u, -60.0), (u, -60.0), (u, -BASE_H), (-u, -BASE_H)]), material(*mat))
    ob["tall"] = False
    for v in ob.data.vertices:
        if v.co.z < -10:
            v.co.z = min(ground(cl(v.co.x), cl(v.co.y)), floor_z)
    move = datum_move(datum)
    if move is not None:
        for v in ob.data.vertices:
            v.co += move
    clip_to_tile(ob)
    return ob
