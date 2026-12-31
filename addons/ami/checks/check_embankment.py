"""盛土（#123）の絵の形と割り当ての検査（#148）。check.sh が呼ぶ。numpy が要る（Blender は使わない）。画素の集まりは、GRID の大きさの真偽の配列で持つ（点ごとの Python のループにしない。#1278）。

    python -X utf8 checks/check_embankment.py [src のディレクトリ]

盛土の dat（ami_embankment_front・ami_embankment_back）の絵のキーごとに、そのキーが指すセルの絵の塗った範囲が、キーから決まる形を
画面に写した範囲と合うかを見る。dat のキーとセルの割り当てが崩れても、形の作り（sheetlib の embankment_sheet）が崩れても落ちる。

- 期待する形は、ここで docs/objects/roadside.md の「盛土の作り」から書き直したもの（sheetlib を読まない。読むと、作りが崩れたときに一緒に崩れる）
  - 楔: 高い辺は高架と同じ 2 段（32px）。front は北・西が高い（法面が南・東を向く）、back は逆
  - 直線・行き止まり・坂は直線の楔、曲がりは台の角（外の角・内の角を斜めの稜線で折る）、T字・十字・1 タイルは上が平らな箱
  - つながる辺には側面が無く、地面より上の辺には側面がある。底と、高さ 0 の面（角の地面の部分。2×2 の升の三角のうち 3 点とも高さ 0 の物）は描かない（#675。地面を見せる）
- キーと形: image[ns] は南北の直線、[n] などは行き止まり、[-] は 1 タイル、[sw] などは曲がり、[nse] などと分岐の絵
  （[nse1]・[nse2]）は T字・十字、imageup[12] などは坂（imageup2 は 2 段の坂）。雪の絵（[1]）も同じ形
- 版（ami_embankment_{front,back}_{closed,pyramid}。dat がある物だけ）: 曲がりの 4 セル（夏・雪）も同じように形と色を見る（#869）。
  閉じた斜め用の版（_closed）は、曲がりの形から高い辺の高さの平らな面とその縁の側面を除いた形。斜めの nw・se（版自身のシート。#1396）も
  同じく形・色・雪を見る（back は描く面が無いので空。pak128 だけ）。front は、上の縁を 1px 延ばしてあること（#1049）も pak128 だけで見る。四角錐の版（_pyramid）は、
  内の角が 2 つの楔の高い方、外の角が低い方。曲がりのほかのキーが通常の物と合うかは check_closed
- そろっているか: front と back の両方の dat があり、どちらも KEYS のキーを夏・雪とも持つ。オフセットは -64,0（高架の way が地面の 2 段上に載る分、way の決まりの -64,-32 から 32 下げる。#565）
- 比べ方: 形を細かい点に分けて 128px の座標に写し（地面の菱形は (64,64)(128,96)(64,128)(0,96)、1 段は 16px）、塗る画素の集まりを作る。
  絵の塗った画素のうち、期待の範囲から TOL px より離れた画素と、期待の範囲を TOL px 削った内側で塗られていない画素を数える
  （輪郭の 1〜2px の差は、つなぎ目で隣へ延ばす分（EMB_OVERLAP）・持ち分の切り方・輪郭の半透明の画素を捨てる分）
- 枠の向き（pak128 の front の 2 段の坂 imageup2[12]・[9] だけ。#1396）: 法枠の線がタイルの軸（画面で斜め）に沿い、45 度回っていない
  （画面で縦横でない）ことを、明るさの勾配の向きで見る。ほかの坂・back は面の粒に埋もれて画素では安定しないので見ない
- 雪: 雪の絵（[1]）が夏の絵の 4 行下（ami_dat.py の EMBANKMENT_SNOW_ROWS）を指すかと、塗った画素の平均の色が雪（白に近い）か、
  夏の絵がコンクリート（灰色。緑が青より強くない）かを見る（法面は芝からコンクリートの法枠に替えた。#675）
  平均の色の範囲は夏と雪で重なる（夏の絵の多くは雪の範囲にも入る）ので、同じキーの夏の絵と雪の絵も比べ、塗った画素の赤の平均が
  雪の方で SNOW_MIN_DIFF 以上大きいかを見る（雪の行が夏の絵に戻ったのを見つける。#1111）。夏も雪も何も塗っていないセルは比べず、
  片方だけ塗ってあれば失敗にする。描く面が無い向きは、256 では細い面が残ることがあるので比べない（#941）

- 横向きの斜めの継ぎ目（#1396。pak128 だけ）: diagonal[nw]・[se] のセルを交互に続けて重ね、縁石・法枠の横の線・上下の縁が 0px の段でつながるかを見る（check_run）。
  縁は行がそろっているか、横の線は、上下に 1px ずらしたほうが手本（同じ升の位置の列の中央値）に合う列の数で見る。front と back を隣り合わせた壁では、奥の縁石の行が途切れないかも見る（check_far_curb）

盛土の建物（ami_embankment_building*。type=cur の 1x1・1x2。#372・#1139・#1174）は、4 向きの 14 物と 8 向きの 7 物の dat がそろい、layout・マス・季節のキーが指すセルの絵が、
種類・向き・左右・坂の上下から決まる形（docs/objects/roadside.md の「盛土の建物の版の作り」から書き直した平面）と合うかを、way と同じ許しで見る。
見分けられないもの: 輪郭が同じで面の色でしか違わない形どうし（直線と内の角の一部の向き、2 段の坂の下のマスと 1 段の坂など、違う種類の間）。
同じ物の中の向き・上下の取り違えと、左右の版の同じ向きの絵の取り違えは落ちる。

256（SHEET_PAK_SIZE=256。pak256 が使う大きさ）は、座標・段・許しを全部 SCALE 倍にする（#261）。

見分けられないもの（輪郭が同じで、面の色でしか違わない。#148 のレビュー）:
- 直線と行き止まり（行き止まりの端の三角の面は、直線の楔の輪郭の内側に描かれる）
- front の内の角（[se]）と 1 タイル（[-]）
- 箱（T字・十字・1 タイル）の front と back。back の曲がり ne と front の直線 ns、back の曲がり sw と front の直線 ew
  （どれも同じ dat の中では見分けられる）
- 持ち分の外へ延ばす分（EMB_OVERLAP）の有り無し（許しの中）
- 版の曲がりのうち、通常の版の絵と取り替えても通るもの（四角錐の頂点や稜線は、面の内側にある分は輪郭に出ない。#869）:
  _closed の front の sw・nw・ne、_pyramid の front の se と back の sw・nw・ne（ほかに _closed の back の se は、通常の版も空どうし）。版のシート 4 枚のどれにも通常の版と見分けられるセルがあるので、シートごとの取り違えは止まる
"""
import os
import sys

import numpy as np

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))  # check_lib・catalog
import catalog  # noqa: E402
import landmark_names  # noqa: E402  名所の建物の名前の対応表（#1823）
from check_lib import CELL, SCALE, SRC, TRANSPARENT, cell_of, fmt, offset_of, read_dats, read_rows, size_error  # noqa: E402

# 画素で書いた値は、pak128 の値に SCALE（pak の大きさの倍率。256 は 2）を掛ける（#261）。形の座標は pak128 の 128px で書き、expected が SCALE 倍に写す
TOL = 2 * SCALE          # 輪郭の許し（px）
FLAT_ERODE = 4 * SCALE  # 上の平らな面の色を見るときに、縁石（約 2px）と面の外を除く幅
MAX_BAD = 6 * SCALE      # 許しの外に出た画素の数の上限（輪郭の端の数画素。今の絵は最悪 2。輪郭の長さが SCALE 倍になる）
STEPS = 160 * SCALE      # タイル 1 辺を割る数（1 つの点が約 0.4px）
ORG = CELL               # 画素の集まりの配列の原点。画素 (x, y) は [y + ORG, x + ORG]（負の座標も端から回り込まない）
GRID = 3 * CELL
OVERLAP = 0.025  # つながる辺で隣のタイルへ延ばす長さ（タイル 1 辺 = 1。sheetlib の EMB_OVERLAP 0.25 / TILE 10）
LEVEL = 16 * SCALE  # 1 段の高さ（px。タイルの幅 ÷ 8）
HIGH = 2         # 楔の高い辺の段数（高架と同じ）
# 盛土の絵のオフセット（ami_dat.py の EMBANKMENT_OFFSET）。高架の way は地面の 2 段（HIGH * LEVEL = 32 * SCALE）上のタイルに載り絵が上へずれるので、
# 他の way の -32 * SCALE から同じだけ下げて地面に合わせる（#565）
OFFSET = (-64 * SCALE, -32 * SCALE + HIGH * LEVEL)
CELL_OFFSET = (-64 * SCALE, -32 * SCALE)  # セルを切る AMI の決まりのオフセット（シートの絵の形は変えていない）
SNOW_ROWS = 4    # 雪の絵の行のずらし（sheet_rows.py の EMBANKMENT_SNOW_ROWS。dat が決まりどおりかを見る検査なので、定義を読まず値を持つ。変えるときは両方）
# 同じキーの雪の絵と夏の絵の、赤の平均の差の下限（#1111）。今の 128px の絵の差の最小は 31.7（diagonal[sw]）。夏の絵に戻ると 0。
# 色の明るさの差なので、pak の大きさの倍率（SCALE）は掛けない
SNOW_MIN_DIFF = 20
SIDES = ("front", "back")
# 法面の斜面が視点の反対側（北・西）を向く角は、見える面が地面の部分（描かない）だけで、セルが空になる（#675）。
# back の外の角 se は、高い角が視点側（南東）にあり、斜面は真横から見る向き（傾き約 tan30° ＝ 視線の仰角）で、細い面は透明度が閾値に満たず捨てられる。
# 以前は高さ 0 の地面の面がこのセルを塗っていた。ゲームでは地面がそのまま見える。pak128 の通常の版・四角錐の版は、左右の直線の間の隙間を塞ぐ 2 列だけを塗る（#1293。check_back_seam）
HIDDEN = {("back", "corner_se")}
# 閉じた斜め用の版は、平らな面を描かないので、back の内の角 nw も空になる（斜面は視点の反対側を向く。#869）
CLOSED_HIDDEN = HIDDEN | {("back", "corner_nw")}
# 四角錐の版は、8 つの曲がりのどれにも見える面がある（空のセルは無い）

F = {"n": lambda x, y: y + 0.5, "s": lambda x, y: 0.5 - y, "e": lambda x, y: x + 0.5, "w": lambda x, y: 0.5 - x}
OPP = {"n": "s", "s": "n", "e": "w", "w": "e"}
SLOPE = {"12": "n", "9": "w", "3": "s", "6": "e"}  # 坂の番号 → 高い辺（way-addon.md の 5 章）
JUNCTIONS = ("nse", "new", "nsw", "sew", "nsew")
INDEXES = ("ns", "ew", "s", "w", "n", "e", "-", "sw", "nw", "ne", "se") + JUNCTIONS + \
    tuple(j + k for k in "12" for j in JUNCTIONS)
KEYS = [f"image[{i}]" for i in INDEXES] + [f"{u}[{c}]" for u in ("imageup", "imageup2") for c in SLOPE]  # 夏・雪の [0]・[1] を付けて持つ


def shape_of(key):
    """dat のキー（小文字。[季節] を除く）→ (形の名前, つながる辺, 坂の高い辺, 坂の段数)。盛土の絵のキーでなければ None"""
    if key not in KEYS:
        return None
    idx = key[key.index("[") + 1:key.index("]")]
    if key.startswith("imageup"):
        n = 2 if key.startswith("imageup2") else 1
        hi = SLOPE[idx]
        return (f"up{'' if n == 1 else '2_'}{idx}", "ns" if hi in "ns" else "ew", hi, n)
    idx = idx.rstrip("12")
    if idx == "-":
        return ("single", "", None, 0)
    if idx in ("sw", "nw", "ne", "se"):
        return (f"corner_{idx}", idx, None, 0)
    return (idx, idx, None, 0)


def height(name, exits, side, pyramid=False):
    """形の高さの割合（0 = 地面、1 = 2 段）の関数。x は東、y は北で、タイルは -0.5〜0.5。pyramid は角を四角錐にした版の曲がり"""
    hi_ns, hi_ew = ("w", "n") if side == "front" else ("e", "s")
    if name.startswith("diag_"):   # 斜めの三角（#801）。s = x + y（斜辺で 0、sw の頂点で -1、ne の頂点で +1）。front は北東の線が高い、back は南西の線が高い
        if name == "diag_sw":
            return (lambda x, y: 1.0 + x + y) if side == "front" else (lambda x, y: -(x + y))
        return (lambda x, y: x + y) if side == "front" else (lambda x, y: 1.0 - (x + y))
    if name.startswith("corner_"):
        c = name[-2:]
        inner = c == "se" if side == "front" else c != "se"   # 内の角: front は南東、back は北西・北東・南西
        if inner:   # 低い角 c の向かいの 2 辺が高い
            a, b = F[OPP[c[0]]], F[OPP[c[1]]]
            if pyramid:   # 低い角が頂点の逆さの錐
                return lambda x, y: np.maximum(a(x, y), b(x, y))
            return lambda x, y: np.minimum(1.0, a(x, y) + b(x, y))
        a, b = F[c[0]], F[c[1]]
        if pyramid:   # 高い角が頂点の錐
            return lambda x, y: np.maximum(0.0, np.minimum(a(x, y), b(x, y)))
        return lambda x, y: np.maximum(0.0, a(x, y) + b(x, y) - 1.0)
    if exits and set(exits) <= set("ns"):   # 南北の直線・行き止まり・坂
        return F[hi_ns]
    if exits and set(exits) <= set("ew"):   # 東西の直線・行き止まり・坂
        return F[hi_ew]
    return lambda x, y: np.ones_like(x)   # T字・十字・1 タイルの箱


def tile_points():
    """タイルを STEPS × STEPS に割った点。添字 i・j と座標 x（東）・y（北）（-0.5〜0.5）"""
    n = STEPS
    i, j = (a.ravel() for a in np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing="ij"))
    return i, j, -0.5 + i / n, -0.5 + j / n


def mask_of(px, py):
    """画素 (px[k], py[k]) を塗った配列"""
    out = np.zeros((GRID, GRID), bool)
    out[py.astype(int) + ORG, px.astype(int) + ORG] = True
    return out


def columns(px, y0, y1):
    """点ごとの、列 px の y0 と y1 の間（両端を含む）を塗った配列"""
    x = px.astype(int) + ORG
    lo = np.minimum(y0, y1).astype(int) + ORG
    hi = np.maximum(y0, y1).astype(int) + ORG
    edge = np.zeros((GRID + 1, GRID), np.int32)
    np.add.at(edge, (lo, x), 1)
    np.add.at(edge, (hi + 1, x), -1)
    return np.cumsum(edge, axis=0)[:GRID] > 0


def expected(name, side, exits, slope_hi, slope_n, plane=False, variant=""):
    """期待する塗る画素の集まり（128px の座標）。plane は延ばした辺の点の高さも面の式で決める（斜めの法枠のセル。#852）。
    variant は版の名前の接尾辞（"" は通常の版）"""
    h = height(name, exits, side, pyramid=variant == PYRAMID_SUFFIX)
    g = F[slope_hi] if slope_hi else (lambda x, y: np.zeros_like(x))
    lo = {s: -0.5 - (OVERLAP if s in exits else 0.0) for s in "sw"}
    hi = {s: 0.5 + (OVERLAP if s in exits else 0.0) for s in "ne"}
    n = STEPS
    i, j, ex, ey = tile_points()   # ex・ey は辺の元の点（高さはここで決める）
    x = np.where(i == 0, lo["w"], np.where(i == n, hi["e"], ex))
    y = np.where(j == 0, lo["s"], np.where(j == n, hi["n"], ey))
    sx = SCALE * (64 + 64 * (x + y))
    base = SCALE * (96 - 32 * (y - x)) - LEVEL * slope_n * g(ex, ey)
    z = h(ex, ey)
    flat_point = plane & (z > 1e-9)   # 高さ 0 の点は 0 のまま（sheetlib の plane_overlap と同じ）
    hx, hy = np.where(flat_point, x, ex), np.where(flat_point, y, ey)
    top = base - LEVEL * HIGH * np.minimum(1.0, np.maximum(0.0, h(hx, hy)))
    keep = z > 0.03   # 高さ 0 の辺の細い線は、輪郭の半透明の画素として捨てられる（#675）
    if name == "diag_sw":   # 斜めの三角の外（斜辺の向こう側）は描かない
        keep &= ~(ex + ey > 1e-9)
    if name == "diag_ne":
        keep &= ~(ex + ey < -1e-9)

    # 2×2 の升を中心で 4 つに割った三角のうち、点を含む物の 3 点の高さ。
    # 描かない面（#675: 3 点とも高さ 0）と、閉じた斜め用の版が描かない平らな面（#800: 3 点とも高い辺の高さ）を見分ける
    cx, cy = np.where(ex < 0, -0.25, 0.25), np.where(ey < 0, -0.25, 0.25)
    dx, dy = ex - cx, ey - cy
    upright = np.abs(dy) > np.abs(dx)
    off = 0.25 * np.where(np.where(upright, dy, dx) > 0, 1, -1)
    corners = ((cx, cy),
               (np.where(upright, cx - 0.25, cx + off), np.where(upright, cy + off, cy - 0.25)),
               (np.where(upright, cx + 0.25, cx + off), np.where(upright, cy + off, cy + 0.25)))
    zs = np.stack([h(px, py) for px, py in corners])
    bare = (zs < 1e-6).all(axis=0)
    flat_top = (zs > 1 - 1e-6).all(axis=0) if variant == CLOSED_SUFFIX else np.zeros_like(bare)
    keep &= ~bare

    face = keep & ~flat_top
    pts = mask_of(sx[face], top[face])    # 上の面（底は描かない）

    def flat_edge(edge):
        """閉じた斜め用の版が描かない側面: 辺の半分の両端がどちらも高い辺の高さ"""
        if variant != CLOSED_SUFFIX:
            return np.zeros_like(keep)
        along = ey if edge in "we" else ex
        a, b = np.where(along < 0, -0.5, 0.0), np.where(along < 0, 0.0, 0.5)
        fixed = np.full_like(ex, -0.5 if edge in "ws" else 0.5)
        ends = ((fixed, a), (fixed, b)) if edge in "we" else ((a, fixed), (b, fixed))
        return np.logical_and.reduce([h(px, py) > 1 - 1e-6 for px, py in ends])

    walls = np.zeros_like(keep)   # 側面（地面より上の、つながらない辺）
    for s, on in (("w", i == 0), ("e", i == n), ("s", j == 0), ("n", j == n)):
        if s not in exits:
            walls |= on & ~flat_edge(s)
    walls &= keep & (top < base)
    return pts | columns(sx[walls], top[walls], base[walls])


def dilate(pts, r):
    """pts の画素を、まわり r px（正方形）へ広げる"""
    for axis in (0, 1):
        pts = np.logical_or.reduce([np.roll(pts, d, axis=axis) for d in range(-r, r + 1)])
    return pts


def near(pts, r):
    """pts から r px 以内の画素"""
    return dilate(pts, r)


def inner(pts, r):
    """pts の中で、まわり r px がすべて pts の画素"""
    return ~dilate(~pts, r)


def painted(rows, r, c, dx, dy):
    """セルの塗った画素の集まり（128px の座標）と、その平均の色"""
    cell = rows[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL]
    on = (cell != np.array(TRANSPARENT, np.uint8)).any(axis=2)
    out = np.zeros((GRID, GRID), bool)
    out[dy + ORG:dy + ORG + CELL, dx + ORG:dx + ORG + CELL] = on
    count = int(on.sum())
    mean = tuple(int(t) / count for t in cell[on].sum(axis=0, dtype=np.int64)) if count else (0, 0, 0)
    return out, mean


def read_sheet(path, nrows):
    """PNG の上から nrows 行を、(行, 列, RGB) の配列で返す"""
    w, _, rows = read_rows(path, nrows)
    return np.frombuffer(b"".join(rows), np.uint8).reshape(len(rows), w, 3)


def color_ok(mean, season):
    """夏はコンクリートの灰色（緑が青より 15 以上強くなく、3 色の差が 30 未満で、暗すぎない。#675）、雪は白に近い（赤も 110 以上で、青が緑の 9 割以上。#804 の汚しで影の側の坂の雪が少し暗くなり、最も暗いセルの赤が 120 になったので 120 から下げた）"""
    r, g, b = mean
    return (g < b + 15 and max(mean) - min(mean) < 30 and max(mean) > 60) if season == 0 else (r > 110 and b > 0.9 * g)


def check_snow(o, key, cell, rows, snow, mean, hidden, errors):
    """雪の絵（塗った画素 snow と平均の色 mean）を、同じ列の SNOW_ROWS 行上の夏の絵と比べる（#1111）。hidden は描く面が無い向き"""
    if hidden and SCALE > 1:   # 256 で残る細い面は画素が少なく、比べに使えるか本物の絵で確かめていない（#941）
        return
    _, r, c = cell
    summer, summer_mean = painted(rows, r - SNOW_ROWS, c, *CELL_OFFSET)
    if not snow.any() and not summer.any():
        return
    if not snow.any() or not summer.any():
        errors.append(f"{o['name']}: {key} のセル {fmt(cell)} と夏の絵の片方だけが塗ってある（夏 {int(summer.sum())} 画素、雪 {int(snow.sum())} 画素）")
        return
    diff = mean[0] - summer_mean[0]
    if diff < SNOW_MIN_DIFF:
        errors.append(f"{o['name']}: {key} のセル {fmt(cell)} の赤の平均が夏の絵より {diff:.1f} しか大きくない"
                      f"（{SNOW_MIN_DIFF} 以上のはず。雪の絵が夏の絵に戻っていないか。#1111）")


# 高い辺の上端が画面で横一線になる曲がり（#1293）と、輪の奥の角（back の corner_se）の縦の隙間を塞ぐ 2 列（128px の座標）
LEVEL_TOPS = {("back", "corner_nw"), ("front", "corner_sw"), ("front", "corner_ne")}
SEAM_COLS = (63, 64)
SEAM_TOP = 95   # 塞いだ列の上端（左右の直線の壁の上端）


def check_level_top(o, key, cell, got, side, variant, errors):
    """上端のいちばん上の行が、すぐ下の行とほぼ同じ幅か（#1293。途中までしか無い行は、角の上の 1px の横線に見える）。
    通常の奥の角は、隣の直線の辺の枠（暗い 1 行）を覆う所まで上端が届くかも見る"""
    n = got.sum(axis=1)
    y = int(np.argmax(n > 0))
    if n[y] < n[y + 1] - 4 * SCALE:
        errors.append(f"{o['name']}: {key} のセル {fmt(cell)} の上端の行が {int(n[y])} 画素で、すぐ下の {int(n[y + 1])} 画素より短い（角の上に 1px の横線が出る。#1293）")
    if side == "back" and not variant and y - ORG != 63 * SCALE - 1:
        errors.append(f"{o['name']}: {key} のセル {fmt(cell)} の上端が y={y - ORG}（{63 * SCALE - 1} のはず。隣の直線の辺の枠が横線に見える。#1293）")


def check_back_seam(o, key, cell, got, season, src, sheets, errors, variant):
    """輪の奥の角の真ん中の 2 列が、左右の直線（ns の右端・ew の左端の列）と同じ行を塗っているか（#1293。pak128 だけ）。
    塞いだ列を除いた画素の集まりを返す"""
    rest = got.copy()
    for x, c, last in ((SEAM_COLS[0], 2, True), (SEAM_COLS[1], 3, False)):
        sheet = f"{catalog.PREFIX}embankment_back"
        if sheet not in sheets:
            path = os.path.join(src, sheet + ".png")
            sheets[sheet] = read_sheet(path, read_rows(path, 1)[1])
        wedge, _ = painted(sheets[sheet], season * SNOW_ROWS, c, *CELL_OFFSET)
        cols = np.flatnonzero(wedge.any(axis=0))
        want = np.roll(wedge[:, cols[-1] if last else cols[0]], 32)   # 直線のタイルは画面で 32 行下
        if not got[want, x + ORG].all():
            errors.append(f"{o['name']}: {key} のセル {fmt(cell)} の列 {x} が {int((want & ~got[:, x + ORG]).sum())} 画素足りない（輪の奥の角に縦の隙間が開く。#1293）")
        over = got[:, x + ORG] & ~want
        if not variant and over.any():   # 通常の版はこのセルが空だったので、直線の端の列より外を塗ると隣の升の地面を隠す
            errors.append(f"{o['name']}: {key} のセル {fmt(cell)} の列 {x} を {int(over.sum())} 画素塗り過ぎている（隣の升の地面を隠す。#1293）")
        rest[SEAM_TOP + ORG:, x + ORG] = False
    return rest


FRAME_SHAPES = ("up2_12", "up2_9")   # 枠の向きを見る 2 段の坂（front。面が大きく正面を向き、勾配の向きが画素で安定する。#1396）
FRAME_MAX_RATIO = 1.0   # 画面の縦横の向きの勾配 ÷ 斜めの向きの勾配の上限（今の絵は 0.12 以下、45 度に回った枠は 4.9 以上）


def check_frame_axis(o, key, cell, rows, errors):
    """法枠の線がタイルの軸に沿うか（画面では斜め）。45 度回した枠は、画面で縦横の線になる（#1396）"""
    _, r, c = cell
    pix = rows[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL]
    on = (pix != np.array(TRANSPARENT, np.uint8)).any(axis=2)
    core = ~dilate(~on, 3)   # 輪郭の勾配を除く
    lum = pix.mean(axis=2)
    gx = np.roll(lum, -1, axis=1) - np.roll(lum, 1, axis=1)
    gy = np.roll(lum, -1, axis=0) - np.roll(lum, 1, axis=0)
    weight = (gx * gx + gy * gy) * core
    angle = np.degrees(np.arctan2(gy, gx)) % 90
    ratio = weight[(angle < 15) | (angle > 75)].sum() / (weight[(angle > 30) & (angle < 60)].sum() + 1)
    if ratio > FRAME_MAX_RATIO:
        errors.append(f"{o['name']}: {key} のセル {fmt(cell)} の法枠の線が画面の縦横を向いている（縦横/斜めの勾配 {ratio:.2f}。枠が 45 度回っていないか。#1396）")


def check_cell(o, side, base, season, src, sheets, cache, errors, variant=""):
    """1 つの絵のキーを見る。形まで比べた（描く面が無い向きで、何も塗っていないのを含む）なら 1、その前で止まったなら 0 を返す。
    variant は版の名前の接尾辞（"" は通常の版）"""
    keys = o["keys"]
    spec = shape_of(base)
    key = f"{base}[{season}]"
    value = keys.get(key)
    if value is None:
        errors.append(f"{o['name']}: {key} が無い")
        return 0
    cell = cell_of(value)
    if cell is None:
        errors.append(f"{o['name']}: {key} がセルを指していない（{value}）")
        return 0
    parts = value.split(",")
    offset = (int(parts[1]), int(parts[2])) if len(parts) >= 3 else (0, 0)
    if offset != OFFSET:
        errors.append(f"{o['name']}: {key} のオフセットが {offset}（{OFFSET} のはず）")
        return 0
    sheet, r, c = cell
    if sheet not in sheets:
        path = os.path.join(src, sheet + ".png")
        if not os.path.exists(path):
            errors.append(f"{o['name']}: {key} のシート {sheet}.png が無い")
            return 0
        w, h, _ = read_rows(path, 1)
        bad = size_error(path, w, h)
        if bad:
            errors.append(f"{o['name']}: {bad}")
            return 0
        sheets[sheet] = read_sheet(path, h)
    rows = sheets[sheet]
    if (r + 1) * CELL > rows.shape[0] or (c + 1) * CELL > rows.shape[1]:
        errors.append(f"{o['name']}: {key} のセル {fmt(cell)} がシートの外")
        return 0
    corner_col = {"image[sw]": 0, "image[nw]": 1, "image[ne]": 2, "image[se]": 3}.get(base)   # 曲がりのセルは行 2 の列 0〜3（斜めのセル 5〜8 と取り違えない。#852）
    if corner_col is not None and (r - season * SNOW_ROWS, c) != (2, corner_col):
        errors.append(f"{o['name']}: {key} のセル {fmt(cell)} が曲がりの位置（行 {2 + season * SNOW_ROWS}・列 {corner_col}）でない")
    if season == 1:
        summer = cell_of(keys.get(f"{base}[0]", ""))
        if summer is not None and (sheet, r - SNOW_ROWS, c) != summer:
            errors.append(f"{o['name']}: {key} のセル {fmt(cell)} が夏の絵 {fmt(summer)} の {SNOW_ROWS} 行下でない")
    got, mean = painted(rows, r, c, *CELL_OFFSET)  # 絵の形は dat のオフセットによらず、セルを切る決まりのオフセットで見る
    hidden = (side, spec[0]) in {"": HIDDEN, CLOSED_SUFFIX: CLOSED_HIDDEN}.get(variant, ())
    if season == 1 and summer == (sheet, r - SNOW_ROWS, c):   # 夏の絵の指し先が違うときは、上で失敗にしてある
        check_snow(o, key, cell, rows, got, mean, hidden, errors)
    if (side, spec[0]) in LEVEL_TOPS and got.any() and not (side == "back" and variant == CLOSED_SUFFIX):
        check_level_top(o, key, cell, got, side, variant, errors)
    if (side, spec[0]) == ("back", "corner_se") and variant != CLOSED_SUFFIX and SCALE == 1:
        got = check_back_seam(o, key, cell, got, season, src, sheets, errors, variant)
        if hidden and got.any():
            errors.append(f"{o['name']}: {key} のセル {fmt(cell)} は、塞いだ 2 列のほかに描く面が無い向きなのに {int(got.sum())} 画素塗ってある")
    if hidden:   # 描く面が無い向き（#675。上の注）
        # 版は、何も塗っていないことまで見る。256 では奥の版の角に細い面が残るので（#941。check_cells.py の THIN_AT_LARGE）、
        # pak128 だけ。256 で塗ってあれば、通常の版と同じく下の色と形の比較に進む
        if got.any() and variant and SCALE == 1:
            errors.append(f"{o['name']}: {key} のセル {fmt(cell)} は描く面が無い向きなのに {int(got.sum())} 画素塗ってある")
        if not got.any():
            return 1
    if side == "front" and spec[0] in FRAME_SHAPES and not variant and SCALE == 1:
        check_frame_axis(o, key, cell, rows, errors)
    if not color_ok(mean, season):
        what = "コンクリート（灰色）" if season == 0 else "雪"
        errors.append(f"{o['name']}: {key} のセル {fmt(cell)} の平均の色 {tuple(round(v) for v in mean)} が{what}の色でない")
    ck = (spec, side, variant)   # 版の形は通常の版と分ける
    if ck not in cache:
        exp = expected(spec[0], side, *spec[1:], variant=variant)
        cache[ck] = (near(exp, TOL), inner(exp, TOL))
    loose, core = cache[ck]
    outside = int((got & ~loose).sum())
    missing = int((core & ~got).sum())
    if outside > MAX_BAD or missing > MAX_BAD:
        errors.append(f"{o['name']}: {key} のセル {fmt(cell)} が形 {spec[0]}（{side}）と合わない"
                      f"（期待の外に塗った画素 {outside}、期待の内側で塗られていない画素 {missing}）")
    return 1


def check_obj(o, side, src, sheets, cache, errors):
    """1 つの dat の全部の絵のキーを見る。見た枚数を返す"""
    keys = o["keys"]
    checked = 0
    # 盛土は monorail_track の高架（#565）。waytype・system_type が戻ると、offset だけ下げた絵になる
    if keys.get("waytype") != "monorail_track" or keys.get("system_type") != "1":
        errors.append(f"{o['name']}: waytype={keys.get('waytype')}・system_type={keys.get('system_type')}（monorail_track・1 のはず。#565）")
    for base in KEYS:
        for season in (0, 1):
            checked += check_cell(o, side, base, season, src, sheets, cache, errors)
    return checked + check_diagonals(o, side, src, sheets, cache, errors)


def check_curves(o, side, suffix, src, sheets, cache, errors):
    """版の曲がりの 4 キー（夏・雪）の絵を見る。見た枚数を返す"""
    return sum(check_cell(o, side, f"image[{c}]", season, src, sheets, cache, errors, variant=suffix)
               for c in ("sw", "nw", "ne", "se") for season in (0, 1))


# 斜めの絵（#801・#852）: diagonal[sw]・[ne] は北西-南東の階段を 1 本の斜面の帯にする半タイルの三角のセル（行 2 の列 5・6。雪は 4 行下）。
# diagonal[nw]・[se] は北東-南西の階段用に、曲がり nw・se と同じ形で法枠だけ帯に平行・垂直にしたセル（列 7・8）。通常の版と、閉じた斜め用の版（四角錐の版は通常の物と同じ。sw・ne は通常の斜めのセル、nw・se は版自身の斜めのセル。#1045・#1396）が持つ
# （キーが無いと、季節の切り替えで本体が斜めのタイルの絵を空にする）
DIAG_CELLS = {"sw": 5, "nw": 7, "ne": 6, "se": 8}


CLOSED_LIFT_MIN_COLS = 30 * SCALE   # front の nw の上の縁が、通常の版より 1px 上にある列の数の下限（今の絵は約 50。延ばしが無ければ 0）


def top_rows(got):
    """塗った画素の集まりの、列ごとのいちばん上の行（128px の座標）。(塗った列, 行)"""
    cols = np.flatnonzero(got.any(axis=0))
    return cols - ORG, np.argmax(got[:, cols], axis=0) - ORG


def check_closed_lift(o, key, idx, cell, got, season, src, sheets, errors):
    """閉じた斜め用の版の front の斜めのセルが、上の縁を 1px 延ばしているか（#1049。sheetlib の _emb_stair_solid の over）。
    se の上の縁は画面の横一線で、タイルの真ん中の行の 1 つ上。nw は、通常の版の同じセルより 1px 上の列があること"""
    cols, top = top_rows(got)
    if idx == "se":
        want = 64 * SCALE - 1
        if (top != want).any():
            errors.append(f"{o['name']}: {key} のセル {fmt(cell)} の上の縁が y={sorted(set(top.tolist()))}（{want} のはず。1px 延ばしていないと高架との境に地面が見える。#1049）")
        return
    sheet = f"{catalog.PREFIX}embankment_front"
    if sheet not in sheets:
        path = os.path.join(src, sheet + ".png")
        sheets[sheet] = read_sheet(path, read_rows(path, 1)[1])
    normal_cols, normal_top = top_rows(painted(sheets[sheet], 2 + season * SNOW_ROWS, cell[2], *CELL_OFFSET)[0])
    _, a, b = np.intersect1d(normal_cols, cols, return_indices=True)
    lifted = int((normal_top[a] - top[b] == 1).sum())
    if lifted < CLOSED_LIFT_MIN_COLS:
        errors.append(f"{o['name']}: {key} のセル {fmt(cell)} の上の縁が通常の版より 1px 上の列が {lifted} しか無い（{CLOSED_LIFT_MIN_COLS} 以上のはず。#1049）")


def check_diagonals(o, side, src, sheets, cache, errors, variant=""):
    """diagonal の 4 キー（夏・雪）を見る。割り当て（シート・行・列・オフセット・雪の行）と、
    4 つとも描いてあり、形が期待と合うこと（sw・ne は半タイルの三角を 1 枚の平面で。高さは front が北東の線、back が南西の線で高い。nw・se は曲がりと同じ形）。
    閉じた斜め用の版（variant が _closed）は、版自身のシートの nw・se だけを見る（sw・ne は通常の物を指す。check_closed）。back は描く面が無いので空。
    見た枚数を返す"""
    checked = 0
    closed = variant == CLOSED_SUFFIX
    for idx, col in DIAG_CELLS.items():
        if closed and idx not in ("nw", "se"):
            continue
        for season in (0, 1):
            key = f"diagonal[{idx}][{season}]"
            value = o["keys"].get(key)
            cell = cell_of(value) if value else None
            want = (o["name"], 2 + season * SNOW_ROWS, col)
            if cell != want:
                errors.append(f"{o['name']}: {key} が {value}（{fmt(want)} のはず。#801）")
                continue
            parts = value.split(",")
            if len(parts) < 3 or (int(parts[1]), int(parts[2])) != OFFSET:
                errors.append(f"{o['name']}: {key} のオフセットが {parts[1:]}（{OFFSET} のはず）")
                continue
            checked += 1
            sheet = o["name"]
            if sheet not in sheets:
                path = os.path.join(src, sheet + ".png")
                if not os.path.exists(path):
                    errors.append(f"{o['name']}: {key} のシート {sheet}.png が無い")
                    continue
                sheets[sheet] = read_sheet(path, read_rows(path, 1)[1])
            got, mean = painted(sheets[sheet], want[1], col, *CELL_OFFSET)
            if closed and side == "back":   # 平らな面を作らないので、見える面が無い。256 は通常の版の角と同じく細い面が残りうるので見ない
                if got.any() and SCALE == 1:
                    errors.append(f"{o['name']}: {key} のセル {fmt(cell)} は描く面が無い向きなのに {int(got.sum())} 画素塗ってある")
                continue
            if season == 1:
                check_snow(o, key, cell, sheets[sheet], got, mean, (side, f"corner_{idx}") in HIDDEN, errors)
            if not got.any() and (side, f"corner_{idx}") in HIDDEN:   # back の se は曲がりと同じ形なので、同じく空（上の HIDDEN。#852）
                continue
            if not got.any():
                errors.append(f"{o['name']}: {key} のセルが空（{fmt(want)}）")
                continue
            if idx in ("sw", "ne"):   # 斜辺の縁（画面で縦の線）が高架 center の縁（sw は x=63 まで、ne は x=64 から。128px の座標）に届く（#1045。1px 足りないと地面が線に見える）
                xs = np.nonzero(got)[1] - ORG
                edge = int(xs.max() if idx == "sw" else xs.min())
                lo, hi = 64 * SCALE - 1, 64 * SCALE   # sw の最後の画素の添字（128 で 63）、ne の最初の画素の添字（128 で 64）
                if (idx == "sw" and edge < lo) or (idx == "ne" and edge > hi):
                    errors.append(f"{o['name']}: {key} の斜辺の縁が x={edge}（{f'{lo} 以上' if idx == 'sw' else f'{hi} 以下'}のはず。高架 center との境に地面が見える。#1045）")
            if side == "back" and idx == "nw":   # 横向きの斜め。隣の升（se）は絵が無いので、この絵だけで継ぎ目が塞がること（#1293）
                on = got[ORG:ORG + CELL, ORG:ORG + 128 * SCALE]
                gaps = [x for x in (0, 128 * SCALE - 1) if not on[:, x].any()]
                if gaps:
                    errors.append(f"{o['name']}: {key} の端の列 {gaps} が空（横に並ぶ斜めの間に隙間が開く。#1293）")
                low = int(np.argmax(on[:, on.any(axis=0)], axis=0).max())
                if low > 64 * SCALE - 1:
                    errors.append(f"{o['name']}: {key} の上の辺が y={low}（{64 * SCALE - 1} 以下のはず。直線の下端との間に地面が線に見える。#1293）")
            if not color_ok(mean, season):
                what = "コンクリート（灰色）" if season == 0 else "雪"
                errors.append(f"{o['name']}: {key} の平均の色 {tuple(round(v) for v in mean)} が{what}の色でない")
            shape = f"diag_{idx}" if idx in ("sw", "ne") else f"corner_{idx}"   # nw・se は曲がりと同じ形（#852。法枠だけ違う）
            plane = idx in ("nw", "se")   # 曲がりのセルとは延ばした縁の高さが違うので、曲がりの期待（cache の同じ形）と分ける
            if closed and SCALE == 1:
                check_closed_lift(o, key, idx, cell, got, season, src, sheets, errors)
            ck = ((shape, idx, None, 0, plane), side, variant)
            if ck not in cache:
                exp = expected(shape, side, idx, None, 0, plane=plane, variant=variant)
                cache[ck] = (near(exp, TOL), inner(exp, TOL))
            loose, core = cache[ck]
            outside, missing = int((got & ~loose).sum()), int((core & ~got).sum())
            if outside > MAX_BAD or missing > MAX_BAD:
                errors.append(f"{o['name']}: {key} のセル {fmt(cell)} が斜めの形（{side}）と合わない"
                              f"（期待の外に塗った画素 {outside}、期待の内側で塗られていない画素 {missing}）")
    return checked


# 横向きの斜め（北東-南西の階段）の継ぎ目の段（#1396）。front の法面は、升をまたいで 1 枚の平面で、縁石・法枠の横の線・上下の縁はどれも画面で横一線
RUN_PITCH = 16 * SCALE   # 帯に沿う法枠の線の間隔（斜辺 128px を 8 升に割る）
RUN_LINES = (95, 111, 127, 143)   # 縁石と上の縁、法枠の横の線の行（奥の升のセルの 128px の行。画面で 16px おき）
RUN_SPAN = 3 * SCALE     # 横の線の上下に見る行数
RUN_SMOOTH = 3 * SCALE   # 平均する列の数（升の面の粒を均す）
RUN_STEP_COLS = 3 * SCALE   # 1px ずれた列が、1 本の線でこの数を超えたら段とみなす（面の粒で外れる列の許し）


def compose_run(rows, base_row, cols):
    """横向きの斜めを続けた並びの、1 周期（タイル幅）分の絵: (塗った画素, 明るさ)。cols は (手前の nw の列, 奥の se の列)。nw は 32px 下で、後から重ねる"""
    on = np.zeros((CELL + 32 * SCALE, 128 * SCALE), bool)
    lum = np.zeros(on.shape)
    for col, x0, y0 in ((cols[1], 0, 0), (cols[0], 64 * SCALE, 32 * SCALE)):
        cell = rows[base_row * CELL:(base_row + 1) * CELL, col * CELL:(col + 1) * CELL]
        x = np.arange(CELL)
        paint = (cell != np.array(TRANSPARENT, np.uint8)).any(axis=2)
        for period in range(CELL // (128 * SCALE)):   # タイルの幅ごとに同じ絵が並ぶので、列を周期で畳む
            part = x // (128 * SCALE) == period
            at = (x[part] + x0) % (128 * SCALE)
            sub = paint[:, part]
            yy, xx = np.nonzero(sub)
            on[yy + y0, at[xx]] = True
            lum[yy + y0, at[xx]] = cell[:, part].mean(axis=2)[yy, xx]
    return on, lum


def step_columns(lum, line):
    """横の線（中心の行 line）が、上下に 1px ずれている列の数。同じ升の位置の列の中央値を手本にし、ずらしたほうが合う列を数える"""
    n = lum.shape[1]
    look = np.arange(line - RUN_SPAN, line + RUN_SPAN + 1)
    kernel = np.arange(RUN_SMOOTH) - RUN_SMOOTH // 2
    smooth = np.mean([np.roll(lum, k, axis=1) for k in kernel], axis=0)
    ref = np.median(smooth.reshape(lum.shape[0], n // RUN_PITCH, RUN_PITCH), axis=1)
    ref = np.tile(ref, (1, n // RUN_PITCH))

    def error(shift):
        a, b = smooth[look], ref[look - shift]
        return (((a - a.mean(axis=0)) - (b - b.mean(axis=0))) ** 2).mean(axis=0)
    still = error(0)
    return int((np.minimum(error(SCALE), error(-SCALE)) < 0.5 * still).sum())


def check_run(name, side, closed, rows, errors):
    """横向きの斜めを続けた並びで、縁と横の線に段が無いか（0px。#1396）。見た並びの数を返す"""
    for season in (0, 1):
        on, lum = compose_run(rows, 2 + season * SNOW_ROWS, (DIAG_CELLS["nw"], DIAG_CELLS["se"]))
        what = f"{name}: 横向きの斜め（{'雪' if season else '夏'}）"
        if not on.any(axis=0).all():
            errors.append(f"{what}に、何も塗っていない列がある（継ぎ目に隙間が開く。#1293）")
            continue
        edges = []
        if side == "back" or closed:   # 上の縁。通常の front の上は敷石の三角
            edges.append(("上", np.argmax(on, axis=0)))
        if side == "front":            # 下の縁。back の下は側面の V 字
            edges.append(("下", on.shape[0] - 1 - np.argmax(on[::-1], axis=0)))
        for label, ys in edges:
            if ys.min() != ys.max():
                errors.append(f"{what}の{label}の縁に {int(ys.max() - ys.min())}px の段がある（{int((ys != np.median(ys)).sum())} 列。#1396）")
        if side == "front":
            for line in RUN_LINES:
                bad = step_columns(lum, line * SCALE)
                if bad > RUN_STEP_COLS:
                    errors.append(f"{what}の y={line * SCALE} の横の線（{'縁石' if line == RUN_LINES[0] and not closed else '法枠'}）が、{bad} 列で 1px ずれている（#1396）")
    return 2


FAR_CURB_ROW = 63    # 壁（front と back の帯を隣り合わせた並び）の、奥の縁石の行。front の帯の座標（奥の se のセルの 128px の行）
FAR_CURB_SPREAD = 20   # 奥の縁石の行の明るさの、中央値からの外れの許し（今の絵は 11 以下。夏に敷石の先が重なると約 100。雪は敷石と縁石が同じ色なので差が出ない）


def check_far_curb(front, back, errors):
    """通常の版の front と back の横向きの斜めを隣り合わせた壁で、奥の縁石が途切れないか（手前の敷石の三角の先が重なると、縁石に暗い切れ目が出る。#1396）"""
    for season in (0, 1):
        row = 2 + season * SNOW_ROWS
        cols = (DIAG_CELLS["nw"], DIAG_CELLS["se"])
        (fon, flum), (bon, blum) = compose_run(front, row, cols), compose_run(back, row, cols)
        y = FAR_CURB_ROW * SCALE
        by = y + 64 * SCALE   # back の帯は、画面で 64px 上に並ぶ
        line = np.where(fon[y], flum[y], blum[by])
        bad = ~(fon[y] | bon[by]) | (np.abs(line - np.median(line)) > FAR_CURB_SPREAD)
        if bad.any():
            errors.append(f"横向きの斜めの壁（front と back。{'雪' if season else '夏'}）の奥の縁石が {int(bad.sum())} 列で途切れている（列 {np.flatnonzero(bad).tolist()}。#1396）")


CLOSED_SUFFIX = "_closed"   # 閉じた斜め用の版の名前の接尾辞（blender/catalog.py の CLOSED_SUFFIX。ADR 0024）
PYRAMID_SUFFIX = "_pyramid"   # 角を四角錐にした版の名前の接尾辞（blender/catalog.py の PYRAMID_SUFFIX。#853）
VARIANT_SUFFIXES = (CLOSED_SUFFIX, PYRAMID_SUFFIX)


def check_closed(closed, normal, side, suffix=CLOSED_SUFFIX):
    """閉じた斜め用の版（#800）と角を四角錐にした版（#853）の dat を、通常の物と比べる。曲がり（image[sw] などの 4 キー）は版の小さなシートの
    同じ行・列を指し、ほかのキー（アイコン・カーソルは版自身のシートなので除く）は通常の物と一字一句同じ。曲がりの絵そのもの
    （平らな面を作らない・四角錐）の形は check_curves が見る。斜めの絵（diagonal[…]）は、四角錐の版は通常の物と同じものを持ち、閉じた斜め用の版は sw・ne が通常の物と同じ、nw・se が版自身のシートの同じ行・列（#1045・#1396）"""
    errors = []
    ck, nk = closed["keys"], normal["keys"]
    own = f"ami_embankment_{side}{suffix}"
    curves = {f"image{idx}[{season}]" for idx in ("[sw]", "[nw]", "[ne]", "[se]") for season in (0, 1)}
    for key in sorted(set(nk) | set(ck)):
        if key in ("name", "icon", "cursor"):   # 版は自分のシートのアイコン・カーソルを持つ
            continue
        if key.startswith("diagonal[") and suffix == CLOSED_SUFFIX:   # 斜めの絵（#1045）: sw・ne は通常の物の斜めのセル、nw・se は版自身のシートの同じ位置のセル（#1396）
            idx = key[len("diagonal"):key.index("]") + 1]
            want = nk.get(key, "").replace(f"ami_embankment_{side}.", f"{own}.", 1) if idx in ("[nw]", "[se]") else nk.get(key)
            if not nk.get(key) or ck.get(key) != want:
                errors.append(f"{own}: {key} が {ck.get(key)}（{'版自身のシートの同じ行・列の' if idx in ('[nw]', '[se]') else '通常の物と同じ'}はず: {want}。#1045）")
            continue
        if key in curves:
            want = nk.get(key, "").replace(f"ami_embankment_{side}.", f"{own}.", 1)
            if ck.get(key) != want:
                errors.append(f"{own}: {key} が {ck.get(key)}（通常の物と同じ行・列の版のシートのはず: {want}）")
        elif ck.get(key) != nk.get(key):
            errors.append(f"{own}: {key} が通常の物と違う（{ck.get(key)} と {nk.get(key)}）")
    return errors


# ---------------------------------------------------------------- 盛土の建物（#372・#1139。type=cur の 1x1・1x2）
# 形は docs/objects/roadside.md の「盛土の建物の版の作り」から、way と同じく作り直したもの（sheetlib の embankment_building.py を読まない）
BUILDING_PREFIX = "ami_embankment_building"
HIDDEN_CLIMATE = "hidden"   # 名所の一覧に出さない物の気候の名前（#1174。ADR 0034）
LISTED_CLIMATES = "desert,tropic,mediterran,temperate,tundra,rocky,arctic"   # 一覧に出す 7 物の気候
# layout 0〜3 の法面が向く（坂が下る）向き。地図の向き（x は東、y は南）。南・東・北・西
BUILDING_DOWN = ((0, 1), (1, 0), (0, -1), (-1, 0))
BUILDING_HIGH_CORNER = ("nw", "sw", "se", "ne")   # 外の角（corner）の layout ごとの高い角
RAMPS = ("ramp_fill", "ramp_edge", "ramp_cut")    # 1x2 の種類
TOE = 0.09   # 坂の先（下の端）で道路の縁に残す高さ（段。画面で約 1.5px。roadside.md の「下の端の線」）
BUILDING_TOPS = {"ramp1_fill": 1, "ramp1_cut": 1, "low": 1}   # ほかは 2 段
def building_height(kind, layout, tile):
    """盛土の建物の 1 マスの高さ（段）の関数。x は東、y は北で -0.5〜0.5。tile は坂の上のマス 0・下のマス 1"""
    base, _, side = kind.rpartition("_")
    if side not in ("left", "right"):
        base, side = kind, "right"
    top = BUILDING_TOPS.get(base, 2)
    if base == "corner":
        a, b = (F[c] for c in BUILDING_HIGH_CORNER[layout])
        return top, lambda x, y: top * np.maximum(0.0, a(x, y) + b(x, y) - 1.0)
    dx, dn = BUILDING_DOWN[layout]
    dy = -dn                                    # 北を正にする
    sign = 1 if side == "right" else -1
    ox, oy = dy * sign, -dx * sign              # 外の向き（下る人から見て右の版は右）
    # u は下る向き（上の辺が 0、1 マスで 1）、v は外の向き（道路の縁が 0、外の縁が 1）
    road2, road1 = (lambda u: 2 - (2 - TOE) / 2 * u), (lambda u: 1 - (1 - TOE) * u)   # 坂の脇の、道路の縁の高さ
    planes = {
        "straight": lambda u, v: 2 - 2 * u,
        "low": lambda u, v: 1 - 2 * u,
        "inner": lambda u, v: 2 - 2 * u + 2 * v,
        "ramp_fill": lambda u, v: road2(u) - 2 * v,
        "ramp_edge": lambda u, v: np.maximum(road2(u) - 2 * v, 2 - 2 * u),
        "ramp_cut": lambda u, v: 2 - u + 2 * v,
        "ramp1_fill": lambda u, v: road1(u) - 2 * v,
        "ramp1_cut": lambda u, v: np.maximum.reduce([road1(u) - 2 * v, -1 + 2 * v, 1 - 2 * u]),
    }[base]

    def h(x, y):
        return np.maximum(0.0, np.minimum(top, planes(x * dx + y * dy + 0.5 + tile, x * ox + y * oy + 0.5)))
    return top, h


def expected_building(h):
    """期待する塗る画素の集まり（128px の座標）。建物は隣とつながらないので、側面はどの辺にも作る。高さ 0 の所と底は描かない"""
    n = STEPS
    i, j, x, y = tile_points()
    z = h(x, y)
    keep = z > 0.06
    sx = (SCALE * (64 + 64 * (x + y))).astype(int)
    base = SCALE * (96 - 32 * (y - x))
    top = base - LEVEL * z
    walls = keep & ((i == 0) | (i == n) | (j == 0) | (j == n))
    return mask_of(sx[keep], top[keep]) | columns(sx[walls], top[walls].astype(int), base[walls].astype(int))


def expected_flat(h, top):
    """上端の高さの平らな面の画素の集まり（128px の座標）"""
    _, _, x, y = tile_points()
    on = h(x, y) >= top - 1e-9
    return mask_of((SCALE * (64 + 64 * (x + y)))[on], (SCALE * (96 - 32 * (y - x)) - LEVEL * top)[on])


def flat_ok(rows, cell, pts):
    """夏の絵の平らな面 pts が、歩道のアスファルトの灰色（#1172。#1421 で明るくし、平均は 94〜95。法枠は、濃い影の面を除いて 100 より明るい）"""
    _, r, c = cell
    py, px = np.nonzero(pts)
    total = rows[py - ORG - CELL_OFFSET[1] + r * CELL, px - ORG - CELL_OFFSET[0] + c * CELL].sum(axis=0, dtype=np.int64)
    mean = [int(t) / len(px) for t in total]
    return 85 < max(mean) < 97


def building_cells(kind):
    """期待するキー: (layout, y, x) → 坂の上のマス 0・下のマス 1（y は南、x は東）"""
    out = {}
    for layout, (dx, dy) in enumerate(BUILDING_DOWN):
        if kind.rpartition("_")[0] in RAMPS:
            for tile in (0, 1):   # 上のマスは、下る向きの手前（小さい座標の側か、戻る向きなら大きい座標の側）
                out[(layout, tile if dy > 0 else 1 - tile if dy < 0 else 0, tile if dx > 0 else 1 - tile if dx < 0 else 0)] = tile
        else:
            out[(layout, 0, 0)] = 0
    return out


def check_buildings(objs, src, sheets, cache, errors):
    """盛土の建物の dat（名前 → obj）の、向き・左右・上下のマスごとの絵を見る。見た枚数を返す"""
    checked, flats = 0, 0
    # 一覧に出す 7 物と、その 0〜3・4〜7 の物（生成側の表と別に書く。欠け・入れ替わりがあると一覧が変わる）
    base = f"{catalog.PREFIX}embankment_building"
    want_sets = {f"{base}_{new}": (base + a, base + b) for new, a, b in
                 (("slope", "", "_low"), ("angle", "_corner", "_inner"),
                  *((r, f"_{r}_left", f"_{r}_right") for r in ("ramp_fill", "ramp_edge", "ramp_cut", "ramp1_fill", "ramp1_cut")))}
    if catalog.EMBANKMENT_BUILDING_SETS != want_sets:
        errors.append(f"EMBANKMENT_BUILDING_SETS が決まりと違う: {catalog.EMBANKMENT_BUILDING_SETS}")
    single = [(name, (name,)) for name in catalog.EMBANKMENT_BUILDINGS]   # v1.6 のままの 4 向き（一覧に出さない）
    for name, parts in single + list(want_sets.items()):
        o = objs.get(name)
        if o is None:
            errors.append(f"{name} の dat が無い")
            continue
        # 指すシート（自分の物か、まとめる 2 物）を読む
        read, bad = {}, None
        for part in parts:
            path = os.path.join(src, part + ".png")
            if not os.path.exists(path):
                bad = f"シート {part}.png が無い"
                break
            w, h, _ = read_rows(path, 1)
            bad = size_error(path, w, h)
            if bad:
                break
            read[part] = read_sheet(path, h)
        if bad:
            errors.append(f"{name}: {bad}")
            continue
        sheets = read
        hidden = len(parts) == 1
        # (layout, y, x) → (絵を持つシート, 形の種類, その種類の layout, 坂の上下のマス)。8 向きの物の 4〜7 は 2 つ目の物の 0〜3
        entries = {(4 * n + la, y, x): (part, catalog.EMBANKMENT_BUILDINGS[part], la, tile)
                   for n, part in enumerate(parts) for (la, y, x), tile in building_cells(catalog.EMBANKMENT_BUILDINGS[part]).items()}
        size = "1,2" if any(y or x for _, y, x in entries) else "1,1"
        if o["keys"].get("type") != "cur" or o["keys"].get("dims") != f"{size},{4 * len(parts)}":
            errors.append(f"{name}: type={o['keys'].get('type')}・dims={o['keys'].get('dims')}（cur・{size},{4 * len(parts)} のはず）")
        climates = o["keys"].get("climates")
        want_climates = HIDDEN_CLIMATE if hidden else LISTED_CLIMATES
        if climates != want_climates:
            errors.append(f"{name}: climates={climates}（{want_climates} のはず）")
        want = {f"backimage[{la}][{y}][{x}][0][0][{s}]" for la, y, x in entries for s in (0, 1)}
        have = {k for k in o["keys"] if k.startswith(("backimage[", "frontimage["))}
        if want != have:
            errors.append(f"{name}: 絵のキーが違う（足りない {sorted(want - have)}・余り {sorted(have - want)}）")
            continue
        used = set()
        for (layout, y, x), (sheet, skind, slayout, tile) in sorted(entries.items()):
            rows = sheets[sheet]
            got = []
            for season in (0, 1):
                key = f"backimage[{layout}][{y}][{x}][0][0][{season}]"
                value = o["keys"][key]
                cell = cell_of(value)
                if cell is None or cell[0] != sheet or cell[1] != season or (cell[2] + 1) * CELL > rows.shape[1] or rows.shape[0] < 2 * CELL:
                    errors.append(f"{name}: {key} が {value}（シート {sheet} の行 {season} のセルのはず）")
                    break
                if offset_of(value) != CELL_OFFSET:
                    errors.append(f"{name}: {key} のオフセットが {offset_of(value)}（{CELL_OFFSET} のはず）")
                    break
                if season == 0:
                    used.add((sheet, cell[2]))
                pix, mean = painted(rows, cell[1], cell[2], *CELL_OFFSET)
                got.append((pix, mean, cell))
                if not color_ok(mean, season):
                    what = "コンクリート（灰色）" if season == 0 else "雪"
                    errors.append(f"{name}: {key} の平均の色 {tuple(round(v) for v in mean)} が{what}の色でない")
                ck = (skind, slayout, tile)
                if ck not in cache:
                    exp = expected_building(building_height(skind, slayout, tile)[1])
                    cache[ck] = (near(exp, TOL), inner(exp, TOL))
                loose, core = cache[ck]
                if season == 0:
                    fk = ck + ("flat",)
                    if fk not in cache:
                        top, h = building_height(skind, slayout, tile)
                        cache[fk] = inner(expected_flat(h, top), FLAT_ERODE)
                    if cache[fk].any():
                        flats += 1
                        if not flat_ok(rows, cell, cache[fk]):
                            errors.append(f"{name}: {key} のセル {fmt(cell)} の上の平らな面が、歩道のアスファルトの色でない")
                outside, missing = int((pix & ~loose).sum()), int((core & ~pix).sum())
                if outside > MAX_BAD or missing > MAX_BAD:
                    errors.append(f"{name}: {key} のセル {fmt(cell)} が、layout {layout} の形と合わない"
                                  f"（期待の外に塗った画素 {outside}、期待の内側で塗られていない画素 {missing}）")
                checked += 1
            if len(got) == 2:
                diff = got[1][1][0] - got[0][1][0]
                if diff < SNOW_MIN_DIFF:
                    errors.append(f"{name}: layout {layout} の雪の絵の赤の平均が夏の絵より {diff:.1f} しか大きくない（{SNOW_MIN_DIFF} 以上のはず）")
        if len(used) != len(entries):
            errors.append(f"{name}: 向き・マスの違う絵が同じセルを指している（{len(used)} セル／{len(entries)} のはず）")
    if not flats:
        errors.append("盛土の建物の上の平らな面を 1 つも見ていない")
    return checked


def main(src):
    errors, sheets, cache = [], {}, {}
    checked = runs = 0
    # ここは way。盛土の建物の版（ami_embankment_building*。#372）は下の check_buildings
    objs = {o["name"]: o for o in read_dats(src) if o["name"].startswith("ami_embankment_") and o["obj"] == "way"}
    for name in objs:
        if name.endswith(VARIANT_SUFFIXES):   # 閉じた斜め用の版（#800）・四角錐の版（#853）は、下で通常の物と比べる
            continue
        if name.rsplit("_", 1)[1] not in SIDES:
            errors.append(f"{name}: 版の名前が {'・'.join(SIDES)} のどれでもない")
    for side in SIDES:
        for suffix in VARIANT_SUFFIXES:
            variant = objs.get(f"ami_embankment_{side}{suffix}")
            if variant is not None and f"ami_embankment_{side}" in objs:
                errors += check_closed(variant, objs[f"ami_embankment_{side}"], side, suffix)
            if variant is not None:
                checked += check_curves(variant, side, suffix, src, sheets, cache, errors)
                if suffix == CLOSED_SUFFIX:   # 版自身の斜めのセル（#1396）
                    checked += check_diagonals(variant, side, src, sheets, cache, errors, variant=suffix)
        for suffix in ("", CLOSED_SUFFIX):   # 横向きの斜めを続けた並び。_closed の back は描く面が無い
            name = f"ami_embankment_{side}{suffix}"
            path = os.path.join(src, name + ".png")
            if name in objs and os.path.exists(path) and SCALE == 1 and not (side == "back" and suffix):
                if name not in sheets:
                    sheets[name] = read_sheet(path, read_rows(path, 1)[1])
                runs += check_run(name, side, bool(suffix), sheets[name], errors)
        o = objs.get(f"ami_embankment_{side}")
        if o is None:
            errors.append(f"ami_embankment_{side} の dat が無い")
            continue
        checked += check_obj(o, side, src, sheets, cache, errors)
    pair = [sheets.get(f"ami_embankment_{side}") for side in SIDES]
    if SCALE == 1 and all(p is not None for p in pair):
        check_far_curb(*pair, errors)
    buildings = {landmark_names.drawn_name(o["name"]): o for o in read_dats(src)  # 一覧に出す 7 物は群の語を付けた名前（#1823）
                 if landmark_names.drawn_name(o["name"]).startswith(BUILDING_PREFIX) and o["obj"] == "building"}
    built = check_buildings(buildings, src, sheets, cache, errors)
    for e in errors:
        print(e)
    if errors:
        sys.exit(f"[check_embankment] {len(errors)} 件")
    print(f"[check_embankment] 盛土の絵 {checked} 枚と盛土の建物の絵 {built} 枚の形・色と割り当て、横向きの斜めの並び {runs} 通りの継ぎ目が合う")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else SRC)
