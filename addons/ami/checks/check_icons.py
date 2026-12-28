"""アイコン・カーソルの参照先の検査（#97）。check.sh が呼ぶ。Python の標準ライブラリだけで動く（numpy・Blender は使わない）。

    python -X utf8 checks/check_icons.py [src のディレクトリ] [--shard i/n] [--only 名前…] [--cross] [--jobs N|auto]
    python -X utf8 checks/check_icons.py [src のディレクトリ] --fresh シート…   # icons.py を流した後かだけを見る（#951）

引数なしは全部を 1 本で流す。--jobs N（auto）は、分けた流しと --cross を N 本のプロセスで並べて、1 本で流したのと同じ出力にする（#1078）。長いとき（Pillow が無いと 256 で約 850 秒）は、--shard 1/n … n/n と --cross を 1 本ずつ流す。それらを合わせた結果は 1 本で流した結果と同じ（#591）。

#25 で、次の 1〜3 の誤りを目で見て見つけた。同じ種類の誤りを機械的に見つける（4 は #141、5 は #287、6 は #330 で足した）。

1. セルの重なり: 各 dat の icon・cursor が指すセルを、ほかの dat のキーや、同じ dat のほかのキーが指していないか。
   blender/icons.py はセルを空けてから書くので、重なると相手の絵が消えるか、2 つの物が同じアイコンになる
   （#25 の前、壁だけの twin が back の版と同じセルを指し、back と同じアイコンが出ていた）
2. 絵の有無: icon のセルの左上 32px がすべて塗られ、cursor のセルに絵があるか（#25 の前、ami_wall_road_center のカーソルが空だった）
3. 背景色: waytype の違う物どうしで、アイコンの背景の色相が近すぎないか。同じメニューに並ぶ物を色で見分けるため
   （#25 の前、路面軌道のアイコンが線路と同じ緑だった）。icon_info.py の色の表（WAY_BG）は読まず、描かれた画素だけで比べる
   （表ごと元に戻したときにも落ちるように）
4. 別のシートの絵: ほかのシートの絵から作ったアイコン・カーソル（トンネルのアイコンは中の way の絵）が、今の絵のシートから作られているか。
   icons.py が絵のセルの sha256 を <シート>.icon_sources.txt に控え、ここで今のシートと比べる（#141。#89 で線路のシートを描き直した後、
   在来線のトンネルのアイコンが古い線路の絵のままだった）。トンネルには控えが無ければならない

5. カーソルの offset: cursor= の offset（`cell,x,y` の x,y）が、同じ dat のほかの絵のキー（image・backimage など）の offset の y から
   CURSOR_RAISE を引いた値か（#287・#1411。本体が道具のカーソルを下げて描く分。roadsign は同じ値）。
   置く前のカーソルはタイルの上に出る絵で、offset がこの値と違うとタイルからずれる。物が多くてゲームで 1 つずつは見ないので、ここで守る
   （#282 の前、車庫・操車場・停留所・道路標識の cursor= に offset が無く、ずれていた）。展開後の dat を全部読むので、way 系も同じに見る

6. 書き忘れ: icon・cursor のセルが、icons.py が書いた物のままか（#330）。描画（AMI の render.py）は仮のアイコンを描かず（#753）、
   icons.py が描き直す。icons.py が書いたセルの sha256 を <シート>.icon_cells.txt に控え、ここで今のシートと比べる。
   控えが無いか違えば、icons.py を流していないシート（#318 で ami_mark_junction4_c が、当時の描画の仮の「M」のアイコンのままマージされた）。

7. 同じ絵のアイコン: icon の 32px の画素が同じ物が 2 つ以上ないか（#746。カーブの形ごとの壁は直線の絵が同じで、名前でしか選び分けられなかった）。
   共有するのは <物> と <物><SHARE_SUFFIX> だけ

8. 影の黒い塊: icon・cursor のセルに、真っ黒な画素の 3×3 の塊が無いか（#1811）。地面の影（半透明の黒）は、blender/icons.py の
   cell_rgba で除き忘れると、不透明の黒い塊になる（#1456）。除くシートの条件に無い物を見つける。前からある物は SHADOW_BLOB_KNOWN

意図して共有・借用するものは、下の SHARE_SUFFIX と BG_BORROW に書く。絵の offset を地面の位置より下げている物は CURSOR_IMAGE_DROP に書く。
"""
import argparse
import glob
import os
import re
import sys

_ADDON = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(_ADDON, "blender"))  # check_lib・catalog
sys.path.append(os.path.join(_ADDON, "pack"))  # ex_graft
from check_lib import CELL, CURSOR_RAISE, SCALE, SRC, TRANSPARENT, cell_digest, cell_of, drop_missing, fmt, is_hidden_way, offset_of, read_dats, read_rows, size_error  # noqa: E402
from ex_graft import DONOR_SUFFIX as SHARE_SUFFIX  # noqa: E402

from catalog import DECK_LAMP, MENU_HIDDEN_BUILDINGS, ONSEN_BRIDGES, PLAZA_ITEMS, SIGN_TORII, POWER_LINE_LOWER, POWER_LINES, POWER_SCENIC, POWER_SCENIC_TOWERS, SIDEWALK_FLOWERS, SIDEWALK_GATES, SIDEWALK_LIGHTS, SIDEWALK_TORII, SIDEWALK_TREES, SIDEWALK_WA_LAMPS, SIDEWALK_WA_RAILS, TEMPLE_WALLS, catenary_track  # noqa: E402  catenary_track は架線・電化のアイコンの下の軌道（#549）、SIDEWALK_TREES は歩道の街路樹（#825）

ICON = 32  # アイコンは大きさによらず 32px（pak256 の menuconf.tab も icon_width = 32）

# 絵の offset の y を、cursor= の基準（タイルの地面の位置）より下げている物（名前 → 下げた画素数。pak128 の値で、検査で SCALE を掛ける）。
# 盛土（#565・#800・#853）は高架の way で、絵が地面の 2 段上のタイルに載る分を下げている（ami_dat.py の EMBANKMENT_OFFSET）。
# カーソルは地面の位置に出るので、下げた分を引いてから CURSOR_RAISE を掛ける。足すときは理由を書く（#287・#1411）
CURSOR_IMAGE_DROP = {f"ami_embankment_{side}{kind}": 32 for side in ("front", "back") for kind in ("", "_closed", "_pyramid")}

# カーソルが、絵のセルと違う所から切り出した建物の全体の絵の物（名前 → 絵の offset に足す (x, y)。pak128 の値）。2×2 と 4×1 の駅の建物（#1467）は、
# 全体が 256px のセルに収まらないので、2×2 は 40px 下から切り、4×1 は 4/5 に縮めて敷地の真ん中を合わせる（tools/blender/sheet_rows.py の STATION_BUILDING_CURSORS）
CURSOR_SHIFT = {"ami_rail_station_block": (0, 40), "ami_rail_station_slab": (96, 48)}

# 意図して共有するもの: 名前が <物><SHARE_SUFFIX> の物は、<物> と同じキーで同じセルを指してよい
# （ex_donors.dat の分岐の追加画像の提供用の物。SHARE_SUFFIX は donor_dat.py の DONOR_SUFFIX。icons.py は ex_donors.dat を書かず、
# 提供用の物のアイコン・カーソルは <物> のセルをそのまま使う）

# 背景色を、dat の waytype でなく別の種類の色で描く物（名前 → 色を借りる waytype）。理由はそれぞれの行に書く
BG_BORROW = {
    "ami_pier_rail": "track",  # 橋脚は tram_track の way だが、線路の下に立てる物なので線路の色（#25）
    "ami_pier_rail_gate": "track",  # 同上
    "ami_pier_rail_old": "track",  # 旧描画位置（#26）の橋脚も同じ
    "ami_pier_rail_old_gate": "track",
    "ami_embankment_front": "tram_track",  # 盛土は monorail_track の高架（#565）だが、シート（アイコン含む）は変えず路面軌道の色のまま
    "ami_embankment_back": "tram_track",  # 同上
    "ami_embankment_front_closed": "tram_track",  # 閉じた斜め用の版（#800）も通常の物と同じ
    "ami_embankment_back_closed": "tram_track",  # 同上
    "ami_embankment_front_pyramid": "tram_track",  # 角を四角錐にした版（#853）も通常の物と同じ
    "ami_embankment_back_pyramid": "tram_track",  # 同上
    "ami_pier_road": "road",  # 道路の下に立てる橋脚なので道路の色（#25）
    "ami_pier_road_elev": "road",  # 高架属性の橋脚（#661）は waytype が track だが、道路の高架を支える物なので道路の色（線路用の版は track のまま）
    **{_n: "water" for _n in ("ami_wave_stop", "ami_wave_stop_left", "ami_wave_stop_right")},  # 消波ブロックの停留所（#1650）。理由は護岸の停留所と同じ
    "ami_quay_wall_stop": "water",
    "ami_quay_cargo_stop": "water",  # 荷役の岸壁と漁船の着いた岸壁（#1691）。理由は護岸の停留所と同じ
    "ami_quay_boat_stop": "water",
    **{f"ami_quay_{_b}_{_v}": "water" for _b in ("stop", "wall_stop") for _v in ("left", "right")},  # 出角の端の版（#1681）
    "ami_quay_light_stop": "water",  # 灯つきの岸壁（#1659）。理由は護岸の停留所と同じ
    **{_n: "power" for _n in (*POWER_SCENIC, *POWER_SCENIC_TOWERS)},  # 景観用の送電線（#1767）は monorail_track だが、送電線の色
    "ami_quay_stop": "water",  # 船の停留所（type=harbour）は dat に waytype を書かないが、船のメニューに並ぶので水路の色（#1638）
    "ami_rail_turntable": "track",  # 転車台は iss と同じく road の way だが、線路につなぐ物なので線路の色（#314）
    "ami_sidewalk": "road",  # 歩道は water の way だが、道路の脇に敷く物なので道路の色（#25）
    **{_n: "road" for _n in ("ami_sidewalk_asphalt", "ami_sidewalk_brick", "ami_sidewalk_tile", "ami_sidewalk_concrete", "ami_sidewalk_elev",
                             "ami_wall_sidewalk_single", "ami_wall_sidewalk_back", "ami_wall_sidewalk_front")},  # 同上（歩道の種類・高架・柵。#119）
    **{_n: "road" for _n in ("ami_sidewalk_pole_back", "ami_sidewalk_pole_front", "ami_wall_sidewalk_back_pole",
                             "ami_wall_sidewalk_front_pole", "ami_sidewalk_hedge_back", "ami_sidewalk_hedge_front")},  # 同上（電柱と柵つきの電柱。#120）
    **{_n: "road" for _n in SIDEWALK_TREES},  # 同上（歩道の街路樹。#825）
    "ami_sidewalk_light_quay": "road",  # 岸壁の投光灯（舗装用。#1659）。歩道の街灯と同じ
    **{_n: "road" for _n in SIDEWALK_LIGHTS},  # 同上（歩道の街灯。#1182）
    **{_n: "road" for _n in SIDEWALK_WA_LAMPS},  # 同上（石灯籠・行灯の街灯。#1506）
    **{_n: "road" for _n in SIDEWALK_WA_RAILS},  # 同上（石の欄干・丸太の柵。#1507）
    **{_n: "road" for _n in TEMPLE_WALLS},  # 同上（寺社の塀。#1715）
    "ami_sidewalk_gravel": "road", "ami_sidewalk_gravel_white": "road",  # 同上（玉砂利の地面。#1715）
    **{_n: "road" for _n in SIDEWALK_FLOWERS},  # 同上（歩道の草花の帯。#1463）
    DECK_LAMP: "road",  # 同上（歩行者デッキの灯。#1453）
    **{_n: "road" for _n in PLAZA_ITEMS},  # 同上（歩道・広場の小物。#1456）
    **{_n: "road" for _n in SIDEWALK_TORII},  # 同上（参道の鳥居。#1504）
    **{_n: "road" for _n in SIDEWALK_GATES},  # 同上（築地塀に合わせた門。#1717）
    **{_n: "road" for _n in SIGN_TORII},  # 同上（鳥居の標識。#1595）
    **{_n: "road" for _n in ONSEN_BRIDGES},  # 同上（温泉街の橋の歩道用。#1505）
    "ami_sidewalk_bridge_suspension": "road",  # 同上（歩行者の吊り橋。#1514）
    "ami_sidewalk_bridge_stairs": "road",  # 同上（歩道橋（階段）。#1596）
    "ami_sidewalk_weeds_sparse": "road", "ami_sidewalk_weeds_dense": "road",  # 同上（草の生えた歩道。#1517）
}
# 影の黒い塊が前の版（v1.20）から残っている物。直したら消す。ここに足して通さない（足す前に blender/icons.py の cell_rgba の条件を直す）
SHADOW_BLOB_KNOWN = {
    "ami_pier_rail", "ami_pier_rail_old", "ami_pier_road",
    *(f"ami_sidewalk_{_n}_{_s}" for _t in ("sweetgum", "dogwood", "ginkgo") for _n in (f"tree_{_t}", f"tree_{_t}_hedge") for _s in ("front", "back")),
    "ami_sidewalk_hedge_front", "ami_sidewalk_hedge_back", "ami_sidewalk_flowers_yellow_front", "ami_sidewalk_flowers_pink_front",
    *(f"ami_wall_road_{_s}_planter{_l}" for _s in ("front", "center", "twin") for _l in ("", "_light")),
}

HUE_MIN_DIFF = 20  # waytype の違う物どうしの、背景の色相の差の下限（度）。今の値は線路 149〜150・路面軌道 44・道路 219・高速道路 230・モノレール 285、運河 186、狭軌 11、空港 316、リニア 349。
# 組は dat の waytype なので、道路と高速道路（どちらも road）は比べない
SATURATION_MIN = 60  # 色相を見る画素の、RGB の最大と最小の差の下限（文字の白・影・絵の灰色を除く）


_SHEETS = {}  # （1 回の流しの間は PNG を書き換えない前提）シートの PNG のパス → (幅, 高さ, 行)。check_sources・check_written・main が同じシートを読み直さないための入れ物（#1078）


def sheet_rows(path, nrows):
    """read_rows と同じ結果を返す。同じシートを、先に読んだ行数で足りるなら、読み直さない（#1078）。足りなければ読み直して入れ替える"""
    got = _SHEETS.get(path)
    if got is None or len(got[2]) < min(nrows, got[1]):
        got = _SHEETS[path] = read_rows(path, nrows)
    return got


def pixel(rows, x, y):
    i = x * 3
    return tuple(rows[y][i:i + 3])


def black_blob(rows, x0, y0, size):
    """セル（左上 x0, y0、size 四方）の、真っ黒な画素の 3×3 の塊の左上（セルの中の x, y）。無ければ None"""
    zero = bytes(9)
    lines = [bytes(rows[y][x0 * 3:(x0 + size) * 3]) for y in range(y0, y0 + size)]
    for y in range(size - 2):
        i = lines[y].find(zero)
        while i >= 0:
            x = (i + 2) // 3
            if all(lines[y + j][x * 3:x * 3 + 9] == zero for j in range(3)):
                return x, y
            i = lines[y].find(zero, i + 1)
    return None


def hue(rgb):
    r, g, b = rgb
    mx, mn = max(rgb), min(rgb)
    if mx - mn < SATURATION_MIN:
        return None
    d = mx - mn
    if mx == r:
        h = ((g - b) / d) % 6
    elif mx == g:
        h = (b - r) / d + 2
    else:
        h = (r - g) / d + 4
    return h * 60


def background_hue(rows, r, c):
    """アイコン（セルの左上 32px）の背景の色相。背景は左上から右下へのグラデーションなので、上の行と左の列（下の端より上）の、
    彩りのある画素の色相を 10 度ごとに数え、一番多い所の平均を取る（角に絵や字がかぶる物がある）。
    上と左に色が無ければ、下の行と右の列を見る（絵が地をほぼ覆う、スラブの高架の center。#549）。"""
    x0, y0 = c * CELL, r * CELL
    top_left = [(x0 + x, y0) for x in range(ICON)] + [(x0, y0 + y) for y in range(1, ICON - 7)]
    bottom_right = [(x0 + x, y0 + ICON - 1) for x in range(ICON)] + [(x0 + ICON - 1, y0 + y) for y in range(ICON - 1)]
    for pts in (top_left, bottom_right):
        hs = [h for h in (hue(pixel(rows, x, y)) for x, y in pts) if h is not None]
        if hs:
            break
    if not hs:
        return None
    bins = {}
    for h in hs:
        bins.setdefault(int(h // 10), []).append(h)
    best = max(bins.values(), key=len)
    return sum(best) / len(best)


def hue_diff(a, b):
    d = abs(a - b) % 360
    return min(d, 360 - d)


# ---------------------------------------------------------------- 検査
# 道具が無く、アイコン・カーソルを持たない物の種類（踏切は way を交わらせると本体が置く。#111。車両は車庫の一覧に車両の絵が出る。#1513）
NO_TOOL_OBJS = {"crossing", "vehicle"}


STAMP_SUFFIX = ".icon_sources.txt"  # blender/icons.py と同じ


def check_sources(src, objs, skipped_names=(), mine=lambda name: True, whole=True):
    """icons.py が <シート>.icon_sources.txt に控えた、ほかのシートの絵のセルの sha256 を、今のシートと比べる。
    控えが要る物（expected_sources）に控えがあり、控えのセルが今の dat の指すセルか、も見る。
    skipped_names は、シートが無くて飛ばした物（CHECK_SKIP_MISSING）の名前。その控えの行は見ない。
    mine(名前) は、その物の検査をこの流しが受け持つか（分けて流すとき。dat に無い物の行は全体の検査の受け持ち）"""
    errors, cache, stamped = [], {}, {}
    names = {o["name"] for o in objs}
    for path in sorted(glob.glob(os.path.join(src, "*" + STAMP_SUFFIX))):
        stamp = os.path.basename(path)
        for line in open(path, encoding="utf8"):
            if line.startswith("#") or not line.strip():
                continue
            t = line.split()
            if len(t) != 6 or t[1] not in ("icon", "cursor") or not t[3].isdigit() or not t[4].isdigit():
                if whole:  # どの物の行か分からないので、全体の検査の受け持ち
                    errors.append(f"{stamp}: 控えの行の形が違う（物 icon|cursor 絵のシート 行 列 sha256）: {line.strip()}")
                continue
            name, kind, sheet, row, col, digest = t[0], t[1], t[2], int(t[3]), int(t[4]), t[5]
            if name in skipped_names:
                continue
            if not mine(name):
                continue
            if name not in names:
                errors.append(f"{stamp}: dat に無い物 {name} の行がある。blender/icons.py を流し直す")
                continue
            stamped.setdefault((name, kind), set()).add((sheet, row, col))
            need = (row + 1) * CELL
            if sheet not in cache or len(cache[sheet][2]) < need:
                png = os.path.join(src, sheet + ".png")
                if not os.path.exists(png):
                    errors.append(f"{stamp}: {name} の絵のシート {sheet}.png が無い")
                    continue
                cache[sheet] = sheet_rows(png, need)
            w, h, rows = cache[sheet]
            if h < need or w < (col + 1) * CELL:
                errors.append(f"{stamp}: {name} の絵のセル {sheet}.{row}.{col} がシート（{w}x{h}）の外")
            elif cell_digest(rows, row, col) != digest:
                errors.append(f"{name} の {kind} が、今の {sheet} のセル {row}.{col} から作られていない。"
                              f"絵のシートを描き直したら blender/icons.py を流し直す")
    for (name, kind), cells in expected_sources(objs).items():
        if not mine(name):
            continue
        got = stamped.get((name, kind))
        if not got:
            errors.append(f"{name}: {kind} を作ったほかのシートの絵の控え（<シート>{STAMP_SUFFIX}）が無い。blender/icons.py を流し直す")
        elif got != cells:
            errors.append(f"{name}: {kind} の控えのセル {sorted(got)} が、今の dat の指す絵のセル {sorted(cells)} と合わない。"
                          f"blender/icons.py を流し直す")
    return errors


def check_catenary_tracks(objs, mine=lambda name: True):
    """架線・電化の全部に、下に見せる軌道（catalog.catenary_track）があるか（#549）。twin（斜めだけ）と提供用の物は除く。
    対応を書き忘れた・消した物は、icons.py も控えも軌道なしでそろうので、控えの比べでは気づけない"""
    names = {o["name"] for o in objs}
    errors = []
    for o in objs:
        name = o["name"]
        if o["keys"].get("own_waytype") != "electrified_track" or name.endswith(("_twin_catenary", SHARE_SUFFIX)) or not mine(name):
            continue
        track = catenary_track(name)
        if track not in names:
            errors.append(f"{name}: アイコンの下に見せる軌道が無い（{track}）。blender/catalog.py の catenary_track に書く")
    return errors


TUNNEL_PICTURE_KEYS = ("image[ns][0]", "frontimage[ns][0]")  # blender/icons.py の picture_keys(way) と同じ
# blender/icons.py の picture_keys(壁・架線) と同じ候補の組（近い斜めの twin は直線を持たないので、斜めの組になる）
WAYOBJ_PICTURE_GROUPS = [[f"back{k}", f"front{k}"] for k in ("image[ns]", "image[s]", "image[n]")] +     [["backdiagonal[nw]", "frontdiagonal[nw]", "backdiagonal[se]", "frontdiagonal[se]"]]


def expected_sources(objs):
    """ほかのシートの絵から作るので控えが要る (物, icon|cursor) → 絵のセルの集合（控えのセルと等しくなければならない）。
    トンネルの icon は中の way の直線のセル。架線・電化の icon は下に見せる軌道の直線のセルも。
    way-object（壁・架線）は、icons.py と同じ候補の組のうち dat にある最初の組で、
    そのセルが icon・cursor と別のシートにあるもの（twin の壁は front の版の斜め）"""
    by_name = {o["name"]: o for o in objs}
    out = {}
    for o in objs:
        keys = o["keys"]
        if o["obj"] in NO_TOOL_OBJS or "icon" not in keys or "cursor" not in keys:
            continue
        if o["obj"] == "tunnel":
            way = by_name.get(keys.get("way"))
            out[(o["name"], "icon")] = {cell_of(way["keys"][k]) for k in TUNNEL_PICTURE_KEYS if way and k in way["keys"]} - {None}
        elif o["obj"] == "way-object":
            group = next((g for g in WAYOBJ_PICTURE_GROUPS if any(k in keys for k in g)), [])
            cells = {cell_of(keys[k]) for k in group if k in keys} - {None}
            for kind in ("icon", "cursor"):
                own = cell_of(keys[kind])
                other = {c for c in cells if own and c[0] != own[0]}
                track = by_name.get(catenary_track(o["name"])) if kind == "icon" else None
                if track and own:
                    other |= {cell_of(track["keys"][k]) for k in TUNNEL_PICTURE_KEYS if k in track["keys"]} - {None}
                if other:
                    out[(o["name"], kind)] = other
    return out


CELLS_SUFFIX = ".icon_cells.txt"  # blender/icons.py と同じ


def check_written(src, targets, skipped_names=(), mine=lambda name: True, whole=True):
    """icons.py が <シート>.icon_cells.txt に控えた、書いたアイコン・カーソルのセルの sha256 を、今のシートと比べる（#330）。
    targets は (物, キー, セル) の並び。どの物にも控えの行があり、行のセルが dat の指すセルで、sha256 が今のセルと同じでなければならない。
    控えの無い物・違う物は、icons.py を流さずに描いたシート（アイコンが空、カーソルが空か直線の写しのまま）か、描き直した後に流し忘れた物。
    提供用の物（<物><SHARE_SUFFIX>。icons.py は書かない）は <物> の行で見る"""
    errors, rows_of, cache = [], {}, {}
    for path in sorted(glob.glob(os.path.join(src, "*" + CELLS_SUFFIX))):
        sheet = os.path.basename(path)[:-len(CELLS_SUFFIX)]
        for line in open(path, encoding="utf8"):
            if line.startswith("#") or not line.strip():
                continue
            t = line.split()
            if len(t) != 5 or t[1] not in ("icon", "cursor") or not t[2].isdigit() or not t[3].isdigit():
                if whole:
                    errors.append(f"{sheet}{CELLS_SUFFIX}: 控えの行の形が違う（物 icon|cursor 行 列 sha256）: {line.strip()}")
                continue
            if (t[0], t[1]) in rows_of:  # セルが別のシートへ移った後、前のシートを流し直していない（icons.py の全部の流しで消える）
                if mine(t[0]):
                    errors.append(f"{t[0]} の {t[1]} の行が {rows_of[(t[0], t[1])][0]}{CELLS_SUFFIX} と {sheet}{CELLS_SUFFIX} の両方にある。"
                              f"blender/icons.py（全部）を流し直す")
                continue
            rows_of[(t[0], t[1])] = (sheet, int(t[2]), int(t[3]), t[4])
    want = {}
    for o, key, cell in targets:
        name = o["name"][:-len(SHARE_SUFFIX)] if o["name"].endswith(SHARE_SUFFIX) else o["name"]
        want[(name, key)] = cell
    for (name, key), (sheet, r, c, _) in sorted(rows_of.items()):
        if (name, key) not in want and name not in skipped_names and mine(name):
            errors.append(f"{sheet}{CELLS_SUFFIX}: dat に無い物 {name} の {key} の行がある。blender/icons.py を流し直す")
    for (name, key), cell in sorted(want.items()):
        if not mine(name):
            continue
        got = rows_of.get((name, key))
        if got is None:
            errors.append(f"{name}: {key} を icons.py が書いた控え（<シート>{CELLS_SUFFIX}）が無い。"
                          f"icons.py を流していない（順番は、描く → icons.py → check.sh。render.py は描いた対象のシートの控えしか書かない）。"
                          f"blender -b --factory-startup --python-exit-code 1 --python blender/icons.py -- {cell[0]}")
            continue
        sheet, r, c, digest = got
        if (sheet, r, c) != cell:
            errors.append(f"{name}: {key} の控えのセル {fmt((sheet, r, c))} が、今の dat の指すセル {fmt(cell)} と違う。blender/icons.py を流し直す")
            continue
        need = (r + 1) * CELL
        if sheet not in cache or len(cache[sheet][2]) < need:
            png = os.path.join(src, sheet + ".png")
            if not os.path.exists(png):
                continue  # シートが無いことは 2 で数える
            cache[sheet] = sheet_rows(png, need)
        w, h, rows = cache[sheet]
        if h < need or w < (c + 1) * CELL:
            continue  # シートの外は 2 で数える
        if cell_digest(rows, r, c) != digest:
            errors.append(f"{name}: {key} のセル {fmt(cell)} が、icons.py が書いた物と違う（描き直して icons.py の前の状態に戻ったか、"
                          f"手で書き換えた）。blender -b --factory-startup --python-exit-code 1 --python blender/icons.py -- {sheet}")
    return errors


def check_fresh(src, sheets):
    """描き比べの控えを取る前の確かめ（#951。render_snapshot.py の snapshot --icons）: sheets（シートの名前）のうち、
    icons.py を流した後でないシートと、その理由の文を返す。上の 4 と 6 の比べを、そのシートに書く物だけに絞って流す。
    読むシートが無い物は、icons.py も飛ばすので見ない"""
    objs = read_dats(src)
    expected = expected_sources(objs)

    def exists(cell):
        return os.path.exists(os.path.join(src, cell[0] + ".png"))

    chosen, targets = {}, []  # 物の名前 → その物が書くシート
    for o in objs:
        cells = [(key, cell_of(o["keys"].get(key, ""))) for key in ("icon", "cursor")]
        cells = [(key, cell) for key, cell in cells if cell]
        if (o["obj"] in NO_TOOL_OBJS or o["name"].endswith(SHARE_SUFFIX) or (o["obj"] == "building" and o["keys"].get("type") == "cur")
                or not {cell[0] for _, cell in cells} & set(sheets)):
            continue
        needed = [cell for cell in (cell_of(v) for v in o["keys"].values()) if cell]  # 絵のキーのシートも（drop_missing と同じ）
        needed += [c for key, _ in cells for c in expected.get((o["name"], key), ())]
        if all(exists(cell) for cell in needed):
            chosen[o["name"]] = {cell[0] for _, cell in cells} & set(sheets)
            targets += [(o, key, cell) for key, cell in cells]
    mine = chosen.__contains__
    errors = check_written(src, targets, mine=mine, whole=False) + check_sources(src, objs, mine=mine, whole=False)
    stale = set()
    for name, own in chosen.items():
        if any(e.startswith((f"{name}: ", f"{name} の ")) for e in errors):
            stale |= own
    return stale, errors


def check_cursor_offsets(objs, mine=lambda name: True):
    """cursor= の offset が、同じ dat のほかの絵のキー（icon 以外のセルの参照）の offset を CURSOR_RAISE だけ上げた値か（roadsign は同じ値。#287・#1411）"""
    errors = []
    for o in objs:
        cursor = o["keys"].get("cursor")
        if cursor is None or not cell_of(cursor) or not mine(o["name"]):
            continue
        want = offset_of(cursor)
        raised = 0 if o["keys"].get("obj") == "roadsign" else CURSOR_RAISE
        raised += CURSOR_IMAGE_DROP.get(o["name"], 0) * SCALE
        sx, sy = (v * SCALE for v in CURSOR_SHIFT.get(o["name"], (0, 0)))
        got = {}
        for k, v in o["keys"].items():
            if k not in ("icon", "cursor") and cell_of(v):
                # ロープウェイの支柱（#1513）の斜めの絵は、索の真ん中へずらして置くので、カーソルとは比べない
                if o["name"].startswith("ami_ropeway_tower_") and re.search(r"\[(sw|ne|nw|se)\]$", k):
                    continue
                off = offset_of(v)
                # 参道の鳥居（#1504）の坂の絵は、平らな絵を 8px（frontimageup2 は 16px。pak128 の値）上げて使うので、その分を戻して比べる
                if o["name"] in SIDEWALK_TORII and k.startswith("frontimageup"):
                    off = off[0], off[1] + (16 if k.startswith("frontimageup2") else 8) * SCALE
                # 築地塀の門（#1717）の坂の絵は、門の辺の高さに合わせて上げて使う（ami_dat.py の sidewalk_gate_slope_y）。平らな絵だけを比べる
                if o["name"] in SIDEWALK_GATES and k.startswith("frontimageup"):
                    continue
                # 送電線（#1523）の 2 段の上り坂（北・西が高い）の絵は、セルの上端で切れないよう下げて描いてあるので、その分を戻して比べる
                if o["name"] in POWER_LINES or o["name"] in POWER_SCENIC:
                    _, r, c = cell_of(v)
                    off = off[0], off[1] + POWER_LINE_LOWER.get((r % 4, c), 0) * SCALE
                got.setdefault(off, []).append(k)
        for off, keys in sorted(got.items(), key=str):
            expected = (off or (0, 0))[0] + sx, (off or (0, 0))[1] - raised + sy
            if (want or (0, 0)) != expected:
                shown = "（無し）" if want is None else f"{want}"
                errors.append(f"{o['name']}（{o['file']}）: cursor の offset {shown} が、絵（{keys[0]} ほか {len(keys)} キー）の offset {off} から決まる {expected} と違う。"
                              f"道具のカーソルがタイルからずれる（絵の y から {raised} を引く。#1411）。絵の offset を下げた物なら check_icons.py の CURSOR_IMAGE_DROP、カーソルの絵を切り出し直した物なら CURSOR_SHIFT に理由を書く")
                break
    return errors


def unit_of(obj):
    """分けて流すときの単位（対象の名前）= 物を書いた dat のファイル名の拡張子なし。render_parallel.py の対象の名前と同じ"""
    return os.path.splitext(obj["file"])[0]


def base_name(name):
    return name[:-len(SHARE_SUFFIX)] if name.endswith(SHARE_SUFFIX) else name


def pick_units(all_objs, shard, only):
    """分けて流す単位（dat の名前）の集合。shard は (i, n) か None、only は名前（単位か物）の並びか None。どちらも無ければ None（全部）。
    --shard は、単位を名前順に並べて連続で n 個に割った i 番目（連続で割る式は render_order.shard_targets と同じ。先に描く対象は無いので並べ替えない）。両方あれば、その共通部分"""
    if shard is None and not only:
        return None
    units = sorted({unit_of(o) for o in all_objs})
    picked = set(units)
    if shard is not None:
        i, n = shard
        picked = set(units[(i - 1) * len(units) // n:i * len(units) // n])
    if only:
        by_name = {o["name"]: unit_of(o) for o in all_objs if not is_hidden_way(o["keys"])}  # 隠した道は同じ名前の橋の単位を上書きしない（#1594）
        want = set()
        for name in only:
            if name in units:
                want.add(name)
            elif name in by_name or base_name(name) in by_name:
                want.add(by_name.get(base_name(name)) or by_name[name])
            else:
                raise SystemExit(f"--only の名前が dat の名前にも物の名前にも無い: {name}")
        picked &= want
    return picked


def cross_errors(hues, pictures):
    """全部のアイコンを比べる検査。hues は 名前 → (色相, 色を比べる waytype)、pictures は icon の画素 → 物の名前の集合（提供用の物は元の物にまとめる）"""
    errors = []
    # 3. 背景色（waytype の違う物どうしで、色相が近すぎないか。組ごとに 1 件にまとめる）
    names = sorted(hues)
    clash = {}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            (ha, wa), (hb, wb) = hues[a], hues[b]
            if wa != wb and hue_diff(ha, hb) < HUE_MIN_DIFF:
                clash.setdefault(tuple(sorted((wa, wb))), []).append((a, ha, b, hb))
    for (wa, wb), pairs in sorted(clash.items()):
        # 例は、借りた色（BG_BORROW）でない物どうしの組を先に出す
        a, ha, b, hb = min(pairs, key=lambda p: (p[0] in BG_BORROW) + (p[2] in BG_BORROW))
        errors.append(f"waytype {wa} と {wb} のアイコンの背景の色相が近い（{len(pairs)} 組。例: {a} {ha:.0f} 度・{b} {hb:.0f} 度。"
                      f"差の下限 {HUE_MIN_DIFF} 度）。意図して借りる色なら check_icons.py の BG_BORROW に書く")

    # 7. 同じ絵のアイコンが無いか（#746）
    for same in sorted(sorted(g) for g in pictures.values() if len(g) > 1):
        errors.append(f"アイコンの絵が同じ: {'・'.join(same)}。blender/icons.py で見分ける印を付ける（docs/objects/icons.md の「アイコンの規格」）")
    return errors


def collect(src, shard=None, only=None, cross=False, defer=False):
    """検査して、指摘の行と、最後の 1 行に要る数を返す（main が出力する。--jobs の流しは、分けた流しの結果をここで受けて合わせる）。
    shard・only で分けると、その単位（dat）の物だけを検査する。全体にまたがる検査（背景色の組・同じ絵のアイコン・dat に無い物の控えの行・
    飛ばした物の数）は、分けた流しでは見ず、cross=True（--cross）の流しだけが見る。分けた流しと --cross の流しの結果を合わせると、
    引数なしで 1 本で流した結果と同じになる（引数なしは全部）。
    defer=True は --jobs の流し用: 全部のアイコンを比べる 2 つの検査（背景色の組・同じ絵のアイコン）をここでは見ず、受け持つ物のアイコンの色相と画素を
    返して、合わせる側（main_parallel）が見る。--cross の流しも、シートを全部は読まない（#1078）"""
    all_objs = read_dats(src)
    objs, skipped = drop_missing(src, all_objs)
    skipped_names = {o["name"] for o in all_objs} - {o["name"] for o in objs}
    picked = pick_units(all_objs, shard, only)
    if picked is None and cross:  # --cross だけ: 物ごとの検査は受け持たない
        picked = set()
    filtered = picked is not None
    cross = cross or not filtered
    read_all = cross and not defer  # 全部のアイコンを読んで比べるのは、この流し自身が全体の検査を見るとき
    unit_by_name = {o["name"]: unit_of(o) for o in all_objs if not is_hidden_way(o["keys"])}  # pick_units と同じ
    errors = []

    def base_of(name):
        return name[:-len(SHARE_SUFFIX)] if name.endswith(SHARE_SUFFIX) else name

    def mine(name):
        """この流しが、物 name の検査を受け持つか。提供用の物（<物><SHARE_SUFFIX>）は <物> の単位。dat に無い物は全体の検査の受け持ち"""
        if not filtered:
            return True
        unit = unit_by_name.get(base_of(name)) or unit_by_name.get(name)
        return unit in picked if unit else cross
    users = {}  # セル → [(名前, キー)]
    for o in objs:
        for k, v in o["keys"].items():
            cell = cell_of(v)
            if cell:
                users.setdefault(cell, []).append((o["name"], k))

    # 1. セルの重なり（セルごとに 1 件）。共有してよいのは、<物> と <物><SHARE_SUFFIX> の同じキーだけ
    targets = []  # (物, キー, セル)
    reported = set()
    for o in objs:
        # 盛土の建物（type=cur。#372）は、道具でなく建物の一覧から選んで建てるので、アイコン・カーソルを持たない
        if o["obj"] in NO_TOOL_OBJS or (o["obj"] == "building" and o["keys"].get("type") == "cur"):
            continue
        if o["name"] in MENU_HIDDEN_BUILDINGS and "icon" not in o["keys"]:  # 建てるメニューに出さない旧の物（#1795。cursor は残す）
            continue
        if is_hidden_way(o["keys"]):  # 前の版の橋の道（#1594）。道具の一覧に出ないので持たない
            continue
        for key in ("icon", "cursor"):
            if key not in o["keys"]:
                if mine(o["name"]):
                    errors.append(f"{o['name']}（{o['file']}）: {key} が無い")
                continue
            cell = cell_of(o["keys"][key])
            if not cell:
                if mine(o["name"]):
                    errors.append(f"{o['name']}（{o['file']}）: {key} の値がセルの参照でない: {o['keys'][key]}")
                continue
            targets.append((o, key, cell))
            if cell in reported or len({(base_of(n), k) for n, k in users[cell]}) == 1:
                continue
            reported.add(cell)
            if not mine(users[cell][0][0]):  # 重なりは、そのセルを最初に指す物の受け持ち
                continue
            who = "・".join(f"{n} の {k}" for n, k in users[cell][:5]) + ("ほか" if len(users[cell]) > 5 else "")
            errors.append(f"セル {fmt(cell)} を {len(users[cell])} か所が指している（{who}）。"
                          f"icon・cursor のセルはその物だけが指す（icons.py が書くと、相手の絵が消えるか、同じアイコンになる）")

    # 2. 絵の有無（シートごとに、要る行までだけ読む）。分けて流すときは、受け持つ物と、全体の検査（背景色）が要る物のシートだけ読む
    wanted = [(t, mine(t[0]["name"])) for t in targets]
    sheet_owner = {}  # シート → そのシートを最初に指す物（シートが無い・大きさが違う、の受け持ち）
    for o, _, (sheet, _, _) in targets:
        sheet_owner.setdefault(sheet, o["name"])
    need = {}
    for (_, _, (sheet, r, _)), own in wanted:
        if own or read_all:
            need[sheet] = max(need.get(sheet, 0), (r + 1) * CELL)
    sheets = {}
    for sheet, nrows in need.items():
        path = os.path.join(src, sheet + ".png")
        report = mine(sheet_owner[sheet])
        if not os.path.exists(path):
            if report:
                errors.append(f"シートが無い: {sheet}.png")
            continue
        sheets[sheet] = sheet_rows(path, nrows)
        bad = size_error(path, *sheets[sheet][:2])
        if bad:
            if report:
                errors.append(bad)
            del sheets[sheet]
    hues = {}  # 名前 → (色相, 色を比べる waytype)
    pictures = {}  # icon の画素 → 物の名前の集合（提供用の物は元の物にまとめる）
    for (o, key, cell), own in wanted:
        sheet, r, c = cell
        if sheet not in sheets:
            continue
        w, h, rows = sheets[sheet]
        if (c + 1) * CELL > w or (r + 1) * CELL > h:
            if own:
                errors.append(f"{o['name']}: {key} のセル {fmt(cell)} がシート（{w}x{h}）の外")
            continue
        x0, y0 = c * CELL, r * CELL
        if own and base_of(o["name"]) not in SHADOW_BLOB_KNOWN:  # 8. 影の黒い塊（#1811）
            blob = black_blob(rows, x0, y0, CELL)
            if blob:
                errors.append(f"{o['name']}: {key} のセル {fmt(cell)} の ({blob[0]}, {blob[1]}) に黒い塊がある。地面の影が不透明になっていれば、"
                              f"blender/icons.py の cell_rgba の影を除く条件に足して流し直す（docs/objects/icons.md の「アイコンの規格」）")
        if key == "icon":
            if not (own or read_all):
                continue  # 受け持たない物の行は、読んでいないことがある（同じシートの下の行を別の dat の物が指すとき）
            empty = sum(1 for y in range(ICON) for x in range(ICON) if pixel(rows, x0 + x, y0 + y) == TRANSPARENT)
            if empty:
                if own:
                    errors.append(f"{o['name']}: icon のセル {fmt(cell)} の左上 {ICON}px に、透明な画素が {empty} ある（アイコンが描かれていない）")
                continue
            if read_all or defer:
                picture = b"".join(bytes(rows[y][x0 * 3:(x0 + ICON) * 3]) for y in range(y0, y0 + ICON))
                pictures.setdefault(picture, set()).add(base_of(o["name"]))
            hh = background_hue(rows, r, c)
            if hh is None:
                if own:
                    errors.append(f"{o['name']}: icon のセル {fmt(cell)} の背景に色が無い")
                continue
            hues[o["name"]] = (hh, BG_BORROW.get(o["name"], o["waytype"]))
        elif own:
            if all(pixel(rows, x0 + x, y0 + y) == TRANSPARENT for y in range(CELL) for x in range(CELL)):
                errors.append(f"{o['name']}: cursor のセル {fmt(cell)} が空")

    if read_all:  # 3. 背景色・7. 同じ絵のアイコン（全部のアイコンを比べるので、全体の検査が受け持つ）
        errors += cross_errors(hues, pictures)

    # 4. ほかのシートの絵から作ったアイコン・カーソルが、今の絵のシートから作られているか（#141）
    errors += check_sources(src, objs, skipped_names, mine, cross)
    errors += check_catenary_tracks(all_objs, mine)

    # 5. cursor= の offset が絵の offset から決まる値か（#287・#1411。シートの有無に関わらないので、飛ばした物も含めた全部を見る）
    errors += check_cursor_offsets(all_objs, mine)

    # 6. アイコン・カーソルのセルが、icons.py が書いた物のままか（#330。icons.py を流していない物を見つける）
    errors += check_written(src, targets, skipped_names, mine, cross)

    n = sum(1 for o in objs if mine(o["name"]))
    if cross and skipped and not objs:  # 絵のある物が 1 つも無い（dat の綴りやシートの名前が崩れて、全部飛ばされた）なら、通さない
        errors.append(f"CHECK_SKIP_MISSING で、シートのある物が 1 つも残らなかった（{skipped} 物を飛ばした）")
    return {"errors": errors, "n": n, "sheets": len(need), "skipped": skipped, "gone": sorted(skipped_names),
            "units": len(picked) if filtered else None, "cross": cross,
            "need": set(need), "hues": hues, "pictures": pictures}


def report(st, scope=""):
    """collect の結果を出力して、終了コードを返す。scope は分けた流しだけが付ける受け持ち（引数なしの出力は変えない）"""
    errors = st["errors"]
    if errors:
        for e in errors:
            print(e)
        print(f"{'::error::' if os.environ.get('GITHUB_ACTIONS') else ''}アイコン・カーソルの検査で {len(errors)} 件（{st['n']} 物{scope}）")
        return 1
    skipped, gone = st["skipped"], st["gone"]
    note = f"。シートの無い {skipped} 物は飛ばした（{' '.join(gone[:4])}{'…' if len(gone) > 4 else ''}）" if skipped else ""
    print(f"アイコン・カーソルの検査は通った（{st['n']} 物・{st['sheets']} シート{scope}{note}）")
    return 0


def main(src, shard=None, only=None, cross=False):
    st = collect(src, shard, only, cross)
    scope = f"。分けた流し: {st['units']} 単位{'・全体の検査' if st['cross'] else ''}" if st["units"] is not None else ""
    return report(st, scope)


def _collect_job(args):  # 子のプロセスで動かす（ProcessPoolExecutor の呼び先は、モジュールの最上位の関数）
    return collect(*args)


def auto_jobs():
    """--jobs auto の本数。CI（GITHUB_ACTIONS）は CPU の数、手元は CPU の半分（上限 6）。手元のほかの作業を止めない。環境変数 CHECK_JOBS があればそれ"""
    env = os.environ.get("CHECK_JOBS", "")
    if env.isdigit():
        return max(1, int(env))
    cpus = os.cpu_count() or 1
    return max(1, cpus if os.environ.get("GITHUB_ACTIONS") else min(6, cpus // 2))


def main_parallel(src, jobs):
    """--shard i/jobs（i = 1…jobs）と --cross を、jobs 本のプロセスで並べて流し、結果を合わせて 1 本で流したのと同じ出力にする（#1078）。
    1 本で流した結果と、指摘の中身・件数・終了コードが同じ（指摘の行は並べ替える）。1 本のときは、そのまま 1 本で流す"""
    if jobs <= 1:
        return main(src)
    from concurrent.futures import ProcessPoolExecutor
    tasks = [(src, None, None, True, True)] + [(src, (i, jobs), None, False, True) for i in range(1, jobs + 1)]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        results = list(pool.map(_collect_job, tasks))
    whole = results[0]  # 全体の検査の流し（dat に無い物の控えの行・飛ばした物の数）。シートは読まない
    hues, pictures = {}, {}
    for r in results:
        hues.update(r["hues"])
        for pic, names in r["pictures"].items():
            pictures.setdefault(pic, set()).update(names)
    errors = [e for r in results for e in r["errors"]] + cross_errors(hues, pictures)
    st = {"errors": sorted(errors), "n": sum(r["n"] for r in results), "sheets": len(set().union(*(r["need"] for r in results))),
          "skipped": whole["skipped"], "gone": whole["gone"]}
    return report(st)


def parse_shard(text):
    try:
        i, n = (int(x) for x in text.split("/"))
        if not 1 <= i <= n:
            raise ValueError
    except ValueError:
        raise argparse.ArgumentTypeError(f"i/n（1 <= i <= n の整数）: {text!r}")
    return i, n


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="アイコン・カーソルの参照先の検査。引数なしは全部を 1 本で流す")
    ap.add_argument("src", nargs="?", default=SRC, help="src のディレクトリ")
    ap.add_argument("--shard", type=parse_shard, metavar="i/n",
                    help="dat の名前（対象）を名前順に並べて連続で n 個に割り、i 番目（1 から）の物だけ検査する（連続で割る式は render_parallel.py の --shard と同じ）。--only に提供用の物（" + SHARE_SUFFIX + "）を渡すと、元の物の単位になる。"
                         "全体にまたがる検査は見ない（--cross）")
    ap.add_argument("--only", nargs="+", metavar="名前", help="dat の名前（対象）か物の名前で、検査する物を絞る（--shard との共通部分）")
    ap.add_argument("--cross", action="store_true",
                    help="全体にまたがる検査（アイコンの背景色の組・同じ絵のアイコン・dat に無い物の控えの行・飛ばした物の数）も見る。"
                         "--shard・--only が無ければ、これだけを見る。分けた流しは全体の検査を見ないので、全部をそろえるなら --cross を 1 本足す")
    ap.add_argument("--jobs", metavar="N|auto", default="1",
                    help="分けた流し（--shard 1/N … N/N）と --cross を N 本のプロセスで並べ、結果を合わせて 1 本で流したのと同じ出力にする（#1078）。"
                         "既定の 1 は 1 本で流す。auto は CI なら CPU の数、手元なら CPU の半分（上限 6。環境変数 CHECK_JOBS で決める）")
    ap.add_argument("--fresh", nargs="+", metavar="シート",
                    help="ほかの検査はせず、このシートが icons.py を流した後の物かだけを見る。違えば STALE の行とその理由を出して終了コード 1（#951）")
    args = ap.parse_args()
    if args.fresh:
        stale, errors = check_fresh(args.src, args.fresh)
        for sheet in sorted(stale):
            print(f"STALE\t{sheet}")
        for e in errors:
            print(e)
        sys.exit(1 if errors else 0)
    try:
        jobs = auto_jobs() if args.jobs == "auto" else int(args.jobs)
    except ValueError:
        ap.error(f"--jobs は 1 以上の整数か auto: {args.jobs!r}")
    if jobs < 1:
        ap.error(f"--jobs は 1 以上の整数か auto: {args.jobs!r}")
    if jobs > 1 and (args.shard or args.only or args.cross):
        ap.error("--jobs は、--shard・--only・--cross と一緒に使えない（--jobs が自分で分ける）")
    sys.exit(main_parallel(args.src, jobs) if jobs > 1 else main(args.src, shard=args.shard, only=args.only, cross=args.cross))
