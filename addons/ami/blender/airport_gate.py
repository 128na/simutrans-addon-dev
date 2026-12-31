"""空港の門の標識（上がった遮断機。#2090）のシート。道の両側に、門柱・黄色い箱・立った赤白の腕を置く。

- シートは 8 列 × 1 行。列 0 がアイコン、列 1 がカーソル（icons.py が書く）、列 2〜7 が門（並びは torii.sign_sheet と同じ）。
  本体の標識に雪と坂の絵は無い
- 門の線は道と直角で升の中央を通り、外周の柵（airport_fence）の線と同じ行に載る。隣の升の柵の端の支柱（END_U）と門柱の間は、
  柵と同じ部品の短い柵でふさぐ
- 座標は、u = 門の線に沿う列（道の中心が 0。side = 1 が画面の右）、v = 道の奥の向きの列、z = 高さ（画素）。
  立っている物は、足元の u をどれも ROAD_U より外に置く（車両と重ねない）
- 箱は、手前の側では門の線の手前、奥の側では門の線の奥に置く。奥の側で手前に置くと、箱が柵の端の支柱の足元を隠す
"""
import airport_fence as F
import numpy as np
from sheetlib import core
from sheetlib.cells import GROUND_CY, save_rgba

N, C = F.N, F.C
FIRST_COLUMN = 2             # 門の絵の始まりの列
SS = 8                       # 箱を描く細かさ（1 画素の分割）
ROAD_U = 25                  # 車道の端
POST_U, POST_H = 30, 28      # 門柱（5 列）の中心と高さ
END_U = 2 * F.HALF - F.REACH  # 隣の升の柵の端の支柱
BOX_U = 30.4                 # 箱の中心
BOX_NEAR, BOX_FAR = -7, 9    # 箱の中心の v。奥の側は、門柱が腕の根元を隠さないように離す
BOX_W, SLAB_W = 2.6, 3.4     # 箱と、コンクリートの台の半分の幅
BOX_TOP = 14                 # 箱の上の面の高さ
ARM_U, ARM_OUT = 30, 3       # 腕（3 列）の軸と、箱の中心から手前への出
PIVOT, ARM_LEN, LEAN = 10, 36, 3   # 腕の軸の高さ・長さ・先が道の側へ傾く列の数
STRIPE = 6                   # 赤白の 1 段の長さ

# 道の向き → (門の線の傾き, u が 1 列進むときの (x, y), v が 1 列進むときの (x, y), 奥の側の side)
ROADS = {"ns": ("we", (1, .5), (1, -.5), -1), "ew": ("ns", (1, -.5), (-1, -.5), 1)}

YELLOW, YELLOW_DARK, YELLOW_TOP = (238, 188, 46), (184, 134, 28), (252, 222, 116)
SEAM, SEAM_DARK = (190, 142, 30), (134, 94, 22)      # 扉の合わせ目と通気口
SKIRT, SKIRT_DARK = (74, 76, 78), (50, 52, 56)
RED = ((228, 74, 56), (200, 44, 36), (142, 28, 28))   # 腕の 3 列（左が明るい）
WHITE = ((252, 252, 248), (230, 231, 228), (168, 172, 178))
METAL = ((96, 102, 106), (70, 76, 80), (46, 50, 55))
LAMP, LAMP_LIT = (228, 116, 24), (255, 184, 76)


def _mix(a, b, t=0.5):
    return tuple(int(round(p + (q - p) * t)) for p, q in zip(a, b))


def _stub(cell, slope, side):
    """門柱と、隣の升の柵の端の支柱の間の短い柵"""
    lo, hi = POST_U + 2, END_U - 1
    x0, x1 = (C + lo, C + hi) if side > 0 else (C - hi + 1, C - lo + 1)
    F._panel(cell, slope, x0, x1, False, [(0, 0)] * 3, 0)


def _gate_post(cell, slope, side):
    """門柱: 柵の端の支柱より太く高い 5 列の柱。反射材の帯と笠"""
    x = C + side * POST_U
    y = int(F._line(slope, x))
    span = lambda half: np.arange(x - half, x + half + 1)
    F._put(cell, span(2), y + 3, F.CONTACT)
    for dy, half, color in ((-1, 2, F.BASE_TOP), (0, 3, F.BASE_TOP), (1, 3, F.BASE_TOP), (2, 2, F.BASE_SIDE)):
        F._put(cell, span(half), y + dy, color)
    rows = np.arange(y - POST_H, y + 1)
    shades = (F.POST_LIT[0], F.RAIL_LIT[0], _mix(F.POST_LIT[0], F.POST_MID[0]), _mix(F.POST_MID[0], F.POST_DARK[0], .4), F.POST_DARK[0])
    for dx, color in zip(range(-2, 3), shades):
        F._put(cell, x + dx, rows, color)
    for z, colors in ((22, (YELLOW_TOP, YELLOW)), (21, (YELLOW, YELLOW_DARK)), (20, (YELLOW, YELLOW_DARK)), (19, (SEAM, SEAM_DARK))):
        F._put(cell, np.arange(x - 2, x + 1), y - z, colors[0])
        F._put(cell, [x + 1, x + 2], y - z, colors[1])
    F._put(cell, span(2), y - POST_H + 1, F.POST_DARK[0])                # 笠の陰
    F._put(cell, span(3), y - POST_H, F.POST_MID[0])
    F._put(cell, span(3), y - POST_H - 1, F.RAIL_LIT[0])
    F._put(cell, span(1), y - POST_H - 2, F.RAIL_LIT[0])


class _Iso:
    """u・v・z の多角形を SS 倍で塗って縮める"""

    def __init__(self, road):
        _slope, self.g, self.r, _far = ROADS[road]
        self.near = 1 if self.g[1] > 0 else -1                        # u の面のうち、画面で手前に見える側
        self.im = np.zeros((N * SS, N * SS, 4), np.uint8)

    def poly(self, points, color):
        """凸の多角形。Blender の Python に PIL は無いので、辺の内側かどうかで塗る"""
        p = [((C + .5 + u * self.g[0] + v * self.r[0]) * SS, (C + .5 + u * self.g[1] + v * self.r[1] - z) * SS) for u, v, z in points]
        (x0, y0), (x1, y1) = (np.clip([int(f(a)) + e for a in zip(*p)], 0, N * SS) for f, e in ((min, 0), (max, 1)))
        gx, gy = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        cross = [(bx - ax) * (gy - ay) - (by - ay) * (gx - ax) for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1])]
        inside = np.all([c >= 0 for c in cross], 0) | np.all([c <= 0 for c in cross], 0)
        self.im[y0:y1, x0:x1][inside] = (*color, 255)

    def top(self, u, v, w, z, color):
        self.poly([(u - w, v - w, z), (u + w, v - w, z), (u + w, v + w, z), (u - w, v + w, z)], color)

    def front(self, u, v, w, z0, z1, color, a=0.0, b=1.0):
        """道の手前を向く面。a〜b は面の幅のうちの範囲（道の奥の側の面 side と同じく、2 つの面の合わさる角が 1）"""
        p, q = (u + self.near * w * (2 * t - 1) for t in (a, b))
        self.poly([(p, v - w, z0), (q, v - w, z0), (q, v - w, z1), (p, v - w, z1)], color)

    def side(self, u, v, w, z0, z1, color, a=0.0, b=1.0):
        """門の線に沿って手前を向く面"""
        p, q = (v - w * (2 * t - 1) for t in (a, b))
        e = u + self.near * w
        self.poly([(e, p, z0), (e, q, z0), (e, q, z1), (e, p, z1)], color)

    def cell(self):
        px = self.im.astype(np.float32).reshape(N, SS, N, SS, 4).transpose(0, 2, 1, 3, 4).reshape(N, N, SS * SS, 4)
        on = px[..., 3] > 0
        count = on.sum(2)
        out = np.zeros((N, N, 4), np.uint8)
        keep = count * 2 >= SS * SS
        out[keep, :3] = np.round(((px[..., :3] * on[..., None]).sum(2) / np.maximum(count, 1)[..., None])[keep])
        out[keep, 3] = 255
        return out


def _box_v(road, side):
    return BOX_FAR if side == ROADS[road][3] else BOX_NEAR


def _cabinet(cell, road, side):
    """遮断機の黄色い箱とコンクリートの台"""
    iso = _Iso(road)
    u, v, w = side * BOX_U, _box_v(road, side), BOX_W
    left = iso.r[0] > 0                                                # 道の手前を向く面が、画面で左（明るい側）か
    tone = lambda light, dark: (light, dark) if left else (dark, light)
    walls = lambda half, z0, z1, colors, a=0.0, b=1.0: (iso.front(u, v, half, z0, z1, colors[0], a, b), iso.side(u, v, half, z0, z1, colors[1], a, b))
    walls(SLAB_W, -1, 1, tone(_mix(F.BASE_TOP, F.BASE_SIDE), F.BASE_SIDE))
    iso.top(u, v, SLAB_W, 1, F.BASE_TOP)
    walls(w, 1, 3, tone(SKIRT, SKIRT_DARK))
    walls(w, 3, BOX_TOP, tone(YELLOW, YELLOW_DARK))
    seam = tone(SEAM, SEAM_DARK)[1]
    for z in (6, 8):                                                   # 通気口（腕の無い面）
        iso.side(u, v, w, z, z + 1, seam, .2, .8)
    walls(w, BOX_TOP - 3, BOX_TOP - 2, tone(SEAM, SEAM_DARK))         # ふたの合わせ目
    walls(w, 3, BOX_TOP - 1, tone(YELLOW_TOP, YELLOW), .9, 1)         # 手前の角の照り
    iso.top(u, v, w, BOX_TOP, YELLOW_TOP)
    art = iso.cell()
    solid = art[..., 3] > 0
    below = np.zeros_like(solid)
    below[1:] = solid[:-1]
    cell[below & ~solid & (cell[..., 3] == 0)] = F.CONTACT
    cell[solid] = art[solid]
    x = C + int(round(u * iso.g[0] + v * iso.r[0])) + (1 if left else -1)   # 上の面の灯。腕と反対の側へ寄せる
    y = C + int(round(u * iso.g[1] + v * iso.r[1])) - BOX_TOP - 1
    F._put(cell, [x, x + 1], y, LAMP)
    F._put(cell, [x, x + 1], y - 1, LAMP_LIT)


def _arm(cell, road, side):
    """箱の手前の面に付いた軸と、立った赤白の腕"""
    _slope, g, r, _far = ROADS[road]
    v = _box_v(road, side) - ARM_OUT
    x, y = (int(C + side * ARM_U * g[i] + v * r[i]) for i in (0, 1))
    for z in range(PIVOT - 4, PIVOT + ARM_LEN + 1):
        up = z - PIVOT
        dx = -side * int(round(LEAN * max(0, up) / ARM_LEN))
        colors = METAL if up < 3 else (RED, WHITE)[(up - 3) // STRIPE % 2]
        for i, color in enumerate(colors):
            F._put(cell, x - 1 + i + dx, y - z, color)
    F._put(cell, np.arange(x - 1, x + 2) - side * LEAN, y - PIVOT - ARM_LEN, RED[0])   # 先の面
    F._put(cell, x, y - PIVOT, F.RAIL_LIT[0])                            # 軸のボルト


def draw(road, side):
    """道の片側（side = -1 が画面の左、1 が右）の門のセル (RGBA)"""
    cell = np.zeros((N, N, 4), np.uint8)
    slope, _g, _r, far = ROADS[road]
    box = (lambda: _cabinet(cell, road, side), lambda: _arm(cell, road, side))
    line = (lambda: _stub(cell, slope, side), lambda: _gate_post(cell, slope, side))
    for part in (*box, *line) if side == far else (*line, *box):     # 奥の物から
        part()
    return cell


def sheet(path):
    """門のシート。列 2〜5 が image[0]〜[3]（北 = 南北の道の手前、南 = 南北の道の奥、西 = 東西の道の奥、東 = 東西の道の手前）、
    列 6・7 が分けない全体の絵（南北・東西の道。行き止まりの北と東の frontimage が使う）"""
    core.set_anchor(GROUND_CY)
    out = np.zeros((N, (FIRST_COLUMN + 6) * N, 4), np.uint8)
    out[...] = (*core.TRANSPARENT, 255)
    for k, road in enumerate(ROADS):
        far_side = ROADS[road][3]
        far, near = draw(road, far_side), draw(road, -far_side)
        for cell, columns in ((far, ((1, 2)[k], 4 + k)), (near, ((0, 3)[k], 4 + k))):
            for c in columns:
                x = (FIRST_COLUMN + c) * N
                mask = cell[..., 3] > 0
                out[:, x:x + N][mask] = cell[mask]
    save_rgba(path, out)
