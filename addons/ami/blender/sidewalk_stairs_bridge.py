"""歩道橋（地上から高架の歩道へ階段で上がる橋。#1596。catalog.SIDEWALK_STAIRS_BRIDGE）のシートを描く。

橋（obj=bridge）の絵で、シートは 4 行 × 20 列。行 = 夏の奥・夏の手前・雪の奥・雪の手前。列 0・1 の行 0 はアイコンとカーソル（icons.py が書く）、
列 2・3 = 南北・東西の中間、列 4〜 は端で、2 段の坂・1 段の坂・2 段の上り・1 段の上りの各 4 列（種類と向きは吊り橋の suspension_bridge.py の ENDS・DIRS）。
中間は谷の深さで絵を変えない（影を持たない）。床・階段・奥の柵・脚・地面の陰が奥の絵、手前の柵が手前の絵。

床（敷石・縁石・基盤・躯体）と柵は、高架の歩道を描く処理（sheetlib の sidewalk.py）を呼ぶ。中間のマスは高架の歩道（ami_sidewalk_elev）に
柵（ami_wall_sidewalk_single）を重ねた絵と同じになる。ここで作るのは、階段・側桁・点字ブロック・脚だけ。
階段の座標は、岸（低い側・地面に接する側）を y = -5 に置き、90 度ずつ回す（敷石の模様は世界の座標なので、物は回さず頂点を回す）。
"""
import os
import random

import bpy
import numpy as np
import sheetlib as R
from mathutils import Vector
from onsen_bridge import SHADOW_PEAK, quantize
from sheetlib import cells as C
from sheetlib import core
from sheetlib import sheetlib as L
from sheetlib import sidewalk as S
from suspension_bridge import DIRS, ENDS, TURN

N, H, E, PX = C.CELL, core.H, core.TILE / 2, core.SCALE
COLUMNS = 20
ICON_COLUMN = 13                                  # アイコンとカーソルの元の絵にする端（2 段の上りの w。段の明暗がいちばんはっきりする。icons.py の picture_keys と同じ）
OPPOSITE = {"n": "s", "s": "n", "e": "w", "w": "e"}

WALK = S.SIDEWALK_H + S.PAVING_TH                 # 床の上面
BODY = -L.ROAD_BASE_DROP - S.BASE_H - S.ELEV_BODY_D   # 躯体の下面
Q = E - S.CURB_W                                  # 敷石の半幅
LOW = 0.50                                        # 低い側の平らな所の長さ（点字ブロックの帯だけを置く）
# 上がる高さの段 → (踏み段の数, 階段の長さ)。列を固定して 6.4 × 長さ − 16 × 段 行に踏み段が並ぶ（2 段は 21 行、1 段は 36 行）。
# 低い側が手前の向き（蹴上げが見える）は、実物の段に寄せて細かくする（#1729）
FLIGHT_SEEN = {2: (14, 53 / 6.4), 1: (8, 52 / 6.4)}
# 高い側が手前の向き（踏面の先だけが細く見える）は、段を細かくすると 2 行以下になって網目に見えるので、間隔が画面で整数の行になる段数
# （2 段は 3 行おき、1 段は 9 行おき）
FLIGHT_HIDDEN = {2: (7, 53 / 6.4), 1: (4, 52 / 6.4)}
NOSE = 0.156                                      # 段鼻の滑り止めの幅（画面で 1 行）
STRINGER = 0.42                                   # 側桁の幅（柵の柱が載る）
LEG_Y = {2: (0.9, 3.7), 1: (3.7,)}                # 脚の位置
LEG_X = 4.0
FENCE_START = 3.75 + S.FENCE_POST / 2             # 柵の低い側の端（端の柱の外の面）

STEEL = ("ami_stairs_steel", (0.60, 0.61, 0.60), 0.6)
FOOT = ("ami_stairs_foot", (0.42, 0.42, 0.40), 0.9)
TREAD = ("ami_stairs_tread", (0.235, 0.232, 0.222), 0.9)
NOSING = ("ami_stairs_nosing", (0.45, 0.448, 0.43), 0.8)      # 細かい段で縞にならない明るさ（#1729）
# 蹴上げ: 日の当たる南向きと陰になる東向きで、画面の明るさが近づくように色を変える（向きは TURN の値。奥を向く面は見えない）
RISER = {0: ("ami_stairs_riser_s", (0.135, 0.134, 0.13), 0.9), 1: ("ami_stairs_riser_e", (0.36, 0.36, 0.35), 0.9)}
TACTILE = ("ami_stairs_tactile", (0.62, 0.42, 0.045), 0.9)
# 雪: 踏まれて出た滑り止めと点字ブロック（雪の上で見分けるため、夏より暗い）
NOSING_SNOW = ("ami_stairs_nosing_snow", (0.38, 0.40, 0.46), 0.9)
TACTILE_SNOW = ("ami_stairs_tactile_snow", (0.60, 0.45, 0.14), 0.9)
RISER_SNOW = {0: ("ami_stairs_riser_snow_s", (0.36, 0.39, 0.49), 0.9), 1: ("ami_stairs_riser_snow_e", (0.82, 0.87, 1.0), 0.9)}


def spin(p, turn):
    """岸を南に置いた座標 → 世界の座標（90 度の回数だけ回す）"""
    x, y, z = p
    for _ in range(turn):
        x, y = -y, x
    return Vector((x, y, z))


class End:
    """橋の端のマス。bank は岸の方角、depth は坂のマスの深さ、rise は上りの高さ"""

    def __init__(self, bank, depth, rise, snow, look):
        self.turn, self.depth, self.rise, self.snow, self.look = TURN[bank], depth, rise, snow, look
        self.low = bank[0]
        self.high = OPPOSITE[self.low]
        self.exits = "ns" if self.low in "ns" else "ew"
        self.levels = round(max(depth, rise) / H)
        away = self.turn < 2                              # 高い側（橋へ続く端）が画面の奥か
        # 奥の端は隣の絵の上に重ねない。手前の端は隣が上から描く（岸の側は、縁石の立ち上がりを見せて止める）
        self.ends = {self.low: E + (0.0 if away else 0.15), self.high: E + (0.15 if away else S.SIDEWALK_PAD)}
        self.steps, length = (FLIGHT_SEEN if away else FLIGHT_HIDDEN)[self.levels]
        self.ya, self.yb = -E + LOW, -E + LOW + length
        self.pitch, self.step = length / self.steps, rise / self.steps
        self.slope = None
        if rise:
            self.slope = lambda x, y: self.nose_line(self.along(x, y))
            self.slope.folds = [(spin((0, y, 0), self.turn), spin((0, 1, 0), self.turn)) for y in (self.ya, self.yb)]

    def along(self, x, y):
        """世界の座標 → 岸からの向きの y"""
        return (y, -x, -y, x)[self.turn]

    def nose_line(self, y):
        """段鼻をつなぐ線の高さ（上りの端の床の高さ）"""
        return self.rise * min(1.0, max(0.0, (y - self.ya) / (self.yb - self.ya)))

    def ramp(self, x, y):
        """マスの端から端への坂（持ち分に使う）"""
        return self.rise * (self.along(x, y) + E) / (2 * E)

    def mat(self, summer, snow):
        return core.make_material(snow if self.snow else summer)

    def box(self, mat, x0, x1, y0, y1, z0, z1, bent=False):
        """箱を置く。bent は段鼻の線に沿わせる"""
        v, f = core.box((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, x1 - x0, y1 - y0, z1 - z0)
        ob = core.mesh_object("stairs", [spin(p, self.turn) for p in v], f, mat)
        if bent:
            S.bend(ob, self.slope)
        return ob


# ---------------------------------------------------------------- 部品
def deck(m):
    """床と躯体。上りの端では、階段の両端の平らな所だけに床を敷く"""
    curb = m.mat(S._M_CURB, m.look["edge_snow"])
    paving = m.mat(m.look["paving"], m.look["floor_snow"])
    z0 = -L.ROAD_BASE_DROP
    flats = [m.ends] if not m.rise else [{m.low: m.ends[m.low], m.high: m.ya}, {m.low: -(m.yb + 0.3), m.high: m.ends[m.high]}]
    for ends in flats:
        S.floor_slabs(m.exits, m.slope, curb, paving, z0, ends)
        S.elev_slabs(m.exits, m.slope, ends)
    if not m.rise:
        return
    for side in "nsew":                                   # 階段の両脇の桁（間は踏み段が下がるので、床の下の躯体を通すと踏面の上へ出る）
        if side not in m.exits:
            S.elev_slabs(m.exits, m.slope, {**m.ends, side: STRINGER - E})
    for s in (-1, 1):                                     # 側桁の上面と、段より上に出る内側の面
        x0, x1 = sorted((s * E, s * (E - STRINGER)))
        m.box(curb, x0, x1, m.ya, m.yb + 0.3, z0, S.SIDEWALK_H + 0.02, bent=True)


def worn(rnd, half):
    """雪の日に、踏まれて出ている幅（左右の端を段ごとにばらす）"""
    return -half * rnd.uniform(0.52, 0.80), half * rnd.uniform(0.52, 0.80)


def stairs(m):
    """踏面・蹴上げ・段鼻の滑り止めと、上と下の点字ブロック。雪の日は踏面に雪が積もり、滑り止めは人の歩く所だけ出る"""
    rnd = random.Random(1596 + m.levels)                  # 4 向きで同じ並び
    tread = m.mat(TREAD, m.look["floor_snow"])
    riser = m.mat(RISER[m.turn % 2], RISER_SNOW[m.turn % 2])
    nosing = m.mat(NOSING, NOSING_SNOW)
    half = E - STRINGER
    # 下の帯の内側の縁。手前の岸の側は隣のマスの縁が帯にかぶる（128 は 1 行、256 は 4 行ほど）ので、その分だけ広くして、見える幅をそろえる
    edge = m.ya + (-0.2 if m.turn >= 2 else 0.0 if PX == 1 else 0.25)
    for k in range(m.steps + 1):
        y, z = m.ya + k * m.pitch, k * m.step
        if k < m.steps:
            m.box(tread, -half, half, y + 0.02 if k else min(edge, m.ya), y + m.pitch + 0.02, z + S.SIDEWALK_H - 0.1, z + WALK)
        if k:
            m.box(riser, -half, half, y, y + 0.12, z - m.step + 0.2, z + WALK - 0.005)
            if k == m.steps:                              # 最上段の角（点字ブロックまで）
                m.box(tread, -half, half, y + 0.02, y + 0.3, z + WALK - 0.02, z + WALK)
            x0, x1 = worn(rnd, half) if m.snow else (-half, half)
            m.box(nosing, x0, x1, y - 0.005, y + NOSE, z + S.SIDEWALK_H - 0.02, z + WALK + 0.006)
    tactile = m.mat(TACTILE, TACTILE_SNOW)
    for y0, y1, z in ((-m.ends[m.low], edge, 0.0), (m.yb + NOSE + 0.02, m.yb + NOSE + 0.38, m.rise)):
        x0, x1 = worn(rnd, half) if m.snow else (-half, half)
        m.box(tactile, x0, x1, y0, y1, z + WALK - 0.02, z + WALK + 0.012)


def legs(m):
    """細い鋼の脚 2 本と横梁、足元の小さい基礎"""
    steel, foot = core.make_material(STEEL), m.mat(FOOT, m.look["snow"])
    for y in LEG_Y[m.levels]:
        ground = -m.depth * (y + E) / (2 * E)
        top = m.nose_line(y) + BODY
        if top - ground < 0.5:
            continue
        for x in (-LEG_X, LEG_X):
            m.box(steel, x - 0.20, x + 0.20, y - 0.20, y + 0.20, ground - 0.1, top + 0.1)
            m.box(foot, x - 0.42, x + 0.42, y - 0.42, y + 0.42, ground - 0.3, ground + 0.16)
        m.box(steel, -LEG_X - 0.4, LEG_X + 0.4, y - 0.17, y + 0.17, top - 0.26, top + 0.12)


def ground(m):
    """地面に隠れる所の抜き（岸・このマスの地面・上りの端では先の平らな地面）"""
    hold = C._mask_materials()[None]
    faces = [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, i + 4, (i + 1) % 4 + 4, (i + 1) % 4) for i in range(4)]
    parts = [((-30, 0.0), (-E, 0.0)), ((-E, 0.0), (E, -m.depth))] + ([((E, 0.0), (30, 0.0))] if m.rise else [])
    for part in parts:
        v = [spin((x, y, z), m.turn) for y, top in part for x, z in ((-30, -20), (30, -20), (30, top), (-30, top))]
        ob = core.mesh_object("ground", v, faces, hold)
        core.recalc_normals(ob)
        ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False


# ---------------------------------------------------------------- 描く
def picture(path):
    """描いた PNG を、make_sheet と同じ決まり（持ち分・縁のしきい値・特殊色よけ）で、不透明か透明だけの絵にする"""
    im = C.load_rgba8(path).copy()
    im[C.load_rgba8(path[:-4] + "_own.png")[..., 0] < 128, 3] = 0
    rgb, _ = C.finalize(im)
    return np.dstack([rgb, np.where(im[..., 3] >= core.ALPHA_THRESHOLD, 255, 0).astype(np.uint8)])


def over(dst, path):
    if path:
        im = picture(path)
        dst[im[..., 3] > 0] = im[im[..., 3] > 0]


def shade(img, m):
    """階段の下の地面の陰: 低い側が濃く、高い側へ消える（中間のマスと高架の歩道は影を持たないので、境で切れて見えないようにする）"""
    yy, xx = np.mgrid[0:N, 0:N] + 0.5
    a, b = (xx - N / 2) / (6.4 * PX), (yy - C.ROAD_CY + PX) / (3.2 * PX)
    x, y = (a + b) / 2, (a - b) / 2
    along, across = m.along(x, y), (x, y)[m.turn % 2]
    side = np.clip((E - 0.2 - np.abs(across)) / 0.6, 0, 1)
    v = SHADOW_PEAK * np.minimum(1.0, 1.35 * np.clip((E - along) / (2 * E), 0, 1)) * side
    v = quantize(v)
    where = (np.abs(along) < E) & (np.abs(across) < E) & (img[..., 3] == 0) & (v > 0)
    img[where] = np.dstack([np.zeros((N, N, 3)), v]).astype(np.uint8)[where]


def end_floor(cname, m):
    """端のマスの床・階段・脚を描いた PNG"""
    core.clear_models()
    deck(m)
    if m.rise:
        stairs(m)
    legs(m)
    ground(m)
    path = C.render_cell(cname)
    if m.rise:
        own = C.spread_rows(C._ground_mask(m.ramp, None, C.ROAD_CY, solid=True), up=7 * PX)
        C.save_own_mask(path[:-4] + "_own.png", own)
    else:
        S._own(cname, None, S.SIDEWALK_RISE, S.SIDEWALK_ELEV_LOWER + round(16 * PX * m.depth / H))
    if m.snow:                                            # 平らな雪の床の色を、高架の歩道と同じ範囲に収める
        lo, hi, _ = m.look["snow_slope"]
        S._tone_snow_slope(path, (0, 0, 0), lo, hi, None, m.look["snow_top_min"])
    return path


def cell(cname, ribi, m, snow, look):
    """(奥の絵, 手前の絵)。m は端のマス（中間は None）"""
    back, front = np.zeros((N, N, 4), np.uint8), np.zeros((N, N, 4), np.uint8)
    fence, sides = core.make_material(S._M_FENCE, "fence"), S.fence_sides(ribi, "single")
    if m is None:
        over(back, S.toned_cell(cname, ribi, C.exits_of(ribi), None, snow, look["paving"], look["snow"], True, look["snow_slope"],
                                look["edge_snow"], look["floor_snow"], look["snow_top_min"]))
    else:
        over(back, end_floor(cname, m))
    if m and m.rise:
        edge = lambda side, sides, mat, _slope: S._fence_edge(side, sides, mat, m.slope, {m.low: FENCE_START})
        rails = S._fence_cell(cname + "_fence", sides, m.ramp, fence, edge, S.FENCE_RISE + 4 * PX)
    else:
        rails = S._fence_cell(cname + "_fence", sides, None, fence)
    over(back, rails[0])
    over(front, rails[1])
    if m and m.rise:
        shade(back, m)
    for im in (back, front):
        im[im[..., 3] == 0] = (*core.TRANSPARENT, 255)
    return back, front


def columns():
    """列 → (名前, 直線の向き, End に渡す値〔中間は None〕)"""
    out = {2: ("ns", "ns", None), 3: ("ew", "ew", None)}
    for i, (kind, depth, rise) in enumerate(ENDS):
        for j, (d, bank) in enumerate(DIRS):
            out[4 + 4 * i + j] = (f"{kind}_{d}", "ns" if d in "ns" else "ew", (bank, depth, rise))
    return out


def sheet(name, look):
    """シート name を描く。look は高架の歩道の床の材質と雪の色（render.py の SIDEWALK_DECK_LOOK）"""
    core.set_anchor(C.ROAD_CY)
    out = np.zeros((4 * N, COLUMNS * N, 4), np.uint8)
    out[...] = (*core.TRANSPARENT, 255)
    with core.named_materials(look["mat_skin"]):
        for c, (label, ribi, end) in columns().items():
            for snow in (0, 1):
                m = End(*end, bool(snow), look) if end else None
                for front, img in enumerate(cell(f"{name}_{label}_{snow}", ribi, m, bool(snow), look)):
                    r = 2 * snow + front
                    out[r * N:(r + 1) * N, c * N:(c + 1) * N] = img
    # アイコン・カーソルの仮の絵（icons.py が書き直す）: 階段の見える端の、奥と手前を重ねた物
    for r in (0, 1):
        im = out[r * N:(r + 1) * N, ICON_COLUMN * N:(ICON_COLUMN + 1) * N]
        seen = (im[..., :3] != core.TRANSPARENT).any(-1) & (im[..., 3] == 255)
        for c in (0, 1):
            out[:N, c * N:(c + 1) * N][seen] = im[seen]
    core.clear_models()
    C.save_rgba(R.sheet_path(name + ".png"), out)
    print(f"[sheet] {name}")
