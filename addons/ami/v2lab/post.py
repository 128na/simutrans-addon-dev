"""描いた後（Blender の外。Pillow と numpy）: 縮める → 細い部品を重ねる → 透過を 0/255 に → 持ち分の菱形で切る →
検査 → シートの PNG・dat → makeobj → 確かめの画像。

  python -X utf8 addons/ami/v2lab/post.py [--flat] [--no-pak]

入力は v2lab/work/raw/（--flat は raw_flat/）。出力は v2lab/work/ の下:
  <SHEET>.png・<SHEET>.dat・<SHEET>.pak … ゲームに入れる物（pak256）
  cells/<セル>.png                        … 切ったセル（RGBA）
  view_cells.png                          … セルを 4 倍に拡大し、今の AMI の 256 のセルと並べた物
  view_chain.png                          … 直線を 3 枚つないだ物（2 倍）
  view_scenes.png                         … 斜め・曲がり・行き止まり・分岐・坂の並びと、1 タイルの絵（等倍）
  view_scenes_snow.png                    … 同じ並びの雪の絵
  check.txt                               … 検査の結果（--flat では寸法の測り）
"""
import argparse
import os
import subprocess
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

AMI_DIR = os.path.dirname(C.HERE)  # addons/ami
AMI256_SHEET = os.path.join(AMI_DIR, "src256", "ami_rail_ballast.png")
AMI256_CELLS = {"ns": (0, 2), "ew": (0, 3)}  # ami_rail_ballast.dat の image[ns]・[ew]（行, 列）。セル 512・オフセット −128,−64
GRASS = (88, 120, 64)

# ---------------------------------------------------------------- 画面への投影（render_tile.py のカメラと同じ）
_R = np.array([0.5 ** 0.5, 0.5 ** 0.5, 0.0])                       # 画面の右
_U = np.array([-0.5 * 0.5 ** 0.5, 0.5 * 0.5 ** 0.5, 3 ** 0.5 / 2])  # 画面の上


def project(x, y, z):
    """世界の点（m。x 東・y 北・z 上、原点はタイルの中心の地面）→ セルの画素（左上が 0、画素の中心は +0.5）"""
    p = np.array([x, y, z])
    return C.ANCHOR[0] + C.PX_PER_M * p.dot(_R), C.ANCHOR[1] - C.PX_PER_M * p.dot(_U)


def load(path):
    return np.asarray(Image.open(path).convert("RGBA"), dtype=np.float64) / 255.0


def shrink(a, k):
    """面積で 1/k に縮める（アルファを掛けた色で平均し、戻す）"""
    h, w = a.shape[0] // k, a.shape[1] // k
    pm = a.copy()
    pm[..., :3] *= pm[..., 3:4]
    pm = pm.reshape(h, k, w, k, 4).mean(axis=(1, 3))
    out = pm.copy()
    al = out[..., 3:4]
    out[..., :3] = np.where(al > 0, pm[..., :3] / np.maximum(al, 1e-9), 0)
    return out


def ground_mask(cell=None):
    """持ち分: 地面の菱形（坂のセルは四隅を上げた四角形）。pak256 の地面と同じ決まりで、列ごとに、列の中心で上の辺と下の辺を引き、
    上 <= y < 下 を塗る"""
    m = np.zeros((C.CELL, C.CELL), bool)
    cx, cy = C.ANCHOR
    hw, hh, h = C.CELL / 2, C.CELL / 4, C.TILE_M / 2

    def lift(x, y):  # 角の持ち上がり（px）
        return C.height(cell, x, y) * C.Z_PX_PER_M

    west, south = cy - lift(-h, -h), cy + hh - lift(h, -h)    # 画面の左の角（南西）・下の角（南東）
    east, north = cy - lift(h, h), cy - hh - lift(-h, h)      # 右の角（北東）・上の角（北西）
    ys = np.arange(C.CELL) + 0.5
    for x in range(C.CELL):
        px = x + 0.5
        if px < cx:
            t = (px - (cx - hw)) / hw
            top, bot = west + (north - west) * t, west + (south - west) * t
        else:
            t = (px - cx) / hw
            top, bot = north + (east - north) * t, south + (east - south) * t
        m[:, x] = (ys >= top - 1e-6) & (ys < bot - 1e-6)
    return m


def own_mask(cell):
    """絵を残す範囲。坂は、持ち分を上下に 2 行ずつ広げる（地面の菱形のままだと、坂と下の平地の継ぎ目に、
    4 列おきに地面の画素が出る。ゲームで確認）"""
    m = ground_mask(cell)
    if cell in C.SLOPES:
        m = np.logical_or.reduce([np.roll(m, k, 0) for k in range(-2, 3)])
    return m


def compose_cell(full, thin, cell):
    """全部の層に、細い部品の層を割合（THIN_ALPHA）で重ね、透過を 0/255 に切って、菱形の外を消す"""
    a = shrink(full, C.SUPER)
    t = shrink(thin, C.SUPER)
    thin_on = t[..., 3] >= C.THIN_ALPHA / 255.0
    if os.environ.get("V2_NO_THIN") == "1":  # 比べるとき: 細い部品の層を重ねない
        thin_on[:] = False
    a[thin_on, :3] = t[thin_on, :3]
    a[thin_on, 3] = 1.0
    mask = own_mask(cell)
    # 切る前に半透明だった画素（持ち分の中）。縁の画素で、切ると不透明か透明に倒れる。数は知らせるだけ（切った後は必ず 0/255）
    semi = int(((a[..., 3] > 0.5 / 255) & (a[..., 3] < 254.5 / 255) & mask).sum())
    opaque = a[..., 3] >= C.ALPHA_THRESHOLD / 255.0
    a[..., 3] = np.where(opaque, 1.0, 0.0)
    a[~mask, 3] = 0.0
    rgba = np.clip(np.rint(a * 255), 0, 255).astype(np.uint8)
    rgba[rgba[..., 3] == 0, :3] = 0
    return rgba, thin_on, semi


# ---------------------------------------------------------------- 検査
def special_colors():
    vals = [0x244B67, 0x395E7C, 0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xB0D2FF,
            0x7B5803, 0x8E6F04, 0xA18605, 0xB49D07, 0xC6B408, 0xD9CB0A, 0xECE20B, 0xFFF90D,
            0x57656F, 0x7F9BF1, 0xFFFF53, 0xFF211D, 0x01DD01, 0x6B6B6B, 0x9B9B9B, 0xB3B3B3, 0xC9C9C9,
            0xDFDFDF, 0xE3E3FF, 0xC1B1D1, 0x4D4D4D, 0xFF017F, 0x0101FF]  # tools/blender/sheetlib/core.py の SPECIAL と同じ
    return {((v >> 16) & 255, (v >> 8) & 255, v & 255) for v in vals}


def fix_and_check(rgba, report, name, semi_before):
    """特殊色・透過色に当たった画素は 1 だけずらして直し、数を書く。
    透過は compose_cell が必ず 0/255 に切るので、半透明は切る前の数（縁の画素）を知らせるだけにする"""
    op = rgba[..., 3] == 255
    assert not ((rgba[..., 3] > 0) & (rgba[..., 3] < 255)).any()
    sp = special_colors()
    hit_sp = 0
    near_key = 0
    for y, x in zip(*np.nonzero(op)):
        c = tuple(int(v) for v in rgba[y, x, :3])
        if c in sp:
            rgba[y, x, 2] = c[2] - 1 if c[2] > 0 else 1
            hit_sp += 1
        if sum(abs(a - b) for a, b in zip(c, C.TRANSPARENT)) <= 6:
            rgba[y, x, 0] = max(0, c[0] - 8)
            near_key += 1
    report.append(f"{name}: 不透明 {int(op.sum())} 画素、切る前に半透明だった縁の画素 {semi_before}、"
                  f"特殊色に当たって直した {hit_sp}、透過色に近くて直した {near_key}")


def chain(cells, direction, n=3):
    """直線を n 枚、本体と同じ並び（奥から）に重ねた絵。東西は 1 タイルで (+128, +64)、南北は (−128, +64)"""
    dx = 128 if direction == "ew" else -128
    w = C.CELL + abs(dx) * (n - 1)
    h = C.CELL + 64 * (n - 1)
    canvas = np.zeros((h, w, 4), np.uint8)
    x0 = 0 if dx > 0 else abs(dx) * (n - 1)
    for i in range(n):
        ox, oy = x0 + dx * i, 64 * i
        c = cells[direction]
        region = canvas[oy:oy + C.CELL, ox:ox + C.CELL]
        on = c[..., 3] == 255
        region[on] = c[on]
    return canvas, x0


# つなぎの検査の並び: 名前 → [(セル, タイルの位置 (東, 北)[, 地面の段])]。経路の順に書く
SCENES = {
    "東西の直線": [("ew", (0, 0)), ("ew", (1, 0)), ("ew", (2, 0))],
    "南北の直線": [("ns", (0, 0)), ("ns", (0, -1)), ("ns", (0, -2))],
    "画面で縦の斜め": [("d_sw", (0, 0)), ("d_ne", (-1, 0)), ("d_sw", (-1, 1)), ("d_ne", (-2, 1))],
    "画面で横の斜め": [("d_nw", (0, 0)), ("d_se", (0, 1)), ("d_nw", (1, 1)), ("d_se", (1, 2))],
    "直線から斜め": [("ew", (1, 0)), ("d_ne", (0, 0)), ("d_sw", (0, 1)), ("d_ne", (-1, 1))],
    "曲がり sw": [("ew", (-1, 0)), ("c_sw", (0, 0)), ("ns", (0, -1))],
    "曲がり se": [("ew", (1, 0)), ("c_se", (0, 0)), ("ns", (0, -1))],
    "曲がり nw": [("ew", (-1, 0)), ("c_nw", (0, 0)), ("ns", (0, 1))],
    "曲がり ne": [("ew", (1, 0)), ("c_ne", (0, 0)), ("ns", (0, 1))],
    "東西の行き止まり": [("end_e", (0, 0)), ("ew", (1, 0)), ("end_w", (2, 0))],
    "南北の行き止まり": [("end_n", (0, 0)), ("ns", (0, 1)), ("end_s", (0, 2))],
    "T字 nse": [("nse", (0, 0)), ("ns", (0, 1)), ("ns", (0, -1)), ("ew", (1, 0))],
    "T字 new": [("new", (0, 0)), ("ew", (-1, 0)), ("ew", (1, 0)), ("ns", (0, 1))],
    "T字 nsw": [("nsw", (0, 0)), ("ns", (0, 1)), ("ns", (0, -1)), ("ew", (-1, 0))],
    "T字 sew": [("sew", (0, 0)), ("ew", (-1, 0)), ("ew", (1, 0)), ("ns", (0, -1))],
    "十字": [("nsew", (0, 0)), ("ns", (0, 1)), ("ns", (0, -1)), ("ew", (-1, 0)), ("ew", (1, 0))],
    "T字の枝が曲がりへ": [("nse2", (0, 0)), ("c_nw", (1, 0)), ("ns", (1, 1)), ("ns", (0, 1)), ("ns", (0, -1))],
    "T字の枝が斜めへ": [("nse2", (0, 0)), ("d_nw", (1, 0)), ("d_se", (1, 1)), ("d_nw", (2, 1)), ("ns", (0, 1)), ("ns", (0, -1))],
    "近い斜め close1": [("close1", (0, 0)), ("d_se", (-1, 0)), ("d_se", (0, 1)), ("d_nw", (0, -1)), ("d_nw", (1, 0))],
    "近い斜め close2": [("close2", (0, 0)), ("d_sw", (0, 1)), ("d_sw", (1, 0)), ("d_ne", (0, -1)), ("d_ne", (-1, 0))],
}


for _name, (_path, _level, _high) in C.SLOPES.items():
    _dx, _dy = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}[_high]
    SCENES[f"坂 {_name}"] = [(_path, (-_dx, -_dy)), (_name, (0, 0)), (_path, (_dx, _dy), _level)]


def level_of(entry):
    return entry[2] if len(entry) > 2 else 0


def compose_scene(cells, scene):
    """本体と同じ並び（奥から）にセルを重ねる。戻り値は絵と、タイル (0, 0) のセルの左上の位置"""
    flat = [(128 * (e[1][0] + e[1][1]), 64 * (e[1][0] - e[1][1])) for e in scene]
    offs = [(x, y - C.SLOPE_PX * level_of(e)) for (x, y), e in zip(flat, scene)]
    ox, oy = -min(o[0] for o in offs), -min(o[1] for o in offs)
    canvas = np.zeros((C.CELL + max(o[1] for o in offs) + oy, C.CELL + max(o[0] for o in offs) + ox, 4), np.uint8)
    for e, (x, y), _ in sorted(zip(scene, offs, flat), key=lambda p: p[2][1]):  # 重ねる順は地面の段によらない
        c = cells[e[0]]
        region = canvas[y + oy:y + oy + C.CELL, x + ox:x + ox + C.CELL]
        on = c[..., 3] == 255
        region[on] = c[on]
    return canvas, (ox, oy)


def path_points(cell, tile, along, offset, z):
    """セルの経路の上の点（along は始点からの割合、offset は経路の左への m）を、並びの画素に直す"""
    (px, py), (dx, dy) = C.path_frame(cell, float(along))
    x = px - dy * offset + tile[0] * C.TILE_M
    y = py + dx * offset + tile[1] * C.TILE_M
    return project(x, y, z + C.height(cell, px - dy * offset, py + dx * offset))


def check_chain(cells, report):
    """並べた線路の道床の上面（端から 0.1m 内側まで）に、透ける画素が無いか。道床の縁の段は、この検査では分からない"""
    ok = True
    for label, scene in SCENES.items():
        canvas, (ox, oy) = compose_scene(cells, scene)
        miss = total = 0
        for entry in scene:
            cell, tile = entry[0], entry[1]
            # 線路がつながる隣（このタイルの経路が出る辺の側にあるタイル）
            sides = {(round(x * 2 / C.TILE_M), round(y * 2 / C.TILE_M)) for p in C.bed_paths(cell) for x, y in C.PATHS[p]}
            near = [e[1] for e in scene if (e[1][0] - tile[0], e[1][1] - tile[1]) in sides]
            for path in C.bed_paths(cell):
                # 隣が 1 つだけのタイル（並びの端）は、その側の半分だけを見る（経路の向きは並びの順と逆のことがある）
                lo, hi = 0.0, 1.0
                if len(near) == 1 and cell not in C.JUNCTIONS:
                    (ax, ay), (bx, by) = C.PATHS[path]
                    dx, dy = near[0][0] - tile[0], near[0][1] - tile[1]
                    lo, hi = (0.5, 1.0) if bx * dx + by * dy > ax * dx + ay * dy else (0.0, 0.5)
                half = C.BALLAST_TOP_HALF * (C.DIAG_BED if C.is_diagonal(path) else 1.0) - 0.1
                for along in np.linspace(lo, hi, 61):
                    for u in np.linspace(-half, half, 31):
                        px, py = path_points(path, tile, along, u, C.BALLAST_TOP_Z + level_of(entry) * C.level_m())
                        total += 1
                        miss += canvas[int(py) + oy, int(px) + ox, 3] == 0
        report.append(f"並び（{label}）の道床の上面で透ける画素: {miss} / {total} 点")
        ok &= miss == 0
    return ok


def measure_flat(cells, report):
    """平らな色の描画で、rail.md の寸法と比べる。東西のセルで、タイルの中ほど（まくらぎの間）の断面を南へなぞる"""
    # 平らな色は Emission の線形の値で描くので、PNG には sRGB に直った値で出る（0.5 は約 188）
    def srgb(v):
        return round(255 * (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055))

    flat = {k: tuple(srgb(v) for v in rgb) for k, rgb in C.FLAT_COLORS.items()}

    def cls(c):
        best = min(flat.items(), key=lambda kv: sum(abs(a - b) for a, b in zip(kv[1], c)))
        return best[0] if sum(abs(a - b) for a, b in zip(best[1], c)) < 120 else "?"

    c = cells["ew"]
    pitch = C.TILE_M / C.SLEEPERS_PER_TILE
    rows = []
    rail = ("v2_rail_head", "v2_rail_side")
    feats = [("まくらぎの端", ("v2_sleeper",), C.SLEEPER_TOP, C.SLEEPER_HALF, 0.5),
             ("道床の上面の端", ("v2_ballast",), C.BALLAST_TOP_Z, C.BALLAST_TOP_HALF, 0.0),
             ("道床の底の端", ("v2_ballast_side",), C.BALLAST_BOTTOM_Z, C.BALLAST_BOTTOM_HALF, 0.0)]
    for label, mat, z, spec_u, along_frac in feats:
        along = pitch * along_frac  # 0 はまくらぎの間、0.5 はまくらぎの中心（まくらぎの中心は ±pitch/2 から pitch おき）
        last = None
        for u in np.arange(0.0, 3.2, 0.01):
            px, py = project(along, -u, z)
            col = c[int(py), int(px)]
            if col[3] == 255 and cls(tuple(int(v) for v in col[:3])) in mat:
                last = u
        sx, sy = project(0, -spec_u, z)
        ex, ey = project(0, 0, z)
        if last is None:
            rows.append(f"| {label} | {spec_u} | 見つからない | — | ({sx - ex:.1f}, {sy - ey:.1f}) |")
        else:
            err_px = (last - spec_u) * C.PX_PER_M * (5 ** 0.5) / 2 / (2 ** 0.5)  # 断面の向きの 1m は画面で約 5.42px
            rows.append(f"| {label} | {spec_u} | {last:.2f} | {err_px:+.2f} | ({sx - ex:.1f}, {sy - ey:.1f}) |")
    report.append("寸法（東西のセル、南の側。測った値は、その材質の色が続く最後の点。ずれは断面の向きの画素）")
    report.append("| 所 | rail.md（m） | 測った（m） | ずれ（px） | rail.md の表の中心線からのずれ（px） |")
    report.append("|---|---|---|---|---|")
    report.extend(rows)
    # 細い部品（レール）が切れずに続くか: レールの頭の中心線の上の点ごとに、その画素か 1 つ下の画素（側面が映る）がレールの色か
    for side, u in (("南", -C.GAUGE_HALF), ("北", C.GAUGE_HALF)):
        hit = n = 0
        for along in np.linspace(-C.TILE_M / 2 + 1, C.TILE_M / 2 - 1, 200):
            px, py = project(along, u, C.RAIL_TOP)
            n += 1
            for dy in (0, 1):
                col = c[int(py) + dy, int(px)]
                if col[3] == 255 and cls(tuple(int(v) for v in col[:3])) in rail:
                    hit += 1
                    break
        report.append(f"レール（{side}）の中心線の上の点で、その画素か 1 つ下がレールの色: {hit} / {n} 点（切れ目が無ければ全部）")
    # 斜め: レールの中心線の上の点ごとに、線に直交する画面の向き（縦の斜めは左右、横の斜めは上下）の 1px 以内を見る
    for name in C.CELLS:
        if not C.is_diagonal(name):
            continue
        vertical = name in ("d_sw", "d_ne")
        near = ((0, 0), (-1, 0), (1, 0)) if vertical else ((0, 0), (0, 1), (0, -1))
        for u in (-C.rail_offset(name), C.rail_offset(name)):
            hit = n = 0
            for along in np.linspace(0.15, 0.85, 200):
                px, py = path_points(name, (0, 0), along, u, C.RAIL_TOP)
                n += 1
                for dx, dy in near:
                    col = cells[name][int(py) + dy, int(px) + dx]
                    if col[3] == 255 and cls(tuple(int(v) for v in col[:3])) in rail:
                        hit += 1
                        break
            report.append(f"{name} のレール（左へ {u:+.2f}m）の上の点で、1px 以内がレールの色: {hit} / {n} 点")


def rail_pixels(cell):
    """セルのレールが乗るはずの画素（分岐・近い斜めは、経路ごとの画素の和）"""
    return np.logical_or.reduce([path_rail_pixels(p) for p in C.track_paths(cell)])


def path_rail_pixels(cell):
    """レールが乗るはずの画素: 中心線（経路から C.rail_offset）が通る画素と、その 1px 下（縦寄りの区間は右）。
    行き止まりでないセル用。横寄りの区間は列ごと、縦寄りの区間は行ごとに、画素の中心の所で 1 つ選ぶ。持ち分の菱形の中だけ"""
    ext = 3.0 / C.path_length(cell)
    want = np.zeros((C.CELL, C.CELL), bool)
    for side in (1, -1):
        u = side * C.rail_offset(cell)
        pts = [path_points(cell, (0, 0), a, u, C.RAIL_TOP) for a in np.linspace(-ext, 1.0 + ext, 600)]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            flat = abs(x1 - x0) >= abs(y1 - y0) - 1e-6
            a0, a1, b0, b1 = (x0, x1, y0, y1) if flat else (y0, y1, x0, x1)
            if a0 > a1:
                a0, a1, b0, b1 = a1, a0, b1, b0
            for i in range(int(np.ceil(a0 - 0.5)), int(np.floor(a1 - 0.5)) + 1):
                j = int(np.floor(b0 + (b1 - b0) * ((i + 0.5 - a0) / (a1 - a0) if a1 > a0 else 0) + 1e-3))
                for x, y in (((i, j), (i, j + 1)) if flat else ((j, i), (j + 1, i))):
                    if 0 <= x < C.CELL and 0 <= y < C.CELL:
                        want[y, x] = True
    return want & ground_mask(cell)


def grow(m):
    """画素を周り 1px に広げる"""
    return np.logical_or.reduce([np.roll(np.roll(m, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1)])


# レールの画素が決めた位置と違ってよい所（x, y）。どれもタイルの端
EDGE_ROUNDING = {"up2_12": {(196, 98)}, "up2_3": {(189, 159), (190, 159)}, "up2_6": {(65, 159), (66, 159)}}
# dat のキーの番号と高い辺。common.SLOPES から出さずに、ここに直接書いて比べる
SLOPE_HIGH = {"12": "n", "3": "s", "6": "e", "9": "w"}


def check_slopes(cells, report):
    """坂の名前と高い辺の対応と、地面の形から上下に 2 行目まで絵が残っているか（own_mask の広げ）"""
    bad = []
    for name, (_, _, high) in C.SLOPES.items():
        ground = ground_mask(name)
        near = ground | np.roll(ground, 1, 0) | np.roll(ground, -1, 0)
        if SLOPE_HIGH[name.rsplit("_", 1)[-1].removeprefix("up")] != high:
            bad.append(f"{name}（高い辺が違う）")
        for n in (name, name + "_snow"):
            if n in cells and not ((cells[n][..., 3] == 255) & ~near).any():
                bad.append(f"{n}（地面の形の外の 2 行目に絵が無い）")
    report.append(f"坂の高い辺と継ぎ目の広げで、違うもの: {', '.join(bad) or 'なし'}")
    return not bad


def check_rails(thin_on, report):
    """細い部品の層で残った画素と、レールが乗るはずの画素を比べる（行き止まりは車止めも同じ層なので除く）。
    曲がりを含まないセル（直線・斜め・近い斜め）は全部一致しなければ落とす。曲がりを含むセル（曲がり・分岐）は、
    直線の経路の画素が欠けるか、決めた画素と出た画素が 1px より離れたら落とす。
    決めた画素も common.py から出すので、分岐の曲がりの対応（JUNCTIONS）の誤りは分からない。戻り値は合否"""
    ok = True
    for name, on in thin_on.items():
        if C.is_end(name):
            continue
        want, got = rail_pixels(name), on & ground_mask(name)
        near, near_got = grow(want), grow(got)
        report.append(f"{name} のレールの画素: 決めた位置 {int(want.sum())}、そのうち出た {int((want & got).sum())}、"
                      f"外に出た {int((got & ~want).sum())}（2px 以上離れた {int((got & ~near).sum())}）")
        if os.environ.get("V2_NO_THIN") == "1":
            continue
        paths = C.track_paths(name)
        straight = [p for p in paths if p not in C.CURVES]
        if len(straight) == len(paths):
            # 2 段の坂は、レールが画面で横か 45 度になり、タイルの端の丸めで下の画素だけ違ってよい
            diff = {(int(x), int(y)) for y, x in zip(*np.nonzero(want != got))}
            ok &= diff <= EDGE_ROUNDING.get(name, set())
        else:
            for p in straight:
                ok &= bool(got[path_rail_pixels(p)].all())
            ok &= not (got & ~near).any() and not (want & ~near_got).any()
    return ok


def check_snow(cells, thin, report):
    """雪の絵は、夏と透ける所・細い部品の画素が同じで、色が違うか"""
    bad = [n for n in C.CELLS if (thin[n] != thin[n + "_snow"]).any() or (cells[n][..., 3] != cells[n + "_snow"][..., 3]).any()]
    report.append(f"雪の絵で、夏と覆いか細い部品の画素が違うセル: {', '.join(bad) or 'なし'}")
    same = [n for n in C.CELLS if (cells[n] == cells[n + "_snow"]).all()]
    report.append(f"雪の絵が夏と全く同じセル: {', '.join(same) or 'なし'}")
    return not bad and not same


# ---------------------------------------------------------------- シート・dat・pak
def to_key_rgb(rgba):
    out = rgba[..., :3].copy()
    out[rgba[..., 3] == 0] = C.TRANSPARENT
    return out


def icon_cell(ew):
    """アイコン: 東西の直線のタイルの部分を縮め、草の色で埋めた 32×32 の真ん中に置いて、セルの左上に置く
    （左上 32px 角を全部塗る。v1 の check_icons.py の見方と同じ）"""
    crop = Image.fromarray(ew).crop((0, C.CELL // 2, C.CELL, C.CELL))  # 菱形のある下半分（256×128）
    tile = Image.new("RGBA", crop.size, (*GRASS, 255))
    tile.alpha_composite(crop)
    icon = Image.new("RGBA", (32, 32), (*GRASS, 255))
    icon.paste(tile.resize((32, 16), Image.LANCZOS), (0, 8))
    cell = np.zeros((C.CELL, C.CELL, 4), np.uint8)
    cell[0:32, 0:32] = np.asarray(icon)
    cell[0:32, 0:32, 3] = 255
    return cell


def write_sheet(cells):
    order = [("icon", icon_cell(cells["ew"])), ("cursor", cells["ew"])] + [(n, cells[n]) for n in C.CELLS]
    sheet = np.zeros((C.CELL * 2, C.CELL * len(order), 3), np.uint8)
    sheet[:] = C.TRANSPARENT
    col_of = {}
    for i, (name, cell) in enumerate(order):
        sheet[:C.CELL, i * C.CELL:(i + 1) * C.CELL] = to_key_rgb(cell)
        if name in C.CELLS:
            sheet[C.CELL:, i * C.CELL:(i + 1) * C.CELL] = to_key_rgb(cells[name + "_snow"])
        col_of[name] = i
    Image.fromarray(sheet).save(os.path.join(C.WORK, f"{C.SHEET}.png"))
    s = C.SHEET
    keys = [("image[ns]", "ns"), ("image[ew]", "ew"),
            ("image[n]", "end_n"), ("image[s]", "end_s"), ("image[e]", "end_e"), ("image[w]", "end_w"), ("image[-]", "single")]
    # 斜め（diagonal）と、斜めが続かない角の曲がり（image）
    for d in ("sw", "nw", "ne", "se"):
        keys += [(f"diagonal[{d}]", "d_" + d), (f"image[{d}]", "c_" + d)]
    # 分岐（T字・十字と OTRP の分岐の絵）と近い斜め
    keys += [(f"{'diagonal' if n.startswith('close') else 'image'}[{n}]", n) for n in C.JUNCTIONS]
    # 坂
    keys += [(f"{'imageup2' if level == 2 else 'imageup'}[{n.rsplit('_', 1)[-1].lstrip('up')}]", n)
             for n, (_, level, _) in C.SLOPES.items()]
    lines = [
        "# AMI v2 の試し（#495。配布しない）。シートは addons/ami/v2lab/post.py が書く",
        "obj=way", f"name={C.WAY_NAME}", "copyright=AMI v2lab (CC BY 4.0)",
        "intro_year=1900", "intro_month=1", "retire_year=2999", "retire_month=1",
        "waytype=track", "cost=15000", "maintenance=300", "topspeed=160", "system_type=0",
        f"icon=> {s}.0.{col_of['icon']}", f"cursor={s}.0.{col_of['cursor']}",
    ]
    for season in (0, 1):
        lines += [f"{key}[{season}]={s}.{season}.{col_of[cell]}" for key, cell in keys]
    with open(os.path.join(C.WORK, f"{s}.dat"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def makeobj():
    r = subprocess.run(["makeobj", "pak256", f"{C.SHEET}.pak", f"{C.SHEET}.dat"], cwd=C.WORK, capture_output=True)
    out = (r.stdout + r.stderr).decode(errors="replace")
    bad = [ln for ln in out.splitlines() if "warn" in ln.lower() or "error" in ln.lower()]
    if r.returncode != 0 or bad or not os.path.exists(os.path.join(C.WORK, f"{C.SHEET}.pak")):
        print(out)
        raise SystemExit("makeobj が失敗した")
    return out


# ---------------------------------------------------------------- 確かめの画像
def on_grass(rgba):
    bg = Image.new("RGBA", (rgba.shape[1], rgba.shape[0]), (*GRASS, 255))
    bg.alpha_composite(Image.fromarray(rgba))
    return bg.convert("RGB")


def ami_cell(name):
    """今の AMI の 256 のセルを、v2 のセルと同じ枠（256×256、タイルの中心が (128, 192)）に切る"""
    if not os.path.exists(AMI256_SHEET):
        return None
    sheet = Image.open(AMI256_SHEET).convert("RGBA")
    a = np.asarray(sheet).copy()
    key = np.all(a[..., :3] == C.TRANSPARENT, axis=-1)
    a[key, 3] = 0
    r, c = AMI256_CELLS[name]
    big = a[r * 512:(r + 1) * 512, c * 512:(c + 1) * 512]
    # dat のオフセット −128,−64: セルの (128, 64) がタイルの枠の (0, 0) に来る
    return big[64:64 + C.CELL, 128:128 + C.CELL]


def view_cells(cells, path, zoom=4):
    """上の段: v2、下の段: 今の AMI の 256（あれば）。左が南北、右が東西。4 倍（最近傍）。地面は平らな草の色"""
    rows = [[on_grass(cells["ns"]), on_grass(cells["ew"])]]
    amis = [ami_cell("ns"), ami_cell("ew")]
    if all(x is not None for x in amis):
        rows.append([on_grass(x) for x in amis])
    W = C.CELL * 2
    canvas = Image.new("RGB", (W, C.CELL // 2 * len(rows)), (255, 255, 255))
    for i, row in enumerate(rows):
        for j, im in enumerate(row):
            canvas.paste(im.crop((0, C.CELL // 2, C.CELL, C.CELL)), (j * C.CELL, i * C.CELL // 2))
    canvas.resize((canvas.width * zoom, canvas.height * zoom), Image.NEAREST).save(path)


def view_chain(cells, path):
    ims = []
    for d in ("ew", "ns"):
        canvas, _ = chain(cells, d)
        ims.append(on_grass(canvas))
    W = sum(i.width for i in ims)
    H = max(i.height for i in ims)
    out = Image.new("RGB", (W, H), (255, 255, 255))
    x = 0
    for i in ims:
        out.paste(i, (x, 0))
        x += i.width
    out.resize((W * 2, H * 2), Image.NEAREST).save(path)


def view_scenes(cells, path):
    """直線だけでない並び（SCENES）と 1 タイルだけの絵を、3 つずつ並べた絵（等倍）"""
    scenes = [sc for sc in SCENES.values() if any(e[0] not in ("ns", "ew") for e in sc)] + [[("single", (0, 0))]]
    ims = [on_grass(compose_scene(cells, sc)[0]) for sc in scenes]
    w, h = max(i.width for i in ims) + 8, max(i.height for i in ims) + 8
    out = Image.new("RGB", (w * 3, h * ((len(ims) + 2) // 3)), (255, 255, 255))
    for n, i in enumerate(ims):
        out.paste(i, (w * (n % 3), h * (n // 3)))
    out.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--flat", action="store_true", help="平らな色の描画（raw_flat/）で寸法を測る")
    ap.add_argument("--no-pak", action="store_true", help="シート・dat・makeobj を飛ばす")
    o = ap.parse_args()
    raw = os.path.join(C.WORK, "raw_flat" if o.flat else "raw")
    out_cells = os.path.join(C.WORK, "cells_flat" if o.flat else "cells")
    os.makedirs(out_cells, exist_ok=True)
    report = []
    cells = {}
    thin = {}
    ok = True
    names = [n + season for season in (("",) if o.flat else ("", "_snow")) for n in C.CELLS]
    for name in names:
        base = name.removesuffix("_snow")
        if not os.path.exists(os.path.join(raw, f"{name}.png")):
            raise SystemExit(f"[post] {name} の描いた絵が無い。--only を付けずに一度描く")
        rgba, thin[name], semi = compose_cell(load(os.path.join(raw, f"{name}.png")), load(os.path.join(raw, f"{name}_thin.png")), base)
        if not o.flat:
            fix_and_check(rgba, report, name, semi)
        report.append(f"{name}: 細い部品の層で不透明にした画素 {int(thin[name].sum())}")
        Image.fromarray(rgba).save(os.path.join(out_cells, f"{name}.png"))
        cells[name] = rgba
    ok &= check_chain(cells, report)
    ok &= check_rails({n: thin[n] for n in C.CELLS}, report)
    ok &= check_slopes(cells, report)
    if not o.flat:
        ok &= check_snow(cells, thin, report)
    if o.flat:
        measure_flat(cells, report)
        view_cells(cells, os.path.join(C.WORK, "view_cells_flat.png"))
    else:
        view_cells(cells, os.path.join(C.WORK, "view_cells.png"))
        view_chain(cells, os.path.join(C.WORK, "view_chain.png"))
        view_scenes(cells, os.path.join(C.WORK, "view_scenes.png"))
        view_scenes({n: cells[n + "_snow"] for n in C.CELLS}, os.path.join(C.WORK, "view_scenes_snow.png"))
        if not o.no_pak:
            write_sheet(cells)
            makeobj()
            report.append(f"makeobj: {C.SHEET}.pak を作った")
    name = "check_flat.txt" if o.flat else "check.txt"
    with open(os.path.join(C.WORK, name), "w", encoding="utf-8") as f:
        f.write("\n".join(report) + "\n")
    print("\n".join(report))
    if not ok:
        raise SystemExit("[post] 検査に落ちた（上の行）")


if __name__ == "__main__":
    main()
