"""岸壁の護岸と、護岸の天端と同じ明るいコンクリートの舗装（#1638。catalog.QUAY_BUILDINGS・QUAY_STOP・SIDEWALK_CONCRETE。ADR 0059）。

- 建物の版（真っすぐ・出角・入り隅）と、1×1 の船の停留所の版は、同じ部品（天端・車止め・係船柱・防舷材）で描く。layout は水の側（SIDES）
- 停留所の絵は、本体が坂の下の高さに置くので 16px 持ち上げる。水に面した南・東の壁も絵に入れる。建物の版の壁は、手前の水の升が石垣を上に描くので見えない
- 天端と舗装の境を段に見せないため、舗装の模様を画面で天端の模様に重なる位置へずらし（KZ）、縁の低い立ち上がりを上面と同じ明るさにする（even_edge）
- 建物の版の奥の 2 辺には pak の茶色い柵が出る。柵の画素（fence_pixels）を、後ろの升の絵（舗装か停留所の版のシート）の写しで覆う（cover）。
  後ろの升が舗装でも護岸でもない所では、柵の形に舗装が残る
"""
import math

import bpy
import numpy as np
import sheetlib as R
from sheetlib import core as C
from sheetlib.cells import _ground_mask, render_cell, spread_rows
from sheetlib.sidewalk import PAVING_TH, SIDEWALK_H
import sheet_rows
import weathered_concrete as W

SCALE, CELL, H, HALF = R.SCALE, R.CELL, C.H, C.TILE / 2
CY = 128 * SCALE            # 天端の菱形の中心の行（建物・舗装とも dat のオフセット -64,-32）
LIFT = 16 * SCALE           # 停留所の絵を持ち上げる行数（1 段）
PAD = 0.6                   # 隣へ続く辺で天端を延ばす量（菱形で切る）
KZ = math.sin(math.radians(60)) * C.PX_PER_UNIT / (6.4 * SCALE)  # 高さ 1 の物が、画面で地面のどれだけ奥に見えるか（x へ -KZ、y へ +KZ）
RISER_K = (0.706, 0.717, 0.734)            # 日なたの水平な面の明るさ（反射率 1 あたり。空の色で青に寄る）
SNOW_K = tuple(v + 0.15 for v in RISER_K)  # 雪の材質は発光 0.15 を持つ
OUT = {"S": (0, -1), "E": (1, 0), "N": (0, 1), "W": (-1, 0)}

# 見た目（2026-12-27、#1638 で決めた値）: 青みを抜いた明るい灰、無地の車止め、1 マスに 1 本の黒い係船柱と防舷材。
# 地の色・目地・汚れは weathered_concrete.py が重ねる（#1731）。JOINT は影を取る地面だけに使う
TOP, AMP, JOINT = (0.648, 0.640, 0.618), 0.035, (5.0, 0.15, 0.74)
STOP, STOP_W = (0.55, 0.545, 0.53), 0.62
COPE_K = 1.06                             # 横の面の上の縁の線の明るさ（すぐ上の天端の画素の何倍か）
STOP_H = {"S": 0.44, "E": 0.44, "N": 0.78, "W": 0.78}   # 奥の辺は、縁に沿って出る pak の柵（約 6px）を隠す高さ
BOLLARD, BOLLARD_K = (0.018, 0.019, 0.022), 0.80
BOLLARD_PROFILE = ((0.50, 0), (0.50, 0.10), (0.36, 0.15), (0.34, 0.40), (0.60, 0.52), (0.64, 0.66), (0.52, 0.80), (0.26, 0.86))  # (半径, 高さ)
BOLLARD_CAP = ((0.63, 0.70), (0.53, 0.86), (0.26, 0.94))  # 係船柱に載る雪
RUBBER = (0.022, 0.022, 0.024)

# 種類 → layout ごとの水の側。入り隅（inner）は、水が斜め向かいの升だけにある向き
SIDES = {"straight": ("S", "E", "N", "W"), "corner": ("SE", "EN", "NW", "WS"), "inner": ("SE", "EN", "NW", "WS"), "stop": ("S", "E", "N", "W"), "end": ("SE", "EN", "NW", "WS")}
PAVE_FULL = (3, 9)          # 舗装のシートの、四方へつながる升
NEXT = {"E": (64, 32), "N": (64, -32), "W": (-64, -32), "S": (-64, 32)}  # 隣の升の、画面の上の位置（pak128 の画素）
CLIP = 40                   # 端の版で、角の絵がセルの外へ出てよい画素の数（pak128 の数。胸壁の端が角の外へ 1〜2 列出る）


# ---------------------------------------------------------------- 材質
def even_edge(m, k, every=False):
    """平らな升の舗装の縁の低い立ち上がり（every なら縁石の上面の帯も）を、陰影なしの天端と同じ明るさ（色 × k）にする"""
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    bsdf = N["Principled BSDF"]
    col = next(q for q in L if q.to_socket == bsdf.inputs["Base Color"]).from_socket
    geo, ns, ps = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Normal"], ns.inputs[0])
    L.new(geo.outputs["Position"], ps.inputs[0])
    flat, low, both = (N.new("ShaderNodeMath") for _ in range(3))
    flat.operation, low.operation, both.operation = "LESS_THAN", "LESS_THAN", "MULTIPLY"
    L.new(ns.outputs["Z"], flat.inputs[0])
    flat.inputs[1].default_value = 2.0 if every else 0.3
    L.new(ps.outputs["Z"], low.inputs[0])
    low.inputs[1].default_value = SIDEWALK_H + PAVING_TH / 2 if every else SIDEWALK_H + PAVING_TH
    L.new(flat.outputs[0], both.inputs[0])
    L.new(low.outputs[0], both.inputs[1])
    tint = N.new("ShaderNodeVectorMath")
    tint.operation = "MULTIPLY"
    L.new(col, tint.inputs[0])
    tint.inputs[1].default_value = k
    em, mix = N.new("ShaderNodeEmission"), N.new("ShaderNodeMixShader")
    L.new(tint.outputs[0], em.inputs["Color"])
    L.new(both.outputs[0], mix.inputs[0])
    L.new(bsdf.outputs[0], mix.inputs[1])
    L.new(em.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], N["Material Output"].inputs["Surface"])


def _project(m):
    """地面より高い舗装の模様を、画面で天端の模様と重なる位置へずらす"""
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    tc = next(n for n in N if n.type == "TEX_COORD")
    link = next(k for k in L if k.from_node == tc)
    dst, src = link.to_socket, link.from_socket
    sep, lo, sc, add = N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeMath"), N.new("ShaderNodeVectorMath"), N.new("ShaderNodeVectorMath")
    L.new(src, sep.inputs[0])
    lo.operation = "MINIMUM"
    L.new(sep.outputs["Z"], lo.inputs[0])
    lo.inputs[1].default_value = SIDEWALK_H + PAVING_TH
    sc.operation = "SCALE"
    sc.inputs[0].default_value = (-KZ, KZ, 0)
    L.new(lo.outputs[0], sc.inputs["Scale"])
    L.new(src, add.inputs[0])
    L.new(sc.outputs[0], add.inputs[1])
    L.new(add.outputs[0], dst)


def top_material(name, layout=0, sides="", inner=False):
    """天端の材質。name・layout は升の汚れの位置を決める名前と向き、sides・inner は水の側（weathered_concrete.stains）"""
    return W.material("ami_quay_top", TOP, AMP, lambda: W.flat() * W.stains(name, layout, sides, inner), f"_{name}_{layout}", rough=0.95)


def shadow_ground():
    """影の形を取るためだけに描く地面の材質（絵には出ない）"""
    return C.tiled_concrete_material("ami_quay_shadow", TOP, AMP, 3.0, joint=JOINT, rough=0.95)


def wall_material(zb, tide=True):
    """水に面した壁の材質（夏も雪も同じ）。zb は壁の下端の高さ、tide は潮の線"""
    return W.material("ami_quay_wall", tuple(v * 0.97 for v in TOP), AMP, lambda: W.wall(tide), f"_{zb:.2f}{'_tide' if tide else ''}", zb, rough=0.9)


def paving_material(curb=False, name=None, layout=0):
    """舗装（curb は縁石の帯）の材質。天端と同じ色と目地。name・layout を渡すと、升の汚れを足す（荷さばき場の床。歩道の舗装は渡さない）"""
    m = W.material("ami_quay_curb" if curb else "ami_quay_pave", TOP, AMP, lambda: W.flat() * (W.stains(name, layout) if name else 1),
                   f"_{name}_{layout}" if name else "", rough=0.95)
    if not m.get("quay"):
        m["quay"] = True
        _project(m)
        even_edge(m, RISER_K, curb)
    return m


def _paving_snow(snow):
    """舗装の雪。snow（AMI の歩道の雪）の、縁の立ち上がりだけを上面と同じ明るさにした写し"""
    m = bpy.data.materials.get("ami_quay_pave_snow")
    if m is None:
        m = snow().copy()
        m.name = "ami_quay_pave_snow"
        even_edge(m, SNOW_K)
    return m


# 日の当たる坂の面は平らな面より 1 段明るく、夜の段 4 で赤が 1 段上がって見える。1 段（8）下げて、面も目地も平らな面の段にそろえる（#1660）
SLOPE_LIT = ((-8, -8, -8), (128, 255))
SUMMER_SLOPE = {"up12": SLOPE_LIT, "up6": SLOPE_LIT}


def paving_sheet(name, label, snow, snow_slope):
    """明るいコンクリートの舗装（歩道の way）のシート。形とセルの並びは歩道と同じ"""
    R.sidewalk_sheet(name, label=label, paving=paving_material, snow=lambda: _paving_snow(snow),
                     mat_skin={"road_curb": lambda: paving_material(True)}, snow_slope=snow_slope, summer_slope=SUMMER_SLOPE)


# ---------------------------------------------------------------- 形
def along_box(side, t0, t1, d0, d1, z0, z1):
    """辺 side に沿う箱。t は辺に沿う座標、d は辺から内へ測る距離（負は外）"""
    ox, oy = OUT[side]
    tc, dc, tl, dl = (t0 + t1) / 2, HALF - (d0 + d1) / 2, t1 - t0, d1 - d0
    if oy:
        return C.box(tc, oy * dc, (z0 + z1) / 2, tl, dl, z1 - z0)
    return C.box(ox * dc, tc, (z0 + z1) / 2, dl, tl, z1 - z0)


def lathe(x, y, z, prof, k, n=20):
    """回転体。prof は (半径, 高さ) を下から。k は大きさの倍率"""
    v = [(x + r * k * math.cos(2 * math.pi * i / n), y + r * k * math.sin(2 * math.pi * i / n), z + h * k) for r, h in prof for i in range(n)]
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(prof) - 1) for i in range(n)]
    return v, f + [tuple((len(prof) - 1) * n + i for i in range(n))]


def car_stop(side, sides, zt, snow):
    """車止め。手前の辺は 2.5 ごとに短いすき間、奥の辺は柵を隠すので続ける。出角では、角の升目を南・北の辺が持つ"""
    top = zt + STOP_H[side]
    lo, hi = ("W", "E") if side in "SN" else ("S", "N")
    t0 = -HALF + (STOP_W if side in "EW" and lo in sides else 0)
    t1 = HALF - (STOP_W if side in "EW" and hi in sides else 0)
    main = C.material("ami_quay_stop", STOP, 0.85)
    gap = 0.0 if side in "NW" else 0.16
    obs = []
    for i in range(4):
        a, b = max(-HALF + 2.5 * i + gap, t0), min(-HALF + 2.5 * (i + 1) - gap, t1)
        if gap and t0 <= -HALF and i == 0 and lo in sides:
            a = t0
        if gap and t1 >= HALF and i == 3 and hi in sides:
            b = t1
        obs.append(C.mesh_object("stop", *along_box(side, a, b, 0.0, STOP_W, zt, top), main))
        if snow:
            obs.append(C.mesh_object("stop_snow", *along_box(side, a, b, 0.0, STOP_W, top, top + 0.10), snow))
    if side in "NW":   # 続ける車止めの目地
        jm = C.material("ami_quay_stop_joint", tuple(v * 0.80 for v in STOP), 0.9)
        obs += [C.mesh_object("stop_joint", *along_box(side, t - 0.07, t + 0.07, STOP_W - 0.02, STOP_W + 0.02, zt, top), jm) for t in (-3.75, -1.25, 1.25, 3.75)]
    return obs


def corner_stop(sides, zt, snow):
    """入り隅の角の車止め。両隣の車止めの端をつなぐ、幅と同じ大きさの四角い 1 つ（高さは高い方の隣に合わせる）"""
    x, y = (sum(OUT[s][i] for s in sides) * (HALF - STOP_W / 2) for i in (0, 1))
    top = zt + max(STOP_H[s] for s in sides)
    obs = [C.mesh_object("stop", *C.box(x, y, (zt + top) / 2, STOP_W, STOP_W, top - zt), C.material("ami_quay_stop", STOP, 0.85))]
    if snow:
        obs.append(C.mesh_object("stop_snow", *C.box(x, y, top + 0.05, STOP_W, STOP_W, 0.10), snow))
    return obs


def edge_parts(sides, zt, snow):
    """水際の物: 車止め・防舷材・係船柱（1 マスに 1 本。出角は角の位置）"""
    obs = []
    for s in sides:
        obs += car_stop(s, sides, zt, snow)
        if s in "SE":
            obs.append(C.mesh_object("fender", *along_box(s, 2.24, 2.76, -0.26, 0.0, zt - 1.45, zt - 0.22), C.material("ami_quay_rubber", RUBBER, 0.6)))
    if sides:
        px, py = (sum(OUT[s][i] for s in sides) * (HALF - 1.45) for i in (0, 1))
        obs.append(C.mesh_object("bollard", *lathe(px, py, zt, BOLLARD_PROFILE, BOLLARD_K), C.material("ami_quay_bollard", BOLLARD, 0.42)))
        if snow:
            obs.append(C.mesh_object("bollard_snow", *lathe(px, py, zt, BOLLARD_CAP, BOLLARD_K), snow))
    return obs


def side_face(water, wall):
    """停留所の版の、岸に直角な手前の横の面（三角）。隣が同じ高さの護岸でない所（消波ブロック・自然の坂）で、
    天端と坂の間が抜けて草が見えるのを塞ぐ。護岸が並ぶ所は、手前の升の天端が上に描かれるので見えない"""
    out = HALF + 0.002
    lo = -HALF if water in "SW" else HALF   # 水の側の端（坂の下）
    if water in "SN":   # 東の面
        v = [(out, -HALF, H), (out, HALF, H), (out, lo, 0.0)]
    else:               # 南の面
        v = [(-HALF, -out, H), (HALF, -out, H), (lo, -out, 0.0)]
    return C.mesh_object("side", v, [(0, 2, 1)], wall)   # 面の表を外へ向ける


# ---------------------------------------------------------------- セル
def draw_cell(name, kind, layout, season, snow_material, parts=None):
    """1 つの向きのセル（RGBA。アルファは 0 か 255）。持ち分は、天端の菱形・水に面した南と東の壁・水際の物・停留所の版の横の面。
    parts(kind, 水の側, 天端の高さ, 雪の材質か None) を渡すと、水際の物をそれに替える（胸壁。breakwater.py）"""
    dock = kind in ("stop", "end")   # end は、端の版が張り出す出角の升（停留所と同じ高さで描く）
    sides = "" if kind == "inner" else SIDES[kind][layout]
    zt, zb = (H, 0.0) if dock else (0.0, -H)
    C.clear_models()
    snow = snow_material() if season else None
    top = snow or top_material(name, layout, SIDES[kind][layout], kind == "inner")
    e = {s: HALF if s in sides or (dock and s in "SE") else HALF + PAD for s in "SENW"}
    x0, x1, y0, y1 = -e["W"], e["E"], -e["S"], e["N"]
    wall = wall_material(zb, tide=dock)   # 建物の版の壁は石垣に隠れるので、潮の線は要らない
    block = C.mesh_object("block", *C.box((x0 + x1) / 2, (y0 + y1) / 2, (zt + zb) / 2, x1 - x0, y1 - y0, zt - zb), wall)
    block.data.materials.append(top)
    for p in block.data.polygons:
        if p.normal.z > 0.9:
            p.material_index = 1
    ext = None
    if dock and not set("SE") <= set(sides):   # 隣へ続く手前の辺で、天端の縁の画素に壁の色が混ざらないようにする天端だけの板（別に描く）
        a1, b0 = HALF + (0 if "E" in sides else PAD), -HALF - (0 if "S" in sides else PAD)
        ext = C.mesh_object("top_ext", [(x0, b0, zt + 0.002), (a1, b0, zt + 0.002), (a1, y1, zt + 0.002), (x0, y1, zt + 0.002)], [(0, 1, 2, 3)], top)
        ext.hide_render = True
    if parts:
        obs = parts(kind, SIDES[kind][layout], zt, snow)
    else:
        obs = corner_stop(SIDES[kind][layout], zt, snow) if kind == "inner" else edge_parts(sides, zt, snow)
    if kind == "stop":
        obs = obs + [side_face(sides, wall_material(zb))]
    cell = f"{name}_{layout}{'_snow' if season else ''}"
    img = R.load_rgba8(render_cell(cell)).copy()
    dia = _ground_mask(None, None, CY - (LIFT if dock else 0))
    solid = img[..., 3] >= 128
    left = np.arange(CELL) < CELL // 2
    below = spread_rows(dia, down=17 * SCALE) & ~dia
    keep = dia.copy()
    if "S" in sides:   # 停留所でも、陸の側の壁は出さない（下げて描く舗装より手前に出てしまう）
        keep |= below & left & solid
    if "E" in sides:
        keep |= below & ~left & solid
    if obs:
        block.hide_render = True
        keep |= R.load_rgba8(render_cell(cell + "_fix"))[..., 3] >= 128
        block.hide_render = False
    if ext:
        ext.hide_render = False
        img[dia] = R.load_rgba8(render_cell(cell + "_ext"))[dia]
    keep &= img[..., 3] > 0   # 菱形の縁で覆いが半分に足りない画素も、色は描けているので残す
    img[..., 3] = np.where(keep, 255, 0)
    if kind == "stop":
        cope(img, dia, sides)
    return img


def cope(img, dia, water):
    """横の面（side_face）の上の縁に、天端の端の明るい線を 1 画素入れる。壁と読めるように（#1752）"""
    for x in range(CELL // 2, CELL) if water in "SN" else range(CELL // 2):
        rows = np.nonzero(dia[:, x])[0]
        if len(rows) == 0:
            continue
        y = rows[-1] + 1
        if y + 1 < CELL and img[y, x, 3] and img[y + 1, x, 3]:   # 面が 1 画素しか無い先の端には入れない
            img[y, x, :3] = np.minimum(img[y - 1, x, :3].astype(int) * COPE_K, 255).astype(np.uint8)


# ---------------------------------------------------------------- pak の柵を隠す
def fence_pixels(back):
    """建物の奥の辺（W は左上、N は右上）に pak の柵が出る画素（pak128 のセルの座標）。2px おきの横木 2 本と 4px おきの柱"""
    for k in range(64):
        x, e = (64 + k, 128 - k // 2) if back == "W" else (128 + k, 97 + k // 2)
        post = k % 4 == (2 if back == "W" else 1)
        for y in (range(e - 7, e) if post else (e - 6, e - 4)):
            yield x, y
        if back == "W" and k in (39, 41, 43, 45):
            yield x, e - 2


def behind(kind, sides):
    """奥の辺（W・N）→ その後ろの升。None は水、"" は舗装、ほかは護岸で、その水の側"""
    if kind == "inner":  # 水は斜め向かいの升。その両隣の升が護岸
        return {"W": "".join(s for s in sides if s in "NS" and "W" in sides), "N": "".join(s for s in sides if s in "EW" and "N" in sides)}
    return {back: None if back in sides else "".join(s for s in sides if s in along)[:1] for back, along in (("W", "NS"), ("N", "EW"))}


def cover(img, kind, sides, pave, stops):
    """柵の画素のうち自分の絵が無い所を、後ろの升の絵の写しで塗る。後ろが水の辺は、下の自分の絵の色を上へのばす。
    pave は舗装の四方へつながる升、stops は停留所の版の 水の側 → セル（どちらも RGBA）。塗れなかった画素の数を返す"""
    own = img.copy()
    around = behind(kind, sides)
    corner_paved = None not in around.values() and not (kind == "inner" and set(sides) == set("NW"))   # 真後ろ（画面で上）の升が舗装か

    def on(x, y, cx, cy):
        return abs(x + 0.5 - cx) / 64 + abs(y + 0.5 - cy) / 32 <= 1.02

    def pick(cell, x, y):
        px = cell[y * SCALE:(y + 1) * SCALE, x * SCALE:(x + 1) * SCALE]
        return px if (px[..., 3] > 0).all() else None

    left = 0
    for back, dx in (("W", 64), ("N", -64)):
        for x, y in fence_pixels(back):
            at = (slice(y * SCALE, (y + 1) * SCALE), slice(x * SCALE, (x + 1) * SCALE))
            hole = own[at][..., 3] == 0
            if not hole.any():
                continue
            src = None
            if around[back]:
                src = pick(stops[around[back]], x + dx, y + 16)
            if src is None and around[back] is not None and on(x, y, 128 - dx, 96):
                src = pick(pave, x + dx, y + 32)
            if src is None and corner_paved and on(x, y, 128, 64):
                src = pick(pave, x, y + 64)
            if src is None:
                src = next((q for q in (pick(own, x, v) for v in range(y + 1, y + 12)) if q is not None), None)
            if src is None:
                left += 1
                continue
            img[at][hole] = src[hole]
    return left


def _cell_of(sheet, row, col):
    out = sheet[row * CELL:(row + 1) * CELL, col * CELL:(col + 1) * CELL].copy()
    out[..., 3] = np.where((out[..., :3] == R.TRANSPARENT).all(-1), 0, 255)
    return out


def _shift(img, dx, dy):
    """img を (dx, dy) ずらしたセル（pak の大きさの画素）。はみ出す画素は捨てる"""
    y, x = np.nonzero(img[..., 3])
    ty, tx = y + dy, x + dx
    ok = (ty >= 0) & (ty < CELL) & (tx >= 0) & (tx < CELL)
    assert (~ok).sum() <= CLIP * SCALE * SCALE, f"セルの外へ出る画素 {(~ok).sum()}"
    out = np.zeros_like(img)
    out[ty[ok], tx[ok]] = img[y[ok], x[ok]]
    return out


def end_sheet(name, version, snow, parts=None):
    """出角の隣に置く端の版の停留所のシート（#1681）: 直線の停留所の絵に、角の升まるごとの絵を足す。
    version は left・right（陸から海を向いて角がある側）。並びは停留所の版と同じ。角の升には何も置かない。
    角の升は両隣のどちらからも同じ絵で覆うので、両隣に端の版を置いても崩れない。
    行は 夏の奥・雪の奥・夏の手前・雪の手前。角の升の分は手前の絵に置く（本体は奥の絵の上端から建物の段の数を出し、
    手前の絵は数えない。奥の絵に入れると 3 段になって、上に高架を引けなくなる）"""
    C.set_anchor(CY)
    stops = SIDES["stop"]
    out = np.zeros((4 * CELL, (len(stops) + 1) * CELL, 4), np.uint8)
    for season in (0, 1):
        for layout in range(len(stops)):
            toward = stops[(layout + (1 if version == "left" else 3)) % 4]   # 角の升のある向き
            corner = layout if version == "left" else (layout + 3) % 4
            img = draw_cell(name, "stop", layout, season, snow, parts)
            dx, dy = NEXT[toward]
            add = _shift(draw_cell(name + "_corner", "end", corner, season, snow, parts), dx * SCALE, dy * SCALE)
            # 角の升が南・東（自分より後に描く側）なら角の絵を上に、北・西なら下に重ねる
            use = (add[..., 3] > 0) & ((toward in "SE") | (img[..., 3] == 0))
            add[~use] = 0
            for row, part in ((season, img), (2 + season, add)):
                out[row * CELL:(row + 1) * CELL, layout * CELL:(layout + 1) * CELL] = part
    rgb, _ = R.finalize(out)
    R.save_rgb(R.sheet_path(f"{name}.png"), rgb)


def sheet(name, kind, snow, paving=None, stop=None, parts=None):
    """列 = layout、行 0・1 = 夏・雪。停留所の版は、右の列の行 0・1 がアイコンとカーソル（icons.py が書く）。
    建物の版は、柵を隠すために舗装（paving）と停留所の版（stop）のシートを読むので、その 2 つの後に描く（render_after.py）"""
    C.set_anchor(CY)
    cols = len(SIDES[kind])
    out = np.zeros((2 * CELL, (cols + (kind == "stop")) * CELL, 4), np.uint8)
    if kind != "stop":
        pave, stops = (R.load_rgba8(R.sheet_path(f"{n}.png")) for n in (paving, stop))
    for season in (0, 1):
        for layout, sides in enumerate(SIDES[kind]):
            img = draw_cell(name, kind, layout, season, snow, parts)
            if kind != "stop":
                row = PAVE_FULL[0] + season * sheet_rows.SIDEWALK_SNOW_ROWS
                left = cover(img, kind, sides, _cell_of(pave, row, PAVE_FULL[1]), {s: _cell_of(stops, season, i) for i, s in enumerate(SIDES["stop"])})
                print(f"[quay] {name} {sides} {'雪' if season else '夏'}: 覆えない柵の画素 {left}")
            out[season * CELL:(season + 1) * CELL, layout * CELL:(layout + 1) * CELL] = img
    rgb, _ = R.finalize(out)
    R.save_rgb(R.sheet_path(f"{name}.png"), rgb)
