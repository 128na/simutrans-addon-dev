"""景観用の送電線（#1767。ADR 0055）のシートを描く: モノレールの高架の way（電線・角の鉄塔・末端の引留鉄塔）と、直線に立てる鉄塔の標識、末端に重ねる引き込みの電線。

鉄塔と電線は power.py の線（今の送電線と同じ形・色・太さ）。違いは 3 つ:
  直線の way は電線だけ（鉄塔は標識で立てる）。たるみは付けない（どの直線にも標識の鉄塔を立てられるので、がいしの下と電線の高さをそろえる）
  曲がり・T 字・十字・坂は、今の送電線と同じく way の絵に鉄塔を描く（斜めの列の北東・北西だけは電線だけ。#1857）
  行き止まりは、線の側だけに電線を張った引留鉄塔と、足元の砕石（#1933）。隣に何も無くても、鉄塔で終わる線に見える
引き込みの電線（lead_sheet）は、引留鉄塔から、隣のマスに建てた変電設備（power_yard.small・large）の鉄構の梁までのゆるい電線。way の末端の絵の上に重ねる。
電気はつながない飾り。高架の way なので、dat の位置合わせは地上の送電線の 32px 下（-64,-64）。
"""
from dataclasses import replace

import numpy as np
import power as K
import power_yard as PY

CELL = K.CELL
SLAB = (-2.0, 2.0, -1.9, 1.9)                     # 275kV の引留鉄塔の足元の砕石（x0, x1, y0, y1。電線が南から来る向き）。脚の細い 66kV は脚の根元の幅の比で縮める
END_SIDES = {"s": 0, "e": 1, "n": 2, "w": 3}      # 電線の来る辺 → 向き（90 度ずつ反時計回り）
LEAD_SIDES = "nswe"                               # 引き込みの電線のシートの列 = 電線の来る辺（本体の標識の image[0..3] の順）

# 隣の変電設備の鉄構の梁。power_yard.small の gantry(-3.2, -2.6, 4.0, 6.6, 0.6) を、北隣のマスに向き 1 で建てたときの、末端のマスの座標に直した物
# （柱は x = -4.0 と 2.6）。高さは地面から。2×2（power_yard.large）の手前の鉄構も同じ位置・高さ・柱の間隔なので、標識は共用（#1938。tests/test_power_scenic.py が照らす）
BEAM_X, BEAM_Y, BEAM_Z = -0.7, 6.8, 6.6
# 引き込みの電線の形（上の段から順）: off 梁の中心からの留め位置（上の段ほど外）、sag まっすぐな線からのたるみ、ins 梁の側のがいしの長さ。
# 66kV は梁の方が高いので、鉄塔の所でほぼ水平に出て、梁へ向かって上がる。高架越え用は高い所から急に下るので、鉄塔の際が真下へ落ちないように、たるみを落差のわりに小さくする
LEAD = {"66": dict(off=(2.1, 1.4, 0.7), sag=(0.3, 0.5, 0.7), ins=0.5),
        "275": dict(off=(2.75, 1.85, 0.95), sag=(0.45, 0.5, 0.55), ins=0.8),
        "275high": dict(off=(2.75, 1.85, 0.95), sag=(0.5, 0.5, 0.5), ins=0.8)}

# (行, 列): (種類, つながる辺, 坂)。位置は power.CELLS と同じ（夏が上の 4 行、雪が下の 4 行。(0, 7) はアイコン、(2, 6) はカーソル）
CELLS = {k: ("mast", *v[1:]) for k, v in K.CELLS.items() if v[0] in ("mast", "bend") and (v[2] or len(v[1]) >= 2 and v[1] not in ("ns", "ew"))}
CELLS.update({(0, 0): ("wires", "ns", None), (0, 1): ("wires", "ew", None), (0, 6): ("end", "", None),
              (0, 4): ("bend", "ne", None), (0, 5): ("bend", "nw", None),   # 斜めの列だけで使う電線だけの曲がり（#1857）
              (1, 0): ("end", "n", None), (1, 1): ("end", "e", None), (1, 2): ("end", "s", None), (1, 3): ("end", "w", None)})
ROWS, COLS = K.ROWS, K.COLS


HIGH, HIGH_LIFT = "high", 2                       # 高架越え用（鍵の末尾）と、敷く高さを上げる段数


def spec(key):
    """今の送電線の寸法で、たるみだけ無くした物（高架越え用の鍵は、同じ電圧の寸法）"""
    return replace(K.SPECS[key.removesuffix(HIGH)], sag=0.0)


def lifted(key):
    """(地面まで脚を伸ばした鉄塔の寸法, 地面の高さ z)。高架越え用は道具の「高さ」を 2 にして敷くので、絵の中の地面は 2 段下。
    電線の高さ（絵の中の z）は普通の版と同じで、腕と高さを伸ばした本物の高い鉄塔を地面に立てる"""
    s = spec(key)
    if not key.endswith(HIGH):
        return s, 0.0
    up = HIGH_LIFT * K.H
    return replace(s, height=s.height + up, arms=tuple(a + up for a in s.arms), panels=s.panels + 2, base=s.base * 1.25), -up


def _anchor(cv, s, at, lines, snow):
    """引留鉄塔と、線の側の電線・耐張がいし。電線が南から来る形で書き、at で回す。z は地面から。lines が False なら電線の無い鉄塔"""
    ax, ay, _ = at((1, 0, 0))
    K.tower(cv, s, axes=(0 if abs(ax) > abs(ay) else 90,), drop=s.ins * 0.75, snow=snow)
    for i, k in K.lines(s) if lines else ():
        x, y = K.edge_point(s, "s", k, i)
        pts = [at((x, y * u, K.z_mast(s, i))) for u in np.linspace(0, 1, 25)]
        K.wire(cv, s, pts, 0.05, ground=i is None)
        if i is not None:
            K.strain(cv, s, pts, s.ins * 0.9)


def _end(s, lines):
    """末端のマスを組む関数（power_yard.Yard に部品を置く）。lines が False なら電線の無い物（どこにもつながらないマス）"""
    def build(m):
        x0, x1, y0, y1 = (v * min(1.0, s.base / K.K275.base) for v in SLAB)
        z = -0.045 if m.snow else 0.02                          # 雪は板の厚みを無くす（側面が、白い地面との境に点線で出る）
        m.ground(x0, x1, y0, y1, z, PY.GRAVEL, 0.10, 6.0)
        for a in ((x0, x1, y0, y0 + 0.2), (x0, x1, y1 - 0.2, y1), (x0, x0 + 0.2, y0, y1), (x1 - 0.2, x1, y0, y1)):
            m.ground(*a, z + (0.005 if m.snow else 0.03), PY.KERB, 0.05)
        m.jobs.append(lambda: _anchor(m.cv, s, m.at, lines, m.snow))
        m.ghost((0, 0, 0), (0, 0, s.height), 0.6)               # 砕石に落とす影
        for i, z in enumerate(s.arms):
            m.ghost((-s.off(i), 0, z - s.ins * 0.75), (s.off(i), 0, z - s.ins * 0.75), 0.25)
    return build


def _down(z0):
    """地面を下げる分だけ、絵を下へずらす px（高架越え用）"""
    return int(round(-z0 * K.SZ))


def end_image(name, s, side, snow, z0=0.0):
    """末端のマスの絵（side は電線の来る辺。"" はつながり無し）。z0 は地面の高さ（高架越え用は下。s は脚を伸ばした寸法）"""
    PY.KINDS[name] = (_end(s, bool(side)), 1)
    (back, _light), = PY.draw(name, name, END_SIDES.get(side, 0), snow, fit=False)
    out = np.zeros((CELL, CELL, 3), np.uint8)
    out[:] = K.CLEAR
    ys, xs = np.nonzero(back[..., 3] > 0)
    out[ys + _down(z0), xs] = back[ys, xs, :3]
    return out


def lead_image(key, side):
    """引き込みの電線の絵（side は線の電線の来る辺。建物はその反対の隣）。鉄塔と線の側の電線の奥行きだけを先に入れ、その後ろに回る画素を抜く"""
    s, z0 = lifted(key)
    turn, dim = END_SIDES[side], LEAD[key]

    def at(p):
        x, y, z = p
        for _ in range(turn):
            x, y = -y, x
        return np.array([x, y, z], float)
    way, cv = (K.Canvas(dy=_down(z0)) for _ in range(2))
    _anchor(way, s, at, True, False)
    cv.z = way.z
    t = np.linspace(0, 1, 49)[:, None]
    L = s.ins * 0.9
    for i in range(3):
        for k in (-1, 1):
            a = np.array([k * s.off(i), 0, s.zw(i)])
            b = np.array([BEAM_X + k * dim["off"][i], BEAM_Y, BEAM_Z])
            p = a + (b - a) * t - np.array([0, 0, 4 * dim["sag"][i]]) * t * (1 - t)
            pts = [at(q) for q in p]
            cv.poly(pts, s.wire if len(s.wire) == 1 else (K.WIRE,), 0.05)      # ゆるい短い線なので、太い線の電圧でも 1px
            K.strain(cv, s, pts, L)
            K.strain(cv, s, pts[::-1], dim["ins"])
            joint = p[np.searchsorted(np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1)), L) + 1]      # がいしの先
            K.jumper(cv, s, at((a[0], -L, a[2])), at(joint), s.ins * 0.75)
    return cv.rgb


def cell_image(name, key, kind, exits, slope, snow, lower=0):
    s, z0 = lifted(key)
    if kind == "end":
        return end_image(name, s, exits, snow, z0)
    cv = K.Canvas(dy=lower)
    if kind == "wires":
        K.cell_wires(cv, spec(key), exits)
    else:
        K.cell_mast(cv, s, exits, slope, snow, z0, mast=kind != "bend")
    return cv.rgb


def sheet(name, key, lowered):
    """way のシート。lowered は catalog.POWER_LINE_LOWER"""
    cells = {(r, c): np.full((CELL, CELL, 3), K.CLEAR, np.uint8) for r in range(ROWS) for c in range(COLS)}
    for (r, c), (kind, exits, slope) in CELLS.items():
        for snow in (0, 1):
            cells[r + 4 * snow, c] = cell_image(name, key, kind, exits, slope, bool(snow), lowered.get((r, c), 0))
    K.save_cells(name, cells, ROWS, COLS)


def tower_sheet(name, key):
    """直線に立てる鉄塔の標識のシート: (0, 0) 南北の線・(0, 1) 東西の線・(0, 2) アイコン・(0, 3) カーソル（icons.py が書く）。
    標識は雪の絵を持てないので、夏の絵だけ"""
    s, z0 = lifted(key)
    cells = {(0, c): np.full((CELL, CELL, 3), K.CLEAR, np.uint8) for c in range(4)}
    for c, ang in ((0, 0), (1, 90)):
        cv = K.Canvas()
        K.tower(cv, s, (0, 0), z0, (ang,))
        K.hang(cv, s, np.array([0, 0, z0]), ang)
        cells[0, c] = cv.rgb
    K.save_cells(name, cells, 1, 4)


def lead_sheet(name, key):
    """引き込みの電線のシート: (0, 0)〜(0, 3) 線の電線が n・s・w・e から来る末端に重ねる絵・(0, 4) アイコン・(0, 5) カーソル（icons.py が書く）。
    標識は雪の絵を持てないので、夏の絵だけ"""
    K.save_cells(name, {(0, c): lead_image(key, side) for c, side in enumerate(LEAD_SIDES)}, 1, 6)
