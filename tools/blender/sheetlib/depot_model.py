"""車庫を種類ごとの立体で描くシート（AMI。#1231）。部品の入れ物と描く流れ。7 種の形は depot_kinds.py。

入口の寸法（DEPOT_SHAPES）・奥と手前の分け方・中の床の塗り方（#500）は depot.py の物を使う。
シートの並び（make_sheet。セルの位置は tools/blender/sheet_rows.py の定義で、dat を書く側も同じ物を読む）:
    列 0〜3: layout 0〜3
    行 0: 夏の奥の絵、行 1: 夏の手前の絵、行 2・3: 雪の奥・手前（dat の季節 [1]）
    列 4: 行 0 がアイコン、行 1 がカーソル（AMI の blender/icons.py が、描いた絵から作って書く。ここでは空けておく）

形は入口を南（-y）に置いた座標（タイル 1 辺 = 10、中心が原点、z は上）で書く。pak128 の画面では水平 1 が 6.4〜7.2px、高さ 1 が 7.8px なので、
部品は 0.28（2px）より細くしない。部品に付ける札（tag）で、向きごとに奥と手前のどちらの絵に入るかが決まる（_layer）:
    s・e・n・w        その側の壁と、その側の庭の物
    roof              屋根（いつも手前の絵）
    in_e・in_w・in_n  建物の中の物（奥の側に来た向きだけ、奥の絵）
    ground            庭の地面（いつも奥の絵。入口が手前の向きは、下の way の絵の形を抜く）
    pave              庭の舗装（いつも奥の絵。下の道路を覆って白線を隠すので、抜かない）
    floor             建物の中の床（入口が手前の向きだけ、奥の絵。下の way の絵の形を抜く）
    side_floor        床のうち、下の道路を覆う所（同。抜かない）

特殊色と床の画素は、影もぼかしも無い 1 サンプルの絵（番号の絵）から決める。会社の色・夜の灯りの縁に普通の色が混ざらず、描く回数も減る。
SHEET_ONLY=r0,r2 のように向きの番号を渡すと、その向きだけを夏で描く（snow を足すと雪も。シートは work/only/ に出る）。
"""
import math
import os

import bpy
import numpy as np
import shared_parts
from mathutils import Vector

from sheet_rows import DEPOT_CURSOR_CELL, DEPOT_ICON_CELL, DEPOT_LAYOUTS, DEPOT_SNOW_ROW

from . import depot as D
from .cells import GROUND_CY, SPECIAL_NAMES, _code, _srgb_to_linear, add_glows, cut_alpha, dither_alpha, load_rgba8, make_sheet, save_empty_cell, save_rgba
from .core import CELL, LAYOUT, PX_PER_UNIT, SCALE, clear_models, material, merge, mesh_object, set_anchor, tiled_concrete_material

FRONT = 4.9              # 入口の壁の面
EDGE = 5.0               # タイルの端
UNDER = -0.13            # 足元の部品を地面より下へ延ばす量（約 1px。下の way の絵の道路は地面より 1px 下に描くので、その分下げる）
GLOW_LEVEL = 11          # 口の中の灯り（半透明で way の上に置く）の一番濃い所の段（31 段）。昼に way が暗く見えすぎない濃さ
CORNER_LIT = 12          # 庭の画素を日なたと見る、太陽を消した絵との明るさの差（RGB の平均）
CORNER_JOIN = 4 * SCALE  # 日なたの画素どうしを 1 つのまとまりと見る間（画素。pak の大きさに比例。リニアの羽根の影は 2px で、間に羽根や小物の影があっても続きと見る）
CORNER_MAX = 100 * SCALE ** 2   # 手前の角の日なたを小片と見る画素数の上限（面積なので倍率の 2 乗。小片と続いた日なたは、128 で 4〜66 と 149〜、256 で 29〜262 と 554〜。2026-12-24、#1292）
NO_GLOW = ("canal", "monorail")   # 灯りを置かない種類: 運河は水が砂に見え、モノレールは床が光らず桁だけが光って見えた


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
    """立てた円柱（r1 を渡すと、上の半径が r1 の円錐台）"""
    r1 = r if r1 is None else r1
    a = [2 * math.pi * i / n for i in range(n)]
    return _prism([(cx + r * math.cos(t), cy + r * math.sin(t), z0) for t in a], [(cx + r1 * math.cos(t), cy + r1 * math.sin(t), z1) for t in a])


def shell(curve, y0, y1, lo, hi):
    """屋根の板: (x, z) の折れ線を、上へ lo〜hi ずらした間を埋めて y に押し出す"""
    return ex_y([(x, z + lo) for x, z in curve] + [(x, z + hi) for x, z in reversed(curve)], y0, y1)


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
    """面 side に張る (u, z) の多角形の板"""
    a, b = plane + d0, plane + d1
    if side == "s":
        return ex_y(pts, -b, -a)
    if side == "n":
        return ex_y(pts, a, b)
    if side == "e":
        return ex_x(pts, a, b)
    return ex_x(pts, -b, -a)


def disc(side, plane, u, z, r, d0, d1, n=14):
    """面 side に張る円い板"""
    return fpoly(side, plane, [(u + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)) for i in range(n)], d0, d1)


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


# ---------------------------------------------------------------- 材質（組で持ち、描くときに作る。同じ組の部品は 1 つの物にまとめる）
def flat(name, rgb, rough=0.8, special=None):
    return ("flat", name, rgb, rough, special)


def mottled(name, rgb, amp=0.10, grain=2.6, stain=0.12, **kw):
    """大きめのむら（粒は約 4px）と、しみ・雨だれのある面（core の tiled_concrete_material）"""
    return ("mottled", name, rgb, amp, grain, stain, tuple(sorted(kw.items())))


def company(name, v=0.35):
    """会社の色の面（v は灰色の明るさ。明暗が色の段になる）"""
    return flat("company_" + name, (v, v, v), 0.6, "player1")


def _make(spec):
    if spec == SNOW_OPEN:
        return material("depot_" + spec[1], spec[2], rough=spec[3], emit=shared_parts.SITE_SNOW_OPEN_EMIT)
    if spec in ROOF_SNOW_GLOW:
        m = material("depot_" + spec[1], spec[2], rough=spec[3], emit=1.0)
        if not LAYOUT:
            m.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (*ROOF_SNOW_GLOW[spec], 1)
        return m
    if spec[0] == "flat":
        return material("depot_" + spec[1], spec[2], rough=spec[3], special=spec[4])
    _, name, rgb, amp, grain, stain, kw = spec
    return tiled_concrete_material("depot_" + name, rgb, amp, grain, stain=stain, **dict(kw))


SNOW = flat("snow", (0.86, 0.90, 0.96), 0.9)
SNOW_GROUND = flat("snow_ground", shared_parts.SITE_SNOW["trodden"], 0.9)   # 踏まれた庭の雪（車庫）
SNOW_OPEN = flat("snow_open", shared_parts.SITE_SNOW["open"], 0.9)           # 踏まれていない敷地の雪
SNOW_LOW = flat("snow_low", (0.66, 0.73, 0.83), 0.9)         # 雪の屋根の筋
# 広い屋根の雪（面, 筋。#2045）。SNOW だと陰の面が瓦の灰色に沈む。照り返しを弱くし、足りない分を青紫の発光で足して、
# 陰の面を (184,192,208) の辺りに上げ、日なたの面は白く飛ばさない。使う物は snow_roof に入れて選ぶ（wa_parts の Builder・ropeway_models の Parts。guideway_footbridge は直に使う）。
# 名前は depot.py の depot_roof_snow と重ねない（core.material は同じ名前があると先の物を返し、発光が消える）
ROOF_SNOW = (flat("wide_snow", (0.42, 0.435, 0.385), 0.9), flat("wide_snow_low", (0.285, 0.33, 0.345), 0.9))
ROOF_SNOW_GLOW = {ROOF_SNOW[0]: (0.39, 0.425, 0.54), ROOF_SNOW[1]: (0.345, 0.36, 0.455)}      # 発光の色（強さは 1）
GLASS = flat("glass", (0.055, 0.085, 0.115), 0.25)           # 灯らない窓
SKY = flat("glass_sky", (0.20, 0.29, 0.36), 0.25)            # 窓の上の、空を映した明るい所
LIT = flat("window_lit", (0.30, 0.36, 0.42), 0.3, "window_dark")   # 夜に灯る窓（夜 #D3C380）
ROOF_LIT = flat("roof_lit", (0.15, 0.15, 0.15), 0.3, "grey1")      # 屋根の灯り。夜も #6B6B6B のままの灰で、壁の窓より 1 段暗く見える
STEEL = flat("steel_dark", (0.07, 0.075, 0.085), 0.6)
IRON = flat("iron", (0.16, 0.165, 0.175), 0.6)
WHITE = flat("white_paint", (0.78, 0.78, 0.74), 0.7)
YELLOW = flat("safety_yellow", (0.82, 0.52, 0.04), 0.6)
RED = flat("signal_red", (0.60, 0.07, 0.045), 0.6)
RUBBER = flat("rubber", (0.022, 0.022, 0.025), 0.9)
RUBBER_HI = flat("rubber_hi", (0.10, 0.10, 0.105), 0.8)
WOOD = mottled("wood_prop", (0.30, 0.18, 0.085), 0.18, 3.0, 0.10)
SILL = flat("sill", (0.30, 0.295, 0.28), 0.9)                # 口の両脇の土台
INNER = flat("inside_dark", (0.13, 0.13, 0.13), 0.9)         # 建物の中の壁


class Model:
    """車庫 1 つの部品の入れ物。(札, 材質の組) ごとに形を集める。dw は入口の半幅、dh は入口の高さ"""

    def __init__(self, snow, shape):
        self.snow = snow
        self.dw = shape.door_w / 2
        self.dh = shape.door_h
        self.parts = {}

    def add(self, tag, mat, *geos):
        self.parts.setdefault((tag, mat), []).extend(geos)

    # ---- 建物の部品
    def window(self, side, plane, u, w, z0, z1, lit=False, frame=WHITE, fr=0.24, bars=1):
        """枠つきの窓。bars は縦の桟の数"""
        self.add(side, frame, fbox(side, plane, u - w / 2 - fr, u + w / 2 + fr, z0 - fr, z1 + fr, 0, 0.05))
        self.add(side, LIT if lit else GLASS, fbox(side, plane, u - w / 2, u + w / 2, z0, z1, 0.02, 0.07))
        if not lit:
            self.add(side, SKY, fbox(side, plane, u - w / 2, u + w / 2, z1 - (z1 - z0) * 0.38, z1, 0.03, 0.075))
        for k in range(1, bars + 1):
            x = u - w / 2 + w * k / (bars + 1)
            self.add(side, frame, fbox(side, plane, x - 0.1, x + 0.1, z0, z1, 0.03, 0.09))

    def end_wall(self, side, mat, curve, plane=FRONT, thick=0.3, door=False):
        """妻の壁: 上の辺が curve（x, z の折れ線）。door なら入口を開け、口の側面の暗い面と両脇の土台も付ける"""
        lo, hi = curve[0][0], curve[-1][0]
        spans = [(lo, -self.dw, -0.1), (self.dw, hi, -0.1), (-self.dw, self.dw, self.dh)] if door else [(lo, hi, -0.1)]
        for a, b, base in spans:
            top = [(a, height(curve, a))] + [(x, z) for x, z in curve if a < x < b] + [(b, height(curve, b))]
            self.add(side, mat, fpoly(side, plane, [(b, base), (a, base)] + top, -thick, 0))
        # 土台はタイルの端まで出し、地面より 1px 下から立ち上げる（下の way の絵や、1px に満たない庭の帯が、足元に点線で出ないように）
        if door or EDGE - plane <= 0.3:
            self.add(side, SILL, *(fbox(side, plane, a, b, UNDER, 0.14, 0, EDGE - plane)
                                   for a, b in (((lo, -self.dw - 0.2), (self.dw + 0.2, hi)) if door else ((lo, hi),))))
        if door:
            y0, y1 = -plane + 0.02, -plane + thick
            self.add(side, INNER, box(-self.dw - 0.01, -self.dw, y0, y1, 0, self.dh), box(self.dw, self.dw + 0.01, y0, y1, 0, self.dh),
                     box(-self.dw, self.dw, y0, y1, self.dh - 0.01, self.dh))

    def inside(self, half, y1, z=2.4):
        """中の壁の面（z はその高さ）と床。床の敷居はタイルの端まで延ばす（戸口の手前に地面を残さない）"""
        y0 = -FRONT + 0.3
        self.add("in_w", INNER, box(-half, -half + 0.02, y0, y1, 0, z))
        self.add("in_e", INNER, box(half - 0.02, half, y0, y1, 0, z))
        self.add("in_n", INNER, box(-half, half, y1 - 0.02, y1, 0, z))
        self.add("floor", INNER, box(-half, half, y0, y1, -0.02, 0.01), box(-self.dw - 0.2, self.dw + 0.2, -EDGE, y0, -0.02, 0.01))

    def yard(self, mat):
        """庭の地面（タイル全体。中は床が上に載る）"""
        self.add("ground", SNOW_GROUND if self.snow else mat, box(-EDGE, EDGE, -EDGE, EDGE, UNDER, -0.01))

    def paving(self, mat, half, y1):
        """道路の車庫の庭の舗装。口の幅だけを残して下の道路を覆う（白線が庭にのぞかないように）。建物の中（±half・奥が y1 まで）は床の色にする"""
        d = self.dw + 0.1
        mat = SNOW_GROUND if self.snow else mat
        self.add("pave", mat, box(-EDGE, -d, -EDGE, EDGE, UNDER, -0.01), box(d, EDGE, -EDGE, EDGE, UNDER, -0.01), box(-d, d, 1.0, EDGE, UNDER, -0.01))
        c = self.dw - 0.05
        self.add("side_floor", INNER, box(-half, -c, -FRONT + 0.3, y1, -0.02, 0.03), box(c, half, -FRONT + 0.3, y1, -0.02, 0.03))

    def roof(self, mat, curve, y0, y1, thick=0.16, snow=0.12):
        """屋根の板。雪では白い板を重ね、軒に元の色を 1 本残す"""
        self.add("roof", mat, shell(curve, y0, y1, 0, thick))
        if self.snow:
            self.add("roof", SNOW, shell(curve, y0 + 0.06, y1 - 0.06, thick, thick + snow))

    def ribs(self, mat, curve, y0, y1, step, w, lift):
        """屋根の流れに沿う縦の筋（折板の山・瓦棒）"""
        n = max(1, round((y1 - y0) / step))
        for k in range(n + 1):
            y = y0 + (y1 - y0 - w) * k / n
            self.add("roof", mat, shell(curve, y, y + w, 0, lift))

    # ---- 小物
    def tyres(self, tag, x, y, n=3, r=0.5):
        for k in range(n):
            self.add(tag, RUBBER if k % 2 else RUBBER_HI, cyl(x, y, r, 0.3 * k, 0.3 * (k + 1)))
        self.add(tag, SNOW if self.snow else RUBBER, cyl(x, y, r * (1.0 if self.snow else 0.5), 0.3 * n, 0.3 * n + (0.12 if self.snow else 0.01)))

    def drums(self, tag, x, y, mats, dy=0.75, r=0.33):
        for k, m in enumerate(mats):
            self.add(tag, m, cyl(x, y + dy * k, r, 0, 0.92))
            self.add(tag, SNOW if self.snow else IRON, cyl(x, y + dy * k, r, 0.92, 1.0))

    def crate(self, tag, x0, x1, y0, y1, z1, mat, cap=None):
        self.add(tag, mat, box(x0, x1, y0, y1, 0, z1))
        self.add(tag, SNOW if self.snow else (cap or mat), box(x0 - 0.05, x1 + 0.05, y0 - 0.05, y1 + 0.05, z1, z1 + 0.14))

    def wheelsets(self, tag, x, y0, n, r=0.46, half=0.42):
        """輪軸を y の向きに並べる"""
        for k in range(n):
            y = y0 + 1.15 * k
            for s in (-1, 1):
                pts = [(y + r * math.cos(2 * math.pi * i / 12), r + r * math.sin(2 * math.pi * i / 12)) for i in range(12)]
                self.add(tag, IRON, ex_x(pts, x + s * half - 0.13, x + s * half + 0.13))
            self.add(tag, RUBBER_HI, box(x - half, x + half, y - 0.12, y + 0.12, r - 0.12, r + 0.12))


# ---------------------------------------------------------------- 描く
def _layer(tag, layout):
    """札と向きから、入る絵（"back"・"front"・None = 描かない）。分け方は depot.py の _depot_layer と同じ"""
    if tag in ("ground", "pave"):
        return "back"
    if tag == "side_floor":
        tag = "floor"
    return D._depot_layer("inner_" + tag[3:] if tag.startswith("in_") else tag, layout)


# 番号の絵の赤の値。特殊色は cells のマスクと同じ番号で、地面の札はその後ろ（最後のマスクの SHADOW_MASK は車庫では使わない）
_ID = {t: _code(len(SPECIAL_NAMES) + i) for i, t in enumerate(("floor", "side_floor", "ground", "pave"))}


def _id_material(code):
    """番号の絵の発光の材質。0 は番号なし（黒）"""
    name = f"depot_id_{code}"
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        e = nt.nodes.new("ShaderNodeEmission")
        e.inputs["Color"].default_value = (_srgb_to_linear(code / 255), 0, 0, 1)
        nt.links.new(e.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
    return m


def _shoot(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return load_rgba8(path).copy()


def _render(path, obs, layout, layer):
    """1 枚の絵と番号の絵。返すのは (絵, 番号。番号は 12 の倍数に丸めた赤の値で、透明な所は 0)"""
    scene = bpy.context.scene
    for ob, tag, _ in obs:
        ob.visible_camera = _layer(tag, layout) == layer
    im = _shoot(path)
    cut_alpha(im, D.ALPHA_KEEP)
    keep = [(ob, ob.data.materials[0]) for ob, _, _ in obs]
    for ob, tag, special in obs:
        ob.data.materials[0] = _id_material(_ID.get(tag) or (_code(SPECIAL_NAMES.index(special)) if special else 0))
    samples, width = scene.eevee.taa_render_samples, scene.render.filter_size
    sun = bpy.data.lights["sun"]
    scene.eevee.taa_render_samples, scene.render.filter_size, sun.use_shadow = 1, 0.01, False
    ids = _shoot(path[:-4] + "_id.png")
    scene.eevee.taa_render_samples, scene.render.filter_size, sun.use_shadow = samples, width, True
    for ob, m in keep:
        ob.data.materials[0] = m
    num = np.rint(ids[..., 0] / 12).astype(int) * 12
    num[(ids[..., 3] < 128) | (im[..., 3] == 0)] = 0
    return im, num


def _render_unlit(path):
    """今カメラに映している物を、太陽だけを消して描いた絵（影の中の色）"""
    sun = bpy.data.lights["sun"]
    energy, sun.energy = sun.energy, 0
    im = _shoot(path[:-4] + "_unlit.png")
    sun.energy = energy
    return im


def _shade_front_corner(im, num, unlit, front):
    """手前の角の庭に残る日なたの小片を、影の中の色にする（#1292）。im は奥の絵、unlit は太陽を消した同じ絵、front は手前の絵。
    東の庭に落ちる建物の影は、壁の角から北東へ延びて敷地の角まで届かず、角だけが明るい三角で残る。
    角から続く日なた（間が CORNER_JOIN 以内）が CORNER_MAX を超えるときは、日の当たる庭が広く見えている所なので変えない"""
    ground = num >= _ID["ground"]
    shown = ground & (front[..., 3] == 0)
    unlit[..., 3] = im[..., 3]
    seen = [im.copy(), unlit.copy()]
    for a in seen:   # 庭の板の側面は後で上の面の色になる。日なたの側面が、離れた日なたどうしをつなぐので、本番と同じ順で先にそろえて見る
        if SCALE == 1:
            D._depot_cover_lower_edge(a)
        _even_yard_edge(a, num)
    bright = ground & (seen[0][..., :3].mean(axis=2) - seen[1][..., :3].mean(axis=2) > CORNER_LIT)
    lit = bright & shown
    ys, xs = np.nonzero(lit)
    left = np.ones(len(ys), bool)
    # 種は、敷地の手前の角（タイルの 128px の座標で (64, 127)。256 は倍）のまわり
    todo = [i for i in range(len(ys)) if abs(xs[i] - CELL // 2) <= 2 * SCALE and ys[i] >= 124 * SCALE - D.BUILDING_OFFSET[1]]
    left[todo] = False
    n = 0
    while n < len(todo):
        i = todo[n]
        n += 1
        near = np.nonzero(left & (abs(ys - ys[i]) <= CORNER_JOIN) & (abs(xs - xs[i]) <= CORNER_JOIN))[0]
        left[near] = False
        todo.extend(near)
    if not 0 < n <= CORNER_MAX:
        return
    patch = np.zeros_like(lit)
    patch[ys[todo], xs[todo]] = True
    for axis in (0, 1) * (3 * SCALE):   # 縁の半ば影の画素も含める（3px 広げる。256 は倍。影の中の画素は、暗い方を取るのでほぼ変わらない）
        patch |= np.roll(patch, 1, axis) | np.roll(patch, -1, axis)
    # 手前の絵に隠れた日なたは、_even_yard_edge が縁へ写す画素（各列の下の端から 2px 上。256 は倍）だけ直す。残すと、写った数画素の点が見える
    low = CELL - 1 - np.argmax(seen[0][::-1, :, 3] > 0, axis=0)
    source = np.zeros_like(lit)
    source[low - 2 * SCALE, np.arange(CELL)] = True
    patch &= shown | (bright & source)
    im[patch, :3] = np.minimum(im[patch, :3], unlit[patch, :3])


def _paint_floors(im, num, way, layout, water):
    """床を平らな色（#500。depot.py の _depot_paint_floor）に塗り、床と庭から下の way の絵の形を抜く。way の見える口の中の画素を返す"""
    rgb, mask, upscaled = way

    def paint(code, way):
        bare = im.copy()
        bare[num == code] = 0
        D._depot_paint_floor(im, bare, way, water)

    paint(_ID["floor"], way)
    paint(_ID["side_floor"], (rgb, np.zeros_like(mask), False))
    if upscaled and not water:   # 庭も床と同じく、抜く形を 1px 縮める（_depot_paint_floor の説明。#535）
        mask = np.logical_and.reduce([mask] + [np.roll(mask, s, a) for a in (0, 1) for s in (1, -1)])
    if layout < 2:   # 入口が奥の向きの way は建物に隠れる。抜くと、裏の壁の足元に way の端がのぞく
        im[(num == _ID["ground"]) & mask] = 0
    return (num == _ID["floor"]) & (im[..., 3] == 0)


def _even_yard_edge(im, num):
    """庭の板の側面（約 1px）が、画素の並びで上の面と 1 列おきに入れ替わり、縁に暗い点線で出る。各列の下の端の 2px を、その上の庭（口では敷居の床）の色にする"""
    yard = num >= _ID["floor"]
    n = 2 * SCALE
    for x in np.nonzero(yard.any(axis=0))[0]:
        low = np.nonzero(im[:, x, 3])[0]
        if len(low) and yard[low[-1] - n, x] and yard[low[-1] - 1, x] and im[low[-1] - n, x, 3]:
            im[low[-1] - n + 1:low[-1] + 1, x] = im[low[-1] - n, x]


def _glow_alpha(layout, dw):
    """口の中の灯りの濃さ（PNG のアルファ。0 は灯りなし）。口の少し奥を中心に、外へ薄くなる"""
    yy, xx = np.mgrid[0:CELL, 0:CELL] + 0.5
    k = PX_PER_UNIT * math.sqrt(0.5)
    s, d = (xx - CELL / 2) / k, (yy - GROUND_CY - D.BUILDING_DROP) / (k / 2)
    x, y = (s + d) / 2, (s - d) / 2                      # 画素の、地面の点の座標
    a = -math.radians(90 * layout)
    x, y = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)   # 入口を南に置いた座標
    lit = np.clip(1.25 - np.hypot(x / (dw + 0.4), (y + 3.0) / 3.0), 0, 1)
    return dither_alpha(lit * GLOW_LEVEL, eight=9)


def _asked():
    """(描く向き, 描く季節)。SHEET_ONLY が無ければ全部"""
    from .core import ONLY
    if not ONLY:
        return range(DEPOT_LAYOUTS), (False, True)
    return [k for k in range(DEPOT_LAYOUTS) if f"r{k}" in ONLY], (False, True) if "snow" in ONLY else (False,)


def depot_model_sheet(sheet, kind, work, way):
    """車庫のシート。kind は DEPOT_SHAPES・DEPOT_KINDS のキー、way(layout, snow) は床から抜く下の way の絵（depot.py の _depot_way_pixels の ref）。
    NO_GLOW のほかは、口の中の way の上に夜の灯り（半透明の発光色）を置き、シートは RGBA になる（透明な画素のアルファは 0）"""
    from .depot_kinds import DEPOT_KINDS
    shape = D.DEPOT_SHAPES[kind]
    base = os.path.basename(sheet)[:-4]
    set_anchor(GROUND_CY + D.BUILDING_DROP)
    cells, glows = {}, {}
    layouts, seasons = _asked()
    for snow in seasons:
        for layout in layouts:
            clear_models()
            m = Model(snow, shape)
            DEPOT_KINDS[kind](m)
            obs = []
            for i, ((tag, spec), geos) in enumerate(m.parts.items()):
                ob = mesh_object(f"depot_{i}_{tag}", *merge(geos), _make(spec))
                ob.rotation_euler.z = math.radians(90 * layout)
                if tag in ("floor", "side_floor", "ground", "pave"):
                    ob.visible_shadow = False
                if tag in ("floor", "side_floor"):   # 塗り替える板。まわりの面の明るさを変えない
                    ob.visible_diffuse = ob.visible_glossy = False
                obs.append((ob, tag, spec[4] if spec[0] == "flat" else None))
            below = D._depot_way_pixels(way(layout % 2, snow))
            shots = []
            for layer in ("back", "front"):
                path = os.path.join(work, f"{base}_l{layout}_{'snow' if snow else 'summer'}_{layer[0]}.png")
                shots.append((layer, path, *_render(path, obs, layout, layer)))
                if layer == "back":
                    unlit = _render_unlit(path)
            _shade_front_corner(shots[0][2], shots[0][3], unlit, shots[1][2])   # 手前の絵に隠れない庭だけを見るので、両方を描いてから
            for row, (layer, path, im, num) in enumerate(shots):
                cell = (snow * DEPOT_SNOW_ROW + row, layout)
                if layer == "back":
                    # 抜く形は、道の向き（南北・東西）で決まる。入口が奥の向きでは床を描かないので、水と拡大の判定にだけ使う
                    seen = _paint_floors(im, num, below, layout, shape.water)
                    if layout < 2 and kind not in NO_GLOW:
                        glows[cell] = np.where(seen, _glow_alpha(layout, m.dw), 0).astype(np.uint8)
                mask = np.zeros_like(im)
                mask[..., 0] = np.where(num < _ID["floor"], num, 0)
                mask[..., 3] = np.where((mask[..., 0] > 0) & (im[..., 3] > 0), 255, 0)
                if SCALE == 1:  # 下の 2 辺で六角形の内側に残る 1px の隙間を塞ぐ（庭が端まであるので、奥の絵にも要る）
                    D._depot_cover_lower_edge(im)
                if layer == "back":
                    _even_yard_edge(im, num)
                D._depot_cover_closed_edge(im, mask, layout)  # 庭の縁をそろえた後の色を写す
                save_rgba(path, im)
                save_rgba(path[:-4] + "_mask.png", mask)
                cells[cell] = path
    empty_path = save_empty_cell(work, base)   # アイコン・カーソルのセルは空けておく（AMI は blender/icons.py が書く）
    for cell in (DEPOT_ICON_CELL, DEPOT_CURSOR_CELL):
        cells[cell] = empty_path
    make_sheet(cells, 2 * DEPOT_SNOW_ROW, DEPOT_LAYOUTS + 1, sheet)
    if any(g.any() for g in glows.values()):
        add_glows(sheet, glows, lambda alpha, clear: alpha > 0)
