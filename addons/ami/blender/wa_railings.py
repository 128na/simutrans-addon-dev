"""和風の歩道の柵（#1507。catalog.SIDEWALK_WA_RAILS）のシートを描く: 石の欄干（stone）・丸太の柵（log）・石の欄干と行灯（stone_andon）。

立てる辺とシートの並びは歩道の柵（sheetlib の sidewalk_fence_sheet）と同じ（奥の絵は行 0〜3、手前の絵は FENCE_FRONT_ROW 下）。
柵の中心は辺から INSET 内側。端は、隣の辺にも柵があれば角の柱、歩道が続けばタイルの外へ延ばし（持ち分で切る）、続かなければ太い柱で止める。
曲がりの内側の角には柱を立てない（広場では杭が 1 本だけ残って見える）。
影は南・西の辺の柵だけ、奥の絵に置く（北・東の辺の影は縁石の外へ落ち、縁石に 1px の点だけが残る）。
行灯は歩道の行灯の街灯（wa_lamps.py の andon）と同じ物を、同じ足元（SL.EDGE）に 1 辺 1 本。手前の辺では、行灯の前に欄干を重ねる。
形・寸法・色は案の組（docs/records/2026-12-26_ami-lanterns-railings-ideas.md。#1526）。
"""
import median_lights as ML
import numpy as np
import sheetlib as R
import sidewalk_lights as SL
import wa_lamps as WL
from mathutils import Vector
from sheetlib import cells as C
from sheetlib import core
from sheetlib import sidewalk as S
from warm_paper import warm

HALF = core.TILE / 2
INSET = 0.36                                    # タイルの辺から柵の中心まで
PAD = S.FENCE_PAD                               # 隣の柵へ続く端で、タイルの外へ延ばす量
RISE = 13 * core.SCALE                          # 持ち分を上へ広げる行数（いちばん高い柱が約 12px）

RAIL = WL._stone("wr_rail", (0.66, 0.64, 0.585), 0.90)           # 笠木と柱
RAIL_LOW = WL._stone("wr_rail_low", (0.36, 0.35, 0.315), 0.90)   # 地覆と束（足元の湿り）
LOG = lambda: core.noisy_material("wr_log", (0.185, 0.115, 0.066), (0.245, 0.158, 0.094), scale=2.2, rough=0.9, ramp=(0.42, 0.58), world=True)
LOG_CUT = lambda: core.material("wr_log_cut", (0.64, 0.49, 0.31), 0.9)   # 柱の頭の切り口

STONE_POSTS = (-2.5, 2.5)                       # 石の柱。束と合わせて 5/3 おき（マスをまたいでも等間隔）
STONE_STUBS = (-25 / 6, -5 / 6, 5 / 6, 25 / 6)
LOG_POSTS = (-3.75, -1.25, 1.25, 3.75)

# 種類 → (柵の形, 灯)
KINDS = {"stone": ("stone", None), "log": ("log", None), "stone_andon": ("stone", "andon")}


def _at(geo, x, y):
    verts, faces = geo
    return [v + Vector((x, y, 0)) for v in verts], faces


class _Edge:
    """1 つの辺に沿う柵の座標。t は辺に沿う向き（南北の辺は x、東西の辺は y）。big は、止めの太い柱を立てる t"""

    def __init__(self, side, sides, exits):
        self.along_x = side in "ns"
        self.c = (HALF - INSET) * (1 if side in "ne" else -1)
        ends = [(s, HALF + PAD if d in exits and d not in sides else HALF - INSET) for s, d in zip((-1, 1), "we" if self.along_x else "sn")]
        self.t0, self.t1 = (s * v for s, v in ends)
        self.big = [s * v for s, v in ends if v < HALF]

    def at(self, t):
        return (t, self.c) if self.along_x else (self.c, t)

    def bar(self, t0, t1, width, z0, z1):
        across = self.c - width / 2, self.c + width / 2
        return WL._box(*((t0, t1, *across) if self.along_x else (*across, t0, t1)), z0, z1)

    def keep(self, ts, gap):
        """太い柱に gap より近い物を除く"""
        return [t for t in ts if all(abs(t - b) >= gap for b in self.big)]


def _stone(e):
    """石の欄干: 地覆・束・笠木と、頭が四角錐の柱"""
    out = [(RAIL_LOW, e.bar(e.t0, e.t1, 0.30, 0, 0.10)), (RAIL, e.bar(e.t0, e.t1, 0.29, 0.68, 0.92))]
    out += [(RAIL_LOW, e.bar(t - 0.12, t + 0.12, 0.20, 0.08, 0.70)) for t in e.keep(STONE_STUBS, 0.7)]
    for t, w, h in [(t, 0.50, 1.08) for t in STONE_POSTS] + [(t, 0.60, 1.18) for t in e.big]:
        out += [(RAIL, WL._cube(w, 0, h, *e.at(t))), (RAIL, _at(WL._turned([(h - 0.01, w * 0.70), (h + 0.11, 0.09)], 4), *e.at(t)))]
    return out


def _log(e):
    """丸太の柵: 横木 2 本と、頭の切り口が明るい柱"""
    out = [(LOG, ML._tube([Vector((*e.at(t), z)) for t in (e.t0, e.t1)], 0.120, 8)) for z in (0.30, 0.80)]
    for t, r, h in [(t, 0.18, 1.08) for t in e.keep(LOG_POSTS, 0.9)] + [(t, 0.21, 1.16) for t in e.big]:
        out += [(LOG, _at(WL._turned([(0, r), (h, r)], 10), *e.at(t))), (LOG_CUT, _at(WL._turned([(h - 0.005, r * 0.98), (h + 0.05, r * 0.72)], 10), *e.at(t)))]
    return out


SHAPES = {"stone": _stone, "log": _log}


def _rail(cell, shape, sides, exits, slope):
    """1 セルの柵 (RGBA。不透明か透明だけ, 影の画素)"""
    parts = {d: SHAPES[shape](_Edge(d, sides, exits)) for d in sides}
    core.clear_models()
    for d, geos in parts.items():
        for i, (mat, (verts, faces)) in enumerate(geos):
            ob = core.mesh_object(f"wr_{d}{i}", [v + Vector((0, 0, SL.Z0)) for v in verts], faces, mat())
            core.recalc_normals(ob)
            if slope:
                core.apply_slope(ob, slope)
    im = C.load_rgba8(C.render_cell(cell)).copy()
    ground = C._ground_mask(slope, None, C.ROAD_CY)
    own = C.spread_rows(ground, up=RISE)
    if slope:
        own = C.widen_columns(own)              # 坂の上がった側の端で最後の 1 列が切れる（歩道の柵と同じ）
    on = (im[..., 3] >= S.FENCE_ALPHA) & own
    im[..., :3], _ = C.finalize(np.dstack([im[..., :3], np.full(on.shape, 255, np.uint8)]))
    im[..., 3] = np.where(on, 255, 0)
    im[~on] = 0
    shade = WL._shadow([p for d in sides if d in "sw" for p in parts[d]], slope)
    return im, shade & C.spread_rows(ground, up=2 * core.SCALE) & ~on


def sheet(name, kind, version):
    """シート name を描く。kind は KINDS の名前、version は back・front。アイコンとカーソルのセルは icons.py が書く"""
    core.set_anchor(C.ROAD_CY)
    shape, light = KINDS[kind]
    one = WL.lamp(light) if light else None
    near, n = version == "front", C.CELL
    out = np.zeros((2 * SL.FRONT * n, 10 * n, 4), np.uint8)
    for (r, c), (cname, exits, slope) in S._jobs().items():
        sides = S.fence_sides(cname, version)
        if not sides:
            continue
        back, front = (out[q * n:(q + 1) * n, c * n:(c + 1) * n] for q in (r, r + SL.FRONT))
        im, shade = _rail(f"{name}_{cname}", shape, sides, exits, slope)
        on = im[..., 3] == 255
        dst = front if near else back
        dst[on] = im[on]
        WL._put_shadow(back, shade)
        if one:
            for side in sides:
                o = SL.OUTWARD[side]
                WL.put(back, front, one, (o[0] * SL.EDGE, o[1] * SL.EDGE), slope, near)
            if near:
                front[on] = im[on]              # 手前の辺の欄干は行灯の前
            WL.clear_around(back)
    out[out[..., 3] == 0] = (*core.TRANSPARENT, 255)
    C.save_rgba(R.sheet_path(name + ".png"), warm(out))
    print(f"[sheet] {name}")
