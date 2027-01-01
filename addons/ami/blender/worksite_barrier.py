"""工事の通行止めの柵（道路の標識。#2155）のシート。黄と黒の縞の A 型の柵・三角コーン・赤い灯。

- シートの並び（8 列 × 1 行）と座標（u = 道を横切る列、v = 道の奥の向きの列、z = 高さの画素）、奥の半分と手前の半分の分け方は airport_gate と同じ
- 道の幅いっぱいに柵を 3 台並べて閉め切り、手前にコーンを 3 本置く。中央の 1 台は左右の半分にまたがる
- 脚は板より目立たないように、柵の端ごとでなく、柵の継ぎ目と両端の 4 か所だけに置く（隣り合う柵で 1 組を共用）
- 板の黒い縞は、舗装の黒に溶けて板が切れて見えるので、上の縁を黄で通し、黒も舗装より明るくする
- 1px の線と縞が欠けないように、Blender で描かずに画素を直に置く（airport_fence と同じ）
- 本体の道路の標識は雪の絵を持てないので、足元には土も草も描かず、薄い接地の影だけを置く
- 灯は夜に暗くならない赤（light_red）。この色は昼も夜も同じ（docs/reference/pak-image-color.md の 3 章）
"""
import airport_fence as F
import numpy as np
from airport_gate import FIRST_COLUMN, ROADS
from sheetlib import core
from sheetlib.cells import GROUND_CY, save_rgba

N, C = F.N, F.C
TOP = 14                     # 柵の上の板の上端の高さ
BOARDS = ((8, TOP), (2, 5))  # 横板の (下端, 上端) の高さ
SPREAD = 4                   # A 型の脚の、前後それぞれの開き（v）
STRIPE = 5                   # 縞の 1 本の幅（列）。黄と黒で同じ
CONE_H = 11                  # コーンの高さ

YELLOW, BLACK = (250, 200, 32), (74, 74, 76)
EDGE, EDGE_LOW = (255, 230, 122), (196, 142, 20)                 # 板の上の縁と下の縁
LEG_LIT, LEG_BACK = (206, 210, 212), (92, 98, 104)               # 手前の脚と奥の脚
CONE = ((255, 128, 72), (238, 82, 34), (176, 50, 24))            # 左から 照り・地・陰
BAND = ((255, 255, 250), (232, 234, 234), (172, 178, 186))       # 反射材
CONE_BASE, CONE_BASE_SIDE = (206, 68, 30), (122, 36, 22)
LAMP, LAMP_CASE, LAMP_CAP = core.SPECIAL["light_red"][0], (58, 58, 62), (255, 164, 140)
CONTACT = (0, 0, 0, 71)

# 道の片側の配置。u は道の中心から外向きの列（0 が中心のすぐ隣）
PANELS = ((0, 7), (9, 23))           # 横板の (始まり, 終わり)。中央の柵は半分の 8 列、外の柵は 15 列
LEGS = (8, 22)                       # 脚。8 は柵の継ぎ目
LAMPS = (9, 21)
CONE_V = -12
CONES = {"far": (18,), "near": (0, 18)}


def _shade(color, k):
    return tuple(int(round(c * k)) for c in color)


class _Half:
    """道の片側（side = -1 が画面の左、1 が右）の絵"""

    def __init__(self, road, side):
        self.cell = np.zeros((N, N, 4), np.uint8)
        self.slope, _g, self.r, _far = ROADS[road]
        self.side = side
        self.light = 1.0 if self.r[0] > 0 else 0.92               # 道の手前を向く面が画面の左なら明るい

    def at(self, u, v):
        """地面の点の (列, 行)。u は外向きの列"""
        x = C + u if self.side > 0 else C - 1 - u
        return x + v * self.r[0], int(F._line(self.slope, x)) + int(np.floor(v * self.r[1]))

    def put(self, x, y, color):
        F._put(self.cell, x, y, color)

    def leg(self, u, v, out, color):
        """柵の頂から、前後（out の向き）へ開く脚"""
        x, y = self.at(u, v)
        dx, dy = out * self.r[0], int(out * self.r[1])
        for z in range(TOP):
            t = 1 - z / (TOP - 1)
            self.put(x + int(round(dx * t)), y + int(round(dy * t)) - z, color)
        foot = x + dx
        self.put(np.arange(foot - 1, foot + 2), y + dy + 1, CONTACT)

    def fence(self):
        """A 型の柵: 奥の脚 → 手前の脚 → 縞の横板 → 灯"""
        for u in LEGS:
            self.leg(u, 0, SPREAD, LEG_BACK)
        for u in LEGS:
            self.leg(u, 0, -SPREAD, _shade(LEG_LIT, self.light))
        for z0, z1 in BOARDS:
            back = int(round(SPREAD * (1 - (z0 + z1) / 2 / TOP)))  # 板は手前の脚に付くので、低い板ほど手前へ出る
            shift, drop = -back * self.r[0], int(round(back * -self.r[1]))
            for u in (u for lo, hi in PANELS for u in range(lo, hi + 1)):
                x, y = self.at(u, 0)
                for z in range(z0, z1 + 1):
                    across = x - C if self.r[0] > 0 else C - 1 - x               # 2 つの道の向きで左右対称にする
                    dark = (across - z - 1) % (2 * STRIPE) < STRIPE              # 板の傾きと逆へ倒す。-1 は端に 1 画素の縞を残さない位相
                    color = EDGE if z == z1 else BLACK if dark else EDGE_LOW if z == z0 else YELLOW
                    self.put(x + shift, y + drop - z, color if color == BLACK else _shade(color, self.light))
        for u in LAMPS:
            self.lamp(u, 0)

    def lamp(self, u, v):
        """板の上の赤い灯（2 列 × 3 行）と台"""
        x, y = self.at(u, v)
        xs = np.array([x, x + 1])
        self.put(xs, y - TOP - 1, LAMP_CASE)
        self.put(xs[:, None], y - TOP - np.array([2, 3]), LAMP)
        self.put(xs, y - TOP - 4, LAMP_CAP)

    def cone(self, u, v):
        x, y = self.at(u, v)
        self.put(np.arange(x - 3, x + 5), y + 2, CONTACT)
        for dy, half, color in ((-1, 2, CONE_BASE), (0, 4, CONE_BASE), (1, 3, CONE_BASE_SIDE)):
            self.put(np.arange(x - half, x + half + 1), y + dy, color)
        for z in range(1, CONE_H + 1):
            half = 3 if z < 3 else 2 if z < 7 else 1 if z < 11 else 0
            tones = BAND if z in (5, 6, 7) else CONE
            for dx in range(-half, half + 1):
                tone = 1 if half == 0 else 0 if dx == -half else 2 if dx > half / 2 else 1
                self.put(x + dx, y - z, tones[tone])


def draw(road, side, key):
    """道の片側のセル (RGBA)。key は far（奥の半分）か near（手前の半分）"""
    half = _Half(road, side)
    half.fence()
    for u in CONES[key]:
        half.cone(u, CONE_V)
    return half.cell


def sheet(path):
    """柵のシート。列 2〜7 の並びは airport_gate.sheet と同じ"""
    core.set_anchor(GROUND_CY)
    out = np.zeros((N, (FIRST_COLUMN + 6) * N, 4), np.uint8)
    out[...] = (*core.TRANSPARENT, 255)
    for k, road in enumerate(ROADS):
        far_side = ROADS[road][3]
        far, near = (draw(road, side, key) for side, key in ((far_side, "far"), (-far_side, "near")))
        for cell, columns in ((far, ((1, 2)[k], 4 + k)), (near, ((0, 3)[k], 4 + k))):
            for c in columns:
                x = (FIRST_COLUMN + c) * N
                mask = cell[..., 3] > 0
                out[:, x:x + N][mask] = cell[mask]
    save_rgba(path, out)
