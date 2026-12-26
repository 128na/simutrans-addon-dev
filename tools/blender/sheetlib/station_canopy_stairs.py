"""下へ降りる所のある都市型の上屋つきの低いホーム（#1452。AMI の ami_rail_platform_stairs_…・ami_rail_platform_escalator_…）の床の開口と、階段・エスカレーター。

屋根・柱・灯りは station_canopy_city.py、床・影・床の光・配置・シートの並びは station_canopy.py の物をそのまま使い、StairLook が次の 2 つだけを差し替える:
    fittings    ベンチ・自動販売機などの小物の代わりに、階段かエスカレーターを置く
    open_floor  床の物から、開口の四角を抜く
差し替えるのは平地の直線（配置 0〜15）だけで、斜めと坂は都市型の上屋と同じ絵になる。

座標は station_canopy.py と同じ（x = 線路に沿う向き、u = 線路の中心からの距離、z = 上）。開口の中（Pit）は、a = 降り口から下る向き、w = カメラに近い縁から奥へ。
    下る向き: 東西の線路は東、南北は南（カメラの側）。蹴上げと踏面の両方が見え、段が幅広に出る。逆向きは、踏面が手前の段に隠れて段に見えない
    見える所: 奥のホームは軒の下から床が全部見えるので、開口を線路の側へ広げる。手前のホームは軒の下の外の縁の側だけが見えるので、外の縁へ寄せる
    地下の色: 深いほど暗い色を、光と影に左右されない発光で塗る（deep）。地面は絵に無いので、開口から見えない部分は切り捨てる（残すとホームの下に覗く）
    夜: 段鼻・踏段・側板の一部を、夜も暗くならない灰色（core.py の SPECIAL の grey1〜4）にする。昼の色はほぼ同じで、夜は床より少し明るく残る。
        灯具（light_white）と灰色は特殊色の番号が続いていて、1 画素に混ざっても（cells.py の apply_special は番号の平均を読む）灰色にしかならない。
        窓の色（window_dark）を使うと、灯具と混ざった画素が青や赤の灯りになる
"""
import math

import bmesh
from mathutils import Matrix, Vector

from . import station_canopy as S
from . import station_canopy_city as T
from . import station_parts as P
from .core import material
from .depot_model import _prism, box, flat

ZF = S.Z                     # 床の上の面
RAY = math.sqrt(1.5)         # 床より h 低い点は、カメラの側へ x・y とも RAY h だけ動いた所で床の面を通る
DEPTH = 3.4                  # 日を遮る覆いの深さ
STEP = {"stairs": (0.80, 0.42), "escalator": (0.52, 0.27)}      # 段の奥行き・高さ。実物より粗くして、画素で段の面が出る大きさにする
ACROSS = {"stairs": (2.00, 4.88), "escalator": (2.50, 4.50)}    # 奥のホームの開口の幅（線路の中心から）
ACROSS_NEAR = (2.90, 4.86)   # 手前のホーム
HEAD = 0.95                  # エスカレーターの、床の上の乗り口の長さ
IN_POST = 2.30               # 開口を柱（x = ±2.5）の手前で止める所
IN_OPEN = 1.85               # 端のマスの、空の下の灯り（x = ±2.75）の手前で止める所
RAIL_H = 0.70                # 手すりの高さ


# ---------------------------------------------------------------- 色
def glow(name, rgb, emit=0.45):
    """屋根の影の中でも沈まないように、わずかに発光させる色"""
    return ("glow", name, rgb, emit)


def deep(name, rgb, special=None):
    """地下の色。日当たりと影に左右されず、いつもこの色に見える。special は夜も暗くならない灰色"""
    return ("deep", name, rgb, special)


def fade(rgb, k):
    return tuple(c * k for c in rgb)


STAINLESS = glow("rail", (0.60, 0.64, 0.68), 0.30)
TACTILE = flat("st_stairs_tactile", (0.86, 0.66, 0.10), 0.7)       # 点字ブロック
PLATE = glow("plate", (0.50, 0.52, 0.55), 0.25)                    # 乗り口の板
BELT = flat("st_stairs_belt", (0.018, 0.018, 0.022), 0.7)
SKIRT = deep("skirt", (0.46, 0.49, 0.53))                          # 奥の側板の内の面
SKIRT_LIT = deep("skirt_lit", (0.45, 0.45, 0.45), "grey3")         # その裾の灯り
SKIRT_NEAR = glow("skirt_near", (0.50, 0.53, 0.56), 0.25)
WALL_LIT = deep("wall_lit", (0.15, 0.15, 0.15), "grey1")           # 壁の、床のすぐ下の灯りの帯
WALL = ((0.30, 0.16), (0.30, 0.07), (0.40, 0.030), (0.50, 0.012), (1.90, 0.006))     # 奥の壁: (高さ, 明るさ) を上から
STAIR_TREAD, STAIR_NOSE = (0.50, 0.51, 0.52), (0.95, 0.93, 0.84)
STAIR_LIT = ("grey4", "grey2", "grey1")                            # 段鼻（上から）
ESC_TREAD, ESC_NOSE = (0.20, 0.205, 0.22), (0.62, 0.50, 0.10)
ESC_LIT = ("grey1",) * 5                                           # 踏段


def make(spec):
    """材質を作る。glow・deep のほかは station_parts.py の物"""
    if spec[0] not in ("glow", "deep"):
        return P.make(spec)
    if spec[0] == "glow":
        return material("st_stairs_" + spec[1], spec[2], rough=0.7, emit=spec[3])
    m = material("st_stairs_" + spec[1], (0, 0, 0), rough=1.0, special=spec[3])
    node = m.node_tree.nodes["Principled BSDF"]
    node.inputs["Emission Color"].default_value, node.inputs["Emission Strength"].default_value = (*spec[2], 1), 1.0
    node.inputs["Specular IOR Level"].default_value = 0.0
    return m


# ---------------------------------------------------------------- 開口
def hole(what, kind, side, vx):
    """開口の (降り口の x, 下る向き, 長さ, 線路からの距離の内・外)。
    端のマスは屋根が短く、柱の先の屋根の下には 2.0 しか入らない（段が 1〜2 段しか見えない）ので、柱の手前の、空の下の側に続くマスと同じ大きさで開ける"""
    u0, u1 = ACROSS[what] if side > 0 else ACROSS_NEAR
    lo = -IN_OPEN if kind == "west" else -IN_POST
    hi = IN_OPEN if kind == "east" else IN_POST
    if what == "escalator":
        lo, hi = (lo + HEAD, hi) if vx > 0 else (lo, hi - HEAD)
    return (lo if vx > 0 else hi), vx, hi - lo, u0, u1


class Pit:
    """開口 1 つに部品を置く。k = 上屋の部品の入れ物（station_canopy.Kit）"""

    def __init__(self, k, what, kind):
        self.k, (self.xe, self.v, self.L, u0, u1) = k, hole(what, kind, k.side, k.vx)
        self.going, self.riser = STEP[what]
        self.y0, self.W = min(k.side * u0, k.side * u1), u1 - u0      # カメラに近い縁・幅

    def x(self, a):
        return self.xe + self.v * a

    def _put(self, mat, geo):
        """カメラから開口を通して見えない所（カメラに近い 2 辺の縁の陰）を切り捨てて置く"""
        verts, faces = geo
        bm = bmesh.new()
        pts = [bm.verts.new(v) for v in verts]
        for f in faces:
            bm.faces.new([pts[i] for i in f])
        near = self.x(self.L) + self.v * 0.02
        for co, no in ((Vector((0, self.y0 - 0.02, ZF)), Vector((0, -1, -RAY))), (Vector((near, 0, ZF)), Vector((self.v, 0, -RAY)))):
            if any(v.co.z < ZF - 1e-6 and (v.co - co).dot(no) > 0 for v in bm.verts):
                bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_outer=True)
        bm.verts.index_update()
        if bm.faces:
            self.k.add(mat, ([v.co.copy() for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces]))
        bm.free()

    def box(self, mat, a0, a1, w0, w1, z0, z1):
        self._put(mat, box(*sorted((self.x(a0), self.x(a1))), self.y0 + w0, self.y0 + w1, z0, z1))

    def poly(self, mat, pts, w0, w1):
        """(a, z) の多角形を w の向きへ押し出す"""
        self._put(mat, _prism([(self.x(a), self.y0 + w0, z) for a, z in pts], [(self.x(a), self.y0 + w1, z) for a, z in pts]))

    # ---- 部品
    def flight(self, tag, tread, nose, k, nose_w, tread_lit=(), nose_lit=()):
        """下り段。踏面は明るい面、蹴上げは暗い面。1 段ごとに k 倍に暗くする。…_lit は上の段から順の、夜も暗くならない色"""
        g, r, w = self.going, self.riser, self.W
        self.box(deep(f"{tag}_nose_top", nose), -nose_w, 0.012, 0, w, ZF - 0.07, ZF + 0.02)      # 床の縁の段鼻
        self.box(deep(f"{tag}_riser_top", fade(tread, 0.12)), -0.05, 0, 0, w, ZF - r - 0.12, ZF - 0.05)
        for i in range(int(self.L / g + 0.999)):
            a0, a1, z, f = i * g, min((i + 1) * g, self.L), ZF - (i + 1) * r, k ** (i + 1)
            self.box(deep(f"{tag}_tread_{i}", fade(tread, f), tread_lit[i] if i < len(tread_lit) else None), a0, a1, 0, w, z - r - 0.1, z)
            if a1 < self.L - 0.02:
                self.box(deep(f"{tag}_riser_{i}", fade(tread, f * 0.10)), a1 - 0.02, a1 + 0.004, 0, w, z - r, z - 0.05)
                self.box(deep(f"{tag}_nose_{i}", fade(nose, f), nose_lit[i] if i < len(nose_lit) else None), a1 - nose_w, a1 + 0.012, 0, w, z - 0.06, z + 0.012)

    def wall(self, lit):
        """奥の側の壁（深いほど暗い）"""
        z = ZF
        for i, (h, c) in enumerate(WALL):
            self.box(deep(f"wall_{i}", (c, c * 1.01, c * 1.04)), 0, self.L, self.W, self.W + 0.05, z - h, z)
            z -= h
        if lit:
            self.box(WALL_LIT, 0.25, self.L - 0.1, self.W - 0.03, self.W, ZF - 0.30, ZF - 0.10)

    def rim(self, h, back):
        """開口の縁の低い立ち上がり。カメラの側を高い手すりにすると、開口を横切る線になって段が読めない"""
        t = 0.10
        self.box(STAINLESS, 0, self.L + t, -t, 0, ZF, ZF + h)
        self.box(STAINLESS, self.L, self.L + t, -t, self.W + t, ZF, ZF + h)
        if back:
            self.box(STAINLESS, 0, self.L + t, self.W, self.W + t, ZF, ZF + h)

    def shade(self):
        """地下に日が入らないようにする、カメラに映さない覆い"""
        x0, x1 = sorted((self.x(-0.02), self.x(self.L + 0.02)))
        y0, y1 = self.y0 - 0.06, self.y0 + self.W + 0.10
        verts = [Vector((x, y, z)) for z in (ZF - DEPTH, ZF - 0.03) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        self.k.layer = S.SHADE
        self.k.add(BELT, (verts, [(0, 1, 2, 3), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]))
        self.k.layer = "all"

    # ---- 2 種
    def stairs(self):
        """階段。奥の側と突き当たりに手すり、カメラの側は低い縁。降り口の手前に点字ブロック"""
        self.wall(True)
        self.flight("stairs", STAIR_TREAD, STAIR_NOSE, 0.60, 0.12, nose_lit=STAIR_LIT)
        self.box(TACTILE, -0.52, -0.22, 0.05, self.W - 0.05, ZF, ZF + 0.03)
        self.rim(0.16, True)
        t, top, e = 0.12, ZF + RAIL_H, 0.05
        w, a = self.W + e, self.L + e
        self.box(STAINLESS, 0, a, w - t / 2, w + t / 2, top - 0.20, top)      # 端のマスでは地面を背にするので、1px の点線にならない太さにする
        self.box(STAINLESS, a - t / 2, a + t / 2, -e, w, top - t, top)
        for pa, pw in ((0.05, w), (a / 2, w), (a, w), (a, -e)):
            self.box(STAINLESS, pa - 0.085, pa + 0.085, pw - 0.085, pw + 0.085, ZF, top)

    def escalator(self):
        """エスカレーター 1 基。平行な 2 本の太い黒の手すり、面のある銀の側板、縁の黄色い踏段"""
        self.wall(False)
        self.flight("esc", ESC_TREAD, ESC_NOSE, 0.86, 0.09, tread_lit=ESC_LIT)
        w0, w1, hb, lead, slope = 0.10, self.W - 0.10, 0.52, -0.75, self.riser / self.going
        self.box(PLATE, lead - 0.05, -0.09, w0, w1, ZF, ZF + 0.03)

        def band(z0, z1, head=0.0):
            """床の上は水平、降り口から段に沿って下がる帯"""
            zl = ZF - slope * self.L
            return [(lead - head, ZF + z0), (0, ZF + z0), (self.L, zl + z0), (self.L, zl + z1), (0, ZF + z1), (lead - head, ZF + z1)]
        for w, skirt, z0 in ((w0, SKIRT_NEAR, 0.0), (w1, SKIRT, -0.30)):
            self.poly(skirt, band(z0, hb), w - 0.05, w + 0.05)
            self.poly(BELT, band(hb, hb + 0.19, 0.12), w - 0.10, w + 0.10)
            self.box(BELT, lead - 0.14, lead, w - 0.10, w + 0.10, ZF + 0.14, ZF + hb + 0.10)      # 手すりの折り返し
        low, zl = slope * 0.1, ZF - slope * self.L
        self.poly(SKIRT_LIT, [(0.1, ZF - low - 0.02), (self.L, zl - 0.02), (self.L, zl + 0.20), (0.1, ZF - low + 0.20)], w1 - 0.065, w1 - 0.05)
        self.rim(0.14, False)


# ---------------------------------------------------------------- 上屋への組み込み
class StairLook(T.CityLook):
    """都市型の上屋（style）の、平地の直線の小物を what（"stairs"・"escalator"）に替えた組"""
    make = staticmethod(make)

    def __init__(self, what, style):
        super().__init__(style)
        self.what = what

    def fittings(self, k, kind, slope, uc, x1, post):
        if slope is not None:                            # 坂は上屋と同じ
            S._fittings(k, kind, slope, uc, x1, post)
            return
        if k.dx:                                         # 影だけを落とす隣のマス。中身は隣が何かによるので、屋根と柱だけにする
            return
        if kind in ("west", "east"):                     # 切れた端の、空の下の灯り
            k.lamp((-1 if kind == "west" else 1) * 2.75, uc - 0.1, post)
        pit = Pit(k, self.what, kind)
        getattr(pit, self.what)()
        pit.shade()

    def open_floor(self, floor, layout):
        if layout >= 16:
            return
        kind, side, turn = S._kind(layout)
        xe, v, length, u0, u1 = hole(self.what, kind, side, -1 if turn else 1)
        (x0, x1), (y0, y1) = sorted((xe, xe + v * length)), sorted((side * u0, side * u1))
        for ob in floor:
            m = Matrix.Rotation(math.radians(turn) - ob.rotation_euler.z, 4, "Z")      # 部品の座標 → 床の物の座標
            back = m.inverted()
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            for co, no in (((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, y0, 0), (0, 1, 0)), ((0, y1, 0), (0, 1, 0))):
                bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=m @ Vector(co), plane_no=m.to_3x3() @ Vector(no))
            inside = [f for f, c in ((f, back @ f.calc_center_median()) for f in bm.faces) if x0 < c.x < x1 and y0 < c.y < y1]
            bmesh.ops.delete(bm, geom=inside, context="FACES")
            bm.to_mesh(ob.data)
            bm.free()


STYLES = {"folded": T.FOLDED, "skylight": T.SKYLIGHT}


def station_canopy_stairs_sheet(sheet, work, what, roof):
    """階段・エスカレーターのある都市型の上屋つきホームのシート。what は "stairs"・"escalator"、roof は STYLES の名前。並びは station_canopy_sheet と同じ"""
    S.station_canopy_sheet(sheet, work, StairLook(what, STYLES[roof]))
