"""空港の門の守衛所（#2090）のシート。1×1 の建物 ami_civic_airport_guardhouse。白い壁に青い帯の小さな詰所。

- シートは列 = 向き（ORDER。その列の「道がある辺」が 南・東・北・西 の順。本体の向きの欄の「南向き・東向き・北向き・西向き」と合う。本体は地図を回すと番号を 1 つ戻す）、行 = 夏・雪
- 受付の大窓は道の側の面にあり、建物はその辺へ寄せる（壁は辺から 3.5 列、基礎の台は 2 列、軒は 1.5 列内側。道の升へは出ない）。
  道が画面の奥（北・西）にある向きでは大窓が見えないので、裏の面にも 2 枚窓を付け、道の側の角の窓と合わせて四方を見張る詰所に見せる
- Blender で描かず、面を SS 倍の細かさで塗って縮める。縦の線は画面の列にちょうど乗る（壁の端の座標の和が整数）ので、にじまない
- 夜に灯る窓は GLASS の画素。make_sheet は偶然の特殊色を 1 ずらして消すので、窓の画素は半透明の影と一緒に後から置く。
  灯る色は 1 つだけで、別の特殊色とは接しない（docs/reference/pak-image-color.md の 3 章）
"""
import os

import numpy as np
from sheetlib import core
from sheetlib.cells import GROUND_CY, load_rgba8, make_sheet, save_rgba

N, C = core.CELL, core.CELL // 2
SS = 8                       # 1 画素を縦横に分ける数
ORDER = "senw"               # 列ごとの、道がある辺
HALF = 32                    # 升の中心から辺までの列の数

# 寸法（横は列の数、高さは画素）
W, D = 25, 19                # 道に沿う長さ・奥行き
EDGE = 28.5                  # 道の側の壁の、升の中心からの距離
PAD_ROAD, PAD_REST = 1.5, 3.5   # 基礎の台の、壁からの張り出し（道の側・ほかの 3 辺）
EAVE_ROAD, EAVE_REST = 2.0, 2.5  # 軒の、壁からの張り出し
PAD, WALL, SLAB = 2, 25, 4   # 台・壁・屋根の板の高さ

GLASS = core.SPECIAL["window_dark"][0]                     # 夜に黄に灯る窓
SKY_S, SKY_E = (152, 184, 200), (120, 144, 160)        # 窓の空の映り込み（左の面・右の面）
SHADE_E = 0.79                                        # 右の面（陰）の明るさ
WALL_C, CORNER_C, SEAM_C = (236, 236, 229), (248, 248, 242), (218, 219, 212)
BAND_C, FOOT_C, FRAME_C, MULLION_C = (80, 120, 160), (138, 144, 148), (104, 114, 122), (216, 220, 220)
DOOR_C, UNDER_C, SHELF_C, SHELF_SIDE = (152, 170, 182), (170, 174, 174), (228, 231, 230), (120, 128, 134)
FASCIA_S, FASCIA_E = (96, 120, 144), (64, 84, 104)
ROOF_C, ROOF_RIM, ROOF_LINE = (184, 191, 193), (230, 233, 232), (168, 176, 179)
SNOW, SNOW_SHADE, SNOW_ROOF, SNOW_GROUND = (240, 241, 249), (190, 197, 212), (232, 235, 244), (228, 231, 242)
SHADOW, SHADOW_SNOW = (0, 0, 0, 120), (0, 0, 0, 56)


def _mul(color, k):
    return tuple(int(round(v * k)) for v in color)


class Canvas:
    """e（東）・n（北）の列の数と高さ z（画素）で凸の多角形を塗る。後から塗った物が上"""

    def __init__(self):
        self.rgb = np.zeros((N * SS, N * SS, 3), np.float32)
        self.on = np.zeros((N * SS, N * SS), bool)
        self.glass = np.zeros((N * SS, N * SS), bool)

    def poly(self, pts, color):
        p = [((C + e + n) * SS, (C + e * .5 - n * .5 - z) * SS) for e, n, z in pts]
        xs, ys = [q[0] for q in p], [q[1] for q in p]
        x0, x1 = max(0, int(min(xs))), min(N * SS, int(max(xs)) + 1)
        y0, y1 = max(0, int(min(ys))), min(N * SS, int(max(ys)) + 1)
        gx, gy = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        cross = [(bx - ax) * (gy - ay) - (by - ay) * (gx - ax) for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1])]
        inside = np.all([c >= 0 for c in cross], 0) | np.all([c <= 0 for c in cross], 0)
        box = (slice(y0, y1), slice(x0, x1))
        self.rgb[box][inside] = color
        self.on[box][inside] = True
        self.glass[box][inside] = tuple(color) == tuple(GLASS)

    def top(self, e0, e1, n0, n1, z, color):
        self.poly([(e0, n0, z), (e1, n0, z), (e1, n1, z), (e0, n1, z)], color)

    def south(self, n, e0, e1, z0, z1, color):
        """画面の左に見える面"""
        self.poly([(e0, n, z0), (e1, n, z0), (e1, n, z1), (e0, n, z1)], color)

    def east(self, e, n0, n1, z0, z1, color):
        """画面の右に見える面"""
        self.poly([(e, n0, z0), (e, n1, z0), (e, n1, z1), (e, n0, z1)], color)

    def box(self, e0, e1, n0, n1, z0, z1, top, south, east):
        self.south(n0, e0, e1, z0, z1, south)
        self.east(e1, n0, n1, z0, z1, east)
        self.top(e0, e1, n0, n1, z1, top)

    def cell(self):
        """N×N の RGBA。半分以上覆われた画素を不透明にし、窓が 6 割を超える画素は混ぜずに GLASS にする"""
        def blocks(a):
            return a.reshape(N, SS, N, SS, -1).sum((1, 3))
        n = blocks(self.on)[..., 0]
        out = np.zeros((N, N, 4), np.uint8)
        keep = n * 2 >= SS * SS
        out[keep, :3] = np.round(blocks(self.rgb * self.on[..., None])[keep] / n[keep][:, None])
        out[keep, 3] = 255
        out[blocks(self.glass)[..., 0] > SS * SS * .6, :3] = GLASS
        return out


class Face:
    """見える壁 1 枚（"s" = 左の面、"e" = 右の面）。s は画面の左から右への列、z は壁の足元からの高さ"""

    def __init__(self, cv, face, box):
        e0, e1, n0, n1 = box
        self.cv, self.south, self.box = cv, face == "s", box
        self.w = int(round(e1 - e0 if self.south else n1 - n0))
        self.k = 1.0 if self.south else SHADE_E

    def quad(self, pts, color):
        e0, e1, n0, _ = self.box
        self.cv.poly([(e0 + s, n0, PAD + z) if self.south else (e1, n0 + s, PAD + z) for s, z in pts], color)

    def rect(self, s0, s1, z0, z1, color, raw=False):
        self.quad([(s0, z0), (s1, z0), (s1, z1), (s0, z1)], color if raw else _mul(color, self.k))

    def out(self, s0, s1, z0, z1, depth, top, side):
        """壁から depth だけ出た箱（棚・室外機）"""
        e0, e1, n0, _ = self.box
        span = (e0 + s0, e0 + s1, n0 - depth, n0) if self.south else (e1, e1 + depth, n0 + s0, n0 + s1)
        self.cv.box(*span, PAD + z0, PAD + z1, top, side, _mul(side, SHADE_E))

    def window(self, s0, s1, z0, z1, panes, snow):
        self.rect(s0 - 1, s1 + 1, z0 - 1, z1 + 1, FRAME_C)
        self.rect(s0, s1, z0, z1, GLASS, raw=True)
        pw = (s1 - s0 - panes + 1) / panes
        for i in range(panes):
            a = s0 + i * (pw + 1)
            if i % 2 == 0:                                           # 映り込みは 1 枚おき（続けると W の字に見える）
                self.quad([(a + pw * .55, z1), (a + pw, z1), (a + pw * .45, z0 + 3), (a, z0 + 3)], SKY_S if self.south else SKY_E)
            if i:
                self.rect(a - 1, a, z0, z1, MULLION_C)
        self.rect(s0, s1, z0, z0 + 1.5, (72, 78, 82))                    # 中の机
        self.rect(s0 - 1, s1 + 1, z0 - 2, z0 - 1, SNOW if snow else MULLION_C)


def _reception(f, snow):
    """道の側: 3 枚の大窓と、書類を受ける棚"""
    f.window(2, 22, 11, 21, 3, snow)
    f.out(4, 20, 7.5, 9.5, 1.5, SNOW if snow else SHELF_C, SHELF_SIDE)


def _back(f, snow):
    """裏: 2 枚窓と室外機"""
    f.window(12, 23, 11, 21, 2, snow)
    f.out(2, 10, .5, 8.5, 1.5, SNOW if snow else (240, 240, 236), (208, 213, 213))
    e = 1.5                                                          # 室外機の前の面に、丸い吹き出し口
    e0, e1, n0, n1 = f.box
    front = Face(f.cv, "s" if f.south else "e", (e0, e1 + (0 if f.south else e), n0 - (e if f.south else 0), n1))
    front.rect(3, 8, 2, 7, (96, 104, 112))
    front.rect(4.5, 6.5, 3.5, 5.5, (152, 160, 164))


def _side(f, snow, road_right):
    """横: 道の側の角に窓、反対側に戸"""
    d = 2 if road_right else f.w - 8
    f.rect(d - 1, d + 7, 1, 21, FRAME_C)
    f.rect(d, d + 6, 1, 20, DOOR_C)
    f.rect(d + 1, d + 5, 12, 18.5, GLASS, raw=True)
    knob = d + 4.5 if road_right else d + .5
    f.rect(knob, knob + 1, 8.5, 10.5, (56, 62, 68))
    w0 = 11 if road_right else 2
    f.window(w0, w0 + 6, 11, 21, 1, snow)


def _grown(box, road, near, rest):
    """box を、道の側へ near、ほかの 3 辺へ rest だけ広げる"""
    e0, e1, n0, n1 = box
    g = {k: near if k == road else rest for k in "nesw"}
    return e0 - g["w"], e1 + g["e"], n0 - g["s"], n1 + g["n"]


def _roof(cv, box, road, snow):
    z0 = PAD + WALL - 1
    z1 = z0 + SLAB
    e0, e1, n0, n1 = _grown(box, road, EAVE_ROAD, EAVE_REST)
    cv.box(e0, e1, n0, n1, z0, z1, SNOW if snow else ROOF_RIM, FASCIA_S, FASCIA_E)
    if snow:                                                         # 軒先に載った雪の厚み
        cv.south(n0, e0, e1, z1 - 1.6, z1, SNOW)
        cv.east(e1, n0, n1, z1 - 1.6, z1, SNOW_SHADE)
    cv.top(e0 + 1.2, e1 - 1.2, n0 + 1.2, n1 - 1.2, z1, SNOW_ROOF if snow else ROOF_C)
    if not snow:                                                     # 防水の継ぎ目
        if e1 - e0 > n1 - n0:
            for t in (1, 2):
                a = e0 + (e1 - e0) * t / 3
                cv.top(a - .5, a + .5, n0 + 1.2, n1 - 1.2, z1, ROOF_LINE)
        else:
            for t in (1, 2):
                a = n0 + (n1 - n0) * t / 3
                cv.top(e0 + 1.2, e1 - 1.2, a - .5, a + .5, z1, ROOF_LINE)
    # 空調の箱と、右へ落ちる影
    ce, cn, b, h = (e0 + e1) / 2 - 3, (n0 + n1) / 2 + 3, 3.5, 4
    cv.top(ce + b, ce + b + 3, cn - b, cn + b, z1, (200, 208, 224) if snow else (144, 152, 156))
    cv.box(ce - b, ce + b, cn - b, cn + b, z1, z1 + h, SNOW if snow else (240, 241, 238), (214, 217, 215), (148, 155, 159))
    cv.south(cn - b, ce - b + 1, ce + b - 1, z1 + 1, z1 + h - 1, (140, 148, 152))


def _snow_rim(pad):
    """台のまわりに寄った雪。升の外へは出さない"""
    rng = np.random.default_rng(7)
    e0, e1, n0, n1 = pad
    mid = np.array([(e0 + e1) / 2, (n0 + n1) / 2])
    cv, pts = Canvas(), []
    corners = [np.array(p) for p in ((e0, n0), (e1, n0), (e1, n1), (e0, n1))]
    for a, b in zip(corners, corners[1:] + corners[:1]):
        for t in np.linspace(0, 1, 9)[:-1]:
            p = a + (b - a) * t
            pts.append(np.clip(p + np.sign(p - mid) * rng.uniform(.6, 2.6), .5 - HALF, HALF - .5))
    for a, b in zip(pts, pts[1:] + pts[:1]):                         # 凸でないので、中心からの三角に分ける
        cv.poly([(*mid, 0), (*a, 0), (*b, 0)], SNOW_GROUND)
    return cv.cell()


def draw(road, snow):
    """1 つのセル (RGBA)。road は道がある辺"""
    sign = 1 if road in "ne" else -1
    lo, hi = sorted((sign * EDGE, sign * (EDGE - D)))
    box = (lo, hi, -W / 2, W / 2) if road in "ew" else (-W / 2, W / 2, lo, hi)
    e0, e1, n0, n1 = box
    pad = _grown(box, road, PAD_ROAD, PAD_REST)
    cv = Canvas()
    # 基礎の台。雪の日は縁に雪が残り、壁の際は踏まれて出ている
    if snow:
        cv.box(*pad, 0, PAD, SNOW, (208, 213, 226), SNOW_SHADE)
        cv.top(*_grown(box, road, .8, 1.6), PAD, (170, 173, 174))
    else:
        cv.box(*pad, 0, PAD, (200, 200, 192), (152, 153, 148), (112, 114, 112))
        cv.top(pad[0] + .8, pad[1] - .8, pad[2] + .8, pad[3] - .8, PAD, (178, 179, 173))
    cv.top(e1, pad[1], n0 - .5, n1 - 1, PAD, (150, 160, 182) if snow else (122, 124, 124))   # 光は左から
    for name in "se":
        f = Face(cv, name, box)
        f.rect(0, f.w, 0, WALL, WALL_C)
        for s in range(6, f.w - 2, 6):                               # 羽目の継ぎ目
            f.rect(s, s + 1, 2, 9, SEAM_C)
        f.rect(0, f.w, 0, 2, FOOT_C)
        f.rect(0, f.w, 4.5, 7, BAND_C)
        corner = (0, 1) if name == "e" else (f.w - 1, f.w)         # 手前の角の柱
        f.rect(*corner, 0, WALL, CORNER_C, raw=name == "s")
        if name == road:
            _reception(f, snow)
        elif name + road in ("sn", "ew"):
            _back(f, snow)
        else:
            _side(f, snow, road_right=road in "ne")
        f.rect(0, f.w, WALL - 2.5, WALL, UNDER_C)                    # 軒の陰
    _roof(cv, box, road, snow)
    cell = cv.cell()
    # 地面に落ちる影（升の中だけ）と、寄った雪
    ground = Canvas()
    end = min(HALF, pad[1] + 7)
    if end - pad[1] > 3:                                             # 道が東の向きは、台のすぐ先が道なので落とさない
        ground.top(pad[1], end, pad[2] + 2, pad[3] - 1, 0, (1, 1, 1))
    shade = ground.cell()[..., 3] > 0
    if snow:
        base = _snow_rim(pad)
        base[shade & (base[..., 3] > 0), :3] = (186, 193, 211)
        solid = cell[..., 3] > 0
        base[solid] = cell[solid]
        cell = base
    cell[shade & (cell[..., 3] == 0)] = SHADOW_SNOW if snow else SHADOW
    return cell


def sheet(path):
    """守衛所のシート"""
    core.set_anchor(GROUND_CY)
    base, cells = os.path.basename(path)[:-4], {}
    late = np.zeros((2 * N, len(ORDER) * N, 4), np.uint8)           # make_sheet の後から置く画素（半透明の影・灯る窓）
    for row in range(2):
        for col, road in enumerate(ORDER):
            cell = draw(road, row == 1)
            thin = (cell[..., 3] > 0) & (cell[..., 3] < 255)
            lit = (cell[..., 3] == 255) & (cell[..., :3] == GLASS).all(-1)
            late[row * N:(row + 1) * N, col * N:(col + 1) * N][thin | lit] = cell[thin | lit]
            cell[thin] = 0
            out = os.path.join(core.WORK, f"{base}_{road}_{'snow' if row else 'summer'}.png")
            save_rgba(out, cell)
            cells[(row, col)] = out
    make_sheet(cells, 2, len(ORDER), path)
    rgba = load_rgba8(path).copy()
    rgba[..., 3] = 255
    rgba[late[..., 3] > 0] = late[late[..., 3] > 0]
    save_rgba(path, rgba)
