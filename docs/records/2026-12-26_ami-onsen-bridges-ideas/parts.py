"""温泉街の橋と歩行者の吊り橋の案の形（#1525）。Blender の中で動く。sheetlib は読むだけで、書き換えない。

座標は、橋に沿う向きが y、横が x、上が z（タイル 1 辺 = 10、中心が原点、z = 0 が通りの高さ）。岸のある端は y = -5（南）に置き、
90 度ずつ回して 4 つの向きを作る。画面では水平の 1 が 6.4〜7.2px、高さの 1 が 7.8px なので、部品は 0.28（2px）より細くしない（索だけは 1px）。
溝の底（水面）は z = -4.08（2 段下）。

札（tag）: d = 床と桁と脚（奥の絵） / l・r = -x・+x の側の欄干や索（向きで奥か手前に分かれる） / o = 頭上の梁（手前の絵） / s = 水に落ちる影（奥の絵）
組（group）: deck = 床と手すり / cable = 主塔・主索・橋台（高架 + way-object の作りで、別の物に分けるときの境）
"""
import math
import random

import sheetlib as R
from mathutils import Vector
from sheetlib import cells as C

DROP = 2 * R.H                 # 溝の深さ（2 段）
E = 5.0                        # タイルの端
SLANT = 1.2247                 # 視線に沿って 1 下がるときの、奥行きのずれ（タイルの境を画面の境の線で切る）
SUN = 0.843                    # 日の光が 1 下がるときに進む、東と北への長さ
TOP = 0.24                     # 床の上面（歩道の敷石と同じ高さ）


# ---------------------------------------------------------------- 材質（色は線形の値）
def flat(name, rgb, rough=0.85, special=None, emit=0.0):
    return ("flat", name, rgb, rough, special, emit)


def mottled(name, rgb, amp=0.12, scale=6.0):
    """±amp のまだら（世界の座標なので、小さい部品でも粒の大きさがそろう）"""
    return ("mottled", name, rgb, amp, scale)


def make(spec):
    if spec[0] == "holdout":
        return C._mask_materials()[None]
    if spec[0] == "flat":
        _, name, rgb, rough, special, emit = spec
        return R.material(name, rgb, rough=rough, special=special, emit=emit)
    _, name, rgb, amp, scale = spec
    lo, hi = (tuple(c * k for c in rgb) for k in (1 - amp, 1 + amp))
    return R.noisy_material(name, lo, hi, scale=scale, rough=0.9, world=True, ramp=(0.40, 0.60))


VERMILION = mottled("vermilion", (0.56, 0.075, 0.030), 0.10, 1.2)
VERMILION_LOW = mottled("vermilion_low", (0.40, 0.050, 0.022), 0.12, 1.2)   # 桁（床の下。少し褪せて暗い）
PLASTER = flat("plaster", (0.50, 0.46, 0.37))                 # 梁の小口の白塗り
BRONZE = flat("giboshi", (0.085, 0.095, 0.075), 0.45)         # 擬宝珠（黒ずんだ青銅）
BRONZE_HI = flat("giboshi_hi", (0.34, 0.33, 0.20), 0.45)      # 擬宝珠の胴の帯
DARKWOOD = mottled("darkwood", (0.115, 0.080, 0.052), 0.16, 1.6)
WETWOOD = flat("wetwood", (0.045, 0.040, 0.030))              # 水際の染み
LOG = mottled("log", (0.300, 0.190, 0.100), 0.14, 1.6)        # 木の橋の柱・手すり
LOG_LOW = mottled("log_low", (0.190, 0.120, 0.066), 0.14, 1.6)
LOG_END = flat("log_end", (0.46, 0.33, 0.19))                 # 丸太の小口
PLANKS = {"warm": [(0.300, 0.205, 0.125), (0.265, 0.178, 0.107), (0.335, 0.232, 0.145)],
          "grey": [(0.270, 0.225, 0.170), (0.235, 0.194, 0.145), (0.305, 0.256, 0.196)]}
GAP = flat("plank_gap", (0.080, 0.057, 0.038))
SNOW = mottled("snow", (0.93, 0.915, 0.97), 0.04, 1.1)
SNOW_PATH = mottled("snow_path", (0.76, 0.755, 0.83), 0.05, 1.4)   # 踏まれた所
FRAME = flat("lamp_frame", (0.050, 0.036, 0.026), 0.6)
PAPER = flat("lamp_paper", (0.66, 0.58, 0.62), 0.6, "window_lit1")
STONES = [mottled(f"stone{i}", c, 0.10, 2.0) for i, c in enumerate([(0.30, 0.285, 0.25), (0.245, 0.235, 0.21), (0.355, 0.335, 0.29), (0.27, 0.27, 0.25)])]
MORTAR = flat("mortar", (0.105, 0.100, 0.088))
COPING = mottled("coping", (0.44, 0.42, 0.37), 0.08, 1.4)
CONC = mottled("conc", (0.50, 0.49, 0.455), 0.09, 0.9)
CONC_LOW = mottled("conc_low", (0.37, 0.36, 0.33), 0.11, 0.9)
STEEL_RED = mottled("steel_red", (0.52, 0.070, 0.034), 0.08, 0.9)
ROPE = flat("rope", (0.42, 0.425, 0.42), 0.7, None, 0.55)
ROPE_SNOW = flat("rope_snow", (0.10, 0.11, 0.125), 0.7, None, 0.12)
HANGER = flat("hanger", (0.30, 0.305, 0.31), 0.7, None, 0.40)      # 吊り材は主索より暗くして、主索の線を立てる
HANGER_SNOW = flat("hanger_snow", (0.16, 0.17, 0.19), 0.7, None, 0.15)
ROPE_LOW = flat("rope_low", (0.17, 0.165, 0.155), 0.8)         # 手すりの中の段の索（暗くして、床を隠さない）
GALV = flat("galv", (0.38, 0.395, 0.40), 0.6)
SHADOW = flat("water_shadow", (0, 0, 0), 1.0, R.SHADOW_MASK)
HOLD = ("holdout",)


# ---------------------------------------------------------------- 形
def box(x0, x1, y0, y1, z0, z1):
    return R.box((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def frustum(cx, cy, rings, n=4, turn=math.pi / 4):
    """(高さ, 半径) の輪を積んだ形。n = 4 は四角（半径は辺の半分）、大きければ丸"""
    k = math.sqrt(2) if n == 4 else 1.0
    v = [Vector((cx + r * k * math.cos(turn + 2 * math.pi * i / n), cy + r * k * math.sin(turn + 2 * math.pi * i / n), z)) for z, r in rings for i in range(n)]
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(rings) - 1) for i in range(n)]
    return v, f + [tuple(range(n))[::-1], tuple(range((len(rings) - 1) * n, len(rings) * n))]


def strut(a, b, w, h=None):
    """a から b への角材（幅 w・高さ h）"""
    a, b, h = Vector(a), Vector(b), h or w
    d = (b - a).normalized()
    side = d.cross(Vector((0, 0, 1)))
    side = Vector((1, 0, 0)) if side.length < 1e-5 else side.normalized()
    up = side.cross(d).normalized()
    c = [side * (w / 2 * s) + up * (h / 2 * t) for s, t in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
    return [a + p for p in c] + [b + p for p in c], [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, i + 4, (i + 1) % 4 + 4, (i + 1) % 4) for i in range(4)]


def ribbon(sections):
    """断面 [(x0, x1, y, z0, z1)] をつないだ帯"""
    v = [Vector(p) for x0, x1, y, z0, z1 in sections for p in ((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1))]
    m = len(sections)
    f = [(0, 1, 2, 3), tuple(4 * (m - 1) + i for i in (3, 2, 1, 0))]
    f += [(4 * j + i, 4 * j + 4 + i, 4 * j + 4 + (i + 1) % 4, 4 * j + (i + 1) % 4) for j in range(m - 1) for i in range(4)]
    return v, f


class Model:
    def __init__(self, lay, snow):
        self.lay, self.snow = lay, snow
        self.sl = SLANT if lay < 2 else -SLANT     # 岸が手前（南・東）か奥（北・西）かで、視線の傾きが逆になる
        self.parts = {}
        self.camber = lambda y: 0.0
        self.rnd = random.Random(1525)

    def add(self, tag, spec, *geos, group="deck"):
        self.parts.setdefault((tag, group, spec), []).extend(geos)

    def end(self, y, z):
        """タイルの端（y = ±5）を、画面でタイルの境の線に重なる位置へずらす"""
        return y - self.sl * z if abs(abs(y) - E) < 1e-6 else y

    def beam(self, x0, x1, y0, y1, z0, z1, n=14, low=None):
        """橋に沿う部材。反り（camber）に沿い、タイルの端は視線に沿って切る。low(y) があれば下端はその高さ"""
        ys = [y0 + (y1 - y0) * i / n for i in range(n + 1)]
        v, f = ribbon([(x0, x1, y, (low(y) if low else z0 + self.camber(y)), z1 + self.camber(y)) for y in ys])
        for p in v:
            p.y = self.end(p.y, p.z)
        return v, f

    def planks(self, half, tones, name, y0=-E, y1=E, pitch=0.625, z0=0.10):
        """横に渡した床板。3 つの濃さを並べ、板の間に細い暗い目地"""
        self.add("d", GAP, self.beam(-half + 0.04, half - 0.04, y0, y1, z0 - 0.06, TOP - 0.05))
        n = int(round((y1 - y0) / pitch))
        last = -1
        for i in range(n):
            k = self.rnd.choice([j for j in range(3) if j != last])
            last = k
            a, b = y0 + i * pitch, y0 + (i + 1) * pitch
            jut = self.rnd.choice((0.0, 0.0, 0.05))
            g = self.beam(-half - jut, half + jut, a + (0 if i == 0 else 0.045), b - (0 if i == n - 1 else 0.045), z0, TOP, 1)
            self.add("d", mottled(f"plank_{name}_{k}", tones[k], 0.08, 1.8), g)

    def snow_deck(self, half, path, y0=-E, y1=E):
        """雪の床: 厚みのある雪と、人の踏んだ低い帯（縁はゆるく曲げる）"""
        self.add("d", SNOW, self.beam(-half, half, y0, y1, TOP - 0.02, TOP + 0.16))
        n = 20
        sec = []
        for i in range(n + 1):
            y = y0 + (y1 - y0) * i / n
            w = path * (1 + 0.10 * math.sin(2 * math.pi * y / 10 * 2 + 0.6) + 0.07 * math.sin(2 * math.pi * y / 10 * 3))
            c = self.camber(y)
            sec.append((-w, w, y, TOP + c, TOP + 0.175 + c))
        v, f = ribbon(sec)
        for p in v:
            p.y = self.end(p.y, p.z)
        self.add("d", SNOW_PATH, (v, f))

    def water_shadow(self, half, y0=-E, y1=E):
        """水面に落ちる影（日は南西から。床の幅だけ北東へずれる）。端は床と同じ線で切るので、続けて敷いても切れない"""
        z = -DROP + 0.03
        a = -math.radians(90 * self.lay)
        sx = (math.cos(a) - math.sin(a)) * SUN * -z
        ya, yb = self.end(y0, z), self.end(y1, z)
        self.add("s", SHADOW, ([Vector((x + sx, y, z)) for x, y in ((-half, ya), (half, ya), (half, yb), (-half, yb))], [(0, 1, 2, 3)]))


# ---------------------------------------------------------------- 温泉街の橋
HALF = 2.70        # 床の半幅（1 車線の細い道 ami_road_narrow_paved の舗装の半幅 2.5 に合わせる）
RAIL_X = 2.72      # 欄干の中心
BENT = 0.3         # 脚の位置。これより手前に立てると、足元が手前の岸に隠れる（続けて敷いたときは、足が宙で切れる）
SIDES = (("l", -1), ("r", 1))


def front_bank(m):
    """手前の岸（南・東）に隠れる所を抜く"""
    if m.lay < 2:
        m.add("h", HOLD, box(-30, 30, -30, -E, -20, 0), group="any")


def giboshi(m, tag, x, y, z):
    m.add(tag, BRONZE, frustum(x, y, [(z, 0.24), (z + 0.16, 0.24), (z + 0.20, 0.15), (z + 0.28, 0.25), (z + 0.44, 0.27), (z + 0.58, 0.17), (z + 0.76, 0.03)], 10, 0))
    m.add(tag, BRONZE_HI, frustum(x, y, [(z + 0.02, 0.26), (z + 0.12, 0.26)], 10, 0))
    if m.snow:
        m.add(tag, SNOW, frustum(x, y, [(z + 0.46, 0.27), (z + 0.62, 0.20), (z + 0.80, 0.04)], 10, 0))


def andon(m, tag, x, y, z):
    """親柱の上の行灯。台と障子の面と板の屋根（角の枠を描くと、面が 2 つに割れて目玉に見えた）"""
    m.add(tag, FRAME, box(x - 0.36, x + 0.36, y - 0.36, y + 0.36, z, z + 0.13))
    m.add(tag, PAPER, box(x - 0.31, x + 0.31, y - 0.31, y + 0.31, z + 0.13, z + 0.80))
    m.add(tag, FRAME, frustum(x, y, [(z + 0.80, 0.48), (z + 0.89, 0.48), (z + 1.10, 0.10)]))
    if m.snow:
        m.add(tag, SNOW, frustum(x, y, [(z + 0.89, 0.46), (z + 1.02, 0.42), (z + 1.20, 0.10)]))


def bents(m, wood, ys, xs, r, n):
    """川に立つ脚（柱・頭の梁・貫）と、水際の染み"""
    for y in ys:
        for x in xs:
            m.add("d", wood, frustum(x, y, [(-DROP + 0.45, r), (-0.6, r)], n, math.pi / 4 if n == 4 else 0))
            m.add("d", WETWOOD, frustum(x, y, [(-DROP, r * 1.02), (-DROP + 0.5, r * 1.02)], n, math.pi / 4 if n == 4 else 0))
        m.add("d", wood, box(-HALF + 0.05, HALF - 0.05, y - 0.2, y + 0.2, -1.02, -0.62), box(-HALF + 0.35, HALF - 0.35, y - 0.12, y + 0.12, -2.55, -2.25))


def red_bridge(m, arch=False, lamps=False):
    """朱塗りの欄干の橋。arch は反りのある床と弓形の桁（脚なし）、lamps は親柱の行灯"""
    if arch:
        m.camber = lambda y: 0.42 * (1 - min(1.0, abs(y) / E) ** 2)
    m.planks(HALF, PLANKS["warm"], "warm")
    if m.snow:
        m.snow_deck(HALF - 0.12, 1.35)
    for tag, s in SIDES:
        x = s * RAIL_X
        side = lambda w, z0, z1, y0=-4.55, y1=4.55: m.beam(x - w / 2, x + w / 2, y0, y1, z0, z1)
        m.add(tag, VERMILION, m.beam(x - 0.16, x + 0.16, -E, E, 0.12, 0.46))        # 地覆
        m.add(tag, VERMILION, side(0.22, 0.80, 1.02), side(0.32, 1.28, 1.54))        # 中桁・架木
        for y in (-4.5, 0.0, 4.5):
            z = m.camber(y)
            m.add(tag, VERMILION, box(x - 0.25, x + 0.25, y - 0.25, y + 0.25, -0.1 + z, 1.78 + z))
            (andon if lamps and y else giboshi)(m, tag, x, y, 1.78 + z)
        for y in (-3.0, -1.5, 1.5, 3.0):
            z = m.camber(y)
            m.add(tag, VERMILION, box(x - 0.15, x + 0.15, y - 0.15, y + 0.15, 0.3 + z, 1.4 + z))
        if m.snow:
            m.add(tag, SNOW, side(0.30, 1.54, 1.68, -4.2, -0.32), side(0.30, 1.54, 1.68, 0.32, 4.2))
        # 桁は床の下なので奥の絵。弓形の桁は端が深く、真ん中が浅い
        gx = s * (HALF - 0.12)
        low = (lambda y: -0.62 + m.camber(y) - 1.75 * (abs(y) / E) ** 2.2) if arch else None
        m.add("d", VERMILION_LOW, m.beam(gx - 0.15, gx + 0.15, -E, E, -0.72, 0.10, 20, low))
        for y in (-3.0, -1.5, 1.5, 3.0):        # 床を受ける梁の小口（白塗り）
            z = m.camber(y)
            m.add("d", PLASTER, box(gx + s * 0.1, gx + s * 0.42, y - 0.17, y + 0.17, -0.34 + z, -0.02 + z))
    if not arch:
        bents(m, DARKWOOD, (BENT,), (-2.1, 0.0, 2.1), 0.24, 8)
    else:
        front_bank(m)
    m.water_shadow(HALF + 0.35)


def wood_bridge(m, lamps=False):
    """丸太と板の橋。手すりは横木 2 段、桁は丸太、脚は筋かい"""
    m.planks(HALF, PLANKS["grey"], "grey")
    if m.snow:
        m.snow_deck(HALF - 0.12, 1.35)
    for tag, s in SIDES:
        x = s * RAIL_X
        side = lambda w, z0, z1, y0=-4.75, y1=4.75: m.beam(x - w / 2, x + w / 2, y0, y1, z0, z1)
        m.add(tag, LOG, m.beam(x - 0.15, x + 0.15, -E, E, 0.16, 0.44))
        m.add(tag, LOG, side(0.20, 0.74, 0.96), side(0.34, 1.22, 1.48))
        for y in (-4.5, -2.25, 0.0, 2.25, 4.5):
            big = abs(y) > 4
            r, top = (0.25, 1.80) if big else (0.17, 1.24)
            m.add(tag, LOG, frustum(x, y, [(-0.75, r), (top, r)], 8, math.pi / 8))
            if big and lamps:
                andon(m, tag, x, y, top)
            elif big:
                m.add(tag, SNOW if m.snow else LOG_END, frustum(x, y, [(top, r), (top + (0.16 if m.snow else 0.05), r * (0.7 if m.snow else 0.9))], 8, math.pi / 8))
        if m.snow:
            m.add(tag, SNOW, side(0.32, 1.48, 1.62, -4.2, 4.2))
        gx = s * (HALF - 0.22)
        m.add("d", LOG_LOW, m.beam(gx - 0.2, gx + 0.2, -E, E, -0.58, 0.06))
        for y in (-3.4, -1.1, 1.1, 3.4):       # 横に渡した丸太の小口
            m.add("d", LOG_END, box(gx + s * 0.18, gx + s * 0.44, y - 0.16, y + 0.16, -0.26, 0.06))
    bents(m, LOG_LOW, (BENT,), (-2.1, 2.1), 0.27, 8)
    for y in (BENT,):
        m.add("d", LOG_LOW, strut((-2.0, y, -3.4), (2.0, y, -1.0), 0.2), strut((2.0, y, -3.4), (-2.0, y, -1.0), 0.2))
    m.water_shadow(HALF + 0.3)


# ---------------------------------------------------------------- 歩行者の吊り橋
W = 1.65           # 床の半幅
CX = 1.90          # 主索の横の位置
LOWZ = 1.62        # 主索のいちばん低い所（中間のタイルではこの高さで水平）
TOWER_Y = -1.9     # 主塔の位置（岸から 3.1）
TOWER_Z = 5.6      # 主索の載る高さ
PITCH = 2.5        # 吊り材と手すりの柱の間隔（画面で約 18px。タイルの境を避けて半分ずらす。1.25 では柵に見えて索が読めなかった）
ABUT = -1.15       # 橋台の先の端
STATIONS = [-E + PITCH / 2 + PITCH * i for i in range(4)]


def cable_z(y):
    return LOWZ + (TOWER_Z - LOWZ) * max(0.0, (E - y) / (E - TOWER_Y)) ** 2


def rope(m, pts, r):
    return [strut(a, b, 2 * r) for a, b in zip(pts, pts[1:])]


def span_deck(m, style, y0=-E):
    """板の床・縁の桁・横梁・手すり（索 2 段と細い柱）"""
    tones = PLANKS["grey"]
    m.planks(W, tones, "grey", y0)
    if m.snow:
        m.snow_deck(W - 0.05, 0.75, y0)
    beam = {"timber": LOG_LOW, "concrete": GALV, "steel": VERMILION_LOW}[style]
    m.add("d", beam, *[m.beam(s * W - 0.12, s * W + 0.12, y0, E, -0.32, 0.10) for s in (-1, 1)])
    ys = [y for y in STATIONS if y > y0 - 0.3]
    m.add("d", beam, *[box(-CX - 0.06, CX + 0.06, y - 0.14, y + 0.14, -0.30, -0.02) for y in ys])


def rails(m, style):
    post = {"timber": LOG, "concrete": GALV, "steel": STEEL_RED}[style]
    for tag, s in SIDES:
        x = s * (W + 0.02)
        m.add(tag, post, *[box(x - 0.13, x + 0.13, y - 0.13, y + 0.13, 0.0, 1.16) for y in STATIONS])
        m.add(tag, post, m.beam(x - 0.10, x + 0.10, -E, E, 1.04, 1.24))
        m.add(tag, ROPE_LOW, m.beam(x - 0.05, x + 0.05, -E, E, 0.62, 0.75))
        if m.snow:
            m.add(tag, SNOW, m.beam(x - 0.13, x + 0.13, -E, E, 1.24, 1.34))


def cables(m, end):
    line = ROPE_SNOW if m.snow else ROPE
    for tag, s in SIDES:
        x = s * CX
        n = 16
        ys = [TOWER_Y + (E - TOWER_Y) * i / n for i in range(n + 1)] if end else [-E, E]
        z = cable_z if end else (lambda y: LOWZ)
        m.add(tag, line, *rope(m, [(x, y, z(y)) for y in ys], 0.080), group="cable")
        if end:
            m.add(tag, line, *rope(m, [(x, TOWER_Y, TOWER_Z), (x, -4.45, 0.62)], 0.080), group="cable")
            m.add(tag, CONC, frustum(x, -4.45, [(0.2, 0.42), (0.58, 0.34), (0.70, 0.22)]), group="cable")     # 控えの索の留め
        for y in STATIONS:
            if not end or y > TOWER_Y + 1.0:
                m.add(tag, HANGER_SNOW if m.snow else HANGER, box(x - 0.062, x + 0.062, y - 0.062, y + 0.062, -0.05, z(y)), group="cable")
                m.add(tag, line, box(x - 0.11, x + 0.11, y - 0.11, y + 0.11, z(y) - 0.10, z(y) + 0.08), group="cable")    # 索をつかむ金具


def masonry(m, half, y1, depth):
    """石積みの橋台（岸から張り出す）。石は段ごとにずらし、4 つの濃さ"""
    m.add("d", MORTAR, box(-half, half, -E, y1, -depth, 0.0), group="cable")
    h = 0.66

    def course(length, k):
        t = -self_shift[k % 2]
        while t < length - 1e-6:
            w = m.rnd.choice((1.05, 1.3, 1.55))
            a, b = max(t, 0), min(t + w, length)
            if length - b < 0.35:
                b = length
            if b - a > 0.3:
                yield a, b
            t = b if b > t + w - 1e-6 or b == length else t + w
    self_shift = (0.0, 0.6)
    k = 0
    z = -0.02
    while z > -depth:
        lo = max(z - h, -depth)
        for a, b in course(2 * half, k):
            m.add("d", m.rnd.choice(STONES), box(-half + a + 0.05, -half + b - 0.05, y1 - 0.1, y1 + 0.07, lo + 0.06, z - 0.03), group="cable")
        for s in (-1, 1):
            for a, b in course(y1 + E, k + 1):
                m.add("d", m.rnd.choice(STONES), box(s * half - 0.07 * (s < 0) - 0.1 * (s > 0), s * half + 0.07 * (s > 0) + 0.1 * (s < 0), -E + a + 0.05, -E + b - 0.05, lo + 0.06, z - 0.03), group="cable")
        z -= h
        k += 1


def abutment(m, style, depth):
    half = CX + 0.62
    if style == "concrete":
        m.add("d", CONC_LOW, box(-half, half, -E, ABUT, -depth, 0.0), group="cable")
        m.add("d", CONC_LOW, *[box(s * half - 0.06, s * half + 0.06, -E, ABUT + 0.05, z - 0.07, z) for s in (-1, 1) for z in (-1.4, -2.8) if -z < depth], group="cable")
    else:
        masonry(m, half, ABUT, depth)
    m.add("d", CONC if style == "concrete" else COPING, m.beam(-half - 0.1, half + 0.1, -E, ABUT + 0.12, -0.12, TOP, 1), group="cable")
    if m.snow:
        m.add("d", SNOW, m.beam(-half, half, -E, ABUT + 0.05, TOP, TOP + 0.16, 1), group="cable")
        m.add("d", SNOW_PATH, m.beam(-0.8, 0.8, -E, ABUT + 0.05, TOP, TOP + 0.175, 1), group="cable")


def tower(m, style):
    y, t = TOWER_Y, TOWER_Z
    for tag, s in SIDES:
        x = s * CX
        g = dict(group="cable")
        if style == "timber":
            m.add(tag, COPING, frustum(x, y, [(0.1, 0.48), (0.58, 0.40)]), **g)
            m.add(tag, LOG, box(x - 0.25, x + 0.25, y - 0.25, y + 0.25, 0.5, t + 0.30), **g)
        elif style == "concrete":
            m.add(tag, CONC, frustum(x, y, [(0.1, 0.50), (0.45, 0.50), (0.46, 0.40), (t - 0.1, 0.30)]), **g)
        else:
            m.add(tag, CONC, frustum(x, y, [(0.1, 0.48), (0.58, 0.40)]), **g)
            m.add(tag, STEEL_RED, box(x - 0.21, x + 0.21, y - 0.21, y + 0.21, 0.5, t + 0.05), **g)
        cap = {"timber": 0.32, "concrete": 0.42, "steel": 0.32}[style]
        top = {"timber": 0.30, "concrete": 0.0, "steel": 0.05}[style] + t
        m.add(tag, GALV, box(x - cap, x + cap, y - cap, y + cap, top - 0.02, top + 0.16), **g)          # 索の載る金具（頭の板）
        if m.snow:
            m.add(tag, SNOW, frustum(x, y, [(top + 0.16, cap), (top + 0.32, cap * 0.6)]), **g)
    g = dict(group="cable")
    xi = CX
    if style == "timber":
        m.add("o", LOG, box(-xi - 0.55, xi + 0.55, y - 0.20, y + 0.20, t - 0.62, t - 0.22), box(-xi, xi, y - 0.16, y + 0.16, 3.15, 3.47), **g)
        m.add("o", LOG_LOW, *[strut((s * xi, y, 3.4), (-s * xi, y, t - 0.6), 0.2) for s in (-1, 1)], **g)
        m.add("o", LOG_END, *[box(s * (xi + 0.55) - 0.04, s * (xi + 0.55) + 0.04, y - 0.20, y + 0.20, t - 0.62, t - 0.22) for s in (-1, 1)], **g)
        snowbars = [(xi + 0.5, t - 0.22, 0.18), (xi - 0.25, 3.47, 0.15)]
    elif style == "concrete":
        m.add("o", CONC, box(-xi, xi, y - 0.28, y + 0.28, t - 0.95, t - 0.18), **g)
        pts = [(0.0, t - 0.95), (xi, t - 0.95), (xi, t - 1.75), (xi - 0.42, t - 1.28)]      # 梁の付け根の斜めの厚み
        for s in (-1, 1):
            v = [Vector((s * px, y + d, pz)) for d in (-0.22, 0.22) for px, pz in pts[1:]]
            m.add("o", CONC, (v, [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]), **g)
        snowbars = [(xi - 0.3, t - 0.18, 0.26)]
    else:
        m.add("o", STEEL_RED, *[box(-xi, xi, y - 0.15, y + 0.15, z - 0.17, z + 0.17) for z in (t - 0.30, 2.75)], **g)
        m.add("o", STEEL_RED, *[strut((s * xi, y, 2.9), (-s * xi, y, t - 0.45), 0.17) for s in (-1, 1)], **g)
        snowbars = [(xi - 0.25, t - 0.13, 0.15), (xi - 0.25, 2.92, 0.15)]
    if m.snow:
        m.add("o", SNOW, *[box(-a, a, y - w, y + w, z, z + 0.14) for a, z, w in snowbars], **g)


def suspension(m, style, kind):
    """kind: mid = 中間、end2・end1 = 2 段・1 段の坂に載る端（橋の Start2・Start）、endflat = 溝の底が平らな端（高架 + way-object）"""
    end = kind != "mid"
    span_deck(m, style, ABUT if end else -E)
    rails(m, style)
    cables(m, end)
    if end:
        depth = {"end2": DROP, "end1": DROP / 2, "endflat": DROP}[kind]
        abutment(m, style, depth)
        tower(m, style)
        front_bank(m)
        if kind != "endflat":     # 坂の地面に埋まる所
            z = -DROP if kind == "end2" else -DROP / 2
            pts = [(-E, 0.0), (E, z), (E, -9.0), (-E, -9.0)]
            v = [Vector((x, y, zz)) for x in (-30, 30) for y, zz in pts]
            m.add("h", HOLD, (v, [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, i + 4, (i + 1) % 4 + 4, (i + 1) % 4) for i in range(4)]), group="any")


IDEAS = {
    "onsen_a": lambda m, k: red_bridge(m),
    "onsen_b": lambda m, k: wood_bridge(m),
    "onsen_c": lambda m, k: red_bridge(m, arch=True, lamps=True),
    "onsen_d": lambda m, k: wood_bridge(m, lamps=True),
    "susp_a": lambda m, k: suspension(m, "timber", k),
    "susp_b": lambda m, k: suspension(m, "concrete", k),
    "susp_c": lambda m, k: suspension(m, "steel", k),
}
