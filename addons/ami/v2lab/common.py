"""v2lab の共通の値（Blender の中と外の両方から読む。bpy を使わない）。

平面の寸法は pak256 の規格 rail.md（128-bit-net/pak256 の site/spec/rail.md、2026-12-03）の m の値。高さ・レールの幅・斜めの幅は違う（下）。
今の AMI の道具（tools/blender/sheetlib）はタイルの 1 辺 = 10 の単位で寸法を定数に持ち、ここの値を渡せない。
寸法を設定で替えられるようにする土台は #496。それまで v2lab の中で持つ。
"""
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "work")          # git の外（.gitignore）
LOOK_BLEND = os.environ.get("V2_LOOK") or os.path.join(HERE, "look.blend")  # V2_LOOK で別の .blend（写しで試すとき）

# ---------------------------------------------------------------- タイルとセル（pak256）
TILE_M = 26.4          # タイルの 1 辺（m）。rail.md の「タイルの半幅は 13.2m」
CELL = 256             # 絵のセル（px）。makeobj pak256
ANCHOR = (128, 192)    # タイルの中心が映る画素（rail.md の「絵のセルの中の位置」の基準点）
SUPER = 4              # この倍率で描いてから面積で縮める（細い部品のため）

# ---------------------------------------------------------------- 線路の断面（中心からの片側の m・高さの m）
# 平面の寸法は rail.md（レールの幅は画面の 1px で決める。rail_pixel_shift）。高さは rail.md と違い、全部を地面の高さに薄く置く（#517、判断 235・237。
# 道床を地面より下に描くと直線と斜めの境に楔が残り、レールの頭を上げると路面軌道との継ぎ目に段が出る）
GAUGE_HALF = 0.75      # レールの中心（直線・曲がり・行き止まり。斜めは rail_offset）
RAIL_TOP = 0.0         # レールの頭（車輪の下端）= 地面の高さ
RAIL_SIDE_Z = -0.001   # 分岐と近い斜めの側面の帯の高さ。経路が交わる所で、頭の帯が上になる（ほかのセルは 0。ずらすと画素が変わる）
LAYER_STEP = 0.0005    # 分岐と近い斜めで重なる経路の高さの差（同じ高さの面が重なって斑にならないように）
BUFFER_FOOT = -0.005   # 車止めの柱の下端
SLEEPER_HALF = 1.4     # まくらぎの長さの半分
SLEEPER_TOP = -0.006
SLEEPER_BOTTOM = -0.015
SLEEPER_WIDTH = 0.34    # 線路の向きの幅。rail.md に無い（実物 0.24m × 1.40）
SLEEPERS_PER_TILE = 16  # rail.md の見本の本数。周期をタイルの 1 辺にして辺でつながる
BALLAST_TOP_HALF, BALLAST_TOP_Z = 1.8, -0.012
BALLAST_BOTTOM_HALF, BALLAST_BOTTOM_Z = 2.4, -0.02

# 斜めの横の幅の倍率（道床・まくらぎ・軌間。#517、判断 227・237）。斜めはタイルの辺を 45 度で横切るので、
# 1/√2 にすると辺の上の点が直線と合う
DIAG_BED = 0.5 ** 0.5

# 材質の枠（look.blend の材質の名前。人が触る）
# 雪の絵は、SNOW_BASES の材質を <名前>_snow に差し替えて描く（レールと車止めは夏と同じ）
SNOW_BASES = ("v2_ballast", "v2_ballast_side", "v2_sleeper")
MATERIALS = ("v2_ballast", "v2_ballast_side", "v2_sleeper", "v2_rail_head", "v2_rail_side",
             "v2_buffer", "v2_buffer_lamp") + tuple(n + "_snow" for n in SNOW_BASES)

# 平らな色の描画（--flat。寸法を測るとき）。makeobj の特殊色・透過色と当たらない色
FLAT_COLORS = {
    "v2_ballast": (0.0, 0.0, 1.0),
    "v2_ballast_side": (0.0, 0.0, 0.5),
    "v2_sleeper": (0.0, 1.0, 0.0),
    "v2_rail_head": (1.0, 0.0, 0.0),
    "v2_rail_side": (0.5, 0.0, 0.0),
    "v2_buffer": (1.0, 1.0, 0.0),
    "v2_buffer_lamp": (1.0, 0.0, 1.0),
}

# ---------------------------------------------------------------- 経路（セルごとの線路の中心線）
# 座標は m で、x が東（画面の右下）、y が北（画面の右上）。タイルの 4 辺の中点を結ぶ直線で表す。
_H = TILE_M / 2
_S, _W, _N, _E = (0.0, -_H), (-_H, 0.0), (0.0, _H), (_H, 0.0)
# セルの名前 → (始点, 終点)。斜め d_<向き> は dat の diagonal[<向き>]（その 2 辺をつなぐ）。
# 斜めの並びで模様がつながるように、向かい合う組（sw と ne、nw と se）は同じ向きに引く
PATHS = {
    "ns": (_S, _N), "ew": (_W, _E),
    "d_sw": (_S, _W), "d_ne": (_E, _N),
    "d_nw": (_W, _N), "d_se": (_S, _E),
}
# 行き止まり end_<つながる向き> は、(レールの終点, 開いた辺の中点)。レールは閉じた側の辺からタイルの 1/4 で止め、
# そこに車止めを置く（今の AMI の END_FROM_EDGE と同じ位置）。single（どこともつながらない 1 タイル）は両端に車止め
END_STOP = _H - TILE_M * 0.25  # タイルの中心から、閉じた側のレールの終点まで（m）
END_PAST = 1.0                 # 道床をレールの終点より先へ延ばす長さ（m）
PATHS.update({
    "end_n": ((0.0, -END_STOP), _N), "end_s": ((0.0, END_STOP), _S),
    "end_e": ((-END_STOP, 0.0), _E), "end_w": ((END_STOP, 0.0), _W),
    "single": ((-END_STOP, 0.0), (END_STOP, 0.0)),
})
# 曲がり c_<向き> は dat の image[<向き>]（斜めが続かない角にだけ出る）。タイルの角を中心にした半径 13.2m の円弧で、
# 2 辺には直線と同じ向き・同じ断面で入る。値は円の中心。PATHS には始点と終点を入れる
CURVES = {"c_sw": (-_H, -_H), "c_se": (_H, -_H), "c_nw": (-_H, _H), "c_ne": (_H, _H)}
PATHS.update({"c_sw": (_S, _W), "c_se": (_S, _E), "c_nw": (_W, _N), "c_ne": (_E, _N)})
# 分岐と近い斜めのセル（dat のキーの名前）→ (道床を置く経路, まくらぎとレールを置く経路)。経路は PATHS の名前で、
# 先に書いた経路ほど重なりの上に描く（直線を先に）。分岐の絵（<名前>1・2。OTRP の switch 画像）は、道床は元の T字・十字のまま、
# まくらぎとレールだけを直線と片側の曲がりにする（並びは tools/blender/sheetlib の switch_arcs と way-addon.md の 9.2）
_TEES = {"nse": ("ns", "c_ne", "c_se"), "new": ("ew", "c_ne", "c_nw"),
         "nsw": ("ns", "c_sw", "c_nw"), "sew": ("ew", "c_sw", "c_se")}
_CROSS = ("ns", "ew", "c_sw", "c_nw", "c_ne", "c_se")
JUNCTIONS = {name: (paths, paths) for name, paths in _TEES.items()}
JUNCTIONS["nsew"] = (_CROSS, _CROSS)
for _name, (_through, _a, _b) in _TEES.items():
    JUNCTIONS[_name + "1"] = (_TEES[_name], (_through, _a))
    JUNCTIONS[_name + "2"] = (_TEES[_name], (_through, _b))
JUNCTIONS["nsew1"] = (_CROSS, ("ns", "ew", "c_sw", "c_ne"))
JUNCTIONS["nsew2"] = (_CROSS, ("ns", "ew", "c_nw", "c_se"))
# 近い斜め（dat の diagonal[close1]・[close2]）: 斜め 2 本が 1 つのタイルに入る
JUNCTIONS["close1"] = (("d_nw", "d_se"), ("d_nw", "d_se"))
JUNCTIONS["close2"] = (("d_ne", "d_sw"), ("d_ne", "d_sw"))
# 坂（dat の imageup[N]・imageup2[N]。N は 12 = 北が高い、3 = 南、6 = 東、9 = 西）。名前 → (経路, 段, 高い辺)
# 1 段は画面の 32px（pak256poc の地面）。imageup は 1 段、imageup2 は 2 段
SLOPE_PX = 32
SLOPES = {f"up{'2_' if level == 2 else ''}{n}": (path, level, high)
          for level in (1, 2) for n, path, high in ((12, "ns", "n"), (3, "ns", "s"), (6, "ew", "e"), (9, "ew", "w"))}
PATHS.update({name: PATHS[path] for name, (path, _, _) in SLOPES.items()})
CELLS = tuple(PATHS) + tuple(JUNCTIONS)


def level_m():
    """坂の 1 段の高さ（m）。画面の SLOPE_PX"""
    return SLOPE_PX / Z_PX_PER_M


def height(cell, x, y):
    """セルの地面の高さ（m）。平らなセルは 0。坂はタイルの中で直線に上がり、外は辺の高さのまま"""
    if cell not in SLOPES:
        return 0.0
    _, level, high = SLOPES[cell]
    v = {"n": y, "s": -y, "e": x, "w": -x}[high]
    return level * level_m() * min(1.0, max(0.0, v / TILE_M + 0.5))


def rise(cell, direction):
    """経路を direction（単位ベクトル）へ 1m 進むと上がる高さ（m）"""
    if cell not in SLOPES:
        return 0.0
    _, level, high = SLOPES[cell]
    hx, hy = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}[high]
    return level * level_m() / TILE_M * (direction[0] * hx + direction[1] * hy)


def bed_paths(cell):
    return JUNCTIONS[cell][0] if cell in JUNCTIONS else (cell,)


def track_paths(cell):
    return JUNCTIONS[cell][1] if cell in JUNCTIONS else (cell,)


def is_end(cell):
    return cell.startswith("end_") or cell == "single"


def path_frame(cell, along):
    """経路の along（始点 0 〜 終点 1。外は延長）の点と、進む向きの単位ベクトル"""
    (ax, ay), (bx, by) = PATHS[cell]
    if cell not in CURVES:
        length = math.hypot(bx - ax, by - ay)
        d = ((bx - ax) / length, (by - ay) / length)
        return (ax + (bx - ax) * along, ay + (by - ay) * along), d
    cx, cy = CURVES[cell]
    a0 = math.atan2(ay - cy, ax - cx)
    turn = math.remainder(math.atan2(by - cy, bx - cx) - a0, 2 * math.pi)  # ±90 度
    a = a0 + turn * min(1.0, max(0.0, along))
    s = 1.0 if turn > 0 else -1.0
    d = (-math.sin(a) * s, math.cos(a) * s)
    over = (along - min(1.0, max(0.0, along))) * _H * abs(turn)  # 円弧の外はまっすぐ延ばす
    return (cx + _H * math.cos(a) + d[0] * over, cy + _H * math.sin(a) + d[1] * over), d


def path_length(cell):
    (ax, ay), (bx, by) = PATHS[cell]
    return _H * math.pi / 2 if cell in CURVES else math.hypot(bx - ax, by - ay)


def is_diagonal(cell):
    return cell.startswith("d_")


def rail_offset(cell):
    """経路の中心からレールの中心まで（m）。斜めの軌間は約 1.06m（車両の 1.5m より狭い。判断 237）"""
    return GAUGE_HALF * (DIAG_BED if is_diagonal(cell) else 1.0)


def rail_pixel_shift(direction, up=0.0):
    """レールを画面の 1px の線にするための値。経路の向き direction（単位ベクトル）の左へ 1m ずらすと、
    線が画面で何 px ずれるかを返す。横寄りの線は縦のずれ（下が +）、縦寄りの線は横のずれ（右が +）。
    頭の帯は幅 1 / |k| m、側面の帯は同じ幅で中心を 1 / k m ずらした所（画面で 1px 下か右）。up は坂の rise()"""
    dx, dy = direction
    scale = PX_PER_M * 0.5 ** 0.5
    along = (scale * (dx + dy), scale * 0.5 * (dx - dy) - up * Z_PX_PER_M)  # 画面の (右, 下)
    left = (scale * (-dy + dx), scale * 0.5 * (-dy - dx))
    if abs(along[0]) >= abs(along[1]) - 1e-6:
        return left[1] - left[0] * along[1] / along[0]
    return left[0] - left[1] * along[0] / along[1]


WAY_NAME = "ami_v2lab_rail"
SHEET = WAY_NAME  # シートの名前（v2lab/work/<SHEET>.png）

TRANSPARENT = (231, 255, 255)
ALPHA_THRESHOLD = 25    # これ未満は透明（AMI・iss と同じ）
THIN_ALPHA = 128        # 細い部品の層で不透明にする割合（AMI の core.THIN_ALPHA と同じ）

ORTHO_M = TILE_M * 2 ** 0.5                    # 正投影の幅（タイルの対角線 = セルの幅）
PX_PER_M = CELL / ORTHO_M                      # 画面に平行な 1m の画素
Z_PX_PER_M = PX_PER_M * (3 ** 0.5) / 2         # 高さ 1m の画素（sin60°。rail.md の 1m ≒ 5.94px）
