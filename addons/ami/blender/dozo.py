"""土蔵（#1788）の形。1×1 の名所の建物で、升の真ん中に 1 棟だけ建つ。正面は -y。特定の蔵の写しにせず、家紋・屋号は描かない。

    namako = 腰が海鼠壁（町・豪農の蔵）    yakisugi = 腰が焼杉の縦板（農家の蔵）
壁の厚みは、窓と戸口の縁を外へ出し、奥の暗い面との段で見せる。敷地は建物のまわりだけで、残りは本体の地面が見える。
座標・材質・描く流れとシートの並びは wa_parts.py（1 マス = 10）、仕上げは shrine.py と同じ。寸法は世界の単位だけで書く（画素の値は無い）。
"""
import math

import sheetlib as R
import shrine
import wa_materials
import wa_parts
from sheetlib import depot_model as M
from sheetlib import station_house as H
from sheetlib import station_parts as P
from sheetlib.depot_model import box, ex_x, fbox, flat, fpoly, mottled

HX, HY = 1.75, 1.4                 # 壁の半分の幅（棟の向き）と奥行き。約 9.2×7.4m（実物の目安 6×5m より大きい。町家も目安より高く、窓と海鼠壁の格子に画素が要るため）
ZW = 3.25                          # 壁の線での屋根の下の高さ
SLOPE = 0.78                       # 屋根の勾配（町家は 0.28〜0.45）
OUT, SIDE = 0.34, 0.26             # 軒の出・妻の側の屋根の出
TOP = ZW + HY * SLOPE              # 棟の高さ（棟の瓦を除く）
WAIST = 1.42                       # 腰壁の上の端
DOOR = 1.32                        # 戸口の上の端
STEP, RIB = 0.625, 0.30            # 瓦の筋の間隔と幅


def _pair(name, rgb, shade, emit):
    a, b = flat(name, rgb, 0.8), flat(name + "_shade", shade, 0.8)
    P.EMIT[b] = emit
    return a, b


TILE = _pair("dz_namako", (0.085, 0.092, 0.105), (0.105, 0.113, 0.130), 0.06)            # 海鼠壁の瓦
YAKI = _pair("dz_yaki", (0.050, 0.034, 0.026), (0.066, 0.045, 0.034), 0.06)              # 焼杉の板
YAKI_RIB = _pair("dz_yaki_rib", (0.125, 0.088, 0.066), (0.150, 0.106, 0.080), 0.06)      # 板の継ぎ目の押し縁
HOLE = flat("dz_hole", (0.030, 0.028, 0.028), 0.9)                                       # 窓と戸口の奥
EDGE = flat("dz_edge", (0.27, 0.255, 0.225), 0.9)                                       # 扉のまわりの影の縁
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


def body(k):
    """白い漆喰の壁・妻の壁・軒下の鉢巻（壁より厚い帯）・土台の石"""
    wall = wa_parts.CREAM
    k.add(wall[0], box(-HX, HX, -HY, HY, 0, ZW))
    for s, (p, a, b) in faces(k).items():
        mat = wall[s == k.shade]
        if s == k.shade:
            k.add(mat, fbox(s, p, a, b, 0, ZW, 0, 0.03))
        if s in "ew":
            sg = 1 if s == "e" else -1
            k.add(mat, ex_x([(-HY, ZW - 0.02), (HY, ZW - 0.02), (0, TOP - 0.02)], *sorted((sg * (HX - 0.12), sg * (HX + 0.03)))))
            for y in (-1, 1):                                    # 妻の鉢巻は屋根の縁に沿う
                k.add(mat, ex_x([(y * HY, ZW - 0.34), (0, TOP - 0.38), (0, TOP), (y * HY, ZW)], *sorted((sg * HX, sg * (HX + 0.13)))))
        else:
            k.add(mat, fbox(s, p, a, b, ZW - 0.36, ZW, 0, 0.13))
        k.add(H.STONE, fbox(s, p, a - 0.12, b + 0.12, 0, 0.22, 0, 0.13))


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
            k.add(wa_parts.CREAM[side == k.shade], ex_x([(sg * y, z - 0.16), (0, TOP - 0.16), (0, TOP + 0.02), (sg * y, z + 0.02)], *sorted((e * (x - 0.12), e * (x + 0.04)))))
            k.ridge((e * (x - 0.14), sg * y, z), (e * (x - 0.14), 0, TOP), big=False)
    k.ridge((-x, 0, TOP), (x, 0, TOP), ends=False)
    for e in (-1, 1):                                            # 小さい鬼瓦。雪では上に雪を載せ、遠い側は置かない（棟の雪の上に点で浮く）
        if k.snow and e == k.far[0]:
            continue
        q = sorted((e * (x - 0.10), e * (x + 0.10)))
        k.add(k.roof[1], box(*q, -0.27, 0.27, TOP + 0.02, TOP + 0.52))
        if k.snow:
            k.add(P.SNOW, box(q[0] - 0.02, q[1] + 0.02, -0.29, 0.29, TOP + 0.36, TOP + 0.60))


def namako(k, s, p, a, b):
    """海鼠壁: 暗い瓦の面に、白い斜め格子の目地"""
    i = s == k.shade
    z0, z1 = 0.22, WAIST
    k.add(TILE[i], fbox(s, p, a, b, z0, z1, 0, 0.05))
    n = round((b - a) / 1.0)
    du, dz, w = (b - a) / n, z1 - z0, 0.066              # 菱形の幅・高さと、目地の半分の幅
    h = w * math.hypot(du, dz) / du                              # 目地の、縦に測った半分の幅
    for sg in (-1, 1):
        for j in range(-3, n + 4):
            u = a + du * j
            line = [(u, z0 - h), (u + 3 * du, z0 - h + 3 * dz), (u + 3 * du, z0 + h + 3 * dz), (u, z0 + h)]
            if sg < 0:
                line = [(a + b - q, z) for q, z in line]
            q = wa_parts.clip(wa_parts.clip(line, 0, a, b), 1, z0, z1)
            if len(q) >= 3:
                k.add(wa_parts.CREAM[i], fpoly(s, p, q, 0.03, 0.08))
    k.add(wa_parts.CREAM[i], fbox(s, p, a, b, z1, z1 + 0.16, 0, 0.12))


def yakisugi(k, s, p, a, b):
    """焼杉の縦板と押し縁、上の水切り"""
    i = s == k.shade
    k.add(YAKI[i], fbox(s, p, a, b, 0.22, WAIST, 0, 0.06))
    n = round((b - a) / 0.58)
    k.add(YAKI_RIB[i], *(fbox(s, p, a + (b - a) * j / n - 0.10, a + (b - a) * j / n + 0.10, 0.22, WAIST, 0.02, 0.10) for j in range(1, n)))
    k.add(YAKI[i], fbox(s, p, a, b, WAIST, WAIST + 0.14, 0, 0.14))


def window(k, s, u, z, w=0.60, h=0.64):
    """小窓: 厚い漆喰の縁の奥に暗い面。両脇に開いた観音開きの扉（まわりに細い影の縁を付けて、白壁と分ける）"""
    p, mat = faces(k)[s][0], wa_parts.CREAM[s == k.shade]
    a, b, d = u - w / 2, u + w / 2, 0.17
    k.add(HOLE, fbox(s, p, a, b, z, z + h, 0, 0.06))
    k.add(EDGE, fbox(s, p, a - 0.56, b + 0.56, z - 0.12, z + h + 0.06, 0, 0.05))
    k.add(mat, fbox(s, p, a - 0.10, b + 0.10, z - 0.16, z, 0, d + 0.06), fbox(s, p, a - 0.10, b + 0.10, z + h, z + h + 0.12, 0, d))
    for q, o in ((a, -1), (b, 1)):
        k.add(mat, fbox(s, p, *sorted((q, q + o * 0.10)), z, z + h, 0, d), fbox(s, p, *sorted((q + o * 0.20, q + o * 0.48)), z - 0.04, z + h, 0, 0.12))
    if k.snow:
        k.add(P.SNOW, fbox(s, p, a - 0.10, b + 0.10, z + h + 0.12, z + h + 0.20, 0, d))


def entrance(k, u):
    """戸口: 厚い縁の奥の板戸・両脇に開いた厚い扉・石段・小さい庇と軒下の灯り"""
    p, mat = HY, wa_parts.CREAM["s" == k.shade]
    a, b = u - 0.42, u + 0.42
    k.add(HOLE, fbox("s", p, a, b, 0.3, DOOR, 0, 0.10))
    k.add(DOOR_WOOD, fbox("s", p, a + 0.14, b, 0.3, DOOR - 0.16, 0, 0.13))
    for q, o in ((a, -1), (b, 1)):
        k.add(mat, fbox("s", p, *sorted((q, q + o * 0.18)), 0.22, DOOR + 0.16, 0, 0.36))
        k.add(HOLE, fbox("s", p, *sorted((q + o * 0.18, q + o * 0.24)), 0.22, DOOR + 0.06, 0, 0.14))
        k.add(mat, fbox("s", p, *sorted((q + o * 0.24, q + o * 0.60)), 0.26, DOOR + 0.06, 0, 0.26))
    k.add(mat, fbox("s", p, a - 0.18, b + 0.18, DOOR, DOOR + 0.18, 0, 0.36))
    k.add(H.STONE, fbox("s", p, a - 0.10, b + 0.10, 0, 0.30, 0, 0.42), fbox("s", p, a - 0.18, b + 0.18, 0, 0.15, 0, 0.74))
    out, z, rise = 0.60, DOOR + 0.20, 0.32
    y0 = -HY - out
    x0, x1 = u - 0.94, u + 0.94
    k.plane([(x0, y0), (x1, y0), (x1, -HY), (x0, -HY)], lambda x, y: z + (y - y0) * rise / out, 1, STEP, RIB, u, k.far[1] > 0)
    k.add(wa_parts.TIMBER, box(x0, x1, y0, y0 + 0.14, z - 0.16, z + 0.02))
    k.add(M.LIT, fbox("s", p, b + 0.28, b + 0.56, DOOR - 0.42, DOOR - 0.10, 0.26, 0.40))
    k.spills.append((u + 0.4, -HY - 0.7, 1.1, 0.8, 5))


def _kura(waist, door, seed):
    def draw(k):
        yard(k, seed)
        body(k)
        for s, (p, a, b) in faces(k).items():
            waist(k, s, p, a, b)
        entrance(k, door)
        window(k, "s", door, 2.30, h=0.50)
        window(k, "n", 0.0, 2.02)
        for s in "ew":
            window(k, s, 0.0, 2.30)
        roof(k)
    return draw


KINDS = {"namako": _kura(namako, 0.0, 1.0), "yakisugi": _kura(yakisugi, 0.0, 2.6)}
LOOK = wa_materials.Look(tile=0.7, wall=0.35)     # 瓦は町家と同じ。漆喰は、雨だれの筋が窓の扉と紛れるので町家より薄い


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
