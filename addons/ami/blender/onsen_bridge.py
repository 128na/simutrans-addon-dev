"""温泉街の橋（#1505。catalog.ONSEN_BRIDGES）のシートを描く: 朱塗りの反り橋（四隅の親柱に行灯）arch・木の小橋 wood。

2 段下の川を渡る 1 マスの高架の way。シートは 4 行 × 4 列で、列 0・1 の行 0 がアイコンとカーソル（icons.py が書く）、
列 2 = 南北・列 3 = 東西、行 = 夏の奥・夏の手前・雪の奥・雪の手前（dat は ami_dat.py の onsen_bridge_dat_text）。
床・奥の欄干と桁・脚・水に落ちる影が奥の絵、手前の欄干と桁・床の光だまりが手前の絵
（手前の桁を奥の絵に置くと、手前の車線の車の足元が、欄干の下から桁の上へはみ出して見えた）。

座標は、橋に沿う向きが y、横が x、上が z（タイル 1 辺 = 10、中心が原点、z = 0 が通りの高さ）。南北の橋で作り、東西は 90 度回す。
どちらの向きでも y = -5 が手前の岸（南・東）、y = +5 が奥の岸（北・西）。pak128 の画面では水平 1 = 6.4〜7.2px、高さ 1 = 7.8px なので、
部品は 0.28（2px）より細くしない。形と色は案（docs/records/2026-12-26_ami-onsen-bridges-ideas.md の C と B）で決めた物。特定の橋の写しではない。
"""
import math
import os
import random

import bpy
import numpy as np
import sheetlib as R
from mathutils import Vector
from sheetlib import cells as C
from sheetlib import core
from warm_paper import warm

N = C.CELL
FIRST_COLUMN = 2               # 橋の絵の始まりの列（列 0・1 はアイコンとカーソル）
SAMPLES = 32
KEEP = 112                     # これより覆われていない縁の画素は捨てる
SHADOW_A = 96                  # 水と奥の岸の壁に落ちる影の濃さ（黒の半透明）
# 行灯の光だまり（手前の絵なので、車や人にも重なる）の半径と、いちばん明るい所の濃さ（31 段のうち）
GLOW_R, GLOW_PEAK = 2.8, 7.0
GLOW_FADE = 1.8                # 道路用の光だまりを、橋の端へ向けて弱める長さ

DROP = 2 * core.H              # 溝の深さ（2 段）
E = core.TILE / 2              # タイルの端
SLANT = 1.2247                 # 視線に沿って 1 下がるときの奥行きのずれ（床の端を、画面でタイルの境の線にそろえて切る）
SUN = 0.843                    # 日の光が 1 下がるときに進む、東と北への長さ
TOP = 0.24                     # 床の上面（歩道の敷石と同じ高さ）
# 床の半幅と欄干の中心。歩道用は ami_road_narrow_paved の舗装の半幅 2.5 に合わせる。道路用（#1564）は、本体が歩行者を道の縁に描く
# （足元が道の中心の線から画面で 20〜34px。自転車は 38px まで）ので、欄干をマスの縁（32px）に置く
WALK, ROAD = (2.70, 2.72), (4.84, 5.0)
DEEPER = 0.36                  # 道路用の桁を深くする量。手前の自転車の車輪が、桁の下から川の上へのぞくのを隠す
GLOOM = (176,) * 6 + (168, 152, 136, 120, 104, 88, 72, 56, 40, 24)  # 道路用の、手前の桁のすぐ下の暗がりの濃さ（1px ごと。手前の絵）。広い床の裏の陰
LAMP_Y = 4.15                  # 反り橋の親柱の位置。4.5 では、2 マス続けたときに境の行灯の笠がくっついて 1 つの塊に見えた
PAPER_R = 0.25                 # 行灯の紙の半幅。見える面積が旅館の足元の行灯（wa_parts の andon。約 25px）と同じくらいになる太さ
BENT = 0.3                     # 脚の位置。これより手前では、足元が手前の岸に隠れる
SIDES = (("l", -1), ("r", 1))


# ---------------------------------------------------------------- 材質（色は線形の値）
def flat(name, rgb, rough=0.85, special=None):
    return ("flat", name, rgb, rough, special)


def mottled(name, rgb, amp=0.12, scale=6.0):
    """±amp のまだら（世界の座標なので、小さい部品でも粒の大きさがそろう）"""
    return ("mottled", name, rgb, amp, scale)


def make(spec):
    if spec == HOLD:
        return C._mask_materials()[None]
    if spec[0] == "flat":
        _, name, rgb, rough, special = spec
        return core.material("onsen_" + name, rgb, rough=rough, special=special)
    _, name, rgb, amp, scale = spec
    lo, hi = (tuple(c * k for c in rgb) for k in (1 - amp, 1 + amp))
    return core.noisy_material("onsen_" + name, lo, hi, scale=scale, rough=0.9, world=True, ramp=(0.40, 0.60))


VERMILION = mottled("vermilion", (0.56, 0.075, 0.030), 0.10, 1.2)
VERMILION_LOW = mottled("vermilion_low", (0.40, 0.050, 0.022), 0.12, 1.2)   # 桁（床の下。少し褪せて暗い）
PLASTER = flat("plaster", (0.50, 0.46, 0.37))                 # 梁の小口の白塗り
BRONZE = flat("giboshi", (0.085, 0.095, 0.075), 0.45)         # 擬宝珠（黒ずんだ青銅）
BRONZE_HI = flat("giboshi_hi", (0.34, 0.33, 0.20), 0.45)      # 擬宝珠の胴の帯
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
PAPER = flat("lamp_paper", (0.85, 0.85, 0.95), 0.4, "light_white")  # 旅館・駅舎の灯り（wa_parts.SHOJI）と同じ材質の色。描いた後に warm_paper.py で橙寄りにする（#1580）
SHADOW = flat("water_shadow", (0, 0, 0), 1.0, core.SHADOW_MASK)
HOLD = ("holdout",)


# ---------------------------------------------------------------- 形
def box(x0, x1, y0, y1, z0, z1):
    return core.box((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def frustum(cx, cy, rings, n=4, turn=math.pi / 4):
    """(高さ, 半径) の輪を積んだ形。n = 4 は四角（半径は辺の半分）、大きければ丸"""
    k = math.sqrt(2) if n == 4 else 1.0
    v = [Vector((cx + r * k * math.cos(turn + 2 * math.pi * i / n), cy + r * k * math.sin(turn + 2 * math.pi * i / n), z)) for z, r in rings for i in range(n)]
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(rings) - 1) for i in range(n)]
    return v, f + [tuple(range(n))[::-1], tuple(range((len(rings) - 1) * n, len(rings) * n))]


def strut(a, b, w):
    """a から b への角材（太さ w）"""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    side = d.cross(Vector((0, 0, 1))).normalized()
    up = side.cross(d).normalized()
    c = [side * (w / 2 * s) + up * (w / 2 * t) for s, t in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
    return [a + p for p in c] + [b + p for p in c], [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, i + 4, (i + 1) % 4 + 4, (i + 1) % 4) for i in range(4)]


def end(y, z):
    """床と欄干のタイルの端（y = ±5）を、画面でタイルの境の線に重なる位置へずらす。
    通りより下（z < 0）はずらさない: 岸の壁（y = ±5）で止まる。ずらすと、奥の端が岸の地面の中へ伸びて、壁の上に桁が見えた"""
    return y - SLANT * z if abs(abs(y) - E) < 1e-6 and z > 0 else y


def ribbon(sections):
    """断面 [(x0, x1, y, z0, z1)] をつないだ帯。タイルの端は end で切る"""
    v = [Vector((x, end(y, z), z)) for x0, x1, y, z0, z1 in sections for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]
    m = len(sections)
    f = [(0, 1, 2, 3), tuple(4 * (m - 1) + i for i in (3, 2, 1, 0))]
    f += [(4 * j + i, 4 * j + 4 + i, 4 * j + 4 + (i + 1) % 4, 4 * j + (i + 1) % 4) for j in range(m - 1) for i in range(4)]
    return v, f


class Model:
    """部品の入れ物。札（tag）: d = 床・脚 / l・r = -x・+x の側の欄干と桁（向きで奥か手前に分かれる） / s = 影 / h = 岸に隠れる所の抜き"""

    def __init__(self, lay, snow, dims=WALK):
        self.lay, self.snow = lay, snow
        self.half, self.rail_x = dims
        self.wide = dims == ROAD
        self.parts = {}
        self.camber = lambda y: 0.0
        self.rnd = random.Random(1525)

    def add(self, tag, spec, *geos):
        self.parts.setdefault((tag, spec), []).extend(geos)

    def beam(self, x0, x1, y0, y1, z0, z1, n=14, low=None):
        """橋に沿う部材。反り（camber）に沿う。low(y) があれば下端はその高さ"""
        ys = [y0 + (y1 - y0) * i / n for i in range(n + 1)]
        return ribbon([(x0, x1, y, low(y) if low else z0 + self.camber(y), z1 + self.camber(y)) for y in ys])

    def planks(self, name, pitch=0.625):
        """横に渡した床板。3 つの濃さを並べ、板の間に細い暗い目地"""
        self.add("d", GAP, self.beam(-self.half + 0.04, self.half - 0.04, -E, E, 0.04, TOP - 0.05))
        n = int(round(2 * E / pitch))
        last = -1
        for i in range(n):
            last = self.rnd.choice([j for j in range(3) if j != last])
            a, b = -E + i * pitch, -E + (i + 1) * pitch
            w = self.half + self.rnd.choice((0.0, 0.0, 0.05))
            self.add("d", mottled(f"plank_{name}_{last}", PLANKS[name][last], 0.08, 1.8),
                     self.beam(-w, w, a + (0 if i == 0 else 0.045), b - (0 if i == n - 1 else 0.045), 0.10, TOP, 1))

    def snow_deck(self, half, path, n=20):
        """雪の床: 厚みのある雪と、人の踏んだ低い帯（縁はゆるく曲げる）"""
        self.add("d", SNOW, self.beam(-half, half, -E, E, TOP - 0.02, TOP + 0.16))
        sec = []
        for i in range(n + 1):
            y = -E + 2 * E * i / n
            w = path * (1 + 0.10 * math.sin(2 * math.pi * y / 10 * 2 + 0.6) + 0.07 * math.sin(2 * math.pi * y / 10 * 3))
            c = self.camber(y)
            sec.append((-w, w, y, TOP + c, TOP + 0.175 + c))
        self.add("d", SNOW_PATH, ribbon(sec))

    def banks(self):
        """岸の地面の中（手前と奥。通りより下）を抜く。手前の岸に隠れる所と、奥の岸の壁の外は描かない。
        地面の絵は橋の絵（ROAD_CY）より 1px 上なので、手前の岸はその分高くして、影と桁の端が岸の縁へ 1px 出るのを防ぐ
        （橋の外は 0.12。橋の下は 0.08 まで: 0.12 では地覆と桁の間に 1px の欠けが出た）"""
        w = self.half + 0.4
        self.add("h", HOLD, box(-w, w, -30, -E, -20, 0.08), box(w, 30, -30, -E, -20, 0.12), box(-30, -w, -30, -E, -20, 0.12), box(-30, 30, E, 30, -20, 0))

    def shadow(self, half, low=None, legs=()):
        """水面に落ちる影（日は南西から）と、南北の橋で日の当たる奥の岸（北）の壁に続く影。東西の橋の奥の岸（西）の壁は日陰なので描かない。
        low = 桁の下端の高さ low(y)、legs = 脚の (x, 半径)"""
        poly = lambda pts: self.add("s", SHADOW, ([Vector(p) for p in pts], [tuple(range(len(pts)))]))
        z = -DROP + 0.03
        dy = SUN * (1 if self.lay == 0 else -1)        # 光が 1 下がるときに橋に沿って進む長さ（横はどちらの向きも +x へ SUN）
        s = -z * SUN
        poly([(-half + s, -E, z), (half + s, -E, z), (half + s, E, z), (-half + s, E, z)])
        for x, r in legs:                               # 床の影の外に出る脚の影（足元から床の影まで）
            t = (-half + s - x) / SUN
            if t > 0:
                poly([(x + r * 0.7, BENT - r * 0.7 * dy / SUN, z), (x + r * 0.7 + t * SUN, BENT - r * 0.7 * dy / SUN + t * dy, z),
                      (x - r * 0.7 + t * SUN, BENT + r * 0.7 * dy / SUN + t * dy, z), (x - r * 0.7, BENT + r * 0.7 * dy / SUN, z)])
        if self.lay:
            return
        y = E - 0.02
        poly([(-half, y, 0), (half, y, 0), (half + s, y, z), (-half + s, y, z)])
        if low:                                         # 弓形の桁の裾の影（壁の上で、床の影の左へ張り出す）
            gx = -self.half - 0.03
            edge = [(gx + (E - v), y, low(v) - (E - v) / SUN) for v in (E - 0.25 * i for i in range(13))]
            for a, b in zip(edge, edge[1:]):
                poly([(p[0] + 3, y, max(p[2], z)) for p in (a, b)] + [(p[0], y, max(p[2], z)) for p in (b, a)])
            poly([(gx, y, 0), (gx + 3, y, 0), (gx + 3, y, edge[0][2]), edge[0]])


# ---------------------------------------------------------------- 2 つの橋
def giboshi(m, tag, x, y, z):
    m.add(tag, BRONZE, frustum(x, y, [(z, 0.24), (z + 0.16, 0.24), (z + 0.20, 0.15), (z + 0.28, 0.25), (z + 0.44, 0.27), (z + 0.58, 0.17), (z + 0.76, 0.03)], 10, 0))
    m.add(tag, BRONZE_HI, frustum(x, y, [(z + 0.02, 0.26), (z + 0.12, 0.26)], 10, 0))
    if m.snow:
        m.add(tag, SNOW, frustum(x, y, [(z + 0.46, 0.27), (z + 0.62, 0.20), (z + 0.80, 0.04)], 10, 0))


def andon(m, tag, x, y, z):
    """親柱の上の行灯。台と障子の面と板の屋根（角の枠を描くと、面が 2 つに割れて目玉に見えた）"""
    m.add(tag, FRAME, box(x - 0.36, x + 0.36, y - 0.36, y + 0.36, z, z + 0.13))
    m.add(tag, PAPER, box(x - PAPER_R, x + PAPER_R, y - PAPER_R, y + PAPER_R, z + 0.13, z + 0.80))
    m.add(tag, FRAME, frustum(x, y, [(z + 0.80, 0.48), (z + 0.89, 0.48), (z + 1.10, 0.10)]))
    if m.snow:
        m.add(tag, SNOW, frustum(x, y, [(z + 0.89, 0.46), (z + 1.02, 0.42), (z + 1.20, 0.10)]))


def arch_bridge(m):
    """朱塗りの反り橋: 反りのある床と弓形の桁（脚なし）、中央の柱に擬宝珠、四隅の親柱に行灯"""
    m.camber = lambda y: 0.42 * (1 - min(1.0, abs(y) / E) ** 2)
    low = lambda y: -0.62 - (DEEPER if m.wide else 0) + m.camber(y) - 1.75 * (abs(y) / E) ** 2.2      # 桁の下端。端が深く、真ん中が浅い
    m.planks("warm")
    if m.snow:
        m.snow_deck(m.half - 0.12, 3.0 if m.wide else 1.35)
    for tag, s in SIDES:
        x = s * m.rail_x
        side = lambda w, z0, z1, y0=-LAMP_Y - 0.05, y1=LAMP_Y + 0.05: m.beam(x - w / 2, x + w / 2, y0, y1, z0, z1)
        m.add(tag, VERMILION, m.beam(x - 0.16, x + 0.16, -E, E, 0.12, 0.46))        # 地覆
        m.add(tag, VERMILION, side(0.22, 0.80, 1.02), side(0.32, 1.28, 1.54))        # 中桁・架木
        for y in (-LAMP_Y, 0.0, LAMP_Y):
            z = m.camber(y)
            m.add(tag, VERMILION, box(x - 0.25, x + 0.25, y - 0.25, y + 0.25, -0.1 + z, 1.78 + z))
            (andon if y else giboshi)(m, tag, x, y, 1.78 + z)
        for y in (-3.0, -1.5, 1.5, 3.0):
            z = m.camber(y)
            m.add(tag, VERMILION, box(x - 0.15, x + 0.15, y - 0.15, y + 0.15, 0.3 + z, 1.4 + z))
        if m.snow:
            m.add(tag, SNOW, side(0.30, 1.54, 1.68, 0.3 - LAMP_Y, -0.32), side(0.30, 1.54, 1.68, 0.32, LAMP_Y - 0.3))
        gx = s * (m.half - 0.12)
        m.add(tag, VERMILION_LOW, m.beam(gx - 0.15, gx + 0.15, -E, E, 0, 0.10, 20, low))
        for y in (-3.0, -1.5, 1.5, 3.0):        # 床を受ける梁の小口（白塗り）
            z = m.camber(y)
            m.add(tag, PLASTER, box(gx + s * 0.1, gx + s * 0.42, y - 0.17, y + 0.17, -0.34 + z, -0.02 + z))
    m.shadow(m.half + 0.35, low)


def wood_bridge(m):
    """丸太と板の小橋: 手すりは横木 2 段、桁は丸太、真ん中に筋かいのある脚 1 列"""
    m.planks("grey")
    if m.snow:
        m.snow_deck(m.half - 0.12, 3.0 if m.wide else 1.35)
    for tag, s in SIDES:
        x = s * m.rail_x
        side = lambda w, z0, z1, y0=-4.75, y1=4.75: m.beam(x - w / 2, x + w / 2, y0, y1, z0, z1)
        m.add(tag, LOG, m.beam(x - 0.15, x + 0.15, -E, E, 0.16, 0.44))
        m.add(tag, LOG, side(0.20, 0.74, 0.96), side(0.34, 1.22, 1.48))
        for y in (-4.5, -2.25, 0.0, 2.25, 4.5):
            big = abs(y) > 4
            r, top = (0.25, 1.80) if big else (0.17, 1.24)
            m.add(tag, LOG, frustum(x, y, [(-0.75, r), (top, r)], 8, math.pi / 8))
            if big:
                m.add(tag, SNOW if m.snow else LOG_END, frustum(x, y, [(top, r), (top + (0.16 if m.snow else 0.05), r * (0.7 if m.snow else 0.9))], 8, math.pi / 8))
        if m.snow:
            m.add(tag, SNOW, side(0.32, 1.48, 1.62, -4.2, 4.2))
        gx = s * (m.half - 0.22)
        m.add(tag, LOG_LOW, m.beam(gx - 0.2, gx + 0.2, -E, E, -0.58 - (DEEPER if m.wide else 0), 0.06))
        for y in (-3.4, -1.1, 1.1, 3.4):       # 横に渡した丸太の小口
            m.add(tag, LOG_END, box(gx + s * 0.18, gx + s * 0.44, y - 0.16, y + 0.16, -0.26, 0.06))
    r = 0.27
    leg = m.half - 0.6
    for x in (-leg, 0.0, leg) if m.wide else (-leg, leg):      # 川に立つ脚と、水際の染み
        m.add("d", LOG_LOW, frustum(x, BENT, [(-DROP + 0.45, r), (-0.6, r)], 8, 0))
        m.add("d", WETWOOD, frustum(x, BENT, [(-DROP, r * 1.02), (-DROP + 0.5, r * 1.02)], 8, 0))
    b = leg - 0.1
    m.add("d", LOG_LOW, box(-m.half + 0.05, m.half - 0.05, BENT - 0.2, BENT + 0.2, -1.02, -0.62), box(-m.half + 0.35, m.half - 0.35, BENT - 0.12, BENT + 0.12, -2.55, -2.25),
          strut((-b, BENT, -3.4), (b, BENT, -1.0), 0.2), strut((b, BENT, -3.4), (-b, BENT, -1.0), 0.2))
    m.shadow(m.half + 0.3, legs=((-leg, r), (leg, r)))


KINDS = {"arch": arch_bridge, "wood": wood_bridge}


# ---------------------------------------------------------------- 描く
def is_front(tag, lay):
    """東か南を向く側の欄干と桁が手前の絵（90 度回した東西では -x の側が南を向く）"""
    return tag == "rl"[lay]


def pool(lay, dims):
    """行灯の足元の光だまり（床の上だけ）: (アルファ, 置ける画素)。道路用は、橋の端で明るい所が切れて見えないように端へ向けて弱める"""
    half, rail_x = dims
    yy, xx = (np.mgrid[0:N, 0:N] + 0.5) / core.SCALE
    p = (xx - N / core.SCALE / 2) / 6.4
    q = (yy - C.ROAD_CY / core.SCALE + TOP * 7.84) / 3.2
    wx, wy = (p + q) / 2, (p - q) / 2
    x, y = (wx, wy) if lay == 0 else (wy, -wx)
    v = np.zeros((N, N))
    for cx in (-rail_x, rail_x):
        for cy in (-LAMP_Y, LAMP_Y):
            r = np.hypot(x - cx, y - cy) / GLOW_R
            v = np.maximum(v, np.where(r < 1, 0.5 + 0.5 * np.cos(math.pi * np.minimum(r, 1)), 0))
    if dims == ROAD:
        t = np.clip((E - np.abs(y)) / GLOW_FADE, 0, 1)
        v *= t * t * (3 - 2 * t)
    return C.dither_alpha(v * GLOW_PEAK), (np.abs(x) < half - 0.3) & (np.abs(y) < E)


def along_ground(lay):
    """画素ごとの、z = 0 の面で見た橋に沿う位置（手前の岸が -5）"""
    yy, xx = (np.mgrid[0:N, 0:N] + 0.5) / core.SCALE
    p, q = (xx - N / core.SCALE / 2) / 6.4, (yy - C.ROAD_CY / core.SCALE) / 3.2
    return (p - q) / 2 if lay == 0 else (-p - q) / 2


def close_edge(img, lay):
    """床の手前の端を 1px 下へ延ばす。細い道の両わきの草や雪との間に、1 列おきに水面がのぞくのを塞ぐ"""
    solid = img[..., 3] == 255
    edge = solid[:-1] & ~solid[1:] & (along_ground(lay)[:-1] < -E + 0.4)
    img[1:][edge] = img[:-1][edge]


def gloom(img, lay):
    """手前の桁の下の縁から下へ、床の裏の暗がりを重ねる（両岸の間だけ）"""
    along = along_ground(lay)
    alpha = np.repeat(np.array(GLOOM, np.uint8), core.SCALE)
    solid = img[..., 3] == 255
    bottom = np.where(solid.any(axis=0), N - 1 - np.argmax(solid[::-1], axis=0), N)
    for x in range(N):
        for k, a in enumerate(alpha, bottom[x] + 1):
            if k < N and abs(along[k, x]) < E - 0.1:
                img[k, x] = (0, 0, 0, a)


def shoot(name, obs):
    """色の絵と、特別な色と影の番号の絵を描く。番号の絵には光も影も要らないので、日の影を切る"""
    scene = bpy.context.scene
    path = os.path.join(R.WORK, name + ".png")
    mask = path[:-4] + "_mask.png"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    masks, keep = C._mask_materials(), [ob.data.materials[0] for ob, _ in obs]
    for (ob, _), mat in zip(obs, keep):
        ob.data.materials[0] = masks[mat.get("special")]
    sun = bpy.data.lights["sun"]
    sun.use_shadow = False
    scene.render.filepath = mask
    bpy.ops.render.render(write_still=True)
    sun.use_shadow = True
    for (ob, _), mat in zip(obs, keep):
        ob.data.materials[0] = mat
    return C.load_rgba8(path).copy(), C.load_rgba8(mask)


def cell(name, kind, lay, snow, dims):
    """(奥の絵, 手前の絵)"""
    core.clear_models()
    m = Model(lay, snow, dims)
    KINDS[kind](m)
    m.banks()
    obs = []
    for i, ((tag, spec), geos) in enumerate(m.parts.items()):
        ob = core.mesh_object(f"onsen{i}", *core.merge(geos), make(spec))
        core.recalc_normals(ob)
        ob.rotation_euler.z = math.radians(90 * lay)
        if tag in "sh":
            ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
        obs.append((ob, tag))
    out = []
    for front in (False, True):
        for ob, tag in obs:
            ob.visible_camera = tag == "h" or is_front(tag, lay) == front
        im, mask = shoot(f"{name}_{'ew' if lay else 'ns'}_{int(snow)}{'f' if front else 'b'}", obs)
        solid = im[..., 3] >= KEEP
        rgb, _ = C.finalize(np.dstack([im[..., :3], np.full(im.shape[:2], 255, np.uint8)]))
        shadow = np.zeros(solid.shape, bool)
        C.apply_special(rgb, im, mask, shadow)
        img = np.dstack([rgb, np.where(solid, 255, 0).astype(np.uint8)])
        img[shadow & solid] = (0, 0, 0, SHADOW_A)
        if front and kind == "arch":           # 奥の絵の床は不透明の画素なので、光だまりは手前の絵に置く
            alpha, where = pool(lay, dims)
            C.put_glow(img, alpha, (alpha > 0) & where & (img[..., 3] == 0))
        if m.wide:
            (gloom if front else close_edge)(img, lay)
        img[img[..., 3] == 0] = (*core.TRANSPARENT, 255)
        out.append(img)
    return out


def sheet(name, kind, road=False):
    """シート name を描く。road = 道路用の広い床"""
    core.set_anchor(C.ROAD_CY)
    eevee = bpy.context.scene.eevee
    samples, eevee.taa_render_samples = eevee.taa_render_samples, SAMPLES
    out = np.zeros((4 * N, (FIRST_COLUMN + 2) * N, 4), np.uint8)
    out[...] = (*core.TRANSPARENT, 255)
    for lay in (0, 1):
        for snow in (0, 1):
            for front, img in enumerate(cell(name, kind, lay, bool(snow), ROAD if road else WALK)):
                r, c = 2 * snow + front, FIRST_COLUMN + lay
                out[r * N:(r + 1) * N, c * N:(c + 1) * N] = img
    core.clear_models()
    eevee.taa_render_samples = samples
    C.save_rgba(R.sheet_path(name + ".png"), warm(out))
    print(f"[sheet] {name}")
