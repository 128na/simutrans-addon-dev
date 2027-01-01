"""工事現場の土の地面（歩道の way。#2166）のシートを描く: 重機の区画（construction_yard.py）の足元と同じ色の土で、升の全面を塗る。

セルの並び・坂・画素を地面の座標（1 升 = 10。x = 東、y = 北）へ戻す式は、公園の土の園路（park_path.py）と同じ。場面は組まずに numpy で塗る。

- 縁: つながらない辺は、升の外へ不揃いに張り出す。張り出しの長さは 1 升でくり返す場から取る。歩道は直線で敷くので、広い面では列と列が
  つながらない。張り出しが隣の列の縁と、建物の敷きの縁の抜けた点を覆い、草の線を残さない。内へ削ると、建物の奥の縁に草の点線が出た（#2166）。
  つながりの無い 1 升（「-」）だけは、奥の辺の張り出しを約 1px にする（SINGLE_BACK）。
  手前の辺（南・東）の張り出しは、dat が draw_as_ding=1 のときだけ見える（0 だと、次の升の地面が後から描かれて隠れ、縁はまっすぐになる）
- 明暗: 粒は弱く、升より少し小さい大きさのゆるいむらを足す。つながりの形ごとに、升の中ほどだけむらを変える（辺の上では同じ値）
- 雪: 建物の雪（worksite.trampled）に似た、ぼけたむらで土が薄くのぞく。平らな升の雪の所は透明にして、下の雪の地面をそのまま見せる
"""
import numpy as np
import park_path as P
import sheet_rows
import sheetlib as R
from sheetlib import cells as C

CELL, HALF = C.CELL, P.HALF
SEED = 2166

# 色は画面の色（0〜255）、長さは地面の座標（1 = 画面で辺に直角に約 5.7px）
SOIL = (135, 109, 81)                            # 重機の区画の絵の、土の画素の平均
GRAIN, HUE = 0.050, 0.008                        # 粒の明るさと色の振れ
BLOTCHES = ((3.3, 0.012), (1.2, 0.010))          # むら（波長, 明るさの振れ）
OWN_BLOTCH = 0.012                               # つながりの形ごとのむら（升の中ほどだけ）
REACH = (0.12, 0.85)                             # つながらない辺の張り出し（最小, 最大）
SINGLE_BACK = 0.18                              # つながりの無い 1 升の、奥の 2 辺（北・西）の張り出し（約 1px）。この形は物の描画パスでも描かれ、隣の柵にかぶる。0 だと建物の敷きとの境に草の点が出た（#2187）
EDGE_WAVES = ((3.3, 1.0), (1.2, 0.8), (0.5, 0.6))  # 縁の出入り（波長, 重み）
# 雪
SNOW = (226, 226, 239)                           # 雪の地面の平均。土へのぼけの相手の色
SNOW_WAVES = ((5.0, 1.0), (2.8, 0.8), (1.5, 0.3))  # 土がのぞくむら（波長, 重み）
SNOW_SEED = 3031                                 # むらの種。濃い所の強さがそろい、1 升の周期の波が弱い物を 120 個から選んだ（升のくり返しが目立たない）
SNOW_OWN = 0.3                                   # つながりの形ごとのむらの重み
SNOW_SHARE, SNOW_SLOPE = 0.95, 0.24              # 土がのぞき始める面の割合と、濃くなる速さ。広くのぞかせて薄くし、白い抜けを小さくする（#2187）
SNOW_PEAK = 0.13                                 # 一番濃い所の土の割合。濃いと、広い面で斑点とくり返しが目立つ（0.34 で升のくり返しが読めた。#2187）
SNOW_TINT = (150, 140, 0)                        # 雪に混ぜる土の色。薄く混ぜると 8 段きざみで緑が赤より先に落ちて薄紫に見えるので、青を 0 にして、そうなる画素を減らす
SNOW_TEXTURE = 0.018                             # 坂に塗る雪の粒（平らな所は雪の地面が見えるので使わない）
SNOW_GRAIN = 0.35                                # 濃さの粒。薄くすると色の段の輪郭が硬い斑点に見えるので、強めに散らす
SNOW_CLEAR = 0.05                               # これより薄い所は透明（雪の地面）


def _unit(a):
    """0〜1 へそろえる。両端の 1 割ずつは頭打ちにして、出入りの幅を使い切る"""
    lo, hi = np.quantile(a, (0.1, 0.9))
    return np.clip((a - lo) / (hi - lo), 0, 1)


def _mix(waves, seed):
    """1 升でくり返すむら（標準偏差 1）"""
    a = sum(P._world_noise(w, seed + i) * k for i, (w, k) in enumerate(waves))
    return a / a.std()


class _Fields:
    """全部のセルで共有する場"""

    def __init__(self):
        self.blotch = sum(P._world_noise(w, SEED + i) * k for i, (w, k) in enumerate(BLOTCHES))
        self.grain, self.hue = (P._screen_grain(SEED + i, soft) for i, soft in ((10, 0.34), (11, 0.34)))
        self.edge = {side: _unit(_mix(EDGE_WAVES, SEED + 20 + 5 * i)) for i, side in enumerate("ne")}  # 南北の辺・東西の辺
        self.snow = _mix(SNOW_WAVES, SNOW_SEED)
        self.own = {e: (P._world_noise(4.0, SEED + 100 + i), P._world_noise(3.6, SEED + 200 + i))
                    for i, e in enumerate(sorted(set(P.CELLS.values())))}
        self.cut = np.quantile(self.snow, 1 - SNOW_SHARE)


def _reach(fields, t, axis, exits, ends):
    """辺に沿った位置 t での張り出しの長さ。ends = 辺の両端の隣（t が負の側, 正の側）。つながらない手前の端では細らせ、段を残さない"""
    line = np.full_like(t, HALF)
    f = P._sample(fields.edge[axis], *((t, line) if axis == "n" else (line, t)))
    for side, sign in zip(ends, (-1, 1)):
        if side not in exits and side in "se":
            f = f * np.clip((HALF - sign * t) / 1.5, 0, 1)
    return REACH[0] + (REACH[1] - REACH[0]) * f


def _shape(fields, x, y, exits, owned):
    """描く画素。owned = 升の持ち分"""
    ns, ew = _reach(fields, np.clip(x, -HALF, HALF), "n", exits, "we"), _reach(fields, np.clip(y, -HALF, HALF), "e", exits, "sn")
    inside = np.ones(x.shape, bool)
    for side, v, reach in (("n", y, ns), ("w", -x, ew), ("s", -y, ns), ("e", x, ew)):
        if not exits and side in "nw":
            reach = SINGLE_BACK
        inside &= v < HALF + (0 if side in exits else reach)
    return owned | inside


def _draw(fields, exits, slope, light, snow):
    """1 セル → WINDOW の大きさの色（0〜255）と、描く画素"""
    (y0, y1), (x0, x1) = P.WINDOW
    yy, xx = np.mgrid[y0:y1, x0:x1] + 0.5
    x, y = P._to_ground(xx / P.S, yy / P.S, slope)
    on = _shape(fields, x, y, exits, P._owned(slope))
    bump = np.cos(np.pi * np.clip(x, -HALF, HALF) / 10) ** 2 * np.cos(np.pi * np.clip(y, -HALF, HALF) / 10) ** 2   # 升の中ほどで 1、辺で 0
    if not snow:
        k = (1 + GRAIN * fields.grain + P._sample(fields.blotch, x, y) + OWN_BLOTCH * bump * P._sample(fields.own[exits][0], x, y)) * light
        warm = HUE * fields.hue
        rgb = np.array(SOIL) * k[..., None] * np.stack([1 + warm, np.ones_like(warm), 1 - warm], -1)
        return np.clip(rgb + 0.5, 0, 255).astype(np.uint8), on
    a = P._sample(fields.snow, x, y) + SNOW_OWN * bump * P._sample(fields.own[exits][1], x, y)
    a = np.clip((a - fields.cut) * SNOW_SLOPE, 0, 1)
    a = np.clip(a + SNOW_GRAIN * fields.grain * np.sqrt(a), 0, 1)
    if exits == "nsew":
        print(f"[snow] 土がのぞく割合 {(a[P._owned(slope)] > 0.25).mean():.0%}")              # 建物の雪（construction_yard._trample）と同じ数え方
    rgb = P._blend(SNOW, SNOW_TINT, a * SNOW_PEAK) * (1 + (light - 1) * 0.45)
    if slope:                                    # 坂の雪の地面は本体の陰影で濃い灰色になるので、持ち分は雪も塗る
        rgb = np.minimum(rgb * (1 + SNOW_TEXTURE * fields.grain[..., None]), P.SNOW_MAX)
        return np.clip(rgb + 0.5, 0, 255).astype(np.uint8), on & ((a > SNOW_CLEAR) | P._owned(slope))
    return np.clip(rgb + 0.5, 0, 255).astype(np.uint8), on & (a > SNOW_CLEAR)


def draw(path):
    fields = _Fields()
    rows = sheet_rows.SIDEWALK_SNOW_ROWS
    out = np.zeros((2 * rows * CELL, 10 * CELL, 4), np.uint8)
    jobs = {pos: (exits, None, 1.0) for pos, exits in P.CELLS.items()}
    jobs.update({(1, c): job for c, job in P.SLOPES.items()})
    (y0, y1), (x0, x1) = P.WINDOW
    for (r, c), job in jobs.items():
        for snow in (False, True):
            rgb, on = _draw(fields, *job, snow)
            y, x = (r + rows * snow) * CELL, c * CELL
            out[y + y0:y + y1, x + x0:x + x1] = np.dstack([rgb, on * np.uint8(255)])
    out[:CELL, CELL:2 * CELL] = out[:CELL, 2 * CELL:3 * CELL]
    C.save_rgb(path, C.finalize(out)[0])


def sheet(name):
    """土の地面のシート。夏の絵は行 0〜3、雪の絵は行 SIDEWALK_SNOW_ROWS 下。アイコン（0,0）は空、カーソル（0,1）は南北の直線の写し（札と一緒に icons.py が書く）"""
    draw(R.sheet_path(name + ".png"))
