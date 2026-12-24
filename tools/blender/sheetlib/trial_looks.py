"""見た目の試し（#1319）。環境変数 SHEET_TRIAL に案の名前を書いたときだけ使う。無ければ、この読み込みだけでは何も変わらない。

高架の側面（sideA・sideB・sideC）: 床の縁（基盤）と桁（躯体）の面を 1 枚にそろえ、高さと横の位置で塗り分ける。深さは変えない（床の上面から 0.60 = 画面で約 5px）。
  上を向いた面は元の材質のまま。縦の面の色は、床の上面からの高さ（坂を当てる前）と、面に沿う横の位置で決める。
橋脚の足元の影（pierShadow）: 地面に落ちる影を黒の半透明で足す。太陽の向き（画面の右）へ伸び、升の中で薄れて消える。
道路の面（roadA・roadB）: 路面・走行跡・路肩の色を、升の平面の絵で 1 段（8）だけ上げ下げする。段の間の色は使わない（8 段きざみでまだらになる）。
  縁に沿う物は隣の升とつながり、分岐・交差点では升の中の決まった点（節）で出会う。
"""
import math

import bpy
import numpy as np

from .concrete_parts import CONCRETE_PIER, PX_U, PX_Z, _Nodes
from .core import SLOPE_DZ, SLOPE_DZ_REDO, TILE, material

DECK_D = 0.60  # 床の上面から桁の下端まで（BASE_H + ELEV_BODY_D）
HALF = TILE / 2


# ---------------------------------------------------------------- 高架の側面
def _tiers(N, z):
    """sideA: 段。明るい地覆（2px）・その下の影の線（1px）・一段暗い桁（2px）"""
    lip, line = N.op("GREATER_THAN", z, -2 * PX_Z), N.op("GREATER_THAN", z, -3 * PX_Z)
    return N.mix(N.mix(0.86, 0.46, line), 1.30, lip)


def _joints(N, z):
    """sideB: 桁の継ぎ目と雨だれ。横の段は無い。橋脚の真上（橋脚は升の辺に立つ）に 2px の継ぎ目と、その両脇 3px の薄い汚れ、面に 2px 幅の雨だれ"""
    _, near = N.cell(N.u, TILE, HALF)
    dirt = N.dark(0.16, N.op("LESS_THAN", near, 4 * PX_U))
    col, _ = N.cell(N.u, TILE / 32)
    h = N.hash(col, N.op("ADD", N.faces_x, 7.0))
    streak = N.dark(0.22, N.mul(N.op("LESS_THAN", h, 0.30), N.op("LESS_THAN", z, -PX_Z)))
    return N.mul(1.06, dirt, streak, N.dark(0.55, N.op("LESS_THAN", near, PX_U)))


def _brackets(N, z):
    """sideC: 張り出した床版と持ち送り。明るい床の縁（2px）の下を深い陰にし、16px おきに 4px 幅の持ち送りを出す"""
    _, near = N.cell(N.u, 2.5, 1.25)
    rib = N.op("GREATER_THAN", near, 1.25 - 2 * PX_U)
    return N.mix(N.mix(0.55, 0.98, rib), 1.22, N.op("GREATER_THAN", z, -2 * PX_Z))


def _tiers2(N, z):
    """sideA2: 段の影の線を 2px にした物（明るい地覆 2px・影 2px・桁 1px。床の深さが約 5px なので桁は 1px しか残らない）"""
    lip, line = N.op("GREATER_THAN", z, -2 * PX_Z), N.op("GREATER_THAN", z, -4 * PX_Z)
    return N.mix(N.mix(0.86, 0.46, line), 1.30, lip)


SIDES = {"sideA": _tiers, "sideA2": _tiers2, "sideB": _joints, "sideC": _brackets}


def side_material(look, spec, tag, top=0.0, rgb=CONCRETE_PIER):
    """spec（材質の組か、材質を返す関数）の写しで、縦の面だけを案の塗り分けにした材質を返す関数。top は床の上面の高さ"""
    name = f"trial_{look}_{tag}"

    def make():
        if name in bpy.data.materials:
            return bpy.data.materials[name]
        m = (spec() if callable(spec) else material(*spec)).copy()
        m.name = name
        m[SLOPE_DZ] = m[SLOPE_DZ_REDO] = True
        tree = m.node_tree
        N = _Nodes(tree)
        side = N.scaled(rgb, SIDES[look](N, N.op("SUBTRACT", N.z, top)))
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


# ---------------------------------------------------------------- 道路の面
REACH, DENSITY = 6.0, 40  # 平面の絵の範囲（升の中心から）と 1 単位の画素数
SIZE = int(2 * REACH * DENSITY)
_axis = (np.arange(SIZE) + 0.5) / DENSITY - REACH
X, Y = np.meshgrid(_axis, _axis)  # 行が y、列が x（bpy の画像は下の行から並ぶ）
EDGES = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}


def _exits(paths):
    """経路が升の辺を出る向き（n・s・e・w）。経路の端は升の外まで延びているので、辺を横切る点を見る"""
    out = set()
    for path in paths:
        pts = [np.array((p[0], p[1]), float) for p in path]
        for seq in (pts, pts[::-1]):
            if np.abs(seq[0]).max() < HALF - 0.01:  # 行き止まり・枝の、升の中の端
                continue
            for a, b in zip(seq, seq[1:]):  # 端からたどり、升に入る所
                lo, hi = 0.0, 1.0
                for v, w in zip(a, b - a):
                    if abs(w) > 1e-9:
                        t = sorted(((-HALF - v) / w, (HALF - v) / w))
                        lo, hi = max(lo, t[0]), min(hi, t[1])
                    elif abs(v) > HALF:
                        lo, hi = 1.0, 0.0
                if lo < hi:
                    p = a + (b - a) * lo
                    out.add(min(EDGES, key=lambda k: np.hypot(*(p - np.array(EDGES[k]) * HALF))))
                    break
    return out


def _signed(path):
    """折れ線からの符号つきの距離（進む向きの右が正）"""
    best, sign = np.full_like(X, 1e9), np.ones_like(X)
    for a, b in zip(path, path[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy)
        if n < 1e-6:
            continue
        t = np.clip(((X - a[0]) * dx + (Y - a[1]) * dy) / n, 0, n)
        d = np.hypot(X - a[0] - dx / n * t, Y - a[1] - dy / n * t)
        near = d < best
        best, sign = np.where(near, d, best), np.where(near, np.sign((X - a[0]) * dy - (Y - a[1]) * dx), sign)
    return best * sign


def _near_side(e):
    """升の辺 e で、画面の手前の側（東か南）へ向く単位ベクトル"""
    return np.array((1, 0) if e in "ns" else (0, -1))


def _lateral(paths, exits, k):
    """1 本道の升の、手前の側が正になる横の位置（直線の升での値に直す）。曲がりで手前の側が入れ替わる升は None"""
    d = _signed(paths[0]) / k
    at = lambda e: d[tuple(int((v + REACH) * DENSITY) for v in (np.array(EDGES[e]) * HALF + _near_side(e))[::-1])]
    s = [at(e) > 0 for e in exits]
    return None if len(set(s)) > 1 else d if s[0] else -d


def _box(x0, x1, y0, y1):
    return (X > x0) & (X < x1) & (Y > y0) & (Y < y1)


TRENCH, TRENCH_W = 4.15, 0.80  # 掘り返しの跡の中心（中央線から。白線の外の路肩）と幅（画面の縦で 5px）


def _trench(paths, exits, k):
    """roadA: 路肩に沿う掘り返しの跡（埋め戻した新しい舗装。1 段暗い）が升から升へ通り、交差点の中で直角に出会う。
    升ごとに同じ所へ出る四角い跡は入れない（直線で並んで見える）"""
    step, u, w = np.zeros_like(X), TRENCH, TRENCH_W / 2
    if len(exits) > 2:
        ends = {"n": _box(u - w, u + w, -u - w, 9), "s": _box(u - w, u + w, -9, -u + w),
                "e": _box(u - w, 9, -u - w, -u + w), "w": _box(-9, u + w, -u - w, -u + w)}
        for e in exits:
            step[ends[e]] = -1
    elif exits:
        d = _lateral(paths, exits, k)
        if d is not None:
            step[np.abs(d - u) < w] = -1
    return step


def _repave(paths, exits, k):
    """roadB: 大きい面の打ち替え。片側の車線が新しい舗装（1 段暗い）、交差点の中は明るい舗装の面で、升を通る車の跡が 1 段暗い帯で残る"""
    step = np.zeros_like(X)
    if len(exits) > 2:
        step[:] = 1
        for a, on in ((np.abs(X), exits & {"n", "s"}), (np.abs(Y), exits & {"e", "w"})):
            if len(on) == 2:
                step[(a > 0.90) & (a < 2.45)] = 0
                break
    elif exits:
        d = _lateral(paths, exits, k)
        if d is not None:
            step[(d > 0.0) & (d < 3.45)] = -1
    return step


ROADS = {"roadA": _trench, "roadB": _repave}


def road_skin(look, levels, grays):
    """描き分けの "surface_trial" に渡す関数を作る。levels: 部品の名前 → 今の段（ゲームの画面での明るさ）。grays: 段 → 材質の色"""
    keys = {}

    def skin(paths, scale, lane):
        exits = _exits(paths)
        key = (tuple(tuple((round(p[0], 3), round(p[1], 3)) for p in q) for q in paths), round(lane, 4))
        n = keys.setdefault(key, len(keys))

        def paint(part, level):
            def make():
                name = f"trial_{look}_{level}_{part}_{n}"
                if name in bpy.data.materials:
                    return bpy.data.materials[name]
                step = ROADS[look](paths, exits, lane)
                rgb = np.ones((SIZE, SIZE, 4), np.float32)
                for s in (-1, 0, 1):
                    rgb[step == s, :3] = grays[min(max(level + 8 * s, min(grays)), max(grays))]
                img = bpy.data.images.new(name, SIZE, SIZE, float_buffer=True, is_data=True)
                img.pixels.foreach_set(rgb.ravel())
                img.pack()
                m = bpy.data.materials.new(name)
                m.use_nodes = True
                t = m.node_tree
                bsdf = t.nodes["Principled BSDF"]
                bsdf.inputs["Roughness"].default_value, bsdf.inputs["Specular IOR Level"].default_value = 0.9, 0.0
                place, tex = t.nodes.new("ShaderNodeMapping"), t.nodes.new("ShaderNodeTexImage")
                place.inputs["Scale"].default_value = (1 / (2 * REACH), 1 / (2 * REACH), 0)
                place.inputs["Location"].default_value = (0.5, 0.5, 0)
                tex.image, tex.interpolation, tex.extension = img, "Closest", "EXTEND"
                t.links.new(t.nodes.new("ShaderNodeTexCoord").outputs["Object"], place.inputs[0])
                t.links.new(place.outputs[0], tex.inputs[0])
                t.links.new(tex.outputs[0], bsdf.inputs["Base Color"])
                return m
            return make
        return {p: paint(p, v) for p, v in levels.items()}
    return skin


# ---------------------------------------------------------------- 橋脚の足元の影
SHADOW_RUN = 1.7      # 影が伸びる長さ（x・y それぞれ。画面の右へ約 22px）
SHADOW_LEVEL = (15, 3)  # 足元と先の濃さ（31 段のうちの段の数。15 は植栽の影とほぼ同じ）
SHADOW_IN = 0.35     # 影の元の形を、橋脚の頭の幅から片側へ縮める量（基礎の幅に合わせる）
SHADOW_EDGE = 4.85    # 升の辺の手前で切る所（隣の升へはみ出さない）


BAND_LEVEL, BAND_SOFT = (7, 4), 0.32  # 床の影の帯の濃さ（中と縁。31 段のうち）と、薄い縁の幅（画面で 2px）


def _band(name, deck, diag):
    """床が地面へ落とす影の帯の縁からの距離（中が負）。deck は床の中心から縁までの長さ、diag は斜めの帯の、x か y に沿った半分の長さ。帯は太陽の向き（+x+y）へ SHADOW_RUN ずれる。
    線に沿う向きは升の辺まで塗り、隣の升の帯とつなぐ。斜めは、縦向き（sw・ne）だけが横へずれる"""
    d = np.full_like(X, 1e9)  # 帯の縁からの距離（中が負）
    s, h = SHADOW_RUN, HALF
    strip = lambda v: np.abs(v - s) - deck
    lines = {"diag_sw": (-1, 1), "diag_ne": (1, 1), "diag_nw": (1, -1), "diag_se": (-1, -1)}
    names = {"close1": ("diag_nw", "diag_se"), "close2": ("diag_ne", "diag_sw")}.get(name, (name,))
    if names[0].startswith("diag_"):
        for n in names:
            side, k = lines[n]
            at = X + Y - side * h - s if k > 0 and n in ("diag_sw", "diag_ne") else Y - X - side * h
            d = np.minimum(d, (np.abs(at) - diag) / math.sqrt(2))
        return d
    exits = ("ns" if name.endswith(("12", "3")) else "ew") if name.startswith("up") else name if set(name) <= set("nsew") else ""
    for e in exits:
        lat, out = (X, Y) if e in "ns" else (Y, X)
        out = out if e in "ne" else -out
        back = -h if len(exits) == 1 else -deck  # 行き止まりは升の全部、分岐は中心から
        d = np.minimum(d, np.maximum(strip(lat), back - out))
    return d


def pier_shadow(sheet, cells, cy, deck=None):
    """書いた橋脚のシートの透明な画素に、足元の影を足して書き直す。cells は {(行, 列): ([(中心, 向き, 沿う長さ, 横切る長さ), ...], 坂, 名前)}、
    cy は地面の菱形の中心の行。deck（_band の deck と diag）を渡すと、床の影の帯も足す"""
    from .cells import _ground_mask, _ground_mask_at, load_rgba8, save_rgba
    from .core import CELL, H, SCALE, TRANSPARENT
    out = load_rgba8(sheet).copy()
    out[(out[..., :3] == np.array(TRANSPARENT, np.uint8)).all(axis=2), 3] = 0
    px = 64 * CELL / 256 / TILE  # 1 単位の横の画素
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
        own = _ground_mask_at(slope, None, cy) if SCALE == 1 else _ground_mask(slope, None, cy)
        where = (lv > 0) & (cell[..., 3] == 0) & np.asarray(own, bool)
        cell[where] = np.dstack([np.zeros((CELL, CELL, 3), int), 255 - 8 * (31 - lv)])[where]
    save_rgba(sheet, out)
