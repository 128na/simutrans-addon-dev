"""ホームの上屋の試し（#1320）の絵。今の低いホーム（sheetlib の rail_platform.py）の上に、案ごとの上屋と小物を建てて描く。本番の描画には使わない。

使い方（python で流す。描画の枠が空くのを待ってから Blender を 1 本起こす）:
    python -X utf8 addons/ami/blender/study/uwaya.py [A B C]     # 省くと全案
案 A（2 回目で選んだ案）は、ゲームで建てる並びのシートも work/1320/game/uwaya.png に書く（列 = layout 0〜15、行 0 = 夏、行 1 = 雪）。
出力: addons/ami/work/1320/uwaya/uwaya_<案>.png（4 列 × 4 行、256px セル。dat のオフセットは -64,-96 で、ami_rail_platform と同じ位置）
    列 0 = 単独、1 = 西の端（南北では南の端）、2 = 中、3 = 東の端（北の端）
    行 0 = 東西・奥（backimage）、1 = 東西・手前（frontimage）、2 = 南北・奥（西の側）、3 = 南北・手前（東の側）
絵には床（低いホーム）も入る。上屋の影が床に落ちるので、床と上屋は 1 枚で描く。

座標: x = 線路に沿う向き（東が正）、u = 線路の中心からホームの側への距離、z = 上。奥は y = u、手前は y = -u。南北は東西の形を 90 度回す。
続く端は屋根をタイルの辺から SEAM_EXT だけ外へ延ばし、隣のマスの物はカメラに映さずに置いて影だけを落とす（影がマスの境で切れないように）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AMI = os.path.normpath(os.path.join(HERE, "..", ".."))
TOOLS = os.path.normpath(os.path.join(AMI, "..", "..", "tools", "blender"))
OUT = os.path.join(AMI, "work", "1320", "uwaya")
GAME = os.path.join(AMI, "work", "1320", "game")
KINDS = ("single", "west", "mid", "east")
ROWS = (("ew", 1), ("ew", -1), ("ns", 1), ("ns", -1))


def launch(plans):
    """描画の枠を 1 つ取って Blender を起こす"""
    import subprocess
    sys.path.insert(0, TOOLS)
    import render_slots
    import sheet_settings
    render_slots.kill_children_with_parent()
    slot = render_slots.acquire_wait(render_slots.SlotPool(sheet_settings.SLOT_DIR, sheet_settings.SLOTS), timeout=1500)
    if slot is None:
        raise SystemExit("描画の枠が空かない")
    os.makedirs(OUT, exist_ok=True)
    log = os.path.join(OUT, "blender.log")
    with open(log, "w", encoding="utf-8") as f:
        code = subprocess.run([sheet_settings.BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python", os.path.abspath(__file__), "--", *plans],
                              cwd=AMI, stdout=f, stderr=subprocess.STDOUT, timeout=900).returncode
    slot.release()
    print("終了コード", code, "ログ", log)
    raise SystemExit(code)


try:
    import bpy  # noqa: F401
except ImportError:
    launch(sys.argv[1:])

import math  # noqa: E402

sys.path[:0] = [TOOLS, HERE]
import station_parts as P  # noqa: E402
from sheetlib import cells as C  # noqa: E402
from sheetlib.core import clear_models, merge, mesh_object, set_anchor, setup_scene  # noqa: E402
from sheetlib.depot import BUILDING_DROP, _depot_render_layer  # noqa: E402
from sheetlib.depot_model import GLASS, IRON, RED, SKY, STEEL, WHITE, YELLOW, _make, box, company, ex_x, ex_y, flat, mottled  # noqa: E402
from sheetlib.rail_platform import OUTER_EXT, PLAT_Z, SEAM_EXT, _fill_platform_edge, build_platform, platform_orbits  # noqa: E402

Z = PLAT_Z               # 床の上面
POST = 2.5               # 柱は x = ±2.5（5 おき = タイルを 2 つに割る）。AMI の架線柱（x = 0）・pak128 の架線柱（x = ±5）と重ならない
END = 3.0                # 切れた端で屋根を止める位置（スロープは 3.15 から）

# ---- 材質
WOOD, WOOD_LT, WOOD_DK, TIN, TIN_RIB, MINT, LAMP = P.WOOD, P.WOOD_LT, P.WOOD_DK, P.TIN, P.TIN_RIB, P.MINT, P.LAMP
GUTTER = flat("uw_gutter", (0.075, 0.06, 0.055), 0.8)
FOOT = flat("uw_foot", (0.40, 0.40, 0.38), 0.9)
FOLD = mottled("uw_fold", (0.50, 0.54, 0.57), 0.04, 1.6, 0.10)          # 折板
FOLD_RIB = flat("uw_fold_rib", (0.34, 0.38, 0.42), 0.6)
PANEL = flat("uw_skylight", (0.56, 0.72, 0.76), 0.3)
PILLAR = flat("uw_pillar", (0.10, 0.145, 0.20), 0.6)                   # 紺の鉄骨（床の灰と日陰に沈まない濃さ）
KAWARA = mottled("uw_kawara", (0.150, 0.170, 0.200), 0.06, 1.8, 0.10)
KAWARA_RIB = flat("uw_kawara_rib", (0.085, 0.098, 0.120), 0.6)
KAWARA_TOP = flat("uw_kawara_top", (0.27, 0.29, 0.32), 0.6)
INSIDE = flat("uw_inside", (0.14, 0.095, 0.06), 0.9)
SEAT_BLUE = flat("uw_seat_blue", (0.05, 0.17, 0.46), 0.6)
SEAT_HI = flat("uw_seat_hi", (0.13, 0.33, 0.66), 0.6)
POLE = flat("uw_pole", (0.30, 0.215, 0.15), 0.8)
BOARD = flat("uw_board", (0.86, 0.87, 0.84), 0.6)
LEAF = mottled("uw_leaf", (0.085, 0.20, 0.045), 0.16, 2.0, 0.0)
SOIL = flat("uw_planter", (0.42, 0.22, 0.13), 0.9)
PINK = flat("uw_pink", (0.80, 0.22, 0.34), 0.8)
VEND_BLUE = flat("uw_vend_blue", (0.05, 0.16, 0.50), 0.5)
SCREEN = flat("uw_screen", (0.03, 0.035, 0.05), 0.4)
AMBER = flat("uw_amber", (0.90, 0.42, 0.04), 0.5)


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

    def across(self, mat, pts, u0, u1):
        """(x, z) の多角形を線路を横切る向きに押し出す"""
        self.add(mat, ex_y([(x + self.dx, z) for x, z in pts], *sorted((self.side * u0, self.side * u1))))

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

    def planter(self, x, u, w=1.8):
        self.box(SOIL, x - w / 2, x + w / 2, u - 0.36, u + 0.36, Z, Z + 0.30)
        self.box(LEAF, x - w / 2 + 0.1, x + w / 2 - 0.1, u - 0.27, u + 0.27, Z + 0.30, Z + 0.50)
        n = 3
        for k in range(n):
            cx = x - w / 2 + w * (k + 0.5) / n
            cu = u + (0.12 if k % 2 else -0.12)
            self.box((PINK, YELLOW, PINK)[k], cx - 0.17, cx + 0.17, cu - 0.17, cu + 0.17, Z + 0.45, Z + 0.62)


def span(kind, ext, stop):
    """屋根の x の範囲。続く端はタイルの辺 + ext、切れた端は stop（端のマス）で止める"""
    return (-stop if kind in ("single", "west") else -5 - ext), (stop if kind in ("single", "east") else 5 + ext)


def ticks(x0, x1, step, phase=0.0):
    """タイルを割り切る間隔の位置（範囲の中だけ）"""
    n = round(10 / step)
    return [x for x in (-5 + step * (k + phase) for k in range(-1, n + 2)) if x0 <= x <= x1]


# ---------------------------------------------------------------- 案 A: Y 形の柱（地方の幹線の駅）
# 断面は奥と手前で同じ（線路を挟んで鏡写し）。手前の屋根が車両の窓を隠さないよう、線路の側の軒を u = 3.10 まで引き、低くする。
# 画面では高さ 1 が線路から離れる向きの 1.22 に当たり、屋根は床の上で 2.2 ほど線路の側に見える。低くすると、そのずれも縮む
A_UN, A_UF = 3.10, 4.90      # 線路の側の軒・外の軒
A_ZC, A_ZE, A_T = 2.10, 2.38, 0.12   # 谷・軒の高さ、屋根の厚み


def plan_a(k, kind, ext):
    """1 列の柱と、谷のある V 字の屋根（赤さび色のトタン）。端のマスは最初の柱で屋根が終わり、その先は空の下に灯り・駅名の板・ベンチか自動販売機"""
    un, uf, zc, ze, t = A_UN, A_UF, A_ZC, A_ZE, A_T
    uc = (un + uf) / 2                                       # 谷と柱
    near = un if k.side > 0 else uf                          # カメラに近い軒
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
        if u == near:
            k.cap(x0, x1, u, u + d, ze + t + 0.10, 0.06)
        else:                                             # 向こうの軒は、板の内側の面まで雪で覆う（板が 1px の点線で見えるため）
            k.cap(x0, x1, u - 0.14, u + 0.14, ze + t - 0.04, 0.24)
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


# ---------------------------------------------------------------- 案 B: 折板の上屋（都市の駅）
def plan_b(k, kind, ext):
    """2 列の鉄骨に平たい折板の屋根。会社の色の軒の帯、明かり取り。手前のホームは、車両を隠す量を減らすため、線路の側を引いて柱を 1 列（T 形）にする"""
    un, uf = (1.95, 4.80) if k.side > 0 else (3.00, 4.65)
    z0 = 2.60 if k.side > 0 else 2.30
    x0, x1 = span(kind, ext, END)
    k.box(FOLD, x0, x1, un, uf, z0 + 0.10, z0 + 0.34)
    for x in ticks(x0 + 0.1, x1 - 0.1, 1.25, 0.0):       # 折板の山
        k.box(FOLD_RIB, x - 0.17, x + 0.17, un, uf, z0 + 0.34, z0 + 0.42)
    for x in (-3.125, -1.875, 1.875, 3.125):              # 明かり取り（山と山の間。2 枚ずつ）
        if x0 + 0.6 <= x <= x1 - 0.6:
            k.box(PANEL, x - 0.455, x + 0.455, un + 0.6, uf - 0.6, z0 + 0.34, z0 + 0.38)
    band = company("uw_band", 0.36)
    ends = [(x, d) for x, d, on in ((x0, -0.12, kind in ("single", "west")), (x1, 0.12, kind in ("single", "east"))) if on]
    a = x0 - (0.12 if x0 == -END else 0)
    b = x1 + (0.12 if x1 == END else 0)
    for u, d in ((un, -0.12), (uf, 0.12)):
        k.box(band, a, b, u, u + d, z0, z0 + 0.28)
        k.box(WHITE, a, b, u, u + d, z0 + 0.28, z0 + 0.52)
    for x, d in ends:
        k.box(band, x, x + d, un, uf, z0, z0 + 0.28)
        k.box(WHITE, x, x + d, un, uf, z0 + 0.28, z0 + 0.52)
    um = (un + uf) / 2
    ua, ub = (un + 0.45, uf - 0.60) if k.side > 0 else (um, um)
    for x in ticks(x0, x1, 5, 0.5):
        for u in {ua, ub}:
            k.box(PILLAR, x - 0.16, x + 0.16, u - 0.16, u + 0.16, Z, z0 + 0.05)
        k.box(PILLAR, x - 0.15, x + 0.15, un, uf, z0 - 0.20, z0 + 0.10)
    if kind == "mid":
        k.bench(0, um, SEAT_BLUE, SEAT_HI, 2.2, 0)
    else:
        if kind in ("single", "west"):
            k.vending(-0.6, um, RED)
            k.vending(0.55, um, VEND_BLUE)
        if kind in ("single", "east"):
            # 発車案内（黒い板に橙の表示）を軒の下に、時計を東の妻に
            for u in (un + 0.12, uf - 0.12):
                k.box(SCREEN, -1.15, 1.15, u - 0.12, u + 0.12, z0 - 0.52, z0 - 0.02)
                for x in (-0.65, 0.45):
                    k.box(AMBER, x - 0.3, x + 0.3, u - 0.14, u + 0.14, z0 - 0.40, z0 - 0.14)
            k.clock(x1 + 0.13, um, 1.92)
        if kind == "east":
            k.bench(0, um, SEAT_BLUE, SEAT_HI, 2.2, 0)
        if kind == "west":
            k.bench(3.75, um, SEAT_BLUE, SEAT_HI, 1.5, 0)


# ---------------------------------------------------------------- 案 C: 待合所だけ（田舎の駅）
def plan_c(k, kind, ext):
    """上屋を続けず、西の端のマスにだけ瓦屋根の木造の待合所を置く。ほかは灯り・花壇・ベンチ・駅名の板"""
    if kind in ("single", "west"):
        x0, x1, ua, ub = *((-2.7, 0.7) if kind == "single" else (-2.3, 1.7)), 2.55, 4.60
        ur, zr, ze, over = (ua + ub) / 2, 3.26, 2.30, 0.38
        slope = (zr - ze) / (ub + over - 0.18 - ur)
        eu = ub + 0.20 - ur                                 # 棟から軒までの水平の長さ
        zl = zr - slope * eu
        roof = [(ur - eu - 0.18, zl - slope * 0.18), (ur, zr), (ur + eu, zl), (ur + eu, zl + 0.13), (ur, zr + 0.13), (ur - eu - 0.18, zl - slope * 0.18 + 0.13)]
        k.along(KAWARA, roof, x0 - over, x1 + over)
        n = 8
        for i in range(n + 1):                              # 丸瓦の筋
            x = x0 - over + (x1 - x0 + 2 * over - 0.28) * i / n
            near = (2, 1, 4, 3) if k.side < 0 else (0, 1, 4, 5)  # カメラの側の流れだけ（向こうの流れに付けると、棟の先に点が出る）
            k.along(KAWARA_RIB, [(roof[j][0], roof[j][1] + (0.0 if j < 3 else 0.09)) for j in near], x, x + 0.28)
        k.box(KAWARA_TOP, x0 - over, x1 + over, ur - 0.17, ur + 0.17, zr + 0.10, zr + 0.34)
        wall_z = ze - 0.02
        k.box(FOOT, x0 - 0.1, x1 + 0.1, ua - 0.1, ub + 0.1, Z, Z + 0.10)
        k.box(WOOD, x0, x1, ub - 0.14, ub, Z + 0.1, wall_z)   # 外の壁
        k.box(INSIDE, x0 + 0.1, x1 - 0.1, ub - 0.18, ub - 0.13, Z + 0.1, wall_z)
        for x, d in ((x0, 0.14), (x1, -0.14)):                # 妻の壁
            k.along(WOOD, [(ua, Z + 0.1), (ub, Z + 0.1), (ub, wall_z), (ur, zr - 0.02), (ua, wall_z)], min(x, x + d), max(x, x + d))
        for x in (x0 + 0.16, (x0 + x1) / 2, x1 - 0.16):       # 開いた面の柱と、上のけた
            k.box(WOOD_LT, x - 0.16, x + 0.16, ua - 0.04, ua + 0.26, Z + 0.1, wall_z)
        k.box(WOOD_LT, x0, x1, ua - 0.04, ua + 0.2, wall_z - 0.24, wall_z)
        k.box(WOOD_LT, x0 + 0.35, x1 - 0.35, ub - 0.8, ub - 0.2, Z + 0.34, Z + 0.50)       # 中の長いす
        for x in (x0 + 0.95, x1 - 0.95):                             # 外の壁の窓
            k.box(BOARD, x - 0.62, x + 0.62, ub, ub + 0.04, Z + 0.66, Z + 1.44)
            k.box(GLASS, x - 0.42, x + 0.42, ub, ub + 0.07, Z + 0.84, Z + 1.28)
            k.box(SKY, x - 0.42, x + 0.42, ub, ub + 0.08, Z + 1.06, Z + 1.28)
        k.box(BOARD, x1, x1 + 0.05, ur - 0.55, ur + 0.55, Z + 0.62, Z + 1.32)                # 東の妻の時刻表の板
        k.box(company("uw_sign", 0.36), x1, x1 + 0.07, ur - 0.55, ur + 0.55, Z + 1.10, Z + 1.36)
        if kind == "west":
            k.vending(2.65, ub - 0.40, RED)
            k.lamp(4.3, 3.6, POLE)
    if kind == "single":
        k.name_board(2.25, 3.7, WOOD_DK, 1.7)
    if kind == "mid":
        k.lamp(0, 3.6, POLE)
        k.planter(-5 + 2.5, 3.9)
    if kind == "east":
        k.bench(-3.2, 3.6, WOOD_LT, WOOD, 1.9, 1)
        k.name_board(-0.3, 3.7, WOOD_DK, 2.2)
        k.lamp(2.3, 3.6, POLE)


PLANS = {"A": plan_a, "B": plan_b, "C": plan_c}


def canopy(plan, kind, side, turn, snow=False):
    """そのマスの上屋の物と、続く側の隣のマスの物（影だけ）"""
    out = []
    todo = [(kind, 0.0, SEAM_EXT, True)]
    if kind in ("mid", "east"):
        todo.append(("mid", -10.0, -SEAM_EXT - 0.02, False))
    if kind in ("mid", "west"):
        todo.append(("mid", 10.0, -SEAM_EXT - 0.02, False))
    for knd, dx, ext, seen in todo:
        k = Kit(side, dx, snow, -1 if turn else 1)
        PLANS[plan](k, knd, ext)
        for i, (spec, geos) in enumerate(k.parts.items()):
            ob = mesh_object(f"uw_{knd}_{dx:.0f}_{i}", *merge(geos), _make(spec))
            ob.rotation_euler.z = math.radians(turn)
            out.append((ob, seen))
    return out


def layout_of(axis, side, kind):
    """rail_platform.py の先頭の番号（ビット 1 = 南・東の端、ビット 2 = 北・西の端が切れる、ビット 3 = 手前）"""
    west, east = kind in ("single", "west"), kind in ("single", "east")
    if axis == "ns":                    # 90 度回すと西の端が南、東の端が北になる
        west, east = east, west
    return (axis == "ew") + 2 * east + 4 * west + (8 if side < 0 else 0)


def sheet(plan):
    set_anchor(C.GROUND_CY + BUILDING_DROP)
    orbits = platform_orbits()
    cells, game = {}, {}
    for snow in (False, True) if plan == "A" else (False,):
        for r, (axis, side) in enumerate(ROWS):
            for c, kind in enumerate(KINDS):
                clear_models()
                layout = layout_of(axis, side, kind)
                base, turn = orbits[layout]
                floor = build_platform(base, snow, OUTER_EXT if side > 0 else 0.0, turn)
                for ob in floor:
                    ob.rotation_euler.z = math.radians(-90 * turn)
                objs = canopy(plan, kind, side, 90 if axis == "ns" else 0, snow)
                path = _depot_render_layer(f"uwaya_{plan}_{axis}_{'b' if side > 0 else 'f'}_{kind}{'_snow' if snow else ''}",
                                           floor + [o for o, _ in objs], floor + [o for o, seen in objs if seen])
                if side < 0:
                    _fill_platform_edge(path, base, turn)
                game[(int(snow), layout)] = path
                if not snow:
                    cells[(r, c)] = path
    C.make_sheet(cells, len(ROWS), len(KINDS), os.path.join(OUT, f"uwaya_{plan}.png"))
    if plan == "A":
        assert len(game) == 32
        os.makedirs(GAME, exist_ok=True)
        C.make_sheet(game, 2, 16, os.path.join(GAME, "uwaya.png"))


C.WORK = os.path.join(OUT, "cells")
os.makedirs(C.WORK, exist_ok=True)
setup_scene()
for p in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) or PLANS:
    sheet(p)
    print("[uwaya]", p, "done")
