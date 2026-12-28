"""歩道の way（道路の隣のタイルに敷く、別の waytype の way。AMI。ADR 0003）と、歩道の柵の way-object のシート。

歩道の way（sidewalk_sheet）:
絵は自分のつながり（隣の歩道とつながる辺）だけで決まる: タイル全面を歩道の高さの板（縁石の色）にし、上に敷石を敷く。
つながらない辺では敷石を縁石の上面の幅だけ内へ下げ、縁石の上面の帯と立ち上がりを見せる（隣が道路なら、道路との境の縁石になる）。
立ち上がりが見えるのは手前の辺（南・東）だけで、奥の辺（北・西）は上面の帯で縁石に見せる。
部品の寸法・材質は道路の歩道（road_parts の curb・paving。SIDEWALK_H・CURB_W）と同じ。雪の絵は道路の歩道と同じく雪の材質（ROAD_SNOW_SKIN）。
敷石と雪の材質は sidewalk_sheet の引数で替えられる（AMI の歩道は敷石の種類ごとに 1 枚と、まだらの雪）。
elevated なら高架の版（dat は system_type=1）: 板の下に、道路の高架と同じ深さの基盤と躯体を足し、持ち分を躯体の下まで広げる。
2 段の坂（急坂）は階段にする（#679。STAIR_STEPS。高架の版と、1 段の坂は斜面のまま）。
斜めの絵（diagonal）は持たない（本体は斜めの絵の無い way に、カーブの絵を使う。boden/wege/weg.cc の calc_image）。

歩道の柵（sidewalk_fence_sheet）: 歩道の上に立つ柵の way-object（#119）。柵は経路ではなく、歩道の板の縁（つながらない辺）に沿って立てる
（歩道の絵が四角いタイルなので、カーブでも柵はタイルの辺に沿う L 字になる）。行き止まりの閉じた辺には立てない（横断歩道へ続く口）。
版は single（つながらない辺の全部）・back（奥の辺: 北・西）・front（手前の辺: 南・東）。奥の辺の柵は奥の絵（backimage）、
手前の辺の柵は手前の絵（frontimage）に描く。柵の足元の高さは歩道の敷石の上面で、地上と高架の歩道で同じ way-object を使う。
"""
import math
import os
import re

import numpy as np
from mathutils import Vector

from sheet_rows import FENCE_FRONT_ROW, SIDEWALK_SNOW_ROWS  # 雪の絵の行のずらしと、柵の手前の絵の行（奥の絵 4 行 → 手前の絵 4 行）。dat を書く側も同じ定義を読む（#302）

from . import core as _core
from . import sheetlib as _s
from . import vegetation as _veg
from .cells import (MASK_NAMES, ROAD_CY, SHADOW_ALPHA, _code, _ground_mask, cut_alpha, exits_of, load_rgba8, make_sheet, render_cell,
                    save_own_mask, save_rgb, save_rgba, spread_rows, widen_columns)
from .core import (ALPHA_THRESHOLD, CELL, H, ONLY, SCALE, SHADOW_MASK, TILE, TRANSPARENT, _SNOW, apply_slope, box, clear_models, make_material, mesh_object,
                   named_materials, set_anchor)
from .road_parts import CURB_W, SIDEWALK_H, _M_CURB, _M_PAVING
from .wall_parts import BASE_H, ELEV_BODY_D, ELEV_BODY_INSET, _M_BASE, _M_ELEV_BODY

SIDEWALK_PAD = 1.0       # つながる辺で、板と敷石をタイルの外へ延ばす量（持ち分で切る。隣の歩道との継ぎ目に地面を出さない）
SIDEWALK_FOOT = 0.3      # 板の下端（地面より下。手前の辺の立ち上がりの下の縁を持ち分の縁まで届かせる）
PAVING_TH = 0.02         # 敷石の厚み（道路の歩道の paving と同じ）
# 2 段の坂（急坂）は階段にする（#679）。段の数は STAIR_STEPS。1 段の坂は斜面のまま（iss の歩道と同じ）。
# 試しの案（両脇の壁・1 段の坂も階段）は、ユーザーが「階段のみ」を選んだので入れていない。
STAIR_STEPS = {"up2": 16}
# 高架の歩道の行き止まり（片側だけつながる）のセルは、端を閉じず直線と同じに描く（#799）。地上の坂（階段）の上端へ高架をつなぐと、
# 坂と高架の向きがつながらず（build_way で敷くと坂は片側・高架は反対側だけ）、高架の端のタイルが行き止まりの絵になって、縁石の帯が床を横切って見えた
ELEV_END_OPEN = {"s": "ns", "n": "ns", "w": "ew", "e": "ew"}
# 夏の蹴上げ: 縁石の色のままだと、16 段では明るい線が強い縞になる。敷石との差を縁石の 6 割にする（#1729）
_M_STAIR_RISER = ("sidewalk_stair_riser", (0.46, 0.455, 0.44), 0.9)
_M_STAIR_SHADE_SNOW = ("sidewalk_stair_shade_snow", (0.70, 0.74, 0.86), 0.9)  # 雪の階段の蹴上げ（段の影。#1248）
SNOW_TOP_MIN = 198       # 雪の坂の上面とみなす緑の下限（_tone_snow_slope。立ち上がりの線は 160 前後、いちばん暗い坂の上面は 204 前後。#1414）
STAIR_SINK = 0.05       # 踏面の箱を斜面の板の中へ食い込ませる量
STAIR_AXIS = {"12": (0, 1), "9": (-1, 0), "3": (0, -1), "6": (1, 0)}  # 坂の名前 → 上がる向き。t = ax*x + ay*y + TILE/2 が 0（低い辺）〜TILE（高い辺）
# 持ち分を上へ広げる行数。板の上面は地面より SIDEWALK_H 高く、奥の辺（北・西）の縁石の上面の帯が地面の菱形より上に出る
SIDEWALK_RISE = 3 * SCALE

# 高架の版: 板（縁石の色）は道路の高架の路面の下の基盤の上面（ROAD_BASE_DROP 下）まで。その下に基盤（BASE_H）と躯体（ELEV_BODY_D）。
# 深さは道路の高架（sheetlib の road_sheet の elev_body）と同じにし、並べた高架の道路と床の下の縁をそろえる。
# 躯体は、つながらない辺で ELEV_BODY_INSET 内へ下げる（道路の高架の、壁のある側と同じ）。道路用の橋脚（ami_pier_road）の上端もこの深さに合う
SIDEWALK_ELEV_LOWER = math.ceil((BASE_H + ELEV_BODY_D + _s.ROAD_BASE_DROP) * 16 * SCALE / H) + 2  # 持ち分を下へ広げる行数（AMI の道路の高架と同じ）

# 歩道の柵（横断防止柵・転落防止柵の形。白く塗った鋼）。寸法の単位は 1 ≈ 1.15m（docs/reference/way-detail-measures.md の 12 章）。
# 画面で 1px を切る部品は消えるので、横木・柱は 1.3px 以上（高さ 1 ≈ 7.8px）にする
FENCE_IN = 0.32          # タイルの辺から柵の中心まで（縁石の上面の帯 CURB_W の内側の縁のあたり）
FENCE_H = 0.85           # 柵の高さ（敷石の上面から。約 1m・約 6.6px）
FENCE_POST = 0.13        # 柱の太さ
FENCE_RAIL_W = 0.11      # 横木の厚み（水平）
FENCE_TOP_H = 0.17       # 上の横木の高さ（縦。約 1.3px）
FENCE_MID = (0.38, 0.15)  # 中の横木の下端と高さ
# 柱の並び: 辺に沿って FENCE_PITCH ごと。タイルの辺の上には置かない（隣のタイルと半分ずつになる）ので、半ピッチずらす。
# 4 本でタイル 1 辺（直線の画面で約 18px ごと）
FENCE_PITCH = TILE / 4
FENCE_PAD = 0.6          # 隣の柵へ続く端で、横木をタイルの外へ延ばす量（持ち分で切る）
FENCE_RISE = 11 * SCALE          # 柵の持ち分を上へ広げる行数（柵の高さ 約 7px と敷石の高さ 約 2px に余り）
FENCE_ALPHA = 128        # これより覆われていない縁の画素は捨てる（壁と同じく、半透明の縁が暗い点線になるため）
_M_FENCE = ("sidewalk_fence", (0.80, 0.81, 0.80), 0.5, 0.3)
# 版 → 柵を立てる辺
FENCE_SIDES = {"single": "nsew", "back": "nw", "front": "se"}

# セル（行, 列）→ 名前。位置は線路の way と同じ（ami_dat.py の IMAGES）。カーブは行 2 の列 5〜8（斜めのセルは無い）
_CELLS = {
    (0, 2): "ns", (0, 3): "ew", (0, 5): "s", (0, 6): "w", (0, 7): "n", (0, 8): "e", (0, 9): "single",
    (2, 5): "curve_sw", (2, 6): "curve_nw", (2, 7): "curve_ne", (2, 8): "curve_se",
    (3, 5): "nse", (3, 6): "new", (3, 7): "nsw", (3, 8): "sew", (3, 9): "nsew",
}


def _slopes():
    """坂のセル（行 1）→ (名前, 坂の高さ)。単坂は列 0〜3、急坂は列 5〜8（12・9・3・6 の順。橋脚のシートと同じ）"""
    half = TILE / 2
    up = lambda n, f: (lambda x, y: n * H * f(x, y) / TILE)
    out = {}
    for n, base in ((1, 0), (2, 5)):
        pre = "up" if n == 1 else "up2_"
        out[(1, base)] = (f"{pre}12", up(n, lambda x, y: y + half))
        out[(1, base + 1)] = (f"{pre}9", up(n, lambda x, y: half - x))
        out[(1, base + 2)] = (f"{pre}3", up(n, lambda x, y: half - y))
        out[(1, base + 3)] = (f"{pre}6", up(n, lambda x, y: x + half))
    return out


def _jobs():
    """描くセル（行, 列）→ (名前, つながる辺, 坂の高さ)。ONLY のときは、その名前と南北の直線だけ"""
    jobs = {pos: (name, exits_of(name), None) for pos, name in _CELLS.items()}
    jobs.update({pos: (name, exits_of(name), slope) for pos, (name, slope) in _slopes().items()})
    if ONLY:
        jobs = {k: v for k, v in jobs.items() if v[0] in ONLY + ("ns",)}
    return jobs


def _stair_of(cname_base):
    """セルの名前（up12・up2_9 など）→ (上がる向き, 高さ, 段数)。階段にしないセルは None"""
    m = re.fullmatch(r"(up2?)_?(12|9|3|6)", cname_base)
    if not m:
        return None
    n = STAIR_STEPS.get(m.group(1), 0)
    if n <= 0:
        return None
    return STAIR_AXIS[m.group(2)], (2 if m.group(1) == "up2" else 1) * H, n


def _side_extent(exits, side, inset, ends=None):
    """辺 side（n/s/e/w）の端の座標の絶対値。つながる辺はタイルの外へ SIDEWALK_PAD 延ばし、つながらない辺は inset だけ内へ。
    ends（{辺: 端の位置}。タイルの中心からその辺の向きへ測る）にある辺は、その位置で止める（橋の端のマス。#1596）"""
    if ends and side in ends:
        return ends[side]
    half = TILE / 2
    return half + SIDEWALK_PAD if side in exits else half - inset


def bend(ob, slope):
    """坂の高さを形に当てる。途中で折れる坂（属性 folds = ((折れる線の上の点, 線に直角な向き), …) を持つ関数。#1596）は、先に折れる線で面を切る"""
    folds = getattr(slope, "folds", ())
    if folds:
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        for co, no in folds:
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
        bm.to_mesh(ob.data)
        bm.free()
    apply_slope(ob, slope)


def _slab(exits, inset, z0, z1, mat, name, slope, ends=None):
    w, e = -_side_extent(exits, "w", inset, ends), _side_extent(exits, "e", inset, ends)
    s, n = -_side_extent(exits, "s", inset, ends), _side_extent(exits, "n", inset, ends)
    ob = mesh_object(name, *box((w + e) / 2, (s + n) / 2, (z0 + z1) / 2, e - w, n - s, z1 - z0), mat)
    if slope:
        bend(ob, slope)
    return ob


def floor_slabs(exits, slope, curb, paving, z0, ends=None):
    """歩道の床: 縁石の色の板（下端 z0）と、上に敷く敷石。縁石の板を返す"""
    ob = _slab(exits, 0.0, z0, SIDEWALK_H, curb, "curb", slope, ends)
    _slab(exits, CURB_W, SIDEWALK_H, SIDEWALK_H + PAVING_TH, paving, "paving", slope, ends)
    return ob


def elev_slabs(exits, slope, ends=None):
    """高架の歩道の床の下の基盤と躯体"""
    base = -_s.ROAD_BASE_DROP - BASE_H
    _slab(exits, 0.0, base, -_s.ROAD_BASE_DROP, make_material(_M_BASE, "base"), "base", slope, ends)
    _slab(exits, ELEV_BODY_INSET, base - ELEV_BODY_D, base, make_material(_M_ELEV_BODY, "elev_body"), "elev_body", slope, ends)


def _stair_treads(exits, curb, paving, stair, shade=None, side=None):
    """階段の踏面。坂の斜面の板（_slab）の上に、坂の向き（低い辺から高い辺）を n 段に切り、段 k（0 始まり）を高さ rise*(k+1)/n の平らな箱にして重ねる。
    斜面の板が下の面と側面（地面より SIDEWALK_FOOT 下まで）を受け持つので、段の下の面が地面から飛び出さない。
    箱は斜面の板の上面（段の低い側の高さ）から重ね、板の中へ少し食い込ませる。shade は蹴上げの面（坂の低い側を向く面）の材質（夏は _M_STAIR_RISER、雪は段の影。#1248・#1729）"""
    (ax, ay), rise, n = stair
    half = TILE / 2
    for name, mat, inset, z_lo, z_hi in (("tread", curb, 0.0, SIDEWALK_H, SIDEWALK_H), ("tread_paving", paving, CURB_W, SIDEWALK_H, SIDEWALK_H + PAVING_TH)):
        # 敷石の箱は、坂の向きの両端を PAVING_TH だけ縮める。縁石の箱の蹴上げの面と同じ平面に敷石の蹴上げの面が重なると、
        # 2 色が重なって縞・くさび形の斑に見える（#679。縮めると、蹴上げは縁石の箱の面だけになる）
        shrink = PAVING_TH if name == "tread_paving" else 0.0
        w, e = -_side_extent(exits, "w", inset), _side_extent(exits, "e", inset)
        s, nn = -_side_extent(exits, "s", inset), _side_extent(exits, "n", inset)
        for k in range(n):
            # 最上段の高い側の端は、次のタイル（高架の床など）へ続くので縮めない（縮めると縁石の色の細い線が床との境に横切って見えた。#799）
            ta, tb = k * TILE / n + shrink, (k + 1) * TILE / n - (shrink if k < n - 1 else 0.0)
            lo, hi = (ta - half, tb - half) if (ax + ay) > 0 else (half - tb, half - ta)
            x0, x1, y0, y1 = w, e, s, nn
            if ax:
                x0, x1 = max(x0, lo), min(x1, hi)
            else:
                y0, y1 = max(y0, lo), min(y1, hi)
            if x1 - x0 < 1e-6 or y1 - y0 < 1e-6:
                continue
            zb = z_lo + rise * k / n - STAIR_SINK
            zt = z_hi + rise * (k + 1) / n
            ob = mesh_object(f"{name}_{k}", *box((x0 + x1) / 2, (y0 + y1) / 2, (zb + zt) / 2, x1 - x0, y1 - y0, zt - zb), mat)
            if shade:
                ob.data.materials.append(shade)
                for poly in ob.data.polygons:
                    if poly.normal.x * ax + poly.normal.y * ay < -0.9:
                        poly.material_index = 1
            if side and ax > 0 and k == n - 1:   # 東へ上る坂の最上段は、板の東の端を覆う。同じ灰色の直線になるので明るくする（#1578）
                _east_faces(ob, side)


def _east_faces(ob, mat):
    """ob の東向きの縦の面（画面の右下の側面。光が当たらず暗い）の材質を mat にする（雪の絵。#1578）"""
    ob.data.materials.append(mat)
    for poly in ob.data.polygons:
        if poly.normal.x > 0.7 and abs(poly.normal.z) < 0.5:
            poly.material_index = len(ob.data.materials) - 1


def _build(exits, slope, snow, paving_mat, snow_mat, elevated, stair=None, edge_snow=None, floor_snow=None, side_snow=None):
    """歩道 1 タイルの形。elevated なら板の下に基盤と躯体を足す。stair は階段にする坂（_stair_of の値。elevated とは同時に使わない）。
    edge_snow・floor_snow は、高架の版の雪の絵の縁石（上面の帯と立ち上がり）・敷石の材質（無ければ snow_mat。#1489）。
    side_snow は地上の版の雪の絵の、東向きの側面の材質（無ければ縁石と同じ。階段にする坂は段の下の板と、板の東の端を覆う最上段だけ。#1578）"""
    side = make_material(side_snow, "curb_side") if snow and side_snow and not elevated else None
    curb = make_material((elevated and edge_snow or snow_mat) if snow else _M_CURB, "curb")
    paving = make_material((elevated and floor_snow or snow_mat) if snow else paving_mat, "paving")
    if stair:
        # 斜面の板は、高い側の端をタイルの縁で止める。延ばすと板が坂のまま上へ続き、最上段の先の持ち分の余り（SIDEWALK_RISE）に
        # 縁石の色の線として覗く（高架の床との境を横切る線。#799）。低い側は隣のタイルへ続くので延ばす
        high = {(0, 1): "n", (0, -1): "s", (1, 0): "e", (-1, 0): "w"}[stair[0]]
        ob = _slab(exits.replace(high, ""), 0.0, -SIDEWALK_FOOT, SIDEWALK_H, curb, "curb", slope)
        if side:   # 段の下の斜面の板（#1578。踏面は、板の端を覆う最上段だけ _stair_treads が明るくする）
            _east_faces(ob, side)
        # 低い側の隣へ延ばす分にも敷石を張る。本体は北へつながるマスの絵を上の辺で切るので、2 倍では境に 1px の抜けができ、
        # 縁石の色のままだと抜けから明るい点が並んで見えた（#1581）。段の下は踏面の箱に隠れる（上面を縁石の板のすぐ上にして、踏面の縁石の上へ出ないようにする）
        _slab(exits.replace(high, ""), CURB_W, SIDEWALK_H - PAVING_TH, SIDEWALK_H + 0.001, paving, "paving", slope)
        _stair_treads(exits, curb, paving, stair, make_material(_M_STAIR_SHADE_SNOW, "stair_shade") if snow else make_material(_M_STAIR_RISER, "stair_riser"), side)
        return
    ob = floor_slabs(exits, slope, curb, paving, -_s.ROAD_BASE_DROP if elevated else -SIDEWALK_FOOT)
    if side:
        _east_faces(ob, side)
    if elevated:
        elev_slabs(exits, slope)


def _own(cname, slope, rise, lower=0):
    """持ち分: 道路と同じ菱形（ROAD_CY）を上へ rise 行、下へ lower 行広げて書く（cells の make_sheet が当てる）。
    一時フォルダは描くときの sheetlib の WORK を引く（名前で取り込むと、入口が描く前に WORK を切り替えたときに付いていかない。
    cells は切り替えた先から持ち分を読むので、絵がずれた。AMI の round.py の _run。docs/records/2026-11-20_ami-road-refine-round1.md）"""
    m = _ground_mask(slope, None, ROAD_CY, lower=lower)
    m = spread_rows(m, up=rise)
    save_own_mask(os.path.join(_s.WORK, cname + "_own.png"), m)
    return m


def _cell(cname, exits, slope, snow, paving_mat, snow_mat, elevated, base=None, edge_snow=None, floor_snow=None, side_snow=None):
    clear_models()
    stair = _stair_of(base) if base and slope and not elevated else None
    _build(exits, slope, snow, paving_mat, snow_mat, elevated, stair, edge_snow, floor_snow, side_snow)
    path = render_cell(cname)
    _own(cname, slope, SIDEWALK_RISE, SIDEWALK_ELEV_LOWER if elevated else 0)
    return path


def _tone_snow_slope(path, shift, lo, hi, span=None, top_min=SNOW_TOP_MIN):
    """雪の坂の上面の色を、平らなマスと同じ夜の段に収める（描いた PNG を書き換える。#1414）。上面の画素（緑が span の範囲）に shift を足し、
    上面と、坂の先に覗く平らな帯（緑が top_min 以上）を lo〜hi に切り詰める。縁石の立ち上がりの線には触らない"""
    span = span or (top_min, 255)
    img = load_rgba8(path).copy()
    seen, g = img[..., 3] > 0, img[..., 1]
    slope = seen & (g >= span[0]) & (g <= span[1])
    rgb = img[..., :3].astype(np.int32)
    rgb[slope] += np.array(shift, np.int32)
    top = slope | (seen & (g >= top_min))
    img[top, :3] = np.clip(rgb[top], lo, hi).astype(np.uint8)
    save_rgba(path, img)


def toned_cell(cname, name, exits, slope, is_snow, paving, snow, elevated, snow_slope=None, edge_snow=None, floor_snow=None,
               snow_top_min=SNOW_TOP_MIN, side_snow=None, summer_slope=None):
    """歩道 1 セルを描き、坂の上面の色を合わせる（雪は snow_slope、夏は summer_slope）。描いた PNG のパスを返す（引数は sidewalk_sheet と同じ）"""
    path = _cell(cname, exits, slope, is_snow, paving, snow, elevated, name, edge_snow, floor_snow, side_snow)
    if is_snow and snow_slope and name in snow_slope[2] and not _core.LAYOUT:
        shift, *span = snow_slope[2][name]
        _tone_snow_slope(path, shift, *snow_slope[:2], *(span or (None,)), snow_top_min)
    if not is_snow and summer_slope and name in summer_slope and not _core.LAYOUT:
        shift, span = summer_slope[name]
        _tone_snow_slope(path, shift, 0, 255, span, span[0])
    return path


def sidewalk_sheet(sheet, label="S", style="road", paving=None, snow=None, elevated=False, mat_skin=None, snow_slope=None,
                   edge_snow=None, floor_snow=None, snow_top_min=SNOW_TOP_MIN, side_snow=None, summer_slope=None):
    """歩道の way のシート。夏の絵は行 0〜3、雪の絵は行 SIDEWALK_SNOW_ROWS 下。アイコン（0,0）・カーソル（0,1。南北の直線）は仮の絵。
    paving は敷石の材質（無ければ道路の歩道と同じ _M_PAVING）、snow は雪の絵の縁石・敷石の材質（無ければ _SNOW）。make_material に渡せるもの。
    elevated は高架の版（板の下に基盤と躯体）。mat_skin は基盤・躯体の材質の名前による差し替え（road_sheet の mat_skin と同じ）。
    snow_slope は雪の坂の上面の色の合わせ方 (下限の RGB, 上限の RGB, {坂の名前（up12・up2_12 など）: (足す RGB,) か (足す RGB, 坂の面とみなす緑の範囲)})。
    None なら描いたまま（#1414。_tone_snow_slope）。
    summer_slope は夏の坂の上面の色の合わせ方 {坂の名前: (足す RGB, 坂の面とみなす緑の範囲)}。None なら描いたまま（#1660）。
    edge_snow は雪の絵の縁石の帯と立ち上がり、floor_snow は雪の絵の敷石の材質（無ければ snow）。snow_top_min は坂の上面とみなす緑の下限（#1489）。
    side_snow は地上の版の雪の絵の、東向き（画面の右下）の側面の材質（無ければ縁石と同じ。縁石の材質のままだと陰で灰色の線に見える。階段にする坂は段の下の板と、板の東の端を覆う最上段だけ。#1578）"""
    paving, snow = paving or _M_PAVING, snow or _SNOW
    with named_materials(mat_skin):
        set_anchor(ROAD_CY)  # 道路と同じ（dat のオフセット -64,-32）
        cells = {}
        for is_snow, dr in ((False, 0), (True, SIDEWALK_SNOW_ROWS)):
            for (r, c), (name, exits, slope) in _jobs().items():
                cname = f"{sheet}_{'snow_' if is_snow else ''}{name}"
                if elevated and name in ELEV_END_OPEN:
                    exits = ELEV_END_OPEN[name]
                cells[(r + dr, c)] = toned_cell(cname, name, exits, slope, is_snow, paving, snow, elevated, snow_slope, edge_snow, floor_snow,
                                                snow_top_min, side_snow, summer_slope)
        clear_models()
        _build("ns", None, False, paving, snow, elevated)
        cells[(0, 0)] = _s.render_icon(sheet + "_icon", 0.5, shift=(-0.14, 0.2), label=label, style=style)
        cells[(0, 1)] = cells[(0, 2)]
        make_sheet(cells, 2 * SIDEWALK_SNOW_ROWS, 10, os.path.join(_s.SRC, sheet + ".png"))


def icon_only_sheet(sheet):
    """アイコン（0,0）とカーソル（0,1）の置き場だけのシート（透明。icons.py が書く）。絵の行がほかのシートを指す way のため（AMI の道路の属性の歩道）"""
    save_rgb(os.path.join(_s.SRC, sheet + ".png"), np.full((CELL, 2 * CELL, 3), TRANSPARENT, np.uint8))


def sidewalk_mix_brick_material(name, rgb, mortar, scale, third, frac):
    """敷石の材質（core.brick_material と同じ Brick。rgb・mortar・scale の意味も同じ）の、敷石の frac の割合を third の色にした版（#874 の精細化のラウンド 1 で採った）。
    同じ目地・同じ Scale の 2 つ目の Brick を重ね、敷石ごとの乱数 + Bias が 0 を超える物（frac の割合）だけを third にする。
    手本は iss の歩道（赤れんがに 1〜2 割の濃い敷石がばらばらに混ざる）。歩道の絵はつながりごとに 1 枚で、広場の中のタイルは同じ絵なので、
    混ぜた敷石はタイルごとに同じ並びで繰り返す（色の差を大きくすると斜めの列に見える。docs/records/2026-12-19_ami-sidewalk-refine-round1.md）"""
    import bpy
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    bsdf = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    b1 = N.new("ShaderNodeTexBrick")
    b1.inputs["Scale"].default_value = scale
    b1.inputs["Color1"].default_value = (*rgb, 1)
    b1.inputs["Color2"].default_value = (*(x * 0.85 for x in rgb), 1)
    b1.inputs["Mortar"].default_value = (*mortar, 1)
    b1.inputs["Mortar Size"].default_value = 0.03
    b2 = N.new("ShaderNodeTexBrick")
    b2.inputs["Scale"].default_value = scale
    b2.inputs["Color1"].default_value = (0, 0, 0, 1)
    b2.inputs["Color2"].default_value = (1, 1, 1, 1)
    b2.inputs["Mortar"].default_value = (0, 0, 0, 1)
    b2.inputs["Mortar Size"].default_value = 0.03
    b2.inputs["Bias"].default_value = -(1.0 - frac)
    L.new(tc.outputs["Object"], b1.inputs["Vector"])
    L.new(tc.outputs["Object"], b2.inputs["Vector"])
    sep = N.new("ShaderNodeSeparateColor")
    L.new(b2.outputs["Color"], sep.inputs["Color"])
    gt = N.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.0
    L.new(sep.outputs[0], gt.inputs[0])
    mix = N.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    L.new(gt.outputs[0], mix.inputs["Factor"])
    L.new(b1.outputs["Color"], mix.inputs["A"])
    mix.inputs["B"].default_value = (*third, 1)
    L.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.9
    return m


# ---------------------------------------------------------------- 歩道の柵（way-object。#119）

def fence_sides(name, variant):
    """セルの名前と版から、柵を立てる辺（n/s/e/w の文字列）。つながらない辺のうち版の辺で、行き止まりの閉じた辺（出口の反対）は除く"""
    exits = exits_of(name)
    sides = [d for d in "nsew" if d not in exits and d in FENCE_SIDES[variant]]
    if len(exits) == 1:
        closed = {"n": "s", "s": "n", "e": "w", "w": "e"}[exits]
        sides = [d for d in sides if d != closed]
    return "".join(sides)


def _fence_edge(side, sides, mat, slope, ends=None):
    """辺 side に沿う柵（柱と上・中の横木）を作る。辺の両端は、隣の辺にも柵があれば角で止め（角に柱を立てる）、
    無ければタイルの外へ延ばす（隣のタイルの柵へ続く。持ち分で切る）。ends にある向きの端は、その位置で止める（_side_extent と同じ。#1596）"""
    half = TILE / 2
    c = half - FENCE_IN
    z0 = SIDEWALK_H + PAVING_TH
    # 辺に沿う向きの座標 t の範囲と、辺に直角な向きの位置。n・s は x に沿い、e・w は y に沿う
    along_x = side in "ns"
    across = c if side in "ne" else -c
    lo_side, hi_side = ("w", "e") if along_x else ("s", "n")
    t0 = -c if lo_side in sides else -half - FENCE_PAD
    t1 = c if hi_side in sides else half + FENCE_PAD
    if ends:
        t0, t1 = -ends.get(lo_side, -t0), ends.get(hi_side, t1)
    obs = []

    def piece(name, tc, length, zc, height, thick):
        if along_x:
            verts = box(tc, across, zc, length, thick, height)
        else:
            verts = box(across, tc, zc, thick, length, height)
        obs.append(mesh_object(name, *verts, mat))

    piece("fence_top", (t0 + t1) / 2, t1 - t0, z0 + FENCE_H - FENCE_TOP_H / 2, FENCE_TOP_H, FENCE_RAIL_W)
    piece("fence_mid", (t0 + t1) / 2, t1 - t0, z0 + FENCE_MID[0] + FENCE_MID[1] / 2, FENCE_MID[1], FENCE_RAIL_W)
    posts = [-half + FENCE_PITCH * (k + 0.5) for k in range(int(TILE / FENCE_PITCH))]
    posts = [t for t in posts if t0 - 1e-6 <= t <= t1 + 1e-6]
    posts += [t for t, d in ((-c, lo_side), (c, hi_side)) if d in sides]  # 角の柱
    for t in posts:
        piece("fence_post", t, FENCE_POST, z0 + FENCE_H / 2, FENCE_H, FENCE_POST)
    if slope:
        for ob in obs:
            bend(ob, slope)
    return obs


def _shadow_pixels(path):
    """render_cell が書いた絵（path）の、影の材質（SHADOW_MASK）の画素（真偽の配列）。マスクが無ければ全部 False。
    見分け方は cells の apply_special と同じ（マスクの赤の値がいちばん近い番号が影で、不透明度が ALPHA_THRESHOLD 以上）"""
    p = path[:-4] + "_mask.png"
    if not os.path.exists(p):
        return None
    mask = load_rgba8(p)
    codes = np.array([_code(k) for k in range(len(MASK_NAMES))])
    k_of = np.abs(mask[..., 0].astype(np.int32)[..., None] - codes).argmin(axis=-1)
    return (mask[..., 3] >= ALPHA_THRESHOLD) & (k_of == MASK_NAMES.index(SHADOW_MASK))


def _beyond_edges(m, use):
    """持ち分 m の手前の 2 辺（画面で左下の s 辺・右下の e 辺）のうち、use にある辺の外（線より下）の画素（真偽の配列）。
    辺の線は m の下の縁から取る（左の角・下の角・右の角の 3 点を結ぶ。坂でも辺は画面で直線）。下の角の列はセルの中央。
    use に無い辺の外は入れない（生け垣の帯の端の延長の影が、隣のタイルの影と重なって濃くならないように。#868）"""
    h, w = m.shape
    cols = np.nonzero(m.any(axis=0))[0]
    if len(cols) < 3:
        return np.zeros_like(m)
    low = np.array([np.nonzero(m[:, x])[0].max() if m[:, x].any() else -1 for x in range(w)])
    xl, xr, xc = cols.min(), cols.max(), w // 2
    yy, xx = np.indices(m.shape)
    out = np.zeros_like(m)
    if "s" in use:
        out |= yy > low[xl] + (low[xc] - low[xl]) * (xx - xl) / max(1, xc - xl)
    if "e" in use:
        out |= yy > low[xc] + (low[xr] - low[xc]) * (xx - xc) / max(1, xr - xc)
    return out


def _grow_from(seed, cand):
    """cand のうち、seed から上下左右に cand の画素だけを通ってつながる画素（seed は含めない）。
    持ち分の中の影から続く所だけを残し、離れた欠片（坂のセルで生け垣の帯の端の影が持ち分の外に点で残った。#868）を残さない"""
    keep = seed.copy()
    for _ in range(seed.shape[0]):
        grown = keep.copy()
        grown[1:] |= keep[:-1]
        grown[:-1] |= keep[1:]
        grown[:, 1:] |= keep[:, :-1]
        grown[:, :-1] |= keep[:, 1:]
        grown &= cand | seed
        if (grown == keep).all():
            break
        keep = grown
    return keep & ~seed


def _fence_cell(cname, sides, slope, mat, edge=None, rise=FENCE_RISE, shadow_lower=0):
    """柵 1 タイルの奥の絵と手前の絵（どちらも無ければ None）。edge は辺 1 本を作る関数（既定は柵。生け垣は _hedge_edge。#693）。
    shadow_lower は、影の材質の画素だけ、持ち分を菱形の手前の 2 辺の下へ広げる行数（街路樹。#868。0 なら今までの持ち分）"""
    edge = edge or _fence_edge
    out = []
    for part in ("nw", "se"):
        use = "".join(d for d in sides if d in part)
        if not use:
            out.append(None)
            continue
        clear_models()
        for d in use:
            edge(d, sides, mat, slope)
        path = render_cell(f"{cname}_{part}")
        im = load_rgba8(path).copy()
        cut_alpha(im, FENCE_ALPHA)
        m = _own(f"{cname}_{part}", slope, rise)
        shadow = _shadow_pixels(path) if shadow_lower and any(d in use for d in "se") else None
        if shadow is not None and shadow.any():
            # 影の画素だけ、持ち分の外（木を立てた手前の辺の下）でも残す。生け垣の帯・葉は今までの持ち分で切る（#868）
            m = m | _grow_from(m & shadow, shadow & spread_rows(m, down=shadow_lower) & _beyond_edges(m, use))
            save_own_mask(os.path.join(_s.WORK, f"{cname}_{part}_own.png"), m)
        if slope:
            # 坂: 持ち分を左右へ 1 列広げる（壁と同じ。坂の上がった側の端で柵の最後の 1 列が切れ、隣のタイルとの間にすき間が出る）
            save_own_mask(os.path.join(_s.WORK, f"{cname}_{part}_own.png"), widen_columns(m))
        if not im[..., 3].any():
            out.append(None)
            continue
        save_rgba(path, im)
        out.append(path)
    return out


def sidewalk_fence_sheet(sheet, variant, label="F", style="road"):
    """歩道の柵の way-object のシート。奥の絵（dat の backimage）は行 0〜3、手前の絵（frontimage）は行 FENCE_FRONT_ROW 下。
    セルの位置は歩道の way と同じ（カーブは行 2 の列 5〜8）。雪の絵は無い（way-object には雪のキーが無い）。
    アイコン（0,0）・カーソル（0,1。南北の直線の柵）は仮の絵（AMI のアイコンは描かず、icons.py が書く）"""
    set_anchor(ROAD_CY)
    mat = make_material(_M_FENCE, "fence")
    cells = {}
    for (r, c), (name, _exits, slope) in _jobs().items():
        back, front = _fence_cell(f"{sheet}_{name}", fence_sides(name, variant), slope, mat)
        if back:
            cells[(r, c)] = back
        if front:
            cells[(r + FENCE_FRONT_ROW, c)] = front
    clear_models()
    _build("ns", None, False, _M_PAVING, _SNOW, False)
    for d in fence_sides("ns", "single"):
        _fence_edge(d, "ew", mat, None)
    cells[(0, 0)] = _s.render_icon(sheet + "_icon", 0.5, shift=(-0.14, 0.2), label=label, style=style)
    cells[(0, 1)] = cells.get((0, 2)) or cells.get((FENCE_FRONT_ROW, 2))
    make_sheet(cells, 2 * FENCE_FRONT_ROW, 10, os.path.join(_s.SRC, sheet + ".png"))


# ---------------------------------------------------------------- 生け垣（way-object。#693）
# 歩道の車道側の縁に沿う生け垣の帯（柵と同じく版 back・front が辺を決める。柵・電柱と同じタイルには重ならない＝水路の way-object は 1 つだけ）。
# 葉の作りと写実性の段階（detail 3）は vegetation.py。ユーザーが見本で段階 3 を選んだ（2026-12-18）。影は地面に暗い色の帯（市松にしない。同じ日の指示）
HEDGE_IN = 1.2           # タイルの辺から帯の中心まで（縁石の上面の帯の内側）
HEDGE_W = 1.0            # 帯の幅
HEDGE_H = 1.0            # 生け垣の高さ
HEDGE_RISE = 14 * SCALE  # 持ち分を上へ広げる行数（生け垣の高さ 約 8px と葉のはみ出し）
HEDGE_SHADOW = (0.9, -0.7)  # 影のずれ（x, y）。画面の真下へ


def _hedge_edge(side, sides, _mat, slope):
    """辺 side に沿う生け垣の帯。辺の両端は、隣の辺にも生け垣があれば角で止め、無ければタイルの外へ延ばす（持ち分で切る）"""
    half = TILE / 2
    c = half - HEDGE_IN
    z0 = SIDEWALK_H + PAVING_TH
    along_x = side in "ns"
    across = c if side in "ne" else -c
    lo_side, hi_side = ("w", "e") if along_x else ("s", "n")
    corner = c + HEDGE_W / 2
    t0 = -corner if lo_side in sides else -half - FENCE_PAD
    t1 = corner if hi_side in sides else half + FENCE_PAD
    mid, length = (t0 + t1) / 2, t1 - t0
    cx, cy = (mid, across) if along_x else (across, mid)
    sx, sy = (length, HEDGE_W) if along_x else (HEDGE_W, length)
    obs = _veg.hedge_parts(cx, cy, z0, sx, sy, HEDGE_H, detail=3)
    # 影: 帯を HEDGE_SHADOW だけずらすと、帯に沿う向きのずれの分だけ、タイルの端に影の無い所ができる（隣のタイルの帯の影が落ちる所）。
    # ずらす前の帯の範囲まで届くように、帯に沿う向きに伸ばす
    dx, dy = HEDGE_SHADOW
    da, dp = (dx, dy) if along_x else (dy, dx)  # 帯に沿う向きのずれ・帯に直角のずれ
    lo, hi = min(t0, t0 + da), max(t1, t1 + da)
    smid, slen = (lo + hi) / 2, hi - lo
    scx, scy = (smid, across + dp) if along_x else (across + dp, smid)
    obs += _veg.shadow_strip(scx, scy, z0, *((slen, HEDGE_W) if along_x else (HEDGE_W, slen)))
    if slope:
        for ob in obs:
            apply_slope(ob, slope)
    return obs


def sidewalk_hedge_sheet(sheet, variant, label="H", style="road"):
    """歩道の生け垣の way-object のシート（#693）。並びは歩道の柵のシート（sidewalk_fence_sheet）と同じ（奥の絵は行 0〜3、手前の絵は FENCE_FRONT_ROW 下）。
    アイコン（0,0）・カーソル（0,1）は仮の絵（AMI のアイコンは描かず、icons.py が書く）"""
    set_anchor(ROAD_CY)
    cells = {}
    for (r, c), (name, _exits, slope) in _jobs().items():
        back, front = _fence_cell(f"{sheet}_{name}", fence_sides(name, variant), slope, None, edge=_hedge_edge, rise=HEDGE_RISE)
        if back:
            cells[(r, c)] = back
        if front:
            cells[(r + FENCE_FRONT_ROW, c)] = front
    clear_models()
    _build("ns", None, False, _M_PAVING, _SNOW, False)
    for d in fence_sides("ns", "single"):
        _hedge_edge(d, "ew", None, None)
    cells[(0, 0)] = _s.render_icon(sheet + "_icon", 0.5, shift=(-0.14, 0.2), label=label, style=style)
    cells[(0, 1)] = cells.get((0, 2)) or cells.get((FENCE_FRONT_ROW, 2))
    make_sheet(cells, 2 * FENCE_FRONT_ROW, 10, os.path.join(_s.SRC, sheet + ".png"))


# ---------------------------------------------------------------- 街路樹（way-object。#825）
# 歩道の車道側の縁に立つ街路樹（生け垣と同じ辺の決め方・同じ水路の way-object。1 タイルに 1 つだけなので柵・電柱・生け垣と同じタイルには重ならない）。
# 木は辺の中ほどに count 本（1 本なら辺の中央、2 本なら中心から ±TREE_PITCH / 2）。hedge なら、同じ辺に生け垣の帯（_hedge_edge）も敷いて木をその上に立てる
TREE_IN = 1.3            # タイルの辺から幹の根元まで（生け垣の帯 HEDGE_IN に近い）
TREE_SCALE = 1.0         # 木の大きさ（vegetation.tree_parts の scale。種ごとの寸法は vegetation.SPECIES）
TREE_PITCH = 5.0         # 1 タイルに 2 本のときの間隔
TREE_RISE = 80 * SCALE   # 持ち分を上へ広げる行数（樹高 最大 約 56px と余り）
TREE_SHADOW = (0.9, -0.7)  # 影のずれ（根元から。画面の真下へ）
TREE_SHADOW_R = {"ginkgo": (1.5, 1.0), "sweetgum": (2.2, 1.5), "dogwood": (1.7, 1.2)}  # 影の楕円の半径（x, y）
# 木を辺に沿ってずらす量（#868）。n・s の辺の木は東（+x）、e・w の辺の木は南（-y）へ。カーブの北東・南西の外側の角の両隣の木は、
# 角の対角の線に対して鏡の位置にあり、ずらさないと画面の同じ列に縦に重なって 1 本の高い木に見えた。ずらすと画面の横に 2 × TREE_SHIFT / TILE タイル
# （128 で 26px）離れる。直線・行き止まり・T 字・坂は同じ向きに同じ量ずれるので、木の間隔（1 タイル）は変わらない。
# 辺が 2 本のセル（内側の角の曲がり）はずらさない（2 本とも角へ寄って重なる）
TREE_SHIFT = 2.0
# 影の材質の画素だけ、持ち分を菱形の手前の 2 辺の下へ広げる行数（#868）。s・e の辺の木（front）の影は車道の側へはみ出し、持ち分の辺で直線に切れていた。
# way-object の手前の絵は、地上では隣のタイルの地面と way より後に描かれる（本体の display/simview.cc の display_region は地面と way を先に全部描く）ので、
# 車道に落ちた影が残る。今の影（render.py の SIDEWALK_TREE_SHADOW_K）でいちばん出るのはモミジバフウの e 辺で約 4 行
TREE_SHADOW_SPILL = 8 * SCALE


def _tree_edge(style, count, hedge, crown=None, shadow_k=1.0):
    """辺 side に立てる街路樹を作る関数（_fence_cell の edge）を返す。crown は樹冠を塊に分ける作り（vegetation.tree_parts の crown。無ければ 1 つの殻）、
    shadow_k は影の楕円の半径（TREE_SHADOW_R）と根元からのずれ（TREE_SHADOW）に掛ける倍率（樹冠を細くした分だけ影を縮める。1.0 で今までの影）"""
    def edge(side, sides, _mat, slope):
        half = TILE / 2
        z0 = SIDEWALK_H + PAVING_TH
        along_x = side in "ns"
        across = (half - TREE_IN) * (1 if side in "ne" else -1)
        obs = _hedge_edge(side, sides, None, slope) if hedge else []
        ts = [0.0] if count == 1 else [-TREE_PITCH / 2, TREE_PITCH / 2]
        if len(sides) == 1:  # n・s の辺は +x、e・w の辺は -y へずらす（TREE_SHIFT。#868）
            ts = [t + (TREE_SHIFT if along_x else -TREE_SHIFT) for t in ts]
        dx, dy = (v * shadow_k for v in TREE_SHADOW)
        rx, ry = (v * shadow_k for v in TREE_SHADOW_R[style])
        trees = []
        for t in ts:
            cx, cy = (t, across) if along_x else (across, t)
            trees += _veg.tree_parts(style, cx, cy, z0, scale=TREE_SCALE, detail=3, crown=crown)
            trees += _veg.shadow_parts(cx, cy, z0, rx, ry, dx * 1.3, dy * 1.3)
        if slope:
            for ob in trees:
                apply_slope(ob, slope)
        return obs + trees
    return edge


def _soften_tree_shadow(path, core, rim, band=None):
    """書いた街路樹のシート path を読み直し、木の影の不透明度を core に、地面との境の 1px（SCALE 倍）を rim にして書き戻す（#1421）。
    make_sheet が書く影（SHADOW_ALPHA の黒 1 段）は、雪の白い歩道の上で、縁の切れた灰色の板に見えた。木・幹に接する側は薄くしない。
    band は同じ並びの生け垣だけのシートの名前（先に描いておく。render_after.py）。その影の画素（生け垣の帯の影）は元の濃さのまま残し、隣の生け垣だけのマスとそろえる"""
    im = load_rgba8(path).copy()
    shadow = (im[..., 3] == SHADOW_ALPHA) & ~im[..., :3].any(-1)
    clear = (im[..., 3] == 0) | np.all(im[..., :3] == np.array(TRANSPARENT), -1)
    if band:
        strip = load_rgba8(os.path.join(_core.SRC, band + ".png"))  # 試し描き（SHEET_ONLY）でも src/ から読む
        shadow &= ~((strip[..., 3] == SHADOW_ALPHA) & ~strip[..., :3].any(-1))
    near = clear
    for _ in range(SCALE):
        p = np.pad(near, 1)
        near = near | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    im[shadow, 3] = core
    im[shadow & near, 3] = rim
    save_rgba(path, im)
    print(f"[sidewalk] {path}: 木の影 {int(shadow.sum())} 画素（境 {int((shadow & near).sum())}）を薄くした")


def sidewalk_tree_sheet(sheet, variant, style, count=1, hedge=False, label="木", style_icon="road", crown=None, shadow_k=1.0, shadow_tone=None,
                        band=None):
    """歩道の街路樹の way-object のシート（#825）。並びは生け垣のシート（sidewalk_hedge_sheet）と同じ。
    アイコン（0,0）・カーソル（0,1）は仮の絵（AMI のアイコンは描かず、icons.py が書く）。crown・shadow_k は _tree_edge へ渡す。crown=None・shadow_k=1.0 でも、辺に沿うずらし（TREE_SHIFT）と影の持ち分の広げ（shadow_lower）は常に掛かる（#868）。
    shadow_tone は影の不透明度 (中, 地面との境)、band は生け垣だけのシートの名前（_soften_tree_shadow。None なら make_sheet の影のまま）"""
    set_anchor(ROAD_CY)
    edge = _tree_edge(style, count, hedge, crown=crown, shadow_k=shadow_k)
    cells = {}
    for (r, c), (name, _exits, slope) in _jobs().items():
        back, front = _fence_cell(f"{sheet}_{name}", fence_sides(name, variant), slope, None, edge=edge, rise=TREE_RISE,
                                  shadow_lower=TREE_SHADOW_SPILL)
        if back:
            cells[(r, c)] = back
        if front:
            cells[(r + FENCE_FRONT_ROW, c)] = front
    clear_models()
    _build("ns", None, False, _M_PAVING, _SNOW, False)
    for d in fence_sides("ns", "single"):
        edge(d, "ew", None, None)
    cells[(0, 0)] = _s.render_icon(sheet + "_icon", 0.5, shift=(-0.14, 0.2), label=label, style=style_icon)
    cells[(0, 1)] = cells.get((0, 2)) or cells.get((FENCE_FRONT_ROW, 2))
    out = os.path.join(_s.SRC, sheet + ".png")
    make_sheet(cells, 2 * FENCE_FRONT_ROW, 10, out)
    if shadow_tone and not _core.LAYOUT:
        _soften_tree_shadow(out, *shadow_tone, band=band)


# ---------------------------------------------------------------- 電柱（way-object。#120）
# 歩道に立てる電柱と電線。毎タイルに柱を 1 本立て、つながる向きに電線を渡す（iss の電柱 ../refs/iss/src/util/road_misc/pole.dat と同じ考え方）。
# 柵との同居（ami_wall_sidewalk_<版>_pole）は柵の版と同じ辺に柵を立て、柱を柵の側へ寄せる。柱の位置は版ごとに決まった点
# （POLE_SHIFT）で、南北の辺を出る電線は x = 寄せ、東西の辺を出る電線は y = 寄せ の線を通るので、隣のタイルの電線と辺で合う。
# 柱・腕木・電線は手前の絵（frontimage）に描く（iss と同じ。電線は歩行者の上を通る）。柵の奥の辺は奥の絵のまま。
POLE_H = 5.5             # 柱の高さ（敷石の上面から。画面で約 43px。iss の電柱（../refs/iss/src/util/road_misc/pole.png）に合わせた。2026-11-22、ユーザーの指定）
POLE_W = 0.32            # 柱の太さ（画面で約 2.5px。コンクリートの柱）
POLE_TOP_W = 0.24        # 柱の上の太さ（上ほど細い柱を、上下 2 段の箱で表す）
POLE_ARM = (1.9, 0.16, 0.18)  # 腕木の長さ（電線に直角）・厚み・高さ
POLE_ARM_DOWN = 0.45     # 柱の上端から腕木の中心まで
POLE_WIRE_X = (-0.75, 0.0, 0.75)  # 腕木の上の電線の位置（腕木に沿って）
# 電線の幅・高さ。128 は画面で約 2px に描いてから 1px に削る（sidewalk_thin_wires。細いと縁の画素が捨てられて点線になる）。
# 大きい絵（256）は形を 0.55 倍にして約 2px にする（画素を削る後処理は柱の上と線の束に白い点が並ぶ。#895）。歩道と道路の電柱（roadpole.py）で共通（#1020）
# 画面で縦に走る線（道路の電柱の sw・ne の斜め）は太さが形の幅だけで決まり、細くすると 256 で約 1px になるので、幅は POLE_WIRE_UPRIGHT のまま
POLE_WIRE_UPRIGHT = 0.1
POLE_WIRE = tuple(v * (1.0 if SCALE == 1 else 0.55) for v in (POLE_WIRE_UPRIGHT, 0.14))
POLE_SAG = 0.64          # 電線のたるみ（柱と柱の間の中央で下がる高さ。画面で約 5px。iss の電柱の電線のたるみ約 3.5〜5px の上の側。#464、2026-12-10 のユーザーの指定）
POLE_SAG_SEGMENTS = 16   # たるむ電線を 1 タイルの長さあたりに分ける数
POLE_CABLE_Z = 3.2       # 通信線の高さ（1 本。柱の脇を通る）
POLE_CABLE_OFF = 0.3     # 通信線の柱からのずれ（腕木の向き）
# POLE_PAD: 隣のタイルへ続く電線を辺の外へ延ばす量（128 で片側が横に約 0.6px）。外は辺の高さのまま平らで、持ち分の菱形も上へ広いので
# 切れず、長いと勾配の違う隣の線と分かれて二股に出る（#643）。約 0.08 より下げると、辺に切れ目が出うる。
POLE_PAD = 0.1
POLE_RISE = 58 * SCALE           # 持ち分を上へ広げる行数（柱の高さ 約 43px と腕木・余り）
POLE_IN = 0.6            # 柵つきの版で、柵の中心から柱の中心まで（歩道の内側へ）
_M_SW_POLE = ("sidewalk_pole", (0.66, 0.66, 0.63), 0.7, 0.0)   # コンクリートの柱
_M_SW_POLE_ARM = ("sidewalk_pole_arm", (0.30, 0.30, 0.31), 0.5, 0.3)  # 鋼の腕木
_M_SW_POLE_WIRE = ("sidewalk_pole_wire", (0.022, 0.012, 0.010), 1.0, 0.0)  # 電線（暗い茶。画面で約 (44,38,37)。iss の電線の色に近い。#464）


def pole_shift(variant):
    """柱の位置（x, y）。back は北西へ、front は南東へ寄せる（柵の側。柵の無い版も同じ位置）。
    タイルの中心に立てる版は作らない（歩道の中央に電柱は立たない。#120、2026-11-22 のユーザーの指定）"""
    d = TILE / 2 - FENCE_IN - POLE_IN
    return {"back": (-d, d), "front": (d, -d)}[variant]


def _pole_wire(axis, a0, a1, across, z, pole_at, mat):
    """電線 1 本の、柱（pole_at）からタイルの端の先までの区間。axis は電線の向き（"x"・"y"）、a0・a1 はその向きの両端。
    たるみは柱から柱まで（長さ TILE）を 1 周期にするので、隣のタイルの電線と辺で同じ高さ・同じ傾きになる"""
    wide, high = POLE_WIRE
    lo, hi = min(a0, a1), max(a0, a1)
    place = (lambda a, c, h: (a, c, h)) if axis == "x" else (lambda a, c, h: (c, a, h))
    n = max(1, math.ceil((hi - lo) / TILE * POLE_SAG_SEGMENTS))
    verts, faces = [], []
    for i in range(n + 1):
        a = lo + (hi - lo) * i / n
        t = ((a - pole_at) / TILE) % 1.0
        zc = z - POLE_SAG * 4 * t * (1 - t)
        for c, h in ((-wide / 2, -high / 2), (wide / 2, -high / 2), (wide / 2, high / 2), (-wide / 2, high / 2)):
            verts.append(Vector(place(a, across + c, zc + h)))
    for i in range(n):
        b = i * 4
        faces += [(b + k, b + (k + 1) % 4, b + 4 + (k + 1) % 4, b + 4 + k) for k in range(4)]
    faces += [(0, 3, 2, 1), (n * 4, n * 4 + 1, n * 4 + 2, n * 4 + 3)]
    if axis == "y":  # place が軸を入れ替えると裏返るので、面の向きを直す
        faces = [f[::-1] for f in faces]
    return mesh_object("pole_wire", verts, faces, mat)


def _pole_parts(exits, slope, variant):
    """柱・腕木・電線。exits はつながる辺（無ければ柱だけ）"""
    half = TILE / 2
    ox, oy = pole_shift(variant)
    z0 = SIDEWALK_H + PAVING_TH
    pole, arm, wire = (make_material(m, p) for m, p in ((_M_SW_POLE, "pole"), (_M_SW_POLE_ARM, "pole_arm"), (_M_SW_POLE_WIRE, "pole_wire")))
    obs = []
    low = POLE_H * 0.55
    obs.append(mesh_object("pole_low", *box(ox, oy, z0 + low / 2, POLE_W, POLE_W, low), pole))
    obs.append(mesh_object("pole_high", *box(ox, oy, z0 + low + (POLE_H - low) / 2, POLE_TOP_W, POLE_TOP_W, POLE_H - low), pole))
    za = z0 + POLE_H - POLE_ARM_DOWN
    ns = any(d in exits for d in "ns")
    ew = any(d in exits for d in "ew")
    # 腕木は電線に直角。南北の電線なら東西向き、東西の電線なら南北向き。両方（曲がり・T字・十字）なら 2 本の十字。つながりが無ければ東西
    arms = ([("x", "ns")] if ns or not ew else []) + ([("y", "ew")] if ew else [])
    L, T, AH = POLE_ARM
    for axis, _ in arms:
        sx, sy = (L, T) if axis == "x" else (T, L)
        obs.append(mesh_object("pole_arm", *box(ox, oy, za, sx, sy, AH), arm))
    zw = za + AH / 2 + POLE_WIRE[1] / 2
    for d in exits:
        sign = 1 if d in "ne" else -1
        if d in "ns":
            y0, y1 = oy, sign * (half + POLE_PAD)
            lines = [(ox + w, zw) for w in POLE_WIRE_X] + [(ox + POLE_CABLE_OFF, z0 + POLE_CABLE_Z)]
            for x, z in lines:
                obs.append(_pole_wire("y", y0, y1, x, z, oy, wire))
        else:
            x0, x1 = ox, sign * (half + POLE_PAD)
            lines = [(oy + w, zw) for w in POLE_WIRE_X] + [(oy + POLE_CABLE_OFF, z0 + POLE_CABLE_Z)]
            for y, z in lines:
                obs.append(_pole_wire("x", x0, x1, y, z, ox, wire))
    if slope:
        for ob in obs:
            apply_slope(ob, slope)
    return obs


def _pole_cell(cname, name, exits, slope, variant, fence):
    """電柱 1 タイルの奥の絵と手前の絵。奥は柵の奥の辺（柵つきの版だけ）、手前は柵の手前の辺と柱・電線"""
    sides = fence_sides(name, variant) if fence else ""
    fmat = make_material(_M_FENCE, "fence")
    out = []
    for part in ("nw", "se"):
        use = "".join(d for d in sides if d in part)
        if part == "nw" and not use:
            out.append(None)
            continue
        clear_models()
        for d in use:
            _fence_edge(d, sides, fmat, slope)
        if part == "se":
            _pole_parts(exits, slope, variant)
        path = render_cell(f"{cname}_{part}")
        im = load_rgba8(path).copy()
        cut_alpha(im, FENCE_ALPHA)
        m = _own(f"{cname}_{part}", slope, POLE_RISE if part == "se" else FENCE_RISE)
        if slope:  # 坂: 持ち分を左右へ 1 列広げる（柵と同じ）
            save_own_mask(os.path.join(_s.WORK, f"{cname}_{part}_own.png"), widen_columns(m))
        if not im[..., 3].any():
            out.append(None)
            continue
        save_rgba(path, im)
        out.append(path)
    return out


def sidewalk_thin_wires(path):
    """書いたシート path を読み直し、電線の画素（暗い茶: 最大の値 < 60 で R − B ≥ 3）を線の太さ 1 画素にして書き戻す（#874 の精細化のラウンド 1 で採った）。
    ゆるい線（縦の組が横の組より短い）は列ごと、急な線（坂の電線）は行ごとに、続く画素の組の中ほどの 1 画素を残す（列ごとだけだと急な線が点線になる）。
    列ごと・行ごとの切り替わりで線が切れた所は、間の画素を戻してつなぐ。柱・腕木の上を横切る画素（左右が電線でない不透明の画素）は消さない（柱に穴があく）。
    画素の数で決めるので、SCALE が 2 の絵でも 1 画素になる（画面での太さは 128 の半分。docs/records/2026-12-19_ami-sidewalk-round1-production.md）。
    色で電線を見分ける後処理なので、同じ色の範囲の部品を電柱のシートに足すときは巻き込まないかを確かめる"""
    im = load_rgba8(path)
    rgb = im[..., :3].astype(np.int32)
    wire = (rgb.max(-1) < 60) & ((rgb[..., 0] - rgb[..., 2]) >= 3)
    opaque = ~np.all(rgb == np.array(TRANSPARENT), -1)

    def mids(m):
        """列ごとに、続く画素の組（run）の中ほどの 1 画素（mid）と、各画素の組の長さ（length）"""
        mid = np.zeros_like(m)
        length = np.zeros(m.shape, np.int32)
        for x in range(m.shape[1]):
            col = m[:, x]
            if not col.any():
                continue
            ys = np.nonzero(col)[0]
            breaks = np.nonzero(np.diff(ys) > 1)[0]
            for s, e in zip(np.concatenate([[0], breaks + 1]), np.concatenate([breaks, [len(ys) - 1]])):
                mid[ys[(s + e) // 2], x] = True
                length[ys[s]:ys[e] + 1, x] = e - s + 1
        return mid, length
    col_mid, vlen = mids(wire)
    row_mid, hlen = (a.T for a in mids(wire.T))
    keep = np.where(vlen <= hlen, col_mid, row_mid)
    # 切れた所をつなぐ: 消す画素のうち、残す画素が 2 つ隣にあり、その 2 つが互いに隣り合わない（間が切れている）物は残す
    nb = [(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy, dx) != (0, 0)]
    pad = np.pad(keep, 1)
    hh, ww = keep.shape
    sh = {o: pad[1 + o[0]:1 + o[0] + hh, 1 + o[1]:1 + o[1] + ww] for o in nb}
    bridge = np.zeros_like(keep)
    for i, a in enumerate(nb):
        for b in nb[i + 1:]:
            if max(abs(a[0] - b[0]), abs(a[1] - b[1])) >= 2:
                # a と b の両方に隣り合う残す画素 c があれば、もうつながっている
                via = [c for c in nb if c not in (a, b) and max(abs(c[0] - a[0]), abs(c[1] - a[1])) <= 1
                       and max(abs(c[0] - b[0]), abs(c[1] - b[1])) <= 1]
                linked = np.zeros_like(keep)
                for c in via:
                    linked |= sh[c]
                bridge |= sh[a] & sh[b] & ~linked
    keep |= wire & bridge
    drop = wire & ~keep
    left = np.zeros_like(drop)
    right = np.zeros_like(drop)
    left[:, 1:] = opaque[:, :-1] & ~wire[:, :-1]
    right[:, :-1] = opaque[:, 1:] & ~wire[:, 1:]
    drop &= ~(left & right)
    rgb8 = im[..., :3].copy()
    rgb8[drop] = TRANSPARENT
    save_rgb(path, rgb8)
    print(f"[sidewalk] {path}: 電線 {int(wire.sum())} 画素のうち {int(drop.sum())} を消した（1 画素の太さ）")


def sidewalk_pole_sheet(sheet, variant, fence=True, label="P", style="road", thin_wire=False):
    """電柱の way-object のシート（#120）。variant（back・front）は柱を寄せる側。fence が真ならその版の柵つき
    （ami_wall_sidewalk_<版>_pole）、偽なら電柱だけ（ami_sidewalk_pole_<版>）。並びは柵のシート（sidewalk_fence_sheet）と同じ。
    アイコン（0,0）・カーソル（0,1）は仮の絵（AMI のアイコンは描かず、icons.py が書く）。
    thin_wire なら、書いたシートの電線を 1 画素の太さにする（sidewalk_thin_wires。既定は今までの絵。道路の電柱 roadpole.py はこのシートを通らない）"""
    set_anchor(ROAD_CY)
    cells = {}
    for (r, c), (name, exits, slope) in _jobs().items():
        back, front = _pole_cell(f"{sheet}_{name}", name, exits, slope, variant, fence)
        if back:
            cells[(r, c)] = back
        if front:
            cells[(r + FENCE_FRONT_ROW, c)] = front
    clear_models()
    _build("ns", None, False, _M_PAVING, _SNOW, False)
    _pole_parts("ns", None, variant)
    cells[(0, 0)] = _s.render_icon(sheet + "_icon", 0.5, shift=(-0.14, 0.2), label=label, style=style)
    cells[(0, 1)] = cells.get((FENCE_FRONT_ROW, 2))
    out = os.path.join(_s.SRC, sheet + ".png")
    make_sheet(cells, 2 * FENCE_FRONT_ROW, 10, out)
    if thin_wire:
        sidewalk_thin_wires(out)
