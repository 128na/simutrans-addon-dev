"""下路の橋（#1321 の試し）: 線路の両脇に立つ主構の形と、奥・手前の 2 枚の層。共通の描画の道具 sheetlib の一部。

床・台は bridge_parts の bridge_dress のまま使い、その外側に主構を足す。本番の描き分けからは呼ばれない（blender/refine/trial_bridge.py だけ）。
- 奥の主構は back の絵（床・壁・車両の向こう）、手前の主構と上の横材は front の絵（車両・架線の手前）に描く。
  本体は front を、車両 → way-object → 橋の順に描く（dataobj/objlist.cc の display_obj_fg は並びの後ろから）
- 中間の升は 1 枚の絵のくり返しなので、形は 1 升で閉じる。支点（下の格点・桁の切れ目）は升の中心 = 橋脚の上に置く
- 端の升は、支点（端柱の足元・桁の端）を、坂の面が桁の下端に届く所まで寄せ、地面から立つ台で受ける
座標は bridge_parts と同じ（s は橋に沿う向き、u は横、z は床の上面から。1 単位 = 画面の横 6.4px・縦の高さ 7.84px）。
"""
from dataclasses import dataclass

from . import concrete_parts as C
from .bridge_parts import Girder, _Frame, bridge_dress
from .core import H, TILE, Vector, datum_move

HALF = TILE / 2
END = HALF + 0.08  # 主構を升の境から外へ延ばす長さ。境で止めると、両側の升とも半分しか覆わない画素が抜けて点になった
PX = 1 / 6.4      # 画面の横 1px
SNAP = PX / 2     # 奇数 px の幅の縦の部材を、画素の境にそろえるずらし
OUT, INN = 18 * PX, 16 * PX  # 主構の外と内の面（線路の壁の外の面 2.37 の外）
LOW = -Girder().depth        # 桁の下端


@dataclass(frozen=True)
class Truss:
    """下路トラス（曲弦でない、垂直材つきのワーレン）。上の格点は升の境、下の格点は升の中心"""
    # 上弦材。架線の柱の頭 5.2（catenary_parts の CAT_POLE_TOP）を越える。5.35〜5.85 では、手前の上弦材が画面で
    # トロリ線・ちょう架線（3.0〜3.6）と同じ所に来て、線が全部隠れた（横 2.7 の差が画面の縦 17px に当たる）。6.0 では線が
    # 上弦材の下の縁にくっついた
    top: tuple = (6.3, 6.8)
    chord: float = 0.14         # 下弦材の上端
    post: float = 3 * PX        # 垂直材の幅
    diag: float = 0.62          # 斜材の、橋に沿う向きの幅
    strut: float = 0.46         # 上の横材の幅


@dataclass(frozen=True)
class Plate:
    """下路の鋼桁。1 升 = 1 連で、切れ目は升の中心（橋脚の上）。桁の端は上の角を丸める"""
    top: float = 1.55           # 腹板の上端
    flange: float = 0.27        # 上フランジの厚み（2px）
    gap: float = 0.24           # 切れ目の半分
    radius: float = 0.75        # 端の丸み。1.15 では 1 連ごとの丸みが目立ち、客車の列に見えた
    panels: tuple = (2.5, 5.0, 7.5)  # 補剛材の位置（切れ目から）
    rib: float = 2 * PX         # 補剛材の幅


def _mat(name, rgb, f=1.0):
    return C.surface(name, C.plain(tuple(min(0.95, c * f) for c in rgb)), rough=0.7)


def _bar(a, b, w):
    """(s, z) の a から b への帯。w は橋に沿う向きの幅"""
    return [(a[0] - w / 2, a[1]), (a[0] + w / 2, a[1]), (b[0] + w / 2, b[1]), (b[0] - w / 2, b[1])]


def _clip(ring, lo, hi):
    """多角形を lo <= s <= hi に切る（升の境で止める）"""
    for lim, keep in ((lo, lambda s: s >= lo), (hi, lambda s: s <= hi)):
        out = []
        for p, q in zip(ring, ring[1:] + ring[:1]):
            if keep(p[0]):
                out.append(p)
            if keep(p[0]) != keep(q[0]):
                t = (lim - p[0]) / (q[0] - p[0])
                out.append((lim, p[1] + (q[1] - p[1]) * t))
        ring = out
    return ring


class _Side:
    """1 枚の主構を組む道具。k は u の符号"""

    def __init__(self, f, k, lo=-END, hi=END):
        self.f, self.k, self.lo, self.hi, self.parts = f, k, lo, hi, {}

    def u(self, a=INN, b=OUT):
        return tuple(sorted((self.k * a, self.k * b)))

    def ring(self, mat, ring, a=INN, b=OUT):
        ring = _clip(ring, self.lo, self.hi)
        if len(ring) >= 3:
            self.parts.setdefault(mat, []).append(self.f.slab(ring, self.u(a, b)))

    def rect(self, mat, s, z, a=INN, b=OUT):
        self.ring(mat, [(s[0], z[0]), (s[1], z[0]), (s[1], z[1]), (s[0], z[1])], a, b)

    def done(self):
        for i, (mat, parts) in enumerate(self.parts.items()):
            self.f.add(f"through_{i}", parts, mat)


def _foot(side, stone, s0, ground, deck):
    """端の支点を受ける台（地面から桁の下端まで）"""
    a, b, top = s0 - 0.75, s0 + 0.75, deck + LOW
    side.ring(stone, [(a, ground(a)), (b, ground(b)), (b, top), (a, top)], INN - 0.1, OUT + 0.12)


def truss(f, near, end, deck, s0, ground, m, t=Truss()):
    """主構 1 枚と、手前の層なら上の横材。end が真なら端の升（s0 から s = +5 へ立ち上がる端柱）"""
    side = _Side(f, near[0])
    z = lambda v: deck + v
    lo = s0 if end else -END
    body, dark = m["body"], m["dark"]
    mid = (t.top[0] + t.top[1]) / 2
    side.rect(body, (lo - (0.5 if end else 0), END), (z(LOW + 0.14), z(t.chord)))
    side.rect(dark, (lo - (0.5 if end else 0), END), (z(LOW), z(LOW + 0.14)))
    ends = [HALF] if end else [-HALF, HALF]
    for e in ends:
        side.ring(body, _bar((s0 if end else 0.0, z(0)), (e, z(mid)), t.diag * (1.25 if end else 1.0)))
        a, b = (0.3, 0.1) if end else (1.1, 0.55)  # 上の格点の板。端では端柱の外へ出さない
        side.ring(body, [(e - a, z(t.top[0])), (e + 1.1, z(t.top[0])), (e + 0.55, z(t.top[0] - 0.55)), (e - b, z(t.top[0] - 0.55))])
    if end:
        side.rect(body, (HALF - 0.3, END), (z(t.top[0]), z(t.top[1])))
        _foot(side, m["stone"], s0, ground, deck)
    else:
        side.rect(body, (-END, END), (z(t.top[0]), z(t.top[1])))
        side.rect(body, (SNAP - t.post / 2, SNAP + t.post / 2), (z(0), z(t.top[0])))
        side.ring(body, [(-1.1, z(t.chord)), (1.1, z(t.chord)), (0.6, z(t.chord + 0.6)), (-0.6, z(t.chord + 0.6))])  # 下の格点の板
    side.done()
    if not near[1]:
        return
    # 上の横材（手前の層だけ。車両と架線の上を渡る）
    w, a = t.strut / 2, INN
    bars = [f.bar((HALF - w, HALF), (-a, a), (z(t.top[0]), z(t.top[1])))]
    if end:  # 橋門構: 端の横材の下を板でふさぎ、せいを高く見せる
        bars.append(f.bar((HALF - w, HALF - w + 0.2), (-a, a), (z(t.top[0] - 0.75), z(t.top[0] + 0.05))))
    else:
        bars += [f.bar((-HALF, -HALF + w), (-a, a), (z(t.top[0]), z(t.top[1]))), f.bar((-w, w), (-a, a), (z(t.top[0]), z(t.top[1])))]
    f.add("through_strut", bars, m["strut"])


def _rounded(s0, s1, z0, z1, r, left, right):
    """上の角を丸めた長方形（left・right: 丸める側）"""
    import math
    arc = [(math.cos(a), math.sin(a)) for a in (math.radians(90 * i / 8) for i in range(9))]
    ring = [(s0, z0), (s1, z0)]
    ring += [(s1 - r + r * c, z1 - r + r * s) for c, s in arc] if right else [(s1, z1)]
    ring += [(s0 + r - r * c, z1 - r + r * s) for c, s in reversed(arc)] if left else [(s0, z1)]
    return ring


def plate(f, near, end, deck, s0, ground, m, t=Plate()):
    """主桁 1 枚。中間の升は中心の切れ目から左右の升の境まで（境で隣の升の半分とつながる）"""
    side = _Side(f, near[0])
    z = lambda v: deck + v
    spans = [(s0 - 0.4, END, True, False)] if end else [(t.gap, END, True, False), (-END, -t.gap, False, True)]
    for a, b, left, right in spans:
        side.ring(m["light"], _rounded(a, b, z(0.4), z(t.top + t.flange), t.radius, left, right), INN - 0.12, OUT + 0.12)  # 上フランジ（端で回り込む）
        ia, ib = a + (t.flange if left else 0), b - (t.flange if right else 0)
        side.ring(m["body"], _rounded(ia, ib, z(LOW), z(t.top), t.radius - t.flange, left, right), INN, OUT + 0.14)
        side.rect(m["dark"], (a, b), (z(LOW), z(LOW + 0.2)), INN, OUT + 0.16)
        for p in t.panels:
            c = p if left else -p
            if a + 0.9 < c < b - 0.1 or left is False and a - 0.1 < c < b - 0.9:
                side.rect(m["rib"], (c - t.rib / 2, c + t.rib / 2), (z(LOW + 0.2), z(t.top)), INN, OUT + 0.2)
        if b == END or a == -END:  # 升の境の補剛材（隣の升と半分ずつ）
            e = END if b == END else -END
            side.rect(m["rib"], tuple(sorted((e, e - (t.rib / 2 if e > 0 else -t.rib / 2)))), (z(LOW + 0.2), z(t.top)), INN, OUT + 0.2)
    if end:
        _foot(side, m["stone"], s0, ground, deck)
    side.done()


KINDS = {"truss": truss, "plate": plate}


def through_dress(kind, rgb, edge, datum, name, render):
    """描き分けの "bridge_dress" に渡す関数。render(key, far, near, body): 層を描く関数（入口が渡す）。
    key: (端の種類 None・"ramp"・"start", 桁の来る向き nsew か軸 ns・ew, 段数)"""
    base = bridge_dress(Girder(), rgb, edge, datum, name)
    m = {k: _mat(f"{name}_{k}", rgb, f) for k, f in (("body", 1.0), ("dark", 0.38), ("strut", 1.3), ("light", 1.75), ("rib", 1.45))}
    m["stone"] = C.surface(f"{name}_foot", C.plain(C.CONCRETE_PIER))

    def dress(obs, path, end, slope, ground):
        base(obs, path, end, slope, ground)
        d = (Vector(path[-1]) - Vector(path[0])).normalized()
        d = Vector((round(d.x), round(d.y), 0))
        if end:
            rise = slope if end == "ramp" else (lambda x, y: -ground(x, y))
            if rise(d.x * HALF, d.y * HALF) < rise(-d.x * HALF, -d.y * HALF):
                d = -d
        else:
            d = Vector((abs(d.x), abs(d.y), 0))
        deck, s0, soil, steps = 0.0, 0.0, (lambda s: 0.0), 0
        if end == "ramp":
            deck = slope(d.x * HALF, d.y * HALF)
            s0 = max(0.0, HALF + TILE * LOW / deck)  # 坂の面が桁の下端に届く所
            steps = round(deck / H)
        elif end == "start":
            soil = lambda s: ground(d.x * s, d.y * s)
            steps = round(-soil(HALF) / H)
        sign = 1 if d.y - -d.x > 0 else -1  # 手前（東・南）は横向き n = (d.y, -d.x) のどちら側か
        layers = []
        for near in (False, True):
            got = []
            f = _Frame(got, d, datum_move(datum))
            KINDS[kind](f, (sign if near else -sign, near), bool(end), deck, s0, soil, m)
            layers.append(got)
        card = {(0, 1): "n", (0, -1): "s", (1, 0): "e", (-1, 0): "w"}[(int(d.x), int(d.y))]
        render((end, card if end else {"n": "ns", "e": "ew"}[card], steps), *layers, obs)
    return dress


# ---------------------------------------------------------------- 何升ものアーチ（斜張橋の飾りと同じ 7 升の way。stayed.py）
ARCH_HALF = 2.5            # 支間の半分（升）。7 升の並びの真ん中の 5 升
ARCH_RISE = 64             # 路面から、アーチの頂の中心までの高さ（px）
ARCH_RIB = (6, 0.055)      # アーチの部材のせい（px）と幅（升）
ARCH_TIE = (-6, 3)         # 補剛桁の下面と上面（路面から。px）
# 吊り材の間隔と太さ（升。16px おき・2px）。中心から半間隔ずらし、升の境（±0.5・±1.5）で 2 枚の絵に割れないようにする
ARCH_HANGER = (0.25, 2 / 64)
ARCH_STRUTS = (0.375, 1.125)  # 上の横材の位置（中心から。升。吊り材の上に置く）。いちばん外は橋門構
ARCH_RGB = (0.56, 0.68, 0.74)


def arch_h(u):
    return ARCH_RISE * (1 - (u / ARCH_HALF) ** 2)


def arch_build(tile, v, ns, snow):
    """stayed._build の代わり。下路アーチの片面（手前の物は上の横材も）を、升 tile の中心を原点にして作る"""
    from . import stayed as Y
    from .core import merge, mesh_object
    make = lambda n, f: C.surface(f"arch_{n}", C.plain(tuple(min(0.95, c * f) for c in ARCH_RGB)), rough=0.7)()
    body, dark, strut = make("body", 1.0), make("dark", 0.5), make("strut", 1.12)
    du, dz = -(tile - 3), -16 * Y.STAYED_BASES[tile]
    lo, hi = ARCH_TIE
    depth, wide = ARCH_RIB
    box = lambda u, vv, h0, h1, lu, lv, mat: Y._box(du + u, vv, h0 + dz, h1 + dz, lu, lv, mat, ns)
    box(0, v, lo + 2, hi, 2 * ARCH_HALF, wide * 1.1, body)
    box(0, v, lo, lo + 2, 2 * ARCH_HALF, wide * 1.1, dark)
    n = 48
    us = [ARCH_HALF * (2 * i / n - 1) for i in range(n + 1)]
    parts = []
    for a, b in zip(us, us[1:]):  # 弧。端は補剛桁の中で終わる
        verts = [Y._pos(du + u, v + k * wide / 2, max(lo + 2, arch_h(u) + e * depth / 2 * (1 + 0.25 * (u / ARCH_HALF) ** 2)) + dz, ns)
                 for u in (a, b) for k in (-1, 1) for e in (-1, 1)]
        parts.append((verts, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3), (0, 2, 6, 4)]))
    from .bridge_parts import _outward
    for q in parts:
        _outward(mesh_object("arch_rib", *merge([q]), body))
    step, w = ARCH_HANGER
    k = int(ARCH_HALF / step)
    for i in range(-k, k):
        u = (i + 0.5) * step
        if arch_h(u) > hi + 12:  # 足元の短い物は粒に見えるので置かない
            box(u, v, hi, arch_h(u), w, w, body)
    if v < 0:  # 手前の物だけ: 奥の面まで渡す横材（本線の車両より後に描かれる）
        for u in sorted({s * x for x in ARCH_STRUTS for s in (-1, 1)}):
            deep = 7 if abs(u) == ARCH_STRUTS[-1] else 4
            box(u, v - 0.5, arch_h(u) - deep / 2, arch_h(u) + deep / 2, 3.2 / 64, 1.0, strut)
    import bpy
    for ob in bpy.context.scene.objects:  # 南北では、弧と吊り材の影が補剛桁の上面に落ち、点々の斑になった
        if ob.type == "MESH":
            ob.visible_shadow = False
