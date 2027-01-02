"""AMI の dat を書き出す（Blender は使わない。アドオンのディレクトリで `python -X utf8 blender/ami_dat.py`）。

値（速度・費用・維持費・登場年）は VALUES が持つ。README の「今の決まりごと」と同じにする。
旧描画位置（SIS に合う。#26）の線路は catalog.OLD_TRACKS。名前（ami_rail_<種類>_old…・ami_wall_rail_old_…）と絵のシートが違うだけで、dat の並び・値は新と同じ。
まだ絵を作っていない way は BUILT に入れない（dat も pak も作らない）。シートの行の並びは
    夏の絵 4 行（奥の絵）→ 雪の絵 4 行
で、無壁の線路の並び。カーブは斜めの絵（DIAG_CURVES）を指す。
高架の版（ami_rail_ballast_elev_<版>）は基盤の版と同じ並びで system_type=1。橋脚の way は雪の絵も同じセルで、単柱（ami_pier_rail）は行 0〜3 だけ、
門型（ami_pier_rail_gate）は行 0〜3 が奥の絵、行 4〜7 が手前の絵（PIER_FRONT_ROW）。

基盤の版の way（ami_rail_ballast_base_<版>）は通常の版と同じ並びで、近い斜めの絵を持たない（本体が分け合うタイルに 2 本の way を置き、
奥の線と手前の線を別の版にできる。docs/reference/way-addon.md の 6 章）。壁の way-object（ami_wall_rail_<版>）のシートは
    奥の絵 4 行（backimage）→ 手前の絵 4 行（frontimage）
で、セルの位置は way と同じ。雪の絵は無い（way-object に雪のキーが無い）。ami_wall_rail_twin は近い斜めの分け合うタイル用で、
back と front のシートの斜めのセルを指す（docs/objects/rail.md の「壁の敷き方」）。

架線つきの壁の way-object（ami_wall_rail_<版>_catenary）は壁と同じ並びで、own_waytype=electrified_track（電化）。
ami_wall_rail_twin_catenary は近い斜めの分け合うタイル用で、斜めの梁を短くした back と front の架線つきのシート
（ami_wall_rail_twin_catenary_<back|front>）の斜めのセルを指す（docs/objects/rail.md の「架線の作り」）。

橋（BRIDGES）とトンネル（TUNNELS）は blender-poc の橋・トンネルと同じシートの並びで、手前の絵は無い（壁は way-object。下路トラスの鉄橋だけは手前の主構の絵を持つ）。
makeobj は橋の手前のキーが無いと警告するので、手前のキーは全部、空のセル（BRIDGE_EMPTY_CELL）を指す（docs/objects/rail.md の「橋とトンネルの作り」）。

way・基盤・高架・橋・トンネルの名前は、軌道の種類の表（blender/catalog.py）から展開する。
"""
import os
import re
import sys

import catalog
import apron_marking_cells  # 駐機場の地面の表示（#2007）のシートの並び
import landmark_names
import src_lock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender"))
import check_lib  # noqa: E402  dat の読み方（車庫の床の way の dat を引く。#1138）
import donor_dat  # noqa: E402  分岐の追加画像の提供用の dat と物の名前
import platform_layout  # noqa: E402  プラットホーム（#691）の配置と、手前の絵にする配置。描く側（sheetlib の rail_platform.py）も同じ定義を読む
import marking_kinds  # noqa: E402  路面表示の種類ごとの表（絵のあるセル・雪の絵）。描く側（sheetlib の marking.py）も同じ表を読む（#352）
import sheet_rows  # noqa: E402  行の並び（雪の絵・手前の絵の行のずらし）・セルの位置と offset。シートを描く側（sheetlib）も同じ定義を読む（#302）
import sheet_settings  # noqa: E402  pak の大きさ（SHEET_PAK_SIZE。既定は pak128）

# dat の位置合わせ（セルの左上からタイルの左上までの画素。pak128 は -64,-32）。pak の大きさに比例する（sheetlib の GROUND_CY・ROAD_CY と対応）
OFFSET = f"{-64 * sheet_settings.SCALE},{-32 * sheet_settings.SCALE}"
# pak128 以外の大きさは src<大きさ>/ に書く（pak128 の src/ と混ぜない）。AMI は pak128 専用（ADR 0067）だが、256 の倍率は pak256 が使うので消さない:
# pak256 の tools/ami_way.py が SHEET_PAK_SIZE=256 でこのモジュールの dat の文の関数を呼ぶ（tests/test_pak256_hooks.py）
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src" + sheet_settings.SUFFIX)
NL = chr(10)
# 雪の絵の行のずらしは tools/blender/sheet_rows.py の定義を、物ごとに引く（way は way_snow_rows、運河は canal_snow_rows、歩道は SIDEWALK_SNOW_ROWS。景観の運河は手前の絵を持つので 8 行）

IMAGES = (  # (キー, 添字, 行, 列)。セル配置は iss・blender-poc の線路と同じ。[0] の夏の絵。雪の絵（[1]）は行を sheet_rows.way_snow_rows だけ下げる
    ("image", "[ns]", 0, 2), ("image", "[ew]", 0, 3), ("image", "[s]", 0, 5), ("image", "[w]", 0, 6),
    ("image", "[n]", 0, 7), ("image", "[e]", 0, 8), ("image", "[-]", 0, 9), ("imageup", "[12]", 1, 0),
    ("imageup", "[9]", 1, 1), ("imageup", "[3]", 1, 2), ("imageup", "[6]", 1, 3), ("imageup2", "[12]", 1, 5),
    ("imageup2", "[9]", 1, 6), ("imageup2", "[3]", 1, 7), ("imageup2", "[6]", 1, 8), ("diagonal", "[sw]", 2, 0),
    ("diagonal", "[nw]", 2, 1), ("diagonal", "[ne]", 2, 2), ("diagonal", "[se]", 2, 3),
    ("diagonal", "[close1]", 2, 4), ("diagonal", "[close2]", 2, 9), ("image", "[sw]", 2, 5), ("image", "[nw]", 2, 6),
    ("image", "[ne]", 2, 7), ("image", "[se]", 2, 8), ("image", "[nse]", 3, 5), ("image", "[new]", 3, 6),
    ("image", "[nsw]", 3, 7), ("image", "[sew]", 3, 8), ("image", "[nsew]", 3, 9), ("image", "[nse1]", 2, 10),
    ("image", "[new1]", 2, 11), ("image", "[nsw1]", 2, 12), ("image", "[sew1]", 2, 13), ("image", "[nsew1]", 2, 14),
    ("image", "[nse2]", 3, 10), ("image", "[new2]", 3, 11), ("image", "[nsw2]", 3, 12), ("image", "[sew2]", 3, 13),
    ("image", "[nsew2]", 3, 14),
)

# 分岐の追加画像（ex 画像。本体の絵の番号 26〜35。docs/reference/way-switch-images.md の 9.4）: makeobj の dat のキーが無いので、
# 26〜35 番に入れる絵を 1・2 の 10 枚のキー（16〜25 番）に割り当てた提供用の物（名前 + donor_dat.DONOR_SUFFIX）を EX_DONORS_DAT に書き、
# build.py が別の pak に作って、ex_graft.py で対象の物の画像リストの末尾へ写す。添字 → (行, 列)。並びは 26〜30 が「1」、31〜35 が「2」の枠:
#   [nse1]〜[sew1]: Y字分岐（26〜29。根元が東・北・西・南）。シートの行 0 の列 10〜13（sheetlib の ex_switches）
#   [nse2]〜[sew2]: 三方分岐（31〜34。十字のタイルに出る。根元が東・北・西・南）。行 1 の列 10〜13
#   [nsew1]・[nsew2]: 30・35 番。自動では使われないので、通常の十字のセル（その形の標準の絵。#57）
EX_CELLS = {"[nse1]": (0, 10), "[new1]": (0, 11), "[nsw1]": (0, 12), "[sew1]": (0, 13), "[nsew1]": (3, 9),
            "[nse2]": (1, 10), "[new2]": (1, 11), "[nsw2]": (1, 12), "[sew2]": (1, 13), "[nsew2]": (3, 9)}
EX_DONORS_DAT = donor_dat.DONOR_DAT  # src/ の中。build.py の pak（ami_*.dat）には入らない
DONOR_SUFFIX = donor_dat.DONOR_SUFFIX
# 分岐の絵（switch 画像）の添字。dat の image[<添字>] の 1・2 の 10 枚。線路・道路（#46）・路面軌道（#23）の way の dat に書く（NO_SWITCH の物を除く）
SWITCH_IDX = {f"[{_s}{_n}]" for _s in ("nse", "new", "nsw", "sew", "nsew") for _n in (1, 2)}
# (速度 km/h, 費用, 維持費, 登場年)。費用・維持費は pak128 の way と同じ単位（1/100 cr）。費用は、線路が pak128 の約 0.3〜0.7 倍、道路が約 0.15〜0.6 倍で、路面軌道・運河も pak128 より安い。線路は iss の線路（120 で 50000・1000）より安い。値は #369 で確定（2026-12-03）
VALUES = {
    "ami_tram": dict(waytype="tram_track", speed=80, cost=10000, maintenance=200, intro_year=1900),
    "ami_tram_stone": dict(waytype="tram_track", speed=40, cost=8000, maintenance=160, intro_year=1900),
    "ami_rail_ballast": dict(waytype="track", speed=160, cost=15000, maintenance=300, intro_year=1900),
    # 1 マス複線（#1103）。在来線の線路 2 本ぶんなので、費用・維持費は在来線の 2 倍。速さ・登場年は在来線と同じ
    catalog.RAIL_DOUBLE: dict(waytype="track", speed=160, cost=30000, maintenance=600, intro_year=1900),
    "ami_rail_concrete": dict(waytype="track", speed=240, cost=30000, maintenance=600, intro_year=1960),
    "ami_rail_ladder": dict(waytype="track", speed=360, cost=35000, maintenance=700, intro_year=1990),
    "ami_rail_slab": dict(waytype="track", speed=480, cost=40000, maintenance=800, intro_year=2000),
    "ami_rail_wood": dict(waytype="track", speed=120, cost=12000, maintenance=240, intro_year=1900),  # 木まくらぎ（#476）
    "ami_road_local": dict(waytype="road", speed=40, cost=5000, maintenance=100, intro_year=1900),
    # 細い田舎道（#1331）: 生活道路（40）より遅く安い。舗装の里道と土の道
    "ami_road_narrow_paved": dict(waytype="road", speed=30, cost=3000, maintenance=60, intro_year=1900),
    "ami_road_narrow_dirt": dict(waytype="road", speed=20, cost=1500, maintenance=30, intro_year=1900),
    # 造成中の道路（#2141）: 完成した道を上に引いて敷き替える路盤。値は土の道と同じ
    catalog.ROAD_CONSTRUCTION: dict(waytype="road", speed=20, cost=1500, maintenance=30, intro_year=1900),
    "ami_road_general": dict(waytype="road", speed=120, cost=8000, maintenance=200, intro_year=1930),
    "ami_road_trunk": dict(waytype="road", speed=240, cost=14000, maintenance=350, intro_year=1960),  # 値は確定（#257。2026-11-24、ユーザーの判断）
    "ami_road_expressway": dict(waytype="road", speed=360, cost=20000, maintenance=500, intro_year=1990),
    # 跨座式モノレール（#113）。値は #110 の一覧（在来線の高架と同じ費用・維持費。速さは pak128 のモノレールの車両の最高 150）
    "ami_monorail_straddle": dict(waytype="monorail_track", speed=150, cost=30000, maintenance=600, intro_year=1900),
    # 運河（#114）。値は #110 の一覧（速さは pak128 の船の最高 53 km/h が走れる値）
    "ami_canal": dict(waytype="water", speed=60, cost=25000, maintenance=500, intro_year=1900),
    # 細い用水路（#1802）。値は歩道の way と同じ考え方。速さは暗渠の踏切を分けるための値（catalog.DITCH_SPEED）
    catalog.DITCH: dict(waytype="water", speed=catalog.DITCH_SPEED, cost=1000, maintenance=20, intro_year=1900),
    "ami_canal_scenic": dict(waytype="water", speed=60, cost=25000, maintenance=500, intro_year=1900),  # 景観の運河（#161）。実用と同じ値
    # 谷川（#1512）。景観の運河より岩の分だけ高い。速さ 20 は、谷川を船の近道にしない値
    **{_n: dict(waytype="water", speed=20, cost=40000, maintenance=500, intro_year=1900) for _n in catalog.RAVINES},
    # 懸垂式モノレール（#116）。値は #110 の一覧（跨座式と同じ）。地上の 3 版の値（下で版ごとに写す）
    "ami_monorail_suspended": dict(waytype="monorail_track", speed=150, cost=30000, maintenance=600, intro_year=1900),
    # 狭軌（#370）。速さは iss の iss_wng_0030・iss_wng_0060 と同じ。費用・維持費は速さの順が線路・路面軌道とそろう値（#369。iss はどちらも 15000・300）
    catalog.NARROW_WOOD: dict(waytype="narrowgauge_track", speed=30, cost=8000, maintenance=160, intro_year=1900),
    catalog.NARROW_BALLAST: dict(waytype="narrowgauge_track", speed=60, cost=10000, maintenance=200, intro_year=1900),
    # FFU（#477。地下の way）。速さは iss の iss_wtu_0360_ffu と同じ
    catalog.FFU: dict(waytype="track", speed=360, cost=35000, maintenance=700, intro_year=1990),
}
VALUES[catalog.RAIL_BALLAST_YARD] = dict(VALUES[catalog.RAIL_BALLAST.way])  # 床が砕石の線路（#2128）: 見た目だけで、値は在来線と同じ
# 造成中の線路（#2142）: 速さは敷き替えるどの線路よりも遅くする。費用・維持費は木まくらぎの線路の半分
VALUES[catalog.RAIL_CONSTRUCTION] = dict(waytype="track", speed=20, cost=6000, maintenance=120, intro_year=1900)
# 地下の道路（#478）: 値は元の道路と同じ
VALUES.update({_w: dict(VALUES[_r.way]) for _w, _r in catalog.UNDERGROUND_ROADS.items()})
VALUES.update({_w: dict(VALUES[_r.way]) for _w, _r in catalog.LANE_ROADS.items()})  # 見た目だけ 1 車線（#802）: 元の高速道路と同じ値
# リニア（#371）。値はユーザーの判断 75（案 a）: 速さは iss と同じ 1200 km/h、費用・維持費は高速線（40000・800）の 1.5 倍（iss の 500000・10000 は
# AMI の値から離れすぎるので寄せた）。超電導・常電導・チューブ式で同じ。版・高架は下で写す
MAGLEV_VALUES = dict(waytype="maglev_track", speed=1200, cost=60000, maintenance=1200, intro_year=1900)
for _n in (*catalog.MAGLEV_GUIDEWAYS, *catalog.MAGLEV_BEAMS, *catalog.MAGLEV_TUBES):
    VALUES[_n] = dict(MAGLEV_VALUES)

# 旧描画位置（#26）の線路の値は新と同じ（速さ・費用・維持費・登場年）。名前が違うだけ
for _t in catalog.OLD_TRACKS:
    VALUES[_t.way] = VALUES[_t.way[:-len(catalog.OLD)]]

# カーブを斜めの絵で表すシート（pak128 標準の線路と同じ。dat の image[sw]・[nw]・[ne]・[se] が diagonal と同じセルを指す。
# シートのカーブのセル（行 2 の列 5〜8）は描かない。render.py の diag_curves と同じにする）
DIAG_CURVES = catalog.DIAG_CURVE_WAYS  # 唯一の定義は catalog.py（addon_config.py の DIAG_CURVE_SHEETS と同じ集まり）
CURVE_TO_DIAG = {"[sw]": (2, 0), "[nw]": (2, 1), "[ne]": (2, 2), "[se]": (2, 3)}

# 手前の絵（frontimage など）を持つ way: シートは 奥の絵 4 行 → 手前の絵 4 行 → 雪の奥の絵 4 行 → 雪の手前の絵 4 行
# （sheetlib の track_sheet の front_row。懸垂式モノレールの柱・梁。#116）。名前の集まり
FRONT_WAYS = catalog.FRONT_WAYS  # 唯一の定義は catalog.py（#242）
FRONT_ROW = sheet_rows.WAY_FRONT_ROW  # render.py の TRACK_PROFILES の front_row と同じ定義
# （手前の絵を持つ way の雪の絵の行のずらし（奥と手前の 8 行の下）は sheet_rows.way_snow_rows(True)）
# 絵を作った way（名前 → シート名）。dat と pak を作る
BUILT = {_n: _n for _n in catalog.BUILT_WAYS}  # 並びの唯一の定義は catalog.py の BUILT_WAYS（#242）
BASE_VARIANTS = catalog.VARIANTS
NO_CLOSE = catalog.NO_CLOSE_WAYS  # 近い斜めの絵を持たない way（唯一の定義は catalog.py）
for _t in catalog.ALL_TRACKS:
    for _v in BASE_VARIANTS:
        # 基盤の版はカーブのセル（行 2 の列 5〜8）を斜めの形で描く（render.py の curve_cells）。斜めのセルとは基盤の削り方だけが違う:
        # 斜めのセルは近い斜めの分け合うタイルのために、壁の無い側を 2 本の真ん中で削る。カーブ（斜めが続かない曲がり）は削らない
        _n = _t.base(_v)
        VALUES[_n] = VALUES[_t.way]
# 路面軌道（#23）。通常の版だけ（並びは catalog.BUILT_WAYS。線路の通常の版と同じで、近い斜め・分岐の絵を持つ）。カーブはカーブのセル（曲線。DIAG_CURVES に入れない）
# 道路の地上の基盤の版（#22。2026-11-19 にユーザーが確定）: 線路の基盤の版と同じく近い斜めの絵を持たず、カーブはカーブのセル（斜めの形）。
# 値は通常の版と同じ（docs/objects/road.md の「道路の壁・高架・橋脚・橋・トンネルの作り」）
for _r in catalog.ROADS:
    for _v in _r.variants:
        _n = _r.base(_v)
        VALUES[_n] = VALUES[_r.way]

# ---------------------------------------------------------------- 高架の 4 版（#18）
# 基盤の版と同じ並び（近い斜めの絵を持たない）で、system_type=1。iss と同じく地上の 2 倍の費用・維持費（速さは地上と同じ）
ELEV_COST_K = 2
for _t in catalog.ALL_TRACKS:
    for _v in BASE_VARIANTS:
        _n = _t.elev(_v)
        VALUES[_n] = dict(VALUES[_t.way], cost=VALUES[_t.way]["cost"] * ELEV_COST_K,
                          maintenance=VALUES[_t.way]["maintenance"] * ELEV_COST_K)
# 道路の高架の 4 版（#22）: 線路の高架と同じく、近い斜めの絵を持たない（分け合うタイルに way が 2 本置かれ、奥の線と手前の線を別の版にできる）。
# カーブはカーブのセル（斜めの形で、壁の無い側をタイルの端まで。render.py の curve_cells）。値の倍率も線路と同じ
for _r in catalog.ROADS:
    for _v in _r.variants:
        _n = _r.elev(_v)
        VALUES[_n] = dict(VALUES[_r.way], cost=VALUES[_r.way]["cost"] * ELEV_COST_K,
                          maintenance=VALUES[_r.way]["maintenance"] * ELEV_COST_K)

# 造成中の高架（#2154）: 値は地上の造成中の way に、高架の倍率を掛ける
for _n, _g in ((catalog.ROAD_CONSTRUCTION_ELEV, catalog.ROAD_CONSTRUCTION), (catalog.RAIL_CONSTRUCTION_ELEV, catalog.RAIL_CONSTRUCTION)):
    VALUES[_n] = dict(VALUES[_g], cost=VALUES[_g]["cost"] * ELEV_COST_K, maintenance=VALUES[_g]["maintenance"] * ELEV_COST_K)

# ---------------------------------------------------------------- 跨座式モノレール（#113）
# 物の並びは iss の跨座式に合わせる（2026-11-21、ユーザーの決定）: 地上・高架の 3 版（front・center・back。system_type=1）・トンネル。
# 近い斜めの絵は持たない（iss の dat にキーが無い）。分岐の絵（1・2）は iss と同じく書く（ゲームは monorail_track の T字にも 1・2 を
# 自動で選んだ。#535。条件は docs/reference/way-switch-images.md の 9.2）。高架の値の倍率は線路と同じ ELEV_COST_K
for _n in catalog.MONORAIL_ELEVS:
    VALUES[_n] = dict(VALUES[catalog.MONORAIL], cost=VALUES[catalog.MONORAIL]["cost"] * ELEV_COST_K,
                      maintenance=VALUES[catalog.MONORAIL]["maintenance"] * ELEV_COST_K)
# 懸垂式モノレール（#116）: 地上・高架とも柱の側で front・center・back の 3 版（iss の懸垂式と同じ）。柱と梁は way の絵に持たせ、
# 手前の側の柱・梁は手前の絵（FRONT_WAYS）。並びは跨座式と同じ（近い斜め無し・分岐の絵あり）。高架の値の倍率は跨座式と同じ
for _v in catalog.MONORAIL_SUSPENDED_VARIANTS:
    for _elev in (False, True):
        _n = catalog.monorail_suspended(_v, _elev)
        _k = ELEV_COST_K if _elev else 1
        _base = VALUES[catalog.MONORAIL_SUSPENDED]
        VALUES[_n] = dict(_base, cost=_base["cost"] * _k, maintenance=_base["maintenance"] * _k)
# リニアの高架（#371）: 地上の 2 倍（ELEV_COST_K。線路・モノレールと同じ）
for _n in (*catalog.MAGLEV_GUIDEWAY_ELEVS, *catalog.MAGLEV_TUBE_ELEVS,
           *(_e for _w in catalog.MAGLEV_BEAMS for _e in catalog.MAGLEV_BEAM_ELEVS[_w])):
    VALUES[_n] = dict(MAGLEV_VALUES, cost=MAGLEV_VALUES["cost"] * ELEV_COST_K, maintenance=MAGLEV_VALUES["maintenance"] * ELEV_COST_K)

# ---------------------------------------------------------------- 運河（#114）
# 地上の版だけ（iss の運河と同じ。2026-11-22、ユーザーの決定）。近い斜めの絵は持つ（壁の無い way と同じ）。分岐の絵（1・2）は持たない
# （運河に分岐の絵は要らない。本体が分岐の絵を選ぶ条件は docs/reference/way-switch-images.md の 9.2）
NO_DIAG = {catalog.CANAL_SCENIC, *catalog.RAVINES}  # 斜めの絵（diagonal[...]）を書かない way。景観の運河（#217）と谷川（#1512）は、斜めを L 字のカーブのジグザグにする（iss と同じ）
NO_SWITCH = {catalog.CANAL, catalog.CANAL_SCENIC, *catalog.RAVINES, *catalog.LANE_ROADS, *catalog.STREETS, catalog.ROAD_CONSTRUCTION, catalog.RAIL_DOUBLE,
             catalog.ROAD_CONSTRUCTION_ELEV, catalog.RAIL_CONSTRUCTION_ELEV}  # 分岐の絵（image[nse1] など）を書かない way（見た目だけ 1 車線の高速道路は #802・#1088、1 マス複線は #1103）

# ---------------------------------------------------------------- 橋脚の way（#18）
# 高架の真下の地面のタイルに敷く。waytype は tram_track（iss と同じ。ユーザーの決定、2026-11-18。docs/objects/rail.md の「高架と橋脚の作り」）。
# 本体は track（system_type=7）として読むので、線路の網とつながり、線路の way-object（壁・架線）も載り、道路に重ねられる。
# 費用・維持費は iss の橋脚と同じ。topspeed は走らせる物ではないので 1
PIER_VALUES = dict(waytype="tram_track", cost=1000, maintenance=100, intro_year=1900, topspeed=1)
PIERS = {catalog.pier_rail(_g, _o): catalog.pier_rail(_g, _o) for _o in (False, True) for _g in (False, True)}  # 単柱と門型（門型は #18 の追加）。旧描画位置（#26）の橋脚も同じ並び
# 道路用の橋脚（#22）: 線路用と同じ waytype（tram_track。2026-11-19 にユーザーが確定）と値。シートの並びは単柱の橋脚と同じ（docs/objects/road.md の「道路の壁・高架・橋脚・橋・トンネルの作り」）
PIERS[catalog.PIER_ROAD] = catalog.PIER_ROAD
# 高架属性の橋脚（#661。判断 421〜423）: 2 層の高架の下の段に敷く。waytype は track で system_type=1（iss の橋脚の高架版と同じ）。値は地上と同じ
PIERS.update({_n: _n for _n in catalog.ELEV_PIERS})
# 手前の絵（frontimage）を持つ橋脚: 名前 → 手前の絵の行のずらし。シートを描く側の tools/blender/sheetlib/sheetlib.py の
# PIER_GATE_FRONT_ROW（tools/blender/sheet_rows.py）を引く。門型は柱・梁を手前の絵に描く
PIER_FRONT_ROW = {catalog.pier_rail(True, _o): sheet_rows.PIER_GATE_FRONT_ROW for _o in (False, True)}
# 橋脚のシートにあるセル（render の pier_sheet）。分岐の絵（switch 画像）は T字・十字と同じ柱
PIER_SWITCH = {"[nse1]": "[nse]", "[nse2]": "[nse]", "[new1]": "[new]", "[new2]": "[new]", "[nsw1]": "[nsw]", "[nsw2]": "[nsw]",
               "[sew1]": "[sew]", "[sew2]": "[sew]", "[nsew1]": "[nsew]", "[nsew2]": "[nsew]"}

# ---------------------------------------------------------------- 壁の way-object（線路用、壁だけ。架線つきは下の CATENARY）
# topspeed は架線でない way-object では列車の速さを縛らない（本体は電化した編成にだけ
# max_wayobj_speed を当てる。vehicle/simvehicle.cc）。同じ waytype の way-object は、遅い物を速い物で置き換える（Ctrl なし。
# obj/wayobj.cc の extend_wayobj）ので、twin だけ 1 速くして、back・front を敷き直しても twin が残るようにする
WALL_VALUES = dict(cost=3000, maintenance=60, intro_year=1900, topspeed=1000)
WALL_TWIN_TOPSPEED = WALL_VALUES["topspeed"] + 1
# center は側壁が無く、行き止まりの端の壁だけ（ほかのキーの絵は空。架線つきの版で center も要るので 4 版にそろえる）
WALLS = {catalog.wall_rail(_v, _o): catalog.wall_rail(_v, _o) for _o in (False, True) for _v in BASE_VARIANTS}  # 新と旧（#26）
WALL_FRONT_ROW = sheet_rows.WALL_FRONT_ROW  # 壁のシートの手前の絵の行（sheetlib も同じ定義）
WAYOBJ_KEYS = {"image": "image", "imageup": "imageup", "imageup2": "imageup2", "diagonal": "diagonal"}  # way のキー → way-object の back/front の後ろ
# 近い斜めの分け合うタイル用: 斜めの向きごとに、タイルの角の側の壁を持つ版のシート（back は nw・sw、front は ne・se。docs/objects/rail.md の「壁の敷き方」）
# 壁だけの twin のアイコン・カーソルのセル（back の版のシートの、どの dat も指さないセル。icons.py が書く。#25）
TWIN_ICON_CELLS = ("0.4", "1.4")
TWIN_FROM = {"[nw]": "ami_wall_rail_back", "[sw]": "ami_wall_rail_back", "[ne]": "ami_wall_rail_front", "[se]": "ami_wall_rail_front"}

# ---------------------------------------------------------------- 道路の壁の way-object（#22）
# waytype=road・own_waytype=road。値は線路の壁と同じ。版は single・back・center・front（center は線路の center と同じく、側壁が無く
# 行き止まりの端の壁だけ）。シートの並びは線路の壁と同じ。
# 近い斜めの分け合うタイル用の ami_wall_road_twin（名前は 2026-11-19 にユーザーが確定）は、線路の twin と同じ作りで、back・front の斜めのセルを指す
ROAD_WALLS = {f"ami_wall_road_{_v}": f"ami_wall_road_{_v}" for _v in catalog.ROAD_WALL_VARIANTS}
ROAD_WALLS.update({_n: _n for _n in catalog.ROAD_WALL_CURVED})  # カーブの形ごとの single の壁（#260）
ROAD_WALLS.update({_n: _n for _n in catalog.LANE_WALLS})  # 見た目だけ 1 車線の道路の壁（#1089）
# 山道のガードレールと落石防護柵（#1511）: 種類（奥と手前の柵の組）→ (dat の説明に使う呼び名, 値)。速さは道路の壁と同じ（重ねても先に置いた方が残る）。
# ガードレールは壁と同じ値、落石防護柵は背が高く基礎もあるので費用 2 倍・維持費 1.5 倍、組み合わせは 2 つの和
ROAD_GUARD_VALUES = {("guard",): ("道路のガードレール", WALL_VALUES), ("rock",): ("道路の落石防護柵", dict(WALL_VALUES, cost=6000, maintenance=90)),
                     ("guard", "rock"): ("道路の落石防護柵とガードレール", dict(WALL_VALUES, cost=9000, maintenance=150))}
ROAD_GUARDS = {_n: ROAD_GUARD_VALUES[tuple(sorted({_k for _k in (_b, _f) if _k}))] for _n, (_b, _f, _s) in catalog.ROAD_GUARDS.items()}
# 商店街のすずらん灯（#2199）: 灯柱 2 本ぶんの費用と維持費。速さは壁と同じ（後で商店街の門が置き換えられるよう、壁より上にしない）
SUZURAN_VALUES = dict(WALL_VALUES, cost=2000, maintenance=40, intro_year=1924)
# 商店街の入口の門（#2200）: 速さはすずらん灯より 1 上（灯の上に置くと置き換わり、後から灯を引いても門が残る）
GATE_VALUES = dict(WALL_VALUES, cost=5000, maintenance=60, intro_year=1935, topspeed=SUZURAN_VALUES["topspeed"] + 1)
ROAD_TWIN_FROM = {k: v.replace("ami_wall_rail_", "ami_wall_road_") for k, v in TWIN_FROM.items()}
# 中央分離帯つきの壁（#118）: 値は #110 で決めた一覧（README の「第 2 弾の物の値」）。速さは壁（1000）・twin（1001）より大きく、壁の上に
# 重ねると分離帯つきに置き換わる。近い斜めの分け合うタイル用の twin_divider は 1 速くする（壁の twin と同じ理由）。
# twin_divider の絵は、西の線（nw・sw）が back の壁、東の線（ne・se）が front_divider（4 車線の手前の線が東になる）
DIVIDER_VALUES = dict(cost=3000, maintenance=60, intro_year=1900, topspeed=1010)
DIVIDER_TWIN_TOPSPEED = DIVIDER_VALUES["topspeed"] + 1
ROAD_DIVIDERS = {_n: _n for _n in catalog.ROAD_DIVIDERS.values()}
ROAD_DIVIDER_TWIN_FROM = {k: (v if v.endswith("_back") else catalog.ROAD_DIVIDERS["front"]) for k, v in ROAD_TWIN_FROM.items()}
# 中央分離帯の植栽つきの壁（#693）: 分離帯つきの壁の上に重ねると植栽つきに置き換わるよう、速さは分離帯（1010・twin 1011）より大きくする
PLANTER_VALUES = dict(cost=3600, maintenance=70, intro_year=1900, topspeed=1020)
PLANTER_TWIN_TOPSPEED = PLANTER_VALUES["topspeed"] + 1
ROAD_PLANTERS = {_n: _n for _n in catalog.ROAD_PLANTERS.values()}
ROAD_PLANTER_TWIN_FROM = {k: (v if v.endswith("_back") else catalog.ROAD_PLANTERS["front"]) for k, v in ROAD_TWIN_FROM.items()}

# 6 車線の中央分離帯の真ん中に植える way-object（#1091）: 費用・維持費は植栽つきの壁と同じ。速さは植栽つきの壁（1020・twin 1021）より大きくし、
# 生け垣だけの上に生け垣と木を重ねると置き換わる
ROAD_MEDIAN_VALUES = {catalog.ROAD_MEDIAN_PLANTS["hedge"]: dict(PLANTER_VALUES, topspeed=1022),
                      catalog.ROAD_MEDIAN_PLANTS["tree"]: dict(PLANTER_VALUES, topspeed=1023)}
# 中央分離帯の街灯（#1143）: 費用・維持費は元の物に灯柱の分を足す。速さは元の物（と、その twin）より大きくし、街灯を 1 マスおきに置いた後で
# 元の物を端から端まで敷き直しても、街灯が残る。街灯の無い植栽（1020）は、街灯つきの分離帯（1015）の上に重ねると置き換わる
LIGHT_COST, LIGHT_MAINTENANCE = 1000, 20
def _light_values(base, topspeed):
    return dict(base, cost=base["cost"] + LIGHT_COST, maintenance=base["maintenance"] + LIGHT_MAINTENANCE, topspeed=topspeed)
ROAD_LIGHT_VALUES = {f"ami_wall_road_{_v}_{_k}_light": _light_values(_b, _s + (_v == "twin"))
                     for _k, _b, _s in (("divider", DIVIDER_VALUES, 1015), ("planter", PLANTER_VALUES, 1030)) for _v in ("front", "center", "back", "twin")}
ROAD_MEDIAN_VALUES[f"{catalog.ROAD_MEDIAN_PLANTS['hedge']}_light"] = _light_values(PLANTER_VALUES, 1024)

# ---------------------------------------------------------------- 架線つきの壁の way-object（線路用、電化。#17）
# 架線の way-object の topspeed は、電化した編成の速さを縛る（本体の max_wayobj_speed）ので、
# いちばん速い線路（高速線 480 km/h）より大きくする。壁だけの版（1000・twin 1001）より速くして、壁の上に敷くと架線つきに置き換わる
# （逆に、架線つきの上に壁だけの版を敷いても置き換わらない。外してから敷く）。近い斜めの分け合うタイル用の twin は 1 速くする（壁だけの版と同じ理由。
# 壁だけの twin 1001 も置き換える）。twin の絵は、斜めの梁を短くした back・front の版のシート（render.py の TWIN_FROM）
CATENARY_VALUES = dict(cost=4000, maintenance=100, intro_year=1900, topspeed=1100)
CATENARY_TWIN_TOPSPEED = CATENARY_VALUES["topspeed"] + 1
TRUSS_CATENARY_TOPSPEED = CATENARY_VALUES["topspeed"] + 1  # 鉄橋の架線（#1329）。壁の架線の上に敷くと置き換わる
# 壁の無い線路の架線（#1499）の速さ。並びの理由は docs/objects/rail.md の「壁の無い線路の架線」
POLE_CATENARY_TOPSPEED = 1050
POLE_TWIN_CATENARY_TOPSPEED = POLE_CATENARY_TOPSPEED + 1
WIRE_CATENARY_TOPSPEED = 1060
CATENARY = {f"{catalog.wall_rail(_v, _o)}_catenary": f"{catalog.wall_rail(_v, _o)}_catenary" for _o in (False, True) for _v in BASE_VARIANTS}
TWIN_FROM_CATENARY = {k: v.replace("ami_wall_rail_", "ami_wall_rail_twin_catenary_") for k, v in TWIN_FROM.items()}
# 路面軌道の架線（#376）: 費用・維持費は架線つきの壁と同じ。本体は読み込むときに tram_track の way-object を track にする
# （descriptor/reader/way_obj_reader.cc）ので、道具は線路の way-object の一覧に並び、1 タイルの way-object は線路の壁・架線と 1 つを分け合う。
# topspeed は、AMI の線路でいちばん速い 480 より上（電化した編成の速さを縛らない）で、壁（1000）・架線つきの壁（1100）より下
# （壁・架線は敷けば置き換わり、本体が古い保存データ用に選ぶ既定の架線（いちばん速い物）を変えない）
TRAM_CATENARY_VALUES = dict(CATENARY_VALUES, topspeed=500)

# ---------------------------------------------------------------- 分岐の追加画像を継ぎ足す物（#57）
# 線路（線路・基盤・高架の版）・路面軌道・道路（通常・基盤・高架の版）の way: 本体（OTRP v64）は waytype を問わず Y字分岐・三方分岐で ex 画像を
# 自動で選ぶ（9.4。weg_t::calc_image）が、AMI が ex 画像を作るのは track_wt（tram を含む）と road_wt の way だけ（道路は #210 でゲームで確かめた）。モノレール・運河は入れない
EX_WAYS = [_n for _n in BUILT if VALUES[_n]["waytype"] in ("track", "tram_track", "road") and _n not in NO_SWITCH]  # 見た目だけ 1 車線（#802）と 1 マス複線（#1103）は分岐の絵を持たない
# 架線つきの壁の way-object（twin を除く）: トロリ線を Y字・三方分岐の走行面に合わせた絵を持つ（壁だけの版は絵が T字・十字と同じなので持たない）。
# 本体（obj/wayobj.cc）は、way-object の 26 番の絵があると、隣のタイルの way-object の向きから way と同じ条件で ex 画像を選ぶ。
# 分岐の絵（16 番）が無いとその処理に入らない。1・2 の 10 枚は、線を分岐の経路にだけ張ったセルを指す（#1565）
# トンネルの内壁の way-object（#688）: 名前 → (道路か, 架線つきか, 旧描画位置か)。値は地上の壁・架線つきの壁と同じ。壁は奥の絵だけで、近い斜めの twin は無い
TUNNEL_WALLS = {}
for _k in catalog.TUNNEL_WALL_KINDS:
    for _s in (None, "arc", "ell"):
        TUNNEL_WALLS[catalog.tunnel_wall_road(_k, _s)] = (True, False, False)
    for _o in (False, True):
        for _c in (False, True):
            TUNNEL_WALLS[catalog.tunnel_wall_rail(_k, _o, _c)] = (False, _c, _o)
EX_WAYOBJS = [n for n, (_r, c, _o) in TUNNEL_WALLS.items() if c] + list(CATENARY) + [*catalog.POLE_CATENARY.values(), *catalog.WOODPOLE_CATENARY.values(), *catalog.GATE_CATENARY.values(), catalog.WIRE_CATENARY, catalog.TRAM_CATENARY]  # 路面軌道の架線（#376）も、路面軌道の Y字・三方分岐の走行面に合わせた線を持つ


# ---------------------------------------------------------------- 橋とトンネル（#19）
# 橋は欄干を描かず、壁・架線は地上と同じ way-object を重ねる（ADR 0003）。費用・維持費は地上の BRIDGE_COST_K（高架と同じ）・TUNNEL_COST_K 倍、
# 速さは地上と同じ（docs/objects/rail.md の「橋とトンネルの作り」）。橋の pillar_distance は iss の橋と同じ 1（全部のタイルに橋脚）。
# 橋のシートの並び（render.py の rail_ballast_bridge。blender-poc の橋と同じセル）: 行 0 の列 2・3 が平らな橋（NS・EW）、
# 行 1 が端の坂（列 0〜3 が 1 段、5〜8 が 2 段。並びは way の imageup と同じ 12・9・3・6）、行 2 の列 0・1 が橋脚（南北の橋・東西の橋）、
# 行 3 が坂から始まる端（列 0〜3 が 1 段、5〜8 が 2 段。並びは n・s・e・w）。雪の絵は BRIDGE_SNOW_ROWS 下（橋脚は夏と同じセル）。
# Ramp[N] は北が高い坂の絵、Start[N] は南が高い坂のタイルで使われる（docs/reference/way-addon.md の 5 章）
BRIDGE_COST_K = 2
TRUSS_PILLAR_DISTANCE, TRUSS_FRONT_ROW = 4, 8  # 下路トラスの鉄橋の橋脚の間隔（マス）と、手前の絵の行のずれ（#1329）
TUNNEL_COST_K = 4
BRIDGE_SNOW_ROWS = sheet_rows.BRIDGE_SNOW_ROWS
BRIDGE_RAMPS = (("n", 0), ("w", 1), ("s", 2), ("e", 3))  # Ramp の向き → 列（2 段は +5）
BRIDGE_STARTS = (("n", 0), ("s", 1), ("e", 2), ("w", 3))  # Start の向き → 列（2 段は +5）
# makeobj が読む橋の手前の絵のキー（bridge_writer.cc の並び）と、それが指す空のセル（行 0 の列 9。シートの描かない所）
BRIDGE_FRONT_KEYS = (("image", "ns ew".split()), ("start", "nsew"), ("ramp", "nsew"), ("pillar", "sw"),
                     ("image2", "ns ew".split()), ("start2", "nsew"), ("ramp2", "nsew"), ("pillar2", "sw"))
BRIDGE_EMPTY_CELL = "0.9"
BRIDGES = {_t.bridge: (_t.way, _t.bridge) for _t in catalog.ALL_TRACKS}  # 名前 → (地上の way, シート)
BRIDGES.update({_r.bridge: (_r.way, _r.bridge) for _r in catalog.ROADS})  # 道路の橋（#22）。シートの並びは線路の橋と同じ
# トンネルのシートの並び（sheetlib の tunnel_sheet）: 行 0 が奥の絵、行 1 が手前の絵（車両に覆いかぶさる躯体）、行 2・3 が雪。列 2〜5 が n・s・e・w。
# image[N] は北が高い坂のタイル。トンネルの中の way は地上の通常の版（way=）
TUNNEL_DIRS = (("n", 2), ("s", 3), ("e", 4), ("w", 5))
# 隣どうしに並べた坑口がつながる絵（#1102。catalog.BROAD_TUNNELS）: キーの添字 → シートの行のずらし。l・r は片側だけ、m は両側に坑口がある。
# makeobj は 4 組がそろっていないと読まない（descriptor/writer/tunnel_writer.cc）
TUNNEL_BROAD_ROWS = tuple(sheet_rows.TUNNEL_BROAD_ROWS.items())  # (添字, シートの先頭の行)
TUNNELS = {_t.tunnel: (_t.way, _t.tunnel) for _t in catalog.ALL_TRACKS}  # 名前 → (中の way, シート)
TUNNELS.update({_r.tunnel: (_r.way, _r.tunnel) for _r in catalog.ROADS})  # 道路のトンネル（#22）。シートの並びは線路のトンネルと同じ
TUNNELS[catalog.MONORAIL_TUNNEL] = (catalog.MONORAIL, catalog.MONORAIL_TUNNEL)  # 跨座式モノレールのトンネル（#113）。中の way は地上の版
TUNNELS.update({_n: (_w, _n) for _n, _w in catalog.MAGLEV_TUNNELS.items()})  # リニアのトンネル（#371）。中の way は地上の way（超電導・チューブ式は center の版）
# 狭軌のトンネル（#370）: 60 の版だけ（iss の iss_tn_0060 と同じ。費用・維持費も TUNNEL_COST_K 倍）
TUNNELS[catalog.NARROW_TUNNEL] = (catalog.NARROW_BALLAST, catalog.NARROW_TUNNEL)
TUNNELS.update({_n: (_w, _n) for _w, _n in catalog.UNDERGROUND_WAYS.items()})  # 地下の way（#477）のトンネル。中の way はその way


def _head(comment, obj, name, intro_year, before=(), after=(), intro_month=1):
    """dat の頭の行（どの dat も共通の並び）: 注記・obj・name・copyright → before → 登場年・退役年 → after。
    before は登場年の前に置くキー（building の type・waytype など）、after は退役年の後のキー（waytype・値・icon・cursor など）。
    before・after に分けるのは、dat のキーの並びを前と変えないため（並びが変わると、比べで差分が出る）"""
    return [
        comment,
        f"obj={obj}",
        f"name={landmark_names.new_name(name)}",  # 名所の建物は群の語を付けた名前（#1823）。シートの名前は name のまま
        "copyright=AMI (CC BY 4.0)",
        *before,
        f"intro_year={intro_year}",
        f"intro_month={intro_month}",
        "retire_year=2999",
        "retire_month=1",
        *after,
    ]


def _way_values(v, cost_k=1, topspeed=None):
    """waytype・費用・維持費・最高速度の 4 行。cost_k は費用・維持費の倍率。
    最高速度は、v が "topspeed" を持つ表（PIER_VALUES など）ならそれ、VALUES の値（"speed" が最高速度）なら topspeed=v["speed"] を渡す"""
    return [f"waytype={v['waytype']}", f"cost={v['cost'] * cost_k}", f"maintenance={v['maintenance'] * cost_k}",
            f"topspeed={v['topspeed'] if topspeed is None else topspeed}"]


def _head_base(name, kind, obj, base, cost_k):
    """地上の way（base）の値から作る頭の行（橋・トンネル）。最高速度は地上と同じ"""
    v = VALUES[base]
    return _head(f"# AMI: {name}（CC BY 4.0）。{v['speed']} km/h の{kind}。シートは blender/render.py が描く", obj, name, v["intro_year"],
                 after=_way_values(v, cost_k, topspeed=v["speed"]))


def _cell(cell):
    """(行, 列) を dat のセルの指定（"行.列"）にする"""
    return f"{cell[0]}.{cell[1]}"


def _wayobj_head(comment, name, v, waytype, own_waytype, sheet, topspeed=None, icon="0.0", cursor="0.1"):
    """way-object の dat の頭の行。v は cost・maintenance・intro_year・topspeed を持つ値の表（topspeed を渡せばそれを使う）。
    icon・cursor は sheet の中のセル"""
    return _head(comment, "way-object", name, v["intro_year"],
                 after=[f"waytype={waytype}", f"own_waytype={own_waytype}", f"cost={v['cost']}", f"maintenance={v['maintenance']}",
                        f"topspeed={v['topspeed'] if topspeed is None else topspeed}",
                        f"icon=> {sheet}.{icon}", f"cursor={sheet}.{cursor},{OFFSET}"])


def _wayobj_images():
    """IMAGES のうち way-object が持つキーの物（way-object に無いキーと、近い斜め（close）を除く）"""
    return [(key, idx, row, col) for key, idx, row, col in IMAGES if key in WAYOBJ_KEYS and not idx.startswith("[close")]


def _back_front(key, idx, sheet, row, col):
    """way-object の 1 つのキーの 2 行: 奥の絵（back）と、WALL_FRONT_ROW 下の手前の絵（front）"""
    return [f"{side}{WAYOBJ_KEYS[key]}{idx}={sheet}.{row + dr}.{col},{OFFSET}" for side, dr in (("back", 0), ("front", WALL_FRONT_ROW))]


def bridge_dat_text(name, base, sheet):
    out = _head_base(name, "橋（欄干なし。壁は way-object を重ねる）", "bridge", base, BRIDGE_COST_K)
    out += ["pillar_distance=1", f"icon=> {sheet}.0.0", f"cursor={sheet}.0.1,{OFFSET}"]
    for season in (0, 1):
        dr = season * BRIDGE_SNOW_ROWS
        out += [f"backimage[ns][{season}]={sheet}.{dr}.2,{OFFSET}", f"backimage[ew][{season}]={sheet}.{dr}.3,{OFFSET}"]
        for pre, dc in (("", 0), ("2", 5)):
            out += [f"backramp{pre}[{d}][{season}]={sheet}.{1 + dr}.{c + dc},{OFFSET}" for d, c in BRIDGE_RAMPS]
            out += [f"backstart{pre}[{d}][{season}]={sheet}.{3 + dr}.{c + dc},{OFFSET}" for d, c in BRIDGE_STARTS]
        out += [f"backpillar[s][{season}]={sheet}.2.0,{OFFSET}", f"backpillar[w][{season}]={sheet}.2.1,{OFFSET}"]
        # 手前の絵は無いが、makeobj は front のキーが無いと全部の向きで警告を出す（descriptor/writer/bridge_writer.cc）。空のセルを指す
        for key, dirs in BRIDGE_FRONT_KEYS:
            out += [f"front{key}[{d}][{season}]={sheet}.{BRIDGE_EMPTY_CELL},{OFFSET}" for d in dirs]
    return NL.join(out) + NL


def truss_bridge_dat_text():
    """下路トラスの鉄橋（#1329）。砕石の単線の橋の dat との違いは、橋脚が 4 マスおきなことと、手前の主構の絵（front）を持つこと。
    手前の絵は同じ並びで TRUSS_FRONT_ROW 行下にある"""
    name = sheet = catalog.TRUSS_BRIDGE
    text = bridge_dat_text(name, catalog.RAIL_BALLAST.way, sheet)
    out = []
    for line in text.replace("pillar_distance=1", f"pillar_distance={TRUSS_PILLAR_DISTANCE}").split(NL):
        if re.match(r"front(image|ramp2?|start2?)\[", line):
            continue
        out.append(line)
        m = re.match(r"back(image|ramp2?|start2?)(\[\w+\]\[\d\])=(\w+)\.(\d+)\.(\d+)(.*)", line)
        if m:
            out.append(f"front{m[1]}{m[2]}={m[3]}.{int(m[4]) + TRUSS_FRONT_ROW}.{m[5]}{m[6]}")
    return NL.join(out)


def truss_catenary_dat_text():
    """鉄橋の中間の升に敷く架線（#1329）。壁の架線に重ねて敷くと置き換わる速さ（TRUSS_CATENARY_TOPSPEED）。行き止まりの絵は
    直線と同じ（端の壁が線路を横切らないように）"""
    name = catalog.TRUSS_CATENARY
    text = wall_dat_text(name, name, catenary=True)
    text = text.replace(f"topspeed={CATENARY_VALUES['topspeed']}", f"topspeed={TRUSS_CATENARY_TOPSPEED}")
    cells = {idx: (row, col) for key, idx, row, col in IMAGES if key == "image"}
    for ends, straight in ((("[n]", "[s]"), "[ns]"), (("[e]", "[w]"), "[ew]")):
        row, col = cells[straight]
        for end in ends:
            text = re.sub(rf"^(back|front)image{re.escape(end)}={name}\.(\d+)\.\d+",
                          lambda m: f"{m[1]}image{end}={name}.{row + (WALL_FRONT_ROW if m[1] == 'front' else 0)}.{col}", text, flags=re.M)
    return text


def ground_catenary_dat_text(name, topspeed):
    """壁の無い線路の架線（#1499）。セルは架線つきの壁と同じで、速さだけ違う"""
    text = wall_dat_text(name, name, catenary=True)
    return text.replace(f"topspeed={CATENARY_VALUES['topspeed']}", f"topspeed={topspeed}")


def pole_twin_catenary_dat_text(name, variants):
    """柱つき（片持ち・門型）の架線の、近い斜めの分け合うタイル用（#1499）。西の線は奥の版、東の線は手前の版のシートを借り、
    アイコン・カーソルは奥の版のシートの使っていないセル（TWIN_ICON_CELLS）。variants は catalog の版の名前の表"""
    back, front = variants["back"], variants["front"]
    text = wall_dat_text(name, back, twin=True, catenary=True)
    for sheet in set(TWIN_FROM_CATENARY.values()):
        text = text.replace(f"={sheet}.", f"={back if sheet.endswith('_back') else front}.")
    text = text.replace(f"topspeed={CATENARY_TWIN_TOPSPEED}", f"topspeed={POLE_TWIN_CATENARY_TOPSPEED}")
    icon, cursor = TWIN_ICON_CELLS
    text = text.replace(f"icon=> {back}.0.0", f"icon=> {back}.{icon}").replace(f"cursor={back}.0.1,", f"cursor={back}.{cursor},")
    assert "ami_wall_rail_twin_catenary" not in text
    return text


def tunnel_dat_text(name, base, sheet):
    out = _head_base(name, "トンネル", "tunnel", base, TUNNEL_COST_K)
    out += [f"way={base}", f"icon=> {sheet}.0.0", f"cursor={sheet}.0.1,{OFFSET}"]
    for b, dr in TUNNEL_BROAD_ROWS if name in catalog.BROAD_TUNNELS else TUNNEL_BROAD_ROWS[:1]:
        for season in (0, 1):
            for d, c in TUNNEL_DIRS:
                out += [f"backimage[{d}{b}][{season}]={sheet}.{dr + 2 * season}.{c},{OFFSET}",
                        f"frontimage[{d}{b}][{season}]={sheet}.{dr + 2 * season + 1}.{c},{OFFSET}"]
    return NL.join(out) + NL


def dat_text(name, sheet, donor=False, front=None):
    """way の dat。donor なら分岐の追加画像の提供用の物（名前 + DONOR_SUFFIX。1・2 の 10 枚のキーが EX_CELLS を指す）。
    front は手前の絵（frontimage）を持つか。None なら FRONT_WAYS にある物（別の名前で描く側は True を渡す。#532）"""
    v = VALUES[name]
    out = _head(
        f"# AMI: {name}（CC BY 4.0）。{v['speed']} km/h。シートは blender/render.py が描く"
        + (f"。OTRP 専用（車両オフセット {catalog.RAIL_DOUBLE_OFFSET}、左側通行は -{catalog.RAIL_DOUBLE_OFFSET}。#1103）" if name == catalog.RAIL_DOUBLE else "")
        + ("。分岐の追加画像の提供用（build.py が ex_graft.py で写す。ゲームには入れない）" if donor else ""),
        "way", f"{name}{DONOR_SUFFIX if donor else ''}", v["intro_year"],
        after=[*_way_values(v, topspeed=v["speed"]), f"system_type={catalog.system_type(name)}",
               *(["clip_below=0"] if name in catalog.NO_CLIP_BELOW_WAYS else []),
               f"icon=> {sheet}.0.0", f"cursor={sheet}.0.1,{OFFSET}"])
    if front is None:
        front = name in FRONT_WAYS
    # 景観の運河の堰（坂）は、手前の部材を手前の絵に分ける（#1169）: 行の並びは手前の絵を持つ way と同じで、手前の絵のキーは坂だけ
    lock_front = name == catalog.CANAL_SCENIC
    canal = name in (catalog.CANAL, catalog.CANAL_SCENIC)
    snow_rows = sheet_rows.canal_snow_rows(lock_front) if canal else sheet_rows.way_snow_rows(front)
    if name in catalog.UNDERGROUND_ROADS:
        snow_rows = 0  # 地下の道路（#478）は雪が積もらない: 雪の絵のキーも夏のセルを指す
    for season in (0, 1):
        for key, idx, row, col in IMAGES:
            if name in NO_CLOSE and idx.startswith("[close"):
                continue
            if name in NO_DIAG and key == "diagonal":
                continue
            if key == "image" and idx in SWITCH_IDX and name in NO_SWITCH:
                continue
            if key == "image" and sheet in DIAG_CURVES and idx in CURVE_TO_DIAG:
                row, col = CURVE_TO_DIAG[idx]
            if donor and key == "image" and idx in EX_CELLS:
                row, col = EX_CELLS[idx]
            out.append(f"{key}{idx}[{season}]={sheet}.{row + season * snow_rows}.{col},{OFFSET}")
            if front or lock_front and key.startswith("imageup"):
                out.append(f"front{key}{idx}[{season}]={sheet}.{row + FRONT_ROW + season * snow_rows}.{col},{OFFSET}")
    return NL.join(out) + NL


def wall_dat_text(name, sheet, twin=False, catenary=False, road=False, donor=False, divider=False, planter=False, old=False, tram=False, tunnel=False):
    """壁の way-object の dat。セルは way と同じ位置（近い斜めは持たない。壁だけの物は分岐の絵も持たず、通常の T字・十字と同じ）。
    カーブは way と同じく斜めのセルを指す。twin は近い斜めの分け合うタイル用（斜めとカーブのキーだけ、TWIN_FROM のシートを指す）。
    catenary は架線つき（電化。own_waytype=electrified_track、値は CATENARY_VALUES。twin は TWIN_FROM_CATENARY のシート）。
    road は道路の壁（waytype=road・own_waytype=road。twin は ROAD_TWIN_FROM のシート）。divider は道路の中央分離帯つきの壁（road と一緒に
    渡す。値は DIVIDER_VALUES、twin は ROAD_DIVIDER_TWIN_FROM のシート）。
    架線つき（EX_WAYOBJS。twin を除く）は、分岐の絵の 1・2 の 10 枚のキーも書く: 線を分岐の経路にだけ張ったセル（way と同じ位置。#1565）。
    donor（分岐の追加画像の提供用の物。名前 + DONOR_SUFFIX）は EX_CELLS。
    tram は路面軌道の架線（#376。waytype=tram_track。catenary と一緒に渡す。値は TRAM_CATENARY_VALUES、カーブは自分のセル（曲線））"""
    median = name in ROAD_MEDIAN_VALUES
    light = name in ROAD_LIGHT_VALUES  # 中央分離帯の街灯（#1143）
    v = ROAD_MEDIAN_VALUES[name] if median else ROAD_LIGHT_VALUES[name] if light else TRAM_CATENARY_VALUES if tram else CATENARY_VALUES if catenary else DIVIDER_VALUES if divider else PLANTER_VALUES if planter else ROAD_GUARDS[name][1] if name in ROAD_GUARDS else SUZURAN_VALUES if name == catalog.SUZURAN_LAMP else GATE_VALUES if name == catalog.SHOTENGAI_GATE else WALL_VALUES
    # 壁だけの twin は back の版のシートを借りるので、アイコン・カーソルは back の版のセル（0.0・0.1）でなく、使っていないセルに置く（#25）。線路の仮囲いも道路の版のシートを借りるので同じ（#2143）
    icon_cell, cursor_cell = TWIN_ICON_CELLS if (twin and not catenary) or (name in catalog.HOARDINGS and not road) else ("0.0", "0.1")
    twin_from = (TWIN_FROM_CATENARY if catenary else ROAD_DIVIDER_TWIN_FROM if divider else ROAD_PLANTER_TWIN_FROM if planter else ROAD_TWIN_FROM if road
                 else TWIN_FROM)
    if old:  # 旧描画位置（#26）の壁: twin が借りるシートも旧の物
        twin_from = {k: s.replace("ami_wall_rail_", "ami_wall_rail_old_") for k, s in twin_from.items()}
    if light and twin:
        twin_from = {k: (s if s.endswith("_back") else catalog.ROAD_LIGHT_TWINS[name]) for k, s in ROAD_TWIN_FROM.items()}
    kind = "道路の中央分離帯つきの壁" if divider else "道路の中央分離帯の植栽つきの壁" if planter else "道路の壁" if road else "線路の壁の way-object（架線つき（電化））" if catenary else "線路の壁の way-object（壁だけ、架線なし）"
    wt = "road" if road else "tram_track" if tram else "track"
    if name in ROAD_GUARDS:
        kind = ROAD_GUARDS[name][0]
    if name == catalog.SNOW_POLE:
        kind = "道路のスノーポール"
    if name == catalog.SUZURAN_LAMP:
        kind = "商店街のすずらん灯"
    if name == catalog.SHOTENGAI_GATE:
        kind = "商店街の入口の門"
    if name in catalog.HOARDINGS:
        kind = ("道路" if road else "線路") + "の工事の仮囲い"
    if median:
        kind = "6 車線の中央分離帯の植栽の way-object"
    if name.endswith("_light"):
        kind += "（街灯つき）"
    if tram:
        kind = "路面軌道の架線の way-object（電化）"
    if tunnel:
        kind = f"トンネルの内壁の way-object（{'道路' if road else '線路'}{'・架線つき（電化）' if catenary else ''}。地下表示で見える）"
    twin_speed = CATENARY_TWIN_TOPSPEED if catenary else DIVIDER_TWIN_TOPSPEED if divider else PLANTER_TWIN_TOPSPEED if planter else WALL_TWIN_TOPSPEED
    out = _wayobj_head(
        f"# AMI: {name}（CC BY 4.0）。{kind}。シートは blender/render.py が描く"
        + ("。分岐の追加画像の提供用（build.py が ex_graft.py で写す。ゲームには入れない）" if donor else ""),
        f"{name}{DONOR_SUFFIX if donor else ''}", v, wt, "electrified_track" if catenary else wt, sheet,
        topspeed=twin_speed if twin and not light else None, icon=icon_cell, cursor=cursor_cell)
    ex = name in EX_WAYOBJS or donor
    for key, idx, row, col in _wayobj_images():
        if key == "image" and idx in SWITCH_IDX:
            if not ex:
                continue
            if donor:
                row, col = EX_CELLS[idx]
        if key == "image" and idx in CURVE_TO_DIAG and name not in catalog.ROAD_WALL_CURVED and name not in catalog.TUNNEL_WALL_CURVED and not catalog.ROAD_GUARDS.get(name, (None,) * 3)[2] and name not in (catalog.SNOW_POLE, catalog.SUZURAN_LAMP, catalog.SHOTENGAI_GATE) and name not in catalog.HOARDINGS and not tram and not median:  # カーブの形ごとの壁（#260）と路面軌道の架線（曲線）は、カーブのセルが自分の絵
            row, col = CURVE_TO_DIAG[idx]
        src = sheet
        if twin:
            if not ((key == "diagonal" or key == "image") and idx in twin_from):
                continue
            src = twin_from[idx]
        out += _back_front(key, idx, src, row, col)
    return NL.join(out) + NL


# モノレールの電化の way-object（#116）: waytype=monorail_track・own_waytype=electrified_track。値は線路の架線つきの壁（CATENARY_VALUES）と同じ（#110 の一覧に無い）。
# topspeed は電化した編成の速さを縛る（本体の max_wayobj_speed）ので、モノレール（150 km/h）より大きい
MONORAIL_POWER_VALUES = dict(CATENARY_VALUES)
# 懸垂式の柱（#1831）。本体の GUI は、同じか遅い way-object を Ctrl を押さないと置き換えない（wayobj_t::extend_wayobj）。
# 給電（1100）のドラッグで非電化の柱が電化に変わるように柱は 1 下げ、給電の上を給電＋柱で張り替えられるように給電＋柱は 1 上げる
MONORAIL_PILLAR_VALUES = dict(MONORAIL_POWER_VALUES, topspeed=MONORAIL_POWER_VALUES["topspeed"] - 1, cost=1000, maintenance=1)
MONORAIL_POWER_PILLAR_VALUES = dict(MONORAIL_POWER_VALUES, topspeed=MONORAIL_POWER_VALUES["topspeed"] + 1)
# リニアのガイド（ami_maglev_guide。#371）: waytype=maglev_track・own_waytype=electrified_track（iss の linear_guide と同じく電化を兼ねる）。
# 値は架線と同じ費用・維持費（ユーザーの判断 75）。topspeed は電化した編成の速さを縛るので、way（1200 km/h）より大きくする
MAGLEV_GUIDE_VALUES = dict(CATENARY_VALUES, topspeed=1300)
# チューブ式のチューブ（ami_maglev_tube_cover。#371）: waytype・own_waytype とも maglev_track（電化しない。手本の marine_express の
# marine_express_tube と同じ）。費用・維持費は手本の費用の比（軌道の約 4 倍。維持費の比は約 4.4 倍）に合わせて、どちらも地上の way の 4 倍。topspeed は way より大きくして縛らない
MAGLEV_TUBE_COVER_VALUES = dict(cost=MAGLEV_VALUES["cost"] * 4, maintenance=MAGLEV_VALUES["maintenance"] * 4, topspeed=1300,
                                intro_year=MAGLEV_VALUES["intro_year"])


# 跨座式用の電化で、分岐の絵の奥のセルに何も描かれない物（通常の T字・十字の奥のレールはある）。空の絵を指すと本体の get_junction_image は
# 通常の絵に戻し、桁の無い所にレールが浮くので、奥の絵も手前のセルを指す（同じ画素を 2 回描くだけ）。#1150
MONO_POWER_EMPTY_BACK = {"[new2]", "[nsw2]", "[nsew2]"}


def monorail_power_dat_text(name, suspended, waytype="monorail_track", values=None, kind=None, own_waytype="electrified_track", front=True):
    """モノレールの電化の way-object の dat。シートは way-object の並び（奥の絵 0〜3 行・手前の絵 WALL_FRONT_ROW 下）で、
    セルは跨座式の way と同じ位置。カーブは斜めのセル（跨座式と同じ）。モノレール用は分岐の絵（image[nse1] など）も持ち、下の way の桁の分岐の絵にレールを合わせる
    （本体の get_junction_image。#1150）。近い斜めは持たない。
    リニアのガイドとチューブ（#371）も同じ並びで、waytype・values・kind（注記の物の説明）・own_waytype を渡す。カーブは自分のカーブのセルを指す
    （辺から直線で入って折れる形が、斜めのセルと違う。render.py の MAG_CURVE_BEND。#1882）"""
    v = values or MONORAIL_POWER_VALUES
    kind = kind or ("懸垂式モノレールの電化（桁の下面の給電レールと碍子）" if suspended else "跨座式モノレールの電化（桁の側面の給電レールと碍子）")
    out = _wayobj_head(f"# AMI: {name}（CC BY 4.0）。{kind}の way-object。シートは blender/render.py が描く", name, v, waytype, own_waytype, name)
    for key, idx, row, col in _wayobj_images():
        if key == "image" and idx in SWITCH_IDX and waytype != "monorail_track":  # リニアのガイドとチューブは持たない
            continue
        if key == "image" and idx in CURVE_TO_DIAG and waytype != "maglev_track":
            row, col = CURVE_TO_DIAG[idx]
        lines = _back_front(key, idx, name, row, col)
        if not suspended and idx in MONO_POWER_EMPTY_BACK:  # リニアは上で分岐のキーを飛ばしている
            lines[0] = lines[1].replace("front", "back", 1)
        out += lines if front else lines[:1]  # front が偽: 手前の絵が全部空の物（懸垂式の柱）は、手前のキーを書かない
    return NL.join(out) + NL


def pier_dat_text(name, sheet):
    """橋脚の way の dat。カーブは斜めのセル、分岐の絵は T字・十字のセル。雪の絵（[1]）は夏と同じセル（柱に雪は描かない）。
    PIER_FRONT_ROW にある橋脚は、同じキーの手前の絵（front<キー>）を、行を下げたセルで足す"""
    elev = name in catalog.ELEV_PIERS
    v = dict(PIER_VALUES, waytype="track") if elev else PIER_VALUES
    cell = {(key, idx): (row, col) for key, idx, row, col in IMAGES}
    head = ("2 層の高架の下の段に敷く、高架属性の橋脚の way" if elev else "高架の真下の地面に敷く橋脚の way")
    out = _head(f"# AMI: {name}（CC BY 4.0）。{head}。シートは blender/render.py が描く", "way", name, v["intro_year"],
                after=[*_way_values(v), f"system_type={int(elev)}", f"icon=> {sheet}.0.0", f"cursor={sheet}.0.1,{OFFSET}"])
    front_rows = (0, PIER_FRONT_ROW[name]) if name in PIER_FRONT_ROW else (0,)
    for dr in front_rows:
        for season in (0, 1):
            for key, idx, row, col in IMAGES:
                if key == "image" and idx in CURVE_TO_DIAG:
                    row, col = CURVE_TO_DIAG[idx]
                elif key == "image" and idx in PIER_SWITCH:
                    row, col = cell[("image", PIER_SWITCH[idx])]
                out.append(f"{'front' if dr else ''}{key}{idx}[{season}]={sheet}.{row + dr}.{col},{OFFSET}")
    return NL.join(out) + NL

# 盛土の way（#123。ADR 0008 の景観 6）: 高架の脇の地面に敷く法面の楔。waytype は monorail_track の高架（system_type=1。#565）、速さ 1。
# 路面軌道（tram_track は本体では track の system_type=7）と 1 タイル 1 本の枠を取り合わないようにするため（#565）。値は #110 の一覧
EMBANKMENT_VALUES = dict(waytype="monorail_track", cost=1000, maintenance=100, intro_year=1900, topspeed=1)
# 雪の絵（[1]）の行のずらし。シートを描く側（tools/blender/sheetlib/sheetlib.py の _EMB_SNOW_ROW）と同じ定義（sheet_rows.py）を引く
EMBANKMENT_SNOW_ROWS = sheet_rows.EMBANKMENT_SNOW_ROWS
# 高架の way は地面の 2 段（高さの 1 刻み 16 * SCALE の 2 つ = 32 * SCALE）上のタイルに載り、絵がその分上にずれるので、絵を同じだけ下げて地面に合わせる（#565）
EMBANKMENT_OFFSET = f"{-64 * sheet_settings.SCALE},{-32 * sheet_settings.SCALE + 32 * sheet_settings.SCALE}"
# 曲がり（image[sw] など）は行 2 の列 0〜3 の曲がりのセル
EMBANKMENT_CURVES = {"[sw]": (2, 0), "[nw]": (2, 1), "[ne]": (2, 2), "[se]": (2, 3)}
# 斜めの絵（diagonal[...]。#801）: 北西-南東の階段（曲がり sw と ne が交互）は、半タイルの三角を 1 枚の平面で描いた専用のセル（行 2 の列 5・6）で 1 本の斜面の帯にする。
# 北東-南西の階段（nw・se）も、その鏡の専用のセル（行 2 の列 7・8。#852。以前は曲がりのセルを指していた）。
# 閉じた斜め用の版（_closed）も持つ（#1045。キーが無いと北西-南東の斜めに続けたとき曲がりの絵が交互に並んで斜面にならない。雪線をまたぐ季節の切り替えでも、
# キーを書かないと本体が絵を空にする。weg.cc の check_season は斜めのタイルの絵の有無を確かめない）。北西-南東（sw・ne）は通常の物の斜めのセルを指し、
# 北東-南西（nw・se）は _closed 自身のシートの同じ位置のセルを指す（通常の斜めのセルにすると front が線路を隠す。#1396 で曲がりのセルから分けた）
EMBANKMENT_DIAGONALS = {"[sw]": (2, 5), "[nw]": (2, 7), "[ne]": (2, 6), "[se]": (2, 8)}


def embankment_dat_text(name, sheet, curve_sheet=None, diagonal=None):
    """盛土の way の dat。セルは橋脚のシートと同じ並び（曲がりは EMBANKMENT_CURVES、分岐の絵は T字・十字のセル）。
    雪の絵（[1]）は EMBANKMENT_SNOW_ROWS 下の行。
    curve_sheet を渡すと閉じた斜め用の版（#800）: 曲がりと横向きの斜め（#1396）のセルだけ curve_sheet（平らな面の無い絵の小さなシート）を指し、
    ほかのセルは sheet（通常の物のシート。別のシートのセルも dat から名前で引ける）を指す。アイコン・カーソルは版自身のシートの
    行 0 の列 0・1（icons.py が書く。通常の物のシートのセルを共有すると、icons.py が通常の物のアイコンを描き替える）。
    diagonal は斜めの絵（#801・#852）のキーを書くか。既定は True で、斜めの絵は通常の物のシートの名前で指す（角を四角錐にした版 #853 も同じ。
    斜めの階段は通常の物と同じ形）。閉じた斜め用の版（#800）は "closed"（#1045）: sw・ne は通常の斜めのセル、nw・se は curve_sheet の同じ位置のセル（#1396）"""
    v = EMBANKMENT_VALUES
    cell = {(key, idx): (row, col) for key, idx, row, col in IMAGES}
    what = "閉じた斜めの形に敷く用の（曲がりの平らな面を描かない）" if diagonal == "closed" else "角を四角錐にした（曲がりだけ別の形の）" if curve_sheet else ""
    diagonal = True if diagonal is None else diagonal
    out = _head(f"# AMI: {name}（CC BY 4.0）。高架の脇の地面に敷く{what}盛土（法面）の way。シートは blender/render.py が描く", "way", name, v["intro_year"],
                after=[*_way_values(v), "system_type=1", f"icon=> {curve_sheet or sheet}.0.0", f"cursor={curve_sheet or sheet}.0.1,{OFFSET}"])
    for season in (0, 1):
        for key, idx, row, col in IMAGES:
            if key == "diagonal":
                if not diagonal or idx not in EMBANKMENT_DIAGONALS:
                    continue
                row, col = EMBANKMENT_DIAGONALS[idx]
                if diagonal == "closed" and idx in ("[nw]", "[se]"):   # 北東-南西は _closed 自身の斜めのセル（#1045・#1396）
                    out.append(f"{key}{idx}[{season}]={curve_sheet}.{row + season * EMBANKMENT_SNOW_ROWS}.{col},{EMBANKMENT_OFFSET}")
                    continue
            src = sheet
            if key == "image" and idx in EMBANKMENT_CURVES:
                row, col = EMBANKMENT_CURVES[idx]
                src = curve_sheet or sheet
            elif key == "image" and idx in PIER_SWITCH:
                row, col = cell[("image", PIER_SWITCH[idx])]
            out.append(f"{key}{idx}[{season}]={src}.{row + season * EMBANKMENT_SNOW_ROWS}.{col},{EMBANKMENT_OFFSET}")
    return NL.join(out) + NL

# 盛土の建物の版（#372・#1139。ADR 0018）: type=cur の 1x1・1x2 の建物。passengers=0 で乗客の行き先にならず（本体の weight_by_distance は 0 を 0 にする）、
# chance=0 で地図の作成や町の成長で建たない（hausbauer の get_random_desc は 0 を選ばない）。向きは layout ごと
EMBANKMENT_BUILDING_VALUES = dict(cost=1000, intro_year=1900)
# 実在しない気候の名前（5 文字以上。4 文字以下だと makeobj が無視して全部の気候になる: building_writer.cc）。
# 建てられる気候が空になり、名所の一覧（curiosity_edit.cc）に出ない
EMBANKMENT_BUILDING_HIDDEN_CLIMATE = "hidden"


def embankment_building_dat_text(name):
    """盛土の建物の dat。シートは 2 行（夏・雪）× embankment_building_cells の列で、絵の位置は way と同じ（OFFSET）。
    費用は 1 マスあたり（本体が広さを掛けるので、1x2 は 2 マスぶんかかる）。
    catalog.EMBANKMENT_BUILDING_SETS の 7 物は 8 向きで、layout 0〜3 と 4〜7 はそれぞれ 4 向きの物のシートの layout 0〜3 の絵（#1174。ADR 0034）。
    4 向きの 14 物は EMBANKMENT_BUILDING_HIDDEN_CLIMATE で名所の一覧に出さずに残す（v1.6 の保存データを読むため）"""
    v = EMBANKMENT_BUILDING_VALUES
    per = sheet_rows.EMBANKMENT_BUILDING_LAYOUT_COUNT
    parts = catalog.EMBANKMENT_BUILDING_SETS.get(name, (name,))
    images = []
    for n, part in enumerate(parts):
        cells = sheet_rows.embankment_building_cells(catalog.EMBANKMENT_BUILDINGS[part])
        images += [(n * per + layout, y, x, part, col) for (layout, y, x), col in sorted(cells.items())]
    size = "1,2" if any(y or x for _, y, x, _, _ in images) else "1,1"
    climates = "desert,tropic,mediterran,temperate,tundra,rocky,arctic" if len(parts) > 1 else EMBANKMENT_BUILDING_HIDDEN_CLIMATE
    out = _head(f"# AMI: {name}（CC BY 4.0）。高架の脇の地面に建てる盛土（法面）の建物。シートは blender/render.py が描く", "building", name,
                v["intro_year"], before=["type=cur"],
                after=[f"dims={size},{per * len(parts)}", "passengers=0", "chance=0", "noconstruction=1", "needs_ground=1",
                       f"climates={climates}", f"cost={v['cost']}"])
    for layout, y, x, sheet, col in images:
        for season in (0, 1):
            out.append(f"backimage[{layout}][{y}][{x}][0][0][{season}]={sheet}.{season}.{col},{OFFSET}")
    return NL.join(out) + NL


# 高架の下の建物（#1183。ADR 0036）: type=cur の建物。費用は盛土の建物と同じ
VIADUCT_VALUES = dict(cost=1000, intro_year=1900)


def viaduct_dat_text(name):
    """高架の下の建物の dat。シートの列は layout、行は夏・雪の奥の絵と、こぼれる光（手前の絵・半透明）の夏・雪（sheet_rows の VIADUCT_*）。
    名所の道具にしか出ないのでアイコン・カーソルは持たない"""
    v = VIADUCT_VALUES
    layouts = sheet_rows.VIADUCT_LAYOUTS[catalog.VIADUCT_BUILDINGS[name]]
    out = _head(f"# AMI: {name}（CC BY 4.0）。高架の下に建てる小さい建物。シートは blender/render.py が描く（sheetlib の viaduct.py）", "building", name,
                v["intro_year"], before=["type=cur"],
                after=[f"dims=1,1,{layouts}", *catalog.visitor_lines(name), "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={v['cost']}"])
    for key, first_row in (("backimage", 0), ("frontimage", sheet_rows.VIADUCT_LIGHT_ROW)):
        for layout in range(layouts):
            for season in (0, 1):
                row = first_row + season * sheet_rows.VIADUCT_SNOW_ROW
                out.append(f"{key}[{layout}][0][0][0][0][{season}]={name}.{row}.{layout},{DEPOT_OFFSET}")
    return NL.join(out) + NL


def deck_elevator_dat_text(name):
    """歩行者デッキのエレベーター棟（#1453）の dat。シートの列は layout、行は夏・雪の奥の絵と、扉からこぼれる光（手前の絵・半透明）の夏・雪
    （sheet_rows の DECK_ELEVATOR_*）。光は扉が画面に見える向きだけ。費用は高架の下の建物と同じ。名所の道具にしか出ないのでアイコン・カーソルは持たない"""
    v = VIADUCT_VALUES
    layouts = sheet_rows.DECK_ELEVATOR_LAYOUTS
    out = _head(f"# AMI: {name}（CC BY 4.0）。歩行者デッキの隣に建てるエレベーター棟。シートは blender/render.py が描く（sheetlib の elevator.py）", "building", name,
                v["intro_year"], before=["type=cur"],
                after=[f"dims=1,1,{layouts}", "passengers=0", "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={v['cost']}"])
    for key, first_row, cols in (("backimage", 0, range(layouts)), ("frontimage", sheet_rows.DECK_ELEVATOR_LIGHT_ROW, sheet_rows.DECK_ELEVATOR_LIT_LAYOUTS)):
        for layout in cols:
            for season in (0, 1):
                row = first_row + season * sheet_rows.DECK_ELEVATOR_SNOW_ROW
                out.append(f"{key}[{layout}][0][0][0][0][{season}]={name}.{row}.{layout},{DEPOT_OFFSET}")
    return NL.join(out) + NL


def riverbed_dat_text(name):
    """河原の建物（#1332。ADR 0039）の dat。シートの列は layout（絵の版の違い）、行は夏・雪・秋・冬・春
    （丸石は夏・雪だけ。季節の番号との対応は catalog.RIVERBED_SEASON_ROWS）。費用は盛土の建物と同じ。
    名所の道具にしか出ないのでアイコン・カーソルは持たない"""
    v = EMBANKMENT_BUILDING_VALUES
    layouts = catalog.RIVERBED_LAYOUTS
    out = _head(f"# AMI: {name}（CC BY 4.0）。河原に置く建物。シートは blender/render.py が描く（sheetlib の riverbed.py）", "building", name,
                v["intro_year"], before=["type=cur"],
                after=[f"dims=1,1,{layouts}", "passengers=0", "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={v['cost']}"])
    for layout in range(layouts):
        for season, row in enumerate(catalog.RIVERBED_SEASON_ROWS[catalog.RIVERBED_BUILDINGS[name]]):
            out.append(f"backimage[{layout}][0][0][0][0][{season}]={name}.{row}.{layout},{OFFSET}")
    return NL.join(out) + NL


def rock_dat_text(name):
    """岩の建物（#1512）の dat。シートの列は layout（向き 4 つ）、行は夏・雪。費用は盛土の建物と同じ。名所の道具にしか出ないのでアイコン・カーソルは持たない"""
    v = EMBANKMENT_BUILDING_VALUES
    layouts = catalog.ROCK_LAYOUTS
    out = _head(f"# AMI: {name}（CC BY 4.0）。谷川の脇に置く岩の建物。シートは blender/render.py が描く（sheetlib の ravine.py）", "building", name,
                v["intro_year"], before=["type=cur"],
                after=[f"dims=1,1,{layouts}", "passengers=0", "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={v['cost']}"])
    for layout in range(layouts):
        for season in (0, 1):
            out.append(f"backimage[{layout}][0][0][0][0][{season}]={name}.{season}.{layout},{OFFSET}")
    return NL.join(out) + NL


# 送迎の駐車場とタクシー待機場（#1457。ADR 0051）: 費用は盛土の建物と同じ（1 マス 10 cr）。車のある舗装なので、登場年は 1960 年
PARKING_INTRO_YEAR = 1960


def parking_dat_text(name, note="送迎の駐車場・タクシー待機場の建物。シートは blender/render.py が描く（sheetlib の parking.py）"):
    """駐車場の建物の dat。シートの列は layout（枠の向き 4 つ）、行は 夏の奥・夏の手前（夜の線の光）・雪の奥・雪の手前（sheetlib の parking.py）。
    名所の道具にしか出ないのでアイコン・カーソルは持たない"""
    layouts = catalog.PARKING_LAYOUTS
    out = _head(f"# AMI: {name}（CC BY 4.0）。{note}", "building", name,
                PARKING_INTRO_YEAR, before=["type=cur"],
                after=[f"dims=1,1,{layouts}", "passengers=0", "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={EMBANKMENT_BUILDING_VALUES['cost']}"])
    for layout in range(layouts):
        for season in (0, 1):
            out.append(f"backimage[{layout}][0][0][0][0][{season}]={name}.{2 * season}.{layout},{OFFSET}")
            out.append(f"frontimage[{layout}][0][0][0][0][{season}]={name}.{2 * season + 1}.{layout},{OFFSET}")
    return NL.join(out) + NL


def parking_tower_dat_text(name):
    """立体駐車場（#2097。ADR 0075）の dat。シートの列は（向き × 向きの中のマス。マスは y・x の小さい順）、
    行は 夏の奥・雪の奥・夏の灯り（手前の絵）・雪の灯り（sheetlib の parking_tower.py）。名所の道具にしか出ないのでアイコン・カーソルは持たない"""
    _kind, (w, h), cost = catalog.PARKING_TOWERS[name]
    n = w * h
    out = _head(f"# AMI: {name}（CC BY 4.0）。自走式の立体駐車場。シートは blender/render.py が描く（sheetlib の parking_tower.py）", "building", name,
                PARKING_INTRO_YEAR, before=["type=cur"],
                after=[f"dims={w},{h},{catalog.PARKING_LAYOUTS}", "passengers=0", "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={cost}"])
    for layout in range(catalog.PARKING_LAYOUTS):
        sw, sh = (w, h) if layout % 2 == 0 else (h, w)
        for i, (y, x) in enumerate((y, x) for y in range(sh) for x in range(sw)):
            for season in (0, 1):
                out.append(f"backimage[{layout}][{y}][{x}][0][0][{season}]={name}.{season}.{layout * n + i},{DEPOT_OFFSET}")
                out.append(f"frontimage[{layout}][{y}][{x}][0][0][{season}]={name}.{2 + season}.{layout * n + i},{DEPOT_OFFSET}")
    return NL.join(out) + NL


QUAY_INTRO_YEAR = 1900
QUAY_CLIMATES = "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic"
# 船の停留所の版の費用は、ほかの停留所と同じく level から決まる値（pak128 の cost_multiply_dock 750 cr × level 1）。維持費は 0（書かないと 18 cr が掛かる）:
# 荷を扱わない飾りで、岸に沿って何十マスも並べるので、掛けると岸を囲むだけで赤字の元になる（建物の版には掛からない）
QUAY_STOP_VALUES = dict(cost=75000, maintenance=0, level=1)


def _quay_images(name):
    return [f"backimage[{layout}][0][0][0][0][{season}]={name}.{season}.{layout},{OFFSET}" for layout in range(catalog.QUAY_LAYOUTS) for season in (0, 1)]


def quay_dat_text(name):
    """岸壁の護岸の建物の版（#1638。ADR 0059）の dat。シートの列は layout（水の側）、行は夏・雪（quay.py）。費用は盛土の建物と同じ。
    名所の道具にしか出ないのでアイコン・カーソルは持たない"""
    out = _head(f"# AMI: {name}（CC BY 4.0）。岸壁の護岸の建物。シートは blender/render.py が描く（{'breakwater.py' if '_wall_' in name else 'quay.py'}）", "building", name, QUAY_INTRO_YEAR, before=["type=cur"],
                after=[f"dims=1,1,{catalog.QUAY_LAYOUTS}", "passengers=0", "chance=0", "noconstruction=1", "needs_ground=1", QUAY_CLIMATES,
                       f"cost={EMBANKMENT_BUILDING_VALUES['cost']}"])
    return NL.join(out + _quay_images(name)) + NL


def fishing_dat_text(name):
    """漁港の飾り（#1643。ADR 0058）の dat。シートの列は向き、行は夏・雪（fishing.py）。費用は盛土の建物と同じ"""
    script = "harbor_work.py" if catalog.FISHING_BUILDINGS[name][0] in ("kei_truck", "forklift") else "fishing.py"
    out = _head(f"# AMI: {name}（CC BY 4.0）。漁港の飾り。シートは blender/render.py が描く（{script}）", "building", name, QUAY_INTRO_YEAR, before=["type=cur"],
                after=[f"dims=1,1,{catalog.FISHING_LAYOUTS}", *catalog.visitor_lines(name), "chance=0", "noconstruction=1", "needs_ground=1", QUAY_CLIMATES,
                       f"cost={EMBANKMENT_BUILDING_VALUES['cost']}"])
    out += [f"backimage[{layout}][0][0][0][0][{season}]={name}.{season}.{layout},{OFFSET}" for layout in range(catalog.FISHING_LAYOUTS) for season in (0, 1)]
    return NL.join(out) + NL


def quay_cargo_stop_dat_text(name):
    """荷と客を扱う岸壁の停留所の版（#1691）。容量（level 3 で 96）と費用・維持費は level から pak の設定で決まる"""
    out = _head(f"# AMI: {name}（CC BY 4.0）。荷と客を扱う岸壁の船の停留所（harbor_work.py）", "building", name, QUAY_INTRO_YEAR, before=["type=harbour"],
                after=["level=3", "enables_pax=1", "enables_post=1", "enables_ware=1", "noconstruction=1", f"dims=1,1,{catalog.QUAY_LAYOUTS}", QUAY_CLIMATES,
                       f"icon=> {name}.0.{catalog.QUAY_LAYOUTS}", f"cursor={name}.1.{catalog.QUAY_LAYOUTS},{OFFSET}"])
    return NL.join(out + _quay_images(name)) + NL


def quay_stop_dat_text(name, comment=None):
    """岸壁の護岸の船の停留所の版の dat。荷を扱わず（enables_* を書かない）、容量も持たない（capacity=0。書かないと level から付く）。
    icon・cursor が無いと、置いたときにゲームが落ちる。セルはシートの右の列"""
    comment = comment or f"岸壁の護岸の、1×1 の船の停留所。シートは blender/render.py が描く（{'breakwater.py' if '_wall_' in name else 'quay.py'}）"
    out = _head(f"# AMI: {name}（CC BY 4.0）。{comment}", "building", name, QUAY_INTRO_YEAR, before=["type=harbour"],
                after=[*(f"{k}={v}" for k, v in QUAY_STOP_VALUES.items()), "capacity=0", "noconstruction=1", f"dims=1,1,{catalog.QUAY_LAYOUTS}", QUAY_CLIMATES,
                       f"icon=> {name}.0.{catalog.QUAY_LAYOUTS}", f"cursor={name}.1.{catalog.QUAY_LAYOUTS},{OFFSET}"])
    return NL.join(out + _quay_images(name)) + NL


def _quay_front(name):
    """停留所の手前の絵の行（シートの行 2・3 が夏・雪。列は向き）"""
    return NL.join(f"frontimage[{layout}][0][0][0][0][{season}]={name}.{2 + season}.{layout},{OFFSET}"
                   for layout in range(catalog.QUAY_LAYOUTS) for season in (0, 1)) + NL


def quay_end_stop_dat_text(name):
    """出角の隣に置く端の版（#1681）の dat。値は岸壁の停留所の版と同じ。角の升の分は手前の絵（quay.py の end_sheet）"""
    return quay_stop_dat_text(name, "出角の隣に置く端の版の、1×1 の船の停留所。シートは blender/render.py が描く（quay.py の end_sheet）") + _quay_front(name)


def quay_light_stop_dat_text(name):
    """灯つきの岸壁の船の停留所（#1659）の dat。値は岸壁の停留所の版と同じ。シートの行は 夏の奥・雪の奥・夏の灯（手前の絵・半透明）・雪の灯
    （quay_lights.py）"""
    return quay_stop_dat_text(name, "灯つきの岸壁の、1×1 の船の停留所。シートは blender/render.py が描く（quay_lights.py）") + _quay_front(name)


def lighthouse_dat_text(name):
    """港の小さな灯台（#1646）の dat。1x1 で、シートの列は layout（扉の向き）、行は 夏の奥・雪の奥・夏の灯（手前の絵・半透明）・雪の灯
    （breakwater.py）。費用は岸壁の建物と同じ。名所の道具にしか出ないのでアイコン・カーソルは持たない"""
    out = _head(f"# AMI: {name}（CC BY 4.0）。港の小さな灯台。シートは blender/render.py が描く（breakwater.py）", "building", name, QUAY_INTRO_YEAR, before=["type=cur"],
                after=["dims=1,1,4", "passengers=0", "chance=0", "noconstruction=1", "needs_ground=1", QUAY_CLIMATES,
                       f"cost={EMBANKMENT_BUILDING_VALUES['cost']}"])
    for layout in range(4):
        for season in (0, 1):
            out.append(f"backimage[{layout}][0][0][0][0][{season}]={name}.{season}.{layout},{OFFSET}")
            out.append(f"frontimage[{layout}][0][0][0][0][{season}]={name}.{2 + season}.{layout},{OFFSET}")
    return NL.join(out) + NL


def _cur_wa_dat_text(name, table, title, module, intro_year=None):
    """type=cur の名所の建物（休憩所 #2110・給油所 #2111）の dat。シートの並びは旅館と同じ。名所の道具にしか出ないのでアイコン・カーソルは持たない"""
    _kind, (w, h), cost = table[name]
    n = w * h
    out = _head(f"# AMI: {name}（CC BY 4.0）。{title}。シートは blender/render.py が描く（{module}）", "building", name,
                intro_year or EMBANKMENT_BUILDING_VALUES["intro_year"], before=["type=cur"],
                after=[f"dims={w},{h},4", *catalog.visitor_lines(name), "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={cost}"])
    for layout in range(4):
        sw, sh = (w, h) if layout % 2 == 0 else (h, w)
        for i, (y, x) in enumerate((y, x) for y in range(sh) for x in range(sw)):
            for season in (0, 1):
                out.append(f"backimage[{layout}][{y}][{x}][0][0][{season}]={name}.{season}.{layout * n + i},{DEPOT_OFFSET}")
                out.append(f"frontimage[{layout}][{y}][{x}][0][0][{season}]={name}.{2 + season}.{layout * n + i},{DEPOT_OFFSET}")
    return NL.join(out) + NL


def rest_area_dat_text(name):
    """高速道路の休憩所の建物（#2110）の dat"""
    return _cur_wa_dat_text(name, catalog.REST_AREA_BUILDINGS, "高速道路の休憩所の建物", "rest_area.py")


def gas_station_dat_text(name):
    """給油所（#2111）の dat"""
    return _cur_wa_dat_text(name, catalog.GAS_STATION_BUILDINGS, "給油所", "gas_station.py")


def koban_dat_text(name):
    """昭和の交番（#2202）の dat"""
    return _cur_wa_dat_text(name, catalog.KOBAN_BUILDINGS, "昭和の交番", "koban.py", catalog.KOBAN_INTRO_YEAR)


def fire_post_dat_text(name):
    """消防団の詰所（#2270）の dat"""
    return _cur_wa_dat_text(name, catalog.FIRE_POST_BUILDINGS, "消防団の詰所", "fire_post.py", catalog.FIRE_POST_INTRO_YEAR)


def hydro_dat_text(name):
    """水力発電所の建屋（#2298）の dat。旅客 0・維持費 0（書かないと値に応じた維持費が付く）"""
    text = _cur_wa_dat_text(name, catalog.HYDRO_BUILDINGS, "水力発電所の建屋", "hydro.py", catalog.HYDRO_INTRO_YEAR)
    return text.replace(f"passengers=0{NL}", f"passengers=0{NL}maintenance=0{NL}")


def stall_dat_text(name):
    """縁日の屋台（#2283）の dat。旅客 0・維持費 0（書かないと値に応じた維持費が付く）"""
    text = _cur_wa_dat_text(name, catalog.STALL_BUILDINGS, "縁日の屋台", "festival_stall.py", catalog.STALL_INTRO_YEAR)
    return text.replace(f"passengers=0{NL}", f"passengers=0{NL}maintenance=0{NL}")


def garbage_dat_text(name):
    """ごみの集積所（#2269）。名所の道具にしか出ないのでアイコン・カーソルは持たない。旅客 0・維持費 0"""
    cost, intro = catalog.GARBAGE_BUILDINGS[name]
    out = _head(f"# AMI: {name}（CC BY 4.0）。ごみの集積所。シートは blender/render.py が描く（garbage_station.py）", "building", name,
                intro, before=["type=cur"],
                after=["dims=1,1,4", "passengers=0", "maintenance=0", "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={cost}"])
    for layout in range(4):
        for season in (0, 1):
            out.append(f"backimage[{layout}][0][0][0][0][{season}]={name}.{season}.{layout},{DEPOT_OFFSET}")
    return NL.join(out) + NL


def fire_tower_dat_text(name):
    """火の見やぐら（#2265）。名所の道具にしか出ないのでアイコン・カーソルは持たない。足元の光は無いので手前の絵も持たない。旅客 0・維持費 0"""
    _kind, cost, intro = catalog.FIRE_TOWER_BUILDINGS[name]
    out = _head(f"# AMI: {name}（CC BY 4.0）。火の見やぐら。シートは blender/render.py が描く（fire_tower.py）", "building", name,
                intro, before=["type=cur"],
                after=["dims=1,1,4", "passengers=0", "maintenance=0", "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={cost}"])
    for layout in range(4):
        for season in (0, 1):
            out.append(f"backimage[{layout}][0][0][0][0][{season}]={name}.{season}.{layout},{DEPOT_OFFSET}")
    return NL.join(out) + NL


def bon_yagura_dat_text(name):
    """盆踊りのやぐら（#2285）。名所の道具にしか出ないのでアイコン・カーソルは持たない。手前の絵は夜の足元と舞台の明かり"""
    cost, intro = catalog.BON_YAGURA_BUILDINGS[name]
    out = _head(f"# AMI: {name}（CC BY 4.0）。盆踊りのやぐら。シートは blender/render.py が描く（festival_yagura.py）", "building", name,
                intro, before=["type=cur"],
                after=["dims=1,1,4", *catalog.visitor_lines(name), "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={cost}"])
    for layout in range(4):
        for season in (0, 1):
            out.append(f"backimage[{layout}][0][0][0][0][{season}]={name}.{season}.{layout},{DEPOT_OFFSET}")
            out.append(f"frontimage[{layout}][0][0][0][0][{season}]={name}.{2 + season}.{layout},{DEPOT_OFFSET}")
    return NL.join(out) + NL


def dam_dat_text(name):
    """ダムの堤体（#2296）。名所の道具にしか出ないのでアイコン・カーソルは持たない"""
    _kind, cost = catalog.DAM_BUILDINGS[name]
    out = _head(f"# AMI: {name}（CC BY 4.0）。ダムの堤体。シートは blender/render.py が描く（dam.py）", "building", name,
                catalog.DAM_INTRO_YEAR, before=["type=cur"],
                after=["dims=1,1,4", *catalog.visitor_lines(name), "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={cost}"])
    for layout in range(4):
        for season in (0, 1):
            out.append(f"backimage[{layout}][0][0][0][0][{season}]={name}.{season}.{layout},{OFFSET}")
    return NL.join(out) + NL


def beach_plot_dat_text(name):
    """海水浴場の区画（#2219）の dat。季節の絵は 5 枚（夏・秋・冬・春・雪）で、夏の外の 3 つは同じ行を指す（beach_plots.py）"""
    _kind, cost, intro = catalog.BEACH_PLOTS[name]
    out = _head(f"# AMI: {name}（CC BY 4.0）。海水浴場の区画。シートは blender/render.py が描く（beach_plots.py）", "building", name,
                intro, before=["type=cur"],
                after=["dims=1,1,4", *catalog.visitor_lines(name), "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={cost}"])
    for layout in range(4):
        for season, row in enumerate((0, 1, 1, 1, 2)):
            out.append(f"backimage[{layout}][0][0][0][0][{season}]={name}.{row}.{layout},{DEPOT_OFFSET}")
    return NL.join(out) + NL


def beach_house_dat_text(name):
    """海の家（#2234）の dat。シートの列は（向き × マス。マスは y・x の小さい順）、行は 夏・夏の外・雪で、季節の絵 5 枚の指し方は区画（beach_plot_dat_text）と同じ"""
    (w, h), cost, intro = catalog.BEACH_HOUSES[name]
    n = w * h
    out = _head(f"# AMI: {name}（CC BY 4.0）。海の家。シートは blender/render.py が描く（beach_house.py）", "building", name,
                intro, before=["type=cur"],
                after=[f"dims={w},{h},4", *catalog.visitor_lines(name), "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={cost}"])
    for layout in range(4):
        sw, sh = (w, h) if layout % 2 == 0 else (h, w)
        for i, (y, x) in enumerate((y, x) for y in range(sh) for x in range(sw)):
            for season, row in enumerate((0, 1, 1, 1, 2)):
                out.append(f"backimage[{layout}][{y}][{x}][0][0][{season}]={name}.{row}.{layout * n + i},{DEPOT_OFFSET}")
    return NL.join(out) + NL


def ryokan_dat_text(name):
    """和風の旅館（#1508。ADR 0053）の dat。シートの列は（向き × 向きの中のマス。マスは y・x の小さい順）、
    行は 夏の奥・雪の奥・夏の足元の光（手前の絵・半透明）・雪の足元の光（ryokan.py）。名所の道具にしか出ないのでアイコン・カーソルは持たない"""
    _kind, (w, h), cost = catalog.RYOKAN_BUILDINGS[name]
    n = w * h
    out = _head(f"# AMI: {name}（CC BY 4.0）。和風の旅館。シートは blender/render.py が描く（ryokan.py）", "building", name,
                EMBANKMENT_BUILDING_VALUES["intro_year"], before=["type=cur"],
                after=[f"dims={w},{h},{catalog.RYOKAN_LAYOUTS}", *catalog.visitor_lines(name), "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={cost}"])
    for layout in range(catalog.RYOKAN_LAYOUTS):
        sw, sh = (w, h) if layout % 2 == 0 else (h, w)
        for i, (y, x) in enumerate((y, x) for y in range(sh) for x in range(sw)):
            for season in (0, 1):
                out.append(f"backimage[{layout}][{y}][{x}][0][0][{season}]={name}.{season}.{layout * n + i},{DEPOT_OFFSET}")
                out.append(f"frontimage[{layout}][{y}][{x}][0][0][{season}]={name}.{2 + season}.{layout * n + i},{DEPOT_OFFSET}")
    return NL.join(out) + NL


def shrine_dat_text(name):
    """山の小さな神社の社殿と手水舎（#1510。ADR 0053）の dat。1x1 で、シートの列は向き（正面が南・東・北・西）、
    行は 夏の奥・雪の奥・夏の足元の光（手前の絵・半透明）・雪の足元の光（shrine.py）。名所の道具にしか出ないのでアイコン・カーソルは持たない"""
    _kind, cost = catalog.SHRINE_BUILDINGS[name]
    out = _head(f"# AMI: {name}（CC BY 4.0）。山の小さな神社の社殿と手水舎。シートは blender/render.py が描く（shrine.py）", "building", name,
                EMBANKMENT_BUILDING_VALUES["intro_year"], before=["type=cur"],
                after=["dims=1,1,4", *catalog.visitor_lines(name), "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={cost}"])
    for layout in range(4):
        for season in (0, 1):
            out.append(f"backimage[{layout}][0][0][0][0][{season}]={name}.{season}.{layout},{DEPOT_OFFSET}")
            out.append(f"frontimage[{layout}][0][0][0][0][{season}]={name}.{2 + season}.{layout},{DEPOT_OFFSET}")
    return NL.join(out) + NL


def temple_dat_text(name):
    """町の寺の本堂（#1716。ADR 0062）の dat。正面 3 × 奥行き 2（#1856）で、シートの列は向き × マス（向き 4 つ、マスは y・x の小さい順。奇数の向きは縦横が入れ替わる）、
    行は 夏の奥・雪の奥・夏の足元の光（手前の絵・半透明）・雪の足元の光（temple.py）。名所の道具にしか出ないのでアイコン・カーソルは持たない"""
    out = _head(f"# AMI: {name}（CC BY 4.0）。町の寺の本堂。足元は白砂（白砂の境内に置く）。シートは blender/render.py が描く（temple.py）", "building", name,
                EMBANKMENT_BUILDING_VALUES["intro_year"], before=["type=cur"],
                after=["dims=3,2,4", *catalog.visitor_lines(name), "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={catalog.TEMPLE_BUILDINGS[name]}"])
    for layout in range(4):
        width, height = (3, 2) if layout % 2 == 0 else (2, 3)
        for y in range(height):
            for x in range(width):
                col = layout * 6 + y * width + x
                for season in (0, 1):
                    out.append(f"backimage[{layout}][{y}][{x}][0][0][{season}]={name}.{season}.{col},{DEPOT_OFFSET}")
                    out.append(f"frontimage[{layout}][{y}][{x}][0][0][{season}]={name}.{2 + season}.{col},{DEPOT_OFFSET}")
    return NL.join(out) + NL


def belfry_dat_text(name):
    """寺の鐘楼（#1719。ADR 0062）の dat。1x1 で、シートの列は向き（正面が南・東・北・西）、行は 夏・雪（belfry.py）。
    夜の灯は無いので手前の絵も無い。名所の道具にしか出ないのでアイコン・カーソルは持たない"""
    out = _head(f"# AMI: {name}（CC BY 4.0）。寺の鐘楼。足元は白砂（白砂の境内に置く）。シートは blender/render.py が描く（belfry.py）", "building", name,
                EMBANKMENT_BUILDING_VALUES["intro_year"], before=["type=cur"],
                after=["dims=1,1,4", "passengers=0", "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={catalog.BELFRY_BUILDINGS[name]}"])
    out += [f"backimage[{layout}][0][0][0][0][{season}]={name}.{season}.{layout},{DEPOT_OFFSET}" for layout in range(4) for season in (0, 1)]
    return NL.join(out) + NL


def machiya_dat_text(name):
    """町家と、茶屋・土産物屋（#1718。ADR 0062）の dat。1x1 で、シートの列は向き（正面が南・東・北・西）、
    行は 夏の奥・雪の奥・夏の足元の光（手前の絵・半透明）・雪の足元の光（machiya.py）。名所の道具にしか出ないのでアイコン・カーソルは持たない"""
    out = _head(f"# AMI: {name}（CC BY 4.0）。町家と門前の店。シートは blender/render.py が描く（machiya.py）", "building", name,
                EMBANKMENT_BUILDING_VALUES["intro_year"], before=["type=cur"],
                after=["dims=1,1,4", *catalog.visitor_lines(name), "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={catalog.MACHIYA_COST}"])
    for layout in range(4):
        for season in (0, 1):
            out.append(f"backimage[{layout}][0][0][0][0][{season}]={name}.{season}.{layout},{DEPOT_OFFSET}")
            out.append(f"frontimage[{layout}][0][0][0][0][{season}]={name}.{2 + season}.{layout},{DEPOT_OFFSET}")
    return NL.join(out) + NL


def dozo_dat_text(name):
    """土蔵（#1788。ADR 0063）の dat。1x1 で、シートの並びは町家と同じ（dozo.py）。夜の明かりは付けないので手前の絵は持たない。
    人のいない蔵なので passengers=0・maintenance=0"""
    out = _head(f"# AMI: {name}（CC BY 4.0）。土蔵。シートは blender/render.py が描く（dozo.py）", "building", name,
                EMBANKMENT_BUILDING_VALUES["intro_year"], before=["type=cur"],
                after=["dims=1,1,4", "passengers=0", "maintenance=0", "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={catalog.DOZO_COST}"])
    for layout in range(4):
        for season in (0, 1):
            out.append(f"backimage[{layout}][0][0][0][0][{season}]={name}.{season}.{layout},{DEPOT_OFFSET}")
    return NL.join(out) + NL


def slope_dat_text(name):
    """坂の宅地の掘り込み車庫と玄関階段（#2106。ADR 0079）の dat。1x1 で、シートの並びは土蔵と同じ（slope_garage.py）。
    夜の灯は奥の絵の特別な色だけで、手前の絵は持たない。人は住まないので passengers=0・maintenance=0"""
    _kind, cost, intro_year = catalog.SLOPE_BUILDINGS[name]
    out = _head(f"# AMI: {name}（CC BY 4.0）。坂の下の段の升に建てる掘り込み車庫・玄関階段。シートは blender/render.py が描く（slope_garage.py）", "building", name,
                intro_year, before=["type=cur"],
                after=["dims=1,1,4", "passengers=0", "maintenance=0", "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={cost}"])
    for layout in range(4):
        for season in (0, 1):
            out.append(f"backimage[{layout}][0][0][0][0][{season}]={name}.{season}.{layout},{DEPOT_OFFSET}")
    return NL.join(out) + NL


def farmhouse_dat_text(name):
    """農家の母屋（#1789。ADR 0065）の dat。シートの列は（向き × 向きの中のマス。マスは y・x の小さい順）、行は季節（夏・秋・冬・春・雪の順。本体の並び。farmhouse.py）。
    夜の明かりは窓の特別な色だけで、手前の絵は持たない。住む家なので町家と同じく passengers=0、maintenance=0"""
    _kind, (w, h) = catalog.FARMHOUSE_BUILDINGS[name]
    n = w * h
    out = _head(f"# AMI: {name}（CC BY 4.0）。農家の母屋。シートは blender/render.py が描く（farmhouse.py）", "building", name,
                EMBANKMENT_BUILDING_VALUES["intro_year"], before=["type=cur"],
                after=[f"dims={w},{h},4", "passengers=0", "maintenance=0", "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={catalog.FARMHOUSE_COST}"])
    for layout in range(4):
        sw, sh = (w, h) if layout % 2 == 0 else (h, w)
        for i, (y, x) in enumerate((y, x) for y in range(sh) for x in range(sw)):
            for season in range(catalog.GREENERY_SEASONS):
                out.append(f"backimage[{layout}][{y}][{x}][0][0][{season}]={name}.{season}.{layout * n + i},{DEPOT_OFFSET}")
    return NL.join(out) + NL


def market_dat_text(name):
    """漁港の荷さばき場（#1645）の dat。1x1 で、シートの列は layout（海の側が南・東・北・西）、
    行は 夏の奥・雪の奥・夏の夜の灯（手前の絵・半透明）・雪の夜の灯（market.py）。名所の道具にしか出ないのでアイコン・カーソルは持たない"""
    out = _head(f"# AMI: {name}（CC BY 4.0）。漁港の荷さばき場。シートは blender/render.py が描く（market.py）", "building", name,
                EMBANKMENT_BUILDING_VALUES["intro_year"], before=["type=cur"],
                after=["dims=1,1,4", *catalog.visitor_lines(name), "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={catalog.MARKET_COST}"])
    for layout in range(4):
        for season in (0, 1):
            out.append(f"backimage[{layout}][0][0][0][0][{season}]={name}.{season}.{layout},{OFFSET}")
            out.append(f"frontimage[{layout}][0][0][0][0][{season}]={name}.{2 + season}.{layout},{OFFSET}")
    return NL.join(out) + NL


# 高圧の送電線の地上の 5 種（#1523。ADR 0055）。cost・maintenance は dat の値（100 が 1 cr）。
# topspeed は 1000 + 電圧（kV）。送る量には効かず、敷き替えの順になる。本体は topspeed の最も小さい送電線を「既定の送電線」にして
# 送電線の橋や橋を外した跡に使うので、pak128 の Powerline（999）より大きくして、既定を pak128 のままにする。アイコンの数字は電圧を出す
# 登場年: 66kV の鉄塔は鬼怒川水力電気の 66kV 送電（1911）、275kV は関西の 275kV の送電開始（1952）、500kV は東京電力の房総線の 500kV 運用（1973）。
# 鋼管柱の 1970 は出どころの無い見込み。赤白は 500kV と同じ年にした
POWER_LINE_VALUES = {
    "66p": dict(intro_year=1970, cost=24000, maintenance=14, topspeed=1066),
    "66": dict(intro_year=1911, cost=20000, maintenance=15, topspeed=1066),
    "275": dict(intro_year=1952, cost=35000, maintenance=25, topspeed=1275),
    "500": dict(intro_year=1973, cost=60000, maintenance=40, topspeed=1500),
    "500r": dict(intro_year=1973, cost=60000, maintenance=40, topspeed=1500),
}
# 送電線の dat のキー → シートの (行, 列)。夏の行に 4 を足すと雪（power.py の CELLS）
POWER_LINE_KEYS = (
    ("image[ns]", 0, 0), ("image[ew]", 0, 1), ("diagonal[nw]", 0, 2), ("diagonal[sw]", 0, 3), ("diagonal[ne]", 0, 4),
    ("diagonal[se]", 0, 5), ("image[-]", 0, 6), ("image[n]", 1, 0), ("image[e]", 1, 1), ("image[s]", 1, 2), ("image[w]", 1, 3),
    ("image[ne]", 1, 4), ("image[nw]", 1, 5), ("image[se]", 1, 6), ("image[sw]", 1, 7), ("image[nse]", 2, 0), ("image[new]", 2, 1),
    ("image[nsw]", 2, 2), ("image[sew]", 2, 3), ("image[nsew]", 2, 4), ("imageup[12]", 3, 0), ("imageup[9]", 3, 1),
    ("imageup[3]", 3, 2), ("imageup[6]", 3, 3), ("imageup2[12]", 3, 4), ("imageup2[9]", 3, 5), ("imageup2[3]", 3, 6), ("imageup2[6]", 3, 7))


def power_line_dat_text(name):
    """高圧の送電線（#1523）の dat。waytype=power の way。アイコン・カーソルは icons.py が書く"""
    v = POWER_LINE_VALUES[catalog.POWER_LINES[name]]
    def offset(r=None, c=None):
        return f"{-64 * sheet_settings.SCALE},{-(96 + catalog.POWER_LINE_LOWER.get((r, c), 0)) * sheet_settings.SCALE}"

    out = _head(f"# AMI: {name}（CC BY 4.0）。高圧の送電線。シートは blender/render.py が描く（power.py）", "way", name, v["intro_year"],
                after=[*_way_values(dict(v, waytype="power")), "system_type=0", f"icon=> {name}.0.7", f"cursor={name}.2.6,{offset()}"])
    for snow in (0, 1):
        out += [f"{key}[{snow}]={name}.{r + 4 * snow}.{c},{offset(r, c)}" for key, r, c in POWER_LINE_KEYS]
    return NL.join(out) + NL


# 景観用の送電線（#1767。ADR 0055）: monorail_track の高架の way。topspeed は 1 にする: 道具は ctrl なしなら速い way を残すので、この線を
# 本物のモノレールの way の上に引いても置き換わらない（simtool.cc の calc_route の set_keep_existing_faster_ways）。本体の既定のモノレールの way の
# 候補にはなるが、既定はモノレールのタブを出すかの判断にしか使われない（bauer/wegbauer.cc の set_default、gui の default_monorail）。費用と維持費は今の同じ電圧の送電線と同じ
POWER_SCENIC_VALUES = {"66": dict(intro_year=1911, cost=20000, maintenance=15, topspeed=1),
                       "275": dict(intro_year=1952, cost=35000, maintenance=25, topspeed=1),
                       "275high": dict(intro_year=1952, cost=35000, maintenance=25, topspeed=1)}
POWER_SCENIC_TOWER_COST = {"66": 8000, "275": 14000, "275high": 14000}   # 引き込みの標識（#1933）もこの値段
# dat のキー → シートの (行, 列)。夏の行に 4 を足すと雪（power_scenic.py の CELLS）。斜めの列の絵は、北東・北西が電線だけ（鉄塔が 1 つおき。#1857）で、単独の曲がりは鉄塔つきのまま
POWER_SCENIC_KEYS = tuple((k, r, c) for k, r, c in POWER_LINE_KEYS if not k.startswith("diagonal")) + tuple(
    (f"diagonal[{d}]", r, c) for d, r, c in (("ne", 0, 4), ("nw", 0, 5), ("se", 1, 6), ("sw", 1, 7)))


def power_scenic_dat_text(name):
    """景観用の送電線（#1767）の way の dat。高架の升は地面より上にあるので、位置合わせを 32px 下げて、地上の線と同じ高さに描く"""
    v = POWER_SCENIC_VALUES[catalog.POWER_SCENIC[name]]
    def offset(r=None, c=None):
        return f"{-64 * sheet_settings.SCALE},{-(64 + catalog.POWER_LINE_LOWER.get((r, c), 0)) * sheet_settings.SCALE}"

    out = _head(f"# AMI: {name}（CC BY 4.0）。景観用の送電線。シートは blender/render.py が描く（power_scenic.py）", "way", name, v["intro_year"],
                after=[*_way_values(dict(v, waytype="monorail_track")), "system_type=1", "clip_below=0",
                       f"icon=> {name}.0.7", f"cursor={name}.2.6,{offset()}"])
    for snow in (0, 1):
        out += [f"{key}[{snow}]={name}.{r + 4 * snow}.{c},{offset(r, c)}" for key, r, c in POWER_SCENIC_KEYS]
    return NL.join(out) + NL


def power_scenic_tower_dat_text(name):
    """景観用の鉄塔の標識の dat。標識は image[0]=北・[1]=南・[2]=西・[3]=東で、直線のマスは 2 向きとも描くので、片方にだけ鉄塔を置く"""
    offset = f"{-64 * sheet_settings.SCALE},{-64 * sheet_settings.SCALE}"
    out = _head(f"# AMI: {name}（CC BY 4.0）。景観用の送電線の鉄塔。シートは blender/render.py が描く（power_scenic.py）", "roadsign", name,
                POWER_SCENIC_VALUES[catalog.POWER_SCENIC_TOWERS[name]]["intro_year"], before=["waytype=monorail_track"],
                after=[f"cost={POWER_SCENIC_TOWER_COST[catalog.POWER_SCENIC_TOWERS[name]]}", "offset_left=0",
                       f"icon=> {name}.0.2", f"cursor={name}.0.3,{offset}"])
    out += [f"image[0]={name}.0.0,{offset}", "image[1]=-", f"image[2]={name}.0.1,{offset}", "image[3]=-"]
    return NL.join(out) + NL


def power_scenic_lead_dat_text(name):
    """末端の鉄塔から隣の変電設備へ電線を引き込む標識（#1933）の dat。絵は frontimage[] だけに置く: 本体は frontimage を、向きが 1 つの標識
    （行き止まり）でだけ使うので、直線のマスでは何も出ない（obj/roadsign.cc の calc_image）。番号は [0]=北・[1]=南・[2]=西・[3]=東（電線の来る辺）"""
    offset = f"{-64 * sheet_settings.SCALE},{-64 * sheet_settings.SCALE}"
    out = _head(f"# AMI: {name}（CC BY 4.0）。景観用の送電線の引き込み。シートは blender/render.py が描く（power_scenic.py）", "roadsign", name,
                POWER_SCENIC_VALUES[catalog.POWER_SCENIC_LEADS[name]]["intro_year"], before=["waytype=monorail_track"],
                after=[f"cost={POWER_SCENIC_TOWER_COST[catalog.POWER_SCENIC_LEADS[name]]}", "offset_left=0",
                       f"icon=> {name}.0.4", f"cursor={name}.0.5,{offset}"])
    for i in range(4):
        out += [f"image[{i}]=-", f"frontimage[{i}]={name}.0.{i},{offset}"]
    return NL.join(out) + NL


# 送電線の橋・坑口・洞道（#1523。ADR 0055）。topspeed は 275kV の線と同じ 1275: 線の無い所へ橋を架けたとき、本体は「橋の topspeed を超えない
# 一番速い線」を端に敷くので（bauer/brueckenbauer.cc）、275kV の線になる。pak128 の橋・トンネル（999）の道具が選ぶ線は変わらない
# 地下の維持費は 700（pak128 の PowerTunnel）より大きくする: 地下に変電所を建てると、本体は維持費の最も低い送電線のトンネルを選ぶ（simtool.cc）
POWER_SPAN_VALUES = {"bridge": dict(intro_year=1952, cost=60000, maintenance=30, topspeed=1275),
                     "under": dict(intro_year=1952, cost=90000, maintenance=710, topspeed=1275)}
# 橋の dat のキー（頭の front を除く）→ シートの (行, 列)。夏の行に 2 を足すと雪（power.py の bridge_sheet）
POWER_BRIDGE_KEYS = (("image[ns]", 0, 0), ("image[ew]", 0, 1), *(
    (f"{kind}{two}[{d}]", row, 2 + 4 * k + i) for kind, row in (("start", 0), ("ramp", 1)) for k, two in enumerate(("", "2")) for i, d in enumerate("nsew")))
# 洞道の dat のキー → シートの (行, 列)。地下は雪が積もらないので、平らなマスは雪のキーも同じセル
POWER_UNDER_KEYS = tuple((f"{key}[{idx}]", 0, c) for c, keys in enumerate((
    ("image:-", "image:n", "image:s", "image:ns", "diagonal:nw", "diagonal:ne"), ("image:e", "image:w", "image:ew", "diagonal:sw", "diagonal:se"))) for key, idx in
    (k.split(":") for k in keys)) + tuple((f"image[{d}]", r, c) for r, c, d in (
        (0, 2, "ne"), (0, 3, "nw"), (0, 4, "se"), (0, 5, "sw"), (0, 6, "nse"), (0, 7, "new"), (1, 0, "nsw"), (1, 1, "sew"), (1, 2, "nsew")))
# 坂の絵: 地下の坂の洞道（#1672）。坑口を取り壊した跡の地上の坂にも同じ絵が出る（本体は坂の絵を傾きと雪だけで選ぶ）。行 2 = 夏・3 = 雪（同じ絵）
POWER_UNDER_SLOPES = tuple((f"imageup{two}[{idx}]", 2, 4 * k + i) for k, two in enumerate(("", "2")) for i, idx in enumerate(("12", "9", "3", "6")))


def _power_head(name, obj, what, v, after):
    return _head(f"# AMI: {name}（CC BY 4.0）。{what}。シートは blender/render.py が描く", obj, name, v["intro_year"], after=[*_way_values(dict(v, waytype="power")), *after])


def power_bridge_dat_text():
    """送電線の橋の dat。送電線の橋の奥の絵は地図に出ない（本体は 1 本目の way に渡すが、送電線は way ではない）ので、絵は手前の絵。
    奥のキーにも同じセルを書く: 本体は、2 段の坂の絵（start2）を持つかを奥の絵の有無で決める（descriptor/bridge_desc.cc の get_start）"""
    name, s = catalog.POWER_BRIDGE, sheet_settings.SCALE
    off = f"{-64 * s},{-96 * s}"
    out = _power_head(name, "bridge", "川や谷を越える送電線（power.py）", POWER_SPAN_VALUES["bridge"],
                      ["pillar_distance=0", "max_length=0", f"icon=> {name}.1.0", f"cursor={name}.1.1,{off}"])
    for snow in (0, 1):
        out += [f"{side}{key}[{snow}]={name}.{r + 2 * snow}.{c},{off}" for key, r, c in POWER_BRIDGE_KEYS for side in ("back", "front")]
        # makeobj が無いと警告するキー。橋脚は立てない（pillar_distance=0）ので空のセル、高い橋の途中（image2）は奥を書かないので使われない
        out += [f"frontpillar{two}[{d}][{snow}]={name}.3.0,{off}" for two in ("", "2") for d in "sw"]
        out += [f"frontimage2[{axis}][{snow}]={name}.{2 * snow}.{c},{off}" for c, axis in enumerate(("ns", "ew"))]
    return NL.join(out) + NL


def power_tunnel_dat_text():
    """地下への坑口の dat。車両が通らないので、絵は手前の絵 1 枚（奥は空のセル）。列は坂の高い側 n・w・s・e、行は夏・雪"""
    name, s = catalog.POWER_TUNNEL, sheet_settings.SCALE
    off = f"{-64 * s},{-96 * s}"
    out = _power_head(name, "tunnel", "地中の送電線の坑口（power_portal.py）", POWER_SPAN_VALUES["under"],
                      [f"way={catalog.POWER_UNDER}", f"icon=> {name}.2.0", f"cursor={name}.2.1,{off}"])
    for snow in (0, 1):
        for c, d in enumerate("nwse"):
            out += [f"backimage[{d}][{snow}]={name}.2.2,{off}", f"frontimage[{d}][{snow}]={name}.{snow}.{c},{off}"]
    return NL.join(out) + NL


def power_under_dat_text():
    """洞道の way の dat。ほかの地下の way と同じくアイコン・カーソルを持つ（持たない way は本体の一覧に登録されない）。
    system_type が地下なので、道具の窓にも、本体が pak128 の橋・トンネルの線を選ぶとき（weg_search の type_flat）の候補にも入らない"""
    name, s = catalog.POWER_UNDER, sheet_settings.SCALE
    off = f"{-64 * s},{-96 * s}"
    out = _power_head(name, "way", "地中の送電線の洞道（power_portal.py）", POWER_SPAN_VALUES["under"],
                      [f"system_type={catalog.UNDERGROUND_SYSTEM_TYPE}", f"icon=> {name}.1.3", f"cursor={name}.1.4,{off}"])
    for snow in (0, 1):
        out += [f"{key}[{snow}]={name}.{r}.{c},{off}" for key, r, c in POWER_UNDER_KEYS]
        out += [f"{key}[{snow}]={name}.{r + snow}.{c},{off}" for key, r, c in POWER_UNDER_SLOPES]
    return NL.join(out) + NL


# 登場の年は推定（power.md）
POWER_YARD_INTRO_YEAR = 1950


def power_yard_dat_text(name):
    """変電設備（#1523。ADR 0055）の dat。見た目だけの建物で、電気はつながない。シートの列は（向き × 向きの中のマス。マスは y・x の小さい順）、
    行は 夏の奥・雪の奥・夏の足元の光（手前の絵・半透明）・雪の足元の光（power_yard.py）。名所の道具にしか出ないのでアイコン・カーソルは持たない"""
    _kind, n, cost = catalog.POWER_YARDS[name]
    out = _head(f"# AMI: {name}（CC BY 4.0）。見た目だけの変電設備。シートは blender/render.py が描く（power_yard.py）", "building", name,
                POWER_YARD_INTRO_YEAR, before=["type=cur"],
                after=[f"dims={n},{n},{catalog.POWER_YARD_LAYOUTS}", "passengers=0", "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={cost}"])
    for layout in range(catalog.POWER_YARD_LAYOUTS):
        for i, (y, x) in enumerate((y, x) for y in range(n) for x in range(n)):
            for season in (0, 1):
                out.append(f"backimage[{layout}][{y}][{x}][0][0][{season}]={name}.{season}.{layout * n * n + i},{DEPOT_OFFSET}")
                out.append(f"frontimage[{layout}][{y}][{x}][0][0][{season}]={name}.{2 + season}.{layout * n * n + i},{DEPOT_OFFSET}")
    return NL.join(out) + NL


def onsen_dat_text(name):
    """湯けむり・足湯・源泉のやぐら（#1509。ADR 0053）の dat。シートの列は向き、行は 夏の奥・雪の奥・夏の湯気（手前の絵のコマ 0〜7）・雪の湯気（同）。
    onsen.py。名所の道具にしか出ないのでアイコン・カーソルは持たない"""
    _kind, cost = catalog.ONSEN_BUILDINGS[name]
    n = catalog.ONSEN_FRAMES
    out = _head(f"# AMI: {name}（CC BY 4.0）。温泉街の湯けむりの出る物。シートは blender/render.py が描く（onsen.py）", "building", name,
                EMBANKMENT_BUILDING_VALUES["intro_year"], before=["type=cur"],
                after=[f"dims=1,1,{catalog.ONSEN_LAYOUTS}", *catalog.visitor_lines(name), "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={cost}",
                       f"animation_time={catalog.ONSEN_FRAME_MS}"])
    for layout in range(catalog.ONSEN_LAYOUTS):
        for season in (0, 1):
            out.append(f"backimage[{layout}][0][0][0][0][{season}]={name}.{season}.{layout},{DEPOT_OFFSET}")
            for phase in range(n):
                out.append(f"frontimage[{layout}][0][0][0][{phase}][{season}]={name}.{2 + season * n + phase}.{layout},{DEPOT_OFFSET}")
    return NL.join(out) + NL


def greenery_dat_text(name, what="公園や広場の植え込み", module="sheetlib の greenery.py"):
    """草花の植え込み・低木の寄せ植え（#1461）・木立（#1462。ADR 0049）・杉林（#1800）・雪囲い・雪の山（#2188）の dat。シートの列は layout（絵の版の違い。雪囲いと雪の山は向き）、行は季節（夏・秋・冬・春・雪の順。本体の並び）。
    費用は盛土の建物と同じ。名所の道具にしか出ないのでアイコン・カーソルは持たない"""
    v = EMBANKMENT_BUILDING_VALUES
    layouts = catalog.GREENERY_LAYOUTS
    out = _head(f"# AMI: {name}（CC BY 4.0）。{what}。シートは blender/render.py が描く（{module}）", "building", name,
                v["intro_year"], before=["type=cur"],
                after=[f"dims=1,1,{layouts}", "passengers=0", "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={v['cost']}"])
    for layout in range(layouts):
        for season in range(catalog.GREENERY_SEASONS):
            out.append(f"backimage[{layout}][0][0][0][0][{season}]={name}.{season}.{layout},{OFFSET}")
    return NL.join(out) + NL


def riverside_dat_text(name, size, cost, passengers, source="riverside_ground.py"):
    """河川敷のグラウンド（3x3。列 = x + y*3、行 = 向き*2 + 季節）と、バックネット・ゴール・テント（1x1。列 = 向き、行 = 季節）の dat（#2251・#2262）。名所の道具にしか出ないのでアイコン・カーソルは持たない"""
    out = _head(f"# AMI: {name}（CC BY 4.0）。河川敷の運動場。シートは blender/render.py が描く（{source}）", "building", name,
                catalog.RIVERSIDE_INTRO_YEAR, before=["type=cur"],
                after=[f"dims={size},{size},{catalog.RIVERSIDE_LAYOUTS}", f"passengers={passengers}", *(["maintenance=0"] if passengers else []), "chance=0",
                       "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={cost}"])
    for layout in range(catalog.RIVERSIDE_LAYOUTS):
        for y in range(size):
            for x in range(size):
                for season in range(2):
                    row = layout * 2 + season if size > 1 else season
                    col = x + y * size if size > 1 else layout
                    out.append(f"backimage[{layout}][{y}][{x}][0][0][{season}]={name}.{row}.{col},{DEPOT_OFFSET}")
    return NL.join(out) + NL


def airport_fence_dat_text(name, layouts):
    """空港の外周の柵（#2083。ADR 0074）の dat。シートの列は向き（直線 = 2 つ、角と端 = 4 つ）、行は季節（夏・雪）。
    向きは、地図を回したときに本体が番号を 1 つ戻す順に合わせる（airport_fence.py）。費用は盛土の建物と同じ。名所の道具にしか出ないのでアイコン・カーソルは持たない"""
    v = EMBANKMENT_BUILDING_VALUES
    out = _head("# AMI: 空港の外周の柵（CC BY 4.0）。シートは blender/render.py が描く（airport_fence.py）", "building", name,
                v["intro_year"], before=["type=cur"],
                after=[f"dims=1,1,{layouts}", "passengers=0", "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={v['cost']}"])
    for layout in range(layouts):
        for season in range(2):
            out.append(f"backimage[{layout}][0][0][0][0][{season}]={name}.{season}.{layout},{OFFSET}")
    return NL.join(out) + NL


def rail_material_dat_text(name, layouts):
    """鉄道の資材置き場（#2123）の dat。シートの列は向き 2 つ、行は季節（夏・雪）。費用は盛土の建物と同じ。名所の道具にしか出ないのでアイコン・カーソルは持たない"""
    v = EMBANKMENT_BUILDING_VALUES
    out = _head("# AMI: 鉄道の資材置き場（CC BY 4.0）。シートは blender/render.py が描く（rail_material_yard.py）", "building", name,
                v["intro_year"], before=["type=cur"],
                after=[f"dims=1,1,{layouts}", "passengers=0", "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={v['cost']}"])
    for layout in range(layouts):
        for season in range(2):
            out.append(f"backimage[{layout}][0][0][0][0][{season}]={name}.{season}.{layout},{OFFSET}")
    return NL.join(out) + NL


def rail_signal_box_dat_text(name, layouts):
    """鉄道の信号扱所（#2124）の dat。シートの列は向き 4 つ（正面が南・東・北・西）、行は季節（夏・雪）。費用は資材置き場と同じ。名所の道具にしか出ないのでアイコン・カーソルは持たない"""
    v = EMBANKMENT_BUILDING_VALUES
    out = _head("# AMI: 鉄道の信号扱所（CC BY 4.0）。シートは blender/render.py が描く（signal_box.py）", "building", name,
                v["intro_year"], before=["type=cur"],
                after=[f"dims=1,1,{layouts}", "passengers=0", "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={v['cost']}"])
    for layout in range(layouts):
        for season in range(2):
            out.append(f"backimage[{layout}][0][0][0][0][{season}]={name}.{season}.{layout},{OFFSET}")
    return NL.join(out) + NL


def worksite_dat_text(name, layouts):
    """工事現場の重機の区画（#2152）の dat。シートの列は向き 4 つ、行は夏・雪の奥の絵と、夏・雪の投光器の光（手前の絵）。費用は盛土の建物と同じ。
    名所の道具にしか出ないのでアイコン・カーソルは持たない"""
    v = EMBANKMENT_BUILDING_VALUES
    out = _head("# AMI: 工事現場の重機の区画（CC BY 4.0）。シートは blender/render.py が描く（construction_yard.py）", "building", name,
                v["intro_year"], before=["type=cur"],
                after=[f"dims=1,1,{layouts}", "passengers=0", "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={v['cost']}"])
    for layout in range(layouts):
        for season in range(2):
            out.append(f"backimage[{layout}][0][0][0][0][{season}]={name}.{season}.{layout},{OFFSET}")
            out.append(f"frontimage[{layout}][0][0][0][0][{season}]={name}.{2 + season}.{layout},{OFFSET}")
    return NL.join(out) + NL


def worksite_office_dat_text(name, layouts, lit):
    """工事現場の土砂の山と現場事務所（#2153）の dat。並びは重機の区画と同じで、lit（事務所）だけ投光器の光（手前の絵）を持つ。費用は盛土の建物と同じ。
    名所の道具にしか出ないのでアイコン・カーソルは持たない"""
    v = EMBANKMENT_BUILDING_VALUES
    out = _head("# AMI: 工事現場の土砂の山と現場事務所（CC BY 4.0）。シートは blender/render.py が描く（worksite_office.py）", "building", name,
                v["intro_year"], before=["type=cur"],
                after=[f"dims=1,1,{layouts}", "passengers=0", "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={v['cost']}"])
    for layout in range(layouts):
        for season in range(2):
            out.append(f"backimage[{layout}][0][0][0][0][{season}]={name}.{season}.{layout},{OFFSET}")
            if lit:
                out.append(f"frontimage[{layout}][0][0][0][0][{season}]={name}.{2 + season}.{layout},{OFFSET}")
    return NL.join(out) + NL


def airport_windsock_dat_text(name, layouts):
    """空港の吹き流し（#2092。ADR 0074）の dat。シートの列は筒の流れる向き（南・東・北・西。建てる欄の「南向き…」と合う順）、行は季節（夏・雪）。
    費用は盛土の建物と同じ。名所の道具にしか出ないのでアイコン・カーソルは持たない"""
    v = EMBANKMENT_BUILDING_VALUES
    out = _head("# AMI: 空港の吹き流し（CC BY 4.0）。シートは blender/render.py が描く（airport_windsock.py）", "building", name,
                v["intro_year"], before=["type=cur"],
                after=[f"dims=1,1,{layouts}", "passengers=0", "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={v['cost']}"])
    for layout in range(layouts):
        for season in range(2):
            out.append(f"backimage[{layout}][0][0][0][0][{season}]={name}.{season}.{layout},{OFFSET}")
    return NL.join(out) + NL


def paddy_dat_text(name, what="季節で替わる田んぼ", module="paddy.py"):
    """田んぼ（#1761。ADR 0063）と、同じ並びの畑・茶畑（#1786）。シートの列は layout（畦の向き。paddy.py）、行は季節（夏・秋・冬・春・雪の順。本体の並び）。
    人のいない土地なので passengers=0・chance=0・maintenance=0。名所の道具にしか出ないのでアイコン・カーソルは持たない"""
    layouts = catalog.PADDY_LAYOUTS
    out = _head(f"# AMI: {name}（CC BY 4.0）。{what}。シートは blender/render.py が描く（{module}）", "building", name,
                EMBANKMENT_BUILDING_VALUES["intro_year"], before=["type=cur"],
                after=[f"dims=1,1,{layouts}", "passengers=0", "maintenance=0", "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={EMBANKMENT_BUILDING_VALUES['cost']}"])
    for layout in range(layouts):
        for season in range(catalog.GREENERY_SEASONS):
            out.append(f"backimage[{layout}][0][0][0][0][{season}]={name}.{season}.{layout},{OFFSET}")
    return NL.join(out) + NL


# 斜張橋に見せる補助の way（#382。ADR 0019）: maglev_track の高架の way。速さ 1（本線のリニアが端につながっても速く走れない）。
# 費用・維持費は 1 タイルあたりで、線路の壁と同じ値
STAYED_VALUES = dict(waytype="maglev_track", cost=3000, maintenance=60, intro_year=1900, topspeed=1)
# 絵の並び（土台の段 sheet_rows.STAYED_BASES と対）: 西→東（南北は北→南）のタイルの順のキー。行は 東西・南北、季節は 2 行下
STAYED_KEYS = (("image[e]", "imageup[9]", "imageup2[6]", "image[ew]", "imageup2[9]", "imageup[6]", "image[w]"),
               ("image[s]", "imageup[12]", "imageup2[3]", "image[ns]", "imageup2[12]", "imageup[3]", "image[n]"))
# 敷き方に無い向き（曲がり・T字・十字・1 タイル）は絵を持たない
STAYED_UNUSED = ("[-]", "[ne]", "[nw]", "[se]", "[sw]", "[nse]", "[new]", "[nsw]", "[sew]", "[nsew]")


# 段とキーの対応: 段のあるタイルは平らな絵（image）、段 0 のタイルは坂の絵で、坂の高さは隣のタイルの高いほうの段（1 は imageup、2 は imageup2）
for _keys in STAYED_KEYS:
    assert len(_keys) == len(sheet_rows.STAYED_BASES), f"斜張橋のキーの数が段の数と違う: {_keys}"
    for _i, (_key, _base) in enumerate(zip(_keys, sheet_rows.STAYED_BASES)):
        _kind = "image" if _base else {1: "imageup", 2: "imageup2"}.get(max(sheet_rows.STAYED_BASES[_i - 1], sheet_rows.STAYED_BASES[_i + 1]))
        assert _kind, f"斜張橋の {_i} 番目のタイル（段 0）の隣の段が 1 でも 2 でもない: {sheet_rows.STAYED_BASES}"
        assert _key.startswith(_kind + "["), f"斜張橋の {_i} 番目のタイルのキー {_key} が土台の段と合わない（{_kind} のはず）"


STAYED_ICON_CELL = _cell(sheet_rows.STAYED_ICON_CELL)
STAYED_CURSOR_CELL = _cell(sheet_rows.STAYED_CURSOR_CELL)


def stayed_dat_text(name, host, side):
    """斜張橋に見せる way の dat。シートの行は 夏の東西・夏の南北・雪の東西・雪の南北、列がタイル。アイコン・カーソルは sheet_rows の STAYED_ICON_CELL・STAYED_CURSOR_CELL"""
    v = STAYED_VALUES
    label = f"{'線路' if host == 'rail' else '道路'}の高架の{'手前（南・東の列）' if side == 'front' else '奥（北・西の列）'}"
    out = _head(f"# AMI: {name}（CC BY 4.0）。斜張橋に見せる補助の way（{label}）。シートは blender/render.py が描く",
                "way", name, v["intro_year"],
                after=[f"waytype={v['waytype']}", f"cost={v['cost']}", f"maintenance={v['maintenance']}", f"topspeed={v['topspeed']}",
                       "system_type=1", f"icon=> {name}.{STAYED_ICON_CELL}", f"cursor={name}.{STAYED_CURSOR_CELL},{OFFSET}"])
    for season in (0, 1):
        for direction, keys in enumerate(STAYED_KEYS):
            for tile, key in enumerate(keys):
                out.append(f"{key}[{season}]={name}.{season * 2 + direction}.{tile},{OFFSET}")
        # つながりの無い 1 タイルは主塔のある真ん中のタイルの絵（置き間違いが見えるように。makeobj は image[-] の有無で雪の絵の有無を見る）
        out.append(f"image[-][{season}]={name}.{season * 2}.3,{OFFSET}")
        out += [f"image{idx}[{season}]=-" for idx in STAYED_UNUSED if idx != "[-]"]
    return NL.join(out) + NL


# 多車線と交差点の路面表示の way（#187。ADR 0012）: 道路に重ねて敷く白線と路面の way。waytype は橋脚と同じ tram_track、速さ 1
# （路面軌道・線路とつながっても速く走れない。車の速さは変わらない）。値は橋脚・盛土と同じ（ADR 0012）
MARKING_VALUES = dict(waytype="tram_track", cost=1000, maintenance=100, intro_year=1900, topspeed=1)
# 種類 → 絵のあるセル・雪の絵を持つか: tools/blender/marking_kinds.py の KINDS（描く側の sheetlib の marking.py も同じ表を読む。#352）。
# ほかの形（平地の形・坂）は図のセル（marking_kinds.HINT）。雪の絵は MARKING_ROWS 行下
MARKING_ROWS = sheet_rows.MARKING_ROWS


# 傷んだ路面と路肩の草（catalog.ROAD_WEARS。#1517）: 一般道路に重ねる路面軌道の道具の way。維持費は無し、草だけの物は半分の値段
ROAD_WEAR_VALUES = dict(MARKING_VALUES, maintenance=0)
ROAD_WEEDS_VALUES = dict(ROAD_WEAR_VALUES, cost=500)


def road_wear_dat_text(name):
    """傷んだ路面と路肩の草の dat。セルは一般道路と同じ並び（IMAGES の全部）で、雪の絵（[1]）は catalog.ROAD_WEAR_SNOW_ROWS 行下"""
    v = ROAD_WEAR_VALUES if catalog.ROAD_WEARS[name].wear else ROAD_WEEDS_VALUES
    out = _head(f"# AMI: {name}（CC BY 4.0）。道路に重ねて敷く傷んだ路面・路肩の草・ひびの way（#1517・#1674）。シートは blender/render.py が描く（worn_road.py）",
                "way", name, v["intro_year"],
                after=[*_way_values(v), "system_type=0", f"icon=> {name}.0.0", f"cursor={name}.0.1,{OFFSET}"])
    for season in (0, 1):
        out += [f"{key}{idx}[{season}]={name}.{row + season * catalog.ROAD_WEAR_SNOW_ROWS}.{col},{OFFSET}" for key, idx, row, col in IMAGES]
    return NL.join(out) + NL


# 急な坂の滑り止め舗装（#2105）: 速さは、本物の路面軌道を敷くと置き換わるように低くする（速い way は、Ctrl を押さないと残る。ADR 0077）
ANTISLIP_VALUES = dict(MARKING_VALUES, cost=3000, maintenance=0, topspeed=10)


def antislip_dat_text(name):
    """滑り止め舗装の dat。絵は 2 段の坂の 4 向き（imageup2）だけで、ほかは全部 - を書く（キーを省くと欄が詰まり、1 段の坂にも出る。#2105）"""
    v = ANTISLIP_VALUES
    out = _head(f"# AMI: {name}（CC BY 4.0）。急な坂の道路に重ねて敷く滑り止め舗装（#2105）。シートは blender/render.py が描く（antislip.py）",
                "way", name, v["intro_year"],
                after=[*_way_values(v), "system_type=0", f"icon=> {name}.0.0", f"cursor={name}.0.1,{OFFSET}"])
    for season in (0, 1):
        for key, idx, row, col in IMAGES:
            cell = f"{name}.{row + season * catalog.ROAD_WEAR_SNOW_ROWS}.{col},{OFFSET}" if key == "imageup2" else "-"
            out.append(f"{key}{idx}[{season}]={cell}")
    return NL.join(out) + NL


def road_wall_clear_dat_text(name):
    """絵の無い道路の壁（#706）。値は道路の壁と同じ。どの向きの絵も空（-）で、アイコンとカーソルだけを持つ"""
    v = WALL_VALUES
    out = _wayobj_head(f"# AMI: {name}（CC BY 4.0）。絵の無い道路の壁の way-object。壁の隣の、壁を置きたくないマスに置いて、端の壁を隠す",
                       name, v, "road", "road", name)
    out += [f"{face}{WAYOBJ_KEYS[key]}{idx}=-" for key, idx, _row, _col in _wayobj_images()
            if not (key == "image" and idx in SWITCH_IDX) for face in ("back", "front")]
    return NL.join(out) + NL


# 道具の列の後ろへ回す路面表示（#1677。特別な場面だけで使う部品）: 種類 → 登場月。列は「速さ → 登場年月 → 名前」の順（本体の bauer/wegbauer.cc の
# compare_ways）で、路面表示はどれも速さ 1・1900 年なので、登場月だけで後ろへ回せる。2 = T 字の役割と閉じた側、3 = 左折バイパス（仲間でまとまるように分ける）
MARKING_LATE = {
    **{k: 2 for k in ("junction2_ts", "junction2_tb", "junction4_in_t", "junction4_out_ts", "junction4_e",
                      "junction6_in_t", "junction6_in_tb", "junction6_m_tb", "junction6_e",
                      "junction6_cl_n", "junction6_cl_e", "junction6_cl_s", "junction6_cl_w")},
    **{k: 3 for k in ("bypass_a", "bypass_b", *marking_kinds.BYPASS_SINGLE,
                      "junction4_in_bp", "junction4_out_bp", "junction6_in_bp", "junction6_out_bp")},
}
assert set(MARKING_LATE) <= set(marking_kinds.KINDS), "MARKING_LATE に無い種類がある（#1677）"


def marking_dat_text(name, kind):
    """路面表示の way の dat。曲がりは曲がりのセル（斜めの絵は、曲がりと斜めを持つ種類だけ。#564）、分岐の絵は T字・十字のセル（PIER_SWITCH）。
    雪の絵（[1]）は夏と同じセル（車道は除雪した想定で、路面・白線は夏と同じ。路肩の雪は下の道路の絵。ADR 0012）。
    marking_kinds の snow の種類だけは、MARKING_ROWS 行下の雪のセル"""
    v = MARKING_VALUES
    cell = {(key, idx): (row, col) for key, idx, row, col in IMAGES}
    # 高架版のランプ側（#706）は手前の絵（frontimage）を持つ: 側壁がカメラの側のセルだけ絵があり、ほかは透明
    front = name in catalog.MARKINGS_ELEV
    snow_rows = sheet_rows.way_snow_rows(True) if front else MARKING_ROWS
    out = _head(f"# AMI: {name}（CC BY 4.0）。道路に重ねて敷く路面表示（白線と路面）の way。種類は {kind}。シートは blender/render.py が描く",
                "way", name, v["intro_year"], intro_month=MARKING_LATE.get(kind, 1),
                after=[*_way_values(v), "system_type=0", f"icon=> {name}.0.0", f"cursor={name}.0.1,{OFFSET}"])
    for season in (0, 1):
        for key, idx, row, col in IMAGES:
            if key == "diagonal" and (row, col) not in marking_kinds.KINDS[kind].cells:
                continue  # 斜めの絵を持つ種類（marking_kinds の DIAGONALS。#564）だけが diagonal を書く。ほかは本体が曲がりの絵を使う
            if key == "image" and idx in PIER_SWITCH:
                row, col = cell[("image", PIER_SWITCH[idx])]
            if (row, col) not in marking_kinds.KINDS[kind].cells:
                row, col = marking_kinds.HINT  # 絵の無い形・坂は「ここには置かない」の図（全種類・全キーで同じ 1 セル。#677）
            if season and kind in marking_kinds.SNOW_KINDS:
                row += snow_rows
            out.append(f"{key}{idx}[{season}]={name}.{row}.{col},{OFFSET}")
            if front and (row % snow_rows, col) != marking_kinds.HINT:
                out.append(f"front{key}{idx}[{season}]={name}.{row + FRONT_ROW}.{col},{OFFSET}")
    return NL.join(out) + NL

# 歩道の way（ami_sidewalk。#24）。waytype は iss の歩道（../refs/iss/src/util/sidewalk/ground.dat）と同じ water（docs/objects/roadside.md の「歩道の作り」）。
# 費用・維持費は橋脚と同じ考え方の小さい値。速さ 1 は橋脚と同じ
SIDEWALK_VALUES = dict(waytype="water", cost=1000, maintenance=20, intro_year=1900, topspeed=1)
# 道路の属性の歩道（catalog.SIDEWALK_ROADS。#1180）: 値は歩道と同じで waytype だけ道路。速さ 1 なので、Ctrl を押さずに車道に重ねて引くと車道が残る
SIDEWALK_ROAD_VALUES = dict(SIDEWALK_VALUES, waytype="road")
# 石段の路地（catalog.STONE_ALLEY）の速さは 2（#2126）。本体は踏切を速さだけで選ぶので、歩道（1）と分けて路地用の水路の踏切を持てる。
# 歩道の踏切（線路・狭軌・暗渠）の道の側も、路地が土の道の踏切に替わらないように同じ速さにする（歩道の 1 にも同じ物が選ばれる）
STONE_ALLEY_VALUES = dict(SIDEWALK_ROAD_VALUES, topspeed=2)
FOOT_CROSSING_SPEED = STONE_ALLEY_VALUES["topspeed"]
# 高架の歩道（ami_sidewalk_elev。#119）: 値は #110 の一覧（docs/objects/roadside.md の「歩道の作り」）。高架は地上の 2 倍
SIDEWALK_ELEV_VALUES = dict(SIDEWALK_VALUES, cost=2000, maintenance=40)
# 歩道の柵（ami_wall_sidewalk_<版>。#119）: water の way-object。値は #110 の一覧（壁と同じ。速さ 1000 は道路の壁と同じで、
# 電柱だけの物（#120、同じ速さ）と重ねると先に置いた方が残る。柵つきの電柱（速さ 1010）を重ねると置き換わる）
SIDEWALK_WALL_VALUES = dict(cost=3000, maintenance=60, intro_year=1900, topspeed=1000)
# 電柱（ami_sidewalk_pole_<版>。#120）: 値は #110 の一覧。柵つきの電柱（ami_wall_sidewalk_<版>_pole）は柵と電柱の和で、速さを柵より大きくし、
# 柵の上に Ctrl を押さずに重ねると柵つきの電柱に置き換わる（way-addon.md の 10 章）。電柱だけの物は柵と同じ速さで、柵とは置き換わらない
SIDEWALK_POLE_VALUES = dict(cost=1000, maintenance=20, intro_year=1900, topspeed=1000)
SIDEWALK_WALL_POLE_VALUES = dict(cost=4000, maintenance=80, intro_year=1900, topspeed=1010)
# 柵の上に柵つきの電柱を重ねると置き換わり、電柱だけでは置き換わらない関係（obj/wayobj.cc の extend_wayobj は速さの小さい方を置き換える）を守る
assert SIDEWALK_WALL_POLE_VALUES["topspeed"] > SIDEWALK_WALL_VALUES["topspeed"] == SIDEWALK_POLE_VALUES["topspeed"], "歩道の柵・電柱の速さの関係が崩れた（#120）"
# 道路の電柱（ami_road_pole_<版>。#662）: 値は歩道の電柱と同じ。速さを道路の壁と同じにするので、壁の上には Ctrl を押して重ねると置き換わり
# （道路の way-object は 1 タイルに 1 つ）、中央分離帯つきの壁（速さ 1010）を重ねると電柱が置き換わる
ROAD_POLE_VALUES = SIDEWALK_POLE_VALUES
# 歩道の生け垣（#693）: 速さは柵・電柱だけの版と同じ 1000（柵の上に重ねても柵が残る）
SIDEWALK_HEDGE_VALUES = dict(cost=1500, maintenance=30, intro_year=1900, topspeed=1000)
# 歩道の草花の帯（#1463）: 建設費と維持費は草花の植え込み（1 マス 10 cr・維持費なし）にそろえる。速さは生け垣と同じ（先に置いた方が残る）
SIDEWALK_FLOWER_VALUES = dict(SIDEWALK_HEDGE_VALUES, cost=1000, maintenance=0)
# 石灯籠・行灯の街灯（#1506）の dat の説明に使う呼び名。値は低い街灯と同じ
WA_LAMP_KINDS = {"kasuga": "石灯籠", "andon": "行灯の街灯"}
# 和風の歩道の柵（#1507）: 種類 → (dat の説明に使う呼び名, 値)。石の欄干は歩道の柵と同じ値、行灯つきは柵つきの電柱と同じ値
# （速さが上なので、石の欄干の上に Ctrl を押さずに重ねると行灯つきに置き換わる）
WA_RAILS = {"stone": ("石の欄干", SIDEWALK_WALL_VALUES), "log": ("丸太の柵", dict(SIDEWALK_WALL_VALUES, cost=2000, maintenance=40)),
            "stone_andon": ("石の欄干と行灯", SIDEWALK_WALL_POLE_VALUES)}
# 寺社の塀（#1715）: 種類 → (dat の説明に使う呼び名, 値)。速さは歩道の柵と同じ（重ねても先の物が残る）
TEMPLE_WALL_VALUES = {"tsuiji": ("築地塀", dict(SIDEWALK_WALL_VALUES, cost=5000, maintenance=100)),
                      "itabei": ("板塀", dict(SIDEWALK_WALL_VALUES, cost=2500, maintenance=50))}
# 歩道の街灯（#1182）: 低い灯の費用・維持費は、中央分離帯の街灯が灯柱 1 本に足す分（LIGHT_COST・LIGHT_MAINTENANCE。電柱と同じ値）。
# 3 灯で背の高い広場の灯は、生け垣・街路樹と同じ値。速さと登場年は、柵・電柱・生け垣・街路樹と同じ（重ねても、先に置いた方が残る）
FESTIVAL_LANTERN_VALUES = dict(SIDEWALK_WALL_VALUES, cost=1500, maintenance=30)  # 提灯の列（#2282）
SIDEWALK_LIGHT_LOW_VALUES = dict(SIDEWALK_HEDGE_VALUES, cost=LIGHT_COST, maintenance=LIGHT_MAINTENANCE)
SIDEWALK_LIGHT_VALUES = {"back": SIDEWALK_LIGHT_LOW_VALUES, "front": SIDEWALK_LIGHT_LOW_VALUES, "center": SIDEWALK_HEDGE_VALUES}
assert all(v["topspeed"] <= SIDEWALK_HEDGE_VALUES["topspeed"] for v in SIDEWALK_LIGHT_VALUES.values()), \
    "街灯が生け垣・街路樹より速いと、間をあける敷き方ができない（#1182）"
assert ROAD_POLE_VALUES["topspeed"] == WALL_VALUES["topspeed"] < DIVIDER_VALUES["topspeed"], "道路の電柱と壁の速さの関係が崩れた（#662）"
# 歩道の柵のセル（sheetlib の sidewalk_fence_sheet）: 歩道の way と同じ位置。カーブはシートのカーブのセル（行 2 の列 5〜8）で、斜めのキーは持たない
SIDEWALK_WALL_KEYS = ("image", "imageup", "imageup2")
# 歩道のシートにあるセル（sheetlib の sidewalk_sheet）。斜めの絵・分岐の絵は持たない（本体はカーブの絵を使う）
SIDEWALK_KEYS = ("image", "imageup", "imageup2")


def _season_way_images(sheet, keys, snow_rows, prefixes=("",)):
    """way の季節ごとの絵の行（歩道・空港・転車台）: IMAGES のうちキーが keys の物（分岐の絵は持たない）。雪の絵（[1]）は snow_rows 下の行。
    prefixes はキーの前に付ける語で、1 つのセルをそれぞれのキーに書く（転車台は手前の絵も同じセル）"""
    return [f"{prefix}{key}{idx}[{season}]={sheet}.{row + season * snow_rows}.{col},{OFFSET}"
            for season in (0, 1) for key, idx, row, col in IMAGES if key in keys and idx not in SWITCH_IDX for prefix in prefixes]


def beach_corner_dat_text(sheet, name):
    """海岸の角の地面の置物（#2218）の dat。image[坂の値][季節] を 0 から角の坂の最大まで並べる（本体は最初に欠けた番号で読むのを止める）。
    角でない坂は空の絵。distributionweight=0 は地図の生成で勝手に置かれないため。シートは列が坂（catalog.BEACH_CORNER_SLOPES の順）、行は夏・雪"""
    out = ["# AMI: 海岸の角の地面の置物（CC BY 4.0）。シートは blender/render.py が描く（beach_ground.py）",
           "obj=ground_obj", "# 名前は zz_ のまま変えない。v64_3_1 以前は、名前順の先頭の置物が重み 0 でも地図の生成で勝手に置かれる（ADR 0081）", f"name={name}", "copyright=AMI (CC BY 4.0)",
           "climates=water,desert,tropic,mediterran,temperate,tundra,rocky,arctic",
           "seasons=2", "distributionweight=0", "cost=0", "trees_on_top=0"]
    for slope in range(max(catalog.BEACH_CORNER_SLOPES) + 1):
        for season in range(2):
            image = f"{sheet}.{season}.{catalog.BEACH_CORNER_SLOPES.index(slope)},{OFFSET}" if slope in catalog.BEACH_CORNER_SLOPES else "-"
            out.append(f"image[{slope}][{season}]={image}")
    return "\n".join(out) + "\n"


def sidewalk_dat_text(name, sheet):
    """歩道の way の dat。カーブはシートのカーブのセル（行 2 の列 5〜8）。雪の絵（[1]）は SIDEWALK_SNOW_ROWS 下の行。
    高架の歩道（catalog.SIDEWALK_ELEV）は system_type=1 と高架の値。道路の属性の歩道（catalog.SIDEWALK_ROADS）は、
    絵の行が sheet（元の歩道のシート）を、アイコンとカーソルが自分の名前のシートを指す"""
    elevated = name == catalog.SIDEWALK_ELEV
    road = name in catalog.SIDEWALK_ROADS or name == catalog.STONE_ALLEY
    v = SIDEWALK_ELEV_VALUES if elevated else STONE_ALLEY_VALUES if name == catalog.STONE_ALLEY else \
        SIDEWALK_ROAD_VALUES if road else SIDEWALK_VALUES
    what = "高架の歩道の way（道路の高架の隣に敷く）" if elevated else \
        "幅の狭い石段の路地の way（道路の属性。道につながる。#2099）" if name == catalog.STONE_ALLEY else \
        f"道路の属性の歩道の way（橋脚と同じマスに敷ける。絵は {sheet} のシート）" if road else "道路の隣のタイルに敷く歩道の way"
    own = name if road else sheet
    out = _head(
        f"# AMI: {name}（CC BY 4.0）。{what}。シートは blender/render.py が描く",
        "way", name, v["intro_year"],
        after=[*_way_values(v), f"system_type={1 if elevated else 0}", f"icon=> {own}.0.0", f"cursor={own}.0.1,{OFFSET}"])
    out += _season_way_images(sheet, SIDEWALK_KEYS, sheet_rows.SIDEWALK_SNOW_ROWS)
    return NL.join(out) + NL


def snow_fence_dat_text(name):
    """防雪柵の way の dat（#2174）。値とシートの並びは歩道の way と同じで、斜めの絵（diagonal）も持つ"""
    v = SIDEWALK_VALUES
    out = _head(f"# AMI: {name}（CC BY 4.0）。道路・線路の隣のタイルに敷く防雪柵の way。シートは blender/render.py が描く", "way", name, v["intro_year"],
                after=[*_way_values(v), "system_type=0", f"icon=> {name}.0.0", f"cursor={name}.0.1,{OFFSET}"])
    images = _season_way_images(name, (*SIDEWALK_KEYS, "diagonal"), sheet_rows.SIDEWALK_SNOW_ROWS)
    out += [line for line in images if "[close" not in line]  # 近い斜めの絵は持たない
    return NL.join(out) + NL


def ball_net_dat_text(name):
    """防球ネットの way の dat（#2256）。値は歩道の way と同じ。網と支柱は手前の絵（frontimage。奥の絵は地面の段で描くので、奥の升の物が重なる）"""
    v = dict(SIDEWALK_VALUES, intro_year=catalog.RIVERSIDE_INTRO_YEAR)
    rows = sheet_rows.SIDEWALK_SNOW_ROWS
    out = _head(f"# AMI: {name}（CC BY 4.0）。河川敷の運動場や校庭の縁に引く防球ネットの way。シートは blender/render.py が描く（ball_net.py）", "way", name,
                v["intro_year"], after=[*_way_values(v), "system_type=0", f"icon=> {name}.0.0", f"cursor={name}.0.1,{OFFSET}"])
    keys = (*SIDEWALK_KEYS, "diagonal")
    out += [f"{prefix}{key}{idx}[{season}]={name}.{row + (season + 2 * front) * rows}.{col},{OFFSET}"
            for front, prefix in enumerate(("", "front")) for season in (0, 1)
            for key, idx, row, col in IMAGES if key in keys and idx not in SWITCH_IDX and "close" not in idx]
    return NL.join(out) + NL


def ditch_dat_text(name):
    """細い用水路の way の dat（#1802）。シートの並びは歩道の way と同じ"""
    v = VALUES[name]
    out = _head(f"# AMI: {name}（CC BY 4.0）。田のまわりの細い用水路の way。シートは blender/render.py が描く", "way", name, v["intro_year"],
                after=[*_way_values(v, topspeed=v["speed"]), "system_type=0", f"icon=> {name}.0.0", f"cursor={name}.0.1,{OFFSET}"])
    out += _season_way_images(name, SIDEWALK_KEYS, sheet_rows.SIDEWALK_SNOW_ROWS)
    return NL.join(out) + NL


# 温泉街の橋（catalog.ONSEN_BRIDGES。#1505・#1594）: 橋（obj=bridge）。値は #1505 の決定。道路用は細い舗装の道（ami_road_narrow_paved）の速さ
ONSEN_BRIDGE_VALUES = {"arch": dict(SIDEWALK_VALUES, cost=8000, maintenance=160), "wood": dict(SIDEWALK_VALUES, cost=6000, maintenance=120)}
ONSEN_BRIDGE_ROAD_SPEED = VALUES["ami_road_narrow_paved"]["speed"]
# 渡せる長さ（両端を含むマス数 - 1）。反り橋は 1 マス分の反りを描くので 1 マス専用、木の小橋は 3 マスまで（#1594）
ONSEN_BRIDGE_MAX_LENGTH = {"arch": 2, "wood": 4}
# シートの列（blender/onsen_bridge.py の FIRST_COLUMN から）。2 = 南北の中間・3 = 東西の中間、4〜 は端（吊り橋と同じ並び）。
# 行は 夏の奥・夏の手前・雪の奥・雪の手前
ONSEN_BRIDGE_COLUMN = 2
# 前の版の高架の道（アイコン無し。置いてある橋が既定の道に化けないように残す）: つながる向き → 南北（0）か東西（1）の絵
ONSEN_BRIDGE_RIBI = {**{k: 0 for k in ("-", "n", "s", "ns", "ne", "nw", "se", "sw", "nse", "new", "nsw", "sew", "nsew")},
                     **{k: 1 for k in ("e", "w", "ew")}}


def _onsen_values(name, base):
    road = name in catalog.ONSEN_BRIDGE_ROADS
    v = ONSEN_BRIDGE_VALUES[catalog.ONSEN_BRIDGES[base]]
    return (dict(v, waytype="road", topspeed=ONSEN_BRIDGE_ROAD_SPEED) if road else v), ("道路" if road else "歩道")


def onsen_way_dat_text(name, base):
    """前の版の高架の way（system_type=1）。アイコンとカーソルを持たない（道具の一覧に出ず、本体の既定の道にも選ばれない。#1594）"""
    v, use = _onsen_values(name, base)
    out = _head(f"# AMI: {name}（CC BY 4.0）。前の版の温泉街の橋の高架の way（{use}用）。置いてある橋を読むためだけの物。シートは blender/render.py が描く",
                "way", name, v["intro_year"], after=[*_way_values(v), "system_type=1"])
    out += [f"{key}[{ribi}][{season}]={name}.{2 * season + front}.{ONSEN_BRIDGE_COLUMN + axis},{OFFSET}"
            for season in (0, 1) for front, key in enumerate(("image", "frontimage")) for ribi, axis in ONSEN_BRIDGE_RIBI.items()]
    return NL.join(out) + NL


def onsen_bridge_dat_text(name, base):
    """温泉街の橋（obj=bridge）の dat。絵・アイコン・カーソルは自分の名前のシート。橋脚のキーは書かない（pillar_distance=0）"""
    v, use = _onsen_values(name, base)
    out = _head(f"# AMI: {name}（CC BY 4.0）。温泉街の橋（{use}用）。シートは blender/render.py が描く", "bridge", name, v["intro_year"],
                after=[*_way_values(v), "pillar_distance=0", f"max_length={ONSEN_BRIDGE_MAX_LENGTH[catalog.ONSEN_BRIDGES[base]]}",
                       f"icon=> {name}.0.0", f"cursor={name}.0.1,{OFFSET}"])
    return NL.join(out + _bridge_images(name, ONSEN_BRIDGE_COLUMN, lambda h, front: 0)) + NL


# 歩行者の吊り橋（catalog.SUSPENSION_BRIDGE。#1514）: 値と長さは #1514 の決定（1 マス 4000 / 80。端の 2 マスを入れて 7 マスまで = max_length 6）。
# 速さは歩道と同じ 1。橋脚は無い（pillar_distance=0）
SUSPENSION_BRIDGE_VALUES = dict(SIDEWALK_VALUES, cost=4000, maintenance=80)
SUSPENSION_BRIDGE_MAX_LENGTH = 6
# シートの並び（blender/suspension_bridge.py と同じ）: 行は 夏の奥・夏の手前・雪の奥・雪の手前。列 0・1 の行 0 はアイコンとカーソル、
# 列 2 = 南北の中間・列 3 = 東西の中間、列 4〜 は 2 段の坂の端・1 段の坂の端・2 段の上り・1 段の上り（各 4 列。dat の向き n・w・s・e の順）
# 列 20・21 = 谷が 1 段のときの中間の奥の絵（v1.20 からは同じ絵）。本体は床と地面の差が 2 段以上のマスに image2、1 段に image を使う（descriptor/bridge_desc.cc の get_straight）
SUSPENSION_BRIDGE_MIDDLE = (("ns", 2), ("ew", 3))
SUSPENSION_BRIDGE_SHALLOW = 18  # 中間の列に足すと、1 段の谷の奥の絵の列
SUSPENSION_BRIDGE_ENDS = (("start2", 4), ("start", 8), ("ramp2", 12), ("ramp", 16))


def _bridge_images(name, middle, shallow):
    """橋の絵のキー。列 middle = 南北の中間・middle+1 = 東西の中間、端は SUSPENSION_BRIDGE_ENDS の列。
    shallow(h, front) は中間の列に足す数（h は image2 なら "2"。吊り橋だけが 1 段の谷の絵を持つ）"""
    keys = [(f"{kind}[{d}]", col + i) for kind, col in SUSPENSION_BRIDGE_ENDS for i, d in enumerate("nwse")]
    out = [f"{side}{key}[{season}]={name}.{2 * season + front}.{col},{OFFSET}"
           for season in (0, 1) for front, side in enumerate(("back", "front"))
           for key, col in [(f"image{h}[{ribi}]", middle + i + shallow(h, front)) for h in ("", "2") for i, ribi in enumerate(("ns", "ew"))] + keys]
    # makeobj が警告する手前のキー: 橋脚は建たない（pillar_distance=0）ので空きのセル
    for season in (0, 1):
        out += [f"frontpillar{h}[{d}][{season}]={name}.1.0,{OFFSET}" for h in ("", "2") for d in "sw"]
    return out


def suspension_bridge_dat_text(name):
    """歩行者の吊り橋の dat"""
    return _walk_bridge_dat_text(name, "木の主塔の歩行者の吊り橋", SUSPENSION_BRIDGE_VALUES, SUSPENSION_BRIDGE_MAX_LENGTH, SUSPENSION_BRIDGE_SHALLOW)


def _walk_bridge_dat_text(name, what, v, max_length, shallow):
    """歩道用の水の橋（obj=bridge）の dat。シートの並びは吊り橋の形。絵・アイコン・カーソルは自分の名前のシート。橋脚のキーは書かない（pillar_distance=0）。
    shallow は 1 段の谷の奥の中間の絵までの列の数（専用の絵が無ければ 0）"""
    out = _head(f"# AMI: {name}（CC BY 4.0）。{what}。シートは blender/render.py が描く", "bridge", name, v["intro_year"],
                after=[*_way_values(v), "pillar_distance=0", f"max_length={max_length}",
                       f"icon=> {name}.0.0", f"cursor={name}.0.1,{OFFSET}"])
    out += _bridge_images(name, SUSPENSION_BRIDGE_MIDDLE[0][1], lambda h, front: 0 if front or h else shallow)
    return NL.join(out) + NL


# 歩道橋（階段。catalog.SIDEWALK_STAIRS_BRIDGE。#1596）: 値は高架の歩道（1 マス 20 cr・維持費 0.40）、長さは両端を含めて 7 マスまで（max_length=6）。
# シートの並びは吊り橋と同じ（blender/sidewalk_stairs_bridge.py）。中間の床は高架の歩道と同じで、谷の深さで絵を変えない
SIDEWALK_STAIRS_BRIDGE_VALUES = SIDEWALK_ELEV_VALUES
SIDEWALK_STAIRS_BRIDGE_MAX_LENGTH = 6


def stairs_bridge_dat_text(name):
    """歩道橋（階段）の dat"""
    return _walk_bridge_dat_text(name, "高架の歩道へ上がる、階段の歩道橋", SIDEWALK_STAIRS_BRIDGE_VALUES, SIDEWALK_STAIRS_BRIDGE_MAX_LENGTH, 0)


# 鳥居と楼門の標識（catalog.SIGN_TORII・SIGN_GATES）の絵の列（列 0・1 はアイコンとカーソル）と値段（cr）
TORII_COLUMN = 2
AIRPORT_GATE_COST = 50  # 空港の門の値段（cr。#2090）
WORKSITE_BARRIER_COST = 20  # 工事の通行止めの柵の値段（cr。#2155）
TORII_SIGN_COSTS = {"red": 50, "stone": 80, "wood": 30}
FESTIVAL_NOBORI_COST = 10  # 祭りののぼり旗の値段（cr。#2284）
GATE_COLUMN = 2
GATE_SIGN_COST = 200


# 空港の way（air。ADR 0025・#689）: 値は pak256 の大型空港（objects/airport/draw_airport_large.py の WAYS）と同じ。
# topspeed は 大型誘導路 25 > 路肩 10 > 曲がりの外側の路肩の端 9 の順。本体は道を引くとき、引いた先に今の道より速い道があればそのまま残し、
# つながる向きだけ足す（bauer/wegbauer.cc の build_track）。この順なら、路肩の端を路肩の 1 升目から引いても、その升は路肩のまま残る（Ctrl を押さずに引くとき）。誘導路の升に路肩を通しても誘導路が残る
AIRPORT_VALUES = dict(waytype="air", intro_year=1900, max_weight=20)
AIRPORT_NAME_VALUES = {
    "taxiway": dict(AIRPORT_VALUES, cost=30000, maintenance=500, topspeed=25),
    "taxiway_apron": dict(AIRPORT_VALUES, cost=30000, maintenance=500, topspeed=25),   # 大型の誘導路と同じ値（#1792）
    "taxiway_apron_side": dict(AIRPORT_VALUES, cost=30000, maintenance=500, topspeed=25),
    "shoulder": dict(AIRPORT_VALUES, cost=10000, maintenance=150, topspeed=10),
    "outer": dict(AIRPORT_VALUES, cost=10000, maintenance=150, topspeed=9),
    "sides": dict(AIRPORT_VALUES, cost=10000, maintenance=150, topspeed=10),         # 間が 1 升の列の路肩（#1953）。路肩と同じ値
    "sides_mouth": dict(AIRPORT_VALUES, cost=10000, maintenance=150, topspeed=10),
    # エプロン（#829。値は pak256 の pak256_apron・pak256_apron_line）。誘導路 25 > 誘導線付き 17 > エプロン 15 > 路肩 10:
    # 誘導路を重ねて引くと誘導路、誘導線付きをエプロンに重ねると誘導線付きになり、誘導路の路肩を重ねてもエプロンが残る
    "apron": dict(AIRPORT_VALUES, cost=8000, maintenance=100, topspeed=15),
    "apron_line": dict(AIRPORT_VALUES, cost=8000, maintenance=100, topspeed=17),
    # 滑走路（#830。値は pak256 の pak256_runway_large・pak256_runway_shoulder_*）。滑走路 100 > 誘導路 25 > 滑走路の路肩 20 > 誘導線付き 17 > エプロン 15 > 路肩 10 > 路肩の端 9
    # 斜めの誘導路の路肩の道（#1865）: 斜めの帯は路肩 10 より速い 11（45 度の曲がりの外の升まで直線の路肩を引いても、斜めの帯が残って両方がつながる）。
    # 端の 1 升の物は 9（曲がりの外側の路肩の端と同じく、隣の路肩の升から引いても、その升は路肩のまま残る）
    "diag": dict(AIRPORT_VALUES, cost=10000, maintenance=150, topspeed=11),
    "acute": dict(AIRPORT_VALUES, cost=10000, maintenance=150, topspeed=9),
    "rw_acute": dict(AIRPORT_VALUES, cost=20000, maintenance=300, topspeed=9),
    "rw_obtuse": dict(AIRPORT_VALUES, cost=20000, maintenance=300, topspeed=9),
    "end": dict(AIRPORT_VALUES, cost=10000, maintenance=150, topspeed=9),
    "bare_acute": dict(AIRPORT_VALUES, cost=10000, maintenance=150, topspeed=9),
    "short_acute": dict(AIRPORT_VALUES, cost=10000, maintenance=150, topspeed=9),
    "rw_short_acute": dict(AIRPORT_VALUES, cost=20000, maintenance=300, topspeed=9),
    "runway": dict(AIRPORT_VALUES, cost=175000, maintenance=3000, topspeed=100),
    "rw_shoulder": dict(AIRPORT_VALUES, cost=20000, maintenance=300, topspeed=20),
}
assert AIRPORT_NAME_VALUES["runway"]["topspeed"] > AIRPORT_NAME_VALUES["taxiway"]["topspeed"] > AIRPORT_NAME_VALUES["rw_shoulder"]["topspeed"] \
    > AIRPORT_NAME_VALUES["apron_line"]["topspeed"] > AIRPORT_NAME_VALUES["apron"]["topspeed"] \
    > AIRPORT_NAME_VALUES["shoulder"]["topspeed"] > AIRPORT_NAME_VALUES["outer"]["topspeed"], \
    "空港の way の速さの順が崩れた（#830）"
assert AIRPORT_NAME_VALUES["taxiway"]["topspeed"] > AIRPORT_NAME_VALUES["apron_line"]["topspeed"] > AIRPORT_NAME_VALUES["apron"]["topspeed"] \
    > AIRPORT_NAME_VALUES["shoulder"]["topspeed"] > AIRPORT_NAME_VALUES["outer"]["topspeed"], \
    "空港の way の速さの順が崩れた（#689）"
# 空港の way の共通の絵のキー（sheetlib の airport_sheet）。坂の絵は持たない（air の道は坂に敷けない。カーブはシートのカーブのセル）。
# 斜めと分岐の絵は大型の誘導路（_taxiway_extra_images）・滑走路（_runway_extra_images）・誘導線付きのエプロン（_apron_line_extra_images）だけが持つ
AIRPORT_KEYS = ("image",)


def _taxiway_extra_images(sheet, kind):
    """大型の誘導路の斜めと分岐の絵（#1825。セルは sheet_rows の TAXIWAY_*）。草地用の手前の絵は、帯の舗装の先の三角（#1865）が後に描かれる升に乗る、北東・南東の斜めと分岐の 4 つ"""
    corner = kind != "taxiway_apron"
    diagonal_fronts = sheet_rows.TAXIWAY_CORNER_DIAGONAL_FRONTS if corner else sheet_rows.TAXIWAY_DIAGONAL_FRONTS
    out = []
    for season in (0, 1):
        for key_name, table in (("diagonal", sheet_rows.TAXIWAY_DIAGONALS), ("frontdiagonal", diagonal_fronts),
                                ("image", sheet_rows.TAXIWAY_SWITCHES),
                                ("frontimage", sheet_rows.TAXIWAY_CORNER_SWITCH_FRONTS if corner else {})):
            out += [f"{key_name}[{key}][{season}]={sheet}.{row + season * sheet_rows.SIDEWALK_SNOW_ROWS}.{col},{OFFSET}"
                    for key, (row, col) in table.items()]
    return out


def _runway_extra_images(sheet):
    """大型の滑走路の、斜めの誘導路が直に出る T 字の分岐の絵と、曲がりのセルを指す斜めのキー（#1865。わけは sheet_rows の RUNWAY_DIAGONALS）"""
    return [f"{key_name}[{key}][{season}]={sheet}.{row + season * sheet_rows.SIDEWALK_SNOW_ROWS}.{col},{OFFSET}"
            for season in (0, 1) for key_name, table in (("diagonal", sheet_rows.RUNWAY_DIAGONALS), ("image", sheet_rows.RUNWAY_SWITCHES))
            for key, (row, col) in table.items()]


def _apron_line_extra_images(sheet):
    """誘導線付きのエプロンの斜めと分岐の絵（#2014。セルは大型の誘導路と同じ置き場。手前の絵は無い）"""
    return [f"{key_name}[{key}][{season}]={sheet}.{row + season * sheet_rows.SIDEWALK_SNOW_ROWS}.{col},{OFFSET}"
            for season in (0, 1) for key_name, table in (("diagonal", sheet_rows.TAXIWAY_DIAGONALS), ("image", sheet_rows.TAXIWAY_SWITCHES))
            for key, (row, col) in table.items()]


def airport_dat_text(name, sheet):
    """空港の way の dat（waytype=air・system_type=0）。カーブはシートのカーブのセル（行 2 の列 5〜8）。雪の絵（[1]）は SIDEWALK_SNOW_ROWS 下の行"""
    kind = catalog.AIRPORT_WAYS[name][0]
    v = AIRPORT_NAME_VALUES[kind]
    what = {"taxiway": "大型の誘導路（中央の升。両脇に路肩を敷く）", "taxiway_apron": "エプロンの中で使う大型の誘導路（曲がりの外側はエプロンの舗装）", "taxiway_apron_side": "片側だけがエプロンの斜めの誘導路の升の絵（手順の道具が選ぶ。メニューには出さない）", "shoulder": "誘導路の路肩（絵のための別の道）",
            "outer": "誘導路の曲がりの外側の路肩の端（曲がりの外側の弧に路肩をつなぐ）",
            "sides": "誘導路の間が 1 升の所の両脇の路肩", "sides_mouth": "誘導路の間が 1 升の所の両脇の路肩の、口の側の端",
            "runway": "大型の滑走路（中央の升。system_type=1。両脇に滑走路の路肩を敷く）", "rw_shoulder": "滑走路の路肩（絵のための別の道）",
            "apron": "エプロン（コンクリートの舗装）", "apron_line": "誘導線付きのエプロン（エプロンの舗装に黄色の誘導線）"}[kind]
    out = _head(
        f"# AMI: {name}（CC BY 4.0）。{what}。形の元は pak256 の大型空港（同じ著作者）。シートは blender/render.py が描く",
        "way", name, v["intro_year"],
        after=[*_way_values(v), f"system_type={1 if kind == 'runway' else 0}", f"max_weight={v['max_weight']}", *([] if kind == "taxiway_apron_side" else [f"icon=> {sheet}.0.0", f"cursor={sheet}.0.1,{OFFSET}"])])
    out += _season_way_images(sheet, AIRPORT_KEYS, sheet_rows.SIDEWALK_SNOW_ROWS)
    if kind in ("taxiway", "taxiway_apron", "taxiway_apron_side"):
        out += _taxiway_extra_images(sheet, kind)
    if kind == "runway":
        out += _runway_extra_images(sheet)
    if kind == "apron_line":
        out += _apron_line_extra_images(sheet)
    if catalog.AIRPORT_WAYS[name] == ("outer", "back"):   # 曲がりの升の外側の路肩を描く手前の絵（sheetlib の airport.py の _bend_fill。#1420）
        out += [f"frontimage{idx}[{season}]=" + (f"{sheet}.{row + sheet_rows.AIRPORT_FRONT_ROW + season * sheet_rows.SIDEWALK_SNOW_ROWS}.{col},{OFFSET}"
                                                 if idx in ("[n]", "[e]", "[s]", "[w]") else "-")
                for season in (0, 1) for key, idx, row, col in IMAGES if key in AIRPORT_KEYS and idx not in SWITCH_IDX]
    return NL.join(out) + NL


def airport_rw_gap_dat_text(name):
    """滑走路の端の脇の 1 マス（catalog.AIRPORT_RW_GAPS。#1982）の dat。元の路肩の dat の、1 マスだけの向きの image を曲がりのセルに替え、メニューに出さない（icon= と cursor= を落とす）"""
    base, side, bend = catalog.AIRPORT_RW_GAPS[name]
    lines = airport_dat_text(base, base).split(NL)
    cells = dict(line.split("=", 1) for line in lines if line.startswith("image["))
    out = []
    for line in lines:
        key = line.split("=", 1)[0]
        if line.startswith(("icon=", "cursor=")):
            continue
        if key == "name":
            line = f"name={name}"
        for season in (0, 1):
            if key in (f"image[{side}][{season}]", f"image[-][{season}]"):
                line = f"{key}={cells[f'image[{bend}][{season}]']}"
        if line.startswith("#"):
            what = "滑走路の路肩の端の丸み" if "_turn_" in name else "滑走路の端の脇の 1 マス"
            line = f"# AMI: {name}（CC BY 4.0）。{what}（{base} の曲がりの絵を指す。メニューには出さない）"
        out.append(line)
    return NL.join(out)


def airport_outer_solo_dat_text(name):
    """曲がりの外側の 1 升だけの端（catalog.AIRPORT_OUTER_SOLOS。#2060）の dat。image[-] と frontimage[-] に元の端の腕の向きのセルを指し、ほかの向きの絵と icon・cursor を持たない"""
    base, arm = catalog.AIRPORT_OUTER_SOLOS[name]
    lines = airport_dat_text(base, base).split(NL)
    cells = dict(line.split("=", 1) for line in lines if "image[" in line.split("=", 1)[0])
    out = []
    for line in lines:
        key = line.split("=", 1)[0]
        if line.startswith(("icon=", "cursor=")):
            continue
        if key == "name":
            line = f"name={name}"
        elif "image[" in key:
            head, sfx = key.split("[", 1)
            if not sfx.startswith("-]"):
                continue
            src = cells.get(f"{head}[{arm}{sfx[1:]}", "-")
            if src == "-":
                continue
            line = f"{key}={src}"
        elif line.startswith("#"):
            line = f"# AMI: {name}（CC BY 4.0）。曲がりの外側の 1 升だけの端（{base} の絵を指す。メニューには出さない）"
        out.append(line)
    return NL.join(out)


def airport_rw_tip_dat_text(name):
    """短い斜めの角の先（catalog.AIRPORT_RW_TIPS。#2013）の dat。元の滑走路の路肩の dat に、斜めの路肩の角の先のセルを手前の絵として足し、メニューに出さない"""
    base, diag, key = catalog.AIRPORT_RW_TIPS[name]
    tip = dict(line.split("=", 1) for line in airport_edge_shoulder_dat_text(diag).split(NL) if "=" in line)
    out, keys = [], []
    for line in airport_dat_text(base, base).split(NL):
        head = line.split("=", 1)[0]
        if line.startswith(("icon=", "cursor=", "frontimage[")):
            continue
        if head == "name":
            line = f"name={name}"
        if line.startswith("#"):
            line = f"# AMI: {name}（CC BY 4.0）。短い斜めの角の先（{base} に {diag} の角の先を重ねる。メニューには出さない）"
        if line.startswith("image[") and head.endswith("[0]"):
            keys.append(head[len("image["):-len("][0]")])
        out.append(line)
    while out and not out[-1]:
        out.pop()
    for k in keys:
        for season in (0, 1):
            front = tip.get(f"frontimage[{key}][{season}]", "-")
            joined = sheet_rows.EDGE_SHOULDER_TIPS.get((catalog.AIRPORT_EDGE_SHOULDERS[diag][1], key))
            if joined:
                front = f"{diag}.{joined[0] + sheet_rows.WAY_FRONT_SNOW_ROWS * season}.{joined[1]},-64,-32"
            out.append(f"frontimage[{k}][{season}]={front if front != '-' else tip[f'image[{key}][{season}]']}")
    return NL.join(out) + NL


# 角の三角（#2013）の指すセルと位置: 向き → (誘導路のシートのセル, x, y)。三角は描いた升の隣へ出る絵なので、出る先の分だけ位置を戻す
TW_CORNER_CELLS = {"sw": ((1, 8), 64, -32), "nw": ((1, 9), -64, 32), "ne": ((1, 2), -192, -32), "se": ((1, 3), -64, -96)}


def airport_tw_corner_dat_text(name):
    """十字の角の先（catalog.AIRPORT_TW_CORNERS。#2013）の dat。元の誘導路の路肩の dat に、舗装の三角を手前の絵として足し、メニューに出さない"""
    base, d = catalog.AIRPORT_TW_CORNERS[name]
    (row, col), x, y = TW_CORNER_CELLS[d]
    out, keys = [], []
    for line in airport_dat_text(base, base).split(NL):
        head = line.split("=", 1)[0]
        if line.startswith(("icon=", "cursor=", "frontimage[")):
            continue
        if head == "name":
            line = f"name={name}"
        if line.startswith("#"):
            line = f"# AMI: {name}（CC BY 4.0）。十字の角の先（{base} に舗装の三角を重ねる。メニューには出さない）"
        if line.startswith("image[") and head.endswith("[0]"):
            keys.append(head[len("image["):-len("][0]")])
        out.append(line)
    while out and not out[-1]:
        out.pop()
    for k in keys:
        for season in (0, 1):
            out.append(f"frontimage[{k}][{season}]={catalog.AIRPORT_TAXIWAY}.{row + 4 * season}.{col},{x},{y}")
    return NL.join(out) + NL


# 帯の絵（斜めの路肩の道の手前の絵の鍵と、ずらす量 px）。斜めの帯は升の中心に合うので、舗装の折れ目から折れ目までへ寄せる（#2023）。
# 名前の向きごとに（つながりが南北の升, 東西の升）。横向きの帯は、斜めが左右のどちらへ続くかで鏡になる。縦向きの帯（ne・sw）は、両端を折れ目で切った
# 専用のセル（sheet_rows の EDGE_SHOULDER_JOGS。#2060）で、2 つの升のどちらから描いても同じ所に出る
TW_JOG_BAND = {"se": (("s", 51, 0), ("s", -51, 0)), "nw": (("strip", -51, 35), ("strip", 51, 35)),
               "ne": (("jog", 0, 64), ("jog", 0, 0)), "sw": (("jog", 0, -64), ("jog", 0, 0))}
# 横向きの帯（se・nw）の雪は、両端を折れ目で切った専用のセル（sheet_rows の EDGE_SHOULDER_JOGS_SNOW。#2071）。ずらす量の並びは TW_JOG_BAND と同じ
TW_JOG_BAND_SNOW = {"se": ((64, -32), (-64, -32)), "nw": ((-64, 32), (64, 32))}


def airport_tw_jog_dat_text(name):
    """横へ 1 升だけずれる斜めの欠けを埋める道（catalog.AIRPORT_TW_JOGS。#2023）の dat。元の誘導路の路肩の dat に、斜めの路肩の帯を手前の絵として足し、メニューに出さない"""
    base, d = catalog.AIRPORT_TW_JOGS[name]
    diag = f"{catalog.PREFIX}taxiway_shoulder_diag_{d}"
    band = dict(line.split("=", 1) for line in airport_edge_shoulder_dat_text(diag).split(NL) if "=" in line)
    out, keys = [], []
    for line in airport_dat_text(base, base).split(NL):
        head = line.split("=", 1)[0]
        if line.startswith(("icon=", "cursor=", "frontimage[")):
            continue
        if head == "name":
            line = f"name={name}"
        if line.startswith("#"):
            line = f"# AMI: {name}（CC BY 4.0）。横へ 1 升だけずれる斜めの欠け（{base} に {diag} の帯を重ねる。メニューには出さない）"
        if line.startswith("image[") and head.endswith("[0]"):
            keys.append(head[len("image["):-len("][0]")])
        out.append(line)
    while out and not out[-1]:
        out.pop()
    for k in keys:
        for season in (0, 1):
            at = 1 if set(k) <= {"e", "w"} else 0
            key, dx, dy = TW_JOG_BAND[d][at]
            if season and d in TW_JOG_BAND_SNOW:
                dx, dy = TW_JOG_BAND_SNOW[d][at]
                row, col = sheet_rows.EDGE_SHOULDER_JOGS_SNOW[d]
                sheet, x, y = f"{diag}.{row}.{col}", -64, -32
            elif key == "strip":     # 帯だけの絵（nw の帯は自分の絵が途切れるので、se の帯を上下に返した物を下へずらして使う）
                row, col = sheet_rows.EDGE_SHOULDER_STRIP[1]
                sheet = f"{catalog.PREFIX}taxiway_shoulder_diag_{sheet_rows.EDGE_SHOULDER_STRIP[0]}.{row}.{col}"
                x, y = -64, -32
            elif key == "jog":
                row, col = sheet_rows.EDGE_SHOULDER_JOGS[d]
                sheet, x, y = f"{diag}.{row + season * sheet_rows.WAY_FRONT_SNOW_ROWS}.{col}", -64, -32
            else:
                front = band.get(f"frontimage[{key}][{season}]", "-")
                sheet, x, y = (front if front != "-" else band[f"image[{key}][{season}]"]).rsplit(",", 2)
            out.append(f"frontimage[{k}][{season}]={sheet},{int(x) + dx},{int(y) + dy}")
    return NL.join(out) + NL


def airport_edge_shoulder_dat_text(name):
    """斜めの誘導路の路肩の道（#1865）の dat。手前の絵は、描く側と同じ表（sheet_rows の EDGE_SHOULDER_FRONTS）のつながり方だけ。
    斜めの帯の外の升（絵なし）も空のセルを指す"""
    kind, side = catalog.AIRPORT_EDGE_SHOULDERS[name]
    v = AIRPORT_NAME_VALUES[kind]
    what = {"diag": "斜めの大型の誘導路の路肩", "acute": "誘導路の路肩の端（斜めの口の鋭い角）",
            "rw_acute": "滑走路の路肩の端（斜めの口の鋭い角）", "rw_obtuse": "滑走路の路肩の端（斜めの口の鈍い角）",
            "short_acute": "誘導路の路肩の端（直線が 1 升の鋭い角）", "rw_short_acute": "滑走路の路肩の端（直線が 1 升の鋭い角）",
            "bare_acute": "誘導路の路肩の端（横へ 1 升ずれる斜めの鋭い角）",
            "end": "滑走路から直に斜めの誘導路の路肩の端"}[kind]
    out = _head(
        f"# AMI: {name}（CC BY 4.0）。{what}（絵のための別の道）。シートは blender/render.py が描く",
        "way", name, v["intro_year"],
        after=[*_way_values(v), "system_type=0", f"max_weight={v['max_weight']}", f"icon=> {name}.0.0", f"cursor={name}.0.1,{OFFSET}"])
    if kind == "bare_acute":  # 手順の道具だけが敷く（メニューに出さない。#2023）
        out = [line for line in out if not line.startswith(("icon=", "cursor="))]
    fronts = sheet_rows.EDGE_SHOULDER_FRONTS.get((kind, side), ())
    for season in (0, 1):
        for key, idx, row, col in IMAGES:
            if key not in AIRPORT_KEYS or idx in SWITCH_IDX:
                continue
            r = row + season * sheet_rows.WAY_FRONT_SNOW_ROWS
            out.append(f"image{idx}[{season}]={name}.{r}.{col},{OFFSET}")
            out.append(f"frontimage{idx}[{season}]=" + (f"{name}.{r + sheet_rows.WAY_FRONT_ROW}.{col},{OFFSET}" if idx[1:-1] in fronts else "-"))
    return NL.join(out) + NL


def sidewalk_wall_dat_text(name, sheet, values=None, kind="歩道の柵", road=False):
    """歩道の柵の way-object の dat（waytype=water・own_waytype=water）。奥の絵は行 0〜3、手前の絵は WALL_FRONT_ROW 下の行。
    カーブは歩道の way と同じくカーブのセル（斜めのキーは持たない。本体は斜めの絵の無い way-object にカーブの絵を使う）。
    road は道路の属性の歩道に重ねる版（waytype=road・own_waytype=road。#1182）。絵は sheet（水路の版のシート）を指し、アイコンとカーソルは
    同じシートのどの dat も指さないセル（TWIN_ICON_CELLS）に置く"""
    v = values or SIDEWALK_WALL_VALUES
    wt = "road" if road else "water"
    icon, cursor = TWIN_ICON_CELLS if road else ("0.0", "0.1")
    out = _wayobj_head(f"# AMI: {name}（CC BY 4.0）。{kind}（歩道の way に重ねる way-object）。シートは blender/render.py が描く",
                       name, v, wt, wt, sheet, icon=icon, cursor=cursor)
    for key, idx, row, col in _wayobj_images():
        if key not in SIDEWALK_WALL_KEYS or idx in SWITCH_IDX:
            continue
        out += _back_front(key, idx, sheet, row, col)
    return NL.join(out) + NL


def apron_light_dat_text(name):
    """駐機場の照明塔（#1694）の way-object の dat（waytype=air・own_waytype=air。電化ではない）。どのつながり方でも同じ 1 枚の奥の絵。
    道の速さは縛らない（架線でないため）。topspeed は way-object どうしの置き換えに使われる"""
    out = _wayobj_head(f"# AMI: {name}（CC BY 4.0）。駐機場の照明塔（空港の道に重ねる way-object）。シートは blender/render.py が描く（apron_light.py）",
                       name, SIDEWALK_LIGHT_LOW_VALUES, "air", "air", name)
    out += [f"backimage[{key}]={name}.0.2,{OFFSET}" for key in ("-", "n", "s", "e", "w", "ns", "ew", "ne", "nw", "se", "sw", "nse", "new", "nsw", "sew", "nsew")]
    return NL.join(out) + NL


# 駐機場の地面の表示（#2007）の値。番号の topspeed が 1 大きいのは、横断部の両端の見えない升の上にも番号を置けるようにするため
# （way-object は topspeed が高い物だけが、先に置いた物を置き換える）
APRON_MARKING_VALUES = dict(cost=1000, maintenance=20, topspeed=1000, intro_year=1900)
APRON_SPOT_VALUES = dict(APRON_MARKING_VALUES, topspeed=1001)


def _apron_marking_head(name, what, v):
    return _wayobj_head(f"# AMI: {name}（CC BY 4.0）。{what}（空港の道に重ねる way-object）。シートは blender/render.py が描く（apron_marking.py）",
                        name, v, "air", "air", name)


def _apron_cell(name, cells, picture):
    row, col = cells[picture]
    return f"{name}.{row}.{col},{OFFSET}"


def apron_lane_dat_text(name):
    """作業車の通路（#2007）。斜めの絵も持つ"""
    out = _apron_marking_head(name, "駐機場の作業車の通路", APRON_MARKING_VALUES)
    out += [f"backimage[{r}]={_apron_cell(name, apron_marking_cells.LANE_CELLS, apron_marking_cells.LANE_PICTURE_OF[r])}" for r in apron_marking_cells.RIBIS]
    out += [f"backdiagonal[{b}]={_apron_cell(name, apron_marking_cells.LANE_CELLS, 'd_' + b)}" for b in apron_marking_cells.BENDS]
    return NL.join(out) + NL


def apron_lane_cross_dat_text(name):
    """通路の横断部（#2007）: 誘導線に沿ってなぞると、南北か東西につながった升にだけ直交する通路が出る。ほかの升は空"""
    out = _apron_marking_head(name, "通路の横断部", APRON_MARKING_VALUES)
    out += [f"backimage[{r}]={_apron_cell(name, apron_marking_cells.CROSS_CELLS, r if r in ('ns', 'ew') else 'empty')}" for r in apron_marking_cells.RIBIS]
    return NL.join(out) + NL


def apron_spot_dat_text(name, text):
    """駐機位置の番号（#2007）: どのつながり方でも同じ 1 枚"""
    out = _apron_marking_head(name, f"駐機位置の番号 {text}", APRON_SPOT_VALUES)
    out += [f"backimage[{r}]={_apron_cell(name, {'n': apron_marking_cells.SPOT_CELL}, 'n')}" for r in apron_marking_cells.RIBIS]
    return NL.join(out) + NL


def road_pole_dat_text(name, sheet, side):
    """道路の電柱の way-object（#662。waytype=road・own_waytype=road。飾りで、電化はしない）の dat。side（back・front）は柱を寄せる側。
    back の版は全部の絵を奥の絵（backimage。車両より先に描かれる）、front の版は手前の絵（frontimage。車両の上）にする。
    カーブはシートのカーブのセル、斜めは斜めのセル。分岐の絵・近い斜めは持たない"""
    v = ROAD_POLE_VALUES
    out = _wayobj_head(f"# AMI: {name}（CC BY 4.0）。道路の片側に立てる電柱と電線の way-object（電化はしない）。シートは blender/render.py が描く",
                       name, v, "road", "road", sheet)
    for key, idx, row, col in _wayobj_images():
        if idx in SWITCH_IDX:
            continue
        out.append(f"{side}{WAYOBJ_KEYS[key]}{idx}={sheet}.{row}.{col},{OFFSET}")
    return NL.join(out) + NL


# ---------------------------------------------------------------- 踏切（線路 × 道路。#111）
# 線路 4 種 × 道路 4 種の 16 個（catalog.CROSSINGS）。本体は踏切を waytype の組と速さだけで選ぶ（dataobj/crossing_logic.cc の get_crossing。
# way の名前は見ない）ので、組ごとに速さの合う踏切を置く。絵は道路の種類ごとのシート（catalog.crossing_sheet）で、線路の 4 種で同じ。
# 値: 速さは両方の way の最高速度（踏切で速度を落とさない）、登場年は 2 つの way の遅い方、音なし（iss と同じ sound=-1）。
# シートの並び（sheetlib の crossing.py）: 列 = (道路の向き, 閉じた絵か)、行 0・1 が夏の奥・手前、行 2・3 が雪の奥・手前。
# dat の [ns]・[ew] は waytype[0]（道路）の向き
CROSSING_COLS = sheet_rows.CROSSING_COLS
CROSSING_SNOW_ROW = sheet_rows.CROSSING_SNOW_ROW


def _crossing_images(sheet):
    """踏切の絵の行（線路×道路・水路で同じ）: 向き × 開閉の奥の絵と手前の絵（1 行下）。雪の絵（[1]）は CROSSING_SNOW_ROW 下"""
    out = []
    for season in (0, 1):
        row = season * CROSSING_SNOW_ROW
        for d in ("ns", "ew"):
            for closed, key in ((False, "openimage"), (True, "closedimage")):
                col = CROSSING_COLS[(d, closed)]
                out.append(f"{key}[{d}][{season}]={sheet}.{row}.{col},{OFFSET}")
                out.append(f"front_{key}[{d}][{season}]={sheet}.{row + 1}.{col},{OFFSET}")
    return out


def crossing_dat_text(name, track_way, road, sheet):
    road_way, r = road.way, VALUES.get(road.way)
    if road == catalog.SIDEWALK_CROSSING_ROAD:  # 歩道の踏切（#1373）。値は道路の属性の歩道の物
        road_way, v = catalog.SIDEWALK_CROSSING_WAY, SIDEWALK_ROAD_VALUES
        r = dict(speed=FOOT_CROSSING_SPEED, intro_year=v["intro_year"])
    t = VALUES[track_way]
    out = _head(f"# AMI: {name}（CC BY 4.0）。{track_way} × {road_way} の踏切。シートは blender/render.py が描く",
                "crossing", name, max(t["intro_year"], r["intro_year"]),
                after=["sound=-1", "waytype[0]=road", f"speed[0]={r['speed']}", f"waytype[1]={t['waytype']}", f"speed[1]={t['speed']}"])
    return NL.join(out + _crossing_images(sheet)) + NL



# ---------------------------------------------------------------- 水路の踏切（線路・道路 × 運河。#117）
# 線路 4 種・道路 3 種 × 運河の 7 個（catalog.CANAL_CROSSINGS）。跳ね橋で、船（waytype[1] の water）が来ると閉じる（桁を起こす）。
# 値は #110 の一覧: 運河の側は 60 km/h、線路・道路の側は線路×道路の踏切と同じく way の最高速度（踏切で速度を落とさない）。
# 登場年は 2 つの way の遅い方、音なし。シートの並びは線路×道路の踏切と同じ（sheetlib の canal_crossing.py）


def canal_crossing_dat_text(name, way, art=None, water_speed=None, sheet=None, road_speed=None):
    """art は絵を借りる道・線路（既定は way）、water_speed は水の側の速さ（既定は運河の値）。写し（catalog.CANAL_CROSSING_COPIES）で使う。
    sheet は専用のシート（catalog.LANE_CANAL_CROSSINGS・FOOT_CANAL_CROSSINGS）、road_speed は歩道・石段の路地の踏切（#2126）の道の速さ"""
    w, c = _values_of(way), VALUES[catalog.CANAL]
    speed = water_speed or c["speed"]
    sheet = sheet or catalog.canal_crossing_sheet(art or way)
    kind = "石の橋" if way == catalog.SIDEWALK_CROSSING_ROAD and road_speed else "桁橋" if name in catalog.LANE_CANAL_CROSSINGS else "跳ね橋"
    out = _head(f"# AMI: {name}（CC BY 4.0）。{name.removeprefix('ami_crossing_').removesuffix('_canal') if road_speed else way.way} × {catalog.CANAL} の踏切（{kind}）。シートは blender/render.py が描く",
                "crossing", name, max(w["intro_year"], c["intro_year"], _values_of(art or way)["intro_year"]),  # 写しは値の元の道が出てから（自分のシートを持つ写しも同じ）
                after=["sound=-1", f"waytype[0]={w['waytype']}", f"speed[0]={road_speed or w['speed']}", "waytype[1]=water", f"speed[1]={speed}"])
    return NL.join(out + _crossing_images(sheet)) + NL


def _narrow_water_images(sheet):
    """狭軌 × 水路の踏切の絵の行（#1952）。waytype[0] が水路なので、線路の版（waytype[0] が線路）とは向きも開閉も逆に指す:
    dat の [ns] は水路が南北（= 狭軌は東西 = シートの [ew] の列）。本体は狭軌（waytype[1]）の列車が来ると「閉」にするので、
    閉の絵に下ろした桁（シートの開の列）、開の絵に上げた桁（シートの閉の列）を割り当てる。暗渠は開閉で同じ絵"""
    out = []
    for season in (0, 1):
        row = season * CROSSING_SNOW_ROW
        for d, sheet_dir in (("ns", "ew"), ("ew", "ns")):
            for closed, key in ((False, "openimage"), (True, "closedimage")):
                col = CROSSING_COLS[(sheet_dir, not closed)]
                out.append(f"{key}[{d}][{season}]={sheet}.{row}.{col},{OFFSET}")
                out.append(f"front_{key}[{d}][{season}]={sheet}.{row + 1}.{col},{OFFSET}")
    return out


def narrow_water_crossing_dat_text(name, narrow, water, sheet, water_speed=None):
    """狭軌 × 運河の跳ね橋（water は catalog.CANAL）か暗渠（catalog.DITCH）。水の番号が狭軌より小さいので水路が waytype[0]（#1952）"""
    n, c = VALUES[narrow], VALUES[water]
    kind = "暗渠" if water == catalog.DITCH else "跳ね橋"
    out = _head(f"# AMI: {name}（CC BY 4.0）。{narrow} × {water} の踏切（{kind}）。シートは blender/render.py が描く",
                "crossing", name, max(n["intro_year"], c["intro_year"]),
                after=["sound=-1", "waytype[0]=water", f"speed[0]={water_speed or c['speed']}",
                       f"waytype[1]={n['waytype']}", f"speed[1]={n['speed']}"])
    return NL.join(out + _narrow_water_images(sheet)) + NL


def narrow_sidewalk_water_crossing_dat_text(name, narrow):
    """狭軌 × 歩道（水路の歩道）の踏切（#1952）。水の速さ 1 の道だけがこれになる（本体は速さで選ぶ）。waytype[0] が水なので、
    絵は狭軌 × 道路の属性の歩道の踏切と同じ指し方で、そのシートを使う"""
    n, w = VALUES[narrow], SIDEWALK_VALUES
    out = _head(f"# AMI: {name}（CC BY 4.0）。{narrow} × {catalog.SIDEWALK} の踏切。シートは blender/render.py が描く",
                "crossing", name, max(n["intro_year"], w["intro_year"]),
                after=["sound=-1", "waytype[0]=water", f"speed[0]={w['topspeed']}", f"waytype[1]={n['waytype']}", f"speed[1]={n['speed']}"])
    return NL.join(out + _crossing_images(catalog.narrow_crossing_sheet(catalog.SIDEWALK_CROSSING_ROAD))) + NL


def ditch_crossing_dat_text(name, way):
    w, c = _values_of(way), VALUES[catalog.DITCH]
    year = max(w["intro_year"], c["intro_year"])
    if way == catalog.ROAD_TRUNK:  # 高速道路より前に置くと、今ある水の道の踏切の絵が替わる（docs/objects/ditch.md）
        year = max(year, VALUES[catalog.ROAD_EXPRESSWAY.way]["intro_year"])
    out = _head(f"# AMI: {name}（CC BY 4.0）。{way.way} × {catalog.DITCH} の踏切（暗渠）。シートは blender/render.py が描く",
                "crossing", name, year,
                after=["sound=-1", f"waytype[0]={w['waytype']}", f"speed[0]={w['speed']}", "waytype[1]=water", f"speed[1]={c['speed']}"])
    return NL.join(out + _crossing_images(name)) + NL


def _values_of(way):
    """踏切の相手の値。歩道の踏切の相手 road_sidewalk という way は無いので、道路の属性の歩道の値"""
    return dict(SIDEWALK_ROAD_VALUES, speed=FOOT_CROSSING_SPEED) if way == catalog.SIDEWALK_CROSSING_ROAD else VALUES[way.way]


# ---------------------------------------------------------------- 狭軌 × 線路の交差（#663）
# waytype[0] が線路（[ns]・[ew] は線路の向き）、waytype[1] が狭軌。本体は踏切を waytype の番号の小さい方（線路）が waytype[0] の
# 前提で速さを合わせて選ぶ（crossing_logic.cc の get_crossing）。逆に書くと、速さの違う踏切が選ばれて線路が遅くなる（iss の狭軌の交差は逆の順）。
# 絵は上に描かれる狭軌の道床に隠れる線路のレールだけで、開閉で同じ（catalog.NARROW_CROSSING_RAIL_SHEET の 2 列。手前の絵は無い）
# 行は、0 が夏（線路の 4 種で共通）、1 から雪（線路の種類ごと。前後の線路の雪の絵のレールと道床を写す。#1414）
# 列は、0 が狭軌が南北（線路は東西 = [ew]）、1 が狭軌が東西（線路は南北 = [ns]）。crossing.py の rail_crossing_sheet も同じ定義を読む
NARROW_RAIL_CROSSING_COLS = sheet_rows.NARROW_RAIL_CROSSING_COLS
NARROW_RAIL_CROSSING_TRACKS = tuple(t for t in catalog.TRACKS if t.crossing)  # 雪の行の並び（行 1 から）。render.py も読む


def narrow_rail_crossing_dat_text(name, narrow, track):
    n, t = VALUES[narrow], VALUES[track.way]
    sheet = catalog.NARROW_CROSSING_RAIL_SHEET
    out = _head(f"# AMI: {name}（CC BY 4.0）。{narrow} × {track.way} の平面交差。シートは blender/render.py が描く",
                "crossing", name, max(n["intro_year"], t["intro_year"]),
                after=["sound=-1", f"waytype[0]={t['waytype']}", f"speed[0]={t['speed']}", f"waytype[1]={n['waytype']}", f"speed[1]={n['speed']}"])
    for season, row in ((0, 0), (1, 1 + NARROW_RAIL_CROSSING_TRACKS.index(track))):
        for d, col in NARROW_RAIL_CROSSING_COLS.items():
            for key in ("openimage", "closedimage"):
                out.append(f"{key}[{d}][{season}]={sheet}.{row}.{col},{OFFSET}")
    return NL.join(out) + NL


# ---------------------------------------------------------------- 建物の dat の共通
# 建物の絵の offset（車庫だけでなく、操車場・ホーム・料金所・空港の建物も使う）
DEPOT_OFFSET = f"{sheet_rows.BUILDING_OFFSET[0]},{sheet_rows.BUILDING_OFFSET[1]}"  # sheetlib の depot.BUILDING_OFFSET（同じ定義）


def _building_dat(comment, name, intro_year, type_, waytype, v, dims, icon_cell, cursor_cell, cells, enables=(), options=(), offset=None, cursor_offset=None):
    """建物の dat（車庫・操車場・ホーム・料金所・空港の建物。シートの名前は name）。v は cost・maintenance・level を持ちうる値の表。
    v に無いキーは書かない（cost・maintenance を書かないと makeobj が PRICE_MAGIC にし、本体が level と simuconf.tab から決める。大型の駐機場と格納庫。#1046）。
    cursor_offset はカーソルだけの offset（無ければ絵と同じ）。enables は noinfo の前、options は noconstruction の後に置くキー。icon_cell・cursor_cell は (行, 列)。
    cells は絵の行の (キー, layout, y, x, season, (行, 列)) を書く順に並べた物。(行, 列) が None の行は空の絵（-）を書く"""
    values = [f"{k}={v[k]}" for k in ("cost", "maintenance", "level") if k in v]
    out = _head(comment, "building", name, intro_year, before=[f"type={type_}", f"waytype={waytype}"],
                after=[*values, *enables, "noinfo=1", "noconstruction=1", *options,
                       f"dims={dims}", "needs_ground=1", f"icon=> {name}.{_cell(icon_cell)}",
                       f"cursor={name}.{_cell(cursor_cell)},{cursor_offset or offset or DEPOT_OFFSET}"])
    out += [f"{key}[{layout}][{y}][{x}][0][0][{season}]=" + ("-" if cell is None else f"{name}.{_cell(cell)},{offset or DEPOT_OFFSET}")
            for key, layout, y, x, season, cell in cells]
    return NL.join(out) + NL


# 車庫（building の depot。#112）。シートの並びは sheetlib の depot_model.py（列 = layout 0〜3、行 0・1 が夏の奥・手前、行 2・3 が雪の奥・手前、
# その右の列の行 0・1 がアイコン・カーソル。セルは sheet_rows.py）。layout は道の出る向き（0 = 南・1 = 東・2 = 北・3 = 西。simtool.cc の tool_depot_aux）。
# 費用・維持費は省かず pak128 の既定値を書く（docs/objects/depot.md の「車庫の作り」。省いたり 0 にしたりしない）。dat の値は 1/100 cr
DEPOT_VALUES = {"track": dict(cost=850000, maintenance=1800), "tram_track": dict(cost=850000, maintenance=1800),
                "road": dict(cost=700000, maintenance=1800), "monorail_track": dict(cost=850000, maintenance=1800),
                "water": dict(cost=900000, maintenance=1800),  # 船の車庫（#114）
                "maglev_track": dict(cost=850000, maintenance=1800),  # リニアの車庫（#371。モノレールと同じ）
                "narrowgauge_track": dict(cost=850000, maintenance=1800)}  # 狭軌の車庫（#370）。線路の車庫と同じ
DEPOT_INTRO_YEAR = 1900
DEPOT_LAYOUTS = sheet_rows.DEPOT_LAYOUTS
DEPOT_SNOW_ROW = sheet_rows.DEPOT_SNOW_ROW


def depot_dat_text(depot):
    cells = [(key, layout, 0, 0, season, (season * DEPOT_SNOW_ROW + front, layout))
             for season in (0, 1) for layout in range(DEPOT_LAYOUTS) for front, key in enumerate(("backimage", "frontimage"))]
    return _building_dat(f"# AMI: {depot.name}（CC BY 4.0）。車庫。シートは blender/render.py が描く（sheetlib の depot_model.py）",
                         depot.name, DEPOT_INTRO_YEAR, "depot", depot.waytype, DEPOT_VALUES[depot.waytype], f"1,1,{DEPOT_LAYOUTS}",
                         sheet_rows.DEPOT_ICON_CELL, sheet_rows.DEPOT_CURSOR_CELL, cells)


# 操車場（building の stop。#115）。シートの並びは sheetlib の yard.py（列 = layout 0〜7、行 0・1 が夏・雪の奥の絵、その右の列の行 0・1 が
# アイコン・カーソル。セルは sheet_rows.py）。layout は線路の向きと、隣の駅の建物の有無（ビット 0 = 東西、2 = 南・東の端、4 = 北・西の端。本体の
# hausbauer.cc の build_station_extension_depot。docs/objects/depot.md の「操車場の作り」）。荷を扱わない（enables_* を書かない）。
# 費用・維持費は省かず書く（#110。pak128 の cost_multiply_station 600 cr・maintenance_building 1800。dat の値は 1/100 cr）
YARD_VALUES = dict(cost=60000, maintenance=1800, level=1)
YARD_INTRO_YEAR = 1900
YARD_LAYOUTS = sheet_rows.YARD_LAYOUTS
YARD_SNOW_ROW = sheet_rows.YARD_SNOW_ROW


def yard_dat_text(name):
    cells = [("backimage", layout, 0, 0, season, (season * YARD_SNOW_ROW, layout)) for season in (0, 1) for layout in range(YARD_LAYOUTS)]
    return _building_dat(f"# AMI: {name}（CC BY 4.0）。操車場（荷を扱わない線路の駅の建物）。シートは blender/render.py が描く（sheetlib の yard.py）",
                         name, YARD_INTRO_YEAR, "stop", "track", YARD_VALUES, f"1,1,{YARD_LAYOUTS}",
                         sheet_rows.YARD_ICON_CELL, sheet_rows.YARD_CURSOR_CELL, cells)


# プラットホーム（building の stop。#691）: 乗客・郵便を扱う線路の低いホーム。OTRP の斜め・坂に建つ dims=1,1,112（本体の
# hausbauer.cc の calc_diagonal_station_layout・build_station_on_slope_way）。シートの並びは sheet_rows.py の platform_cell、
# どの配置を手前の絵（frontimage）にするかは platform_layout.py（描く側の sheetlib の rail_platform.py と同じ定義）。
# 値は pak128 の乗客のホーム（train_platform_early。cost・maintenance を書かず level=1）が本体で取る値と同じ: 費用は
# cost_multiply_station 600 cr × level 1、維持費は maintenance_building 1800 × level 1（操車場の YARD_VALUES とも同じ）。
# level 1 で、扱える人数は makeobj の既定の level × 32。登場年は AMI の在来線（ami_rail_ballast）・操車場と同じ 1900。docs/objects/platform.md
PLATFORM_VALUES = dict(cost=60000, maintenance=1800, level=1)
PLATFORM_INTRO_YEAR = 1900


def platform_dat_text(name, waytype="track"):
    orbits = platform_layout.platform_orbits()
    cells = [("frontimage" if platform_layout.platform_is_front(layout, orbits) else "backimage", layout, 0, 0, season,
              sheet_rows.platform_cell(layout, season))
             for season in (0, 1) for layout in range(platform_layout.PLATFORM_LAYOUTS)]
    return _building_dat(f"# AMI: {name}（CC BY 4.0）。プラットホーム（#691。OTRP の斜め・坂に建つ 112 配置）。シートは blender/render.py が描く（sheetlib の rail_platform.py）",
                         name, PLATFORM_INTRO_YEAR, "stop", waytype, PLATFORM_VALUES, f"1,1,{platform_layout.PLATFORM_LAYOUTS}",
                         sheet_rows.PLATFORM_ICON_CELL, sheet_rows.PLATFORM_CURSOR_CELL, cells, enables=("enables_pax=1", "enables_post=1"))


# 駅の上屋・駅舎・跨線橋（#1330。ADR 0038）。上屋つきのホーム（stop）は低いホームと同じ 112 配置（#1354。ADR 0041）、跨線橋つきのホーム（stop）は平地の直線だけの 16 配置（dims=1,1,16）、駅舎は 4 向きの extension。
# 絵の並びは sheet_rows.py の CANOPY_*・STATION_HOUSE_*・FOOTBRIDGE_*。どれも乗客と郵便を扱う。
# 値は pak128 の付属の物にそろえる: 費用は level × cost_multiply_station 600 cr（駅舎は extension なので cost_multiply_post 500 cr）、
# 維持費は level × maintenance_building 18 cr、容量は makeobj の既定の level × 32。上屋は低いホームと同じ level 1 に屋根の分を足した level 2
# （pak128 の屋根のある小さい駅 train_small_station_early と同じ）、跨線橋も level 2、駅舎は pak128 の 1 マスの駅舎 Almuthof_StationBlg と同じ level 2。
# 登場年は低いホームと同じ
STATION_STOP_VALUES = dict(cost=120000, maintenance=3600, level=2)
STATION_HOUSE_VALUES = dict(cost=100000, maintenance=3600, level=2)
STATION_ENABLES = ("enables_pax=1", "enables_post=1")


def canopy_dat_text(name):
    """斜め・坂にも建つ 112 配置の上屋（#1354）。シートの並びは sheet_rows.canopy_cell、分け方は platform_layout.canopy_split"""
    orbits = platform_layout.platform_orbits()
    cells = []
    for season in (0, 1):
        for layout in range(sheet_rows.CANOPY_LAYOUTS):
            key = "frontimage" if platform_layout.platform_is_front(layout, orbits) else "backimage"
            cells.append((key, layout, 0, 0, season, sheet_rows.canopy_cell(layout, season)))
            if platform_layout.canopy_split(layout):
                cells.append(("frontimage", layout, 0, 0, season, sheet_rows.canopy_cell(layout, season, True)))
            elif platform_layout.canopy_lit(layout):  # 床の光（#1419）: 床が奥の絵なら光を手前の絵に、床が手前の絵なら光の下の床を奥の絵に
                cells.append(("backimage" if key == "frontimage" else "frontimage", layout, 0, 0, season, sheet_rows.canopy_light_cell(layout, season)))
    return _building_dat(f"# AMI: {name}（CC BY 4.0）。上屋つきの低いホーム（OTRP の斜め・坂に建つ 112 配置）。シートは blender/render.py が描く（sheetlib の station_canopy.py）",
                         name, PLATFORM_INTRO_YEAR, "stop", "track", STATION_STOP_VALUES, f"1,1,{sheet_rows.CANOPY_LAYOUTS}",
                         sheet_rows.CANOPY_ICON_CELL, sheet_rows.CANOPY_CURSOR_CELL, cells, enables=STATION_ENABLES)


def station_house_dat_text(name):
    cells = [("backimage", layout, 0, 0, season, (season, layout)) for season in (0, 1) for layout in range(sheet_rows.STATION_HOUSE_LAYOUTS)]
    return _building_dat(f"# AMI: {name}（CC BY 4.0）。木造の駅舎（ホームの隣の空き地に建てる付属の建物）。シートは blender/render.py が描く（sheetlib の station_house.py）",
                         name, PLATFORM_INTRO_YEAR, "extension", "track", STATION_HOUSE_VALUES, f"1,1,{sheet_rows.STATION_HOUSE_LAYOUTS}",
                         sheet_rows.STATION_HOUSE_ICON_CELL, sheet_rows.STATION_HOUSE_CURSOR_CELL, cells, enables=STATION_ENABLES)


# 都市の駅の建物（#1455・#1467。ADR 0045・0052）: 4 向きの extension。値は 1 マスあたり（費用は level × cost_multiply_post 500 cr、維持費は
# level × 18 cr、容量は level × 32）で、本体が費用と維持費にマスの数を掛ける（level 4 の 2×1 は 4,000 cr・144 cr・容量 256）。登場年は 1960。
# level は、2・3 階建てまでの 3 物が 4、駅ビルの block（4 階）・tower（低層部 2 階と塔 6 階）が 6、slab（5 階）が 7
STATION_BUILDING_LEVELS = {"glass": 4, "vault": 4, "colonnade": 4, "block": 6, "slab": 7, "tower": 6}
STATION_BUILDING_VALUES = {kind: dict(cost=level * 50000, maintenance=level * 1800, level=level) for kind, level in STATION_BUILDING_LEVELS.items()}
STATION_BUILDING_INTRO_YEAR = 1960


def station_building_dat_text(name):
    kind = catalog.RAIL_STATION_BUILDINGS[name]
    w, h = sheet_rows.STATION_BUILDING_SIZES[kind]
    cells = []
    for season in (0, 1):
        for layout in range(sheet_rows.STATION_BUILDING_LAYOUTS):
            for x, y in sheet_rows.station_building_tiles(kind, layout):
                cells.append(("backimage", layout, y, x, season, sheet_rows.station_building_cell(kind, layout, x, y, season)))
                light = sheet_rows.station_building_cell(kind, layout, x, y, season, True)
                if light is not None:  # 足元へこぼれる光（手前の絵）
                    cells.append(("frontimage", layout, y, x, season, light))
    issue, module = ("#1467", "station_building_large.py") if kind in sheet_rows.STATION_BUILDING_LARGE else ("#1455", "station_building.py")
    return _building_dat(f"# AMI: {name}（CC BY 4.0）。都市の駅の建物（駅の隣に建てる付属の建物。{issue}）。シートは blender/render.py が描く（sheetlib の {module}）",
                         name, STATION_BUILDING_INTRO_YEAR, "extension", "track", STATION_BUILDING_VALUES[kind], f"{w},{h},{sheet_rows.STATION_BUILDING_LAYOUTS}",
                         sheet_rows.STATION_BUILDING_ICON_CELLS[kind], sheet_rows.STATION_BUILDING_CURSOR_CELLS[kind], cells, enables=STATION_ENABLES,
                         cursor_offset=",".join(str(v * sheet_rows.sheet_settings.SCALE) for v in sheet_rows.station_building_cursor(kind).offset))


def footbridge_dat_text(name):
    cells = [(key, layout, 0, 0, season, (season * sheet_rows.FOOTBRIDGE_SNOW_ROW + front, layout))
             for season in (0, 1) for layout in range(sheet_rows.FOOTBRIDGE_LAYOUTS) for front, key in enumerate(("backimage", "frontimage"))]
    return _building_dat(f"# AMI: {name}（CC BY 4.0）。跨線橋つきの低いホーム（平地の直線だけ。通路はタイルの境まで延び、隣の橋とつながる）。シートは blender/render.py が描く（sheetlib の station_bridge.py）",
                         name, PLATFORM_INTRO_YEAR, "stop", "track", STATION_STOP_VALUES, f"1,1,{sheet_rows.FOOTBRIDGE_LAYOUTS}",
                         sheet_rows.FOOTBRIDGE_ICON_CELL, sheet_rows.FOOTBRIDGE_CURSOR_CELL, cells, enables=STATION_ENABLES)


# 料金所（building の stop・waytype=road。#690・ADR 0026）: 道路の停留所の作り（SIS の料金所 tg・pak128 の parking・JP Historical の関所と同じ）。荷を扱わない（enables_* を書かない）。
# 道路の向き（layout 0 = 南北、1 = 東西）ごとに奥の絵（島・柱の根元・路面の矢印。車両の下）と手前の絵（屋根・ブース・札・遮断棒。車両の上）。
# シートの並びは sheetlib の tollgate.py（行 = 夏の奥・手前、雪の奥・手前。列 = layout 0・1、その右の列の行 0・1 がアイコン・カーソル。セルは sheet_rows.py）。
# 費用・維持費は操車場の半分（駅の建物の費用の目安。dat の値は 1/100 cr）。駅になる副作用（名前・名札・隣り合う料金所が 1 つの駅）は ADR 0026
TOLLGATE_VALUES = dict(cost=30000, maintenance=900, level=1)
TOLLGATE_INTRO_YEAR = 1900
TOLLGATE_LAYOUTS = sheet_rows.TOLLGATE_LAYOUTS
TOLLGATE_SNOW_ROWS = sheet_rows.TOLLGATE_SNOW_ROWS
TOLLGATE_BOOTH_WORDS = {"staffed": "有人", "etc": "ETC 専用"}
TOLLGATE_LANE_WORDS = {"opposite": "出入口 1 車線ずつ", "same": "同じ向きの 2 車線", "same_reverse": "同じ向きの 2 車線・逆向き"}


def tollgate_dat_text(name):
    booth, lanes = name[len(catalog.PREFIX + "tollgate_"):].split("_", 1)
    cells = [(key, layout, 0, 0, season, (season * TOLLGATE_SNOW_ROWS + front, layout))
             for season in (0, 1) for layout in range(TOLLGATE_LAYOUTS) for front, key in enumerate(("backimage", "frontimage"))]
    return _building_dat(f"# AMI: {name}（CC BY 4.0）。料金所（{TOLLGATE_BOOTH_WORDS[booth]}・{TOLLGATE_LANE_WORDS[lanes]}。道路の停留所の作り。荷を扱わない）。シートは blender/render.py が描く（sheetlib の tollgate.py）",
                         name, TOLLGATE_INTRO_YEAR, "stop", "road", TOLLGATE_VALUES, f"1,1,{TOLLGATE_LAYOUTS}",
                         sheet_rows.TOLLGATE_ICON_CELL, sheet_rows.TOLLGATE_CURSOR_CELL, cells, options=("allow_underground=2",))


# 滑走路の端の建物（building の type=extension・waytype=air。#831）: 過走帯と進入灯。置く向き 4 通り（layout 0 = 滑走路が南・1 = 東・2 = 北・3 = 西。1・3 は縦横が入れ替わる）。
# 絵は地面の印と灯の立体で、車両（飛行機）の下の奥の絵（backimage）だけ。升ごとに絵を持つ（シートの並びは sheetlib の airport.py の airport_building_sheet。セルは sheet_rows.py）。
# 荷を扱わない。隣の自分の駅（halt）に建てる付属の建物（本体の tool_station_building_aux）。費用・維持費は料金所と同じ（駅の建物の目安）
AIRPORT_BUILDING_WORDS = {"overrun": "滑走路の端の飾り（過走帯・末端の灯・進入灯の始め。3 × 4 升）", "approach_lights": "進入灯（1 × 4 升。過走帯の先へ続けて置く）"}
AIRPORT_BUILDING_VALUES = dict(cost=30000, maintenance=900, level=1)


def airport_building_dat_text(name):
    key = catalog.AIRPORT_BUILDINGS[name]
    w0, h0 = sheet_rows.AIRPORT_BUILDING_SIZES[key]
    layouts = sheet_rows.AIRPORT_BUILDING_LAYOUTS
    cells = []
    for season in (0, 1):
        for layout in range(layouts):
            w, h = (w0, h0) if layout % 2 == 0 else (h0, w0)
            row = layout + season * sheet_rows.AIRPORT_BUILDING_SNOW_ROWS
            cells += [("backimage", layout, y, x, season, (row, y * w + x)) for y in range(h) for x in range(w)]
    return _building_dat(f"# AMI: {name}（CC BY 4.0）。{AIRPORT_BUILDING_WORDS[key]}。形の元は pak256 の大型空港（同じ著作者）。シートは blender/render.py が描く（sheetlib の airport.py）",
                         name, DEPOT_INTRO_YEAR, "extension", "air", AIRPORT_BUILDING_VALUES, f"{w0},{h0},{layouts}",
                         sheet_rows.AIRPORT_BUILDING_ICON_CELL, sheet_rows.AIRPORT_BUILDING_CURSOR_CELL, cells)


def _without_tool(name, text):
    """catalog.MENU_HIDDEN_BUILDINGS は icon の行を落とす（cursor を落とすと、その物をスクリプトで建てる時に本体が落ちる）"""
    if name not in catalog.MENU_HIDDEN_BUILDINGS:
        return text
    return "".join(l for l in text.splitlines(True) if not l.startswith("icon="))


def ground_vehicle_dat_text(name):
    """空港の地上の作業車（#1693）: 隣の駅に建てる付属の建物。費用・維持費は滑走路の端の建物と同じ。シートの列は向き、行は夏・雪。アイコン・カーソルは列 4"""
    n = catalog.GROUND_VEHICLE_LAYOUTS
    cells = [("backimage", layout, 0, 0, season, (season, layout)) for season in (0, 1) for layout in range(n)]
    return _building_dat(f"# AMI: {name}（CC BY 4.0）。空港の地上の作業車（{catalog.GROUND_VEHICLES[name]}。隣の駅に建てる付属の建物）。シートは blender/render.py が描く（apron_vehicles.py）",
                         name, DEPOT_INTRO_YEAR, "extension", "air", AIRPORT_BUILDING_VALUES, f"1,1,{n}", (0, n), (1, n), cells, offset=OFFSET)


# エプロンの way に建てる停留所の版（#1795）の 16 配置。奇数は東西の way・偶数は南北の way、8 の位は「建物を回転」で変わる側。値はシートの列（付属の建物の向き）
STOP_LAYOUTS = 16


def stop_column(layout):
    if layout & 1:
        return 0 if layout & 8 else 2
    return 1 if layout & 8 else 3


def _stop_cells():
    return [("backimage", layout, 0, 0, season, (season, stop_column(layout))) for season in (0, 1) for layout in range(STOP_LAYOUTS)]


def _uld_cells():
    """置き場の列（#2021）: 行は端の形（catalog.ULD_END_BITS の順）× 夏・雪"""
    return [("backimage", layout, 0, 0, season, (2 * catalog.ULD_END_BITS.index(layout & 6) + season, stop_column(layout)))
            for season in (0, 1) for layout in range(STOP_LAYOUTS)]


def ground_vehicle_stop_dat_text(name):
    base = catalog.GROUND_VEHICLE_STOPS[name]
    words = catalog.GROUND_CARGO_STOPS[name] if name in catalog.GROUND_CARGO_STOPS else f"空港の地上の作業車（{catalog.GROUND_VEHICLES[base]}）の停留所の版"
    n = catalog.GROUND_VEHICLE_LAYOUTS
    return _building_dat(f"# AMI: {name}（CC BY 4.0）。{words}。エプロンの way の上に建てる。シートは blender/render.py が描く（apron_vehicles.py）",
                         name, DEPOT_INTRO_YEAR, "stop", "air", AIRPORT_BUILDING_VALUES, f"1,1,{STOP_LAYOUTS}", (0, n), (1, n),
                         _uld_cells() if name == catalog.ULD_STOP else _stop_cells(), offset=OFFSET)


def lounge_stop_dat_text(name, words="搭乗待合と固定橋の停留所の版"):
    # cost を書く: 書かないと、空港の停留所は付属の建物より高い倍率（pak128 の cost_multiply_airterminal 1000・cost_multiply_post 500）になる。付属の建物の版と同じ額
    v = dict(cost=100000, level=AIRPORT_TERMINAL_LEVELS["lounge"])
    return _building_dat(f"# AMI: {name}（CC BY 4.0）。{words}。エプロンの way の上に建てる。シートは blender/render.py が描く（sheetlib の airport_terminal.py）",
                         name, LARGE_AIRPORT_INTRO_YEAR, "stop", "air", v, f"1,1,{STOP_LAYOUTS}", sheet_rows.AIR_BUILDING_ICON_CELL, sheet_rows.AIR_BUILDING_CURSOR_CELL,
                         _stop_cells(), enables=("enables_pax=1", "enables_post=1"))


HELIPORT_WORDS = {"a": "地上のヘリポート", "b1": "病院の屋上風（緑の床に黄）", "c": "島や山の小さな発着場"}


def heliport_dat_text(name):
    """ヘリポートの見た目の駐機場（#1858）: 16 向き（どれも同じ絵。向き 4 の停留所は、誘導路につながらない升に建たない）。値は停留所版の作業車と同じ"""
    cells = [("backimage", layout, 0, 0, season, (season, 0)) for season in (0, 1) for layout in range(STOP_LAYOUTS)]
    return _building_dat(f"# AMI: {name}（CC BY 4.0）。{HELIPORT_WORDS[catalog.HELIPORTS[name]]}の見た目の停留所。誘導路の上に建てる。シートは blender/render.py が描く（heliport.py）",
                         name, DEPOT_INTRO_YEAR, "stop", "air", AIRPORT_BUILDING_VALUES, f"1,1,{STOP_LAYOUTS}", (0, 1), (1, 1), cells,
                         enables=("enables_pax=1", "enables_post=1"), offset=OFFSET)


def fire_station_dat_text(name):
    """空港の消防車庫（#1693）: 駅と離れた所にも置ける名所の建物。費用は漁港の飾りと同じく盛土の建物の値"""
    n = catalog.GROUND_VEHICLE_LAYOUTS
    out = _head(f"# AMI: {name}（CC BY 4.0）。空港の消防車庫。シートは blender/render.py が描く（apron_vehicles.py）", "building", name, DEPOT_INTRO_YEAR, before=["type=cur"],
                after=[f"dims=1,1,{n}", *catalog.visitor_lines(name), "chance=0", "noconstruction=1", "needs_ground=1", f"cost={EMBANKMENT_BUILDING_VALUES['cost']}"])
    out += [f"backimage[{layout}][0][0][0][0][{season}]={name}.{season}.{layout},{OFFSET}" for layout in range(n) for season in (0, 1)]
    return NL.join(out) + NL


def fuel_farm_dat_text(name):
    """空港の燃料タンク（#2022）: 駅と離れた所にも置ける 2×2 の名所の建物。cost の値は消防車庫と同じ（建設費は本体が升の数を掛ける）。シートの列は layout*4 + y*2 + x、行は夏・雪"""
    n = catalog.AIRPORT_FUEL_LAYOUTS
    out = _head(f"# AMI: {name}（CC BY 4.0）。空港の燃料タンク。シートは blender/render.py が描く（fuel_farm.py）", "building", name, DEPOT_INTRO_YEAR, before=["type=cur"],
                after=[f"dims=2,2,{n}", *catalog.visitor_lines(name), "chance=0", "noconstruction=1", "needs_ground=1", f"cost={EMBANKMENT_BUILDING_VALUES['cost']}"])
    out += [f"backimage[{layout}][{y}][{x}][0][0][{season}]={name}.{season}.{layout * 4 + y * 2 + x},{OFFSET}"
            for layout in range(n) for y in range(2) for x in range(2) for season in (0, 1)]
    return NL.join(out) + NL


# 大型の駐機場と 3×3 の格納庫（#1046。ADR 0032）。形と dat の作りの元は pak256 の pak256_airport_large・pak256_hangar_3x3・pak256_hangar_3x3_bay
# （objects/airport/air_stop_large・hangar_3x3 の yaml）。シートの並びは sheet_rows.py（AIR_STAND_*・HANGAR_*・車庫は DEPOT_*）。
# - 駐機場: type=stop・旅客と郵便・1 升・向き 4（0 = 南につながる・1 = 東・2 = 北・3 = 西）。奥の絵だけ
# - 格納庫の建物: type=extension・3×3・向き 4（口の側。0 = 南・1 = 東・2 = 北・3 = 西）。口の升（HANGAR_MOUTH）は絵を持たない（本体が建物を建てない）
# - 車庫: type=depot・1 升・向き 4。絵は口の升の 1 升分（奥と手前。建物は 4 向きとも飛行機の上。pak256 #529）
# 値（2026-12-21、ユーザーの決定。#1046）: level と登場年だけを書き、cost・maintenance は書かない（pak256 の yaml と同じ）。makeobj が PRICE_MAGIC にし、
# 本体が level と simuconf.tab（pak128）から決める。駐機場は level 4（費用 400000・維持費 7200・旅客の容量 128）、格納庫の建物は level 1（50000・1800）、
# 車庫は level を書かない（cost_depot_air 1250000・maintenance_building 1800）。額は本体の読みとゲームで確かめた値（進捗管理から）
LARGE_AIRPORT_VALUES = {"stand": dict(level=4), "hangar": dict(level=1), "bay": dict()}
LARGE_AIRPORT_INTRO_YEAR = 1900
# 地方空港の付属の建物（#1692）。cost・maintenance は書かない（大型の駐機場と同じ。本体が level と simuconf.tab から決める）。
# 旅客の容量は level × 32（本館・角の棟 128・別館 96・展望デッキ・待合 64・渡り廊下・管制塔 32。大型空港の高い管制塔 64）。貨物上屋（#2020）は貨物だけを 128
AIRPORT_TERMINAL_LEVELS = {"main": 4, "annex": 3, "annex_solar": 3, "deck": 2, "corner": 4, "corridor": 1, "tower": 1, "tower_tall": 2, "cargo_shed": 4, "lounge": 2,
                           "concourse": 3, "concourse_end": 2, "concourse_t": 4, "concourse_corner": 4,
                           "concourse_diagonal": 3, "concourse_diagonal_fill": 2, "concourse_diagonal_fill_bridge": 2, "concourse_diagonal_joint": 3, "concourse_diagonal_joint_left": 3, "concourse_diagonal_end": 2}
# 大型空港の中央棟（#1768）の level。1 升ごとの値（本体は駅の升ごとに容量を足すので、12 升で本館 12 棟分）
AIRPORT_HALL_LEVEL = 4
AIRPORT_TERMINAL_WORDS = {"main": "旅客ターミナルの本館（入口と吹き抜けと車寄せ）", "annex": "旅客ターミナルの別館", "annex_solar": "旅客ターミナルの別館（屋上に太陽光の板）",
                          "deck": "旅客ターミナルの低い棟（展望デッキ）", "corner": "旅客ターミナルの角の棟（L 字に曲げる所）", "corridor": "旅客ターミナルの渡り廊下",
                          "tower": "管制塔と事務所", "tower_tall": "大型空港の高い管制塔と事務所", "cargo_shed": "貨物上屋（貨物だけを受け付ける）", "lounge": "搭乗待合と固定橋", "concourse": "大型空港の両側が駐機場の棟（まっすぐ）",
                          "concourse_end": "大型空港の両側が駐機場の棟（先端）", "concourse_t": "大型空港の両側が駐機場の棟（T 字）",
                          "concourse_corner": "大型空港の両側が駐機場の棟（L 字の角）",
                          "concourse_diagonal": "大型空港の斜めの棟（升の角から角へ）", "concourse_diagonal_fill": "大型空港の斜めの棟の、隣の升の隅の半分",
                          "concourse_diagonal_fill_bridge": "大型空港の斜めの棟の隅の半分と、斜めの駐機場への固定橋",
                          "concourse_diagonal_joint": "大型空港のまっすぐの棟から斜めの棟への継ぎ目（右へ曲がる）",
                          "concourse_diagonal_joint_left": "大型空港のまっすぐの棟から斜めの棟への継ぎ目（左へ曲がる）", "concourse_diagonal_end": "大型空港の斜めの棟（先端）"}


# 駅前ロータリーの停留所（#1181）。上屋の無い、停車枠の絵だけの道路の停留所。48 配置（OTRP）で曲がりにも建つ: 0〜15 が直線（偶数が南北）、
# 16〜47 が曲がりと斜め。曲がりと斜めは絵を持たない（下の道路の線がそのまま見える）。level と登場年は pak128 の medium のバス停にそろえ、
# cost・maintenance は書かない（本体が level と simuconf.tab から決める）
ROTARY_STOP_VALUES = dict(level=2)
ROTARY_STOP_INTRO_YEAR = 1950
ROTARY_STOP_LAYOUTS = 48


def rotary_stop_dat_text(name):
    cells = [("backimage", layout, 0, 0, 0, (0, 2 + layout % 2) if layout < 16 else None) for layout in range(ROTARY_STOP_LAYOUTS)]
    # 雪の行は消さない。本家は 16 配置に縮めて配置 16 の雪の絵の一覧をカーソルに引くので、2 季節でないと起動で落ちる（#1315）。
    # 季節の数は建物全体で 1 つなので、絵のある 0〜15 にも夏と同じセルを書かないと、降雪地で停車枠が消える
    cells += [("backimage", layout, 0, 0, 1, (0, 2 + layout % 2) if layout < 16 else None) for layout in range(17)]
    return _building_dat(f"# AMI: {name}（CC BY 4.0）。駅前ロータリーの停留所（停車枠の絵だけ。曲がりは絵が無く、下の道路の線が見える）。シートは blender/render.py が描く（sheetlib の rotary_stop.py）",
                         name, ROTARY_STOP_INTRO_YEAR, "stop", "road", ROTARY_STOP_VALUES, f"1,1,{ROTARY_STOP_LAYOUTS}",
                         (0, 0), (0, 1), cells, enables=("enables_pax=1", "enables_post=1"), offset=OFFSET)  # 絵は way と同じ位置で描く


# 屋根つきのバス停・タクシー乗り場（#1454）。平地の直線だけの 16 配置: ビット 0 = 道の向き（0 南北・1 東西）、ビット 1・2 = 端の有無（絵は同じ）、
# ビット 3 = 側（0 は奥の側で車両の下の絵だけ、1 は手前の側で車両の上の絵も持つ）。シートの並びは sheet_rows.shelter_stop_cell。
# cost・maintenance は書かない（本体が level と simuconf.tab から決める）
SHELTER_STOP_VALUES = dict(level=4)
SHELTER_STOP_INTRO_YEAR = 1950
SHELTER_STOP_WORDS = {"flat": "片持ちの平屋根", "vault": "かまぼこ屋根", "wood": "木造の待合小屋", "bus": "バス停", "taxi": "タクシー乗り場"}


def airport_curbside_dat_text(name):
    cells = [(key, layout, 0, 0, season, sheet_rows.airport_curbside_cell(layout, season, front))
             for front, key in enumerate(("backimage", "frontimage")) for layout in range(sheet_rows.SHELTER_STOP_LAYOUTS) for season in (0, 1)]
    return _building_dat(f"# AMI: {name}（CC BY 4.0）。大型空港の中央棟の前の道に置く車寄せの停留所。シートは blender/render.py が描く（sheetlib の airport_curbside.py）",
                         name, SHELTER_STOP_INTRO_YEAR, "stop", "road", SHELTER_STOP_VALUES, f"1,1,{sheet_rows.SHELTER_STOP_LAYOUTS}",
                         sheet_rows.AIRPORT_CURBSIDE_ICON_CELL, sheet_rows.AIRPORT_CURBSIDE_CURSOR_CELL, cells,
                         enables=("enables_pax=1", "enables_post=1"), offset=OFFSET)


def shelter_stop_dat_text(name):
    design, kind = catalog.SHELTER_STOPS[name]
    cells = [(key, layout, 0, 0, season, sheet_rows.shelter_stop_cell(layout, season, front))
             for front, key in enumerate(("backimage", "frontimage")) for layout in range(sheet_rows.SHELTER_STOP_LAYOUTS) for season in (0, 1)]
    return _building_dat(f"# AMI: {name}（CC BY 4.0）。屋根つきの{SHELTER_STOP_WORDS[kind]}（{SHELTER_STOP_WORDS[design]}）。シートは blender/render.py が描く（sheetlib の shelter_stop.py）",
                         name, SHELTER_STOP_INTRO_YEAR, "stop", "road", SHELTER_STOP_VALUES, f"1,1,{sheet_rows.SHELTER_STOP_LAYOUTS}",
                         sheet_rows.SHELTER_STOP_ICON_CELL, sheet_rows.SHELTER_STOP_CURSOR_CELL, cells,
                         enables=("enables_pax=1", "enables_post=1"), offset=OFFSET)  # 絵は way と同じ位置で描く


def airport_stand_dat_text(name):
    cells = [("backimage", layout, 0, 0, season, (season * sheet_rows.AIR_STAND_SNOW_ROW, layout))
             for season in (0, 1) for layout in range(sheet_rows.AIR_STAND_LAYOUTS)]
    return _building_dat(f"# AMI: {name}（CC BY 4.0）。大型の駐機場（停留所。3×3 の真ん中の升に置き、周りの 8 升にエプロンを敷く）。形の元は pak256 の大型空港（同じ著作者）。シートは blender/render.py が描く（sheetlib の airport_large.py）",
                         name, LARGE_AIRPORT_INTRO_YEAR, "stop", "air", LARGE_AIRPORT_VALUES["stand"], f"1,1,{sheet_rows.AIR_STAND_LAYOUTS}",
                         sheet_rows.AIR_STAND_ICON_CELL, sheet_rows.AIR_STAND_CURSOR_CELL, cells, enables=("enables_pax=1", "enables_post=1"))


def diagonal_stand_column(layout):
    """斜めの駐機場の 48 配置 → シートの列。0〜15 は直線（偶数が南北）。16〜47 は、曲がり（0x10 = 北東か南西、0x20 = 南東か北西。ビット 0 = 西を含む）とビット 3 で決まる。
    ビット 1・2 は隣の駅とのつながりで、絵は同じ（本体の bauer/hausbauer.cc の calc_diagonal_station_layout）"""
    if layout < 16:
        return sheet_rows.AIR_DIAGONAL_STAND_STRAIGHT + (layout & 1)
    return sheet_rows.AIR_DIAGONAL_STAND_LAYOUTS.index((layout & 0x39) | 6)


def airport_stand_diagonal_dat_text(name):
    cells = [("backimage", layout, 0, 0, season, (season, diagonal_stand_column(layout))) for season in (0, 1) for layout in range(48)]
    return _building_dat(f"# AMI: {name}（CC BY 4.0）。斜めの搭乗棟の脇の、誘導路の曲がりの升に建つ大型の駐機場（停留所。48 配置は OTRP だけ）。シートは blender/render.py が描く（sheetlib の airport_diagonal_stand.py）",
                         name, LARGE_AIRPORT_INTRO_YEAR, "stop", "air", LARGE_AIRPORT_VALUES["stand"], "1,1,48",
                         sheet_rows.AIR_DIAGONAL_STAND_ICON_CELL, sheet_rows.AIR_DIAGONAL_STAND_CURSOR_CELL, cells, enables=("enables_pax=1", "enables_post=1"))


def airport_stand_bridge_dat_text(name, what="固定橋つきの大型の駐機場（停留所。ゲートから升の辺まで固定橋を延ばし、隣の搭乗待合につなぐ）"):
    cells = [("backimage", layout, 0, 0, season, (season * sheet_rows.AIR_STAND_SNOW_ROW, layout))
             for season in (0, 1) for layout in range(sheet_rows.AIR_STAND_LAYOUTS)]
    return _building_dat(f"# AMI: {name}（CC BY 4.0）。{what}。シートは blender/render.py が描く（sheetlib の airport_large.py）",
                         name, LARGE_AIRPORT_INTRO_YEAR, "stop", "air", LARGE_AIRPORT_VALUES["stand"], f"1,1,{sheet_rows.AIR_STAND_LAYOUTS}",
                         sheet_rows.AIR_STAND_ICON_CELL, sheet_rows.AIR_STAND_CURSOR_CELL, cells, enables=("enables_pax=1", "enables_post=1"))


def airport_terminal_dat_text(name):
    kind = catalog.AIRPORT_TERMINALS[name]
    cells = [("backimage", layout, 0, 0, season, (season, layout))
             for season in (0, 1) for layout in range(sheet_rows.AIR_BUILDING_LAYOUTS)]
    return _building_dat(f"# AMI: {name}（CC BY 4.0）。{AIRPORT_TERMINAL_WORDS[kind]}。空港の駅の隣に建てる付属の建物。シートは blender/render.py が描く（sheetlib の airport_terminal.py）",
                         name, LARGE_AIRPORT_INTRO_YEAR, "extension", "air", dict(level=AIRPORT_TERMINAL_LEVELS[kind]), f"1,1,{sheet_rows.AIR_BUILDING_LAYOUTS}",
                         sheet_rows.AIR_BUILDING_ICON_CELL, sheet_rows.AIR_BUILDING_CURSOR_CELL, cells,
                         enables=("enables_ware=1",) if kind == "cargo_shed" else ("enables_pax=1", "enables_post=1"))


def airport_hall_dat_text(name):
    cells = []
    for season in (0, 1):
        for layout in range(sheet_rows.AIR_HALL_LAYOUTS):
            w, h = sheet_rows.air_hall_size(layout)
            cells += [("backimage", layout, y, x, season, sheet_rows.air_hall_cell(layout, x, y, season)) for y in range(h) for x in range(w)]
    w, h = sheet_rows.AIR_HALL_SIZE
    return _building_dat(f"# AMI: {name}（CC BY 4.0）。大型空港の中央棟（4×3 升）。空港の駅の隣に建てる付属の建物。シートは blender/render.py が描く（sheetlib の airport_concourse.py）",
                         name, LARGE_AIRPORT_INTRO_YEAR, "extension", "air", dict(level=AIRPORT_HALL_LEVEL), f"{w},{h},{sheet_rows.AIR_HALL_LAYOUTS}",
                         sheet_rows.AIR_HALL_ICON_CELL, sheet_rows.AIR_HALL_CURSOR_CELL, cells, enables=("enables_pax=1", "enables_post=1"))


def airport_hangar_dat_text(name):
    n = sheet_rows.HANGAR_SIZE
    cells = []
    for season in (0, 1):
        for layout in range(sheet_rows.HANGAR_LAYOUTS):
            for front, key in enumerate(("backimage", "frontimage")):
                cells += [(key, layout, y, x, season,
                           (season * sheet_rows.HANGAR_SNOW_ROWS + front * sheet_rows.HANGAR_FRONT_ROW + y, layout * n + x))
                          for y in range(n) for x in range(n) if (x, y) != sheet_rows.HANGAR_MOUTH[layout]]
    # 口の升は空の絵（-）。本体は奥と手前の絵が空の升に建物を建てない（bauer/hausbauer.cc の is_empty_building_tile）ので、そこが空いて車庫を置ける。
    # キーを書かないのと同じだが、書かないと dat_linter が missing-tile-image で落とす（意図した空の升は - と書く。#1046）
    cells += [("backimage", layout, y, x, 0, None) for layout, (x, y) in enumerate(sheet_rows.HANGAR_MOUTH)]
    return _building_dat(f"# AMI: {name}（CC BY 4.0）。3×3 の格納庫の建物（停留所の隣に建て、口の側の真ん中の升に誘導路を引いて車庫 {catalog.AIRPORT_HANGAR_BAY} を置く）。形の元は pak256 の大型空港（同じ著作者）。シートは blender/render.py が描く（sheetlib の airport_large.py）",
                         name, LARGE_AIRPORT_INTRO_YEAR, "extension", "air", LARGE_AIRPORT_VALUES["hangar"], f"{n},{n},{sheet_rows.HANGAR_LAYOUTS}",
                         sheet_rows.HANGAR_ICON_CELL, sheet_rows.HANGAR_CURSOR_CELL, cells)


def airport_hangar_bay_dat_text(name):
    cells = [(key, layout, 0, 0, season, (season * DEPOT_SNOW_ROW + front, layout))
             for season in (0, 1) for layout in range(DEPOT_LAYOUTS) for front, key in enumerate(("backimage", "frontimage"))]
    return _building_dat(f"# AMI: {name}（CC BY 4.0）。3×3 の格納庫の車庫（建物 {catalog.AIRPORT_HANGAR} の口の升に置く）。形の元は pak256 の大型空港（同じ著作者）。シートは blender/render.py が描く（sheetlib の airport_large.py）",
                         name, LARGE_AIRPORT_INTRO_YEAR, "depot", "air", LARGE_AIRPORT_VALUES["bay"], f"1,1,{DEPOT_LAYOUTS}",
                         sheet_rows.DEPOT_ICON_CELL, sheet_rows.DEPOT_CURSOR_CELL, cells)


# 転車台・遷車台（#314）。iss の転車台とトラバーサー（../refs/iss/src/util/rail_misc/table.dat）と同じく道路（road）の way 1 つで、
# つながりの無い 1 タイル（image[-]）が転車台、直線と行き止まりが遷車台。速さ 65535 は iss と同じで、本体が道路を自動で選ぶとき
# （橋・トンネルの上の way・町の道路。bauer/wegbauer.cc の weg_search は求める速さ以下でいちばん速い物を選ぶ）に選ばれないようにする。
# 絵はシートの way の位置（IMAGES）で、カーブ・T 字・十字も持つ（iss は持たず、敷くと見えない way が残る）。坂・斜め・分岐の絵は持たない（docs/objects/depot.md の「転車台・遷車台の作り」）
TURNTABLE_VALUES = dict(waytype="road", cost=1000, maintenance=100, topspeed=65535, intro_year=1900)


def turntable_dat_text(name):
    # frontimage を image と同じセルで置くのは、路面軌道（同じタイルの 2 本目の way）より前に描くため（#567）。要らない行に見えても消さない
    v = TURNTABLE_VALUES
    out = _head(f"# AMI: {name}（CC BY 4.0）。転車台・遷車台（道路の way。1 タイルで転車台、直線に敷くと遷車台）。シートは blender/render.py が描く（sheetlib の turntable.py）",
                "way", name, v["intro_year"],
                after=[*_way_values(v), "system_type=0", f"icon=> {name}.0.0", f"cursor={name}.0.1,{OFFSET}"])
    out += _season_way_images(name, ("image",), sheet_rows.WAY_SNOW_ROWS, prefixes=("", "front"))
    return NL.join(out) + NL


# 道路標識（roadsign。#122）。値は #110 の一覧（費用 500 cr。roadsign の cost は cr 単位で、makeobj が 100 倍する。維持費のキーは無い）。
# 効き目は一方通行（single_way）と最低速度（min_speed）だけ。止まれ・最高速度は飾り（本体に速さの上限のキーが無い。#122 の案 A）
ROADSIGN_COST = 500
ROADSIGN_INTRO_YEAR = 1900
ROADSIGN_EFFECT = {"one_way": "single_way=1", "min_50": "min_speed=50"}
ROADSIGN_OFFSET_LEFT = 14  # 左側通行のときのずらし（本体の既定と同じ値を明示する。obj/roadsign.cc の calc_image）。単位はタイルの幅の 1/64（描くときに tile_raster_scale_x で現在のタイルの幅に直す）なので、pak の大きさによらず同じ値（256 でも 14。倍にすると標識が 1 タイル近く外へずれる。#261 の B で確かめた）
ROADSIGN_ICON_CELL = _cell(sheet_rows.ROADSIGN_ICON_CELL)
ROADSIGN_CURSOR_CELL = _cell(sheet_rows.ROADSIGN_CURSOR_CELL)
ROADSIGN_OFFSET = OFFSET  # 道路の way と同じ（sheetlib の ROAD_CY）
TRAFFIC_LIGHT_ICON_CELL = _cell(sheet_rows.TRAFFIC_LIGHT_ICON_CELL)
TRAFFIC_LIGHT_CURSOR_CELL = _cell(sheet_rows.TRAFFIC_LIGHT_CURSOR_CELL)


def roadsign_dat_text(name, key):
    out = _head(f"# AMI: {name}（CC BY 4.0）。道路標識。シートは blender/render.py が描く（sheetlib の roadsign.py）",
                "roadsign", name, ROADSIGN_INTRO_YEAR, before=["waytype=road"],
                after=[f"cost={ROADSIGN_COST}", f"offset_left={ROADSIGN_OFFSET_LEFT}"])
    if key in ROADSIGN_EFFECT:
        out.append(ROADSIGN_EFFECT[key])
    out += [f"icon=> {name}.{ROADSIGN_ICON_CELL}", f"cursor={name}.{ROADSIGN_CURSOR_CELL},{ROADSIGN_OFFSET}"]
    out += [f"image[{i}]={name}.0.{i},{ROADSIGN_OFFSET}" for i in range(4)]
    return NL.join(out) + NL


def traffic_light_dat_text(name):
    """道路の信号機（#824。ADR 0028）。絵は 32 枚（image[g*8+k]。g は状態の組 0〜3、k は向きの番号 0〜7）で、5 枚以上あると本体が自動で切り替わる信号にする
    （並びと意味は sheetlib の trafficlight3d.py と docs/reference/traffic-light.md の 13 章）。offset_left は左側通行のときのずらしで、本体の既定と同じ値を明示する。
    4・6 車線向けの物（catalog.ROADSIGN_MAST_LIGHTS。#1144）も同じ形で、描かない番号は空のセルを指す（枚数が 32 枚に足りないと信号の組が変わるので、行は省かない）"""
    out = _head(f"# AMI: {name}（CC BY 4.0）。道路の信号機。シートは blender/render.py が描く（sheetlib の roadsign.py・trafficlight3d.py。#824）",
                "roadsign", name, ROADSIGN_INTRO_YEAR, before=["waytype=road"],
                after=[f"cost={ROADSIGN_COST}", f"offset_left={ROADSIGN_OFFSET_LEFT}",
                       f"icon=> {name}.{TRAFFIC_LIGHT_ICON_CELL}", f"cursor={name}.{TRAFFIC_LIGHT_CURSOR_CELL},{ROADSIGN_OFFSET}"])
    out += [f"image[{g * 8 + k}]={name}.{g}.{k},{ROADSIGN_OFFSET}" for g in range(4) for k in range(8)]
    return NL.join(out) + NL


def guideway_signal_dat_text(name):
    """新交通の信号機（#1734）。image[向き + 状態 * 4]（向きは北・南・西・東、状態 0 が停止）。階段状の斜めは diagonal[状態 * 8 + 曲がり * 2 + 向き]。
    frontimage・frontdiagonal は、車両より手前に描く絵。描画位置は高架の軌道と同じ -64,-64。
    offset_left=0 は、左右の通行で絵をずらさないため（どちらでも進む向きの左に立つ。#2159）"""
    out = _head(f"# AMI: {name}（CC BY 4.0）。新交通の信号機。シートは blender/render.py が描く（guideway_signal.py。#1734）",
                "roadsign", name, ROADSIGN_INTRO_YEAR, before=["waytype=monorail_track"],
                after=[f"cost={ROADSIGN_COST}", "is_signal=1", "offset_left=0",
                       f"icon=> {name}.{ROADSIGN_ICON_CELL}", f"cursor={name}.{ROADSIGN_CURSOR_CELL},-64,-64"])
    out += [f"image[{s * 4 + d}]={name}.{s}.{d},-64,-64" for s in range(2) for d in range(4)]
    out += [f"frontimage[{s * 4 + d}]={name}.{s + 2}.{d},-64,-64" for s in range(2) for d in range(4)]
    out += [f"diagonal[{s * 8 + d}]={name}.{s + 4}.{d},-64,-64" for s in range(2) for d in range(8)]
    out += [f"frontdiagonal[{s * 8 + d}]={name}.{s + 6}.{d},-64,-64" for s in range(2) for d in range(8)]
    return NL.join(out) + NL


ROADSIGN_CROSSWALK_OFFSET_LEFT = 0  # 点対称（180° 回すと重なる）の路面の絵なので、左側通行でずらさない（iss の横断歩道と同じ）


def crosswalk_dat_text(name, one_way):
    """路面の横断歩道の標識（#162）。両方向は image[0]（南北）・[2]（東西）だけ、一方通行は 4 向き（北・南・西・東行き）"""
    out = _head(f"# AMI: {name}（CC BY 4.0）。路面の横断歩道の標識。シートは blender/render.py が描く（sheetlib の roadsign.py。#162）",
                "roadsign", name, ROADSIGN_INTRO_YEAR, before=["waytype=road"],
                after=[f"cost={ROADSIGN_COST}", f"offset_left={ROADSIGN_CROSSWALK_OFFSET_LEFT}", f"single_way={1 if one_way else 0}",
                       "no_foreground=1",  # 路面の標示は車両の下に描く（#187・#189 の路面表示と同じ。向きによって手前になるのを防ぐ）
                       f"icon=> {name}.{ROADSIGN_ICON_CELL}", f"cursor={name}.{ROADSIGN_CURSOR_CELL},{ROADSIGN_OFFSET}"])
    cell = {0: 0, 1: 1, 2: 2, 3: 3} if one_way else {0: 0, 1: None, 2: 1, 3: None}
    out += [f"image[{i}]={name}.0.{c},{ROADSIGN_OFFSET}" if c is not None else f"image[{i}]=-" for i, c in cell.items()]
    return NL.join(out) + NL


DECK_LAMP_COST = 10


def deck_lamp_dat_text(name):
    """歩行者デッキの灯（#1453）。歩道（水路）に置く信号で、船が通らないので信号の働きは無い。is_signal は、道のつながりが 2 方向のマスにだけ置かせ、
    引いて並べられるようにする。image は直線・曲がり、diagonal は階段状の曲がりが続く所の絵（並びは blender/deck_lamps.py）。
    diagonal のキーを書ける makeobj（60.12 で確かめた）が要る。offset_left=0 は、左側通行でも柵の内側から動かさないため"""
    out = _head(f"# AMI: {name}（CC BY 4.0）。歩行者デッキの灯。シートは blender/render.py が描く（deck_lamps.py。#1453）",
                "roadsign", name, ROADSIGN_INTRO_YEAR, before=["waytype=water"],
                after=[f"cost={DECK_LAMP_COST}", "is_signal=1", "offset_left=0",
                       f"icon=> {name}.{ROADSIGN_ICON_CELL}", f"cursor={name}.{ROADSIGN_CURSOR_CELL},{ROADSIGN_OFFSET}"])
    cols = sheet_rows.DECK_LAMP_COLS
    out += [f"image[{i}]={name}.0.{i},{ROADSIGN_OFFSET}" for i in range(cols)]
    out += [f"diagonal[{i}]={name}.{1 + i // cols}.{i % cols},{ROADSIGN_OFFSET}" for i in range(sheet_rows.DECK_LAMP_DIAGONALS)]
    return NL.join(out) + NL


PLAZA_ITEM_COST = {"clock": 20, "bench": 10, "board": 10}  # cr（roadsign の cost は cr 単位。維持費は持てない）。way-object の cost=2000・1000 と、ゲームの表示の額が同じ
PLAZA_ITEM_OFFSET_LEFT = 0  # 向きは人へ向けた物で、車の左右とは関係ないので、左側通行でずらさない


def plaza_item_dat_text(name, kind):
    """歩道・広場の小物（#1456。catalog.PLAZA_ITEMS）。free_route=1 は、もう一度押すと向きが変わるようにするため（車の行き先を選ぶ働きは、歩道の way では使わない）。
    no_foreground=1 で、つながりの数によらず絵を 1 枚だけ出す（無いと、2 つ以上つながるマスで 2 枚重なる）。絵の並びは plaza_items.py"""
    out = _head(f"# AMI: {name}（CC BY 4.0）。歩道・広場の小物。シートは blender/render.py が描く（plaza_items.py。#1456）",
                "roadsign", name, ROADSIGN_INTRO_YEAR, before=["waytype=water"],
                after=[f"cost={PLAZA_ITEM_COST[kind]}", f"offset_left={PLAZA_ITEM_OFFSET_LEFT}", "free_route=1", "no_foreground=1",
                       f"icon=> {name}.{ROADSIGN_ICON_CELL}", f"cursor={name}.{ROADSIGN_CURSOR_CELL},{ROADSIGN_OFFSET}"])
    out += [f"image[{i}]={name}.0.{i},{ROADSIGN_OFFSET}" for i in range(4)]
    return NL.join(out) + NL


PHONE_BOOTH_INTRO_YEAR = 1954  # 丹頂形の登場（NTT の技術史料館のパネル hct.rd.ntt/panel/pdf/2_F_3_1_1.pdf）
PHONE_BOOTH_COST = 10          # cr
PHONE_BOOTH_BACK = (0, 3)      # walk の image[0]〜[3] のうち、奥の側（北向き = 西の側・東向き = 北の側）の番号


def phone_booth_dat_text(name, kind):
    """丹頂形の電話ボックス（#2203）。シートの行 0 の列 0〜3 が image[0]〜[3] の絵。
    walk は free_route=1 で 1 方向の標識にし、もう一度押すと反対側へ移る。奥の側の絵は frontimage に入れる（image だと歩道の柵の奥の物より下に描かれる）。
    back・front は道路用。back は no_foreground=1 で、つながりの形によらず 1 つだけ車の下に描く。
    front は no_foreground を付けず、直線では本体が前景に使う image[0]・image[3] が車の上に出る（車の下だと、手前の箱がバスに踏まれて見える。#2222）。
    本体は 2 方向の道で 2 つの絵を出すので、曲がり・T 字・十字では箱が 2 つ並ぶ"""
    walk = kind == "walk"
    out = _head(f"# AMI: {name}（CC BY 4.0）。丹頂形の電話ボックス。シートは blender/render.py が描く（phone_booth.py。#2203）",
                "roadsign", name, PHONE_BOOTH_INTRO_YEAR, before=[f"waytype={'water' if walk else 'road'}"],
                after=[f"cost={PHONE_BOOTH_COST}", "offset_left=0", *(["free_route=1"] if walk else ["no_foreground=1"] if kind == "back" else []),
                       f"icon=> {name}.{ROADSIGN_ICON_CELL}", f"cursor={name}.{ROADSIGN_CURSOR_CELL},{ROADSIGN_OFFSET}"])
    for i in range(4):
        cell = f"{name}.0.{i},{ROADSIGN_OFFSET}"
        if walk:
            back = i in PHONE_BOOTH_BACK
            out += [f"image[{i}]={'-' if back else cell}", f"frontimage[{i}]={cell if back else '-'}"]
        else:
            out.append(f"image[{i}]={cell}")
    return NL.join(out) + NL


SIGN_TORII_FRONT = (4, 0, 3, 5)  # 北・南・西・東の frontimage の列（TORII_COLUMN から）


def sign_torii_dat_text(name, material, road):
    """鳥居の標識（#1595。catalog.SIGN_TORII）。歩道用は waytype=water、道路用は road。車の動きは変えない（single_way・free_route などを付けない）。
    image[0]〜[3] はシートの列 2〜5（奥と手前の切り分けは torii.sign_sheet）。値の cost は cr 単位（makeobj が 100 倍する）。
    frontimage は、つながる向きが 1 つのマス（行き止まり）だけで使う。本体は image[i] を車両の下、frontimage[i] を上に描くので、
    image[i] が奥の半分の南・西は向かいの手前の半分を重ね、image[i] が手前の半分の北・東は全体の絵（列 6・7）を上に重ねる"""
    out = _head(f"# AMI: {name}（CC BY 4.0）。鳥居の標識（下の路面を選べる。{'道路' if road else '歩道'}用）。シートは blender/render.py が描く（torii.py。#1595）",
                "roadsign", name, ROADSIGN_INTRO_YEAR, before=[f"waytype={'road' if road else 'water'}"],
                after=[f"cost={TORII_SIGN_COSTS[material]}", "offset_left=0",
                       f"icon=> {name}.0.0", f"cursor={name}.0.1,{ROADSIGN_OFFSET}"])
    for i in range(4):
        out += [f"image[{i}]={name}.0.{TORII_COLUMN + i},{ROADSIGN_OFFSET}",
                f"frontimage[{i}]={name}.0.{TORII_COLUMN + SIGN_TORII_FRONT[i]},{ROADSIGN_OFFSET}"]
    return NL.join(out) + NL


def festival_nobori_dat_text(name):
    """祭りののぼり旗（#2284）。歩道の標識で、通り方は変えない。絵の並びと frontimage の使い方は鳥居の標識（sign_torii_dat_text）と同じ"""
    out = _head(f"# AMI: {name}（CC BY 4.0）。祭りののぼり旗（歩道に置く）。シートは blender/render.py が描く（festival_nobori.py。#2284）",
                "roadsign", name, ROADSIGN_INTRO_YEAR, before=["waytype=water"],
                after=[f"cost={FESTIVAL_NOBORI_COST}", "offset_left=0", f"icon=> {name}.0.0", f"cursor={name}.0.1,{ROADSIGN_OFFSET}"])
    for i in range(4):
        out += [f"image[{i}]={name}.0.{TORII_COLUMN + i},{ROADSIGN_OFFSET}",
                f"frontimage[{i}]={name}.0.{TORII_COLUMN + SIGN_TORII_FRONT[i]},{ROADSIGN_OFFSET}"]
    return NL.join(out) + NL


def airport_gate_dat_text(name):
    """空港の門（#2090。ADR 0074）。道路の標識で、車の動きは変えない。絵の並びと frontimage の使い方は鳥居の標識（sign_torii_dat_text）と同じ"""
    out = _head(f"# AMI: {name}（CC BY 4.0）。空港の門（上がった遮断機。道路に置く）。シートは blender/render.py が描く（airport_gate.py。#2090）",
                "roadsign", name, ROADSIGN_INTRO_YEAR, before=["waytype=road"],
                after=[f"cost={AIRPORT_GATE_COST}", "offset_left=0", f"icon=> {name}.0.0", f"cursor={name}.0.1,{ROADSIGN_OFFSET}"])
    for i in range(4):
        out += [f"image[{i}]={name}.0.{TORII_COLUMN + i},{ROADSIGN_OFFSET}",
                f"frontimage[{i}]={name}.0.{TORII_COLUMN + SIGN_TORII_FRONT[i]},{ROADSIGN_OFFSET}"]
    return NL.join(out) + NL


def worksite_barrier_dat_text(name):
    """工事の通行止めの柵（#2155）。道路の標識で、車の動きは変えない。絵の並びと frontimage の使い方は空港の門と同じ"""
    out = _head(f"# AMI: {name}（CC BY 4.0）。工事の通行止めの柵（道路に置く）。シートは blender/render.py が描く（worksite_barrier.py。#2155）",
                "roadsign", name, ROADSIGN_INTRO_YEAR, before=["waytype=road"],
                after=[f"cost={WORKSITE_BARRIER_COST}", "offset_left=0", f"icon=> {name}.0.0", f"cursor={name}.0.1,{ROADSIGN_OFFSET}"])
    for i in range(4):
        out += [f"image[{i}]={name}.0.{TORII_COLUMN + i},{ROADSIGN_OFFSET}",
                f"frontimage[{i}]={name}.0.{TORII_COLUMN + SIGN_TORII_FRONT[i]},{ROADSIGN_OFFSET}"]
    return NL.join(out) + NL


def airport_guard_dat_text(name):
    """空港の守衛所（#2090。ADR 0074）。1x1 の建物。シートの列は道のある辺（南・東・北・西）で、本体は地図を回すと番号を 1 つ戻す。行は夏・雪。費用は盛土の建物と同じ"""
    v = EMBANKMENT_BUILDING_VALUES
    out = _head(f"# AMI: {name}（CC BY 4.0）。空港の守衛所。シートは blender/render.py が描く（airport_guard.py。#2090）", "building", name,
                v["intro_year"], before=["type=cur"],
                after=["dims=1,1,4", "passengers=0", "chance=0", "noconstruction=1", "needs_ground=1",
                       "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={v['cost']}"])
    for layout in range(4):
        for season in range(2):
            out.append(f"backimage[{layout}][0][0][0][0][{season}]={name}.{season}.{layout},{OFFSET}")
    return NL.join(out) + NL


def sign_gate_dat_text(name):
    """楼門の標識（#1822・#1859。catalog.SIGN_GATES）。歩道用（waytype=water）。single_way=1 で 1 方向の標識にし、もう一度押すと反対の辺へ移る。
    image[0..3] は 北・南・西・東の辺の絵。no_foreground=1 で 2 枚重ねない（T 字・十字で 2 方向になっても門は 1 つ）"""
    out = _head(f"# AMI: {name}（CC BY 4.0）。楼門の標識（歩道に置き、下の路面を選べる。もう一度押すと反対の辺）。シートは blender/render.py が描く（temple_gate.py。#1822）",
                "roadsign", name, ROADSIGN_INTRO_YEAR, before=["waytype=water"],
                after=[f"cost={GATE_SIGN_COST}", "offset_left=0", "no_foreground=1", "single_way=1",
                       f"icon=> {name}.0.0", f"cursor={name}.0.1,{ROADSIGN_OFFSET}"])
    out += [f"image[{i}]={name}.0.{GATE_COLUMN + i},{ROADSIGN_OFFSET}" for i in range(len(catalog.GATE_SIDES))]
    return NL.join(out) + NL


def depot_floor_keys(kind, src):
    """車庫の床の抜き形に使う way の dat のキー（render.py の _depot_floor_way。#500）。配らない way（catalog.NOT_DISTRIBUTED の
    ami_canal）は dat が src に無いので、同じ中身を作って読む（#1138）"""
    name = catalog.DEPOT_FLOOR_WAYS[kind]
    if name in catalog.NOT_DISTRIBUTED:
        return dict(line.split("=", 1) for line in dat_text(name, name).splitlines() if "=" in line)
    return next(o for o in check_lib.read_dats(src) if o["name"] == name)["keys"]


# 斜面を登るロープウェイ（#1513。ADR 0056）。シートの並びは blender/ropeway.py（docs/objects/ropeway.md の「作り」）。
# セルの中のタイルの中心は (128, 159) で、描画位置は -64,-64（pak128。大きさに合わせて掛ける）
ROPEWAY_OFFSET = f"{-64 * sheet_settings.SCALE},{-64 * sheet_settings.SCALE}"
# 値（dat の値は 1/100 cr）。索は懸垂式モノレール（30000・600）の 2/3。駅は AMI の駅（STATION_STOP_VALUES）と同じ、駅舎は駅舎（STATION_HOUSE_VALUES）と同じ。
# 旧い支柱（way-object）は 2 マスなぞって 1 本立てたので、1 マスは半分の値だった。支柱の way は 1 マスで 1 本なので、索の way にこの 1 マス分を足す。AMI の電化（CATENARY_VALUES の 4000・100）と桁がそろう
ROPEWAY_CABLE_VALUES = dict(waytype="monorail_track", speed=45, cost=20000, maintenance=300, intro_year=1900)
ROPEWAY_TOWER_VALUES = dict(cost=8000, maintenance=150, intro_year=1900, topspeed=999)
# 支柱の way（#1675）は、索の way に支柱 1 マス分の値を足す。敷き直すと支柱の費用がかかる
ROPEWAY_MAST_VALUES = dict(ROPEWAY_CABLE_VALUES, cost=ROPEWAY_CABLE_VALUES["cost"] + ROPEWAY_TOWER_VALUES["cost"],
                           maintenance=ROPEWAY_CABLE_VALUES["maintenance"] + ROPEWAY_TOWER_VALUES["maintenance"])
# 索の way-object（#1675）は、安い。最高速度は旧い支柱（999）より上にして、なぞるだけで旧い支柱と置き換わる（本体は速い物だけが置き換える）
ROPEWAY_ROPE_VALUES = dict(cost=1000, maintenance=10, intro_year=1900, topspeed=1000)
ROPEWAY_VEHICLES = {  # 名前: (車両の長さ, 最高速度, 定員, 価格, 走行費（1 km あたり）)
    catalog.ROPEWAY_GONDOLAS[0]: (8, 36, 101, 4500000, 90),  # 交走式
    catalog.ROPEWAY_GONDOLAS[1]: (4, 20, 8, 600000, 15)}  # 循環式
# way のシートの列。行 0 が夏、行 1 が雪。端（s・e・n・w）は索が折り返す滑車
ROPEWAY_WAY_COLS = {"[-]": 0, "[ns]": 0, "[ew]": 1, "[s]": 2, "[e]": 3, "[n]": 4, "[w]": 5, "[sw]": 14, "[nw]": 15, "[ne]": 16, "[se]": 17,
                    "[nse]": 18, "[nsw]": 19, "[new]": 20, "[sew]": 21, "[nsew]": 22}
# 新交通の分岐の絵（#2160）。列は guideway.py の SWITCH_COLS
GUIDEWAY_SWITCH_COLS = {f"[{n}{k + 1}]": 25 + 5 * k + i for k in range(2) for i, n in enumerate(("nse", "new", "nsw", "sew", "nsew"))}
ROPEWAY_SLOPES = ("[12]", "[9]", "[3]", "[6]")  # imageup・imageup2 のキー（列 6〜9・10〜13 の順）
ROPEWAY_WAY_ICON, ROPEWAY_WAY_CURSOR = (0, 23), (0, 24)
ROPEWAY_TOWER_ICON, ROPEWAY_TOWER_CURSOR = (0, 12), (0, 13)
ROPEWAY_STATION_ICON, ROPEWAY_STATION_CURSOR = (0, 4), (1, 4)
ROPEWAY_GONDOLA_DIRS = ("n", "w", "s", "e", "nw", "sw", "se", "ne")  # 車両のシートの列 0〜7
# 斜めの索はマスの中心を通らないので、支柱の絵は索の真ん中へずらす（pak128 の画素）: 向き -> (シートの列, 描画位置)
ROPEWAY_TOWER_DIAG = {"[sw]": (10, (-96, -64)), "[ne]": (10, (-32, -64)), "[nw]": (11, (-64, -80)), "[se]": (11, (-64, -48))}


def ropeway_way_dat_text(name):
    """索の way と、支柱の way（catalog.ROPEWAY_MASTS）。支柱の way は、支柱の手前の絵（シートの行 1）を持ち、雪の端だけが行 2"""
    mast = name in catalog.ROPEWAY_MASTS
    values = ROPEWAY_MAST_VALUES if mast else ROPEWAY_CABLE_VALUES
    what = "ロープウェイの支柱（索の way を支柱のマスだけ敷き直す）" if mast else "ロープウェイの索（車両オフセット量で 1 マス複線にする）"
    out = _head(f"# AMI: {name}（CC BY 4.0）。{what}。シートは blender/render.py が描く（ropeway.py）",
                "way", name, values["intro_year"],
                after=[*_way_values(values, topspeed=values["speed"]), "system_type=0", "draw_as_ding=1",
                       f"icon=> {name}.{_cell(ROPEWAY_WAY_ICON)}", f"cursor={name}.{_cell(ROPEWAY_WAY_CURSOR)},{ROPEWAY_OFFSET}"])
    for season in (0, 1):
        def lines(key, idx, col):
            row = (2 if season and 2 <= col < 6 else 0) if mast else season
            got = [f"{key}{idx}[{season}]={name}.{row}.{col},{ROPEWAY_OFFSET}"]
            if mast and (col < 2 or 6 <= col < 18):  # 支柱の手前の脚。端と分かれ道は支柱が無い
                got.append(f"front{key}{idx}[{season}]={name}.1.{col},{ROPEWAY_OFFSET}")
            return got
        for idx, col in ROPEWAY_WAY_COLS.items():
            out += lines("image", idx, col)
        for idx in ("[sw]", "[nw]", "[ne]", "[se]"):
            out += lines("diagonal", idx, ROPEWAY_WAY_COLS[idx])
        for i, idx in enumerate(ROPEWAY_SLOPES):
            out += lines("imageup", idx, 6 + i)
            out += lines("imageup2", idx, 10 + i)
    return NL.join(out) + NL


def ropeway_rope_dat_text(name):
    out = _wayobj_head(f"# AMI: {name}（CC BY 4.0）。ロープウェイの索をゴンドラの上に重ねる飾り（手前の絵だけ。電化はしない）。シートは blender/render.py が描く（ropeway.py）",
                       name, ROPEWAY_ROPE_VALUES, "monorail_track", "monorail_track", name,
                       icon=_cell(ROPEWAY_WAY_ICON), cursor=_cell(ROPEWAY_WAY_CURSOR))
    out = [f"cursor={name}.{_cell(ROPEWAY_WAY_CURSOR)},{ROPEWAY_OFFSET}" if line.startswith("cursor=") else line for line in out]

    def pair(key, idx, col):
        return [f"back{key}{idx}=-", f"front{key}{idx}={name}.0.{col},{ROPEWAY_OFFSET}"]

    for idx, col in ROPEWAY_WAY_COLS.items():
        out += pair("image", idx, col)
    for idx in ("[sw]", "[nw]", "[ne]", "[se]"):
        out += pair("diagonal", idx, ROPEWAY_WAY_COLS[idx])
    for i, idx in enumerate(ROPEWAY_SLOPES):
        out += pair("imageup", idx, 6 + i) + pair("imageup2", idx, 10 + i)
    return NL.join(out) + NL


def ropeway_tower_dat_text(name):
    out = _wayobj_head(f"# AMI: {name}（CC BY 4.0）。旧い支柱（way-object）。道具には出さず、前の版で立てた物の絵に使う（今は支柱の way を使う。#1675）。シートは blender/render.py が描く（ropeway.py）",
                       name, ROPEWAY_TOWER_VALUES, "monorail_track", "monorail_track", name)
    out = [line for line in out if not line.startswith(("icon=", "cursor="))]  # アイコンとカーソルが無い物は道具に出ない
    scale = sheet_settings.SCALE

    def pair(key, idx, col, offset=None):
        off = ROPEWAY_OFFSET if offset is None else f"{offset[0] * scale},{offset[1] * scale}"
        return [f"{side}{key}{idx}={name}.{row}.{col},{off}" for side, row in (("back", 0), ("front", 1))]

    # 本体は支柱の向きを、なぞった向きだけで決める（1 マスだけ置くと [-] になり、索の向きは見ない。obj/wayobj.cc の calc_image）。
    # 2 マスなぞると両端が逆向き（[s] と [n]、[e] と [w]）になるので、[n]・[w] を空にして、向きの合った 1 本だけを立てる
    for idx, col in (("[-]", 0), ("[ns]", 0), ("[s]", 0), ("[ew]", 1), ("[e]", 1)):
        out += pair("image", idx, col)
    out += [f"{side}image{idx}=-" for idx in ("[n]", "[w]") for side in ("back", "front")]
    for i, idx in enumerate(ROPEWAY_SLOPES):
        out += pair("imageup", idx, 2 + i) + pair("imageup2", idx, 6 + i)
    for idx, (col, offset) in ROPEWAY_TOWER_DIAG.items():
        out += pair("image", idx, col, offset) + pair("diagonal", idx, col, offset)
    return NL.join(out) + NL


def ropeway_station_dat_text(name):
    """駅（stop）と駅舎（extension）。シートは行 0・1 が夏の奥・手前、行 2・3 が雪の奥・手前、列 0〜3 が索の出る向き（南・東・北・西）、列 4 がアイコン・カーソル。
    駅舎は、本体が選ぶ向き 0 で入口が南になるように列を 2 ずらす"""
    hall = name == catalog.ROPEWAY_HALL
    turn = 2 if hall else 0
    cells = [(key, layout, 0, 0, season, (2 * season + front, (layout + turn) % 4))
             for season in (0, 1) for layout in range(4) for front, key in enumerate(("backimage", "frontimage"))]
    return _building_dat(f"# AMI: {name}（CC BY 4.0）。ロープウェイの{'駅舎' if hall else '駅'}。シートは blender/render.py が描く（ropeway.py）",
                         name, PLATFORM_INTRO_YEAR, "extension" if hall else "stop", "monorail_track",
                         STATION_HOUSE_VALUES if hall else STATION_STOP_VALUES, "1,1,4", ROPEWAY_STATION_ICON, ROPEWAY_STATION_CURSOR,
                         cells, enables=("enables_pax=1",), offset=ROPEWAY_OFFSET)


def ropeway_vehicle_dat_text(name):
    length, speed, seats, cost, running = ROPEWAY_VEHICLES[name]
    out = _head(f"# AMI: {name}（CC BY 4.0）。ロープウェイのゴンドラ。シートは blender/render.py が描く（ropeway.py）", "vehicle", name, 1900,
                after=["waytype=monorail_track", "engine_type=battery", "freight=Passagiere", f"payload={seats}", f"speed={speed}",
                       "power=200", "gear=200", "weight=4", f"length={length}", f"cost={cost}", f"runningcost={running}",
                       "constraint[prev][0]=none", "constraint[next][0]=none"])
    out += [f"emptyimage[{d}]={name}.0.{i},{ROPEWAY_OFFSET}" for i, d in enumerate(ROPEWAY_GONDOLA_DIRS)]
    return NL.join(out) + NL


# 新交通（#1702）。シートの並びはロープウェイの索の way・ゴンドラと同じ（ROPEWAY_WAY_COLS・ROPEWAY_GONDOLA_DIRS）で、行 0 が奥・行 1 が手前の絵。
# 雪の絵は行 2（奥）・行 3（手前）で、列は夏と同じ。値は高架の跨座式モノレールと同じで、最高速度だけ 60
GUIDEWAY_VALUES = dict(waytype="monorail_track", speed=60, cost=30000 * ELEV_COST_K, maintenance=600 * ELEV_COST_K, intro_year=1900)
GUIDEWAY_CAR_VALUES = dict(length=8, speed=60, seats=60, cost=600000, running=15, weight=4)


def guideway_way_dat_text(name):
    values = GUIDEWAY_VALUES
    what = "新交通の高架の軌道（柱なし。交差点の上などに敷き分ける）" if name == catalog.GUIDEWAY_NOPILLAR else "新交通の高架の軌道（車両オフセット量で 1 マス複線）"
    out = _head(f"# AMI: {name}（CC BY 4.0）。{what}。シートは blender/render.py が描く（guideway.py）", "way", name, values["intro_year"],
                after=[*_way_values(values, topspeed=values["speed"]), "system_type=1",
                       *(["clip_below=0"] if name in catalog.NO_CLIP_BELOW_WAYS else []),
                       f"icon=> {name}.{_cell(ROPEWAY_WAY_ICON)}", f"cursor={name}.{_cell(ROPEWAY_WAY_CURSOR)},{ROPEWAY_OFFSET}"])

    for season in (0, 1):
        def lines(key, idx, col):
            got = [f"{key}{idx}[{season}]={name}.{2 * season}.{col},{ROPEWAY_OFFSET}"]
            if col >= 6 and col not in (14, 16):  # 直線と端（列 0〜5）は手前の絵を使わない（高架駅の手前の柵を隠す。#1703。奥の絵が側壁も持つ）。sw・ne は空
                got.append(f"front{key}{idx}[{season}]={name}.{2 * season + 1}.{col},{ROPEWAY_OFFSET}")
            return got

        for idx, col in {**ROPEWAY_WAY_COLS, **GUIDEWAY_SWITCH_COLS}.items():
            out += lines("image", idx, col)
        for idx in ("[sw]", "[nw]", "[ne]", "[se]"):
            out += lines("diagonal", idx, ROPEWAY_WAY_COLS[idx])
        for i, idx in enumerate(ROPEWAY_SLOPES):
            out += lines("imageup", idx, 6 + i)
            out += lines("imageup2", idx, 10 + i)
    return NL.join(out) + NL


# 新交通の地上・橋・トンネル（#1954）。地上は跨座式の地上と同じ値（最高速度は 60）。橋は 2 倍、トンネルは 4 倍
GUIDEWAY_GROUND_VALUES = dict(waytype="monorail_track", speed=60, cost=30000, maintenance=600, intro_year=1900)


def _guideway_head(name, obj, what, cost_k, icon_col, extra, offset=ROPEWAY_OFFSET):
    v = GUIDEWAY_GROUND_VALUES
    return _head(f"# AMI: {name}（CC BY 4.0）。{what}。シートは blender/render.py が描く（guideway_ground.py）", obj, name, v["intro_year"],
                 after=[*_way_values(v, cost_k, topspeed=v["speed"]), *extra, f"icon=> {name}.0.{icon_col}", f"cursor={name}.0.{icon_col + 1},{offset}"])


def guideway_ground_dat_text(name):
    out = _guideway_head(name, "way", "新交通の地上の軌道", 1, ROPEWAY_WAY_ICON[1], ["system_type=0"])
    for season in (0, 1):
        def lines(key, idx, col):
            got = [f"{key}{idx}[{season}]={name}.{2 * season}.{col},{ROPEWAY_OFFSET}"]
            if col >= 6 and col not in (14, 16):  # 手前の絵は坂・角・分岐だけ（直線と端は高架駅の手前の柵を隠すので持たない。sw・ne は空）
                got.append(f"front{key}{idx}[{season}]={name}.{2 * season + 1}.{col},{ROPEWAY_OFFSET}")
            return got

        for idx, col in {**ROPEWAY_WAY_COLS, **GUIDEWAY_SWITCH_COLS}.items():
            out += lines("image", idx, col)
        for idx in ("[sw]", "[nw]", "[ne]", "[se]"):
            out += lines("diagonal", idx, ROPEWAY_WAY_COLS[idx])
        for i, idx in enumerate(ROPEWAY_SLOPES):
            out += lines("imageup", idx, 6 + i)
            out += lines("imageup2", idx, 10 + i)
    return NL.join(out) + NL


# 橋のシート: 行 0 奥・行 1 手前（夏）、行 2・3 が雪。列は 0 NS・1 EW、2〜5 ramp・6〜9 ramp2・10〜13 start・14〜17 start2（n w s e）、18 橋脚、19 空、20 アイコン
GUIDEWAY_BRIDGE_EMPTY = 19


def guideway_bridge_dat_text(name):
    out = _guideway_head(name, "bridge", "新交通の橋", BRIDGE_COST_K, 20, ["pillar_distance=2", "clip_below=0"])
    cells = {"image[ns]": 0, "image[ew]": 1, "pillar[s]": 18, "pillar[w]": 18}
    for kind, col in (("ramp", 2), ("ramp2", 6), ("start", 10), ("start2", 14)):
        cells.update({f"{kind}[{d}]": col + i for i, d in enumerate("nwse")})
    for season in (0, 1):
        out += [f"back{k}[{season}]={name}.{2 * season}.{c},{ROPEWAY_OFFSET}" for k, c in cells.items()]
        # makeobj は手前のキーが無いと警告する。手前の絵の無い物は空のセル
        front = {k: (c if k.startswith("ramp") else GUIDEWAY_BRIDGE_EMPTY) for k, c in cells.items()}
        front.update(dict.fromkeys(("image2[ns]", "image2[ew]", "pillar2[s]", "pillar2[w]"), GUIDEWAY_BRIDGE_EMPTY))
        out += [f"front{k}[{season}]={name}.{2 * season + 1}.{c},{ROPEWAY_OFFSET}" for k, c in front.items()]
    return NL.join(out) + NL


def guideway_tunnel_dat_text(name):
    # 行 0 奥・行 1 手前（夏）、行 2・3 が雪。列 0〜3 が n・w・s・e、4 アイコン。セルの中の位置は線路・道路の坑口と同じ（OFFSET）
    out = _guideway_head(name, "tunnel", "新交通のトンネル", TUNNEL_COST_K, 4, [f"way={catalog.GUIDEWAY_GROUND}"], OFFSET)
    out += [f"{side}image[{d}][{season}]={name}.{2 * season + r}.{c},{OFFSET}"
            for season in (0, 1) for c, d in enumerate("nwse") for r, side in enumerate(("back", "front"))]
    return NL.join(out) + NL


def guideway_vehicle_dat_text(name):
    v = GUIDEWAY_CAR_VALUES
    out = _head(f"# AMI: {name}（CC BY 4.0）。新交通の車両。シートは blender/render.py が描く（guideway.py）", "vehicle", name, 1900,
                after=["waytype=monorail_track", "engine_type=battery", "freight=Passagiere", f"payload={v['seats']}", f"speed={v['speed']}",
                       "power=200", "gear=200", f"weight={v['weight']}", f"length={v['length']}", f"cost={v['cost']}", f"runningcost={v['running']}"])
    out += [f"emptyimage[{d}]={name}.0.{i},{ROPEWAY_OFFSET}" for i, d in enumerate(ROPEWAY_GONDOLA_DIRS)]
    return NL.join(out) + NL


def guideway_station_dat_text(name):
    # 行 0・1 が夏の奥・手前、行 2・3 が雪の奥・手前（guideway_station.py）。列 = layout 0〜7、列 8・9 がアイコン・カーソル
    cells = [(key, layout, 0, 0, season, (2 * season + row, layout))
             for season in (0, 1) for layout in range(8) for row, key in enumerate(("backimage", "frontimage"))]
    return _building_dat(f"# AMI: {name}（CC BY 4.0）。新交通の高架駅。シートは blender/render.py が描く（guideway_station.py）", name, 1900, "stop",
                         "monorail_track", STATION_STOP_VALUES, "1,1,8", (0, 8), (0, 9), cells, enables=STATION_ENABLES, offset=ROPEWAY_OFFSET)


# 駅の橋（#1766）。橋は道路の升のバス停、階段は歩道（船の way）の升の停留所。16 配置: ビット 0 = way の向き、ビット 3 = 側
# （橋は寄せる側。階段は道路の側）。値は AMI の小さいバス停（駅前ロータリー）と同じで、cost・maintenance は書かない
def guideway_footbridge_dat_text(name):
    stairs = name in catalog.GUIDEWAY_FOOTBRIDGE_STAIRS
    columns = 4
    cells = [(key, layout, 0, 0, season, (2 * season + row, (layout & 1) + (2 if layout & 8 else 0)))
             for row, key in enumerate(("backimage", "frontimage")) for layout in range(16) for season in (0, 1)]
    what = "新交通の駅の橋の階段。歩道の升に置く" if stairs else "新交通の駅の橋。道路の升に置くバス停"
    return _building_dat(f"# AMI: {name}（CC BY 4.0）。{what}。シートは blender/render.py が描く（guideway_footbridge.py）", name, 1900, "stop",
                         "water" if stairs else "road", ROTARY_STOP_VALUES, "1,1,16", (0, columns), (0, columns + 1), cells,
                         enables=("enables_pax=1", "enables_post=1"), offset=ROPEWAY_OFFSET)


def raise_cursor(text):
    """dat の文の cursor= の offset を check_lib.CURSOR_RAISE だけ上げる（roadsign は上げない。#1411）。書き出す直前に通すので、
    物ごとの dat の作り方は置く絵と同じ offset のままでよい"""
    obj = None
    out = []
    for line in text.split(NL):
        if line.startswith("obj="):
            obj = line[len("obj="):]
        elif line.startswith("cursor=") and obj != "roadsign":
            line = re.sub(r",(-?\d+),(-?\d+)$", lambda m: f",{m[1]},{int(m[2]) - check_lib.CURSOR_RAISE}", line)
        out.append(line)
    return NL.join(out)


def put(name, text):
    """dat を書く。配らない物（catalog.NOT_DISTRIBUTED。#680）は書かない"""
    if name in catalog.NOT_DISTRIBUTED:
        return
    with open(os.path.join(SRC, name + ".dat"), "w", encoding="utf8", newline=NL) as f:
        f.write(raise_cursor(text))
    print(f"[dat] {name}.dat" + (f"（pak{sheet_settings.PAK_SIZE}）" if sheet_settings.SCALE != 1 else ""))


def main():
    # --out <フォルダ>: src/ の代わりにそこへ書く（check.sh が src/ を消さずに書き忘れを比べる。#326）。src/ に書くときは、
    # check.sh・build.py と重ならないようにロックを取る（src_lock.py）
    global SRC
    if len(sys.argv) == 3 and sys.argv[1] == "--out":
        SRC = sys.argv[2]
        write_all()
        return
    if len(sys.argv) != 1:
        sys.exit("使い方: ami_dat.py [--out <フォルダ>]")
    with src_lock.hold("ami_dat.py"):
        write_all()


def write_all():
    os.makedirs(SRC, exist_ok=True)
    for name, sheet in BUILT.items():
        put(name, dat_text(name, sheet))
    for name, sheet in WALLS.items():
        put(name, wall_dat_text(name, sheet, old=catalog.is_old(name)))
    for _o in (False, True):  # 新と旧（#26）
        _tw = f"ami_wall_rail_{'old_' if _o else ''}twin"
        put(_tw, wall_dat_text(_tw, catalog.wall_rail("back", _o), twin=True, old=_o))
    for name, sheet in CATENARY.items():
        put(name, wall_dat_text(name, sheet, catenary=True, old=catalog.is_old(name)))
    put(catalog.TRAM_CATENARY, wall_dat_text(catalog.TRAM_CATENARY, catalog.TRAM_CATENARY, catenary=True, tram=True))
    for name, (road, cat, old) in TUNNEL_WALLS.items():
        put(name, wall_dat_text(name, name, road=road, catenary=cat, old=old, tunnel=True))
    for name, suspended in catalog.MONORAIL_POWERS.items():
        put(name, monorail_power_dat_text(name, suspended))
    for name, power in catalog.MONORAIL_PILLARS.items():
        put(name, monorail_power_dat_text(
            name, True, values=MONORAIL_POWER_PILLAR_VALUES if power else MONORAIL_PILLAR_VALUES,
            kind="懸垂式モノレールの柱と梁（坂と丘の手前で消える分を描き足す" + ("。給電を兼ねる" if power else "") + "）",
            own_waytype="electrified_track" if power else "monorail_track", front=power))
    put(catalog.MAGLEV_GUIDE, monorail_power_dat_text(catalog.MAGLEV_GUIDE, False, "maglev_track", MAGLEV_GUIDE_VALUES,
                                                      "超電導リニアのガイド（U 字の側壁とコイル。電化を兼ねる）"))
    put(catalog.MAGLEV_TUBE_COVER, monorail_power_dat_text(catalog.MAGLEV_TUBE_COVER, False, "maglev_track", MAGLEV_TUBE_COVER_VALUES,
                                                           "チューブ式リニアのチューブ（輪の骨組み。電化しない）", "maglev_track"))
    for _o in (False, True):  # 新と旧（#26）
        _tw = f"ami_wall_rail_{'old_' if _o else ''}twin_catenary"
        put(_tw, wall_dat_text(_tw, _tw + "_back", twin=True, catenary=True, old=_o))
    for name, sheet in ROAD_WALLS.items():
        put(name, wall_dat_text(name, sheet, road=True))
    for name in ROAD_GUARDS:
        put(name, wall_dat_text(name, name, road=True))
    put(catalog.SNOW_POLE, wall_dat_text(catalog.SNOW_POLE, catalog.SNOW_POLE, road=True))  # スノーポール（#2175）。値はガードレールと同じ
    put(catalog.SUZURAN_LAMP, wall_dat_text(catalog.SUZURAN_LAMP, catalog.SUZURAN_LAMP, road=True))  # すずらん灯（#2199）
    put(catalog.SHOTENGAI_GATE, wall_dat_text(catalog.SHOTENGAI_GATE, catalog.SHOTENGAI_GATE, road=True))  # 商店街の門（#2200）
    # 工事の仮囲い（#2143）。値は道路の壁と同じ（wall_dat_text の既定）。線路の版は道路の版のシートを借り、アイコン・カーソルは別のセル
    for name in catalog.HOARDINGS:
        put(name, wall_dat_text(name, name.replace("_rail_", "_road_"), road="_road_" in name))
    put(catalog.ROAD_WALL_TWIN, wall_dat_text(catalog.ROAD_WALL_TWIN, "ami_wall_road_back", twin=True, road=True))
    put(catalog.ROAD_WALL_CLEAR, road_wall_clear_dat_text(catalog.ROAD_WALL_CLEAR))
    for name, sheet in ROAD_DIVIDERS.items():
        put(name, wall_dat_text(name, sheet, road=True, divider=True))
    # twin_divider のアイコン・カーソルは front_divider のシートの、どの dat も指さないセル（TWIN_ICON_CELLS。壁の twin は back のシートの同じセル）
    put(catalog.ROAD_DIVIDER_TWIN, wall_dat_text(catalog.ROAD_DIVIDER_TWIN, catalog.ROAD_DIVIDERS["front"], twin=True, road=True, divider=True))
    for name, sheet in ROAD_PLANTERS.items():  # 中央分離帯の植栽つきの壁（#693）。twin の絵は西の線が back の壁、東の線が front_planter
        put(name, wall_dat_text(name, sheet, road=True, planter=True))
    put(catalog.ROAD_PLANTER_TWIN, wall_dat_text(catalog.ROAD_PLANTER_TWIN, catalog.ROAD_PLANTERS["front"], twin=True, road=True, planter=True))
    for name in catalog.ROAD_MEDIAN_PLANTS.values():  # 6 車線の分離帯の真ん中の植栽（#1091）。カーブのセルは自分の絵（円弧）
        put(name, wall_dat_text(name, name, road=True))
    for name, (base, _v) in catalog.ROAD_MEDIAN_LIGHTS.items():  # 中央分離帯の街灯（#1143）
        put(name, wall_dat_text(name, name, road=True, divider=base.endswith("_divider"), planter=base.endswith("_planter")))
    for name, front in catalog.ROAD_LIGHT_TWINS.items():
        put(name, wall_dat_text(name, front, twin=True, road=True, divider="_divider" in name, planter="_planter" in name))
    for name, sheet in PIERS.items():
        put(name, pier_dat_text(name, sheet))
    for name in catalog.SIDEWALKS:
        put(name, sidewalk_dat_text(name, name))
    for name, base in catalog.SIDEWALK_ROADS.items():
        put(name, sidewalk_dat_text(name, base))
    put(catalog.BEACH_CORNER, beach_corner_dat_text(catalog.BEACH_CORNER, catalog.BEACH_CORNER_NAME))  # 海岸の角（#2218）
    put(catalog.STONE_ALLEY, sidewalk_dat_text(catalog.STONE_ALLEY, catalog.STONE_ALLEY))  # 石段の路地（#2099）
    put(catalog.SNOW_FENCE, snow_fence_dat_text(catalog.SNOW_FENCE))  # 防雪柵（#2174）
    put(catalog.BALL_NET, ball_net_dat_text(catalog.BALL_NET))  # 防球ネット（#2256）
    for name in catalog.SIDEWALK_WEEDS:
        put(name, sidewalk_dat_text(name, name))
    for name in catalog.AIRPORTS:
        put(name, airport_dat_text(name, name))
    for name in catalog.AIRPORT_RW_GAPS:  # 滑走路の端の脇の 1 マス（#1982）
        put(name, airport_rw_gap_dat_text(name))
    for name in catalog.AIRPORT_OUTER_SOLOS:  # 曲がりの外側の 1 升だけの端（#2060）
        put(name, airport_outer_solo_dat_text(name))
    for name in catalog.AIRPORT_RW_TIPS:  # 短い斜めの角の先（#2013）
        put(name, airport_rw_tip_dat_text(name))
    for name in catalog.AIRPORT_TW_CORNERS:  # 十字の角の先（#2013）
        put(name, airport_tw_corner_dat_text(name))
    for name in catalog.AIRPORT_TW_JOGS:  # 横へ 1 升だけずれる斜めの欠け（#2023）
        put(name, airport_tw_jog_dat_text(name))
    for name in catalog.AIRPORT_EDGE_SHOULDERS:
        put(name, airport_edge_shoulder_dat_text(name))
    for name in catalog.SIDEWALK_WALLS:
        put(name, sidewalk_wall_dat_text(name, name))
    for name, (variant, fence) in catalog.SIDEWALK_POLES.items():
        put(name, sidewalk_wall_dat_text(name, name, SIDEWALK_WALL_POLE_VALUES if fence else SIDEWALK_POLE_VALUES,
                                         f"歩道の柵（{variant}）と電柱" if fence else f"電柱（{variant}。タイルのわきに立てる）"))
    for name, variant in catalog.SIDEWALK_HEDGES.items():
        put(name, sidewalk_wall_dat_text(name, name, SIDEWALK_HEDGE_VALUES, f"歩道の生け垣（{variant}）"))
    for name, (variant, color) in catalog.SIDEWALK_FLOWERS.items():
        put(name, sidewalk_wall_dat_text(name, name, SIDEWALK_FLOWER_VALUES, f"歩道の草花の帯（{color}・{variant}）"))
    for name, (variant, kind) in catalog.SIDEWALK_TREES.items():
        put(name, sidewalk_wall_dat_text(name, name, SIDEWALK_HEDGE_VALUES, f"歩道の街路樹（{kind}・{variant}）"))
    for name, variant in catalog.SIDEWALK_LIGHTS.items():
        put(name, sidewalk_wall_dat_text(name, name, SIDEWALK_LIGHT_VALUES[variant], f"歩道の街灯（{variant}）"))
    put(catalog.QUAY_LIGHT, sidewalk_wall_dat_text(catalog.QUAY_LIGHT, catalog.QUAY_LIGHT, SIDEWALK_LIGHT_LOW_VALUES, "岸壁の照明（舗装の版）"))
    put(catalog.APRON_LIGHT, apron_light_dat_text(catalog.APRON_LIGHT))
    put(catalog.APRON_LANE, apron_lane_dat_text(catalog.APRON_LANE))
    put(catalog.APRON_LANE_CROSS, apron_lane_cross_dat_text(catalog.APRON_LANE_CROSS))
    for name, text in catalog.APRON_SPOTS.items():
        put(name, apron_spot_dat_text(name, text))
    for name, (kind, version) in catalog.SIDEWALK_WA_LAMPS.items():  # 石灯籠・行灯の街灯（#1506）: 値は歩道の低い街灯と同じ
        put(name, sidewalk_wall_dat_text(name, name, SIDEWALK_LIGHT_LOW_VALUES, f"歩道の{WA_LAMP_KINDS[kind]}（{version}）"))
    for name, (kind, version) in catalog.SIDEWALK_WA_RAILS.items():
        put(name, sidewalk_wall_dat_text(name, name, WA_RAILS[kind][1], f"歩道の{WA_RAILS[kind][0]}（{version}）"))
    for name, version in catalog.FESTIVAL_LANTERNS.items():  # 祭りの提灯の列（#2282）: 費用は歩道の柵の半分
        put(name, sidewalk_wall_dat_text(name, name, FESTIVAL_LANTERN_VALUES, f"祭りの提灯の列（{version}）"))
    for name, (kind, version) in catalog.TEMPLE_WALLS.items():
        put(name, sidewalk_wall_dat_text(name, name, TEMPLE_WALL_VALUES[kind][1], f"歩道の{TEMPLE_WALL_VALUES[kind][0]}（{version}）"))
    for name, base in catalog.SIDEWALK_LIGHT_ROADS.items():
        put(name, sidewalk_wall_dat_text(name, base, SIDEWALK_LIGHT_VALUES[catalog.SIDEWALK_LIGHTS[base]],
                                         f"道路の属性の歩道の街灯（{catalog.SIDEWALK_LIGHTS[base]}）", road=True))
    for name, variant in catalog.ROAD_POLES.items():
        put(name, road_pole_dat_text(name, name, variant))
    for name in catalog.EMBANKMENTS:
        put(name, embankment_dat_text(name, name))
    for name, base in catalog.EMBANKMENTS_CLOSED.items():
        put(name, embankment_dat_text(name, base, curve_sheet=name, diagonal="closed"))   # 斜めの絵は北西-南東だけ通常の物（#1045）
    for name, base in catalog.EMBANKMENTS_PYRAMID.items():   # 角を四角錐にした版（#853）。斜めの絵は通常の物と同じ
        put(name, embankment_dat_text(name, base, curve_sheet=name, diagonal=True))
    for name, kind in catalog.MARKINGS.items():
        put(name, marking_dat_text(name, kind))
    for name in catalog.ROAD_WEARS:
        put(name, road_wear_dat_text(name))
    put(catalog.ANTISLIP, antislip_dat_text(catalog.ANTISLIP))
    for name in (*catalog.EMBANKMENT_BUILDINGS, *catalog.EMBANKMENT_BUILDING_SETS):
        put(name, embankment_building_dat_text(name))
    for name in catalog.VIADUCT_BUILDINGS:
        put(name, viaduct_dat_text(name))
    for name in catalog.DECK_ELEVATORS:
        put(name, deck_elevator_dat_text(name))
    for name in catalog.RIVERBED_BUILDINGS:
        put(name, riverbed_dat_text(name))
    for name in catalog.ROCK_BUILDINGS:
        put(name, rock_dat_text(name))
    for name in catalog.PARKING_BUILDINGS:
        put(name, parking_dat_text(name))
    for name in catalog.PARKING_TRUCK_BUILDINGS:
        put(name, parking_dat_text(name, "大型車の駐車場の建物（#2109）。シートは blender/render.py が描く（sheetlib の parking_truck.py）"))
    for name in catalog.PARKING_TOWERS:
        put(name, parking_tower_dat_text(name))
    for name in catalog.QUAY_BUILDINGS:
        put(name, quay_dat_text(name))
    put(catalog.QUAY_STOP, quay_stop_dat_text(catalog.QUAY_STOP))
    for name in catalog.QUAY_WALL_BUILDINGS:
        put(name, quay_dat_text(name))
    put(catalog.QUAY_WALL_STOP, quay_stop_dat_text(catalog.QUAY_WALL_STOP))
    put(catalog.QUAY_LIGHT_STOP, quay_light_stop_dat_text(catalog.QUAY_LIGHT_STOP))
    put(catalog.QUAY_CARGO_STOP, quay_cargo_stop_dat_text(catalog.QUAY_CARGO_STOP))
    put(catalog.QUAY_BOAT_STOP, quay_stop_dat_text(catalog.QUAY_BOAT_STOP, "漁船が横付けしている岸壁の船の停留所。シートは blender/render.py が描く（harbor_work.py）"))
    for name in catalog.LIGHTHOUSES:
        put(name, lighthouse_dat_text(name))
    for name in catalog.QUAY_END_STOPS:  # 出角の隣の端の版（#1681）は、費用・容量・向きの並びが岸壁の停留所の版と同じ
        put(name, quay_end_stop_dat_text(name))
    for name in catalog.WAVE_STOPS:  # 消波ブロック（#1650）は、費用・容量・向きの並びが岸壁の停留所の版と同じ
        put(name, quay_stop_dat_text(name, "消波ブロックの、1×1 の船の停留所。シートは blender/render.py が描く（wave_blocks.py）"))
    for name in catalog.FISHING_BUILDINGS:
        put(name, fishing_dat_text(name))
    for name in catalog.GROUND_VEHICLES:
        put(name, _without_tool(name, ground_vehicle_dat_text(name)))
    for name in catalog.GROUND_VEHICLE_STOPS:
        put(name, ground_vehicle_stop_dat_text(name))
    for name in catalog.HELIPORTS:
        put(name, heliport_dat_text(name))
    put(catalog.AIRPORT_LOUNGE_STOP, lounge_stop_dat_text(catalog.AIRPORT_LOUNGE_STOP))
    for name, kind in catalog.AIRPORT_SIDE_LOUNGES.items():     # #1934
        side = "右" if kind.endswith("right") else "左"
        put(name, lounge_stop_dat_text(name, f"搭乗待合の停留所版。固定橋の先を向いて{side}に、隣の搭乗棟への通路が出る（#1934）"))
    put(catalog.FIRE_STATION, fire_station_dat_text(catalog.FIRE_STATION))
    put(catalog.AIRPORT_FUEL_FARM, fuel_farm_dat_text(catalog.AIRPORT_FUEL_FARM))
    for name in catalog.REST_AREA_BUILDINGS:
        put(name, rest_area_dat_text(name))
    for name in catalog.GAS_STATION_BUILDINGS:
        put(name, gas_station_dat_text(name))
    for name in catalog.KOBAN_BUILDINGS:
        put(name, koban_dat_text(name))
    for name in catalog.FIRE_TOWER_BUILDINGS:
        put(name, fire_tower_dat_text(name))
    for name in catalog.GARBAGE_BUILDINGS:
        put(name, garbage_dat_text(name))
    for name in catalog.FIRE_POST_BUILDINGS:
        put(name, fire_post_dat_text(name))
    for name in catalog.HYDRO_BUILDINGS:
        put(name, hydro_dat_text(name))
    for name in catalog.STALL_BUILDINGS:
        put(name, stall_dat_text(name))
    for name in catalog.BON_YAGURA_BUILDINGS:
        put(name, bon_yagura_dat_text(name))
    for name in catalog.DAM_BUILDINGS:
        put(name, dam_dat_text(name))
    for name in catalog.BEACH_PLOTS:
        put(name, beach_plot_dat_text(name))
    for name in catalog.BEACH_HOUSES:
        put(name, beach_house_dat_text(name))
    for name in catalog.RYOKAN_BUILDINGS:
        put(name, ryokan_dat_text(name))
    for name in catalog.SHRINE_BUILDINGS:
        put(name, shrine_dat_text(name))
    for name in catalog.TEMPLE_BUILDINGS:
        put(name, temple_dat_text(name))
    for name in catalog.BELFRY_BUILDINGS:
        put(name, belfry_dat_text(name))
    for name in catalog.MACHIYA_BUILDINGS:
        put(name, machiya_dat_text(name))
    for name in catalog.DOZO_BUILDINGS:
        put(name, dozo_dat_text(name))
    for name in catalog.SLOPE_BUILDINGS:
        put(name, slope_dat_text(name))
    for name in catalog.FARMHOUSE_BUILDINGS:
        put(name, farmhouse_dat_text(name))
    for name in catalog.MARKET_BUILDINGS:
        put(name, market_dat_text(name))
    for name in catalog.ONSEN_BUILDINGS:
        put(name, onsen_dat_text(name))
    for name in catalog.POWER_LINES:
        put(name, power_line_dat_text(name))
    for name in catalog.POWER_SCENIC:
        put(name, power_scenic_dat_text(name))
    for name in catalog.POWER_SCENIC_TOWERS:
        put(name, power_scenic_tower_dat_text(name))
    for name in catalog.POWER_SCENIC_LEADS:
        put(name, power_scenic_lead_dat_text(name))
    put(catalog.POWER_BRIDGE, power_bridge_dat_text())
    put(catalog.POWER_TUNNEL, power_tunnel_dat_text())
    put(catalog.POWER_UNDER, power_under_dat_text())
    for name in catalog.POWER_YARDS:
        put(name, power_yard_dat_text(name))
    for name in catalog.GREENERY_BUILDINGS:
        put(name, greenery_dat_text(name))
    for name in catalog.GROVE_BUILDINGS:
        put(name, greenery_dat_text(name, "公園や広場の木立", "sheetlib の grove.py"))
    for name in catalog.RIVERSIDE_GROUNDS:
        put(name, riverside_dat_text(name, 3, catalog.RIVERSIDE_GROUND_COST, 1))
    put(catalog.BACKSTOP, riverside_dat_text(catalog.BACKSTOP, 1, catalog.BACKSTOP_COST, 0))
    for name, cost in ((catalog.SOCCER_GOAL, catalog.SOCCER_GOAL_COST), (catalog.SPORTS_TENT, catalog.SPORTS_TENT_COST)):  # 運動場の小物（#2262）
        put(name, riverside_dat_text(name, 1, cost, 0, "riverside_props.py"))
    for name, (_kind, layouts) in catalog.AIRPORT_FENCE_BUILDINGS.items():
        put(name, airport_fence_dat_text(name, layouts))
    put(catalog.AIRPORT_WINDSOCK, airport_windsock_dat_text(catalog.AIRPORT_WINDSOCK, catalog.AIRPORT_WINDSOCK_LAYOUTS))
    for name in catalog.RAIL_MATERIAL_BUILDINGS:
        put(name, rail_material_dat_text(name, catalog.RAIL_MATERIAL_LAYOUTS))
    for name in catalog.WORKSITE_BUILDINGS:
        put(name, worksite_dat_text(name, catalog.WORKSITE_LAYOUTS))
    for name, kind in catalog.WORKSITE_OFFICE_BUILDINGS.items():
        put(name, worksite_office_dat_text(name, catalog.WORKSITE_LAYOUTS, kind == "office"))
    put(catalog.RAIL_SIGNAL_BOX, rail_signal_box_dat_text(catalog.RAIL_SIGNAL_BOX, catalog.RAIL_SIGNAL_BOX_LAYOUTS))
    for name in catalog.PLAYGROUND_BUILDINGS:
        put(name, greenery_dat_text(name, "児童遊園", "sheetlib の playground.py"))
    for name in catalog.CEDAR_BUILDINGS:
        put(name, greenery_dat_text(name, "杉林", "cedar.py"))
    for name in catalog.YUKIGAKOI_BUILDINGS:
        put(name, greenery_dat_text(name, "雪囲い", "yukigakoi.py"))
    for name in catalog.SNOW_PILE_BUILDINGS:
        put(name, greenery_dat_text(name, "雪の山", "snow_pile.py"))
    for name in catalog.BENCH_TREE_BUILDINGS:
        put(name, greenery_dat_text(name, "ベンチを囲む大きな木", "bench_tree.py"))
    for name in catalog.PADDY_BUILDINGS:
        put(name, paddy_dat_text(name))
    for name in catalog.FIELD_BUILDINGS:
        put(name, paddy_dat_text(name, "季節で替わる畑と茶畑", "field.py"))
    for name, (host, side) in catalog.STAYEDS.items():
        put(name, stayed_dat_text(name, host, side))
    # 分岐の追加画像の提供用の物（build.py が別の pak に作り、ex_graft.py で写す）。1 つの dat に --- で区切って並べる
    donors = [dat_text(n, BUILT[n], donor=True) for n in EX_WAYS]
    donors += [wall_dat_text(n, CATENARY.get(n, n), catenary=True, donor=True, tram=n == catalog.TRAM_CATENARY, tunnel=n in TUNNEL_WALLS)
               for n in EX_WAYOBJS]
    with open(os.path.join(SRC, EX_DONORS_DAT), "w", encoding="utf8", newline=NL) as f:
        f.write(raise_cursor(("---" + NL).join(donors)))
    print(f"[dat] {EX_DONORS_DAT}（{len(donors)} 個）")
    for table, text in ((BRIDGES, bridge_dat_text), (TUNNELS, tunnel_dat_text)):
        for name, (base, sheet) in table.items():
            put(name, text(name, base, sheet))
    put(catalog.TRUSS_BRIDGE, truss_bridge_dat_text())
    put(catalog.TRUSS_CATENARY, truss_catenary_dat_text())
    for name in (*catalog.POLE_CATENARY.values(), *catalog.WOODPOLE_CATENARY.values(), *catalog.GATE_CATENARY.values()):
        put(name, ground_catenary_dat_text(name, POLE_CATENARY_TOPSPEED))
    for name, variants in ((catalog.POLE_TWIN_CATENARY, catalog.POLE_CATENARY), (catalog.WOODPOLE_TWIN_CATENARY, catalog.WOODPOLE_CATENARY),
                           (catalog.GATE_TWIN_CATENARY, catalog.GATE_CATENARY)):
        put(name, pole_twin_catenary_dat_text(name, variants))
    put(catalog.WIRE_CATENARY, ground_catenary_dat_text(catalog.WIRE_CATENARY, WIRE_CATENARY_TOPSPEED))
    for name, (track, road) in catalog.CROSSINGS.items():
        put(name, crossing_dat_text(name, track.way, road, catalog.crossing_sheet(road)))
    for name, (track, road) in catalog.STREET_CROSSINGS.items():  # 細い田舎道の踏切（#1331・#1348）
        put(name, crossing_dat_text(name, track.way, road, catalog.crossing_sheet(road)))
    for name, (track, road) in catalog.SIDEWALK_CROSSINGS.items():  # 歩道の踏切（#1373）
        put(name, crossing_dat_text(name, track.way, road, catalog.crossing_sheet(road)))
    for name, (narrow, road) in catalog.NARROW_ROAD_CROSSINGS.items():  # 狭軌の踏切（#663）
        put(name, crossing_dat_text(name, narrow, road, catalog.narrow_crossing_sheet(road)))
    for name, (narrow, track) in catalog.NARROW_RAIL_CROSSINGS.items():
        put(name, narrow_rail_crossing_dat_text(name, narrow, track))
    for name, way in catalog.CANAL_CROSSINGS.items():
        put(name, canal_crossing_dat_text(name, way))
    for name, (way, art, water_speed) in catalog.CANAL_CROSSING_COPIES.items():  # 用水路の暗渠に替わらないための写し（#1802）
        put(name, canal_crossing_dat_text(name, way, art, water_speed, sheet=name if name in catalog.LANE_CANAL_CROSSINGS else None))
    for name, alley in catalog.FOOT_CANAL_CROSSINGS.items():  # 歩道・石段の路地の水路の踏切（#2126）
        put(name, canal_crossing_dat_text(name, catalog.SIDEWALK_CROSSING_ROAD, catalog.ROAD_LOCAL, sheet=name,
                                          road_speed=FOOT_CROSSING_SPEED if alley else SIDEWALK_ROAD_VALUES["topspeed"]))
    for name, (narrow, water_speed) in catalog.NARROW_CANAL_CROSSINGS.items():  # 狭軌 × 運河（#1952）
        put(name, narrow_water_crossing_dat_text(name, narrow, catalog.CANAL, catalog.CANAL_CROSSING_NARROW_RAIL_SHEET, water_speed))
    for name, narrow in catalog.NARROW_DITCH_CROSSINGS.items():  # 狭軌の暗渠（#1952）
        put(name, narrow_water_crossing_dat_text(name, narrow, catalog.DITCH, name))
    for name, narrow in catalog.NARROW_SIDEWALK_CROSSINGS.items():  # 狭軌 × 歩道（#1952）
        put(name, narrow_sidewalk_water_crossing_dat_text(name, narrow))
    for name, way in catalog.DITCH_CROSSINGS.items():  # 用水路の暗渠（#1802）
        put(name, ditch_crossing_dat_text(name, way))
    put(catalog.DITCH, ditch_dat_text(catalog.DITCH))
    for depot in catalog.DEPOTS:
        put(depot.name, depot_dat_text(depot))
    put(catalog.RAIL_YARD, yard_dat_text(catalog.RAIL_YARD))
    put(catalog.RAIL_PLATFORM, platform_dat_text(catalog.RAIL_PLATFORM))
    for name in catalog.RAIL_CANOPIES:  # 上屋つきのホーム: 木の上屋（#1330）、都市型の 2 物（#1451）と階段・エスカレーターの 4 物（#1452）
        put(name, canopy_dat_text(name))
    put(catalog.RAIL_STATION, station_house_dat_text(catalog.RAIL_STATION))
    for name in catalog.RAIL_STATION_BUILDINGS:
        put(name, station_building_dat_text(name))
    for name in catalog.RAIL_FOOTBRIDGES:
        put(name, footbridge_dat_text(name))
    # 路面電車の低床ホーム（#1092）。waytype は tram_track: pak128 の路面軌道のメニューに並ぶ（menuconf.tab の buildings(34,7)）。
    # pak128.Japan の menuconf.tab にはこの行が無い（docs/v1-known-limitations.md）
    for name in catalog.TRAM_PLATFORMS:
        put(name, platform_dat_text(name, "tram_track"))
    for name in catalog.AIRPORT_BUILDINGS:
        put(name, airport_building_dat_text(name))
    for name in catalog.ROTARY_STOPS:
        put(name, rotary_stop_dat_text(name))
    for name in catalog.SHELTER_STOPS:
        put(name, shelter_stop_dat_text(name))
    put(catalog.AIRPORT_CURBSIDE_STOP, airport_curbside_dat_text(catalog.AIRPORT_CURBSIDE_STOP))
    put(catalog.AIRPORT_STAND, airport_stand_dat_text(catalog.AIRPORT_STAND))
    put(catalog.AIRPORT_HANGAR, airport_hangar_dat_text(catalog.AIRPORT_HANGAR))
    put(catalog.AIRPORT_HANGAR_BAY, airport_hangar_bay_dat_text(catalog.AIRPORT_HANGAR_BAY))
    put(catalog.AIRPORT_STAND_DIAGONAL, airport_stand_diagonal_dat_text(catalog.AIRPORT_STAND_DIAGONAL))
    put(catalog.AIRPORT_STAND_BRIDGE, airport_stand_bridge_dat_text(catalog.AIRPORT_STAND_BRIDGE))
    for name, hand in catalog.AIRPORT_STAND_SIDE_BRIDGES.items():
        word = {"right": "右", "left": "左"}[hand]
        put(name, airport_stand_bridge_dat_text(name, f"固定橋つきの大型の駐機場（停留所。機体から見て{word}の辺の隣の搭乗待合から、橋を扉へ振る）"))
    for name in catalog.AIRPORT_TERMINALS:
        put(name, _without_tool(name, airport_terminal_dat_text(name)))
    put(catalog.AIRPORT_HALL, airport_hall_dat_text(catalog.AIRPORT_HALL))
    for name in catalog.TOLLGATES:
        put(name, tollgate_dat_text(name))
    put(catalog.RAIL_TURNTABLE, turntable_dat_text(catalog.RAIL_TURNTABLE))
    for name in (catalog.ROPEWAY_CABLE, *catalog.ROPEWAY_MASTS):  # ロープウェイ（#1513・#1675）
        put(name, ropeway_way_dat_text(name))
    put(catalog.ROPEWAY_ROPE, ropeway_rope_dat_text(catalog.ROPEWAY_ROPE))
    for name in catalog.ROPEWAY_TOWERS:
        put(name, ropeway_tower_dat_text(name))
    for name in (*catalog.ROPEWAY_STATIONS, catalog.ROPEWAY_HALL):
        put(name, ropeway_station_dat_text(name))
    for name in catalog.ROPEWAY_GONDOLAS:
        put(name, ropeway_vehicle_dat_text(name))
    for name in (catalog.GUIDEWAY_WAY, catalog.GUIDEWAY_NOPILLAR):  # 新交通（#1702）
        put(name, guideway_way_dat_text(name))
    put(catalog.GUIDEWAY_GROUND, guideway_ground_dat_text(catalog.GUIDEWAY_GROUND))  # #1954
    put(catalog.GUIDEWAY_BRIDGE, guideway_bridge_dat_text(catalog.GUIDEWAY_BRIDGE))
    put(catalog.GUIDEWAY_TUNNEL, guideway_tunnel_dat_text(catalog.GUIDEWAY_TUNNEL))
    put(catalog.GUIDEWAY_CAR, guideway_vehicle_dat_text(catalog.GUIDEWAY_CAR))
    put(catalog.GUIDEWAY_STATION, guideway_station_dat_text(catalog.GUIDEWAY_STATION))
    put(catalog.GUIDEWAY_SIGNAL, guideway_signal_dat_text(catalog.GUIDEWAY_SIGNAL))
    for name in (catalog.GUIDEWAY_FOOTBRIDGE, *catalog.GUIDEWAY_FOOTBRIDGE_STAIRS):
        put(name, guideway_footbridge_dat_text(name))
    for name, key in catalog.ROADSIGNS.items():
        put(name, roadsign_dat_text(name, key))
    for name, one_way in catalog.ROADSIGN_CROSSWALKS.items():
        put(name, crosswalk_dat_text(name, one_way))
    for name in (*catalog.ROADSIGN_TRAFFIC_LIGHTS, *catalog.ROADSIGN_MAST_LIGHTS):
        put(name, traffic_light_dat_text(name))
    put(catalog.DECK_LAMP, deck_lamp_dat_text(catalog.DECK_LAMP))
    for name, base in {**{n: n for n in catalog.ONSEN_BRIDGES}, **catalog.ONSEN_BRIDGE_ROADS}.items():
        put(name, onsen_bridge_dat_text(name, base))
        put(name + "_way", onsen_way_dat_text(name, base))
    put(catalog.SUSPENSION_BRIDGE, suspension_bridge_dat_text(catalog.SUSPENSION_BRIDGE))
    put(catalog.SIDEWALK_STAIRS_BRIDGE, stairs_bridge_dat_text(catalog.SIDEWALK_STAIRS_BRIDGE))
    for name, kind in catalog.PHONE_BOOTHS.items():
        put(name, phone_booth_dat_text(name, kind))
    for name, kind in catalog.PLAZA_ITEMS.items():
        put(name, plaza_item_dat_text(name, kind))
    for name in catalog.SIGN_GATES:
        put(name, sign_gate_dat_text(name))
    for name, (material, road) in catalog.SIGN_TORII.items():
        put(name, sign_torii_dat_text(name, material, road))
    put(catalog.FESTIVAL_NOBORI, festival_nobori_dat_text(catalog.FESTIVAL_NOBORI))
    put(catalog.AIRPORT_GATE_SIGN, airport_gate_dat_text(catalog.AIRPORT_GATE_SIGN))
    put(catalog.WORKSITE_BARRIER_SIGN, worksite_barrier_dat_text(catalog.WORKSITE_BARRIER_SIGN))
    put(catalog.AIRPORT_GUARDHOUSE, airport_guard_dat_text(catalog.AIRPORT_GUARDHOUSE))


if __name__ == "__main__":
    main()
