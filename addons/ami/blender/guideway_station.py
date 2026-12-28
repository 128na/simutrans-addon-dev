"""新交通（1 マス複線）の高架駅（#1703）のシートを描く。道路の真ん中の上に建つ、相対式ホームの小さな途中駅。

形: 奥（画面の奥の側）のホームだけに薄い片持ちの屋根を架け、手前は屋根なしで、低い手すり・ベンチ・駅名の札だけを置く。
ホームの縁の可動柵は置かない（等倍では奥のホームの床と黄色い線を隠し、ただの壁に見えた）。
手前の絵は車両の後に描かれるので、手前の物は、停まった車両の窓（z 1.24〜1.88）が隠れない高さに抑える。
座標: 1 マス = 10、マスの中心が原点、z = 0 が way の高さ（guideway_dims.py と同じ）。u = 軌道の中心からの距離、y = 軌道に沿う向き。
形は南北で作り、東西は 90 度回す（+y の北が西に、-u が南になる）。タイルの中心はセルの (128, 159) で、dat の描画位置は -64,-64（ropeway.py と同じ）。
シート（4 行 10 列）: 行 0 奥の絵・行 1 手前の絵・行 2 雪の奥の絵・行 3 雪の手前の絵。列 0〜7 が配置（dims=1,1,8。bit0 = 東西、bit1 = 南・東の端が切れる、bit2 = 北・西の端が切れる）、
    行 0 の列 8 はアイコン（空けておく）、列 9 はカーソル（配置 0 の奥と手前を重ねた絵）。アイコンとカーソルは夏だけ。
雪: 屋根・柵・小物の上に載せ、ホームの床は除雪した見え方（軌道の側の縁と柵の際にだけ残す）。屋根の縁は濃い灰のままにする（白いと雪の地面に消える）。
夜: 屋根の下の灯具・案内板・自動販売機・手前の低い灯を、本体の夜に光る色で塗る。床に半透明の光は置かない。光は手前の絵にしか置けず
    （ropeway.py の _light）、奥のホームの床は停まった車両の陰に入るので、置くと車体の上に光が乗る。
"""
import guideway_dims as G
import ropeway
import ropeway_models as M
from sheetlib import core
from sheetlib.depot_model import SNOW, SNOW_LOW, box, ex_y, flat, mottled
from sheetlib.station_parts import CITY_FOLDED_EDGE_SNOW as ROOF_EDGE_SNOW

# ---- ホーム
LAP = 0.06                          # 隣のマスへ重ねる長さ（継ぎ目の透け防止）
CAR_HALF = 0.875                    # 車体の半幅
PLAT_IN = G.TRACK + CAR_HALF + 0.065    # ホームの内の縁（車体の側面から 0.065 離す）
PLAT_OUT = 4.96                     # ホームの外の縁（タイルの辺 5.0 の内）
FLOOR = G.RUN_Z + 0.48              # ホームの床の高さ
PAVE_T = 0.08                       # 床の舗装の厚み
PLAT_BOTTOM = 0.10                  # 張り出しの下の面
END_Y = 4.90                        # 切れる端の、ホームの端
LINE = (3.84, 4.02)                 # 黄色い線（内の縁, 外の縁）
BRACKETS = (-3.75, -1.25, 1.25, 3.75)   # 張り出しを受ける腕の位置
JOINTS = (-2.5, 2.5)                # 外の面の目地

# ---- 柵
FENCE_U = 4.86                      # 外の柵の中心
FENCE_FAR = 1.36                    # 奥の柵の上端（板を張る）
FENCE_NEAR = 1.12                   # 手前の手すりの上端（板を張らず、すき間から床を見せる）
RAIL_T = 0.13                       # 柵の横の材の太さ（1px）
PITCH = 1.25                        # 柵の支柱の間隔

# ---- 屋根（奥だけ）
ROOF_Z = G.RUN_Z + 3.24             # 屋根の下面（外の縁）
ROOF_T = 0.12
ROOF_RISE = 0.10                    # 内の縁の上がり
ROOF_IN, ROOF_OUT = 3.52, 4.96
ROOF_END = 4.45                     # 切れる端で屋根が止まる所
ROOF_LIP = 0.10                     # 明るい縁の幅
POSTS = (-2.5, 2.5)
NEAR_POSTS = (0.0,)                 # 手前の柱は 1 本。車両の窓の真ん中を避けて、車両の境の位置
POST_U, POST_W = 4.72, 0.17
LAMP_U = (3.66, 3.80)               # 屋根の下の灯具
LAMP_Z = (3.08, 3.34)
LAMP_HALF = 0.7                     # 灯具の長さの半分（柱の位置に 1 本ずつ）

# ---- 小物
BENCH_U = (4.12, 4.42)
BENCH_HALF = 0.75
BENCH_SEAT, BENCH_BACK = 0.88, 1.18     # 座面と背もたれの上端
SIGN_U = 4.50                       # 駅名の札
SIGN_HALF = 0.72
SIGN_Z = (0.98, 1.38)
LIGHT_U, LIGHT_W, LIGHT_TOP = 4.50, 0.24, 1.38      # 手前の低い灯
BOARD_U, BOARD_HALF, BOARD_Z = 4.62, 0.62, (1.12, 2.10)     # 奥の案内板
VEND_U, VEND_HALF, VEND_TOP = (4.28, 4.70), 0.42, 1.95      # 奥の自動販売機

# ---- 雪
CAP = 0.10                          # 柵・小物に載る雪の厚み
ROOF_SNOW = 0.10                    # 屋根の雪の厚み
ROOF_SNOW_LIP = 0.15                # 雪の絵の、屋根の濃い縁の幅
DRIFT_T = 0.03                      # 床に残る雪の厚み
DRIFT_NEAR = 0.5                    # 手前の柵の際の雪の幅の倍率（広いと、手すりのすき間の奥が白く埋まって床も手すりも読めない）
DRIFTS = ((-5, -3.1, 0.30), (-3.1, -1.7, 0.18), (-1.7, 0.9, 0.26), (0.9, 2.2, 0.16), (2.2, 5, 0.30))     # 柵の際の雪（y の範囲と幅）

# ---- 材質
CONC = mottled("gst_conc", (0.60, 0.585, 0.54), 0.05, 2.4, 0.05)        # 軌道の床版と同じ
FASCIA = mottled("gst_fascia", (0.74, 0.735, 0.71), 0.03, 2.4, 0.04)
PAVE = flat("gst_pave", (0.47, 0.475, 0.47), 0.9)
EDGE = flat("gst_edge", (0.84, 0.84, 0.81), 0.8)
YELLOW = flat("gst_yellow", (0.70, 0.63, 0.20), 0.8)
SEAM = flat("gst_seam", (0.36, 0.36, 0.35), 0.9)
BRACKET = flat("gst_bracket", (0.42, 0.415, 0.39), 0.85)
GLASS = flat("gst_glass", (0.36, 0.44, 0.48), 0.4)
FRAME = flat("gst_frame", (0.84, 0.85, 0.85), 0.6)
STEEL = flat("gst_steel", (0.60, 0.62, 0.63), 0.6)
ROOF = flat("gst_roof", (0.53, 0.54, 0.54), 0.6)
ROOF_RIB = flat("gst_roof_rib", (0.38, 0.39, 0.39), 0.7)
ROOF_EDGE = flat("gst_roof_edge", (0.92, 0.925, 0.92), 0.6)
WOOD = flat("gst_wood", (0.52, 0.27, 0.10), 0.8)
INK = flat("gst_ink", (0.07, 0.10, 0.14), 0.7)
CABINET = flat("gst_cabinet", (0.70, 0.72, 0.73), 0.5)
LIT = flat("gst_lit", (0.90, 0.90, 0.95), 0.4, "light_white")           # 昼はほぼ白、夜は灯る


OPT = {}                            # ラウンドの描き分け（blender/refine/round_guideway.py が足す。空なら土台）
RUT_U, BRAKE = 0.48, {"light": ((0.20, 0.20, 0.19), 0.24), "heavy": ((0.12, 0.12, 0.115), 0.30)}   # 制動の黒ずみ: 色と半幅
_BRAKE_MATS = {}
RUT_BASE = (0.26, 0.26, 0.25)      # 轍の色（guideway.RUT_DARK と同じ。黒ずみの端の色）
DOT = flat("gst_dot", (0.70, 0.63, 0.20), 0.8)
TILE_SEAM = flat("gst_tile_seam", (0.24, 0.245, 0.24), 0.9)
TROD = flat("gst_trod", (0.28, 0.275, 0.26), 0.9)
DRIP = flat("gst_drip", (0.34, 0.325, 0.28), 0.9)
FROST = flat("gst_frost", (0.70, 0.80, 0.86), 0.4)
EDGE_SHADOW = flat("gst_edge_shadow", (0.19, 0.21, 0.24), 0.8)


def _roof_look():
    """屋根の板・継ぎ目の色と、継ぎ目の本数、端の汚れの色"""
    look = OPT.get("roofmat")
    if look == "blue":
        return (flat("gst_roof_blue", (0.45, 0.57, 0.68), 0.5), flat("gst_roof_blue_rib", (0.30, 0.40, 0.50), 0.6), 8, None)
    if look == "silver":
        return (flat("gst_roof_silver", (0.66, 0.69, 0.72), 0.5), flat("gst_roof_silver_rib", (0.47, 0.50, 0.53), 0.6), 6,
                flat("gst_roof_stain", (0.50, 0.49, 0.44), 0.8))
    return None


def _rect(a, b, z0, z1):
    return [(a, z0), (b, z0), (b, z1), (a, z1)]


class _Side:
    """片側（s = ±1）のホームを組む。形は u の正の側で書き、s で折り返す。
    札は near・far（描く物）と x（隣のマスの物。描かず、影だけを落とす）"""

    def __init__(self, parts, s, near, south, north):
        self.parts, self.s, self.near, self.snow = parts, s, near, parts.snow
        self.tag = "near" if near else "far"
        self.south, self.north = south, north
        self.lo, self.hi = -END_Y if south else -5 - LAP, END_Y if north else 5 + LAP
        self.beyond = [r for cut, r in ((south, (-9, self.lo)), (north, (self.hi, 9))) if not cut]

    def run(self, mat, pts, y0=None, y1=None, tag=None):
        """(u, z) の多角形を、軌道に沿って押し出す"""
        pts = [(self.s * a, z) for a, z in pts]
        geo = ex_y(pts if self.s > 0 else pts[::-1], self.lo if y0 is None else y0, self.hi if y1 is None else y1)
        self.parts.add(tag or self.tag, mat, geo)

    def block(self, mat, a, b, y0, y1, z0, z1):
        self.parts.add(self.tag, mat, box(*sorted((self.s * a, self.s * b)), y0, y1, z0, z1))

    def bar(self, mat, p, q, w, h):
        self.parts.add(self.tag, mat, M.bar((self.s * p[0], *p[1:]), (self.s * q[0], *q[1:]), w, h))

    def cap(self, a, b, y0, y1, z, t=CAP):
        """物の上に載る雪"""
        if self.snow:
            self.block(SNOW, a, b, y0, y1, z, z + t)

    def platform(self):
        under = FLOOR - PAVE_T
        self.run(CONC, _rect(PLAT_IN, G.HALF + 0.2, 0, under))
        self.run(FASCIA, _rect(G.HALF + 0.1, PLAT_OUT, PLAT_BOTTOM, under))
        self.run(PAVE, _rect(PLAT_IN, PLAT_OUT, under, FLOOR))
        self.run(EDGE, _rect(PLAT_IN - 0.01, PLAT_IN + 0.20, under - 0.02, FLOOR + 0.012))
        if OPT.get("floor") and not self.snow:
            self.floor_marks()
        else:
            self.run(YELLOW, _rect(*LINE, FLOOR, FLOOR + 0.012))
        if self.snow:                   # 除雪の残り: 軌道の側の縁と、柵の際
            self.run(SNOW, _rect(PLAT_IN - 0.01, PLAT_IN + 0.20, FLOOR, FLOOR + DRIFT_T))
            for y0, y1, w in DRIFTS:
                y0, y1 = self.lo if y0 == -5 else y0, self.hi if y1 == 5 else y1
                w *= DRIFT_NEAR if self.near else 1
                self.block(SNOW, FENCE_U - w, FENCE_U, y0, y1, FLOOR, FLOOR + DRIFT_T)
        if OPT.get("wall") == "joint" and not self.snow:
            for i in range(9):
                y = -5 + (i + 0.5) * 10 / 9
                if self.lo < y < self.hi:
                    self.block(SEAM, 4.5, PLAT_OUT + 0.012, y - 0.03, y + 0.03, PLAT_BOTTOM, under)
                    if i % 3 == 1:
                        self.block(DRIP, 4.5, PLAT_OUT + 0.010, y + 0.06, y + 0.30, PLAT_BOTTOM, under - 0.14)
        for y in BRACKETS:
            self.bar(BRACKET, (G.HALF + 0.02, y, 0.04 - G.SLAB), (4.80, y, 0.06), 0.22, 0.2)
        for y in JOINTS:
            self.block(SEAM, 4.5, PLAT_OUT + 0.012, y - 0.05, y + 0.05, PLAT_BOTTOM, under)
        for y0, y1 in self.beyond:
            self.run(CONC, _rect(PLAT_IN, PLAT_OUT, PLAT_BOTTOM, FLOOR), y0, y1, "x")

    def floor_marks(self):
        kind = OPT["floor"]
        inner, outer = PLAT_IN + 0.22, PLAT_OUT - 0.05
        step = 1.25 if kind == "tile" else 2.5
        y = -5 + step / 2
        while y < 5:
            if self.lo < y < self.hi:
                self.block(TILE_SEAM, inner, outer, y - 0.07, y + 0.07, FLOOR, FLOOR + 0.008)
            y += step
        if kind == "tile":
            self.run(TILE_SEAM, _rect(4.40, 4.46, FLOOR, FLOOR + 0.008))
            y = -5 + 0.2
            while y < 5:          # 点字の列
                if self.lo < y < self.hi - 0.25:
                    self.block(DOT, *LINE, y, y + 0.22, FLOOR, FLOOR + 0.012)
                y += 0.45
        else:
            self.run(YELLOW, _rect(*LINE, FLOOR, FLOOR + 0.012))
            for y in (-2.5, 2.5):     # 乗車位置の踏み跡
                self.block(TROD, inner - 0.2, LINE[0] - 0.02, y - 0.75, y + 0.75, FLOOR, FLOOR + 0.006)
                self.block(TROD, LINE[1] + 0.02, 4.3, y - 0.45, y + 0.45, FLOOR, FLOOR + 0.006)

    def brake(self):
        """駅の前後の制動の黒ずみ: 走行路の轍を濃く太くする。切れる端へ向けて轍の色へ薄くする"""
        dark, half = BRAKE[OPT["brake"]]
        n = 10
        for i in range(n):
            y0, y1 = -5 + 10 * i / n, -5 + 10 * (i + 1) / n
            mid = (y0 + y1) / 2
            f = 1.0
            if self.south:
                f = min(f, (mid + 5) / 5.0)
            if self.north:
                f = min(f, (5 - mid) / 5.0)
            level = max(1, round(f * 4))
            col = tuple(RUT_BASE[k] + (dark[k] - RUT_BASE[k]) * level / 4 for k in range(3))
            key = (OPT["brake"], level)
            if key not in _BRAKE_MATS:
                _BRAKE_MATS[key] = mottled(f"gst_brake_{key[0]}_{level}", col, 0.03, 2.0, 0.08, stain_scale=0.45)
            w = 0.15 + (half - 0.15) * level / 4
            for u in (c + s * RUT_U for c in (-G.TRACK, G.TRACK) for s in (-1, 1)):
                self.parts.add("far", _BRAKE_MATS[key], box(u - w, u + w, y0 - (LAP if i == 0 and not self.south else 0),
                                                           y1 + (LAP if i == n - 1 and not self.north else 0), G.RUN_Z, G.RUN_Z + 0.014))

    def fence(self):
        top = FENCE_NEAR if self.near else FENCE_FAR
        self.run(FRAME, _rect(FENCE_U - 0.08, FENCE_U + 0.08, top - RAIL_T, top))
        self.cap(FENCE_U - 0.08, FENCE_U + 0.08, self.lo, self.hi, top)
        if not self.near:
            if OPT.get("wall") == "frost" and not self.snow:
                self.run(FROST, _rect(FENCE_U - 0.03, FENCE_U + 0.03, FLOOR, top - RAIL_T))
                self.run(SEAM, _rect(FENCE_U - 0.04, FENCE_U + 0.04, FLOOR + 0.42, FLOOR + 0.47))
                for i in range(16):
                    y = -5 + (i + 0.5) * PITCH / 2
                    self.block(FRAME, FENCE_U - 0.05, FENCE_U + 0.05, y - 0.04, y + 0.04, FLOOR, top - RAIL_T)
            else:
                self.run(GLASS, _rect(FENCE_U - 0.03, FENCE_U + 0.03, FLOOR, top - RAIL_T))
            for y0, y1 in self.beyond:
                self.run(GLASS, _rect(FENCE_U - 0.07, FENCE_U + 0.07, FLOOR, top), y0, y1, "x")
        for i in range(8):
            y = -5 + (i + 0.5) * PITCH
            self.block(FRAME, FENCE_U - 0.07, FENCE_U + 0.07, y - 0.075, y + 0.075, FLOOR, top)
        for cut, y in ((self.south, -END_Y + 0.08), (self.north, END_Y - 0.08)):       # 切れる端の柵
            if cut:
                a, b = PLAT_IN + 0.03, FENCE_U + 0.08
                self.block(GLASS, a, b, y - 0.03, y + 0.03, FLOOR, top - RAIL_T)
                self.block(FRAME, a, b, y - 0.07, y + 0.07, top - RAIL_T, top)
                self.cap(a, b, y - 0.08, y + 0.08, top)
                for c in (a + 0.08, b - 0.08):
                    self.block(FRAME, c - 0.08, c + 0.08, y - 0.08, y + 0.08, FLOOR, top)

    def roof(self):
        r0, r1 = -ROOF_END if self.south else self.lo, ROOF_END if self.north else self.hi

        def under(a):
            return ROOF_Z + ROOF_RISE * (ROOF_OUT - a) / (ROOF_OUT - ROOF_IN)

        def sheet(a, b, d0, d1):
            return [(a, under(a) + d0), (b, under(b) + d0), (b, under(b) + d1), (a, under(a) + d1)]
        lip = (-0.03, ROOF_T + (ROOF_SNOW if self.snow else 0.02))
        edge, w = (ROOF_EDGE_SNOW, ROOF_SNOW_LIP) if self.snow else (ROOF_EDGE, ROOF_LIP)
        rib, top = (SNOW_LOW, ROOF_T + ROOF_SNOW) if self.snow else (ROOF_RIB, ROOF_T)
        look = None if self.snow else _roof_look()
        roof, ribs, stain = ROOF, 4, None
        if look:
            roof, rib, ribs, stain = look
        self.run(roof, sheet(ROOF_IN, ROOF_OUT, 0, ROOF_T), r0, r1)
        if self.snow:
            self.run(SNOW, sheet(ROOF_IN + w, ROOF_OUT - w, ROOF_T, top), r0, r1)
        self.run(edge, sheet(ROOF_OUT - w, ROOF_OUT, *lip), r0, r1)
        self.run(edge, sheet(ROOF_IN - 0.01, ROOF_IN + w, *lip), r0, r1)
        for cut, y0 in ((self.south, r0), (self.north, r1 - 0.13)):
            if cut:
                self.run(edge, sheet(ROOF_IN, ROOF_OUT, *lip), y0, y0 + 0.13)
        for i in range(ribs):                   # 屋根の板の継ぎ目
            y = -5 + (i + 0.5) * 10 / ribs
            if r0 < y < r1:
                half = 0.09 if ribs == 4 else 0.07
                self.run(rib, sheet(ROOF_IN + w, ROOF_OUT - w, top, top + 0.012), y - half, y + half)
        if stain:                               # 軒先の汚れ
            for y0, y1 in ((-4.7, -3.9), (-1.4, -0.9), (1.9, 3.0)):
                if r0 < y0 and y1 < r1:
                    self.run(stain, sheet(ROOF_OUT - w - 0.36, ROOF_OUT - w, top, top + 0.014), y0, y1)
        if look:                                # 軒先の下の細い影の線
            self.run(EDGE_SHADOW, sheet(ROOF_OUT - 0.09, ROOF_OUT + 0.012, -0.09, -0.03), r0, r1)
            self.run(EDGE_SHADOW, sheet(ROOF_IN - 0.022, ROOF_IN + 0.09, -0.09, -0.03), r0, r1)
        for y in NEAR_POSTS if self.near else POSTS:
            self.block(STEEL, POST_U - POST_W / 2, POST_U + POST_W / 2, y - POST_W / 2, y + POST_W / 2, FLOOR, ROOF_Z)
            self.bar(STEEL, (POST_U, y, ROOF_Z - 0.28), (ROOF_IN + 0.2, y, under(ROOF_IN) - 0.05), 0.12, 0.14)
            if self.near:               # 手前の灯は停まった車両の上に重なるので置かない
                continue
            self.block(LIT, *LAMP_U, y - LAMP_HALF, y + LAMP_HALF, *LAMP_Z)
            if self.snow:               # 灯具の下の縁。昼の灯の色は雪の地面とほぼ同じで、屋根の下の穴に見える
                self.block(STEEL, *LAMP_U, y - LAMP_HALF, y + LAMP_HALF, LAMP_Z[0] - 0.20, LAMP_Z[0])
        for y0, y1 in self.beyond:
            self.run(ROOF, sheet(ROOF_IN, ROOF_OUT, 0, ROOF_T), y0, y1, "x")

    # ---- 小物（y は中心）
    def bench(self, y):
        a, b = BENCH_U
        self.block(WOOD, a, b, y - BENCH_HALF, y + BENCH_HALF, BENCH_SEAT - 0.12, BENCH_SEAT)
        self.block(WOOD, b - 0.10, b, y - BENCH_HALF, y + BENCH_HALF, BENCH_SEAT, BENCH_BACK)
        self.cap(a, b - 0.10, y - BENCH_HALF, y + BENCH_HALF, BENCH_SEAT, 0.06)
        self.cap(b - 0.12, b + 0.02, y - BENCH_HALF, y + BENCH_HALF, BENCH_BACK)
        for d in (-0.5, 0.5):
            self.block(STEEL, a + 0.05, b - 0.05, y + d - 0.07, y + d + 0.07, FLOOR, BENCH_SEAT - 0.12)

    def name_sign(self, y):
        """駅名の札: 濃い板と、中ほどの白い帯（字は無い）。白い板だと車体の白い裾に溶ける"""
        z0, z1 = SIGN_Z
        for d in (-SIGN_HALF + 0.1, SIGN_HALF - 0.1):
            self.block(STEEL, SIGN_U - 0.05, SIGN_U + 0.05, y + d - 0.07, y + d + 0.07, FLOOR, z0)
        self.block(INK, SIGN_U - 0.07, SIGN_U + 0.07, y - SIGN_HALF, y + SIGN_HALF, z0, z1)
        self.block(FRAME, SIGN_U - 0.09, SIGN_U + 0.09, y - SIGN_HALF + 0.2, y + SIGN_HALF - 0.2, z0 + 0.12, z0 + 0.27)
        self.cap(SIGN_U - 0.09, SIGN_U + 0.09, y - SIGN_HALF, y + SIGN_HALF, z1)

    def low_light(self, y):
        w = LIGHT_W / 2
        self.block(STEEL, LIGHT_U - w * 0.7, LIGHT_U + w * 0.7, y - w * 0.7, y + w * 0.7, FLOOR, LIGHT_TOP - 0.24)
        self.block(LIT, LIGHT_U - w, LIGHT_U + w, y - w, y + w, LIGHT_TOP - 0.24, LIGHT_TOP)

    def board(self, y):
        """案内板: 濃い枠の中の、灯る面"""
        z0, z1 = BOARD_Z
        self.block(INK, BOARD_U - 0.06, BOARD_U + 0.06, y - BOARD_HALF, y + BOARD_HALF, z0, z1)
        self.block(LIT, BOARD_U - 0.09, BOARD_U, y - BOARD_HALF + 0.14, y + BOARD_HALF - 0.14, z0 + 0.16, z1 - 0.26)
        self.cap(BOARD_U - 0.08, BOARD_U + 0.08, y - BOARD_HALF, y + BOARD_HALF, z1)
        for d in (-BOARD_HALF + 0.1, BOARD_HALF - 0.1):
            self.block(STEEL, BOARD_U - 0.05, BOARD_U + 0.05, y + d - 0.06, y + d + 0.06, FLOOR, z0)

    def vending(self, y):
        """自動販売機: 明るい灰の箱に、上は灯る見本の窓、下は濃い取り出し口"""
        a, b = VEND_U
        self.block(CABINET, a, b, y - VEND_HALF, y + VEND_HALF, FLOOR, VEND_TOP)
        self.block(LIT, a - 0.03, a, y - VEND_HALF + 0.12, y + VEND_HALF - 0.12, 1.35, VEND_TOP - 0.14)
        self.block(INK, a - 0.03, a, y - VEND_HALF + 0.12, y + VEND_HALF - 0.12, 0.78, 0.96)
        self.cap(a, b, y - VEND_HALF, y + VEND_HALF, VEND_TOP)


def _tile(layout, snow):
    """配置 layout の (部品, 回す角度)。南北は東（u の正）、東西は南（回す前の u の負）が手前"""
    ew, south, north = layout & 1, bool(layout & 2), bool(layout & 4)
    m, near_s = M.Parts(snow), -1 if ew else 1
    for s in (-1, 1):
        side = _Side(m, s, s == near_s, south, north)
        side.platform()
        if s == -near_s and OPT.get("brake") and not snow:
            side.brake()
        side.fence()
        if side.near:                   # 途中のマスはベンチ、端のマスは駅名の札、1 マスだけの駅は両方
            if south == north:
                side.bench(-1.4 if south else 0.0)
            if south or north:
                side.name_sign(1.4 if south and north else 0.0)
            side.low_light(2.9)
            side.roof()
        else:                           # 端のマスは自動販売機、ほかは案内板
            side.roof()
            side.vending(0.0) if south != north else side.board(0.0)
    return m, 90 * ew


def station_sheet(name):
    if core.SCALE != 1:
        raise SystemExit("[guideway_station] pak128 の大きさだけを描く（256 は後の段）")
    cells = {}
    with ropeway.Stage(name) as st:
        for snow in (False, True):      # 季節ごとに描く（夏の絵が雪の絵の有無で変わらない）
            jobs, where = [], []
            for layout in range(8):
                parts, turn = _tile(layout, snow)
                for row, tag in enumerate(("far", "near")):
                    jobs.append((parts, turn, lambda t, tag=tag: t == tag))
                    where.append((2 * snow + row, layout))
            cells.update(zip(where, st.render(jobs)))
    for (row, _), im in cells.items():
        im[..., :3] = ropeway._even_colours(im[..., :3], row >= 2)
    whole, front = cells[0, 0].copy(), cells[1, 0]
    whole[front[..., 3] > 0] = front[front[..., 3] > 0]
    cells[0, 9] = whole
    ropeway.write(name, 4, 10, cells)
