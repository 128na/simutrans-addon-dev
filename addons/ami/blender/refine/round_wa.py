"""和の建物の精細化のラウンド 2（#1747）: 檜皮・銅板の屋根、朱塗り、雪の屋根。blender/refine/round.py が AMI_FAMILY=wa のときに読む。

土台は今の本番（木・瓦・漆喰・石の部材ごとの違い〔wa_materials.py。ラウンド 1 #1737〕を、社殿・手水舎・足湯・櫓にも当てた状態）。
apply は、このプロセスの中でだけ、屋根を作る関数（shrine_parts.slope・hip_skirt、onsen.bark_hip、onsen.Lot.capped）を包んで「この形は屋根のどこか」を控え、
wa_materials.Dressed.dress の後で屋根・朱・雪の材質を差し替える。形は変えない（軒の切り口を下へ厚くすると、提灯と格子戸の灯る画素が隠れた。厚みは、軒先の 2px を切り口の色にして見せる）。

屋根の座標は、軒から棟へ登る道のり（climb）と、流れに直交する横の位置（across）。1 = 横 6.4px・高さ 7.8px で、画面では登り 0.14 ≒ 1px。

鍵（どれも無くてよい）:
    bark    檜皮・杉皮: "hiwada" 全部を同じ檜皮（細かい段） / "split" 社殿・手水舎は段の浅い檜皮と厚い軒、四阿は杉皮の板
    copper  銅板: "seam" 一文字葺きの継ぎ目の細い線 / "step" 1 段ごとの陰影と緑青のむら
    red     朱塗り: "piece" 1 本ごとの小さい差 / "sun" 日の当たる面と上のほうが少し明るい朱
    snow    屋根の雪: "course" 葺き材の段が透ける / "edge" 段に加えて、軒先と棟の下の青い影
"""
import contextlib
import math
import sys

import numpy as np

ROUND = "2"

WOOD, RED, CH_W, CH_R = "ami_shrine_wood", "ami_shrine_red", "ami_chozuya_wood", "ami_chozuya_red"
PAV, DERRICK, RYOKAN = "ami_footbath_pavilion", "ami_onsen_derrick", "ami_ryokan_copper"

LEAVES = {
    "bark": {
        "label": "檜皮・杉皮の屋根", "recommend": "2", "why": "社殿・手水舎は段が細かくそろって檜皮に、四阿は 1 枚ずつの板葺きに見え、葺き材の違いが分かる。案 1 の四阿は横の細い筋になり、板の目に見えやすい", "targets": (RED, CH_R, PAV),
        "cells": {"temperate": ((RED, 0, 0), (RED, 0, 1), (CH_R, 0, 0), (PAV, 0, 0)), "snow": ((RED, 1, 0), (RED, 1, 1), (CH_R, 1, 0), (PAV, 1, 0))},
        "cases": {"1": ("全部を同じ檜皮（細かい段・明るい軒先）", {"bark": "hiwada"}),
                  "2": ("社殿・手水舎は段の浅い檜皮と厚い軒、四阿は杉皮の板", {"bark": "split"})}},
    "copper": {
        "label": "銅板の屋根", "recommend": "1", "why": "横の継ぎ目と互い違いの 1 枚が読めて、一文字葺きと分かる。案 2 は柔らかいが、旅館で明るいむらが斑に見える", "targets": (WOOD, CH_W, RYOKAN),
        "cells": {"temperate": ((WOOD, 0, 0), (WOOD, 0, 1), (CH_W, 0, 0), (RYOKAN, 0, 0)), "snow": ((WOOD, 1, 0), (WOOD, 1, 1), (CH_W, 1, 0), (RYOKAN, 1, 0))},
        "cases": {"1": ("一文字葺きの継ぎ目の細い線と、1 枚ごとの緑の差", {"copper": "seam"}),
                  "2": ("1 段ごとの陰影と、緑青の淡いむら", {"copper": "step"})}},
    "red": {
        "label": "朱塗り", "recommend": "1", "why": "部材ごとに濃さが 1〜3 段だけ変わり、汚れに見えない。案 2 は面の向きの明暗と重なり、手水舎の柱の下が沈む", "targets": (RED, CH_R),
        "cells": {"temperate": ((RED, 0, 0), (RED, 0, 1), (CH_R, 0, 0), (CH_R, 0, 1)), "snow": ((RED, 1, 0), (RED, 1, 1), (CH_R, 1, 0), (CH_R, 1, 1))},
        "cases": {"1": ("1 本ごとに朱の濃さが少し違う", {"red": "piece"}),
                  "2": ("日の当たる面と上のほうが少し明るい朱", {"red": "sun"})}},
    "snow": {
        "label": "雪の屋根", "recommend": "1", "why": "白いまま段が読め、四阿ののっぺりした三角が屋根に見える。案 2 は軒先と棟の青みが広く、四阿の白さが少し減る", "targets": (PAV, CH_W, CH_R, WOOD, RED, DERRICK),
        "cells": {"temperate": ((PAV, 0, 0), (CH_W, 0, 0), (RED, 0, 0), (DERRICK, 0, 0)), "snow": ((PAV, 1, 0), (CH_W, 1, 0), (RED, 1, 0), (DERRICK, 1, 0))},
        "cases": {"1": ("葺き材の段がうっすら透ける", {"snow": "course"}),
                  "2": ("段に加えて、軒先と棟の下に青い影", {"snow": "edge"})}},
}

_KEYS = ("bark", "copper", "red", "snow")
STEP = 0.625                     # 横の位置を瓦の列と同じ数え方にする幅（wa_materials の wd_t）
SNOW_SHADE = (0.60, 0.69, 0.82)  # 雪の陰（青み。灰に寄せない）
SUN_RED = (0.95, 0.17, 0.055)    # 日の当たる朱


def apply(cfg, n, R, render):
    opt = {k: cfg[k] for k in _KEYS if k in cfg}       # 鍵は呼ばれた時点で読む（leaves.Tracked）
    if not opt:
        return
    M, S, O, H = (sys.modules[k] for k in ("wa_materials", "shrine_parts", "onsen", "shrine"))
    import wa_parts as W
    from sheetlib import station_parts as P
    bark, copper, red, snow = (opt.get(k) for k in _KEYS)
    now = []                                           # いま作っている屋根の面: f(点, 法線) → (登り, 横, 軒から, 棟から)

    # ---- どの部品を差し替えるか: 材質の組 → (役, 土台にする材質の組)
    roles = {}
    if bark:
        roles |= {S.BARK: ("bark", S.BARK), S.BARK_LO: ("bark", S.BARK), S.BARK_EDGE: ("cut", S.BARK_EDGE)}
        own = O.BARK_ROOF[1] if bark == "split" else S.BARK
        roles |= {b: ("shingle" if bark == "split" else "bark", own) for b in (*O.BARK_ROOF, O.BARK_EDGE)}
    if copper:
        roles |= {S.COPPER: ("copper", S.COPPER), S.COPPER_LO: ("copper", S.COPPER)}
        roles |= {W.COPPER[0]: ("sheet", W.COPPER[0]), W.COPPER[1]: ("rib", W.COPPER[0] if copper == "seam" else W.COPPER[1])}
        M._KINDS += (("tile", ("wa_copper",)), ("cap", ("wa_copper_cap",)))       # 列・登り・軒と棟からの距離は、瓦と同じに求める
    if red:
        roles |= {S.RED: ("red", S.RED), S.RED_DK: ("red", S.RED_DK)}
    if snow:
        roles |= {S.SNOW: ("snow", S.SNOW), S.SNOW_BAND: ("snow", S.SNOW), O.SNOW: ("snow", O.SNOW)}

    # ---- 屋根を作る関数を包む
    @contextlib.contextmanager
    def on(face):
        now.append(face)
        yield
        now.pop()

    def run(prof, across, a, b):
        """a〜b（水平の距離の向きの媒介変数）の、登る道のりの表。across は媒介変数 1 あたりの水平の距離"""
        t = np.linspace(a, b, 60)
        z = np.array([prof(v) for v in t])
        return t, np.concatenate([[0], np.cumsum(np.hypot(np.diff(t) * across, np.diff(z)))])

    base_slope, base_hip, base_bark, base_capped = S.slope, S.hip_skirt, O.bark_hip, O.Lot.capped

    def slope(k, look, x0, x1, ye, yr, prof, steps=6, n=1, lift=0.0):
        hip = getattr(k, "hip", None)
        upper = hip is not None and abs(ye - hip[0]) < hip[1] - 0.01        # 入母屋の上の屋根（下の端は軒でない）
        t, length = run(prof, abs(yr - ye), 0, 1)

        def face(p, nrm):
            c = np.interp((p[:, 1] - ye) / (yr - ye), t, length)
            return c + (hip[2] if upper else 0), p[:, 0], c + (9 if upper else 0), length[-1] - c + (9 if hip and not upper else 0)
        with on(face):
            base_slope(k, look, x0, x1, ye, yr, prof, steps, n, lift)

    def hip_skirt(k, look, cx, cy, hx, hy, ds, prof, span, up=0.22, steps=3):
        t, length = run(lambda d: prof(d / span), 1.0, 0, ds)
        k.hip = (cy, hy, length[-1])

        def face(p, nrm):
            y = abs(nrm[1]) >= abs(nrm[0])
            d = hy - abs(p[:, 1] - cy) if y else hx - abs(p[:, 0] - cx)
            c = np.interp(d, t, length)
            return c, p[:, 0] if y else p[:, 1], c, np.full(len(p), 9.0)
        with on(face):
            base_hip(k, look, cx, cy, hx, hy, ds, prof, span, up, steps)

    def bark_hip(m, half, eave, top, courses=5, end=0.42):
        long = math.hypot(half - end, top - eave)

        def face(p, nrm):
            y = abs(nrm[1]) >= abs(nrm[0])
            c = np.clip((half + 0.10 - abs(p[:, 1 if y else 0])) / (half - end), 0, 1) * long
            return c, p[:, 0 if y else 1], c, long - c
        with on(face):
            base_bark(m, half, eave, top, courses, end)

    def capped(self, mat, x0, x1, y0, y1, z0, z1, snow=0.14):
        def face(p, nrm):
            edge = np.minimum(np.minimum(p[:, 0] - x0, x1 - p[:, 0]), np.minimum(p[:, 1] - y0, y1 - p[:, 1]))
            if y1 - y0 < 1:                                  # 細い梁の雪は、縁の陰を付けない（全部が陰になる）
                edge = edge + 9
            return p[:, 0] - x0, p[:, 1], edge, np.full(len(p), 9.0)
        with on(face) if z1 > 3 else contextlib.nullcontext():               # 櫓の足場と梁
            base_capped(self, mat, x0, x1, y0, y1, z0, z1, snow)

    for mod in (S, H):
        mod.slope, mod.hip_skirt = slope, hip_skirt
    O.bark_hip, O.Lot.capped = bark_hip, capped

    base_add, base_dress = M.Dressed.add, M.Dressed.dress

    def add(self, tag, mat, *geos):
        base_add(self, tag, mat, *geos)
        if now and mat in roles:
            self.__dict__.setdefault("faces", {}).update((id(g), now[-1]) for g in geos)

    def dress(self, ob, spec, geos):
        base_dress(self, ob, spec, geos)
        if spec not in roles or M.LAYOUT:
            return
        role, base = roles[spec]
        if "wd_r" not in ob.data.attributes:
            M._attributes(ob, spec, geos, self.of)
        if role in ("bark", "shingle", "cut", "copper", "snow"):
            _place(ob, geos, getattr(self, "faces", {}))
        made = P.make(base)
        name = f"wr{n}_{role}_{spec[1]}"
        if role == "snow":
            made = made.copy()                              # 屋根の雪だけ、社殿の雪と同じ強さで発光させる（四阿の陰の面が灰に沈まない）
            made.name = name + "_base"
            made.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.08
            fresh = name not in M.bpy.data.materials
            mat = M._copy(made, name, lambda q, p: _snow(q, p, snow))
            if fresh and base is O.SNOW:
                q = M.Nodes(mat)
                q.put(q.mul(q.attr("t")[2], 0.08), q.bsdf.inputs["Emission Strength"])
        else:
            paint = {"bark": lambda q, p: _bark(q, p, bark, spec is O.BARK_EDGE), "shingle": lambda q, p: _shingle(q, p, spec is O.BARK_EDGE),
                     "cut": lambda q, p: _cut(q, p), "copper": lambda q, p: _copper(q, p, copper, 0), "sheet": lambda q, p: _copper(q, p, copper, 0),
                     "rib": lambda q, p: _copper(q, p, copper, 1), "red": lambda q, p: _red(q, p, red, M)}[role]
            mat = M._copy(made, name, paint)
        ob.data.materials[0] = mat

    M.Dressed.add, M.Dressed.dress = add, dress


def _place(ob, geos, faces):
    """屋根の座標を、面の角に持たせる: wd_t = 横（瓦の列と同じ数え方）・登り・屋根の面か / wd_e = 軒から・棟から"""
    me = ob.data
    n = len(me.loops)
    vi = np.empty(n, int)
    me.loops.foreach_get("vertex_index", vi)
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    owner = np.repeat(np.arange(len(geos)), [len(g[0]) for g in geos])
    t, e = np.zeros((n, 3), np.float32), np.full((n, 3), 9, np.float32)
    for poly in me.polygons:
        ls = np.arange(poly.loop_start, poly.loop_start + poly.loop_total)
        face = faces.get(id(geos[owner[vi[ls[0]]]]))
        if face is None:
            continue
        climb, across, eave, ridge = face(co[vi[ls]], poly.normal)
        t[ls, 0], t[ls, 1], t[ls, 2] = across / STEP + 50, climb + 40, 1
        e[ls, 0], e[ls, 1] = eave, ridge
    for name, a in (("wd_t", t), ("wd_e", e)):
        me.attributes[name].data.foreach_set("vector", a.ravel())


# ---------------------------------------------------------------- 材質
def _fade(q, p, e, top=-0.14, foot=0.08):
    """棟の下が暗く、軒先が明るい（瓦と同じ）"""
    p.shade(q.mul(q.ramp(e[1], 1.15, 0.15), top))
    p.shade(q.mul(q.ramp(e[0], 0.80, 0.25), foot))


def _lip(q, p, e, dark):
    """軒先: 明るい角と、その下の暗い切り口（登り 1〜2px ずつ）"""
    p.shade(q.mul(q.mul(q.more(e[0], 0.16), q.less(e[0], 0.38)), 0.16))
    p.shade(q.mul(q.less(e[0], 0.16), dark))


def _bark(q, p, case, edge):
    """檜皮: 細かい段が少しうねり、1 束ごとにわずかに濃さが違う"""
    t, e = q.attr("t"), q.attr("e")
    foot, step, tone = (0.40, 0.26, 0.17) if case == "hiwada" else (0.34, 0.19, 0.12)
    v = q.add(q.mul(t[1], 1 / foot), q.mul(q.noise(q.mul(t[0], 0.55), q.mul(t[1], 0.8), 3.5), 0.9))
    row = q.op("FLOOR", v)
    p.shade(q.mul(q.sub(0.5, q.op("FRACT", v)), step))
    c = q.hash(q.add(q.op("FLOOR", q.add(q.mul(t[0], 0.55), q.mul(row, 0.37))), 0.5), q.add(row, 0.5), 4.5)
    p.shade(q.mul(q.sub(c[0], 0.5), tone))
    if case != "hiwada":                                    # 流れに沿う緩いむら
        p.shade(q.mul(q.sub(q.noise(q.mul(t[0], 0.9), q.mul(t[1], 0.25), 6.5), 0.5), 0.18))
    _fade(q, p, e)
    if case == "hiwada":
        _lip(q, p, e, -0.30)
    else:                                                   # 厚い軒: 軒先の約 2px を切り口の色にし、その上に影の線
        p.mixes.append((q.mul(q.less(e[0], 0.32), 0.85), (0.340, 0.225, 0.138), 1.0))
        p.shade(q.mul(q.mul(q.more(e[0], 0.32), q.less(e[0], 0.48)), -0.26))


def _shingle(q, p, edge):
    """杉皮の板: 幅の違う板を互い違いに葺く"""
    t, e = q.attr("t"), q.attr("e")
    v = q.mul(t[1], 1 / 0.56)
    row = q.op("FLOOR", v)
    u = q.add(q.mul(t[0], 0.72), q.mul(q.hash(q.add(row, 0.5), 0.5, 1.5)[0], 5.0))
    c = q.hash(q.add(q.op("FLOOR", u), 0.5), q.add(row, 0.5), 2.5)
    p.shade(q.mul(q.sub(c[0], 0.5), 0.22))
    p.red = q.mul(q.sub(c[1], 0.5), 0.08)
    p.shade(q.mul(q.less(q.op("FRACT", v), 0.26), -0.20))
    p.shade(q.mul(q.less(q.op("FRACT", u), 0.20), -0.14))
    _fade(q, p, e)
    _lip(q, p, e, -0.42)


def _cut(q, p):
    """檜皮の軒の切り口: 重ねた皮の層。下ほど暗い"""
    h, s = q.attr("h"), q.attr("s")
    f = q.op("DIVIDE", h[0], q.op("MAXIMUM", q.add(h[0], h[1]), 0.01))
    p.shade(q.mul(q.ramp(f, 0.62, 0.40), -0.24))
    p.shade(q.mul(q.sub(q.noise(q.mul(s[2], 1.6), 1.5, 2.5), 0.5), 0.35))


def _copper(q, p, case, rib):
    """銅板 1 枚（横 約 7px・登り 約 4px）ごとの緑の差と、横の継ぎ目"""
    t, e = q.attr("t"), q.attr("e")
    u = q.sub(t[0], 150.5) if rib else t[0]
    v = q.mul(t[1], 1 / 0.56)
    row = q.op("FLOOR", v)
    w = q.add(q.mul(u, 1 / 1.9), q.mul(q.op("FLOORED_MODULO", row, 2.0), 0.5))
    c = q.hash(q.add(q.op("FLOOR", w), 0.5), q.add(row, 0.5), 8.5)
    f = q.op("FRACT", v)
    if case == "seam":
        p.shade(q.mul(q.less(f, 0.26), -0.15))
        p.shade(q.mul(q.less(q.op("FRACT", w), 0.13), -0.06))
        p.shade(q.mul(q.sub(c[0], 0.5), 0.15))
        p.red = q.mul(q.sub(c[1], 0.5), 0.10)
    else:
        p.shade(q.mul(q.sub(0.5, f), 0.22))
        p.shade(q.mul(q.sub(c[0], 0.5), 0.15))
        p.red = q.mul(q.sub(c[1], 0.5), 0.16)
        patina = q.ramp(q.noise(q.mul(u, 0.8), q.mul(t[1], 0.35), 5.5), 0.50, 0.72)
        p.mixes.append((q.mul(patina, 0.35), (0.36, 0.56, 0.47), 1.0))
    _fade(q, p, e, -0.12, 0.08)


def _red(q, p, case, M):
    r, h = q.attr("r"), q.attr("h")
    if case == "piece":
        p.shade(q.mul(q.sub(r[0], 0.5), 0.32))
        p.red = q.mul(q.sub(r[1], 0.5), 0.08)
        return
    south, up = M._facing(q)
    p.mixes.append((q.mul(q.op("MAXIMUM", q.mul(south, 0.6), up), 0.85), SUN_RED, 1.0))
    f = q.op("DIVIDE", h[0], q.op("MAXIMUM", q.add(h[0], h[1]), 0.01))
    tall = q.more(q.add(h[0], h[1]), 1.2)
    p.shade(q.mul(q.mul(q.sub(f, 0.6), 0.32), tall))


def _snow(q, p, case):
    """屋根の雪: 葺き材の段（登り 約 5px）の下の縁に青い陰。段の濃さは所々で薄れる。edge は軒先と棟の下にも陰"""
    t, e = q.attr("t"), q.attr("e")
    v = q.add(q.mul(t[1], 1 / 0.72), q.mul(q.noise(q.mul(t[0], 0.45), q.mul(t[1], 0.6), 7.5), 0.18))
    line = q.ramp(q.op("FRACT", v), 0.50, 0.05)
    deep = q.ramp(q.noise(q.mul(t[0], 0.5), q.mul(t[1], 0.9), 2.5), 0.30, 0.62)
    k = q.mul(line, q.add(0.45, q.mul(deep, 0.55)))
    if case == "course":
        k = q.mul(k, 0.70)
    else:
        k = q.mul(k, 0.38)
        k = q.op("MAXIMUM", k, q.mul(q.ramp(e[1], 0.95, 0.10), 0.80))
        k = q.op("MAXIMUM", k, q.mul(q.ramp(e[0], 0.55, 0.22), 0.90))
    p.mixes.append((q.mul(k, t[2]), SNOW_SHADE, 1.0))
