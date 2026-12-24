"""運河の way（waytype=water。AMI #114）のシート（共通の描画の道具 sheetlib の一部。tools/README.md）。
実用の運河 ami_canal（水面がマスいっぱい）は AMI では配らない（#680）。pak256 の tools/ami_way.py が自分の運河の物を描くのに読むので残す。景観の運河（scenic。#1138 で配布に戻した）と、水路の踏切の下地の直線のセルも、この canal_sheet で描く。

形: 地面より下がった水面と、水面を囲む石積みの護岸（壁）と、地面の高さの笠石（護岸の上の縁）。水路の外は描かない（地面のまま）。
水路の平面の形は、道路と同じく「腕」の和で決める: タイルの中心の正方形と、つながる辺ごとにタイルの辺の外まで延ばした腕
（幅はタイルの幅から両側の岸 CANAL_BANK を引いたもの）。T字・十字は腕の和で、腕と腕のあいだの角に岸が残る。
斜め（カーブも本体の斜めの絵を使う。AMI の線路・道路と同じ。景観の運河は除く: 斜めを持たず、カーブは L 字のセル `_CURVE_CELLS`。#217）は、つながる 2 辺の中点を結ぶ線に沿う帯で、タイルの辺で直線の腕と同じ幅になる
（帯の境は、その角の向きの座標 t = ±x ± y で CANAL_BANK < t < TILE − CANAL_BANK）。近い斜めの分け合うタイルは 2 本の帯。

地面より下の形を地面で隠すために、水路の外のタイル全面に holdout の材質の板（地面）を置く。holdout は透明に描かれ、後ろの形を隠す
（手前の岸の壁の内側の面と、手前の岸の陰の水面が、本物の地面と同じく隠れる）。

手本は iss の運河（../refs/iss/src/way/water/canal.dat。タイルいっぱいの水面と、つながらない辺の薄い壁）と、pak128 の canal_020
（水面とつながらない辺の石の縁。斜めは半分のタイル）。実用の運河の坂は iss のような閘門を描かず、水面ごと傾ける（pak128 と同じ）。景観の運河（SCENIC_STYLE）の坂は閘門（_lock_build）。
"""
import contextlib
import os

import numpy as np

from sheet_dims import dim
from sheet_rows import CANAL_SNOW_ROWS, WAY_FRONT_ROW, canal_snow_rows  # 雪・手前の絵の行のずらし（dat を書く側も同じ定義を読む。#302）。CANAL_SNOW_ROWS は canal_crossing.py もここから引く

from . import sheetlib as _s
from .cells import ROAD_CY, _ground_mask, exits_of, load_rgba8, make_sheet, render_cell, save_own_mask, save_rgba, spread_rows
from .core import ALPHA_THRESHOLD, CELL, H, LAYOUT, ONLY, SCALE, SLOPE_DZ, TILE, _SNOW, apply_slope, boolean, clear_models, make_material, mesh_object, noisy_material, recalc_normals, set_anchor

# ---------------------------------------------------------------- 寸法（部品の 1 単位 ≈ 9px。高さ 1 単位 ≈ 7.8px）
_CANAL_WATER_HALF = dim("canal.water_half", None)  # 水面の半幅（中心から）の指定。無ければ下の CANAL_BANK のまま
CANAL_BANK = 0.5 if _CANAL_WATER_HALF is None else TILE / 2 - _CANAL_WATER_HALF  # タイルの辺から水面の縁（護岸の内の面）まで。iss・pak128 と同じく水面をタイルいっぱい近くにする
CANAL_COPING = dim("canal.coping_w", 0.35)  # 笠石の幅（護岸の内の面から外へ）
CANAL_WATER_Z = dim("canal.water_z", -0.45)  # 水面の高さ（地面から。約 3.5px 下）
CANAL_WALL_BOTTOM = dim("canal.wall_bottom", -0.7)  # 護岸の下端（水面より下。水面との継ぎ目に穴を出さない）
CANAL_COPING_T = dim("canal.coping_t", 0.03)  # 笠石の厚み（地面より上に出す分）
CANAL_PAD = 1.0          # つながる辺で、腕・帯をタイルの外へ延ばす量（持ち分で切る）
CANAL_EARTH_EPS = 0.02   # 地面（holdout）を水路より広く抜く量（護岸の内の面と重ねない）

# ---------------------------------------------------------------- 色
# 水面は青緑（iss の運河の色に寄せる）。灰色に寄せると、ゲームの画面でアスファルトの道路と見分けにくかった（2026-11-22）
WATER_LO, WATER_HI = (0.03, 0.13, 0.18), (0.05, 0.19, 0.25)
WALL_LO, WALL_HI = (0.26, 0.25, 0.23), (0.34, 0.33, 0.30)
COPING_LO, COPING_HI = (0.45, 0.44, 0.41), (0.53, 0.52, 0.48)
_M_WATER = lambda: noisy_material("canal_water", WATER_LO, WATER_HI, scale=30, rough=0.35)
_M_WALL = lambda: noisy_material("canal_wall", WALL_LO, WALL_HI, scale=55, rough=0.9)
_M_COPING = lambda: noisy_material("canal_coping", COPING_LO, COPING_HI, scale=55, rough=0.85)

CULVERT_LINTEL = 0.45    # 暗渠の蓋（まぐさ）の幅（閉じた側のタイルの辺から。周りの護岸と笠石と同じくらい）
CULVERT_THICK = 1.0      # まぐさの厚み（地面から下へ。約 8px）。この下に暗い口が見える
# 景観の運河（#161）: iss の運河と同じ見せ方。水面は 13px 下（高さ 1 段 = 16px）で、タイルの辺近くまで広げ、縁は細い笠石。
# 坂は閘門（iss と同じく、上下の水面を扉枠で分ける。LOCK）。実用の運河（ROAD_STYLE。#114）の寸法は変えない
ROAD_STYLE = dict(pad=CANAL_PAD, bank=CANAL_BANK, coping=CANAL_COPING, water_z=CANAL_WATER_Z, wall_bottom=CANAL_WALL_BOTTOM, lock=False)
SCENIC_STYLE = dict(bank=0.35, coping=0.3, water_z=-13 / 16 * H, wall_bottom=-13 / 16 * H - 0.35, lock=True, pad=2.6, earth_eps=-0.03,
                    # 石積みの護岸（#1237。_revet_wall・_revet_coping）: col・emit は壁の石の色と発光、face は笠石の前の面（壁の上の 2px）の色、shade はその下の 1px の影の暗さ、
                    # course は石の段（段の数, 石の幅, 目地の暗さ, 石ごとの明るさの幅）、coping・coping_snow は笠石の上の面の色（夏・雪）
                    revet=dict(col=(0.52, 0.505, 0.465), emit=0.18, face=(0.68, 0.67, 0.635), shade=0.42, course=(2, 2.0, 0.36, 0.11),
                               coping=(0.74, 0.73, 0.695), coping_snow=(0.72, 0.76, 0.86)),
                    # 護岸の水際の染み（#197。精細化のラウンド 1 の 1wl2）: 水面から height だけ上へ、石の段ごとに薄れる暗い帯（色, 高さ, 強さ）。水面からの高さで付けるので、
                    # タイルをまたいで連続する
                    waterline=((0.06, 0.12, 0.10), 1.2, 0.85),
                    # 行き止まりの暗渠（#217。iss の運河に倣う）: 閉じた側の辺に、笠石・護岸（辺から 0.35）より 0.1 広い（辺から 0.45）蓋（まぐさ）を付け、その下に暗い口を描いて、水が奥へ続いて見えるようにする（だまし絵）。
                    # 蓋は地面の高さから厚み分だけ下まで（口は暗く見える）
                    culvert=(CULVERT_LINTEL, CULVERT_THICK))
CANAL_STYLES = {"road": ROAD_STYLE, "scenic": SCENIC_STYLE}
SCENIC_DEPTH_PX = 13 * SCALE  # 景観の運河の水面の深さ（画素。つなぎ目の持ち分を下へ広げる量。高さ 1 段 = 16px の 13/16 なので pak の大きさに比例。#261 の D）
LOCK_GATE = 0.25         # 閘門の扉の半分の厚み（坂の向きの座標 u = ±LOCK_GATE の間）
_LOCK_DIR = {"12": (0, 1), "9": (-1, 0), "3": (0, -1), "6": (1, 0)}  # 坂の名前 → 上りの向き（_slopes の高さの式と同じ）

# セル（行, 列）→ 名前。位置は線路の way と同じ（ami_dat.py の IMAGES）。カーブは斜めのセルを使うので、行 2 の列 5〜8 は描かない（景観の運河は逆に、斜めのセルを描かず列 5〜8 に L 字のカーブを描く）。
# 分岐の絵（列 10〜14）は持たない
_CELLS = {
    (0, 2): "ns", (0, 3): "ew", (0, 5): "s", (0, 6): "w", (0, 7): "n", (0, 8): "e", (0, 9): "single",
    (2, 0): "diag_sw", (2, 1): "diag_nw", (2, 2): "diag_ne", (2, 3): "diag_se", (2, 4): "close1", (2, 9): "close2",
    (3, 5): "nse", (3, 6): "new", (3, 7): "nsw", (3, 8): "sew", (3, 9): "nsew",
}
# 斜めのセル → 帯の角の向き（つながる 2 辺のあいだの角）
_DIAG_CORNERS = {"diag_sw": [(-1, -1)], "diag_nw": [(-1, 1)], "diag_ne": [(1, 1)], "diag_se": [(1, -1)],
                 "close1": [(-1, 1), (1, -1)], "close2": [(1, 1), (-1, -1)]}
_ARMS = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}


def _slopes():
    """坂のセル（行 1）→ (名前, 坂の高さ)。単坂は列 0〜3、急坂は列 5〜8（12・9・3・6 の順。歩道と同じ）"""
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


# 景観の運河（#217）のカーブのセル（行 2 の列 5〜8。iss の運河と同じ L 字）。斜めのセル（行 2 の列 0〜4・9）の代わりに描く。
# 斜めは壁が画面の縦の線になって面が見えず、直線の壁（面が見える）とのつなぎ目で壁が連続しない（iss も斜めを諦めて L 字のジグザグにしている）
_CURVE_CELLS = {(2, 5): "curve_sw", (2, 6): "curve_nw", (2, 7): "curve_ne", (2, 8): "curve_se"}


def _jobs(scenic=False):
    """描くセル（行, 列）→ (名前, 坂の高さ)。ONLY のときは、その名前と南北の直線だけ。景観の運河（scenic）は斜めのセルでなく L 字のカーブのセル"""
    cells = {pos: name for pos, name in _CELLS.items() if not (scenic and name in _DIAG_CORNERS)}
    if scenic:
        cells.update(_CURVE_CELLS)
    jobs = {pos: (name, None) for pos, name in cells.items()}
    jobs.update({pos: (name, slope) for pos, (name, slope) in _slopes().items()})
    if ONLY:
        jobs = {k: v for k, v in jobs.items() if v[0] in ONLY + ("ns",)}
    return jobs


def _clip(poly, a, b, c):
    """凸の多角形 poly を半平面 a x + b y <= c で切る（Sutherland–Hodgman）"""
    out = []
    for i, p in enumerate(poly):
        q = poly[(i + 1) % len(poly)]
        fp, fq = a * p[0] + b * p[1] - c, a * q[0] + b * q[1] - c
        if fp <= 0:
            out.append(p)
        if (fp < 0 < fq) or (fq < 0 < fp):
            t = fp / (fp - fq)
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def canal_water_pieces(name, inset, pad=None):
    """水路の平面の形（凸の多角形の和）。inset はタイルの辺から縁までの距離（水面は CANAL_BANK、笠石の外の縁は CANAL_BANK − CANAL_COPING）"""
    half, reach = TILE / 2, TILE / 2 + (CANAL_PAD if pad is None else pad)
    if name in _DIAG_CORNERS:
        frame = [(-reach, -reach), (reach, -reach), (reach, reach), (-reach, reach)]
        out = []
        for dx, dy in _DIAG_CORNERS[name]:
            # 帯: inset < t < TILE − inset（t = dx·x + dy·y）。タイルの辺で、直線の腕と同じ幅になる
            poly = _clip(frame, -dx, -dy, -inset)
            poly = _clip(poly, dx, dy, TILE - inset)
            out.append(poly)
        return out
    w = half - inset
    out = [[(-w, -w), (w, -w), (w, w), (-w, w)]]
    for d in exits_of(name):
        ax, ay = _ARMS[d]
        if ax:
            x0, x1 = sorted((0.0, ax * reach))
            out.append([(x0, -w), (x1, -w), (x1, w), (x0, w)])
        else:
            y0, y1 = sorted((0.0, ay * reach))
            out.append([(-w, y0), (w, y0), (w, y1), (-w, y1)])
    return out


def _pieces(name, inset, half_plane=None, pad=None):
    """canal_water_pieces を、半平面 a x + b y <= c で切ったもの（閘門の上下の水面・壁を分ける）"""
    pieces = canal_water_pieces(name, inset, pad)
    if half_plane:
        pieces = [q for q in (_clip(p, *half_plane) for p in pieces) if len(q) >= 3]
    return pieces


def _prism(name, poly, z0, z1, mat):
    """多角形 poly（反時計回りでなくてもよい）を z0〜z1 に立てた柱"""
    n = len(poly)
    if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, poly[1:] + poly[:1])) < 0:
        poly = poly[::-1]
    verts = [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in poly]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh_object(name, verts, faces, mat)


def _joined(name, polys, z0, z1, mat):
    """凸の多角形の和を 1 つの形にする（重なりは boolean の UNION で消す）"""
    obs = [_prism(f"{name}{i}", p, z0, z1, mat) for i, p in enumerate(polys)]
    ob = obs[0]
    for o in obs[1:]:
        boolean(ob, o, "UNION")
        _remove(o)
    return ob


def _remove(ob):
    import bpy
    bpy.data.objects.remove(ob, do_unlink=True)


def _holdout():
    import bpy
    m = bpy.data.materials.get("canal_earth_holdout")
    if m is None:
        m = bpy.data.materials.new("canal_earth_holdout")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        ho = nt.nodes.new("ShaderNodeHoldout")
        nt.links.new(ho.outputs[0], out.inputs["Surface"])
    return m


def _shell(name, name_cell, outer_inset, z0, z1, mat, bank=CANAL_BANK, half_plane=None, pad=None):
    """水路の縁の帯（outer_inset の形から水面の形を抜いたもの）。half_plane=(a, b, c) なら a x + b y <= c の側だけ"""
    ob = _joined(name, _pieces(name_cell, outer_inset, half_plane, pad), z0, z1, mat)
    cut = _joined(name + "_cut", _pieces(name_cell, bank, half_plane, pad), z0 - 1.0, z1 + 1.0, mat)
    boolean(ob, cut)
    _remove(cut)
    return ob


def canal_build(name, slope, snow, st=ROAD_STYLE, slope_name=None):
    """運河 1 タイルの形。st は寸法（ROAD_STYLE・SCENIC_STYLE）。景観の坂（st["lock"] と slope_name）は閘門"""
    bank, cop, wz, wb = st["bank"], st["coping"], st["water_z"], st["wall_bottom"]
    pad = st["pad"]
    reach = TILE / 2 + pad
    water, wall, coping = _materials(st, snow)
    lock = bool(slope and st["lock"] and slope_name)
    if lock:
        return _lock_build(name, slope, slope_name, st, water, wall, coping, snow)
    obs = [_joined("canal_water", canal_water_pieces(name, bank - 0.05, pad), wb, wz, water)]
    obs.append(_shell("canal_wall", name, bank - cop, wb, 0.0, wall, bank, None, pad))
    obs.append(_shell("canal_coping", name, bank - cop, 0.0, CANAL_COPING_T, coping, bank, None, pad))
    if "culvert" in st and name in _ARMS and not slope:
        lintel = make_material(lambda: _revet_wall(f"canal_lintel_s{int(snow)}", st, top=_coping_rgb(st, snow)), "canal_coping_s")
        obs += _culvert(name, st, lintel)
    if not LAYOUT:
        obs.append(_earth(name, bank, wb, reach, water, pad, st.get("earth_eps", CANAL_EARTH_EPS)))
    if slope:
        for ob in obs:
            apply_slope(ob, slope)
    return obs


def _culvert(name, st, mat):
    """行き止まりのセル（name は つながる辺の 1 文字）の暗渠。閉じた側の辺に、材質 mat のまぐさ（幅 lintel、厚み thick）を付け、
    その下（水面から まぐさの下端まで）に暗い口の板を置く。口の前の面はまぐさと同じ位置で、水路の護岸の奥の面より少し手前に出す"""
    lintel, thick = st["culvert"]
    ax, ay = _ARMS[name]
    half = TILE / 2
    reach = half + st["pad"]
    edge = half - lintel  # 閉じた側の辺（u = −half）から lintel だけ内側の位置（u = −edge）
    wwidth = half - st["bank"]  # 水面の半幅
    dark = make_material(lambda: noisy_material("canal_culvert_dark", (0.01, 0.03, 0.04), (0.025, 0.06, 0.07), scale=30, rough=0.5), "canal_culvert_dark")

    def box(w, z0, z1, mat, nm):
        a, b = sorted((-ax * reach, -ax * edge)) if ax else sorted((-ay * reach, -ay * edge))
        poly = [(a, -w), (b, -w), (b, w), (a, w)] if ax else [(-w, a), (w, a), (w, b), (-w, b)]
        return _prism(nm, poly, z0, z1, mat)

    return [box(half - (st["bank"] - st["coping"]), -thick, CANAL_COPING_T, mat, "canal_culvert_lintel"),
            box(wwidth, st["wall_bottom"], -thick, dark, "canal_culvert_mouth")]


REVET_FACE, REVET_SHADE = 0.26, 0.14   # 笠石の前の面（2px）と、その下の影（1px）の高さ
COPING_LIT = 0.70  # 日の当たる上の面の明るさ（色に対する倍率。描いた絵の画素から測った）。笠石の縦の面をこの明るさで光らせる


def _coping_rgb(st, snow):
    return st["revet"]["coping_snow" if snow else "coping"]


def _course_h(st):
    """石の 1 段の高さ（笠石の前の面と影の下から水面までを、段の数で割る）"""
    return (-st["water_z"] - REVET_FACE - REVET_SHADE) / st["revet"]["course"][0]


def _revet_nodes(name):
    """護岸の材質の下ごしらえ。返すのは (材質, ノードの道具)。道具の z は坂を当てる前の高さ（坂に沿う）、level は坂を当てた後の高さ（水面に平行）"""
    import bpy
    from .concrete_parts import _Nodes
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m[SLOPE_DZ] = True
    N = _Nodes(m.node_tree)
    dz = m.node_tree.nodes.new("ShaderNodeAttribute")
    dz.attribute_name = SLOPE_DZ
    N.level = N.op("ADD", N.z, dz.outputs["Fac"])
    return m, N


def _revet_finish(m, base, glow, emit):
    """色 base と発光の色 glow（どちらも 3 つの値）・発光の強さ emit を材質につなぐ"""
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    for rgb, key in ((base, "Base Color"), (glow, "Emission Color")):
        c = nt.nodes.new("ShaderNodeCombineColor")
        for i, v in enumerate(rgb):
            nt.links.new(v, c.inputs[i])
        nt.links.new(c.outputs[0], bsdf.inputs[key])
    if hasattr(emit, "links"):
        nt.links.new(emit, bsdf.inputs["Emission Strength"])
    else:
        bsdf.inputs["Emission Strength"].default_value = emit
    bsdf.inputs["Roughness"].default_value = 0.9
    bsdf.inputs["Specular IOR Level"].default_value = 0.1
    return m


def _revet_wall(name, st, top=None):
    """護岸の壁: 上から、笠石の前の面・影・石の段。石は段ごとに半分ずらし、1 つずつ明るさを変える。水際の染みは石の段ごとに薄れる。
    笠石の前の面と影は坂に沿い、石の段と染みは水面に平行。
    top（色）を渡すと暗渠のまぐさ: 上を向いた面はその色で光らせず、水に触れないので染みは付けない"""
    import bpy
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    r = st["revet"]
    _, width, dark, tone = r["course"]
    ch = _course_h(st)
    m, N = _revet_nodes(name)
    t = N.op("DIVIDE", N.op("ADD", N.op("SUBTRACT", N.level, st["water_z"]), 10 * ch), ch)  # 水面から数えた段（10 は、水面より下でも負にしないため）
    row, up = N.op("FLOOR", t), N.mul(N.op("FRACT", t), ch)
    stone, near = N.cell(N.op("ADD", N.u, N.mul(N.op("MODULO", row, 2.0), width / 2)), width)
    tones = N.hash(stone, N.op("ADD", N.mul(row, 3.0), N.faces_x))
    rgb = N.scaled(r["col"],
                   N.op("ADD", 0.97, N.mul(N.step(N.noise(0.7, z=0.8), 0.35, 0.65), 0.06)),
                   N.op("ADD", 1 - tone, N.mul(tones, 2 * tone)),
                   N.dark(dark, N.op("MAXIMUM", N.op("LESS_THAN", up, 0.13), N.op("LESS_THAN", near, 0.08))),
                   N.dark(r["shade"], N.op("GREATER_THAN", N.z, -REVET_FACE - REVET_SHADE)))
    if top is None:
        stain, height, k = st["waterline"]
        h = N.op("ADD", N.mul(N.op("SUBTRACT", row, 10.0), ch), ch / 3)
        rgb = N.pick(rgb, N.scaled(stain), N.mul(N.step(h, height, 0.0), k))
    rgb = N.pick(rgb, N.scaled(r["face"]), N.op("GREATER_THAN", N.z, -REVET_FACE))
    if top is None:
        return _revet_finish(m, rgb, rgb, r["emit"])
    rgb = N.pick(rgb, N.scaled(top), N.up)
    return _revet_finish(m, rgb, rgb, N.mul(N.op("SUBTRACT", 1.0, N.up), r["emit"]))


def _revet_coping(name, rgb):
    """笠石。縦の面（高さ 0.03 = 0.2px）は、光を受けずに上の面と同じ明るさで光らせる（陰の色だと、手前の岸の外の面が地面との境の画素に 1 つおきに混ざって点線に見える）"""
    import bpy
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, N = _revet_nodes(name)
    return _revet_finish(m, N.scaled(rgb, N.up), N.scaled(rgb, COPING_LIT), N.op("SUBTRACT", 1.0, N.up))


def _materials(st, snow):
    """水面・壁・笠石の材質。景観の運河（revet がある）は石積みの護岸。
    water_col（(暗い色, 明るい色, ノイズの段の位置)）があれば、水面はその色（AMI の水路の踏切の下地。canal_sheet の water）"""
    if "water_col" in st:
        lo, hi, ramp = st["water_col"]
        water = make_material(lambda: noisy_material("canal_water_c", lo, hi, scale=30, rough=0.35, ramp=ramp), "canal_water_c")
    else:
        water = make_material(_M_WATER, "canal_water")
    if "revet" in st:
        return (water, make_material(lambda: _revet_wall("canal_wall_s", st), "canal_wall_s"),
                make_material(lambda: _revet_coping(f"canal_coping_s{int(snow)}", _coping_rgb(st, snow)), "canal_coping_s"))
    return water, make_material(_M_WALL, "canal_wall"), make_material(_SNOW if snow else _M_COPING, "canal_coping")


def _earth(name, bank, wb, reach, water, pad=CANAL_PAD, eps=CANAL_EARTH_EPS):
    """地面（holdout）。水路の形に抜く"""
    earth = _prism("canal_earth", [(-reach, -reach), (reach, -reach), (reach, reach), (-reach, reach)],
                   wb - 0.5, 0.0, _holdout())
    cut = _joined("canal_earth_cut", canal_water_pieces(name, bank + eps, pad), wb - 1.0, 1.0, water)
    boolean(earth, cut)
    _remove(cut)
    return earth


# ---------------------------------------------------------------- 閘門（景観の運河の坂。#1169）
# 部品の座標: u = 上りの向き（−5 が下の辺、+5 が上の辺）、v = 横（+ が手前の岸）、z = 高さ
LOCK_JOINT = 0.055       # 目地の太さ
LOCK_COURSE_MIN = 0.3    # 石積みの左右の端と上の端からこの距離までには目地を引かない（細い切れ端の石を作らない）
LOCK_RAIL = 0.14         # 手すりの太さ（これより細いと、地面の上に出た所で消える）
LOCK_OUT = {-1: 4.95, 1: 4.985}  # 岸の部品の外の面（v。奥・手前）。手前は壁に張った板（4.95〜4.96）と目地より外に出して、面を重ねない
LOCK_START = -1.4        # 手前の岸の壁・石積みが始まる所（u）
LOCK_EDGE = 0.2          # 手前の岸の縁を坂の面より下へ延ばす量（坂の地面の縁の草が 1 画素おきに見えるのをふさぐ）
LOCK_SKIRT = 0.95        # 二段で手前へ上る向きの、手前の岸の壁を坂の面より下へ延ばす量（約 7px。船の絵は坂でも傾かないので、船首が坂の面より下に見える。それを隠す）
LOCK_SKIRT_END = 1.2     # LOCK_SKIRT の範囲を、坂の上端からこの距離だけ手前で止める
LOCK_LIP = 0.015         # 目地・雪などを面から浮かせる量
_M_LOCK_CONC = lambda: noisy_material("canal_lock_conc", (0.70, 0.70, 0.67), (0.79, 0.79, 0.76), scale=40, rough=0.9, emit=0.16)
_M_LOCK_TOP = ("canal_lock_top", (0.88, 0.88, 0.85), 0.9, 0.0, 0.12)  # 上の面（側面より明るくして、角を読めるようにする）
_M_LOCK_JOINT = ("canal_lock_joint", tuple(c * 0.66 for c in SCENIC_STYLE["revet"]["col"]), 0.9, 0.0, SCENIC_STYLE["revet"]["emit"])
# 台座・敷居・手前の壁の板。色と発光は護岸の壁（SCENIC_STYLE の revet）に合わせる
_M_LOCK_MASONRY = lambda: noisy_material("canal_lock_masonry", *(tuple(c * k for c in SCENIC_STYLE["revet"]["col"]) for k in (0.95, 1.05)), scale=40, rough=0.9,
                                         emit=SCENIC_STYLE["revet"]["emit"])
_M_LOCK_DARK = ("canal_lock_dark", (0.07, 0.08, 0.09), 0.8)
_M_LOCK_RAIL = ("canal_lock_rail", (0.20, 0.22, 0.24), 0.7)
_M_LOCK_LID = ("canal_lock_lid", (0.50, 0.51, 0.50), 0.8)  # 巻き上げ機の上蓋
_M_LOCK_SNOW = ("canal_lock_snow", (0.95, 0.94, 0.97), 0.9, 0.0, 0.22)  # 笠石の雪（_SNOW）より少し明るくして、梁の側面のコンクリートと見分ける
LOCK_SNOW_BEAM, LOCK_SNOW_HOIST, LOCK_SNOW_RAIL = 0.2, 0.1, 0.07  # 雪の厚み（梁・巻き上げ機・手すり）。ほかの上の面は 0.05
_LOCK_DOOR = ((0.40, 0.13, 0.08), (0.22, 0.07, 0.045))  # 扉の色（面, 桁）。赤さび色


# 部品の材質に重ねる汚れ・陰の帯（_stained の bands。重ねる順）。精細化のラウンド 1 で選んだ組（#1169。値は docs/reference/refine-picks.md）
_LOCK_STAIN = {
    "door": (
        {"col": (0.10, 0.035, 0.02), "k": 0.60, "z": ("door_top", -0.5, -2.4), "noise": (2.6, 0.12, 0.50, 0.58, 3.0)},   # さび垂れ（暗い筋）
        {"col": (0.60, 0.25, 0.08), "k": 0.50, "z": ("door_top", -0.6, -2.8), "noise": (2.9, 0.12, 0.52, 0.60, 11.0)},   # さび垂れ（明るい筋）
        {"col": (0.035, 0.05, 0.05), "k": 0.88, "z": ("water_lo", 0.55, 0.72)},                                          # 水際の濡れた帯
    ),
    "masonry": (
        {"col": (0.42, 0.17, 0.06), "k": 0.30, "z": ("sill", 0.0, -1.6), "vmax": 3.94, "noise": (2.4, 0.12, 0.48, 0.56, 7.0)},  # 敷居へ垂れたさび
        {"col": SCENIC_STYLE["waterline"][0], "k": SCENIC_STYLE["waterline"][2], "z": ("water", 0.0, SCENIC_STYLE["waterline"][1]), "vmax": 4.9},  # 水際の染み（護岸の壁と同じ色・高さ・強さ）
        {"col": (0.035, 0.05, 0.05), "k": 0.88, "z": ("water", 0.55, 0.72), "vmax": 4.9},  # 水際の濡れた帯
    ),
    "water": ({"col": (0.01, 0.02, 0.04), "k": 0.60, "u": (-0.75, -1.3)},),               # 扉の足元の水面の陰
    "pillar": ({"col": (0.10, 0.11, 0.13), "k": 0.70, "z": ("beam", -0.35, -0.75)},),     # 梁の下の影
    "beam": ({"col": (0.10, 0.11, 0.13), "k": 0.55, "z": ("beam", 0.10, 0.18)},),         # 梁の下の縁の影
}


def _stained(mat, name, bands, p):
    """材質 mat の複製に、帯 bands を順に重ねる。位置は世界座標から部品の座標（u・v・z。_LockParts）に直して決める。band は辞書:
      col, k   … 重ねる色と強さ（一番濃い所の混ぜる割合）
      z        … (基準, a, b): 基準 + a で濃さ 1、基準 + b で 0。基準は p.levels の名前か "water"（u の側の水面）
      u        … (a, b): u = a で濃さ 1、u = b で 0
      noise    … (細かさ, 縦の細かさ, 下, 上, ずらし): ノイズが下で 0、上で 1。縦の細かさを小さくすると縦の筋になる
      vmax     … |v| がこれより大きい所には重ねない（4.9 で岸の外の面、3.94 で両岸の台座を外す）"""
    import bpy
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = mat.copy()
    m.name = name
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]

    def math(op, x, y):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for sock, val in zip(n.inputs, (x, y)):
            if hasattr(val, "links"):
                nt.links.new(val, sock)
            else:
                sock.default_value = val
        return n.outputs[0]

    def ramp(value, a, b):
        """value が a で 1、b で 0"""
        n = nt.nodes.new("ShaderNodeMapRange")
        n.clamp = True
        nt.links.new(value, n.inputs["Value"])
        for key, val in (("From Min", a), ("From Max", b), ("To Min", 1.0), ("To Max", 0.0)):
            n.inputs[key].default_value = val
        return n.outputs["Result"]

    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs["Vector"])
    x, y, z = sep.outputs
    u = math("ADD", math("MULTIPLY", x, p.a), math("MULTIPLY", y, p.b))
    v = math("ADD", math("MULTIPLY", x, p.near[0]), math("MULTIPLY", y, p.near[1]))
    upper = math("GREATER_THAN", u, 0.0)
    link = bsdf.inputs["Base Color"].links
    color = link[0].from_socket if link else None
    for band in bands:
        fac = band["k"]
        if "z" in band:
            ref, a, b = band["z"]
            if ref == "water":
                h = math("SUBTRACT", z, math("ADD", math("MULTIPLY", upper, p.top), p.levels["water_lo"]))
            else:
                h = math("SUBTRACT", z, p.levels[ref])
            fac = math("MULTIPLY", ramp(h, a, b), fac)
        if "u" in band:
            fac = math("MULTIPLY", ramp(u, *band["u"]), fac)
        if "noise" in band:
            scale, scale_z, lo, hi, shift = band["noise"]
            comb = nt.nodes.new("ShaderNodeCombineXYZ")
            for sock, val, k in zip(comb.inputs, (x, y, z), (scale, scale, scale_z)):
                nt.links.new(math("ADD", math("MULTIPLY", val, k * SCALE if val is not z else k), shift), sock)
            tex = nt.nodes.new("ShaderNodeTexNoise")
            tex.inputs["Scale"].default_value = 1.0
            tex.inputs["Detail"].default_value = 1.0
            nt.links.new(comb.outputs[0], tex.inputs["Vector"])
            fac = math("MULTIPLY", ramp(tex.outputs["Fac"], hi, lo), fac)
        if "vmax" in band:
            fac = math("MULTIPLY", math("LESS_THAN", math("ABSOLUTE", v, 0.0), band["vmax"]), fac)
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        col = {i.identifier: i for i in mix.inputs}
        if hasattr(fac, "links"):
            nt.links.new(fac, col["Factor_Float"])
        else:
            col["Factor_Float"].default_value = fac
        if color is None:
            col["A_Color"].default_value = bsdf.inputs["Base Color"].default_value
        else:
            nt.links.new(color, col["A_Color"])
        col["B_Color"].default_value = (*band["col"], 1)
        color = next(o for o in mix.outputs if o.identifier == "Result_Color")
    nt.links.new(color, bsdf.inputs["Base Color"])
    if bsdf.inputs["Emission Strength"].default_value > 0:
        nt.links.new(color, bsdf.inputs["Emission Color"])
    return m


class _LockParts:
    """閘門の部品を (u, v, z) で置く入れ物。front は手前の絵にも描く部品、front_only は手前の絵の範囲を決めるためだけの部品（奥の絵には描かない）"""

    def __init__(self, direction, snow, name="", top=0.0, levels=None):
        self.a, self.b = direction
        self.name, self.top, self.levels = name, top, levels or {}
        self.near = (1, 0) if self.b else (0, -1)  # カメラは南東
        self.snow = snow
        self.obs = []

    def mat(self, spec, name, role):
        """部品の材質。role の汚れ（_LOCK_STAIN）を重ねる"""
        return self.stain(make_material(spec, name), name, role)

    def stain(self, mat, name, role):
        return mat if LAYOUT else _stained(mat, f"{name}_{role}_{self.name}", _LOCK_STAIN[role], self)

    def snow_mat(self):
        return make_material(_M_LOCK_SNOW, "snow")

    def _add(self, ob, front, front_only):
        ob["lock_front"] = int(front or front_only)
        ob["lock_front_only"] = int(front_only)
        self.obs.append(ob)
        return ob

    def xy(self, u, v):
        return (u * self.a + v * self.near[0], u * self.b + v * self.near[1])

    def box(self, u, v, z, mat, name, front=False, front_only=False, cap=False, snow_t=0.05):
        """u・v・z はそれぞれ (下, 上)。cap は上の面の色: True は明るいコンクリート、"snow" は夏は元の材質のまま。雪の絵ではどちらも厚み snow_t の雪を載せる"""
        poly = [self.xy(u[0], v[0]), self.xy(u[1], v[0]), self.xy(u[1], v[1]), self.xy(u[0], v[1])]
        self._add(_prism(name, poly, z[0], z[1], mat), front, front_only)
        if cap and (self.snow or cap != "snow"):
            e = LOCK_LIP
            top_mat = self.snow_mat() if self.snow else make_material(_M_LOCK_TOP, "canal_lock_top")
            self.box((u[0] - e, u[1] + e), (v[0] - e, v[1] + e), (z[1] - 0.04, z[1] + (snow_t if self.snow else 0.02)), top_mat, name + "_top", front)

    def wedge(self, uz, v, mat, name, front=False, across=False):
        """(u, z) の多角形 uz を v の間に延ばした形（斜めの擁壁）。across なら (v, z) の多角形を u の間に延ばす"""
        n = len(uz)
        verts = [(*(self.xy(w, u) if across else self.xy(u, w)), z) for w in v for u, z in uz]
        faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(k, k + n, (k + 1) % n + n, (k + 1) % n) for k in range(n)]
        ob = mesh_object(name, verts, faces, mat)
        recalc_normals(ob)
        self._add(ob, front, False)

    def masonry(self, u, v, z, name, front=False, cap=True, bay=1.75):
        """石積みの塊。目地は面より少し大きい薄い板で、上の面には出さない。横の目地は上の水面の側の護岸の石の段（_revet_wall）とほぼ同じ高さで、縦の目地は段ごとに半分ずらす。
        水際の帯（_LOCK_STAIN）は目地にも掛ける"""
        self.box(u, v, z, self.mat(_M_LOCK_MASONRY, "canal_lock_masonry", "masonry"), name, front, cap=cap)
        joint, e, h = self.mat(_M_LOCK_JOINT, "canal_lock_joint", "masonry"), LOCK_LIP, LOCK_JOINT / 2
        ue, ve = (u[0] - e, u[1] + e), (v[0] - e, v[1] + e)
        course = _course_h(SCENIC_STYLE)
        step = (u[1] - u[0]) / max(1, round((u[1] - u[0]) / bay))
        zj, row = self.top - REVET_FACE - REVET_SHADE, 0
        while zj > z[1] - LOCK_COURSE_MIN:
            zj, row = zj - course, row + 1
        upper = z[1] - 0.12
        while upper > z[0]:
            lower = max(zj, z[0])
            if zj > z[0]:
                self.box(ue, ve, (zj - h, zj + h), joint, name + "_joint", front)
            uj = u[0] + step * (0.5 if row % 2 else 1.0)
            while uj < u[1] - LOCK_COURSE_MIN and step < u[1] - u[0]:
                self.box((uj - h, uj + h), ve, (lower, upper), joint, name + "_joint", front)
                uj += step
            upper, zj, row = lower, zj - course, row + 1

    def railing(self, pts, z, height=0.8, front=False, step=1.3):
        """折れ線 pts（(u, v)。軸に平行な辺だけ）に沿う手すり"""
        mat, h = make_material(_M_LOCK_RAIL, "canal_lock_rail"), LOCK_RAIL / 2
        for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
            us, vs = sorted((u0, u1)), sorted((v0, v1))
            self.box((us[0] - h, us[1] + h), (vs[0] - h, vs[1] + h), (z + height - 2 * h, z + height), mat, "canal_lock_rail", front)
            if self.snow:
                self.box((us[0] - h, us[1] + h), (vs[0] - h, vs[1] + h), (z + height, z + height + LOCK_SNOW_RAIL), self.snow_mat(), "canal_lock_rail_snow", front)
            count = max(1, round((us[1] - us[0] + vs[1] - vs[0]) / step))
            for k in range(count + 1):
                u, v = u0 + (u1 - u0) * k / count, v0 + (v1 - v0) * k / count
                self.box((u - h, u + h), (v - h, v + h), (z, z + height), mat, "canal_lock_post", front)

    def door(self, half_v, z, pitch=0.8):
        """鋼の扉（奥の絵）。両面に横の桁"""
        face, rib = _LOCK_DOOR
        m_face = self.mat(("canal_lock_door", face, 0.7), "canal_lock_door", "door")
        m_rib = self.mat(("canal_lock_rib", rib, 0.7), "canal_lock_rib", "door")
        self.box((-0.2, 0.2), (-half_v, half_v), z, m_face, "canal_lock_door")
        zr = z[1] - pitch
        while zr > z[0]:
            self.box((-0.24, 0.24), (-half_v, half_v), (zr - 0.06, zr + 0.06), m_rib, "canal_lock_rib")
            zr -= pitch
        self.box((-0.27, 0.27), (-half_v, half_v), (z[1] - 0.05, z[1] + 0.08), make_material(_M_LOCK_CONC, "canal_lock_conc"), "canal_lock_door_top", cap=True)


LOCK_BEAM_H = 3.7            # 閘門の梁の上の面の高さ（上の水面の段 top からの高さ）


def _lock_hoist(p, zt):
    """巻き上げ機: 梁の上 zt に、上蓋のある箱と、手すりより高い大きな車輪を並べる"""
    p.box((-0.4, 0.4), (-1.6, 0.1), (zt, zt + 1.05), make_material(("canal_lock_door", _LOCK_DOOR[0], 0.7), "canal_lock_door"), "canal_lock_hoist", front=True)
    p.box((-0.5, 0.5), (-1.72, 0.22), (zt + 1.05, zt + 1.25), make_material(_M_LOCK_LID, "canal_lock_lid"), "canal_lock_hoist_lid", front=True, cap="snow",
          snow_t=LOCK_SNOW_HOIST)
    rim, hub = make_material(_M_LOCK_RAIL, "canal_lock_rail"), make_material(_M_LOCK_TOP, "canal_lock_top")
    for radius, u, mat in ((0.8, 0.14, rim), (0.52, 0.17, hub), (0.2, 0.22, rim)):  # 縁・円板・軸
        ring = [(1.05 + radius * np.cos(t), zt + 0.82 + radius * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 12, endpoint=False)]
        for s in (-1, 1):  # 両側の面（どちらの面が見えるかは向きで変わる）
            p.wedge(ring, (0.0, s * u), mat, "canal_lock_wheel", front=True, across=True)


def _lock_gate(p, top, wz, wb, n):
    """閘門の部品（#1169 で選んだ形）: 細めの門枠と赤さび色の昇降扉、足元の石積みの台、梁の上の点検の通路（手すり）と巻き上げ機。二段は扉の下をコンクリートの敷居にする"""
    conc = make_material(_M_LOCK_CONC, "canal_lock_conc")
    pillar, beam = p.stain(conc, "canal_lock_conc", "pillar"), p.stain(conc, "canal_lock_conc", "beam")
    out, inn, w = LOCK_OUT, 4.1, 0.45
    zt = top + LOCK_BEAM_H
    for sgn in (-1, 1):
        v, front = tuple(sorted((sgn * inn, sgn * out[sgn]))), sgn > 0
        p.masonry((-1.4, 1.4), tuple(sorted((sgn * (inn - 0.15), sgn * out[sgn]))), (wb, top + 0.15), "canal_lock_base", front)
        p.box((-w, w), v, (top, zt), pillar, "canal_lock_pillar", front)
    p.box((-w - 0.15, w + 0.15), (-out[-1], out[1]), (zt - 0.5, zt), beam, "canal_lock_beam", front=True, cap=True, snow_t=LOCK_SNOW_BEAM)
    if p.snow:  # 梁の縁から垂れた雪（不ぞろいの塊）
        for u in ((-w - 0.2, -w - 0.12), (w + 0.12, w + 0.2)):
            for v, half_v, drop in ((-4.2, 0.35, 0.2), (-2.4, 0.25, 0.14), (-0.6, 0.4, 0.22), (1.7, 0.3, 0.16), (3.3, 0.4, 0.2)):
                p.box(u, (v - half_v, v + half_v), (zt - drop, zt + 0.12), p.snow_mat(), "canal_lock_beam_snow", front=True)
    p.railing([(-w, -4.8), (-w, 4.8)], zt, 0.75, front=True, step=2.0)
    p.railing([(w, -4.8), (w, 4.8)], zt, 0.75, front=True, step=2.0)
    _lock_hoist(p, zt)
    p.box((-0.2, 0.2), (-inn - 0.01, -inn + 0.03), (top + wz, zt - 0.5), make_material(_M_LOCK_DARK, "canal_lock_dark"), "canal_lock_slot")
    door_top = p.levels["door_top"]
    if n == 2:
        sill = p.levels["sill"]
        p.masonry((-0.6, 0.6), (-inn + 0.15, inn - 0.15), (wb, sill), "canal_lock_sill")
    p.door(inn - 0.15, (wb if n == 1 else sill, door_top))


def _lock_side(name):
    """坂の名前（up12・up2_9 など）→ 上る向きの (a, b)（_LOCK_DIR）"""
    return _LOCK_DIR[name.split("_")[-1] if name.startswith("up2_") else name[2:]]


def _lock_build(name, slope, slope_name, st, water, wall, coping, snow=False):
    """景観の運河の坂（閘門）。下半分は地面に沿う運河、上半分は 1 段（急坂は 2 段）上の平らな水面と、上の縁の高さの平らな壁。
    境に扉を立て、両岸に柱などを置く（_lock_gate）。船が通る水面は扉で分かれる（絵だけ。経路は way がつなぐ）。
    st の pad が 0 なら、水路をタイルの辺で切る（_lock_cell の、地面より上に出る分の絵）。地面はいつも辺の外まで置く"""
    bank, cop, wz, wb = st["bank"], st["coping"], st["water_z"], st["wall_bottom"]
    n = 2 if slope_name.startswith("up2_") else 1
    a, b = _lock_side(slope_name)
    top = n * H
    lo, hi = (a, b, -LOCK_GATE), (-a, -b, -LOCK_GATE)  # u <= −扉 / u >= 扉（u = a x + b y）
    outer = bank - cop
    pad = st["pad"]
    door_top = top + wz + 0.4
    levels = {"water_lo": wz, "door_top": door_top, "sill": door_top - 2.4, "beam": top + LOCK_BEAM_H - 0.5}  # 汚れの帯の基準の高さ（_stained）
    p = _LockParts((a, b), snow, slope_name, top, levels)
    water_lo = p.stain(water, "canal_water", "water")
    obs = [_joined("canal_water_lo", _pieces(name, bank - 0.05, lo, pad), wb, wz, water_lo),
           _joined("canal_water_hi", _pieces(name, bank - 0.05, hi, pad), wb + top, wz + top, water)]
    # 下半分の壁・笠石は地面に沿って傾ける。水面は傾けず平らなので、壁の下端は傾けても水面より下に残るよう top だけ深く取る（レビューの指摘）
    lo_obs = [_shell("canal_wall_lo", name, outer, wb - top, 0.0, wall, bank, lo, pad),
              _shell("canal_coping_lo", name, outer, 0.0, CANAL_COPING_T, coping, bank, lo, pad)]
    for ob in lo_obs:
        apply_slope(ob, slope)
    obs += lo_obs
    # 上半分の壁・笠石は、上の縁の高さで平ら
    # 水際の染みと石の段（_revet_wall。物の座標の高さで付く）が上の水面に付くよう、物の原点を上の縁の高さに置く
    wall_hi = _shell("canal_wall_hi", name, outer, wb - top, 0.0, wall, bank, hi, pad)
    wall_hi.location.z = top
    obs.append(wall_hi)
    obs.append(_shell("canal_coping_hi", name, outer, top, top + CANAL_COPING_T, coping, bank, hi, pad))
    for ob in obs[2:]:  # 岸の壁と笠石（_lock_sun）
        ob["lock_no_shadow"] = 1
    # 手前の岸の、地面より上に出た壁の外の面: 石積みの板を張る
    p.masonry((-LOCK_GATE, TILE / 2), (TILE / 2 - outer, TILE / 2 - outer + 0.01), (0.0, top - 0.02), "canal_lock_facing", front=True, cap=False)
    p.box((-LOCK_GATE, TILE / 2), (TILE / 2 - bank, TILE / 2 - outer), (0.0, top + CANAL_COPING_T), coping, "canal_lock_near_wall", front_only=True)
    # 手前の岸の縁（下半分）。坂の面より下は、地面（holdout）を同じだけ抜いて見せる（skirts）
    edge_mat = make_material((f"canal_lock_edge_s{int(snow)}", _coping_rgb(st, snow), 0.9), "canal_coping_s")  # 広い縦の面が見えるので、縦の面を光らせる笠石の材質は使わない
    start, zs = LOCK_START, lambda u: top * (u / TILE + 0.5)
    half = TILE / 2
    p.wedge([(-half, -LOCK_EDGE), (start, zs(start) - LOCK_EDGE), (start, zs(start)), (-half, 0.0)], (half - outer, half + 0.03),
            edge_mat, "canal_lock_edge")
    to_camera = (a - b) > 0  # 手前（南・東）へ上る
    end = half - LOCK_SKIRT_END  # 上端の手前で止める。端まで延ばすと、横が坂の上と同じ高さのとき、先が隣の草に三角に出る
    skirts = [(-half, start, LOCK_EDGE), (start, end, LOCK_SKIRT if n == 2 and to_camera else LOCK_EDGE),
              (end, half + SCENIC_STYLE["pad"], LOCK_EDGE)]
    _lock_gate(p, top, wz, wb, n)
    obs += p.obs
    if not LAYOUT:
        cuts = [] if pad else [([p.xy(u0, half - outer - 0.01), p.xy(u1, half - outer - 0.01), p.xy(u1, half + 4), p.xy(u0, half + 4)], d) for u0, u1, d in skirts]
        obs.append(_earth_sheared(name, bank, wb, slope, water, SCENIC_STYLE["pad"], st.get("earth_eps", CANAL_EARTH_EPS), cuts))
    return obs


LOCK_RISE = 96 * SCALE       # 閘門の部品が、地面の持ち分より上へ出てよい高さ（画素）
LOCK_ALPHA = 128             # 地面より上に出た所の縁（これ以上覆われた画素だけ残す）
LOCK_FRONT_ALPHA = 160       # 手前の絵の縁


@contextlib.contextmanager
def _lock_sun(obs):
    """岸の壁・笠石（印 lock_no_shadow）に、門や上の壁の影を落とさない。日の当たる側の岸で、影の帯が壁をまだらにし、
    隣の平らなタイルの壁（影が無い）との境で途切れて見えたため（#1169。#161 から残っていた坂の側面のまだら）。
    太陽を 2 つに分ける: 元の太陽はほかの部品だけを照らし、写した太陽は岸の壁だけを影なしで照らす。描いた後に元へ戻す"""
    import bpy
    sun = bpy.data.objects["sun"]
    marked = [ob for ob in obs if ob.get("lock_no_shadow")]
    plain = bpy.data.objects.new("sun_no_shadow", sun.data.copy())
    plain.matrix_world = sun.matrix_world.copy()
    plain.data.use_shadow = False
    bpy.context.scene.collection.objects.link(plain)
    cols = []
    for light, members in ((sun, [ob for ob in obs if ob not in marked]), (plain, marked)):
        col = bpy.data.collections.new("lock_light")
        for ob in members:
            col.objects.link(ob)
        light.light_linking.receiver_collection = col
        cols.append(col)
    try:
        yield
    finally:
        sun.light_linking.receiver_collection = None
        light_data = plain.data
        bpy.data.objects.remove(plain, do_unlink=True)
        bpy.data.lights.remove(light_data)
        for col in cols:
            bpy.data.collections.remove(col)


LOCK_FADE = (0.3, 2.6)  # 門の影を消す範囲: タイルの辺（地面の高さで測る）からこの距離までに、影なし → 影あり


def _fade_gate_shadow(img, low, high, name, slope):
    """門・上の段の影を、タイルの辺に近い水面で薄めて消す（low・high は、下・上の辺に合わせて門の影を落とさずに描いた絵）。
    隣の平らなタイルの水面には門の影が無い。本体（grund.cc の display_obj_all）は、坂のタイルを描いた後に、手前の隣の絵を坂のタイルの範囲に切って重ねるので、
    影が辺をまたぐと、隣の絵の上端の 1 行が影の中の明るい線に見えた（#1169）。水面の画素だけを替える（色で見分ける。青が赤より強い）"""
    a, b = _lock_side(name)
    yy, xx = np.mgrid[0:CELL, 0:CELL] + 0.5
    near, far = LOCK_FADE
    out = img.astype(np.float32)
    for sign, plain in ((-1, low), (1, high)):
        z = slope(sign * a * TILE / 2, sign * b * TILE / 2)
        # 画素 → 高さ z の面の上の点（x + y と x − y）
        s, d = (xx - CELL / 2) * TILE / (64 * SCALE), (yy - ROAD_CY + z * 16 * SCALE / H) * TILE / (32 * SCALE)
        u = a * (s + d) / 2 + b * (s - d) / 2
        w = np.clip((TILE / 2 - sign * u - near) / (far - near), 0, 1)[..., None]
        water = (plain[..., 2] > 1.25 * plain[..., 0]) & (plain[..., 3] >= ALPHA_THRESHOLD)
        out[water, :3] = (out[..., :3] * w + plain[..., :3] * (1 - w))[water]
    return (out + 0.5).astype(np.uint8)


def _lock_cell(cname, name, slope, snow, st):
    """閘門の 1 セル。返すのは (奥の絵, 手前の絵) のパス。
    - 地面の持ち分（_own_mask）の中: 水路を辺の外へ延ばした形で描く（平らなセルと同じ。隣と切れ目なくつながる）
    - 持ち分より上: 水路を辺で切った形で描き、地面より上に出た物（壁・柱・梁・巻き上げ機）だけを足す。建物と同じく奥のタイルの絵の上に出る
    - 手前の絵: 手前の岸の壁・柱・梁の見えている画素を、奥の絵から写す（奥の絵にも同じ物を残すので、2 枚を重ねても縁に隙間が出ない）"""
    def shoot(suffix, pad, keep, variants=()):
        """1 枚描く。variants は (名前, 影を落とさない部品の条件) で、同じ形をその影なしでも描き、全部の絵を並べて返す"""
        clear_models()
        obs = canal_build(name, slope, snow, dict(st, pad=pad), name)
        for ob in obs:
            ob.hide_render = not keep(ob)
        out = []
        with _lock_sun(obs):
            for sfx, no_cast in (("", lambda ob: False), *variants):
                for ob in obs:
                    ob.visible_shadow = not no_cast(ob)
                out.append(load_rgba8(render_cell(cname + suffix + sfx)).copy())
        return out if variants else out[0]

    in_back = lambda ob: not ob.get("lock_front_only")
    # 東西の向きの平らなタイルは、岸と地面の影も水面に落ちない（南北は奥の岸の影が落ちるので、岸の影は残す）
    ew = _lock_side(name)[0] != 0
    gate = lambda ob: "lock_front" in ob or ob.name.startswith("canal_water_hi") or (ew and (bool(ob.get("lock_no_shadow")) or ob.name.startswith("canal_earth")))
    img, low, high = shoot("", st["pad"], in_back, (("_low", lambda ob: gate(ob) or ob.name.startswith(("canal_wall_hi", "canal_coping_hi"))), ("_high", gate)))
    img = _fade_gate_shadow(img, low, high, name, slope)
    own = _own_mask(slope, SCENIC_DEPTH_PX)
    above = spread_rows(own, up=LOCK_RISE) & ~own
    tall = shoot("_tall", 0.0, in_back)
    img[~own] = 0
    # 持ち分の中で足すのは、手前の岸の坂の面より下へ延ばした分（LOCK_EDGE・LOCK_SKIRT）
    sel = (above | (own & (img[..., 3] < ALPHA_THRESHOLD))) & (tall[..., 3] >= LOCK_ALPHA)
    img[sel] = tall[sel]
    img[sel, 3] = 255
    near = shoot("_near", 0.0, lambda ob: ob.get("lock_front") or ob.name.startswith("canal_earth"))
    front = img.copy()
    front[(near[..., 3] < LOCK_FRONT_ALPHA) | (img[..., 3] < ALPHA_THRESHOLD)] = 0
    paths = [os.path.join(_s.WORK, cname + s) for s in ("_full.png", "_front.png")]
    for path, im in zip(paths, (img, front)):
        save_rgba(path, im)
    return paths


def _earth_sheared(name, bank, wb, slope, water, pad=CANAL_PAD, eps=CANAL_EARTH_EPS, cuts=()):
    """傾けた地面（holdout）。坂の面に沿い、水路の形に抜く。cuts は (平面の多角形, 深さ) で、そこの地面を坂の面から深さだけ下げる"""
    reach = TILE / 2 + pad
    ob = _earth(name, bank, wb, reach, water, pad, eps)
    for poly, depth in cuts:
        cut = _prism("canal_earth_skirt", poly, -depth, 1.0, water)
        boolean(ob, cut)
        _remove(cut)
    apply_slope(ob, slope)
    return ob


def _own_mask(slope, depth_px=0):
    """持ち分: 道路と同じ菱形（ROAD_CY）を上へ SCALE 行（pak128 は 1 行）広げる（笠石の厚み）。depth_px > 0 のとき（景観の運河。水面が深い）は、
    菱形を depth_px だけ下へずらした分も足す: つながる辺の向こうの水面は、深いぶん手前のタイルの菱形の上の端へはみ出して見えるため
    （足さないと、タイルのつなぎ目に地面の帯が出る）"""
    m = _ground_mask(slope, None, ROAD_CY)
    m = spread_rows(m, up=SCALE)  # 笠石の厚み 1 行は画素の値（pak の大きさに比例。#261 の D）
    return spread_rows(m, down=depth_px)  # 上へ広げた分も一緒に下へ広げる


def canal_sheet(sheet, label="C", style="road", variant="road", water=None):
    """運河の way のシート。夏の絵は行 0〜3、雪の絵（笠石に雪）は行 CANAL_SNOW_ROWS 下。景観の運河（scenic）は坂の閘門に手前の絵があり、
    手前の絵を持つ way の並び（夏の奥・手前、雪の奥・手前の 4 行ずつ。手前は坂のセルだけ）。アイコン（0,0）・カーソル（0,1。南北の直線）は
    仮の絵（AMI のアイコンは描かず、icons.py が書く）。water は水面の色（(暗い色, 明るい色, ノイズの段の位置)。None は WATER_LO・WATER_HI）"""
    set_anchor(ROAD_CY)  # 道路と同じ（dat のオフセット -64,-32）
    st = CANAL_STYLES[variant]  # "scenic" は景観の運河（#161）
    if water is not None:
        st = dict(st, water_col=water)
    snow_rows = canal_snow_rows(st["lock"])
    cells = {}
    for is_snow, dr in ((False, 0), (True, snow_rows)):
        for (r, c), (name, slope) in _jobs(variant == "scenic").items():
            cname = f"{sheet}_{'snow_' if is_snow else ''}{name}"
            if slope and st["lock"]:
                cells[(r + dr, c)], cells[(r + dr + WAY_FRONT_ROW, c)] = _lock_cell(cname, name, slope, is_snow, st)
                continue
            clear_models()
            canal_build(name, slope, is_snow, st, name)
            cells[(r + dr, c)] = render_cell(cname)
            save_own_mask(os.path.join(_s.WORK, cname + "_own.png"), _own_mask(slope, SCENIC_DEPTH_PX if variant == "scenic" else 0))
    clear_models()
    canal_build("ns", None, False, st)
    cells[(0, 0)] = _s.render_icon(sheet + "_icon", 0.5, shift=(-0.14, 0.2), label=label, style=style)
    cells[(0, 1)] = cells[(0, 2)]
    make_sheet(cells, 2 * snow_rows, 10, os.path.join(_s.SRC, sheet + ".png"))
