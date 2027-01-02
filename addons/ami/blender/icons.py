"""AMI のアイコン・カーソル（#25）。描いたシートの絵から作り、シートのアイコンとカーソルのセルに書き込む。

    blender -b --factory-startup --python-exit-code 1 --python blender/icons.py [-- シート名 ...]

--python-exit-code 1 は --python より前に置く（無いと、中で例外が出ても Blender の終了コードは 0。#412）。
アドオンのディレクトリで動かす。シート名を渡さなければ全部。render.py は描いたシートについて、最後にこれを別の Blender で動かす
（シートの場面と分けるため）。決まり（2026-11-21、ユーザーの決定。#25 の案 A・版の字は漢字）:

- アイコン（32px）は四隅の意味を固定する（#549。案 A）: 左上 = 最高速度か種類の字、右上 = 稲妻と「旧」、左下 = 構造の記号
  （高架・橋・トンネル。橋脚は高架）かカーブの形の記号（_arc・_ell の壁）、右下 = 版の漢字（単・後・中・前・双）か「地」・「錐」・「閉」・車線の数。背景色 = 種類（WAY_BG）。
  字はドットで、速度は幅 3px の自作の数字、ほかは M+ 10px（icon_font.bdf）。どれも 1px の暗い縁取り。
  絵は、その物の直線のセルを北と南の隣のタイルの位置にもつないで半分にしたもの（盛土の手前の版は 1/3、歩道などはタイル 1 枚を 1/4 に）。
  架線・電化は、敷く先の軌道（catalog.catenary_track）の上に重ねる。
  部品の位置・大きさ・色と、物ごとに付ける物の規格は docs/objects/icons.md の「アイコンの規格」
- カーソル（256px のセル）: その物の直線の絵（トンネルは坑口）に、アイコンと同じ背景色の札で「速度 + 版」（例 160後。字はアイコンと同じドット）
- 絵と札の中身は dat から読む（名前・obj・waytype・topspeed と、image[ns] などのキーが指すセル）。dat の icon・cursor が指すセルに書く
- シート名を渡すと、そのシートに書くアイコン・カーソルと、そのシートの絵から作るアイコン・カーソル（トンネルは中の way の絵、
  twin の壁は front の版の斜め）を書き直す（#141）。render.py は --own を付けて呼び、描いたシートにだけ書く（並べて描くとき、
  ほかのプロセスが描いている途中のシートを上書きしないように）。ほかのシートにある分は、描き終えてから流す命令を出す
- シート名を渡さずに流した全部の描画は、シートの組に分けて、描画の枠の数まで子の Blender を並べる（#960。run_parallel）。
  書くシートと、そのシートの絵を読んで作る物のシートは同じ組にするので、1 つのシートを書くのも読むのも 1 つのプロセスだけ。
  同時に動かす数は SHEET_JOBS・SHEET_SLOTS まで（SHEET_JOBS=1 は、今までどおり 1 本で順に描く）
- 読むシート（書くシートと、絵にするシート）が無い物は飛ばし、その物の控えも変えない。何が無くて何を飛ばしたかを最後に知らせる（#409。
  一部の対象だけ描いた 256 など）
- AMI の外の物（pak256 など）には、環境変数 ICONS_CONFIG の JSON で、場所・名前の頭と種類・地の色・四隅と札の中身・下に敷く道・字と記号を渡す
  （icons_config.py と docs/objects/icons.md の「ほかのアドオンから使う」。#532）。このときは控え（下の 2 つ）を書かない
- ほかのシートの絵から作った物は、絵のセルの sha256 を、書いたシートの横の <シート>.icon_sources.txt に控える。check_icons.py が比べる
- 書いたアイコン・カーソルのセルの sha256 を、書いたシートの横の <シート>.icon_cells.txt に控える。check_icons.py が比べ、
  icons.py を流していないシート（アイコン・カーソルが空か古いまま）に気づく（#330）
"""
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

import bpy
import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "..", "..", "tools", "blender"))
sys.path.insert(0, _HERE)  # Blender の --python は、スクリプトのディレクトリを探す先に入れない
import catalog  # noqa: E402
import sheet_rows  # noqa: E402  駅の建物のカーソルの切り出し方（#1467）
import donor_dat  # noqa: E402  分岐の追加画像の提供用の dat の名前
import icon_groups  # noqa: E402  全部の描画を並べるときのシートの組分け（#960）
import icon_info  # noqa: E402  札の中身（色の種類と字。Blender を使わない。#767）
import icons_config  # noqa: E402
import marking_kinds  # noqa: E402  路面表示の種類ごとの表（アイコンの絵にする形。#352）
import run_checks  # noqa: E402  対象の引数の確かめ（#573）
import sheetlib as R  # noqa: E402

SCALE = R.SCALE  # pak の大きさ（pak128 を 1 とする倍率。sheet_settings.PAK_SIZE）。アイコン（ICON px）は大きさによらず 32px のまま
SRC = os.path.join(_HERE, "..", "src" + R.sheet_settings.SUFFIX)
CELL = R.CELL
ICON = 32
GHOST_ALPHA = 0.35  # 柱の無い信号機のアイコンに出す信号機の絵の濃さ（#1144）
TALL_SIGN_PX = 40 * SCALE  # これより絵が高い標識は「背の高い標識」（is_tall_sign。#893）
SKIP_DATS = (donor_dat.DONOR_DAT,)
CFG = icons_config.load(os.environ.get("ICONS_CONFIG", ""))  # None は AMI（#532）


def sheet_path(sheet, suffix=".png"):
    """シート（と、その横の控え）のパス"""
    return CFG.file(sheet, suffix) if CFG else os.path.join(SRC, sheet + suffix)


WHITE = (255, 255, 255)
INK = (10, 10, 10)  # 字と記号の縁取り
YELLOW = (255, 225, 30)  # 稲妻
TRANSPARENT = np.array(R.TRANSPARENT)
# カーソルの札の位置（セルの中の上端。横は真ん中）と大きさ（等倍の px）
PLATE_TOP = 78 * SCALE
PLATE_TOP_SHELTER = 60 * SCALE  # 屋根つきのバス停・タクシー乗り場（#1454）の札。上屋がタイルの奥の縁に立つので、屋根に重ならない高さへ上げる
PLATE_H = 14
PLATE_PAD = 3  # カーソルの札の、中身の左右の余白（等倍の px）
NS_STEP = (64 * SCALE, -32 * SCALE)  # 南北の直線で、北の隣のタイルの画面のずれ（pak128 のタイルは幅 128・高さ 64）


# ---------------------------------------------------------------- dat を読む
def ref(v):
    """"sheet.r.c,x,y" や "> sheet.r.c" → (シート, 行, 列)"""
    v = v.lstrip("> ").split(",")[0]
    sheet, r, c = v.rsplit(".", 2)
    return sheet, int(r), int(c)


# 路面表示（#187）の、絵にするセル（北へ向かう腕・北南の直線・北が閉じた T字の中心）: tools/blender/marking_kinds.py の KINDS の icon（#352）。
# 左上の字は catalog.MARK_LABELS
MARK_PICTURE = {_n: f"image{marking_kinds.KINDS[_k].icon}[0]" for _n, _k in catalog.MARKINGS.items()}
MARK_PICTURE.update({_n: "image[ns][0]" for _n in catalog.ROAD_WEARS})  # 傷んだ路面と草（#1517）は直線
MARK_PICTURE[catalog.ANTISLIP] = "imageup2[12][0]"  # 滑り止め舗装（#2105）は、手前へ下る 2 段の坂


def describe(d):
    """dat から、アイコンの決まりに使う中身を取る（AMI の決まりは icon_info.describe）"""
    if CFG:  # AMI の名前の決まりは使わない。絵の作り方は obj で、四隅の中身は設定で決める
        kind = {"building": "depot", "bridge": "bridge", "tunnel": "tunnel", "way-object": "wall"}.get(d["obj"], "way")
        return dict(name=d["name"], kind=kind)  # 四隅・色・下に敷く物は、全部の dat を読んだ後に main が CFG.resolve で足す
    return icon_info.describe(d)


MAST_T_KEY = {"t_se": "image[6]", "t_nw": "image[7]"}


def picture_keys(d, kind, for_cursor):
    """絵にするセルのキーの候補（順に試し、絵のある最初の組を使う）。way-object は奥と手前を重ねる"""
    if kind == "tunnel":
        if for_cursor:
            return [["backimage[n][0]", "frontimage[n][0]"]]
        return None  # アイコンは中の way の絵（下の icon_layers）
    if kind == "bridge":
        if d["name"] == catalog.SIDEWALK_STAIRS_BRIDGE:  # 歩道橋（#1596）: 中間は高架の歩道と同じ絵なので、階段の見える端（東から西へ 2 段上る。段の明暗がいちばんはっきりする）の奥と手前を重ねる
            return [["backramp2[w][0]", "frontramp2[w][0]"]]
        return [["backimage[ns][0]"] + (["frontimage[ns][0]"] if d["name"] in (catalog.TRUSS_BRIDGE, catalog.SUSPENSION_BRIDGE) else [])]  # 鉄橋（#1329）と吊り橋（#1514）は手前の絵も重ねる
    if kind == "tollgate":  # 料金所（#690）: 南北の道路（layout 0）の奥と手前の絵
        return [["backimage[0][0][0][0][0][0]", "frontimage[0][0][0][0][0][0]"]]
    if kind == "airport_overrun":  # 滑走路の端の建物（#831）: 向き 0 の真ん中の升（3 × 4 の x 1・y 1）
        return [["backimage[0][1][1][0][0][0]"]]
    if kind == "ground_vehicle":  # 空港の地上の作業車（#1693）: アイコンは車の形が出る向き 1、カーソルは向き 0
        return [[f"backimage[{0 if for_cursor else 1}][0][0][0][0][0]"]]
    if kind == "heliport":  # ヘリポート（#1858）: 16 向きとも同じ絵
        return [["backimage[0][0][0][0][0][0]"]]
    if kind == "airport_lights":  # 同（進入灯。1 × 4 の y 1）
        return [["backimage[0][1][0][0][0][0]"]]
    if d["name"] == catalog.QUAY_LIGHT_STOP:  # 灯つきの岸壁（#1659）: 天端は、手前の光が重なって元の色になる（RAIL_CANOPIES と同じ）
        return [["backimage[0][0][0][0][0][0]", "frontimage[0][0][0][0][0][0]"]]
    if kind in ("airport_stand", "quay_stop"):  # 大型の駐機場（#1046）: 南につながる向き（layout 0）の奥の絵。護岸の船の停留所（#1638）は水が南の向き
        return [["backimage[0][0][0][0][0][0]"]]
    if kind == "airport_hangar":  # 3×3 の格納庫の建物と車庫（#1046）。アイコンは 3×3 の全体（hangar_picture）。カーソルは向き 0 の
        # 原点の升（建物は北の角の升。押す升。車庫は口の升）の奥と手前の絵。真ん中の升は床と屋根だけで、浮いた板に見える
        return [["backimage[0][0][0][0][0][0]", "frontimage[0][0][0][0][0][0]"]]
    if kind == "yard":  # 1 タイルの南北の線路（layout 6。両端に階段）の奥の絵
        return [["backimage[6][0][0][0][0][0]"]]
    if d["name"] == catalog.GUIDEWAY_STATION:  # 新交通の高架駅（#1703）: 南北の両端を切った形に手前の柵を重ねる
        return [["backimage[6][0][0][0][0][0]", "frontimage[6][0][0][0][0][0]"]]
    if kind == "guideway_footbridge":  # 新交通の駅の橋（#1766）: 橋は南北にまたぐ形、階段は道が東西・ビット 3 の形（屋根と柵が斜めに見える）の奥と手前
        layout = 9 if d["name"] in catalog.GUIDEWAY_FOOTBRIDGE_STAIRS else 1
        return [[f"{key}[{layout}][0][0][0][0][0]" for key in ("backimage", "frontimage")]]
    if d["name"] in catalog.RAIL_CANOPIES:  # 上屋つき（#1330）: 奥の絵の床は、手前の光が重なって元の色になる（#1419）ので、光も重ねる
        return [["backimage[6][0][0][0][0][0]", "frontimage[6][0][0][0][0][0]"]]
    if kind == "platform":  # プラットホーム（#691）: 1 タイルの南北の線路（layout 6。両端にスロープ。西の側）の奥の絵
        # 路面電車の曲線のホーム（#1092）は、曲がり角の形（layout 38。両端にスロープ。弧の外側）
        return [["backimage[%d][0][0][0][0][0]" % (38 if d["name"].endswith("_curve") else 6)]]
    if d["name"] in (*catalog.ROPEWAY_STATIONS, catalog.ROPEWAY_HALL):  # ロープウェイの駅（#1513）は屋根が手前の絵なので、奥と手前を重ねる
        return [["backimage[0][0][0][0][0][0]", "frontimage[0][0][0][0][0][0]"]]
    if d["name"] == f"{catalog.AIRPORT_LOUNGE_STOP}_right":  # 右の版（#1934）は、長い通路が見える向き（固定橋が北の列）
        return [["backimage[1][0][0][0][0][0]"]]
    if kind == "station":  # 駅舎（#1330）・都市の駅の建物（#1455・#1467）: 正面が南の向き（layout 0）の、全部のマス（station_whole が組む）
        return [[k for k, _, _ in station_tiles(d)]]
    if kind == "footbridge":  # 跨線橋（#1330）: 南北の線路の手前の、北の端の形（layout 12）。階段の口と橋の窓が見える。1 マスだけの形（14）は橋だけ（#1374）
        layout = 10 if d["name"] == catalog.RAIL_FOOTBRIDGE_REVERSE else 12  # 逆向き（#1379）は南の端の形
        return [[f"{key}[{layout}][0][0][0][0][0]" for key in ("backimage", "frontimage")]]
    if kind == "turntable":  # つながりの無い 1 タイル（転車台）の絵（#314）
        return [["image[-][0]"]]
    if kind == "depot":  # 道が南へ出る向き（layout 0）の奥と手前の絵
        return [["backimage[0][0][0][0][0][0]", "frontimage[0][0][0][0][0][0]"]]
    if kind == "rotary_stop":  # 駅前ロータリーの停留所（#1181）: 南北の直線（layout 0）の停車枠
        return [["backimage[0][0][0][0][0][0]"]]
    if d["name"] == catalog.AIRPORT_CURBSIDE_STOP:  # 空港の車寄せ（#2009）: 庇は手前の絵なので、手前の側・1 升だけ（両端）の形の奥と手前を重ねる。アイコンは南北、カーソルは東西
        layout = 15 if for_cursor else 14
        return [[f"{key}[{layout}][0][0][0][0][0]" for key in ("backimage", "frontimage")]]
    if kind == "shelter_stop":  # 屋根つきのバス停・タクシー乗り場（#1454）: 奥の側の絵。アイコンは左上の字に重ならない南北（layout 0）、カーソルは札に標柱が隠れない東西（layout 1）
        return [["backimage[%d][0][0][0][0][0]" % (1 if for_cursor else 0)]]
    if kind == "marking":  # 路面表示（#187）: MARK_PICTURE のセル
        return [[MARK_PICTURE[d["name"]], "front" + MARK_PICTURE[d["name"]]]]  # 手前の絵（高架版のランプ側の壁。#706）も重ねる
    if kind == "floor":  # 絵の無い高架の床（#664）: 絵は置かず、字と札だけ
        return [[]]
    if kind == "stayed":  # 斜張橋に見せる way（#382）: 主塔のある真ん中のタイル（南北）の絵
        return [["image[ns][0]"]]
    if kind == "sign" and d["name"] in catalog.SIGN_TORII:  # 鳥居の標識（#1595）: 奥の柱と手前の絵を重ねて 1 つの鳥居にする
        return [["image[1]", "image[0]"]]
    if kind == "sign" and d["name"] in catalog.SIGN_GATES:  # 楼門の標識（#1822）: 南の辺の絵（手前に立つ形で、門の正面が見える）
        return [["image[1]"]]
    if kind == "sign" and d["name"] in catalog.ROADSIGN_TRAFFIC_LIGHTS:  # 信号機（#824）: 柱 1 本の絵（番号 0。灯器の面が手前に見える）
        return [["image[0]"]]
    if kind == "sign" and d["name"] in catalog.ROADSIGN_MAST_LIGHTS:  # 4・6 車線向けの信号機（#1144）: アイコンは灯器の面が見える柱 1 本
        # （西・北の側は番号 1 の南西の角、東・南の側は番号 2 の南東の角）。カーソルは、ずらされない十字の絵（柱 2 本が立つ角がそのまま見える）
        side = catalog.ROADSIGN_MAST_LIGHTS[d["name"]]
        if side in MAST_T_KEY:  # T 字の突き当たりの柱（#1167）: 自分の柱があるセル（t_se は北から突き当たる向き、t_nw は南から）
            return [[MAST_T_KEY[side]]]
        if for_cursor:
            return [["image[7]", "image[6]"]]
        return [["image[1]" if side == "nw" else "image[2]"]]
    if kind == "sign" and d["name"] in catalog.POWER_SCENIC_LEADS:  # 送電線の引き込み（#1933）: image[] は空。南から電線が来る末端の手前の絵
        return [["frontimage[1]"]]
    if kind == "sign" and catalog.PHONE_BOOTHS.get(d["name"]) == "walk":  # 電話ボックス（#2203）: 西の側の絵は frontimage にある
        return [["frontimage[0]"]]
    if kind == "sign" and d["name"] == catalog.DECK_LAMP:  # 歩行者デッキの灯（#1453）: アイコンは 1 本。カーソルは画面の左右の角に立つ斜めの 2 本（直線の 2 本は、奥の 1 本が札に隠れる）
        return [["diagonal[0]", "diagonal[1]"] if for_cursor else ["image[0]"]]
    if kind == "sign":  # 北行きの絵（画面の右の角。表が見える）。一方通行は板を反対の向きに向けた絵なので、表が見える image[1]（#200）
        return [["image[1]" if d["name"].endswith("_one_way") else "image[0]"]]
    if kind in ("wall", "catenary"):
        # 近い斜めの分け合うタイル用（twin）は直線を持たないので、平行な 2 つの斜め（nw・se）を重ねる
        return [[f"back{k}", f"front{k}"] for k in ("image[ns]", "image[s]", "image[n]")] + \
            [["backdiagonal[nw]", "frontdiagonal[nw]", "backdiagonal[se]", "frontdiagonal[se]"]]
    if d["obj"] == "bridge":  # 温泉街の橋（#1594）: 歩道の仲間（kind は sidewalk）で、絵のキーは橋の物
        return [["backimage[ns][0]", "frontimage[ns][0]"]]
    if d["name"] in catalog.AIRPORT_EDGE_SHOULDERS:  # 斜めの誘導路の路肩（#1865）: 斜めの途中の升、端の 1 升の物はアイコンと同じ升
        return [[f"{part}image[{edge_shoulder_scene(d['name'])[1]}][0]" for part in ("", "front")]]
    return [["image[ns][0]", "frontimage[ns][0]"]]


# 斜めの誘導路の路肩の道（#1865）のアイコン: 誘導路・滑走路と隣の路肩を薄く敷き、その道が描く路肩をだいだい色にする（舗装と同じ灰色では、どこを描く物か分からない）
EDGE_SHOULDER_TINT = np.array((255, 122, 40), np.float32) / 255
EDGE_SHOULDER_FADE = 0.65     # 薄く敷く絵の濃さ
EDGE_SHOULDER_SHRINK = 5


def edge_shoulder_scene(name):
    """（薄く敷く升 [(x, y, way, 絵のキー)], この道の絵のつながり方, この道を置く升）。端の 1 升の物は、東西の直線の誘導路（滑走路）の升から斜めが出る形で、原点の升に置く"""
    kind, side = catalog.AIRPORT_EDGE_SHOULDERS[name]
    taxi = catalog.AIRPORT_TAXIWAY
    if kind in ("diag", "end"):
        first, second, at = {"nw": (("se", 0, 0), ("nw", 1, 0), (0, -1)), "se": (("se", 0, 0), ("nw", 1, 0), (1, 1)),
                             "ne": (("ne", 0, 0), ("sw", 1, 0), (1, -1)), "sw": (("ne", 0, 0), ("sw", 1, 0), (0, 1))}[side]
        step = -1 if side in ("nw", "se") else 1
        under = [(x + k, y + step * k, taxi, f"diagonal[{r}][0]") for k in range(-4, 5) for r, x, y in (first, second)]
        return under, side, [(at[0] + k, at[1] + step * k) for k in range(-4, 5)]
    v = 1 if side == "back" else -1                      # 直線の誘導路のある側（奥の路肩の升から見て南）
    obtuse, runway = kind == "rw_obtuse", kind.startswith("rw_")
    line = catalog.AIRPORT_RUNWAY if runway else taxi
    near, far = ((f"{catalog.PREFIX}runway_shoulder_ew_n", f"{catalog.PREFIX}runway_shoulder_ew_s") if runway else tuple(catalog.AIRPORT_SHOULDERS))[::v]
    fork = 1 if obtuse else -2                           # 斜めの出る升
    out, back = ("se", "nw") if v == 1 else ("ne", "sw")
    under = [(x, v, line, "image[ew][0]" if x != fork else ("image[new][0]" if v == 1 else "image[sew][0]") if runway else "image[new1][0]" if v == 1 else "image[sew2][0]")
             for x in range(-6, 7)]
    under += [(x, 2 * v, far, "image[ew][0]") for x in range(-6, 7)]
    under += [(x, 0, near, "image[ew][0]") for x in (range(-6, 0) if obtuse else range(1, 7))]
    for k in range(5):
        under += [(fork + k, -v * k, taxi, f"diagonal[{out}][0]"), (fork + k + 1, -v * k, taxi, f"diagonal[{back}][0]")]
    return under, "w" if obtuse else "e", [(0, 0)]


def edge_shoulder_picture(d, dats):
    under, key, cells = edge_shoulder_scene(d["name"])
    n = 6 * CELL
    big = np.zeros((n, n, 4), np.float32)

    def put_all(items, tint=False):
        for x, y, dat, k in items:
            if k in dat:
                c = cell_rgba(*ref(dat[k])).copy()
                if tint:                                 # 舗装（路肩より暗い）は薄いままにする
                    c[..., 3] *= c[..., :3].max(-1) > 0.43
                    c[..., :3] = EDGE_SHOULDER_TINT
                over(big, c, n // 2 - CELL // 2 + (x - y) * 64 * SCALE, n // 2 - CELL // 2 + (x + y) * 32 * SCALE)

    under = sorted(under, key=lambda t: (t[0] + t[1], t[0]))
    for part in ("", "front"):
        put_all([(x, y, dats[way], part + k) for x, y, way, k in under] + [(x, y, d, f"{part}image[{key}][0]") for x, y in cells])
    big[..., 3] *= EDGE_SHOULDER_FADE
    for part in ("", "front"):
        put_all([(x, y, d, f"{part}image[{key}][0]") for x, y in cells], tint=True)
    size = EDGE_SHOULDER_SHRINK * ICON * SCALE
    x, y = cells[len(cells) // 2]
    out = np.zeros((size, size, 4), np.float32)
    over(out, big, size // 2 - n // 2 - (x - y) * 64 * SCALE, size // 2 - n // 2 - (x + y) * 32 * SCALE)
    return down(out, EDGE_SHOULDER_SHRINK * SCALE)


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
    if sheet in catalog.NIGHT_LIGHT_SHEETS:  # 夜の灯りは昼の絵に要らない
        clear |= (x[..., 3] < 1) & (x[..., :3].max(axis=2) > 0)  # 半透明の画素のうち、黒（木の影）でない物
    if sheet == catalog.AIRPORT_LOUNGE_STOP or sheet in catalog.AIRPORT_SIDE_LOUNGES or sheet in catalog.GROUND_VEHICLE_STOPS:  # エプロンに建てる停留所の版（#1795）の影も同じ
        clear |= x[..., 3] < 1
    if sheet in catalog.RAIL_FOOTBRIDGES:  # 橋が線路に落とす影（半透明の黒）は、不透明にすると黒い塊になるので外す（#1330）
        clear |= x[..., 3] < 1
    if sheet in catalog.ONSEN_BRIDGES or sheet in catalog.ONSEN_BRIDGE_ROADS or sheet in (catalog.SUSPENSION_BRIDGE, catalog.SIDEWALK_STAIRS_BRIDGE):  # 温泉街の橋・吊り橋の水面の影と、歩道橋の階段の下の陰（半透明の黒）も、同じ理由で外す（#1505・#1514・#1596）
        clear |= x[..., 3] < 1
    if sheet in catalog.PHONE_BOOTHS or sheet in catalog.PLAZA_ITEMS or sheet in catalog.SIGN_TORII or sheet in (catalog.FESTIVAL_NOBORI, catalog.AIRPORT_GATE_SIGN, catalog.WORKSITE_BARRIER_SIGN) or sheet in catalog.SIDEWALK_WA_LAMPS or sheet in catalog.SIDEWALK_WA_RAILS or sheet in catalog.TEMPLE_WALLS or sheet in catalog.SIGN_GATES:  # 小物・鳥居・石灯籠と行灯（#1506）・和風の柵（#1507）の影も、不透明にすると物より目立つ黒い塊になるので外す（#1456）
        clear |= x[..., 3] < 1
    if sheet in (*catalog.ROPEWAY_TOWERS, *catalog.ROPEWAY_MASTS, *catalog.ROPEWAY_STATIONS, catalog.ROPEWAY_HALL):  # 支柱の影と駅の口の夜の灯り（半透明）は、不透明にすると塊になるので外す（#1513）
        clear |= x[..., 3] < 1
    if sheet in catalog.ROAD_WEARS and catalog.ROAD_WEARS[sheet].see_through:  # 薄いひびと縁の線は、不透明に書くカーソルで塊になるので外す（#1674）
        clear |= x[..., 3] < 0.3
    ground_shadow = (catalog.GUIDEWAY_FOOTBRIDGE, *catalog.GUIDEWAY_FOOTBRIDGE_STAIRS,  # 駅の橋と階段の地面の陰（#1811）
                     catalog.pier_rail(), catalog.pier_rail(old=True), catalog.PIER_ROAD, catalog.AIRPORT_CURBSIDE_STOP,  # 車寄せの庇の影（#2009）。橋脚・街路樹と生け垣・草花の帯・花壇の壁の地面の影（#1814）
                     *catalog.SIDEWALK_TREES, *catalog.SIDEWALK_HEDGES, *catalog.SIDEWALK_FLOWERS,
                     *(f"{w}{light}" for w in catalog.ROAD_PLANTERS.values() for light in ("", "_light")),
                     *catalog.ROAD_MEDIAN_PLANTS.values(), f"{catalog.ROAD_MEDIAN_PLANTS['hedge']}_light",
                     f"{catalog.PREFIX}airport_concourse_diagonal_fill_bridge",  # 固定橋の影が隣の升へ出る（#1935）
                     *catalog.POLE_CATENARY.values(), *catalog.WOODPOLE_CATENARY.values(), *catalog.GATE_CATENARY.values())  # 架線柱の根元の地面の影（#1806）。斜め 2 本用の絵もこのシート
    if sheet in ground_shadow:  # 影（半透明の黒）も同じ。黒い画素だけを除き、ほかの半透明と物の体は残す
        clear |= (x[..., 3] < 1) & (x[..., :3].max(axis=2) == 0)
    x[clear, 3] = 0
    if sheet in (*catalog.RAIL_CANOPIES, catalog.QUAY_LIGHT_STOP) or (sheet in catalog.ROAD_WEARS and catalog.ROAD_WEARS[sheet].see_through):  # 床の光（#1419）と半透明のひび（#1674）は本体と同じ濃さで重ねる（不透明にすると黒い塊になる）
        x[~clear, 3] = np.where(x[~clear, 3] < 1, (31 - np.round(255 - x[~clear, 3] * 255) // 8) / 32, 1)
        return x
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
    for run in re.findall(icon_info.WORD_RUNS, body):
        if any(ch in own for ch in run):  # 設定の字を含む並びは 1 字ずつ（設定に無い字は同じ決まりの字）
            parts += [art(*own[ch]) if ch in own else digit_run(ch) for ch in run]
        elif len(run) > 1:
            parts.append(digit_run(run))
        elif run in icon_info.glyphs():
            parts.append(shape(icon_info.glyphs()[run][0]))
        else:
            hint = "設定の glyphs に足す" if CFG else "docs/objects/icons.md の「字を足す」"
            raise SystemExit(f"[icon] {icon_info.FONT_BDF} に字が無い: {run}（{hint}）")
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
def make_icon(info, pic):
    """32px のアイコン（RGBA 0〜1）。四隅の意味は固定（docs/objects/icons.md の「アイコンの規格」）"""
    ic = grad(*background(info), ICON, ICON)
    over(ic, pic)
    if CFG:
        return stamp_corners(ic, info["corners"])
    parts = icon_info.icon_parts(info)
    if parts["head"]:
        stamp(ic, word(parts["head"]), 1, 1)
    right = -1
    if parts["bolt"]:
        stamp(ic, BOLT, right, 1, YELLOW)
        right -= BOLT[1] + 2
    if parts["old"]:
        stamp(ic, word(icon_info.OLD_MARK), right, 1)
    if parts["tag"]:
        stamp(ic, word(parts["tag"]), right, 1)
    if parts["struct"]:
        stamp(ic, STRUCT[parts["struct"]], 1, -1)
    if parts["curve"]:
        stamp(ic, CURVE[parts["curve"]], 1, -1)
    if parts["mark"]:
        stamp(ic, word(parts["mark"]), -1, -1)
    return ic


def background(info):
    return (CFG.colors if CFG else icon_info.WAY_BG)[info["way"]]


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
    return icon_info.plate_label(info)


def make_cursor(info, pic, top=None):
    """256px のカーソル（RGBA 0〜1）。絵の上に札を足す。top は札の上端（無ければ PLATE_TOP）"""
    cur = pic.copy()
    if CFG:
        forms = items_forms(info["corners"]["plate"])
    else:
        label = plate_label(info)
        bolt = icon_info.icon_parts(info)["bolt"]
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
    over(cur, pl, CELL // 2 - pl.shape[1] // 2, top if top is not None else PLATE_TOP_SHELTER if info["kind"] == "shelter_stop" else PLATE_TOP)
    return cur


def icon_source(d, info, dats):
    """アイコンの絵にする (dat, キーの候補) の並び（下から重ねる）。トンネルは中の way の絵、架線・電化は敷く先の軌道の上。
    3×3 の格納庫は、組む升の絵（hangar_tiles。控えとシートの読み込みに使う。絵は hangar_picture）"""
    if info["kind"] == "airport_hangar":
        tiles = hangar_tiles(d, dats)
        names = dict.fromkeys(t[0]["name"] for t in tiles)  # 建物の dat、車庫なら車庫の dat も（並びを保つ）
        return [(dats[n], [[t[4] for t in tiles if t[0]["name"] == n]]) for n in names]
    if info["kind"] == "tunnel":
        way = dats[d["way"]]
        return [(way, picture_keys(way, "way", False))]
    if d["name"] == catalog.ROADSIGN_TRAFFIC_LIGHT_STOP:  # 柱の無い信号機（#1144）: 自分の絵が無いので、信号機の絵を薄く出す（icon_picture）
        light = dats[catalog.ROADSIGN_TRAFFIC_LIGHT]
        return [(light, picture_keys(light, "sign", False))]
    own = (d, picture_keys(d, info["kind"], False))
    if not CFG and d["name"] in catalog.POWER_SCENIC_LEADS:  # 送電線の引き込み（#1933）: 電線だけでは何の道具か分からないので、末端の鉄塔の絵（南から電線が来る形）の上に重ねる（lead_picture）
        way = dats[d["name"].removesuffix("_lead")]
        return [(way, [["image[s][0]"]]), own]
    if d["name"] in catalog.AIRPORT_EDGE_SHOULDERS:  # 斜めの誘導路の路肩（#1865）: 薄く敷く誘導路・滑走路・路肩と自分（edge_shoulder_picture が並べる）
        under = edge_shoulder_scene(d["name"])[0]
        return [(dats[n], [[p + k for _x, _y, m, k in under if m == n for p in ("", "front")]]) for n in dict.fromkeys(t[2] for t in under)] + [own]
    if not CFG and d["name"] in catalog.ROAD_WEARS:  # 傷みと草の画素だけの絵なので、敷く先の道路の上に重ねる（#1517）
        road = dats[catalog.ROAD_WEAR_SOURCE]
        return [(road, picture_keys(road, "way", False)), own]
    if not CFG and d["name"] == catalog.ANTISLIP:  # 急な坂の舗装（#2105）: 同じ向きの 2 段の坂の道路の上に重ねる
        road = dats[catalog.ROAD_WEAR_SOURCE]
        return [(road, [[MARK_PICTURE[d["name"]]]]), own]
    track = info.get("under") if CFG else catalog.catenary_track(d["name"]) if info["kind"] == "catenary" or d["name"] in catalog.MONORAIL_PILLARS else None
    if track:
        return [(dats[track], picture_keys(dats[track], "way", False)), own]
    return [own]


HANGAR_N = 3  # 3×3 の格納庫の升の数（一辺）


def hangar_tiles(d, dats):
    """3×3 の格納庫の向き 0 の絵: [(dat, x, y, 奥か手前, キー)]。口の升は建物の dat に絵が無い。車庫（d が車庫）のアイコンだけ、
    口の升に車庫（向き 0）の絵を入れて組み上がった 3×3 にする。建物のアイコンは口の升が空いた形（建物の道具が建てる形のまま）で、
    車庫のシートを読まない（読むと建物と車庫のシートが互いを読み合い、描く順（render_after.py）を決められない）"""
    h, b = dats[catalog.AIRPORT_HANGAR], dats[catalog.AIRPORT_HANGAR_BAY]
    with_bay = d["name"] == catalog.AIRPORT_HANGAR_BAY
    out = []
    for y in range(HANGAR_N):
        for x in range(HANGAR_N):
            mouth = h.get(f"backimage[0][{y}][{x}][0][0][0]", "-").strip() == "-"  # 口の升は空の絵（-）
            for side in ("back", "front"):
                k = f"{side}image[0][{y}][{x}][0][0][0]"
                if mouth and with_bay:
                    out.append((b, x, y, side, f"{side}image[0][0][0][0][0][0]"))
                elif h.get(k, "-").strip() != "-":
                    out.append((h, x, y, side, k))
    return out


def hangar_picture(d, dats):
    """3×3 の格納庫のアイコンの絵: 向き 0 の升（hangar_tiles）を組んだ全体を 1/12 にする（タイル 1 枚の 1/4 では、真ん中の升は
    浮いた屋根の板にしか見えない。#1046）。奥の絵を奥の升から全部重ねてから、手前の絵を同じ順に重ねる"""
    tiles = hangar_tiles(d, dats)
    big = np.zeros((HANGAR_N * CELL, HANGAR_N * CELL, 4), np.float32)
    for side in ("back", "front"):
        for dat, x, y, s, k in sorted(tiles, key=lambda t: (t[1] + t[2], t[2])):
            if s == side and k in dat:
                over(big, cell_rgba(*ref(dat[k])), CELL + (x - y) * 64 * SCALE, CELL // 2 + (x + y) * 32 * SCALE)
    return down(center_crop(big, 4 * HANGAR_N * ICON * SCALE), 4 * HANGAR_N * SCALE)


def station_tiles(d):
    """駅の建物の、向き 0 のマスの (奥の絵のキー, x, y)。奥のマスから順"""
    w, h = (int(v) for v in d["dims"].split(",")[:2])
    return [(f"backimage[0][{y}][{x}][0][0][0]", x, y) for y in range(h) for x in range(w)]


def station_whole(d):
    """2 マス以上の駅の建物（#1455・#1467）の、向き 0 の全体。セルの 2 倍四方の絵で、原点のマスのセルの左上は (CELL / 2, 0)"""
    big = np.zeros((2 * CELL, 2 * CELL, 4), np.float32)
    for k, x, y in station_tiles(d):
        over(big, cell_rgba(*ref(d[k])), CELL // 2 + (x - y) * 64 * SCALE, (x + y) * 32 * SCALE)
    return big


def extension_whole(d):
    """駅の建物でない 2 マス以上の拡張（空港の中央棟。#1768）の全体。station_whole（セルの 2 倍四方）には収まらないので、升の数から広さを決める"""
    w, h = (int(v) for v in d["dims"].split(",")[:2])
    big = np.zeros((CELL + (w + h - 2) * 32 * SCALE, CELL + (w + h - 2) * 64 * SCALE, 4), np.float32)
    for k, x, y in station_tiles(d):
        over(big, cell_rgba(*ref(d[k])), (h - 1 + x - y) * 64 * SCALE, (x + y) * 32 * SCALE)
    return big


def fit_square(pic, unit):
    """絵のある範囲が入る unit の整数倍の四方を切り出し、unit 四方に縮める"""
    ys, xs = np.nonzero(pic[..., 3] > 0.05)
    n = int(-(-(max(np.ptp(ys), np.ptp(xs)) + 1) // unit)) if len(ys) else 1
    return down(center_crop(pic, n * unit), n)


def station_cursor(d, cur):
    """2 マス以上の駅の建物のカーソルの絵: 全体から切り出す。幅がセルに収まらない物は縮める（sheet_rows の StationCursor）"""
    size = CELL * cur.den // cur.num
    x, y = (v * SCALE for v in cur.crop)
    return down(station_whole(d)[y:y + size, x:x + size].repeat(cur.num, 0).repeat(cur.num, 1), cur.den)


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
    if info["kind"] == "airport_hangar":
        return hangar_picture(d, dats)
    if info["name"] in catalog.AIRPORT_EDGE_SHOULDERS:
        return edge_shoulder_picture(d, dats)
    sources = icon_source(d, info, dats)
    (d, keys), above = sources[0], sources[1:]
    if info["kind"] == "ground_vehicle":  # 空港の地上の作業車（#1693）: 升はエプロンの地面で埋まるので、地面と同じ画素を抜き、車と影を 1/2 で見せる
        c = layers(d, keys)
        ground = layers(dats[catalog.PREFIX + "apron"], [["image[nsew][0]"]])
        c[..., 3] *= (np.abs(c[..., :3] - ground[..., :3]).max(-1) > 0.02) | (ground[..., 3] == 0)
        return down(center_crop(c, 2 * ICON * SCALE), 2 * SCALE)
    if info["kind"] == "heliport":  # ヘリポート（#1858）: 升の中心の 96px 四方を 1/3 に（丸と H が入る）
        return down(center_crop(layers(d, keys), 3 * ICON * SCALE), 3 * SCALE)
    if info["kind"] == "sign" and "crosswalk" in info["name"]:  # 路面の横断歩道（#162）: 柱も板も無いので、縞の全体を 1/3 に縮める
        return crosswalk_picture(layers(d, keys))
    if info["name"] == catalog.DECK_LAMP:  # 歩行者デッキの灯（#1453）: 柱が細く、標識の 2 倍の切り取りでは何か分からないので、1 本の全体を等倍で見せる
        return down(center_crop(layers(d, keys), ICON * SCALE), SCALE)
    if info["name"] == catalog.FESTIVAL_NOBORI:  # 祭りののぼり旗（#2284）: 手前の旗 1 本の上の 32px を等倍で見せる。左上の「祭」に布が隠れないように右下へ寄せる
        pic = np.roll(top_crop(layers(d, keys), ICON, 1), (4, 5), axis=(0, 1))
        pic[:4] = 0
        return pic
    if info["name"] in catalog.SIGN_GATES:  # 楼門の標識（#1822）: 門と脇の塀を 1/2 に縮めて見せる
        return gate_picture(layers(d, keys))
    if info["name"] in (*catalog.SIGN_TORII, catalog.AIRPORT_GATE_SIGN):  # 鳥居の標識（#1595）と空港の門（#2090）
        return torii_picture(layers(d, keys))
    if info["name"] in catalog.PLAZA_ITEMS:  # 歩道・広場の小物（#1456）: 等倍で、物の足元まで見せる
        return plaza_picture(layers(d, keys), catalog.PLAZA_ITEMS[info["name"]])
    if not CFG and info["name"] in catalog.POWER_SCENIC_LEADS:  # 送電線の引き込み（#1950）: 鉄塔の絵（標識の切り取り）と見分けるため、電線を主役にする
        return lead_picture(layers(d, keys), layers(*above[0]))
    if info["kind"] == "sign":  # 標識の上の側を切る。背の高い標識（信号機など）は等倍、板の標識は画素のまま 2 倍（#893。sign_picture）
        if catalog.ROADSIGN_MAST_LIGHTS.get(info["name"]):
            return mast_picture(layers(d, keys), catalog.ROADSIGN_MAST_LIGHTS[info["name"]])
        pic = sign_picture(layers(d, keys))
        if info["name"] == catalog.ROADSIGN_TRAFFIC_LIGHT_STOP:
            pic[..., 3] *= GHOST_ALPHA
        return pic
    if info["name"] == f"{catalog.PREFIX}control_tower_tall":  # 大型空港の高い管制塔（#2008）: 1/4 の切り取りでは軸しか入らないので、全体を縮めて細く高い形を見せる
        return down(fit_square(layers(d, keys), ICON * SCALE), SCALE)
    if info["kind"] == "station" and len(station_tiles(d)) > 1 and info["name"] not in catalog.RAIL_STATION_BUILDINGS:
        return down(fit_square(extension_whole(d), ICON * SCALE), SCALE)
    if info["kind"] == "station" and len(tiles := station_tiles(d)) > 1:  # 2 マス以上の駅の建物は、全体の幅が入る大きさに縮める
        n = 2 * (tiles[-1][1] + tiles[-1][2] + 2)                          # 2×1 は 1/6（192px）・2×2 は 1/8（256px）・4×1 は 1/10（320px）
        return down(center_crop(station_whole(d), n * ICON * SCALE), n * SCALE)
    if info["kind"] in ("sidewalk", "depot", "yard", "platform", "station", "footbridge", "tollgate", "turntable", "stayed", "airport_overrun", "airport_lights",
                         "airport_stand", "quay_stop"):  # 敷石・車庫・転車台・斜張橋はタイル 1 枚なので、つなげず、タイル 1 枚を 1/4 にして菱形を見せる
        return down(center_crop(layers(d, keys), 4 * ICON * SCALE), 4 * SCALE)
    if info["kind"] == "rotary_stop":  # 停車枠は線だけなので、タイルを 1/4 にせず 1/2 で切り出す（#1181）
        return down(center_crop(layers(d, keys), 2 * ICON * SCALE), 2 * SCALE)
    if info["kind"] == "shelter_stop":
        return shelter_picture(layers(d, keys))
    if info["name"] == catalog.BALL_NET:  # 網と支柱は手前の絵（#2256）。1/2 で切り出して網の目を見せる
        return down(center_crop(layers(d, [["frontimage[ns][0]"]]), 2 * ICON * SCALE), 2 * SCALE)
    if info["name"] == catalog.SNOW_POLE:  # 細い柱 2 本は、ほかの壁の 1/2 では分からない（#2197）
        return snow_pole_picture(layers(d, keys))
    if info["kind"] == "guideway_footbridge":  # 升より高く長いので、1/4 で全体を見せる（#1766）
        return down(center_crop(layers(d, keys, extend=True), 4 * ICON * SCALE), 4 * SCALE)
    if catalog.FESTIVAL_LANTERNS.get(info["name"]) == "single":  # 提灯の列の両側（#2282）: 2 列を入れると切れるので、手前の列だけを 1/2 で見せる
        return down(center_crop(layers(d, [["frontimage[ew]"]]), 2 * ICON * SCALE), 2 * SCALE)
    if info["name"] == catalog.SUZURAN_LAMP:  # すずらん灯（#2199）: 手前の灯 1 本の上の 32px（玉の房）を等倍で見せる。2 本入れると縮めて玉が点になる
        pic = np.roll(top_crop(layers(d, [["frontimage[ns]"]]), ICON, 1), 7, axis=0)  # 左上の「灯」の札に玉が隠れないように下げる
        pic[:7] = 0
        return pic
    if info["name"] in catalog.SIDEWALK_LIGHTS or info["name"] in catalog.SIDEWALK_LIGHT_ROADS or info["name"] in catalog.SIDEWALK_WA_LAMPS or info["name"] == catalog.QUAY_LIGHT:  # 石灯籠・行灯も同じ（#1506）
        # 歩道の街灯（#1182）: 1/2 だと笠とガラスが数画素に潰れるので、1 本を等倍で見せる（低い灯は 12×24px、広場の灯は 24×30px）
        return down(center_crop(layers(d, keys), ICON * SCALE), SCALE)
    if info["name"] == catalog.AIRPORT_TAXIWAY_APRON:  # 直線は大型の誘導路と同じ絵なので、外側がエプロンの曲がりの升を 1/4 で見せる（#1792）
        return down(center_crop(layers(d, [["image[nw][0]"]]), 4 * ICON * SCALE), 4 * SCALE)
    big = layers(d, keys, extend=True)
    if info["name"] == catalog.APRON_LANE_CROSS:  # 通路の横断部（#2007）: 通路のアイコンと見分けるため、横切る黄色の誘導線を重ねる
        line = layers(dats[catalog.AIRPORT_APRON_LINE], [["image[ns][0]"]], extend=True)
        line[..., 3] *= (line[..., 0] > 0.6) & (line[..., 1] > 0.45) & (line[..., 2] < 0.45)   # 舗装を抜いて、黄色の線だけ
        over(big, line)
    if info["name"] == catalog.APRON_LIGHT:  # 照明塔（#1694）は、左上の「灯」に灯の列が隠れないように、右へ 5px 寄せる
        return np.roll(down(center_crop(big, 2 * ICON * SCALE), 2 * SCALE), 5, axis=1)  # 切り出しは中身を中心にするので、縮めた後でずらす
    if info["name"] == catalog.TRUSS_BRIDGE:  # 鉄橋（#1329）は背が高く、1/2 だと骨組みの一部しか入らず橋に見えないので、1/4 に縮める
        return down(center_crop(big, 4 * ICON * SCALE), 4 * SCALE)
    if info["name"] == catalog.SIDEWALK_STAIRS_BRIDGE:  # 歩道橋（#1596）も、1/2 だと段の横縞しか入らないので、階段 1 つの全体を 1/4 で見せる
        return down(center_crop(big, 4 * ICON * SCALE), 4 * SCALE)
    if info["kind"] == "embankment" and info["name"].startswith(f"{catalog.PREFIX}embankment_front"):
        # 盛土の手前の版は、1/2 だと法面がアイコンをほぼ覆って地の色が見えないので、1/3 に縮める（#974）
        return down(center_crop(big, 3 * ICON * SCALE), 3 * SCALE)
    if info["name"] == catalog.ROAD_CONSTRUCTION:  # 造成中の道路（#2141）: 土の色が 1/2 だとアイコンの上と左を覆い、地の色が見えないので、1/3 に縮める
        return down(center_crop(big, 3 * ICON * SCALE), 3 * SCALE)
    for sd, sk in above:
        over(big, layers(sd, sk, extend=True))
    return down(center_crop(big, 2 * ICON * SCALE), 2 * SCALE)


def shelter_picture(c):
    """屋根つきのバス停・タクシー乗り場（#1454）のアイコン: 屋根の形が読めるように、上屋と標柱が入る 56px 四方を 4/7 に縮める（1/2 では屋根の筋が潰れ、2/3 では標柱が切れる）。絵のある範囲（床）の
    中心より標柱の側へ寄せて切る"""
    n, size = 7 * SCALE, 56 * SCALE
    ys, xs = np.nonzero(c[..., 3] > 0.05)
    out = np.zeros((size, size, 4), np.float32)
    if len(ys):
        over(out, c, size // 2 - (xs.min() + xs.max()) // 2 - 3 * SCALE, size // 2 - (ys.min() + ys.max()) // 2 + 2 * SCALE)
    return down(out.repeat(4, 0).repeat(4, 1), n)


def snow_pole_picture(c):
    """道路のスノーポール（#2197）のアイコン: 柱は升の両端に立つ幅 3px で、ほかの壁と同じ切り方では字の下と右の端に隠れる。直線の絵の左の柱を取り、
    根元の上を詰めて（赤・白・赤と根元の 13px）画素のまま 2 倍にし、左上の字を避けて右に 2 本並べる"""
    ys, xs = np.nonzero(c[..., 3] > 0.05)
    left = xs.min()
    rows = ys[xs < left + 3 * SCALE]
    pole = c[rows.min():rows.max() + 1, left:left + 3 * SCALE]
    pole = np.concatenate([pole[:12 * SCALE], pole[-SCALE:]]).repeat(2, 0).repeat(2, 1)
    out = np.zeros((ICON * SCALE, ICON * SCALE, 4), np.float32)
    for x in (15, 24):
        over(out, pole, x * SCALE, 3 * SCALE)
    return down(out, SCALE)


def crosswalk_picture(c):
    """縞と停止線の全体（外接の四角）を、ICON の中央に 1/3 に縮めて置く"""
    ys, xs = np.nonzero(c[..., 3] > 0.05)
    out = np.zeros((3 * ICON * SCALE, 3 * ICON * SCALE, 4), np.float32)
    if len(ys):
        over(out, c, 3 * ICON * SCALE // 2 - (xs.min() + xs.max()) // 2, 3 * ICON * SCALE // 2 - (ys.min() + ys.max()) // 2)
    return down(out, 3 * SCALE)


def top_crop(c, side, zoom):
    """絵の上端を side 四方の切り取りの上端に付け、横は絵の中央に合わせて切り、画素のまま zoom 倍にする（下の端は切れる）。
    side は 128 の画素。pak の大きさが 128 の倍数のときは、side × SCALE 四方で切って SCALE 分の 1 に縮めてから zoom 倍にする
    （#889。縮めないと、256 では絵の左上の 1/4 しか入らない。128 は変わらない）"""
    ys, xs = np.nonzero(c[..., 3] > 0.05)
    big = side * SCALE
    out = np.zeros((big, big, 4), np.float32)
    if len(ys):
        over(out, c, big // 2 - (xs.min() + xs.max()) // 2, -ys.min())
    if SCALE > 1:
        out = down(out, SCALE)
    return out.repeat(zoom, 0).repeat(zoom, 1)


def plaza_picture(c, kind):
    """歩道・広場の小物（#1456）のアイコン。影は除いた物を中央に置く。ベンチは 2 脚のうち左の 1 脚だけを出す（2 脚は幅 54px で入らない）。
    時計は高さが 32px を超えるので、時計と案内板を残して柱の足元を切る"""
    solid = c[..., 3] > 0.9
    if kind == "bench":
        solid[:, CELL // 2:] = False
    ys, xs = np.nonzero(solid)
    out = np.zeros((ICON * SCALE, ICON * SCALE, 4), np.float32)
    top = max(0, (ICON * SCALE - (ys.max() - ys.min() + 1)) // 2)
    over(out, np.where(solid[..., None], c, 0), ICON * SCALE // 2 - (xs.min() + xs.max() + 1) // 2, top - ys.min())
    return down(out, SCALE)


def torii_picture(c):
    """鳥居の標識（#1595）のアイコン。影を除いた鳥居を 1/3 にして中央に置く（半分では幅が 32px に入らない）"""
    solid = np.where((c[..., 3] > 0.9)[..., None], c, 0)
    return down(center_crop(solid, ICON * SCALE * 3), SCALE * 3)


def gate_picture(c):
    """楼門の標識（#1822）のアイコン。影を除いた門を 1/2 にして中央に置く（脇の塀の端は切れる）"""
    solid = np.where((c[..., 3] > 0.9)[..., None], c, 0)
    return down(center_crop(solid, ICON * SCALE * 2), SCALE * 2)


def is_tall_sign(c):
    """背の高い標識か（#893）。絵の高さが TALL_SIGN_PX（板の標識は 33〜35px、信号機は 43px。128 で測った）を超えるもの。
    板の標識は上端 ICON/2 を 2 倍にすれば板が読めるが、背の高い標識は上端の物（腕・灯器）が小さく、その縮め方だと灯が 1 画素になる（#824）"""
    ys, _ = np.nonzero(c[..., 3] > 0.05)
    return len(ys) > 0 and ys.max() - ys.min() + 1 > TALL_SIGN_PX


def sign_picture(c):
    if is_tall_sign(c):  # 背の高い標識（信号機。#824）: 等倍のまま上端を ICON 四方で切る（柱の下の端は切れる）
        return top_crop(c, ICON, 1)
    return top_crop(c, ICON // 2, 2)  # 板の上端を絵の上端に付ける（板が 15px あり、下へ 2px 空けると円の下が切れる。#692）


MAST_PICTURE_PX = 48  # 腕の長い信号機のアイコンで切る範囲（柱から灯器の端まで約 46px）
# t_se・t_nw（T 字の突き当たり。#1167）は、左上の「突」に灯器が隠れない高さにする
MAST_PICTURE_TOP = {"nw": 7, "se": 0, "t_se": -15, "t_nw": 7}  # 絵の上端から切り始めるまで（nw は灯器が腕の先の低い所にあり、右下の字に隠れるので、柱の上端を切って上げる）


def mast_picture(c, side):
    """腕の長い信号機（#1144）のアイコン: 柱から灯器の端までが入る MAST_PICTURE_PX 四方を切り、ICON に縮める"""
    ys, xs = np.nonzero(c[..., 3] > 0.05)
    n = 3 * SCALE  # 48 → 32 は 2/3。2 倍にしてから 3 分の 1 に縮める
    size = MAST_PICTURE_PX * SCALE
    out = np.zeros((size, size, 4), np.float32)
    over(out, c, size // 2 - (xs.min() + xs.max()) // 2, -ys.min() - MAST_PICTURE_TOP[side] * SCALE)
    return down(out.repeat(2, 0).repeat(2, 1), n)


LEAD_ICON_OFFSET = (22, 18)  # 引き込みの電線の範囲の中心から、切り取りの左上まで（左に末端の鉄塔が少し入る。128 の画素）


def lead_picture(tower, lead):
    """送電線の引き込み（#1950）のアイコンの絵: 末端の鉄塔（tower）の上に引き込みの電線（lead）を黄で重ね、電線のまわりを等倍で切る。
    電線は 1px の暗い線で、そのままでは地の色に沈み、縮めると消える"""
    ys, xs = np.nonzero(lead[..., 3] > 0.3)
    x, y = (xs.min() + xs.max()) // 2 - LEAD_ICON_OFFSET[0] * SCALE, (ys.min() + ys.max()) // 2 - LEAD_ICON_OFFSET[1] * SCALE
    wires = lead.copy()
    on = wires[..., 3] > 0.3
    wires[on, :3] = np.array(YELLOW, np.float32) / 255
    wires[..., 3] = on
    out = np.zeros((ICON * SCALE, ICON * SCALE, 4), np.float32)
    over(out, tower, -x, -y)
    over(out, wires, -x, -y)
    return down(out, SCALE)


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


def read_dats():
    dats = {}
    for p in CFG.dats() if CFG else sorted(glob.glob(os.path.join(SRC, "*.dat"))):
        if os.path.basename(p) in SKIP_DATS:
            continue
        d = {k: v for k, v in icon_info.read_dat(p).items() if v != "-"}   # 「-」は絵の無いキー（ami_taxiway_shoulder_outer_back の手前の絵など）
        # 大きさの違う pak の dat にはセルの位置がずれて書くので、書く前に止める（SHEET_PAK_SIZE の付け忘れ）
        if CFG and int(d.get("cell_size", CELL)) != CELL:
            raise SystemExit(f"[icon] {p}: cell_size={d['cell_size']} と今のセル {CELL} が違う。SHEET_PAK_SIZE を合わせる")
        if "icon" not in d and "icon" in dats.get(d["name"], {}):
            continue  # 橋と同じ名前の、アイコンの無い道（前の版の温泉街の橋。#1594）で橋を上書きしない
        dats[d["name"]] = d if CFG else icon_info.restore_hidden_icon(d)
    if CFG and not dats:
        raise SystemExit(f"[icon] dat が 1 つも無い。設定の root・path を確かめる: {CFG.root} / {CFG.path}")
    return dats


def needed_sheets(d, info, dats):
    """物が使うシート: (書くシートの組 (icon, cursor), アイコンの絵のシート, 読む・書くシートの全部)"""
    isheet, csheet = ref(d["icon"])[0], ref(d["cursor"])[0]
    pkey_sheets = set().union(*(key_sheets(sd, sk) for sd, sk in icon_source(d, info, dats)))
    if info["kind"] == "ground_vehicle":  # エプロンを抜くのに、エプロンのシートも読む（icon_picture）
        pkey_sheets |= key_sheets(dats[catalog.PREFIX + "apron"], ["image[nsew][0]"])
    ckeys = picture_keys(d, info["kind"], True)
    return (isheet, csheet), pkey_sheets, {isheet, csheet} | pkey_sheets | key_sheets(d, ckeys)


def missing_sheets(need):
    """need のうち、無いシート。無いものは、シートができたら描き直すように控える（render_done.py。#571）"""
    missing = sorted(s for s in need if not os.path.exists(sheet_path(s)))
    for s in missing:
        R.note_read(sheet_path(s))
    return missing


def report_gone(gone, gone_names):
    if gone_names:  # run_in_new_blender は [icon] の行だけを出す
        print(f"[icon] 読むシートが無いので {len(gone_names)} 物を飛ばした（アイコン・カーソルを書いていない）。要るなら描いてから流し直す")
        print(f"[icon] 無いシート（{len(gone)} 枚）: " + " ".join(sorted(gone)))
        print("[icon] 飛ばした物: " + " ".join(sorted(gone_names)))


def remove_stale_controls(keep):
    """全部を書いたときは、アイコンを書かなくなったシートの控えを消す（keep は控えを残すシート）"""
    for suffix in (STAMP_SUFFIX, CELLS_SUFFIX):
        for path in glob.glob(os.path.join(SRC, "*" + suffix)):
            if os.path.basename(path)[:-len(suffix)] not in keep:
                os.remove(path)
                print(f"[icon] removed {os.path.basename(path)}")


def main(targets=None, own_only=False, group=None):
    """group は run_parallel の子が描く分 {"items": 描く物の名前, "written": この回の全部の子が書く (物, icon|cursor)}。
    子は控えの整理と、飛ばした物の知らせをしない（親がする）"""
    dats = read_dats()
    touched, skipped = set(), set()
    gone, gone_names, gone_sheets = set(), [], set()  # 読むシートが無くて飛ばした物（#409）: 無いシート、物の名前、物が書くシート
    written = {}  # シート → {(物, icon|cursor): (行, 列)}。書いたセルの控え（write_cells）に使う
    targets = set(targets or ())
    for name, d in dats.items():
        if group is not None and name not in group["items"]:
            continue
        if "icon" not in d:
            continue  # 踏切（obj=crossing。#111）は道具が無く、アイコン・カーソルを持たない
        isheet, ir, ic_ = ref(d["icon"])
        csheet, cr, cc = ref(d["cursor"])
        info = describe(d)
        if CFG:
            info.update(CFG.resolve(d, dats))
        sources = icon_source(d, info, dats)
        _, pkey_sheets, need = needed_sheets(d, info, dats)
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
        missing = missing_sheets(need)
        if missing:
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
        if info["kind"] == "station" and len(station_tiles(d)) > 1 and name not in catalog.RAIL_STATION_BUILDINGS:
            cur = make_cursor(info, fit_square(extension_whole(d), CELL))
        elif info["kind"] == "station" and len(station_tiles(d)) > 1:
            place = sheet_rows.station_building_cursor(catalog.RAIL_STATION_BUILDINGS[name])
            cur = make_cursor(info, station_cursor(d, place), place.plate * SCALE)
        else:
            cur = make_cursor(info, layers(d, picture_keys(d, info["kind"], True)))
        # 絵を読み終えてから書く（同じシートのセルを読む物がある）
        put(isheet, ir, ic_, cell)
        put(csheet, cr, cc, cur)
        if name not in catalog.MENU_HIDDEN_BUILDINGS:  # 道具の無い物は控えを持たない（check_icons.py も見ない）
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
        written_any = {k for w in written.values() for k in w}
        if group is not None:  # ほかの子が書く物も足す（別のシートへ移った物の古い行を落とすため）
            written_any |= {tuple(k) for k in group["written"]}
        write_cells(sheet, dats, written.get(sheet, {}), written_any)
    if group is not None:
        return
    if not targets and not CFG:
        remove_stale_controls(touched | gone_sheets)  # 飛ばした物のシートの控えは残す
    if skipped:
        print("[icon] 描いたシートの絵から作るアイコン・カーソルが、ほかのシートにある（書いていない）。描き終えたら作り直す: "
              "blender -b --factory-startup --python-exit-code 1 --python blender/icons.py -- " + " ".join(sorted(targets)))
    report_gone(gone, gone_names)


# ---------------------------------------------------------------- 全部の描画を並べる（#960）
GROUPS_PER_JOB = 3  # 同時に動かす数 1 つあたりの、組のまとまりの数。組の重さの違いをならす


def run_parallel():
    """全部の描画を、子の Blender に分けて並べる。親は wait_for_slot の枠を 1 つ持ち、2 本目からは空いている枠を取る。
    失敗した子があれば、そのシートと流し直す命令を出して、終了コード 1。そのときは控えの整理をしない"""
    import render_slots

    dats = read_dats()
    items, gone, gone_names, gone_sheets = {}, set(), [], set()
    for name, d in dats.items():
        if "icon" not in d:
            continue
        w, _, need = needed_sheets(d, describe(d), dats)
        missing = missing_sheets(need)
        if missing:
            gone.update(missing)
            gone_names.append(name)
            gone_sheets |= set(w)
            continue
        items[name] = (w, need)
    bins = icon_groups.pack_groups(icon_groups.split_sheets(items), R.sheet_settings.JOBS * GROUPS_PER_JOB)
    written = [[n, k] for n in sorted(items) for k in ("icon", "cursor")]
    pool = render_slots.SlotPool(R.sheet_settings.SLOT_DIR, R.sheet_settings.SLOTS)
    render_slots.kill_children_with_parent()
    work = tempfile.mkdtemp(prefix="ami_icons_")
    queue, running, failed, extra = list(range(len(bins))), {}, [], []
    free = [None]  # 使っていない枠。None は親が wait_for_slot で取った分
    jobs = max(1, min(R.sheet_settings.JOBS, pool.total))
    start = time.time()
    print(f"[icon] {len(items)} 物・{sum(len(s) for s, _ in bins)} シートを {len(bins)} 組に分けて並べる（同時に {jobs} 本まで）", flush=True)
    priority = R.sheet_settings.PRIORITY  # 子の優先度は render_parallel.py と同じ（既定は低）
    if priority not in ("low", "below_normal", "normal"):
        raise SystemExit(f"[icon] SHEET_PRIORITY は low・below_normal・normal のどれか: {priority}")
    flags = 0
    if os.name == "nt" and priority != "normal":
        flags = subprocess.IDLE_PRIORITY_CLASS if priority == "low" else subprocess.BELOW_NORMAL_PRIORITY_CLASS
    env = dict(os.environ, SHEET_SLOT_HELD="1")
    try:
        while queue or running:
            while queue and len(running) < jobs:
                if free:
                    slot = free.pop()
                else:
                    slot = pool.try_acquire()
                    if slot is None:
                        break
                    extra.append(slot)
                k = queue.pop(0)
                path = os.path.join(work, f"group_{k}.json")
                with open(path, "w", encoding="utf8") as f:
                    json.dump({"items": sorted(bins[k][1]), "written": written}, f)
                log = open(os.path.join(work, f"group_{k}.log"), "w", encoding="utf8")
                cmd = [bpy.app.binary_path, "-b", "--factory-startup", "--python-exit-code", "1", "--python",
                       os.path.abspath(__file__), "--", "--group", path]
                running[k] = (subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=flags), log, slot)
            for k, (p, log, slot) in list(running.items()):
                if p.poll() is None:
                    continue
                del running[k]
                free.append(slot)
                log.close()
                text = open(log.name, encoding="utf8", errors="replace").read()
                ok = p.returncode == 0 and "Traceback" not in text
                for line in text.splitlines():
                    if line.startswith("[icon]"):
                        print(line)
                if not ok:
                    failed.append(k)
                    print(text[-3000:])
                print(f"[icon] 組 {k + 1}/{len(bins)}: {'ok' if ok else 'FAILED'}（{len(bins[k][0])} シート。{time.time() - start:.0f}s）", flush=True)
            if not queue:  # もう使わない枠は、ほかの描画に返す
                for slot in [s for s in free if s is not None]:
                    free.remove(slot)
                    slot.release()
            if running:
                time.sleep(0.2)
    finally:
        for p, log, _ in running.values():
            p.kill()
            p.wait()
            log.close()
        for slot in extra:
            slot.release()
    report_gone(gone, gone_names)
    if failed:
        for k in sorted(failed):
            print(f"[icon] 失敗した組 {k + 1}: " + " ".join(sorted(bins[k][0])))
        # 失敗した組のシートだけを名指しすると、別のシートへ移った物の古い控えの行と、要らなくなった控えが残るので、全部を流し直す
        raise SystemExit(f"[icon] アイコン・カーソルの書き込みに失敗（{len(failed)} 組。ログは {work}）。直してから流し直す: "
                         "blender -b --factory-startup --python-exit-code 1 --python blender/icons.py")
    remove_stale_controls(set().union(gone_sheets, *(s for s, _ in bins)))
    shutil.rmtree(work, ignore_errors=True)
    print(f"[icon] 全部の組が終わった（{time.time() - start:.0f}s）", flush=True)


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
# check_icons.py が今のシートと比べ、icons.py を流さずに描いたシート（アイコンが空のまま）や、描き直した後の流し忘れに気づく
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
    if args[:1] == ["--group"]:  # run_parallel の子。枠は親が持っている
        with open(args[1], encoding="utf8") as f:
            main(group=json.load(f))
        sys.exit(0)
    own = "--own" in args  # render.py の子（run_in_new_blender）。描いた対象の名前が来る
    names = [a for a in args if a != "--own"]
    if "--" in sys.argv and not own:
        names = run_checks.asked_targets(["--", *names])  # 空・名前でない引数は止める（#573）
        unknown = [n for n in names if not os.path.exists(sheet_path(n))]
        if unknown:
            raise SystemExit(f"[icon] シートが無い（名前を確かめるか、先に描く）: {' '.join(unknown)}")
    wait_for_slot()  # 引数の誤りで止まるときは、枠を待たずにすぐ止める
    # 全部を描くときだけ並べる。名指し・render.py の子・ICONS_CONFIG・呼んだ側が枠を持つとき（1 つしか持たない）は 1 本
    if names or own or CFG or os.environ.get("SHEET_SLOT_HELD") == "1" or R.sheet_settings.JOBS <= 1:
        main(set(names) or None, own_only=own)
    else:
        run_parallel()
