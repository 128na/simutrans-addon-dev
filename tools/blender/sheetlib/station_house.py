"""木造の駅舎（building の extension。AMI の ami_rail_station。#1330）のシート。瓦の切妻の 1 マス、4 向き。

ホームの隣の空き地に建てる付属の建物。入口は -y（南）に置いて作り、layout ごとに Z で回す（0 = 入口が南・1 = 東・2 = 北・3 = 西。車庫と同じ）。
座標は depot_model.py と同じ（タイル 1 辺 10、z は上、線路は +y の側）。敷地の全体を舗装と植え込みで埋める。絵は奥の絵（backimage）だけ。

シートの並び（tools/blender/sheet_rows.py の STATION_HOUSE_*）: 列 = layout、行 0 = 夏・行 1 = 雪。右端の列の行 0・1 はアイコン・カーソル
（ここでは空けておく）
"""
import math
import os
import random

import bpy
import numpy as np

from sheet_rows import STATION_HOUSE_CURSOR_CELL, STATION_HOUSE_ICON_CELL, STATION_HOUSE_LAYOUTS, STATION_HOUSE_ROWS

from . import depot as D
from . import depot_model as M
from . import station_parts as P
from .cells import GROUND_CY, SPECIAL_NAMES, _code, cut_alpha, make_sheet, save_empty_cell, save_rgba
from .core import CELL, SCALE, clear_models, merge, mesh_object, recalc_normals, set_anchor
from .depot_model import LIT, RED, STEEL, WHITE, box, company, cyl, ex_x, ex_y, fbox, flat, height, mottled, shell
from .vegetation import _blob_geo

LEAVES = (flat("ek_leaf_dark", (0.035, 0.115, 0.028), 0.9), flat("ek_leaf_mid", (0.075, 0.215, 0.040), 0.9), flat("ek_leaf_light", (0.165, 0.340, 0.065), 0.9))
SOIL = flat("ek_soil", (0.105, 0.070, 0.042), 1.0)
BARK = flat("ek_bark", (0.105, 0.075, 0.050), 0.95)
STONE = mottled("ek_stone", (0.46, 0.44, 0.40), 0.08, 2.4, 0.10)


# ---------------------------------------------------------------- 部品
def shell_x(curve, x0, x1, lo, hi):
    """(y, z) の折れ線の板を x に押し出す（棟が線路と平行な屋根）"""
    return ex_x([(y, z + lo) for y, z in curve] + [(y, z + hi) for y, z in reversed(curve)], x0, x1)


def bush(m, x, y, r, h, seed):
    """丸く刈り込んだ低木: 下の暗い玉に、左上（光の側）へずらした明るい玉を重ねる"""
    m.add("", LEAVES[0], _blob_geo(x, y, h * 0.45, r, r, h * 0.5, seed, 0.06))
    m.add("", LEAVES[1], _blob_geo(x - r * 0.10, y - r * 0.06, h * 0.60, r * 0.88, r * 0.88, h * 0.44, seed + 1, 0.08))
    m.add("", LEAVES[2], _blob_geo(x - r * 0.32, y - r * 0.12, h * 0.80, r * 0.55, r * 0.55, h * 0.26, seed + 2, 0.10))
    if m.snow:
        m.add("", P.SNOW, _blob_geo(x, y, h * 0.84, r * 0.80, r * 0.80, h * 0.24, seed + 3, 0.06))


def tree(m, x, y, h, r, seed):
    """庭木: 幹と、房を重ねた樹冠。房の色は高さと光の側で決める"""
    m.add("", BARK, cyl(x, y, 0.20, 0, h - r, 0.16, n=8))
    rnd = random.Random(seed)
    zc = h - r * 0.95
    m.add("", LEAVES[0], _blob_geo(x, y, zc, r * 0.86, r * 0.86, r * 0.80, seed))
    for k in range(17):
        t, u = 2 * math.pi * k * 0.618, -0.55 + 1.45 * (k + 0.5) / 17
        s = math.sqrt(max(0.0, 1 - u * u))
        lit = u + 0.45 * (-math.cos(t) - math.sin(t)) * s * 0.7
        q = r * rnd.uniform(0.34, 0.44)
        if m.snow and u > 0.15:
            m.add("", P.SNOW if lit > 0.30 else P.SNOW_LOW, _blob_geo(x + math.cos(t) * s * r * 0.72, y + math.sin(t) * s * r * 0.72, zc + u * r * 0.72 + 0.10, q, q, q * 0.85, seed + k + 1))
            continue
        m.add("", LEAVES[2 if lit > 0.52 else 1 if lit > -0.12 else 0],
              _blob_geo(x + math.cos(t) * s * r * 0.72, y + math.sin(t) * s * r * 0.72, zc + u * r * 0.72, q, q, q * 0.85, seed + k + 1))


def vending(m, x, y, col, w=0.92):
    """自動販売機（南向き）。色の箱に、明るい見本の窓と、暗い取り出し口"""
    m.add("", col, box(x, x + w, y - 0.62, y, 0, 1.62))
    m.add("", P.LAMP, fbox("s", -(y - 0.62), x + 0.16, x + w - 0.16, 0.82, 1.42, 0, 0.05))
    if m.snow:
        m.add("", P.SNOW, box(x, x + w, y - 0.62, y, 1.62, 1.76))
    m.add("", STEEL, fbox("s", -(y - 0.62), x + 0.16, x + w - 0.16, 0.18, 0.48, 0, 0.05))


def name_board(m, plane, u, half, z0, z1):
    """駅名の板: 白い板の下に会社の色の帯。文字は入れない"""
    mid = z0 + (z1 - z0) * 0.42
    m.add("", WHITE, fbox("s", plane, u - half, u + half, mid, z1, 0, 0.14))
    m.add("", company("ek_board", 0.36), fbox("s", plane, u - half, u + half, z0, mid, 0, 0.14))


def ribs_on_x(m, mat, curve, x0, x1, step, w, lift):
    """棟が x の向きの屋根に、流れに沿う筋を同じ間隔で並べる（step 0.625 = 画面の横 4px）"""
    n = int((x1 - x0 - w) / step)
    a = (x0 + x1 - w - n * step) / 2
    for k in range(n + 1):
        m.add("", mat, shell_x(curve, a + k * step, a + k * step + w, 0, lift))


def window(m, side, plane, u, w, z0, z1, frame):
    """夜に灯る窓。枠と真ん中の桟は 2px"""
    m.add("", frame, fbox(side, plane, u - w / 2 - 0.2, u + w / 2 + 0.2, z0 - 0.2, z1 + 0.2, 0, 0.05))
    m.add("", LIT, fbox(side, plane, u - w / 2, u + w / 2, z0, z1, 0.02, 0.07))
    m.add("", frame, fbox(side, plane, u - 0.13, u + 0.13, z0, z1, 0.03, 0.09))


def doors(m, side, plane, u0, n, w, top, frame, sash):
    """灯りの見える引き戸 n 枚: 木の枠に、大きなガラス（昼はほぼ白、夜に光る）と、下の腰板"""
    m.add("", frame, fbox(side, plane, u0 - 0.24, u0 + n * w + 0.24, 0.05, top + 0.26, 0, 0.10))
    for k in range(n):
        u = u0 + w * k
        m.add("", sash, fbox(side, plane, u, u + w, 0.08, top, 0, 0.13))
        m.add("", P.LAMP, fbox(side, plane, u + 0.14, u + w - 0.14, 0.44, top - 0.10, 0, 0.16))
        m.add("", sash, fbox(side, plane, u, u + w, 1.02, 1.28, 0, 0.18))


def _house(m, layout):
    """瓦の切妻（棟は線路と平行）に、入口の切妻の車寄せ。上は漆喰、下は焦げ茶の板張り。layout は回す向き（見える側の屋根だけに筋を付ける）"""
    snow = m.snow
    plaster, timber, tile, rib, cap = P.CREAM, P.WOOD_DK, P.KAWARA, P.KAWARA_RIB, P.KAWARA_CAP
    board = P.WOOD
    sash = flat("ek_sash", (0.40, 0.250, 0.135), 0.8)
    yard = P.SNOW_GROUND if snow else mottled("ek_yard", (0.40, 0.37, 0.315), 0.08, 2.4, 0.12)
    x0, x1, y0, y1 = -4.1, 3.3, -0.9, 4.3
    yc, eave, top = (y0 + y1) / 2, 2.42, 4.25
    ov = 0.55
    slope = (top - eave) / (yc - y0 + ov)
    curve = [(y0 - ov, eave), (yc, top), (y1 + 0.1, eave + (ov - 0.1) * slope)]   # 裏の軒は短くする（長いと、角が棟の上に点でのぞく）
    m.add("ground", yard, box(-5, 5, -5, 5, M.UNDER, -0.01))
    # 入口の前の敷石（雪かきした道）と、建物のまわりの犬走り
    m.add("ground", STONE, box(-2.45, 1.45, -5, y0, -0.05, 0.02))
    if not snow:
        m.add("ground", STONE, box(x0 - 0.35, x1 + 0.35, y0 - 0.35, y1 + 0.35, -0.05, 0.05))
    # 壁: 板張り・漆喰・柱・軒桁
    wall_top = eave + ov * slope
    m.add("", plaster, box(x0, x1, y0, y1, 0, wall_top))
    planes = {"s": (-y0, x0, x1), "n": (y1, x0, x1), "e": (x1, y0, y1), "w": (-x0, y0, y1)}
    for a, b in ((x1 - 0.3, x1), (x0, x0 + 0.3)):
        m.add("", plaster, ex_x([(y0, wall_top - 0.05), (y1, wall_top - 0.05), (yc, top - 0.05)], a, b))
    shade = "eswn"[layout]             # 回した後に東（日陰）を向く面。漆喰を明るい材質にする
    p, a, b = planes[shade]
    pts = [(a, 1.1), (b, 1.1), (b, wall_top - 0.05), (a, wall_top - 0.05)]
    if shade in "ew":
        pts.insert(3, (yc, top - 0.05))
    m.add("", P.CREAM_SHADE, M.fpoly(shade, p, pts, 0, 0.03))
    for s, (p, a, b) in planes.items():
        m.add("", board, fbox(s, p, a, b, 0.05, 0.95, 0, 0.06))
        m.add("", timber, fbox(s, p, a, b, 0.95, 1.20, 0, 0.09))
        m.add("", timber, *(fbox(s, p, u, u + 0.3, 0.05, 2.6, 0, 0.09) for u in (a, b - 0.3)))
        if s in "ew":
            m.add("", timber, fbox(s, p, a, b, 2.42, 2.70, 0, 0.09), fbox(s, p, yc - 0.15, yc + 0.15, 2.7, top - 0.35, 0, 0.07))
            for u in (0.35, 3.05):
                window(m, s, p, u, 1.3, 1.34, 2.14, sash)
    window(m, "s", -y0, -3.28, 0.84, 1.34, 2.02, sash)
    # 裏（ホームの側）: 改札の引き戸と窓
    doors(m, "n", y1, -1.6, 3, 0.8, 1.96, timber, sash)
    for u in (-2.9, 2.0):
        window(m, "n", y1, u, 1.0, 1.34, 2.14, sash)
    # 屋根
    a, b = x0 - 0.45, x1 + 0.45
    seen = curve[1:] if layout in (2, 3) else curve[:2]            # カメラに見える流れ
    m.add("", tile, shell_x(curve, a, b, 0, 0.16))
    if snow:
        m.add("", P.SNOW, shell_x(curve, a + 0.05, b - 0.05, 0.16, 0.28))
    ribs_on_x(m, P.SNOW_LOW if snow else rib, seen, a + 0.35, b - 0.35, 0.625, 0.30, 0.31 if snow else 0.235)
    if not snow:
        m.add("", cap, shell_x(seen, a, a + 0.32, 0, 0.27), shell_x(curve, b - 0.32, b, 0, 0.27))
    m.add("", timber, shell_x(curve, b - 0.10, b + 0.03, -0.26, 0.0), shell_x(curve, a - 0.03, a + 0.10, -0.26, 0.0))
    m.add("", timber, box(a, b, y0 - ov, y0 - ov + 0.12, eave - 0.18, eave + 0.03), box(a, b, y1, y1 + 0.12, curve[2][1] - 0.18, curve[2][1] + 0.03))
    m.add("", rib, box(a, b, yc - 0.24, yc + 0.24, top, top + 0.30))
    m.add("", P.SNOW if snow else cap, box(a - 0.05, b + 0.05, yc - 0.30, yc + 0.30, top + 0.30, top + 0.48))
    m.add("", rib, *(box(p, p + 0.22, yc - 0.34, yc + 0.34, top + 0.02, top + 0.66) for p in (b - 0.1, a - 0.12)))   # 鬼瓦
    # 車寄せ: 浅く、高く、柱の間を広く取る（奥の戸が、柱・桁に隠れずに見えるように）
    c, half, py, pe, pt = -0.5, 2.5, -1.95, 2.66, 3.92
    roof = [(c - half, pe), (c, pt), (c + half, pe)]
    back = y0 - ov + (pt - eave) / slope + 0.2
    m.add("", plaster, ex_y([(c - 1.85, pe - 0.02), (c + 1.85, pe - 0.02), (c + 1.85, height(roof, c + 1.85)), (c, pt), (c - 1.85, height(roof, c - 1.85))], py + 0.25, py + 0.5))
    m.add("", tile, shell(roof, py, back, 0, 0.16))
    if snow:
        m.add("", P.SNOW, shell(roof, py + 0.05, back, 0.16, 0.28))
    n = int((back - py - 0.6) / 0.625)
    m.add("", P.SNOW_LOW if snow else rib, *(shell(roof, py + 0.45 + 0.625 * k, py + 0.75 + 0.625 * k, 0, 0.31 if snow else 0.235) for k in range(n + 1)))
    if not snow:
        m.add("", cap, shell(roof, py, py + 0.32, 0, 0.27))
    m.add("", sash, shell(roof, py - 0.03, py + 0.10, -0.26, 0.0))
    m.add("", P.SNOW if snow else cap, box(c - 0.24, c + 0.24, py - 0.05, back, pt + 0.12, pt + 0.42))
    for u in (c - 1.95, c + 1.95):
        m.add("", STONE, box(u - 0.26, u + 0.26, py + 0.12, py + 0.64, 0, 0.22))
        m.add("", sash, box(u - 0.15, u + 0.15, py + 0.23, py + 0.53, 0.22, pe + 0.1))
    m.add("", sash, box(c - 2.1, c + 2.1, py + 0.24, py + 0.52, pe - 0.24, pe + 0.02))
    name_board(m, -(py + 0.18), c, 1.25, pe - 0.04, pe + 0.62)
    # 引き戸 4 枚。斜めから見て車寄せの柱の間に入るよう、カメラと反対の側へ寄せる（向き 1 は反対の側から見る）
    doors(m, "s", -y0, c - (1.2 if layout == 1 else 2.0), 4, 0.80, 1.98, timber, sash)
    # 小物: 丸ポスト・自販機・街灯・植え込み・庭木
    px, pyy = -3.75, -1.95
    m.add("", RED, cyl(px, pyy, 0.36, 0.12, 1.18), cyl(px, pyy, 0.45, 1.18, 1.36), cyl(px, pyy, 0.36, 1.36, 1.58, 0.12))
    m.add("", STEEL, cyl(px, pyy, 0.42, 0, 0.14), fbox("s", -(pyy - 0.34), px - 0.2, px + 0.2, 0.86, 1.06, 0, 0.05))
    if snow:
        m.add("", P.SNOW, cyl(px, pyy, 0.42, 1.40, 1.66, 0.16))
    vending(m, 2.22, y0 - 0.12, RED)
    lx, ly = 4.3, -4.4                                                # 駅前の街灯
    m.add("", P.WOOD_DK, box(lx - 0.24, lx + 0.24, ly - 0.24, ly + 0.24, 0, 0.3), box(lx - 0.15, lx + 0.15, ly - 0.15, ly + 0.15, 0, 2.5))
    m.add("", P.LAMP, cyl(lx, ly, 0.26, 2.45, 3.05, 0.34))
    m.add("", P.SNOW if snow else P.WOOD_DK, cyl(lx, ly, 0.40, 3.05, 3.27, 0.16))
    m.add("", STONE, box(-4.8, -2.7, -4.8, -3.0, 0, 0.24))
    m.add("", P.SNOW if snow else SOIL, box(-4.58, -2.92, -4.58, -3.22, 0.2, 0.27))
    bush(m, -4.05, -3.80, 0.62, 1.35, 3)
    bush(m, -3.30, -4.10, 0.46, 0.92, 9)
    for k in range(4):
        bush(m, 4.42, -1.35 + 1.05 * k, 0.45, 0.88, 20 + 5 * k)
    if layout in (0, 1):                                               # 庭木は建物の奥に来る向きだけ（手前に来ると建物を隠す）
        tree(m, 4.0, 3.7, 3.7, 1.12, 41)
    else:
        bush(m, 4.30, 3.60, 0.60, 1.25, 41)


# ---------------------------------------------------------------- 描く
def _fill_ground(im, num):
    """本体の地面の菱形の中で透明に残る下の縁を、真上の舗装の色で埋める（way-addon.md の「建物の描画の菱形は 1.5px 上」）"""
    M._even_yard_edge(im, num)
    want = D.building_ground()
    for x in np.nonzero(want.any(axis=0))[0]:
        for y in np.nonzero(want[:, x])[0]:
            if im[y, x, 3] == 0 and im[y - 1, x, 3]:
                im[y, x] = im[y - 1, x]
    edge = []          # 東の縁は小物の影が掛かって縦縞になるので、下の 3px（256 は倍）を縁石の 1 色にそろえる
    for x in range(CELL // 2, CELL // 2 + 64 * SCALE):
        low = np.nonzero(im[:, x, 3])[0]
        if len(low) and num[low[-1] - 5 * SCALE:low[-1], x].max() >= M._ID["ground"]:
            edge.append((low[-1], x))
    tone = np.median([im[y, x, :3] for y, x in edge], axis=0)
    for y, x in edge:
        im[y - 3 * SCALE + 1:y + 1, x, :3] = tone


def _shoot(path, obs):
    """1 枚の絵と、特殊色・地面の番号の絵"""
    scene = bpy.context.scene
    im = M._shoot(path)
    cut_alpha(im, D.ALPHA_KEEP)
    sun = bpy.data.lights["sun"]
    keep = [(ob, ob.data.materials[0]) for ob, _, _ in obs]
    for ob, tag, special in obs:
        ob.data.materials[0] = M._id_material(M._ID["ground"] if tag == "ground" else _code(SPECIAL_NAMES.index(special)) if special else 0)
    old = scene.eevee.taa_render_samples, scene.render.filter_size
    scene.eevee.taa_render_samples, scene.render.filter_size, sun.use_shadow = 1, 0.01, False
    ids = M._shoot(path[:-4] + "_id.png")
    scene.eevee.taa_render_samples, scene.render.filter_size, sun.use_shadow = *old, True
    for ob, mat in keep:
        ob.data.materials[0] = mat
    num = np.rint(ids[..., 0] / 12).astype(int) * 12
    num[(ids[..., 3] < 128) | (im[..., 3] == 0)] = 0
    return im, num


def _draw(path, snow, layout):
    """1 つの季節・向きのマスを描き、絵（path）と特殊色の番号の絵（_mask.png）を書く"""
    clear_models()
    m = M.Model(snow, D.DepotShape(2.0, 2.0))
    _house(m, layout)
    obs = []
    for i, ((tag, spec), geos) in enumerate(m.parts.items()):
        ob = mesh_object(f"ek_{i}", *merge(geos), P.make(spec))
        recalc_normals(ob)
        ob.visible_shadow = tag != "ground"
        ob.rotation_euler.z = math.radians(90 * layout)
        obs.append((ob, tag, spec[4] if spec[0] == "flat" else None))
    im, num = _shoot(path, obs)
    _fill_ground(im, num)
    im[:, :CELL // 2 - 64 * SCALE] = 0        # タイルの幅の外は出さない
    im[:, CELL // 2 + 64 * SCALE:] = 0
    mask = np.zeros_like(im)
    mask[..., 0] = np.where(num < M._ID["floor"], num, 0)
    mask[..., 3] = np.where((mask[..., 0] > 0) & (im[..., 3] > 0), 255, 0)
    save_rgba(path, im)
    save_rgba(path[:-4] + "_mask.png", mask)


def station_house_sheet(sheet, work):
    """駅舎のシート（4 向き × 夏・雪）"""
    set_anchor(GROUND_CY + D.BUILDING_DROP)
    name = os.path.basename(sheet)[:-4]
    cells = {}
    layouts, seasons = P.asked(STATION_HOUSE_LAYOUTS)
    for snow in seasons:
        for layout in layouts:
            path = cells[(int(snow), layout)] = os.path.join(work, f"{name}_l{layout}_{'snow' if snow else 'summer'}.png")
            _draw(path, snow, layout)
    empty = save_empty_cell(work, name)
    cells[STATION_HOUSE_ICON_CELL] = cells[STATION_HOUSE_CURSOR_CELL] = empty
    make_sheet(cells, STATION_HOUSE_ROWS, STATION_HOUSE_LAYOUTS + 1, sheet)
