"""操車場（building の stop。AMI の ami_rail_yard。#115）のシート。線路の脇の構内通路（低い歩み板と柵、端に階段）を描く。

本体は駅の建物（type=stop）を、線路の上に、線路の向きと隣の駅の建物で選んだ配置（layout）で建てる。dims の 3 つ目が 8 なら
（bauer/hausbauer.cc の build_station_extension_depot。2026-11-22 にゲームで確かめた）:
    ビット 0: 線路の向き。0 = 南北、1 = 東西
    ビット 1（2）: 南・東の側に隣の駅の建物が無い（その端が切れる）
    ビット 2（4）: 北・西の側に隣の駅の建物が無い
    つまり 0・1 = 中ほど、2・3 = 南・東の端、4・5 = 北・西の端、6・7 = 1 タイル
隣の駅の建物は、乗客の駅など、ほかの駅の建物でもよい（その側は通路が続く）。

通路は線路の奥の側（南北の線路なら西、東西の線路なら北）に置き、全部を奥の絵（backimage）にする。車両は奥の絵の後に
描かれるので、通路の上に重なる。線路の側の縁は pak128 の乗客の駅のプラットフォームにそろえる（YARD_U0）。切れた端には階段を付ける。

シートの並び（セルの位置は tools/blender/sheet_rows.py の定義で、dat を書く側も同じ物を読む）:
    列 0〜7: layout 0〜7
    行 0: 夏の奥の絵、行 1: 雪の奥の絵（dat の季節 [1]）
    列 8: 行 0 がアイコン、行 1 がカーソル（AMI の blender/icons.py が書く。ここでは空けておく）
絵の位置とオフセットは車庫と同じ（depot.py の BUILDING_DROP・BUILDING_OFFSET）。箱積み駅舎の箱 1 段の中に収める（#140）。
"""
import math
import os

import numpy as np
from mathutils import Matrix

# 雪の絵の行（夏の奥の絵が行 0）・layout の数とアイコン・カーソルのセル。dat を書く側も同じ定義を読む（#302）
from sheet_rows import YARD_CURSOR_CELL, YARD_ICON_CELL, YARD_LAYOUTS, YARD_SNOW_ROW

from .cells import GROUND_CY, make_sheet, save_rgba
from .core import CELL, TILE, TRANSPARENT, clear_models, material, merge, mesh_object, set_anchor
from .depot import BUILDING_DROP, _depot_box, _depot_render_layer

# ---- 寸法（タイル 1 辺 = 10。高さ 1 段は H ≈ 2.04 で、画面の 16px）。線路の中心から奥の側へ測る
# 線路の側の縁は、pak128 の乗客の駅（train_platform_early。SNFOSstations.png の layout 6）のプラットフォームの
# 線路の側の縁にそろえる（約 1.0。まくらぎの端。2026-11-22、ユーザーの指摘「プラットフォームの線路寄りに合わせる」）。
# 道床（在来線）は ±1.9 なので、歩み板は道床の肩の上に載る
YARD_U0, YARD_U1 = 1.0, 2.2        # 歩み板の線路の側・外の側
YARD_DECK_Z = 0.55                 # 歩み板の上面の高さ（約 4px）
YARD_DECK_T = 0.08                 # 歩み板の厚み
YARD_END = TILE / 2 - 0.25         # 切れた端で、階段の下の端を置く位置（タイルの端から少し内）
YARD_STAIR_L = 1.3                 # 階段の長さ（線路に沿う）
YARD_STEPS = 4
YARD_LEG_W = 0.16                  # 脚の太さ（細いと 1px に満たず、輪郭の薄い画素として捨てられる）
YARD_SEAM_EXT = 0.15               # つながる端の歩み板をタイルの辺から外へ延ばす量（柵は延ばさない。辺の画素が輪郭の薄い画素として捨てられ、継ぎ目に下の地面が透ける斜めの切れ目が出たため。重なりは隣と同じ色。#1033。rail_platform.py の SEAM_EXT と同じ）
YARD_PITCH = 1.25                  # 脚と柵の支柱の間隔
YARD_RAIL_H = 0.85                 # 柵の高さ（歩み板の上面から）
YARD_RAIL_T = 0.15                 # 柵の横の棒・支柱の太さ（約 1px）
YARD_RAIL_U = YARD_U1 - 0.06       # 柵の位置（外の縁）

_M_YARD_DECK = ("yard_deck", (0.46, 0.48, 0.48), 0.6)          # 歩み板（グレーチング）
_M_YARD_DECK_SNOW = ("yard_deck_snow", (0.90, 0.93, 0.97), 0.9)
_M_YARD_FRAME = ("yard_frame", (0.58, 0.58, 0.56), 0.7)        # 脚・桁
_M_YARD_SKIRT_SNOW = ("yard_skirt_snow", (0.62, 0.66, 0.74), 0.9)  # 雪の版の歩み板の下（脚の代わりのひと続きの影。#1248）
_M_YARD_RAIL = ("yard_rail", (0.86, 0.74, 0.22), 0.5)          # 柵（黄色の手すり）


def _yard_mat(spec):
    name, rgb, rough = spec
    return material(name, rgb, rough=rough)


def _yard_span(open_minus, open_plus, ext=YARD_SEAM_EXT):
    """歩み板の範囲（線路に沿う y）。つながる側はタイルの端から ext だけ外まで、切れた側は階段の上の端まで"""
    y0 = -(YARD_END - YARD_STAIR_L) if open_minus else -TILE / 2 - ext
    y1 = (YARD_END - YARD_STAIR_L) if open_plus else TILE / 2 + ext
    return y0, y1


def build_yard(snow, open_minus, open_plus, look=None):
    """線路を y に沿わせ、奥の側を -x に置いた通路の [物]。open_minus・open_plus は -y・+y の端が切れているか（階段を付ける）。
    look は描き方の差し替え（yard_sheet の説明。無ければ今の絵）"""
    look = look or {}
    x0, x1 = -YARD_U1, -YARD_U0
    y0, y1 = _yard_span(open_minus, open_plus)
    r0, r1 = _yard_span(open_minus, open_plus, 0.0)  # 柵の横の棒の範囲（延ばさない。隣が乗客の駅などのとき、手すりが相手の絵の上へはみ出さないように）
    z1 = YARD_DECK_Z
    deck, frame, rail = [], [], []
    deck.append(_depot_box(x0, x1, y0, y1, z1 - YARD_DECK_T, z1))
    # 階段: 歩み板の端から外へ、YARD_STEPS 段で地面へ下りる
    for sign, is_open, y_end in ((-1, open_minus, y0), (1, open_plus, y1)):
        if not is_open:
            continue
        step = YARD_STAIR_L / YARD_STEPS
        for k in range(YARD_STEPS):
            a = y_end + sign * step * k
            b = a + sign * step
            top = z1 * (YARD_STEPS - k - 1) / YARD_STEPS + z1 / YARD_STEPS * 0.5
            deck.append(_depot_box(x0, x1, min(a, b), max(a, b), 0.0, top))  # 段は地面から積む（浮いた板に見せない）
        # 柵の端の支柱（階段の上）
        rail.append(_depot_box(-YARD_RAIL_U, -YARD_RAIL_U + YARD_RAIL_T, y_end - YARD_RAIL_T / 2, y_end + YARD_RAIL_T / 2, z1, z1 + YARD_RAIL_H))
    # 脚（両側の縁）と柵の支柱: 間隔をタイルにそろえ、隣のタイルと同じ位置に並べる
    n = int(round(TILE / YARD_PITCH))
    for k in range(n):
        y = -TILE / 2 + YARD_PITCH * (k + 0.5)
        if not (y0 + YARD_LEG_W <= y <= y1 - YARD_LEG_W):
            continue
        for x in (x0 + 0.05, x1 - 0.05 - YARD_LEG_W) if not snow else ():  # 雪では脚が等間隔の黒い点になるので、下の帯に替える
            frame.append(_depot_box(x, x + YARD_LEG_W, y - YARD_LEG_W / 2, y + YARD_LEG_W / 2, 0, z1 - YARD_DECK_T))
        rail.append(_depot_box(-YARD_RAIL_U, -YARD_RAIL_U + YARD_RAIL_T, y - YARD_RAIL_T / 2, y + YARD_RAIL_T / 2, z1, z1 + YARD_RAIL_H))
    if snow:
        for x in (x0 + 0.05, x1 - 0.05 - YARD_LEG_W):
            frame.append(_depot_box(x, x + YARD_LEG_W, y0, y1, 0, z1 - YARD_DECK_T))
    # 柵の横の棒（上と中ほど）
    bar_t = look.get("bar_t", YARD_RAIL_T)
    stripes, rail_b = look.get("bar_stripes"), []
    low = look.get("snow_low_bar") if snow else None  # 雪の版の、上の棒より下の棒の (太さ, 材質〔None は柵と同じ〕)
    rail_low = []
    for i, f in enumerate(look.get("bars", (1.0, 0.5))):
        z = z1 + YARD_RAIL_H * f
        if low and i > 0 and not stripes:
            (rail_low if low[1] else rail).append(_depot_box(-YARD_RAIL_U, -YARD_RAIL_U + low[0], r0, r1, z - low[0], z))
            continue
        if not stripes:
            rail.append(_depot_box(-YARD_RAIL_U, -YARD_RAIL_U + bar_t, r0, r1, z - bar_t, z))
            continue
        seg = stripes[0]  # 縞: タイルの端から seg ごとに、柵の色と縞の色を交互に（隣のタイルと続く）
        k0, k1 = math.floor((r0 + TILE / 2) / seg), math.ceil((r1 + TILE / 2) / seg)
        for k in range(k0, k1):
            a, b = max(r0, -TILE / 2 + k * seg), min(r1, -TILE / 2 + (k + 1) * seg)
            if b > a:
                (rail_b if k % 2 else rail).append(_depot_box(-YARD_RAIL_U, -YARD_RAIL_U + bar_t, a, b, z - bar_t, z))
    extra = []
    if "deck_edge" in look:  # 歩み板の両の縁の暗い桁（側面を覆い、上面の縁に細い線を出す）
        h, w, spec = look["deck_edge"][:3]
        if snow and len(look["deck_edge"]) > 3:  # 雪の版の材質（無ければ夏と同じ）
            spec = look["deck_edge"][3]
        for xa, xb in ((x0 - 0.01, x0 + w), (x1 - w, x1 + 0.01)):
            extra.append(("yard_edge", spec, _depot_box(xa, xb, y0, y1, z1 - YARD_DECK_T - h, z1 + 0.002)))
    if "deck_strips" in look and not snow:  # 歩み板の上の、線路に沿う暗い筋（グレーチングの目の誇張）
        n, w, spec = look["deck_strips"]
        for k in range(n):
            x = x0 + (x1 - x0) * (k + 1) / (n + 1)
            extra.append(("yard_strip", spec, _depot_box(x - w / 2, x + w / 2, y0, y1, z1, z1 + 0.004)))
    if "snow_trodden" in look and snow:  # 雪の歩み板の、踏まれた帯（中ほど）
        w, spec = look["snow_trodden"]
        x = (x0 + x1) / 2
        extra.append(("yard_trodden", spec, _depot_box(x - w / 2, x + w / 2, y0, y1, z1, z1 + 0.004)))
    mats = look.get("mat", {})
    out = [mesh_object("yard_deck", *merge(deck), _yard_mat(mats.get("deck_snow", _M_YARD_DECK_SNOW) if snow else mats.get("deck", _M_YARD_DECK))),
           mesh_object("yard_frame", *merge(frame), _yard_mat(_M_YARD_SKIRT_SNOW if snow else _M_YARD_FRAME)),
           mesh_object("yard_rail", *merge(rail), _yard_mat(_M_YARD_RAIL))]
    if rail_low:
        out.append(mesh_object("yard_rail_low", *merge(rail_low), _yard_mat(low[1])))
    if rail_b:
        out.append(mesh_object("yard_rail_b", *merge(rail_b), _yard_mat(stripes[1])))
    for name, spec, geo in extra:
        out.append(mesh_object(name, *geo, _yard_mat(spec)))
    return out


def _yard_neighbours(snow, open_minus, open_plus, look=None):
    """つながる側の隣のタイルの通路（回す前の向き）。カメラに映さず、影だけを落とす。シートは 1 タイルずつ描くので、
    これが無いと隣の柵の影が来ず、継ぎ目の手前の端の床だけが明るい三角になる（#1033）。隣が乗客の駅など通路の無い建物でも、
    配置（layout）からは区別できないので同じに扱う。隣の床も YARD_SEAM_EXT だけこちらへ入り込むが、カメラに映さないので影を落とすだけ"""
    out = []
    for sign, is_open in ((-1, open_minus), (1, open_plus)):
        if is_open:
            continue
        for ob in build_yard(snow, False, False, look):
            ob.data.transform(Matrix.Translation((0, sign * TILE, 0)))  # 頂点を動かす（この後の Z の回転は原点まわり）
            out.append(ob)
    return out


def yard_layout(layout):
    """layout → (Z の回転（度）, -y の端が切れているか, +y の端が切れているか)。
    南北（ビット 0 = 0）は回さない（+y = 北、奥の側 -x = 西）。東西は -90 度回す（+y → 東、-x → 北）"""
    ew = layout & 1
    open_se = bool(layout & 2)  # 南・東の端が切れている
    open_nw = bool(layout & 4)  # 北・西の端が切れている
    if not ew:
        return 0, open_se, open_nw      # -y = 南、+y = 北
    return -90, open_nw, open_se        # -y = 西、+y = 東


def yard_sheet(sheet, work, look=None):
    """操車場のシート（8 layout × 夏・雪の奥の絵。列 8 はアイコン・カーソル）。
    look は描き方の差し替え（精細化のラウンドの口。無ければ今の絵。#998）。キー（どれも無くてよい）:
        bars          柵の横の棒の高さ（柵の高さに対する割合の並び。既定は上と中ほどの (1.0, 0.5)）
        bar_t         横の棒の太さ（既定 YARD_RAIL_T。支柱は変えない）
        bar_stripes   (1 つの長さ, 材質): 横の棒を、柵の色とこの材質の縞に割る
        snow_low_bar  (太さ, 材質): 雪の版だけ、上の棒より下の横の棒の太さと材質（材質が None なら柵と同じ。bar_stripes とは併せない）
        deck_edge     (高さ, 幅, 材質[, 雪の材質]): 歩み板の両の縁の暗い桁（雪の材質が無ければ夏と同じ）
        deck_strips   (本数, 幅, 材質): 夏の歩み板の上の、線路に沿う暗い筋
        snow_trodden  (幅, 材質): 雪の歩み板の中ほどの、踏まれた帯
        mat           deck・deck_snow → 歩み板の材質の組"""
    set_anchor(GROUND_CY + BUILDING_DROP)
    cells = {}
    base = os.path.basename(sheet)[:-4]
    for si, is_snow in enumerate((False, True)):
        for layout in range(YARD_LAYOUTS):
            clear_models()
            rot, open_minus, open_plus = yard_layout(layout)
            obs = build_yard(is_snow, open_minus, open_plus, look)
            ghosts = _yard_neighbours(is_snow, open_minus, open_plus, look)
            for ob in obs + ghosts:
                ob.rotation_euler.z = math.radians(rot)
            name = f"{base}_l{layout}_{'snow' if is_snow else 'summer'}_b"
            cells[(si * YARD_SNOW_ROW, layout)] = _depot_render_layer(name, obs + ghosts, obs)
    empty = np.zeros((CELL, CELL, 4), np.uint8)
    empty[..., :3] = TRANSPARENT
    empty_path = os.path.join(work, f"{base}_empty.png")
    save_rgba(empty_path, empty)
    for cell in (YARD_ICON_CELL, YARD_CURSOR_CELL):
        cells[cell] = empty_path
    make_sheet(cells, 2, YARD_LAYOUTS + 1, sheet)
