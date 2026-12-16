"""AMI のアイコン・カーソル（#25）。描いたシートの絵から作り、シートのアイコンとカーソルのセルに書き込む。

    blender -b --factory-startup --python-exit-code 1 --python blender/icons.py [-- シート名 ...]

--python-exit-code 1 は --python より前に置く（無いと、中で例外が出ても Blender の終了コードは 0。#412）。
アドオンのディレクトリで動かす。シート名を渡さなければ全部。render.py は描いたシートについて、最後にこれを別の Blender で動かす
（シートの場面と分けるため）。決まり（2026-11-21、ユーザーの決定。#25 の案 A・版の字は漢字）:

- アイコン（32px）は四隅の意味を固定する（#549。案 A）: 左上 = 最高速度か種類の字、右上 = 稲妻と「旧」、左下 = 構造の記号
  （高架・橋・トンネル。橋脚は高架）かカーブの形の記号（_arc・_ell の壁）、右下 = 版の漢字（単・後・中・前・双）か「地」・車線の数。背景色 = 種類（WAY_BG）。
  字はドットで、速度は幅 3px の自作の数字、ほかは M+ 10px（icon_font.bdf）。どれも 1px の暗い縁取り。
  絵は、その物の直線のセルを北と南の隣のタイルの位置にもつないで半分にしたもの（歩道などはタイル 1 枚を 1/4 に）。
  架線・電化は、敷く先の軌道（catalog.catenary_track）の上に重ねる。
  部品の位置・大きさ・色と、物ごとに付ける物の規格は docs/objects/icons.md の「アイコンの規格」
- カーソル（256px のセル）: その物の直線の絵（トンネルは坑口）に、アイコンと同じ背景色の札で「速度 + 版」（例 160後。字はアイコンと同じドット）
- 絵と札の中身は dat から読む（名前・obj・waytype・topspeed と、image[ns] などのキーが指すセル）。dat の icon・cursor が指すセルに書く
- シート名を渡すと、そのシートに書くアイコン・カーソルと、そのシートの絵から作るアイコン・カーソル（トンネルは中の way の絵、
  twin の壁は front の版の斜め）を書き直す（#141）。render.py は --own を付けて呼び、描いたシートにだけ書く（並べて描くとき、
  ほかのプロセスが描いている途中のシートを上書きしないように）。ほかのシートにある分は、描き終えてから流す命令を出す
- 読むシート（書くシートと、絵にするシート）が無い物は飛ばし、その物の控えも変えない。何が無くて何を飛ばしたかを最後に知らせる（#409。
  一部の対象だけ描いた 256 など）
- AMI の外の物（pak256 など）には、環境変数 ICONS_CONFIG の JSON で、場所・名前の頭と種類・地の色・四隅と札の中身・下に敷く道・字と記号を渡す
  （icons_config.py と docs/objects/icons.md の「ほかのアドオンから使う」。#532）。このときは控え（下の 2 つ）を書かない
- ほかのシートの絵から作った物は、絵のセルの sha256 を、書いたシートの横の <シート>.icon_sources.txt に控える。check_icons.py が比べる
- 書いたアイコン・カーソルのセルの sha256 を、書いたシートの横の <シート>.icon_cells.txt に控える。check_icons.py が比べ、
  icons.py を流していないシート（描画の仮のアイコンのまま）に気づく（#330）
"""
import glob
import hashlib
import os
import re
import subprocess
import sys

import bpy
import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "..", "..", "tools", "blender"))
sys.path.insert(0, _HERE)  # Blender の --python は、スクリプトのディレクトリを探す先に入れない
import catalog  # noqa: E402
import donor_dat  # noqa: E402  分岐の追加画像の提供用の dat の名前
import icons_config  # noqa: E402
import marking_kinds  # noqa: E402  路面表示の種類ごとの表（アイコンの絵にする形。#352）
import run_checks  # noqa: E402  対象の引数の確かめ（#573）
import sheetlib as R  # noqa: E402

SCALE = R.SCALE  # pak の大きさ（pak128 を 1 とする倍率。sheet_settings.PAK_SIZE）。アイコン（ICON px）は大きさによらず 32px のまま
SRC = os.path.join(_HERE, "..", "src" + R.sheet_settings.SUFFIX)
CELL = R.CELL
ICON = 32
FONT_BDF = os.path.join(_HERE, "icon_font.bdf")  # M+ 10px の使う字だけ。字を足すときはここに足す（docs/objects/icons.md）
SKIP_DATS = (donor_dat.DONOR_DAT,)
CFG = icons_config.load(os.environ.get("ICONS_CONFIG", ""))  # None は AMI（#532）


def sheet_path(sheet, suffix=".png"):
    """シート（と、その横の控え）のパス"""
    return CFG.file(sheet, suffix) if CFG else os.path.join(SRC, sheet + suffix)


# 背景色（左上 → 右下のグラデーション）。種類で決める
WAY_BG = {"rail": ((0, 196, 96), (0, 112, 56)), "tram": ((214, 160, 0), (140, 92, 0)),
          "road": ((96, 132, 196), (40, 64, 120)), "expwy": ((70, 90, 190), (24, 30, 96)),
          "monorail": ((168, 72, 200), (96, 32, 120)),  # モノレール（#113）は紫（色相 285。ほかの waytype と 20 度以上離す。check_icons.py）
          "canal": ((0, 170, 190), (0, 96, 112)),  # 運河（#114）は青緑（色相 186）
          "maglev": ((214, 40, 72), (120, 16, 36)),  # リニア（#371）は紅（色相 349。モノレールの 285・路面軌道の 45 から 20 度以上離す）
          "narrow": ((210, 70, 40), (130, 40, 20))}  # 狭軌（#370）は赤（色相 11。路面軌道 44・モノレール 285 から 20 度以上離す。黄緑は盛土 102 に近い）
VERSION_MARK = {"single": "単", "back": "後", "center": "中", "front": "前", "twin": "双"}
UNDER_MARK = "地"  # 地下の way（地下道・FFU）のトンネルのアイコンの右下の札（#478・#746）
WHITE = (255, 255, 255)
INK = (10, 10, 10)  # 字と記号の縁取り
YELLOW = (255, 225, 30)  # 稲妻
TRANSPARENT = np.array(R.TRANSPARENT)
# カーソルの札の位置（セルの中の上端。横は真ん中）と大きさ（等倍の px）
PLATE_TOP = 78 * SCALE
PLATE_H = 14
PLATE_PAD = 3  # カーソルの札の、中身の左右の余白（等倍の px）
YARD_LABEL = "操"  # 操車場のアイコンの左上の字と、カーソルの札（#115）
DEPOT_LABEL = "庫"  # 車庫のアイコンの左上の字と、カーソルの札（#112）
TURNTABLE_LABEL = "転"  # 転車台・遷車台のアイコンの左上の字と、カーソルの札（#314）
NS_STEP = (64 * SCALE, -32 * SCALE)  # 南北の直線で、北の隣のタイルの画面のずれ（pak128 のタイルは幅 128・高さ 64）


# ---------------------------------------------------------------- dat を読む
def read_dat(path):
    d = {}
    for line in open(path, encoding="utf8"):
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        d[k.strip().lower()] = v.strip()
    return d


def ref(v):
    """"sheet.r.c,x,y" や "> sheet.r.c" → (シート, 行, 列)"""
    v = v.lstrip("> ").split(",")[0]
    sheet, r, c = v.rsplit(".", 2)
    return sheet, int(r), int(c)


# 路面表示（#187）の、絵にするセル（北へ向かう腕・北南の直線・北が閉じた T字の中心）: tools/blender/marking_kinds.py の KINDS の icon（#352）。
# 左上の字は catalog.MARK_LABELS
MARK_PICTURE = {_n: f"image{marking_kinds.KINDS[_k].icon}[0]" for _n, _k in catalog.MARKINGS.items()}


def describe(d):
    """dat から、アイコンの決まりに使う中身を取る"""
    name, obj = d["name"], d["obj"]
    if CFG:  # AMI の名前の決まりは使わない。絵の作り方は obj で、四隅の中身は設定で決める
        kind = {"building": "depot", "bridge": "bridge", "tunnel": "tunnel", "way-object": "wall"}.get(obj, "way")
        return dict(name=name, kind=kind)  # 四隅・色・下に敷く物は、全部の dat を読んだ後に main が CFG.resolve で足す
    m = re.search(r"_(single|back|center|front|twin)(_arc|_ell)?(_catenary|_divider|_pole)?$", name)
    info = dict(name=name, version=m.group(1) if m else None, speed=None, struct=None, label=None,
                old=catalog.is_old(name))  # old: 旧描画位置（SIS に合う。#26）の物。アイコンの右上に「旧」
    info["curve"] = catalog.ROAD_WALL_CURVED.get(name) or catalog.TUNNEL_WALL_CURVED.get(name, (None, None))[1]
    if name.startswith("ami_stayed_"):  # 斜張橋に見せる way（#382）: リニアの高架の一覧に出る。左上に「線」「道」（本線）と版（前・後）。速度は出さない
        info.update(way="maglev", kind="stayed", label="線" if "_rail_" in name else "道")
        return info
    if name.startswith(("ami_tram", "ami_embankment", "ami_mark_")):  # 盛土・路面表示は tram_track の way（路面軌道の道具の一覧に出る）
        info["way"] = "tram"
    elif name.startswith("ami_road_expressway"):
        info["way"] = "expwy"
    elif name.startswith("ami_monorail"):  # 跨座式モノレールの way・高架・トンネルと車庫（#113）
        info["way"] = "monorail"
    elif name.startswith("ami_canal"):  # 運河と船の車庫（#114）
        info["way"] = "canal"
    elif name.startswith("ami_maglev"):  # リニアの way・高架・トンネル・ガイドと車庫（#371）
        info["way"] = "maglev"
    elif name.startswith("ami_narrow"):  # 狭軌の way・トンネルと車庫（#370）
        info["way"] = "narrow"
    elif "road" in name or "sidewalk" in name or obj == "roadsign":  # 歩道（ami_sidewalk*）と歩道の柵（ami_wall_sidewalk_*）は道路の色（#25・#119）。道路標識も（#122）
        info["way"] = "road"
    else:
        info["way"] = "rail"
    if name == catalog.ROAD_WALL_CLEAR:  # 絵の無い道路の壁（#706）: 左上に「透」。絵は置かない
        info.update(kind="floor", label="透")
    elif obj == "way-object":
        info["kind"] = "catenary" if d.get("own_waytype") == "electrified_track" else "wall"
        if name.startswith("ami_tunnel_"):  # トンネルの内壁（#688）: 左上に「開」（開削）・「盾」（シールド）
            info["label"] = "開" if "_box_" in name else "盾"
        elif name.endswith("_divider"):
            info["label"] = "分"  # 中央分離帯つきの壁（#118）: 左上に「分」
        elif "_pole" in name:
            info["label"] = "柱"  # 電柱（ami_sidewalk_pole_<版>）と柵つきの電柱（#120）: 左上に「柱」、右下に版
    elif name.startswith("ami_pier"):
        # 高架属性の橋脚（#661。下の段の高さに敷く）は「高」で、地上の橋脚の「脚」と分ける
        info.update(kind="pier", label="門" if name.endswith("_gate") else "高" if name.endswith("_elev") else "脚", struct="elev")
    elif name.startswith("ami_sidewalk"):  # 歩道の種類と高架の歩道（#119）も同じ決まり。高架は下の帯
        info.update(kind="sidewalk", label="歩", struct="elev" if name.endswith("_elev") else None)
    elif name == catalog.RAIL_TURNTABLE:  # 転車台・遷車台（#314）。道路の way だが線路の色。速度は出さず、左上に「転」
        info.update(kind="turntable", label=TURNTABLE_LABEL, way="rail")
    elif obj == "building" and d.get("type") == "stop":  # 操車場（#115）。速度は無く、左上に「操」
        info.update(kind="yard", label=YARD_LABEL)
    elif obj == "building":  # 車庫（#112）。速度は無く、左上に「庫」
        info.update(kind="depot", label=DEPOT_LABEL)
    elif obj == "roadsign":  # 道路標識（#122）: 字も札も無く、標識の板を 2 倍にした絵だけ（板の模様で見分ける）
        info["kind"] = "sign"
    elif name.startswith("ami_embankment"):  # 盛土（#123）: 左上に「盛」、右下に版（前・後）
        info.update(kind="embankment", label="盛")
    elif name == catalog.ROAD_FLOOR_ELEV:  # 路面表示の下の、絵の無い高架の床（#664）: 左上に「床」。高架は下の帯。速度は出さない
        info.update(kind="floor", label="床", struct="elev")
    elif name.startswith("ami_mark_"):  # 路面表示（#187）: 左上に catalog.MARK_LABELS の字。速度は出さない。高架版（#664）は下の帯
        info.update(kind="marking", label=catalog.MARK_LABELS[name], struct="elev" if name in catalog.MARKINGS_ELEV else None)
        lanes = re.match(r"(?:lane|junction)([46])", catalog.MARKINGS[name])
        if lanes:  # 4・6 車線用の表示（#543）: 字が同じ物があるので、アイコンだけ右下の札に車線の数（カーソルの札には足さない）
            info["icon_mark"] = lanes.group(1)
    else:
        info["kind"] = {"bridge": "bridge", "tunnel": "tunnel"}.get(obj, "way")
        info["speed"] = d["topspeed"]
        # 地下の way（catalog.UNDERGROUND_WAYS。#477）はトンネルと同じ記号
        way_struct = "tunnel" if name in catalog.UNDERGROUND_WAYS else "elev" if "_elev_" in name else None
        info["struct"] = {"bridge": "bridge", "tunnel": "tunnel"}.get(obj, way_struct)
        # 地下の way のトンネル（地下道 #478、FFU #746）: 中の way と絵がほぼ同じなので、アイコンだけ右下の札に「地」（カーソルの札には足さない）
        if obj == "tunnel" and d.get("way") in catalog.UNDERGROUND_WAYS:
            info["icon_mark"] = UNDER_MARK
    return info


def picture_keys(d, kind, for_cursor):
    """絵にするセルのキーの候補（順に試し、絵のある最初の組を使う）。way-object は奥と手前を重ねる"""
    if kind == "tunnel":
        if for_cursor:
            return [["backimage[n][0]", "frontimage[n][0]"]]
        return None  # アイコンは中の way の絵（下の icon_layers）
    if kind == "bridge":
        return [["backimage[ns][0]"]]
    if kind == "yard":  # 1 タイルの南北の線路（layout 6。両端に階段）の奥の絵
        return [["backimage[6][0][0][0][0][0]"]]
    if kind == "turntable":  # つながりの無い 1 タイル（転車台）の絵（#314）
        return [["image[-][0]"]]
    if kind == "depot":  # 道が南へ出る向き（layout 0）の奥と手前の絵
        return [["backimage[0][0][0][0][0][0]", "frontimage[0][0][0][0][0][0]"]]
    if kind == "marking":  # 路面表示（#187）: MARK_PICTURE のセル
        return [[MARK_PICTURE[d["name"]], "front" + MARK_PICTURE[d["name"]]]]  # 手前の絵（高架版のランプ側の壁。#706）も重ねる
    if kind == "floor":  # 絵の無い高架の床（#664）: 絵は置かず、字と札だけ
        return [[]]
    if kind == "stayed":  # 斜張橋に見せる way（#382）: 主塔のある真ん中のタイル（南北）の絵
        return [["image[ns][0]"]]
    if kind == "sign":  # 北行きの絵（画面の右の角。表が見える）。一方通行は板を反対の向きに向けた絵なので、表が見える image[1]（#200）
        return [["image[1]" if d["name"].endswith("_one_way") else "image[0]"]]
    if kind in ("wall", "catenary"):
        # 近い斜めの分け合うタイル用（twin）は直線を持たないので、平行な 2 つの斜め（nw・se）を重ねる
        return [[f"back{k}", f"front{k}"] for k in ("image[ns]", "image[s]", "image[n]")] + \
            [["backdiagonal[nw]", "frontdiagonal[nw]", "backdiagonal[se]", "frontdiagonal[se]"]]
    return [["image[ns][0]", "frontimage[ns][0]"]]


# ---------------------------------------------------------------- 画像
_sheets = {}
_alpha_sheets = set()  # 半透明の画素を持つシート（チューブのカバー。#443）。書き戻すときもアルファを残す。ほかのシートは RGB だけ


def load_sheet(sheet):
    if sheet not in _sheets:
        _sheets[sheet] = R.load_rgba8(sheet_path(sheet)).copy()
        if (_sheets[sheet][..., 3] < 255).any():
            _alpha_sheets.add(sheet)
    return _sheets[sheet]


def cell_rgba(sheet, r, c):
    """シートのセルを RGBA（0〜1）で。透明色は透明に"""
    x = load_sheet(sheet)[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL].astype(np.float32) / 255
    clear = np.all(np.abs(x[..., :3] * 255 - TRANSPARENT) < 1.5, axis=2)
    x[clear, 3] = 0
    # 半透明のガラス（チューブのカバー。#443）も不透明として重ねる（アイコン・カーソルは 32 画素の小さな絵で、半透明のままだと
    # over・down がアルファを掛けた色を二重に扱い、ガラスが暗い紺の塊になった）
    x[~clear, 3] = 1
    return x


def layers(d, keys, extend=False):
    """keys の組を順に試し、絵のある最初の組を重ねて返す。extend なら、南北の直線（[ns]）を北と南の隣のタイルの位置にも重ねて、
    タイルの縁で切れない長い直線にする（アイコンの絵。大きさは 2 倍のセル）"""
    for group in keys:
        out = np.zeros((CELL, CELL, 4), np.float32)
        for k in group:
            if k in d:
                over(out, cell_rgba(*ref(d[k])))
        if not out[..., 3].any():
            continue
        if not extend:
            return out
        big = np.zeros((2 * CELL, 2 * CELL, 4), np.float32)
        reps = range(-2, 3) if any("[ns]" in k for k in group) else (0,)
        for i in reps:  # 北の隣のタイルは、画面で右上へ（タイルの幅の半分, 高さの半分）
            over(big, out, CELL // 2 + i * NS_STEP[0], CELL // 2 + i * NS_STEP[1])
        return big
    return np.zeros((2 * CELL if extend else CELL, 2 * CELL if extend else CELL, 4), np.float32)


def over(dst, src, x=0, y=0):
    h, w = src.shape[:2]
    H, W = dst.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    al = s[..., 3:4]
    dd = dst[y0:y1, x0:x1]
    dd[..., :3] = s[..., :3] * al + dd[..., :3] * (1 - al)
    dd[..., 3:4] = al + dd[..., 3:4] * (1 - al)


def down(c, k):
    h, w = c.shape[0] // k, c.shape[1] // k
    x = c[:h * k, :w * k].reshape(h, k, w, k, 4)
    al = x[..., 3:4].mean(axis=(1, 3))
    rgb = (x[..., :3] * x[..., 3:4]).mean(axis=(1, 3)) / np.maximum(al, 1e-6)
    return np.concatenate([rgb, al], 2)


def center_crop(c, size):
    """絵のある範囲の真ん中を中心に、size 四方を切る"""
    ys, xs = np.nonzero(c[..., 3] > 0.05)
    out = np.zeros((size, size, 4), np.float32)
    if len(ys) == 0:
        return out
    cy, cx = (ys.min() + ys.max()) // 2, (xs.min() + xs.max()) // 2
    over(out, c, size // 2 - cx, size // 2 - cy)
    return out


def grad(c0, c1, h, w):
    t = (np.add.outer(np.arange(h), np.arange(w)) / max(h + w - 2, 1))[..., None]
    c0, c1 = np.array(c0, np.float32) / 255, np.array(c1, np.float32) / 255
    return np.concatenate([c0 * (1 - t) + c1 * t, np.ones((h, w, 1), np.float32)], 2)


# ---------------------------------------------------------------- ドットの字と記号
# 形は (点の集まり [(x, y)], 幅, 高さ)。左上が (0, 0)
def shape(points):
    x0, y0 = min(p[0] for p in points), min(p[1] for p in points)
    points = [(x - x0, y - y0) for x, y in points]
    return points, max(p[0] for p in points) + 1, max(p[1] for p in points) + 1


def art(*rows):
    return shape([(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == "#"])


# 速度の数字（幅 3px・高さ 9px の自作）。M+ の数字では 4 桁（1200）がほかの部品にぶつかる
DIGITS = {"0": "### #.# #.# #.# #.# #.# #.# #.# ###", "1": ".#. ##. .#. .#. .#. .#. .#. .#. ###",
          "2": "### ..# ..# ..# ### #.. #.. #.. ###", "3": "### ..# ..# ..# ### ..# ..# ..# ###",
          "4": "#.# #.# #.# #.# ### ..# ..# ..# ..#", "5": "### #.. #.. #.. ### ..# ..# ..# ###",
          "6": "### #.. #.. #.. ### #.# #.# #.# ###", "7": "### ..# ..# ..# ..# ..# ..# ..# ..#",
          "8": "### #.# #.# #.# ### #.# #.# #.# ###", "9": "### #.# #.# #.# ### ..# ..# ..# ###"}
BOLT = art("....####", "...####.", "..####..", ".####...", "########", "...####.", "...###..", "..###...", "..##....",
           ".##.....", ".#......")
STRUCT = {
    "elev": art("##########", "##########", ".##....##.", ".##....##.", ".##....##.", ".##....##."),
    "tunnel": art("..######..", ".########.", "###....###", "##......##", "##......##", "##......##"),
    "bridge": art("##########", "#.#.##.#.#", "##########", "..........", "##..##..##", "..##..##.."),
}
# 道路のカーブの形ごとの壁・内壁（#746）: 直線の絵が基本の版と同じなので、左下（壁は構造の記号が無い）に形の記号を置く。基本の版は無し
CURVE = {
    "arc": art("###.....", "#####...", "...###..", "....###.", ".....##.", "......##", "......##", "......##"),
    "ell": art("##......", "##......", "##......", "##......", "##......", "##......", "########", "########"),
}
_glyphs = {}


def glyphs():
    """FONT_BDF の字 → (点の集まり, 送り幅)。word() は字の外形だけを使い、下をそろえる"""
    if _glyphs:
        return _glyphs
    code = None
    with open(FONT_BDF, encoding="utf8") as f:
        lines = iter(f.read().split("\n"))
    for line in lines:
        t = line.split()
        if t[:1] == ["ENCODING"]:
            code = int(t[1])
        elif t[:1] == ["DWIDTH"]:
            advance = int(t[1])
        elif t[:1] == ["BBX"]:
            w, h, ox, oy = map(int, t[1:5])
        elif t[:1] == ["BITMAP"]:
            points = []
            for r, row in enumerate(iter(lambda: next(lines).strip(), "ENDCHAR")):
                bits = bin(int(row, 16))[2:].zfill(len(row) * 4)
                points += [(ox + c, r - oy - h) for c in range(w) if bits[c] == "1"]
            _glyphs[chr(code)] = (points, advance)
    return _glyphs


def digit_run(run):
    return shape([(i * 4 + x, y) for i, ch in enumerate(run) for y, r in enumerate(DIGITS[ch].split())
                  for x, c in enumerate(r) if c == "#"])


def items_forms(items):
    """設定の隅・札の中身（字か @記号）→ [(形, 色)]"""
    out = []
    for item in items:
        if not item.startswith("@"):
            out.append((word(item), WHITE))
        elif item[1:] in CFG.symbols:
            rows, color = CFG.symbols[item[1:]]
            out.append((art(*rows), tuple(color) if color else WHITE))
        else:
            out.append((BOLT, YELLOW) if item == "@bolt" else (STRUCT[item[1:]], WHITE))
    return out


def word(body):
    """字の並びの形。2 桁以上の数字は DIGITS、ほかは M+ の字。下をそろえて 1px 空けて並べる。設定の glyphs にある字はそれを使う"""
    parts = []
    own = CFG.glyphs if CFG else {}
    for run in re.findall(r"\d{2,}|.", body):
        if any(ch in own for ch in run):  # 設定の字を含む並びは 1 字ずつ（設定に無い字は同じ決まりの字）
            parts += [art(*own[ch]) if ch in own else digit_run(ch) for ch in run]
        elif len(run) > 1:
            parts.append(digit_run(run))
        elif run in glyphs():
            parts.append(shape(glyphs()[run][0]))
        else:
            hint = "設定の glyphs に足す" if CFG else "docs/objects/icons.md の「字を足す」"
            raise SystemExit(f"[icon] {FONT_BDF} に字が無い: {run}（{hint}）")
    height = max(p[2] for p in parts)
    points, x = [], 0
    for pts, w, h in parts:
        points += [(x + px, height - h + py) for px, py in pts]
        x += w + 1
    return shape(points)


def stamp(dst, form, x, y, color=WHITE):
    """1px の暗い縁取りつきで置く。x・y が負なら、右・下の端からの位置"""
    points, w, h = form
    height, width = dst.shape[:2]
    x = width - w + x if x < 0 else x
    y = height - h + y if y < 0 else y
    ring = [(x + px + dx, y + py + dy) for px, py in points for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
    for pts, col in ((ring, INK), ([(x + px, y + py) for px, py in points], color)):
        for px, py in pts:
            if 0 <= px < width and 0 <= py < height:
                dst[py, px, :3] = np.array(col, np.float32) / 255
                dst[py, px, 3] = 1


# ---------------------------------------------------------------- アイコンとカーソル
OLD_MARK = "旧"  # 旧描画位置の物のアイコンの印（右上。稲妻があるときはその左）


def make_icon(info, pic):
    """32px のアイコン（RGBA 0〜1）。四隅の意味は固定（docs/objects/icons.md の「アイコンの規格」）"""
    ic = grad(*background(info), ICON, ICON)
    over(ic, pic)
    if CFG:
        return stamp_corners(ic, info["corners"])
    head = info["speed"] or info["label"]
    if head:
        stamp(ic, word(head), 1, 1)
    right = -1
    if info["kind"] == "catenary":
        stamp(ic, BOLT, right, 1, YELLOW)
        right -= BOLT[1] + 2
    if info["old"]:
        stamp(ic, word(OLD_MARK), right, 1)
    if info["struct"]:
        stamp(ic, STRUCT[info["struct"]], 1, -1)
    if info["curve"]:
        stamp(ic, CURVE[info["curve"]], 1, -1)
    mark = VERSION_MARK[info["version"]] if info["version"] else info.get("icon_mark")
    if mark:
        stamp(ic, word(mark), -1, -1)
    return ic


def background(info):
    return (CFG.colors if CFG else WAY_BG)[info["way"]]


def stamp_corners(ic, corners):
    """設定の中身を四隅に置く。1 つの隅に 2 つ以上あるときは、2px 空けて横に並べる（左の隅は左から、右の隅は右端にそろえる）"""
    for key, x, y in (("tl", 1, 1), ("tr", -1, 1), ("bl", 1, -1), ("br", -1, -1)):
        forms = items_forms(corners[key])
        for form, color in (forms if x > 0 else forms[::-1]):
            stamp(ic, form, x, y, color)
            x += (form[1] + 2) * (1 if x > 0 else -1)
    return ic


def plate_label(info):
    if CFG:
        return "".join(info["corners"]["plate"])
    mark = VERSION_MARK.get(info["version"], "")
    return (info["speed"] or info["label"] or "") + mark


def make_cursor(info, pic):
    """256px のカーソル（RGBA 0〜1）。絵の上に札を足す"""
    cur = pic.copy()
    if CFG:
        forms = items_forms(info["corners"]["plate"])
    else:
        label = plate_label(info)
        bolt = info["kind"] == "catenary"
        forms = ([(BOLT, YELLOW)] if bolt else []) + ([(word(label), WHITE)] if label else [])
    if not forms:
        return cur
    w = sum(f[1] for f, _ in forms) + 2 * (len(forms) - 1) + 2 * PLATE_PAD
    pl = grad(*background(info), PLATE_H, w)
    x = PLATE_PAD
    for form, color in forms:
        stamp(pl, form, x, (PLATE_H - form[2]) // 2, color)
        x += form[1] + 2
    pl = pl.repeat(SCALE, 0).repeat(SCALE, 1)  # 札は絵（SCALE 倍）に合わせて、ドットのまま大きくする
    over(cur, pl, CELL // 2 - pl.shape[1] // 2, PLATE_TOP)
    return cur


def icon_source(d, info, dats):
    """アイコンの絵にする (dat, キーの候補) の並び（下から重ねる）。トンネルは中の way の絵、架線・電化は敷く先の軌道の上"""
    if info["kind"] == "tunnel":
        way = dats[d["way"]]
        return [(way, picture_keys(way, "way", False))]
    own = (d, picture_keys(d, info["kind"], False))
    track = info.get("under") if CFG else catalog.catenary_track(d["name"]) if info["kind"] == "catenary" else None
    if track:
        return [(dats[track], picture_keys(dats[track], "way", False)), own]
    return [own]


def used_cells(d, keys):
    """layers が使う組（絵のある最初の組）のセル"""
    for group in keys:
        cells = [ref(d[k]) for k in group if k in d]
        if any(cell_rgba(*c)[..., 3].any() for c in cells):
            return cells
    return []


def cell_digest(sheet, r, c):
    """セルの RGB の sha256（行を上から。check_lib.py の cell_digest と同じ並び）"""
    x = load_sheet(sheet)[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL, :3]
    return hashlib.sha256(np.ascontiguousarray(x, dtype=np.uint8).tobytes()).hexdigest()


def icon_picture(d, info, dats):
    sources = icon_source(d, info, dats)
    (d, keys), above = sources[0], sources[1:]
    if info["kind"] == "sign" and "crosswalk" in info["name"]:  # 路面の横断歩道（#162）: 柱も板も無いので、縞の全体を 1/3 に縮める
        return crosswalk_picture(layers(d, keys))
    if info["kind"] == "sign":  # 標識の上の側（板と柱の上）を ICON/2 四方で切り、画素のまま 2 倍にする（板の字がつぶれないように）
        return sign_picture(layers(d, keys))
    if info["kind"] in ("sidewalk", "depot", "yard", "turntable", "stayed"):  # 敷石・車庫・転車台・斜張橋はタイル 1 枚なので、つなげず、タイル 1 枚を 1/4 にして菱形を見せる
        return down(center_crop(layers(d, keys), 4 * ICON * SCALE), 4 * SCALE)
    big = layers(d, keys, extend=True)
    for sd, sk in above:
        over(big, layers(sd, sk, extend=True))
    return down(center_crop(big, 2 * ICON * SCALE), 2 * SCALE)


def crosswalk_picture(c):
    """縞と停止線の全体（外接の四角）を、ICON の中央に 1/3 に縮めて置く"""
    ys, xs = np.nonzero(c[..., 3] > 0.05)
    out = np.zeros((3 * ICON * SCALE, 3 * ICON * SCALE, 4), np.float32)
    if len(ys):
        over(out, c, 3 * ICON * SCALE // 2 - (xs.min() + xs.max()) // 2, 3 * ICON * SCALE // 2 - (ys.min() + ys.max()) // 2)
    return down(out, 3 * SCALE)


def sign_picture(c):
    ys, xs = np.nonzero(c[..., 3] > 0.05)
    out = np.zeros((ICON // 2, ICON // 2, 4), np.float32)
    if len(ys):
        over(out, c, ICON // 4 - (xs.min() + xs.max()) // 2, 2 - ys.min())
    return out.repeat(2, 0).repeat(2, 1)


def put(sheet, r, c, rgba):
    """RGBA（0〜1）を、シートのセルの左上から書く。特殊色を 1 ずらし、透明な所は透明色にする（sheetlib の finalize）"""
    arr = (np.clip(rgba, 0, 1) * 255 + 0.5).astype(np.uint8)
    rgb, _ = R.finalize(arr)
    full = load_sheet(sheet)
    h, w = rgb.shape[:2]
    y0, x0 = r * CELL, c * CELL
    full[y0:y0 + CELL, x0:x0 + CELL, :3] = TRANSPARENT  # セルを空けてから書く
    full[y0:y0 + h, x0:x0 + w, :3] = rgb
    cell = full[y0:y0 + CELL, x0:x0 + CELL]
    # 半透明のシートでは、透明色の画素はアルファ 0（RGB だけのシートは、今までどおり全部 255）
    cell[..., 3] = np.where(np.all(cell[..., :3] == TRANSPARENT, axis=2), 0, 255) if sheet in _alpha_sheets else 255


def key_sheets(d, keys):
    """キーの候補が指すセルのシート（画素は読まない）"""
    return {ref(d[k])[0] for group in keys or () for k in group if k in d}


def main(targets=None, own_only=False):
    dats = {}
    for p in CFG.dats() if CFG else sorted(glob.glob(os.path.join(SRC, "*.dat"))):
        if os.path.basename(p) in SKIP_DATS:
            continue
        d = read_dat(p)
        # 大きさの違う pak の dat にはセルの位置がずれて書くので、書く前に止める（SHEET_PAK_SIZE の付け忘れ）
        if CFG and int(d.get("cell_size", CELL)) != CELL:
            raise SystemExit(f"[icon] {p}: cell_size={d['cell_size']} と今のセル {CELL} が違う。SHEET_PAK_SIZE を合わせる")
        dats[d["name"]] = d
    if CFG and not dats:
        raise SystemExit(f"[icon] dat が 1 つも無い。設定の root・path を確かめる: {CFG.root} / {CFG.path}")
    touched, skipped = set(), set()
    gone, gone_names, gone_sheets = set(), [], set()  # 読むシートが無くて飛ばした物（#409）: 無いシート、物の名前、物が書くシート
    written = {}  # シート → {(物, icon|cursor): (行, 列)}。書いたセルの控え（write_cells）に使う
    targets = set(targets or ())
    for name, d in dats.items():
        if "icon" not in d:
            continue  # 踏切（obj=crossing。#111）は道具が無く、アイコン・カーソルを持たない
        isheet, ir, ic_ = ref(d["icon"])
        csheet, cr, cc = ref(d["cursor"])
        info = describe(d)
        if CFG:
            info.update(CFG.resolve(d, dats))
        sources = icon_source(d, info, dats)
        pkey_sheets = set().union(*(key_sheets(sd, sk) for sd, sk in sources))
        ckeys = picture_keys(d, info["kind"], True)
        if targets and not {isheet, csheet} & targets:
            # ほかのシートの絵から作るアイコン（トンネルは中の way の絵。#141）は、絵のシートを渡したときにも作り直す。
            # own_only（render.py から呼ぶとき）は、ほかのプロセスが描いている途中のシートに書かないよう、書かずに知らせる
            if not (pkey_sheets | key_sheets(d, ckeys)) & targets:
                continue
            if own_only:
                skipped.add(name)
                continue
        # 一部の対象だけ描いた手元（256 の描き残しなど）では、読むシートが無い物がある。物ごと飛ばし、控えも変えない（#409）
        need = {isheet, csheet} | pkey_sheets | key_sheets(d, ckeys)
        missing = sorted(s for s in need if not os.path.exists(sheet_path(s)))
        if missing:
            for s in missing:  # シートができたら描き直すように控える（render_done.py。#571）
                R.note_read(sheet_path(s))
            gone.update(missing)
            gone_names.append(name)
            gone_sheets |= {isheet, csheet}
            continue
        icells = [c for sd, sk in sources for c in used_cells(sd, sk)]
        ccells = used_cells(d, ckeys)
        rows_by_sheet = {isheet: [], csheet: []}
        rows_by_sheet[isheet] += [(name, "icon", *c, cell_digest(*c)) for c in icells if c[0] != isheet]
        rows_by_sheet[csheet] += [(name, "cursor", *c, cell_digest(*c)) for c in ccells if c[0] != csheet]
        for sheet, rows in () if CFG else rows_by_sheet.items():
            stamps = load_stamps(sheet)
            stamps[:] = [t for t in stamps if t[0] != name] + rows
        icon = make_icon(info, icon_picture(d, info, dats))
        cell = np.zeros((CELL, CELL, 4), np.float32)
        cell[:ICON, :ICON] = icon
        cur = make_cursor(info, layers(d, picture_keys(d, info["kind"], True)))
        # 絵を読み終えてから書く（同じシートのセルを読む物がある）
        put(isheet, ir, ic_, cell)
        put(csheet, cr, cc, cur)
        written.setdefault(isheet, {})[(name, "icon")] = (ir, ic_)
        written.setdefault(csheet, {})[(name, "cursor")] = (cr, cc)
        touched |= {isheet, csheet}
        print(f"[icon] {name}: {isheet}.{ir}.{ic_} / {csheet}.{cr}.{cc} {plate_label(info)}")
    for sheet in sorted(touched):
        if sheet in _alpha_sheets:  # 半透明の画素のあるシート（チューブのカバー。#443）はアルファを残して書く
            R.save_rgba(sheet_path(sheet), _sheets[sheet])
        else:
            R.save_rgb(sheet_path(sheet), _sheets[sheet][..., :3])
        print(f"[icon] wrote {sheet}.png")
        if CFG:
            continue
        write_stamps(sheet, dats)
        write_cells(sheet, dats, written.get(sheet, {}), {k for w in written.values() for k in w})
    if not targets and not CFG:  # 全部を書いたときは、アイコンを書かなくなったシートの控えを消す
        for suffix in (STAMP_SUFFIX, CELLS_SUFFIX):
            for path in glob.glob(os.path.join(SRC, "*" + suffix)):
                if os.path.basename(path)[:-len(suffix)] not in touched | gone_sheets:  # 飛ばした物のシートの控えは残す
                    os.remove(path)
                    print(f"[icon] removed {os.path.basename(path)}")
    if skipped:
        print("[icon] 描いたシートの絵から作るアイコン・カーソルが、ほかのシートにある（書いていない）。描き終えたら作り直す: "
              "blender -b --factory-startup --python-exit-code 1 --python blender/icons.py -- " + " ".join(sorted(targets)))
    if gone_names:  # run_in_new_blender は [icon] の行だけを出す
        print(f"[icon] 読むシートが無いので {len(gone_names)} 物を飛ばした（アイコン・カーソルを書いていない）。要るなら描いてから流し直す")
        print(f"[icon] 無いシート（{len(gone)} 枚）: " + " ".join(sorted(gone)))
        print("[icon] 飛ばした物: " +" ".join(sorted(gone_names)))


# ---------------------------------------------------------------- ほかのシートの絵の控え（#141）
# ほかのシートのセルから作ったアイコン・カーソル（トンネルのアイコンは中の way のシートの絵）について、そのセルの sha256 を、
# アイコン・カーソルを書いたシートの横の控え（<シート>.icon_sources.txt）に書く。check_icons.py が今のシートと比べ、
# 絵のシートを描き直してアイコンを作り直し忘れたことに気づく（check.sh は Blender を使わないので、絵を作って比べられない）。
# 控えをシートごとに分けるのは、render_parallel.py で並べて描くとき、シートとその控えを同じプロセスが続けて書くようにするため
STAMP_SUFFIX = ".icon_sources.txt"  # check_icons.py と同じ
STAMP_HEADER = "# 物 icon|cursor 絵のシート 行 列 sha256（blender/icons.py が書き、check_icons.py が今のシートと比べる。#141）"
_stamps = {}


def load_stamps(sheet):
    """シートの控えの行 [(物, icon|cursor, 絵のシート, 行, 列, sha256)]"""
    if sheet not in _stamps:
        path = os.path.join(SRC, sheet + STAMP_SUFFIX)
        rows = []
        if os.path.exists(path):
            for line in open(path, encoding="utf8"):
                t = line.split()
                if len(t) == 6 and not line.startswith("#") and t[3].isdigit() and t[4].isdigit():  # 壊れた行は捨てて書き直す
                    rows.append((t[0], t[1], t[2], int(t[3]), int(t[4]), t[5]))
        _stamps[sheet] = rows
    return _stamps[sheet]


def write_stamps(sheet, dats):
    """控えを書く（dat に無い物の行は落とす）。行が無ければ控えを消す"""
    path = os.path.join(SRC, sheet + STAMP_SUFFIX)
    rows = sorted(t for t in load_stamps(sheet) if t[0] in dats)
    if not rows:
        if os.path.exists(path):
            os.remove(path)
        return
    with open(path, "w", encoding="utf8", newline="\n") as f:
        f.write(STAMP_HEADER + "\n")
        for t in rows:
            f.write("%s %s %s %d %d %s\n" % t)


# ---------------------------------------------------------------- 書いたセルの控え（#330）
# icons.py が書いたアイコン・カーソルのセルの sha256 を、そのシートの横の控え（<シート>.icon_cells.txt）に書く。
# check_icons.py が今のシートと比べ、icons.py を流さずに描いたシート（render_icon の仮のアイコン・仮のカーソルのまま）に気づく
# （#318 で、ami_mark_junction4_c が仮の「M」のアイコンのままマージされた）。控えをシートごとに分けるのは、上の控えと同じ理由
CELLS_SUFFIX = ".icon_cells.txt"  # check_icons.py と同じ
CELLS_HEADER = "# 物 icon|cursor 行 列 sha256（blender/icons.py が書いたセル。check_icons.py が今のシートと比べる。#330）"


def write_cells(sheet, dats, rows_now, written_any):
    """書いたセルの控えを書く。前の控えのうち、今回どこかのシートに書いた物（written_any。セルが別のシートへ移った物を含む）と
    dat に無い物の行は落とす（own_only で書かなかった物の行は残す）。sha256 は put の後のシート（保存する画素）から取る"""
    path = os.path.join(SRC, sheet + CELLS_SUFFIX)
    rows = {}
    if os.path.exists(path):
        for line in open(path, encoding="utf8"):
            t = line.split()
            if len(t) == 5 and not line.startswith("#") and t[2].isdigit() and t[3].isdigit():
                rows[(t[0], t[1])] = (int(t[2]), int(t[3]), t[4])
    rows = {k: v for k, v in rows.items() if k not in written_any}
    for (name, kind), (r, c) in rows_now.items():
        rows[(name, kind)] = (r, c, cell_digest(sheet, r, c))
    rows = {k: v for k, v in rows.items() if k[0] in dats}
    if not rows:
        if os.path.exists(path):
            os.remove(path)
        return
    with open(path, "w", encoding="utf8", newline="\n") as f:
        f.write(CELLS_HEADER + "\n")
        for (name, kind), (r, c, digest) in sorted(rows.items()):
            f.write(f"{name} {kind} {r} {c} {digest}\n")


def run_in_new_blender(targets):
    """render.py から呼ぶ。シートの場面と分けるため、別の Blender で動かす"""
    cmd = [bpy.app.binary_path, "-b", "--factory-startup", "--python", os.path.abspath(__file__), "--", "--own"] + list(targets)
    env = {k: v for k, v in os.environ.items() if k != "ICONS_CONFIG"}  # AMI の描画は、ほかのアドオン向けの設定を引き継がない
    r = subprocess.run(cmd, cwd=os.path.join(_HERE, ".."), env=env, capture_output=True,text=True, encoding="utf8", errors="replace")
    for line in r.stdout.splitlines():
        if line.startswith("[icon]") or "Error" in line or "Traceback" in line:
            print(line)
    if r.returncode != 0 or "Traceback" in r.stdout + r.stderr:
        print(r.stderr[-3000:])
        raise SystemExit("[icon] アイコン・カーソルの書き込みに失敗")


def wait_for_slot():
    """単独で流した icons.py は、render_parallel.py と同じ枠（tools/blender/render_slots.py）を 1 つ取ってから動く。空きが無ければ待つ
    （待つ上限は環境変数 ICONS_SLOT_WAIT の秒数。既定 1800。超えたら止まる。#604）。取った枠はプロセスが終われば OS が外す。
    取らないとき: render.py の子（--own。親の Blender が枠を持っている）、環境変数 SHEET_SLOT_HELD=1（呼んだ側が枠を持っている）、
    ICONS_CONFIG が渡されたとき（pak256 の ami_way.py など。呼んだ側が枠を取って起動する）"""
    if "--own" in sys.argv or os.environ.get("SHEET_SLOT_HELD") == "1" or os.environ.get("ICONS_CONFIG"):
        return
    import render_slots

    pool = render_slots.SlotPool(R.sheet_settings.SLOT_DIR, R.sheet_settings.SLOTS)
    try:
        wait = float(os.environ.get("ICONS_SLOT_WAIT") or 1800)
    except ValueError:
        raise SystemExit("[icon] ICONS_SLOT_WAIT は秒数（数）で渡す: " + os.environ["ICONS_SLOT_WAIT"])
    slot = render_slots.acquire_wait(
        pool, timeout=wait,
        report=lambda sec, total: print(f"[icon] Blender の枠が空くのを待っている（合計 {total}、{sec} 秒待った。上限 {int(wait)} 秒）", flush=True))
    if slot is None:
        raise SystemExit(f"[icon] Blender の枠が {int(wait)} 秒待っても空かなかった（ICONS_SLOT_WAIT で上限を変えられる）")
    print(f"[icon] 枠 {slot.index} を取った", flush=True)
    globals()["_SLOT"] = slot  # 終わるまで持つ


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    own = "--own" in args  # render.py の子（run_in_new_blender）。描いた対象の名前が来る
    names = [a for a in args if a != "--own"]
    if "--" in sys.argv and not own:
        names = run_checks.asked_targets(["--", *names])  # 空・名前でない引数は止める（#573）
        unknown = [n for n in names if not os.path.exists(sheet_path(n))]
        if unknown:
            raise SystemExit(f"[icon] シートが無い（名前を確かめるか、先に描く）: {' '.join(unknown)}")
    wait_for_slot()  # 引数の誤りで止まるときは、枠を待たずにすぐ止める
    main(set(names) or None, own_only=own)
