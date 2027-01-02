"""盆踊りのやぐら（#2285）の形。1×1 の名所の建物で、正面（階段）は -y。

紅白の幕を巻いた低い 2 段の舞台に、4 本の柱と板葺きの方形の屋根、軒に赤白の提灯、上の段の真ん中に太鼓。字は書かない。
太鼓は上の段の真ん中に置く。正面寄りに置くと、裏から見る向き（2・3）で手前の軒に隠れる。屋根は、軒の提灯の下に太鼓の全体が見える高さにする。
提灯は、描いた後に画素で塗る（色は festival_lantern.py の PAL。軒が小さいので大きさだけ 5×7px に縮める）。手前の 2 辺だけに塗る。奥の 2 辺の提灯は、屋根と手前の提灯に隠れる。
夜に灯るのは提灯と足元の光。屋根の下の物（太鼓・上の段の床と手すり・紅白の幕・柱の内側）は、手前の絵の半透明の光で夜だけ明るくする（festival_stall.py の _put_night。昼の色は等倍で 1 段ほどのずれに収まる。1/2・1/4 の縮小では、色の粒が少し出る）。屋根の上は暗いまま。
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
from festival_stall import LIGHTS, _put_night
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
# 夜に明るくする物 → (印の特殊色〔マスクの絵だけで使う〕, 夜に見せる明るさ〔昼の何倍か。照らさない物は約 0.32〕)
GLOW = {"skin": ("light_blue", 0.82), "drum": ("light_green", 0.95), "floor": ("window_dark", 0.56), "curtain_high": ("light_red", 0.76),
        "curtain_low": ("light_yellow", 0.50), "post": ("light_purple", 0.72), "rail": ("window_light", 0.58)}
POWER = 1.0                                          # 灯り全体の強さ（GLOW の明るさに掛ける）
TINT, VIVID = (1.0, 1.0, 0.80), 1.25                 # 提灯の光の色と、照らされた物の色の濃さ。緑を下げると、日陰の皮が昼に桃色へ寄る
TONES = {"drum": ("window_lit1", "window_lit2")}     # 使う光を絞る物（ほかは全部から選ぶ）。胴は、赤の光も選ばせると赤と茶のまだらになる
MARKS = {part: flat("fy_mark_" + part, (0.5, 0.5, 0.5), 0.8, tone) for part, (tone, _) in GLOW.items()}
# festival_lantern の WHITE_LANTERN・RED_LANTERN を 5×7px に縮めた形（記号と色は同じ）。W・o を広く使うと、昼に青紫がかる
WHITE_SMALL = [".kkk.", ".rrr.", "eGWGe", "eGWGe", "eGGGe", ".rrr.", ".kkk."]
RED_SMALL = [".kkk.", ".RRR.", "doRRd", "doRRd", "dRRRd", ".rrr.", ".kkk."]

_mask = False                                        # True の間は、夜に明るくする物を印の色で描く（その画素を知るため）


def _in(k, part, mat, *geos):
    """屋根の下の、夜に提灯で明るくなる物。part は GLOW の名前（None なら暗いまま）"""
    k.add(MARKS[part] if _mask and part else mat, *geos)


def _stage(k, r, z0, z1, n, curtain, floor):
    """紅白の幕を巻いた四角い台。上に木の床と縁。curtain・floor は GLOW の名前"""
    k.add(WOOD_DK, box(-r + 0.08, r - 0.08, -r + 0.08, r - 0.08, z0, z1 - 0.05))
    w = 2 * r / n
    for s in "senw":
        for i in range(n):
            _in(k, curtain, (RED, CLOTH)[i % 2][s == k.shade], fbox(s, r - 0.02, -r + w * i, -r + w * (i + 1), z0 + 0.08, z1 - 0.10, 0, 0.07))
    _in(k, floor, WOOD_LT, box(-r - 0.18, r + 0.18, -r - 0.18, r + 0.18, z1 - 0.12, z1 + 0.06))
    if k.snow:
        _in(k, floor, SNOW, box(-r - 0.10, r + 0.10, -r - 0.10, r + 0.10, z1 + 0.06, z1 + 0.14))


def _rail(k, r, z, gap, h, part=None):
    """台の縁の手すり。gap は正面の階段の口の半分の幅。part は GLOW の名前"""
    for s in "senw":
        for a, b in ((-r, -gap), (gap, r)) if gap and s == "s" else ((-r, r),):
            _in(k, part, RED[s == k.shade], fbox(s, r, a, b, z + h - 0.20, z + h, -0.18, 0))
            m = max(1, round((b - a) / 1.3))
            _in(k, part, WOOD_LT, *(fbox(s, r, a + (b - a - 0.2) * i / m, a + (b - a - 0.2) * i / m + 0.2, z, z + h - 0.2, -0.18, 0) for i in range(m + 1)))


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
        _in(k, "floor", WOOD_LT, box(-0.78, 0.78, u - 0.14, u + 0.14, z, z + 0.34))
    for v in (-0.70, 0.70):
        _in(k, "floor", WOOD_DK, box(v - 0.12, v + 0.12, -0.66, 0.66, z, z + 0.56))

    def ring(mat, r0, r1, a, b):
        vs, fs = cyl(0, 0, r0, mid + a, mid + b, r1, n=20)
        _in(k, "skin" if mat is SKIN else "drum", mat, ([at(v) for v in vs], fs))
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
            if _mask:                                     # 太鼓の側を向いた 2 面だけに印を付ける
                a, b = math.copysign(w, x), math.copysign(w, y)
                k.add(MARKS["post"], box(*sorted((x - a, x - a * 1.1)), y - w, y + w, HIGH[2], TOP), box(x - w, x + w, *sorted((y - b, y - b * 1.1)), HIGH[2], TOP))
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
    _stage(k, *LOW, 9, "curtain_low", None)
    _rail(k, LOW[0], LOW[2] + 0.06, 0.85, 0.62)
    _stage(k, *HIGH, 5, "curtain_high", "floor")
    _rail(k, HIGH[0], HIGH[2] + 0.06, 0, 0.45, "rail")
    _stairs(k)
    _taiko(k, HIGH[2] + 0.06)
    _roof(k)
    k.spills.append((0, 0, 5.2, 5.2, 13))


def _parts(mask):
    """マスクの絵の画素ごとの、GLOW の番号（印が無ければ -1）。印の面どうしの境に出る別の特殊色の点は、まわり 8 画素に多い印にする"""
    is_tone = lambda tone: (mask[..., :3] == core.SPECIAL[tone][0]).all(-1) & (mask[..., 3] == 255)
    part = np.full(mask.shape[:2], -1)
    for i, (tone, _) in enumerate(GLOW.values()):
        part[is_tone(tone)] = i
    stray = np.any([is_tone(tone) for tone in LIGHTS], axis=0) & (part < 0)
    near = np.array([sum(np.roll(part == i, (dy, dx), (0, 1)).astype(int) for dy in (-1, 0, 1) for dx in (-1, 0, 1)) for i in range(len(GLOW))])
    return np.where(stray & (near.max(0) > 0), near.argmax(0), part)


def _light_inside(back, front, mask):
    """屋根の下の物を、昼の色のまま夜だけ明るくする"""
    part = _parts(mask)
    for i, (name, (_, gain)) in enumerate(GLOW.items()):
        at = (part == i) & (back[..., 3] == 255)
        _put_night(back, front, at, back[at][:, :3], (TONES.get(name, tuple(LIGHTS)), gain * POWER, TINT, VIVID))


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
