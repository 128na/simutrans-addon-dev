"""海の家（#2234）。海水浴場の仮設の平屋で、シャワーと更衣室つき。砂の舗装と海水浴場の区画（beach_plots.py）に並べて置く。

- 2×2 の 1 種類。大きな 1 棟（座敷と売店）の前に板のテラス、脇に更衣室の棟とシャワー。裏は勝手口・換気の筒・瓶の箱・ボンベ
- シートは列 = 向き × マス（マスは sheetlib の centres の順 = 地図の y・x の小さい順）、行 = 夏・夏の外・雪
- 砂・影・人・浮き輪は beach_plots.py の作りと同じ。建物は 1 枚に描き、見えている物の位置でマスに切り分ける（wa_parts.py と同じ）
- 座標は敷地の中心が原点で、1 マス = ±5、正面（海の側）が -y。向き t 度の中の向き（人など）は face() で変換する: -90 = 正面、0 = +x
- 視線は 30 度の見下ろしなので、軒から奥へ 3.4 ほどの床だけが見える。座敷の卓と人は正面の縁の近くに置く
- 夏の外は向きごとに板戸・シート・残す物を変える。並べてもくり返しに見えないように
- 読める字は描かない。のぼりは無地、氷の旗は波と赤い印、看板は色の帯だけ。冷蔵ケースと箱は、飲み物の会社の色（赤と白、青と赤と白）を避ける
- 夜: 電球・窓・冷蔵ケースは特殊色の面。灯の色はどれも同じ明るさの黄で弱められないので、店の中は小さな障子の面だけを灯す（床に点で散らすと、昼は青い点、夜はざらつきに見えた）
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(HERE, "..", "..", "..", "tools", "blender")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import beach_plots as B  # noqa: E402
import bpy  # noqa: E402
import fishing as F  # noqa: E402
import heliport  # noqa: E402
import numpy as np  # noqa: E402
import quay  # noqa: E402
import sheetlib as R  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from sheetlib import core as C  # noqa: E402
from sheetlib import station_building as SB  # noqa: E402
from sheetlib import station_building_large as LG  # noqa: E402
from sheetlib.cells import render_cell  # noqa: E402

CELL, CY = B.CELL, B.CY
SIZE = (2, 2)
SEED = 2332
SNOW = dict(SNOW_LOW=(0.16, 0.30), SNOW_FACE=(0.72, 0.86))      # 屋根の勾配（法線の z = 0.91）に全部積もる値
FADE = 2.2                          # 奥と右の辺の手前で影を薄くする幅。建物の影は長いので beach_plots より広い
DECK_DARK = 0.25                    # テラスの雪の、影の中の暗さ（日なたとの明るさの差の割合）
DECK = 0.55                         # 座敷の床の高さ

WOOD, WOOD_DK, WOOD_LT, WHITE = B.WOOD, B.WOOD_DK, B.WOOD_LT, B.WHITE
BOARDS = ((178, 134, 88), (164, 120, 76), (188, 146, 98), (154, 112, 72))           # 壁の板
DOORS = ((170, 146, 116), (156, 132, 104), (182, 158, 126), (146, 124, 100))        # 閉めた店の板戸（日に焼けた灰色がかった板）
FLOOR = ((206, 166, 112), (192, 150, 98), (214, 176, 124))                          # 床・テラスの板
TIN = (52, 150, 158)                                    # トタンの屋根
TARP = (52, 108, 182)
SHEETS = (104, 138, 168), (118, 142, 120)            # 積んだ卓に掛けるシート（日に焼けた青・緑）
STEEL, STEEL_DK = (176, 184, 188), (112, 120, 126)
WATER = (206, 232, 244)
HUNG = {"r": ((236, 52, 50), (255, 150, 140)), "y": ((255, 208, 40), (255, 240, 160)), "b": ((40, 120, 226), (150, 206, 255)), "p": ((244, 96, 160), (255, 190, 214)),
        "g": ((40, 168, 104), (170, 232, 180)), "o": ((250, 134, 36), (255, 206, 140))}      # 軒の浮き輪の (地, 明るい所)。白と半々だと、並べたときに点の模様にしか見えない
NOBORI = (255, 78, 62), (66, 142, 240)              # のぼりの赤・青
GOZA = (226, 216, 146), (214, 204, 130)


# ---------------------------------------------------------------- 部品
def local(k, x, y, turn=0.0, z=0.0):
    return k.at(x, y, z, turn)


def face(deg):
    """中の座標の向き（-90 = 正面）→ beach_plots の人の向き t"""
    return deg + 45


def lamp(ob, kind):
    ob["lamp"] = kind
    return ob


def bulb(k, x, y, z):
    """軒の裸電球。昼はほぼ白、夜は黄"""
    k.tube([(x, y, z + 0.16), (x, y, z + 0.45)], 0.05, B.BLACK, 4)
    n = 10
    rim, top = ([(x + q * math.cos(2 * math.pi * i / n), y + q * math.sin(2 * math.pi * i / n), z + h) for i in range(n)] for q, h in ((0.36, 0.20), (0.10, 0.38)))
    lamp(k.add(rim + top, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n, 2 * n))], WHITE), "window_lit1")      # かさ。電球のまわりの暖色になる
    lamp(k.add(*C.box(x, y, z, 0.22, 0.22, 0.26, 0), WHITE), "light_white")


def unshadowed(before):
    for ob in set(bpy.context.scene.objects) - before:
        ob.visible_shadow = False


def strips(k, a, b, z0, z1, colors, rnd, step=0.42):
    """a → b の (x, y) の線に立つ縦板の面。z1 は数か、線の上の割合 0〜1 の関数"""
    a, b = Vector(a), Vector(b)
    n = max(1, round((b - a).length / step))
    top = z1 if callable(z1) else lambda g: z1
    last = None
    for i in range(n):
        p, q = a.lerp(b, i / n), a.lerp(b, (i + 1) / n)
        c = rnd.choice([v for v in colors if v != last] or colors)
        last = c
        k.add([(p.x, p.y, z0), (q.x, q.y, z0), (q.x, q.y, top((i + 1) / n)), (p.x, p.y, top(i / n))], [(0, 1, 2, 3)], c)


def floor(k, x0, x1, y0, y1, z, rnd, step=0.46):
    """板の床（板は x の向き）と、正面の幕板・束"""
    n = round((y1 - y0) / step)
    for i in range(n):
        k.box((x0 + x1) / 2, y0 + (y1 - y0) * (i + 0.5) / n, z - 0.12, x1 - x0, (y1 - y0) / n, 0.12, FLOOR[i % 2] if rnd.random() < 0.8 else FLOOR[2])
        bpy.context.scene.objects[-1]["floor"] = True      # 雪の色をそろえる面（_deck_snow）
    k.box((x0 + x1) / 2, (y0 + y1) / 2, 0, x1 - x0 - 0.3, y1 - y0 - 0.3, z - 0.12, WOOD_DK)


def tin_roof(k, x0, x1, ys, zs, rgb, rnd, step=0.33):
    """トタンの切妻。ys・zs = 正面の軒・棟・裏の軒。波板の筋、1 枚ごとの色の差、上下の重ね目、さびを入れる"""
    n = round((x1 - x0) / step)
    w = (x1 - x0) / n
    for side, (ya, za) in enumerate(((ys[0], zs[0]), (ys[2], zs[2]))):
        yr, zr = ys[1], zs[1]
        rows = ((0.0, 0.07), (0.07, 0.50), (0.50, 0.56), (0.56, 1.0))
        tint = {}
        for i in range(n):
            a = x0 + w * i
            for r, (g0, g1) in enumerate(rows):
                sheet = (i // 5, r >= 2)
                tint.setdefault(sheet, rnd.choice((1.0, 1.04, 0.95, 1.0, 1.10)))
                t = tint[sheet] * (1.05, 0.90)[i % 2] * (0.84 if r == 2 else 1.0)
                c = F.shade(rgb, round(t, 2))
                if r == 0 and rnd.random() < 0.05:
                    c = (150, 104, 78)                      # 軒先のさび
                ob = k.add([(p, ya + (yr - ya) * g, za + (zr - za) * g) for p, g in ((a, g0), (a + w, g0), (a + w, g1), (a, g1))], [(0, 1, 2, 3) if side == 0 else (3, 2, 1, 0)], c)
                ob["snowless"] = r == 0        # 雪は軒先を少し残して積もる
        k.tube([(x0, ya, za - 0.10), (x1, ya, za - 0.10)], 0.11, WOOD_LT, 4)
        for x in (x0, x1):                                  # 破風
            k.tube([(x, ya, za - 0.06), (x, yr, zr - 0.06)], 0.12, WHITE, 4)
    k.tube([(x0 - 0.05, ys[1], zs[1] + 0.03), (x1 + 0.05, ys[1], zs[1] + 0.03)], 0.17, F.shade(rgb, 1.18), 6)


def shed_roof(k, x0, x1, y0, y1, z0, z1, rgb, rnd, step=0.33):
    """トタンの片流れ（y0 が正面）"""
    n = round((x1 - x0) / step)
    w = (x1 - x0) / n
    for i in range(n):
        a = x0 + w * i
        k.add([(a, y0, z0), (a + w, y0, z0), (a + w, y1, z1), (a, y1, z1)], [(0, 1, 2, 3)], F.shade(rgb, (1.06, 0.90)[i % 2]))
    for p, q in (((x0, y0, z0), (x1, y0, z0)), ((x1, y0, z0), (x1, y1, z1)), ((x0, y0, z0), (x0, y1, z1)), ((x0, y1, z1), (x1, y1, z1))):
        k.tube([Vector(p) - Vector((0, 0, 0.07)), Vector(q) - Vector((0, 0, 0.07))], 0.09, WOOD_LT, 4)


def nobori(k, layout, x, y, rgb, h=4.0):
    """無地ののぼり。布はいつも画面の右へ出す。影は長い直線に見えるので落とさない"""
    before = set(bpy.context.scene.objects)
    q = local(k, x, y, 20 - 90 * layout)                      # 画面に正対（45）より日の側へ向けて、布を明るくする
    q.tube([(0, 0, 0), (0, 0, h)], 0.065, B.POLE, 5)
    q.tube([(0, 0, h - 0.10), (0.78, 0, h - 0.10)], 0.045, B.POLE, 4)
    n = 5
    for i in range(n):
        z1, z0 = h - 0.14 - 2.5 * i / n, h - 0.14 - 2.5 * (i + 1) / n
        o = [0.10 * math.sin(1.7 * j + x) * j / n for j in (i, i + 1)]
        q.add([(0.06, 0, z1), (0.80 + o[0], 0, z1), (0.80 + o[1], 0, z0), (0.06, 0, z0)], [(0, 1, 2, 3)], F.shade(rgb, (1.06, 0.94)[i % 2]))
    unshadowed(before)


def ice_flag(k, x, y, z):
    """氷の旗: 白地に青い波と赤い印（字ではない）。正面を向く"""
    w, h = 1.25, 1.35
    k.add([(x - w / 2, y, z - h), (x + w / 2, y, z - h), (x + w / 2, y, z), (x - w / 2, y, z)], [(0, 1, 2, 3)], (255, 255, 250))
    n = 6
    for i in range(n):
        a, b = x - w / 2 + w * i / n, x - w / 2 + w * (i + 1) / n
        up = [0.34 + 0.13 * math.sin(2.1 * j) for j in (i, i + 1)]
        k.add([(a, y - 0.03, z - h), (b, y - 0.03, z - h), (b, y - 0.03, z - h + up[1]), (a, y - 0.03, z - h + up[0])], [(0, 1, 2, 3)], (48, 122, 214))
    # 印は斜めのひと筆。丸は日の丸に、2 本以上の線は字に見える
    k.add([(x + a, y - 0.04, z + c) for a, c in ((-0.36, -0.62), (-0.20, -0.80), (0.38, -0.34), (0.26, -0.14), (-0.02, -0.28))], [(0, 1, 2, 3, 4)], (232, 48, 40))


def hang_ring(k, x, y, z, key, r=0.46):
    """軒に吊るした浮き輪。正面を向く。色の地に、明るい所を 3 つ"""
    n, m, t = 18, 8, 0.17
    for c in (0, 1):
        v, f = [], []
        for i in range(n):
            if (i % 6 >= 4) != bool(c):
                continue
            o = len(v)
            for e in (0, 1):
                w = 2 * math.pi * (i + e) / n
                v += [(x + (r + t * math.cos(p)) * math.cos(w), y + t * math.sin(p), z + (r + t * math.cos(p)) * math.sin(w)) for p in (2 * math.pi * j / m for j in range(m))]
            f += [(o + j, o + m + j, o + m + (j + 1) % m, o + (j + 1) % m) for j in range(m)]
        k.add(v, f, HUNG[key][c])
    k.tube([(x, y, z + r), (x, y, z + r + 0.30)], 0.035, WOOD_LT, 4)


def board_sign(k, x0, x1, y, z0, z1, ground, wave, band):
    """軒の上の看板。色の帯と波だけ。裏は板"""
    k.box((x0 + x1) / 2, y + 0.16, z0, x1 - x0, 0.10, z1 - z0, WOOD)
    k.box((x0 + x1) / 2, y + 0.06, z0, x1 - x0, 0.12, z1 - z0, ground)
    n = max(6, round((x1 - x0) / 0.35))
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        up = [(z1 - z0) * (0.36 + 0.14 * math.sin(1.5 * j)) for j in (i, i + 1)]
        k.add([(a, y - 0.03, z0), (b, y - 0.03, z0), (b, y - 0.03, z0 + up[1]), (a, y - 0.03, z0 + up[0])], [(0, 1, 2, 3)], wave)
    k.box((x0 + x1) / 2, y - 0.02, z1 - 0.20, x1 - x0, 0.05, 0.20, band)


def table(k, x, y, z, food=0):
    """ちゃぶ台と、皿・かき氷・瓶"""
    k.box(x, y, z + 0.36, 1.30, 0.85, 0.10, (150, 84, 48))
    for a in (-0.5, 0.5):
        k.box(x + a, y, z, 0.12, 0.6, 0.36, WOOD_DK)
    for i, (a, b, c) in enumerate(((-0.40, -0.15, (240, 84, 90)), (0.05, 0.18, (250, 214, 90)), (0.40, -0.12, (112, 206, 150)))):
        k.lathe((x + a, y + b, z + 0.46), (0, 0, 1), ((0.10, 0), (0.17, 0.12)), WHITE, 8)
        k.ball(x + a, y + b, z + 0.64, 0.14, c if (i + food) % 3 else WHITE)
    k.tube([(x + 0.18, y - 0.28, z + 0.46), (x + 0.18, y - 0.28, z + 0.84)], 0.07, (96, 62, 36), 6)


def counter(k, x0, x1, y, z0=0.0):
    """売店のカウンター: 板の前面に色の帯、天板、かき氷機、シロップと飲み物の瓶、焼き台"""
    w, mid = x1 - x0, (x0 + x1) / 2
    k.box(mid, y, z0, w, 0.75, 1.25, WHITE)
    n = round(w / 0.5)
    for i in range(n):                                      # 前面の幕（赤白）
        a = x0 + w * i / n
        k.add([(a, y - 0.40, z0 + 0.35), (a + w / n, y - 0.40, z0 + 0.35), (a + w / n, y - 0.40, z0 + 1.20), (a, y - 0.40, z0 + 1.20)], [(0, 1, 2, 3)], (B.RED, (255, 250, 240))[i % 2])
    k.box(mid, y - 0.06, z0 + 1.25, w + 0.12, 0.98, 0.10, WOOD_LT)
    z = z0 + 1.35
    q = k.at(x0 + 0.55, y - 0.02, z)                        # かき氷機: 台・柱・はずみ車・氷
    q.box(0, 0, 0, 0.56, 0.52, 0.10, (40, 122, 128))
    for e in (-0.22, 0.22):
        q.box(e, 0, 0.1, 0.10, 0.12, 0.72, (40, 122, 128))
    q.box(0, 0, 0.72, 0.58, 0.34, 0.16, (56, 146, 150))
    q.box(0, 0, 0.44, 0.28, 0.28, 0.24, (226, 244, 250))
    q.lathe((0.34, 0, 0.72), (1, 0, 0), ((0.30, 0), (0.30, 0.07)), (206, 62, 48), 12)
    for i, c in enumerate(((228, 40, 52), (44, 168, 84), (250, 196, 36), (54, 120, 220), (236, 110, 40))):
        x = x0 + 1.15 + 0.27 * i
        if x < x1 - 0.8:
            k.tube([(x, y - 0.12, z), (x, y - 0.12, z + 0.38)], 0.095, c, 6)
            k.tube([(x, y - 0.12, z + 0.38), (x, y - 0.12, z + 0.52)], 0.05, WHITE, 5)
    k.box(x1 - 0.50, y, z, 0.80, 0.55, 0.14, (70, 70, 74))    # 焼き台
    k.box(x1 - 0.50, y, z + 0.14, 0.56, 0.34, 0.08, (206, 138, 66))


def cooler(k, x, y, turn=-90):
    """飲み物の冷蔵ケース。薄い緑の箱。ガラスは 1 枚の一様な明かりで、瓶は下の段だけ（間に並べると、夜に残りの光が字に見える）"""
    q = local(k, x, y, turn)
    q.box(0, 0, 0, 0.80, 1.15, 2.15, (150, 200, 176))
    q.box(0.42, 0, 1.82, 0.04, 1.05, 0.26, (244, 196, 84))
    lamp(q.add(*C.box(0.42, 0, 1.25, 0.05, 0.95, 1.00, 0), (193, 177, 209)), "window_lit1")
    q.box(0.42, 0, 0.30, 0.05, 0.95, 0.42, (70, 92, 92))
    for i, c in enumerate(((240, 130, 40), (236, 200, 50), (40, 150, 84), (150, 84, 48))):
        q.box(0.47, -0.36 + 0.24 * i, 0.32, 0.05, 0.18, 0.34, c)


def booth(k, x0, n, y0, y1, h, rnd, summer, tin, cloths, shut=0):
    """更衣室: 幅 1.7 の個室 n つ。正面のカーテンは、1 つおきに少し開く"""
    w = 1.7
    x1 = x0 + w * n
    strips(k, (x1, y0), (x1, y1), 0.1, h, BOARDS if summer else DOORS, rnd)
    strips(k, (x0, y1), (x0, y0), 0.1, h, BOARDS if summer else DOORS, rnd)
    strips(k, (x1, y1), (x0, y1), 0.1, h + 0.1, BOARDS if summer else DOORS, rnd)
    k.box((x0 + x1) / 2, (y0 + y1) / 2, 0, w * n, y1 - y0, 0.18, WOOD_LT)
    k.box((x0 + x1) / 2, y0 + 0.5, 0.18, w * n - 0.1, 0.06, h - 0.2, (84, 62, 46))      # 個室の中の暗がり
    for i in range(n + 1):
        k.box(x0 + w * i, y0, 0, 0.16, 0.16, h, WOOD_LT)
    k.box((x0 + x1) / 2, y0, h - 0.34, w * n, 0.12, 0.30, WHITE)
    for i in range(n):
        a = x0 + w * i + 0.08
        if summer:
            m, span = 6, (w - 0.16) * ((0.98, 0.62)[i % 2])
            for j in range(m):
                p, q = a + span * j / m, a + span * (j + 1) / m
                d = (0.0, 0.10)
                k.add([(p, y0 - d[j % 2], 0.40), (q, y0 - d[(j + 1) % 2], 0.40), (q, y0 - d[(j + 1) % 2] * 0.4, h - 0.34), (p, y0 - d[j % 2] * 0.4, h - 0.34)], [(0, 1, 2, 3)], B.CLOTH[cloths[i % len(cloths)]][j % 2])
        else:
            strips(k, (a, y0 - 0.03), (a + w - 0.16, y0 - 0.03), 0.2, h - 0.34, DOORS, rnd, 0.4)
            if i % 2 == shut % 2:                           # 筋かいの打ちつけ
                k.tube([(a + 0.1, y0 - 0.08, 0.5), (a + w - 0.3, y0 - 0.08, h - 0.6)], 0.07, WOOD_DK, 4)
    shed_roof(k, x0 - 0.22, x1 + 0.22, y0 - 0.45, y1 + 0.15, h + 0.02, h + 0.34, tin, rnd)


def tank(k, x, y, z):
    """屋根の上の水のタンク"""
    k.box(x, y, z, 1.15, 0.95, 0.12, WOOD_DK)
    k.lathe((x, y, z + 0.12), (0, 0, 1), ((0.56, 0), (0.58, 0.05), (0.58, 0.72), (0.48, 0.80), (0.20, 0.82), (0.20, 0.92)), (232, 208, 140), 16, False)


def shower(k, x, y, heads=1, run=True, slats=True):
    """外のシャワー: 柱・曲がった管・じょうろ口・蛇口と、足元のすのこ。水は正面へ落ちる"""
    w = 1.5 * heads
    if slats:
        for i in range(5):
            k.box(x, y - 1.15 + 0.30 * i, 0.06, w, 0.20, 0.12, (WOOD_LT, FLOOR[0])[i % 2])
        for e in (-1, 1):
            k.box(x + e * (w / 2 - 0.2), y - 0.55, 0, 0.14, 1.5, 0.07, WOOD_DK)
    k.box(x, y + 0.34, 0.25, w, 0.12, 1.55, (126, 190, 206))        # 仕切りの板（水色のペンキ）
    k.box(x, y + 0.34, 1.80, w + 0.1, 0.20, 0.10, WHITE)
    for i in range(heads):
        a = x - w / 2 + 1.5 * (i + 0.5)
        k.box(a, y + 0.18, 0, 0.16, 0.16, 2.75, WHITE)
        k.tube([(a, y + 0.10, 2.66), (a, y - 0.45, 2.80), (a, y - 0.62, 2.62)], 0.065, STEEL, 6)
        k.lathe((a, y - 0.62, 2.64), (0, 0, -1), ((0.07, 0), (0.20, 0.14)), STEEL_DK, 10)
        k.tube([(a, y + 0.06, 1.15), (a, y - 0.16, 1.15)], 0.08, B.RED, 6)
        if run and i % 2 == 0:
            for dx, dy in ((-0.14, 0), (0.14, 0.05), (0, -0.14), (0.05, 0.14)):
                k.tube([(a + dx * 0.7, y - 0.62 + dy, 2.45), (a + dx * 1.7, y - 0.62 + dy * 1.7, 0.2)], 0.032, WATER, 4)


def crates(k, x, y, cols, turn=0):
    """裏に積んだ瓶の箱"""
    q = local(k, x, y, turn)
    for i, n in enumerate(cols):
        for j in range(n):
            c = ((226, 176, 44), (58, 138, 104), (196, 112, 58))[(i * 2 + j) % 3]
            q.box(0.02 * (j % 2), 0.95 * i, 0.50 * j, 0.68, 0.86, 0.44, c)
            q.box(0.02 * (j % 2), 0.95 * i, 0.50 * j + 0.20, 0.72, 0.60, 0.10, F.shade(c, 0.6))


def gas(k, x, y):
    """ガスのボンベ 2 本"""
    for e in (0, 0.55):
        k.lathe((x + e, y, 0), (0, 0, 1), ((0.24, 0), (0.24, 1.12), (0.10, 1.34), (0.10, 1.50)), (206, 208, 204), 10)


def stack(k, x, y, z, rgb, turn=0):
    """しまった卓と椅子: 脚を畳んで重ねた卓の山と、重ねた丸椅子。上に平らなシートを載せ、ロープで縛る。横から中身が見える"""
    q = local(k, x, y, turn, z)
    for e in (-0.95, 0.0):                                  # 卓の山（2 列）
        for s in (-0.5, 0.5):
            q.box(e, s, 0, 0.75, 0.12, 0.12, WOOD_DK)
        for i in range(5):
            q.box(e + 0.03 * (i % 2), 0.02 * (i % 3), 0.12 + 0.15 * i, 0.88, 1.50, 0.09, ((150, 84, 48), (176, 112, 66))[i % 2])
            q.box(e, 0, 0.21 + 0.15 * i, 0.70, 1.20, 0.06, WOOD_DK)
    for s in (-0.42, 0.30):                                 # 重ねた丸椅子
        for i in range(4):
            q.lathe((0.84, s, 0.20 * i), (0, 0, 1), ((0.22, 0), (0.28, 0.13), (0.28, 0.17)), ((214, 168, 108), (186, 140, 86))[i % 2], 10)
    x0, x1, w, top = -1.43, 1.15, 0.79, 0.94                # シート: 平らな面と、短い垂れ
    n = 7
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        c = F.shade(rgb, (1.0, 1.05)[i % 2])
        q.add([(a, -w, top), (b, -w, top), (b, w, top), (a, w, top)], [(0, 1, 2, 3)], c)
        for e in (-1, 1):
            d = [top - 0.10 - 0.05 * (j % 2) for j in (i, i + 1)]
            q.add([(a, e * w, top), (b, e * w, top), (b, e * (w + 0.05), d[1]), (a, e * (w + 0.05), d[0])], [(0, 1, 2, 3) if e > 0 else (3, 2, 1, 0)], c)
    for x, t in ((x0, -0.05), (x1, 0.05)):
        q.add([(x, -w, top), (x, w, top), (x + t, w, top - 0.13), (x + t, -w, top - 0.13)], [(0, 1, 2, 3)], rgb)
    for x in (-0.95, 0.05):
        q.tube([(x, -w - 0.07, 0.1), (x, -w - 0.07, top), (x, w + 0.07, top), (x, w + 0.07, 0.1)], 0.045, (232, 224, 200), 4)


def back_side(k, x, y, zb, summer):
    """裏の勝手口（ひさし・踏み段）と、台所の換気の筒。x は戸の中心、y は壁の面"""
    k.box(x, y + 0.06, 0.28, 1.50, 0.12, 2.56, WHITE)                       # 枠
    if summer:                                              # 開いた戸の中の暗がりと、縞ののれん
        k.box(x, y + 0.11, 0.34, 1.20, 0.08, 2.36, (74, 56, 44))
        for i in range(5):
            k.box(x - 0.48 + 0.24 * i, y + 0.18, 1.45, 0.22, 0.05, 1.25, ((236, 226, 196), (70, 140, 146))[i % 2])
    else:
        k.box(x, y + 0.11, 0.34, 1.20, 0.08, 2.36, (112, 142, 136))
        k.box(x, y + 0.17, 1.35, 1.20, 0.06, 0.14, WOOD_DK)
        k.box(x - 0.44, y + 0.18, 1.58, 0.10, 0.08, 0.24, STEEL_DK)
    k.box(x, y + 0.45, 0, 1.45, 0.75, 0.26, (178, 174, 166))                # 踏み段
    for i in range(6):                                      # ひさし
        a = x - 0.99 + 0.33 * i
        k.add([(a, y + 0.95, 2.98), (a, y, 3.28), (a + 0.33, y, 3.28), (a + 0.33, y + 0.95, 2.98)], [(0, 3, 2, 1)], F.shade((224, 122, 84), (1.05, 0.90)[i % 2]))
    for e in (-0.92, 0.92):
        k.tube([(x + e, y + 0.05, 2.45), (x + e, y + 0.85, 2.96)], 0.06, WOOD_LT, 4)
    g = x - 1.20                                            # 換気の筒: 壁の箱から出て、軒の外を上がる
    k.box(g, y + 0.20, 2.05, 0.62, 0.40, 0.70, STEEL)
    for i in range(3):
        k.box(g, y + 0.42, 2.15 + 0.20 * i, 0.50, 0.05, 0.08, STEEL_DK)
    k.tube([(g, y + 0.35, 2.70), (g, y + 0.66, 3.05), (g, y + 0.66, zb + 0.95)], 0.19, STEEL, 10)
    for z in (3.35, zb + 0.35):
        k.tube([(g, y + 0.66, z), (g, y + 0.66, z + 0.10)], 0.225, STEEL_DK, 10)
    k.lathe((g, y + 0.66, zb + 1.02), (0, 0, 1), ((0.34, 0), (0.30, 0.06), (0.04, 0.24)), STEEL_DK, 12)


def hung_tarp(k, x0, x1, y, z0, z1, rgb=TARP):
    """開口をふさいで吊るしたシート。縦のしわと、横のロープ"""
    n = round((x1 - x0) / 0.5)
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        d = (0.0, 0.13)
        k.add([(a, y - d[i % 2], z0), (b, y - d[(i + 1) % 2], z0), (b, y, z1), (a, y, z1)], [(0, 1, 2, 3)], F.shade(rgb, (1.0, 1.10, 0.94)[i % 3]))
    k.tube([(x0, y - 0.17, z0 + (z1 - z0) * 0.45), (x1, y - 0.17, z0 + (z1 - z0) * 0.50)], 0.05, (232, 224, 200), 4)


def shutters(k, x0, x1, y, z0, z1, rnd, brace=True):
    """正面をふさぐ板戸。1 枚 1.9 ほどで、枠と横の押さえ"""
    n = max(1, round((x1 - x0) / 1.9))
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        t = rnd.choice((0.92, 1.0, 1.07))
        strips(k, (a, y), (b, y), z0, z1, [F.shade(c, t) for c in DOORS], rnd, 0.40)
        k.box(a, y - 0.05, z0, 0.12, 0.10, z1 - z0, WOOD_DK)
        for g in (0.20, 0.78) if brace else (0.5,):
            k.box((a + b) / 2, y - 0.06, z0 + (z1 - z0) * g, b - a - 0.1, 0.08, 0.14, WOOD)
    k.box(x1, y - 0.05, z0, 0.12, 0.10, z1 - z0, WOOD_DK)


def hall(k, layout, summer, rnd, x0, x1, y0, y1, split, eave, ridge, rgb, closed):
    """大屋根の 1 棟。x0〜split が座敷、split〜x1 が売店。closed は夏の外に座敷・売店をふさぐ物（door か tarp）"""
    yr = y0 + (y1 - y0) * 0.55
    out = 0.40
    slope = (ridge - eave) / (yr - y0 + out)
    za = eave + slope * out - 0.12                          # 正面の壁の線の、屋根の下の高さ
    back = ridge - slope * (y1 + 0.4 - yr)
    zb = back + slope * 0.4 - 0.12
    under = lambda y: ridge - slope * abs(y - yr) - 0.12    # noqa: E731
    floor(k, x0, x1, y0 - 0.35, y1, DECK, rnd)
    posts = [x0 + (split - x0) * i / 3 for i in range(4)] + [x1]
    for x in posts:
        k.box(x, y0, 0, 0.20, 0.20, za, WOOD)
    k.box((x0 + x1) / 2, y0, za - 0.25, x1 - x0, 0.16, 0.25, WOOD_LT)
    wall = BOARDS if summer else DOORS
    strips(k, (x1, y1), (x0, y1), 0.15, zb, BOARDS, rnd)                    # 裏
    a, b = x0 + (x1 - x0) * 0.40, x0 + (x1 - x0) * 0.60       # 裏の、トタンを張って直した所
    strips(k, (b, y1 + 0.05), (a, y1 + 0.05), 0.25, zb - 0.1, [F.shade(rgb, v) for v in (1.05, 0.90)], rnd, 0.33)
    for z in (0.12, 1.35):                                  # 土台と胴縁。板の壁がのっぺりしないように
        k.box((x0 + x1) / 2, y1 + 0.05, z, x1 - x0, 0.10, 0.16, WOOD_DK if z < 1 else WOOD)
    back_side(k, x1 - 1.95, y1 + 0.05, zb, summer)
    n = 10
    for s, x in ((1, x1), (-1, x0)):
        for i in range(n):                                  # 妻: 上は白く塗った板
            a, b = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
            k.add([(x, a, eave - 0.1), (x, b, eave - 0.1), (x, b, max(under(b), eave - 0.1)), (x, a, max(under(a), eave - 0.1))], [(0, 1, 2, 3)], (WHITE, (232, 228, 214))[i % 2])
        k.box(x + 0.04 * s, (y0 + y1) / 2, eave - 0.22, 0.12, y1 - y0, 0.18, WOOD_DK)
    strips(k, (x1, y0), (x1, y1), 0.15, eave - 0.1, wall, rnd)              # 売店の側の妻
    mid = (y0 + y1) / 2
    strips(k, (x0, y1), (x0, mid), 0.15, eave - 0.1, wall, rnd)             # 座敷の側の妻の奥半分
    if summer:
        B.screen(k, (x0 - 0.08, mid + 0.2), (x0 - 0.08, mid - 1.3), 1.5, eave - 0.1)      # 手前半分は巻き上げたよしず
        k.tube([(x0, y0, DECK + 0.75), (x0, mid, DECK + 0.75)], 0.07, WOOD_LT, 5)
    else:
        strips(k, (x0, mid), (x0, y0), 0.15, eave - 0.1, [F.shade(c, 0.93) for c in DOORS], rnd)
        k.box(x0 - 0.05, (y0 + mid) / 2, 1.5, 0.08, mid - y0, 0.14, WOOD)
    tin_roof(k, x0 - 0.5, x1 + 0.5, (y0 - out, yr, y1 + 0.4), (eave, ridge, back), rgb, rnd)
    for g in (0.25, 0.66):                                  # 裏の小窓
        x = x0 + (x1 - x0) * g
        k.box(x, y1 + 0.04, 1.65, 1.45, 0.12, 0.95, WHITE)
        if summer:
            for e in (-0.33, 0.33):
                lamp(k.add(*C.box(x + e, y1 + 0.10, 2.12, 0.54, 0.06, 0.66, 0), F.LAMP), "window_dark")
        else:
            strips(k, (x + 0.66, y1 + 0.12), (x - 0.66, y1 + 0.12), 1.70, 2.52, DOORS, rnd, 0.35)
    if not summer:
        for name, a, b in ((closed[0], x0 + 0.08, split - 0.05), (closed[1], split + 0.05, x1 - 0.08)):
            if name == "tarp":
                hung_tarp(k, a, b, y0 - 0.12, DECK + 0.05, za - 0.22)
            else:
                shutters(k, a, b, y0 - 0.10, DECK, za - 0.22, rnd)
        return
    # 座敷: ござ・卓・人
    w = split - x0
    m = round(w / 1.7)
    for i in range(m):
        for j in range(2):
            cx, cy = x0 + w * (i + 0.5) / m, y0 + 1.30 + 2.40 * j
            k.box(cx, cy, DECK, w / m - 0.10, 2.25, 0.05, GOZA[(i + j) % 2])
            for e in (-1, 1):
                k.box(cx + e * (w / m / 2 - 0.10), cy, DECK + 0.05, 0.09, 2.25, 0.02, (120, 148, 92))
    k.box(split, y0 + 1.6, DECK, 0.12, 2.6, 1.0, WOOD_LT)
    y = y0 + 2.80                                           # 奥の仕切り。軒の下から見えるのは、ここの高さ 2 まで
    strips(k, (x0 + 0.1, y), (split, y), DECK, 2.9, [F.shade(c, 0.9) for c in BOARDS], rnd)
    for x in (x0 + 1.15, x0 + 3.95, x0 + 6.75):              # 障子の小窓。夜に灯る
        k.box(x, y - 0.05, 0.80, 1.36, 0.10, 0.94, WOOD_DK)
        for e in (-0.31, 0.31):
            lamp(k.add(*C.box(x + e, y - 0.12, 1.27, 0.54, 0.05, 0.74, 0), (193, 177, 209)), "window_lit1")


def guests(k, groups, y):
    """座敷の卓と人。groups = (x, 卓の絵の番号, [(dx, dy, 向き, 水着, 女, 頭, 肌, 大きさ), …])"""
    for x, food, people in groups:
        table(k, x, y, DECK + 0.06, food)
        for dx, dy, t, suit, woman, cap, skin, s in people:
            B.sit(k, x + dx, y + dy, face(t), suit, woman, cap, skin, False, s, DECK + 0.08)


# ---------------------------------------------------------------- 組み立て
def parasol_table(k, x, y, z, cloth, people):
    """テラスの丸い卓とパラソル、腰かける人"""
    k.lathe((x, y, z + 0.78), (0, 0, 1), ((0.72, 0), (0.72, 0.09)), WHITE, 14)
    for i, c in enumerate(((240, 84, 90), (250, 214, 90))):
        k.ball(x - 0.3 + 0.55 * i, y - 0.32, z + 0.98, 0.13, c)
    B.parasol(F.Kit(place=k.m @ Matrix.Translation((0, 0, z))), x, y, cloth, 1.45, 3.0, 0)
    for deg, suit, woman, cap, skin, s in people:
        t = math.radians(deg)
        px, py = x + 1.18 * math.cos(t), y + 1.18 * math.sin(t)
        k.lathe((px, py, z), (0, 0, 1), ((0.24, 0), (0.24, 0.50)), (226, 232, 232), 8)
        B.perch(k, px, py, z + 0.50, deg + 180, suit, woman, cap, skin, s)


def house(k, layout, summer, rnd):
    x0, x1, y0, y1, split, eave = -8.4, 4.2, 2.3, 8.2, -0.5, 4.05
    hall(k, layout, summer, rnd, x0, x1, y0, y1, split, eave, 5.60, TIN, (("door", "tarp"), ("tarp", "door"), ("door", "door"), ("door", "tarp"))[layout])
    booth(k, 5.4, 2, 4.4, 6.3, 2.75, rnd, summer, (224, 122, 84), ("yw", "tw"), layout)
    tz = 0.36
    floor(k, -8.4, 2.2, -4.2, 1.75, tz, rnd)
    k.box(-3.6, -4.45, 0, 2.4, 0.5, 0.18, WOOD_LT)          # テラスの踏み段
    for p, q in (((-8.2, -4.0), (-5.1, -4.0)), ((-2.1, -4.0), (2.0, -4.0)), ((-8.2, -4.0), (-8.2, 1.4))):      # 手すり
        a, b = Vector((*p, tz)), Vector((*q, tz))
        m = max(2, round((b - a).length / 1.5))
        for i in range(m + 1):
            c = a.lerp(b, i / m)
            k.box(c.x, c.y, tz, 0.13, 0.13, 0.80, WHITE)
        for h in (0.45, 0.80):
            k.tube([a + Vector((0, 0, h)), b + Vector((0, 0, h))], 0.065, WHITE, 4)
    if summer:
        tank(k, 6.3, 5.5, 3.05)
        guests(k, ((-6.7, 0, ((-1.05, 0.15, 0, B.GREEN, True, False, 2, 1.0), (1.05, 0.2, 180, B.NAVY, False, False, 1, 1.0))),
                   (-2.8, 2, ((-1.05, 0.2, 0, B.RED, False, False, 0, 1.0), (1.0, 0.1, 180, B.PINK, True, "straw", 2, 1.0), (0.1, 1.05, -90, B.BLUE, False, False, 0, 0.8)))), y0 + 0.62)
        counter(k, split + 0.25, 3.1, y0 - 0.15, 0.1)
        B.stand(k, 0.6, y0 + 0.85, face(-90), WHITE, False, B.BLUE, 1, z=DECK)
        B.stand(k, 2.2, y0 + 0.85, face(-90), B.YELLOW, True, B.RED, 0, z=DECK)
        cooler(k, 3.70, y0 - 0.45)
        for x, c, z in ((-7.85, "b", 3.20), (-5.65, "r", 3.15), (-4.55, "y", 3.20), (-2.55, "g", 3.15), (-0.8, "p", 3.20)):
            hang_ring(k, x, y0 - 0.30, z, c)
        ice_flag(k, 0.6, y0 - 0.62, 3.82)
        board_sign(k, 0.9, 4.5, y0 - 0.60, 3.85, 4.90, (255, 250, 236), (240, 96, 62), (36, 140, 150))
        for x in (-6.7, -3.5, 2.2):
            bulb(k, x, y0 - 0.30, 3.30)
        parasol_table(k, -6.3, -1.5, tz, "rw", ((200, B.NAVY, False, True, 1, 1.0), (-60, B.TEAL, True, "straw", 2, 1.0)))
        parasol_table(k, -0.3, -1.9, tz, "bw", ((-120, B.RED, True, False, 2, 1.0), (-15, B.BLACK, False, False, 1, 1.0), (170, B.ORANGE, False, B.YELLOW, 0, 0.8)))
        B.stand(k, -3.4, -2.6, face(80), B.BLUE, False, True, 1, walk=0.18, z=tz)
        B.stand(k, 1.2, 0.35, face(90), B.PINK, True, False, 2, z=tz)
        for px in (-8.2, 2.0):                              # テラスの隅の灯
            k.tube([(px, -4.0, tz), (px, -4.0, 2.7)], 0.08, WHITE, 5)
            lamp(k.add(*C.box(px, -4.0, 2.85, 0.30, 0.30, 0.34, 0), WHITE), "light_white")
            k.box(px, -4.0, 3.02, 0.46, 0.46, 0.10, WOOD_DK)
        shower(k, 7.1, 0.6, 2)
        B.stand(k, 6.35, -0.05, face(-60), B.GREEN, True, False, 2, "up", z=0.16)
        B.stand(k, 8.5, 2.9, face(-120), B.NAVY, False, False, 1, walk=0.15)
        for x, y, c in ((-9.2, -5.6, NOBORI[0]), (-5.6, -5.7, NOBORI[1]), (3.3, -5.2, NOBORI[0])):
            nobori(k, layout, x, y, c)
        q = k.at(6.2, -4.6, 0)                              # 貸し出しの浮き輪の竿と浮きマット
        for e in (-1.5, 1.5):
            q.tube([(e, 0, 0), (e, 0, 1.75)], 0.085, WOOD, 5)
        q.tube([(-1.7, 0, 1.68), (1.7, 0, 1.68)], 0.075, WOOD_LT, 5)
        for i, c in enumerate(("o", "b", "r")):
            hang_ring(q, -0.98 + 0.98 * i, -0.10, 1.08, c, 0.40)
        B.airmat(k, 7.4, -6.6, face(25), "bw")
        B.stand(k, 4.9, -6.4, face(60), B.TEAL, True, "straw", 2)
        B.stand(k, 4.0, -7.0, face(50), B.RED, False, True, 0, s=0.8)
        B.bench(k.at(-1.6, -7.0, 0, 90), 0, 0, 2.2)
        B.perch(k, -2.0, -7.1, 0.65, -90, B.ORANGE, True, True, 2)
        B.perch(k, -1.1, -7.1, 0.65, -90, B.BLUE, False, False, 1)
        B.stand(k, -6.6, -7.4, face(75), B.NAVY, False, False, 1, walk=0.2)
        B.stand(k, -7.6, -7.7, face(75), B.YELLOW, True, True, 0, s=0.8, walk=0.15, swim="bw")
    else:
        shower(k, 7.1, 0.6, 2, False, False)
        x, y, z, rgb, turn = ((-6.6, 0.4, tz, SHEETS[0], 0), (0.2, -2.4, tz, SHEETS[0], 90), (6.6, -3.9, 0, SHEETS[1], 12), (-3.2, 0.5, tz, SHEETS[0], 0))[layout]
        stack(k, x, y, z, rgb, turn)
        if layout == 1:
            B.stakes(k, ((5.4, -5.4), (7.0, -5.9), (8.5, -5.2)))
        elif layout == 3:
            B.stakes(k, ((-7.6, -6.6), (-5.9, -7.3)))
    crates(k, -6.6, 8.80, (2, 3, 1) if summer else (1, 2), 90)
    gas(k, -0.75, 8.65)


TRAILS = ([(-3.7, -5.0), (-4.2, -8.9)], [(-2.9, -5.1), (1.6, -6.0), (4.3, -8.4)], [(4.3, -3.4), (6.4, -2.0)], [(-7.0, -8.4), (-4.6, -5.4)])      # 夏の足跡（中の座標）


# ---------------------------------------------------------------- 描く
def _id_shot(name, parts, wx, wy):
    """見えている物がどのマスの上か（世界座標の x・y のマスの番号）。物の無い画素は -1"""
    sc = bpy.context.scene
    keep = sc.eevee.taa_render_samples, sc.render.filter_size
    for ob in parts:
        ob.data.materials[0] = LG._id_material(False, wx, wy)
    sc.eevee.taa_render_samples, sc.render.filter_size = 1, 0.01
    im = R.load_rgba8(render_cell(name + "_id"))
    sc.eevee.taa_render_samples, sc.render.filter_size = keep
    ix, iy = (abs(im[..., c].astype(int)[..., None] - LG.STEPS).argmin(-1) for c in (1, 2))
    return np.where(im[..., 3] >= 128, ix + 10 * iy, -1)


def _seen(name, parts, chosen):
    """parts のうち chosen の物が見えている画素"""
    for ob in parts:
        ob.data.materials[0] = F._lamp_material(ob in chosen)
    return R.load_rgba8(render_cell(name))[..., 3] >= 128


def _lamps(name, parts):
    """夜に灯る色ごとの、見えている画素"""
    return {kind: _seen(f"{name}_{kind}", parts, [ob for ob in parts if ob.get("lamp") == kind]) for kind in sorted({ob["lamp"] for ob in parts if ob.get("lamp")})}


def _deck_snow(own, seen, sand):
    """テラスの雪を、まわりの砂の雪と同じ色と影の色にする（描いた雪の影は灰色になる）"""
    c = own[..., :3]
    snow = seen & (own[..., 3] >= 250) & (c.max(-1) - c.min(-1) < 26) & (c.mean(-1) > 110)
    if snow.any():
        lum = c.mean(-1)
        lit = np.percentile(lum[snow], 90)
        dark = np.clip((1 - lum / lit) / DECK_DARK, 0, 1)[..., None]
        own[snow, :3] = (sand * (1 - dark + dark * B.SHADE[1]))[snow]


def _ground(wx, wy):
    return C.mesh_object("ground", *C.box(0, 0, -0.5, wx * C.TILE + 2 * quay.PAD, wy * C.TILE + 2 * quay.PAD, 1.0), quay.shadow_ground())


def draw(name, layout, season, floor_rgb, full):
    """1 つの向き・季節を、マスごとのセル（RGB と不透明の別、灯の画素）の列で返す"""
    wx, wy = SIZE[::-1] if layout % 2 else SIZE
    B.SNOWING = season == 2
    C.clear_models()
    base = _ground(wx, wy)
    bare = F._light(R.load_rgba8(render_cell(name + "_bare")))
    house(F.Kit(layout), layout, season == 0, random.Random(SEED + 10 * layout))
    parts = [ob for ob in bpy.context.scene.objects if ob.type == "MESH" and ob is not base]
    top = max((ob.matrix_world @ v.co).z for ob in parts for v in ob.data.vertices)
    if season == 2:
        snow = heliport.ROAD_SNOW()
        for ob in parts:
            if not ob.get("snowless"):
                ob.data.materials[0] = F.snow_capped(ob.data.materials[0], snow)
    for ob in parts:
        ob.visible_camera = False
    cast = F._light(R.load_rgba8(render_cell(name + "_cast")))
    for ob in parts:
        ob.visible_camera = True
    base.is_holdout = True
    own = R.load_rgba8(render_cell(name + "_own")).astype(float)
    lamps = _lamps(name, parts)
    floors = _seen(name + "_floor", parts, [ob for ob in parts if ob.get("floor")]) if season == 2 else None
    ident = _id_shot(name, parts, wx, wy)

    pos = SB.centres(SIZE, layout)
    shift = [(round((x - y) * 3.2), round((x + y) * 6.4)) for x, y in pos]
    sand, dia, want, which = np.zeros((CELL, CELL, 3)), np.zeros((CELL, CELL), bool), np.zeros((CELL, CELL), bool), np.full((CELL, CELL), -1)
    low = np.zeros((CELL, CELL, 3), np.uint8)               # 砂のセルを、菱形の中心が CY に来るよう 64 下げた物
    low[:] = R.TRANSPARENT
    low[64:] = floor_rgb[:CELL - 64]
    for i, s in enumerate(shift):
        f, m = np.roll(low, s, (0, 1)), np.roll(full, s, (0, 1))
        on = (f != R.TRANSPARENT).any(-1)
        sand[on], dia[on] = f[on], True
        want |= m
        which[m] = i
    yy, xx = np.mgrid[0:CELL, 0:CELL] + 0.5
    u, w = (xx - CELL / 2) / 6.4, (yy - CY) / 3.2
    dark = np.clip((1 - cast / np.maximum(bare, 1e-4)) / 0.55, 0, 1)
    if season == 0:
        turn = Matrix.Rotation(math.radians(90 * layout), 3, "Z")
        for line in TRAILS:
            for p in B.trail(line):
                px, py, _ = turn @ Vector((*p, 0))
                r, c = int(CY + (px - py) * 3.2), int(CELL / 2 + (px + py) * 6.4)
                dark[r, c:c + 2] = np.maximum(dark[r, c:c + 2], B.STEP_SHADE)
    far = np.minimum(5 * wx - (u + w) / 2, 5 * wy - (u - w) / 2)
    dark = (dark * np.clip(far / FADE, 0, 1))[..., None]
    hole = want & ~dia & ((dark[..., 0] > 0.02) | (own[..., 3] > 0))
    sand[hole] = np.median(floor_rgb[(floor_rgb != R.TRANSPARENT).any(-1)], axis=0)
    dia |= hole
    if season == 2:
        _deck_snow(own, floors, sand)
    sand = sand * (1 - dark + dark * B.SHADE[season == 2])
    a = own[..., 3:] / 255
    solid = dia | (own[..., 3] >= F.OBJ_ALPHA)
    rgb = np.where(dia[..., None], np.rint(sand * (1 - a) + own[..., :3] * a), own[..., :3]).astype(np.uint8)

    number = {round(x / 10 + (wx - 1) / 2) + 10 * round(y / 10 + (wy - 1) / 2): i for i, (x, y) in enumerate(pos)}
    for code, i in number.items():
        which[ident == code] = i
    for _ in range(8):                                      # 輪郭だけの画素は隣から決める
        for ax, st in ((0, 1), (0, -1), (1, 1), (1, -1)):
            src = np.roll(which, st, ax)
            todo = (which < 0) & solid & (src >= 0)
            which[todo] = src[todo]
    if ((which < 0) & solid).any():
        raise ValueError(f"{name}: どのマスにも入らない画素がある")
    print(f"[draw] {name} 高さ {top:.2f}（{top * 7.84:.0f}px）・灯 { {q: int((m & solid).sum()) for q, m in lamps.items()} }", flush=True)
    res, pad = [], 64
    for i, (dy, dx) in enumerate(shift):
        def crop(im):
            big = np.pad(im, ((pad, pad), (pad, pad)) + ((0, 0),) * (im.ndim - 2))
            return big[pad + dy:pad + dy + CELL, pad + dx:pad + dx + CELL]
        mine = solid & (which == i)
        part = crop(mine)
        if part.sum() != mine.sum():
            raise ValueError(f"{name}: マス {i} の絵がセルに収まらない")
        res.append((np.dstack([crop(rgb), np.where(part, 255, 0).astype(np.uint8)]), {q: crop(m & mine) for q, m in lamps.items()}))
    return res


def sheet(name):
    """シート name を描く。列 = 向き × マス、行 = 夏・夏の外・雪"""
    C.set_anchor(CY)
    sand = R.load_rgba8(B.SAND)[..., :3].copy()
    n = SIZE[0] * SIZE[1]
    def cell_of(row):
        return sand[row * CELL:(row + 1) * CELL, B.SAND_COL * CELL:(B.SAND_COL + 1) * CELL]
    full = np.zeros((CELL, CELL), bool)
    full[64:] = (cell_of(B.SAND_ROWS[0])[:CELL - 64] != R.TRANSPARENT).any(-1)
    out = np.zeros((3 * CELL, 4 * n * CELL, 4), np.uint8)
    lit = {}
    keep = {key: getattr(F, key) for key in SNOW}
    B._drop_snow_materials()
    for key, value in SNOW.items():
        setattr(F, key, value)
    try:
        for season, row in enumerate(B.SAND_ROWS):
            for layout in range(4):
                for i, (pic, lamps) in enumerate(draw(f"{name}_{layout}_{season}", layout, season, cell_of(row), full)):
                    at = slice(season * CELL, (season + 1) * CELL), slice((layout * n + i) * CELL, (layout * n + i + 1) * CELL)
                    out[at] = pic
                    for q, m in lamps.items():
                        lit.setdefault(q, np.zeros(out.shape[:2], bool))[at] = m
    finally:
        for key, value in keep.items():
            setattr(F, key, value)
        B._drop_snow_materials()
        B.SNOWING = False
    rgb, _ = R.finalize(out)
    for q, m in lit.items():                                # finalize は特殊色をずらすので、その後に塗る
        rgb[m] = C.SPECIAL[q][0]
    R.save_rgb(R.sheet_path(name + ".png"), rgb)
