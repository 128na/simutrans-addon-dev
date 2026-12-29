"""景観用の送電線（#1767。ADR 0055）のシートを描く: モノレールの高架の way（電線・角の鉄塔・末端の受電設備）と、直線に立てる鉄塔の標識。

鉄塔と電線は power.py の線（今の送電線と同じ形・色・太さ）。違いは 3 つ:
  直線の way は電線だけ（鉄塔は標識で立てる）。たるみは付けない（どの直線にも標識の鉄塔を立てられるので、がいしの下と電線の高さをそろえる）
  曲がり・T 字・十字・坂は、今の送電線と同じく way の絵に鉄塔を描く（斜めの列の北東・北西だけは電線だけ。#1857）
  行き止まりは、小さな受電設備（門形の鉄構・変圧器・遮断器・低い柵。変電設備 power_yard.py と同じ部品と色）
電気はつながない飾り。高架の way なので、dat の位置合わせは地上の送電線の 32px 下（-64,-64）。
"""
from dataclasses import replace

import numpy as np
import power as K
import power_yard as PY

CELL = K.CELL
FENCE_H = 0.65                                    # 変電設備の柵（0.95）より低くして、隣に並べても二重の柵に見えにくくする
# 敷地の南北（y0, y1。東西は END の pad）。タイルの半分は 5。電線は南（y = -5）から入る形で書く。北（線と反対の側）は升の辺まで伸ばして柵を開け、
# ケーブルの溝を通す（隣に置いた変電所へ続いて見える）。5 ちょうどにすると地面が升の外へ延びる（power_yard の ground）ので少し内側
PAD_Y = (-2.2, 4.98)
DUCT = (-0.4, 0.3, 1.0)                           # ケーブルの溝のふた（x0, x1, 機器の側の端の y）
# 電圧ごとの末端の寸法: half 門形の柱の x、reach 梁の上の段ごと（上から）の留め位置、pad 敷地の x の半分、
# width 鉄構の幅、tr・bx 変圧器の倍率と x・遮断器の x
END = {"66": dict(half=2.35, reach=(1.75, 1.2, 0.65), pad=3.1, width=0.5, tr=0.55, tx=1.3, bx=-1.55),
       "275": dict(half=3.7, reach=(3.1, 2.2, 1.3), pad=4.3, width=0.7, tr=0.75, tx=1.9, bx=-2.4)}
END_SIDES = {"s": 0, "e": 1, "n": 2, "w": 3}      # 電線の来る辺 → 向き（90 度ずつ反時計回り）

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


def _end(s, lines):
    """末端の受電設備を組む関数（power_yard.Yard に部品を置く）。lines が False なら電線の無い物（どこにもつながらないマス）"""
    def build(m):
        dim = END[s.name]
        x0, x1, (y0, y1) = -dim["pad"], dim["pad"], PAD_Y
        m.ground(x0, x1, y0, y1, 0.02, PY.GRAVEL, 0.10, 6.0)
        for a in ((x0, x1, y0, y0 + 0.22), (x0, x0 + 0.22, y0, y1), (x1 - 0.22, x1, y0, y1)):
            m.ground(*a, 0.05, PY.KERB, 0.05)
        dx0, dx1, dy0 = DUCT
        for i, y in enumerate(np.arange(dy0, y1 - 0.05, 0.8)):       # ふたは 0.8 ごとに濃淡を変えて、並べた板に見せる
            m.ground(dx0, dx1, y, min(y + 0.72, y1), 0.09, PY.KERB if i % 2 else PY.FOOTING, 0.04)

        gy, half, beam = -0.6, dim["half"], s.zw(0) - 0.15     # 門形の鉄構: 南北の位置・柱の x・梁の高さ
        for x in (-half, half):
            m.lattice((x, gy, 0), (x, gy, beam + 0.8), dim["width"], (1, 0, 0))
            m.solid(x - 0.4, x + 0.4, gy - 0.4, gy + 0.4, 0, 0.22, PY.FOOTING)
        m.lattice((-half, gy, beam), (half, gy, beam), dim["width"], (0, 0, 1))

        reach = dim["reach"]                                   # 梁の上の、段ごとの留め位置（上の段ほど外）
        if lines:
            for i, k in K.lines(s):
                e = (*K.edge_point(s, "s", k, i), K.z_mast(s, i))
                if i is None:
                    m.line(e, (-half, gy, beam + 0.8), (K.THIN,))
                    continue
                a = np.array([k * reach[i], gy, beam])
                d = np.array(e, float) - a
                joint = a + d * ((s.ins + 0.13) / np.linalg.norm(d))
                m.string(tuple(a), tuple(joint))
                m.line(e, tuple(joint), s.wire)

        # 機器: 東に小さな変圧器、西に遮断器。梁から引き下げ線
        tops = m.transformer(dim["tx"], 1.45, dim["tr"])
        bx = dim["bx"]
        south, north = m.breaker(bx, 1.3)
        for dy in (-0.95, 0.95):
            m.solid(bx - 0.45, bx + 0.45, 1.3 + dy * 0.6 - 0.3, 1.3 + dy * 0.6 + 0.3, 0, 0.12, PY.FOOTING)
        for i, top in enumerate(tops):
            m.string((reach[2 - i], gy, beam), (reach[2 - i], gy, beam - 0.55))
            m.sag((reach[2 - i], gy, beam - 0.55), top, 0.3)
        for i in range(3):
            m.string((-reach[i], gy, beam), (-reach[i], gy, beam - 0.55))
        m.sag((-reach[1], gy, beam - 0.55), south, 0.3)
        m.sag(north, tops[0], 0.25)
        _fence(m, dim["pad"])
    return build


def _fence(m, pad):
    """敷地の低い柵。南の辺（電線の来る側）の中ほどは門の扉（明るい色）。北の辺は開ける（変電所の柵と二重にしない）"""
    x0, x1, y0, y1 = (v - 0.12 * np.sign(v) for v in (-pad, pad, *PAD_Y))
    post, rail = K.STEEL[2], K.STEEL[1]
    door_rail = K.STEEL[1] if m.snow else K.STEEL[0]
    for (ax, ay), (bx, by) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x0, y1), (x0, y0))):
        n = max(1, int(round(np.hypot(bx - ax, by - ay) / 1.3)))
        for i in range(n):
            p, q = (np.array([ax + (bx - ax) * j / n, ay + (by - ay) * j / n]) for j in (i, i + 1))
            door = ay == by == y0 and abs((p[0] + q[0]) / 2) <= 0.9
            m.line((*p, 0.08), (*p, FENCE_H), (post,))
            m.line((*p, FENCE_H), (*q, FENCE_H), (door_rail if door else rail,))
            m.line((*p, 0.33), (*q, 0.33), (door_rail if door else post,))
        m.ghost((ax, ay, FENCE_H), (bx, by, FENCE_H), 0.1)


def end_image(name, s, side, snow, z0=0.0):
    """末端のマスの絵（side は電線の来る辺。"" はつながり無し）。z0 は地面の高さ（高架越え用は下。s は脚を伸ばした寸法）"""
    PY.KINDS[name] = (_end(s, bool(side)), 1)
    (back, _light), = PY.draw(name, name, END_SIDES.get(side, 0), snow, fit=False)
    out = np.zeros((CELL, CELL, 3), np.uint8)
    out[:] = K.CLEAR
    down = int(round(-z0 * K.SZ))                            # 地面を下げる分だけ、絵を下へずらす
    ys, xs = np.nonzero(back[..., 3] > 0)
    out[ys + down, xs] = back[ys, xs, :3]
    return out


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
