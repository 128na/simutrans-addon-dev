"""跨線橋つきの低いホーム（building の stop。AMI の ami_rail_footbridge・ami_rail_footbridge_reverse。#1330・#1379）のシート。平地の直線だけの 16 配置。

1 マスの駅の建物に、低いホーム（rail_platform.py の build_platform）・屋根つきの階段・自分の線路をまたぐ橋の半分をまとめる（1 マスに駅の建物は
1 つだけなので）。通路はタイルの端から端まであり、向かい合わせ・背中合わせ・同じ向きのどれで隣に並べても、境で橋がつながる（#1347）。
線路に沿う両端とも隣のホームが無い 1 マスだけの配置（6・7・14・15）は、ホームも階段も無い橋と橋脚だけにする（通過線をまたぐ所。#1374）。
橋脚はタイルの両側の境に立て、線路の両側に隣の橋がある前提で影を落とす。
階段の下りる側の隣にホームが無い端の配置（東西は東の端 3・11、南北は南の端 2・10。反転した形は西の端 5・13、北の端 4・12）は、踊り場で折り返して、橋の下からホームの続く側へ出る（#1374）。
橋の位置と階段の向きは、符号 way で線路の向きに反転できる（+1 = 橋が西・北に寄り、階段が東・南へ下りる ami_rail_footbridge。-1 はその逆の ami_rail_footbridge_reverse。#1379）。
どの部品も自分のタイルの柱の中に収めるので、本体のタイル順の描画で前後が狂わない（境を越えるのは、隣の橋の同じ断面に隠れる端の飾りと屋根の
出、階段の付かない長い壁の 0.16、折り返し階段の柱の足元の 0.05 だけ）。
南北の線路は、東西の形を x で裏返してから 90 度回す（階段の口と橋の窓が、どちらの向きでもカメラの側を向く。画面では左右の鏡写し）。

座標はタイル 1 辺 = 10、+x = 東、z は上。線路に直角の向きは、線路の中心からホームの側へ u で書き、世界の y = s * u（s = +1 は北のホーム）。
奥の絵と手前の絵の分け方: 全部を映した絵で、いちばん手前に見えている部品が front なら手前の絵、back だけを映した絵が奥の絵。
橋が線路に落とす影は、黒の半透明で奥の絵の地面に置く（シートは RGBA になる）。

シートの並び（tools/blender/sheet_rows.py の FOOTBRIDGE_*）: 列 = layout、行 0・1 = 夏の奥・手前、行 2・3 = 雪の奥・手前。
右端の列の行 0・1 はアイコン・カーソル（ここでは空けておく）
"""
import math
import os

import bpy
import numpy as np

from sheet_rows import FOOTBRIDGE_COLS, FOOTBRIDGE_CURSOR_CELL, FOOTBRIDGE_ICON_CELL, FOOTBRIDGE_LAYOUTS, FOOTBRIDGE_ROWS, FOOTBRIDGE_SNOW_ROW

from . import depot as D
from . import depot_model as DM
from . import rail_platform as RP
from . import station_parts as P
from .cells import GROUND_CY, SPECIAL_NAMES, _code, cut_alpha, load_rgba8, make_sheet, save_empty_cell, save_rgba
from .core import CELL, SCALE, TRANSPARENT, clear_models, merge, mesh_object, recalc_normals, set_anchor
from .depot_model import WHITE, YELLOW, company, flat, mottled
from .footbridge_kind import kind_of

# ---- 寸法
BX0, BX1 = -4.55, -2.15      # 橋の幅（線路に沿う向き）。x = 0 の架線の梁と柱を避けて西へ寄せる
U_END = 5.0                  # 橋のホームの側の端（タイルの境。背中合わせ・同じ向きの隣の橋と続く。#1347）
U_JOIN = -5.0                # 橋の線路の側の端（タイルの境）
SOFFIT = 4.1                 # 桁の下の面（2 段 = 32px。ちょう架線の上 3.6・車両の屋根 約 3.2 より上）
FLOOR = 4.55                 # 橋の床
PLAT = 0.64                  # ホームの上面
SU0, SU1 = 2.62, 4.38        # 階段の幅の範囲（架線柱の u = 2.26 より外）
SX0, SX1 = BX1, 2.25         # 階段の上の端と下の端
N_STEP = 9
WINDOW_PITCH = 9.5 / 6       # 橋の窓の間隔（線路の側の境から半分ずつ空けて並べる）
N_RIB = 10                   # 橋の屋根の瓦棒の数（両端が半間隔なので、どの向きで並べても境をまたいで等間隔 1.0）

# 端の配置の折り返し階段
FU = (2.46, 3.58, 4.72)      # 2 列の幅の境（線路の側の列・外の列）
FM, FL = 0.15, 1.45          # 踊り場の橋の側の辺・先の辺
FZ = (FLOOR + PLAT) / 2      # 踊り場の高さ


KEEP = 140          # 細い柱が消えない不透明度のしきい値（標識の 128 に近い値）
SHADOW_A = 88       # 地面の影の濃さ。ホームに落ちる影の明るさ（日なたの約 0.65 倍）にそろえる（街路樹の影は 120）
SAMPLES = 32        # 細い鉄骨が欠けないよう、既定の 16 より細かく描く
CONCRETE = mottled("kosen_concrete", (0.50, 0.50, 0.48), 0.06, 2.0, 0.10)
TREAD = flat("kosen_tread", (0.60, 0.60, 0.57), 0.9)
RISER = flat("kosen_riser", (0.27, 0.27, 0.27), 0.9)


def slope(x):
    """階段の段鼻を結ぶ線の高さ"""
    return FLOOR + (PLAT - FLOOR) * (x - SX0) / (SX1 - SX0)


class Kit:
    """部品の入れ物。(層, 材質) ごとに形を集める。層は back・front"""

    def __init__(self, s, snow=False, ns=False, kind="plain", way=1):
        self.s, self.parts, self.snow, self.ns, self.kind, self.way = s, {}, snow, ns, kind, way
        self.near = "back" if s > 0 else "front"       # ホームの上の物（車両より奥か手前か）
        self.mid = "front" if s > 0 else "back"        # 線路の間の柱

    def add(self, layer, mat, *geos):
        self.parts.setdefault((layer, mat), []).extend(geos)

    def box(self, layer, mat, x0, x1, u0, u1, z0, z1):
        y0, y1 = sorted((self.s * u0, self.s * u1))
        self.add(layer, mat, DM.box(min(x0, x1), max(x0, x1), y0, y1, z0, z1))

    def xz(self, layer, mat, pts, u0, u1):
        """(x, z) の多角形を u の向きに押し出す"""
        self.add(layer, mat, DM.ex_y(pts, *sorted((self.s * u0, self.s * u1))))

    def brace_x(self, layer, mat, u, z0, z1, x0, x1, w=0.28, t=0.12):
        """x-z の面の X 形の筋交い"""
        for a, b in ((x0, x1), (x1, x0)):
            self.xz(layer, mat, [(a - w / 2, z0), (a + w / 2, z0), (b + w / 2, z1), (b - w / 2, z1)], u - t / 2, u + t / 2)


def piers(m, mat, foot):
    """橋の柱: ホームの上の 4 本（線路に沿う面に筋交い）と、線路の間（タイルの境）の 2 本。境の柱は隣のタイルの柱と背中合わせで 1 本に見える"""
    xs = (BX0 + 0.22, BX1 - 0.22)
    us = (2.2, 4.78) if m.kind == "fold" else () if m.kind == "single" else (2.2, 4.2)
    for x in xs:
        for u in us:
            m.box(m.near, mat, x - 0.16, x + 0.16, u - 0.16, u + 0.16, PLAT, SOFFIT)
            m.box(m.near, foot, x - 0.27, x + 0.27, u - 0.27, u + 0.27, 0, PLAT + 0.22)     # 切れた端のスロープの上でも浮かないよう、地面から
        m.box(m.mid, mat, x - 0.18, x + 0.18, U_JOIN, U_JOIN + 0.26, 0, SOFFIT)
        m.box(m.mid, foot, x - 0.32, x + 0.32, U_JOIN, U_JOIN + 0.42, -0.05, 0.42)
    for u in us:
        m.box(m.near, mat, xs[0], xs[1], u - 0.1, u + 0.1, SOFFIT - 0.3, SOFFIT)
        m.brace_x(m.near, mat, u, PLAT + 0.5, SOFFIT - 0.3, xs[0], xs[1])
    m.box(m.mid, mat, xs[0], xs[1], U_JOIN, U_JOIN + 0.2, SOFFIT - 0.3, SOFFIT)
    m.brace_x(m.mid, mat, U_JOIN + 0.03, 0.6, SOFFIT - 0.3, xs[0], xs[1], t=0.06)
    if m.kind == "single":       # ホームの側の境にも、線路の側と同じ柱
        for x in xs:
            m.box(m.near, mat, x - 0.18, x + 0.18, U_END - 0.26, U_END, 0, SOFFIT)
            m.box(m.near, foot, x - 0.32, x + 0.32, U_END - 0.42, U_END, -0.05, 0.42)
        m.box(m.near, mat, xs[0], xs[1], U_END - 0.2, U_END, SOFFIT - 0.3, SOFFIT)
        m.brace_x(m.near, mat, U_END - 0.03, 0.6, SOFFIT - 0.3, xs[0], xs[1], t=0.06)


def steps(m, u0, u1):
    """段。踏み面は明るく、蹴上げ（東向き）は暗い。上下の端の段鼻は黄色"""
    run, rise = (SX1 - SX0) / N_STEP, (FLOOR - PLAT) / N_STEP
    for k in range(1, N_STEP):
        z, x = FLOOR - rise * k, SX0 + run * k
        m.box(m.near, RISER, x - run, x, u0, u1, z - 0.6, z - 0.03)
        m.box(m.near, TREAD, x - run, x, u0, u1, z - 0.03, z)
    m.box(m.near, YELLOW, SX1 + 0.08, SX1 + 0.42, u0, u1, PLAT, PLAT + 0.03)


def stair_posts(m, mat, foot):
    for u in (SU0 + 0.14, SU1 - 0.14):
        x = 0.1
        m.box(m.near, mat, x - 0.15, x + 0.15, u - 0.13, u + 0.13, PLAT, slope(x) - 0.4)
        m.box(m.near, foot, x - 0.25, x + 0.25, u - 0.24, u + 0.24, PLAT, PLAT + 0.2)


def _fold(m, wall, roof, rib, girder, band):
    """折り返し階段（#1374）: 上の半分は橋から東へ、踊り場で折り返し、下の半分はカメラの側の列を西へ下りて橋の下へ出る"""
    low, up = ((FU[0], FU[1]), (FU[1], FU[2])) if m.s > 0 else ((FU[1], FU[2]), (FU[0], FU[1]))
    out, d = (low[0], -1) if m.s > 0 else (low[1], 1)      # カメラの側を向く面
    head, n = 1.74, 5

    def flight(z0, u0, u1, face, windows=2):
        """x = SX0（高さ z0）から FM（高さ FZ）まで。face はカメラの側の面の u、windows は窓の数"""
        def z(x):
            return z0 + (FZ - z0) * (x - SX0) / (FM - SX0)

        def strip(lo, hi, a, b, mat, x0=SX0, x1=FM):
            m.xz(m.near, mat, [(x0, max(z(x0) + lo, PLAT)), (x1, z(x1) + lo), (x1, z(x1) + hi), (x0, z(x0) + hi)], a, b)

        run = (FM - SX0) / n
        for k in range(n):
            top = max(z(SX0 + run * k), z(SX0 + run * (k + 1)))
            m.box(m.near, RISER, SX0 + run * k, SX0 + run * (k + 1), u0 + 0.1, u1 - 0.1, max(top - 0.6, PLAT - 0.02), top - 0.03)
            m.box(m.near, TREAD, SX0 + run * k, SX0 + run * (k + 1), u0 + 0.1, u1 - 0.1, top - 0.03, top)
        for a, b in ((u0, u0 + 0.14), (u1 - 0.14, u1)):
            strip(-0.5, head, a, b, wall)
        strip(-0.5, -0.22, *sorted((face, face + d * 0.06)), girder)
        strip(0.10, 0.38, *sorted((face, face + d * 0.05)), band)
        span = (FM - SX0) / 2
        for k in range(windows):
            a, b = SX0 + span * k + 0.22, SX0 + span * (k + 1) - 0.22
            strip(0.56, 1.48, *sorted((face, face + d * 0.05)), WHITE, a - 0.13, b + 0.13)
            strip(0.70, 1.34, *sorted((face, face + d * 0.08)), P.LIT, a, b)
        prof = [(u0 - 0.12, -0.04), ((u0 + u1) / 2, 0.24), (u1 + 0.12, -0.04)]

        def sloped(x0, x1, lo, hi, mat):
            ring = [(u, zz + lo) for u, zz in prof] + [(u, zz + hi) for u, zz in reversed(prof)]
            m.add(m.near, mat, DM._prism(*([(x, m.s * u, z(x) + head + zz) for u, zz in ring] for x in (x0, x1))))

        sloped(SX0, FM + 0.05, 0, 0.18, roof)
        if m.snow:
            sloped(SX0, FM + 0.05, 0.18, 0.30, P.SNOW)
        for k in range(3):
            x = SX0 + (FM - SX0) * (k + 0.5) / 3
            sloped(x - 0.12, x + 0.12, 0.02, 0.33 if m.snow else 0.24, P.SNOW_LOW if m.snow else rib)

    flight(FLOOR, *up, up[0] if m.s > 0 else up[1])
    # 反転した形の奥のホームでは、下の階段は橋の陰に隠れ、窓の角だけが橋の下に 2px 覗いて夜に光る点になるので、窓を付けない（#1379）
    flight(PLAT, *low, out, 0 if m.way < 0 and m.s > 0 else 2)
    # 踊り場
    u0, u1 = FU[0], FU[2]
    m.box(m.near, TREAD, FM, FL, u0, u1, FZ - 0.06, FZ)
    m.box(m.near, girder, FM, FL, u0, u1, FZ - 0.34, FZ - 0.06)
    for x in (FM + 0.2, FL - 0.18):
        for u in (u0 + 0.16, u1 - 0.16):
            m.box(m.near, P.MINT, x - 0.13, x + 0.13, u - 0.13, u + 0.13, PLAT, FZ - 0.34)
            m.box(m.near, CONCRETE, x - 0.22, x + 0.22, u - 0.2, u + 0.2, PLAT, PLAT + 0.18)
    top = FZ + 0.62      # 踊り場は腰壁だけ（窓のある壁で囲むと、小屋のように重く見える）
    m.box(m.near, wall, FM, FL, u0, u0 + 0.12, FZ, top)
    m.box(m.near, wall, FM, FL, u1 - 0.12, u1, FZ, top)
    m.box(m.near, P.CREAM_SHADE, FL - 0.12, FL, u0, u1, FZ, top)
    m.box(m.near, band, FL, FL + 0.05, u0, u1, FZ + 0.10, FZ + 0.38)
    m.box(m.near, band, FM, FL, *sorted((out, out + d * 0.05)), FZ + 0.10, FZ + 0.38)
    ends = sorted((m.s * (u0 - 0.12), m.s * (u1 + 0.12)))
    for u in (u0 + 0.09, u1 - 0.09):
        m.box(m.near, P.MINT, FL - 0.18, FL, u - 0.09, u + 0.09, top, FZ + head - 0.55)
    for a, b in ((u0 - 0.03, u0 + 0.15), (u1 - 0.15, u1 + 0.03)):
        m.box(m.near, girder, FM, FL, a, b, top, top + 0.1)
    m.box(m.near, girder, FL - 0.15, FL + 0.03, u0, u1, top, top + 0.1)
    slant = [(FM - 0.1, FZ + head + 0.02), (FL + 0.16, FZ + head - 0.56)]       # 2 つの階段の屋根が出合う高さから、先へ緩く下ろす
    m.add(m.near, roof, DM.shell(slant, *ends, 0, 0.18))
    if m.snow:
        m.add(m.near, P.SNOW, DM.shell(slant, *ends, 0.18, 0.30))
    for k in range(4):
        u = u0 + (u1 - u0) * (k + 0.5) / 4
        m.add(m.near, P.SNOW_LOW if m.snow else rib, DM.shell(slant, *sorted((m.s * (u - 0.1), m.s * (u + 0.1))), 0.02, 0.33 if m.snow else 0.24))


def _bridge(m):
    """箱形の跨線橋: クリーム色の壁に連なる窓、会社の色の帯、赤さび色のトタンの切妻屋根、薄緑の鉄骨（上屋と同じ色）。階段も同じ屋根と壁で覆う"""
    # 日なたになるのは南と西の面。東西の線路では橋の長い壁が東を向き、南北の線路では階段の壁が東を向くので、東を向く壁だけ明るい材質にする
    wall_long, wall_stair = (P.CREAM, P.CREAM_SHADE) if m.ns else (P.CREAM_SHADE, P.CREAM)
    girder, trim = P.MINT_DK, P.WOOD
    band = company("kosen_band", 0.42)
    dark = flat("kosen_b_inside", (0.10, 0.10, 0.10), 0.9)
    roof, rib = P.TIN, P.TIN_RIB
    piers(m, P.MINT, CONCRETE)
    single, fold = m.kind == "single", m.kind == "fold"
    stair_u = ((FU[1], FU[2]) if m.s > 0 else (FU[0], FU[1])) if fold else (SU0, SU1)
    # 階段の付かない長い壁（橋だけの形と、反転した形の全部）は、境の外へ 1px 出す（隣の橋の妻壁の角が、境に明るい縦の線で残るのを隠す）
    face, fd = (BX1, 1) if m.way > 0 else (BX0, -1)              # カメラの側（反転した後の東・南）を向く長い壁
    clear = single or m.way < 0                                  # その壁に階段が付かない
    wall_u = (U_JOIN - 0.16, U_END + 0.16) if clear else (U_JOIN, U_END)
    if not single and not fold:
        stair_posts(m, P.MINT, CONCRETE)
    eave, ridge, mid = 6.6, 7.2, (BX0 + BX1) / 2
    wx0, wx1 = (BX0, BX1 - 0.04) if m.way > 0 else (BX0 + 0.04, BX1)
    m.box("front", girder, BX0 + 0.05, BX1 - 0.05, U_JOIN, U_END, SOFFIT, FLOOR)
    m.xz("front", P.CREAM if not m.ns else P.CREAM_SHADE, [(wx0, FLOOR - 0.1), (wx1, FLOOR - 0.1), (wx1, eave), (mid, ridge), (wx0, eave)], U_JOIN, U_END)
    m.box("front", wall_long, face - fd * 0.04, face, *wall_u, FLOOR - 0.1, eave)
    # 橋の長い壁の窓と帯

    def window_x(u, w, z0, z1):
        m.box("front", WHITE, face, face + fd * 0.05, u - w / 2 - 0.15, u + w / 2 + 0.15, z0 - 0.15, z1 + 0.15)
        m.box("front", P.LIT, face, face + fd * 0.08, u - w / 2, u + w / 2, z0, z1)

    if clear:
        m.box("front", band, face, face + fd * 0.05, *wall_u, FLOOR + 0.12, FLOOR + 0.42)
    else:
        m.box("front", band, BX1, BX1 + 0.05, U_JOIN, stair_u[0] - 0.12, FLOOR + 0.12, FLOOR + 0.42)
        m.box("front", band, BX1, BX1 + 0.05, stair_u[1], U_END, FLOOR + 0.12, FLOOR + 0.42)       # 階段より外の短い壁
    if m.s > 0 and not m.snow and not clear:     # 奥のホームでは短い壁の上の端だけが階段の屋根の上に覗き、白い点に見えるので、屋根と同じトタンの水切りで覆う（雪では壁の色の方がなじむ）
        m.box("front", roof, BX1, BX1 + 0.06, stair_u[1], U_END, eave - 1.0, eave)
    pitch = (U_END - U_JOIN) / 6 if clear else WINDOW_PITCH       # 階段の付かない壁は両端の壁を同じ幅にする（境で壁が広く見えない）
    for k in range(6):
        u = U_JOIN + pitch * (k + 0.5)
        if clear or u + 0.6 < stair_u[0]:
            window_x(u, 0.96, 5.36, 6.16)
    # 端の妻壁（カメラの側を向く面だけ）
    for u0, u1 in ((U_END, U_END + 0.05), (U_JOIN - 0.05, U_JOIN)):
        if m.s * (u0 + u1) < 0 and not (m.s > 0 and u0 > 0):
            m.box("front", band, BX0, BX1, u0, u1, FLOOR + 0.12, FLOOR + 0.42)
            if u0 > 0:
                m.box("front", WHITE, mid - 0.72, mid + 0.72, u0, u1 + 0.02, 5.21, 6.31)
                m.box("front", P.LIT, mid - 0.57, mid + 0.57, u0, u1 + 0.05, 5.36, 6.16)
                m.box("front", WHITE, mid - 0.14, mid + 0.14, u0, u1 + 0.07, 5.36, 6.16)
    # 屋根（瓦棒。雪では白い板と、瓦棒の跡の浅い影）
    over = 0.2
    curve = [(BX0 - over, eave - over * 0.5), (mid, ridge), (BX1 + over, eave - over * 0.5)]
    tip = U_END + (0.18 if m.s < 0 else 0.06)       # 妻壁が見える側（カメラの側）だけ軒を出す。隣に橋があれば、後から描かれる同じ断面の屋根に隠れる
    ends = sorted((m.s * (U_JOIN - 0.06), m.s * tip))
    m.add("front", roof, DM.shell(curve, *ends, 0, 0.2))
    if m.snow:
        m.add("front", P.SNOW, DM.shell(curve, *ends, 0.2, 0.32))
    for k in range(N_RIB):
        u = U_JOIN + (U_END - U_JOIN) * (k + 0.5) / N_RIB
        m.add("front", P.SNOW_LOW if m.snow else rib, DM.shell(curve, *sorted((m.s * (u - 0.14), m.s * (u + 0.14))), 0.02, 0.35 if m.snow else 0.26))
    m.box("front", P.SNOW if m.snow else rib, mid - 0.16, mid + 0.16, U_JOIN - 0.06, tip, ridge + 0.1, ridge + (0.44 if m.snow else 0.32))
    if single:
        return
    if fold:
        _fold(m, wall_stair, roof, rib, girder, band)
        return
    # 階段: 段、勾配に沿う腰壁・窓・屋根。下の口は橋と反対の側を向く
    steps(m, SU0 + 0.1, SU1 - 0.1)
    head = 1.74

    def strip(lo, hi, u0, u1, mat, x0=SX0, x1=SX1):
        m.xz(m.near, mat, [(x0, slope(x0) + lo), (x1, max(slope(x1) + lo, PLAT)), (x1, slope(x1) + hi), (x0, slope(x0) + hi)], u0, u1)

    for u0, u1 in ((SU0, SU0 + 0.16), (SU1 - 0.16, SU1)):
        strip(-0.55, head, u0, u1, wall_stair)
    out = SU0 if m.s > 0 else SU1            # カメラの側を向く面
    d = -1 if m.s > 0 else 1
    strip(-0.55, -0.25, *sorted((out, out + d * 0.06)), girder)
    strip(0.10, 0.40, *sorted((out, out + d * 0.05)), band)
    n = 3
    span = (SX1 - SX0) / n
    for k in range(n):
        a, b = SX0 + span * k + 0.26, SX0 + span * (k + 1) - 0.26
        strip(0.58, 1.50, *sorted((out, out + d * 0.05)), WHITE, a - 0.15, b + 0.15)
        strip(0.72, 1.36, *sorted((out, out + d * 0.08)), P.LIT, a, b)
    # 階段の屋根: 勾配に沿う切妻
    cu = (SU0 + SU1) / 2
    prof = [(SU0 - 0.18, -0.06), (cu, 0.30), (SU1 + 0.18, -0.06)]

    def sloped(x0, x1, lo, hi, mat):
        ring = [(u, z + lo) for u, z in prof] + [(u, z + hi) for u, z in reversed(prof)]
        r0, r1 = ([(x, m.s * u, slope(x) + head + z) for u, z in ring] for x in (x0, x1))
        m.add(m.near, mat, DM._prism(r0, r1))

    sloped(SX0, SX1 + 0.2, 0, 0.18, roof)
    if m.snow:
        sloped(SX0, SX1 + 0.2, 0.18, 0.30, P.SNOW)
    for k in range(5):
        x = SX0 + (SX1 - SX0) * (k + 0.5) / 5
        sloped(x - 0.13, x + 0.13, 0.02, 0.33 if m.snow else 0.24, P.SNOW_LOW if m.snow else rib)
    m.box(m.near, dark, SX0, SX0 + 0.05, SU0 + 0.16, SU1 - 0.16, FLOOR - 0.3, FLOOR + head)
    # 下の口: 奥は灯りの点いた通路（夜に光る）、枠と黄色の案内板
    if m.way > 0:                # 反転した形の口はカメラの反対を向く。灯りを置くと、下の縁から 1px の白い点が覗く（#1379）
        m.box(m.near, P.LAMP, SX1 - 0.40, SX1 - 0.35, SU0 + 0.1, SU1 - 0.1, PLAT, PLAT + head)
    m.box(m.near, trim, SX1 - 0.02, SX1 + 0.08, SU0, SU0 + 0.26, PLAT, PLAT + head)
    m.box(m.near, trim, SX1 - 0.02, SX1 + 0.08, SU1 - 0.26, SU1, PLAT, PLAT + head)
    m.box(m.near, YELLOW, SX1 - 0.02, SX1 + 0.12, SU0 + 0.1, SU1 - 0.1, PLAT + head - 0.38, PLAT + head)


# ---------------------------------------------------------------- 描く
def _shoot(path, shown, obs):
    for ob in obs:
        ob.visible_camera = ob in shown
    return DM._shoot(path)


def _ids(path, shown, obs, code_of):
    """影もぼかしも無い 1 サンプルの番号の絵（12 の倍数。透明は 0）"""
    scene, sun = bpy.context.scene, bpy.data.lights["sun"]
    keep = [(ob, ob.data.materials[0]) for ob in obs]
    for ob in obs:
        ob.data.materials[0] = DM._id_material(code_of(ob))
    old = scene.eevee.taa_render_samples, scene.render.filter_size
    scene.eevee.taa_render_samples, scene.render.filter_size, sun.use_shadow = 1, 0.01, False
    im = _shoot(path, shown, obs)
    scene.eevee.taa_render_samples, scene.render.filter_size = old
    sun.use_shadow = True
    for ob, mat in keep:
        ob.data.materials[0] = mat
    num = np.rint(im[..., 0] / 12).astype(int) * 12
    num[im[..., 3] < 128] = 0
    return num


def _objects(s, snow=False, ns=False, kind="plain", way=1):
    m = Kit(s, snow, ns, kind, way)
    _bridge(m)
    obs = []
    for i, ((layer, spec), geos) in enumerate(m.parts.items()):
        verts, faces = merge(geos)
        if way < 0:                                              # 線路の向きに反転（ホームの床は別に作るので、端の形は変わらない）
            verts = [type(v)((-v.x, v.y, v.z)) for v in verts]
        if ns:                                                   # x で裏返して 90 度回す: (x, y) → (-y, -x)
            verts = [type(v)((-v.y, -v.x, v.z)) for v in verts]
        ob = mesh_object(f"kosen_{i}", verts, faces, P.make(spec))
        recalc_normals(ob)
        ob["layer"], ob["special"] = layer, (spec[4] if spec[0] == "flat" and spec[4] else "")
        obs.append(ob)
    return obs


def _ground_shadow(path, s, ns, kind="plain", way=1):
    """自分のタイルの地面に落ちる影（真偽）。タイルの境で切れないように、向かいのタイルの橋も置いて落とす"""
    for side in (s, -s) if kind == "single" else (s,):       # 橋だけの形は、ホームの側の隣にも橋が続く
        for ob in _objects(-s, False, ns, kind, way):
            if ns:
                ob.location.x = side * 10
            else:
                ob.location.y = -side * 10
    casters = [ob for ob in bpy.context.scene.objects if ob.type == "MESH"]
    plane = mesh_object("kosen_ground", *DM.box(-9, 9, -9, 9, -0.06, -0.05), DM._make(flat("kosen_white", (0.5, 0.5, 0.5))))
    obs = casters + [plane]
    lit = _shoot(path[:-4] + "_sh.png", [plane], obs)[..., 1].astype(float)
    sun = bpy.data.lights["sun"]
    sun.use_shadow = False
    bare = _shoot(path[:-4] + "_sh0.png", [plane], obs)[..., 1].astype(float)
    sun.use_shadow = True
    dark = (lit < bare * 0.72).astype(int)
    reach = range(-SCALE, SCALE + 1)
    near = sum(np.roll(dark, (a, b), (0, 1)) for a in reach for b in reach)   # 3x3（256 は 5x5）の多数決で、筋交いの影の 1px の櫛を消す
    solid = near > len(reach) ** 2 // 2
    for grow in (True,) * (2 * SCALE) + (False,) * (2 * SCALE):        # 柱と筋交いの影の間に残る数画素の日なたを埋める（広げてから縮める）
        ring = [np.roll(solid, (a, b), (0, 1)) for a in (-1, 0, 1) for b in (-1, 0, 1)]
        solid = np.logical_or.reduce(ring) if grow else np.logical_and.reduce(ring)
    if kind != "plain":       # 縁から 1 画素だけ飛び出た影を消す
        solid &= sum(np.roll(solid, (a, b), (0, 1)).astype(int) for a in (-1, 0, 1) for b in (-1, 0, 1)) > 4
    return solid & D.building_ground(None)


def _fill_pinholes(back, front):
    """奥と手前を重ねても透ける 1 画素の穴（上下左右が塗られている。屋根の合わせ目・筋交いの角）を、左の隣の色で塞ぐ"""
    seen = (back[..., 3] > 0) | (front[..., 3] > 0)
    hole = ~seen & np.logical_and.reduce([np.roll(seen, d, a) for a in (0, 1) for d in (1, -1)])
    for y, x in zip(*np.nonzero(hole)):
        im = front if front[y, x - 1, 3] else back
        im[y, x] = im[y, x - 1]


def _draw(path, layout, snow, orbits, way=1):
    """1 つの配置・季節の {"back": パス, "front": パス} と、線路に落ちる影（真偽）"""
    s, ns = (-1 if layout & 8 else 1), not layout & 1
    clear_models()
    kind = kind_of(layout, way)
    obs = _objects(s, snow, ns, kind, way)
    base, turn = orbits[layout]
    for ob in () if kind == "single" else RP.build_platform(base, snow, RP.OUTER_EXT if s > 0 else 0.0, turn):
        ob.rotation_euler.z = math.radians(-90 * turn)
        ob["layer"], ob["special"] = "back" if s > 0 else "front", ""
        obs.append(ob)
    back = [ob for ob in obs if ob["layer"] == "back"]
    full, only = _shoot(path, obs, obs), _shoot(path[:-4] + "_b.png", back, obs)
    top = _ids(path[:-4] + "_top.png", obs, obs, lambda ob: _code(0 if ob["layer"] == "front" else 1))

    def special(ob):
        return _code(SPECIAL_NAMES.index(ob["special"])) if ob["special"] else 0

    num = {"front": _ids(path[:-4] + "_idf.png", obs, obs, special), "back": _ids(path[:-4] + "_idb.png", back, obs, special)}
    cut_alpha(full, KEEP)
    cut_alpha(only, KEEP)
    full[(top == _code(1)) | ((top == 0) & (only[..., 3] > 0)), 3] = 0
    _fill_pinholes(only, full)
    paths = {}
    for layer, im in (("back", only), ("front", full)):
        p = paths[layer] = path[:-4] + f"_{layer}.png"
        mask = np.zeros_like(im)
        mask[..., 0] = num[layer]
        mask[..., 3] = np.where((num[layer] > 0) & (im[..., 3] > 0), 255, 0)
        save_rgba(p, im)
        if s < 0 and layer == "front" and kind != "single":
            RP._fill_platform_edge(p, base, turn)      # 手前のホームの下の辺の透け（低いホームと同じ処理）
        save_rgba(p[:-4] + "_mask.png", mask)
    return paths, _ground_shadow(path, s, ns, kind, way) & (load_rgba8(paths["back"])[..., 3] == 0)


def station_bridge_sheet(sheet, work, way=1):
    """跨線橋のシート（16 layout × 夏・雪 × 奥・手前）。線路に落ちる影だけが半透明"""
    set_anchor(GROUND_CY + D.BUILDING_DROP)
    orbits = RP.platform_orbits()
    name = os.path.basename(sheet)[:-4]
    cells, shadows = {}, {}
    layouts, seasons = P.asked(FOOTBRIDGE_LAYOUTS)
    eevee = bpy.context.scene.eevee
    samples, eevee.taa_render_samples = eevee.taa_render_samples, SAMPLES
    for snow in seasons:
        for layout in layouts:
            paths, shadow = _draw(os.path.join(work, f"{name}_l{layout}_{'snow' if snow else 'summer'}.png"), layout, snow, orbits, way)
            row = FOOTBRIDGE_SNOW_ROW * snow
            cells[(row, layout)], cells[(row + 1, layout)] = paths["back"], paths["front"]
            shadows[(row, layout)] = shadow
    eevee.taa_render_samples = samples
    empty = save_empty_cell(work, name)
    cells[FOOTBRIDGE_ICON_CELL] = cells[FOOTBRIDGE_CURSOR_CELL] = empty
    make_sheet(cells, FOOTBRIDGE_ROWS, FOOTBRIDGE_COLS, sheet)
    im = load_rgba8(sheet).copy()
    im[(im[..., :3] == TRANSPARENT).all(axis=2), 3] = 0
    for (r, c), shadow in shadows.items():
        im[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL][shadow] = (0, 0, 0, SHADOW_A)
    save_rgba(sheet, im)
