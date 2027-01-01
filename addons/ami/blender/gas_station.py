"""給油所（#2111。catalog.GAS_STATION_BUILDINGS）の形。計量機の上の大きな平屋根と、ガラス張りの事務所。道の側は -y。

    a（2×1。x ±10・y ±5）   計量機の島 1 本の町なかの小型
    b（2×2。x ±10・y ±10）  島 2 本・整備の棟・洗車機の大型

描く流れとシートの並びは wa_parts.py。文字・値段・実在の印は描かず、看板は計量機の絵だけにする。屋根は白に 1 色の帯（休憩所の木の柱に近い茶色）。

平屋根の下の物は、屋根の縁から内へ 1 入るごとに、屋根の下の面から 0.82 低い所までしか見えない（カメラの見下ろしの角度）。
島を縁から 2.1〜2.7 に置き、屋根の下の面を 4.0〜4.2 にして、計量機（高さ 2）の全体がどの向きでも見えるようにしてある。
夜も明るい所（屋根の縁の下の灯・計量機の面・看板の計量機の絵）は、夜に暗くならない灰色（grey5）で描く。窓は LIT、地面は spills。
"""
import wa_parts
from sheetlib import station_house as H
from sheetlib import station_parts as P
from sheetlib.depot_model import IRON, LIT, ROOF_SNOW, RUBBER, RUBBER_HI, STEEL, UNDER, YELLOW, box, cyl, disc, ex_y, fbox, flat, fpoly, mottled
from wa_parts import Builder, pair, slab

SIZES = {"a": (2, 1), "b": (2, 2)}


def glowing(name, rgb, emit, rough=0.7):
    """日陰の面でも色が沈まないように、わずかに発光させる材質"""
    m = flat(name, rgb, rough)
    P.EMIT[m] = emit
    return m


def band(name, rgb):
    """帯の色の (日なた, 日陰)"""
    return flat(name, rgb, 0.6), glowing(name + "_shade", tuple(min(1, v * 1.25) for v in rgb), 0.12)


BROWN = band("gs_brown", (0.40, 0.225, 0.105))                                # 帯と看板の地
WHITE = pair("gs_white", (0.82, 0.83, 0.82), (0.95, 0.95, 0.93), 0.02)         # 屋根の縁・事務所の壁
ROOF = mottled("gs_roof", (0.90, 0.905, 0.89), 0.03, 2.0, 0.07)              # 平屋根の上の面
ROOF_SEAM = flat("gs_roof_seam", (0.64, 0.66, 0.665), 0.8)
RIM = flat("gs_rim", (0.96, 0.96, 0.94), 0.7)                                  # 屋根の縁の上の面
SNOW_EDGE = flat("gs_snow_edge", (0.38, 0.41, 0.48), 0.9)                      # 雪の屋根の奥の縁。雪の地面に溶けないように引く線
LAMP = flat("gs_lamp", (0.74, 0.74, 0.74), 0.4, "grey5")                       # 昼も夜も #DFDFDF
POST = pair("gs_post", (0.66, 0.67, 0.67), (0.80, 0.81, 0.80), 0.02)
FRAME = flat("gs_frame", (0.055, 0.060, 0.066), 0.6)
BASE = pair("gs_base", (0.26, 0.265, 0.27), (0.34, 0.345, 0.35), 0.05)
WALL = pair("gs_wall", (0.66, 0.645, 0.600), (0.82, 0.80, 0.735), 0.04)        # 防火壁
WALL_LINE = flat("gs_wall_line", (0.45, 0.44, 0.41), 0.9)
SHUTTER = pair("gs_shutter", (0.46, 0.48, 0.49), (0.58, 0.60, 0.61), 0.02)
SHUTTER_LINE = flat("gs_shutter_line", (0.30, 0.315, 0.325), 0.8)
UNIT = pair("gs_unit", (0.60, 0.61, 0.60), (0.76, 0.77, 0.75), 0.02)
PAVE = mottled("gs_pave", (0.395, 0.392, 0.376), 0.06, 2.4, 0.10)             # 敷地のコンクリート
PAVE_IN = mottled("gs_pave_in", (0.570, 0.562, 0.535), 0.05, 2.2, 0.08)       # 屋根の下の明るい床
JOINT = flat("gs_joint", (0.290, 0.288, 0.277), 0.9)
GRATE = flat("gs_grate", (0.105, 0.110, 0.115), 0.8)                          # 油を受ける溝の蓋
PAINT = flat("gs_paint", (0.74, 0.74, 0.71), 0.8)
ISLAND = mottled("gs_island", (0.66, 0.655, 0.63), 0.04, 2.0, 0.06)
KERB = flat("gs_kerb", (0.56, 0.555, 0.53), 0.9)
SOIL = flat("gs_soil", (0.115, 0.085, 0.055), 0.95)
NOZZLES = (glowing("gs_noz_red", (0.66, 0.035, 0.030), 0.25), glowing("gs_noz_yellow", (0.82, 0.50, 0.020), 0.25), glowing("gs_noz_green", (0.030, 0.360, 0.085), 0.25))
DRUMS = (flat("gs_drum_a", (0.06, 0.20, 0.27), 0.6), flat("gs_drum_b", (0.50, 0.25, 0.05), 0.6), flat("gs_drum_c", (0.30, 0.32, 0.33), 0.6))
BRUSH = (flat("gs_brush", (0.08, 0.27, 0.40), 0.95), flat("gs_brush_hi", (0.22, 0.50, 0.64), 0.95))
HOSE = glowing("gs_sign_hose", (0.86, 0.86, 0.84), 0.15)                       # 看板の絵のホースと窓
SIGN_WINDOW = flat("gs_sign_window", (0.075, 0.105, 0.135), 0.6)
CAR_GLASS = flat("gs_car_glass", (0.045, 0.065, 0.085), 0.25)
CAR_PAINT = {k: pair("gs_car_" + k, c, tuple(min(1, v * 1.25) for v in c), 0.01) for k, c in
             {"wine": (0.36, 0.035, 0.050), "silver": (0.58, 0.60, 0.62), "cream": (0.72, 0.63, 0.42), "navy": (0.045, 0.085, 0.190)}.items()}
HEAD = flat("gs_car_head", (0.82, 0.82, 0.76), 0.4)
TAIL = glowing("gs_car_tail", (0.55, 0.02, 0.02), 0.2)


class Station(Builder):
    """給油所の部品を足した Builder"""

    snow_roof = ROOF_SNOW

    def __init__(self, m, layout):
        super().__init__(m, layout, None, WHITE)
        self.accent = BROWN                                     # 帯の色の (日なた, 日陰)
        self.back = ("nw", "ne", "se", "sw")[layout]            # カメラから見て奥の 2 辺

    def dim(self, side):
        return int(side == self.shade)

    def skin(self, mats, side, plane, u0, u1, z0, z1, d=0.06, d0=0):
        self.add(mats[self.dim(side)], fbox(side, plane, u0, u1, z0, z1, d0, d))

    def cap(self, x0, x1, y0, y1, z, t=0.12):
        """雪の日に、物の上に載る雪"""
        if self.snow:
            self.add(self.snow_roof[0], box(x0, x1, y0, y1, z, z + t))

    @staticmethod
    def faces(x0, x1, y0, y1):
        return {"s": (-y0, x0, x1), "n": (y1, x0, x1), "e": (x1, y0, y1), "w": (-x0, y0, y1)}

    def block(self, x0, x1, y0, y1, z0, z1, mats):
        """日陰の面を明るい材質にした箱。面の表を返す"""
        f = self.faces(x0, x1, y0, y1)
        self.add(mats[0], box(x0, x1, y0, y1, z0, z1))
        p, a, b = f[self.shade]
        self.add(mats[1], fbox(self.shade, p, a, b, z0, z1, 0, 0.03))
        return f

    # ---- 平屋根
    def top(self, x0, x1, y0, y1, z, seam, rim=0.30):
        """縁の立ち上がりに囲まれた屋根の上の面。z は縁の上の端"""
        inner = (x0 + rim, x1 - rim, y0 + rim, y1 - rim)
        self.add(self.snow_roof[0] if self.snow else ROOF, box(*inner, z - 0.30, z - (0.04 if self.snow else 0.14)))
        n = max(1, round((inner[1] - inner[0]) / seam))
        w, half, zs = (inner[1] - inner[0]) / n, 0.07 if self.snow else 0.09, z - (0.03 if self.snow else 0.10)     # 雪では、継ぎ目がうっすら透ける
        self.add(self.snow_roof[1] if self.snow else ROOF_SEAM, *(box(inner[0] + w * k - half, inner[0] + w * k + half, inner[2], inner[3], zs - 0.06, zs) for k in range(1, n)))
        rims = {"s": (x0, x1, y0, y0 + rim), "n": (x0, x1, y1 - rim, y1), "w": (x0, x0 + rim, y0, y1), "e": (x1 - rim, x1, y0, y1)}
        for s, r in rims.items():
            far = self.snow and s in self.back
            self.add(SNOW_EDGE if far else self.snow_roof[0] if self.snow else RIM, box(*r, z - 0.30, z + (0.10 if far else 0.08 if self.snow else 0)))

    def canopy(self, x0, x1, y0, y1, z):
        """計量機の上の平屋根。縁は下から、夜も光る灯の帯・色の帯・白"""
        t = (0.25, 0.82, 1.22)
        self.add(POST[0], box(x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, z + 0.02, z + 0.94))
        for s, (p, a, b) in self.faces(x0, x1, y0, y1).items():
            self.add(LAMP, fbox(s, p, a, b, z, z + t[0], -0.12, 0))
            self.add(self.accent[self.dim(s)], fbox(s, p, a - 0.03, b + 0.03, z + t[0], z + t[1], -0.12, 0.03))
            self.skin(WHITE, s, p, a, b, z + t[1], z + t[2], 0, -0.12)
        self.top(x0, x1, y0, y1, z + t[2], 1.55)

    def column(self, x, y, z, r=0.20):
        self.block(x - r, x + r, y - r, y + r, 0.2, z, POST)
        self.add(YELLOW, box(x - r - 0.05, x + r + 0.05, y - r - 0.05, y + r + 0.05, 0.25, 0.62))

    # ---- 計量機
    def pump(self, x, y):
        """計量機: 両面（±y）に表示と 3 色のノズル。白い面は夜も明るい"""
        hx, hy, top = 0.66, 0.36, 2.02
        self.add(IRON, box(x - hx, x + hx, y - hy, y + hy, 0.18, 0.42))
        self.block(x - hx, x + hx, y - hy, y + hy, 0.42, 1.74, WHITE)
        for s in "sn":
            p = -(y - hy) if s == "s" else y + hy
            self.add(LAMP, fbox(s, p, x - hx + 0.03, x + hx - 0.03, 0.44, 1.74, 0, 0.05))
            self.add(FRAME, fbox(s, p, x - 0.46, x + 0.46, 1.24, 1.62, 0, 0.09))
            self.add(FRAME, fbox(s, p, x - 0.52, x + 0.52, 0.56, 0.72, 0, 0.07))
            self.add(LIT, fbox(s, p, x - 0.34, x + 0.34, 1.32, 1.54, 0, 0.12))
            for i, m in enumerate(NOZZLES):
                u = x + (i - 1) * 0.37
                self.add(m, fbox(s, p, u - 0.15, u + 0.15, 0.70, 1.12, 0, 0.17))
        for s, p in (("e", x + hx), ("w", -(x - hx))):           # 横へ垂れるホース
            self.add(RUBBER, fbox(s, p, y - 0.24, y - 0.04, 0.45, 1.55, 0, 0.15), fbox(s, p, y + 0.08, y + 0.28, 0.60, 1.55, 0, 0.15))
        for s, (p, a, b) in self.faces(x - hx, x + hx, y - hy, y + hy).items():
            self.add(self.accent[self.dim(s)], fbox(s, p, a - 0.05, b + 0.05, 1.74, top, -0.2, 0.05))
        self.add(WHITE[0], box(x - hx + 0.02, x + hx - 0.02, y - hy + 0.02, y + hy - 0.02, top - 0.1, top + 0.02))

    def island(self, x0, x1, y, pumps, columns, z):
        """計量機の島: 縁石の台・計量機・屋根の柱・両端の黄色い車よけ"""
        self.ground(ISLAND, box(x0, x1, y - 0.62, y + 0.62, -0.05, 0.20))
        self.ground(YELLOW, box(x0 - 0.02, x0 + 0.30, y - 0.64, y + 0.64, -0.05, 0.21), box(x1 - 0.30, x1 + 0.02, y - 0.64, y + 0.64, -0.05, 0.21))
        for x in pumps:
            self.pump(x, y)
        for x in columns:
            self.column(x, y, z)
        for x in (x0 + 0.18, x1 - 0.18):
            self.add(YELLOW, box(x - 0.15, x + 0.15, y - 0.46, y + 0.46, 0.2, 0.78))

    # ---- 事務所・整備の棟
    def house(self, x0, x1, y0, y1, h):
        """白い壁の平屋。縁に細い色の帯。面の表を返す"""
        f = self.block(x0, x1, y0, y1, 0, h, WHITE)
        for s, (p, a, b) in f.items():
            self.skin(BASE, s, p, a - 0.05, b + 0.05, 0, 0.36, 0.06)
            self.add(self.accent[self.dim(s)], fbox(s, p, a - 0.14, b + 0.14, h - 0.30, h + 0.02, -0.1, 0.14))
            self.skin(WHITE, s, p, a - 0.14, b + 0.14, h + 0.02, h + 0.34, 0.14, -0.1)
        self.top(x0 - 0.14, x1 + 0.14, y0 - 0.14, y1 + 0.14, h + 0.34, 1.5, 0.28)
        return f

    def glass(self, side, plane, u0, u1, z0, z1, n, door=None):
        """床から立つ大きなガラス n 枚。夜に灯る。door は引き戸にする枚の番号（枠が太く、下まで開く）"""
        self.add(FRAME, fbox(side, plane, u0 - 0.15, u1 + 0.15, z0 - 0.15, z1 + 0.15, 0, 0.08))
        w = (u1 - u0) / n
        for k in range(n):
            a, b = u0 + w * k + (0.11 if k else 0), u0 + w * (k + 1) - (0.11 if k < n - 1 else 0)
            if k == door:
                self.add(FRAME, fbox(side, plane, a - 0.12, b + 0.12, 0, z1, 0, 0.14))
                self.add(LIT, fbox(side, plane, a + 0.08, b - 0.08, 0.12, z1 - 0.1, 0, 0.18))
            else:
                self.add(LIT, fbox(side, plane, a, b, z0, z1, 0, 0.12))

    def window(self, side, plane, u, w, z0, z1):
        self.glass(side, plane, u - w / 2, u + w / 2, z0, z1, 2 if w > 1.2 else 1)

    def door(self, side, plane, u, w=0.9, top=2.05):
        self.add(FRAME, fbox(side, plane, u - w / 2 - 0.14, u + w / 2 + 0.14, 0, top + 0.14, 0, 0.09))
        self.skin(SHUTTER, side, plane, u - w / 2, u + w / 2, 0.05, top, 0.13)
        self.add(FRAME, fbox(side, plane, u + w / 2 - 0.30, u + w / 2 - 0.14, 0.9, 1.15, 0, 0.18))

    def bay(self, side, plane, u0, u1, top, opened):
        """整備の間口: 灯りの見える開いた口か、窓の帯のあるシャッター"""
        self.add(FRAME, fbox(side, plane, u0 - 0.20, u1 + 0.20, 0, top + 0.20, 0, 0.09))
        if opened:
            self.add(LIT, fbox(side, plane, u0, u1, 1.0, top - 0.34, 0, 0.12))
            self.skin(SHUTTER, side, plane, u0, u1, top - 0.34, top, 0.16)
            self.add(self.accent[1], fbox(side, plane, u0 + 0.25, u1 - 0.25, 0.06, 0.95, 0, 0.14))      # 工具の棚
            self.add(SHUTTER_LINE, fbox(side, plane, u0 + 0.25, u1 - 0.25, 0.42, 0.56, 0, 0.16))
            return
        self.skin(SHUTTER, side, plane, u0, u1, 0, top, 0.12)
        self.add(SHUTTER_LINE, *(fbox(side, plane, u0, u1, z, z + 0.13, 0, 0.14) for z in (0.50, 1.0, 2.20) if z < top - 0.2))
        self.add(LIT, fbox(side, plane, u0 + 0.25, u1 - 0.25, 1.38, 1.84, 0, 0.16))

    def aircon(self, x, y, z):
        """屋上の室外機"""
        self.block(x - 0.62, x + 0.62, y - 0.42, y + 0.42, z, z + 0.72, UNIT)
        self.add(STEEL, cyl(x, y, 0.30, z + 0.70, z + 0.76))
        self.cap(x - 0.62, x + 0.62, y - 0.42, y + 0.42, z + 0.72)

    # ---- 敷地の物
    def firewall(self, side, plane, u0, u1, h=1.75):
        """隣との境の防火壁（plane は外の面）。色の帯と笠木"""
        back = {"s": "n", "n": "s", "e": "w", "w": "e"}[side]
        self.add(WALL[0], fbox(side, plane, u0, u1, 0, h, -0.30, 0))
        for s, p in ((side, plane), (back, 0.30 - plane)):
            self.skin(WALL, s, p, u0, u1, 0, h, 0.03)
            self.add(self.accent[self.dim(s)], fbox(s, p, u0, u1, h - 0.58, h - 0.28, 0, 0.05))
            n = max(1, round((u1 - u0) / 1.9))
            self.add(WALL_LINE, *(fbox(s, p, u0 + (u1 - u0) * k / n - 0.07, u0 + (u1 - u0) * k / n + 0.07, 0, h - 0.58, 0, 0.045) for k in range(1, n)))
        self.add(self.snow_roof[0] if self.snow else WHITE[0], fbox(side, plane, u0 - 0.04, u1 + 0.04, h, h + 0.15, -0.36, 0.06))

    def vents(self, x, y, h=3.9):
        """地下のタンクの通気管 3 本"""
        for i in range(3):
            self.add(UNIT[1], cyl(x + 0.62 * i, y, 0.14, 0, h - 0.3 * i, n=8))
            self.add(IRON, cyl(x + 0.62 * i, y, 0.23, h - 0.3 * i, h - 0.3 * i + 0.26, n=8))
        self.add(IRON, box(x - 0.2, x + 1.44, y - 0.08, y + 0.08, 1.9, 2.08))

    def drums(self, x, y, n=3):
        for i in range(n):
            self.add(DRUMS[i % 3], cyl(x + 0.80 * i, y, 0.36, 0, 1.02))
            self.add(RUBBER_HI, cyl(x + 0.80 * i, y, 0.38, 0.46, 0.60))
            self.add(P.SNOW if self.snow else IRON, cyl(x + 0.80 * i, y, 0.30, 1.0, 1.08))

    def tyres(self, x, y, rows=2):
        """タイヤの棚: 立てて並べたタイヤ"""
        for i in range(rows):
            for k in range(4):
                self.add(RUBBER if k % 2 else RUBBER_HI, cyl(x + 1.0 * i, y, 0.44, 0.28 * k, 0.28 * (k + 1)))
            self.add(P.SNOW if self.snow else RUBBER, cyl(x + 1.0 * i, y, 0.40 if self.snow else 0.22, 1.12, 1.22))

    def vacuum(self, x, y):
        """車内の掃除機・空気入れの台"""
        self.block(x - 0.36, x + 0.36, y - 0.30, y + 0.30, 0, 1.30, UNIT)
        self.add(self.accent[0], box(x - 0.40, x + 0.40, y - 0.34, y + 0.34, 1.30, 1.56))
        self.add(RUBBER, box(x - 0.56, x - 0.36, y - 0.1, y + 0.1, 0.3, 1.3))
        self.add(YELLOW, box(x - 0.18, x + 0.18, y - 0.36, y + 0.36, 0.62, 0.94))
        self.cap(x - 0.40, x + 0.40, y - 0.34, y + 0.34, 1.56)

    def washer(self, x, y, hx=1.85, hy=1.25, h=3.1):
        """門の形の洗車機（車は y の向きに通る）。中に縦のブラシ 2 本と上のブラシ"""
        self.ground(GRATE, box(x - hx - 0.1, x - hx + 0.18, y - 3.0, y + 2.0, -0.05, 0.03), box(x + hx - 0.18, x + hx + 0.1, y - 3.0, y + 2.0, -0.05, 0.03))
        for sg in (-1, 1):
            a, b = sorted((x + sg * (hx - 0.55), x + sg * hx))
            self.block(a, b, y - hy, y + hy, 0.06, h - 0.7, UNIT)
            self.add(self.accent[self.dim("s")], box(a - 0.02, b + 0.02, y - hy - 0.05, y - hy + 0.1, 0.5, 0.84))
            self.add(self.accent[self.dim("n")], box(a - 0.02, b + 0.02, y + hy - 0.1, y + hy + 0.05, 0.5, 0.84))
            for yy in (y - hy + 0.30, y + hy - 0.30):
                c = x + sg * (hx - 0.93)
                self.add(BRUSH[0], cyl(c, yy, 0.38, 0.12, h - 0.9))
                self.add(BRUSH[1], *(cyl(c, yy, 0.41, z, z + 0.18) for z in (0.45, 1.0, 1.55)))
        for s, p in (("e", x + hx), ("w", -(x - hx))):           # 横の窓から見えるブラシ（入口が屋根に隠れる向きの手がかり）
            self.add(FRAME, fbox(s, p, y - 0.98, y + 0.98, 0.50, 2.24, 0, 0.06))
            self.add(BRUSH[0], fbox(s, p, y - 0.80, y + 0.80, 0.68, 2.06, 0, 0.10))
            self.add(BRUSH[1], *(fbox(s, p, y + u - 0.16, y + u + 0.16, 0.68, 2.06, 0, 0.13) for u in (-0.52, 0.12, 0.64)))
        f = self.block(x - hx - 0.1, x + hx + 0.1, y - hy - 0.1, y + hy + 0.1, h - 0.75, h, WHITE)
        for s, (p, a, b) in f.items():
            self.add(self.accent[self.dim(s)], fbox(s, p, a - 0.02, b + 0.02, h - 0.50, h - 0.18, 0, 0.05))
        for s in "sn":
            p, a, b = f[s]
            self.add(LAMP, fbox(s, p, x - 0.85, x + 0.85, h - 0.75, h - 0.50, 0, 0.06))
        self.add(UNIT[0], box(x - 0.9, x + 0.5, y - 0.5, y + 0.5, h, h + 0.35))
        self.cap(x - hx - 0.1, x + hx + 0.1, y - hy - 0.1, y + hy + 0.1, h, 0.14)
        if self.snow:
            self.add(SNOW_EDGE, *(fbox(s, *f[s], h, h + 0.17, -0.28, 0.01) for s in self.back))

    def car(self, x, y, along, paint, flip=1, snow=False):
        """止まっている車（長さ 3.2・幅 1.42）。along は向きの軸（0 = x・1 = y）、flip = 1 で前が + の側"""
        mats = CAR_PAINT[paint]

        def bx(a0, a1, b0, b1, z0, z1):
            a0, a1 = sorted((a0 * flip, a1 * flip))
            return box(x + a0, x + a1, y + b0, y + b1, z0, z1) if along == 0 else box(x + b0, x + b1, y + a0, y + a1, z0, z1)

        def prof(pts, b0, b1):
            if along == 0:
                return ex_y([(x + a * flip, z) for a, z in pts], y + b0, y + b1)
            vs = [[(x + b, y + a * flip, z) for a, z in pts] for b in (b0, b1)]
            return wa_parts.M._prism(*vs)
        w = 0.71
        body = [(-1.58, 0.20), (1.56, 0.20), (1.60, 0.52), (0.92, 0.70), (-1.50, 0.72), (-1.60, 0.55)]
        cabin = [(-1.42, 0.70), (0.86, 0.68), (0.28, 1.20), (-1.12, 1.22)]
        self.add(mats[0], prof(body, -w, w), prof([(-1.16, 1.17), (0.30, 1.15), (0.20, 1.29), (-1.06, 1.31)], -w + 0.16, w - 0.16))
        self.add(CAR_GLASS, prof(cabin, -w + 0.12, w - 0.12))
        self.add(mats[1], *(prof([(-0.42, 0.7), (-0.24, 0.7), (-0.30, 1.2), (-0.46, 1.2)], sg * (w - 0.11) - 0.02, sg * (w - 0.11) + 0.02) for sg in (-1, 1)))
        for a in (-1.0, 0.98):
            for sg in (-1, 1):
                lo, hi = sorted((sg * (w - 0.2), sg * (w + 0.03)))
                self.add(RUBBER, prof([(a + 0.31 * c, 0.31 + 0.31 * s) for c, s in ((1, 0), (0.7, 0.7), (0, 1), (-0.7, 0.7), (-1, 0), (-0.7, -0.7), (0, -1), (0.7, -0.7))], lo, hi))
        for b0, b1 in ((-0.60, -0.28), (0.28, 0.60)):
            self.add(HEAD, bx(1.50, 1.63, b0, b1, 0.40, 0.56))
            self.add(TAIL, bx(-1.64, -1.50, b0, b1, 0.44, 0.62))
        if snow and self.snow:
            self.add(P.SNOW, prof([(-1.12, 1.29), (0.26, 1.27), (0.20, 1.40), (-1.06, 1.42)], -w + 0.18, w - 0.18))

    def sign(self, x, y, top, side="s"):
        """道の脇の看板: 柱と、計量機の絵の板（両面）。地は帯の色。
        線だけで描くと文字に見えるので、白い箱の塊・表示の窓・箱の上から回るホース・赤いノズルに色を分ける。
        夜に光るのは箱だけ（ホースも光らせると、つながって文字に見える）"""
        hw, d, z = 1.26, 0.24, top - 2.75
        self.add(BASE[0], box(x - 0.45, x + 0.45, y - 0.35, y + 0.35, 0, 0.3))
        self.block(x - 0.2, x + 0.2, y - 0.16, y + 0.16, 0.3, z, POST)
        for s, (p, a, b) in self.faces(x - hw, x + hw, y - d, y + d).items():
            self.add(self.accent[self.dim(s)], fbox(s, p, a, b, z - 0.02, top, -0.2, 0))
        for s, p in (("s", -(y - d)), ("n", y + d)):
            m = 1 if s == "s" else -1                                # 裏でも、ホースが見る人の右に来る

            def q(u0, u1, v0, v1, mat, out=0.05):
                u0, u1 = sorted((x + m * u0, x + m * u1))
                self.add(mat, fbox(s, p, u0, u1, z + v0, z + v1, 0, out))
            q(-0.90, 0.22, 0.30, 2.42, LAMP)                         # 箱
            q(-1.04, 0.36, 0.30, 0.58, LAMP)                         # 台
            q(-0.74, 0.06, 1.42, 2.10, SIGN_WINDOW, 0.09)                # 表示の窓
            q(0.22, 0.98, 1.94, 2.24, HOSE)
            q(0.68, 0.98, 1.20, 2.24, HOSE)
            q(0.52, 0.98, 0.78, 1.34, NOZZLES[0], 0.09)
        self.add(self.snow_roof[0] if self.snow else WHITE[0], box(x - hw - 0.04, x + hw + 0.04, y - d - 0.04, y + d + 0.04, top, top + 0.12))

    def planter(self, x0, x1, y0, y1, seed, h=0.72):
        """縁石で囲った植え込み"""
        self.add(KERB, box(x0, x1, y0, y1, 0, 0.24))
        self.add(P.SNOW if self.snow else SOIL, box(x0 + 0.16, x1 - 0.16, y0 + 0.16, y1 - 0.16, 0.2, 0.28))
        long, n = x1 - x0 >= y1 - y0, max(1, round(max(x1 - x0, y1 - y0) / 0.85))
        for i in range(n):
            t = (i + 0.5) / n
            x, y = (x0 + (x1 - x0) * t, (y0 + y1) / 2) if long else ((x0 + x1) / 2, y0 + (y1 - y0) * t)
            self.bush(x, y, min(0.52, min(x1 - x0, y1 - y0) / 2), h + 0.10 * (i % 2), seed + 3 * i)

    # ---- 地面
    def grounds(self, hy, roof, clear):
        """敷地の舗装。roof（屋根の四角）の下は明るい床で、縁に溝の蓋。雪では roof と clear（車と人の通り道）だけ舗装が出る"""
        if self.snow:
            self.ground(P.SNOW_OPEN, box(-10, 10, -hy, hy, UNDER, -0.01))
        for x0, x1, a, b in clear if self.snow else [(-10, 10, -hy, hy)]:
            self.ground(PAVE, box(x0, x1, a, b, UNDER if not self.snow else -0.05, 0.0))
            xs, ys = [-10 + 2.5 * i for i in range(1, 8)], [-hy + 2.5 * i for i in range(1, int(hy / 1.25))]
            self.ground(JOINT, *(box(x - 0.07, x + 0.07, a, b, -0.05, 0.010) for x in xs if x0 < x < x1), *(box(x0, x1, y - 0.07, y + 0.07, -0.05, 0.010) for y in ys if a < y < b))
        x0, x1, a, b = roof
        self.ground(GRATE, box(x0, x1, a, b, -0.05, 0.016))
        g = 0.26
        self.ground(PAVE_IN, box(x0 + g, x1 - g, a + g, b - g, -0.05, 0.022))
        n = round((x1 - x0) / 2.5)
        self.ground(JOINT, *(box(x0 + (x1 - x0) * k / n - 0.06, x0 + (x1 - x0) * k / n + 0.06, a + g, b - g, -0.05, 0.028) for k in range(1, n)))

    def line(self, *rects):
        self.ground(PAINT, *(box(*r, -0.05, 0.034) for r in rects))

    def arrow(self, x, y, d):
        """入口・出口の白い矢印（d = 1 なら奥へ、-1 なら道へ）"""
        z = lambda x, y: 0.0  # noqa: E731
        head = [(x - 0.50, y + 0.10 * d), (x + 0.50, y + 0.10 * d), (x, y + 0.95 * d)]
        self.ground(PAINT, slab(head if d > 0 else head[::-1], z, -0.05, 0.034), box(x - 0.17, x + 0.17, *sorted((y - 0.85 * d, y + 0.12 * d)), -0.05, 0.034))

    def light(self, x0, x1, y0, y1, peak):
        """屋根の下の灯りのこぼれ。縁の外へ 1.5 ほど弱く延びる"""
        nx, ny = max(1, round((x1 - x0) / 3)), max(1, round((y1 - y0) / 3))
        self.spills += [(x0 + (x1 - x0) * (i + 0.5) / nx, y0 + (y1 - y0) * (j + 0.5) / ny, 4.2, 3.8, peak) for i in range(nx) for j in range(ny)]


def small(m, layout):
    """a: 島 1 本の小型。左に屋根、右の奥に事務所"""
    k = Station(m, layout)
    roof, z = (-9.3, 3.5, -4.55, 0.95), 4.0
    k.grounds(5, roof, [(-9.3, -4.9, -5, -4.5), (-0.6, 3.5, -5, -4.5), (3.5, 8.0, -3.4, -0.5), (-3.2, 1.6, 0.9, 3.4)])
    k.island(-8.3, 2.5, -1.8, (-5.0, -0.8), (-7.3, 1.5), z)
    k.canopy(*roof, z)
    k.car(-4.7, -0.25, 0, "wine", -1)
    # 事務所
    x0, x1, y0, y1 = 5.1, 9.5, -0.5, 4.3
    k.house(x0, x1, y0, y1, 2.95)
    k.glass("s", -y0, 5.45, 9.15, 0.55, 2.35, 4, door=1)
    k.glass("w", -x0, -0.15, 2.35, 0.55, 2.35, 2)
    k.door("w", -x0, 3.45)
    k.window("e", x1, 0.9, 1.9, 1.05, 2.25)
    k.window("e", x1, 3.3, 0.9, 1.45, 2.25)
    k.window("n", y1, 6.3, 1.3, 1.25, 2.25)
    k.door("n", y1, 8.5)
    k.aircon(7.9, 2.9, 3.12)
    # 奥の防火壁と小物
    k.firewall("n", 4.88, -9.88, 4.7)
    k.firewall("w", 9.88, 1.6, 4.88)
    k.vents(-3.7, 4.2, 3.3)
    k.planter(-9.3, -6.2, 3.55, 4.45, 11)
    k.vacuum(-5.1, 4.0)
    k.drums(-1.1, 4.05)
    k.tyres(2.2, 3.95)
    # 道の側
    k.planter(-4.5, -1.0, -4.98, -4.50, 41, 0.50)
    k.sign(7.6, -4.25, 6.2)                                  # どの向きでも、平屋根に隠れず事務所の窓に重ならない所
    k.planter(4.3, 6.4, -4.85, -4.05, 61, 0.6)
    k.light(*roof, 15)
    k.spills += [(7.0, -1.6, 3.4, 2.0, 14), (4.4, 0.8, 1.6, 2.4, 10)]
    return k


def large(m, layout):
    """b: 島 2 本の大型。右に事務所と整備の棟、左の奥に洗車機"""
    k = Station(m, layout)
    roof, z = (-9.3, 3.5, -9.0, 0.6), 4.2
    k.grounds(10, roof, [(-9.3, -4.9, -10, -8.9), (-0.9, 3.5, -10, -8.9), (3.5, 5.3, -6.5, 9.2), (5.3, 9.0, -6.5, -3.6), (-8.4, -5.0, 0.5, 9.2)])
    for y in (-6.75, -1.65):
        k.island(-8.3, 2.5, y, (-5.0, -0.8), (-7.3, 1.5), z)
    k.canopy(*roof, z)
    k.car(-4.8, -5.15, 0, "silver", 1)
    k.car(-0.6, -0.10, 0, "wine", -1)
    # 事務所と整備の棟
    x0, x1, ym = 5.3, 9.5, 3.0
    k.house(x0, x1, -3.5, ym, 3.0)
    k.glass("s", 3.5, 5.65, 9.15, 0.55, 2.4, 4, door=1)
    k.glass("w", -x0, -3.1, 1.3, 0.55, 2.4, 4, door=3)
    k.glass("e", x1, -3.1, -0.5, 0.75, 2.4, 3)
    k.window("e", x1, 1.4, 1.3, 1.35, 2.3)
    k.aircon(7.2, 0.6, 3.17)
    k.aircon(8.3, 2.0, 3.17)
    k.house(x0, x1, ym + 0.1, 9.4, 3.9)
    k.bay("w", -x0, 3.7, 5.9, 2.75, True)
    k.bay("w", -x0, 6.6, 8.8, 2.75, False)
    k.window("e", x1, 4.9, 1.6, 1.6, 2.6)
    k.window("e", x1, 7.6, 1.6, 1.6, 2.6)
    k.window("n", 9.4, 6.5, 1.5, 1.6, 2.6)
    k.door("n", 9.4, 8.5)
    # 洗車機・駐車の枠・防火壁
    k.washer(-6.7, 5.4)
    k.firewall("n", 9.88, -9.88, 4.9)
    k.firewall("w", 9.88, 2.2, 9.88)
    if not k.snow:
        k.line(*((x - 0.13, x + 0.13, 5.2, 8.6) for x in (-3.6, -1.4, 0.8, 3.0)))
    k.car(1.9, 6.9, 1, "navy", 1, snow=True)
    k.vents(-4.2, 9.2, 3.3)
    k.planter(-1.9, 1.5, 8.75, 9.5, 11)
    k.drums(2.4, 9.1)
    k.vacuum(-4.1, 4.2)
    k.tyres(4.45, 2.35, 1)
    k.tyres(4.45, 9.0, 1)
    # 道の側
    k.planter(-4.4, -1.5, -9.95, -9.15, 41, 0.55)
    k.sign(8.5, -9.1, 6.2)
    k.planter(4.8, 7.2, -9.7, -8.7, 61, 0.7)
    if not k.snow:
        k.arrow(4.4, -5.6, -1)
    H.tree(m, 6.0, -9.2, 2.7, 0.9, 5)
    k.light(*roof, 15)
    k.spills += [(7.4, -4.6, 3.4, 2.2, 14), (4.4, -0.9, 1.9, 3.4, 11), (4.2, 4.8, 2.2, 2.2, 13), (-6.7, 3.6, 2.4, 2.0, 11), (-6.7, 7.4, 2.4, 1.8, 9)]
    return k


KINDS = {"a": small, "b": large}


def sheet(name, kind):
    """シート name を描く"""
    wa_parts.sheet(name, SIZES[kind], KINDS[kind])
