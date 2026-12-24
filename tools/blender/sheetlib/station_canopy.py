"""ホームの上屋つきの低いホーム（building の stop。AMI の ami_rail_platform_canopy。#1330）のシート。平地の直線だけの 16 配置。

床は低いホーム（rail_platform.py の build_platform）そのままで、その上に、中央 1 列の Y 形の柱と V 字の赤さび色の屋根、ベンチ・自動販売機・
灯り・駅名の板（文字なし）を建てる。上屋の影が床に落ちるので、床と上屋は 1 枚で描く。

座標: x = 線路に沿う向き（東が正）、u = 線路の中心からホームの側への距離、z = 上。奥は y = u、手前は y = -u。南北は東西の形を 90 度回す。
続く端は屋根をタイルの辺から SEAM_EXT だけ外へ延ばし、隣のマスの物はカメラに映さずに置いて影だけを落とす（影がマスの境で切れないように）。
配置の番号は rail_platform.py の先頭の 0〜15。0〜7 が奥の絵、8〜15 が手前の絵。

シートの並び（tools/blender/sheet_rows.py の CANOPY_*）: 列 = layout、行 0 = 夏・行 1 = 雪。右端の列の行 0・1 はアイコン・カーソル（ここでは空けておく）
"""
import math
import os

from sheet_rows import CANOPY_COLS, CANOPY_CURSOR_CELL, CANOPY_ICON_CELL, CANOPY_LAYOUTS, CANOPY_ROWS

from . import station_parts as P
from .cells import GROUND_CY, make_sheet, save_empty_cell
from .core import clear_models, merge, mesh_object, set_anchor
from .depot import BUILDING_DROP, _depot_render_layer
from .depot_model import IRON, RED, STEEL, WHITE, _make, box, company, ex_x, flat
from .rail_platform import OUTER_EXT, PLAT_Z, SEAM_EXT, _fill_platform_edge, build_platform, platform_orbits

Z = PLAT_Z               # 床の上面。柱は x = ±2.5（5 おき = タイルを 2 つに割る）で、AMI の架線柱（x = 0）・pak128 の架線柱（x = ±5）と重ならない
WOOD, WOOD_LT, WOOD_DK, TIN, TIN_RIB, MINT, LAMP = P.WOOD, P.WOOD_LT, P.WOOD_DK, P.TIN, P.TIN_RIB, P.MINT, P.LAMP
GUTTER = flat("uw_gutter", (0.075, 0.06, 0.055), 0.8)
FOOT = flat("uw_foot", (0.40, 0.40, 0.38), 0.9)
BOARD = flat("uw_board", (0.86, 0.87, 0.84), 0.6)


class Kit:
    """上屋 1 マスの部品の入れ物。side = 1 が奥、-1 が手前。x の範囲は dx だけずらす（隣のマスの影のため）"""

    def __init__(self, side, dx=0.0, snow=False, vx=1):
        self.side, self.dx, self.parts, self.snow = side, dx, {}, snow
        self.vx = vx                   # 線路に沿う向きのうち、カメラに見える側（東西は東 = 1、90 度回した南北は南 = 元の西 = -1）

    def add(self, mat, *geos):
        self.parts.setdefault(mat, []).extend(geos)

    def box(self, mat, x0, x1, u0, u1, z0, z1):
        ys = sorted((self.side * u0, self.side * u1))
        self.add(mat, box(min(x0, x1) + self.dx, max(x0, x1) + self.dx, *ys, z0, z1))

    def along(self, mat, pts, x0, x1):
        """(u, z) の多角形を線路に沿って押し出す"""
        self.add(mat, ex_x([(self.side * u, z) for u, z in pts], x0 + self.dx, x1 + self.dx))

    def cap(self, x0, x1, u0, u1, z, t=0.14):
        """屋根の外の物に載る雪"""
        if self.snow:
            self.box(P.SNOW, x0, x1, u0, u1, z, z + t)

    # ---- 小物
    def bench(self, x, u, seat, rest, w=1.7, back=1):
        """ベンチ。back = 1 は背もたれが線路と反対の側（線路を向いて座る）、-1 は逆、0 は背中合わせの 2 列"""
        for sx in (-1, 1):
            self.box(IRON, x + sx * (w / 2 - 0.3) - 0.14, x + sx * (w / 2 - 0.3) + 0.14, u - 0.2, u + 0.2, Z, Z + 0.26)
        d = 0.52 if back == 0 else 0.3
        self.box(seat, x - w / 2, x + w / 2, u - d, u + d, Z + 0.26, Z + 0.40)
        b = u if back == 0 else u + back * 0.28
        self.box(rest, x - w / 2, x + w / 2, b - 0.09, b + 0.09, Z + 0.40, Z + 0.84)

    def vending(self, x, u, body):
        """自動販売機。奥は線路の側、手前は線路に沿う向きのうちカメラに見える側に面を向ける。見本の窓は夜に光る"""
        w, d, h = (0.46, 0.36, 1.30) if self.side > 0 else (0.36, 0.46, 1.30)
        self.box(body, x - w, x + w, u - d, u + d, Z, Z + h)
        self.box(P.SNOW if self.snow else WHITE, x - w, x + w, u - d, u + d, Z + h, Z + h + (0.14 if self.snow else 0.05))
        for mat, z0, z1 in ((LAMP, Z + 0.60, Z + h - 0.10), (STEEL, Z + 0.12, Z + 0.40)):
            if self.side > 0:
                self.box(mat, x - w + 0.1, x + w - 0.1, u - d - 0.03, u - d, z0, z1)
            else:
                f = x + self.vx * w
                self.box(mat, f, f + self.vx * 0.03, u - d + 0.1, u + d - 0.1, z0, z1)

    def name_board(self, x, u, post, w=2.1):
        """駅名の板（文字なし）。白い板の下に会社の色の帯。両面とも同じ"""
        for sx in (-1, 1):
            self.box(post, x + sx * (w / 2 - 0.14) - 0.14, x + sx * (w / 2 - 0.14) + 0.14, u - 0.1, u + 0.1, Z, Z + 0.62)
        self.box(company("uw_board", 0.36), x - w / 2, x + w / 2, u - 0.13, u + 0.13, Z + 0.56, Z + 0.84)
        self.box(BOARD, x - w / 2, x + w / 2, u - 0.13, u + 0.13, Z + 0.84, Z + 1.38)
        self.cap(x - w / 2, x + w / 2, u - 0.16, u + 0.16, Z + 1.38)

    def lamp(self, x, u, post, top=2.62):
        """ホームの灯り。柱の上に、線路に沿う向きの蛍光灯の灯具（笠と光る面）"""
        self.box(post, x - 0.14, x + 0.14, u - 0.14, u + 0.14, Z, top)
        self.box(LAMP, x - 0.62, x + 0.62, u - 0.18, u + 0.18, top, top + 0.26)
        self.box(P.SNOW if self.snow else IRON, x - 0.68, x + 0.68, u - 0.22, u + 0.22, top + 0.26, top + (0.44 if self.snow else 0.36))

    def clock(self, x, u, z, r=0.36):
        """屋根の端に吊る丸い時計。カメラに見える端に向ける。文字盤は光る色にして白く見せる"""
        v = self.vx

        def ring(k):
            return [(u + k * math.cos(math.pi * i / 8), z + k * math.sin(math.pi * i / 8)) for i in range(16)]

        def span(p, q):
            return sorted((x + v * p, x + v * q))
        self.along(IRON, ring(r + 0.09), *span(-0.14, 0))
        self.along(LAMP, ring(r), *span(0, 0.03))
        self.box(IRON, *span(0.03, 0.05), u - 0.07, u + 0.07, z - 0.03, z + r - 0.1)
        self.box(IRON, *span(-0.14, 0), u - 0.07, u + 0.07, z + r, z + r + 0.35)


def span(kind, ext, stop):
    """屋根の x の範囲。続く端はタイルの辺 + ext、切れた端は stop（端のマス）で止める"""
    return (-stop if kind in ("single", "west") else -5 - ext), (stop if kind in ("single", "east") else 5 + ext)


def ticks(x0, x1, step, phase=0.0):
    """タイルを割り切る間隔の位置（範囲の中だけ）"""
    n = round(10 / step)
    return [x for x in (-5 + step * (k + phase) for k in range(-1, n + 2)) if x0 <= x <= x1]


A_UN, A_UF = 3.10, 4.90      # 線路の側の軒・外の軒
A_ZC, A_ZE, A_T = 2.10, 2.38, 0.12   # 谷・軒の高さ、屋根の厚み


def _canopy(k, kind, ext):
    """1 列の柱と、谷のある V 字の屋根（赤さび色のトタン）。端のマスは最初の柱で屋根が終わり、その先は空の下に灯り・駅名の板・ベンチか自動販売機"""
    un, uf, zc, ze, t = A_UN, A_UF, A_ZC, A_ZE, A_T
    uc = (un + uf) / 2                                       # 谷と柱
    near = un if k.side > 0 else uf                          # カメラに近い軒（灯りを吊る側）
    inward = 1 if k.side > 0 else -1
    x0, x1 = span(kind, ext, 3.0 if kind == "single" else -2.0)   # 端のマスは最初の柱のすぐ先で屋根を止める
    lift = 0.18 if k.snow else 0.12
    roof, rib = (P.SNOW, P.SNOW_LOW) if k.snow else (TIN, TIN_RIB)
    k.along(TIN, [(un, ze), (uc, zc), (uf, ze), (uf, ze + t), (uc, zc + t), (un, ze + t)], x0, x1)
    if k.snow:
        k.along(roof, [(un, ze + t), (uc, zc + t), (uf, ze + t), (uf, ze + t + 0.10), (uc, zc + t + 0.14), (un, ze + t + 0.10)], x0, x1)
    for x in ticks(x0 + 0.2, x1 - 0.2, 1.25, 0.5):       # 瓦棒（雪では、下の瓦棒の跡の浅い影）
        for a, b in ((un, uc), (uf, uc)):
            k.along(rib, [(a, ze + t), (b, zc + t), (b, zc + t + lift), (a, ze + t + lift)], x - 0.15, x + 0.15)
    k.box(P.SNOW_LOW if k.snow else GUTTER, x0, x1, uc - 0.17, uc + 0.17, zc + t, zc + t + 0.16)          # 谷のとい
    for u, d in ((un, -0.12), (uf, 0.12)):                # 鼻隠し
        k.box(WOOD, x0, x1, u, u + d, ze - 0.20, ze + t + 0.10)      # 下の縁を下げ、奥のホームの端の日なたが軒の下に点線でのぞくのを隠す
        if k.snow:                                        # 雪では軒の縁を赤さび色のまま残す（縁まで白いと、雪の地面と見分けられない）。
            k.box(TIN, x0, x1, u - 0.12, u + 0.12, ze + t - 0.04, ze + t + 0.24)   # 向こうの軒の線が 1px の点線にならない太さ
    for x, end in ((x0, kind in ("single", "west")), (x1, kind in ("single", "east"))):   # 切れた端の破風
        if end:
            d = -0.12 if x < 0 else 0.12
            k.along(WOOD, [(un - 0.12, ze - 0.16), (uc, zc - 0.16), (uf + 0.12, ze - 0.16), (uf + 0.12, ze + t + 0.10), (uc, zc + t + 0.10), (un - 0.12, ze + t + 0.10)],
                    min(x, x + d), max(x, x + d))
    for x in ticks(x0, x1, 5, 0.5):
        k.box(FOOT, x - 0.29, x + 0.29, uc - 0.29, uc + 0.29, Z, Z + 0.20)
        k.box(MINT, x - 0.19, x + 0.19, uc - 0.19, uc + 0.19, Z + 0.20, zc)
        for u in (un + 0.25, uf - 0.25):                  # Y の腕
            k.along(MINT, [(uc, 1.30), (uc, 1.66), (u, ze - 0.02), (u, ze - 0.34)], x - 0.15, x + 0.15)
    for x in ticks(x0 + 0.8, x1 - 0.8, 5, 0.0) if kind != "single" else (0,):     # 柱と柱の間の軒の下に吊る灯り
        if abs(x) < 4.2:
            x += 0.4 * k.vx if kind == "single" else 0    # 自動販売機の光る窓と離す
            k.box(LAMP, x - 0.75, x + 0.75, near + inward * 0.02, near + inward * 0.30, ze - 0.56, ze - 0.18)
    if kind == "mid":
        k.bench(0, uc, WOOD_LT, WOOD, 2.2, 0)
    elif kind == "single":
        k.bench(0.0, uc, WOOD_LT, WOOD, 2.0, 0)
        k.vending(-1.7 * k.vx, uc, RED)
        k.clock((x1 + 0.16) * k.vx, uc, 1.70)
    else:
        o = -1 if kind == "west" else 1                    # 切れた端の向き
        us = uc - 0.1
        k.name_board(o * 1.15, us, WOOD_DK, 1.8)
        k.lamp(o * 2.75, us, MINT)
        if kind == "west":
            k.vending(0.35, us, RED)          # 屋根の下に入れない（明かりの窓が、軒の隙間から点でのぞく）
        else:
            k.bench(-1.0, us, WOOD_LT, WOOD, 1.6, 1)


def _objects(kind, side, turn, snow):
    """そのマスの上屋の物と、続く側の隣のマスの物（影だけ）。(物, カメラに映すか) の並び"""
    out = []
    todo = [(kind, 0.0, SEAM_EXT, True)]
    if kind in ("mid", "east"):
        todo.append(("mid", -10.0, -SEAM_EXT - 0.02, False))
    if kind in ("mid", "west"):
        todo.append(("mid", 10.0, -SEAM_EXT - 0.02, False))
    for knd, dx, ext, seen in todo:
        k = Kit(side, dx, snow, -1 if turn else 1)
        _canopy(k, knd, ext)
        for i, (spec, geos) in enumerate(k.parts.items()):
            ob = mesh_object(f"uw_{knd}_{dx:.0f}_{i}", *merge(geos), _make(spec))
            ob.rotation_euler.z = math.radians(turn)
            out.append((ob, seen))
    return out


def _kind(layout):
    """配置 → (東西の形での端の種類, 線路の側 1 = 奥・-1 = 手前, 回す角度)。90 度回すと西の端が南、東の端が北になる"""
    ns = not layout & 1
    south_east, north_west = bool(layout & 2), bool(layout & 4)
    west, east = (south_east, north_west) if ns else (north_west, south_east)
    kind = "single" if west and east else "west" if west else "east" if east else "mid"
    return kind, -1 if layout & 8 else 1, 90 if ns else 0


def station_canopy_sheet(sheet, work):
    """上屋つきのホームのシート（16 layout × 夏・雪。1 つの配置は奥か手前の 1 枚）"""
    set_anchor(GROUND_CY + BUILDING_DROP)
    orbits = platform_orbits()
    name = os.path.basename(sheet)[:-4]
    cells = {}
    layouts, seasons = P.asked(CANOPY_LAYOUTS)
    for snow in seasons:
        for layout in layouts:
            clear_models()
            kind, side, turn = _kind(layout)
            base, turns = orbits[layout]
            floor = build_platform(base, snow, OUTER_EXT if side > 0 else 0.0, turns)
            for ob in floor:
                ob.rotation_euler.z = math.radians(-90 * turns)
            objs = _objects(kind, side, turn, snow)
            path = _depot_render_layer(f"{name}_l{layout}_{'snow' if snow else 'summer'}", floor + [o for o, _ in objs],
                                       floor + [o for o, seen in objs if seen])
            if side < 0:
                _fill_platform_edge(path, base, turns)
            cells[(int(snow), layout)] = path
    empty = save_empty_cell(work, name)
    cells[CANOPY_ICON_CELL] = cells[CANOPY_CURSOR_CELL] = empty
    make_sheet(cells, CANOPY_ROWS, CANOPY_COLS, sheet)
