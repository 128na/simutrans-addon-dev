"""駅舎の試し（#1320）。本番の絵・dat には使わない。addons/ami で動かす:

    blender -b --factory-startup --python-exit-code 1 --python blender/study/ekisha.py -- a b

描画の枠（render_slots）を自分で 1 つ取ってから描く。出力は work/1320/ekisha/ekisha_<案>.png（256px のセルを西から東へ並べる。
夏の、入口が南 = 画面の左手前を向く向きだけ。オフセットは建物の -64,-96）。
案 a（2 回目で選んだ案）は、ゲームで建てる並びのシートも work/1320/game/ekisha.png に書く（列 = 向き 0〜3 = 入口が南・東・北・西、行 0 = 夏、行 1 = 雪。
どれも backimage だけ）。向きは Z 軸のまわりに 90 度ずつ回す（車庫と同じ）。
座標は depot_model.py と同じ（タイル 1 辺 10、z は上、入口は -y、線路は +y の側）。2 マスの案は x = -10〜10。
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "tools", "blender"))
sys.path[:0] = [TOOLS, HERE]

import numpy as np  # noqa: E402

import render_slots  # noqa: E402
import sheet_settings  # noqa: E402
import station_parts as P  # noqa: E402
from level_greys import level_steps  # noqa: E402
from sheetlib import core  # noqa: E402
from sheetlib import depot as D  # noqa: E402
from sheetlib import depot_model as M  # noqa: E402
from sheetlib.cells import GROUND_CY, SPECIAL_NAMES, _code, cut_alpha, load_rgba8, make_sheet, save_rgb, save_rgba  # noqa: E402
from sheetlib.depot_model import GLASS, LIT, RED, RUBBER, RUBBER_HI, SKY, STEEL, WHITE, YELLOW, arc, box, company, cyl, disc, ex_x, ex_y, fbox, flat, fpoly, height, mottled, shell  # noqa: E402
from sheetlib.vegetation import _blob_geo  # noqa: E402

OUT = os.path.join(core.ROOT, "work", "1320", "ekisha")
GAME = os.path.join(core.ROOT, "work", "1320", "game")
GLINT = flat("ek_glint", (0.36, 0.46, 0.52), 0.25)          # ガラスに斜めに映る空
WARM = flat("ek_warm", (0.86, 0.64, 0.33), 0.6)             # 昼も灯っている室内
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


def lamp(m, x, y, h=2.5):
    m.add("", STEEL, box(x - 0.24, x + 0.24, y - 0.24, y + 0.24, 0, 0.3), box(x - 0.10, x + 0.10, y - 0.10, y + 0.10, 0, h))
    m.add("", WHITE, _blob_geo(x, y, h + 0.30, 0.36, 0.36, 0.36, 1, 0.0))


def bike(m, x, y, col):
    """自転車（y の向きに止める）。車輪 2 つ（明るい輻）・色の車体・ハンドルと鞍"""
    for d in (-0.56, 0.56):
        for q, mat, t in ((0.42, RUBBER_HI, 0.08), (0.24, flat("ek_spoke", (0.40, 0.39, 0.36), 0.8), 0.11)):
            ring = [(y + d + q * math.cos(math.pi * i / 6), 0.40 + q * math.sin(math.pi * i / 6)) for i in range(12)]
            m.add("", mat, ex_x(ring, x - t, x + t))
    m.add("", col, box(x - 0.14, x + 0.14, y - 0.50, y + 0.34, 0.52, 0.82))
    m.add("", RUBBER, box(x - 0.30, x + 0.30, y - 0.64, y - 0.36, 0.92, 1.12), box(x - 0.14, x + 0.14, y + 0.20, y + 0.52, 0.82, 1.02))


def vending(m, x, y, col, w=0.92):
    """自動販売機（南向き）。色の箱に、明るい見本の窓と、暗い取り出し口"""
    m.add("", col, box(x, x + w, y - 0.62, y, 0, 1.62))
    m.add("", P.LAMP, fbox("s", -(y - 0.62), x + 0.16, x + w - 0.16, 0.82, 1.42, 0, 0.05))
    if m.snow:
        m.add("", P.SNOW, box(x, x + w, y - 0.62, y, 1.62, 1.76))
    m.add("", STEEL, fbox("s", -(y - 0.62), x + 0.16, x + w - 0.16, 0.18, 0.48, 0, 0.05))


def name_board(m, plane, u, half, z0, z1, rim=False):
    """駅名の板: 白い板の下に会社の色の帯。文字は入れない。rim なら上と左右も会社の色で縁取る（後ろが白いとき）"""
    if rim:
        m.add("", company("ek_board", 0.36), fbox("s", plane, u - half - 0.28, u + half + 0.28, z0, z1 + 0.28, 0, 0.12))
    mid = z0 + (z1 - z0) * 0.42
    m.add("", WHITE, fbox("s", plane, u - half, u + half, mid, z1, 0, 0.14))
    m.add("", company("ek_board", 0.36), fbox("s", plane, u - half, u + half, z0, mid, 0, 0.14))


def ribs_on_x(m, mat, curve, x0, x1, step, w, lift):
    """棟が x の向きの屋根に、流れに沿う筋を同じ間隔で並べる（step 0.625 = 画面の横 4px）"""
    n = int((x1 - x0 - w) / step)
    a = (x0 + x1 - w - n * step) / 2
    for k in range(n + 1):
        m.add("", mat, shell_x(curve, a + k * step, a + k * step + w, 0, lift))


# ---------------------------------------------------------------- 案 A: 地方の木造駅舎（1 マス）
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


def rural(m, layout=0):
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


# ---------------------------------------------------------------- 案 B: 街の地平駅（2 マス）
def curtain(m, plane, u0, u1, z0, z1, cols, rows, frame, warm=()):
    """ガラスの面: 縦横の桟（2px）と、上の空の映り・斜めの映り込み"""
    m.add("", GLASS, fbox("s", plane, u0, u1, z0, z1, 0, 0.04))
    m.add("", SKY, fbox("s", plane, u0, u1, z0 + (z1 - z0) * (0.5 if rows == 2 else 0.55), z1, 0, 0.05))
    w, h = u1 - u0, z1 - z0
    for a, b in ((0.10, 0.24), (0.62, 0.72)):
        m.add("", GLINT, fpoly("s", plane, [(u0 + w * a, z0), (u0 + w * b, z0), (u0 + w * (b + 0.2), z1), (u0 + w * (a + 0.2), z1)], 0, 0.06))
    for k in warm:
        m.add("", WARM, fbox("s", plane, u0 + w * k / cols, u0 + w * (k + 1) / cols, z0, z0 + h / rows, 0, 0.065))
    m.add("", frame, *(fbox("s", plane, u0 + w * k / cols - 0.14, u0 + w * k / cols + 0.14, z0, z1, 0, 0.12) for k in range(cols + 1)))
    m.add("", frame, *(fbox("s", plane, u0 - 0.14, u1 + 0.14, z0 + h * k / rows - 0.14, z0 + h * k / rows + 0.14, 0, 0.12) for k in range(rows + 1)))


def strip(m, side, plane, u0, u1, z0, z1, n, frame, lits=()):
    """2 階の連窓。どの窓も同じ大きさ"""
    m.add("", frame, fbox(side, plane, u0 - 0.2, u1 + 0.2, z0 - 0.2, z1 + 0.2, 0, 0.05))
    step = (u1 - u0) / n
    for k in range(n):
        a, b = u0 + step * k + 0.14, u0 + step * (k + 1) - 0.14
        m.add("", LIT if k in lits else GLASS, fbox(side, plane, a, b, z0, z1, 0, 0.08))
        if k not in lits:
            m.add("", SKY, fbox(side, plane, a, b, z0 + (z1 - z0) * 0.6, z1, 0, 0.085))


def city(m):
    """2 階建ての箱の真ん中に、弓形の屋根のガラスの広間。前に長い平らな庇"""
    wall = mottled("ek_panel", (0.66, 0.545, 0.40), 0.04, 1.8, 0.07, streak=0.06)
    base = mottled("ek_base", (0.26, 0.225, 0.20), 0.08, 2.4, 0.10)
    joint = flat("ek_joint", (0.46, 0.365, 0.26), 0.8)
    mull = flat("ek_mull", (0.30, 0.335, 0.36), 0.5)
    frame = flat("ek_alu", (0.66, 0.68, 0.69), 0.5)
    deck = mottled("ek_deck", (0.33, 0.34, 0.335), 0.07, 2.0, 0.14)
    white = mottled("ek_white", (0.79, 0.79, 0.765), 0.03, 1.6, 0.06)
    metal = mottled("ek_metal", (0.42, 0.46, 0.49), 0.05, 1.8, 0.10)
    seam = flat("ek_seam", (0.29, 0.325, 0.355), 0.6)
    pave = mottled("ek_pave", (0.47, 0.45, 0.41), 0.06, 2.4, 0.08, joint=(1.25, 0.10, 0.80))
    brick = mottled("ek_brick", (0.40, 0.235, 0.165), 0.08, 2.6, 0.10)
    band = company("ek_band", 0.36)
    X0, X1, Y0, Y1, top = -9.2, 9.2, -0.7, 4.5, 4.05
    m.add("ground", pave, box(-10, 10, -5, 5, M.UNDER, -0.01))
    m.add("ground", brick, box(-10, 10, -5, -4.4, -0.05, 0.02))
    m.add("ground", STONE, box(-3.4, 3.4, -5, Y0, -0.05, 0.025))
    m.add("ground", YELLOW, box(-0.17, 0.17, -5, -1.5, 0, 0.04))      # 点字ブロックの帯
    # 両翼
    m.add("", wall, box(X0, X1, Y0, Y1, 0, top))
    for s in "se":
        p, a, b = (-Y0, X0, X1) if s == "s" else (X1, Y0, Y1)
        m.add("", base, fbox(s, p, a, b, 0, 0.42, 0, 0.07))
        m.add("", joint, fbox(s, p, a, b, 2.12, 2.40, 0, 0.05))
        m.add("", band, fbox(s, p, a, b, top - 0.52, top - 0.04, 0, 0.12))
    # 屋上: 縁の立ち上がり・床・機械
    m.add("", white, box(X0 - 0.12, X1 + 0.12, Y0 - 0.12, Y0 + 0.24, top - 0.04, top + 0.26), box(X0 - 0.12, X1 + 0.12, Y1 - 0.24, Y1 + 0.12, top - 0.04, top + 0.26),
          box(X0 - 0.12, X0 + 0.24, Y0, Y1, top - 0.04, top + 0.26), box(X1 - 0.24, X1 + 0.12, Y0, Y1, top - 0.04, top + 0.26))
    m.add("", deck, box(X0, X1, Y0, Y1, top, top + 0.03))
    for x in (-5.5, 4.9, 6.5):
        m.add("", frame, box(x, x + 1.15, 1.6, 2.9, top, top + 0.72))
        m.add("", STEEL, box(x + 0.2, x + 0.95, 1.85, 2.65, top + 0.72, top + 0.76))
        m.add("", STEEL, fbox("s", -1.6, x + 0.2, x + 0.95, top + 0.2, top + 0.52, 0, 0.04))
    m.add("", wall, box(-8.2, -6.4, 1.7, 3.5, top, top + 0.95))
    m.add("", white, box(-8.32, -6.28, 1.58, 3.62, top + 0.95, top + 1.17))
    m.add("", STEEL, fbox("s", -1.7, -7.7, -6.9, top + 0.03, top + 0.78, 0, 0.05))
    # 2 階の連窓
    strip(m, "s", -Y0, -8.6, -4.2, 2.62, 3.25, 5, frame, (1, 2))
    strip(m, "s", -Y0, 4.2, 8.6, 2.62, 3.25, 5, frame, (3,))
    strip(m, "e", X1, 0.0, 3.8, 2.62, 3.25, 4, frame, (1,))
    # 1 階: 西はきっぷ売り場、東は売店
    curtain(m, -Y0, -8.5, -4.3, 0.55, 1.85, 4, 1, frame, (1, 2))
    curtain(m, -Y0, 4.3, 8.5, 0.30, 1.85, 4, 1, frame, (0, 1, 2, 3))
    m.add("", RED, box(4.0, 8.8, Y0 - 0.75, Y0, 1.88, 2.16))          # 売店の日よけ
    m.add("", WHITE, box(4.0, 8.8, Y0 - 0.80, Y0 - 0.70, 1.88, 2.16))
    # 東の面: 通用口と小窓
    m.add("", STEEL, fbox("e", X1, 0.2, 1.2, 0.05, 1.75, 0, 0.09))
    m.window("e", X1, 3.0, 1.2, 0.85, 1.65, frame=frame, fr=0.16, bars=1)
    # 広間
    hx, hy = 3.3, -1.5
    arch = arc(hx + 0.35, 5.75, 4.75, n=16)
    inner = [(x, z) for x, z in arch if abs(x) < hx]
    gable = [(-hx, height(arch, -hx))] + inner + [(hx, height(arch, hx))]
    m.add("", white, ex_y([(hx, 0), (-hx, 0)] + gable, hy, Y1))
    m.add("", metal, shell(arch, hy - 0.45, Y1 + 0.1, 0, 0.14))
    for k in range(6):
        y = hy + 0.55 + 0.94 * k
        m.add("", seam, shell(arch, y, y + 0.28, 0, 0.21))
    m.add("", white, shell(arch, hy - 0.52, hy - 0.18, -0.20, 0.24))
    curtain(m, -hy, -2.8, 2.8, 0.10, 1.95, 5, 1, mull, (0, 1, 2, 3))
    curtain(m, -hy, -2.8, 2.8, 2.45, 4.35, 4, 2, frame)
    m.add("", GLASS, fpoly("s", -hy, [(2.7, 4.5), (-2.7, 4.5)] + [(x, z - 0.32) for x, z in arch if abs(x) <= 2.75], 0, 0.04))
    # 時計
    m.add("", STEEL, disc("s", -hy, 0, 4.70, 0.74, 0, 0.14, n=20))
    m.add("", WHITE, disc("s", -hy, 0, 4.70, 0.60, 0, 0.18, n=20))
    m.add("", STEEL, fbox("s", -hy, -0.12, 0.12, 4.58, 5.10, 0, 0.2), fbox("s", -hy, -0.12, 0.38, 4.58, 4.80, 0, 0.2))
    # 庇と柱、駅名の板
    ca, cb, cy0 = -4.6, 4.6, -3.05
    m.add("", white, box(ca, cb, cy0, hy, 2.14, 2.50))
    m.add("", metal, box(ca + 0.25, cb - 0.25, cy0 + 0.25, hy, 2.50, 2.55))
    m.add("", band, fbox("s", -cy0, ca, cb, 2.14, 2.44, 0, 0.06), fbox("e", cb, cy0, hy, 2.14, 2.44, 0, 0.06))
    for x in (-4.1, -1.9, 1.9, 4.1):
        m.add("", frame, box(x - 0.16, x + 0.16, cy0 + 0.20, cy0 + 0.52, 0, 2.14))
    m.add("", STEEL, *(box(x - 0.14, x + 0.14, cy0 + 0.6, cy0 + 0.88, 2.5, 2.70) for x in (-1.6, 1.6)))
    name_board(m, -(cy0 + 0.6), 0, 1.9, 2.74, 3.40, rim=True)
    # 駅前: 植え込み・木・街灯・バス停・ベンチ・自販機
    for sx, seed in ((-1, 60), (1, 80)):
        a, b = sorted((sx * 5.4, sx * 9.4))
        m.add("", STONE, box(a, b, -4.1, -2.9, 0, 0.34))
        m.add("", SOIL, box(a + 0.22, b - 0.22, -3.88, -3.12, 0.3, 0.37))
        for k in range(4):
            bush(m, a + 0.6 + 0.93 * k, -3.5, 0.47, 1.05, seed + 5 * k)
    tree(m, -8.7, -2.2, 3.1, 1.05, 71)
    lamp(m, -4.95, -4.0)
    lamp(m, 4.95, -4.0)
    m.add("", STEEL, box(-1.60, -1.40, -4.30, -4.10, 0, 1.9))      # バス停
    m.add("", WHITE, disc("s", 4.34, -1.5, 1.95, 0.44, -0.2, 0.0))
    m.add("", company("ek_bus", 0.36), fbox("s", 4.34, -1.92, -1.08, 1.80, 2.10, -0.2, 0.06))
    vending(m, -7.6, Y0 - 0.1, RED)


PLANS = {"a": (rural, 1), "b": (city, 2)}


# ---------------------------------------------------------------- 描く
def fill_ground(im, num, east):
    """本体の地面の菱形の中で透明に残る下の縁を、真上の舗装の色で埋める（way-addon.md の「建物の描画の菱形は 1.5px 上」）"""
    M._even_yard_edge(im, num)
    want = D.building_ground()
    for x in np.nonzero(want.any(axis=0))[0]:
        for y in np.nonzero(want[:, x])[0]:
            if im[y, x, 3] == 0 and im[y - 1, x, 3]:
                im[y, x] = im[y - 1, x]
    if east:   # 東の縁は小物の影が掛かって縦縞になるので、下の 3px を縁石の 1 色にそろえる
        edge = []
        for x in range(core.CELL // 2, core.CELL // 2 + 64):
            low = np.nonzero(im[:, x, 3])[0]
            if len(low) and num[low[-1] - 5:low[-1], x].max() >= M._ID["ground"]:
                edge.append((low[-1], x))
        tone = np.median([im[y, x, :3] for y, x in edge], axis=0)
        for y, x in edge:
            im[y - 2:y + 1, x, :3] = tone


def shoot(path, obs):
    """1 枚の絵と、特殊色・地面の番号の絵"""
    scene = core.bpy.context.scene
    im = M._shoot(path)
    cut_alpha(im, D.ALPHA_KEEP)
    sun = core.bpy.data.lights["sun"]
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


def draw(key, snow=False, layout=0):
    """1 つの案の、1 つの季節・向きのマスを描く。返すのは {マスの番号: 絵のパス}"""
    build, tiles = PLANS[key]
    work = os.path.join(OUT, "cells")
    os.makedirs(work, exist_ok=True)
    core.clear_models()
    m = M.Model(snow, D.DepotShape(2.0, 2.0))
    build(m, layout) if key == "a" else build(m)
    obs = []
    for i, ((tag, spec), geos) in enumerate(m.parts.items()):
        ob = core.mesh_object(f"ek_{i}", *core.merge(geos), P.make(spec))
        core.recalc_normals(ob)
        ob.visible_shadow = tag != "ground"
        ob.rotation_euler.z = math.radians(90 * layout)
        obs.append((ob, tag, spec[4] if spec[0] == "flat" else None))
    cells = {}
    for t in range(tiles):
        for ob, _, _ in obs:
            ob.location.x = core.TILE * ((tiles - 1) / 2 - t)
        path = os.path.join(work, f"ekisha_{key}_{t}{f'_l{layout}' if layout else ''}{'_snow' if snow else ''}.png")
        im, num = shoot(path, obs)
        fill_ground(im, num, t == tiles - 1)
        # マスの持ち分: 画面の縦の帯で分ける。東の（後に描かれる）マスは幅いっぱい、西のマスは左の半分だけ
        half = core.CELL // 2
        im[:, half + 64 if t == tiles - 1 else half:] = 0
        im[:, :half - 64] = 0
        mask = np.zeros_like(im)
        mask[..., 0] = np.where(num < M._ID["floor"], num, 0)
        mask[..., 3] = np.where((mask[..., 0] > 0) & (im[..., 3] > 0), 255, 0)
        save_rgba(path, im)
        save_rgba(path[:-4] + "_mask.png", mask)
        cells[t] = path
    return cells


def write(sheet, cells, rows, cols):
    make_sheet(cells, rows, cols, sheet)
    rgb = load_rgba8(sheet)[..., :3].copy()      # 灰の面の色の段をそろえる（pak は各色 8 きざみ）
    out = level_steps(rgb)
    out = out[0] if isinstance(out, tuple) else out
    keep = rgb[..., 2].astype(int) - rgb[..., 1] >= 4
    for c in core.SPECIAL_COLORS:                # 特殊色は変えない
        keep |= (rgb == c).all(axis=2)
    save_rgb(sheet, np.where(keep[..., None], rgb, out).astype(np.uint8))
    print("[ekisha]", sheet)


def main():
    keys = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(PLANS)
    pool = render_slots.SlotPool(sheet_settings.SLOT_DIR, sheet_settings.SLOTS)
    slot = render_slots.acquire_wait(pool, timeout=480, report=lambda s, n: print(f"[ekisha] 枠待ち {s}s / {n}", flush=True))
    if slot is None:
        raise SystemExit("[ekisha] 描画の枠が空かない")
    core.setup_scene()
    core.set_anchor(GROUND_CY + D.BUILDING_DROP)
    for k in keys:
        cells = draw(k)
        write(os.path.join(OUT, f"ekisha_{k}.png"), {(0, t): p for t, p in cells.items()}, 1, len(cells))
        if k == "a":
            os.makedirs(GAME, exist_ok=True)
            game = {(int(snow), layout): draw(k, snow, layout)[0] for snow in (False, True) for layout in range(4)}
            write(os.path.join(GAME, "ekisha.png"), game, 2, 4)


if __name__ == "__main__":
    main()
