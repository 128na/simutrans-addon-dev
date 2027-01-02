"""盆踊りのやぐら（#2285）の形。1×1 の名所の建物で、正面（階段）は -y。

紅白の幕を巻いた低い 2 段の舞台に、4 本の柱と板葺きの方形の屋根、軒に赤白の提灯、上の段の真ん中に太鼓。字は書かない。
太鼓は上の段の真ん中に置く。正面寄りに置くと、裏から見る向き（2・3）で手前の軒に隠れる。屋根は、軒の提灯の下に太鼓の全体が見える高さにする。
提灯は、描いた後に画素で塗る（色は festival_lantern.py の PAL。軒が小さいので大きさだけ 5×7px に縮める）。手前の 2 辺だけに塗る。奥の 2 辺の提灯は、屋根と手前の提灯に隠れる。
夜に灯るのは提灯と足元の光。太鼓と上の段の床は、手前の絵の半透明の光で夜だけ明るくする（昼の色は変わらない）。
座標と描く流れは wa_parts.py・shrine.py と同じ（タイル 1 辺 10、z は上）。
"""
import math
import os

import numpy as np
import sheetlib as R
import shrine
import wa_parts
from festival_lantern import PAL
from festival_paint import KX, KY, KZ, N, Canvas
from koban import lifted
from mathutils import Vector
from sheetlib import cells as C
from sheetlib import core
from sheetlib import depot as D
from sheetlib import station_parts as P
from sheetlib.depot_model import SNOW_OPEN, box, cyl, fbox, flat
from sheetlib.vegetation import _blob_geo
from shrine_parts import BARK_ROOF, GRAVEL, SNOW, WOOD, WOOD_DK, WOOD_LT

RED = (lifted("fy_red", (0.72, 0.045, 0.030), 0.10, 0.85), lifted("fy_red_sh", (0.91, 0.066, 0.048), 0.24, 0.85))          # (日なた, 日陰)
CLOTH = (lifted("fy_cloth", (0.86, 0.84, 0.78), 0.10, 0.85), lifted("fy_cloth_sh", (0.95, 0.95, 0.95), 0.24, 0.85))
GOLD = lifted("fy_gold", (0.95, 0.62, 0.055), 0.24, 0.6)
DRUM = lifted("fy_drum", (0.38, 0.120, 0.045), 0.22, 0.5)       # 胴: 赤みの欅。屋根の陰で沈まないように光らせる
RIM = lifted("fy_rim", (0.060, 0.045, 0.040), 0.05, 0.6)        # 皮の縁の鋲
SKIN = lifted("fy_skin", (0.92, 0.82, 0.62), 0.34, 0.8)         # 皮

BOARD_EDGE = lifted("fy_board_edge", (0.36, 0.235, 0.145), 0.05, 0.9)      # 屋根の板の段の縁

LOW, HIGH = (3.35, 0.0, 1.05), (2.05, 1.05, 2.05)     # 舞台の下の段・上の段の (半分の幅, 下, 上)
EAVE, TOP, RISE = 2.25, 6.50, 1.15                   # 屋根の軒の半分の幅・軒の高さ・軒から頂まで
POST, POST_W = 1.82, 0.13                            # 柱の位置と、太さの半分
DRUM_R, DRUM_HALF = 0.88, 0.92                       # 太鼓の胴の半径（ふくらみの所）と、長さの半分
LANTERNS = (-1.80, -0.60, 0.60, 1.80)                # 1 辺の提灯の位置。角をまたいでも 7.7px おきに並ぶ
# 夜に明るくする物: 印の特殊色（マスクの絵だけで使う）→ (重ねる光の色の候補, 31 段の明るさ)。皮は明るいので light_white でないと昼の色に戻せない。床を胴と同じ段にすると、太鼓が床に溶ける
GLOW = {"light_blue": (("light_white",), 15), "light_green": (("window_lit2", "window_lit1"), 9), "window_dark": (("window_lit2", "window_lit1"), 5)}
MARKS = {n: flat("fy_mark_" + n, (0.5, 0.5, 0.5), 0.8, n) for n in GLOW}
# festival_lantern の WHITE_LANTERN・RED_LANTERN を 5×7px に縮めた形（記号と色は同じ）。W・o を広く使うと、昼に青紫がかる
WHITE_SMALL = [".kkk.", ".rrr.", "eGWGe", "eGWGe", "eGGGe", ".rrr.", ".kkk."]
RED_SMALL = [".kkk.", ".RRR.", "doRRd", "doRRd", "dRRRd", ".rrr.", ".kkk."]

_mask = False                                        # True の間は、夜に明るくする物を印の色で描く（その画素を知るため）


def _in(k, mat, *geos):
    """屋根の下の、夜に提灯で明るくなる物"""
    k.add(MARKS["light_blue" if mat is SKIN else "light_green" if mat in (DRUM, RIM) else "window_dark"] if _mask else mat, *geos)


def _stage(k, r, z0, z1, n, floor):
    """紅白の幕を巻いた四角い台。上に木の床と縁"""
    k.add(WOOD_DK, box(-r + 0.08, r - 0.08, -r + 0.08, r - 0.08, z0, z1 - 0.05))
    w = 2 * r / n
    for s in "senw":
        for i in range(n):
            k.add((RED, CLOTH)[i % 2][s == k.shade], fbox(s, r - 0.02, -r + w * i, -r + w * (i + 1), z0 + 0.08, z1 - 0.10, 0, 0.07))
    floor(k, WOOD_LT, box(-r - 0.18, r + 0.18, -r - 0.18, r + 0.18, z1 - 0.12, z1 + 0.06))
    if k.snow:
        floor(k, SNOW, box(-r - 0.10, r + 0.10, -r - 0.10, r + 0.10, z1 + 0.06, z1 + 0.14))


def _rail(k, r, z, gap, h):
    """台の縁の手すり。gap は正面の階段の口の半分の幅"""
    for s in "senw":
        for a, b in ((-r, -gap), (gap, r)) if gap and s == "s" else ((-r, r),):
            k.add(RED[s == k.shade], fbox(s, r, a, b, z + h - 0.20, z + h, -0.18, 0))
            m = max(1, round((b - a) / 1.3))
            k.add(WOOD_LT, *(fbox(s, r, a + (b - a - 0.2) * i / m, a + (b - a - 0.2) * i / m + 0.2, z, z + h - 0.2, -0.18, 0) for i in range(m + 1)))


def _stairs(k):
    for i in range(4):
        y, z = -4.55 + 0.30 * i, LOW[2] * (i + 1) / 4.4
        k.add(WOOD, box(-0.75, 0.75, y, -LOW[0], 0, z))
        k.add(WOOD_LT, box(-0.75, 0.75, y - 0.03, y + 0.15, z - 0.05, z + 0.03))


def _taiko(k, z):
    """長胴の太鼓: 中ほどのふくらんだ胴、両端の皮と鋲の縁、木の台。皮は正面と裏（±y）へ向ける（4 向きのどれでも皮と胴が見える）。z は床の高さ"""
    r, h = DRUM_R, DRUM_HALF
    mid = z + 0.22 + r
    at = lambda v: Vector((v[1], v[2] - mid, mid + v[0]))
    for u in (-0.52, 0.52):                               # 胴を受ける 2 本の枕と、つなぐ桟
        _in(k, WOOD_LT, box(-0.78, 0.78, u - 0.14, u + 0.14, z, z + 0.34))
    for v in (-0.70, 0.70):
        _in(k, WOOD_DK, box(v - 0.12, v + 0.12, -0.66, 0.66, z, z + 0.56))

    def ring(mat, r0, r1, a, b):
        vs, fs = cyl(0, 0, r0, mid + a, mid + b, r1, n=20)
        _in(k, mat, ([at(v) for v in vs], fs))
    prof = lambda t: r * (1 - 0.17 * t * t)
    ts = (-1, -0.6, -0.2, 0.2, 0.6, 1)
    for a, b in zip(ts, ts[1:]):
        ring(DRUM, prof(a), prof(b), a * h, b * h)
    e = prof(1)
    for s in (-1, 1):
        a, b = sorted((s * (h - 0.13), s * (h + 0.03)))
        ring(RIM, e + 0.05, e + 0.05, a, b)
        a, b = sorted((s * h, s * (h + 0.07)))
        ring(SKIN, e - 0.07, e - 0.07, a, b)


def _roof(k):
    """4 本の柱と、板葺きの方形の屋根。頂に金の玉"""
    e, w = EAVE, POST_W
    for x in (-POST, POST):
        for y in (-POST, POST):
            k.add(RED[1], box(x - w, x + w, y - w, y + w, HIGH[2], TOP))
    for s, (p, q) in {"s": ((-1, -1), (1, -1)), "e": ((1, -1), (1, 1)), "n": ((1, 1), (-1, 1)), "w": ((-1, 1), (-1, -1))}.items():
        f = lambda x, y, s=s: TOP + RISE * (e - (abs(y) if s in "sn" else abs(x))) / e
        for i in range(4):                                # 板の段
            a, b = e * (1 - i / 4), e * (1 - (i + 1) / 4)
            quad = [(p[0] * a, p[1] * a), (q[0] * a, q[1] * a), (q[0] * b, q[1] * b), (p[0] * b, p[1] * b)]
            quad = [(x + 1e-4 * j, y) for j, (x, y) in enumerate(quad)]
            k.add(BARK_ROOF.main, wa_parts.slab(quad, f, 0.0, 0.16 - 0.02 * (i % 2)))
            if k.snow:
                k.add(P.ROOF_SNOW[0], wa_parts.slab(quad, f, 0.16, 0.28))
            elif i:
                c = a - 0.11
                k.add(BOARD_EDGE, wa_parts.slab([(p[0] * a, p[1] * a), (q[0] * a, q[1] * a), (q[0] * c, q[1] * c), (p[0] * c, p[1] * c)], f, 0.10, 0.21))
        k.add(RED[s == k.shade], fbox(s, e, -e, e, TOP - 0.14, TOP + 0.14, -0.06, 0.06))
    for sx in (-1, 1):                                     # 隅の棟。いちばん奥は、屋根の上に角のように突き出るので付けない
        for sy in (-1, 1):
            if (sx, sy) != k.far:
                k.add(P.ROOF_SNOW[0] if k.snow else RED[1], wa_parts.beam((sx * e, sy * e, TOP), (0, 0, TOP + RISE), 0.24, 0.12, 0.34))
    z = TOP + RISE
    k.add(GOLD, cyl(0, 0, 0.30, z + 0.05, z + 0.25, n=10), _blob_geo(0, 0, z + 0.45, 0.30, 0.30, 0.30, 1, 0.0))


def yagura(k):
    k.ground(SNOW_OPEN if k.snow else GRAVEL, box(-5, 5, -5, 5, -0.13, -0.01))
    _stage(k, *LOW, 9, lambda k, *a: k.add(*a))
    _rail(k, LOW[0], LOW[2] + 0.06, 0.85, 0.62)
    _stage(k, *HIGH, 5, _in)
    _rail(k, HIGH[0], HIGH[2] + 0.06, 0, 0.45)
    _stairs(k)
    _taiko(k, HIGH[2] + 0.06)
    _roof(k)
    k.spills.append((0, 0, 5.2, 5.2, 13))


def _night_only(day, tones, most):
    """昼の色 day（n×3）が、光を重ねた後も同じ画面の色になる（奥の絵の色, 光の色, アルファ）。most 段から下へ、戻せる段を画素ごとに探す。
    混ぜ方は本体の colorpixcopy（station_canopy._under_glow と同じ式）。tones は光の色の候補。暗い画素は window_lit2、明るい画素は window_lit1 で濃くできる"""
    want = day.astype(int) >> 3
    under, light, level = day.copy(), np.zeros_like(day), np.zeros(len(day), int)
    fine, d = np.array((1, 2, 1)), np.arange(32)
    for n in range(most, 0, -1):
        if n % 8 == 0:                                   # 8・16・24 段は本体の計算が粗い
            continue
        for tone in tones:
            rgb = core.SPECIAL[tone][0]
            pick, ok = np.zeros_like(want), level == 0
            for c in range(3):
                shown = d * fine[c] + (((rgb[c] >> (3, 2, 3)[c]) - d * fine[c]) * n >> 5)
                gap = abs(shown[None, :] - np.arange(32)[:, None] * fine[c])
                pick[:, c] = gap.argmin(1)[want[:, c]]
                ok &= gap.min(1)[want[:, c]] < fine[c]
            under[ok], light[ok], level[ok] = pick[ok] * 8, rgb, n
    return under, light, np.where(level > 0, 255 - 8 * (31 - level), 0).astype(np.uint8)


def _light_inside(back, front, mask):
    """mask で印の付いた画素（太鼓と床）を、昼の色のまま夜だけ明るくする"""
    for name, (tones, most) in GLOW.items():
        at = (mask[..., :3] == core.SPECIAL[name][0]).all(-1) & (mask[..., 3] == 255) & (back[..., 3] == 255)
        under, light, alpha = _night_only(back[at][:, :3], tones, most)
        back[at, :3] = under
        front[at] = np.where(alpha[:, None] > 0, np.column_stack([light, alpha]), (*core.TRANSPARENT, 0)).astype(np.uint8)


def _hang(back, front, layout):
    """手前に見える 2 辺の軒に提灯を塗る。赤と白を交互に、角をまたいでも続ける"""
    cv, cy = Canvas(PAL), C.GROUND_CY + D.BUILDING_DROP
    e = EAVE + 0.06
    spots = [(u, -e) for u in LANTERNS] + [(e, u) for u in LANTERNS]         # 画面の左から右へ（世界の南の辺・東の辺）
    for i, (x, y) in enumerate(spots):
        cv.stamp(math.floor(N / 2 + (x + y) * KX), math.floor(cy + (x - y) * KY - (TOP - 0.10) * KZ), RED_SMALL if (i + layout) % 2 else WHITE_SMALL)
    pic = cv.done()
    on = pic[..., 3] > 0
    back[on], front[on] = pic[on], (*core.TRANSPARENT, 0)


def sheet(name):
    """シート name を描く。行 = 夏の奥・雪の奥・夏の手前の光・雪の手前の光、列 = 向き（正面が南・東・北・西）"""
    global _mask
    tmp = name + "_mask"
    for n in (name, tmp):
        shrine.KINDS[n], shrine.LOOKS[n] = yagura, shrine.LOOK
    try:
        shrine.sheet(name, name)
        _mask = True
        shrine.sheet(tmp, tmp)
    finally:
        _mask = False
        for n in (name, tmp):
            del shrine.KINDS[n], shrine.LOOKS[n]
    mask = C.load_rgba8(R.sheet_path(tmp + ".png"))
    os.remove(R.sheet_path(tmp + ".png"))
    out = C.load_rgba8(R.sheet_path(name + ".png")).copy()
    for row in (0, 1):
        for q in range(wa_parts.LAYOUTS):
            x = slice(q * N, (q + 1) * N)
            back, front = out[row * N:(row + 1) * N, x], out[(2 + row) * N:(3 + row) * N, x]
            if not back[..., 3].any():                    # LAYOUT・ONLY で描かなかった向き
                continue
            _light_inside(back, front, mask[row * N:(row + 1) * N, x])
            _hang(back, front, q)
    C.save_rgba(R.sheet_path(name + ".png"), out)
