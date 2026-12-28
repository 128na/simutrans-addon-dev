"""土蔵（#1788）の形。1×1 の名所の建物で、升の真ん中に 1 棟だけ建つ。正面は -y。特定の蔵の写しにせず、家紋・屋号は描かない。

    namako = 腰が海鼠壁（町・豪農の蔵）    yakisugi = 腰が焼杉の縦板（農家の蔵）
壁の厚みは、窓と戸口の縁を外へ出し、奥の暗い面との段で見せる。敷地は建物のまわりだけで、残りは本体の地面が見える。
人のいない蔵なので夜の明かりは無く、足元の光の行は空のまま（シートの並びは町家と同じ）。
座標・材質・描く流れとシートの並びは wa_parts.py（1 マス = 10）、仕上げは shrine.py と同じ。寸法は世界の単位だけで書く（画素の値は無い）。
"""
import math
import random

import sheetlib as R
import shrine
import wa_materials
import wa_parts
from sheetlib import depot_model as M
from sheetlib import station_house as H
from sheetlib import station_parts as P
from sheetlib.depot_model import box, ex_x, fbox, flat, fpoly, mottled

HX, HY = 1.75, 1.4                 # 壁の半分の幅（棟の向き）と奥行き。約 9.2×7.4m（実物の目安 6×5m より大きい。町家も目安より高く、窓と海鼠壁の格子に画素が要るため）
SLOPE = 0.60                       # 屋根の勾配（町家は 0.28〜0.45）
TOP = 3.62                         # 屋根の面の頂点。棟の瓦の上の端は +0.40 で 4.02 = 約 10.6m。これより高いと、狭い平面のせいで塔に見える
ZW = TOP - HY * SLOPE              # 壁の線での屋根の下の高さ
OUT, SIDE = 0.44, 0.38             # 軒の出・妻の側の屋根の出
WAIST = {"namako": 1.26, "yakisugi": 1.08}      # 腰壁の上の端。海鼠壁は瓦を 2 段以上見せるため高くする
DOOR = 1.14                        # 戸口の上の端
BAND = 0.70                        # 鉢巻の下の端（屋根の下から測る）。軒の出に隠れる分を除いて、画面で 1〜2px 見える
STEP, RIB = 0.625, 0.30            # 瓦の筋の間隔と幅


def _pair(name, rgb, shade, emit):
    a, b = flat(name, rgb, 0.8), flat(name + "_shade", shade, 0.8)
    P.EMIT[b] = emit
    return a, b


TILE = _pair("dz_namako", (0.100, 0.108, 0.122), (0.125, 0.135, 0.152), 0.06)            # 海鼠壁の瓦
JOINT = _pair("dz_joint", (0.50, 0.475, 0.41), (0.62, 0.59, 0.50), 0.08)                 # 海鼠壁の目地。壁より暗くする（壁と同じ白では、瓦が抜けた柵に見える）
LEAF = _pair("dz_leaf", (0.88, 0.84, 0.73), (1.0, 0.95, 0.80), 0.12)                     # 開いた扉と縁。壁よりわずかに明るい漆喰
YAKI = _pair("dz_yaki", (0.050, 0.034, 0.026), (0.066, 0.045, 0.034), 0.06)              # 焼杉の板
YAKI_RIB = _pair("dz_yaki_rib", (0.125, 0.088, 0.066), (0.150, 0.106, 0.080), 0.06)      # 板の継ぎ目の押し縁
HOLE = flat("dz_hole", (0.030, 0.028, 0.028), 0.9)                                       # 窓と戸口の奥
EDGE = _pair("dz_edge", (0.25, 0.235, 0.205), (0.17, 0.16, 0.135), 0.02)                  # 扉・窓の段の影
LINE = _pair("dz_line", (0.34, 0.315, 0.265), (0.30, 0.28, 0.235), 0.04)                  # 鉢巻の下の影
STAIN = _pair("dz_stain", (0.63, 0.585, 0.475), (0.79, 0.73, 0.585), 0.09)               # 腰の上の雨だれ
DOOR_WOOD = flat("dz_door", (0.155, 0.088, 0.048), 0.85)
YARD = mottled("dz_yard", (0.36, 0.315, 0.245), 0.06, 2.2, 0.08)                         # 町家の軒下の土と同じ色


def faces(k):
    """面の表 {側: (中心からの距離, u0, u1)}"""
    return {"s": (HY, -HX, HX), "n": (HY, -HX, HX), "e": (HX, -HY, HY), "w": (HX, -HY, HY)}


def yard(k, seed):
    """建物のまわりだけの土。縁を不ぞろいにし、厚みを出さない（板の側面が暗い線で出ると、草地から浮く）"""
    n, ring = 48, []
    for i in range(n):
        t = 2 * math.pi * i / n
        c, s = math.cos(t), math.sin(t)
        q = (abs(c) ** 4 + abs(s) ** 4) ** -0.25                 # 角の丸い四角
        w = 1 + 0.035 * math.sin(3 * t + seed) + 0.030 * math.sin(7 * t + 2 * seed) + 0.022 * math.sin(13 * t + seed)
        ring.append((c * q * (HX + 0.75) * w, s * q * (HY + 0.75) * w - 0.15))
    k.ground(M.SNOW_OPEN if k.snow else YARD, M._prism([(x, y, -0.03) for x, y in ring], [(x, y, 0.0) for x, y in ring]))


def body(k, seed, waist):
    """白い漆喰の壁・妻の壁・軒下の鉢巻（壁より厚い帯と、その下の影の線）・腰の上の雨だれ・土台の石"""
    wall = wa_parts.CREAM
    k.add(wall[0], box(-HX, HX, -HY, HY, 0, ZW))
    rnd = random.Random(seed)
    for s, (p, a, b) in faces(k).items():
        i = s == k.shade
        mat = wall[i]
        if i:
            k.add(mat, fbox(s, p, a, b, 0, ZW, 0, 0.03))
        if s in "ew":
            sg = 1 if s == "e" else -1
            k.add(mat, ex_x([(-HY, ZW - 0.02), (HY, ZW - 0.02), (0, TOP - 0.02)], *sorted((sg * (HX - 0.12), sg * (HX + 0.03)))))
            for y in (-1, 1):                                    # 妻の鉢巻は屋根の縁に沿う
                for m, lo, hi, d in ((mat, BAND - 0.12, 0, 0.16), (LINE[i], BAND + 0.02, BAND - 0.12, 0.05)):
                    k.add(m, ex_x([(y * HY, ZW - lo), (0, TOP - lo), (0, TOP - hi), (y * HY, ZW - hi)], *sorted((sg * HX, sg * (HX + d)))))
        else:
            k.add(mat, fbox(s, p, a, b, ZW - BAND, ZW, 0, 0.16))
            k.add(LINE[i], fbox(s, p, a, b, ZW - BAND - 0.10, ZW - BAND, 0, 0.05))
        n = 5 if s in "sn" else 4
        for j in range(n):                                       # 雨だれは腰の水切りの上だけ。幅 1px、長さは不ぞろい
            u = a + (b - a) * (j + rnd.uniform(0.25, 0.75)) / n
            if abs(u) < 1.0:                                     # 窓の下は空ける（扉の影の線と紛れる）
                continue
            k.add(STAIN[i], fbox(s, p, u - 0.09, u + 0.09, waist, waist + rnd.uniform(0.22, 0.46), 0, 0.04))
        k.add(H.STONE, fbox(s, p, a - 0.12, b + 0.12, 0, 0.20, 0, 0.13))


def roof(k):
    """急な切妻の瓦屋根。妻の縁は白い漆喰で塗り込める"""
    x, y = HX + SIDE, HY + OUT
    f = lambda _, v: TOP - abs(v) * SLOPE
    for sg in (-1, 1):
        k.plane([(-x, sg * y), (x, sg * y), (x, 0), (-x, 0)], f, 1, STEP, RIB, STEP / 2, sg != k.far[1])
        z = f(0, y)
        k.add(wa_parts.CREAM[k.shade == ("n" if sg > 0 else "s")], box(-x, x, *sorted((sg * y, sg * (y - 0.16))), z - 0.14, z + 0.03))
        for e in (-1, 1):
            side = "e" if e > 0 else "w"
            k.add(wa_parts.CREAM[side == k.shade], ex_x([(sg * y, z - 0.26), (0, TOP - 0.26), (0, TOP + 0.02), (sg * y, z + 0.02)], *sorted((e * (x - 0.12), e * (x + 0.04)))))
            k.ridge((e * (x - 0.14), sg * y, z), (e * (x - 0.14), 0, TOP), big=False)
    k.ridge((-x, 0, TOP - 0.08), (x, 0, TOP - 0.08), ends=False)
    for e in (-1, 1):                                            # 小さい鬼瓦。雪では上に雪を載せ、遠い側は置かない（棟の雪の上に点で浮く）
        if k.snow and e == k.far[0]:
            continue
        q = sorted((e * (x - 0.10), e * (x + 0.10)))
        k.add(k.roof[1], box(*q, -0.27, 0.27, TOP - 0.06, TOP + 0.48))
        if k.snow:
            k.add(P.SNOW, box(q[0] - 0.02, q[1] + 0.02, -0.29, 0.29, TOP + 0.32, TOP + 0.54))


def namako(k, s, p, a, b, z1):
    """海鼠壁: 暗い瓦の面に、細い斜め格子の目地。まっすぐの格子（芋目地）は、等倍で横の線だけが残って手すりに見えるので使わない"""
    i, z0 = s == k.shade, 0.20
    k.add(TILE[i], fbox(s, p, a, b, z0, z1, 0, 0.05))
    n = round((b - a) / 0.90)
    du, dz, w = (b - a) / n, z1 - z0, 0.046             # 菱形の幅・高さと、目地の半分の幅
    h = w * math.hypot(du, dz) / du                              # 目地の、縦に測った半分の幅
    for sg in (-1, 1):
        for j in range(-3, n + 4):
            u = a + du * j
            line = [(u, z0 - h), (u + 3 * du, z0 - h + 3 * dz), (u + 3 * du, z0 + h + 3 * dz), (u, z0 + h)]
            if sg < 0:
                line = [(a + b - q, z) for q, z in line]
            q = wa_parts.clip(wa_parts.clip(line, 0, a, b), 1, z0, z1)
            if len(q) >= 3:
                k.add(JOINT[i], fpoly(s, p, q, 0.03, 0.08))
    k.add(wa_parts.CREAM[i], fbox(s, p, a, b, z1, z1 + 0.10, 0, 0.09))


def yakisugi(k, s, p, a, b, z1):
    """焼杉の縦板と押し縁、上の水切り"""
    i = s == k.shade
    k.add(YAKI[i], fbox(s, p, a, b, 0.20, z1, 0, 0.06))
    n = round((b - a) / 0.58)
    k.add(YAKI_RIB[i], *(fbox(s, p, a + (b - a) * j / n - 0.10, a + (b - a) * j / n + 0.10, 0.20, z1, 0.02, 0.10) for j in range(1, n)))
    k.add(YAKI[i], fbox(s, p, a, b, z1, z1 + 0.14, 0, 0.14))


def window(k, s, u, z, h=0.56, w=0.56, leaf=0.42):
    """二階の窓: 奥の暗い面・厚い漆喰の縁・影の段・開いた観音開きの扉。白い壁の上なので、1px の影の線で縁と扉を分ける"""
    p, i = faces(k)[s][0], s == k.shade
    mat, a, b = LEAF[i], u - w / 2, u + w / 2
    t, g = 0.15, 0.12                                            # 縁の幅と、縁と扉のあいだの影の幅（影は細く薄くして、扉の外の影を主にする）
    o = t + g + leaf
    k.add(EDGE[i], fbox(s, p, a - o - 0.17, b + o + 0.17, z - 0.24, z + h + 0.04, 0, 0.04))
    k.add(HOLE, fbox(s, p, a, b, z, z + h, 0, 0.07))
    k.add(mat, fbox(s, p, a - t, b + t, z - 0.13, z, 0, 0.20), fbox(s, p, a - t, b + t, z + h, z + h + 0.12, 0, 0.18))
    for q, d in ((a, -1), (b, 1)):
        k.add(mat, fbox(s, p, *sorted((q, q + d * t)), z, z + h, 0, 0.16), fbox(s, p, *sorted((q + d * (t + g), q + d * o)), z - 0.08, z + h + 0.06, 0, 0.12))
    if k.snow:
        k.add(P.SNOW, fbox(s, p, a - t, b + t, z + h + 0.12, z + h + 0.19, 0, 0.18))


def entrance(k, u):
    """戸口: 厚い縁の奥の板戸・両脇に開いた厚い扉・石段。庇は付けない（斜め上から見ると戸口の上半分を隠し、二階の窓の場所も無くなる）"""
    p, i = HY, "s" == k.shade
    mat, w, t, g, leaf = LEAF[i], 0.38, 0.16, 0.13, 0.42
    o = w + t + g + leaf
    k.add(EDGE[i], fbox("s", p, u - o - 0.15, u + o + 0.15, 0.20, DOOR + 0.05, 0, 0.13))
    k.add(HOLE, fbox("s", p, u - w, u + w, 0.26, DOOR, 0, 0.15))
    k.add(DOOR_WOOD, fbox("s", p, u - w + 0.15, u + w, 0.26, DOOR - 0.17, 0, 0.17))
    for d in (-1, 1):
        k.add(mat, fbox("s", p, *sorted((u + d * w, u + d * (w + t))), 0.20, DOOR, 0, 0.32))
        k.add(mat, fbox("s", p, *sorted((u + d * (w + t + g), u + d * o)), 0.24, DOOR + 0.02, 0, 0.24))
    k.add(mat, fbox("s", p, u - w - t, u + w + t, DOOR, DOOR + 0.16, 0, 0.34))
    if k.snow:
        k.add(P.SNOW, fbox("s", p, u - w - t, u + w + t, DOOR + 0.16, DOOR + 0.23, 0, 0.34))
    k.add(H.STONE, fbox("s", p, u - w - t, u + w + t, 0, 0.26, 0, 0.40), fbox("s", p, u - w - t - 0.1, u + w + t + 0.1, 0, 0.13, 0, 0.70))


def _kura(waist, top, door, seed):
    def draw(k):
        yard(k, seed)
        body(k, seed, top + 0.10)
        for s, (p, a, b) in faces(k).items():
            waist(k, s, p, a, b, top)
        entrance(k, door)
        window(k, "s", door, 1.52, h=0.48)
        window(k, "n", 0.0, 1.52, h=0.48)
        for s in "ew":
            window(k, s, 0.0, 1.66)
        roof(k)
    return draw


KINDS = {"namako": _kura(namako, WAIST["namako"], 0.0, 1.0), "yakisugi": _kura(yakisugi, WAIST["yakisugi"], 0.0, 2.6)}
LOOK = wa_materials.Look(tile=0.7, wall=0.2)     # 瓦は町家と同じ。漆喰は、雨だれの筋が窓の扉と紛れるので町家より薄い


def _build(kind):
    def build(m, layout):
        k = wa_parts.Builder(m, layout, wa_parts.KAWARA, wa_parts.CREAM)
        KINDS[kind](k)
        return k
    return build


def sheet(name, kind):
    """シート name を描く。行 = 夏の奥・雪の奥・夏の足元の光・雪の足元の光、列 = 向き（正面が南・東・北・西）"""
    wa_parts.sheet(name, (1, 1), _build(kind), LOOK)
    shrine._finish(R.sheet_path(name + ".png"))
