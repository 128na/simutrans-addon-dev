"""歩行者の吊り橋（木の主塔。#1514。catalog.SUSPENSION_BRIDGE）のシートを描く。

橋（obj=bridge）の絵で、シートは 4 行 × 22 列。行 = 夏の奥・夏の手前・雪の奥・雪の手前。列 0・1 の行 0 はアイコンとカーソル（icons.py が書く）、
列 2・3 = 南北・東西の中間、列 4〜 は端で、2 段の坂・1 段の坂・2 段の上り・1 段の上りの各 4 列（向きは DIRS。dat は ami_dat.py の suspension_bridge_dat_text）。
列 20・21 は、谷が 1 段のときの中間の奥の絵（dat が指す。影は谷の深さで変えないので、列 2・3 と同じ絵。手前の絵は列 2・3 を使う）。
床・奥の手すり・主塔の奥の柱・橋台・影（onsen_bridge.py と同じ桁の下の帯。#1729）が奥の絵、手前の手すりと柱・頭上の横木が手前の絵。

形・寸法・色は案 A（docs/records/2026-12-26_ami-onsen-bridges-ideas.md の「歩行者の吊り橋」）で決めた物。座標と材質は温泉街の橋（onsen_bridge.py）と同じで、
橋に沿う向きが y、横が x、上が z（タイル 1 辺 = 10、中心が原点）。端は岸（地面に接する側）を y = -5 に作り、90 度ずつ回す。
z = 0 は、中間と坂の端では床の高さ（岸の地面）、上りの端では平らな地面。索・吊り材・手すりの中段は、Blender で描くと縁が捨てられて切れ切れに
なるので、画面の画素で線を引く（隠れる所は、カメラへの光線が部品に当たるかで決める）。
"""
import math

import bpy
import numpy as np
import onsen_bridge as B
import sheetlib as R
import wa_materials
from mathutils import Matrix, Vector
from onsen_bridge import box, frustum, strut
from sheetlib import cells as C
from sheetlib import core

N = C.CELL
FIRST_COLUMN = 2
SHALLOW_COLUMN = 20            # 谷が 1 段のときの中間（奥の絵だけ使う）
E = core.TILE / 2
H = core.H

# dat の向きの順と、岸（上りの端では、地面に接する側）の方角。start[n] と ramp[n] はどちらも南（ゲームで 4 種 × 4 向きを確かめた）
DIRS = (("n", "south"), ("w", "east"), ("s", "north"), ("e", "west"))
TURN = {"south": 0, "east": 1, "north": 2, "west": 3}       # y = -5 の岸をその方角へ向ける、90 度の回数
# 端の種類（列の順）: 名前 → (坂のマスの深さ, 上りの高さ)
ENDS = (("start2", 2 * H, 0.0), ("start", H, 0.0), ("ramp2", 0.0, 2 * H), ("ramp", 0.0, H))

W = 1.65                       # 床の半幅
RAIL_X = W + 0.02              # 手すりの中心
CX = 1.90                      # 主索と主塔の柱の中心
TOP = B.TOP                    # 床の上面
LOWZ = 1.62                    # 主索のいちばん低い所（中間のマスではこの高さで水平）
TOWER_Y, TOWER_Z = -1.9, 5.6   # 主塔の位置（岸から 3.1）と、主索の載る高さ
ABUT = -1.15                   # 橋台の先の端
HALF = CX + 0.62               # 橋台の半幅
ANCHOR_Y = -4.45               # 控え索の留め
PITCH = 2.5                    # 吊り材と手すりの柱の間隔（タイルの境を避けて半分ずらす）
STATIONS = [-E + PITCH / 2 + PITCH * i for i in range(4)]
BOARD = 0.625                  # 床板の幅
TUCK = 0.06                    # 手前を向く端の、下の縁を引っ込める量
OVER = 0.08                    # 手前の隣のマスの下へ延ばす量。境の画素が両方のマスから半分ずつだと、どちらの絵でも縁として捨てられて穴が開く
COURSE = 0.66                  # 石積みの 1 段
SHADE_K = 0.7                  # 橋の下の影の濃さ（反り橋の帯に対する割合）。高い所の橋なので薄くする（#1729）
PRISM = [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, i + 4, (i + 1) % 4 + 4, (i + 1) % 4) for i in range(4)]   # 四角の断面 2 つ（頂点 4 + 4）をつなぐ面
EYE = Vector((math.sin(math.radians(60)) * math.sqrt(0.5), -math.sin(math.radians(60)) * math.sqrt(0.5), 0.5))   # カメラの方向

STONES = [B.mottled(f"stone{i}", c, 0.10, 2.0) for i, c in enumerate([(0.30, 0.285, 0.25), (0.245, 0.235, 0.21), (0.355, 0.335, 0.29), (0.27, 0.27, 0.25)])]
MORTAR = B.flat("mortar", (0.105, 0.100, 0.088))
COPING = B.mottled("coping", (0.44, 0.42, 0.37), 0.08, 1.4)
CONC = B.mottled("conc", (0.50, 0.49, 0.455), 0.09, 0.9)
PLANKS = [B.mottled(f"plank_grey_{i}", c, 0.08, 1.8) for i, c in enumerate(B.PLANKS["grey"])]
GALV = B.flat("galv", (0.38, 0.395, 0.40), 0.6)
LOG_RAIL = B.mottled("log_rail", *B.LOG[2:])            # マスをまたぐ横木・縁の桁（色は LOG・LOG_LOW と同じ。質感の付け方だけが違う）
LOG_BEAM = B.mottled("log_beam", *B.LOG_LOW[2:])
CASTER = B.flat("caster", (0.4, 0.4, 0.4))     # 線で引く索の、影だけを落とす形

# 部材ごとの違いと古び（#1750。濃さは木造の建物と同じ。wa_materials.py）: 材質 → (材, 濃さ)。石積みは、石 1 つごとの色と目地が形にあるので付けない
_LOOK = wa_materials.Look()
COATS = {B.LOG: ("wood", _LOOK), B.LOG_LOW: ("wood", _LOOK), LOG_RAIL: ("beam", _LOOK), LOG_BEAM: ("beam", _LOOK),
         COPING: ("stone", wa_materials.Look(course=9.0)), **{p: ("plank", _LOOK) for p in PLANKS}}      # 笠石は厚みが 1 段で、3 枚の目地をずらす

# 線の仕上がりの色（案の絵の索の画素から）: (明るい側, 陰の側)。雪の日は白い地面から見分けるため濃い
ROPE = {False: ((194, 196, 196), (150, 152, 153)), True: ((84, 88, 94), (60, 63, 68))}
HANGER = {False: (160, 162, 163), True: (78, 82, 88)}
RAIL_ROPE = {False: (72, 70, 67), True: (72, 71, 72)}
ROPE_SNOW = (212, 212, 221)


def cable_z(y):
    """端のマスの主索: 主塔の頭からマスの境へ放物線で下り、境で水平になる"""
    return LOWZ + (TOWER_Z - LOWZ) * max(0.0, (E - y) / (E - TOWER_Y)) ** 2


class Model(B.Model):
    """札（tag）: d = 床・橋台・脚 / l・r = -x・+x の側の手すりと柱（向きで奥か手前に分かれる） / o = 頭上の横木（手前） /
    c = 影だけを落とす索 / h = 地面に隠れる所の抜き。lines = 画素で引く線 (札, 種類, 点の列)"""

    def __init__(self, turn, snow, end=False, depth=0.0, rise=0.0):
        super().__init__(turn, snow)
        self.is_end, self.depth, self.rise = end, depth, rise
        self.under = (W + 0.12, -0.32)      # 手前の縁の桁の外の面と下端（影の帯の始まり）
        self.slant = B.SLANT if turn < 2 else -B.SLANT      # 岸が手前か奥かで、視線の傾きが逆になる
        # 雪の下の板と笠石は、手前を向く端（y = -5・+5 のどちらか）だけ引っ込めて雪に隠す（端がそろうと、雪の縁に暗い点が並ぶ）
        self.hide = ((0.1, 0.0) if turn < 2 else (0.0, 0.1)) if snow else (0.0, 0.0)
        self.over = 0.0 if end and turn < 2 else OVER       # 岸の側は隣が橋でないので延ばさない
        self.lines = []

    def floor(self, y):
        """床の高さ（上りの端だけ傾く）"""
        return self.rise * (y + E) / (2 * E)

    def at_edge(self, y):
        """タイルの端か。橋の側は、雪の下で引っ込めた板（hide）の端も同じに扱う（まっすぐ切ったままだと、床の角に 1 画素の穴が開く）"""
        return abs(abs(y) - E) < (1e-6 if self.is_end and y < 0 else 0.15)

    def cut(self, y, z):
        """タイルの端を、画面でタイルの境の線に重なる位置へずらす。z は床からの高さ。岸の側は、地面より下をずらさない"""
        if not self.at_edge(y) or (self.is_end and y < 0 and z < 0):
            return y
        return y - self.slant * z

    def ribbon(self, sections):
        """断面 [(x0, x1, y, 床からの z0, z1)] をつないだ帯。手前を向く端は下の縁を少し引っ込める（小口が視線とちょうど平行だと、境に暗い点が並ぶ）"""
        near = -E if self.lay < 2 else E
        push = lambda y, low: math.copysign(self.over - (TUCK if low else 0.0), y) if self.at_edge(y) and y * near > 0 else 0.0
        v = [Vector((x, self.cut(y, z) + push(y, z == z0), z + self.floor(y)))
             for x0, x1, y, z0, z1 in sections for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]
        m = len(sections)
        f = [(0, 1, 2, 3), tuple(4 * (m - 1) + i for i in (3, 2, 1, 0))]
        return v, f + [(4 * j + i, 4 * j + 4 + i, 4 * j + 4 + (i + 1) % 4, 4 * j + (i + 1) % 4) for j in range(m - 1) for i in range(4)]

    def beam(self, x0, x1, y0, y1, z0, z1):
        """橋に沿う部材。床の傾きに沿う。cut でずれる端の手前に節を置く（無いと、傾いた床で長い部材と短い板の面が食い違う）"""
        ys = [y0] + [y for y in (-E + BOARD, E - BOARD) if y0 + 0.1 < y < y1 - 0.1] + [y1]
        return self.ribbon([(x0, x1, y, z0, z1) for y in ys])

    def bar(self, x, w, y0, y1, z0, z1):
        """手すりの横木（中心 x・半幅 w）。床から高いので、端は境の面で縦に切る: 視線に沿って切ると、上りの端で隣の水平な横木と段になる"""
        return [Vector((x + a, y, z + self.floor(y))) for y in (y0, y1) for a, z in ((-w, z0), (w, z0), (w, z1), (-w, z1))], PRISM

    def block(self, x, y, w, z0, z1):
        """床からの高さで置く、まっすぐ立つ角材（半幅 w）"""
        f = self.floor(y)
        return box(x - w, x + w, y - w, y + w, z0 + f, z1 + f)

    def line(self, tag, kind, pts, r=0.0):
        """画素の線。r があれば、床へ影を落とす"""
        self.lines.append((tag, kind, [Vector(p) for p in pts]))
        if r:
            self.add("c", CASTER, *[strut(a, b, 2 * r) for a, b in zip(pts, pts[1:])])


# ---------------------------------------------------------------- 部品
def deck(m, y0):
    """板の床・縁の桁・横梁。y0 から先"""
    n = round((E - y0) / BOARD)
    pitch = (E - y0) / n
    low, high = m.hide[0] if y0 == -E else 0.0, m.hide[1]
    m.add("d", B.GAP, m.beam(-W + 0.04, W - 0.04, y0 + low, E - high, 0.04, TOP - 0.05))
    last = -1
    for i in range(n):
        last = m.rnd.choice([j for j in range(3) if j != last])
        a, b = y0 + i * pitch, E if i == n - 1 else y0 + (i + 1) * pitch
        w = W + m.rnd.choice((0.0, 0.0, 0.05))
        m.add("d", PLANKS[last],
              m.beam(-w, w, a + (low if i == 0 else 0.045), b - (high if i == n - 1 else 0.045), 0.10, TOP))
    m.add("d", LOG_BEAM, *[m.beam(s * W - 0.12, s * W + 0.12, y0, E, -0.32, 0.10) for s in (-1, 1)])
    for y in STATIONS:
        if y > y0:
            f = m.floor(y)
            m.add("d", B.LOG_LOW, box(-CX - 0.06, CX + 0.06, y - 0.14, y + 0.14, f - 0.30, f - 0.02))


def snow_floor(m, y0, half):
    """床の雪: 厚みのある雪と、人の踏んだ低い帯（縁はゆるく曲げ、タイルの境でつながる）"""
    m.add("d", B.SNOW, m.beam(-half, half, y0, E, TOP - 0.02, TOP + 0.16))
    ys = [-E + 0.5 * i for i in range(21)]
    w = lambda y: 0.75 * (1 + 0.10 * math.sin(0.4 * math.pi * y + 0.6) + 0.07 * math.sin(0.6 * math.pi * y))
    m.add("d", B.SNOW_PATH, m.ribbon([(-w(y), w(y), y, TOP, TOP + 0.175) for y in ys]))


def rails(m):
    """手すり: 細い柱・上の横木・中段の索。岸の側は最初の柱で終わる（タイルの端まで延ばすと、宙で切れて控え索の留めにも刺さる）"""
    y0 = STATIONS[0] - 0.13 if m.is_end else -E
    for tag, s in B.SIDES:
        x = s * RAIL_X
        m.add(tag, B.LOG, *[m.block(x, y, 0.13, 0.0, 1.16) for y in STATIONS])
        m.add(tag, LOG_RAIL, m.bar(x, 0.10, y0, E, 1.04, 1.24))
        m.line(tag, "rail", [(x, y, 0.685 + m.floor(y)) for y in (y0, E)], 0.05)
        if m.snow:
            m.add(tag, B.SNOW, m.bar(x, 0.13, y0, E, 1.24, 1.34))
        # 隣のマスの手すりと主索（影だけ）。無いと、床に落ちる影がマスの境ごとに途切れる
        for e in (1,) if m.is_end else (-1, 1):
            a, b = sorted((e * E, e * (E + PITCH)))
            y, f = e * (E + PITCH / 2), m.rise
            m.add("c", CASTER, box(x - 0.10, x + 0.10, a, b, f + 1.04, f + 1.24), box(x - 0.05, x + 0.05, a, b, f + 0.63, f + 0.74),
                  box(x - 0.13, x + 0.13, y - 0.13, y + 0.13, f, f + 1.16), box(s * CX - 0.08, s * CX + 0.08, a, b, f + LOWZ - 0.08, f + LOWZ + 0.08))


def cables(m):
    """主索・控え索・吊り材"""
    ys = [TOWER_Y + (E - TOWER_Y) * i / 16 for i in range(17)] if m.is_end else [-E, E]
    z = (lambda y: m.rise + cable_z(y)) if m.is_end else (lambda y: LOWZ)
    for tag, s in B.SIDES:
        x = s * CX
        for y in STATIONS:
            if not m.is_end or y > TOWER_Y + 1.0:
                m.line(tag, "hanger", [(x, y, m.floor(y) - 0.05), (x, y, z(y))], 0.062)
        m.line(tag, "main", [(x, y, z(y)) for y in ys], 0.080)
        if m.is_end:
            f = m.floor(ANCHOR_Y)
            m.line(tag, "stay", [(x, ANCHOR_Y, f + 0.62), (x, TOWER_Y, m.rise + TOWER_Z)], 0.080)
            m.add(tag, CONC, frustum(x, ANCHOR_Y, [(f + 0.1, 0.42), (f + 0.58, 0.34), (f + 0.70, 0.22)]))
            if m.snow:
                m.add(tag, B.SNOW, frustum(x, ANCHOR_Y, [(f + 0.68, 0.27), (f + 0.78, 0.16)]))


def spread(m, length, k):
    """石の 1 段を長さで割る（段ごとに半分ずらす）"""
    t = -0.6 * (k % 2)
    while t < length - 1e-6:
        a, b = max(t, 0.0), t + m.rnd.choice((1.05, 1.3, 1.55))
        if length - b < 0.35:
            b = length
        if b - a > 0.3:
            yield a, b
        t = b


def masonry(m):
    """石積みの橋台。坂の端では床から下へ、上りの端では地面から床の裏まで積む（上の縁は床に沿って斜め）"""
    low = -m.depth - 0.05
    top = lambda y: m.floor(y) - 0.06
    v = [Vector((x, y, z)) for y in (-E, ABUT) for x, z in ((-HALF, low), (HALF, low), (HALF, m.floor(y)), (-HALF, m.floor(y)))]
    m.add("d", MORTAR, (v, PRISM))
    count = math.ceil((m.depth or m.floor(ABUT)) / COURSE)
    for k in range(count):
        lo, hi = (k * COURSE, (k + 1) * COURSE) if m.rise else (-(k + 1) * COURSE, -k * COURSE)
        lo += 0.06
        hi -= 0.06
        if top(ABUT) - lo > 0.12:
            for a, b in spread(m, 2 * HALF, k):
                m.add("d", m.rnd.choice(STONES), box(-HALF + a + 0.06, -HALF + b - 0.06, ABUT - 0.1, ABUT + 0.07, lo, min(hi, top(ABUT))))
        for s in (-1, 1):
            for a, b in spread(m, ABUT + E, k + 1):
                a, b = -E + a + 0.06, -E + b - 0.06
                if m.rise:      # 床の線がこの段より低い所には置かない
                    a = max(a, -E + (lo + 0.14) * 2 * E / m.rise)
                if b - a < 0.12:
                    continue
                x0, x1 = sorted((s * (HALF - 0.1), s * (HALF + 0.07)))
                q = [Vector((x, y, z)) for x in (x0, x1) for y, z in ((a, lo), (b, lo), (b, min(hi, top(b))), (a, min(hi, top(a))))]
                m.add("d", m.rnd.choice(STONES), (q, PRISM))
    # 笠石: 目地で 3 枚に割る
    m.add("d", MORTAR, m.beam(-HALF, HALF, -E + m.hide[0], ABUT + 0.06, -0.06, TOP - 0.05))
    step = (ABUT + 0.12 + E) / 3
    for i in range(3):
        a, b = -E + i * step, -E + (i + 1) * step
        m.add("d", COPING, m.beam(-HALF - 0.1, HALF + 0.1, a + (0.04 if i else m.hide[0]), b - (0.04 if i < 2 else 0), -0.12, TOP))
    if m.snow:
        m.add("d", B.SNOW, m.beam(-HALF, HALF, -E, ABUT + 0.05, TOP, TOP + 0.16))


def tower(m):
    """主塔: 石の根元に立つ木の柱 2 本、横木 2 本と筋かい。上りの端では、頭を橋の床からの高さにそろえ、根元は斜路の台の上に置く"""
    y, t, f = TOWER_Y, m.rise + TOWER_Z, m.floor(TOWER_Y)
    for tag, s in B.SIDES:
        x = s * CX
        m.add(tag, COPING, frustum(x, y, [(f - 0.1, 0.48), (f + 0.58, 0.40)]))
        m.add(tag, B.LOG, box(x - 0.25, x + 0.25, y - 0.25, y + 0.25, f + 0.5, t + 0.30))
        m.add(tag, GALV, box(x - 0.32, x + 0.32, y - 0.32, y + 0.32, t + 0.28, t + 0.46))      # 索の載る金具
        if m.snow:
            m.add(tag, B.SNOW, frustum(x, y, [(t + 0.46, 0.32), (t + 0.62, 0.19)]))
    low = m.rise + 3.15
    m.add("o", B.LOG, box(-CX - 0.55, CX + 0.55, y - 0.20, y + 0.20, t - 0.62, t - 0.22), box(-CX, CX, y - 0.16, y + 0.16, low, low + 0.32))
    m.add("o", B.LOG_LOW, *[strut((s * CX, y, low + 0.25), (-s * CX, y, t - 0.6), 0.2) for s in (-1, 1)])
    m.add("o", B.LOG_END, *[box(s * (CX + 0.55) - 0.04, s * (CX + 0.55) + 0.04, y - 0.20, y + 0.20, t - 0.62, t - 0.22) for s in (-1, 1)])
    if m.snow:
        m.add("o", B.SNOW, *[box(-a, a, y - w, y + w, z, z + 0.14) for a, z, w in ((CX + 0.5, t - 0.22, 0.18), (CX - 0.25, low + 0.32, 0.15))])


def trestle(m):
    """上りの端の、台から先の床を支える木の脚（横梁の下に 2 列。2 段の高い側には貫と筋かい）"""
    for y in STATIONS[2:]:
        f = m.floor(y) - 0.30
        for x in (-1.3, 1.3):
            m.add("d", COPING, frustum(x, y, [(-0.05, 0.36), (0.22, 0.30)]))
            m.add("d", B.LOG_LOW, box(x - 0.17, x + 0.17, y - 0.17, y + 0.17, 0.15, f + 0.05))
        if f > 1.8:
            m.add("d", B.LOG_LOW, *[strut((s * 1.3, y, 0.55), (-s * 1.3, y, f - 0.15), 0.18) for s in (-1, 1)])


def ground(m):
    """地面に隠れる所を抜く: 手前の岸と、坂のマスの地面・平らな地面"""
    if m.lay < 2:
        m.add("h", B.HOLD, box(-30, 30, -30, -E, -20, 0.08))        # 地面の絵は橋の絵より 1px 上（onsen_bridge.py の banks）
    if m.rise:
        m.add("h", B.HOLD, box(-30, 30, -E, 30, -20, 0.0))
    else:
        v = [Vector((x, y, z)) for x in (-30, 30) for y, z in ((-E, 0.0), (E, -m.depth), (E, -20.0), (-E, -20.0))]
        m.add("h", B.HOLD, (v, PRISM))


def build(m):
    deck(m, ABUT + 0.12 if m.is_end else -E)
    rails(m)
    cables(m)
    if m.is_end:
        masonry(m)
        tower(m)
        ground(m)
        if m.rise:
            trestle(m)
    if m.snow:
        snow_floor(m, ABUT + 0.05 if m.is_end else -E, W - 0.05)


# ---------------------------------------------------------------- 描く
def is_front(tag, turn):
    """東か南を向く側の手すりと柱、頭上の横木が手前の絵"""
    return tag == "o" or tag == ("r" if turn in (0, 3) else "l")


def project(p):
    """世界の点 → セルの中の画素"""
    return (N / 2 + (p.x + p.y) * 6.4 * core.SCALE,
            C.ROAD_CY + (p.x - p.y) * 3.2 * core.SCALE - p.z * core.PX_PER_UNIT * math.sin(math.radians(60)))


def trace(a, b):
    """画面で a から b への 1px の線の画素 (列, 行, 世界の点, 横に長いか)。画素の中心で区切るので、隣のマスの線と重ならずにつながる"""
    pa, pb = project(a), project(b)
    flat = abs(pb[0] - pa[0]) >= abs(pb[1] - pa[1])
    i, j = (0, 1) if flat else (1, 0)
    if pa[i] > pb[i]:
        a, b, pa, pb = b, a, pb, pa
    for u in range(math.ceil(pa[i] - 0.5), math.ceil(pb[i] - 0.5)):
        t = (u + 0.5 - pa[i]) / (pb[i] - pa[i])
        v = math.floor(pa[j] + (pb[j] - pa[j]) * t)
        yield (u, v, a.lerp(b, t), True) if flat else (v, u, a.lerp(b, t), False)


def draw_lines(img, m, tags, tree):
    """索・吊り材・手すりの中段を引く。主索と控え索は、明るい画素の下（急な所は右）に陰の画素を添えて丸みを出す"""
    spin, s = Matrix.Rotation(math.radians(90 * m.lay), 3, "Z"), core.SCALE
    light, dark = ROPE[m.snow]

    def put(x, y, rgb):
        img[y:y + s, x:x + s] = (*rgb, 255)

    for kind in ("rail", "hanger", "main", "stay"):
        for tag, k, pts in m.lines:
            if k != kind or tag not in tags:
                continue
            for a, b in zip(pts, pts[1:]):
                for x, y, p, flat in trace(spin @ a, spin @ b):
                    if tree.ray_cast(p + EYE * 0.02, EYE)[0] is not None:
                        continue
                    if kind in ("rail", "hanger"):
                        put(x, y, RAIL_ROPE[m.snow] if kind == "rail" else HANGER[m.snow])
                        continue
                    put(x, y, light)
                    put(*((x, y + s) if flat else (x + s, y)), dark)
                    along = (spin.transposed() @ p).y
                    if m.snow and kind == "main" and flat and min(abs(along - q) for q in STATIONS) < 0.62:
                        put(x, y - s, ROPE_SNOW)       # 吊り材をつかむ金具のまわりに残る雪


def cell(name, m):
    """(奥の絵, 手前の絵)"""
    core.clear_models()
    build(m)
    obs = []
    for i, ((tag, spec), geos) in enumerate(m.parts.items()):
        ob = core.mesh_object(f"susp{i}", *core.merge(geos), B.make(spec))
        core.recalc_normals(ob)
        if spec in COATS:
            what, look = COATS[spec]
            wa_materials.coat(ob, spec, geos, what, look, B.make, foot=lambda _x, y: m.floor(y))
        ob.rotation_euler.z = math.radians(90 * m.lay)
        if tag == "h":
            ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
        obs.append((ob, tag))
    spin = Matrix.Rotation(math.radians(90 * m.lay), 3, "Z")
    hold, out = B.make(B.HOLD), []
    for front in (False, True):
        seen, keep = [], []
        for ob, tag in obs:
            # 手前の絵では、奥の柱と手すりを抜きにする（頭上の横木が、奥の柱の前に浮いて見えないように）
            hide = front and tag in "lr" and not is_front(tag, m.lay)
            ob.visible_camera = tag == "h" or hide or (tag != "c" and is_front(tag, m.lay) == front)
            if hide:
                keep.append((ob, ob.data.materials[0]))
                ob.data.materials[0] = hold
            if ob.visible_camera:
                seen.append(ob.data)
        im, mask = B.shoot(f"{name}_{'f' if front else 'b'}", obs)
        for ob, mat in keep:
            ob.data.materials[0] = mat
        solid = im[..., 3] >= B.KEEP
        rgb, _ = C.finalize(np.dstack([im[..., :3], np.full(im.shape[:2], 255, np.uint8)]))
        C.apply_special(rgb, im, mask, np.zeros(solid.shape, bool))
        img = np.dstack([rgb, np.where(solid, 255, 0).astype(np.uint8)])
        geo = core.merge([([spin @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]) for me in seen])
        from mathutils.bvhtree import BVHTree  # Blender なしの検査が render を読めるように、描くときに読む
        draw_lines(img, m, [t for t in "lr" if is_front(t, m.lay) == front], BVHTree.FromPolygons(*geo))
        if not front:      # 影は温泉街の橋と同じ、手前の桁の下の帯。谷の深さで位置が変わらない
            B.shade_end(img, m, False, SHADE_K) if m.is_end else B.shade(img, m.lay, m.under, chain=True, k=SHADE_K)
        img[img[..., 3] == 0] = (*core.TRANSPARENT, 255)
        out.append(img)
    return out


def columns():
    """列 → (名前, Model に渡す値)"""
    out = {FIRST_COLUMN + lay: (("ns", "ew")[lay], dict(turn=lay)) for lay in (0, 1)}
    for i, (kind, depth, rise) in enumerate(ENDS):
        for j, (d, bank) in enumerate(DIRS):
            out[FIRST_COLUMN + 2 + 4 * i + j] = (f"{kind}_{d}", dict(turn=TURN[bank], end=True, depth=depth, rise=rise))
    out.update({SHALLOW_COLUMN + lay: (("ns", "ew")[lay] + "_low", dict(turn=lay)) for lay in (0, 1)})
    return out


def sheet(name):
    """シート name を描く"""
    core.set_anchor(C.ROAD_CY)
    eevee = bpy.context.scene.eevee
    samples, eevee.taa_render_samples = eevee.taa_render_samples, B.SAMPLES
    cols = columns()
    out = np.zeros((4 * N, (max(cols) + 1) * N, 4), np.uint8)
    out[...] = (*core.TRANSPARENT, 255)
    bands = {}
    for c, (label, args) in cols.items():
        for snow in (0, 1):
            for front, img in enumerate(cell(f"{name}_{label}_{snow}", Model(snow=bool(snow), **args))):
                if not args.get("end"):
                    bands[(args["turn"], snow, front)] = img
                if front and c >= SHALLOW_COLUMN:
                    continue
                r = 2 * snow + front
                out[r * N:(r + 1) * N, c * N:(c + 1) * N] = img
    # 北と西の端の絵には、手前の中間の影が後から重なる分を見込む（温泉街の橋と同じ）
    ends = {c: (label, a["turn"], (a["depth"], a["rise"]) if a.get("end") else None) for c, (label, a) in cols.items()}
    B.unshade(out, bands, ends, W)
    core.clear_models()
    eevee.taa_render_samples = samples
    C.save_rgba(R.sheet_path(name + ".png"), out)
    print(f"[sheet] {name}")
