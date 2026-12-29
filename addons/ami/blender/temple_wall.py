"""寺社の塀の way-object（#1715）のシートを描く: 築地塀（tsuiji。白壁・瓦の笠・石の基礎）と板塀（itabei。こげ茶の縦板・板の笠）。

セルの並びは歩道の柵（sheetlib の sidewalk_fence_sheet）と同じ（奥の絵は行 0〜3、手前の絵は FENCE_FRONT_ROW 下）。雪の絵は無い。
立てる辺は歩道の柵と同じで、曲がり角のセルだけは版にかかわらず外側の 2 辺（wall_sides。囲いの 4 つの角が、back でも front でも閉じる）。
塀の断面を辺に沿って通し、角は 45 度で切り合わせる（_Run.prism。笠が角から飛び出さない）。続く端はタイルの外へ延ばして持ち分で切り、
続かない端は辺の手前で止める。瓦・板の間隔は 1 マスを割り切る値にして、マスをまたいでも等間隔にする。
奥の絵には奥の辺と手前の辺の塀を一緒に描き、手前の絵には手前の辺（と、北の辺の左の角の帯。_over_plate）を重ねる（別々に描くと、角の合わせ目に 1px の穴があく）。
築地塀の白壁に柱は描かない（等間隔の縦線は、等倍でガードレールの支柱に見えた）。画面に見えるのは南か東の面だけなので、東の面が見える塀
（東西の辺）は、日陰でも白壁・板と分かるように発光を足した材質にする（_Run.shaded）。
切れる端の切り口には、向きに合う明るさの板をかぶせる（_Run.cover。東を向く切り口が、雪の地で黒い点に見えた）。
寸法は temple_dims.py。
"""
import functools

import bpy
import numpy as np
import sheetlib as R
import sidewalk_lights as SL
import temple_dims as D
import wa_materials as M
import wa_lamps as WL
from mathutils import Vector
from sheetlib import cells as C
from sheetlib import core
from sheetlib import sidewalk as S
from sheetlib import station_parts as P

HALF = core.TILE / 2
LINE = HALF - D.WALL_LINE       # マスの中心から塀の線まで
PAD = S.FENCE_PAD               # 隣の塀へ続く端で、タイルの外へ延ばす量
RISE = 15 * core.SCALE          # 持ち分を上へ広げる行数（塀の上の端は地面から約 12.5px）
STONES = 8                      # 1 マスの基礎の石の数
CORNERS = ("ns", "ew")          # 出口が 2 つで曲がり角でない組
PLATE = 4                       # 木立・植え込みの足元の板が、升の左の角から外へはみ出す画素（128。greenery の mask_keep）


def _flat(name, rgb, rough=0.9, emit=0.0):
    return lambda: core.material(name, rgb, rough, emit=emit)


# (日なたの南の面, 日陰の東の面)。東の面は emit で底上げする
PLASTER = (_flat("tw_plaster", (0.92, 0.90, 0.84), emit=0.25), _flat("tw_plaster_shade", (0.92, 0.90, 0.85), emit=0.48))
STONE = WL._stone("tw_stone", (0.30, 0.295, 0.275), 0.80)
STONE_END = _flat("tw_stone_end", (0.30, 0.295, 0.275), emit=0.28)      # *_END は、東を向く切り口
# 笠の瓦は、駅舎・旅館・本堂の屋根と同じ共有の色（shared_parts.STATION_KAWARA）
TILE_FACE, TILE_RIB, TILE_CAP = (functools.partial(P.make, m) for m in (P.KAWARA, P.KAWARA_RIB, P.KAWARA_CAP))
TILE_END = _flat("tw_tile_end", P.KAWARA_CAP[2], 0.7, 0.30)
EAVE = _flat("tw_eave", (0.155, 0.16, 0.175))                       # 軒の下の陰
BOARD = (_flat("tw_board", (0.200, 0.106, 0.057), emit=0.10), _flat("tw_board_shade", (0.200, 0.106, 0.057), emit=0.30))
SEAM = (_flat("tw_seam", (0.066, 0.035, 0.020), emit=0.08), _flat("tw_seam_shade", (0.066, 0.035, 0.020), emit=0.25))   # 板の重なりの陰
CAP_HI = _flat("tw_cap_hi", (0.47, 0.445, 0.40), emit=0.12)         # 風雨にさらされた笠の板
CAP_LO = _flat("tw_cap_lo", (0.33, 0.31, 0.275), emit=0.10)
CAP_RIDGE = _flat("tw_cap_ridge", (0.56, 0.535, 0.49), emit=0.12)
CAP_END = _flat("tw_cap_end", (0.47, 0.445, 0.40), emit=0.35)


def wall_sides(name, version):
    """塀を立てる辺。曲がり角のセル（つながる向きが隣り合う 2 つ）は、版にかかわらず外側の 2 辺"""
    exits = C.exits_of(name)
    if len(exits) == 2 and "".join(d for d in "nsew" if d in exits) not in CORNERS:
        return "".join(d for d in "nsew" if d not in exits)
    return S.fence_sides(name, version)


class _Run:
    """1 つの辺に沿う塀の座標。t は辺に沿う向き（南北の辺は x、東西の辺は y）、u は塀の線から外側への距離"""

    def __init__(self, side, sides, exits):
        self.along_x, self.sign = side in "ns", 1 if side in "ne" else -1
        self.axis = 0 if self.along_x else 1  # 塀に沿う世界の軸
        self.shaded = not self.along_x        # 画面に見えるのが日陰の東の面か
        self.kind = ["corner" if d in sides else "open" if d in exits else "end" for d in ("we" if self.along_x else "sn")]

    def limit(self, k, u, gap):
        """端 k（0 = t の小さい側、1 = 大きい側）の t。角は切り合わせの 45 度の面、切れる端は辺から gap"""
        return {"corner": LINE + u, "open": HALF + PAD, "end": HALF - gap}[self.kind[k]] * (1 if k else -1)

    def prism(self, profile, t0=-99.0, t1=99.0, gap=D.END_BODY):
        """断面 profile（[(u, 高さ)] の凸の多角形）を t0〜t1 に通した形。端を越える分は端で止める。何も残らなければ None"""
        rows = [[min(max(t, self.limit(0, u, gap)), self.limit(1, u, gap)) for u, _ in profile] for t in (t0, t1)]
        if max(b - a for a, b in zip(*rows)) < 1e-4:
            return None
        verts = []
        for row in rows:
            for t, (u, z) in zip(row, profile):
                a = self.sign * (LINE + u)
                verts.append(Vector((t, a, z) if self.along_x else (a, t, z)))
        n = len(profile)
        return verts, [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]

    def bar(self, width, z0, z1, *span, gap=D.END_BODY):
        w = width / 2
        return self.prism([(-w, z0), (w, z0), (w, z1), (-w, z1)], *span, gap=gap)

    def cover(self, mats, profile, gap=D.END_BODY):
        """切れる端の、画面に見える切り口（南北の辺は東、東西の辺は南）にかぶせる薄い板。mats = (南を向くときの材質, 東を向くとき)"""
        k = 1 if self.along_x else 0
        if self.kind[k] != "end":
            return []
        t = self.limit(k, 0, gap)
        span = (t - 0.02, 99.0) if k else (-99.0, t + 0.02)
        return [(mats[k], self.prism(profile, *span, gap=gap - 0.004))]

    def strips(self, count, share):
        """1 マスを count に割った帯 [(t0, t1, 濃いほうか)]。share は明るい帯の割合。マスの外へ延ばす分も同じ間隔"""
        step = core.TILE / count
        for k in range(-2, count + 2):
            t = -HALF + step * k
            yield t, t + step * share, False
            yield t + step * share, t + step, True


def _rect(width, z0, z1):
    return [(-width / 2, z0), (width / 2, z0), (width / 2, z1), (-width / 2, z1)]


def _roof(r, width, eave, top, count, share, hi, lo, ridge, end, ridge_w, amp, red):
    """笠: 両流れの斜面（帯で 2 色）と、軒の下の陰、棟。amp・red は瓦・板の 1 枚ごとの明るさと赤みの差"""
    w, th, crest = width / 2, 0.055, top - 0.06
    out = [(EAVE, r.bar(width - 0.05, eave - th, eave - 0.005))]
    section = [(-w, eave - 0.025), (w, eave - 0.025), (w, eave), (0, crest), (-w, eave)]
    for t0, t1, dark in r.strips(count, share):
        out.append((M.wall_strip(lo if dark else hi, r.axis, count, amp, red), r.prism(section, t0, t1, D.END_GAP)))
    out.append((M.wall_strip(ridge, r.axis, 16, 0.12, 0.0), r.bar(ridge_w, crest - 0.05, top, gap=D.END_GAP)))
    return out + r.cover((hi, end), section, D.END_GAP) + r.cover((ridge, end), _rect(ridge_w, crest - 0.05, top), D.END_GAP)


def _ends(r, d, body):
    """本体と石の基礎の切り口"""
    return r.cover(body, _rect(d.t, d.base_h, d.eave_z - 0.02)) + r.cover((STONE, STONE_END), _rect(d.base_t, 0, d.base_h), D.END_BODY - 0.04)


def _tsuiji(r, d):
    out = [(M.wall_base(STONE, r.axis, STONES), r.bar(d.base_t, 0, d.base_h, gap=D.END_BODY - 0.04)),
           (M.wall_plaster(PLASTER[r.shaded], r.axis, SL.Z0 + d.base_h), r.bar(d.t, d.base_h - 0.01, d.eave_z - 0.02))]
    out += _ends(r, d, PLASTER)
    return out + _roof(r, d.roof_w, d.eave_z, d.h, 16, 0.55, TILE_FACE, TILE_RIB, TILE_CAP, TILE_END, 0.13, 0.26, 0.0)


def _itabei(r, d):
    out = [(M.wall_base(STONE, r.axis, STONES), r.bar(d.base_t, 0, d.base_h, gap=D.END_BODY - 0.04))]
    board = M.wall_strip(BOARD[r.shaded], r.axis, 16, 0.34, 0.12)
    out += [(SEAM[r.shaded] if dark else board, r.bar(d.t, d.base_h - 0.01, d.eave_z - 0.02, t0, t1)) for t0, t1, dark in r.strips(16, 0.7)]
    out += _ends(r, d, BOARD)
    return out + _roof(r, d.roof_w, d.eave_z, d.h, 8, 0.8, CAP_HI, CAP_LO, CAP_RIDGE, CAP_END, 0.12, 0.20, 0.06)


KINDS = {"tsuiji": (_tsuiji, D.TSUIJI), "itabei": (_itabei, D.ITABEI)}   # 種類 → (形, 寸法)


def _tips(on):
    """上下左右に 1 画素しか隣の無い画素（切り口や角の先に 1 画素だけ飛び出した物）"""
    return on & (sum(m.astype(int) for m in SL._sides(on)) <= 1)


def _picture(cell, runs, kind, slope):
    """塀 runs の絵（RGBA。不透明か透明だけ）"""
    shape, dims = KINDS[kind]
    n = C.CELL
    core.clear_models()
    for i, (mat, geo) in enumerate(p for r in runs for p in shape(r, dims)):
        if geo is None:
            continue
        ob = core.mesh_object(f"tw{i}", [v + Vector((0, 0, SL.Z0)) for v in geo[0]], geo[1], mat())
        core.recalc_normals(ob)
        if slope:
            core.apply_slope(ob, slope)
    im = C.load_rgba8(C.render_cell(cell)).copy()
    own = C.spread_rows(C._ground_mask(slope, None, C.ROAD_CY), up=RISE)
    if slope:
        own = C.widen_columns(own)          # 坂の上がった側の端で最後の 1 列が切れる（歩道の柵と同じ）
    on = (im[..., 3] >= S.FENCE_ALPHA) & own
    im[..., :3], _ = C.finalize(np.dstack([im[..., :3], np.full(on.shape, 255, np.uint8)]))
    im[..., 3] = np.where(on, 255, 0)
    x0 = n // 2 - 64 * core.SCALE
    on[:, x0 + 1:n - x0 - 1] &= ~_tips(on)[:, x0 + 1:n - x0 - 1]     # マスの端の列は、隣のマスの塀へ続くので残す
    im[~on] = 0
    return im


def _over_plate(front, north):
    """北の辺の塀のうち、手前のマスの右の角にあたる列を手前の絵にも描く（front を書き換える）。向こうの建物（木立・植え込み）の
    足元の板は左の角から PLATE はみ出し、手前のマスの塀の奥の絵に重なって足元に緑の点を残す。次のマスの奥の絵は、本体が道の
    つながる西の縁で切り抜くので（boden/grund.cc の clip_way_background）、板を塗り直せない。手前の絵は切り抜かれず、建物より後に
    描かれるので、ここに同じ画素を置く（#1876）。板の無い所の見た目は変わらない"""
    x1 = C.CELL // 2
    cols = slice(x1 - PLATE * core.SCALE, x1)
    front[:, cols] = np.where(front[:, cols, 3:] == 0, north[:, cols], front[:, cols])


def _shade(runs, kind, slope):
    """塀が内側の地面に落とす影の画素（本体と笠を、それぞれ 1 本の凸の形として落とす）。
    切れる端では短くする（端の先の地面に、離れた染みのように出る）"""
    gap = D.END_BODY + 0.45
    d = KINDS[kind][1]
    parts = []
    for r in runs:
        parts += [(None, r.bar(d.t, 0, d.eave_z, gap=gap)), (None, r.prism([(-d.roof_w / 2, d.eave_z), (d.roof_w / 2, d.eave_z), (0, d.h)], gap=gap))]
    return WL._shadow(parts, slope) & C.spread_rows(C._ground_mask(slope, None, C.ROAD_CY), up=2 * core.SCALE)


def sheet(name, kind, version):
    """シート name を描く。kind は KINDS の名前、version は back・front。アイコンとカーソルのセルは icons.py が書く"""
    core.set_anchor(C.ROAD_CY)
    n = C.CELL
    eevee = bpy.context.scene.eevee
    keep, eevee.taa_render_samples = eevee.taa_render_samples, 32
    out = np.zeros((2 * SL.FRONT * n, 10 * n, 4), np.uint8)
    for (r, c), (cname, exits, slope) in S._jobs().items():
        sides = wall_sides(cname, version)
        if not sides:
            continue
        back, front = (out[q * n:(q + 1) * n, c * n:(c + 1) * n] for q in (r, r + SL.FRONT))
        runs = {d: _Run(d, sides, exits) for d in sides}
        near = [runs[d] for d in sides if d in "se"]
        if len(near) < len(runs):
            back[:] = _picture(f"{name}_{cname}_back", list(runs.values()), kind, slope)
        if near:
            front[:] = _picture(f"{name}_{cname}_front", near, kind, slope)
        if "n" in sides and runs["n"].kind[0] == "open":
            _over_plate(front, _picture(f"{name}_{cname}_north", [runs["n"]], kind, slope))
        cast = [runs[d] for d in sides if d == "w"]     # 北・東の辺の影は塀の外へ、南の辺の影は塀の後ろへ落ちる
        if cast:
            WL._put_shadow(back, _shade(cast, kind, slope) & (front[..., 3] == 0))
    eevee.taa_render_samples = keep
    out[out[..., 3] == 0] = (*core.TRANSPARENT, 255)
    C.save_rgba(R.sheet_path(name + ".png"), out)
    print(f"[sheet] {name}")
