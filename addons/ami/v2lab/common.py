"""v2lab の共通の値（Blender の中と外の両方から読む。bpy を使わない）。

寸法は pak256 の規格 rail.md（128-bit-net/pak256 の site/spec/rail.md、2026-12-03）の m の値をそのまま持つ。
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

# ---------------------------------------------------------------- 線路の断面（rail.md の「断面」。中心からの片側の m・高さの m）
GAUGE_HALF = 0.75      # レールの中心
RAIL_IN, RAIL_OUT = 0.70, 0.80   # レールの頭の内と外の端（幅 0.1）
RAIL_TOP = 0.0         # レールの頭（車輪の下端）= 地面の高さ
RAIL_FOOT = -0.20      # レールの下（まくらぎの上面に載せる。rail.md に無いので決めた値）
SLEEPER_HALF = 1.4     # まくらぎの長さの半分
SLEEPER_TOP = -0.20
SLEEPER_BOTTOM = -0.38  # rail.md に無い。道床に少し埋めた
SLEEPER_WIDTH = 0.34    # 線路の向きの幅。rail.md に無い（実物 0.24m × 1.40）
SLEEPERS_PER_TILE = 16  # rail.md の見本の本数。周期をタイルの 1 辺にして辺でつながる
BALLAST_TOP_HALF, BALLAST_TOP_Z = 1.8, -0.25
BALLAST_BOTTOM_HALF, BALLAST_BOTTOM_Z = 2.4, -0.6

# 斜めの道床とまくらぎの横の幅の倍率（#517、判断 227）。斜めはタイルの辺を 45 度で横切るので、
# 1/√2 にすると辺の上の断面が直線と合う。レールは実寸（軌間は車両と合わせる）
DIAG_BED = 0.5 ** 0.5

# 描く幅を広げる（画面で 1px に届かない部品）。0 なら rail.md どおり。ループで決める値なので v2lab の中で持つ
RAIL_DRAW_WIDEN = float(os.environ.get("V2_RAIL_WIDEN", "0"))

# 材質の枠（look.blend の材質の名前。人が触る）
MATERIALS = ("v2_ballast", "v2_ballast_side", "v2_sleeper", "v2_rail_head", "v2_rail_side",
             "v2_buffer", "v2_buffer_lamp")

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
CELLS = tuple(PATHS)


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


WAY_NAME = "ami_v2lab_rail"
SHEET = WAY_NAME  # シートの名前（v2lab/work/<SHEET>.png）

TRANSPARENT = (231, 255, 255)
ALPHA_THRESHOLD = 25    # これ未満は透明（AMI・iss と同じ）
THIN_ALPHA = 128        # 細い部品の層で不透明にする割合（AMI の core.THIN_ALPHA と同じ）

ORTHO_M = TILE_M * 2 ** 0.5                    # 正投影の幅（タイルの対角線 = セルの幅）
PX_PER_M = CELL / ORTHO_M                      # 画面に平行な 1m の画素
Z_PX_PER_M = PX_PER_M * (3 ** 0.5) / 2         # 高さ 1m の画素（sin60°。rail.md の 1m ≒ 5.94px）
