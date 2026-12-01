"""精細化のラウンド（#373）の、第 6 弾の物（狭軌・リニア・ラウンドアバウト・盛土の建物）と、溜めてあったモノレールの細部の描き分け。
blender/round.py が AMI_FAMILY=wave6 のときに読む。

土台は今の本番。このプロセスの中でだけ、描き分けの辞書（R.TRACK_PROFILES の 1 つずつ）・部品・材質・形を作る関数を差し替える。
名前ごとの葉の中身と判断は docs/records/2026-12-02_ami-wave6-refine-round1.md。
ROUND_SETTINGS: ラウンドの鍵 → 葉の名前の組（LEAVES の鍵）。
"""
import dataclasses
import math
import sys

LEAVES = {}


def leaf(f):
    LEAVES[f.__name__] = f
    return f


def _mod(name):
    """sheetlib のモジュール（import sheetlib.x は同じ名前の関数を返すことがあるので sys.modules から引く）"""
    __import__("sheetlib." + name)
    return sys.modules["sheetlib." + name]


def _profs(R, *heads):
    return [p for p in R.TRACK_PROFILES.values() if str(p.get("sheet", "")).startswith(heads)]


def _add(R, heads, *parts, after=True):
    for p in _profs(R, *heads):
        p["track_parts"] = tuple(p["track_parts"]) + parts if after else parts + tuple(p["track_parts"])


def _swap(R, heads, name, **kw):
    for p in _profs(R, *heads):
        p["track_parts"] = tuple(dataclasses.replace(q, **kw) if q.name == name else q for q in p["track_parts"])


def _skin(R, heads, **mats):
    for p in _profs(R, *heads):
        p["skin"] = dict(p.get("skin", {}), **mats)


def _matskin(R, heads, **mats):
    for p in _profs(R, *heads):
        p["mat_skin"] = dict(p.get("mat_skin", {}), **mats)


def _snow(R, heads, **mats):
    for p in _profs(R, *heads):
        p["snow_skin"] = dict(p.get("snow_skin", {}), **mats)


def _strips(R, spans, z0, z1, edge=True):
    """経路の両側の帯（spans は (内, 外) の組）"""
    def shape(path, k):
        return R.merge([R.sweep(path, [(s * a * k, z0), (s * b * k, z0), (s * b * k, z1), (s * a * k, z1)][::s])
                        for a, b in spans for s in (1, -1)])
    return _edge(shape) if edge else shape


def _edge(shape):
    return _mod("track_parts").to_edge_shape(shape)


def _bands(make, name, stops):
    """材質 make() の色に、高さ（Object の z）で決まる倍率を掛ける。stops は (高さの下限, 倍率) の昇順"""
    import bpy

    def build():
        m = make().copy()
        m.name = name
        nt = m.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        src = bsdf.inputs["Base Color"].links[0].from_socket
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
        lo, hi = stops[0][0], stops[-1][0] + 1.0
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = lo, hi
        nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
        cr = nt.nodes.new("ShaderNodeValToRGB")
        cr.color_ramp.interpolation = "CONSTANT"
        el = cr.color_ramp.elements
        while len(el) < len(stops):
            el.new(0.5)
        for e, (z, f) in zip(el, stops):
            e.position = (z - lo) / (hi - lo)
            e.color = (f, f, f, 1)
        nt.links.new(mr.outputs["Result"], cr.inputs["Fac"])
        mix = nt.nodes.new("ShaderNodeVectorMath")
        mix.operation = "MULTIPLY"
        nt.links.new(src, mix.inputs[0])
        nt.links.new(cr.outputs["Color"], mix.inputs[1])
        nt.links.new(mix.outputs[0], bsdf.inputs["Base Color"])
        return m
    cache = {}

    def get():
        if name not in bpy.data.materials:
            cache["m"] = build()
        return bpy.data.materials[name]
    return get


GW = ("ami_maglev_guideway",)
TU = ("ami_maglev_tube_back", "ami_maglev_tube_center", "ami_maglev_tube_front", "ami_maglev_tube_single", "ami_maglev_tube_elev", "ami_maglev_tube_tunnel")
BM = ("ami_maglev_beam",)
SURF = dict(amp=0.12, grain=2.5, stain=0.15, stain_scale=0.35)


# ---------------------------------------------------------------- 超電導
@leaf
def g_bed(R, render):
    """床を暗くし、溝の両脇に明るい桁の帯を置く（iss の床と桁の 2 色の分け方）"""
    _swap(R, GW, "mag_floor", material=lambda: R.tiled_concrete_material("w6_floor", (0.50, 0.50, 0.485), **SURF))
    _add(R, GW, R.Part("mag_bedstrip", "bed", "bed", lambda: R.tiled_concrete_material("w6_bed", (0.66, 0.65, 0.62), 0.06, 3.0),
                       _strips(R, ((0.63, 1.45),), 0.06, 0.12)))
    _snow(R, GW, mag_bedstrip=("w6_snow_bed", (0.94, 0.95, 0.98), 0.9))


@leaf
def g_tire(R, render):
    """溝に、低速で走る車輪の跡（暗い帯 2 本）"""
    _add(R, GW, R.Part("mag_tire", "bed", "bed", ("w6_tire", (0.27, 0.27, 0.27), 0.9), _strips(R, ((0.22, 0.46),), 0.06, 0.068)))
    _snow(R, GW, mag_tire=("w6_snow_tire", (0.62, 0.65, 0.70), 0.9))


def _wall(R, name, stops=None, joint=None, grime=0.0, rgb=(0.60, 0.60, 0.58)):
    base = lambda: R.tiled_concrete_material(name + "_b", rgb, joint=joint, grime=grime, grime_z=(0.0, 1.0), **SURF)
    return _bands(base, name, stops) if stops else base


@leaf
def g_panel(R, render):
    """防音壁の板の継ぎ目（1.25 おきの縦の線。iss の壁の枠）と、笠木（上の帯を明るく、その下を暗く）"""
    _matskin(R, GW, wall=_wall(R, "w6_gwall", ((-1.0, 1.0), (1.48, 0.80), (1.62, 1.10)), (2.5, 0.16, 0.80)))


@leaf
def g_joint(R, render):
    _matskin(R, GW, wall=_wall(R, "w6_gwallj", None, (2.5, 0.16, 0.80)))


@leaf
def g_coping(R, render):
    """防音壁の笠木だけ"""
    _matskin(R, GW, wall=_wall(R, "w6_gwallc", ((-1.0, 1.0), (1.48, 0.80), (1.62, 1.10))))


@leaf
def g_grime(R, render):
    """防音壁の裾の汚れ（笠木と合わせて掛ける）"""
    _matskin(R, GW, wall=_wall(R, "w6_gwallg", ((-1.0, 1.0), (1.48, 0.80), (1.62, 1.10)), None, 0.30))


def _coils(R, pitch, length):
    MP = _mod("maglev_parts")

    def mk(near):
        def shape(path, k):
            z = MP.MAG_FLOOR_T + sum(MP.COIL_Z) / 2
            h = MP.COIL_Z[1] - MP.COIL_Z[0]
            geo = []
            for g in MP._sides(path, near):
                for p, a in R.along(path, pitch, (R.PATH_EXT % pitch)):
                    n = (math.sin(a), -math.cos(a))
                    u = g * (MP.GUIDE_IN - 0.02) * k
                    geo.append(R.box(p.x + n[0] * u, p.y + n[1] * u, z, length, 0.05, h, rot=a))
            return R.merge(geo) if geo else None
        return shape
    for p in _profs(R, "ami_maglev_guide"):
        if p["sheet"] != "ami_maglev_guide":
            continue
        p["track_parts"] = tuple(dataclasses.replace(q, shape=mk(q.front)) if q.name.startswith("mag_coil") else q for q in p["track_parts"])


@leaf
def u_coil(R, render):
    """コイルを、4px おきの板に分ける（iss のガイドの内側の面の並び）"""
    _coils(R, 10 / 16, 0.40)


@leaf
def u_coil8(R, render):
    """コイルを、8px おきの板に分ける"""
    _coils(R, 10 / 8, 0.95)


@leaf
def u_white(R, render):
    """ガイドの側壁を明るくし（iss の白いガイド）、床と見分ける"""
    for n in ("mag_guide_back", "mag_guide_front"):
        for p in _profs(R, "ami_maglev_guide"):
            p["skin"] = dict(p.get("skin", {}), **{n: lambda: R.tiled_concrete_material("w6_guide", (0.80, 0.80, 0.78), 0.05, 3.0)}) \
                if p["sheet"] == "ami_maglev_guide" else p.get("skin", {})


# ---------------------------------------------------------------- 常電導
@leaf
def b_edge(R, render):
    """桁の上面の両縁に、案内・推進の鋼の帯（約 1.2px。iss の常電導の縁の青灰）"""
    _add(R, BM, R.Part("mag_beam_edge", "rail", "gauge", ("w6_edge", (0.30, 0.33, 0.37), 0.6), _strips(R, ((0.43, 0.60),), 0.421, 0.432, edge=False)))


@leaf
def b_edge2(R, render):
    """b_edge の雪の絵の帯を淡くする（雪の上の暗い 2 本線を避ける）"""
    b_edge(R, render)
    _snow(R, BM, mag_beam_edge=("w6_snow_edge", (0.66, 0.68, 0.72), 0.9))


@leaf
def b_slit(R, render):
    """桁の側面（上の板の下）を暗い鋼にして、T 字の腹との段を見せる"""
    _swap(R, BM, "mag_beam", material=("w6_flange", (0.40, 0.42, 0.45), 0.7))


@leaf
def b_foot(R, render):
    """地上の桁の下に、基礎の台（5 おき。実物の地上の桁は台に載る。iss には無い）"""
    def shape(path, k):
        return R.merge([R.box(p.x, p.y, 0.06, 0.9, 2.3 * k, 0.12, rot=a) for p, a in R.along(path, 5.0, (R.PATH_EXT + 2.5) % 5.0)] or
                       [R.box(99, 99, 0, 0.1, 0.1, 0.1)])
    for p in _profs(R, "ami_maglev_beam"):
        if "elev" not in p["sheet"] and "tunnel" not in p["sheet"]:
            p["track_parts"] = (R.Part("mag_foot", "rail", "gauge", lambda: R.tiled_concrete_material("w6_foot", (0.46, 0.45, 0.42), 0.12, 4.0), shape),) + tuple(p["track_parts"])


@leaf
def b_joint(R, render):
    """桁の継ぎ目（5 おきの暗い線）"""
    mk = lambda: R.tiled_concrete_material("w6_btop", (0.62, 0.62, 0.60), 0.067, 4.0, joint=(5.0, 0.18, 0.62), tint=(1.04, 1.0, 0.92))
    _swap(R, BM, "mag_beam_top", material=mk)


@leaf
def b_top(R, render):
    """b_joint と b_stain を合わせる"""
    mk = lambda: R.tiled_concrete_material("w6_btopjs", (0.62, 0.62, 0.60), 0.12, 2.5, stain=0.15, joint=(5.0, 0.18, 0.70), tint=(1.04, 1.0, 0.92))
    _swap(R, BM, "mag_beam_top", material=mk)


@leaf
def b_stain(R, render):
    """桁の上面の大きなしみ（線路の基盤と同じ段 2）"""
    mk = lambda: R.tiled_concrete_material("w6_btopst", (0.62, 0.62, 0.60), 0.12, 2.5, stain=0.15, tint=(1.04, 1.0, 0.92))
    _swap(R, BM, "mag_beam_top", material=mk)


# ---------------------------------------------------------------- チューブ式
@leaf
def t_curb(R, render):
    """溝の両脇に低い桁（高さ 0.2）を立て、溝を深く暗くする（marine_express の中央の桁と黒い溝）"""
    _add(R, TU, R.Part("mag_tcurb", "bed", "bed", lambda: R.tiled_concrete_material("w6_tcurb", (0.66, 0.65, 0.62), 0.06, 3.0),
                       _strips(R, ((0.28, 0.95),), 0.06, 0.24)))
    _swap(R, TU, "mag_tgroove", material=("w6_tgroove", (0.12, 0.12, 0.13), 0.9))
    _swap(R, TU, "mag_floor", material=lambda: R.tiled_concrete_material("w6_tfloor", (0.50, 0.50, 0.485), **SURF))
    _snow(R, TU, mag_tcurb=("w6_snow_tcurb", (0.92, 0.94, 0.97), 0.9), mag_tgroove=("w6_snow_tg", (0.42, 0.45, 0.50), 0.9))


@leaf
def t_curb2(R, render):
    """t_curb の雪の溝を淡くする（雪の骨組みの中で線が増えすぎた）"""
    t_curb(R, render)
    _snow(R, TU, mag_tgroove=("w6_snow_tg2", (0.74, 0.77, 0.82), 0.9))


@leaf
def t_groove(R, render):
    """溝だけを広げて暗くする"""
    _swap(R, TU, "mag_tgroove", material=("w6_tgroove2", (0.14, 0.14, 0.15), 0.9))


@leaf
def t_wall(R, render):
    """側壁の裾の汚れと笠木（超電導の壁と同じ）"""
    _matskin(R, TU, wall=_wall(R, "w6_twall", ((-1.0, 1.0), (0.80, 0.82), (0.95, 1.08))))


def _frame(R, mat):
    for p in _profs(R, "ami_maglev_tube_cover"):
        p["track_parts"] = tuple(dataclasses.replace(q, material=mat) for q in p["track_parts"])


@leaf
def t_matte(R, render):
    """骨組みの金属の照り返しをやめる（輪の白飛びの点が並ぶのを抑える）"""
    _frame(R, ("w6_frame", (0.62, 0.65, 0.68), 0.85, 0.0))


@leaf
def t_pitch(R, render):
    """輪の間隔を 5.0 にして太らせる（骨組みのくどさを減らす）"""
    MP = _mod("maglev_parts")
    MP.TUBE_PITCH, MP.TUBE_RING_W, MP.TUBE_RING_T = 5.0, 0.36, 0.26


@leaf
def t_pitch33(R, render):
    """輪の間隔を 10/3 にする"""
    MP = _mod("maglev_parts")
    MP.TUBE_PITCH = 10 / 3


@leaf
def t_foot(R, render):
    """輪の付け根に、床の台（暗い鋼の板）"""
    MP = _mod("maglev_parts")

    def shape(path, k):
        r = math.sqrt(MP.TUBE_R ** 2 - MP.TUBE_ZC ** 2) * k
        geo = []
        for p, a in R.along(path, MP.TUBE_PITCH, MP.TUBE_PITCH / 2):
            for s in (1, -1):
                geo.append(R.box(p.x + s * r * math.sin(a), p.y - s * r * math.cos(a), 0.12, 0.7, 0.6, 0.24, rot=a))
        return R.merge(geo)
    _add(R, ("ami_maglev_tube_cover",), R.Part("mag_tube_foot", "bed", "bed", ("w6_tfoot", (0.25, 0.27, 0.30), 0.8), shape, tall=True))


# ---------------------------------------------------------------- 狭軌の 30
NW = ("ami_narrow_wood",)
NB = ("ami_narrow_ballast",)


def _narrow_mat(R, **mats):
    for p in _profs(R, *NW):
        p["skin"] = dict(p["skin"], **mats)


@leaf
def n_weed(R, render):
    """土の道床に草のまだら（軽便の線路。草と土を大きめのまだらで分ける）"""
    m = lambda: R.noisy_material("w6_weed", (0.30, 0.27, 0.22), (0.17, 0.30, 0.08), scale=14.0, rough=0.95, ramp=(0.52, 0.56))
    _narrow_mat(R, ballast=m)


@leaf
def n_weed2(R, render):
    """草のまだらを少なく、色を土へ寄せる（点々にする）"""
    m = lambda: R.noisy_material("w6_weed2", (0.31, 0.285, 0.235), (0.21, 0.27, 0.12), scale=22.0, rough=0.95, ramp=(0.55, 0.60))
    _narrow_mat(R, ballast=m)


@leaf
def n_sleeper(R, render):
    """木のまくらぎを、日に焼けた明るい茶にして土と見分ける（今は土より少し暗いだけで、すじに見える）"""
    _narrow_mat(R, sleeper=R.track_noise("w6_sl", (0.20, 0.15, 0.10), (0.32, 0.25, 0.18), 5.0))


@leaf
def n_dark(R, render):
    """まくらぎの間の土を明るくして、暗いまくらぎを見せる"""
    _narrow_mat(R, ballast_fill=R.track_noise("w6_fill", (0.36, 0.33, 0.27), (0.48, 0.44, 0.37), render.NARROW_EARTH_GRAIN),
                ballast=R.track_noise("w6_bed2", (0.34, 0.31, 0.255), (0.46, 0.425, 0.36), render.NARROW_EARTH_GRAIN))


@leaf
def n_irr(R, render):
    """まくらぎを不ぞろいにする（長さ ±10%、横のずれ。タイルの 1 辺を周期に決める）"""
    for p in _profs(R, *NW):
        old = p["replace"]["sleeper"]

        def shape(path, k, old=old):
            k *= 1.0
            geo = []
            w, ln, zc, h = 0.24, 1.40, R.SLEEPER_Z, R.SLEEPER_H
            kk = k
            for q, a in R.along(path, render.SLEEPER_PITCH, render.SLEEPER_FIRST):
                i = int(round((q.x + q.y) / render.SLEEPER_PITCH)) % 16
                d = ((i * 7) % 5 - 2) * 0.06
                f = 1.0 + ((i * 11) % 5 - 2) * 0.06
                geo.append(R.box(q.x + d * math.sin(a), q.y - d * math.cos(a), zc, w, ln * f * kk, h, rot=a))
            return R.merge(geo) if geo else None
        p["replace"] = dict(p["replace"], sleeper=dataclasses.replace(old, shape=shape))


@leaf
def n_rust(R, render):
    """レールの頭をさびた鈍い色にする（通りの少ない軽便）"""
    for p in _profs(R, *NW):
        for q in R.track_sheet_parts(p):
            if "head" in q.name:
                p["skin"] = dict(p["skin"], **{q.name: ("w6_head", (0.50, 0.42, 0.36), 0.7)})


@leaf
def n_snow2(R, render):
    """n_snow を淡くする（雪をかぶったまくらぎ）"""
    for p in _profs(R, *NW):
        p["snow_skin"] = dict(p["snow_skin"], sleeper=R.track_noise("w6_slsnow2", (0.60, 0.585, 0.575), (0.74, 0.73, 0.725), 5.0))


@leaf
def n_snow(R, render):
    """30 の雪の絵で、まくらぎを雪から出す（30 と 60 を雪でも見分ける）"""
    for p in _profs(R, *NW):
        p["snow_skin"] = dict(p["snow_skin"], sleeper=R.track_noise("w6_slsnow", (0.42, 0.40, 0.39), (0.62, 0.60, 0.60), 5.0))


# ---------------------------------------------------------------- 景観の補助
@leaf
def r_snow(R, render):
    """ラウンドアバウトの雪の絵: 輪の外の縁を、下の道路の路肩と同じ雪のぼかしで閉じる"""
    M = _mod("marking")
    K = M.marking_kinds
    K.SNOW_KINDS = tuple(K.SNOW_KINDS) + ("roundabout",)
    old_tile, old_emit = M._ra_tile, M._Plan.emit

    def tile(tx, ty):
        draw = old_tile(tx, ty)

        def d(plan, snow=False):
            draw(plan)
            if snow and max(abs(tx), abs(ty)) < 2 and (tx or ty):
                plan.ra_tile = (tx, ty)
        return d

    def emit(self, a, mat, voff=0.0, pave_mat=None, snow_mat=None, slush=None, accent_mat=None, wear_mat=None):
        old_emit(self, a, mat, voff, pave_mat, snow_mat, slush, accent_mat, wear_mat)
        if snow_mat is None or not hasattr(self, "ra_tile"):
            return
        tx, ty = self.ra_tile
        n = len(slush)
        r0, dr = 13.75, 0.17
        layers = [(r0 + dr * i, sm) for i, (_, sm) in enumerate(slush)] + [(r0 + dr * n, snow_mat)]
        box = (((1, 0), 5.0), ((-1, 0), 5.0), ((0, 1), 5.0), ((0, -1), 5.0))
        for li, (r, sm) in enumerate(layers):
            R2 = 16.3
            for i in range(M.MARKING_RA_STEPS):
                ts = [2 * math.pi * (i + j) / M.MARKING_RA_STEPS for j in (0, 1)]
                tm = sum(ts) / 2
                sx, sy = (1 if math.cos(tm) > 0 else -1), (1 if math.sin(tm) > 0 else -1)
                e = M.EDGE_LINE + 0.10 + 0.05 * li   # 腕の路側線のすぐ外まで（腕の路肩の雪は下の道路の絵）
                pts = [(q * math.cos(t) - tx * 10, q * math.sin(t) - ty * 10) for q, t in ((r, ts[0]), (R2, ts[0]), (R2, ts[1]), (r, ts[1]))]
                for nn, c in box + (((-sx, 0), sx * tx * 10 - e), ((0, -sy), sy * ty * 10 - e)):
                    pts = M._clip(pts, nn, c)
                    if len(pts) < 3:
                        break
                if len(pts) >= 3 and abs(M._area(pts)) > 1e-4:
                    M._prism(f"marking_rs{li}_{i}", None, pts, sm, (0.0, 0.0095 + 0.0003 * li))
    M._ra_tile, M._Plan.emit = tile, emit


@leaf
def r_isle(R, render):
    """中心の島を、縁石の輪と芝にする（iss は灰色の円。日本の環状交差点の中央島は縁石と植栽が多い）"""
    M = _mod("marking")
    old = M._ra_tile

    def tile(tx, ty):
        draw = old(tx, ty)

        def d(plan, snow=False):
            if "snow" in draw.__code__.co_varnames[:draw.__code__.co_argcount]:
                draw(plan, snow=snow)
            else:
                draw(plan)
            if (tx, ty) == (0, 0):
                plan.ra_isle = True
                plan.ra_isle_snow = snow
        return d
    old_emit = M._Plan.emit

    def emit(self, a, mat, voff=0.0, pave_mat=None, snow_mat=None, slush=None, accent_mat=None, wear_mat=None):
        old_emit(self, a, mat, voff, pave_mat, snow_mat, slush, accent_mat, wear_mat)
        if getattr(self, "ra_isle", False):
            spec = render.EMBANKMENT_SNOW if self.ra_isle_snow else render.EMBANKMENT_GRASS
            g = R.noisy_material("w6_isle_s" if self.ra_isle_snow else "w6_isle", spec[0], spec[1], scale=spec[2], rough=0.95)
            c = R.make_material(("w6_curb", (0.55, 0.55, 0.53), 0.9), "w6_curb")
            M._prism("marking_isle_c", None, M._ra_circle(3.7), c, (0.0, 0.10))
            M._prism("marking_isle_g", None, M._ra_circle(3.3), g, (0.0, 0.12))
    M._ra_tile, M._Plan.emit = tile, emit


@leaf
def r_wear2(R, render):
    """走行跡を暗く（腕の道路の走行跡に近い強さ）"""
    r_wear(R, render, 0.55)


@leaf
def r_wear(R, render, f=1.0):
    """輪の路面の走行跡（半径 9.0〜9.6・10.6〜11.2 の 2 本の明るい帯。下の道路の走行跡と同じ材質）"""
    M = _mod("marking")
    old = M._ra_shape
    RP = _mod("road_parts")
    lift = render.ROAD_ASPHALT_LIFT["street"] * f

    def shape(plan):
        old(plan)
        for a, b in ((8.75, 9.35), (10.55, 11.15)):
            for i in range(M.MARKING_RA_STEPS):
                t0, t1 = (2 * math.pi * (i + j) / M.MARKING_RA_STEPS for j in (0, 1.02))
                plan.wears.append([(a * math.cos(t0), a * math.sin(t0)), (b * math.cos(t0), b * math.sin(t0)),
                                   (b * math.cos(t1), b * math.sin(t1)), (a * math.cos(t1), a * math.sin(t1))])
    M._ra_shape = shape
    old_tile = M._ra_tile

    def tile(tx, ty):
        inner = old_tile(tx, ty)

        def d(plan, snow=False):
            p = M._Plan()
            shape(p)
            plan.wears += [[(x - tx * 10, y - ty * 10) for x, y in q] for q in p.wears]
            if "snow" in inner.__code__.co_varnames[:inner.__code__.co_argcount]:
                inner(plan, snow=snow)
            else:
                inner(plan)
        return d
    M._ra_tile = tile
    old_sheet = R.marking_sheet
    wear = lambda: R.noisy_material(f"w6_rawear{f}", *(tuple(x * lift for x in c) for c in (RP._WEAR_LO, RP._WEAR_HI)), scale=25.0, rough=0.9,
                                    ramp=(0.40, 0.60))
    R.marking_sheet = lambda n, k, **kw: old_sheet(n, k, **dict(kw, **({"wear": wear} if k == "roundabout" else {})))


def _emb(R):
    return _mod("sheetlib")


@leaf
def e_open(R, render):
    """盛土の建物の、高さ 0 の平らな面を描かない（地面が見える。角の外の三角が別の色の板に見えた）"""
    S = _emb(R)
    old = S._emb_solid

    def solid(h, top, exits=""):
        v, f = old(h, top, exits)
        return v, [q for q in f if not all(v[i].z < 1e-6 for i in q)]  # 底の面も外す（描かない所から底が見えるため）
    S._emb_solid = solid


@leaf
def e_lip(R, render):
    """盛土の建物の面を、隣との境で 0.12 外へ延ばす（境の 1px に側面の暗い色が出ないように。持ち分の外は切られる）"""
    S = _emb(R)
    old = S._emb_solid

    def solid(h, top, exits=""):
        v, f = old(h, top, exits)
        for p in v:
            if p.z > -0.04:
                for ax in ("x", "y"):
                    c = getattr(p, ax)
                    if abs(abs(c) - 5.0) < 1e-6:
                        setattr(p, ax, c + math.copysign(0.12, c))
        return v, f
    S._emb_solid = solid


def _emb_mat(render, grass=None, snow=None):
    if grass:
        render.EMBANKMENT_GRASS = grass
    if snow:
        render.EMBANKMENT_SNOW = snow


@leaf
def e_tone(R, render):
    """芝・雪の色を地面に寄せる: 芝に茶の粒を混ぜ（ゲームの草地は緑と茶の粒）、雪は青みへ寄せる"""
    _emb_mat(render, ((0.16, 0.22, 0.04), (0.10, 0.50, 0.05), 55.0), ((0.86, 0.86, 0.93), (0.95, 0.95, 1.0), 45.0))


@leaf
def e_tone3(R, render):
    """芝は今のまま、雪だけ明るく青みへ（日の当たらない面が灰色に沈むのを軽くする）"""
    _emb_mat(render, None, ((0.95, 0.94, 1.0), (1.0, 1.0, 1.0), 45.0))


@leaf
def e_tone2(R, render):
    """雪の色だけ青みへ寄せる"""
    _emb_mat(render, None, ((0.86, 0.86, 0.95), (0.94, 0.94, 1.0), 30.0))


# ---------------------------------------------------------------- 溜めてあった細部（モノレール）
@leaf
def s_bed(R, render):
    """懸垂式の桁を、跨座式（#375）と同じく斜めの幅 1/√2・余白 0.05 にする"""
    for p in _profs(R, "ami_monorail_suspended"):
        if p["sheet"] == "ami_monorail_suspended_power":
            continue
        p["track_parts"] = tuple(dataclasses.replace(q, width="bed", thin=True) for q in p["track_parts"])
        p["tall_pad"] = R.MONO_TALL_PAD


@leaf
def s_width(R, render):
    """懸垂式の桁の斜めの幅だけ 1/√2 にする（余白は今のまま）"""
    for p in _profs(R, "ami_monorail_suspended"):
        if p["sheet"] != "ami_monorail_suspended_power":
            p["track_parts"] = tuple(dataclasses.replace(q, width="bed") for q in p["track_parts"])


@leaf
def m_shadow2(R, render):
    """m_shadow を細く淡くし、腕の幅より少し狭くする（腕から張り出した段に見えた）"""
    m_shadow(R, render, 0.36, 0.06, (0.34, 0.34, 0.335))


@leaf
def m_shadow(R, render, w=0.55, inset=0.0, rgb=(0.20, 0.20, 0.20)):
    """跨座式の高架の腕の上面に、桁の影の板（桁の側面から 0.55。cells.py を変えずに影を置く）"""
    MO = _mod("monorail_parts")
    for p in _profs(R, "ami_monorail_straddle_elev"):
        z = MO.MONO_BEAM_TOP - MO.MONO_ELEV_BEAM_D + MO.MONO_ARM_EMBED

        def make(paths, z=z, side=p["sheet"].rsplit("_", 1)[1]):
            from mathutils import Vector
            geo = []
            for q, o in MO._supports(paths):
                q, o = Vector((q.x, q.y)), Vector((o.x, o.y))
                t = Vector((-o.y, o.x))
                line = q - o * (MO.MONO_POST / 2) if abs(abs(q.dot(o)) - 5) < 0.01 else q
                for s in (1, -1):
                    front = (t * s).dot(MO._FRONT) > 0
                    if side != "center" and front != (side == "front"):
                        continue
                    c = line + t * (s * (MO.MONO_BEAM_W / 2 + w / 2))
                    geo.append(R.box(c.x, c.y, z + 0.01, w, MO.MONO_POST - inset, 0.02, rot=math.atan2(t.y, t.x)))
            g = R.merge(geo) if geo else None
            return None if g is None else (lambda path, k: g)
        p["cell_fills"] = tuple(p["cell_fills"]) + ((R.Part("mono_shadow", "rail", "gauge", (f"w6_mshadow{w}", rgb, 0.9), None), make),)


G1 = ("g_bed", "g_panel", "u_coil", "u_white", "b_edge", "b_joint", "t_curb", "t_matte", "n_weed2", "n_snow", "r_snow", "r_isle", "r_wear", "e_open",
      "e_lip", "e_tone", "s_bed", "m_shadow")
ROUND_SETTINGS = {"0null": ()}
ROUND_SETTINGS.update({"1" + n.replace("_", ""): (n,) for n in LEAVES})
ROUND_SETTINGS["1"] = G1
ROUND_SETTINGS["2"] = ("g_bed", "g_panel", "u_coil", "u_white", "b_edge", "b_top", "t_curb2", "t_matte", "n_weed2", "n_snow", "r_snow", "r_isle", "r_wear2",
                       "e_open", "e_lip", "e_tone3", "s_bed", "m_shadow")

ROUND_SETTINGS["3"] = ("g_bed", "g_panel", "u_coil", "u_white", "b_edge", "b_top", "t_curb2", "t_matte", "n_snow2", "r_snow", "r_isle", "r_wear2",
                       "e_open", "e_lip", "s_bed", "m_shadow2")

# 4: 3 から、壁と桁の継ぎ目（#83・#78 の決定に関わる）と m_shadow2 を外し、雪の縁を淡くした版（おすすめ）
ROUND_SETTINGS["4"] = ("g_bed", "g_coping", "u_coil", "u_white", "b_edge2", "b_stain", "t_curb2", "t_matte", "n_snow2", "r_snow", "r_isle", "r_wear2",
                       "e_open", "e_lip", "s_bed")


def patch_dat(text, n):
    """ラウンドの pak の dat: 雪の絵を足した物（ラウンドアバウト）の雪の行を、シートの下の 4 行へ向ける"""
    import re
    if "r_snow" not in ROUND_SETTINGS.get(str(n), ()):
        return text
    return re.sub(r"(\]\[1\]=ami_mark_roundabout(?:_round\w+)?\.)(\d)\.", lambda m: f"{m[1]}{int(m[2]) + 4}.", text)


def apply(cfg, n, R, render):
    for name in cfg:
        LEAVES[name](R, render)
