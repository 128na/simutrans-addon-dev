"""跨線橋の見え方の試し（#1320）。本番の描画には使わない。平地だけを描く。

    python -X utf8 blender/study/kosen.py [A] [B]     # addons/ami で。描画の枠を 1 つ取ってから Blender を 1 本起こす

出力は work/1320/kosen/kosen_<案>.png（256px のセル。dat のオフセットは建物と同じ -64,-96）:
    列 0 = layout 1（奥の線路。ホームは北の側）、列 1 = layout 9（手前の線路。ホームは南の側）
    行 0 = backimage、行 1 = frontimage
案 B（2 回目で選んだ案）は、ゲームで建てる並びのシートも work/1320/game/kosen.png に書く（列 = layout 0〜15、行 0・1 = 夏の奥・手前、行 2・3 = 雪の奥・手前）。
南北の線路は、東西の形を x で裏返してから 90 度回す（階段の口と橋の窓が、どちらの向きでもカメラの側を向く。画面では左右の鏡写し）。

1 マスの駅の建物（type=stop、waytype=track）に、今の低いホーム・階段・自分の線路をまたぐ橋の半分をまとめる。線路 2 本の相対式で
向かい合わせに建てると、タイルの境で橋がつながる。どの部品も自分のタイルの柱の中に収めるので、本体のタイル順の描画で前後が狂わない。

座標はタイル 1 辺 = 10、+x = 東、z は上。線路に直角の向きは、線路の中心からホームの側へ u で書き、世界の y = s * u（s = +1 は北のホーム）。
奥の絵と手前の絵の分け方: 全部を映した絵で、いちばん手前に見えている部品が front なら手前の絵、back だけを映した絵が奥の絵。
橋が線路に落とす影は、黒の半透明で奥の絵の地面に置く。
"""
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AMI = os.path.normpath(os.path.join(HERE, "..", ".."))
TOOLS = os.path.normpath(os.path.join(AMI, "..", "..", "tools", "blender"))
OUT = os.path.join(AMI, "work", "1320", "kosen")
GAME = os.path.join(AMI, "work", "1320", "game")
sys.path[:0] = [TOOLS, HERE]
try:
    import bpy
except ImportError:
    bpy = None

# ---- 寸法
BX0, BX1 = -4.55, -2.15      # 橋の幅（線路に沿う向き）。x = 0 の架線の梁と柱を避けて西へ寄せる
U_END = 4.5                  # 橋のホームの側の端
U_JOIN = -5.0                # 橋の線路の側の端（タイルの境）
SOFFIT = 4.1                 # 桁の下の面（2 段 = 32px。ちょう架線の上 3.6・車両の屋根 約 3.2 より上）
FLOOR = 4.55                 # 橋の床
PLAT = 0.64                  # ホームの上面
SU0, SU1 = 2.62, 4.38        # 階段の幅の範囲（架線柱の u = 2.26 より外）
SX0, SX1 = BX1, 2.25         # 階段の上の端と下の端
N_STEP = 9


def slope(x):
    """階段の段鼻を結ぶ線の高さ"""
    return FLOOR + (PLAT - FLOOR) * (x - SX0) / (SX1 - SX0)


def launch(names):
    import render_slots
    import sheet_settings
    pool = render_slots.SlotPool(sheet_settings.SLOT_DIR, sheet_settings.SLOTS)
    render_slots.kill_children_with_parent()
    slot = render_slots.acquire_wait(pool, timeout=480, report=lambda s, n: print(f"枠待ち {s} 秒（合計 {n}）", flush=True))
    if slot is None:
        raise SystemExit("描画の枠が空かない")
    exe = os.environ.get("SHEET_BLENDER", "blender")
    try:
        subprocess.run([exe, "-b", "--factory-startup", "--python-exit-code", "1", "--python", os.path.abspath(__file__), "--", *names],
                       cwd=AMI, check=True, timeout=570, stdout=subprocess.DEVNULL)
    finally:
        slot.release()


if bpy is None:
    if __name__ == "__main__":
        launch(sys.argv[1:] or ["A", "B"])
    raise SystemExit

import bmesh  # noqa: E402
import numpy as np  # noqa: E402

import station_parts as P  # noqa: E402
from sheetlib import depot as D  # noqa: E402
from sheetlib import depot_model as DM  # noqa: E402
from sheetlib import rail_platform as RP  # noqa: E402
from sheetlib.cells import GROUND_CY, SPECIAL_NAMES, _code, cut_alpha, load_rgba8, make_sheet, save_rgba  # noqa: E402
from sheetlib.core import clear_models, merge, mesh_object, set_anchor, setup_scene  # noqa: E402
from sheetlib.depot_model import WHITE, YELLOW, company, flat, mottled  # noqa: E402

KEEP = 140          # 細い柱・手すりが消えない不透明度のしきい値（標識の 128 に近い値）
SHADOW_A = 88       # 地面の影の濃さ。ホームに落ちる影の明るさ（日なたの約 0.65 倍）にそろえる（街路樹の影は 120）
CONCRETE = mottled("kosen_concrete", (0.50, 0.50, 0.48), 0.06, 2.0, 0.10)
TREAD = flat("kosen_tread", (0.60, 0.60, 0.57), 0.9)
RISER = flat("kosen_riser", (0.27, 0.27, 0.27), 0.9)


class Kosen:
    """部品の入れ物。(層, 材質) ごとに形を集める。層は back・front"""

    def __init__(self, s, snow=False, ns=False):
        self.s, self.parts, self.snow, self.ns = s, {}, snow, ns
        self.near = "back" if s > 0 else "front"       # ホームの上の物（車両より奥か手前か）
        self.mid = "front" if s > 0 else "back"        # 線路の間の柱

    def add(self, layer, mat, *geos):
        self.parts.setdefault((layer, mat), []).extend(geos)

    def box(self, layer, mat, x0, x1, u0, u1, z0, z1):
        y0, y1 = sorted((self.s * u0, self.s * u1))
        self.add(layer, mat, DM.box(min(x0, x1), max(x0, x1), y0, y1, z0, z1))

    def xz(self, layer, mat, pts, u0, u1):
        """(x, z) の多角形を u の向きに押し出す"""
        self.add(layer, mat, DM.ex_y(pts, *sorted((self.s * u0, self.s * u1))))

    def brace_x(self, layer, mat, u, z0, z1, x0, x1, w=0.28, t=0.12):
        """x-z の面の X 形の筋交い"""
        for a, b in ((x0, x1), (x1, x0)):
            self.xz(layer, mat, [(a - w / 2, z0), (a + w / 2, z0), (b + w / 2, z1), (b - w / 2, z1)], u - t / 2, u + t / 2)



def piers(m, mat, foot):
    """橋の柱: ホームの上の 4 本（線路に沿う面に筋交い）と、線路の間（タイルの境）の 2 本。境の柱は隣のタイルの柱と背中合わせで 1 本に見える"""
    xs = (BX0 + 0.22, BX1 - 0.22)
    us = (2.2, 4.2)
    for x in xs:
        for u in us:
            m.box(m.near, mat, x - 0.16, x + 0.16, u - 0.16, u + 0.16, PLAT, SOFFIT)
            m.box(m.near, foot, x - 0.27, x + 0.27, u - 0.27, u + 0.27, 0, PLAT + 0.22)     # 切れた端のスロープの上でも浮かないよう、地面から
        m.box(m.mid, mat, x - 0.18, x + 0.18, U_JOIN, U_JOIN + 0.26, 0, SOFFIT)
        m.box(m.mid, foot, x - 0.32, x + 0.32, U_JOIN, U_JOIN + 0.42, -0.05, 0.42)
    for u in us:
        m.box(m.near, mat, xs[0], xs[1], u - 0.1, u + 0.1, SOFFIT - 0.3, SOFFIT)
        m.brace_x(m.near, mat, u, PLAT + 0.5, SOFFIT - 0.3, xs[0], xs[1])
    m.box(m.mid, mat, xs[0], xs[1], U_JOIN, U_JOIN + 0.2, SOFFIT - 0.3, SOFFIT)
    m.brace_x(m.mid, mat, U_JOIN + 0.03, 0.6, SOFFIT - 0.3, xs[0], xs[1], t=0.06)


def steps(m, u0, u1):
    """段。踏み面は明るく、蹴上げ（東向き）は暗い。上下の端の段鼻は黄色"""
    run, rise = (SX1 - SX0) / N_STEP, (FLOOR - PLAT) / N_STEP
    for k in range(1, N_STEP):
        z, x = FLOOR - rise * k, SX0 + run * k
        m.box(m.near, RISER, x - run, x, u0, u1, z - 0.6, z - 0.03)
        m.box(m.near, TREAD, x - run, x, u0, u1, z - 0.03, z)
    m.box(m.near, YELLOW, SX1 + 0.08, SX1 + 0.42, u0, u1, PLAT, PLAT + 0.03)


def stair_posts(m, mat, foot):
    for u in (SU0 + 0.14, SU1 - 0.14):
        x = 0.1
        m.box(m.near, mat, x - 0.15, x + 0.15, u - 0.13, u + 0.13, PLAT, slope(x) - 0.4)
        m.box(m.near, foot, x - 0.25, x + 0.25, u - 0.24, u + 0.24, PLAT, PLAT + 0.2)


def plan_a(m):
    """A 鉄骨の跨線橋（屋根なし）: 水色の鋼の桁と格子の手すり、コンクリートの床と段"""
    paint = flat("kosen_a_paint", (0.20, 0.43, 0.55), 0.55)
    plate = mottled("kosen_a_plate", (0.17, 0.37, 0.48), 0.05, 1.6, 0.12)
    rail = flat("kosen_a_rail", (0.33, 0.58, 0.68), 0.5)
    piers(m, paint, CONCRETE)
    stair_posts(m, paint, CONCRETE)
    # 床と桁。桁の下の縁に明るいフランジ、手すりの柱の下に補剛材
    m.box("front", CONCRETE, BX0 + 0.1, BX1 - 0.1, U_JOIN, U_END - 0.1, SOFFIT + 0.2, FLOOR)
    pitch = (U_END - U_JOIN) / 10
    top = FLOOR + 1.15
    for x0, x1 in ((BX0, BX0 + 0.16), (BX1 - 0.16, BX1)):
        east = x1 == BX1
        m.box("front", plate, x0, x1, U_JOIN, U_END, SOFFIT, FLOOR + 0.12)
        spans = [(U_JOIN, SU0)] + ([] if east else [(SU0, U_END)])
        for a, b in spans:
            m.box("front", rail, x0 - 0.04, x1 + 0.04, a, b, top - 0.26, top)
        for k in range(10):
            u = U_JOIN + pitch * (k + 0.5)
            if east:
                m.box("front", paint, x1, x1 + 0.07, u - 0.13, u + 0.13, SOFFIT, FLOOR + 0.12)
            if not (east and u > SU0 - 0.1):
                m.box("front", paint, x0, x1, u - 0.14, u + 0.14, FLOOR, top - 0.2)
    m.box("front", plate, BX0, BX1, U_END - 0.16, U_END, SOFFIT, FLOOR + 0.12)
    m.box("front", rail, BX0, BX1, U_END - 0.2, U_END, top - 0.26, top)
    for x in (BX0 + 0.14, (BX0 + BX1) / 2, BX1 - 0.14):
        m.box("front", paint, x - 0.14, x + 0.14, U_END - 0.16, U_END, FLOOR, top - 0.2)
    # 階段
    steps(m, SU0 + 0.1, SU1 - 0.1)
    h = 1.12
    for u in (SU0, SU1 - 0.18):
        m.xz(m.near, plate, [(SX0, slope(SX0) - 0.55), (SX1, max(slope(SX1) - 0.55, PLAT)), (SX1, slope(SX1) + 0.22), (SX0, slope(SX0) + 0.22)], u, u + 0.18)
        m.xz(m.near, rail, [(SX0, slope(SX0) + h - 0.3), (SX1, slope(SX1) + h - 0.3), (SX1, slope(SX1) + h), (SX0, slope(SX0) + h)], u - 0.03, u + 0.21)
        for k in range(6):
            x = SX0 + 0.14 + (SX1 - SX0 - 0.28) * k / 5
            m.box(m.near, paint, x - 0.14, x + 0.14, u, u + 0.18, slope(x), slope(x) + h - 0.1)


def plan_b(m):
    """B 箱形の跨線橋: クリーム色の壁に連なる窓、会社の色の帯、赤さび色のトタンの切妻屋根、薄緑の鉄骨（上屋と同じ色）。階段も同じ屋根と壁で覆う"""
    # 日なたになるのは南と西の面。東西の線路では橋の長い壁が東を向き、南北の線路では階段の壁が東を向くので、東を向く壁だけ明るい材質にする
    wall_long, wall_stair = (P.CREAM, P.CREAM_SHADE) if m.ns else (P.CREAM_SHADE, P.CREAM)
    girder, trim = P.MINT_DK, P.WOOD
    band = company("kosen_band", 0.42)
    dark = flat("kosen_b_inside", (0.10, 0.10, 0.10), 0.9)
    roof, rib = P.TIN, P.TIN_RIB
    piers(m, P.MINT, CONCRETE)
    stair_posts(m, P.MINT, CONCRETE)
    eave, ridge, mid = 6.6, 7.2, (BX0 + BX1) / 2
    m.box("front", girder, BX0 + 0.05, BX1 - 0.05, U_JOIN, U_END, SOFFIT, FLOOR)
    m.xz("front", P.CREAM if not m.ns else P.CREAM_SHADE, [(BX0, FLOOR - 0.1), (BX1 - 0.04, FLOOR - 0.1), (BX1 - 0.04, eave), (mid, ridge), (BX0, eave)], U_JOIN, U_END)
    m.box("front", wall_long, BX1 - 0.04, BX1, U_JOIN, U_END, FLOOR - 0.1, eave)
    # 橋の長い壁の窓と帯
    pitch = (U_END + 0.0 - U_JOIN) / 6

    def window_x(u, w, z0, z1):
        m.box("front", WHITE, BX1, BX1 + 0.05, u - w / 2 - 0.15, u + w / 2 + 0.15, z0 - 0.15, z1 + 0.15)
        m.box("front", P.LIT, BX1, BX1 + 0.08, u - w / 2, u + w / 2, z0, z1)

    m.box("front", band, BX1, BX1 + 0.05, U_JOIN, SU0 - 0.12, FLOOR + 0.12, FLOOR + 0.42)
    for k in range(5):
        u = U_JOIN + pitch * (k + 0.5)
        if u + 0.6 < SU0:
            window_x(u, 0.96, 5.36, 6.16)
    # 端の妻壁（カメラの側を向く面だけ）
    for u0, u1 in ((U_END, U_END + 0.05), (U_JOIN - 0.05, U_JOIN)):
        if m.s * (u0 + u1) < 0 and not (m.s > 0 and u0 > 0):
            m.box("front", band, BX0, BX1, u0, u1, FLOOR + 0.12, FLOOR + 0.42)
            if u0 > 0:
                m.box("front", WHITE, mid - 0.72, mid + 0.72, u0, u1 + 0.02, 5.21, 6.31)
                m.box("front", P.LIT, mid - 0.57, mid + 0.57, u0, u1 + 0.05, 5.36, 6.16)
                m.box("front", WHITE, mid - 0.14, mid + 0.14, u0, u1 + 0.07, 5.36, 6.16)
    # 屋根（瓦棒。雪では白い板と、瓦棒の跡の浅い影）
    over = 0.2
    curve = [(BX0 - over, eave - over * 0.5), (mid, ridge), (BX1 + over, eave - over * 0.5)]
    ends = sorted((m.s * (U_JOIN - 0.06), m.s * (U_END + 0.18)))
    m.add("front", roof, DM.shell(curve, *ends, 0, 0.2))
    if m.snow:
        m.add("front", P.SNOW, DM.shell(curve, *ends, 0.2, 0.32))
    for k in range(9):
        u = U_JOIN + (U_END - U_JOIN) * (k + 0.5) / 9
        m.add("front", P.SNOW_LOW if m.snow else rib, DM.shell(curve, *sorted((m.s * (u - 0.14), m.s * (u + 0.14))), 0.02, 0.35 if m.snow else 0.26))
    m.box("front", P.SNOW if m.snow else rib, mid - 0.16, mid + 0.16, U_JOIN - 0.06, U_END + 0.18, ridge + 0.1, ridge + (0.44 if m.snow else 0.32))
    # 階段: 段、勾配に沿う腰壁・窓・屋根。下の口は橋と反対の側を向く
    steps(m, SU0 + 0.1, SU1 - 0.1)
    head = 1.74

    def strip(lo, hi, u0, u1, mat, x0=SX0, x1=SX1):
        m.xz(m.near, mat, [(x0, slope(x0) + lo), (x1, max(slope(x1) + lo, PLAT)), (x1, slope(x1) + hi), (x0, slope(x0) + hi)], u0, u1)

    for u0, u1 in ((SU0, SU0 + 0.16), (SU1 - 0.16, SU1)):
        strip(-0.55, head, u0, u1, wall_stair)
    out = SU0 if m.s > 0 else SU1            # カメラの側を向く面
    d = -1 if m.s > 0 else 1
    strip(-0.55, -0.25, *sorted((out, out + d * 0.06)), girder)
    strip(0.10, 0.40, *sorted((out, out + d * 0.05)), band)
    n = 3
    span = (SX1 - SX0) / n
    for k in range(n):
        a, b = SX0 + span * k + 0.26, SX0 + span * (k + 1) - 0.26
        strip(0.58, 1.50, *sorted((out, out + d * 0.05)), WHITE, a - 0.15, b + 0.15)
        strip(0.72, 1.36, *sorted((out, out + d * 0.08)), P.LIT, a, b)
    # 階段の屋根: 勾配に沿う切妻
    cu = (SU0 + SU1) / 2
    prof = [(SU0 - 0.18, -0.06), (cu, 0.30), (SU1 + 0.18, -0.06)]

    def sloped(x0, x1, lo, hi, mat):
        ring = [(u, z + lo) for u, z in prof] + [(u, z + hi) for u, z in reversed(prof)]
        r0, r1 = ([(x, m.s * u, slope(x) + head + z) for u, z in ring] for x in (x0, x1))
        m.add(m.near, mat, DM._prism(r0, r1))

    sloped(SX0, SX1 + 0.2, 0, 0.18, roof)
    if m.snow:
        sloped(SX0, SX1 + 0.2, 0.18, 0.30, P.SNOW)
    for k in range(5):
        x = SX0 + (SX1 - SX0) * (k + 0.5) / 5
        sloped(x - 0.13, x + 0.13, 0.02, 0.33 if m.snow else 0.24, P.SNOW_LOW if m.snow else rib)
    m.box(m.near, dark, SX0, SX0 + 0.05, SU0 + 0.16, SU1 - 0.16, FLOOR - 0.3, FLOOR + head)
    # 下の口: 奥は灯りの点いた通路（夜に光る）、枠と黄色の案内板
    m.box(m.near, P.LAMP, SX1 - 0.40, SX1 - 0.35, SU0 + 0.1, SU1 - 0.1, PLAT, PLAT + head)
    m.box(m.near, trim, SX1 - 0.02, SX1 + 0.08, SU0, SU0 + 0.26, PLAT, PLAT + head)
    m.box(m.near, trim, SX1 - 0.02, SX1 + 0.08, SU1 - 0.26, SU1, PLAT, PLAT + head)
    m.box(m.near, YELLOW, SX1 - 0.02, SX1 + 0.12, SU0 + 0.1, SU1 - 0.1, PLAT + head - 0.38, PLAT + head)


PLANS = {"A": plan_a, "B": plan_b}


# ---------------------------------------------------------------- 描く
def _shoot(path, shown, obs):
    for ob in obs:
        ob.visible_camera = ob in shown
    return DM._shoot(path)


def _ids(path, shown, obs, code_of):
    """影もぼかしも無い 1 サンプルの番号の絵（12 の倍数。透明は 0）"""
    scene, sun = bpy.context.scene, bpy.data.lights["sun"]
    keep = [(ob, ob.data.materials[0]) for ob in obs]
    for ob in obs:
        ob.data.materials[0] = DM._id_material(code_of(ob))
    old = scene.eevee.taa_render_samples, scene.render.filter_size
    scene.eevee.taa_render_samples, scene.render.filter_size, sun.use_shadow = 1, 0.01, False
    im = _shoot(path, shown, obs)
    scene.eevee.taa_render_samples, scene.render.filter_size = old
    sun.use_shadow = True
    for ob, mat in keep:
        ob.data.materials[0] = mat
    num = np.rint(im[..., 0] / 12).astype(int) * 12
    num[im[..., 3] < 128] = 0
    return num


def _objects(plan, s, snow=False, ns=False):
    m = Kosen(s, snow, ns)
    PLANS[plan](m)
    obs = []
    for i, ((layer, spec), geos) in enumerate(m.parts.items()):
        verts, faces = merge(geos)
        if ns:                                                   # x で裏返して 90 度回す: (x, y) → (-y, -x)
            verts = [type(v)((-v.y, -v.x, v.z)) for v in verts]
        ob = mesh_object(f"kosen_{i}", verts, faces, P.make(spec))
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(ob.data)
        bm.free()
        ob["layer"], ob["special"] = layer, (spec[4] if spec[0] == "flat" and spec[4] else "")
        obs.append(ob)
    return obs


def _ground_shadow(path, plan, s, ns):
    """自分のタイルの地面に落ちる影（真偽）。タイルの境で切れないように、向かいのタイルの橋も置いて落とす"""
    for ob in _objects(plan, -s, False, ns):
        if ns:
            ob.location.x = s * 10
        else:
            ob.location.y = -s * 10
    casters = [ob for ob in bpy.context.scene.objects if ob.type == "MESH"]
    plane = mesh_object("kosen_ground", *DM.box(-9, 9, -9, 9, -0.06, -0.05), DM._make(flat("kosen_white", (0.5, 0.5, 0.5))))
    obs = casters + [plane]
    lit = _shoot(path[:-4] + "_sh.png", [plane], obs)[..., 1].astype(float)
    sun = bpy.data.lights["sun"]
    sun.use_shadow = False
    bare = _shoot(path[:-4] + "_sh0.png", [plane], obs)[..., 1].astype(float)
    sun.use_shadow = True
    dark = (lit < bare * 0.72).astype(int)
    near = sum(np.roll(dark, (a, b), (0, 1)) for a in (-1, 0, 1) for b in (-1, 0, 1))   # 3x3 の多数決で、筋交いの影の 1px の櫛を消す
    solid = near >= 5
    for grow in (True, True, False, False):        # 柱と筋交いの影の間に残る数画素の日なたを埋める（広げてから縮める）
        ring = [np.roll(solid, (a, b), (0, 1)) for a in (-1, 0, 1) for b in (-1, 0, 1)]
        solid = np.logical_or.reduce(ring) if grow else np.logical_and.reduce(ring)
    return solid & D.building_ground(None)


def _fill_pinholes(back, front):
    """奥と手前を重ねても透ける 1 画素の穴（上下左右が塗られている。屋根の合わせ目・筋交いの角）を、左の隣の色で塞ぐ"""
    seen = (back[..., 3] > 0) | (front[..., 3] > 0)
    hole = ~seen & np.logical_and.reduce([np.roll(seen, d, a) for a in (0, 1) for d in (1, -1)])
    for y, x in zip(*np.nonzero(hole)):
        im = front if front[y, x - 1, 3] else back
        im[y, x] = im[y, x - 1]


def render(plan):
    setup_scene()
    bpy.context.scene.eevee.taa_render_samples = 32
    set_anchor(GROUND_CY + D.BUILDING_DROP)
    os.makedirs(os.path.join(OUT, "cells"), exist_ok=True)
    orbits = RP.platform_orbits()
    game = plan == "B"
    paths, shadows = {}, {}
    for snow in (False, True) if game else (False,):
        for layout in range(16) if game else (1, 9):
            s, ns = (-1 if layout & 8 else 1), not layout & 1
            clear_models()
            obs = _objects(plan, s, snow, ns)
            base, turn = orbits[layout]
            ax, ay = RP.rot(RP.base_across(base), turn)
            for ob in RP.build_platform(base, snow, RP.OUTER_EXT if ax - ay < 0.5 else 0.0, turn):
                ob.rotation_euler.z = math.radians(-90 * turn)
                ob["layer"], ob["special"] = "back" if s > 0 else "front", ""
                obs.append(ob)
            path = os.path.join(OUT, "cells", f"{plan}_{layout}{'_snow' if snow else ''}.png")
            back = [ob for ob in obs if ob["layer"] == "back"]
            full, only = _shoot(path, obs, obs), _shoot(path[:-4] + "_b.png", back, obs)
            top = _ids(path[:-4] + "_top.png", obs, obs, lambda ob: _code(0 if ob["layer"] == "front" else 1))
            special = lambda ob: _code(SPECIAL_NAMES.index(ob["special"])) if ob["special"] else 0  # noqa: E731
            num = {"front": _ids(path[:-4] + "_idf.png", obs, obs, special), "back": _ids(path[:-4] + "_idb.png", back, obs, special)}
            cut_alpha(full, KEEP)
            cut_alpha(only, KEEP)
            is_back = (top == _code(1)) | ((top == 0) & (only[..., 3] > 0))
            full[is_back, 3] = 0
            _fill_pinholes(only, full)
            for row, (layer, im) in enumerate((("back", only), ("front", full))):
                p = path[:-4] + f"_{layer}.png"
                mask = np.zeros_like(im)
                mask[..., 0] = num[layer]
                mask[..., 3] = np.where((num[layer] > 0) & (im[..., 3] > 0), 255, 0)
                save_rgba(p, im)
                if s < 0 and layer == "front":
                    RP._fill_platform_edge(p, base, turn)      # 手前のホームの下の辺の透け（本番と同じ処理）
                save_rgba(p[:-4] + "_mask.png", mask)
                paths[(int(snow), layout, row)] = p
            shadows[(int(snow), layout)] = _ground_shadow(path, plan, s, ns) & (load_rgba8(paths[(int(snow), layout, 0)])[..., 3] == 0)

    def write(sheet, cells, rows, cols, shade):
        make_sheet(cells, rows, cols, sheet)
        im = load_rgba8(sheet).copy()
        im[(im[..., :3] == (231, 255, 255)).all(axis=2), 3] = 0
        n = im.shape[0] // rows
        for (r, c), sh in shade.items():
            im[r * n:(r + 1) * n, c * n:(c + 1) * n][sh] = (0, 0, 0, SHADOW_A)
        save_rgba(sheet, im)

    write(os.path.join(OUT, f"kosen_{plan}.png"), {(row, col): paths[(0, lay, row)] for col, lay in enumerate((1, 9)) for row in (0, 1)}, 2, 2,
          {(0, col): shadows[(0, lay)] for col, lay in enumerate((1, 9))})
    if game:
        os.makedirs(GAME, exist_ok=True)
        write(os.path.join(GAME, "kosen.png"), {(2 * sn + row, lay): p for (sn, lay, row), p in paths.items()}, 4, 16,
              {(2 * sn, lay): sh for (sn, lay), sh in shadows.items()})


for _name in sys.argv[sys.argv.index("--") + 1:]:
    render(_name)
