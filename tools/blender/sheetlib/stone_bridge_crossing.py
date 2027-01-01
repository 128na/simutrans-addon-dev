"""運河を渡る低い桁橋の踏切（道路 × 運河）のシート（AMI。#2126）。石段の路地の石橋（幅 45%）と、歩道の橋（升いっぱい）。

跳ね橋（canal_crossing.py）と違って桁は動かない。本体は道路の乗り物が通る間だけ「開」、船が通る間は「閉」にするので、
開いた絵は橋を奥の絵（乗り物の前に描く）に、閉じた絵は同じ橋を手前の絵（船の後に描く）に置く。船は橋の下をくぐって見える。
- 水面は描かない。本体は waytype の番号順に道路 → 水の道の絵を描き、その上に踏切を重ねる（dataobj/objlist.cc）ので、
  橋の脇には下の運河の絵がそのまま見える（運河の種類ごとに水面の高さと岸が違っても合う）
- 床は、道のシートの直線のセルを写す（隣の升との継ぎ目がそろう）。写したセルの sha256 を控えに書く（踏切のほかのシートと同じ）
- 足す物: 両側の地覆と四隅の親柱、手前の桁の側面、その下の水に落ちる影（半透明の黒）
- 隣の運河の升は後から描かれ、升の外へ出た画素を消す。升いっぱいの橋は、手前の縁を内へ寄せて側面を升の中に収める
並びは canal_crossing.py と同じ（列: 南北の開・閉、東西の開・閉。行: 夏の奥・手前、雪の奥・手前）。
"""
import math
import os

import numpy as np
from sheet_rows import CROSSING_COLS, CROSSING_SNOW_ROW

from . import core as _core
from . import sheetlib as _s
from .cells import ROAD_CY, _ground_mask, load_rgba8, make_sheet, render_cell, save_rgba
from .core import CELL, TRANSPARENT, clear_models, set_anchor
from .crossing import ROAD_STAMP_SUFFIX, _road_cell
from .stone_alley import HALF_W, KX, _quads

WATER_HALF = 4.5                # 運河の口の半分（岸の内の面。canal.py の CANAL_BANK）
END = 4.75                      # 地覆の端
GIRDER_Z, SHADE_Z = -0.34, -0.72   # 桁の側面の下の縁と、影の下の縁
CURB_W, CURB_H = 0.46, 0.42     # 地覆の幅と高さ
POST_S, POST_HALF, POST_H = 4.45, 0.28, 0.78   # 親柱の位置（経路に沿う）・半幅・高さ
BLOCK = 2.375                   # 地覆と桁の石の長さ
SHADE_ALPHA = 120
DIRS = {"ns": 2, "ew": 3}       # 橋の向き → 道のシートの直線の列

# far・near: 奥と手前の縁の位置（横 u）。top・side: 地覆と親柱の上面と側面、girder: 桁の側面。雪は上面が白い。
# shade: 桁の下の影を描くか（升いっぱいの橋は升の中に 1px しか残らず、点線に見えるので描かない）
STONE = dict(shade=True, far=-HALF_W - 0.06, near=HALF_W + 0.06, top=(176, 170, 153), side=(133, 126, 110), girder=(118, 111, 95),
             snow=dict(top=(231, 231, 239), side=(158, 158, 160), girder=(128, 126, 124)))
PAVED = dict(shade=False, far=-4.95, near=4.56, top=(176, 176, 175), side=(140, 140, 141), girder=(118, 118, 120),
             snow=dict(top=(231, 231, 239), side=(158, 158, 164), girder=(128, 128, 133)))
STYLES = {"stone": STONE, "paved": PAVED}


class _Mesh:
    """経路の座標（u: 横。手前が正、s: 経路に沿う向き、z: 高さ）の角材の集まり"""

    def __init__(self, way_dir):
        self.ns, self.v, self.c = way_dir == "ns", [], []

    def _quad(self, pts, col):
        self.v.append([(u, s, z) if self.ns else (s, -u, z) for u, s, z in pts])
        self.c.append(np.array(col, float))

    def bar(self, u0, u1, s0, s1, z0, z1, top, side, block=None):
        """見えるのは上面・手前の面・見える端（南北の橋は南、東西の橋は東）。block を渡すと、その長さごとに石の継ぎ目を暗くする"""
        face, end = (0.92, 1.06) if self.ns else (1.06, 0.92)
        n = max(1, round((s1 - s0) / 0.25)) if block else 1
        ss = np.linspace(s0, s1, n + 1)
        for a, b in zip(ss, ss[1:]):
            tone, lit = 1.0, 1.0
            if block:
                at = (a + b) / 2 - s0
                joint = abs(at % block - block / 2) > block / 2 - 0.1375
                tone, lit = (0.78, 0.9) if joint else (1 + 0.05 * math.sin(int(at // block) * 2.7), 1.0)
            self._quad([(u0, a, z1), (u1, a, z1), (u1, b, z1), (u0, b, z1)], np.array(top) * lit)
            self._quad([(u1, a, z0), (u1, b, z0), (u1, b, z1), (u1, a, z1)], np.array(side) * face * tone)
        e = s0 if self.ns else s1
        self._quad([(u0, e, z0), (u1, e, z0), (u1, e, z1), (u0, e, z1)], np.array(side) * end)

    def shot(self, cname, threshold):
        clear_models()
        _quads(np.array(self.v, float), np.array(self.c, float))
        im = load_rgba8(render_cell(cname)).copy()
        im[..., 3] = np.where(im[..., 3] >= threshold, 255, 0)
        return im


def _ground_us(way_dir):
    """画素の中心が指す地面（z = 0）の点の (u, s)"""
    yy, xx = np.mgrid[0:CELL, 0:CELL] + 0.5
    a, b = (xx - CELL / 2) / KX, (yy - ROAD_CY) / (KX / 2)    # x + y と x − y
    x, y = (a + b) / 2, (a - b) / 2
    return (x, y) if way_dir == "ns" else (-y, x)


def _bridge(cname, way_dir, deck, style, snow):
    """1 つの橋 → (橋の絵, 影の画素)"""
    col = {**style, **(style["snow"] if snow else {})}
    top, side, far, near = col["top"], col["side"], style["far"], style["near"]
    u, s = _ground_us(way_dir)
    # 地面より下の物は、運河の口の内で、この升の中だけ（岸の上や隣の升に余りを出さない）
    mouth = (np.abs(s) <= WATER_HALF) & (_ground_mask(None, None, ROAD_CY) > 0)
    m = _Mesh(way_dir)
    m.bar(near - 0.3, near, -END, END, GIRDER_Z, 0.16, side, col["girder"], BLOCK)
    girder = m.shot(cname + "_girder", 128)
    m = _Mesh(way_dir)
    m.bar(near - 0.02, near, -WATER_HALF, WATER_HALF, SHADE_Z, GIRDER_Z, (0, 0, 0), (0, 0, 0))
    shade = (m.shot(cname + "_shade", 128)[..., 3] > 0) & mouth
    out = deck.copy()
    out[u > near, 3] = 0                                      # 升いっぱいの床は、手前の縁を橋の縁で切る
    layers = [(girder, (girder[..., 3] > 0) & mouth)]
    for a, b in ((far, far + CURB_W), (near - CURB_W, near)):  # 奥の縁、手前の縁の順に重ねる
        m = _Mesh(way_dir)
        m.bar(a, b, -END, END, 0.05, CURB_H, top, side, BLOCK)
        for c in (-POST_S, POST_S):
            m.bar(a - 0.03, b + 0.03, c - POST_HALF, c + POST_HALF, 0.05, POST_H, top, side)
        im = m.shot(f"{cname}_curb{'_near' if b == near else '_far'}", 110)
        layers.append((im, im[..., 3] > 0))
    for im, on in layers:
        out[on] = im[on]
    return out, shade & (out[..., 3] == 0) & style["shade"]


def stone_bridge_crossing_sheet(sheet, way_sheet, style, snow_rows):
    """低い桁橋の踏切のシート。way_sheet は床に写す道のシート（src/ の中。先に描いておく）、style は STYLES の名前、
    snow_rows は道のシートの雪の行のずらし"""
    way_png = os.path.join(_core.SRC, way_sheet)
    if not os.path.exists(way_png):
        raise SystemExit(f"[stone_bridge] 写すシートが無い（先に描く）: {way_png}")
    set_anchor(ROAD_CY)
    cells, shades, stamp = {}, {}, []
    for snow in (False, True):
        for way_dir, c in DIRS.items():
            if _core.ONLY and way_dir not in _core.ONLY:
                continue
            deck = _road_cell(way_png, snow_rows if snow else 0, c, stamp)
            cname = f"{sheet}_{'snow_' if snow else ''}{way_dir}"
            im, shade = _bridge(cname, way_dir, deck, STYLES[style], snow)
            full, none = os.path.join(_s.WORK, cname + "_full.png"), os.path.join(_s.WORK, cname + "_none.png")
            save_rgba(full, im)
            save_rgba(none, np.zeros_like(im))
            row = CROSSING_SNOW_ROW if snow else 0
            for closed in (False, True):
                at = CROSSING_COLS[(way_dir, closed)]
                cells[(row, at)], cells[(row + 1, at)] = (none, full) if closed else (full, none)
                shades[(row + closed, at)] = shade
    path = os.path.join(_s.SRC, sheet + ".png")
    make_sheet(cells, 2 * CROSSING_SNOW_ROW, 4, path)
    out = load_rgba8(path).copy()      # make_sheet は半透明を残さないので、影は書いたシートに足す
    out[(out[..., :3] == np.array(TRANSPARENT, np.uint8)).all(-1), 3] = 0
    for (r, c), shade in shades.items():
        out[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL][shade] = (0, 0, 0, SHADE_ALPHA)
    save_rgba(path, out)
    with open(os.path.join(_s.SRC, sheet + ROAD_STAMP_SUFFIX), "w", encoding="utf8", newline="\n") as f:
        f.write("".join(line + "\n" for line in stamp))
