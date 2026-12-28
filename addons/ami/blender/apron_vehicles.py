"""空港の地上の作業車と消防車庫（1×1 の建物。タラップ車・手荷物の台車・給油車と電源車・消防車庫。#1693）。

- 車と建物は m で書く（+x が車の前、原点は長さの中央の地面）。metres が単位（1 = 2.64m）へ直す
- 作業車は VEHICLE_K 倍で、layout 0 では升の奥の右の辺（+y）に寄せて並べる。升の真ん中は空ける
- 足元はエプロンのシートの十字のセルをそのまま敷く。隣のエプロンと目地が続く
- 雪は、上を向いて空の開いた面に薄く積もらせる（除雪したエプロンに合わせる）。車は所々に残り、車庫の屋根はほぼ雪の色
- 夜に光るのは消防車庫だけ（シャッターの上の灯と、窓の一部。ob["lamp"]）
"""
import math
import os

import bpy
import catalog
import numpy as np
import sheetlib as R
from mathutils import Matrix
from sheetlib import core as C

import fishing as F
import weathered_concrete as W

M = 2.64                                     # 1 単位の m
EDGE = 0.35                                  # 車の外の側面と升の辺の間（単位）
VEHICLE_K = 1.2                              # 作業車の大きさの倍率（車庫と消防車は 1）
GROUND_SHEET, GROUND_ROWS, GROUND_COL = "ami_apron.png", (3, 7), 9   # 敷くセル（十字）。行は夏・雪
LAYOUTS = 4
STATION_Y, DOORS = 4.85 - 7 / M, (0.4, 6.4)      # 消防車庫の中心の y（単位）と、シャッターの中心の x（m）

# 雪: 面の法線の z・上の空の開き・まだらのノイズの、雪が無い所から積もる所への幅
SNOW_FACE, SNOW_OPEN = (0.93, 0.98), (0.45, 0.65)
SNOW_REACH = 0.8                             # 空の開きを測る距離（単位）
# 雪の濃い所の割合と、まだらのノイズの幅・薄い所の濃さ（濃い所を 1 とする）。車は所々に残る雪（全体に薄く混ぜると、黄と赤が桃色に見える）
SNOW_ON_CAR, SNOW_ON_ROOF = (0.88, (0.47, 0.52), 0.0), (0.92, (0.36, 0.50), 0.78)

# ---------------------------------------------------------------- 色（sRGB）
WHITE, PALE, GREY, MID, DARK = (238, 238, 232), (206, 209, 208), (158, 163, 164), (112, 117, 120), (62, 66, 70)
TYRE, GLASS, YELLOW, AMBER = (34, 35, 37), (44, 58, 72), (212, 170, 66), (220, 140, 52)
STEP_LIGHT, STEP_DARK, LANDING = (226, 228, 224), (92, 98, 102), (172, 178, 181)
RED, RED_DOOR, RED_DOOR_DK = (154, 54, 46), (138, 54, 48), (112, 46, 42)
WALL, WALL_LOW, ROOF, ROOF_SEAM, TRIM = (222, 218, 206), (168, 166, 158), (150, 155, 156), (136, 141, 142), (236, 236, 230)
WALL_JOINT = (169, 166, 157)                 # 車庫の壁の縦の目地
PANE = (82, 96, 106)                         # 車庫の窓。夜に灯る窓（F.LAMP）と昼に見分けがつかない暗さ
DOOR = (98, 112, 118)
BAGS = ((58, 76, 112), (158, 66, 54), (92, 98, 102), (180, 144, 98), (118, 80, 56), (96, 112, 104))
DRY = {AMBER, DARK, MID, RED_DOOR_DK, *BAGS}  # 雪を積もらせない色（荷・回転灯・格子・シャッターの桟。白くなると何の車か読めない）


# ---------------------------------------------------------------- 部品
def metres(k, x, y, s, turn=0.0):
    """単位の (x, y) を原点に、m で書ける台。s は大きさの倍率"""
    return F.Kit(place=k.m @ Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(s / M, 4))


def block(k, x0, x1, w, z0, z1, rgb, y=0.0):
    return k.add(*C.box((x0 + x1) / 2, y, (z0 + z1) / 2, x1 - x0, w, z1 - z0), rgb)


def lamp(k, x, y, z0, sx, sy, sz):
    """夜に灯る箱"""
    k.add(*C.box(x, y, z0 + sz / 2, sx, sy, sz), F.LAMP)["lamp"] = True


def wheels(k, xs, w, r=0.5):
    for x in xs:
        for s in (-1, 1):
            k.lathe((x, s * (w / 2 - 0.32), r), (0, s, 0), ((r, 0), (r, 0.36)), TYRE, 14)
            k.lathe((x, s * (w / 2 + 0.04), r), (0, s, 0), ((r * 0.45, 0), (r * 0.45, 0.03)), PALE, 10)


def cab(k, x0, x1, w, z0, z1, rgb, slope=0.35):
    """運転台。前の窓は少し倒し、横の窓と屋根の間に柱を残す"""
    zw, zt, h = z0 + (z1 - z0) * 0.46, z1 - 0.16, w / 2

    def ring(xa, xb, y, z):
        return [(xa, -y, z), (xb, -y, z), (xb, y, z), (xa, y, z)]
    side = [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]
    block(k, x0, x1, w, z0, zw, rgb)
    k.add(ring(x0, x1, h, zw) + ring(x0, x1 - slope, h - 0.06, zt), side, GLASS)
    block(k, x0, x0 + 0.36, w + 0.02, zw, zt, rgb)                         # 後ろの柱
    block(k, x0 - 0.02, x1 - slope + 0.06, w, zt, z1, rgb)
    block(k, x1 - 0.02, x1 + 0.10, w, z0, z0 + 0.28, DARK)                 # バンパー


# ---------------------------------------------------------------- タラップ車
def stairs_truck(k):
    """長さ 8.0・幅 2.3・手すりの上 4.3"""
    w = 2.3
    wheels(k, (-2.3, 2.5), w)
    block(k, -3.7, 3.7, w - 0.3, 0.55, 0.95, YELLOW)["snow"] = "none"         # 階段の下なので積もらない
    cab(k, 2.0, 3.8, w - 0.1, 0.55, 2.55, WHITE)
    # 段は 1 段ずつ作らず、斜めの面を明暗の帯に分ける。9 本で、登り口が見える向きの画面で 1 本が約 2 画素
    n, xa, xb, za, zb = 9, -4.0, 1.7, 0.55, 3.15
    h = w / 2 - 0.1
    for i in range(n):
        (x0, z0), (x1, z1) = ((xa + (xb - xa) * t, za + (zb - za) * t) for t in (i / n, (i + 1) / n))
        k.add([(x0, -h, z0), (x1, -h, z1), (x1, h, z1), (x0, h, z0)], [(0, 1, 2, 3)], STEP_DARK if i % 2 else STEP_LIGHT)
    k.add([(xa, -h, za - 0.08), (xb, -h, zb - 0.08), (xb, h, zb - 0.08), (xa, h, za - 0.08)], [(3, 2, 1, 0)], DARK)   # 階段の裏
    for s in (-1, 1):
        y = s * (w / 2 - 0.06)
        a = [(xa, za - 0.25), (xb, zb - 0.95), (xb, zb + 0.02), (xa, za + 0.02)]          # 側板。上ほど深くして、裏からも斜めの階段に見せる
        k.add([(x, y + d, z) for d in (-0.05, 0.05) for x, z in a],
              [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], WHITE)
        before = set(bpy.context.scene.objects)
        k.tube([(xa + 0.1, y, za + 1.05), (xb, y, zb + 1.05), (3.95, y, zb + 1.05)], 0.10, WHITE, 6)
        for x, z in ((xa + 0.1, za), ((xa + xb) / 2, (za + zb) / 2), (xb, zb), (3.9, zb)):
            k.tube([(x, y, z), (x, y, z + 1.05)], 0.08, WHITE, 6)
        for ob in set(bpy.context.scene.objects) - before:                 # 細い手すりの影は、地面で輪に見えるので落とさない
            ob.visible_shadow = False
        k.tube([(-1.2, y, 0.9), (0.4, y, 2.3)], 0.12, MID, 6)              # 階段を支える腕
    block(k, xb - 0.05, 4.0, w - 0.08, zb - 0.32, zb + 0.02, WHITE)        # 踊り場
    block(k, xb - 0.05, 3.9, w - 0.5, zb, zb + 0.05, LANDING)
    block(k, 3.86, 4.08, w, zb - 0.36, zb + 0.08, YELLOW)                  # 機体に当てる縁


def van(k):
    """長さ 3.6・幅 1.7・高さ 1.9"""
    wheels(k, (-1.1, 1.15), 1.7, 0.36)
    block(k, -1.8, 1.8, 1.6, 0.35, 0.62, YELLOW)
    block(k, -1.8, 1.8, 1.7, 0.6, 1.05, WHITE)
    cab(k, -1.75, 1.3, 1.62, 0.95, 1.85, WHITE, 0.5)
    block(k, -0.3, -0.1, 1.64, 1.3, 1.75, WHITE)
    block(k, -0.2, 0.15, 0.7, 1.85, 2.05, AMBER)


# ---------------------------------------------------------------- 手荷物の台車
def tug(k):
    """長さ 2.7・幅 1.5・高さ 2.0"""
    wheels(k, (-0.8, 0.85), 1.5, 0.38)
    block(k, -1.35, 1.35, 1.4, 0.3, 0.75, YELLOW)
    block(k, 0.35, 1.3, 1.3, 0.7, 1.15, YELLOW)
    block(k, -1.3, -0.75, 1.3, 0.7, 1.05, YELLOW)
    block(k, -0.6, -0.1, 1.0, 0.7, 1.0, DARK)
    for x in (-0.95, 0.5):
        for s in (-1, 1):
            k.tube([(x, s * 0.6, 0.8), (x, s * 0.6, 1.95)], 0.08, DARK, 6)
    block(k, -1.1, 0.7, 1.45, 1.9, 2.05, WHITE)


def cart(k, seed, full):
    """長さ 3.1・幅 1.7・高さ 2.5。full でない台車は荷が前の 1 山だけで、床と向こう側が見える"""
    wheels(k, (-1.0, 1.0), 1.6, 0.32)
    block(k, -1.55, 1.55, 1.7, 0.45, 0.68, MID)
    k.tube([(1.5, 0, 0.5), (2.25, 0, 0.5)], 0.09, DARK, 6)
    piles = ((-0.98, 0.85, 1.05), (-0.02, 0.9, 0.78), (0.95, 0.85, 1.15))
    for i, (x, w, h) in enumerate(piles if full else ((0.95, 0.9, 0.62),)):
        for j, y in enumerate((-0.4, 0.4)):
            block(k, x - w / 2, x + w / 2, 0.76, 0.68, 0.68 + h * (1 - 0.15 * j), BAGS[(seed + i + 2 * j) % 6], y)
    for x in (-1.48, 1.48):
        block(k, x - 0.07, x + 0.07, 1.64, 0.68, 2.35, PALE)
    block(k, -1.6, 1.6, 1.78, 2.32, 2.5, WHITE)


def cart_train(k):
    """牽引車と台車 3 両。全長 14.0。いちばん後ろの台車だけ荷が少ない"""
    tug(k.at(5.65, 0))
    for x, seed, full in ((2.2, 0, True), (-1.65, 3, True), (-5.45, 1, False)):
        cart(k.at(x, 0), seed, full)


# ---------------------------------------------------------------- 給油車と電源車
def fuel_truck(k):
    """長さ 9.0・幅 2.4・高さ 3.0"""
    w = 2.4
    wheels(k, (-3.3, -2.15, 3.2), w)
    block(k, -4.4, 4.2, 1.7, 0.6, 0.95, DARK)
    cab(k, 2.55, 4.4, w, 0.55, 2.7, WHITE)
    prof = ((0.70, 0), (1.05, 0.14), (1.12, 0.3), (1.12, 6.2), (1.05, 6.36), (0.70, 6.5))
    k.lathe((-4.25, 0, 1.8), (1, 0, 0), prof, PALE, 22)
    for x in (-2.6, 0.5):                                                  # 胴の帯
        k.lathe((x, 0, 1.8), (1, 0, 0), ((1.15, 0), (1.15, 0.30)), GREY, 22)
    k.box(-1.0, 0, 2.86, 5.4, 0.6, 0.12, MID)                              # 上の通路
    block(k, -1.4, 2.2, w, 0.55, 1.1, YELLOW)                              # 横の機器の箱
    block(k, -0.9, 0.7, w + 0.04, 0.66, 1.0, DARK)
    block(k, -4.5, -4.2, w - 0.2, 0.6, 1.1, YELLOW)


def power_truck(k):
    """長さ 6.0・幅 2.2・高さ 2.7"""
    w = 2.2
    wheels(k, (-1.8, 1.9), w, 0.45)
    block(k, -2.9, 2.9, 1.7, 0.5, 0.85, DARK)
    cab(k, 1.35, 2.95, w - 0.05, 0.5, 2.3, YELLOW)
    block(k, -3.0, 1.1, w, 0.8, 2.6, WHITE)
    block(k, -3.02, 1.12, w + 0.02, 0.8, 1.12, YELLOW)
    block(k, -2.6, -0.9, w + 0.04, 1.4, 2.25, DARK)                        # 吸気の格子
    block(k, -2.6, -0.9, w + 0.08, 1.74, 1.92, GREY)
    block(k, -3.05, -2.9, w - 0.5, 1.3, 2.2, MID)
    k.lathe((-1.8, 0, 2.6), (0, 0, 1), ((0.65, 0), (0.65, 0.12)), DARK, 16)  # 上の換気扇


# ---------------------------------------------------------------- 消防車庫
def fire_truck(k):
    """化学消防車。長さ 10.0・幅 2.9・高さ 3.6"""
    w = 2.9
    wheels(k, (-3.3, -1.8, 3.0), w, 0.62)
    block(k, -4.8, 4.7, w - 0.5, 0.55, 1.0, DARK)
    cab(k, 2.2, 5.0, w, 0.7, 3.1, RED, 0.45)
    block(k, -4.95, 1.95, w, 0.95, 3.0, RED)
    block(k, -4.97, 1.97, w + 0.03, 1.25, 1.5, TRIM)
    for x in (-4.1, -2.1, -0.1):                                           # 横の器具庫のシャッター
        block(k, x, x + 1.6, w + 0.05, 1.7, 2.65, PALE)
    block(k, -4.6, 1.6, w - 0.8, 3.0, 3.08, GREY)
    block(k, -3.9, -0.6, 0.7, 3.08, 3.3, PALE)                             # はしご
    k.lathe((3.3, 0, 3.1), (0, 0, 1), ((0.42, 0), (0.42, 0.3)), DARK, 12)
    k.tube([(3.2, 0, 3.45), (4.9, 0, 3.65)], 0.17, PALE, 8)                # 放水銃
    block(k, 2.35, 2.65, 2.0, 3.1, 3.32, AMBER)


def station(k):
    """20×14×7。正面は -y（中の台の -7）"""
    k.box(0, 0, 0, 20, 14, 6.6, WALL)
    k.box(0, 0, 0, 20.1, 14.1, 0.9, WALL_LOW)
    k.box(0, 0, 6.5, 20.3, 14.3, 0.5, TRIM)
    k.box(0, 0, 6.9, 19.3, 13.3, 0.12, ROOF)
    for x in (-3.2, 3.2):                                                  # 屋根の継ぎ目
        k.box(x, 0, 7.02, 0.4, 13.2, 0.03, ROOF_SEAM)
    k.box(-6.3, 2.5, 7.0, 3.0, 2.2, 1.1, PALE)
    k.box(-6.3, 2.5, 8.1, 2.2, 1.5, 0.08, MID)
    k.box(6.4, 3.6, 7.0, 1.3, 1.3, 0.7, PALE)
    for x in DOORS:
        k.box(x, -7.0, 0, 4.9, 0.24, 5.0, TRIM)
        k.box(x, -7.1, 0, 4.0, 0.24, 4.3, RED_DOOR)
        for i in range(1, 5):
            k.box(x, -7.14, 0.87 * i, 4.0, 0.24, 0.24, RED_DOOR_DK)
        lamp(k, x, -7.15, 5.75, 1.1, 0.3, 0.55)
    k.box(3.4, -7.1, 5.1, 11.4, 0.3, 0.42, RED)                            # シャッターの上の細い帯
    for z in (1.5, 4.3):                                                   # 詰所の窓。下の段の 2 枚が夜に灯る
        k.box(-6.3, -7.0, z, 5.2, 0.14, 1.5, PANE)
        for x in (-7.2, -5.4):
            k.box(x, -7.05, z, 0.35, 0.14, 1.5, TRIM)
    for x in (-8.1, -6.3):
        lamp(k, x, -7.06, 1.6, 1.3, 0.1, 1.3)
    for s in (-1, 1):
        for y in (-4.2, 0, 4.2):
            k.box(s * 10.0, y, 4.0, 0.14, 2.6, 1.4, PANE)
    for x in (-6, 0, 6):
        k.box(x, 7.0, 4.0, 3.4, 0.14, 1.4, PANE)
    lamp(k, 6, 7.08, 4.1, 3.2, 0.1, 1.2)                                   # 裏の 1 つ
    k.box(3.0, 7.0, 0, 2.3, 0.2, 2.95, TRIM)                               # 裏の通用口と小さな庇
    k.box(3.0, 7.08, 0, 1.7, 0.2, 2.65, DOOR)
    k.box(3.0, 7.4, 3.0, 2.7, 0.9, 0.2, GREY)


def station_joints(k):
    """壁の縦の目地。窓とシャッターに掛からない所に、壁から 2cm だけ出す"""
    q = metres(k, 0, STATION_Y, 1)
    w, low, over_door, top = 0.36, 0.92, 5.6, 6.48
    for x, z in ((-9.1, low), (-3.0, low), (3.4, over_door), (9.3, low)):   # 正面
        q.box(x, -7.0, z, w, 0.05, top - z, WALL_JOINT)
    for x, z in ((-3.0, low), (3.0, 3.3)):                                  # 裏（右は通用口の庇の上から）
        q.box(x, 7.0, z, w, 0.05, top - z, WALL_JOINT)
    for s in (-1, 1):
        for y in (-2.1, 2.1):
            q.box(s * 10.0, y, low, 0.05, w, top - low, WALL_JOINT)


def station_floor(layout, rgb, ground):
    """車庫の前の床（エプロンの色 rgb）に、水の跡と、出入りするタイヤの跡を付ける"""
    g, n = W.Grid(512), R.CELL
    yy, xx = np.indices((n, n)) + 0.5
    a, b = (xx - n / 2) / (6.4 * R.SCALE), (yy - F.CY) / (3.2 * R.SCALE)
    x, y = (a + b) / 2, (a - b) / 2
    for _ in range(layout):                                                # 置いた向き（90 度ずつ）を戻す
        x, y = y, -x
    at = tuple(np.clip(((v + 5) / 10 * g.n).astype(int), 0, g.n - 1) for v in (y, x))
    wob, rub = g.noise(71, 1.7)[at], np.clip(0.8 + 0.35 * g.noise(72, 1.1)[at], 0.3, 1)
    doors, front = [d / M for d in DOORS], STATION_Y - 7 / M
    wet = np.maximum.reduce([1 - W.ramp(np.hypot((x - d) / 1.25, (y + 3.0) / 2.3) + 0.16 * wob, 0.75, 1.0) for d in doors])
    wet = np.maximum(wet, 0.8 * (1 - W.ramp(np.hypot((x + 1.5) / 1.5, (y + 2.4) / 1.4) + 0.2 * wob, 0.7, 1.0)))   # 洗った水が詰所の前へ流れた所
    run = front - y                                                        # まっすぐ出る跡と、左へ曲がって出る跡
    paths = [x - d for d in doors] + [(x - doors[0] + 0.2 * run ** 2) / np.hypot(1, 0.4 * run)]
    tyre = np.maximum.reduce([W.tyres(s, 0.40, 0.09, 0.2) for s in paths])
    near = W.ramp(y, -4.85, -4.3) * (y < front + 0.1)                      # 升の辺の手前で消す
    dv = -(14 * wet + 20 * tyre * rub) * near
    return np.clip(np.rint(rgb + np.where(ground, dv, 0)[..., None]), 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- 置き方
def at_edge(k, width):
    """升の奥の辺に沿う列の台を返す関数。width は列でいちばん広い車の幅（m）"""
    y = 5 - EDGE - width * VEHICLE_K / M / 2
    return lambda x: metres(k, x * VEHICLE_K / M, y, VEHICLE_K)


def put_stairs(k):
    q = at_edge(k, 2.3)
    stairs_truck(q(-2.2))
    van(q(4.8))


def put_carts(k):
    cart_train(at_edge(k, 1.8)(0))


def put_fuel(k):
    q = at_edge(k, 2.4)
    fuel_truck(q(3.6))
    power_truck(q(-5.1))


def put_fire(k):
    before = set(bpy.context.scene.objects)
    station(metres(k, 0, STATION_Y, 1))
    for ob in set(bpy.context.scene.objects) - before:
        ob["snow"] = "roof"
    for x in DOORS:
        fire_truck(metres(k, x / M, -4.85 + 5.0 / M, 1, -90))


ITEMS = {"ami_ground_stairs": put_stairs, "ami_ground_carts": put_carts, "ami_ground_fuel": put_fuel, "ami_fire_station": put_fire}
ITEMS.update({s: ITEMS[n] for s, n in catalog.GROUND_VEHICLE_STOPS.items()})   # 停留所の版（#1795）: 同じ車を、地面なしで描く
# 夏の絵だけに足す物と、床の汚れ（雪の絵では、除雪したエプロンのまま）
SUMMER_PARTS, SUMMER_FLOOR = {"ami_fire_station": station_joints}, {"ami_fire_station": station_floor}
ICON_COLS = {"ami_ground_stairs": 1, "ami_ground_carts": 1, "ami_ground_fuel": 1, "ami_fire_station": 0,   # 右に空けておく列（icons.py が書く）
             **{s: 1 for s in catalog.GROUND_VEHICLE_STOPS}}


# ---------------------------------------------------------------- 雪
def snow_dusted(mat, snow, look):
    """look は SNOW_ON_CAR か SNOW_ON_ROOF。材質 mat の、上を向いて空の開いた所へ、雪 snow をまだらに重ねた材質"""
    amount, span_patch, thin = look
    name = f"{mat.name}_dusted_{round(amount * 100)}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = snow.copy()
    m.name = name
    N, L = m.node_tree.nodes, m.node_tree.links
    white, own = N["Principled BSDF"], N.new("ShaderNodeBsdfPrincipled")
    src = mat.node_tree.nodes["Principled BSDF"]
    for key in ("Base Color", "Roughness"):
        own.inputs[key].default_value = src.inputs[key].default_value
    geo, sep, up = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeCombineXYZ")
    L.new(geo.outputs["Normal"], sep.inputs[0])
    up.inputs["Z"].default_value = 1.0
    sky = N.new("ShaderNodeAmbientOcclusion")
    sky.inputs["Distance"].default_value = SNOW_REACH
    L.new(up.outputs[0], sky.inputs["Normal"])
    patch = N.new("ShaderNodeTexNoise")
    patch.inputs["Scale"].default_value = 1.3
    L.new(geo.outputs["Position"], patch.inputs["Vector"])
    cover = None
    for value, span, low in ((sep.outputs["Z"], SNOW_FACE, 0.0), (sky.outputs["AO"], SNOW_OPEN, 0.0), (patch.outputs[0], span_patch, thin)):
        ramp = N.new("ShaderNodeMapRange")
        L.new(value, ramp.inputs["Value"])
        ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = span
        ramp.inputs["To Min"].default_value = low
        both = N.new("ShaderNodeMath")
        both.operation = "MULTIPLY"
        L.new(ramp.outputs["Result"], both.inputs[0])
        if cover is None:
            both.inputs[1].default_value = amount
        else:
            L.new(cover, both.inputs[1])
        cover = both.outputs[0]
    mix = N.new("ShaderNodeMixShader")
    L.new(cover, mix.inputs[0])
    L.new(own.outputs[0], mix.inputs[1])
    L.new(white.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], N["Material Output"].inputs["Surface"])
    return m


# ---------------------------------------------------------------- シート
def _kind(name, put, snow):
    """fishing.draw_cell に渡す描き方。雪の材質は、ここで物だけに重ねる（エプロンは雪でも明るさが夏と同じなので、影の濃さは夏のまま）"""
    dry = {F.paint(rgb).name for rgb in DRY}

    def build(k):
        before = set(bpy.context.scene.objects)
        put(k)
        if name in SUMMER_PARTS and not snow:
            SUMMER_PARTS[name](k)
        for ob in set(bpy.context.scene.objects) - before if snow else ():
            own, where = ob.data.materials[0], ob.get("snow", "car")
            if where != "none" and own.name not in dry:
                ob.data.materials[0] = snow_dusted(own, snow, SNOW_ON_ROOF if where == "roof" else SNOW_ON_CAR)
    return build


def _ground(season):
    """エプロンのセルの色と、地面のある画素"""
    n, r = R.CELL, GROUND_ROWS[season]
    rgb = R.load_rgba8(os.path.join(C.SRC, GROUND_SHEET))[r * n:(r + 1) * n, GROUND_COL * n:(GROUND_COL + 1) * n, :3].copy()
    return rgb, (rgb != np.array(R.TRANSPARENT)).any(-1)


def _compose(rgb, ground, item, paved=True):
    """地面に、影（半透明の黒）と物を重ねたセル"""
    solid = item[..., 3] == 255
    cast = (item[..., 3] > 0) & ~solid
    near = np.roll(cast, 1, 0) | np.roll(cast, -1, 0) | np.roll(cast, 1, 1) | np.roll(cast, -1, 1)
    cast |= near & ~F._ground_mask(None, None, F.CY)                       # 升の縁の 1 画素は draw_cell の菱形に入らないので、隣の影を延ばす
    out = np.zeros(item.shape, np.uint8)
    if paved:
        out[ground, :3], out[ground, 3] = rgb[ground], 255
    dark = cast & ground & ~solid
    if paved:
        out[dark, :3] = np.round(rgb[dark] * (1 - F.SHADOW_ALPHA / 255))
    else:                                                                  # 停留所の版: 影は半透明のまま下の way に重ねる
        out[dark] = (0, 0, 0, 255)                                         # 濃さは sheet() が付ける
    out[solid] = item[solid]
    return out


def sheet(name, snow):
    """列 = layout（0〜3）、行 0・1 = 夏・雪。作業車は右に 1 列空ける。snow は雪の材質を返す関数"""
    C.set_anchor(F.CY)
    n = R.CELL
    out = np.zeros((2 * n, (LAYOUTS + ICON_COLS[name]) * n, 4), np.uint8)
    lit = np.zeros(out.shape[:2], bool)
    for season in (0, 1):
        ground = _ground(season)
        for layout in range(LAYOUTS):
            part = f"{name}_{layout}{'_snow' if season else ''}"
            at = slice(season * n, (season + 1) * n), slice(layout * n, (layout + 1) * n)
            F.KINDS[name] = _kind(name, ITEMS[name], snow() if season else None)
            item = F.draw_cell(part, name, "grass", layout)
            lamps = F.lamp_pixels(part, item)
            if lamps is not None:
                lit[at] = lamps
            rgb, solid = ground
            out[at] = _compose(SUMMER_FLOOR[name](layout, rgb, solid) if name in SUMMER_FLOOR and not season else rgb, solid, item, name not in catalog.GROUND_VEHICLE_STOPS)
    del F.KINDS[name]
    rgb, _ = R.finalize(out)
    rgb[lit] = F.LAMP                                                      # finalize は特殊色をずらすので、その後に塗る
    if name in catalog.GROUND_VEHICLE_STOPS:                              # 停留所の版: 影（黒）を半透明にして書く
        alpha = np.where((rgb == 0).all(-1), np.where(np.arange(rgb.shape[0])[:, None] < n, F.SHADOW_ALPHA, F.SNOW_SHADOW_ALPHA), 255)
        R.save_rgba(R.sheet_path(name + ".png"), np.dstack([rgb, alpha]).astype(np.uint8))
    else:
        R.save_rgb(R.sheet_path(name + ".png"), rgb)
