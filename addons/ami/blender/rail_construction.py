"""造成中の線路（ami_rail_construction。#2142）の描き分け。まくらぎもレールも無い砕石の路盤で、完成した線路を上に引いて敷き替える。

断面は、土の台形（body）の上に均した砕石の板（deck）を載せ、のり面と裾に土くれと小石（clods）を散らす。裾の半幅と上面の高さは在来線の道床と同じで、
render.py が profile() に渡す。シートの並び・近い斜め・分岐は線路の部品の仕組み（track_sheet）のまま。

- 縁の揺れは、タイルの辺で 0 になる折れ線（隣の升とつながる）。斜めは揺れを DIAG_ROUGH 倍に抑える（縦向きの斜めは縁が画素の列に沿うので、
  小さな揺れでも 1 画素おきの歯に見えた）
- 行き止まりは、左右で半径の違う丸みを付けた斜面で終わらせ、裾に土くれをこぼす（同じ幅のまま終わると、切り落とした板に見えた）
- 雪の模様は、タイルの 1 辺を周期にしたノイズ（tiled_concrete_material）から作る（世界座標のノイズは周期が無く、升の境で切れた）。
  上面は砕石の灰がのぞく薄い雪、のり面は土の茶を多く残す
"""
import math
import random

import sheetlib as R

V = R.Vector
TOP, DECK_TOP = 1.42, 1.16     # 台形の肩の半幅、砕石の板の半幅（間に土の縁が出る）
DECK_DZ = 0.012                # 板の上面を肩より上げる量
BODY_ROUGH, DECK_ROUGH = 0.26, 0.15  # 裾・板の縁の揺れの幅
DIAG_ROUGH = 0.2               # 斜めの揺れの倍率
FAR_TUCK = 0.2                 # 画面で横向きの斜めの、奥の裾を引く量
END_IN, END_RUN = 0.45, 0.55   # 行き止まりの端の引き（タイルの辺から）、端の斜面の長さ
END_ROUND = (0.95, 1.35)       # 行き止まりの角の丸みの半径の範囲（左右で別に決める）


# ---------------------------------------------------------------- 形
def _rng(path, tag):
    """経路の向きと場所で決まる乱数（同じ経路なら、夏・雪・坂で同じ形）"""
    d = (path[-1] - path[0]).normalized()
    m = (path[0] + path[-1]) / 2
    off = m.x * d.y - m.y * d.x
    return random.Random(f"2142 {tag} {d.x:.2f} {d.y:.2f} {off:.1f}")


def _wobble(rng, span, lo=0.22, hi=0.8):
    """タイルの辺（0 と span）で 0 になる、間隔の不ぞろいな折れ線の揺れ（-1〜1）"""
    ks = [(0.0, 0.0)]
    s = rng.uniform(lo, hi)
    while s < span - lo:
        ks.append((s, rng.uniform(-1, 1)))
        s += rng.uniform(lo, hi)
    ks.append((span, 0.0))

    def f(s):
        s %= span
        for (a, x), (b, y) in zip(ks[:-1], ks[1:]):
            if s <= b:
                return x + (y - x) * (s - a) / (b - a)
        return 0.0
    return f


def _corner(e, r):
    """端から e の所で、半径 r の丸い角が縁から引っ込む量"""
    return r - math.sqrt(r * r - (r - e) ** 2) if 0 <= e < r else (r if e < 0 else 0.0)


class _Line:
    """2 点の経路。s は始点からの長さ。行き止まりの端はタイルの辺の手前まで延ばす"""

    def __init__(self, path, near_sides):
        a, b = path[0], path[-1]
        self.path = path
        self.d = d = (b - a).normalized()
        self.ends = [R._inner(a), R._inner(b)]
        if self.ends[0] and not self.ends[1]:   # 行き止まり（経路は東西か南北）
            reach = R.TILE / 2 + a.x * d.x + a.y * d.y
            a = a - d * (reach - END_IN)
        self.a, self.len = a, (b - a).length
        self.n = V((d.y, -d.x))
        diag = min(abs(d.x), abs(d.y)) > 1e-3
        self.rough = DIAG_ROUGH if diag else 1.0
        if all(self.ends):
            self.s0, self.span = 0.0, self.len
        else:
            self.span = R.TILE / math.sqrt(2) if diag else R.TILE
            over = max(abs(b.x), abs(b.y)) - R.TILE / 2   # 開いた側の端は辺より外へ延びている
            self.s0 = self.len - over * (math.sqrt(2) if diag else 1) - self.span
        self.sides = {s: w for s, w, _ in near_sides(path)}
        # 画面で横向きの斜めの奥の側: のり面が視線とほぼ平行で、1 画素の点線に見えるので、裾を引いて肩の陰に隠す
        self.far = {s: FAR_TUCK if diag and s * (-d.x - d.y) > 1.2 else 0.0 for s in (1, -1)}
        rng = _rng(path, "end")
        self.round = {s: rng.uniform(*END_ROUND) for s in (1, -1)}

    def steps(self, start=0.0):
        s, out = start, []
        stop = self.len - (start if self.ends[1] else 0.0)
        while s < stop - 0.05:
            out.append(s)
            e = self.end_dist(s) - start
            s += 0.03 if e < 0.2 else 0.07 if e < END_ROUND[1] else 0.13
        return out + [stop]

    def end_dist(self, s):
        return min([s] * self.ends[0] + [self.len - s] * self.ends[1] + [99.0])

    def at(self, s, u, z):
        p = self.a + self.d * s + self.n * u
        return V((p.x, p.y, z))


def _rings(line, ss, prof):
    rings = [[line.at(s, u, z) for u, z in prof(s)] for s in ss]
    k = len(rings[0])
    faces = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j)
             for i in range(len(rings) - 1) for j in range(k)]
    last = (len(rings) - 1) * k
    return [v for r in rings for v in r], faces + [tuple(reversed(range(k))), tuple(last + j for j in range(k))]


def _body(ln, k, foot, h):
    """土の台形。裾とのり面の中ほどを不ぞろいに揺らす"""
    rng = _rng(ln.path, "body")
    fo = {s: _wobble(rng, ln.span) for s in (1, -1)}
    mi = {s: _wobble(rng, ln.span, 0.15, 0.5) for s in (1, -1)}
    rough = BODY_ROUGH * ln.rough

    def prof(s):
        e = ln.end_dist(s)
        rise = min(1.0, max(0.03, e / END_RUN))
        t = s - ln.s0
        half = {}
        for sd in (1, -1):
            w = ln.sides[sd] - _corner(e, ln.round[sd])
            f = foot + w - 0.03 - ln.far[sd] + rough * (fo[sd](t) * 0.9 - 0.25)
            top = foot + w - (foot - TOP) * rise
            m = (top + foot + w - ln.far[sd]) / 2 + rough * 0.6 * mi[sd](t)
            half[sd] = [(sd * f * k, 0.0), (sd * m * k, h * rise * (0.52 + 0.20 * ln.rough * mi[sd](t + 1.7))), (sd * top * k, h * rise)]
        return [half[-1][0], half[1][0], half[1][1], half[1][2], half[-1][2], half[-1][1]]
    return _rings(ln, ln.steps(), prof)


def _deck(ln, k, foot, h):
    """均した砕石の上面の板。縁を不ぞろいにする"""
    rng = _rng(ln.path, "deck")
    ed = {s: _wobble(rng, ln.span, 0.18, 0.6) for s in (1, -1)}

    def prof(s):
        e = ln.end_dist(s) - END_RUN
        r, l = ((DECK_TOP + ln.sides[sd] + DECK_ROUGH * ln.rough * ed[sd](s - ln.s0) - _corner(e, 0.85 * ln.round[sd])) * k for sd in (1, -1))
        return [(-l, h - 0.05), (r, h - 0.05), (r, h + DECK_DZ), (-l, h + DECK_DZ)]
    return _rings(ln, ln.steps(END_RUN if any(ln.ends) else 0.0), prof)


def _clods(tag, reach, per_unit=1.5, size=(0.07, 0.16)):
    """のり面と裾の土くれ・小石。上面より低く置くので、分岐ではほかの経路の上面の下に隠れる。reach は肩（0）から裾（1）のどこに置くか"""
    def make(ln, k, foot, h):
        rng = _rng(ln.path, tag)
        geos = []

        def lump(s, u, z, r):
            c, ang = ln.at(s, u, z), rng.uniform(0, 1.5)
            ring = [V((math.cos(ang + i * math.pi / 2.5), math.sin(ang + i * math.pi / 2.5), 0)) * r * rng.uniform(0.7, 1.15) for i in range(5)]
            geos.append(([c + v for v in ring] + [c + V((0, 0, 0.7 * r)), c - V((0, 0, 0.7 * r))],
                         [(i, (i + 1) % 5, 5) for i in range(5)] + [((i + 1) % 5, i, 6) for i in range(5)]))
        for sd in (1, -1):
            s = ln.s0 + rng.uniform(0.2, 0.9)
            while s < ln.s0 + ln.span - 0.2:
                r = rng.uniform(*size)
                f = rng.uniform(*reach) * (1.0 if ln.rough == 1.0 else 0.5)   # 斜めは裾の線から出さない
                if ln.end_dist(s) > END_ROUND[1] and not ln.far[sd]:
                    lump(s, sd * (TOP + ln.sides[sd] + (foot - TOP) * f) * k, min(max(0.02, h * (1 - f)), h - 0.75 * r), r)
                # 間隔は不ぞろい（固まりと空きを作る）
                s += rng.uniform(0.10, 0.28) if rng.random() < 0.45 else rng.uniform(0.5, 1.9) / per_unit
        for i in (0, 1):   # 行き止まりの裾にこぼれた土くれ
            for _ in range(3 if ln.ends[i] else 0):
                e = rng.uniform(-0.08, 0.2)
                lump(ln.len - e if i else e, rng.uniform(-0.95, 0.95), 0.03, rng.uniform(*size))
        return R.merge(geos) if geos else None
    return make


# ---------------------------------------------------------------- 材質
def _tiled(name, rgb, **kw):
    return lambda: R.tiled_concrete_material("ami_2142_" + name, rgb, **kw)


def _patchy(name, low, high, ramp, scale, stain, amp, grain):
    """大きなむら（scale の細かさ）で 2 色に分かれ、境が粒（grain）で崩れる材質。むらの濃い所が low、残りが high。
    灰色のむらを tiled_concrete_material で作り、明るさ（むらの無い所が 0.5）を ramp の位置で 2 色に置き換える"""
    def make():
        full = "ami_2142_" + name
        if full in R.bpy.data.materials:
            return R.bpy.data.materials[full]
        m = R.tiled_concrete_material(full, (0.5, 0.5, 0.5), amp=amp, grain=grain, stain=stain, stain_scale=scale, rough=0.95)
        nt = m.node_tree
        base = nt.nodes["Principled BSDF"].inputs["Base Color"]
        node = nt.nodes.new("ShaderNodeValToRGB")
        for el, pos, rgb in zip(node.color_ramp.elements, ramp, (low, high)):
            el.position, el.color = pos, (*rgb, 1)
        nt.links.new(base.links[0].from_socket, node.inputs["Fac"])
        nt.links.new(node.outputs["Color"], base)
        return m
    return make


SKIN = {"ballast": _tiled("g_slope", (0.38, 0.205, 0.10), amp=0.42, grain=6.0, stain=0.15, stain_scale=1.3, rough=0.95),
        "deck": _tiled("g_top", (0.385, 0.345, 0.275), amp=0.62, grain=10.0, stain=0.14, stain_scale=1.5, rough=0.95),
        "clod_dark": _tiled("g_clod", (0.27, 0.14, 0.07), amp=0.2, grain=5.0),
        "clod_light": _tiled("g_stone", (0.45, 0.39, 0.31), amp=0.2, grain=5.0)}
# 雪: 色の差を小さくし、2 色の間をなだらかにする（はっきり分けると、升ごとに同じ形の染みが並び、縁の線も升ごとに切れて見えた）
SNOW_SKIN = {"ballast": _patchy("g_slope_snow", (0.64, 0.55, 0.49), (0.40, 0.235, 0.135), ramp=(0.29, 0.44), scale=0.75, stain=0.43, amp=0.18, grain=6.0),
             "deck": _patchy("g_top_snow", (0.45, 0.415, 0.35), (0.82, 0.82, 0.87), ramp=(0.25, 0.62), scale=0.7, stain=0.28, amp=0.42, grain=10.0),
             "clod_dark": _tiled("g_clod_snow", (0.31, 0.19, 0.115), amp=0.2, grain=5.0),
             "clod_light": _tiled("g_stone_snow", (0.60, 0.51, 0.45), amp=0.05, grain=5.0)}


def profile(base, sheet, foot, top_z, cut_branch, near_sides):
    """TRACK_PROFILES に入れる描き分け。base は在来線の描き分け（基準面と、斜め・分岐の扱いを継ぐ）、foot・top_z は道床の裾の半幅と上面の高さ、
    cut_branch・near_sides は render.py の、分岐の枝を本線の辺で止める関数と手前の側を広げる量"""
    def shaped(make):
        return lambda path, k: make(_Line(cut_branch(path), near_sides), k, foot, top_z)
    part = lambda name, rgb, make, **kw: R.Part(name, "bed", "bed", (name, rgb), shaped(make), **kw)
    parts = (part("ballast", (0.3, 0.2, 0.1), _body), part("deck", (0.5, 0.4, 0.3), _deck),
             part("clod_dark", (0.2, 0.1, 0.1), _clods("dark", (0.2, 0.88)), solid=True),
             part("clod_light", (0.5, 0.3, 0.2), _clods("light", (0.0, 0.85)), solid=True))
    # 分岐の絵でも走行面の経路で作られるように、部品をすべて bed_fills に入れる。すき間を埋めるのは上面の板だけで、ほかは道床の下に隠す
    fills = dict({p.name: (0.1, 0.0002, 0.0006) for p in parts}, deck=(DECK_TOP - 0.06, top_z - 0.05, top_z + DECK_DZ))
    return dict({k: v for k, v in base.items() if k not in ("replace", "parts")}, sheet=sheet, groups=("body",), track_parts=parts,
                bed_fills=fills, skin=SKIN, snow_skin=SNOW_SKIN, label="20")
