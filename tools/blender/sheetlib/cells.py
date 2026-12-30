"""セルの描画（持ち分マスク・手前の絵の分離）・特殊色・シート化（共通の描画の道具 sheetlib の一部。tools/README.md）。"""
from dataclasses import dataclass
from typing import Callable
import math
import os
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Vector

import render_done  # tools/blender/（sheetlib の入口が sys.path に入れる）

from .core import (  # noqa: F401
    ALPHA_THRESHOLD,
    CELL,
    H,
    PX_PER_UNIT,
    SCALE,
    SHADOW_MASK,
    SPECIAL,
    SPECIAL_COLORS,
    TILE,
    THIN_ALPHA,
    TRANSPARENT,
    WORK,
    NEAR_AXIS,
    near_camera,
    path_centre,
)


# ---------------------------------------------------------------- 描画と合成

SPECIAL_NAMES = list(SPECIAL)
MASK_NAMES = SPECIAL_NAMES + [SHADOW_MASK]  # マスクの番号。最後は影（特殊色ではない。apply_special が shadow に集める）
# 影（地面に落ちる影の画素。vegetation.py の影の材質）の見せ方。環境変数 SHEET_SHADOW で試せる（#693）
#   solid: 暗い 1 色のまま  checker: 1 画素おきに透明（シートの座標で (x+y) が奇数。タイルの幅・高さは偶数なので隣のタイルとそろう）
#   alpha: 黒の半透明（A = SHADOW_ALPHA。pak では RGB343 と 31 段の透明度になり、下の白線や地面が透ける。黒は減色で色味が変わらない）
SHADOW_STYLE = os.environ.get("SHEET_SHADOW", "alpha")
SHADOW_ALPHA = int(os.environ.get("SHEET_SHADOW_ALPHA", "120"))


def _code(k):
    """マスク描画で k 番目の特殊色を表す赤の値（0-255）。"""
    return (k + 1) * 12


def _srgb_to_linear(v):
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def _mask_materials():
    """特殊色の材質ごとの発光マスク材質と、それ以外を隠す holdout 材質。"""
    out = {}
    for k, name in enumerate(MASK_NAMES):
        mname = "mask_" + name
        m = bpy.data.materials.get(mname)
        if m is None:
            m = bpy.data.materials.new(mname)
            m.use_nodes = True
            nt = m.node_tree
            nt.nodes.clear()
            em = nt.nodes.new("ShaderNodeEmission")
            em.inputs["Color"].default_value = (_srgb_to_linear(_code(k) / 255), 0, 0, 1)
            em.inputs["Strength"].default_value = 1.0
            o = nt.nodes.new("ShaderNodeOutputMaterial")
            nt.links.new(em.outputs[0], o.inputs["Surface"])
        out[name] = m
    hold = bpy.data.materials.get("mask_holdout")
    if hold is None:
        hold = bpy.data.materials.new("mask_holdout")
        hold.use_nodes = True
        nt = hold.node_tree
        nt.nodes.clear()
        ho = nt.nodes.new("ShaderNodeHoldout")
        o = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(ho.outputs[0], o.inputs["Surface"])
    out[None] = hold
    return out


# 持ち分マスク: タイルの地面が画面で占める画素（平らなら菱形、坂なら傾いた四角形）。
# OTRP はタイルごとに「地面 → その上の道」の順に描くので、奥のタイルが手前のタイルの地面の範囲へ描いた画素は、
# 手前の地面で上書きされる。だから、地面の範囲の画素は必ずそのタイル自身が描き、範囲の外は描かない。
# （以前は「見えている面のワールド座標がタイルの中か」で決めていた。少し高さのある道床の側面などは
# 画面では隣の菱形に入るので、隣の地面に上書きされて草の点が出たり、重ねる幅の調整が必要になったりした）


def exits_of(name):
    """セルの名前（ns, up12, diag_sw, curve_ne, nse など）から、つながる辺（n/s/e/w の文字列）を返す。"""
    if name.startswith("close"):
        return "nsew"
    if name.startswith("up"):
        code = int(name.split("_")[-1]) if "_" in name else int(name[2:])
        return "ns" if code in (12, 3) else "ew"
    if name == "single":
        return ""
    return _junction(name.split("_")[-1])


def _junction(name):
    """分岐の絵の名前（nse1・nsew2 など）を、元の T字・十字の名前に戻す。それ以外はそのまま。"""
    return name[:-1] if name[-1:] in ("1", "2") and name[:-1] in ("nse", "new", "nsw", "sew", "nsew") else name


# T字の手前/奥の向き: まっすぐ通る道に対して決める。南北の道は東が手前、東西の道は南が手前
_JUNCTION_AXIS = {"nse": Vector((1, 0, 0)), "nsw": Vector((1, 0, 0)), "new": Vector((0, -1, 0)), "sew": Vector((0, -1, 0))}


def near_frame(name, paths, origin=None):
    """手前/奥を測る向きと点 (axis, origin)。残す壁を選ぶとき（select_walls）と奥・手前の絵に分けるとき（render_layers）で同じものを使う。
    向きは T字ならまっすぐ通る道に対して、それ以外はカメラの向き（NEAR_AXIS）。
    点は、渡されなければ、経路が複数ならタイルの中心、1 本ならその経路の中心線の中心"""
    if origin is None:
        origin = Vector((0, 0, 0)) if len(paths) > 1 else path_centre(paths)
    # 名前の最後の _ の後ろで引く（分岐の追加画像の y_nse・threee_nsew。diag_sw・up2_12 などは T字に当たらない）
    return _JUNCTION_AXIS.get(_junction(name.split("_")[-1]), NEAR_AXIS), origin


# ゲームが地面の菱形を塗る位置（セルの中で、タイル中心が何px目か）。dat のオフセット -64,-32 と対応し、
# 線路の描画位置（TRACK_PROFILES の dy）には関係しない。ゲーム画面との比較（blender/ingame_diff.py）で合わせた
# 値の _1 は pak128 の画素。pak128 の持ち分マスクは _ground_mask_1x、ほかの大きさは _ground_mask_direct で作る。
_GROUND_CY_1 = 127
GROUND_CY = _GROUND_CY_1 * SCALE

# pak128 より大きいときの持ち分マスクの縦の位相（_ground_mask_direct）。菱形の角を cy + GROUND_PHASE の行の上の縁に置く。
# 256（SCALE 2）では -1 で、マスクは pak256 の地面（256 四方のマス）をセルの (128, 61) に置いた形と、平らと坂の 65 形すべてで画素で一致する
# （tools/blender/check_ground_mask.py）。pak128 のマスクに近い地面の置き方（地面のマスを 30 行下と 31 行下の間。dat の位置合わせどおりの 32 行下より約 1.5 行上）を SCALE 倍にした位置。
# ゲーム（pak256 の地面）で -1・0・1 を比べて決めた（#321）: 1 は平らな道路のタイルの継ぎ目に草の線、0 は坂の継ぎ目に 1 画素の草が出た。-1 は出ない。
# 確かめたのは SCALE 2 だけ。3 以上（奇数では半行が整数の画素にならない）は未確認
GROUND_PHASE = -(SCALE // 2)


# 道路を描く位置。SIS・pak128 標準の道路は、菱形を地面より 1px 下にずらした絵で、自分の菱形の上の1行は描かず、
# 奥のタイルの絵が下へ1行はみ出して埋める（平らな地面は先にまとめて描かれ、はみ出しは消えない）。
# 同じ決まりにしないと、標準の道路とのつなぎ目に草の線（手前が標準）や 1px の段（奥が標準）が出る。
# 持ち分も絵と同じだけ下げるので、形が曲がる所と持ち分の境がそろい、自分どうしのつなぎ目は地面の位置で描いたときと同じになる。
# 持ち分の上の行を全部空けるのは pak128 だけ。大きいほう（_ground_mask_direct）は、平らなタイルのつながらない奥の辺の上を地面の位置まで塗り（#333）、
# つながる奥の辺の上は pak128 と同じく空けて奥のタイルの絵に任せる（#354。路面軌道は exits を空で渡して塗る。#365）
_ROAD_CY_1 = 128
ROAD_CY = _ROAD_CY_1 * SCALE


def spread_rows(m, up=0, down=0):
    """真偽のマスクを上へ up 行・下へ down 行広げた写し。どちらも元の m をずらして足す（上へ広げた分は下へ広げない）"""
    out = m.copy()
    for k in range(1, up + 1):
        out[:-k] |= m[k:]
    for k in range(1, down + 1):
        out[k:] |= m[:-k]
    return out


def widen_columns(m):
    """真偽のマスクを左右へ 1 列広げた写し"""
    wide = m.copy()
    wide[:, 1:] |= m[:, :-1]
    wide[:, :-1] |= m[:, 1:]
    return wide


def save_own_mask(path, m):
    """真偽のマスク m を、持ち分の PNG（name_own.png。make_sheet が読む）の形で path に書く"""
    own = m.astype(np.uint8) * 255
    save_rgba(path, np.dstack([own, own, own, np.full_like(own, 255)]))


def cut_alpha(im, threshold, mask=None):
    """縁の半透明を無くす（im を書き換える）: 不透明度が threshold 以上の画素（mask を渡すと、さらにその中だけ）を不透明に、
    ほかを透明にする。しきい値は部品ごとに違うので、呼び元が渡す"""
    keep = im[..., 3] >= threshold
    if mask is not None:
        keep &= mask
    im[..., 3] = np.where(keep, 255, 0)


def _ground_mask(slope, side=None, cy=GROUND_CY, spill=0, solid=False, lower=0, exits=None):
    """持ち分マスク（地面の範囲。下の _ground_mask_1x の説明）。cy・spill・lower は SCALE 倍の画素で受け取る。
    pak128 は _ground_mask_1x（画素の中心が四角形の中か）。pak128 より大きいときは _ground_mask_direct（列ごとの判定。pak256 の地面と同じ決まり）。
    以前（#266）は pak128 の大きさで作って最近傍で拡大していた。地面が pak128 を 2 倍にした pak256poc（縁の段が 4×2）のときはそれで合ったが、
    pak256 の地面（段が 2×1）では道路の縁が 4×2 の階段になった（#321）。
    exits はタイルのつながる辺（exits_of。大きいほうの平らなタイルで、つながる奥の辺の上の帯を空ける。_ground_mask_direct）"""
    if SCALE == 1:
        return _ground_mask_1x(slope, side, cy, spill, solid, lower)
    return _ground_mask_direct(slope, side, cy, spill, solid, lower, exits)


def _ground_mask_direct(slope, side=None, cy=GROUND_CY, spill=0, solid=False, lower=0, exits=None):
    """pak128 より大きいときの持ち分マスク。広げ方は _ground_mask_1x と同じ意味で、pak128 の半行は SCALE // 2 画素にあたる。
    地面の形は列ごとの判定（_column_mask）なので、行をずらすと形はそのまま動く。広げるのは、ずらした形の和で作る"""
    half_row = SCALE // 2
    m = _column_mask(slope, side, cy)
    if solid and slope:
        # 刻みは 1x の 32 の SCALE 倍。32 のままだと 2 段の坂（1x で 32 行）が 256 では 2 行刻みになり、薄い列に穴ができる（#333）
        steps = 32 * SCALE
        for k in range(steps):
            m |= _column_mask(lambda x, y, k=k: slope(x, y) * k / steps, side, cy)
    if spill:
        # 手前の 2 辺を spill 行と半行広げる（_ground_mask_1x の cy + spill と cy + spill + 0.5）。
        # 2 つのずらしだけでなく、間のずらしも全部足す。列ごとの判定では、左右の角の近くの列は縦の幅が 2 画素より薄く、
        # 離れたずらしの和だと間にすき間ができるため。そのぶん 1x の和を拡大した形より、角の近くで 1〜2 画素広い
        for k in range(1, spill + half_row + 1):
            m |= _column_mask(slope, side, cy + k)
    if cy != GROUND_CY:
        # 手前の縁を半行広げる（_ground_mask_1x の cy + 0.5）
        for k in range(1, half_row + 1):
            m |= _column_mask(slope, side, cy + k)
        # 地面の位置から cy までの間のずらしも全部足す（1 行刻み）。間を抜くと、坂の辺が緩い角（台の上の十字の奥の角など）は
        # 列の縦の幅が 2 画素より薄く、抜けた 1 行が持ち分の穴になって地面の草が見えた（#333）。
        # _ground_mask_1x は坂だけ地面の位置を足し、平らは奥の 2 辺を 1 行空けて奥のタイルのはみ出しに任せる（pak128 標準の道路とそろえる。ROAD_CY の注）。
        # 大きいほうは平らも足す: 坂と平らの境で奥の縁が SCALE 行跳び、256 で出っ張りに見えた（#333）。
        # pak256 には pak128 標準の道路が無いので空ける理由が無く、平らな道路・路面軌道・運河・踏板の奥の縁が地面の菱形の縁とそろう
        # （exits を渡す道路は、つながらない奥の辺だけ。下の #354。路面軌道は exits を空で渡し、つながる辺も塗る。#365）
        band = np.zeros_like(m)
        for k in range(min(GROUND_CY, cy), max(GROUND_CY, cy)):
            band |= _column_mask(slope, side, k)
        if not slope and exits:
            # ただし平らなタイルの、つながる奥の辺（北・西）の上の帯は空ける（#354）。帯は地面の菱形の中でも自分のタイルの外の絵
            # （絵全体を cy まで下げたので、奥の隣のタイルの手前の端の絵にあたる所）で、つながる辺の先は同じ way のタイルが
            # 自分の本当の絵で埋める。手前のタイルは後から描かれるので、塗ると奥の絵を自分の絵の延長で覆い、
            # 白線が向きを変える所（坂・橋の端・斜め・高架）で線の端が欠け、延長した線が飛び出した。
            # つながらない辺（先は草など）は塗る（坂と平らの境の跳びを防ぐ、上の #333 の直し）。
            # 菱形の上の角は北西の角で、左の半分の列が西の辺、右の半分の列が北の辺の上
            left = np.arange(CELL) < CELL // 2
            if "w" in exits:
                band[:, left] = False
            if "n" in exits:
                band[:, ~left] = False
        m |= band
    return spread_rows(m, down=lower)


def _column_mask(slope, side, cy):
    """pak128 より大きいときの菱形（坂は四隅を結んだ形）。列 x ごとに、上の辺（左→上→右の角）と下の辺（左→下→右の角）を
    列の中心（x + 0.5）で引き、その間の行 y（上 <= y < 下）を 255 にする。pak256 の地面（objects/ground の draw_ground.py の column_span）と同じ決まりで、
    凸でない坂（3 つの角が上がった形など）も地面と同じ形になる。角の縦の位置は cy + GROUND_PHASE。
    side は、中心を通る横の線（cy + GROUND_PHASE の行の上の縁）・縦の線（セルの中央の列の左の縁）のその側だけにする（上と下、左と右は重ならず、合わせると全体）"""
    half = TILE / 2
    up = PX_PER_UNIT * math.sin(math.radians(60))  # 高さ 1 → 画面で上へ何px
    c = cy + GROUND_PHASE
    corner = {}
    for key, (x, y) in {"left": (-half, -half), "bottom": (half, -half), "right": (half, half), "top": (-half, half)}.items():
        z = slope(x, y) if slope else 0.0
        corner[key] = c + (x - y) * 32 * SCALE / TILE - z * up
    w = 64 * SCALE  # 菱形の幅の半分
    x0 = CELL / 2 - w
    xc = np.arange(CELL) + 0.5
    t = np.where(xc < CELL / 2, corner["left"] + (corner["top"] - corner["left"]) * (xc - x0) / w,
                 corner["top"] + (corner["right"] - corner["top"]) * (xc - CELL / 2) / w)
    b = np.where(xc < CELL / 2, corner["left"] + (corner["bottom"] - corner["left"]) * (xc - x0) / w,
                 corner["bottom"] + (corner["right"] - corner["bottom"]) * (xc - CELL / 2) / w)
    inside_x = (xc > x0) & (xc < CELL / 2 + w)
    yy = np.arange(CELL)[:, None]
    m = (t[None, :] <= yy) & (yy < b[None, :]) & inside_x[None, :]
    if side is not None:
        xx = np.arange(CELL)[None, :]
        m &= {"top": yy < c, "bottom": yy >= c, "left": xx < CELL // 2, "right": xx >= CELL // 2}[side]
    return m


def _ground_mask_1x(slope, side=None, cy=_GROUND_CY_1, spill=0, solid=False, lower=0):
    """タイルの地面（四隅の高さは slope、無ければ平ら）が画面で占める画素。画素の中心が四角形の中なら 255。
    side（top/bottom/left/right）を渡すと、菱形のうち中心を通る横・縦の線のその側だけにする（斜めのタイル）。
    線は隣の菱形の頂点と同じ位置なので、隣の直線・斜めのタイルの縁と同じ行・列で切れる。
    cy は菱形の中心の行（絵を地面より下に描くときは、持ち分も下げる）。坂は本体が地面を物と一緒に後から描き、
    奥のタイルのはみ出しを消すので、地面の位置（GROUND_CY）の菱形も足す。
    spill は、菱形のまま手前の2辺だけを何行広げるか（その下へ半行も足す）。pak128 標準の線路（Rail_100）は
    自分の菱形の上の1行を描かず、奥のタイルのはみ出しで埋めるので、奥に来たときにそこを埋める"""
    m = _ground_mask_at(slope, side, cy)
    if solid and slope:
        # 平らな地面の上に立つ坂（橋の端）: 坂の面から地面までの間も持ち分にする（躯体の側面が見える）
        for k in range(32):
            m |= _ground_mask_at(lambda x, y, k=k: slope(x, y) * k / 32, side, cy)
    if solid and slope:
        # 坂の台の下の縁は、描く位置（cy）によらず道路の位置の菱形（半行を含む）まで持つ。舗装（道路の位置の way）は自分の上の 1 行を
        # 描かず奥のタイルに任せるので、ここが欠けると台の裾に地面の草がのぞく（道路の橋は点線、線路の橋は線。AMI #1885）
        m |= _ground_mask_at(None, side, _ROAD_CY_1) | _ground_mask_at(None, side, _ROAD_CY_1 + 0.5)
    if spill:
        m |= _ground_mask_at(slope, side, cy + spill) | _ground_mask_at(slope, side, cy + spill + 0.5)
    if cy != _GROUND_CY_1:
        # 手前の縁を半行広げる（標準の道路は上の縁を半行ずれた並びで空けるので、1画素おきに草が見えた）
        m |= _ground_mask_at(slope, side, cy + 0.5)
        if slope:
            m |= _ground_mask_at(slope, side, _GROUND_CY_1)
    # 下へ広げる（高架: 床の下の橋脚が、床より lower 行下の地面まで見える）
    return spread_rows(m, down=lower)


def _ground_mask_at(slope, side, cy):
    """pak128 の大きさの菱形（_ground_mask_1x が使う）"""
    half = TILE / 2
    cell = CELL // SCALE
    up = PX_PER_UNIT / SCALE * math.sin(math.radians(60))  # 高さ 1 → 画面で上へ何px（H で 16px）
    pts = []
    for x, y in ((-half, -half), (half, -half), (half, half), (-half, half)):
        z = slope(x, y) if slope else 0.0
        pts.append((cell / 2 + (x + y) * 64 / TILE, cy + (x - y) * 32 / TILE - z * up))
    yy, xx = np.mgrid[0:cell, 0:cell] + 0.5
    inside = np.ones((cell, cell), bool)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        # 並びは 左→下→右→上 の角。内側は辺に対して外積が負の側
        inside &= (x1 - x0) * (yy - y0) - (y1 - y0) * (xx - x0) < 0
    if side is not None:
        inside &= {"top": yy < cy, "bottom": yy > cy,
                   "left": xx < cell / 2, "right": xx > cell / 2}[side]
    return inside


def _render_ground(slope, path, side=None, cy=GROUND_CY, spill=0, solid=False, lower=0, exits=None):
    """持ち分マスク（地面の範囲）を PNG に書く。"""
    save_own_mask(path, _ground_mask(slope, side, cy, spill, solid, lower, exits))


def render_cell(name, exits=None, slope=None, side=None, cy=GROUND_CY, spill=0, solid=False, lower=0):
    """通常の描画に加えて、
    - exits を渡したタイル（線路・道路）は name_own.png（持ち分マスク = 地面の範囲）を描く。
      画素の中心が地面の菱形の中なら残す。slope は坂の高さ slope(x, y)
    - 特殊色の材質があれば name_mask.png も描く（どの画素にどの特殊色を入れるか）"""
    path = os.path.join(WORK, name + ".png")
    mask_path = os.path.join(WORK, name + "_mask.png")
    own_path = os.path.join(WORK, name + "_own.png")
    scene = bpy.context.scene
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    for p in (mask_path, own_path):
        if os.path.exists(p):
            os.remove(p)
    if exits is not None:
        _render_ground(slope, own_path, side, cy, spill, solid, lower, exits)
    meshes = [ob for ob in scene.objects if ob.type == "MESH"]
    if not any(s.material and s.material.get("special") for ob in meshes for s in ob.material_slots):
        return path
    masks = _mask_materials()
    saved = []
    for ob in meshes:
        for s in ob.material_slots:
            saved.append((s, s.material))
            s.material = masks[s.material.get("special") if s.material else None]
    scene.render.filepath = mask_path
    bpy.ops.render.render(write_still=True)
    for s, m in saved:
        s.material = m
    return path


DIAG_WALL_K = 0.99  # 横幅の倍率（assemble の印 "k"）がこれより小さい側壁を、斜めのタイルの側壁とみる


def _screen_vertical(ob):
    """部品が画面で縦向きの斜め（北東⇔南西に延びる。Blender の xy で x が増えると y が減る向き）か。頂点の xy の共分散の符号で見る。
    カメラは Z 45° に回してあり、この向きはカメラの水平の向きと平行（長い面が真横から見える）"""
    vs = [v.co for v in ob.data.vertices]
    if len(vs) < 2:
        return False
    mx, my = sum(v.x for v in vs) / len(vs), sum(v.y for v in vs) / len(vs)
    return sum((v.x - mx) * (v.y - my) for v in vs) / len(vs) < -1e-3


def _cull_diag_wall_ends(tall):
    """画面で縦向きの斜めのタイルの側壁（wallL・wallR。横幅の倍率が 1 より小さい）だけ、裏面を描かない材質の写しに差し替える。
    返すのは元に戻すための [(材質の枠, 元の材質)] と、作った写しの一覧。
    材質は名前で共有され（端の壁などと同じ）、裏面を描かない設定は材質にしか持てないので、写しを作って当てる。
    ほかの部品は変えない。切り口から見える壁の中（暗い）が、取った切り口の面の代わりになっている所がある（2026-11-21）:
    - 行き止まりの端の壁: 基準面の分だけタイルの外へ動いて外の面ごと切り口として取られる。裏面を消すと外の面が消えた
    - 画面で横向きの斜めの側壁: 切り口が長い面の端より画面で右へ約 2px 出る。裏面を消すと、隣の行き止まりの壁との間に草が出た
      （近い斜めの複線の区画 W2b）
    画面で縦向きの斜めの側壁は長い面が真横を向くので、切り口から見えるのは縦 1 列の暗い線だけで、面の代わりにはなっていない"""
    saved, copies = [], {}
    for ob in tall:
        diag_wall = ob.get("pname") in ("wallL", "wallR") and ob.get("k", 1.0) < DIAG_WALL_K and _screen_vertical(ob)
        if not (diag_wall or ob.get("cull_back")):  # cull_back: カーブのセルに足した壁の延長（sheetlib の _curve_end_stubs）
            continue
        for slot in ob.material_slots:
            if slot.material is None:
                continue
            if slot.material not in copies:
                c = slot.material.copy()
                c.use_backface_culling = True
                copies[slot.material] = c
            saved.append((slot, slot.material))
            slot.material = copies[slot.material]
    return saved, list(copies.values())


def _read_mask(path):
    """render_cell が書いた絵（path）の特殊色のマスク。無ければ全部 0（特殊色の材質が無いシーン）"""
    p = path[:-4] + "_mask.png"
    return load_rgba8(p).copy() if os.path.exists(p) else np.zeros((CELL, CELL, 4), np.uint8)


def _save_mask(path, mask, img):
    """重ねた絵（path）の特殊色のマスクを書く。make_sheet は絵のパスからマスクを引くので、重ねた絵にも要る。
    絵が透明な画素には付けない（apply_special は絵のアルファを見ないので、透明な所に色が出る）。
    付く画素が無ければ書かず、前の回の残りは消す"""
    p = path[:-4] + "_mask.png"
    mask[img[..., 3] < ALPHA_THRESHOLD] = 0
    if (mask[..., 3] >= 128).any():
        save_rgba(p, mask)
    elif os.path.exists(p):
        os.remove(p)


_WALL_NAMES = ("wallL", "wallR", "endw", "endw_edge")  # 側壁と行き止まりの端の壁の部品の名前（架線の柱などは含めない）


def _lower_wall_foot(obs, drop):
    """壁（_WALL_NAMES の部品）の下の面の頂点を drop だけ下げる。手前の壁の絵は不透明度 250 未満の縁の画素を捨て、下の基盤は 25 以上を
    残すので、壁の裾に基盤の上面が 1px のぞいて明るい線になった（AMI #1287）。上端・側面の向きは変えない。
    端の壁（endw・endw_edge）は少なくとも pak128 の 2px 下げる: 1px では高架の行き止まりの裾に点線が半分残った（AMI #1287）"""
    for ob in obs:
        if ob.get("pname") not in _WALL_NAMES:
            continue
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bm.normal_update()
        for v in {v for f in bm.faces if f.normal.z < -0.5 for v in f.verts}:
            v.co.z -= max(drop, H / 8) if ob["pname"].startswith("endw") else drop
        bm.to_mesh(ob.data)
        bm.free()


# 角の柱の裾を外へ広げる幅（タイルの角, タイルの中の角〔帯の道路〕）と、広げた裾の上の面を壁の下の面より上げる高さ（pak128 の画素の数）。
# 端の壁は経路から 4.95 で止まり、その外の 1〜2 列は路面の縁だけが残る。これより小さいと縁が残り、大きいと地面の側へ 1px 出る（0.1〜0.2・0.5〜1 を描いて比べた）
CORNER_FOOT_SPREAD, CORNER_FOOT_RISE = (0.1, 0.15), 0.5


def _lower_corner_foot(tall, front, drop):
    """道路の行き止まりの、画面の左右の角の柱の裾を、手前の長い壁と同じ高さまで下げる（AMI #1306）。
    左右の角は奥の壁と手前の壁が出会う所で、_lower_wall_foot は手前の絵の壁だけを下げるので、角に路面の縁が点で残った:
    - 奥の端の壁: 手前の側壁の幅に入る端だけを切り分け、下の面を drop だけ下へ押し出す（内側の面の裾を下げると路面を覆う）
    - どちらの角も、裾だけを CORNER_FOOT_SPREAD だけ外へ広げ、壁の外の 1〜2 列に残る縁を覆う
    線路・リニアの端の壁（endw_edge）は対象にしない"""
    sides = [ob for ob in tall if ob.get("pname") in ("wallL", "wallR")]
    for end in [ob for ob in tall if ob.get("pname") == "endw"]:
        out = Vector(end["outward"]).normalized()
        across = Vector((-out.y, out.x, 0.0))
        for side in sides:
            if (end in front) == (side in front):  # 画面の上と下の角
                continue
            lat = [v.co.dot(across) for v in side.data.vertices]
            ends = [v.co.dot(across) for v in end.data.vertices]
            if not (lat and ends):
                continue
            sign = 1 if sum(lat) / len(lat) > (min(ends) + max(ends)) / 2 else -1
            axis = across * sign
            inner = min(v * sign for v in lat)
            bm = bmesh.new()
            bm.from_mesh(end.data)
            if end not in front:
                bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=axis * inner, plane_no=axis)
                bm.normal_update()
                foot = [f for f in bm.faces if f.normal.z < -0.5 and f.calc_center_median().dot(axis) > inner]
                pushed = bmesh.ops.extrude_face_region(bm, geom=foot)["geom"]
                for v in pushed:
                    if isinstance(v, bmesh.types.BMVert):
                        v.co.z -= drop
            z = min(v.co.z for v in bm.verts)
            edge = max(v.co.dot(axis) for v in bm.verts)
            depth = [v.co.dot(out) for v in bm.verts]
            spread = CORNER_FOOT_SPREAD[edge < TILE / 2 - 0.1]
            rise = CORNER_FOOT_RISE
            if SCALE > 1 and "near_side" in side:  # 帯の道路の路面の縁は、256 では広く残る（pak128 でこの値にすると地面の側へ 1px 出る）
                spread, rise = spread + 0.03, rise * 3
            a, b = min(depth), max(depth) + spread
            corners = [axis * u + out * w for u, w in ((edge, a), (edge + spread, a), (edge + spread, b), (edge, b))]
            low, high = ([bm.verts.new((c.x, c.y, h)) for c in corners] for h in (z, z + drop + rise * H / 16))
            faces = [bm.faces.new(low), bm.faces.new(high)]
            faces += [bm.faces.new((low[i], low[(i + 1) % 4], high[(i + 1) % 4], high[i])) for i in range(4)]
            bmesh.ops.recalc_face_normals(bm, faces=faces)
            bm.to_mesh(end.data)
            bm.free()


def render_layers(name, obs, split, exits, slope, cy, spill, rise, solid=False, lower=0, side=None, separate=False, tall_layers=True,
                  frame=None, cull_diag_wall_ends=False, wall_foot=0):
    """高さのある部品（tall）を別の層として描いて重ねる。返すのは（奥の絵のパス, 手前の絵のパス または None）。
    - 本体: 持ち分（地面の範囲）で切る
    - 高さのある部品: 持ち分を上へ rise 行広げた範囲で切る（奥のタイルの絵の上に出る。建物と同じ）
    - split なら、カメラに近い側の部品は手前の絵（dat の frontimage。車両の上に描かれる）に分ける
    side は本体の持ち分を菱形の半分にする（道路の斜め。_ground_mask）。高さのある部品の持ち分は菱形全体のまま（形のほうで帯に切ってある）。
    separate なら重ねずに（本体の絵のパス, 高さのある部品の奥の絵のパス または None, 手前の絵のパス または None）を返す
    （壁を way-object に分ける版。本体は way の絵、壁は way-object の絵になる。本体の絵は持ち分と特殊色を make_sheet が当てる）。
    tall_layers が偽なら、高さのある部品は描かない（separate の雪の絵。way-object には雪の絵が無い）。
    frame は手前/奥を測る向きと点（near_frame。split なら要る）。
    cull_diag_wall_ends なら、画面で縦向きの斜めのタイルの側壁を裏面を描かずに描く（_cull_diag_wall_ends）。タイルの境で切り口の面を取った壁
    （open_ends）は、取った口から壁の中が暗く見える。隣のタイルの壁が後から描かれれば隠れるが、斜めのタイルの手前の絵
    （frontdiagonal）は、隣の行き止まりの奥の壁の絵より後に描かれ、角に暗い縦線（約 1×3px）が出た（AMI #63、2026-11-21）。
    裏面を描かなければ口は透明になり、隣の絵が見える。
    wall_foot は、手前の絵（split の側）の壁の下の面を下げる幅（pak128 の画素の数。_lower_wall_foot。AMI #1287）"""
    tall = [ob for ob in obs if ob.get("tall")]
    body = [ob for ob in obs if not ob.get("tall")]
    for ob in tall:
        ob.hide_render = True
    body_path = render_cell(name, exits, slope=slope, side=side, cy=cy, spill=spill, solid=solid, lower=lower)
    if separate and not tall_layers:
        for ob in obs:
            ob.hide_render = False
        return body_path, None, None
    img = load_rgba8(body_path).copy()
    own = load_rgba8(os.path.join(WORK, name + "_own.png"))[..., 0] >= 128
    img[..., 3] = np.where(own, img[..., 3], 0)
    for ob in body:
        ob.hide_render = True
    m = _ground_mask(slope, None, cy, spill, solid, lower)
    # 上へ広げる: 持ち分の全体（坂の下・高架の下へ広げた分も含む）を 1 行ずつ上へずらして足す。
    # 前は地面の四角形だけをずらしていたので、地面を下げた絵（橋の Start）で、平らな橋の上の手前の壁が切れた
    m = spread_rows(m, up=rise)
    if separate and slope:
        # 壁を way-object に分ける版の坂: 持ち分を左右へ 1 列広げる。坂の上がった側の端で壁の最後の 1 列が切れ、
        # 隣の平らなタイル（十字など）の壁との間に 1px のすき間が出た（AMI #16 の指摘、2026-11-17）
        m = widen_columns(m)
    front = near_camera(obs, frame) if split else []
    if split:
        # Part.front の部品（架線の梁・トロリ線）は、位置に関わらず手前の絵にする（車両の上に描く）
        front += [ob for ob in tall if ob.get("front") and ob not in front]
    if wall_foot:
        _lower_wall_foot(front, wall_foot * H / 16)
        _lower_corner_foot(tall, front, wall_foot * H / 16)

    def layer(objs, suffix):
        for ob in tall:
            ob.hide_render = ob not in objs
        saved, copies = _cull_diag_wall_ends(tall) if cull_diag_wall_ends else ([], [])
        try:
            return _layer(objs, suffix)
        finally:
            for slot, mat in saved:
                slot.material = mat
            for c in copies:
                bpy.data.materials.remove(c)

    def _layer(objs, suffix):
        path = render_cell(name + suffix)
        im, sm = load_rgba8(path).copy(), _read_mask(path)
        # 輪郭の半透明の画素は捨てる（色が暗く出て、壁の上の縁とタイルの境に黒い点線が見えた）
        cut_alpha(im, 250, m)
        # 細い部品（架線の線）: それだけを描き直し、捨てた画素のうち THIN_ALPHA 以上覆われた所を不透明にして足す
        # （1px ほどの線は、全部の画素が半透明になって消えるため。2026-11-18）
        # 広げる部品（架線の梁）: それだけを描き直し、持ち分を左右へ 1 列広げた範囲で足す。斜めのタイルの梁はタイルの角を通って
        # 隣の斜めのタイルの梁とつながるが、菱形の角の列はどちらのタイルの持ち分にも入らず、2px の隙間が見えた（2026-11-18）
        wide = widen_columns(m)
        for key, mask, alpha in (("thin", m, THIN_ALPHA), ("widen", wide, 250)):
            sel = [ob for ob in objs if ob.get(key)]
            if not sel:
                continue
            for ob in tall:
                ob.hide_render = ob not in sel
            th_path = render_cell(name + suffix + "_" + key)
            th = load_rgba8(th_path)
            fill = mask & (im[..., 3] == 0) & (th[..., 3] >= alpha)
            im[fill, :3] = th[fill, :3]
            im[fill, 3] = 255
            sm[fill] = _read_mask(th_path)[fill]
        return im, sm

    back, back_mask = layer([ob for ob in tall if ob not in front], "_tallb")
    if separate:
        out = [body_path, None, None]
        for k, (objs, done, suffix) in enumerate(((None, (back, back_mask), "_wback"), (front, None, "_wfront"))):
            if objs is not None and not objs:
                continue
            im, sm = layer(objs, "_tallf") if done is None else done
            if im[..., 3].any():
                out[1 + k] = os.path.join(WORK, name + suffix + ".png")
                save_rgba(out[1 + k], im)
                _save_mask(out[1 + k], sm, im)
        for ob in obs:
            ob.hide_render = False
        return tuple(out)
    a = back[..., 3:4].astype(np.float32) / 255
    # 特殊色のマスクも絵と同じ順に重ねる（本体の灯が手前の部品に隠れた所は消える）
    body_mask = _read_mask(body_path)
    body_mask[back[..., 3] > 0] = back_mask[back[..., 3] > 0]
    img[..., :3] = (back[..., :3] * a + img[..., :3] * (1 - a)).astype(np.uint8)
    img[..., 3] = np.maximum(img[..., 3], back[..., 3])
    path = os.path.join(WORK, name + "_full.png")
    save_rgba(path, img)
    _save_mask(path, body_mask, img)
    fpath = None
    if front:
        fpath = os.path.join(WORK, name + "_front.png")
        im, sm = layer(front, "_tallf")
        save_rgba(fpath, im)
        _save_mask(fpath, sm, im)
    for ob in obs:
        ob.hide_render = False
    return path, fpath


def apply_special(rgb, render, mask, shadow=None):
    """マスクで覆われた画素（半分以上覆われたものだけ。縁は普通の色のまま）を特殊色にする。
    影の印（SHADOW_MASK）の画素は、色を替えず shadow（真偽の配列）に集める（make_sheet が見せ方を決める）。影は縁（四分の一以上）も含める"""
    covered = mask[..., 3] >= 128
    codes = np.array([_code(k) for k in range(len(MASK_NAMES))])
    # PNG は乗算済みでないアルファで保存されるので、赤の値がそのまま番号になる
    k_of = np.abs(mask[..., 0].astype(np.int32)[..., None] - codes).argmin(axis=-1)
    lum = render[..., :3].astype(np.float32) @ np.array([0.299, 0.587, 0.114])
    n = 0
    for k, name in enumerate(MASK_NAMES):
        if name == SHADOW_MASK:
            if shadow is not None:
                shadow |= (mask[..., 3] >= ALPHA_THRESHOLD) & (k_of == k)
            continue
        sel = covered & (k_of == k)
        if not sel.any():
            continue
        palette = np.array(SPECIAL[name])
        if len(palette) == 1:
            rgb[sel] = palette[0]
        else:
            # 明るさがいちばん近い段階を選ぶ
            pl = palette.astype(np.float32) @ np.array([0.299, 0.587, 0.114])
            rgb[sel] = palette[np.abs(lum[sel][:, None] - pl).argmin(axis=1)]
        n += int(sel.sum())
    return n


def _note(kind, path):
    """読み書きした PNG を、SHEET_FILE_LOG のファイルに書き足す（render_parallel.py の「済み」の印。render_done.py。#571）。
    読んだ物は、読む時点の中身の sha256 も残す（後でほかのプロセスが書き換えても、読んだ版が分かる。無ければ空）"""
    log = os.environ.get("SHEET_FILE_LOG")
    if log:
        sha = (render_done.file_sha(path) or "") if kind == "r" else ""
        with open(log, "a", encoding="utf8") as f:
            f.write(f"{kind}\t{os.path.abspath(path)}\t{sha}\n")


def note_read(path):
    """読み込みを伴わずに「この PNG の有無と中身で結果が変わる」と控える（icons.py が、無いシートの物を飛ばすとき）"""
    _note("r", path)


def _save_png(img, path):
    """隣の一時ファイルに書いてから置き換える（途中で止めても、書きかけの PNG を残さない。#571）。
    拡張子は .png にしない（残っても、*.png を拾う組み立て・検査に入らない）"""
    tmp = f"{path}.{os.getpid()}.tmp"
    try:
        img.filepath_raw = tmp
        img.file_format = "PNG"
        img.save()
        for left in range(20, -1, -1):  # Windows は、置き換える先をほかのプロセスが開いている間は失敗する
            try:
                os.replace(tmp, path)
                break
            except PermissionError:
                if not left:
                    raise
                time.sleep(0.5)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    _note("w", path)


def load_rgba8(path):
    _note("r", path)
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    # Blender の pixels は下の行から。上から並べ直す
    return np.flipud((px.reshape(h, w, 4) * 255 + 0.5).astype(np.uint8))


def finalize(sheet):
    """iss と同じ後処理: 特殊色を1ずらし、ほぼ透明な画素を #E7FFFF にする。"""
    # int32 で計算する（int16 だと R*65536 が桁あふれして、特殊色を見逃したり関係ない色をずらしたりする）
    rgb = sheet[..., :3].astype(np.int32)
    keys = rgb[..., 0] * 65536 + rgb[..., 1] * 256 + rgb[..., 2]
    special = np.isin(keys, [r * 65536 + g * 256 + b for r, g, b in SPECIAL_COLORS])
    rgb[special] = np.minimum(rgb[special] + 1, 255)
    clear = sheet[..., 3] < ALPHA_THRESHOLD
    rgb[clear] = TRANSPARENT
    return rgb.astype(np.uint8), int(special.sum())


def save_rgb(path, rgb):
    h, w, _ = rgb.shape
    img = bpy.data.images.new(os.path.basename(path), w, h, alpha=False)
    rgba = np.concatenate([rgb, np.full((h, w, 1), 255, np.uint8)], axis=2)
    img.pixels.foreach_set((np.flipud(rgba).astype(np.float32) / 255).ravel())
    _save_png(img, path)
    bpy.data.images.remove(img)


def make_sheet(cells, rows, cols, out):
    if not cells:  # SHEET_ONLY の絞り込みがどのセルにも当たらないとき（踏切は ns・ew だけ）。空のシートを書かない（#573）
        raise SystemExit(f"[sheet] 描くセルが 0 件（SHEET_ONLY を確かめる）: {out}")
    sheet = np.zeros((rows * CELL, cols * CELL, 4), np.uint8)
    masked = []
    for (r, c), path in cells.items():
        sl = (slice(r * CELL, (r + 1) * CELL), slice(c * CELL, (c + 1) * CELL))
        sheet[sl] = load_rgba8(path)
        own_path = path[:-4] + "_own.png"
        if os.path.exists(own_path):
            # 持ち分でない画素は透明にする（隣のタイルが描く）
            own = load_rgba8(own_path)
            sheet[sl][..., 3] = np.where(own[..., 0] >= 128, sheet[sl][..., 3], 0)
        mask_path = path[:-4] + "_mask.png"
        if os.path.exists(mask_path):
            masked.append((sl, load_rgba8(mask_path)))
    # 1) 描画で偶然できた特殊色を1ずらして消す 2) 材質で指定した特殊色を入れる（この順で）
    rgb, n_shift = finalize(sheet)
    shadow = np.zeros(sheet.shape[:2], bool)
    n_set = sum(apply_special(rgb[sl], sheet[sl], mask, shadow[sl]) for sl, mask in masked)
    shadow &= sheet[..., 3] >= ALPHA_THRESHOLD  # 持ち分の外（隣のタイルが描く所）に影を付けない
    if shadow.any() and SHADOW_STYLE != "solid":
        if SHADOW_STYLE == "checker":
            yy, xx = np.indices(shadow.shape)
            rgb[shadow & ((xx + yy) % 2 == 1)] = TRANSPARENT
        elif SHADOW_STYLE == "alpha":
            rgb[shadow] = 0
            alpha = np.where(shadow, SHADOW_ALPHA, 255).astype(np.uint8)
            save_rgba(out, np.concatenate([rgb, alpha[..., None]], axis=2))
            print(f"[sheet] {out} special colors: shifted {n_shift}, set {n_set}, shadow {int(shadow.sum())}")
            return
        else:
            raise SystemExit(f"[sheet] SHEET_SHADOW は solid・checker・alpha: {SHADOW_STYLE}")
    save_rgb(out, rgb)
    print(f"[sheet] {out} special colors: shifted {n_shift}, set {n_set}")


def save_empty_cell(directory, base):
    """透明なセル（アイコン・カーソルなど、後で書くか空けておくセルの場所取り）を directory/base_empty.png に書いて、パスを返す。
    描画の _own・_mask の控えを拾わないように、名前を分ける"""
    cell = np.zeros((CELL, CELL, 4), np.uint8)
    cell[..., :3] = TRANSPARENT
    path = os.path.join(directory, base + "_empty.png")
    save_rgba(path, cell)
    return path


# ---------------------------------------------------------------- 夜の灯り（半透明の発光色）
_BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16


def dither_alpha(v, eight=7):
    """光の濃さ v（画素ごと。31 段のうちの段の数で、端数は 4×4 の並びで混ぜる）→ PNG のアルファ（0 は光なし）。
    本体の計算が粗くなる 8・16・24 段を避ける（docs/reference/pak-image-color.md の 6 章）。16・24 段は 1 つ下げ、8 段は eight にする"""
    lv = np.floor(v + np.tile(_BAYER, (v.shape[0] // 4, v.shape[1] // 4))).astype(int)
    lv[np.isin(lv, (16, 24))] -= 1
    lv[lv == 8] = eight
    return np.where(lv > 0, 255 - 8 * (31 - lv), 0).astype(np.uint8)


def put_glow(cell, alpha, where):
    """RGBA のセル cell の where の画素に、夜の灯りの色（#4D4D4D。夜は窓と同じ黄）を濃さ alpha の半透明で置く"""
    cell[where] = np.dstack([np.full_like(alpha, v) for v in SPECIAL["window_lit2"][0]] + [alpha])[where]


def add_glows(sheet, glows, where):
    """書いたシートの透明色の画素のアルファを 0 にして灯りを足し、アルファつきで書き直す（make_sheet は半透明を残さない）。
    glows は {(行, 列): 濃さ}。where(濃さ, そのセルの透明色の画素) が、灯りを置ける画素を返す"""
    out = load_rgba8(sheet).copy()
    clear = (out[..., :3] == np.array(TRANSPARENT, np.uint8)).all(axis=2)
    out[clear, 3] = 0
    for (r, c), alpha in glows.items():
        sl = (slice(r * CELL, (r + 1) * CELL), slice(c * CELL, (c + 1) * CELL))
        put_glow(out[sl], alpha, where(alpha, clear[sl]))
    save_rgba(sheet, out)


def save_rgba(path, rgba):
    h, w, _ = rgba.shape
    img = bpy.data.images.new(os.path.basename(path), w, h, alpha=True)
    img.pixels.foreach_set((np.flipud(rgba).astype(np.float32) / 255).ravel())
    _save_png(img, path)
    bpy.data.images.remove(img)
