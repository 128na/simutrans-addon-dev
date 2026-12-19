"""歩道・中央分離帯の植生（街路樹・低木・生け垣）の部品（#693）。

way-object には季節の絵が無いので、温暖・雪のどちらでも読める作りにする（生け垣・分離帯の木は常緑に見える葉。街路樹の 3 種は落葉樹の夏の姿。雪は絵に載せない）。
寸法の単位は他の部品と同じ（1 ≈ 1.15m。docs/reference/way-addon.md の 12 章）。
写実性の段階 detail: 0 = べた塗りの房（最初の見本）、1 = 房ごとの色の揺らぎ、2 = 小さな房を多数重ねて明暗・奥の暗い芯・幹の質感、
3 = 2 + 縁の葉のはみ出し・地面の影（暗い 1 色）。手本は pak128 の街路樹（../refs/pak128/landscape/trees/tree020.png。流用はしない）。
"""
import math
import random

import bmesh
import bpy
from mathutils import Vector

from .core import AVOID, DEAD_END, SHADOW_MASK, along, box, make_material, merge, mesh_object, noisy_material

# 葉の基本色（線形）。手本の pak128 の木は黄緑が強く、明るい所と暗い所の差が大きい
_LEAF = {
    "light": (0.20, 0.44, 0.06),
    "mid": (0.09, 0.30, 0.04),
    "dark": (0.035, 0.15, 0.03),
    "core": (0.015, 0.07, 0.02),
    "yellow": (0.26, 0.42, 0.05),
}
_LEAF_PINE = {"light": (0.04, 0.20, 0.08), "mid": (0.02, 0.12, 0.05), "dark": (0.01, 0.07, 0.03), "core": (0.006, 0.04, 0.02),
              "yellow": (0.07, 0.22, 0.07)}
_HEDGE = {"light": (0.17, 0.40, 0.06), "mid": (0.08, 0.27, 0.04), "dark": (0.03, 0.13, 0.025), "core": (0.012, 0.06, 0.018),
          "yellow": (0.22, 0.38, 0.05)}
_M_TRUNK = ("veg_trunk", (0.075, 0.045, 0.025), 0.9, 0.0)
_M_SOIL = ("veg_soil", (0.060, 0.040, 0.025), 1.0, 0.0)


def _leaf_mat(tag, rgb, fine=True):
    """葉の材質: 暗い斑と明るい斑のまだら（fine なら画素ほどの細かさ）"""
    a = tuple(c * 0.45 for c in rgb)
    b = tuple(min(1.0, c * 1.18) for c in rgb)
    return make_material(lambda: noisy_material(f"veg_leaf_{tag}", a, b, scale=70.0 if fine else 26.0, rough=0.85, ramp=(0.38, 0.62)), f"veg_leaf_{tag}")


def _blob(name, cx, cy, cz, rx, ry, rz, mat, seed, jitter=0.12, sub=2):
    """楕円体の塊（葉の房）。頂点を少しゆらして丸い房にする"""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    rnd = random.Random(seed)
    for v in bm.verts:
        j = 1.0 + rnd.uniform(-jitter, jitter)
        v.co = Vector((cx + v.co.x * rx * j, cy + v.co.y * ry * j, cz + v.co.z * rz * j))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _cone(name, cx, cy, z0, r, h, mat, n=10):
    verts = [Vector((cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n), z0)) for i in range(n)]
    verts += [Vector((cx, cy, z0 + h)), Vector((cx, cy, z0))]
    faces = [(i, (i + 1) % n, n) for i in range(n)] + [((i + 1) % n, i, n + 1) for i in range(n)]
    return mesh_object(name, verts, faces, mat)


def _clump_color(rnd, shade):
    """shade（-1〜1）から葉の色の名前。端は揺らぎで隣の色に入れ替える"""
    s = shade + rnd.uniform(-0.35, 0.35)
    if s > 0.75:
        return rnd.choice(("yellow", "light"))
    if s > 0.25:
        return "light" if rnd.random() < 0.6 else "mid"
    if s > -0.3:
        return "mid"
    if s > -0.7:
        return "dark"
    return "core"


def _crown(obs, cx, cy, zc, rx, ry, rz, pal, tag, detail, seed, count, rmin, rmax):
    """小さな房を、楕円体の殻にばらまいた樹冠。奥の暗い芯の塊を中に置く"""
    rnd = random.Random(seed)
    obs.append(_blob("veg_core", cx, cy, zc, rx * 0.8, ry * 0.8, rz * 0.8, _leaf_mat(f"{tag}_core", pal["core"]), seed))
    for i in range(count):
        u = rnd.uniform(-0.8, 1.0)
        th = rnd.uniform(0, 2 * math.pi)
        s = math.sqrt(max(0.0, 1 - u * u))
        r = rnd.uniform(0.62, 1.0)
        px, py, pz = s * math.cos(th) * rx * r, s * math.sin(th) * ry * r, u * rz * r
        shade = u * 0.75 - (px / rx) * 0.35 + (py / ry) * 0.2  # 上と、画面の左（西）・奥（北）が明るい
        shade = max(-1.0, min(1.0, shade)) * (0.6 + 0.4 * r)
        col = _clump_color(rnd, shade) if detail >= 1 else "mid"
        rad = rnd.uniform(rmin, rmax)
        obs.append(_blob("veg_clump", cx + px, cy + py, zc + pz, rad, rad, rad * 0.85, _leaf_mat(f"{tag}_{col}", pal[col]), seed + i + 1, jitter=0.18, sub=1))


def tree_parts(style, cx, cy, z0, scale=1.0, detail=3, crown=None):
    """街路樹 1 本の部品。style は "round"（丸い広葉樹）・"cone"（円錐形の常緑樹）・SPECIES のキー（"ginkgo"・"sweetgum"・"dogwood"。#825）。(cx, cy) は幹の根元、z0 は足元の高さ。
    crown は SPECIES の種だけに効く、樹冠を塊に分ける作り（_species_masses の引数。無ければ今までの 1 つの殻の樹冠 _species_parts）"""
    obs = []
    if detail >= 2:
        trunk = make_material(lambda: noisy_material("veg_bark", (0.030, 0.022, 0.016), (0.20, 0.17, 0.14), scale=60.0, rough=0.95, ramp=(0.35, 0.65)), "veg_bark")
    else:
        trunk = make_material(_M_TRUNK, "veg_trunk")
    if style == "round":
        th = 1.5 * scale
        if detail >= 2:  # 根元が太い幹と、樹冠の中へ伸びる細い幹
            obs.append(mesh_object("veg_trunk", *box(cx, cy, z0 + 0.3 * scale, 0.46 * scale, 0.46 * scale, 0.6 * scale), trunk))
            obs.append(mesh_object("veg_trunk", *box(cx, cy, z0 + th / 2 + 0.3 * scale, 0.30 * scale, 0.30 * scale, th), trunk))
        else:
            obs.append(mesh_object("veg_trunk", *box(cx, cy, z0 + th / 2, 0.30 * scale, 0.30 * scale, th), trunk))
        r = 1.15 * scale
        zc = z0 + th + 0.55 * scale
        if detail == 0:
            leaf = make_material(lambda: noisy_material("veg_leaf_round", (0.030, 0.150, 0.025), (0.075, 0.260, 0.045), scale=26.0, rough=0.85, ramp=(0.40, 0.60)), "veg_leaf")
            obs.append(_blob("veg_crown", cx, cy, zc, r, r, 0.95 * scale, leaf, 1))
            obs.append(_blob("veg_crown", cx + 0.55 * scale, cy - 0.35 * scale, zc - 0.25 * scale, 0.75 * scale, 0.75 * scale, 0.65 * scale, leaf, 2))
            obs.append(_blob("veg_crown", cx - 0.5 * scale, cy + 0.4 * scale, zc + 0.2 * scale, 0.8 * scale, 0.8 * scale, 0.7 * scale, leaf, 3))
        else:
            n = {1: 9, 2: 30, 3: 44}[detail]
            lo, hi = {1: (0.55, 0.8), 2: (0.36, 0.55), 3: (0.30, 0.52)}[detail]
            _crown(obs, cx, cy, zc, 1.25 * scale, 1.25 * scale, 1.0 * scale, _LEAF, "rd", detail, 7, n, lo * scale, hi * scale)
            if detail >= 3:  # 縁からはみ出す小さな葉の房（輪郭をぎざぎざにする）
                rnd = random.Random(99)
                for i in range(16):
                    th2 = rnd.uniform(0, 2 * math.pi)
                    u = rnd.uniform(-0.7, 0.9)
                    s = math.sqrt(1 - u * u)
                    col = _clump_color(rnd, u * 0.7)
                    rad = rnd.uniform(0.16, 0.26) * scale
                    obs.append(_blob("veg_leaf", cx + s * math.cos(th2) * 1.38 * scale, cy + s * math.sin(th2) * 1.38 * scale, zc + u * 1.1 * scale,
                                     rad, rad, rad, _leaf_mat(f"rd_{col}", _LEAF[col]), 200 + i, jitter=0.2, sub=1))
    elif style == "cone":
        leaf = _leaf_mat("cone", _LEAF_PINE["mid"], fine=detail >= 1)
        th = 0.8 * scale
        obs.append(mesh_object("veg_trunk", *box(cx, cy, z0 + th / 2, 0.28 * scale, 0.28 * scale, th), trunk))
        z = z0 + th * 0.6
        for r, h in ((1.15, 1.9), (0.9, 1.7), (0.62, 1.5)):
            obs.append(_cone("veg_cone", cx, cy, z, r * scale, h * scale, leaf))
            z += h * 0.55 * scale
    elif style in SPECIES and crown:
        _species_masses(obs, style, cx, cy, z0, scale, **crown)
    elif style in SPECIES:
        _species_parts(obs, style, cx, cy, z0, scale, detail, trunk)
    else:
        raise ValueError(style)
    return obs


# 実在の落葉樹 3 種（歩道の街路樹。#825）。way-object には季節の絵が無いので、3 種とも夏の姿にそろえ、形の大きさと緑で描き分ける
# （2026-12-19、ユーザー「その3つを試してみよう」。進捗管理経由）。枝を横に広げない（歩道の交通のじゃまにならない）形。
# 寸法は scale = 1 で物の座標（1 ≈ 1.15m。画面で 1 ≈ 7.8px）。幹の根元から樹冠の頂までの高さ: イチョウ 6.4（約 50px）・モミジバフウ 7.3・ハナミズキ 4.1
_LEAF_GINKGO = {"light": (0.55, 0.70, 0.07), "mid": (0.40, 0.58, 0.06), "dark": (0.22, 0.40, 0.05), "core": (0.10, 0.22, 0.04),
                "yellow": (0.62, 0.72, 0.07)}
_LEAF_SWEET = {"light": (0.13, 0.38, 0.05), "mid": (0.07, 0.27, 0.04), "dark": (0.03, 0.15, 0.03), "core": (0.012, 0.06, 0.02),
               "yellow": (0.18, 0.40, 0.05)}
_LEAF_DOG = {"light": (0.38, 0.62, 0.16), "mid": (0.24, 0.48, 0.11), "dark": (0.11, 0.30, 0.07), "core": (0.05, 0.14, 0.04),
             "yellow": (0.46, 0.62, 0.14)}
_FLOWER = (0.95, 0.95, 0.90)


def _cone_profile(r_base, r_top):
    return lambda u: r_base + (r_top - r_base) * u


def _round_profile(r_max):
    return lambda u: max(0.25 * r_max, r_max * math.sin(math.pi * (0.12 + 0.76 * u)) ** 0.6)


# 種 → 幹の高さ・幹の太さ・樹冠の高さ・半径の形・葉の色・本数・房の大きさ・影の半径は sidewalk 側。flowers は白い花の房の数
SPECIES = {
    "ginkgo": dict(trunk_h=1.2, trunk_w=0.34, h=5.2, profile=_cone_profile(1.05, 0.5), pal=_LEAF_GINKGO, count=220, rmin=0.17, rmax=0.29, flowers=0),
    "sweetgum": dict(trunk_h=1.3, trunk_w=0.50, h=6.0, profile=_cone_profile(1.95, 0.55), pal=_LEAF_SWEET, count=260, rmin=0.18, rmax=0.31, flowers=0),
    "dogwood": dict(trunk_h=0.9, trunk_w=0.30, h=3.2, profile=_round_profile(1.6), pal=_LEAF_DOG, count=260, rmin=0.13, rmax=0.24, flowers=110, flower_r=(0.09, 0.15)),
}


def _species_parts(obs, style, cx, cy, z0, scale, detail, trunk):
    """樹種 style の木 1 本。幹（根元が太い）と、包絡面（円すい・ずんぐり）の殻に小さな房をばらまいた樹冠。奥に暗い芯を重ねる"""
    sp = SPECIES[style]
    sc = scale
    th, tw = sp["trunk_h"] * sc, sp["trunk_w"] * sc
    obs.append(mesh_object("veg_trunk", *box(cx, cy, z0 + 0.3 * sc, tw * 1.5, tw * 1.5, 0.6 * sc), trunk))
    obs.append(mesh_object("veg_trunk", *box(cx, cy, z0 + th / 2 + 0.3 * sc, tw, tw, th), trunk))
    zb = z0 + th - 0.1 * sc  # 樹冠の下端
    h, prof, pal = sp["h"] * sc, sp["profile"], sp["pal"]
    seed = {"ginkgo": 31, "sweetgum": 47, "dogwood": 59}[style]
    rnd = random.Random(seed)
    for i in range(3):  # 芯（軸に沿って重ねた暗い塊）
        u = (i + 0.5) / 3
        r = prof(u) * sc * 0.72
        obs.append(_blob("veg_core", cx, cy, zb + h * u, r, r, h / 3 * 0.9, _leaf_mat(f"{style}_core", pal["core"]), seed + i))
    for i in range(sp["count"]):
        u = rnd.random() ** 1.15
        R = prof(u) * sc
        th2 = rnd.uniform(0, 2 * math.pi)
        rr = R * rnd.uniform(0.62, 1.0)
        px, py = math.cos(th2) * rr, math.sin(th2) * rr
        shade = (u * 0.9 - 0.3) - (px / max(R, 0.1)) * 0.35 + (py / max(R, 0.1)) * 0.2
        shade = max(-1.0, min(1.0, shade)) * (0.6 + 0.4 * rr / max(R, 0.1))
        col = _clump_color(rnd, shade)
        rad = rnd.uniform(sp["rmin"], sp["rmax"]) * sc * (1.0 - 0.3 * u)
        obs.append(_blob("veg_clump", cx + px, cy + py, zb + h * u, rad, rad, rad * 0.85, _leaf_mat(f"{style}_{col}", pal[col]), seed + 10 + i, jitter=0.2, sub=1))
    for i in range(14):  # 縁からはみ出す小さな葉の房（輪郭をぎざぎざにする）
        u = rnd.uniform(0.05, 0.95)
        R = prof(u) * sc
        th2 = rnd.uniform(0, 2 * math.pi)
        col = _clump_color(rnd, u * 0.8 - 0.3)
        rad = rnd.uniform(0.15, 0.24) * sc
        obs.append(_blob("veg_leaf", cx + math.cos(th2) * R * 1.12, cy + math.sin(th2) * R * 1.12, zb + h * u, rad, rad, rad,
                         _leaf_mat(f"{style}_{col}", pal[col]), seed + 300 + i, jitter=0.2, sub=1))
    for i in range(sp["flowers"]):  # 白い花（葉の殻の外側から内側まで混ぜる。上と日の当たる側に多い）
        u = rnd.uniform(0.15, 0.95)
        R = prof(u) * sc
        th2 = rnd.uniform(0, 2 * math.pi)
        rf = rnd.uniform(0.8, 1.05)
        rad = rnd.uniform(*sp.get("flower_r", (0.22, 0.32))) * sc
        obs.append(_blob("veg_flower", cx + math.cos(th2) * R * rf, cy + math.sin(th2) * R * rf, zb + h * u, rad, rad, rad * 0.7,
                         make_material(lambda: noisy_material("veg_flower", tuple(c * 0.8 for c in _FLOWER), _FLOWER, scale=40.0, rough=0.9, ramp=(0.4, 0.6)), "veg_flower"),
                         seed + 500 + i, jitter=0.15, sub=1))


# ---------------------------------------------------------------- 塊に分けた樹冠（歩道の街路樹。#874 の精細化のラウンド 1 で採った作り）
# 1 つの殻の樹冠（_species_parts）を、高さと向きをずらした k 個の楕円体の塊に分ける。塊ごとに暗い芯と小さな房。明暗の色の幅を広げ、
# 幹は明るい灰で細く、樹冠の中ほどまで通す（塊の隙間から見える）。手本は pak128 の tree020（見ただけ）。決めた経緯は
# docs/records/2026-12-19_ami-sidewalk-refine-round1.md。中央分離帯の植栽（planter_geo）は別の作りで、ここは使わない

# 塊の置き方: 塊 j の高さ（樹冠の下端からの割合 u）と、軸からずらす向き（度。0 = +x）
_MASSES = {
    3: [(0.22, 200.0), (0.50, 20.0), (0.80, 120.0)],
    5: [(0.14, 250.0), (0.32, 40.0), (0.50, 160.0), (0.68, 300.0), (0.86, 90.0)],
}
_PALE_BARK = ((0.10, 0.095, 0.085), (0.50, 0.48, 0.44))  # 明るい灰の幹（手本の pak128 の木の白い幹）
_HANG_UU = -0.6    # hang: いちばん下の塊で、これより下（塊の縦の半径に対する割合）の房は、この高さまで上げる
_HANG_PULL = 0.6   # hang: 上げる房の、塊の中心からの横のずれに掛ける倍率（中へ寄せる）
_HANG_CORE = 0.55  # hang: いちばん下の芯の縦の半径（塊の縦の半径に対する割合。上げた下端より芯が下に出ないように）
_CONTRAST = {"yellow": 1.45, "light": 1.4, "mid": 1.05, "dark": 0.75, "core": 0.5}  # 明暗の幅を広げる倍率（明るい側を明るく、暗い側を暗く）


def _species_masses(obs, style, cx, cy, z0, scale, k, kz, koff, kr, taper=False, hang=False):
    """樹種 style の木 1 本を、塊に分けた樹冠で作る。k は塊の数（_MASSES のキー）、kz は塊の縦の半径の倍率（h / k に掛ける）、
    koff は塊を軸からずらす量（その高さの樹冠の半径に掛ける）、kr は塊の横の半径の倍率。
    taper なら、房をその高さの樹冠の半径に合わせて細らせる（円すい形の種の先を残す）。
    hang なら、いちばん下の塊の下端（uu < _HANG_UU）の房を中へ寄せて上げ、房の色の core を dark に読み替え、いちばん下の芯を縮める
    （ゲームの画面で、樹冠の左下に core の色の房が 1 つ垂れて、幹の脇に浮いた黒い塊に見えた。2026-12-19）。
    乱数の引く回数は hang でも変えない（変えると樹冠の房が全部並び替わる）。材質は _species_parts と別の名前（明暗を広げた色・明るい幹）"""
    sp = SPECIES[style]
    sc = scale
    bark = make_material(lambda: noisy_material("veg_bark_pale", *_PALE_BARK, scale=60.0, rough=0.95, ramp=(0.35, 0.65)), "veg_bark_pale")
    th, tw = sp["trunk_h"] * sc, sp["trunk_w"] * sc * 0.75
    h, prof = sp["h"] * sc, sp["profile"]
    pal = {c: tuple(min(1.0, v * _CONTRAST[c]) for v in rgb) for c, rgb in sp["pal"].items()}
    zb = z0 + th - 0.1 * sc
    obs.append(mesh_object("veg_trunk", *box(cx, cy, z0 + 0.3 * sc, tw * 1.25, tw * 1.25, 0.5 * sc), bark))
    tt = th + h * 0.45  # 幹は樹冠の中ほどまで（塊の隙間から見える）
    obs.append(mesh_object("veg_trunk", *box(cx, cy, z0 + tt / 2 + 0.3 * sc, tw, tw, tt), bark))
    seed = {"ginkgo": 31, "sweetgum": 47, "dogwood": 59}[style] + 1000
    rnd = random.Random(seed)
    per = max(20, sp["count"] // k)
    for j, (u0, ang) in enumerate(_MASSES[k]):
        Rm = prof(u0) * sc
        a = math.radians(ang)
        mx, my = cx + math.cos(a) * Rm * koff, cy + math.sin(a) * Rm * koff
        mz = zb + h * u0
        rr = Rm * kr  # 塊の横の半径
        rz = h / k * kz  # 塊の縦の半径
        # 芯は「dark」の色（「core」だと塊の隙間から黒い穴に見えた。2026-12-19、ラウンド 1 の通しの絵のモミジバフウの上の塊）
        core_z = rz * (_HANG_CORE if hang and j == 0 else 0.75)
        obs.append(_blob("veg_core", mx, my, mz, rr * 0.75, rr * 0.75, core_z, _leaf_mat(f"{style}_m_dark", pal["dark"]), seed + j))
        for i in range(per):
            uu = rnd.uniform(-0.75, 1.0)
            t2 = rnd.uniform(0, 2 * math.pi)
            s = math.sqrt(max(0.0, 1 - uu * uu))
            r = rnd.uniform(0.6, 1.0)
            px, py, pz = s * math.cos(t2) * rr * r, s * math.sin(t2) * rr * r, uu * rz * r
            px0, py0 = px, py  # 細らせる前の位置（hang で寄せ直すとき用）
            if taper:
                f = max(0.3, min(1.5, prof(min(1.0, u0 + pz / h)) / max(prof(u0), 0.05)))
                px, py = px * f, py * f
            gx = (mx + px - cx) / max(prof(0.5) * sc, 0.1)  # 樹冠全体の中での位置（-1〜1 ほど）
            gy = (my + py - cy) / max(prof(0.5) * sc, 0.1)
            shade = uu * 0.7 + (u0 - 0.5) * 0.6 - gx * 0.6 + gy * 0.35  # 塊の上・樹冠の上・左（西）・奥（北）が明るい
            shade = max(-1.0, min(1.0, shade)) * (0.6 + 0.4 * r)
            col = _clump_color(rnd, shade)
            rad = rnd.uniform(sp["rmin"], sp["rmax"]) * sc * 1.1
            if hang:
                # 色と大きさは元の位置で決めてから（_clump_color は色の枝で乱数を引く回数が変わるので、位置を先に変えると以降の房が並び替わる）、
                # いちばん下の塊の下端の房は、塊の中心の方へ寄せて下端の高さまで上げる（樹冠の下に垂れて浮かないように。消すと樹冠の下の方に透けた穴があいた）
                if j == 0 and uu < _HANG_UU:
                    px, py, pz = px0 * _HANG_PULL, py0 * _HANG_PULL, _HANG_UU * rz * r
                    if taper:
                        f = max(0.3, min(1.5, prof(min(1.0, u0 + pz / h)) / max(prof(u0), 0.05)))
                        px, py = px * f, py * f
                if col == "core":
                    col = "dark"
            obs.append(_blob("veg_clump", mx + px, my + py, mz + pz, rad, rad, rad * 0.85,
                             _leaf_mat(f"{style}_m_{col}", pal[col]), seed + 10 + j * 400 + i, jitter=0.25, sub=1))
        for i in range(sp["flowers"] // k):  # ハナミズキの白い花（塊の外面に置く）
            uu = rnd.uniform(-0.2, 1.0)
            t2 = rnd.uniform(0, 2 * math.pi)
            s = math.sqrt(max(0.0, 1 - uu * uu))
            rad = rnd.uniform(*sp.get("flower_r", (0.22, 0.32))) * sc
            obs.append(_blob("veg_flower", mx + s * math.cos(t2) * rr, my + s * math.sin(t2) * rr, mz + uu * rz, rad, rad, rad * 0.7,
                             make_material(lambda: noisy_material("veg_flower", tuple(c * 0.8 for c in _FLOWER), _FLOWER, scale=40.0,
                                                                  rough=0.9, ramp=(0.4, 0.6)), "veg_flower"),
                             seed + 3000 + j * 400 + i, jitter=0.15, sub=1))


def hedge_parts(cx, cy, z0, sx, sy, h, seed=5, scale=1.0, detail=3):
    """生け垣（低い帯）。丸い房を並べた形。(sx, sy) は帯の長さと幅（どちらかが長い辺）"""
    soil = make_material(_M_SOIL, "veg_soil")
    obs = [mesh_object("veg_soil", *box(cx, cy, z0 + 0.04, sx, sy, 0.08), soil)]
    long_x = sx >= sy
    length = sx if long_x else sy
    width = sy if long_x else sx
    rnd = random.Random(seed)
    if detail == 0:
        leaf = make_material(lambda: noisy_material("veg_leaf_hedge", (0.035, 0.170, 0.030), (0.085, 0.290, 0.050), scale=30.0, rough=0.85, ramp=(0.40, 0.60)), "veg_leaf")
        n = max(2, int(round(length / 0.9)))
        for i in range(n):
            t = (i + 0.5) / n - 0.5
            px, py = (cx + t * sx, cy) if long_x else (cx, cy + t * sy)
            w = (sx / n * 0.75, sy * 0.55) if long_x else (sx * 0.55, sy / n * 0.75)
            obs.append(_blob("veg_hedge", px, py, z0 + h * 0.5, max(w[0], 0.3), max(w[1], 0.3), h * 0.55, leaf, seed + i, jitter=0.10, sub=2))
        return obs
    step = {1: 0.7, 2: 0.42, 3: 0.36}[detail]
    n = max(3, int(round(length / step)))
    rows = {1: 1, 2: 2, 3: 3}[detail]
    for row in range(rows):  # 帯の幅の方向にも房を並べる（奥と手前で高さと明るさを変える）
        off = 0.0 if rows == 1 else (row / (rows - 1) - 0.5) * width * 0.7
        for i in range(n):
            t = (i + rnd.uniform(0.2, 0.8)) / n - 0.5
            p = t * length
            hh = h * rnd.uniform(0.75, 1.1)
            rad = step * rnd.uniform(0.55, 0.85)
            lat = off + rnd.uniform(-0.08, 0.08)
            px, py = (cx + p, cy + lat) if long_x else (cx + lat, cy + p)
            top = rnd.random()
            for lvl in range(2 if detail >= 2 else 1):  # 下の暗い房と、上の明るい房
                zc = z0 + hh * (0.32 if lvl == 0 else 0.68)
                shade = (-0.55 if lvl == 0 else 0.45) + rnd.uniform(-0.3, 0.3) + (0.15 if row == rows - 1 else 0.0)
                col = _clump_color(rnd, shade) if detail >= 1 else "mid"
                obs.append(_blob("veg_hedge", px, py, zc, rad, rad, hh * (0.40 if lvl == 0 else 0.34),
                                 _leaf_mat(f"hg_{col}", _HEDGE[col]), seed + i * 7 + row * 311 + lvl, jitter=0.2, sub=1))
    return obs


def shadow_parts(cx, cy, z0, rx, ry, dx=1.0, dy=0.0):
    """地面の影の楕円（面。作り方は pak128 の木の影と同じ向き＝画面の右下。dx・dy は木の根元からのずれ）"""
    verts, faces = [], []
    n = 20
    verts.append(Vector((cx + dx, cy + dy, z0 + 0.02)))
    for i in range(n):
        a = 2 * math.pi * i / n
        verts.append(Vector((cx + dx + rx * math.cos(a), cy + dy + ry * math.sin(a), z0 + 0.02)))
    for i in range(n):
        faces.append((0, 1 + i, 1 + (i + 1) % n))
    return [mesh_object("veg_shadow", verts, faces, _shadow_mat())]


# 影の色: 暗い 1 色で描き、材質の special="shadow" のマスクで make_sheet が黒の半透明（既定）などに置き換える（cells.py の SHADOW_STYLE。#693）。置き換えない見本（solid）は、この色のまま
SHADOW_RGB = (0.016, 0.019, 0.017)


def _shadow_mat():
    return make_material(("veg_shadow", SHADOW_RGB, 1.0, 0.0, 0.0, SHADOW_MASK), "veg_shadow")


def shadow_strip(cx, cy, z0, sx, sy):
    """生け垣の影: 帯と同じ大きさの平らな箱（地面の上 0.02）。置く位置は呼ぶ側が影のずれの分だけ動かす"""
    return [mesh_object("veg_shadow", *box(cx, cy, z0 + 0.02, sx, sy, 0.04), _shadow_mat())]


# ---------------------------------------------------------------- 中央分離帯の植栽（形だけを返す版。road_parts の Part の shape が使う。#693）
# 道路の部品は (頂点, 面) を返す。材質ごとに別の部品にするので、材質の名前（タグ）ごとに形をまとめて作り、同じ経路・向きの間は使い回す。
# 房の置き方は経路に沿った番号で決める（タイル 1 枚の分の周期 PLANTER_PERIOD_HEDGE 個・PLANTER_TREE_SEEDS 本で同じ並びに戻る）ので、
# 隣のタイルの同じ位置の房と形が合い、タイルの辺で切った断面がつながる
PLANTER_STEP = 0.40        # 生け垣の房の間隔
PLANTER_HEDGE_W = 0.70     # 生け垣の帯の幅（縁石の帯 MEDIAN_W と同じ程度。タイルの端の少し内側に収める）
PLANTER_HEDGE_H = 0.62
PLANTER_TREE_PITCH = 5.0   # 街路樹の間隔（タイル 1 枚に 2 本。タイルの中心から ±2.5 に立てて、樹冠をタイルの中に収める）
PLANTER_TREE_SCALE = 1.25  # 街路樹の大きさ（歩道のものより小さく、樹冠がタイルの外へ出すぎない）
PLANTER_TREE_LEAN = 1.3    # 幹は帯の上、樹冠は道の側へこれだけ寄せる（樹冠をタイルの中に収める。切り抜きはしない）
PLANTER_SHADOW = (0.9, -0.7)  # 影のずれ（ワールドの x・y。画面で真下）
PLANTER_PERIOD_HEDGE = 25
PLANTER_TREE_SEEDS = 2

_ICO = []


def _unit_ico():
    """半径 1 の正二十面体を 1 回細分した形（房の元の形）。1 回だけ作る"""
    if not _ICO:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        bm.verts.index_update()
        _ICO.append(([tuple(v.co) for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces]))
        bm.free()
    return _ICO[0]


def _blob_geo(cx, cy, cz, rx, ry, rz, seed, jitter=0.18):
    """房の形（頂点, 面）。_blob と同じく頂点を少しゆらす"""
    rnd = random.Random(seed)
    verts0, faces = _unit_ico()
    verts = []
    for x, y, z in verts0:
        j = 1.0 + rnd.uniform(-jitter, jitter)
        verts.append(Vector((cx + x * rx * j, cy + y * ry * j, cz + z * rz * j)))
    return verts, [tuple(f) for f in faces]


def _disc_geo(cx, cy, z0, z1, rx, ry, n=16):
    """平たい楕円の柱（影）。上と下を 1 枚の面で塞ぐ"""
    ring = [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]
    verts = [Vector((x, y, z0)) for x, y in ring] + [Vector((x, y, z1)) for x, y in ring]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return verts, faces


PLANTER_TAGS = ("soil", "shadow", "bark", "hg_light", "hg_mid", "hg_dark", "hg_yellow",
                "rd_core", "rd_dark", "rd_mid", "rd_light", "rd_yellow")


def planter_material(tag):
    """植栽の材質（make_material に渡す、材質を返す関数）"""
    if tag == "soil":
        return lambda: make_material(_M_SOIL, "veg_soil")
    if tag == "shadow":
        return lambda: make_material(("veg_shadow", SHADOW_RGB, 1.0, 0.0, 0.0, SHADOW_MASK), "veg_shadow")
    if tag == "bark":
        return lambda: make_material(lambda: noisy_material("veg_bark", (0.030, 0.022, 0.016), (0.20, 0.17, 0.14), scale=60.0, rough=0.95,
                                                             ramp=(0.35, 0.65)), "veg_bark")
    pre, col = tag.split("_")
    return lambda: _leaf_mat(tag, (_HEDGE if pre == "hg" else _LEAF)[col])


_PLANTER_CACHE = {}
HALF_TILE = 5.0


def _in_band(x, y, path, half):
    """点 (x, y) が、折れ線 path に沿う幅 2 * half の帯の中か（上から見て。帯の端は経路の端で平ら。corridor の削りの型と同じ形）"""
    for a, b in zip(path, path[1:]):
        dx, dy = b.x - a.x, b.y - a.y
        L2 = dx * dx + dy * dy
        if L2 < 1e-12:
            continue
        u = ((x - a.x) * dx + (y - a.y) * dy) / L2
        if -0.001 <= u <= 1.001 and abs((x - a.x) * dy - (y - a.y) * dx) / math.sqrt(L2) < half:
            return True
    return False


def _usable(x, y, margin=0.0):
    """この位置に置いてよいか: タイルの中で、ほかの経路の通り道（core.AVOID。分岐・十字）の外。切り抜き・削りの boolean を使わないので、置く側で避ける"""
    if abs(x) > HALF_TILE + margin or abs(y) > HALF_TILE + margin:
        return False
    return not any(_in_band(x, y, path, half - margin) for path, half in AVOID)


def planter_geo(path, s, k, rows=2, period=None):
    """経路 path に沿う植栽の形を、材質のタグ → (頂点, 面) で返す。s は帯の側（-1 左・1 右）、k は斜めの横幅の倍率。
    帯の中心は縁石の帯と同じ（経路から MEDIAN_U + MEDIAN_W / 2）。同じ経路・向きなら前の結果を使い回す。
    boolean で切らない部品（Part.solid）なので、タイルの外・ほかの経路の通り道に入る房・箱は作らない。
    rows は生け垣の列の数、period はタイル 1 辺（10）あたりの房の数（房の間隔は 10 / period。無ければ PLANTER_STEP・PLANTER_PERIOD_HEDGE）。
    既定（2 列・25）が今までの絵。3 列は歩道の生け垣の段階 3 と同じ並べ方で、列を生け垣の帯の幅の ±0.35 に置く（AMI #875 の 4rows3。周期 28）"""
    from .road_parts import MEDIAN_U, MEDIAN_W
    key = (tuple((round(p.x, 4), round(p.y, 4)) for p in path), s, round(k, 4),
           tuple((tuple((round(q.x, 3), round(q.y, 3)) for q in pp), round(h, 3)) for pp, h in AVOID), DEAD_END[0], rows, period)
    if key in _PLANTER_CACHE:
        return _PLANTER_CACHE[key]
    if period is None:
        step, period = PLANTER_STEP, PLANTER_PERIOD_HEDGE
    else:
        step = HALF_TILE * 2 / period  # タイル 1 辺に period 個（隣のタイルと並びがそろう）
    uc = s * (MEDIAN_U + MEDIAN_W / 2) * k
    out = {t: [] for t in PLANTER_TAGS}
    hw = PLANTER_HEDGE_W / 2
    dx, dy = PLANTER_SHADOW
    h = PLANTER_HEDGE_H

    def normal(ang):
        return Vector((math.sin(ang), -math.cos(ang), 0))

    # 土の帯と、その影（短い箱を並べる。影は根元から画面の真下へずらす）と、生け垣
    for i, (p, ang) in enumerate(along(path, step, step / 2)):
        n = normal(ang)
        c = Vector((p.x, p.y, 0)) + n * uc
        # 影は、ずらした先がタイルの中なら置く（隣のタイルの帯の影が、辺を越えてこのタイルへ落ちる分も、このタイルで作る）
        if _usable(c.x + dx, c.y + dy):
            out["shadow"].append(box(c.x + dx, c.y + dy, 0.03, step + 0.02, PLANTER_HEDGE_W * 1.1, 0.04, rot=ang))
        if not _usable(c.x, c.y):
            continue
        out["soil"].append(box(c.x, c.y, 0.04, step + 0.02, PLANTER_HEDGE_W, 0.08, rot=ang))
        for row in range(rows):  # rows 列 × 下の暗い房と上の明るい房
            rnd = random.Random(1000 + (i % period) * 7 + row)
            if rows == 2:
                off = (row - 0.5) * hw * 0.8
            else:
                off = (row / (rows - 1) - 0.5) * (PLANTER_HEDGE_W * 0.7)
            lat = uc + off + rnd.uniform(-0.05, 0.05)
            hh = h * rnd.uniform(0.75, 1.1)
            rad = step * rnd.uniform(0.62, 0.85)
            cc = Vector((p.x, p.y, 0)) + n * lat
            for lvl in range(2):
                shade = (-0.55 if lvl == 0 else 0.45) + rnd.uniform(-0.3, 0.3) + (0.15 if row == rows - 1 else 0.0)
                col = _clump_color(rnd, shade)
                col = "dark" if col == "core" else col
                out[f"hg_{col}"].append(_blob_geo(cc.x, cc.y, hh * (0.32 if lvl == 0 else 0.68), rad, rad, hh * (0.40 if lvl == 0 else 0.34),
                                                  rnd.randrange(1 << 30)))

    # 街路樹（丸い広葉樹。幹は帯の上、樹冠は道の側へ寄せる）。タイルの中心から ±2.5 に立てる（経路の始点は中心から -(TILE/2 + PATH_EXT)）
    # 壁の端のタイル（隣に同じ壁が無い）には木を立てない（生け垣だけ）。端は交差点の手前・分岐の手前で、木の樹冠が横断歩道・停止線・矢印に被る（#693）
    sc = PLANTER_TREE_SCALE
    first = (HALF_TILE + 1.5) - PLANTER_TREE_PITCH / 2  # 経路の始点から最初の木まで（始点が -6.5 のとき -2.5 になる）
    for j, (p, ang) in enumerate([] if DEAD_END[0] else along(path, PLANTER_TREE_PITCH, first)):
        n = normal(ang)
        base = Vector((p.x, p.y, 0)) + n * uc
        top = base - n * (s * PLANTER_TREE_LEAN * k)  # 樹冠の中心（道の側へ。s=1 の帯は経路の +n 側にあるので -n へ）
        if not (_usable(base.x, base.y) and _usable(top.x, top.y)):
            continue
        seed = j % PLANTER_TREE_SEEDS
        th = 1.5 * sc
        out["bark"].append(box(base.x, base.y, 0.3 * sc, 0.46 * sc, 0.46 * sc, 0.6 * sc, rot=ang))
        out["bark"].append(box(base.x, base.y, th / 2 + 0.3 * sc, 0.30 * sc, 0.30 * sc, th, rot=ang))
        zc = th + 0.55 * sc
        rx, ry, rz = 1.15 * sc, 1.15 * sc, 0.95 * sc
        rnd = random.Random(7 + seed)
        out["rd_core"].append(_blob_geo(top.x, top.y, zc, rx * 0.8, ry * 0.8, rz * 0.8, 7 + seed, jitter=0.12))
        for q in range(40):
            u = rnd.uniform(-0.8, 1.0)
            th2 = rnd.uniform(0, 2 * math.pi)
            ss = math.sqrt(max(0.0, 1 - u * u))
            r = rnd.uniform(0.62, 1.0)
            px, py, pz = ss * math.cos(th2) * rx * r, ss * math.sin(th2) * ry * r, u * rz * r
            shade = max(-1.0, min(1.0, u * 0.75 - (px / rx) * 0.35 + (py / ry) * 0.2)) * (0.6 + 0.4 * r)
            col = _clump_color(rnd, shade)
            rad = rnd.uniform(0.34, 0.52) * sc
            out[f"rd_{col}"].append(_blob_geo(top.x + px, top.y + py, zc + pz, rad, rad, rad * 0.85, rnd.randrange(1 << 30)))
        for q in range(14):  # 縁からはみ出す小さな葉の房
            th2 = rnd.uniform(0, 2 * math.pi)
            u = rnd.uniform(-0.7, 0.9)
            ss = math.sqrt(1 - u * u)
            col = _clump_color(rnd, u * 0.7)
            rad = rnd.uniform(0.16, 0.26) * sc
            out[f"rd_{col}"].append(_blob_geo(top.x + ss * math.cos(th2) * 1.3 * sc, top.y + ss * math.sin(th2) * 1.3 * sc, zc + u * 1.05 * sc,
                                              rad, rad, rad, rnd.randrange(1 << 30), jitter=0.2))
        out["shadow"].append(_disc_geo(base.x + dx * 1.3, base.y + dy * 1.3, 0.01, 0.05, 1.3 * sc, 0.9 * sc))
    res = {t: merge(g) for t, g in out.items() if g}
    _PLANTER_CACHE.clear()
    _PLANTER_CACHE[key] = res
    return res
