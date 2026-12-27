"""温泉街の橋（#1505。catalog.ONSEN_BRIDGES）のシートを描く: 朱塗りの反り橋（四隅の親柱に行灯）arch・木の小橋 wood。

橋（obj=bridge）の絵で、シートは 4 行 × 20 列。行 = 夏の奥・夏の手前・雪の奥・雪の手前。列 0・1 の行 0 がアイコンとカーソル（icons.py が書く）、
列 2 = 南北・列 3 = 東西の中間（2 段下の川を渡る形。前の版の高架の道も同じ列を使う）、列 4〜 は端で、2 段の坂・1 段の坂・2 段の上り・1 段の上りの
各 4 列（向きは DIRS。吊り橋の suspension_bridge.py と同じ並び。dat は ami_dat.py の onsen_bridge_dat_text）。
端は、岸（地面に接する側）を y = -5 に作って 90 度ずつ回す。z = 0 は、坂の端では床の高さ（岸の地面）、上りの端では平らな地面。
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
SHADE_NEAR, SHADE_FADE = 44, 14  # 桁のすぐ下で影に足す濃さと、それが消えるまでの長さ（px）
SOFT = 5                       # 東西の橋の影の下の縁をぼかす長さ（px）
# 行灯の光だまり（手前の絵なので、車や人にも重なる）の半径と、いちばん明るい所の濃さ（31 段のうち）
GLOW_R, GLOW_PEAK = 2.8, 7.0
GLOW_FADE = 1.8                # 道路用の光だまりを、橋の端へ向けて弱める長さ

H = core.H                     # 地面の 1 段
DROP = 2 * H                   # 溝の深さ（2 段）
E = core.TILE / 2              # タイルの端
SLANT = 1.2247                 # 視線に沿って 1 下がるときの奥行きのずれ（床の端を、画面でタイルの境の線にそろえて切る）
SUN = 0.843                    # 日の光が 1 下がるときに進む、東と北への長さ
TOP = 0.24                     # 床の上面（歩道の敷石と同じ高さ）
# 床の半幅と欄干の中心。歩道用は ami_road_narrow_paved の舗装の半幅 2.5 に合わせる。道路用（#1564）は、本体が歩行者を道の縁に描く
# （足元が道の中心の線から画面で 20〜34px。自転車は 38px まで）ので、欄干をマスの縁（32px）に置く
WALK, ROAD = (2.70, 2.72), (4.84, 5.0)
EAVES = (0.40, 5, 16)          # 道路用の反り橋の端で、桁のすぐ下の石を暗くする割合と、そのまま続く長さ・元の色へ戻る長さ（px）
DEEPER = 0.36                  # 道路用の桁を深くする量。手前の自転車の車輪が、桁の下から川の上へのぞくのを隠す
GLOOM = (176,) * 6 + (168, 152, 136, 120, 104, 88, 72, 56, 40, 24)  # 道路用の、手前の桁のすぐ下の暗がりの濃さ（1px ごと。手前の絵）。広い床の裏の陰
LAMP_Y = 4.15                  # 反り橋の親柱の位置。4.5 では、2 マス続けたときに境の行灯の笠がくっついて 1 つの塊に見えた
PAPER_R = 0.25                 # 行灯の紙の半幅。見える面積が旅館の足元の行灯（wa_parts の andon。約 25px）と同じくらいになる太さ
BENT = 0.3                     # 脚の位置。これより手前では、足元が手前の岸に隠れる
SIDES = (("l", -1), ("r", 1))
RAIL, CURB = {"l": "L", "r": "R"}, {"l": "m", "r": "n"}   # 続けて架かる橋の、手すりと地覆の札
STEP = 2.5                     # 木の橋の手すりの柱・丸太の小口の間隔。マスの 1 辺の約数にして、境をまたいでも同じ間隔にする
POSTS = (-5.0, -2.5, 0.0, 2.5)  # マスの両縁に 1 本ずつ（+5 は隣の分）。橋の端では手すりが柱で終わる
POST_OVER = 0                  # 縁の柱を、マスの外へ描く量（px）

# 橋の端。dat の向きの順と、岸（地面に接する側）の方角（suspension_bridge.py と同じ）
DIRS = (("n", "south"), ("w", "east"), ("s", "north"), ("e", "west"))
TURN = {"south": 0, "east": 1, "north": 2, "west": 3}       # y = -5 の岸をその方角へ向ける、90 度の回数
ENDS = (("start2", 2 * H, 0.0), ("start", H, 0.0), ("ramp2", 0.0, 2 * H), ("ramp", 0.0, H))    # 名前 → (坂のマスの深さ, 上りの高さ)
END_BENTS = (BENT, 4.1)        # 木の橋の端の脚の位置（岸の寄りは床が地面に近いので立てない）
COURSE = 0.66                  # 反り橋の端の台の、石積みの 1 段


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
STONES = [mottled(f"stone{i}", c, 0.10, 2.0) for i, c in enumerate([(0.30, 0.285, 0.25), (0.245, 0.235, 0.21), (0.355, 0.335, 0.29), (0.27, 0.27, 0.25)])]   # 吊り橋の橋台と同じ石
MORTAR = flat("mortar", (0.105, 0.100, 0.088))
SNOW = mottled("snow", (0.93, 0.915, 0.97), 0.04, 1.1)
SNOW_PATH = mottled("snow_path", (0.76, 0.755, 0.83), 0.05, 1.4)   # 踏まれた所
FRAME = flat("lamp_frame", (0.050, 0.036, 0.026), 0.6)
PAPER = flat("lamp_paper", (0.85, 0.85, 0.95), 0.4, "light_white")  # 旅館・駅舎の灯り（wa_parts.SHOJI）と同じ材質の色。描いた後に warm_paper.py で橙寄りにする（#1580）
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


def ribbon(sections, cut=True):
    """断面 [(x0, x1, y, z0, z1)] をつないだ帯。タイルの端は end で切る（cut = False は切らない: 画素の帯で切る橋）"""
    v = [Vector((x, end(y, z) if cut else y, z)) for x0, x1, y, z0, z1 in sections for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]
    m = len(sections)
    f = [(0, 1, 2, 3), tuple(4 * (m - 1) + i for i in (3, 2, 1, 0))]
    f += [(4 * j + i, 4 * j + 4 + i, 4 * j + 4 + (i + 1) % 4, 4 * j + (i + 1) % 4) for j in range(m - 1) for i in range(4)]
    return v, f


PRISM = [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, i + 4, (i + 1) % 4 + 4, (i + 1) % 4) for i in range(4)]   # 四角の断面 2 つ（頂点 4 + 4）をつなぐ面


class Model:
    """部品の入れ物。札（tag）: d = 床 / u = 脚 / l・r = -x・+x の側の欄干と桁（向きで奥か手前に分かれる。
    続けて架かる橋では桁だけで、手すりは L・R、地覆は m・n） / h = 岸に隠れる所の抜き。
    end = (深さ, 上りの高さ) は橋の端のマス。lay は 90 度の回数で、2・3 は端だけ"""

    def __init__(self, lay, snow, dims=WALK, end=None):
        self.lay, self.snow, self.end = lay, snow, end
        self.depth, self.rise = end or (0.0, 0.0)
        self.half, self.rail_x = dims
        self.wide = dims == ROAD
        self.chain = False         # 続けて架かる橋（木の小橋）
        self.parts = {}
        self.camber = lambda y: 0.0
        self.rnd = random.Random(1525)

    def add(self, tag, spec, *geos):
        self.parts.setdefault((tag, spec), []).extend(geos)

    def beam(self, x0, x1, y0, y1, z0, z1, n=14, low=None):
        """橋に沿う部材。反り（camber）に沿う。low(y) があれば下端はその高さ"""
        ys = [y0 + (y1 - y0) * i / n for i in range(n + 1)]
        return ribbon([(x0, x1, y, low(y) if low else z0 + self.camber(y), z1 + self.camber(y)) for y in ys], not self.chain)

    def planks(self, name, pitch=0.625):
        """横に渡した床板。3 つの濃さを並べ、板の間に細い暗い目地"""
        self.add("d", GAP, self.beam(-self.half + 0.04, self.half - 0.04, -E, E, 0.04, TOP - 0.05))
        n = int(round(2 * E / pitch))
        last = first = -1
        for i in range(n):
            last = self.rnd.choice([j for j in range(3) if j != last and not (self.chain and i == n - 1 and j == first)])
            first = last if i == 0 else first
            a, b = -E + i * pitch, -E + (i + 1) * pitch
            w = self.half + self.rnd.choice((0.0, 0.0, 0.05))
            self.add("d", mottled(f"plank_{name}_{last}", PLANKS[name][last], 0.08, 1.8),
                     self.beam(-w, w, a + (0 if i == 0 and not self.chain else 0.045), b - (0 if i == n - 1 and not self.chain else 0.045), 0.10, TOP, 1))

    def snow_deck(self, half, path, n=20):
        """雪の床: 厚みのある雪と、人の踏んだ低い帯（縁はゆるく曲げる）"""
        self.add("d", SNOW, self.beam(-half, half, -E, E, TOP - 0.02, TOP + 0.16))
        sec = []
        for i in range(n + 1):
            y = -E + 2 * E * i / n
            w = path * (1 + 0.10 * math.sin(2 * math.pi * y / 10 * 2 + 0.6) + 0.07 * math.sin(2 * math.pi * y / 10 * 3))
            c = self.camber(y)
            sec.append((-w, w, y, TOP + c, TOP + 0.175 + c))
        self.add("d", SNOW_PATH, ribbon(sec, not self.chain))

    def banks(self):
        """岸の地面の中（手前と奥。通りより下）を抜く。手前の岸に隠れる所と、奥の岸の壁の外は描かない。
        地面の絵は橋の絵（ROAD_CY）より 1px 上なので、手前の岸はその分高くして、影と桁の端が岸の縁へ 1px 出るのを防ぐ
        （橋の外は 0.12。橋の下は 0.08 まで: 0.12 では地覆と桁の間に 1px の欠けが出た）"""
        w = self.half + 0.4
        self.add("h", HOLD, box(-w, w, -30, -E, -20, 0.08), box(w, 30, -30, -E, -20, 0.12), box(-30, -w, -30, -E, -20, 0.12), box(-30, 30, E, 30, -20, 0))

    def floor(self, y):
        """端のマスの床の高さ（上りの端だけ傾く。マスの外は平ら）"""
        return self.rise * min(1.0, max(0.0, (y + E) / (2 * E)))

    def ground(self, y):
        """端のマスの地面の高さ"""
        return -self.depth * (y + E) / (2 * E)

    def tilt(self):
        """上りの端で、床と手すりを床の傾きに沿わせる（脚・台・地面はそのまま）"""
        for (tag, _), geos in self.parts.items():
            if tag not in "uh":
                geos[:] = [([Vector((p[0], p[1], p[2] + self.floor(p[1]))) for p in v], f) for v, f in geos]

    def soil(self):
        """端のマスで、地面に隠れる所を抜く（岸と、坂か平らな地面。手前の岸は banks と同じく 1px 高く）"""
        self.add("h", HOLD, box(-30, 30, -30, -E, -20, 0.08 if self.lay < 2 else 0.0))
        low = self.ground(E)
        v = [Vector((x, y, z)) for x in (-30, 30) for y, z in ((-E, 0.0), (E, low), (E, -20.0), (-E, -20.0))]
        self.add("h", HOLD, (v, PRISM))
        if self.rise:
            self.add("h", HOLD, box(-30, 30, E, 30, -20, 0.0))

    def repeat(self):
        """前後のマスの分も並べて、1 本の長い橋にする（境の部材の切れ目と、隣から落ちる影の欠けを無くす）"""
        for (tag, _), geos in self.parts.items():
            if self.end and tag == "u":
                continue
            geos += [([Vector((p[0], p[1] + d, p[2])) for p in v], f) for v, f in list(geos) for d in (-2 * E, 2 * E)]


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


def arch_curve(wide):
    """反り橋の (反り, 弓形の桁の下端。端が深く、真ん中が浅い)"""
    camber = lambda y: 0.42 * (1 - min(1.0, abs(y) / E) ** 2)
    return camber, lambda y: -0.62 - (DEEPER if wide else 0) + camber(y) - 1.75 * (abs(y) / E) ** 2.2


def arch_bridge(m):
    """朱塗りの反り橋: 反りのある床と弓形の桁（脚なし）、中央の柱に擬宝珠、四隅の親柱に行灯"""
    m.camber, low = arch_curve(m.wide)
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
    m.under = (m.half + 0.03, -0.62 - (DEEPER if m.wide else 0))


def wood_bridge(m):
    """丸太と板の小橋: 手すりは横木 2 段、桁は丸太、1 マスに 1 列の筋かいのある脚。
    1〜3 マスで架かり、どのマスも同じ絵なので、手すりと桁は境で切らず、柱・小口・脚は境をまたいで等間隔に並べる（端の親柱は無い）"""
    m.chain = True
    m.under = (m.half - 0.02, -0.58 - (DEEPER if m.wide else 0))
    m.planks("grey")
    if m.snow:
        m.snow_deck(m.half - 0.12, 3.0 if m.wide else 1.35)
    for tag, s in SIDES:
        x = s * m.rail_x
        side = lambda w, z0, z1: m.beam(x - w / 2, x + w / 2, -E, E, z0, z1)
        m.add(CURB[tag], LOG, side(0.30, 0.16, 0.44))
        m.add(RAIL[tag], LOG, side(0.20, 0.74, 0.96), side(0.34, 1.22, 1.48))
        for y in POSTS:
            m.add(RAIL[tag], LOG, frustum(x, y, [(-0.30, 0.20), (1.60, 0.20)], 8, math.pi / 8))
            m.add(RAIL[tag], SNOW if m.snow else LOG_END, frustum(x, y, [(1.60, 0.20), (1.72 if m.snow else 1.65, 0.16)], 8, math.pi / 8))
        if m.snow:
            m.add(RAIL[tag], SNOW, side(0.32, 1.48, 1.62))
        gx = s * (m.half - 0.22)
        m.add(tag, LOG_LOW, m.beam(gx - 0.2, gx + 0.2, -E, E, -0.58 - (DEEPER if m.wide else 0), 0.06))
        for y in POSTS:                        # 横に渡した丸太の小口（柱と柱の間）
            y += STEP / 2
            m.add(tag, LOG_END, box(gx + s * 0.18, gx + s * 0.44, y - 0.16, y + 0.16, -0.26, 0.06))
    r = 0.27
    leg = m.half - 0.6
    if m.end:
        bents(m, leg, r)
        m.repeat()
        m.tilt()
        return
    for x in (-leg, 0.0, leg) if m.wide else (-leg, leg):      # 川に立つ脚と、水際の染み
        m.add("u", LOG_LOW, frustum(x, BENT, [(-DROP + 0.45, r), (-0.6, r)], 8, 0))
        m.add("u", WETWOOD, frustum(x, BENT, [(-DROP, r * 1.02), (-DROP + 0.5, r * 1.02)], 8, 0))
    b = leg - 0.1
    m.add("u", LOG_LOW, box(-m.half + 0.05, m.half - 0.05, BENT - 0.2, BENT + 0.2, -1.02, -0.62), box(-m.half + 0.35, m.half - 0.35, BENT - 0.12, BENT + 0.12, -2.55, -2.25),
          strut((-b, BENT, -3.4), (b, BENT, -1.0), 0.2), strut((b, BENT, -3.4), (-b, BENT, -1.0), 0.2))
    m.repeat()


def bents(m, leg, r):
    """木の橋の端の脚: 中間のマスと同じ太さの柱と梁を、床の下から地面まで。高い所だけ筋かいを入れる"""
    for y in END_BENTS:
        top, foot = m.floor(y) - 0.6, m.ground(y)
        if top - foot < 0.3:
            continue
        for x in (-leg, 0.0, leg) if m.wide else (-leg, leg):
            m.add("u", LOG_LOW, frustum(x, y, [(foot - 0.3, r), (top, r)], 8, 0))
        m.add("u", LOG_LOW, box(-m.half + 0.05, m.half - 0.05, y - 0.2, y + 0.2, top - 0.42, top - 0.02))
        if top - foot > 1.9:
            m.add("u", LOG_LOW, *[strut((s * (leg - 0.1), y, foot + 0.35), (-s * (leg - 0.1), y, top - 0.4), 0.2) for s in (-1, 1)])


def masonry(m, half):
    """反り橋の端の石積みの台: 地面から床の裏まで。側面と、川の側の面"""
    top = lambda y: m.floor(y) - 0.10
    low = min(0.0, -m.depth) - 0.12
    v = [Vector((x, y, z)) for y in (-E, E - 0.05) for x, z in ((-half, low), (half, low), (half, top(y)), (-half, top(y)))]
    m.add("u", MORTAR, (v, PRISM))

    def spread(length, k):
        t = -0.6 * (k % 2)
        while t < length - 1e-6:
            a, b = max(t, 0.0), t + m.rnd.choice((1.05, 1.3, 1.55))
            b = length if length - b < 0.35 else b
            if b - a > 0.3:
                yield a, b
            t = b

    for k in range(math.ceil(max(m.depth, m.rise) / COURSE)):
        lo, hi = (k * COURSE, (k + 1) * COURSE) if m.rise else (-(k + 1) * COURSE, -k * COURSE)
        lo, hi = max(low, lo + (0.06 if k or not m.rise else -0.12)), hi - 0.06
        if top(E) - lo > 0.12:
            for a, b in spread(2 * half, k):
                m.add("u", m.rnd.choice(STONES), box(-half + a + 0.05, -half + b - 0.05, E - 0.2, E, lo, min(hi, top(E))))
        for s in (-1, 1):
            for a, b in spread(2 * E, k + 1):
                a, b = -E + a + 0.05, -E + b - 0.05
                if m.rise:      # 床の線がこの段より低い所には置かない
                    a = max(a, -E + (lo + 0.24) * 2 * E / m.rise)
                if b - a < 0.12:
                    continue
                x0, x1 = sorted((s * (half - 0.1), s * (half + 0.05)))
                q = [Vector((x, y, z)) for x in (x0, x1) for y, z in ((a, lo), (b, lo), (b, min(hi, top(b))), (a, min(hi, top(a))))]
                m.add("u", m.rnd.choice(STONES), (q, PRISM))


def arch_end(m):
    """反り橋の端: 反りも灯りも無い床と欄干を、石積みの台に載せる。欄干は橋と同じ位置の親柱で終わる"""
    m.chain = True
    m.planks("warm")
    if m.snow:
        m.snow_deck(m.half - 0.12, 3.0 if m.wide else 1.35)
    for tag, s in SIDES:
        x = s * m.rail_x
        m.add(CURB[tag], VERMILION, m.beam(x - 0.16, x + 0.16, -E, E, 0.12, 0.46))
    m.repeat()
    for tag, s in SIDES:        # 桁と欄干はマスの中で閉じる（続けて並べない。橋の弓形の桁とは、つなぎ目で突き合わせる）
        x, gx = s * m.rail_x, s * (m.half - 0.12)
        m.add(tag, VERMILION_LOW, m.beam(gx - 0.15, gx + 0.15, -E, E, -0.62 - (DEEPER if m.wide else 0), 0.10))
        side = lambda w, z0, z1: m.beam(x - w / 2, x + w / 2, -LAMP_Y - 0.05, LAMP_Y + 0.05, z0, z1)
        m.add(RAIL[tag], VERMILION, side(0.22, 0.80, 1.02), side(0.32, 1.28, 1.54))
        for y in (-LAMP_Y, 0.0, LAMP_Y):
            m.add(RAIL[tag], VERMILION, box(x - 0.25, x + 0.25, y - 0.25, y + 0.25, -0.1, 1.78))
            m.add(RAIL[tag], SNOW if m.snow else BRONZE, frustum(x, y, [(1.78, 0.29), (1.88, 0.29), (1.98, 0.10)]))
        for y in (-2.75, -1.4, 1.4, 2.75):
            m.add(RAIL[tag], VERMILION, box(x - 0.15, x + 0.15, y - 0.15, y + 0.15, 0.3, 1.4))
        if m.snow:
            m.add(RAIL[tag], SNOW, side(0.30, 1.54, 1.68))
        for y in (-3.0, -1.5, 1.5, 3.0):
            m.add(tag, PLASTER, box(gx + s * 0.1, gx + s * 0.42, y - 0.17, y + 0.17, -0.34, -0.02))
        if m.lay < 2 and is_front(tag, m.lay):      # 橋の弓形の桁の足元。橋の絵は手前の岸に隠れる所を描かないので、台のわきに出る分を補う
            camber, low = arch_curve(m.wide)
            m.add(tag, VERMILION_LOW, ribbon([(gx - 0.15, gx + 0.15, E + t, low(t - E), camber(t - E) - 0.2) for t in (0.0, 0.4, 0.8, 1.2, 1.6, 2.0, 2.4)], False))
    m.under = (m.half + 0.03, -0.62 - (DEEPER if m.wide else 0))
    m.tilt()
    masonry(m, m.half - 0.02)


KINDS = {"arch": arch_bridge, "wood": wood_bridge}
END_KINDS = {"arch": arch_end, "wood": wood_bridge}


# ---------------------------------------------------------------- 描く
def is_front(tag, lay):
    """東か南を向く側の欄干と桁が手前の絵（90 度回した東西では -x の側が南を向く。180 度・270 度ではその逆）"""
    return tag in ("rRn", "lLm", "lLm", "rRn")[lay]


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


def own(lay, drop=0):
    """画面のうち、このマスが描く帯（手前の岸の線から奥の岸の線まで）。隣のマスの帯と、隙間も重なりも無く並ぶ。
    drop = 1 は、橋の絵より 1px 上に描かれる地面にそろえる（通りより下の物と影。手前の岸の縁に出ない）"""
    along = along_ground(lay) - drop / core.SCALE / 6.4      # 1px 下の画素での位置
    return (along >= -E) & (along < E)


def on_plane(turn, z0, z1, down=0):
    """画素ごとの、岸で高さ z0・反対の端で z1 の面の上の位置: (岸からの向きの l, 世界の横の位置 w。南北の橋は東、東西の橋は北が +)。
    down = 1px 下の画素で見る（own の drop と同じ）"""
    yy, xx = (np.mgrid[0:N, 0:N] + 0.5) / core.SCALE
    lift = 16 / H / 3.2                                   # 高さ 1 の画面のずれ（1 段 = 16px）
    p, q = (xx - N / core.SCALE / 2) / 6.4, (yy + down / core.SCALE - C.ROAD_CY / core.SCALE) / 3.2
    a, b = lift * (z0 + z1) / 2, lift * (z1 - z0) / (2 * E)
    if turn % 2 == 0:                                     # l = ±(北)
        s = 1 if turn == 0 else -1
        t = (p - q - a) / (2 + b * s)
    else:                                                 # l = ∓(東)
        s = -1 if turn == 1 else 1
        t = (p + q + a) / (2 - b * s)
    return s * t, p - t


def own_end(turn, z0, z1, drop=0):
    """own と同じ帯を、傾いた床・坂の地面で。隣のマスの own と、境の 1 行を取り合わない"""
    along = on_plane(turn, z0, z1, drop)[0] * (1 if turn < 2 else -1)
    return (along >= -E) & (along < E)


def below(m):
    """端のマスで、画素が手前の桁の下端の線から何 px 下か"""
    yy, xx = (np.mgrid[0:N, 0:N] + 0.5) / core.SCALE
    p = (xx - N / core.SCALE / 2) / 6.4
    x, z = m.under
    near = x if m.lay % 2 == 0 else -x                    # 手前の桁の、世界の横の位置（南北は東・東西は南）
    t = p - near
    at = np.clip(t if m.lay in (0, 3) else -t, -E, E)
    return yy - C.ROAD_CY / core.SCALE - 3.2 * ((near - t) if m.lay % 2 == 0 else (t - near)) + 16 / H * (z + m.rise * (at + E) / (2 * E))


def shade_end(img, m, dark):
    """端のマスの影: 中間のマスの帯（shade）と同じ濃さを、そのマスの地面（坂か平ら）の、床の影の落ちる所に置く。
    dark = 道路用の、桁のすぐ下の暗がりも重ねる（中間のマスでは手前の絵にある）"""
    l, w = on_plane(m.lay, 0.0, -m.depth, 1)
    v = below(m)
    gap = (m.depth + m.rise) * (np.clip(l, -E, E) + E) / (2 * E)       # 地面から床まで
    a = SHADOW_A + SHADE_NEAR * np.clip(1 - v / SHADE_FADE, 0, 1)
    if m.lay % 2 == 0:
        a = a * ((w > -m.half) & (w < np.minimum(E, m.half + 0.3 + SUN * gap)))
    else:
        a = a * np.clip((w - (SUN * gap - m.half - 0.3)) * 3.2 / SOFT + 1, 0, 1) * (w < E)
    if dark:
        g = np.array(GLOOM + (0,))[np.clip(np.floor(v), 0, len(GLOOM)).astype(int)] * (np.abs(w) <= m.half)
        a = 255 - (255 - a) * (255 - g) / 255
    where = (np.abs(l) < E) & (v >= -2) & (img[..., 3] == 0) & (a >= 8)
    img[where] = np.dstack([np.zeros((N, N, 3)), a]).astype(np.uint8)[where]


def rail_span(x):
    """手すりの、このマスが描く縦の帯。手すりは立っているので、岸の線でなく、マスの端に立つ縦の線で切る"""
    x0 = int(round(N / 2 + 6.4 * core.SCALE * (x - E)))
    out = np.zeros((N, N), bool)
    out[:, x0 - POST_OVER * core.SCALE:x0 + int(round(12.8 * core.SCALE * E)) + POST_OVER * core.SCALE] = True
    return out


def taper(lay, v, x, wide_front):
    """影をマスの端へ向けて薄くする割合: (橋に沿って変わらない分, 岸の壁の上の分)。どちらも、桁の下の縁（v = 0）で 1、マスの端で 0。
    マスの端の先は隣の川と壁の絵に隠れるので、濃いまま届くと、水面は斜めの線、壁は縦の線で切れて見える"""
    ease = lambda far, near: (lambda t: t * t * (3 - 2 * t))(far / np.maximum(far + near, 1e-6))      # far = マスの端まで、near = 桁から（px）
    yy, xx = (np.mgrid[0:N, 0:N] + 0.5) / core.SCALE
    col = (xx - N / core.SCALE / 2) * (1 if lay == 0 else -1)
    down = yy - C.ROAD_CY / core.SCALE
    near = np.maximum(v, 0)
    strip = np.ones((N, N))
    if lay == 0 and not wide_front:            # lay 0 だけ、水面の影をマスの端より手前で終える（lay 1 の影は桁の少し下で終わり、道路用の手前の暗がりも短い）
        strip = ease(np.maximum(3.2 * (2 * E - col / 6.4) + 7.84 * DROP - down, 0), near)
    up = np.maximum(col / 2 - down, 0)          # 奥の岸の壁の、水面からの高さ（続けて架かる橋では隣のマスの水面）
    n = np.minimum(up, np.maximum(near, col - 6.4 * (x + E)))
    return strip, np.where(n > 0, ease(np.maximum(64 - col, 0), n), 1.0)


def steps(a):
    """0〜1 の濃さ → 本体の 32 段。計算が粗くなる 8・16・24 段は 1 つ下げる（cells.dither_alpha と同じ）"""
    lv = np.clip(np.round(a * 32), 0, 31).astype(int)
    return lv - np.isin(lv, (8, 16, 24))


def shade(img, lay, under, wide_front=None, curved=False, soft_ends=True):
    """水と奥の岸の壁に落ちる影と、桁の下の暗がりを、橋に沿って変わらない 1 本の帯で img の透明な所に置く。
    薄くする前の濃さは手前の桁の下端の線から下への長さだけで決め、own の帯で切るので、続けて架けても境で切れず、岸の壁の上でも同じ帯が続く。
    under = 手前の桁の外の面の (横の位置, 下端の高さ)。wide_front = 道路用の手前の絵の暗がり（桁の線からの濃さの表）
    soft_ends = マスの端へ向けて薄くする（taper）。続けて架かる橋（curved でない）では、壁の上で薄くした分を奥のマスの絵が補う:
    手前の岸の線より手前に置くので、橋が続けば手前のマスの影に重なって元の濃さになり、続かなければ、後から描かれる手前の岸の地面に隠れる"""
    yy, xx = (np.mgrid[0:N, 0:N] + 0.5) / core.SCALE
    p = (xx - N / core.SCALE / 2) / 6.4 * (1 if lay == 0 else -1)
    line = lambda x, z: C.ROAD_CY / core.SCALE + 3.2 * (2 * x - p) - 7.84 * z      # 手前の側の横の位置 x・高さ z の線の、画面の縦の位置
    x, z = under
    v = yy - line(x, z)
    if wide_front:
        # 描いた桁の下の縁から始める（弓形の桁は縁に沿う）
        solid = img[..., 3] == 255
        bottom = (N - np.argmax(solid[::-1], axis=0)) / core.SCALE
        below = np.where(solid.any(axis=0), yy - bottom, v)
        v = np.where(v < 0, np.where(curved, below, np.minimum(v, below)), below)
        a = np.array(wide_front + (0,))[np.clip(np.floor(v), 0, len(wide_front)).astype(int)] * (v >= 0)
    else:
        # 影の外の縁: 南北は +x（東）へ伸びて、マスの縁まで（その先は隣の川の絵に隠れる）。東西は奥（北）へ伸びるので、桁の少し下で終わる
        edge = line(E, -DROP) if lay == 0 else line(x + 0.3 - SUN * DROP, -DROP)
        soft = 1e-6 if lay == 0 else SOFT
        a = (SHADOW_A + SHADE_NEAR * np.clip(1 - v / SHADE_FADE, 0, 1)) * np.clip((edge + soft - yy) / soft, 0, 1)
    # 桁の線より上は、弓形の桁の下の口（curved）と、岸の壁に残る数 px だけ。床の高さの帯（own の drop 0）とも重なる所に限る:
    # 1px 上の帯だけで切ると、奥の岸の道や隣のマスの床の縁に、暗い短い線が出る
    # 2 つの帯の差の 1 行は、マスの幅の外（岸の壁の、橋の外）では手前のマスでなく奥のマスが持つ。手前のマスが持つと、奥の岸の縁に暗い線が橋の外まで伸びる
    ground, deck, col = own(lay, 1), own(lay), (xx if lay == 0 else N / core.SCALE - xx) - N / core.SCALE / 2
    band = (ground & deck) | (ground & ~deck & (col < 64)) | (deck & ~ground & (col >= 0))
    where = band & ((v >= 0) | (own(lay) & (v > (-30 if curved else -8)))) & (img[..., 3] == 0) & (a >= 8)
    if soft_ends:
        strip, wall = taper(lay, v, x, wide_front)
        base = np.ceil((np.floor(a) - 7) / 8).clip(0)      # 本体の段（unshade の level と同じ丸め）
        level = lambda k: np.where(k < 1, steps(base / 32 * k), base).astype(int)
        own_lv, full = level(strip * wall), level(strip)
        a = np.where(strip * wall < 1, np.where(own_lv > 0, 7 + 8 * own_lv, 0), a)
        if not curved:
            rest = np.where(where, steps(1 - (1 - full / 32) / (1 - own_lv / 32)), 0)
            rest = np.roll(rest, (32 * core.SCALE, (-64 if lay == 0 else 64) * core.SCALE), (0, 1))
            add = (rest > 0) & (img[..., 3] == 0) & ~where
            img[add] = np.dstack([np.zeros((N, N, 3)), 7 + 8 * rest]).astype(np.uint8)[add]
        where &= a >= 8
    img[where] = np.dstack([np.zeros((N, N, 3)), a]).astype(np.uint8)[where]


def close_edge(img, lay):
    """床の手前の端を 1px 下へ延ばす。細い道の両わきの草や雪との間に、1 列おきに水面がのぞくのを塞ぐ"""
    solid = img[..., 3] == 255
    edge = solid[:-1] & ~solid[1:] & (along_ground(lay)[:-1] < -E + 0.4)
    img[1:][edge] = img[:-1][edge]


def specks(solid):
    """まわりに何も無い 1〜2 画素の点（隣のマスの床に大半が隠れる脚の先など）"""
    pad = np.pad(solid, 1)
    around = sum(np.roll(pad, (i, j), (0, 1)).astype(int) for i in (-1, 0, 1) for j in (-1, 0, 1))
    return (pad & (around <= 2))[1:-1, 1:-1]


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


def groups_of(m, kind):
    """部品の種類 → 残す画素"""
    if not m.end:
        return {"dmn": own(m.lay), "ulr": own(m.lay, 1), "L": rail_span(-m.rail_x), "R": rail_span(m.rail_x)}
    every = np.ones((N, N), bool)
    side = m.rail_x if m.lay < 2 else -m.rail_x           # 180 度回すと、-x の側が東・北へ来る
    return {"dmn": own_end(m.lay, 0.0, m.rise), "lr": every if kind == "arch" else own_end(m.lay, 0.0, m.rise, 1), "u": every, "L": rail_span(-side), "R": rail_span(side)}


def classes(name, obs, groups):
    """続けて架かる橋で、画素ごとに、いちばん多く覆う部品の種類を求め、その種類の切り方でこのマスの分だけを残す"""
    masks, mats = C._mask_materials(), [ob.data.materials[0] for ob, _ in obs]
    path = os.path.join(R.WORK, name + "_id.png")
    cover = []
    for tags in groups:
        for ob, tag in obs:
            ob.data.materials[0] = masks["light_white" if tag in tags else None]
        bpy.context.scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        cover.append(C.load_rgba8(path)[..., 3].astype(int))
    for (ob, _), mat in zip(obs, mats):
        ob.data.materials[0] = mat
    return np.take_along_axis(np.stack(list(groups.values())), np.argmax(np.stack(cover), axis=0)[None], 0)[0]


def cell(name, kind, lay, snow, dims, end=None):
    """([奥の絵, 手前の絵], 影をマスの端で薄くする前の同じ 2 枚)。end = 橋の端の (深さ, 上りの高さ)"""
    core.clear_models()
    m = Model(lay, snow, dims, end)
    (END_KINDS if end else KINDS)[kind](m)
    if end:
        m.soil()
    elif not m.chain:
        m.banks()
    obs = []
    for i, ((tag, spec), geos) in enumerate(m.parts.items()):
        ob = core.mesh_object(f"onsen{i}", *core.merge(geos), make(spec))
        core.recalc_normals(ob)
        ob.rotation_euler.z = math.radians(90 * lay)
        if tag == "h":
            ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
        obs.append((ob, tag))
    out, plain = [], []
    for front in (False, True):
        for ob, tag in obs:
            ob.visible_camera = tag == "h" or is_front(tag, lay) == front
        shot = f"{name}_{int(snow)}{'f' if front else 'b'}"
        im, mask = shoot(shot, obs)
        solid = drawn = im[..., 3] >= KEEP
        if m.chain:
            solid &= classes(shot, obs, groups_of(m, kind))
            solid &= ~specks(solid)
        rgb, _ = C.finalize(np.dstack([im[..., :3], np.full(im.shape[:2], 255, np.uint8)]))
        C.apply_special(rgb, im, mask, np.zeros(solid.shape, bool))
        img = np.dstack([rgb, np.where(solid, 255, 0).astype(np.uint8)])
        if front and kind == "arch" and not end:           # 奥の絵の床は不透明の画素なので、光だまりは手前の絵に置く
            alpha, where = pool(lay, dims)
            C.put_glow(img, alpha, (alpha > 0) & where & (img[..., 3] == 0))
        if m.wide and not front and lay < 2:
            close_edge(img, lay)
        if end:
            if not front and kind == "arch" and m.wide:       # 石の台は、桁の下だけ暗い（中間のマスの暗がりと続く）
                k, flat_px, fade = EAVES
                v = below(m)
                dim = np.where(v < 0, 1, k + (1 - k) * np.clip((v - flat_px) / (fade - flat_px), 0, 1))
                hit = solid & (v >= 0)
                img[hit, :3] = (img[..., :3] * dim[..., None])[hit].astype(np.uint8)
            if not front and (kind == "wood" or lay % 2 == 0):    # 反り橋の東西の端は、影が台の裏に隠れる
                shade_end(img, m, m.wide and kind == "wood")
        plain.append(img.copy())
        if not end and (m.wide or not front):
            for im, soft_ends in ((img, True), (plain[-1], False)):
                shade(im, lay, m.under, GLOOM if front else None, not m.chain, soft_ends)
        out.append(img)
    if m.chain:           # 隣のマスが描く桁と柱に、このマスの影と脚を重ねない（境の柱の根元に黒い点が出る）。drawn は手前の絵の、切る前の覆い
        for back, near in (out, plain):
            mine = near[..., 3] == 255
            back[drawn & ~mine & (below(m) >= 16 / H * m.under[1])] = 0       # 床の縁より下だけ（床まで消すと、岸につながる所で穴になる）
            near[drawn & ~mine] = 0
            back[drawn & (back[..., 3] < 255)] = 0
    for img in out + plain:
        img[img[..., 3] == 0] = (*core.TRANSPARENT, 255)
    return out, plain


def columns():
    """列 → (名前, 90 度の回数, 端の (深さ, 上りの高さ))"""
    out = {FIRST_COLUMN + lay: (("ns", "ew")[lay], lay, None) for lay in (0, 1)}
    for i, (label, *end) in enumerate(ENDS):
        for j, (d, bank) in enumerate(DIRS):
            out[FIRST_COLUMN + 2 + 4 * i + j] = (f"{label}_{d}", TURN[bank], tuple(end))
    return out


def unshade(out, bands, cols, half):
    """奥の端（岸が北・西）の絵に、手前の橋のマスが後から重ねる影の帯の分を見込む。帯は岸の壁に落ちる影なので、端の絵の上では余分になる。
    端の影は帯の分だけ薄くし（2 重に暗くなる四角が出ない）、台の側面と脚は帯の分だけ明るくしておく（帯の形に黒く抜けて、穴に見えない）。
    bands = (90 度の回数, 雪, 手前) → 橋のマスの絵。影をマスの端で薄くする前の物を使う（端の絵は #1633 で変えていない）"""
    px = lambda v: int(round(v * core.SCALE))
    p = ((np.mgrid[0:N, 0:N][1] + 0.5) / core.SCALE - N / core.SCALE / 2) / 6.4
    empty = lambda img: np.all(img[..., :3] == core.TRANSPARENT[:3], axis=2)
    level = lambda a: np.where((a > 0) & (a < 255), (31 - (255 - a.astype(int)) // 8) / 32, 0)      # 本体が重ねる濃さ
    for c, (_, turn, end) in cols.items():
        if not end or turn < 2:
            continue
        side = p >= half - E if turn == 2 else p <= E - half                 # 川の側の面（橋の真下）は暗いままにする
        dx, dy = px(64 if turn == 2 else -64), px(-32 + 16 * end[1] / H)     # 橋のマスから見て、北（画面の右上）か西（左上）のマス
        for snow in (0, 1):
            keep = np.ones((N, N))
            for front in (0, 1):
                keep *= 1 - np.roll(level(bands[turn % 2, snow, front][..., 3]), (-dy, -dx), (0, 1))
            view = out[2 * snow * N:(2 * snow + 1) * N, c * N:(c + 1) * N]
            hit = (keep < 1) & side & (view[..., 3] == 255) & ~empty(view)
            gain = np.minimum(1 / keep, 250 / np.maximum(1, view[..., :3].max(axis=2)))      # 明るさが足りない所も、色合いは保つ
            rgb = (view[..., :3] * gain[..., None]).astype(np.uint8)
            rgb, _ = C.finalize(np.dstack([rgb, np.full((N, N), 255, np.uint8)]))
            view[hit, :3] = rgb[hit]
            a = view[..., 3].astype(float)
            soft = (keep < 1) & (a < 255) & (a > 0)
            left = np.clip(255 * (1 - (1 - a / 255) / keep), 0, 254)
            view[soft, 3] = left[soft].astype(np.uint8)
            view[soft & (left < 8)] = (*core.TRANSPARENT, 255)


def sheet(name, kind, road=False):
    """シート name を描く。road = 道路用の広い床"""
    core.set_anchor(C.ROAD_CY)
    eevee = bpy.context.scene.eevee
    samples, eevee.taa_render_samples = eevee.taa_render_samples, SAMPLES
    cols = columns()
    out = np.zeros((4 * N, (max(cols) + 1) * N, 4), np.uint8)
    out[...] = (*core.TRANSPARENT, 255)
    bands = {}
    for c, (label, turn, end) in cols.items():
        for snow in (0, 1):
            imgs, plain = cell(f"{name}_{label}", kind, turn, bool(snow), ROAD if road else WALK, end)
            if not end:
                bands.update({(turn, snow, front): img for front, img in enumerate(plain)})
            for front, img in enumerate(imgs):
                r = 2 * snow + front
                out[r * N:(r + 1) * N, c * N:(c + 1) * N] = img
    unshade(out, bands, cols, (ROAD if road else WALK)[0])
    core.clear_models()
    eevee.taa_render_samples = samples
    C.save_rgba(R.sheet_path(name + ".png"), warm(out))
    print(f"[sheet] {name}")
