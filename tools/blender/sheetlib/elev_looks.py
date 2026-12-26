"""高架の見た目（#1328。試しは #1319）: 床の側面の段と、橋脚の絵に入れる床の影。

側面の段: 床の縁（基盤）と桁（躯体）の面を 1 枚にそろえ、上から明るい地覆 2px・影の線 1px・一段暗い桁 2px に塗り分ける。
  深さは変えない（床の上面から 0.60 = 画面で約 5px）。上を向いた面は元の材質のまま。色は床の上面からの高さ（坂を当てる前）で決める。
橋脚の影: 地面に落ちる影を黒の半透明で足す。橋脚の足元の影は太陽の向き（画面の右）へ伸び、床の影の帯は線に沿って升の辺まで塗る。
"""
import functools
import math

import bpy
import numpy as np

from .concrete_parts import CONCRETE_PIER, PX_Z, _Nodes
from .core import SLOPE_DZ, SLOPE_DZ_REDO, TILE, material

REACH, DENSITY = 6.0, 40  # 影を作る平面の絵の範囲（升の中心から）と 1 単位の画素数
HALF = TILE / 2


@functools.cache
def _grid():
    """平面の絵の各画素の x と y。読み込みでは作らない（寸法の試験は numpy を代わりの物にして render を読む）"""
    axis = (np.arange(int(2 * REACH * DENSITY)) + 0.5) / DENSITY - REACH
    return np.meshgrid(axis, axis)


# ---------------------------------------------------------------- 側面の段
def side_material(spec, tag, top=0.0, rgb=CONCRETE_PIER):
    """spec（材質の組か、材質を返す関数）の写しで、縦の面だけを段の塗り分けにした材質を返す関数。top は床の上面の高さ"""
    name = f"elev_side_{tag}"

    def make():
        if name in bpy.data.materials:
            return bpy.data.materials[name]
        m = (spec() if callable(spec) else material(*spec)).copy()
        m.name = name
        m[SLOPE_DZ] = m[SLOPE_DZ_REDO] = True
        tree = m.node_tree
        N = _Nodes(tree)
        z = N.op("SUBTRACT", N.z, top)
        lip, line = N.op("GREATER_THAN", z, -2 * PX_Z), N.op("GREATER_THAN", z, -3 * PX_Z)
        side = N.scaled(rgb, N.mix(N.mix(0.86, 0.46, line), 1.30, lip))  # 地覆・影の線・桁の明るさの倍率
        base = tree.nodes["Principled BSDF"].inputs["Base Color"]
        mix = tree.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        tree.links.new(N.up, mix.inputs["Factor"])
        c = tree.nodes.new("ShaderNodeCombineColor")
        for i, v in enumerate(side):
            tree.links.new(v, c.inputs[i])
        tree.links.new(c.outputs[0], mix.inputs[6])
        if base.links:
            tree.links.new(base.links[0].from_socket, mix.inputs[7])
        else:
            mix.inputs[7].default_value = tuple(base.default_value)
        tree.links.new(mix.outputs[2], base)
        return m
    return make


# ---------------------------------------------------------------- 橋脚の影
SHADOW_RUN = 1.7      # 影が伸びる長さ（x・y それぞれ。画面の右へ約 22px）
SHADOW_LEVEL = (15, 3)  # 足元と先の濃さ（31 段のうちの段の数。15 は植栽の影とほぼ同じ）
SHADOW_IN = 0.35     # 影の元の形を、橋脚の頭の幅から片側へ縮める量（基礎の幅に合わせる）
SHADOW_EDGE = 4.85    # 升の辺の手前で切る所（隣の升へはみ出さない）


BAND_LEVEL, BAND_SOFT = (7, 4), 0.32  # 床の影の帯の濃さ（中と縁。31 段のうち）と、薄い縁の幅（画面で 2px）
BAND_INNER = -2.0  # 南北の線の帯の内側の縁（線の中心から）の上限


def _band(name, deck, diag):
    """床が地面へ落とす影の帯の縁からの距離（中が負）。deck は床の中心から縁までの長さ、diag は斜めの帯の、x か y に沿った半分の長さ。帯は太陽の向き（+x+y）へ SHADOW_RUN ずれる。
    線に沿う向きは升の辺まで塗り、隣の升の帯とつなぐ。斜めは、縦向き（sw・ne）だけが横へずれる"""
    X, Y = _grid()
    d = np.full_like(X, 1e9)  # 帯の縁からの距離（中が負）
    s, h = SHADOW_RUN, HALF
    sides = {"diag_sw": -1, "diag_ne": 1, "diag_nw": 1, "diag_se": -1}
    names = {"close1": ("diag_nw", "diag_se"), "close2": ("diag_ne", "diag_sw")}.get(name, (name,))
    if names[0].startswith("diag_"):
        for n in names:
            side = sides[n]
            if n in ("diag_sw", "diag_ne"):
                at = X + Y - side * h - s  # x+y を s だけずらす（平行移動の半分）。升の辺で直線の帯とつながる
                edge = np.maximum(np.abs(at) - diag, at + s - h)  # 線の中心から升の半分まで。越えた分は隣の升に続きを描けず、三角に欠けた
            else:
                edge = np.abs(Y - X - side * h) - diag
            d = np.minimum(d, edge / math.sqrt(2))
        return d
    exits = ("ns" if name.endswith(("12", "3")) else "ew") if name.startswith("up") else name if set(name) <= set("nsew") else ""
    for e in exits:
        lat, out = (X, Y) if e in "ns" else (Y, X)
        out = out if e in "ne" else -out
        # 行き止まりは升の全部。曲がり・分岐の枝は、ほかの腕の帯（太陽の向きへ s ずれている）の手前の縁から
        back = -h if len(exits) == 1 else -deck + (s if e in "ne" else -s)
        # 南北の線は、床の下に見える地面まで内側の縁を広げる（床の細い線路は、並べると床の縁と影の間に日なたの筋が残った）
        lo = min(s - deck, BAND_INNER) if e in "ns" else s - deck
        d = np.minimum(d, np.maximum(np.maximum(lat - s - deck, lo - lat), back - out))
    return d


def pier_shadow(sheet, cells, cy, deck=None):
    """書いた橋脚のシートの透明な画素に、足元の影を足して書き直す。cells は {(行, 列): ([(中心, 向き, 沿う長さ, 横切る長さ), ...], 坂, 名前)}、
    cy は地面の菱形の中心の行。deck（_band の deck と diag）を渡すと、床の影の帯も足す"""
    from .cells import _column_mask, _ground_mask_at, load_rgba8, save_rgba
    from .core import CELL, H, SCALE, TRANSPARENT
    out = load_rgba8(sheet).copy()
    out[(out[..., :3] == np.array(TRANSPARENT, np.uint8)).all(axis=2), 3] = 0
    px = 64 * CELL / 256 / TILE  # 1 単位の横の画素
    X, Y = _grid()
    for (r, c), (legs, slope, name) in cells.items():
        level = np.zeros_like(X)
        for q in np.linspace(1, 0.15, 40):  # 先から足元へ塗り重ねる。0 から始めると、基礎の手前の縁に暗い点線が残る
            for m, d, along, across in legs:
                n = math.hypot(d[0], d[1])
                dx, dy = X - m[0] - q * SHADOW_RUN, Y - m[1] - q * SHADOW_RUN
                on = (np.abs(dx * d[0] + dy * d[1]) < n * along / 2) & (np.abs(dx * d[1] - dy * d[0]) < n * (across / 2 - SHADOW_IN))
                level[on] = SHADOW_LEVEL[0] + (SHADOW_LEVEL[1] - SHADOW_LEVEL[0]) * q
        level[np.maximum(np.abs(X), np.abs(Y)) > SHADOW_EDGE] = 0
        if deck:
            d = _band(name, *deck)
            if (d < 1e8).any():
                level[d > 0] = 0  # 橋脚の影は床の影の中に収まる（帯の無い 1 タイルは橋脚の影だけ）
            level = np.maximum(level, np.where(d < -BAND_SOFT, BAND_LEVEL[0], np.where(d < 0, BAND_LEVEL[1], 0)))
        on = level > 0
        x, y = X[on], Y[on]
        z = np.array([slope(a, b) for a, b in zip(x, y)]) if slope else 0.0
        col = np.floor(CELL / 2 + (x + y) * px).astype(int)
        row = np.floor(cy + (x - y) * px / 2 - z * 16 * CELL / 256 / H).astype(int)
        lv = np.zeros((CELL, CELL))
        np.maximum.at(lv, (row, col), level[on])
        lv = np.round(lv).astype(int)
        lv[lv == 8] = 7  # 本体の計算が粗くなる段を避ける（cells.dither_alpha）
        cell = out[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL]
        # 道路の持ち分は手前へ半行広く、半透明だと隣の升と二重になって点線が出る。影は重ならない菱形だけに塗る
        # 256 の _ground_mask は道路の位置（ROAD_CY）で手前へ 1px、奥へ 2px 広がるので、隣の升と影が 3px 重なって斜めの暗い線になった（#1436）。
        # 列ごとの菱形（_column_mask）は隣とちょうど敷き詰まる
        own = _ground_mask_at(slope, None, cy) if SCALE == 1 else _column_mask(slope, None, cy)
        where = (lv > 0) & (cell[..., 3] == 0) & np.asarray(own, bool)
        cell[where] = np.dstack([np.zeros((CELL, CELL, 3), int), 255 - 8 * (31 - lv)])[where]
    save_rgba(sheet, out)
