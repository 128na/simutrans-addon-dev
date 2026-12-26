"""ホームの上屋つきの低いホーム（building の stop。AMI の ami_rail_platform_canopy。#1330）のシート。低いホームと同じ 112 配置（平地・斜め・坂。#1354）。

床は低いホーム（rail_platform.py の build_platform）そのままで、その上に、中央 1 列の Y 形の柱と V 字の赤さび色の屋根、ベンチ・自動販売機・
灯り・駅名の板（文字なし）を建てる。上屋の影が床に落ちるので、床と上屋は 1 枚で描く。

座標: x = 線路に沿う向き（東が正）、u = 線路の中心からホームの側への距離、z = 上。奥は y = u、手前は y = -u。南北は東西の形を 90 度回す。
続く端は屋根をタイルの辺から SEAM_EXT だけ外へ延ばし、隣のマスの物はカメラに映さずに置いて影だけを落とす（影がマスの境で切れないように）。
配置の番号は rail_platform.py の先頭のとおり。平地と坂は 8〜15 の側（ビット 3）が手前の絵、ほかは奥の絵。奥と手前に分ける配置は platform_layout.canopy_split。
坂は、屋根も床の坂に沿って傾け、柱は鉛直に立てる（Slope）。斜めは、細い屋根をホームの外の縁の上に通す（DIAG）。

床の光（#1419）: 灯具の下の床に、街灯・高架下の店と同じ半透明の発光色を置く（_pool・_add_lights）。床と光は 1 枚の絵に入れられない（1 画素は不透明か
半透明のどちらか）ので、床が奥の絵の配置は光を手前の絵に、床が手前の絵の配置は光の所だけ床を奥の絵へ移して、手前の絵のその画素を光にする。
奥の絵の 2 段目（backimage の高さ 1）には置けない（本体の get_drawn_height が建物を 8 段高く数え、上に高架を引けなくなる）。
光は、車両が重なる線路の側へ届かせない（手前の絵は車両の後に描かれる）。光の下の床は、昼に光の灰色が重なった後で元の色になるよう、先に明るくする。

屋根・柱・灯りの形は Look で差し替える。既定（TIN_LOOK）がこのファイルの物で、都市型の 2 物（#1451）は station_canopy_city.py。床・影・光・小物・配置は共通。
小物と床の形も Look の口（fittings・open_floor）で差し替えられる。床に開口を抜いて階段・エスカレーターを置く物（#1452）は station_canopy_stairs.py。

シートの並びは tools/blender/sheet_rows.py の canopy_cell・canopy_light_cell。右端の列の行 0・1 はアイコン・カーソル（ここでは空けておく）
"""
import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Vector

from platform_layout import base_across, canopy_lit, canopy_split, platform_is_front, rot
from sheet_rows import CANOPY_COLS, CANOPY_CURSOR_CELL, CANOPY_ICON_CELL, CANOPY_LAYOUTS, CANOPY_ROWS, canopy_cell, canopy_light_cell

from . import station_parts as P
from .cells import GROUND_CY, dither_alpha, load_rgba8, make_sheet, put_glow, render_cell, save_empty_cell, save_rgba, spread_rows, widen_columns
from .core import CELL, H, SCALE, SPECIAL, TRANSPARENT, clear_models, material, merge, mesh_object, set_anchor
from .depot import BUILDING_DROP, _depot_render_layer
from .depot_model import IRON, RED, STEEL, WHITE, _make, box, company, ex_x, flat
from .rail_platform import OUTER_EXT, PLAT_Z, RISE, SEAM_EXT, _deck_material, _fill_platform_edge, build_platform, platform_orbits

Z = PLAT_Z               # 床の上面。柱は x = ±2.5（5 おき = タイルを 2 つに割る）で、AMI の架線柱（x = 0）・pak128 の架線柱（x = ±5）と重ならない
WOOD, WOOD_LT, WOOD_DK, TIN, TIN_RIB, MINT, LAMP = P.WOOD, P.WOOD_LT, P.WOOD_DK, P.TIN, P.TIN_RIB, P.MINT, P.LAMP
GUTTER = flat("uw_gutter", (0.075, 0.06, 0.055), 0.8)
FOOT = flat("uw_foot", (0.40, 0.40, 0.38), 0.9)
BOARD = flat("uw_board", (0.86, 0.87, 0.84), 0.6)


SHADE = "shade"      # Kit.layer: カメラに映さず、影だけを落とす物


class Kit:
    """上屋 1 マスの部品の入れ物。side = 1 が奥、-1 が手前。x の範囲は dx だけずらす（隣のマスの影のため）"""

    def __init__(self, side, dx=0.0, snow=False, vx=1, fittings=None):
        self.side, self.dx, self.parts, self.snow = side, dx, {}, snow
        self.layer = "all"             # 奥と手前に分けて描くときの組（"roof" = 屋根と吊った灯り、"all" = ほか。#1354）。SHADE = カメラに映さず影だけを落とす物
        self.fittings = fittings or _fittings      # 床の小物を置く関数（Look.fittings）
        self.warp = None               # 頂点を動かす関数（坂・斜め。None は平地のまま）
        self.lights = []               # 床に落ちる光 [(灯具の x, 半径の組)]（_pool）
        self.vx = vx                   # 線路に沿う向きのうち、カメラに見える側（東西は東 = 1、90 度回した南北は南 = 元の西 = -1）

    def add(self, mat, *geos):
        if self.warp:
            geos = [([self.warp(v) for v in vs], fs) for vs, fs in geos]
        self.parts.setdefault((self.layer, mat), []).extend(geos)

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
        self.lights.append((x, POOL_POST))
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


# 床の光（楕円）: (線路の中心からの距離, 線路に沿う半径, 直角の半径)。手前の絵は停まった車両に重なるので、光の画素は線路の中心から 1.8 より外に置く
# （縁は濃さが 1 段に満たず消えるので、見える光は直角の半径の 0.86 倍ほど。test_station_dat.py）
POOL_ROOF = (3.6, 4.2, 1.9)
POOL_POST = (3.6, 2.6, 1.9)
POOL_DIAG = (2.9, 3.4, 1.15)
POOL_PEAK, POOL_SNOW = 11.0, 0.5         # いちばん明るい所の段（31 段）と、雪の絵の倍率（地が明るく、床を先に明るくする余地が少ない）
POOL_LAP = 8                             # 床が手前の絵の配置で、光の所のまわりに奥の床を余分に残す幅（px。縮小の区画が光になっても下の地面が覗かない）


def span(kind, ext, stop):
    """屋根の x の範囲。続く端はタイルの辺 + ext、切れた端は stop（端のマス）で止める"""
    return (-stop if kind in ("single", "west") else -5 - ext), (stop if kind in ("single", "east") else 5 + ext)


def ticks(x0, x1, step, phase=0.0):
    """タイルを割り切る間隔の位置（範囲の中だけ）"""
    n = round(10 / step)
    return [x for x in (-5 + step * (k + phase) for k in range(-1, n + 2)) if x0 <= x <= x1]


A_UN, A_UF = 3.10, 4.90      # 線路の側の軒・外の軒
A_ZC, A_ZE, A_T = 2.10, 2.38, 0.12   # 谷・軒の高さ、屋根の厚み


class Section:
    """屋根の断面（線路の中心からの距離と高さ）。谷のある V 字。post = 柱の位置"""

    def __init__(self, un=A_UN, uf=A_UF, zc=A_ZC, ze=A_ZE, t=A_T, uc=None, post=None, half=0.17, rib=1.25, arm=0.25):
        self.un, self.uf, self.zc, self.ze, self.t, self.half, self.rib, self.arm = un, uf, zc, ze, t, half, rib, arm
        self.uc = (un + uf) / 2 if uc is None else uc        # 谷
        self.post = self.uc if post is None else post


FLAT = Section()


def _roof(k, s, x0, x1, end0, end1, ribs=None):
    """谷のある V 字の屋根 1 続き。end0・end1 は切れた端（破風を付ける）か。ribs は瓦棒の (位置, 線路からの距離の上限)（既定はタイルを割り切る間隔）"""
    un, uc, uf, zc, ze, t = s.un, s.uc, s.uf, s.zc, s.ze, s.t
    lift = 0.18 if k.snow else 0.12
    roof, rib = (P.SNOW, P.SNOW_LOW) if k.snow else (TIN, TIN_RIB)
    k.along(TIN, [(un, ze), (uc, zc), (uf, ze), (uf, ze + t), (uc, zc + t), (un, ze + t)], x0, x1)
    if k.snow:
        k.along(roof, [(un, ze + t), (uc, zc + t), (uf, ze + t), (uf, ze + t + 0.10), (uc, zc + t + 0.14), (un, ze + t + 0.10)], x0, x1)
    shape = k.warp
    if ribs is not None:                                  # 斜め: 端だけを動かす変形を瓦棒に掛けない
        k.warp = None
    for x, far in [(x, uf) for x in ticks(x0 + 0.2, x1 - 0.2, s.rib, 0.5)] if ribs is None else ribs:       # 瓦棒（雪では、下の瓦棒の跡の浅い影）
        for a, b in ((un, uc), (uf, uc)):
            za, zb = ze + t, zc + t
            if far < uf:                                  # 斜めの端に掛かる瓦棒は、屋根のある所だけ
                if far - min(a, b) < 0.05:
                    continue
                if a > b:
                    a, za = min(a, far), zb + (za - zb) * (min(a, far) - b) / (a - b)
                else:
                    b, zb = min(b, far), za + (zb - za) * (min(b, far) - a) / (b - a)
            k.along(rib, [(a, za), (b, zb), (b, zb + lift), (a, za + lift)], x - 0.15, x + 0.15)
    k.warp = shape
    if s.half:
        k.box(P.SNOW_LOW if k.snow else GUTTER, x0, x1, uc - s.half, uc + s.half, zc + t, zc + t + 0.16)          # 谷のとい
    for u, d in ((un, -0.12), (uf, 0.12)):                # 鼻隠し
        k.box(WOOD, x0, x1, u, u + d, ze - 0.20, ze + t + 0.10)      # 下の縁を下げ、奥のホームの端の日なたが軒の下に点線でのぞくのを隠す
        if k.snow:                                        # 雪では軒の縁を赤さび色のまま残す（縁まで白いと、雪の地面と見分けられない）。
            k.box(TIN, x0, x1, u - 0.12, u + 0.12, ze + t - 0.04, ze + t + 0.24)   # 向こうの軒の線が 1px の点線にならない太さ
    for x, end in ((x0, end0), (x1, end1)):   # 切れた端の破風（平地の端のマスは、柱の側へ入れる）
        if end:
            d = -0.12 if x < 0 else 0.12
            k.along(WOOD, [(un - 0.12, ze - 0.16), (uc, zc - 0.16), (uf + 0.12, ze - 0.16), (uf + 0.12, ze + t + 0.10), (uc, zc + t + 0.10), (un - 0.12, ze + t + 0.10)],
                    min(x, x + d), max(x, x + d))


def _post(k, s, x, up=None):
    """Y 形の柱 1 本。up は坂で柱を持ち上げる量（None は平地）"""
    ground = k.warp
    if up is not None:
        k.warp = _shift(up, sink=0.35)
    p, sag = s.post, A_ZC - s.zc                            # 腕の付け根は、屋根が低ければその分だけ下げる
    k.box(FOOT, x - 0.29, x + 0.29, p - 0.29, p + 0.29, Z, Z + 0.20)
    k.box(MINT, x - 0.19, x + 0.19, p - 0.19, p + 0.19, Z + 0.20, A_ZC - sag)
    for u in (s.un + s.arm, s.uf - s.arm):                  # Y の腕
        rise = s.ze - s.zc - (A_ZE - A_ZC)
        k.along(MINT, [(p, 1.30 - sag), (p, 1.66 - sag), (u, A_ZE - 0.02 - sag + rise), (u, A_ZE - 0.34 - sag + rise)], x - 0.15, x + 0.15)
    k.warp = ground


def _shift(dz, sink=0.0):
    """dz だけ持ち上げる。床に立つ面（z = Z）は sink だけ床の中へ延ばす（坂の床とのすき間を見せない）"""
    return lambda v: Vector((v[0], v[1], v[2] + dz - (sink if v[2] <= Z + 1e-6 else 0.0)))


class Slope:
    """坂のタイルの上屋。屋根は床の坂に沿って傾け、柱と床の物は鉛直のまま持ち上げる。rise = タイルの両端の高さの差、high_plus = x の正の側が高いか"""

    def __init__(self, rise, high_plus):
        self.rise, self.high_plus = rise, high_plus

    def lift(self, x):
        return self.rise * ((x + 5) if self.high_plus else (5 - x)) / 10

    def along(self, v):
        return Vector((v[0], v[1], v[2] + self.lift(v[0])))


def _fittings(k, kind, slope, uc, x1, post):
    """ベンチ・自動販売機・時計・駅名の板・灯り。uc = 柱の列（線路の中心から）、x1 = 屋根の端、post = 灯りの柱の材質"""

    def stand(x):
        """x の所の床に立てる（坂では水平のまま持ち上げる）"""
        if slope is not None:
            k.warp = _shift(slope.lift(x), 0.30)
        return x
    if kind == "mid":
        k.bench(stand(0), uc, WOOD_LT, WOOD, 2.2, 0)
    elif kind == "single":
        k.bench(stand(0.0), uc, WOOD_LT, WOOD, 2.0, 0)
        k.vending(stand(-1.7 * k.vx), uc, RED)
        if slope is not None:
            k.warp = _shift(slope.lift(x1 * k.vx))
        k.clock((x1 + 0.16) * k.vx, uc, 1.70)
    else:
        o = -1 if kind == "west" else 1                    # 切れた端の向き
        us = uc - 0.1
        k.name_board(stand(o * 1.15), us, WOOD_DK, 1.8)
        k.lamp(stand(o * 2.75), us, post)
        if kind == "west":
            k.vending(stand(0.35), us, RED)          # 屋根の下に入れない（明かりの窓が、軒の隙間から点でのぞく）
        else:
            k.bench(stand(-1.0), us, WOOD_LT, WOOD, 1.6, 1)
    k.warp = None


def _canopy(k, kind, ext, slope=None):
    """1 列の柱と、谷のある V 字の屋根（赤さび色のトタン）。端のマスは最初の柱で屋根が終わり、その先は空の下に灯り・駅名の板・ベンチか自動販売機"""
    s = FLAT
    uc, ze = s.uc, s.ze
    near = s.un if k.side > 0 else s.uf                      # カメラに近い軒（灯りを吊る側）
    inward = 1 if k.side > 0 else -1
    x0, x1 = span(kind, ext, 3.0 if kind == "single" else -2.0)   # 端のマスは最初の柱のすぐ先で屋根を止める
    top = "all" if slope is None else "roof"                 # 平地は組を分けない（物の分け方が変わると、雪の影の画素がわずかに変わる）
    end0, end1 = kind in ("single", "west"), kind in ("single", "east")
    k.layer = top
    k.warp = slope and slope.along
    _roof(k, s, x0, x1, end0, end1)
    k.warp, k.layer = None, "all"
    for x in ticks(x0, x1, 5, 0.5):
        _post(k, s, x, slope and slope.lift(x))
    k.warp, k.layer = slope and slope.along, top
    for x in ticks(x0 + 0.8, x1 - 0.8, 5, 0.0) if kind != "single" else (0,):     # 柱と柱の間の軒の下に吊る灯り
        if abs(x) < 4.2:
            x += 0.4 * k.vx if kind == "single" else 0    # 自動販売機の光る窓と離す
            k.box(LAMP, x - 0.75, x + 0.75, near + inward * 0.02, near + inward * 0.30, ze - 0.56, ze - 0.18)
            k.lights.append((x, POOL_ROOF))
    k.warp, k.layer = None, "all"

    k.fittings(k, kind, slope, uc, x1, MINT)


def _objects(look, kind, side, turn, snow, slope=None):
    """そのマスの上屋の物と、続く側の隣のマスの物（影だけ）。(物, カメラに映すか, 組) の並びと、床の光"""
    out, pools = [], []
    todo = [(kind, 0.0, SEAM_EXT, True)]
    if kind in ("mid", "east"):
        todo.append(("mid", -10.0, -SEAM_EXT - 0.02, False))
    if kind in ("mid", "west"):
        todo.append(("mid", 10.0, -SEAM_EXT - 0.02, False))
    for knd, dx, ext, seen in todo:
        k = Kit(side, dx, snow, -1 if turn else 1, look.fittings)
        look.canopy(k, knd, ext, slope if seen else None)
        if seen:
            t = Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(side, 4, (0, 1, 0))
            pools = [(t, x, size, slope) for x, size in k.lights]
        up = 0.0 if seen or slope is None else slope.lift(5 if dx > 0 else -5)     # 坂の隣のマスは平らとみなす
        for i, ((layer, spec), geos) in enumerate(k.parts.items()):
            ob = mesh_object(f"uw_{knd}_{dx:.0f}_{i}", *merge(geos), look.make(spec))
            ob.rotation_euler.z = math.radians(turn)
            if up:
                ob.location.z = up
            out.append((ob, seen and layer != SHADE, layer))
    return out, pools


# ---------------------------------------------------------------- 斜め（#1354）
# 座標: x = 線路に沿う世界の長さ、u = 線路の中心からの直角の距離。斜めの way の 1 マスの長さは 5√2。床は u = 0.71〜3.54（線路に直角）。
# 右岸（回す前）で、ne（基本形の偶数）はタイルの角の三角（折れた線路の内側）、sw（奇数）はタイルの中心の側（外側）。屋根は床の外の縁より外へ出て、
# 三角のマスの屋根は隣の sw のマスの上に載る。隣のマスも同じ直線の同じ形なので、重なりは同じ画素になる
D_HALF = 5 / math.sqrt(2)
D_MITRE = math.tan(math.radians(22.5))      # 直線と斜めの角（45 度）の 2 等分線
# 断面は平地より細い（軒 3.10〜3.97）。閉じた斜めの 2 本の線路の真ん中（3.535）に対して対称なので、島式では両側のホームの屋根が同じ画素で重なる
# 軒の高さは平地と同じ。画面の横の斜めを下げると、手前のホームの直線との境に段と隙間が出る。手前と奥で高さを変えると、島式の屋根が二重に見える
DIAG = Section(un=3.10, uf=3.97, zc=A_ZC + 0.18, post=3.30, half=0.0, rib=5 * math.sqrt(2) / 6, arm=0.10)


def _diag_ticks(x0, x1, step, phase=0.0):
    n = round(2 * D_HALF / step)
    return [x for x in (-D_HALF + step * (i + phase) for i in range(-n, 2 * n + 1)) if x0 <= x <= x1]


def _diag_reach(s, inner, u, wide=A_UF):
    """斜めの屋根の続く端を、線路からの距離 u の所でマスの端（x = ±D_HALF）からどれだけ先へ延ばすか（負は手前で止める）。u が大きいほど短い。
    内側は直線との角の 2 等分線まで。外側は、内の軒が直線のタイルの辺まで、外の軒が直線の屋根の外の軒（wide）との角まで（屋根の間に草を見せない）"""
    if inner:
        return -D_MITRE * u
    k = max(0.0, (u - s.un) / (s.uf - s.un))
    return s.un * (1 - k) + (wide * math.sqrt(2) - s.uf) * k


def _diag_canopy(k, view, inner, cut0, cut1, ext=SEAM_EXT):
    """斜め 1 マスの上屋。view = "v"（画面の縦）・"far"・"near"（画面の横の奥・手前）、inner = 折れた線路の内側（角の三角）か、cut0・cut1 = 上・下の端が切れるか。
    続く端の形は _diag_reach"""
    s = DIAG
    far = D_HALF + ext
    stop = 1.35 if inner else 1.75
    x0, x1 = -stop if cut0 else -far, stop if cut1 else far

    def bend(v):
        x = v[0]
        if not cut0 and x <= x0 + 1e-6:
            x -= _diag_reach(s, inner, v[1])
        elif not cut1 and x >= x1 - 1e-6:
            x += _diag_reach(s, inner, v[1])
        return Vector((x, v[1], v[2]))

    def rib_end(x):
        """x の瓦棒を、屋根の斜めの端で切る所（線路からの距離の上限）"""
        for cut, out in ((cut0, -x), (cut1, x)):
            if not cut and out > 0:
                over = out + 0.15 - far
                lo, hi = _diag_reach(s, inner, s.un), _diag_reach(s, inner, s.uf)
                if over > hi:
                    return s.un + (s.uf - s.un) * (lo - over) / (lo - hi)
        return s.uf
    r0, r1 = (-stop + 0.25 if cut0 else -2 * D_HALF), (stop - 0.25 if cut1 else 2 * D_HALF)
    k.layer, k.warp = "roof", bend
    _roof(k, s, x0, x1, cut0, cut1, ribs=[(x, rib_end(x)) for x in _diag_ticks(r0, r1, s.rib, 0.5)])
    k.warp, k.layer = None, "all"
    # 柱は三角のマスの真ん中と、中心の側のマスの ±(5√2 / 3)。どちらのマスでも同じ間隔（10√2 / 3）になる
    third = 2 * D_HALF / 3
    posts = [0.0] if inner else [-1.15 if cut0 else -third, 1.15 if cut1 else third]
    for x in posts:
        _post(k, s, x)
    if inner:
        return
    ub = s.un - 0.12
    if view == "v":                                      # カメラには線路に沿う向きの面しか見えない
        k.box(LAMP, -0.75, 0.75, s.un + 0.02, s.un + 0.30, s.ze - 0.56, s.ze - 0.18)
    elif view == "far":
        k.box(LAMP, -0.75, 0.75, s.un + 0.02, s.un + 0.30, s.ze - 0.50, s.ze - 0.18)
    else:
        k.box(LAMP, -0.75, 0.75, s.uf - 0.30, s.uf - 0.02, s.ze - 0.50, s.ze - 0.18)
    _diag_fittings(k, ub, cut0, cut1)


def _diag_fittings(k, ub, cut0, cut1):
    """斜めの外側のマスの床の光・ベンチ・駅名の板。ub = ベンチの列"""
    k.lights.append((0.0, POOL_DIAG))
    k.bench(0.0, ub, WOOD_LT, WOOD, 1.7, 1)
    for cut, o in ((cut0, -1), (cut1, 1)):
        if cut and not (cut0 and cut1):
            k.name_board(o * 2.35, ub - 0.35, WOOD_DK, 1.5)


PEEP = ((3.4, 3.08), (6.4, 3.08), (5.7, 2.15), (4.3, 2.15))     # 直線との境の点から線路に沿って先への距離と、線路からの距離（床の端に届く所から）


class Look:
    """上屋の屋根・柱・灯りの組。station_canopy_sheet に渡す"""
    canopy = staticmethod(_canopy)              # 平地の直線と坂の 1 マス
    diag_canopy = staticmethod(_diag_canopy)    # 斜めの 1 マス
    fittings = staticmethod(_fittings)          # 平地の直線と坂の、床の小物
    make = staticmethod(_make)                  # 材質の組 → 材質
    diag = DIAG                                 # 斜めの屋根の幅（影を落とす隣の屋根も同じ）
    diag_shade = ((DIAG.un, DIAG.ze), (DIAG.uc, DIAG.zc), (DIAG.uf, DIAG.ze), (DIAG.uf, DIAG.ze + DIAG.t), (DIAG.uc, DIAG.zc + DIAG.t), (DIAG.un, DIAG.ze + DIAG.t))   # その断面
    peep = PEEP                                 # 直線との境の切れ込みの下に足す床
    trim = False                                # 手前の絵の、マスの列の外の画素を消すか（_trim_front）

    def open_floor(self, floor, layout):
        """床の物（回した後）に開口を抜く。既定は何もしない"""


TIN_LOOK = Look()


def _diag_objects(look, base, turns, view, snow):
    """斜めのマスの上屋の物と、続く側の先の屋根（影だけ）"""
    inner = not base & 1
    cut0, cut1 = bool(base & 2), bool(base & 4)
    mid = (2.5, 2.5) if inner else (-2.5, -2.5)
    kits = []
    k = Kit(1, 0.0, snow, 1 if turns == 0 else -1)
    look.diag_canopy(k, view, inner, cut0, cut1)
    up, up_cut = (-1, cut0) if turns == 0 else (1, cut1)      # 画面の上の端
    peep = []
    if view == "v" and not inner and not up_cut:
        # 直線との境で、2 つの屋根の間の切れ込みから見通す先は、ホームの床の角の外になる。そこだけ床を足して草を見せない（斜めが続く所では隣のマスの床と重なる）
        peep = [Vector((up * (D_HALF + t), u, z)) for z in (Z, Z - 0.05) for t, u in look.peep]
    kits.append((k, True))
    s = look.diag
    for cut, o in ((cut0, -1), (cut1, 1)):
        if not cut:                                       # 続く先の屋根の影
            k = Kit(1, 0.0, snow)
            a = D_HALF + SEAM_EXT + 0.01
            k.warp = lambda v, s=s, o=o: Vector((v[0] + o * _diag_reach(s, inner, v[1]), v[1], v[2]))     # 見える屋根の斜めの端から続ける
            k.along(TIN, look.diag_shade, *sorted((o * a, o * (a + 8))))
            kits.append((k, False))
    out = []
    place = Matrix.Translation((*rot(mid, turns), 0.0)) @ Matrix.Rotation(math.radians(-45 - 90 * turns), 4, "Z")
    for n, (k, seen) in enumerate(kits):
        for i, ((layer, spec), geos) in enumerate(k.parts.items()):
            verts, faces = merge(geos)                    # 頂点を世界の座標にする（まだらの模様が 1 タイルの周期で決まり、隣のマスの重なりと同じ画素になる）
            ob = mesh_object(f"uw_diag_{n}_{i}", [place @ Vector(v) for v in verts], faces, look.make(spec))
            out.append((ob, seen, layer))
    if peep:
        faces = [(0, 1, 2, 3), (7, 6, 5, 4), *((i, i + 4, (i + 1) % 4 + 4, (i + 1) % 4) for i in range(4))]
        out.append((mesh_object("uw_diag_peep", [place @ v for v in peep], faces, _deck_material(snow)), True, "all"))
    return out, [(place, x, size, None) for x, size in kits[0][0].lights]


# ---------------------------------------------------------------- 床の光（#1419）
def _pool(pools):
    """床の光の濃さ（31 段の段の数）。pools は [(部品の座標 → 世界の行列, 灯具の x, 半径の組, 坂)]。画素を床の面へ戻して、面の上の楕円で決める"""
    yy, xx = np.mgrid[0:CELL, 0:CELL] + 0.5
    s = (xx - CELL / 2) / (CELL / 40)                                    # x + y
    up = 16 * SCALE / H                                                  # 高さ 1 の画素
    out = np.zeros((CELL, CELL))
    for place, x0, (u0, along, across), slope in pools:
        back = place.inverted()
        z0, dz = Z + (slope.lift(0.0) if slope else 0.0), (slope.lift(1.0) - slope.lift(0.0) if slope else 0.0)
        a, b = back[0][0], back[0][1]                                    # 線路に沿う位置 = a x + b y（坂は平地の形だけで、ずれは無い）
        q = (yy - GROUND_CY - BUILDING_DROP + up * (z0 + dz * (a + b) / 2 * s)) / (CELL / 80 - up * dz * (a - b) / 2)   # x − y
        wx, wy = (s + q) / 2, (s - q) / 2
        x = a * wx + b * wy + back[0][3]
        u = back[1][0] * wx + back[1][1] * wy + back[1][3]
        r = np.hypot((x - x0) / along, (u - u0) / across)
        out = np.maximum(out, np.where(r < 1, 0.5 + 0.5 * np.cos(math.pi * np.minimum(r, 1)), 0) * POOL_PEAK)
    return out


def _floor_seen(name, everything, floor, show):
    """床の上面が見えている画素。物の材質を差し替えるので、絵を描いた後に呼ぶ"""
    scene = bpy.context.scene
    saved = scene.render.filter_size, scene.eevee.taa_render_samples
    scene.render.filter_size, scene.eevee.taa_render_samples = 0.01, 1
    on, off = (material(f"canopy_id_{k}", (0, 0, 0)) for k in ("floor", "other"))
    node = on.node_tree.nodes["Principled BSDF"]
    node.inputs["Emission Color"].default_value, node.inputs["Emission Strength"].default_value = (1, 1, 1, 1), 1.0
    for ob in everything:
        ob.visible_camera = ob in show
        mats = ob.data.materials
        for i in range(len(mats)):
            mats[i] = on if ob in floor else off
    ids = load_rgba8(render_cell(name + "_ids"))
    scene.render.filter_size, scene.eevee.taa_render_samples = saved
    return (ids[..., 3] >= 128) & (ids[..., 0] >= 200)


def _under_glow(rgb, alpha):
    """光の下に置く床の色と、光の濃さ。昼に光の灰色（window_lit2 の昼の色）が重なった後で、元の色 rgb に戻る床の色を、本体の混ぜ方（colorpixcopy。
    画面は赤 5・緑 6・青 5 ビット、pak の不透明の画素は各色 5 ビット）で逆に引く。明るい雪で戻しきれない画素は、3 色を同じだけ 1 段（8）暗くする
    （青だけが下がると、雪がクリーム色のしみに見える）。暗くする画素は光の縁ほど不規則に減らし（一様だと灰色の円が見える）、残りは光を弱める。
    床の色は 8 の倍数で書く（特殊色は 8 の倍数でないので、偶然に一致しない）"""
    glow = np.array(SPECIAL["window_lit2"][0]) >> (3, 2, 3)
    want = (rgb >> 3).astype(int)
    out, level = np.zeros_like(rgb), 31 - (255 - alpha.astype(int)) // 8
    todo = alpha > 0
    yy, xx = np.mgrid[0:rgb.shape[0], 0:rgb.shape[1]] // SCALE
    odd = (yy + xx) % 2
    grain = np.random.default_rng(1419).random((CELL // SCALE + 1,) * 2)[yy, xx]
    fade = grain < (level - 2) / (POOL_PEAK * POOL_SNOW - 2)
    d, w = np.arange(32), np.arange(32)[:, None]
    for n in range(int(level.max(initial=0)), 0, -1):                    # 濃い方から。戻しきれない画素は、次の薄い段に回す
        if n % 8 == 0:                                                   # 8・16・24 段は本体の計算が粗い（dither_alpha）
            continue
        for down in (0, 1):
            now = todo & (level >= n) & (fade | (down == 0))
            pick = np.zeros(rgb.shape, int)
            for c, fine in enumerate((1, 2, 1)):                         # fine = 画面の 1 段の細かさ（緑は 5 ビットの半分）
                shown = d * fine + ((glow[c] - d * fine) * n >> 5)       # 床の色 d に光を重ねた、画面の色
                gap = shown[None, :] - (w - down) * fine
                # 緑は半段（4）ずれることがある。上下のどちらにもずらせる色は、画素ごとに交互にして色みを寄せない
                best = np.stack([(np.abs(gap) * 4 + (gap > 0) * (1 - 2 * k)).argmin(1) for k in (0, 1)])
                pick[..., c] = best[odd, want[..., c]]
                now &= np.abs(np.take_along_axis(gap, best[0][:, None], 1)[:, 0])[want[..., c]] < fine
            out[now], level[now] = pick[now] * 8, n
            todo &= ~now
    level[todo | (alpha == 0)] = 0
    return out, np.where(level > 0, 255 - 8 * (31 - level), 0).astype(np.uint8)


def _add_lights(sheet, lights, orbits):
    """書いたシートに床の光を足し、アルファつきで書き直す（make_sheet は半透明を残さない）。lights は {(配置, 季節): (濃さ, 床の見える画素)}"""
    out = load_rgba8(sheet).copy()
    clear = (out[..., :3] == np.array(TRANSPARENT, np.uint8)).all(axis=2)
    out[clear, 3] = 0

    def at(rc):
        return out[rc[0] * CELL:(rc[0] + 1) * CELL, rc[1] * CELL:(rc[1] + 1) * CELL]
    for (layout, season), (level, seen) in lights.items():
        floor, extra = at(canopy_cell(layout, season)), at(canopy_light_cell(layout, season))
        alpha = dither_alpha(level * (POOL_SNOW if season else 1.0))
        on = seen & (floor[..., 3] == 255)
        split = canopy_split(layout)
        front = floor if platform_is_front(layout, orbits) else at(canopy_cell(layout, season, True)) if split else extra
        if split:
            on &= front[..., 3] == 0                                     # 手前の絵の上屋に隠れる床
        under, alpha = _under_glow(floor[..., :3], np.where(on, alpha, 0))
        on = alpha > 0
        if front is floor:                                               # 光の所の床を、奥の絵へ移す
            lap = on
            for _ in range(POOL_LAP * SCALE):
                lap = widen_columns(spread_rows(lap, up=1, down=1))
            solid = floor[..., 3] == 255
            lap[:-2 * SCALE] &= (solid[:-2 * SCALE] & solid[2 * SCALE:])  # 下の辺の 2px は写さない（手前の絵だけが、箱の外まで塗ってよい。check_depot.py）
            on &= lap                                                    # 奥へ写せない床には光も置かない（床を抜くと、下の地面が覗く）
            alpha = np.where(on, alpha, 0)
            extra[lap] = floor[lap]
            extra[on, :3] = under[on]
        else:
            floor[on, :3] = under[on]
        put_glow(front, alpha, on)
    out[out[..., 3] == 0] = (*TRANSPARENT, 255)
    save_rgba(sheet, out)


def _trim_front(sheet, layouts, seasons, orbits):
    """平地と坂の手前の絵の、マスの列（画面の横の幅 1 マス分）の外へ出た画素を消す。東西の線路では、本体（grund.cc の display_obj_all）が東の隣のマスの奥の絵の
    半分を先に描き、その後で手前の絵を切らずに描くので、外へ出た画素が島式の向かいの屋根の上に点で残る。同じ所は線路に沿う隣のマスの絵が覆う。
    斜めの屋根は、隣のマスの上へ延ばした先に意味があるので消さない。屋根だけが手前の絵になる二段の坂（96〜103）も消さない（境の先が、手前のホームの屋根の縁の端を覆う）"""
    out = load_rgba8(sheet).copy()
    side = CELL // 4
    for layout in layouts:
        if 16 <= layout < 48 or canopy_split(layout):
            continue
        for season in seasons:
            r, c = (canopy_cell if platform_is_front(layout, orbits) else canopy_light_cell)(layout, int(season))
            cell = out[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL]
            cell[:, :side] = cell[:, -side:] = (*TRANSPARENT, 255)
    save_rgba(sheet, out)


def _kind(layout):
    """配置 → (東西の形での端の種類, 線路の側 1 = 奥・-1 = 手前, 回す角度)。90 度回すと西の端が南、東の端が北になる"""
    ns = not layout & 1
    south_east, north_west = bool(layout & 2), bool(layout & 4)
    west, east = (south_east, north_west) if ns else (north_west, south_east)
    kind = "single" if west and east else "west" if west else "east" if east else "mid"
    return kind, -1 if layout & 8 else 1, 90 if ns else 0


def station_canopy_sheet(sheet, work, look=TIN_LOOK):
    """上屋つきのホームのシート。低いホームと同じ 112 layout × 夏・雪（並びは sheet_rows.canopy_cell）。look は屋根・柱・灯りの組"""
    set_anchor(GROUND_CY + BUILDING_DROP)
    orbits = platform_orbits()
    name = os.path.basename(sheet)[:-4]
    cells, lights = {}, {}
    layouts, seasons = P.asked(CANOPY_LAYOUTS)
    for snow in seasons:
        for layout in layouts:
            clear_models()
            base, turns = orbits[layout]
            tag = f"{name}_l{layout}_{'snow' if snow else 'summer'}"
            ax, ay = rot(base_across(base), turns)
            floor = build_platform(base, snow, OUTER_EXT if ax - ay < 0.5 else 0.0, turns)
            for ob in floor:
                ob.rotation_euler.z = math.radians(-90 * turns)
            look.open_floor(floor, layout)
            if 16 <= layout < 48:
                view = "v" if layout < 32 else "near" if layout & 8 else "far"
                objs, pools = _diag_objects(look, base, turns, view, snow)
            else:
                kind, side, turn = _kind(layout & 15)
                slope = None
                if layout >= 48:
                    group = layout & 0xF0
                    slope = Slope(RISE[group], (group in (48, 80)) == bool(layout & 1))   # x の正の側（東・北）が高いか
                objs, pools = _objects(look, kind, side, turn, snow, slope)
            everything = floor + [o for o, _, _ in objs]
            split = canopy_split(layout)
            front = {"roof": ("roof",), "canopy": ("roof", "all")}.get(split, ())
            show = floor + [o for o, seen, layer in objs if seen and layer not in front]
            path = _depot_render_layer(tag, everything, show)
            if front:
                cells[canopy_cell(layout, int(snow), True)] = _depot_render_layer(tag + "_f", everything, [o for o, seen, layer in objs if seen and layer in front])
            if platform_is_front(layout, orbits):
                _fill_platform_edge(path, base, turns)
            cells[canopy_cell(layout, int(snow))] = path
            if canopy_lit(layout):
                lights[(layout, int(snow))] = _pool(pools), _floor_seen(tag, everything, floor, show)
    empty = save_empty_cell(work, name)
    cells[CANOPY_ICON_CELL] = cells[CANOPY_CURSOR_CELL] = empty
    make_sheet(cells, CANOPY_ROWS, CANOPY_COLS, sheet)
    _add_lights(sheet, lights, orbits)
    if look.trim:
        _trim_front(sheet, layouts, seasons, orbits)
