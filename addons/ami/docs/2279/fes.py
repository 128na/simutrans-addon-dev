"""神社の祭り・縁日の見本（#2279）: 提灯の列（歩道の way-object）・のぼり旗（歩道の標識）・屋台・盆踊りのやぐら。

    "$SHEET_BLENDER" -b --factory-startup --python-exit-code 1 --python docs/2279/fes.py [-- 名前…]     シートを work/2279/sample/ へ
    python -X utf8 docs/2279/fes_pak.py                                                                dat と work/2279/fes.pak

提灯とのぼりは画面の画素で塗る（Blender で描くと、8px の提灯が 1 つずつ違う形になる）。大きさは pak128 の px。雪の絵を持てないので、提灯・旗・柱に濃い縁を付ける。
屋台とやぐらは wa_parts の Builder で組み、shrine.sheet の流れで描く（4 向き、夏・雪、夜の足元の光）。座標はタイル 1 辺 10、正面は -y、z は上。
夜に灯るのは、提灯の芯・裸電球（light_white → warm_paper で橙）と、屋台の台の奥の面（LIT。昼は陰の灰青、夜は黄）。屋台の中の品物と台は、手前の絵の半透明の光で夜だけ明るくする（light_inside）。
裏が見える向き（2・3）は、幕を腰の高さまでにして、作業台・吊した品物・裸電球を見せる。字は書かない（筆の跡は塊の並び）。
"""
import contextlib
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AMI = os.path.abspath(os.path.join(HERE, "..", ".."))
if __name__ == "__main__":
    os.environ["SHEET_CELL_SUB"] = "2279"
    os.chdir(AMI)
    sys.path[:0] = [os.path.join(AMI, "blender"), os.path.join(AMI, "..", "..", "tools", "blender")]
    import render as _render  # noqa: F401

import numpy as np
import sheetlib as R
import shrine
import sidewalk_lights as SL
import suzuran_lamp
import wa_parts as W
from sheetlib import cells as C
from sheetlib import core
from sheetlib import sidewalk as S
from sheetlib import station_parts as P
from sheetlib.depot_model import LIT, SNOW_OPEN, box, cyl, ex_x, ex_y, fbox, flat, fpoly, mottled
from sheetlib.vegetation import _blob_geo
from shrine_parts import BARK_ROOF, GRAVEL, PATH_SNOW, SNOW, STONE, WOOD, WOOD_DK, WOOD_LT

N = C.CELL
KX, KY, KZ = 6.4, 3.2, 7.84          # 世界の 1 が画面で何 px か（x+y → 横、x−y → 縦、z → 上）
HALF = core.TILE / 2
WHITE, GLASS, GLOW_RED = (core.SPECIAL[n][0] for n in ("light_white", "window_lit1", "light_red"))

# ================================================================ 画素で塗る物（提灯・のぼり）
PAL = {"k": (48, 36, 32), "r": (200, 32, 24), "d": (128, 16, 16), "h": (240, 104, 72), "e": (136, 112, 96), "w": (240, 236, 224),
       "1": (168, 120, 72), "2": (120, 80, 48), "3": (72, 48, 32), "s": (152, 152, 144), "t": (96, 96, 92)}
LIGHTS = {"W": WHITE, "o": GLASS, "R": GLOW_RED}
# 丸い提灯。k = 上下の輪、r = 赤い帯、e・d = 濃い縁、o・W・R = 夜に灯る所
WHITE_LANTERN = ["..kkk..", ".rrrrr.", "eoWWWoe", "eoWWWoe", "eoWWWoe", "eoooooe", ".rrrrr.", "..kkk.."]
# 胴の全体を、夜に暗くならない赤にする。左上の 2×2 の o は、昼はつや、夜は中の火に見える
RED_LANTERN = ["..kkk..", ".dRRRd.", "dRooRRd", "dRooRRd", "dRRRRRd", "dRRRRRd", ".drrrd.", "..kkk.."]


class Canvas:
    """1 枚の絵。特殊色は控えておき、ふつうの色の仕上げの後に塗る"""

    def __init__(self):
        self.im, self.marks = np.zeros((N, N, 4), np.uint8), {}

    def put(self, x, y, c):
        if not (0 <= x < N and 0 <= y < N):
            return
        self.marks.pop((x, y), None)
        if isinstance(c, str) and c in LIGHTS:
            self.marks[x, y] = LIGHTS[c]
            c = (255, 255, 255)
        self.im[y, x] = (*(PAL[c] if isinstance(c, str) else c), 255)

    def stamp(self, x, y, rows):
        """(x, y) は絵の上の辺の中央"""
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch != ".":
                    self.put(x + i - len(row) // 2, y + j, ch)

    def post(self, x, y, h, cols="123"):
        """足元 (x, y) から h px の柱と、根元の石"""
        for j in range(h):
            for i, c in enumerate(cols):
                self.put(x + i - 1, y - j, c)
        for j, row in enumerate(("sssst", "ssstt", ".ttt.")):
            for i, c in enumerate(row):
                if c != ".":
                    self.put(x + i - 2, y - 1 + j, c)

    def done(self, shade=None):
        out = self.im.copy()
        out[..., :3], _ = C.finalize(np.dstack([out[..., :3], np.full((N, N), 255, np.uint8)]))
        for (x, y), rgb in self.marks.items():
            out[y, x, :3] = rgb
        if shade is not None:
            m = shade & (out[..., 3] == 0)
            out[m] = (0, 0, 0, 72)
            suzuran_lamp._clear_for_half(out)
        return out


def px(x, y, z):
    return N / 2 + (x + y) * KX, C.ROAD_CY + (x - y) * KY - (z + SL.Z0) * KZ


def ipx(x, y, z):
    return tuple(math.floor(v) for v in px(x, y, z))


def over(dst, src):
    on = src[..., 3] > dst[..., 3]
    dst[on] = src[on]


_gy, _gx = np.mgrid[0:N, 0:N] + 0.5
_s, _q = (_gx - N / 2) / KX, (_gy - C.ROAD_CY + SL.Z0 * KZ) / KY
GROUND = (_s + _q) / 2, (_s - _q) / 2            # 画素 → 敷石の面の (x, y)
SHADOW = 0.354                                    # 高さ 1 の物の影が x・y に延びる量（plaza_items の SHADOW_LEN と同じ）


def spot(x, y, z, rx, ry=None):
    """高さ z の物の、敷石の上の影（升の中だけ）"""
    gx, gy = GROUND
    d = z * SHADOW
    m = np.hypot((gx - x - d) / rx, (gy - y - d) / (ry or rx)) < 1
    return m & (abs(gx) < 4.8) & (abs(gy) < 4.8)


# ---------------------------------------------------------------- 提灯の列
ROW = 4.55                           # 升の中心から列まで。鳥居の笠木の端（4.05）より外なので、同じ升に鳥居を置いても重ならない
TS_A = (-3.75, -1.25, 1.25, 3.75)    # 提灯の位置（画面で 16px おき。升をまたいでも等間隔）
TS_B = (-4.0, -2.0, 0.0, 2.0, 4.0)
TOP_A, SAG, TOP_B = 3.80, 0.40, 5.05
OUTWARD = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}


def _row(kind, side, sides, exits, slope):
    """升の辺 side に沿う 1 列の（絵, 影）"""
    n = OUTWARD[side]
    along = "we" if side in "ns" else "sn"
    at = (lambda t: (t, n[1] * ROW)) if side in "ns" else (lambda t: (n[0] * ROW, t))
    lift = (lambda t: slope(*at(t))) if slope else (lambda t: 0.0)
    # 隣の辺にも列がある角では、2 列が 1 本の柱を分け合う
    t0, t1 = (sg * (ROW if d in sides else HALF) for sg, d in zip((-1, 1), along))
    p = lambda t, z: ipx(*at(t), z + lift(t))
    cv, shade = Canvas(), np.zeros((N, N), bool)
    far_first = (t1, t0) if side in "ew" else (t0, t1)          # 画面の奥の柱から
    xs = sorted((p(t0, 0)[0], p(t1, 0)[0]))
    t_of = lambda x: t0 + (t1 - t0) * (x - xs[0]) / (xs[1] - xs[0])
    top = TOP_A if kind == "a" else TOP_B
    # 2 列が分け合う角のすぐ脇の提灯は省く（画面で重なって塊になる）
    clear = lambda t: all(abs(t - e) > 1.5 for e in (t0, t1) if abs(e) < HALF)
    for t in far_first:
        x, y = p(t, 0)
        cv.post(x, y, round((top + (0.22 if kind == "a" else 0)) * KZ))
        if kind == "a":                                          # 柱の頭の笠
            for i in range(-2, 3):
                cv.put(x + i, y - round((top + 0.22) * KZ), "2" if i < 1 else "3")
    if kind == "a":
        for x in range(xs[0], xs[1] + 1):
            t = t_of(x)
            u = (2 * (t - t0) / (t1 - t0) - 1)
            cv.put(x, p(t, top - SAG * (1 - u * u))[1], "k")
        for i, t in enumerate(TS_A):
            if not clear(t):
                continue
            u = (2 * (t - t0) / (t1 - t0) - 1)
            x, y = p(t, top - SAG * (1 - u * u))
            cv.put(x, y + 1, "k")
            cv.stamp(x, y + 2, WHITE_LANTERN if i % 2 else RED_LANTERN)  # 吊った提灯の影は、敷石に足跡の点に見えるので落とさない
    else:
        for z, lantern in ((4.55, WHITE_LANTERN), (3.20, RED_LANTERN)):
            for x in range(xs[0], xs[1] + 1):                    # 提灯を吊る横木
                y = p(t_of(x), z)[1]
                cv.put(x, y, "1")
                cv.put(x, y + 1, "3")
            for t in filter(clear, TS_B):
                x, y = p(t, z)
                cv.stamp(x, y + 2, lantern)
        for x in range(xs[0] - 1, xs[1] + 2):                    # 小さな板屋根
            t = t_of(min(max(x, xs[0]), xs[1]))
            y = p(t, top)[1]
            rib = (x - N // 2) % 8 == 0
            for j, c in enumerate(((168, 136, 104), (120, 92, 68), (120, 92, 68), (104, 78, 58), (104, 78, 58), (56, 40, 32))):
                cv.put(x, y - 5 + j, tuple(v * 3 // 4 for v in c) if rib and 0 < j < 5 else c)
    return cv, shade


def _corner_lamp(x, y, kind):
    """十字・広場の中の升: 升の角に、提灯を 1 つずつ左右へ吊った柱"""
    cv = Canvas()
    fx, fy = ipx(x, y, 0)
    h = round(3.9 * KZ)
    cv.post(fx, fy, h)
    for i in range(-6, 7):
        cv.put(fx + i, fy - h + 2, "2")
    cv.stamp(fx - 6, fy - h + 3, RED_LANTERN)
    cv.stamp(fx + 6, fy - h + 3, WHITE_LANTERN)
    return cv


def _rows_of(name, exits, version):
    """列を出す辺。柵と同じくつながらない辺。ただし行き止まりの正面は塞がず、ひとりの升は南北の辺だけ"""
    sides = S.fence_sides(name, version)
    if len(exits) == 1:
        shut = {"n": "s", "s": "n", "e": "w", "w": "e"}[next(iter(exits))]
        sides = [s for s in sides if s != shut]
    elif not exits:
        sides = [s for s in sides if s in "ns"]
    return list(sides)


def _icon(out, pic):
    """列 0 の左上の 32px に、絵の真ん中の切り抜き（アイコン）、列 1 にカーソル"""
    ys, xs = np.nonzero(pic[..., 3] == 255)
    y, x = int((ys.min() + ys.max()) // 2), int((xs.min() + xs.max()) // 2)
    crop = pic[y - 16:y + 16, x - 16:x + 16]
    out[:32, :32][crop[..., 3] == 255] = crop[crop[..., 3] == 255]
    on = pic[..., 3] == 255
    out[:N, N:2 * N][on] = pic[on]


def _save(name, out):
    out[out[..., 3] == 0] = (*core.TRANSPARENT, 255)
    C.save_rgba(R.sheet_path(name + ".png"), out)
    print(f"[sheet] {name}")


def lantern_sheet(name, kind, version):
    """提灯の列。version は single（両側）・back（奥の側 = 北・西）・front（手前の側 = 南・東）。並びは歩道の柵と同じ"""
    core.set_anchor(C.ROAD_CY)
    out = np.zeros((2 * SL.FRONT * N, 10 * N, 4), np.uint8)
    for (r, c), (cname, exits, slope) in S._jobs().items():
        sides = _rows_of(cname, exits, version)
        pics = [np.zeros((N, N, 4), np.uint8) for _ in range(2)]
        if len(exits) == 4:
            for near, (x, y) in enumerate(((-ROW, ROW), (ROW, -ROW))):
                if version in ("single", ("back", "front")[near]):
                    pics[near] = _corner_lamp(x, y, kind).done()
        shade = np.zeros((N, N), bool)
        for side in sorted(sides, key="nwes".index):
            cv, sh = _row(kind, side, sides, exits, slope)
            over(pics[side in "se"], cv.done())
            shade |= sh
        m = shade & (pics[0][..., 3] == 0)
        pics[0][m] = (0, 0, 0, 72)
        suzuran_lamp._clear_for_half(pics[0])
        for q, pic in zip((r, r + SL.FRONT), pics):
            out[q * N:(q + 1) * N, c * N:(c + 1) * N] = pic
        if cname == "ew":
            _icon(out, np.where((pics[1][..., 3:] == 255), pics[1], pics[0]))
    _save(name, out)


# ---------------------------------------------------------------- のぼり旗
FLAG_W, FLAG_H, POLE_H = 9, 29, 43
POLE_X = 3.60                        # 参道の中心から竿まで（提灯の列 ROW と鳥居の柱 3.05 の間）
INK, CHALK = (40, 32, 40), (248, 244, 232)
# 布の (地, 上下の帯, 筆)
FLAGS = {"red": ((208, 40, 32), (240, 232, 216), CHALK), "white": ((240, 236, 224), (200, 32, 32), INK), "purple": ((112, 56, 144), (240, 232, 216), CHALK)}
# 筆の跡（読めない塊。太い所・細い所・かすれ）
BRUSH = ["..###.", "#####.", "..###.", ".##...", "####..", "......", "...###", ".#####", "..##..", ".####.", "......", ".###..", "..####", ".####.", "..##..", "......", "..###.", ".####.", "..##.."]


def _flag(cv, x, y, colour, slant, shade, flip):
    """足元 (x, y) ののぼり。布は道に沿って右へ延びる（画面で 2px につき 1px、slant = -1 は右上がり）。flip は筆の跡の左右"""
    cloth, band, ink = FLAGS[colour]
    for i in range(-3, 4):                                          # 注水の台
        for j in range(-2, 2):
            if abs(i) + abs(j) < 5:
                cv.put(x + i, y + j, "s" if i < 1 and j < 0 else "t")
    for j in range(POLE_H):
        cv.put(x, y - j, (232, 224, 200) if j % 9 else (136, 120, 96))
        cv.put(x + 1, y - j, (88, 76, 64))
    for i in range(FLAG_W + 2):                                     # 上の横棒
        cv.put(x + i, y - POLE_H + 1 + slant * (i // 2), (88, 76, 64))
    for i in range(FLAG_W):
        for j in range(FLAG_H):
            c = cloth
            if j < 3 or j >= FLAG_H - 3:
                c = band
            elif 5 <= j < 5 + len(BRUSH) and 1 <= i - 1 < 7:
                row = BRUSH[j - 5]
                k = i - 2
                if 0 <= k < 6 and row[5 - k if flip else k] == "#":
                    c = ink
            wave = 1.0 + 0.10 * math.sin(i * 0.9 - j * 0.28)          # 布のたわみ
            edge = 0.62 if i == FLAG_W - 1 or j == FLAG_H - 1 else 1.0  # 雪の上でも形が出る濃い縁
            cv.put(x + 2 + i, y - POLE_H + 2 + slant * (i // 2) + j, tuple(int(min(248, v * wave * edge * shade)) for v in c))
    for j in (3, 11, 19, 26):                                       # 竿に通す輪
        cv.put(x + 1, y - POLE_H + 2 + j, band)


def nobori_sheet(name, kind):
    """列 2〜5 = image[0]〜[3]、列 6・7 = 南北・東西の全体（行き止まりの frontimage）。並びは鳥居の標識と同じ"""
    core.set_anchor(C.ROAD_CY)
    out = np.zeros((N, 8 * N, 4), np.uint8)
    spots = {"a": [[(-0.6, "red")], [(-0.6, "white")]], "b": [[(-3.1, "purple"), (1.9, "white")], [(-3.1, "white"), (1.9, "red")]]}[kind]      # [奥, 手前]
    for k in range(2):                                               # 0 = 南北の道、1 = 東西の道
        pics = []
        for near in range(2):
            cv, shade = Canvas(), np.zeros((N, N), bool)
            row = sorted(spots[near], key=lambda s: -s[0] if k == 0 else s[0])
            for t, colour in row:
                # 南北の道の手前は東、東西の道の手前は南
                x, y = ((1 if near else -1) * POLE_X, t) if k == 0 else (t, (-1 if near else 1) * POLE_X)
                _flag(cv, *ipx(x, y, 0), colour, -1 if k == 0 else 1, 0.90 if k == 0 else 1.0, t > 0)
                for z in np.arange(0.3, 5.2, 0.15):
                    shade |= spot(x + (0 if k == 0 or z < 1.8 else 0.6), y + (0.6 if k == 0 and z > 1.8 else 0), z, 0.16 if z < 1.8 else 0.55)
            pics.append((cv, shade))
        both = pics[0][1] | pics[1][1]
        back, front = pics[0][0].done(both), pics[1][0].done()
        whole = back.copy()
        over(whole, front)
        for c, pic in (((1, 2)[k], back), ((0, 3)[k], front), (4 + k, whole)):
            out[:, (2 + c) * N:(3 + c) * N] = pic
        if k == 1:
            _icon(out, whole)
    _save(name, out)


# ================================================================ 屋台とやぐら
def _tone(name, rgb, emit=0.10):
    """(日なた, 日陰) の布・塗り。日陰は明るくして、わずかに発光させる"""
    a, b = flat("fes_" + name, rgb, 0.85), flat("fes_" + name + "_sh", tuple(min(0.95, v * 1.25 + 0.01) for v in rgb), 0.85)
    P.EMIT[a], P.EMIT[b] = emit, emit + 0.14
    return a, b


RED = _tone("red", (0.72, 0.045, 0.030))
CLOTH = _tone("cloth", (0.86, 0.84, 0.78))
BLUE = _tone("blue", (0.035, 0.200, 0.560))
YELLOW = _tone("yellow", (0.88, 0.50, 0.035))
PINK = _tone("pink", (0.86, 0.25, 0.36))
NAVY = _tone("navy", (0.045, 0.055, 0.170))
PIPE = flat("fes_pipe", (0.50, 0.51, 0.52), 0.5)
IRON = flat("fes_iron", (0.055, 0.055, 0.060), 0.5)
BALL = flat("fes_ball", (0.62, 0.285, 0.070), 0.6)
SAUCE = flat("fes_sauce", (0.25, 0.085, 0.030), 0.5)
TRAY = flat("fes_tray", (0.90, 0.82, 0.60), 0.8)
TANK = flat("fes_tank", (0.20, 0.62, 0.80), 0.3)
TANK_HI = flat("fes_tank_hi", (0.56, 0.84, 0.90), 0.3)
FISH = flat("fes_fish", (0.90, 0.085, 0.020), 0.5)
FISH_DK = flat("fes_fish_dk", (0.030, 0.030, 0.040), 0.5)
APPLE = flat("fes_apple", (0.66, 0.018, 0.018), 0.25)
APPLE_HI = flat("fes_apple_hi", (0.98, 0.50, 0.42), 0.3)
FLUFF = tuple(flat(f"fes_fluff_{i}", c, 0.95) for i, c in enumerate(((0.92, 0.50, 0.62), (0.90, 0.89, 0.90), (0.46, 0.72, 0.90))))
CARTON = mottled("fes_carton", (0.44, 0.29, 0.155), 0.06, 2.2, 0.05)
SHEET = flat("fes_sheet", (0.040, 0.165, 0.420), 0.8)
GAS = flat("fes_gas", (0.40, 0.42, 0.42), 0.5)
DRUM_BODY = flat("fes_drum", (0.36, 0.085, 0.040), 0.5)
DRUM_SKIN = flat("fes_skin", (0.86, 0.76, 0.56), 0.8)
BULB = P.LAMP
for _m, _e in ((PIPE, 0.10), (BALL, 0.18), (TRAY, 0.15), (TANK, 0.20), (TANK_HI, 0.25), (FISH, 0.30), (APPLE, 0.25), (APPLE_HI, 0.3), (SHEET, 0.1), (DRUM_SKIN, 0.15),
               (DRUM_BODY, 0.12), *((f, 0.15) for f in FLUFF)):
    P.EMIT[_m] = _e


def cloth(k, side, plane, u0, u1, z0, z1, cols, n, scallop=0.0, d=0.07):
    """縦縞の布（n 枚。cols を交互に）。scallop は、1 枚おきに裾を下げて波に見せる量"""
    w = (u1 - u0) / n
    for i in range(n):
        k.add(cols[i % len(cols)][side == k.shade], fbox(side, plane, u0 + w * i, u0 + w * (i + 1), z0 - (scallop if i % 2 == 0 else 0), z1, 0, d))


def brush(k, side, plane, u0, u1, z0, z1, mat, seed):
    """読めない筆の跡: 太さの違う塊を横に並べる"""
    # 右へ傾いた筆の運び 3〜4 本（下の u, 上の u, 太さ, 下の z, 上の z）。横の線を入れると Z や E に見えるので入れない
    shapes = (((0.02, 0.22, 0.30, 0.05, 0.95), (0.48, 0.58, 0.14, 0.30, 0.90), (0.70, 0.80, 0.20, 0.00, 0.55)),
              ((0.00, 0.10, 0.16, 0.35, 1.00), (0.28, 0.50, 0.32, 0.00, 0.80), (0.78, 0.84, 0.14, 0.25, 0.75)))
    n = max(1, round((u1 - u0) / 1.35))
    w, h = (u1 - u0) / n, z1 - z0
    for i in range(n):
        for lo, hi, t, za, zb in shapes[(i + seed) % 2]:
            at = lambda v: u0 + w * (i + v)
            k.add(mat, fpoly(side, plane, [(at(lo), z0 + h * za), (at(lo + t), z0 + h * za), (at(hi + t), z0 + h * zb), (at(hi), z0 + h * zb)], 0.06, 0.11))


def bulb(k, x, y, z):
    """裸電球: 黒い口金と、夜に灯る玉"""
    k.add(IRON, box(x - 0.10, x + 0.10, y - 0.10, y + 0.10, z + 0.18, z + 0.42))
    k.add(BULB, _blob_geo(x, y, z, 0.27, 0.27, 0.27, 1, 0.0))


def chochin(k, x, y, z, r=0.36, red=False):
    """丸い提灯（z は胴の中心）。白い紙に赤い帯"""
    k.add(IRON, cyl(x, y, r * 0.55, z + r * 0.95, z + r * 0.95 + 0.14, n=10), cyl(x, y, r * 0.55, z - r * 0.95 - 0.12, z - r * 0.95, n=10))
    k.add(RED[1], cyl(x, y, r * 0.90, z + r * 0.50, z + r * 1.0, r * 0.60, n=12), cyl(x, y, r * 0.60, z - r * 1.0, z - r * 0.50, r * 0.90, n=12))
    k.add(RED[1] if red else BULB, cyl(x, y, r, z - r * 0.55, z + r * 0.55, n=12))


def ground(k, trodden=True):
    k.ground(SNOW_OPEN if k.snow else GRAVEL, box(-5, 5, -5, 5, -0.13, -0.01))
    if k.snow and trodden:                                # 客の立つ所は踏まれている
        k.ground(PATH_SNOW, box(-4.2, 4.2, -5, -3.9, -0.05, 0.02))


YF, YB, WX = -4.05, 0.35, 4.10          # 屋台の前の柱・後ろの柱・半分の幅
EAVE, RIDGE = 3.20, 4.75
DESK = (-4.00, -2.75)                   # 台の前と奥


def roof_gable(k, a, b):
    """a = 切妻のテント屋根: 前後の流れに縦縞、軒に波形の垂れ"""
    yr, y0, y1, x1, n = (YF + YB) / 2, YF - 0.30, YB + 0.30, WX + 0.30, 9
    w = 2 * x1 / n
    for sy, e in ((1, y0), (-1, y1)):
        f = lambda x, y, e=e: EAVE + (RIDGE - EAVE) * abs(y - e) / abs(yr - e)
        for i in range(n):
            q = [(-x1 + w * i, e), (-x1 + w * (i + 1), e), (-x1 + w * (i + 1), yr), (-x1 + w * i, yr)]
            dark = k.shade == ("s" if sy > 0 else "n")
            k.add((a, b)[i % 2][dark], W.slab(q, f, 0, 0.10))
        if k.snow:                                         # 軒先の縞を残して積もる
            k.add(P.ROOF_SNOW[0], W.slab([(-x1, e + sy * 0.55), (x1, e + sy * 0.55), (x1, yr), (-x1, yr)], f, 0.10, 0.26))
    k.add(P.ROOF_SNOW[0] if k.snow else b[0], W.beam((-x1, yr, RIDGE), (x1, yr, RIDGE), 0.30, 0.02, 0.30 if k.snow else 0.18))
    for s, g in (("e", 1), ("w", -1)):                     # 妻の三角の布
        k.add(a[s == k.shade], ex_x([(y0, EAVE - 0.30), (y1, EAVE - 0.30), (y1, EAVE), (yr, RIDGE), (y0, EAVE)], *sorted((g * (x1 - 0.14), g * x1))))
        k.add(b[s == k.shade], fbox(s, x1, y0 + 0.5, y1 - 0.5, EAVE + 0.02, EAVE + 0.22, 0, 0.05))
    for s, p in (("s", -y0), ("n", y1)):
        cloth(k, s, p - 0.05, -x1, x1, EAVE - 0.28, EAVE + 0.06, (a, b), n, 0.14)


def roof_banner(k, a, b):
    """b = 前が高い片流れの屋根と、正面・脇に張った大きな横幕（筆の跡と、品物の丸）"""
    y0, y1, x1, n = YF - 0.25, YB + 0.30, WX + 0.25, 9
    zf, zb = 3.95, 3.05
    f = lambda x, y: zf + (zb - zf) * (y - y0) / (y1 - y0)
    w = 2 * x1 / n
    for i in range(n):
        q = [(-x1 + w * i, y0), (-x1 + w * (i + 1), y0), (-x1 + w * (i + 1), y1), (-x1 + w * i, y1)]
        k.add((a, b)[i % 2][0], W.slab(q, f, 0, 0.10))
    if k.snow:
        k.add(P.ROOF_SNOW[0], W.slab([(-x1, y0 + 0.1), (x1, y0 + 0.1), (x1, y1 - 0.55), (-x1, y1 - 0.55)], f, 0.10, 0.26))
    lo, hi = 2.95, 4.25
    k.add(YELLOW[k.shade == "s"], fbox("s", -y0, -x1, x1, lo, hi, 0, 0.06))
    k.add(a[k.shade == "s"], fbox("s", -y0, -x1, x1, hi - 0.20, hi + 0.04, 0, 0.10), fbox("s", -y0, -x1, x1, lo - 0.06, lo + 0.16, 0, 0.10))
    brush(k, "s", -y0, -2.7, 2.7, lo + 0.24, hi - 0.26, a[k.shade == "s"], 0)
    for x in (-3.45, 3.45):
        k.add(SAUCE, fbox("s", -y0, x - 0.38, x + 0.38, lo + 0.34, hi - 0.36, 0.05, 0.10))
        k.add(BALL, fbox("s", -y0, x - 0.26, x + 0.26, lo + 0.44, hi - 0.46, 0.09, 0.13))
    for s in "ew":
        k.add(YELLOW[k.shade == s], fbox(s, x1, y0, y0 + 1.3, lo, 3.72, 0, 0.06))
        k.add(a[k.shade == s], fbox(s, x1, y0, y0 + 1.3, lo - 0.06, lo + 0.16, 0, 0.10))
        k.add(a[k.shade == s], fbox(s, x1 - 0.06, y0 + 1.3, y1, zb - 0.30, zb + 0.06, 0, 0.07))
    cloth(k, "n", y1, -x1, x1, zb - 0.30, zb + 0.08, (a, b), n, 0.12)


LOW_Z = 1.26                            # 裏の幕の上の縁 = 作業台の面
MASK = False                            # True の間は、屋台の中の物を LIT で描く（light_inside が、夜に明るくする画素を知るため）


@contextlib.contextmanager
def inner(k):
    """この中で足した部品は、夜に屋台の中の明かりを受ける"""
    if MASK:
        put = k.add
        k.add = lambda mat, *geos: put(LIT, *geos)
    yield
    if MASK:
        del k.add


def frame(k, a, b, high):
    """柱・奥の幕・脇の幕・台の奥の明かり・裏の荷物"""
    for x in (-WX, WX):
        for y in (YF, YB):
            k.add(PIPE, box(x - 0.14, x + 0.14, y - 0.14, y + 0.14, 0, high))
    if k.behind:
        # 裏が見える向き: 腰までの色の幕と白い縁。その上は開けて、作業台・品物・裏の電球を見せる
        k.add(a[k.shade == "n"], fbox("n", YB - 0.05, -WX, WX, 0.30, LOW_Z, 0, 0.08))
        k.add(b[k.shade == "n"], fbox("n", YB - 0.05, -WX, WX, LOW_Z - 0.20, LOW_Z, 0.05, 0.14))
        for s in "ew":
            k.add(a[s == k.shade], fbox(s, WX - 0.05, -2.2, YB, 0.30, LOW_Z, 0, 0.08))
            k.add(b[s == k.shade], fbox(s, WX - 0.05, -2.2, YB, LOW_Z - 0.20, LOW_Z, 0.05, 0.14))
        with inner(k):
            k.add(WOOD_LT, box(-3.75, 3.75, -1.15, 0.15, LOW_Z - 0.14, LOW_Z))
        for x in (-2.7, 0.0, 2.7):
            bulb(k, x, YB + 0.05, high - 0.80 if high == EAVE else 2.24)
        k.spills.append((0, -1.6, 4.4, 2.6, 15))
        k.spills.append((0, 1.0, 4.4, 1.5, 9))
    else:
        k.add(b[k.shade == "n"], fbox("n", YB - 0.05, -WX, WX, 0.35, 3.05, 0, 0.08))
        for s in "ew":
            k.add(b[s == k.shade], fbox(s, WX - 0.05, -2.2, YB, 0.35, 3.05, 0, 0.08))
            k.add(a[s == k.shade], fbox(s, WX - 0.05, -2.2, YB, 0.35, 0.95, 0.05, 0.12))
        k.add(LIT, box(-WX + 0.25, WX - 0.25, DESK[1] + 0.30, DESK[1] + 0.40, 0.95, 2.55))       # 夜の、台の奥の明かり
    k.spills.append((0, -4.3, 4.6, 1.8, 13))
    # 裏: 段ボール箱・クーラーボックス・ガスの瓶・青いシートを掛けた荷
    for x, y, w, d, z0, z1 in ((-3.2, 1.55, 1.3, 1.0, 0, 0.85), (-1.9, 1.45, 1.1, 0.9, 0, 0.70), (-2.9, 1.55, 1.0, 0.9, 0.85, 1.50)):
        k.add(CARTON, box(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z0, z1))
        k.add(SNOW if k.snow else TRAY, box(x - 0.13, x + 0.13, y - d / 2 - 0.02, y + d / 2 + 0.02, z1 - 0.03, z1 + 0.03))
    k.add(SHEET, box(1.1, 2.4, 1.15, 2.25, 0, 0.85), box(1.3, 2.2, 1.3, 2.1, 0.85, 1.05))
    for x in (3.05, 3.65):
        k.add(GAS, cyl(x, 1.35, 0.27, 0, 1.15, n=10), cyl(x, 1.35, 0.14, 1.15, 1.40, n=8))
    if k.snow:
        k.add(SNOW, box(1.27, 2.23, 1.27, 2.13, 1.05, 1.15), box(-3.4, -2.4, 1.1, 2.0, 1.50, 1.60))


def desk(k, a, b, z0=0.98, z1=1.20, n=9):
    """前へ傾いた台と、縞の前幕。台の上の面の高さ z(y) を返す"""
    y0, y1 = DESK
    f = lambda x, y: z0 + (z1 - z0) * (y - y0) / (y1 - y0)
    with inner(k):
        k.add(WOOD, W.slab([(-WX + 0.2, y0), (WX - 0.2, y0), (WX - 0.2, y1), (-WX + 0.2, y1)], f, -0.14, 0))
    cloth(k, "s", -y0, -WX + 0.15, WX - 0.15, 0.06, z0 - 0.02, (a, b), n)
    for s in "ew":
        cloth(k, s, WX - 0.2, y0, y1, 0.06, z0 - 0.02, (a, b), 2)
    return f


def bulbs(k, z, xs=(-2.7, -0.9, 0.9, 2.7)):
    for x in xs:
        bulb(k, x, YF - 0.10, z)


def grill(k):
    """焼き物: 鉄板に並ぶ丸い焼き玉・焦げた串・舟皿の山"""
    f = desk(k, NAVY, NAVY)
    k.add(RED[k.shade == "s"], fbox("s", -DESK[0], -WX + 0.15, WX - 0.15, 0.68, 0.92, 0.06, 0.12))
    with inner(k):
        k.add(IRON, W.slab([(-3.5, -3.92), (0.9, -3.92), (0.9, -2.85), (-3.5, -2.85)], f, 0, 0.12))
        for i in range(7):
            for j in range(2):
                x, y = -3.15 + 0.62 * i, -3.66 + 0.56 * j
                k.add(BALL, _blob_geo(x, y, f(0, y) + 0.24, 0.24, 0.24, 0.22, i + 9 * j, 0.0))
                k.add(SAUCE, _blob_geo(x + 0.06, y + 0.04, f(0, y) + 0.38, 0.13, 0.13, 0.08, i, 0.0))
        for i, x in enumerate((1.5, 2.3)):                    # 舟皿の山
            k.add(TRAY, box(x - 0.34, x + 0.34, -3.80, -3.00, 1.02, 1.30 + 0.20 * i))
        k.add(SAUCE, cyl(3.05, -3.45, 0.15, 1.05, 1.65, n=8))
        k.add(RED[1], cyl(3.45, -3.25, 0.15, 1.05, 1.62, n=8))
        if k.behind:                                          # 作業台: 舟皿の山・焼き玉の盆・箱・瓶
            for i, x in enumerate((-3.2, -2.4)):
                k.add(TRAY, box(x - 0.34, x + 0.34, -0.80, 0.0, LOW_Z, LOW_Z + 0.62 - 0.22 * i))
            k.add(IRON, box(-1.75, 0.75, -0.95, 0.05, LOW_Z, LOW_Z + 0.10))
            for i in range(4):
                for j in range(2):
                    k.add(BALL, _blob_geo(-1.43 + 0.62 * i, -0.72 + 0.50 * j, LOW_Z + 0.30, 0.25, 0.25, 0.23, i + 5 * j, 0.0))
            k.add(CARTON, box(1.25, 2.25, -0.85, 0.0, LOW_Z, LOW_Z + 0.60))
            k.add(SAUCE, cyl(2.75, -0.25, 0.17, LOW_Z, LOW_Z + 0.75, n=8))
            k.add(RED[1], cyl(3.25, -0.25, 0.17, LOW_Z, LOW_Z + 0.70, n=8))


def goldfish(k):
    """金魚すくい: 浅い水色の水槽に赤い金魚、吊した袋"""
    y0, y1, z = -4.30, -2.15, 0.62
    k.add(BLUE[k.shade == "s"], box(-3.75, 3.75, y0, y1, 0, z - 0.10))
    with inner(k):
        k.add(CLOTH[1], box(-3.85, 3.85, y0 - 0.08, y0 + 0.20, z - 0.24, z + 0.06), box(-3.85, 3.85, y1 - 0.18, y1 + 0.06, z - 0.24, z + 0.06),
              box(-3.85, -3.55, y0, y1, z - 0.24, z + 0.06), box(3.55, 3.85, y0, y1, z - 0.24, z + 0.06))
        k.add(TANK, box(-3.6, 3.6, y0 + 0.1, y1 - 0.1, z - 0.2, z - 0.04))
        for x, y in ((-2.9, -2.6), (-0.4, -3.9), (1.7, -2.6), (3.0, -3.6)):
            k.add(TANK_HI, box(x - 0.42, x + 0.42, y - 0.09, y + 0.09, z - 0.05, z - 0.02))
        spots = ((-3.1, -3.5), (-2.45, -3.0), (-2.2, -3.85), (-1.5, -3.3), (-1.0, -2.6), (-0.7, -3.35), (0.1, -2.9), (0.55, -3.6), (1.1, -3.15), (1.7, -3.8), (2.2, -3.1), (2.75, -2.65), (3.1, -3.15))
        for i, (x, y) in enumerate(spots):
            m, s = (FISH_DK if i in (4, 9) else FISH), (-1) ** i
            k.add(m, _blob_geo(x, y, z, 0.27, 0.16, 0.06, i, 0.0), box(*sorted((x + s * 0.20, x + s * 0.40)), y - 0.13, y + 0.13, z - 0.03, z + 0.03))
        for i, x in enumerate((-1.8, 0.0, 1.8)):              # 金魚の袋（水と赤い点）
            k.add(TANK_HI, _blob_geo(x, YF - 0.05, 2.28, 0.26, 0.20, 0.34, i, 0.0))
            k.add(FISH, box(x - 0.13, x + 0.13, YF - 0.30, YF - 0.20, 2.10, 2.28))
        if k.behind:                                          # 作業台: 金魚の桶・重ねた椀、上に吊した袋
            k.add(CLOTH[1], box(-3.5, -0.9, -1.0, 0.05, LOW_Z, LOW_Z + 0.28))
            k.add(TANK, box(-3.3, -1.1, -0.82, -0.13, LOW_Z + 0.28, LOW_Z + 0.31))
            for i, (x, y) in enumerate(((-2.9, -0.55), (-2.2, -0.30), (-1.5, -0.58))):
                k.add(FISH, _blob_geo(x, y, LOW_Z + 0.34, 0.27, 0.16, 0.06, i, 0.0))
            for x, h in ((-0.2, 0.55), (3.1, 0.40)):
                k.add(CLOTH[1], cyl(x, -0.35, 0.24, LOW_Z, LOW_Z + h, 0.36, n=10))
            for i, x in enumerate((0.65, 1.50, 2.35)):
                k.add(TANK_HI, _blob_geo(x, -0.15, 1.98, 0.30, 0.24, 0.38, i, 0.0))
                k.add(FISH, box(x - 0.15, x + 0.15, 0.02, 0.14, 1.78, 1.98))


def candy(k):
    """りんご飴とわたあめ: 白い段に刺した赤い飴、脇に吊した色の袋"""
    f = desk(k, PINK, CLOTH)
    with inner(k):
        k.add(CLOTH[1], W.slab([(-3.7, -3.95), (1.0, -3.95), (1.0, -2.8), (-3.7, -2.8)], f, 0, 0.10))
        for j in range(2):
            for i in range(6):
                x, y = -3.35 + 0.78 * i + 0.3 * j, -3.70 + 0.60 * j
                z = f(0, y) + 0.34 + 0.12 * j
                k.add(TRAY, box(x - 0.05, x + 0.05, y - 0.05, y + 0.05, z + 0.2, z + 0.55))
                k.add(APPLE, _blob_geo(x, y, z, 0.29, 0.29, 0.28, i, 0.0))
                k.add(APPLE_HI, _blob_geo(x - 0.10, y - 0.16, z + 0.13, 0.11, 0.11, 0.10, i, 0.0))
        for i, (x, z) in enumerate(((1.75, 1.62), (2.55, 1.66), (3.35, 1.62))):      # わたあめ
            k.add(TRAY, box(x - 0.06, x + 0.06, -3.55, -3.43, 1.0, 1.4))
            k.add(FLUFF[i], _blob_geo(x, -3.50, z + 0.12, 0.44, 0.40, 0.46, i + 3, 0.06))
        for i, x in enumerate((-WX - 0.12, WX + 0.12)):
            for j in range(2):
                k.add(FLUFF[(i + j) % 3], _blob_geo(x, -3.3 + 0.95 * j, 2.25, 0.34, 0.38, 0.44, i + j, 0.05))
        if k.behind:                                          # 作業台: りんご飴の段と、吊したわたあめの袋
            k.add(CLOTH[1], box(-3.5, 0.1, -0.95, 0.05, LOW_Z, LOW_Z + 0.12))
            for i in range(5):
                x = -3.10 + 0.70 * i
                k.add(APPLE, _blob_geo(x, -0.35, LOW_Z + 0.40, 0.29, 0.29, 0.28, i, 0.0))
                k.add(APPLE_HI, _blob_geo(x - 0.05, -0.18, LOW_Z + 0.55, 0.11, 0.11, 0.10, i, 0.0))
                k.add(TRAY, box(x - 0.05, x + 0.05, -0.40, -0.30, LOW_Z + 0.62, LOW_Z + 0.95))
            for i, x in enumerate((0.85, 1.80, 2.75)):
                k.add(FLUFF[i], _blob_geo(x, -0.15, 1.86, 0.42, 0.38, 0.48, i + 3, 0.05))


def stall(form, a, b, goods, lights):
    def build(k):
        k.behind = k.far[1] < 0                            # 裏が見える向き
        ground(k)
        frame(k, a, b, EAVE if form is roof_gable else 3.3)
        form(k, a, b)
        goods(k)
        bulbs(k, 2.52 if form is roof_gable else 2.50, lights)
    return build


# ---------------------------------------------------------------- やぐら
def _stage(k, r, z0, z1, n):
    """紅白の幕を巻いた四角い台。上に木の床と縁"""
    k.add(WOOD_DK, box(-r + 0.08, r - 0.08, -r + 0.08, r - 0.08, z0, z1 - 0.05))
    for s in "senw":
        cloth(k, s, r - 0.02, -r, r, z0 + 0.08, z1 - 0.10, (RED, CLOTH), n)
    k.add(WOOD_LT, box(-r - 0.18, r + 0.18, -r - 0.18, r + 0.18, z1 - 0.12, z1 + 0.06))
    if k.snow:
        k.add(SNOW, box(-r - 0.10, r + 0.10, -r - 0.10, r + 0.10, z1 + 0.06, z1 + 0.14))


def _rail(k, r, z, gap=0.0, h=0.62):
    """台の縁の手すり。gap は正面の階段の口の半分の幅"""
    for s in "senw":
        runs = ((-r, -gap), (gap, r)) if gap and s == "s" else ((-r, r),)
        for a, b in runs:
            k.add(RED[s == k.shade], fbox(s, r, a, b, z + h - 0.20, z + h, -0.18, 0))
            m = max(1, round((b - a) / 1.3))
            k.add(WOOD_LT, *(fbox(s, r, a + (b - a - 0.2) * i / m, a + (b - a - 0.2) * i / m + 0.2, z, z + h - 0.2, -0.18, 0) for i in range(m + 1)))


def _taiko(k, x, y, z, r=0.62, half=0.66):
    """台に載せた和太鼓（皮は正面と裏）"""
    ring = lambda q: [(x + q * math.cos(2 * math.pi * i / 16), z + 0.45 + r + q * math.sin(2 * math.pi * i / 16)) for i in range(16)]
    k.add(WOOD_DK, box(x - 0.55, x - 0.30, y - half, y + half, z, z + 0.62), box(x + 0.30, x + 0.55, y - half, y + half, z, z + 0.62))
    k.add(DRUM_BODY, ex_y(ring(r), y - half, y + half))
    for s in (-1, 1):
        k.add(IRON, ex_y(ring(r * 0.99), *sorted((y + s * half, y + s * (half + 0.05)))))
        k.add(DRUM_SKIN, ex_y(ring(r * 0.84), *sorted((y + s * half, y + s * (half + 0.10)))))


LOW, HIGH = (3.35, 0.0, 1.05), (2.05, 1.05, 2.05)


def _yagura(k):
    ground(k, False)
    _stage(k, *LOW, 9)
    _rail(k, LOW[0], LOW[2] + 0.06, 0.85)
    _stage(k, *HIGH, 5)
    for i in range(4):                                     # 正面の階段
        k.add(WOOD, box(-0.75, 0.75, -4.55 + 0.30 * i, -LOW[0], 0, LOW[2] * (i + 1) / 4.4))
        k.add(WOOD_LT, box(-0.75, 0.75, -4.58 + 0.30 * i, -4.40 + 0.30 * i, LOW[2] * (i + 1) / 4.4 - 0.05, LOW[2] * (i + 1) / 4.4 + 0.03))
    k.spills.append((0, 0, 5.2, 5.2, 13))


def yagura_roof(k):
    """a = 4 本柱と板葺きの方形の屋根、軒に提灯"""
    _yagura(k)
    z, r = HIGH[2], HIGH[0]
    _rail(k, r, z + 0.06, h=0.45)
    _taiko(k, 0, -0.90, z + 0.06, 0.72, 0.66)
    top, e, up = 5.45, 2.40, 1.25
    for x in (-1, 1):
        for y in (-1, 1):
            k.add(RED[1], box(x * (r - 0.2) - 0.15, x * (r - 0.2) + 0.15, y * (r - 0.2) - 0.15, y * (r - 0.2) + 0.15, z, top))
    for s, ring in (("s", [(-e, -e), (e, -e)]), ("e", [(e, -e), (e, e)]), ("n", [(e, e), (-e, e)]), ("w", [(-e, e), (-e, -e)])):
        f = lambda x, y, s=s: top + up * (e - (abs(y) if s in "sn" else abs(x))) / e
        for i in range(4):                                # 板の段
            a, b = i / 4, (i + 1) / 4
            q = [(ring[0][0] * (1 - a), ring[0][1] * (1 - a)), (ring[1][0] * (1 - a), ring[1][1] * (1 - a)), (ring[1][0] * (1 - b), ring[1][1] * (1 - b)), (ring[0][0] * (1 - b), ring[0][1] * (1 - b))]
            q = [(x + 1e-4 * j, y) for j, (x, y) in enumerate(q)]
            k.add(BARK_ROOF.main, W.slab(q, f, 0.0, 0.16 - 0.02 * (i % 2)))
            if k.snow:
                k.add(P.ROOF_SNOW[0], W.slab(q, f, 0.16, 0.28))
        k.add(RED[s == k.shade], fbox(s, e, -e, e, top - 0.14, top + 0.14, -0.06, 0.06))
    for sx in (-1, 1):                                     # 隅の棟と、頭の金の玉
        for sy in (-1, 1):
            if (sx, sy) != k.far:
                k.add(P.ROOF_SNOW[0] if k.snow else RED[1], W.beam((sx * e, sy * e, top), (0, 0, top + up), 0.24, 0.12, 0.34))
    k.add(YELLOW[1], cyl(0, 0, 0.30, top + up + 0.05, top + up + 0.25, n=10), _blob_geo(0, 0, top + up + 0.45, 0.30, 0.30, 0.30, 1, 0.0))
    for s in "senw":
        for i, u in enumerate((-1.70, -0.57, 0.57, 1.70)):
            x, y = {"s": (u, -e), "n": (u, e), "e": (e, u), "w": (-e, u)}[s]
            chochin(k, x * 0.98, y * 0.98, top - 0.56, 0.33)


def yagura_ropes(k):
    """b = 屋根なし。真ん中の柱の頭から四隅の柱へ、提灯の綱を張る"""
    _yagura(k)
    z, r = HIGH[2], HIGH[0]
    _rail(k, r, z + 0.06, h=0.45)
    _taiko(k, 0, -0.95, z + 0.06, 0.66, 0.66)
    top, low, c = 6.15, 2.70, 4.45
    k.add(RED[1], cyl(0, 0, 0.18, z, top + 0.35, n=10))
    k.add(SNOW if k.snow else YELLOW[1], _blob_geo(0, 0, top + 0.45, 0.28, 0.28, 0.28, 1, 0.0))
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.add(RED[1], box(sx * c - 0.14, sx * c + 0.14, sy * c - 0.14, sy * c + 0.14, 0, low + 0.25))
            k.add(WOOD_DK, box(sx * c - 0.28, sx * c + 0.28, sy * c - 0.28, sy * c + 0.28, 0, 0.22))
            at = lambda t: (sx * c * t, sy * c * t, top + (low - top) * t - 1.0 * math.sin(math.pi * t) * 0.55)
            for i in range(10):
                k.add(WOOD_DK, W.beam(at(i / 10), at((i + 1) / 10), 0.24, -0.11, 0.11))
            for i, t in enumerate((0.25, 0.50, 0.75)):
                x, y, h = at(t)
                chochin(k, x, y, h - 0.50, 0.36)


BUILDINGS = {"zz_fes_stall_grill_a": stall(roof_gable, RED, CLOTH, grill, (-2.7, -0.9, 0.9, 2.7)),
             "zz_fes_stall_grill_b": stall(roof_banner, RED, CLOTH, grill, (-2.7, -0.9, 0.9, 2.7)),
             "zz_fes_stall_goldfish": stall(roof_gable, BLUE, CLOTH, goldfish, (-2.7, -0.9, 0.9, 2.7)),
             "zz_fes_stall_candy": stall(roof_gable, YELLOW, CLOTH, candy, (-2.7, -0.9, 0.9, 2.7)),
             "zz_fes_yagura_a": yagura_roof, "zz_fes_yagura_b": yagura_ropes}
LANTERNS = {f"zz_fes_lantern_{k}{suffix}": (k, v) for k in "ab" for suffix, v in (("", "single"), ("_back", "back"), ("_front", "front"))}
NOBORI = {"zz_fes_nobori_a": "a", "zz_fes_nobori_b": "b"}


INSIDE = {False: 10, True: 11}              # 屋台の中の夜の明るさ（31 段。表の向き・裏の向き）。窓は 31。13・17 段では品物が黄色い帯に溶けた


def _night_only(day, most):
    """昼の色 day（n×3）が、光を重ねた後も同じ画面の色になる（奥の絵の色, 光の色, アルファ）。most 段から下へ、戻せる段を画素ごとに探す。
    混ぜ方は本体の colorpixcopy（station_canopy._under_glow と同じ式）。暗い画素は window_lit2、明るい画素は window_lit1 で濃くできる"""
    want = day.astype(int) >> 3
    under, light, level = day.copy(), np.zeros_like(day), np.zeros(len(day), int)
    fine, d = np.array((1, 2, 1)), np.arange(32)
    for n in range(most, 0, -1):
        if n % 8 == 0:                                   # 8・16・24 段は本体の計算が粗い
            continue
        for tone in ("window_lit2", "window_lit1"):
            rgb = core.SPECIAL[tone][0]
            pick, ok = np.zeros_like(want), level == 0
            for c in range(3):
                shown = d * fine[c] + (((rgb[c] >> (3, 2, 3)[c]) - d * fine[c]) * n >> 5)
                gap = abs(shown[None, :] - np.arange(32)[:, None] * fine[c])
                pick[:, c] = gap.argmin(1)[want[:, c]]
                ok &= gap.min(1)[want[:, c]] < fine[c]
            under[ok], light[ok], level[ok] = pick[ok] * 8, rgb, n
    return under, light, np.where(level > 0, 255 - 8 * (31 - level), 0).astype(np.uint8)


def light_inside(name):
    """屋台の中の品物と台を、昼の色のまま夜だけ明るくする。中の物を LIT で描いたもう 1 枚のシートから、その画素を知る"""
    global MASK
    tmp = name + "_mask"
    shrine.KINDS[tmp], shrine.LOOKS[tmp] = BUILDINGS[name], shrine.LOOK
    MASK = True
    try:
        shrine.sheet(tmp, tmp)
    finally:
        MASK = False
    lit = core.SPECIAL["window_dark"][0]
    mask = C.load_rgba8(R.sheet_path(tmp + ".png"))
    os.remove(R.sheet_path(tmp + ".png"))
    out = C.load_rgba8(R.sheet_path(name + ".png")).copy()
    special = np.array([c for cs in core.SPECIAL.values() for c in cs])
    for row in (0, 1):
        for q in range(4):
            x = slice(q * N, (q + 1) * N)
            back, front = out[row * N:(row + 1) * N, x], out[(2 + row) * N:(3 + row) * N, x]
            at = (mask[row * N:(row + 1) * N, x, :3] == lit).all(-1) & (back[..., 3] == 255) & ~(back[..., None, :3] == special).all(-1).any(-1)
            under, light, alpha = _night_only(back[at][:, :3], INSIDE[q >= 2])
            back[at, :3] = under
            front[at] = np.where(alpha[:, None] > 0, np.column_stack([light, alpha]), (*core.TRANSPARENT, 0)).astype(np.uint8)
    C.save_rgba(R.sheet_path(name + ".png"), out)


def building_sheet(name):
    shrine.KINDS[name], shrine.LOOKS[name] = BUILDINGS[name], shrine.LOOK
    shrine.sheet(name, name)
    if "stall" in name:
        light_inside(name)


SHEETS = {**{n: (lambda n=n: building_sheet(n)) for n in BUILDINGS}, **{n: (lambda n=n, q=q: lantern_sheet(n, *q)) for n, q in LANTERNS.items()},
          **{n: (lambda n=n, q=q: nobori_sheet(n, q)) for n, q in NOBORI.items()}}

if __name__ == "__main__":
    import sheetlib.sheetlib as _s
    _s.SRC = os.path.join(AMI, "work", "2279", "sample")
    os.makedirs(_s.SRC, exist_ok=True)
    os.makedirs(_s.WORK, exist_ok=True)
    R.skip_placeholder_icons()
    R.run_targets(SHEETS, sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(SHEETS))
