"""車庫の案の部品（#1219）。Blender の中で動く。sheetlib は読むだけで、書き換えない。

形は入口を南（-y）に置いた座標（タイル 1 辺 = 10、中心が原点、z は上）で書く。画面では水平 1 ≈ 6.4〜7.2px、高さ 1 ≈ 7.8px なので、
部品は 0.28 より細くしない（2px）。付ける札（tag）で、向きごとに奥と手前のどちらの絵に入るかが決まる（draw_ideas.layer）:
    s・e・n・w   その側の壁と、その側の庭の物（道から見てどちら側にあるか）
    roof         屋根（いつも手前の絵）
    in_e・in_w・in_n  建物の中の物（奥の側に来た向きだけ、奥の絵に入る）
    ground       庭の地面（いつも奥の絵。下の道の絵の形を抜く）
    pave         道路の車庫の庭の舗装（いつも奥の絵。下の道路を覆って白線を隠す。道は抜かない）
    floor        建物の中の床（入口が手前の向きだけ、奥の絵。下の道の絵の形を抜く）
"""
import math

from mathutils import Vector

import sheetlib as R

TOP = 2 * R.H - 0.02     # 部品の一番高い所（箱 1 段 = 32px）
FRONT = 4.9              # 入口の壁の面（今の絵と同じ）
EDGE = 5.0               # タイルの端


# ---------------------------------------------------------------- 形
def _prism(ring0, ring1):
    n = len(ring0)
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return [Vector(p) for p in ring0 + ring1], faces


def box(x0, x1, y0, y1, z0, z1):
    return _prism([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])


def ex_y(pts, y0, y1):
    """(x, z) の多角形を y に押し出す"""
    return _prism([(x, y0, z) for x, z in pts], [(x, y1, z) for x, z in pts])


def ex_x(pts, x0, x1):
    """(y, z) の多角形を x に押し出す"""
    return _prism([(x0, y, z) for y, z in pts], [(x1, y, z) for y, z in pts])


def cyl(cx, cy, r, z0, z1, r1=None, n=14):
    r1 = r if r1 is None else r1
    a = [2 * math.pi * i / n for i in range(n)]
    return _prism([(cx + r * math.cos(t), cy + r * math.sin(t), z0) for t in a], [(cx + r1 * math.cos(t), cy + r1 * math.sin(t), z1) for t in a])


def disc(side, plane, u, z, r, d0, d1, n=14):
    """壁の面の円い板"""
    return fpoly(side, plane, [(u + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)) for i in range(n)], d0, d1)


def shell(curve, a0, a1, lo, hi, along="y"):
    """屋根の板: (x, z) の折れ線を、上へ lo〜hi ずらした間を埋めて押し出す"""
    pts = [(x, z + lo) for x, z in curve] + [(x, z + hi) for x, z in reversed(curve)]
    return ex_y(pts, a0, a1) if along == "y" else ex_x(pts, a0, a1)


def fbox(side, plane, u0, u1, z0, z1, d0, d1):
    """面 side（中心から plane 離れた壁の面）に張る箱。u は面に沿う座標（s・n は x、e・w は y）、d は面から外へ出す量"""
    a, b = plane + d0, plane + d1
    if side == "s":
        return box(u0, u1, -b, -a, z0, z1)
    if side == "n":
        return box(u0, u1, a, b, z0, z1)
    if side == "e":
        return box(a, b, u0, u1, z0, z1)
    return box(-b, -a, u0, u1, z0, z1)


def fpoly(side, plane, pts, d0, d1):
    a, b = plane + d0, plane + d1
    if side == "s":
        return ex_y(pts, -b, -a)
    if side == "n":
        return ex_y(pts, a, b)
    if side == "e":
        return ex_x(pts, a, b)
    return ex_x(pts, -b, -a)


def height(curve, x):
    """折れ線の x での高さ"""
    for (x0, z0), (x1, z1) in zip(curve, curve[1:]):
        if x0 <= x <= x1:
            return z0 + (z1 - z0) * (x - x0) / (x1 - x0)
    return curve[0][1] if x < curve[0][0] else curve[-1][1]


def arc(half, top, eave, n=12):
    """かまぼこ屋根の折れ線（中心 x = 0、頂 top、軒 eave）"""
    s = top - eave
    r = (half * half + s * s) / (2 * s)
    a = math.asin(half / r)
    return [(r * math.sin(-a + 2 * a * i / n), top - r + r * math.cos(-a + 2 * a * i / n)) for i in range(n + 1)]


def arch(u, w, z0, z1, rise, n=6):
    """上が丸い窓の多角形"""
    pts = [(u - w / 2, z0), (u + w / 2, z0)]
    return pts + [(u + w / 2 * math.cos(math.pi * i / n), z1 - rise + rise * math.sin(math.pi * i / n)) for i in range(n + 1)]


# ---------------------------------------------------------------- 材質
def flat(name, rgb, rough=0.8, special=None):
    return ("flat", name, rgb, rough, special)


def rough(name, rgb, amp=0.10, grain=2.6, stain=0.12, **kw):
    """大きめのむら（粒は約 4px）と、しみ・雨だれのある面"""
    return ("rough", name, rgb, amp, grain, stain, tuple(sorted(kw.items())))


def make(spec):
    if spec[0] == "flat":
        return R.material(spec[1], spec[2], rough=spec[3], special=spec[4])
    _, name, rgb, amp, grain, stain, kw = spec
    return R.tiled_concrete_material(name, rgb, amp, grain, stain=stain, **dict(kw))


def company(name, v=0.35):
    """会社の色の面（v は灰色の明るさ。明暗が色の段になる）"""
    return flat("company_" + name, (v, v, v), 0.6, "player1")


SNOW = flat("snow", (0.86, 0.90, 0.96), 0.9)
SNOW_GROUND = flat("snow_ground", (0.70, 0.75, 0.82), 0.9)   # 踏まれた庭の雪
SNOW_LOW = flat("snow_low", (0.66, 0.73, 0.83), 0.9)         # 雪の屋根の筋（ふくらみの間）
GLASS = flat("glass", (0.055, 0.085, 0.115), 0.25)           # 灯らない窓
SKY = flat("glass_sky", (0.20, 0.29, 0.36), 0.25)            # 窓の上の、空を映した明るい所
LIT = flat("window_lit", (0.30, 0.36, 0.42), 0.3, "window_dark")    # 夜に灯る窓
LAMP = flat("lamp_lit", (0.10, 0.10, 0.10), 0.4, "window_lit2")     # 夜に灯る灯具
STEEL = flat("steel_dark", (0.07, 0.075, 0.085), 0.6)
IRON = flat("iron", (0.16, 0.165, 0.175), 0.6)
WHITE = flat("white_paint", (0.78, 0.78, 0.74), 0.7)
YELLOW = flat("safety_yellow", (0.82, 0.52, 0.04), 0.6)
RED = flat("signal_red", (0.60, 0.07, 0.045), 0.6)
RUBBER = flat("rubber", (0.022, 0.022, 0.025), 0.9)
RUBBER_HI = flat("rubber_hi", (0.10, 0.10, 0.105), 0.8)
WOOD = rough("wood_prop", (0.30, 0.18, 0.085), 0.18, 3.0, 0.10)
SILL = flat("sill", (0.30, 0.295, 0.28), 0.9)                # 口の両脇の土台
INNER = flat("inside_dark", (0.10, 0.10, 0.10), 0.9)


class Model:
    """案 1 つの部品の入れ物。(札, 材質) ごとに形を集める"""

    def __init__(self, snow, door_w, door_h):
        self.snow = snow
        self.dw = door_w / 2
        self.dh = door_h
        self.parts = {}
        self.floor_rgb = (96, 95, 90)       # 屋根の下なので、庭より暗い
        self.glow = True

    def add(self, tag, mat, *geos):
        self.parts.setdefault((tag, mat), []).extend(geos)

    # ---- 部品の組
    def window(self, side, plane, u, w, z0, z1, lit=False, frame=WHITE, fr=0.24, bars=1, round_top=0.0, sill=None, tag=None):
        """枠つきの窓。bars は縦の桟の数。round_top は上の丸みの高さ。sill は下の台の材質"""
        tag = tag or side
        if round_top:
            self.add(tag, frame, fpoly(side, plane, arch(u, w + 2 * fr, z0 - 0.06, z1 + fr, round_top + fr * 0.6), 0, 0.05))
            self.add(tag, LIT if lit else GLASS, fpoly(side, plane, arch(u, w, z0, z1, round_top), 0.02, 0.07))
        else:
            self.add(tag, frame, fbox(side, plane, u - w / 2 - fr, u + w / 2 + fr, z0 - fr, z1 + fr, 0, 0.05))
            self.add(tag, LIT if lit else GLASS, fbox(side, plane, u - w / 2, u + w / 2, z0, z1, 0.02, 0.07))
            if not lit:
                self.add(tag, SKY, fbox(side, plane, u - w / 2, u + w / 2, z1 - (z1 - z0) * 0.38, z1, 0.03, 0.075))
        for k in range(1, bars + 1 if bars else 0):
            x = u - w / 2 + w * k / (bars + 1)
            self.add(tag, frame, fbox(side, plane, x - 0.1, x + 0.1, z0, z1, 0.03, 0.09))
        if sill:
            self.add(tag, sill, fbox(side, plane, u - w / 2 - fr - 0.08, u + w / 2 + fr + 0.08, z0 - 0.3, z0 - 0.04, 0, 0.14))

    def end_wall(self, side, mat, curve, plane=FRONT, thick=0.3, door=False, z0=-0.1):
        """妻の壁: 上の辺が curve（x, z の折れ線）。door なら入口を開ける。中の面と、口の側面の暗い面も付ける"""
        lo, hi = curve[0][0], curve[-1][0]

        def top(a, b):
            mid = [(x, z) for x, z in curve if a < x < b]
            return [(a, height(curve, a))] + mid + [(b, height(curve, b))]

        spans = [(lo, -self.dw, z0), (self.dw, hi, z0), (-self.dw, self.dw, self.dh)] if door else [(lo, hi, z0)]
        for a, b, base in spans:
            poly = [(b, base), (a, base)] + top(a, b)
            self.add(side, mat, fpoly(side, plane, poly, -thick, 0))
        if door:      # 口の両脇の土台: タイルの端まで出し、地面より 1px 下から立ち上げる（今の腰壁と同じ。足元のぎざぎざを消す）
            self.add(side, SILL, *(fbox(side, plane, a, b, -0.13, 0.14, 0, EDGE - plane) for a, b in ((lo, -self.dw - 0.2), (self.dw + 0.2, hi))))
            y0, y1 = -plane + 0.02, -plane + thick
            self.add(side, INNER, box(-self.dw - 0.01, -self.dw, y0, y1, 0, self.dh), box(self.dw, self.dw + 0.01, y0, y1, 0, self.dh),
                     box(-self.dw, self.dw, y0, y1, self.dh - 0.01, self.dh))
        return curve

    def inside(self, xw, xe, y1, z=2.4):
        """中の壁の面（口から足元だけ見える）と床。z は中の面の高さ"""
        y0 = -FRONT + 0.3
        self.add("in_w", INNER, box(xw, xw + 0.02, y0, y1, 0, z))
        self.add("in_e", INNER, box(xe - 0.02, xe, y0, y1, 0, z))
        self.add("in_n", INNER, box(xw, xe, y1 - 0.02, y1, 0, z))
        self.add("floor", INNER, box(xw, xe, y0, y1, -0.02, 0.01), box(-self.dw - 0.2, self.dw + 0.2, -EDGE, y0, -0.02, 0.01))

    def yard(self, mat):
        """庭の地面。道路の車庫では、口の幅を残して下の道路を覆う"""
        self.add("ground", SNOW_GROUND if self.snow else mat, box(-EDGE, EDGE, -EDGE, EDGE, -0.13, -0.01))

    def paving(self, mat, xi, y1):
        """道路の車庫の庭の舗装。建物の中（x が ±xi・奥が y1 まで）は、口の幅の外を暗い床にする（道路の白線と、雪の版の白い庭がのぞかないように）"""
        d = self.dw + 0.1
        mat = SNOW_GROUND if self.snow else mat
        self.add("pave", mat, box(-EDGE, -d, -EDGE, EDGE, -0.13, -0.01), box(d, EDGE, -EDGE, EDGE, -0.13, -0.01), box(-d, d, 1.0, EDGE, -0.13, -0.01))
        c = self.dw - 0.05
        self.add("pave", flat("floor_road", (0.095, 0.095, 0.092), 0.9), box(-xi, -c, -FRONT + 0.3, y1, -0.02, 0.03), box(c, xi, -FRONT + 0.3, y1, -0.02, 0.03))

    def ribs(self, mat, curve, y0, y1, step, w, lift, tag="roof"):
        """屋根の流れに沿う縦の筋（折板の山・瓦棒）"""
        n = max(1, round((y1 - y0) / step))
        for k in range(n + 1):
            y = y0 + (y1 - y0 - w) * k / n
            self.add(tag, mat, shell(curve, y, y + w, 0, lift))

    def mouth_lamps(self, z=None, plane=FRONT, xs=None):
        """口の両脇の灯具（夜に灯る 2〜3px）"""
        z = z or self.dh - 0.55
        for x in xs or (-self.dw - 0.42, self.dw + 0.42):
            self.add("s", STEEL, fbox("s", plane, x - 0.24, x + 0.24, z + 0.22, z + 0.42, 0, 0.09))
            self.add("s", LAMP, fbox("s", plane, x - 0.19, x + 0.19, z - 0.12, z + 0.22, 0, 0.09))

    # ---- 小物
    def tyres(self, tag, x, y, n=3, r=0.5):
        for k in range(n):
            self.add(tag, RUBBER if k % 2 else RUBBER_HI, cyl(x, y, r, 0.3 * k, 0.3 * (k + 1)))
        self.add(tag, SNOW if self.snow else RUBBER, cyl(x, y, r * (1.0 if self.snow else 0.5), 0.3 * n, 0.3 * n + (0.12 if self.snow else 0.01)))

    def drums(self, tag, x, y, mats, dx=0.0, dy=0.75, r=0.33):
        for k, m in enumerate(mats):
            self.add(tag, m, cyl(x + dx * k, y + dy * k, r, 0, 0.92))
            self.add(tag, SNOW if self.snow else IRON, cyl(x + dx * k, y + dy * k, r, 0.92, 1.0))

    def crate(self, tag, x0, x1, y0, y1, z1, mat, cap=None):
        self.add(tag, mat, box(x0, x1, y0, y1, 0, z1))
        self.add(tag, SNOW if self.snow else (cap or mat), box(x0 - 0.05, x1 + 0.05, y0 - 0.05, y1 + 0.05, z1, z1 + 0.14))

    def wheelsets(self, tag, x, y0, n, along="y", r=0.46, half=0.42):
        """輪軸を並べる（x の側へ軸を渡す）"""
        for k in range(n):
            y = y0 + 1.15 * k
            for s in (-1, 1):
                pts = [(y + r * math.cos(2 * math.pi * i / 12), r + r * math.sin(2 * math.pi * i / 12)) for i in range(12)]
                self.add(tag, IRON, ex_x(pts, x + s * half - 0.13, x + s * half + 0.13))
            self.add(tag, RUBBER_HI, box(x - half, x + half, y - 0.12, y + 0.12, r - 0.12, r + 0.12))
