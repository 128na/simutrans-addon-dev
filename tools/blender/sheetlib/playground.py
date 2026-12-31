"""児童遊園（すべり台・ブランコ・砂場。#2067）のシート。1×1 の建物。部品は greenery.py・riverbed.py の物を使う（使うだけで、直さない）。

シートの並び: 列 0〜3 = layout 0〜3、行 0〜4 = 夏・秋・冬・春・雪（greenery と同じ）。タイルの中心はセルの GROUND_CY（dat のオフセットは -64,-32）。

- 長さは地面の座標（1 升 = 10。1 = 約 1.15m = 画面の横で約 9px・縦の高さで約 8px）
- layout は、置き方 2 つ × 左右の鏡映し。すべり台は、滑り面がカメラから見える 2 向き（画面の右下・左下へ滑る）だけを使う（奥へ滑る向きは面がほぼ真横になり、見えない）
- 遊具は光を使わない頂点色で塗り、面の向きから明るさを決める（greenery の植物と同じ光）。1.5px より細い棒は背景に溶けるので使わない（鎖だけ約 1px）
- 影は、地面の点から光の方へ光線を飛ばして遊具に当たるかで決める（BVHTree）。向きは画面の右下
- 地面は土の園路（addons/ami/blender/park_path.py の SOIL）と同じ真砂土。縁は升より内で不規則に終わり、外は greenery の芝でぼかす
"""
import math
import os

import bpy
from mathutils import Vector

from . import greenery as G
from . import riverbed as B
from .cells import GROUND_CY, make_sheet, render_cell
from .core import clear_models, set_anchor
from .riverbed import HALF, RIGHT, SNOW_SHADE, TOWARD, UP, fbm, mix, mul, smooth

SOIL = (195, 173, 135)                                           # park_path.py の SOIL と同じ値
SAND = (226, 208, 166)
KERB = (190, 191, 186)                                           # 砂場のコンクリートの縁
STEEL = (208, 217, 224)                                          # 滑り面のステンレス
CORAL = (204, 92, 68)                                            # すべり台の側板
BLUE = (66, 114, 154)                                            # 柱・横木
YELLOW = (230, 182, 68)                                          # 踏み板・安全柵
FENCE_A = False                                                  # ブランコの手前に低い安全柵を置くか
SEAT = (198, 72, 54)
SEAT_SNOW = (208, 66, 48)                                        # 雪の行の座板。まわりの白と混ざって薄まる分だけ濃くする
CHAIN = (112, 116, 122)
CAP = (236, 236, 246)                                            # 遊具に載った雪
CHUTE_SNOW = (222, 223, 236)                                     # 滑り面の雪（側板の雪・地面と見分けられるよう少し暗い）
FALLEN = [(196, 128, 48), (178, 92, 44), (208, 164, 66)]         # 秋の落ち葉

TUFT = [(84, 146, 54), (98, 158, 62), (76, 136, 50)]              # 縁の草。芝となじむ明るさ

SHADOW_RUN = 0.95                                                # 影の長さ（高さの倍数）
TO_SUN = (UP - (RIGHT * 0.93 + TOWARD * 0.37) * SHADOW_RUN).normalized()
SHADOW, SNOW_SHADOW = 0.36, 0.13                                 # 影の濃さ


def tone(col, n):
    """面の向き n の明るさ。上と画面の左が明るく、右が暗い"""
    return mul(col, 0.64 + 0.42 * max(0.0, n.dot(G.SUN)) + 0.12 * max(0.0, n.z))


class Kit:
    """遊具の立体。見える面（mesh）と、影に使う面（tris）を同時にためる"""

    def __init__(self, snow):
        self.mesh, self.snow, self.v, self.f = B.Mesh(False), snow, [], []

    def face(self, pts, col, n=None, cols=None, cap=True):
        n = n or (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized()
        if cols is None:
            c = CAP if self.snow and cap and n.z > 0.55 else tone(col, n)
            cols = [c] * len(pts)
        self.mesh.add(pts, [tuple(range(len(pts)))], cols)
        b = len(self.v)
        self.v += pts
        self.f.append(tuple(range(b, b + len(pts))))

    def bar(self, p, q, w, col, cap=True):
        """丸い棒（六角の柱）。寝た棒は上に雪が載る。雪は手前の面だけを白くし、稜線（絵の上の縁）には棒の色を残す
        （縁まで白いと、半透明を捨てた後の 1px の段が、暗い背景の前でギザギザに見える）"""
        ax = (q - p).normalized()
        a = ax.cross(UP)
        a = a.normalized() if a.length > 0.05 else RIGHT.copy()
        b = a.cross(ax).normalized()
        ns = [a * math.cos(i * math.pi / 3 + math.pi / 6) + b * math.sin(i * math.pi / 3 + math.pi / 6) for i in range(6)]
        for i in range(6):
            m, n = ns[i], ns[(i + 1) % 6]
            quad = [p + m * w / 2, q + m * w / 2, q + n * w / 2, p + n * w / 2]
            if self.snow and cap and (m + n).normalized().z > 0.45:
                hi, lo = (m, n) if m.z > n.z else (n, m)
                rim = mul(tone(col, UP), 0.85)
                if (m + n).dot(TOWARD) <= 0:
                    self.face(quad, col, n=UP, cols=[rim] * 4)
                    continue
                mid = hi.lerp(lo, 0.30)
                for e0, e1, c in ((hi, mid, rim), (mid, lo, CAP)):
                    self.face([p + e0 * w / 2, q + e0 * w / 2, q + e1 * w / 2, p + e1 * w / 2], col, n=UP, cols=[c] * 4)
            else:
                self.face(quad, col, n=m, cols=[tone(col, m), tone(col, m), tone(col, n), tone(col, n)])
        self.face([q + n * w / 2 for n in ns], col, n=ax)
        self.face([p + n * w / 2 for n in ns], col, n=-ax)

    def slab(self, top, thick, col, side=None, cap=True):
        """上の面 4 点（上から見て反時計回り）を、厚み thick だけ下へ延ばした板"""
        low = [v - UP * thick for v in top]
        self.face(top, col, cap=cap)
        for i in range(4):
            j = (i + 1) % 4
            self.face([low[i], low[j], top[j], top[i]], side or col)

    def tree(self):
        from mathutils.bvhtree import BVHTree  # ここで読む。mathutils を置き換えて sheetlib を読むテストがある
        return BVHTree.FromPolygons([tuple(v) for v in self.v], self.f)


class Frame:
    """遊具の座標。a = 遊具の向き、b = その左、z = 高さ"""

    def __init__(self, x, y, d):
        self.o = Vector((x, y, 0))
        self.a = Vector((*d, 0))
        self.b = UP.cross(self.a)

    def __call__(self, a, b, z=0.0):
        return self.o + self.a * a + self.b * b + UP * z

    def rect(self, a0, a1, b0, b1, z, z1=None):
        z1 = z if z1 is None else z1
        return [self(a0, b0, z), self(a1, b0, z1), self(a1, b1, z1), self(a0, b1, z)]


def slide(k, F, length, width, height):
    """すべり台。a = 0 が階段の足元、length が滑り面の先"""
    h, w = height, width / 2
    a1, a2 = 0.20 * length, 0.37 * length                        # 踊り場の始めと終わり
    post, rail = 0.19, 0.17
    top = h + 0.95
    # 階段: 段の板と両側の桁・手すり
    for s in (-w, w):
        k.bar(F(0, s, 0), F(a1, s, h), post, BLUE)
        k.bar(F(-0.05, s, 0.85), F(a1, s, top), rail, BLUE)
        k.bar(F(-0.05, s, 0), F(-0.05, s, 0.88), rail, BLUE)
    steps = 5
    for i in range(1, steps):
        u = i / steps
        k.slab(F.rect(a1 * u - 0.12, a1 * u + 0.14, -w, w, h * u + 0.04), 0.12, YELLOW)
    # 踊り場と柱・手すり
    k.slab(F.rect(a1, a2, -w - 0.05, w + 0.05, h), 0.20, YELLOW)
    for s in (-w, w):
        for a in (a1, a2):
            k.bar(F(a, s, 0), F(a, s, top), post, BLUE)
        k.bar(F(a1, s, top), F(a2, s, top), rail, BLUE)
    # 滑り面: 上は急で、先は寝る
    run = length - a2
    prof = [(0.0, h + 0.02), (0.10, h - 0.08), (0.72, 0.20 * h + 0.24), (0.84, 0.40), (1.0, 0.36)]
    prof = [(a2 + run * u, z) for u, z in prof]
    for (p, zp), (q, zq) in zip(prof, prof[1:]):
        n = (F(q, 0, zq) - F(p, 0, zp)).cross(F.b).normalized()
        n = n if n.z > 0 else -n
        bands = ((-w, -w * 0.45, 0.93), (-w * 0.45, w * 0.35, 1.07), (w * 0.35, w, 0.98))    # 中ほどが光る
        for b0, b1, g in bands:
            c = mul(CHUTE_SNOW, g ** 0.4) if k.snow else tone(mul(STEEL, g), n)
            k.face(F.rect(p, q, b0, b1, zp, zq), STEEL, n=n, cols=[c] * 4)
        k.face(F.rect(p, q, -w, w, zp - 0.10, zq - 0.10), mul(STEEL, 0.6), n=-UP)
        for s in (-1, 1):
            b0, b1 = sorted((s * w, s * (w + 0.15)))
            k.slab(F.rect(p, q, b0, b1, zp + 0.27, zq + 0.27), 0.46, CORAL)
    p, z = prof[2]
    for s in (-w, w):
        k.bar(F(p, s, 0), F(p, s, z), 0.17, BLUE)


def swing(k, F, length, height, depth, seats):
    """ブランコ。a = 横木の向き（中心が 0）。座板は 1 枚おきに前へ振れている"""
    half, d = length / 2, depth / 2
    for a in (-half, half):
        for s in (-d, d):
            k.bar(F(a, s, 0), F(a, s * 0.05, height), 0.22, BLUE)
        k.bar(F(a, -d * 0.52, height * 0.45), F(a, d * 0.52, height * 0.45), 0.15, BLUE)
    k.bar(F(-half - 0.18, 0, height), F(half + 0.18, 0, height), 0.30, BLUE)
    near = 1 if F.b.dot(TOWARD) > 0 else -1
    for i in range(seats):
        c = -half + length * (i + 0.5) / seats + (0.06 if i == 0 else -0.06)
        off = 0.42 * (i % 2)
        z = 0.50 + 0.28 * off * off
        for s in (-0.31, 0.31):
            k.bar(F(c + s, 0, height - 0.1), F(c + s, off, z), 0.10, CHAIN, cap=False)
        top = F.rect(c - 0.40, c + 0.40, off - 0.20, off + 0.20, z + 0.05)
        if not k.snow:
            k.slab(top, 0.15, SEAT)
            continue
        # 雪は座面の奥の側だけ。手前の縁は赤を残し、厚みも少し増す（雪の地面の上で座板と分かる）
        k.slab(top, 0.20, SEAT_SNOW, cap=False)
        b0, b1 = sorted((off + near * 0.02, off - near * 0.20))
        k.face(F.rect(c - 0.34, c + 0.34, b0, b1, z + 0.07), CAP)


def fence(k, F, length, b):
    """ブランコの手前の低い安全柵。b = 横木からの離れ"""
    h = 0.66
    for a in (-length / 2, length / 2):
        k.bar(F(a, b, 0), F(a, b, h), 0.18, YELLOW)
    k.bar(F(-length / 2 - 0.05, b, h), F(length / 2 + 0.05, b, h), 0.19, YELLOW)


class Sandbox:
    """砂場。縁の箱は Kit に、砂の面は地面と同じ板で後から塗る"""

    def __init__(self, x, y, sx, sy, mounds):
        self.x, self.y, self.sx, self.sy, self.mounds = x, y, sx / 2, sy / 2, mounds

    def kerb(self, k):
        F, w, z = Frame(self.x, self.y, (1, 0)), 0.34, 0.40
        X, Y = self.sx, self.sy
        for r in ((-X, X, Y - w, Y), (-X, X, -Y, -Y + w), (-X, -X + w, -Y + w, Y - w), (X - w, X, -Y + w, Y - w)):
            k.slab(F.rect(*r, z), z, KERB)

    def bucket(self, k, a, b):
        p = Vector((self.x + a, self.y + b, 0.12))
        k.bar(p, p + UP * 0.34, 0.36, (62, 128, 190))
        k.bar(p + UP * 0.34, p + UP * 0.42, 0.42, YELLOW)

    def height(self, x, y):
        return 0.12 + max([0.0] + [h * smooth(1 - math.hypot(x - self.x - a, y - self.y - b) / r) for a, b, r, h in self.mounds])

    def inside(self, x, y, pad=0.0):
        return abs(x - self.x) < self.sx - pad and abs(y - self.y) < self.sy - pad


class Ground(G.Bed):
    """敷地。soil(x, y) が正の所が土、負の所が芝"""

    def leaf(self, cols, x, y):
        """季節の色は植え込みの半分ほど。草は縁の帯だけなので、強いと枯れ色の輪で升の菱形が見える"""
        return [mix(a, b, 0.5) for a, b in zip(cols, super().leaf(cols, x, y))]

    def soil(self, x, y):
        r = (x ** 4 + y ** 4) ** 0.25
        return HALF - 0.80 - r + 0.62 * fbm(x, y, self.seed + 30, 0.36) + 0.34 * fbm(x, y, self.seed + 31, 1.1)


def shadows(tree):
    """(x, y, z) の影の濃さ 0〜1（4 点の平均）"""
    def f(x, y, z=0.0):
        return sum(tree.ray_cast(Vector((x + i, y + j, z + 0.02)), TO_SUN)[0] is not None for i in (-0.04, 0.04) for j in (-0.04, 0.04)) / 4
    return f


def ground(t, flat, cast, worn, snow):
    """敷地の地面。worn は踏まれた所の (x, y, x の半径, y の半径)"""
    r = t.rnd

    def tread(x, y):
        return max([0.0] + [smooth(1.25 - math.hypot((x - a) / p, (y - b) / q)) for a, b, p, q in worn])
    if snow:
        def color(x, y):
            c = mix(G.SNOW_BED, (231, 231, 242), 0.5 + 0.4 * fbm(x, y, t.seed, 1.0))
            c = mix(c, (216, 214, 220), 0.55 * tread(x, y))
            return mul(mix(c, mul(SNOW_SHADE, 0.92), min(1.0, cast(x, y) * SNOW_SHADOW / 0.17)), r.uniform(0.985, 1.015))
        t.ground(flat, 0.0, color, G.mask_keep(t))
        return

    def color(x, y):
        s = t.soil(x, y)
        g = mix((74, 132, 50), (88, 150, 58), max(0.0, min(1.0, 0.5 + 0.6 * fbm(x, y, t.seed, 1.3))))
        g = mix(G.TURF, t.leaf([g], x, y)[0], max(smooth((t.plant(x, y) + 0.3) / 1.0), t.look.edge * smooth(t.cover(x, y) / 0.7)))
        g = mul(g, r.uniform(0.9, 1.1))
        e = mul(SOIL, (1 + 0.035 * fbm(x, y, t.seed + 7, 0.7) - 0.07 * (1 - smooth(s / 0.9)) - 0.10 * tread(x, y)) * r.uniform(0.955, 1.045))
        return mul(mix(g, e, smooth((s + r.uniform(-0.22, 0.22)) / 0.16 + 0.5)), 1 - SHADOW * cast(x, y))
    t.ground(flat, 0.0, color, G.mask_keep(t))


def verge(t, flat, cast, blocked):
    """土の縁へかぶさる低い草と、土の上のまばらな草"""
    r = t.rnd
    for x, y in t.points(0.40):
        s, keep = t.soil(x, y), r.random()
        if t.cover(x, y) < 0.0 or blocked(x, y):
            continue
        if keep < (0.30 + 0.42 * smooth(1 + s / 0.7) if s < 0.0 else 0.50 * (1 - smooth(s / 0.42)) + 0.004):
            k = 1 - 0.8 * SHADOW * cast(x, y)
            flat.tuft(r, x, y, r.uniform(0.24, 0.50) * t.look.height, 4, [mul(c, k) for c in t.leaf(TUFT, x, y)], w=0.15, root=0.80, tip=1.10)
    if t.season == "autumn":
        for _ in range(26):
            x, y = t.alt.uniform(-4.3, 4.3), t.alt.uniform(-4.3, 4.3)
            if not blocked(x, y):
                flat.dab(Vector((x, y, 0.04)), t.alt.uniform(0.09, 0.14), t.alt.choice(FALLEN), 1.05, 0.88, flat=0.6)


def sand(t, flat, box, cast, snow):
    """砂の面（山つき）"""
    st, pad = 0.12, 0.30
    nx, ny = int(2 * (box.sx - pad) / st), int(2 * (box.sy - pad) / st)
    for i in range(nx):
        for j in range(ny):
            x, y = box.x - box.sx + pad + i * st, box.y - box.sy + pad + j * st
            q = [Vector((x + a, y + b, box.height(x + a, y + b))) for a, b in ((0, 0), (st, 0), (st, st), (0, st))]
            n = (q[1] - q[0]).cross(q[3] - q[0]).normalized()
            lit = n.dot(G.SUN) - UP.dot(G.SUN)
            s = cast(x + st / 2, y + st / 2, q[0].z + 0.03)
            if snow:
                c = mul(mix(G.SNOW_BED, mul(SNOW_SHADE, 0.92), 0.25 + 0.6 * s), 1 + 0.12 * lit)
            else:
                c = mul(SAND, (1 + (0.40 if lit > 0 else 0.62) * lit) * (1 - 0.30 * s) * t.rnd.uniform(0.965, 1.03))
            flat.add(q, [(0, 1, 2, 3)], [c] * 4)


# ---------------------------------------------------------------- 置き方
# 物ごとの値。すべり台 = (長さ, 幅, 高さ)、ブランコ = (長さ, 高さ, 奥行き, 座板の数)。
# PLANS は物ごとに 2 つの置き方: すべり台 = 足元の (x, y)、ブランコ = (中心の x, y, 横木の向き)、砂場 = (中心の x, y, x の幅, y の幅, 山)。
# layout 0・1 が前の置き方、2・3 が後の置き方。奇数は画面の左右の鏡映し
X, Y = (1, 0), (0, 1)
SLIDE = (5.3, 1.10, 1.95)
SWING = (4.0, 2.55, 1.9, 2)
FENCE = (3.3, 1.45)                                              # 安全柵の長さと、横木からの離れ
PLANS = {
    "a": (dict(slide=(-3.7, 2.9), swing=(-2.6, -1.55, Y), sand=(1.75, -1.85, 3.5, 3.2, ((-0.35, 0.35, 0.95, 0.60),))),
          dict(slide=(-3.6, -2.6), swing=(-1.55, 2.65, X), sand=(2.35, 1.35, 3.0, 3.3, ((0.1, 0.4, 0.90, 0.55),)))),
}
SEEDS = {"a": 2100}


def draw(style, var, season):
    """1 セル分の場面を組む"""
    snow, plan = season == "snow", PLANS[style][var // 2]
    flip = (lambda x, y: (-y, -x)) if var % 2 else (lambda x, y: (x, y))
    t, k = Ground(SEEDS[style] + var, var, season), Kit(snow)
    worn = []

    length, width, height = SLIDE
    x, y = flip(*plan["slide"])
    d = flip(1, 0)
    slide(k, Frame(x, y, d), length, width, height)
    worn.append((x + d[0] * (length + 0.45), y + d[1] * (length + 0.45), 0.85, 0.85))
    worn.append((x - d[0] * 0.4, y - d[1] * 0.4, 0.6, 0.6))

    length, height, depth, seats = SWING
    x, y = flip(*plan["swing"][:2])
    d = tuple(abs(v) for v in flip(*plan["swing"][2]))
    F = Frame(x, y, d)
    swing(k, F, length, height, depth, seats)
    if FENCE_A:
        fence(k, F, FENCE[0], FENCE[1] if F.b.dot(TOWARD) > 0 else -FENCE[1])
    for i in range(seats):
        p = F(-length / 2 + length * (i + 0.5) / seats, 0)
        worn.append((p.x, p.y, *((0.5, 0.95) if d[0] else (0.95, 0.5))))

    x, y, sx, sy, mounds = plan["sand"]
    if var % 2:
        (x, y), (sx, sy), mounds = flip(x, y), (sy, sx), [(*flip(a, b), r, h) for a, b, r, h in mounds]
    box = Sandbox(x, y, sx, sy, mounds)
    box.kerb(k)
    if not snow:
        box.bucket(k, 0.28 * sx, -0.22 * sy)

    cast = shadows(k.tree())
    flat = G.Plants(False)
    ground(t, flat, cast, worn, snow)
    sand(t, flat, box, cast, snow)
    if not snow:
        verge(t, flat, cast, lambda x, y: box.inside(x, y, -0.15))
    flat.build("playground_ground")
    k.mesh.build("playground_kit")


def playground_sheet(sheet, work, style):
    """児童遊園のシート。style は PLANS のキー。work は greenery_sheet と同じ引数の形にするためだけで、使わない"""
    set_anchor(GROUND_CY)
    scene = bpy.context.scene
    base = os.path.basename(sheet)[:-4]
    saved, scene.eevee.taa_render_samples = scene.eevee.taa_render_samples, B.SAMPLES
    cells = {}
    for row, season in enumerate(G.SEASONS):
        for var in range(B.LAYOUTS):
            clear_models()
            draw(style, var, season)
            cells[(row, var)] = B._binary_alpha(render_cell(f"{base}_l{var}_{season}"))
    scene.eevee.taa_render_samples = saved
    make_sheet(cells, len(G.SEASONS), B.LAYOUTS, sheet)
