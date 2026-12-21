"""プラットホーム（building の stop。AMI の ami_rail_platform。#691）のシート。線路の脇の低い屋根なしのホーム。

OTRP は駅の建物（type=stop）を、dims の 3 つ目が 112 なら平地・斜め・坂の線路の上に建てる（bauer/hausbauer.cc の
build_station_extension_depot・calc_diagonal_station_layout・build_station_on_slope_way）。配置（layout）の番号:
    0〜15   平地の直線。ビット 0 = 東西、ビット 1（2）= 南・東の端が切れる、ビット 2（4）= 北・西の端が切れる、
            ビット 3（8）= ホームの面（0 = 奥、1 = 手前。simtool.cc の tool_station_aux のコメント「platform face - 0 = far, 1 = near」）
    16〜31  斜め（画面の縦。way が北東・南西の 2 辺の中点を結ぶ）。ビット 0 = way が西の辺を含む（sw）、ビット 1 = 上（北・西）の端が切れる、
            ビット 2 = 下（南・東）の端が切れる、ビット 3 = ホームの側（隣と同じ値を引き継ぐだけで、本体は側を決めない）
    32〜47  斜め（画面の横。南東・北西）。ビットの意味は同じ（上・左 = 南・西）
    48〜63 / 64〜79  一段の坂（北・西向き = 南・東が高い / 南・東向き = 北・西が高い。ribi.h の slope_t）。下の 4 ビットは平地と同じ
    80〜95 / 96〜111 二段の坂（同じ並び）
地図を回すと本体が番号を回す（obj/gebaeude.cc の rotate_layout）。tools/blender/platform_layout.py の rotate_layout（本体を写した物）で、
28 の基本形（平地 0・2・4・6、斜め 16〜23、坂 48・50・52・54・64・66・68・70 と 80〜102 の同じ並び）を Z 軸のまわりに
-90 度ずつ回した絵に番号を振る（1 回 = 北 → 東。操車場の yard_layout と同じ向き）。全 112 が 1 回ずつ埋まることを確かめる。

基本形の置き方（Blender の +x = 東、+y = 北、タイル 1 辺 = 10。線路の中心から測る）:
    平地・坂: 南北の線路の西（奥）の側。線路の側の縁は線路の中心から PLAT_U0（pak128 の乗客の駅・操車場と同じ約 1.0）、外の縁は PLAT_U1
    斜め: ne（ビット 0 = 0。way の中心線 x + y = +5）と sw（x + y = -5）の右岸（北東の側。ビット 3 = 0）。s = x + y として
          s = way の s + u（u は直線と同じ PLAT_U0〜PLAT_U1）にする。斜めに直角な幅は直線の 1/√2 で、線路の道床（track_parts の DIAG_BALLAST）と同じ倍率。
          ne の小三角と sw の中心の側が、隣のタイルで同じ直線になる（s_ne = s_sw + 10）
          ビット 3 = 0 を右岸にすると、回した後の 32〜39 が北西の側、40〜47 が南東の側になる
    坂: 平地の形の頂点の z に、低い端 0 から高い端 rise（一段 = H、二段 = 2H）までの傾きを足す（回す前の南北の形で）
つながる端（隣に駅の建物がある側）はタイルの辺まで延ばし、辺の上の端の面は作らない（隣の絵とのつなぎ目に暗い筋が出ないように）。
切れた端は線路に直角に切り、スロープで地面へ下ろす。斜めの ne の小三角は、切る位置より内側でタイルの辺に切られる（形がタイルに収まらない）。
外の縁（PLAT_U1）は、平地・坂はタイルの辺、斜めはタイルの対角線（sw の側）か角（ne の小三角）で、島式で向かい合うホームの外の縁と接する。
回した後の外の縁がカメラに向かない配置（奥・横向き）は、OUTER_EXT だけ相手の側へ延ばす（輪郭の画素が捨てられて境に筋が出ないように）。
外の縁の面は作る（相手の無い手前のホームで、面が無いと中が見える）。島式では、外の縁の面は相手のホームの後ろに入り、相手の絵が後に描かれて隠す
（平地・坂は隣のタイルが後に描かれる。閉じた斜めは下の「絵の層」）。

絵の層: 平地・坂は、回した後に、ホームが way よりカメラの側（Blender の x - y が大きい側）にある配置を手前の絵（frontimage。車両の後に
描かれる）、それ以外を奥の絵（backimage）にする（ビット 3 と同じ）。斜めは全部を奥の絵にする（理由は platform_layout.py の platform_is_front）。
1 つの配置の絵は奥か手前のどちらか 1 つなので、シートは 1 枚で、dat のキーで振り分ける。

シートの並び（セルの位置は tools/blender/sheet_rows.py の定義で、dat を書く側も同じ物を読む）:
    列 = layout % 16、行 = 季節 * PLATFORM_SNOW_ROWS + layout // 16（夏が行 0〜6、雪が行 7〜13）
    列 16: 行 0 がアイコン、行 1 がカーソル（AMI の blender/icons.py が書く。ここでは空けておく）
絵の位置とオフセットは車庫・操車場と同じ（depot.py の BUILDING_DROP・BUILDING_OFFSET）。
SHEET_ONLY（sheet_settings.ONLY）を付けると、その layout の番号（例 SHEET_ONLY=0,16,48）だけを夏で描く（"snow" を足すと雪も）。シートは work/only/ に出る。
"""
import math
import os

import numpy as np
from mathutils import Vector

from platform_layout import PLATFORM_LAYOUTS, base_across, platform_is_front, platform_orbits, rot
from sheet_rows import PLATFORM_COLS, PLATFORM_CURSOR_CELL, PLATFORM_ICON_CELL, PLATFORM_SNOW_ROWS, platform_cell

from .cells import GROUND_CY, make_sheet, save_rgba
from .core import CELL, H, ONLY, TILE, TRANSPARENT, brick_material, clear_models, material, mesh_object, noisy_material, set_anchor
from .depot import BUILDING_DROP, _depot_render_layer

# ---- 寸法（タイル 1 辺 = 10。高さ 1 段は H ≈ 2.04 で、画面の 16px）
HALF = TILE / 2
PLAT_U0 = 1.0                # 線路の側の縁（線路の中心から。操車場の YARD_U0 と同じ = pak128 の乗客の駅の縁）
PLAT_U1 = HALF               # 外の縁（平地・坂はタイルの辺、斜めはタイルの対角線か角。島式で向かい合うホームの外の縁と接して 1 枚の床に見える。#691）
PLAT_Z = 5 * H / 16          # 上面の高さ（5px。歩み板の操車場 4px より少し高い）
PLAT_SKIN_T = 0.02           # 上面の舗装の板の厚み（雪の絵はこの板だけを白くする）
LINE_U0, LINE_U1 = PLAT_U0 + 0.30, PLAT_U0 + 0.58   # 黄色の線（点字ブロック）の範囲（線路の中心から）
LINE_T = 0.03                # 黄色の線を上面から出す量
END_IN = 0.25                # 切れた端を、タイルの way の端から内へ下げる量（世界の長さ）
RAMP_L = 1.6                 # スロープの長さ（線路に沿う世界の長さ）
SEAM_EXT = 0.15             # つながる端をタイルの辺から外へ延ばす量（辺の画素が輪郭の薄い画素として捨てられ、つなぎ目に点線が出たため。重なりは隣と同じ色）
OUTER_EXT = 0.15             # カメラに向かない外の縁を、島式の相手の側へ延ばす量（SEAM_EXT と同じ理由。島式の境に 1〜2px のすき間・筋が残ったため。#691）
SLOPE_DROP = 0.13            # 坂の躯体の底を地面より下げる量（約 1px。車庫の PLINTH_DROP と同じ）
RISE = {48: H, 64: H, 80: 2 * H, 96: 2 * H}   # 坂の群 → 高い端の高さ

_M_SLAB = ("platform_slab", (0.55, 0.55, 0.53), 0.85)        # ホームの躯体（縁の面）
_M_DECK = ("platform_deck", (0.66, 0.66, 0.63), 0.8)         # 上面の舗装
_M_DECK_SNOW = ("platform_deck_snow", (0.90, 0.93, 0.97), 0.9)
_M_LINE = ("platform_line", (0.86, 0.72, 0.12), 0.6)         # 黄色の線


def _mat(spec):
    name, rgb, rough = spec
    return material(name, rgb, rough=rough)


# 表面の描き方。本番はラウンド 1（#1066。2026-12-21 にユーザーが選んだ組）の 4 つを PRODUCTION_DETAIL に持つ。
# 精細化のラウンドは blender/refine/round_platform.py の apply が、描くプロセスの中でだけ DETAIL に PRODUCTION_DETAIL を重ねて書き込む。鍵:
#   deck_mat      上面（夏）の材質。("noisy", 色 A, 色 B, 細かさ) か ("brick", 色, 目地の色, Scale)
#   snow_mat      上面（雪）の材質。("noisy", …) の形は deck_mat と同じ。("snow", 色 A, 色 B, 細かさ) は歩道の雪と同じ作り（発光 0.15・粗さ 0.9）
#   slab_rgb      縁の面の色
#   slab_foot     (高さ, 色)  縁の面の下に暗い帯
#   face_joints   (間隔, 幅, 色)  縁の面（線路の側と外の縁）の縦の継ぎ目
#   line_u        (u0, u1)  黄色の線の範囲
#   line_dash     (点の長さ, 間隔)  黄色の線を点の列にする（世界の長さ。雪の絵にも効く）
#   line2         (u0, u1)  線路の縁に沿う 2 本目の黄色の線
#   snow_line_dash  (点の長さ, 間隔)  雪の絵だけ、黄色の線を点の列にする
#   ramp_rgb      スロープの上面（夏）の色
#   ramp_ribs     (間隔, 幅, 色)  スロープの滑り止めの筋
#   ramp_band     (幅,)  スロープの真ん中の帯（色は黄色の線と同じ）
#   joints        (間隔, 幅, 色)  上面（夏）の横断の継ぎ目
#   cracks        上面（夏）のひび（色）
#   patch         上面（夏）の補修跡（色）
#   snow_berm     (幅, 高さ)  雪の絵だけ、線路の側の縁に雪の盛り上がり
PRODUCTION_DETAIL = {
    "deck_mat": ("brick", (0.66, 0.66, 0.63), (0.44, 0.44, 0.42), 0.6),     # 上面（夏）をブロック目地に（歩道の舗装と同じ作り）
    "face_joints": (2.5, 0.2, (0.30, 0.30, 0.29)),                          # 縁の面の縦の継ぎ目（外形は変えない。薄くかぶせる）
    "ramp_ribs": (0.4, 0.18, (0.42, 0.42, 0.40)),                           # スロープの滑り止めの筋（夏だけ）
    "snow_mat": ("snow", (0.81, 0.80, 0.87), (0.99, 0.98, 1.0), 60.0),      # 雪の上面を歩道の雪と同じ作り（±10% のまだら）に
}
DETAIL = dict(PRODUCTION_DETAIL)


def _rgb_name(prefix, rgb):
    return prefix + "_" + "_".join(f"{c:.3f}" for c in rgb)


def _detail_mat(spec, name):
    """DETAIL の材質の指定から材質を作る"""
    kind = spec[0]
    if kind == "noisy":
        return noisy_material(name, spec[1], spec[2], scale=spec[3], world=True)
    if kind == "brick":
        return brick_material(name, spec[1], spec[2], spec[3])
    if kind == "snow":   # 歩道の雪と同じ質感（±10% のまだら。発光 0.15）
        return noisy_material(name, spec[1], spec[2], scale=spec[3], rough=0.9, emit=0.15, world=True, ramp=(0.35, 0.65))
    raise ValueError(kind)


# ---------------------------------------------------------------- 形

def _clip(poly, a, b, d):
    """凸多角形 poly（[(x, y)]）を半平面 a x + b y <= d で切る（Sutherland-Hodgman）"""
    out = []
    n = len(poly)
    for i in range(n):
        p, q = poly[i], poly[(i + 1) % n]
        fp, fq = a * p[0] + b * p[1] - d, a * q[0] + b * q[1] - d
        if fp <= 1e-9:
            out.append(p)
        if (fp < -1e-9 < fq) or (fq < -1e-9 < fp):
            k = fp / (fp - fq)
            out.append((p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k))
    # 重なった点を除く
    res = []
    for p in out:
        if not res or abs(p[0] - res[-1][0]) > 1e-7 or abs(p[1] - res[-1][1]) > 1e-7:
            res.append(p)
    if len(res) > 1 and abs(res[0][0] - res[-1][0]) < 1e-7 and abs(res[0][1] - res[-1][1]) < 1e-7:
        res.pop()
    return res


class _Frame:
    """基本形の座標の取り方。u = way の中心からホームの側への距離（斜めは s - way の s）、t = way に沿う位置（負が -y・上の端）。
    t の 1 は世界の長さ t_len。端の判定のために、タイルの辺ごとにどちらの端か（"minus"・"plus"）を持つ"""

    def __init__(self, base, turn=0, outer_ext=0.0):
        self.turn = turn                                    # 回す回数（画面の向きで切る角と、底を下げない辺を選ぶ）
        self.outer_ext = outer_ext                          # 外の縁を延ばす量（下の角を切るかを決める）
        if 16 <= base < 48:
            self.way_s = HALF if base % 2 == 0 else -HALF   # ne: x + y = +5、sw: x + y = -5
            self.u = (1.0, 1.0, -self.way_s)                # u = x + y - way_s（a x + b y + c）
            self.t = (0.5, -0.5, 0.0)                       # t = (x - y) / 2（負が北西 = 画面の上）
            self.t_len = math.sqrt(2)                       # t が 1 増えると世界で √2 進む
            self.t_end = HALF / 2                           # タイルの中の way の端の t（±2.5）
            # ne は北の辺が上の端・東の辺が下の端、sw は西の辺が上・南の辺が下
            self.edges = {"n": "minus", "e": "plus"} if base % 2 == 0 else {"w": "minus", "s": "plus"}
        else:
            self.u = (-1.0, 0.0, 0.0)                       # u = -x（西）
            self.t = (0.0, 1.0, 0.0)                        # t = y（負が南）
            self.t_len = 1.0
            self.t_end = HALF
            self.edges = {"s": "minus", "n": "plus"}
        self.bound = {"n": HALF, "e": HALF, "s": HALF, "w": HALF}

    def set_connected(self, connected):
        """つながる端のタイルの辺を SEAM_EXT だけ外へ出す"""
        for side, end in self.edges.items():
            if connected[end]:
                self.bound[side] = HALF + SEAM_EXT

    def poly(self, u0, u1, t0, t1):
        """u ∈ [u0, u1]・t ∈ [t0, t1]・タイルの四角（つながる辺は少し外）の中の多角形"""
        b = self.bound
        p = [(-b["w"], -b["s"]), (b["e"], -b["s"]), (b["e"], b["n"]), (-b["w"], b["n"])]
        (ua, ub, uc), (ta, tb, tc) = self.u, self.t
        p = _clip(p, -ua, -ub, uc - u0)     # u >= u0
        p = _clip(p, ua, ub, u1 - uc)       # u <= u1
        if t0 is not None:
            p = _clip(p, -ta, -tb, tc - t0)
        if t1 is not None:
            p = _clip(p, ta, tb, t1 - tc)
        # 回した後に画面の左・右・下に来るタイルの角より外へ出さない（世界の x + y <= TILE・-(x + y) <= TILE・x - y <= TILE）。
        # つながる端と外の縁を両方延ばした角が、箱の六角形（checks/check_depot.py）の外に 1px 出たため。画面の上の角（北西）は
        # 六角形に余裕があり、切ると島式のタイルの合わせ目に点が残ったので切らない（#691）。
        # 下の角（南東）は、外の縁を延ばす配置（outer_ext > 0）だけ切る。延ばさない配置で切ると、南東へ向く小さい切り口の面
        # （外の縁の面より暗い）がタイルの継ぎ目ごとに縦の線で見えた（東西の手前の面。ゲームで 1×4px の (104,104,104)）。
        # 延ばさない配置は、つながる端だけが角の外へ出て、六角形の外には出ない
        corners = ((1, 1), (-1, -1), (1, -1)) if self.outer_ext > 0 else ((1, 1), (-1, -1))
        for wa, wb in corners:
            a, b_ = wa, wb
            for _ in range(self.turn % 4):       # 世界の向き → 回す前の向き（rot の逆）
                a, b_ = -b_, a
            p = _clip(p, a, b_, TILE)
        return p if len(p) >= 3 else None

    def world(self, x, y):
        """回す前の (x, y) → 回した後の世界の (x, y)（platform_layout.rot と同じ）"""
        for _ in range(self.turn % 4):
            x, y = y, -x
        return x, y

    def t_of(self, x, y):
        ta, tb, tc = self.t
        return ta * x + tb * y + tc


def _edge_side(p, q, b):
    """辺 p-q がタイルの四角（b は辺ごとの位置）の辺の上にあれば、その辺の名前（n・e・s・w）"""
    e = 1e-6
    for name, i, v in (("n", 1, b["n"]), ("s", 1, -b["s"]), ("e", 0, b["e"]), ("w", 0, -b["w"])):
        if abs(p[i] - v) < e and abs(q[i] - v) < e:
            return name
    return None


def _prism(poly, top, bottom, frame, connected):
    """多角形 poly の柱。top(x, y)・bottom(x, y) は上面・下面の高さ（平面）。つながる端のタイルの辺の上の側面は作らない"""
    n = len(poly)
    # 上から見て反時計回りにそろえる
    area = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
    if area < 0:
        poly = poly[::-1]
    verts = [Vector((x, y, bottom(x, y))) for x, y in poly] + [Vector((x, y, top(x, y))) for x, y in poly]
    faces = [tuple(range(n, 2 * n)), tuple(range(n - 1, -1, -1))]
    for i in range(n):
        j = (i + 1) % n
        side = _edge_side(poly[i], poly[j], frame.bound)
        if side and frame.edges.get(side) and connected[frame.edges[side]]:
            continue
        faces.append((i, j, n + j, n + i))
    return verts, faces


def _merge(parts):
    verts, faces = [], []
    for v, f in parts:
        base = len(verts)
        verts += v
        faces += [tuple(i + base for i in face) for face in f]
    return verts, faces


def build_platform(base, snow, outer_ext=0.0, turn=0):
    """基本形 base（PLATFORM_BASES）のホームの [物]（回す前）。outer_ext は外の縁を外へ延ばす量（platform_sheet が、回した後の
    外の縁がカメラに向かない配置だけに OUTER_EXT を渡す）。turn は後で回す回数（切る角と底を下げない辺を、回した後の向きで選ぶ）"""
    frame = _Frame(base, turn, outer_ext)
    # 平地・坂: ビット 1 = 南（-y。t が負）の端が切れる、ビット 2 = 北（+y）。斜め: ビット 1 = 上（t が負）、ビット 2 = 下（t が正）
    open_minus, open_plus = bool(base & 2), bool(base & 4)
    connected = {"minus": not open_minus, "plus": not open_plus}
    frame.set_connected(connected)
    u1 = PLAT_U1 + outer_ext
    if not 16 <= base < 48:
        frame.bound["w"] = HALF + outer_ext   # 平地・坂の外の縁はタイルの西の辺。斜めの外の縁はタイルの中（対角線）か角なので四角は変えない
    end = frame.t_end - END_IN / frame.t_len           # 切れた端の t（の絶対値）
    ramp = RAMP_L / frame.t_len
    t_lo = -end if open_minus else None
    t_hi = end if open_plus else None
    body_lo = -end + ramp if open_minus else None
    body_hi = end - ramp if open_plus else None

    group = base & 0xF0 if base >= 48 else 0
    rise = RISE.get(group, 0.0)
    high_south = group in (48, 80)

    def lift(x, y):
        """坂の高さ（回す前の南北の形。48・80 は南が高い、64・96 は北が高い）"""
        if not rise:
            return 0.0
        return rise * ((HALF - y) / TILE if high_south else (y + HALF) / TILE)

    def flat_top(z):
        return lambda x, y: lift(x, y) + z

    def ramp_top(t_zero, t_full):
        def f(x, y):
            t = frame.t_of(x, y)
            k = min(1.0, max(0.0, (t - t_zero) / (t_full - t_zero)))
            return lift(x, y) + PLAT_Z * k
        return f

    # 躯体の底。坂は地面より SLOPE_DROP 下まで延ばす（坂の地面の絵とのすき間を見せない。手本の guide の 4.2）。
    # 回した後の南・東の辺の上（と外）の点は下げない（下げると画面でタイルの菱形の下の辺より 1px 下へ出て、箱の六角形の外になる。#691）
    # 二段の坂で、南の辺の面（坂を東へ上る）か東の辺の面（坂を南へ上る）の下の辺が画面で水平になる配置は、その辺から SEAM_EXT の内の点
    # （つながる端と外の縁の角を切った点）も下げない。両端がつながる配置（88〜90）では、反対の端の点は辺の上で下げないので、底の面が
    # ねじれて辺の下に細い楔が出て、辺の行の画素が楔の厚い側だけ ALPHA_KEEP を超えて残り、つながる端の手前 13px だけ 1 行上がる段になった
    # （91 は点が変わるが、スロープとの境の点も下げるので楔が出ず、絵は同じ。測った値は docs/objects/platform.md の「坂の rise」。#909）
    gx, gy = frame.world(0.0, -1.0 if high_south else 1.0)   # 坂の上る向き（回した後の世界）
    band_s = SEAM_EXT if rise > H and gx > 0.5 else 0.0
    band_e = SEAM_EXT if rise > H and gy < -0.5 else 0.0
    # 同じ向きの二段の坂の奥のホーム（外の縁を延ばす配置。80・81・84・85）は逆に、坂の高い端の辺（東へ上るなら東、南へ上るなら南）の上の
    # 点も下げる。下げないと、線路の側の面の下の辺が、高い端（つながる端）の点だけ下がらずに傾き、画面で水平な辺の途中に 1 行の段が出た
    # （80 で x87〜108 が y170、x109〜153 が y171）。高い端は地面が 2 段上がっているので、下げても箱の六角形の下の辺から遠い（#909）
    back = outer_ext > 0 and rise > H
    drop_s = back and gy < -0.5     # 南が高い: 南の辺の上の点も下げる
    drop_e = back and gx > 0.5      # 東が高い: 東の辺の上の点も下げる

    def ground(x, y):
        wx, wy = frame.world(x, y)
        on_low_edge = ((wy <= -HALF + band_s + 1e-6 and not drop_s)
                       or (wx >= HALF - band_e - 1e-6 and not drop_e))   # 回した後の南・東の辺（画面の菱形の下の 2 辺）の上と外
        return lift(x, y) - (SLOPE_DROP if rise and not on_low_edge else 0.0)
    slab, deck, line = [], [], []
    D = DETAIL
    extra = []                       # DETAIL が足す物 [(名前, 材質, [物])]
    foot = []                        # slab_foot の下の帯
    ramp_deck = []                   # ramp_rgb のスロープの上面

    def add(name, spec_rgb, parts, rough=0.8):
        if parts:
            extra.append(mesh_object(name, *_merge(parts), material(_rgb_name(name, spec_rgb), spec_rgb, rough=rough)))

    def t_strips(lo, hi, pitch, width, on=None):
        """t の範囲 [lo, hi] の中の、pitch（世界の長さ）おきの帯の (t0, t1)。タイルの中心を通る。on があれば長さ on の点（width は無視）"""
        # 間隔は、タイルの中の線の長さの整数分の 1 にする（斜めは長さが √2 倍なので、辺で位相がずれないように）
        span = 2 * frame.t_end * frame.t_len
        pitch = span / max(1, round(span / pitch))
        step, w = pitch / frame.t_len, (on if on is not None else width) / frame.t_len
        lo = -1e3 if lo is None else lo
        hi = 1e3 if hi is None else hi
        out = []
        k = math.ceil((-frame.t_end - 1e-6) / step)
        while k * step <= frame.t_end + 1e-6:
            c = k * step
            a, b = max(lo, c - w / 2), min(hi, c + w / 2)
            if b - a > 1e-6:
                out.append((a, b))
            k += 1
        return out

    def segs(a, b, strips):
        """t の範囲 [a, b]（None は端が開いている）を、strips（印の帯）の所とそれ以外に分ける [(下, 上, 印か)]。
        印の所も同じ外形で作るので、外形は変わらず、材質だけが分かれる（外形を変えない表面の見た目のため）"""
        out, cur = [], a
        for t0, t1 in sorted(strips):
            if cur is None or t0 - cur > 1e-6:
                out.append((cur, t0, False))
            out.append((t0, t1, True))
            cur = t1
        if b is None or cur is None or b - cur > 1e-6:
            out.append((cur, b, False))
        return out

    # 躯体（上面の舗装の板の下まで）と上面の板。本体の範囲とスロープを分けて作る（上面が平面になるように）
    pieces = [((body_lo, body_hi), flat_top)]
    if open_minus:
        pieces.append(((t_lo, body_lo), ("ramp", -end, -end + ramp)))
    if open_plus:
        pieces.append(((body_hi, t_hi), ("ramp", end, end - ramp)))
    ramp_parts = []                  # スロープの [(poly, 上面, 種類)]
    ribs, band_parts, face_parts = [], [], []
    for (a, b), kind in pieces:
        poly = frame.poly(PLAT_U0, u1, a, b)
        if poly is None:
            continue
        # スロープの端のほうは、つながらない端なので面を作る。本体とスロープの境の面は、同じ高さで隠れるので作ってもよい
        if kind is flat_top:
            top_s, top_d = flat_top(PLAT_Z - PLAT_SKIN_T), flat_top(PLAT_Z)
        else:
            _, tz, tf = kind
            top_d = ramp_top(tz, tf)
            top_s = lambda x, y, f=top_d: f(x, y) - PLAT_SKIN_T * min(1.0, (f(x, y) - lift(x, y)) / PLAT_Z)
        if "slab_foot" in D:
            fh = D["slab_foot"][0]
            foot_top = lambda x, y, ts=top_s, fh=fh: min(lift(x, y) + fh, ts(x, y))
            foot.append(_prism(poly, foot_top, ground, frame, connected))
            slab.append(_prism(poly, top_s, foot_top, frame, connected))
        elif kind is flat_top and "face_joints" in D:
            pitch, width, _ = D["face_joints"]
            slab.append(_prism(poly, top_s, ground, frame, connected))   # 躯体は割らない（外形をそのまま保つ）
            for t0, t1 in t_strips(a, b, pitch, width):                    # 継ぎ目は、面にごく薄く（0.0008。外形の画素を変えない大きさ）かぶせる
                for ua, ub in ((PLAT_U0 - 0.0008, PLAT_U0 + 0.3), (u1 - 0.3, u1 + 0.0008)):
                    sp = frame.poly(ua, ub, t0, t1)
                    if sp is not None:
                        face_parts.append(_prism(sp, lambda x, y, ts=top_s: ts(x, y) - 0.02, lambda x, y: ground(x, y) + 0.15, frame, connected))
        else:
            slab.append(_prism(poly, top_s, ground, frame, connected))
        target = ramp_deck if (kind is not flat_top and not snow and "ramp_rgb" in D) else deck
        if kind is not flat_top and not snow and "ramp_ribs" in D:
            pitch, width, _ = D["ramp_ribs"]
            n_ribs = max(1, int(RAMP_L / pitch))
            strips = []
            for i in range(n_ribs):
                c = (i + 0.5) * RAMP_L / n_ribs / frame.t_len
                tc = (a + c) if kind[1] < 0 else (b - c)     # スロープの端（z = 0 の側）から内へ c の位置
                strips.append((max(a, tc - width / frame.t_len / 2), min(b, tc + width / frame.t_len / 2)))
            for lo, hi, dark in segs(a, b, strips):
                dp = frame.poly(PLAT_U0, u1, lo, hi)
                if dp is not None:
                    (ribs if dark else target).append(_prism(dp, top_d, top_s, frame, connected))
        else:
            target.append(_prism(poly, top_d, top_s, frame, connected))
        if kind is flat_top:
            if not snow:
                z_on = lambda x, y: lift(x, y) + PLAT_Z + 0.01
                z_in = lambda x, y: lift(x, y) + PLAT_Z - 0.02
                if "joints" in D:
                    pitch, width, _ = D["joints"]
                    for t0, t1 in t_strips(a, b, pitch, width):
                        jp = frame.poly(PLAT_U0, u1, t0, t1)
                        if jp is not None:
                            ribs.append(_prism(jp, z_on, z_in, frame, connected))
                if D.get("cracks"):
                    # 折れ線のひび 2 本（タイルごとに同じ位置）。u の範囲と t の範囲の小さい長方形を階段にして並べる
                    for steps in (((1.6, 2.1, -3.6, -2.6), (2.0, 2.5, -2.6, -1.7), (1.9, 2.4, -1.7, -0.8), (2.4, 2.9, -0.8, 0.3)),
                                  ((3.4, 3.9, 1.2, 2.0), (3.8, 4.3, 2.0, 2.9), (3.3, 3.8, 2.9, 3.8))):
                        for ua, ub, ta, tb in steps:
                            ta, tb = ta / frame.t_len * 1.0, tb / frame.t_len * 1.0
                            ta, tb = max(ta, -1e3 if a is None else a), min(tb, 1e3 if b is None else b)
                            if tb - ta < 1e-6:
                                continue
                            cp = frame.poly(PLAT_U0 + ua - 1.0, PLAT_U0 + ub - 1.0, ta, tb)
                            if cp is not None:
                                ribs.append(_prism(cp, z_on, z_in, frame, connected))
                if "patch" in D:
                    pa, pb = max(-1e3 if a is None else a, 0.8 / frame.t_len), min(1e3 if b is None else b, 2.6 / frame.t_len)
                    pp = frame.poly(PLAT_U0 + 1.4, PLAT_U0 + 3.0, pa, pb)
                    if pp is not None:
                        band_parts.append(_prism(pp, z_on, z_in, frame, connected))
        else:
            if "ramp_band" in D:
                width = D["ramp_band"][0]
                tc = (a + b) / 2
                rp = frame.poly(PLAT_U0, u1, tc - width / frame.t_len / 2, tc + width / frame.t_len / 2)
                if rp is not None:
                    ramp_parts.append(_prism(rp, lambda x, y, f=top_d: f(x, y) + 0.01, lambda x, y, f=top_d: f(x, y) - 0.02, frame, connected))
    # 黄色の線（本体の範囲だけ）
    lu0, lu1 = D.get("line_u", (LINE_U0, LINE_U1))
    dash = D.get("snow_line_dash") if snow and "snow_line_dash" in D else D.get("line_dash")
    if dash is not None:
        spans = t_strips(body_lo, body_hi, dash[0] + dash[1], 0, on=dash[0])
    else:
        spans = [(body_lo, body_hi)]
    for a, b in spans:
        poly = frame.poly(lu0, lu1, a, b)
        if poly is not None:
            line.append(_prism(poly, flat_top(PLAT_Z + LINE_T), flat_top(PLAT_Z - 0.02), frame, connected))
    if "line2" in D:
        poly = frame.poly(D["line2"][0], D["line2"][1], body_lo, body_hi)
        if poly is not None:
            line.append(_prism(poly, flat_top(PLAT_Z + LINE_T), flat_top(PLAT_Z - 0.02), frame, connected))
    berm = []
    if snow and "snow_berm" in D:
        bw, bh = D["snow_berm"]
        poly = frame.poly(PLAT_U0, PLAT_U0 + bw, body_lo, body_hi)
        if poly is not None:
            berm.append(_prism(poly, flat_top(PLAT_Z + bh), flat_top(PLAT_Z - 0.02), frame, connected))
    slab_spec = _M_SLAB
    if "slab_rgb" in D:
        slab_spec = ("r_platform_slab_" + _rgb_name("", D["slab_rgb"]), D["slab_rgb"], _M_SLAB[2])
    if snow and "snow_mat" in D:
        deck_m = _detail_mat(D["snow_mat"], "r_platform_snow_" + "_".join(f"{x:.2f}" for x in D["snow_mat"][1] + D["snow_mat"][2] + (D["snow_mat"][3],)))
    elif snow:
        deck_m = _mat(_M_DECK_SNOW)
    elif "deck_mat" in D:
        spec = D["deck_mat"]
        deck_m = _detail_mat(spec, "r_platform_deck_" + spec[0] + "_" + "_".join(f"{x:.3f}" for x in spec[1] + (spec[2] if spec[0] == "noisy" else ()) + (spec[3],)))
    else:
        deck_m = _mat(_M_DECK)
    out = [mesh_object("platform_slab", *_merge(slab), _mat(slab_spec)),
           mesh_object("platform_deck", *_merge(deck), deck_m)]
    if line:
        out.append(mesh_object("platform_line", *_merge(line), _mat(_M_LINE)))
    if foot:
        out.append(mesh_object("platform_foot", *_merge(foot), material(_rgb_name("platform_foot", D["slab_foot"][1]), D["slab_foot"][1], rough=0.9)))
    if face_parts:
        out.append(mesh_object("platform_facejoint", *_merge(face_parts), material(_rgb_name("platform_fj", D["face_joints"][2]), D["face_joints"][2], rough=0.9)))
    if ramp_deck:
        out.append(mesh_object("platform_ramp", *_merge(ramp_deck), material(_rgb_name("platform_ramp", D["ramp_rgb"]), D["ramp_rgb"], rough=0.8)))
    if ribs:
        rgb = (D.get("joints") or D.get("ramp_ribs") or (None, None, D.get("cracks")))[2]
        out.append(mesh_object("platform_marks", *_merge(ribs), material(_rgb_name("platform_marks", rgb), rgb, rough=0.9)))
    if ramp_parts:
        out.append(mesh_object("platform_rampband", *_merge(ramp_parts), _mat(_M_LINE)))
    if band_parts:
        out.append(mesh_object("platform_patch", *_merge(band_parts), material(_rgb_name("platform_patch", D["patch"]), D["patch"], rough=0.9)))
    if berm:
        out.append(mesh_object("platform_berm", *_merge(berm), material("platform_berm", (0.93, 0.95, 0.99), rough=0.9)))
    return out


# ---------------------------------------------------------------- シート

def _only_layouts():
    """SHEET_ONLY の番号（試し描き）。無ければ None"""
    if not ONLY:
        return None, True
    nums = {int(c) for c in ONLY if c.isdigit()}
    return nums, "snow" in ONLY


def platform_sheet(sheet, work):
    """ホームのシート（112 layout × 夏・雪。1 つの配置は奥か手前の 1 枚。列 16 はアイコン・カーソル）"""
    set_anchor(GROUND_CY + BUILDING_DROP)
    orbits = platform_orbits()
    only, with_snow = _only_layouts()
    cells = {}
    base_name = os.path.basename(sheet)[:-4]
    for si, is_snow in enumerate((False, True)):
        if is_snow and not with_snow:
            continue
        for layout in range(PLATFORM_LAYOUTS):
            if only is not None and layout not in only:
                continue
            base, turn = orbits[layout]
            clear_models()
            # 外の縁の向き（回した後）がカメラに向かない（奥・横向き）ときだけ、外の縁を島式の相手の側へ延ばす。カメラに向く外の縁は、
            # 延ばすと相手の上面の上に外の縁の面が描かれる（本体は奥の絵の後に手前の絵を描く）ので延ばさない
            ax, ay = rot(base_across(base), turn)
            outer_ext = OUTER_EXT if ax - ay < 0.5 else 0.0
            obs = build_platform(base, is_snow, outer_ext, turn)
            for ob in obs:
                ob.rotation_euler.z = math.radians(-90 * turn)
            layer = "f" if platform_is_front(layout, orbits) else "b"
            name = f"{base_name}_l{layout}_{'snow' if is_snow else 'summer'}_{layer}"
            cells[platform_cell(layout, si)] = _depot_render_layer(name, obs, obs)
    empty = np.zeros((CELL, CELL, 4), np.uint8)
    empty[..., :3] = TRANSPARENT
    empty_path = os.path.join(work, f"{base_name}_empty.png")
    save_rgba(empty_path, empty)
    for cell in (PLATFORM_ICON_CELL, PLATFORM_CURSOR_CELL):
        cells[cell] = empty_path
    make_sheet(cells, 2 * PLATFORM_SNOW_ROWS, PLATFORM_COLS, sheet)
