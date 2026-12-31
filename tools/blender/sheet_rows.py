"""シートの行の並び（雪の絵・手前の絵の行のずらし）と、建物・標識・踏切・斜張橋の飾りのセルの位置、盛土の建物の layout の数、セルの位置合わせ（offset）、斜張橋の飾りの土台の段の
唯一の定義（Blender を使わない）。

シートを描く側（sheetlib）と、dat を書く側（アドオンの dat を書くスクリプト。AMI の ami_dat.py）が、同じ値を別々に持って
注記でそろえていた（#302。片方だけ直すと、dat が別の行の絵を指す。指す先に別の絵があると検査で拾えない）。
値はここに 1 か所だけ置き、両方がここから引く。sheetlib が読むときも、ami_dat.py が読むときも、Blender を読み込まない。

置くのは「種類ごとの描き方の値」（シートの並びの決まり。全アドオン共通）だけ。どの物がどの並びを使うか
（手前の絵を持つ way・近い斜めの絵を持たない way など）は、アドオンごとの性質なので、アドオンの側（AMI は catalog.py）に置く。
pak の大きさに比例する値（offset）は sheet_settings.SCALE を掛ける。
"""
from collections import namedtuple

import sheet_settings

# ---------------------------------------------------------------- way（線路・道路・運河・歩道・モノレールのシート）
# 行の並び: 奥の絵 4 行 →（手前の絵 4 行）→ 雪の奥の絵 4 行 →（雪の手前の絵 4 行）
WAY_SNOW_ROWS = 4          # 手前の絵を持たない way の、夏の絵から雪の絵までの行のずらし（奥の絵 4 行の下）
WAY_FRONT_ROW = 4          # 手前の絵（frontimage）を持つ way の、奥の絵から手前の絵までの行のずらし
WAY_FRONT_SNOW_ROWS = 8    # 手前の絵を持つ way の、夏の絵から雪の絵までの行のずらし（奥と手前の 8 行の下）
CANAL_SNOW_ROWS = 4        # 運河の雪の行（笠石に雪）
SIDEWALK_SNOW_ROWS = 4     # 歩道の雪の行
AIRPORT_FRONT_ROW = 1      # 空港の奥の路肩の端（outer の back）の、奥の絵から手前の絵までの行のずらし（つながる向きが 1 つのセルだけ。#1420）


# 大型の誘導路の斜めと分岐の絵のセル（行, 列。夏の絵。雪は SIDEWALK_SNOW_ROWS 下。#1825）。列は way の並び（ami_dat.py の IMAGES）と同じ。
# 手前の絵（frontdiagonal・frontimage）は、空いている行 1 に置く。DIAGONAL_FRONTS はエプロン版の物。CORNER の付く 2 つは草地用の物で、
# 帯の舗装の先の三角が後に描かれる升に乗る向き（北東・南東）だけ（#1865。エプロン版の分岐は、手前の絵が無い）
TAXIWAY_DIAGONALS = {"sw": (2, 0), "nw": (2, 1), "ne": (2, 2), "se": (2, 3)}
TAXIWAY_DIAGONAL_FRONTS = {"sw": (1, 0), "nw": (1, 1), "ne": (1, 2)}
TAXIWAY_SWITCHES = {f"{_s}{_n}": (_n + 1, 10 + _i) for _n in (1, 2) for _i, _s in enumerate(("nse", "new", "nsw", "sew"))}
TAXIWAY_CORNER_DIAGONAL_FRONTS = {"ne": (1, 2), "se": (1, 3)}
TAXIWAY_CORNER_SWITCH_FRONTS = {_k: (1, 4 + _i) for _i, _k in enumerate(("nse1", "new1", "nse2", "sew2"))}
TAXIWAY_COLUMNS = 14
# 十字の角の升の路肩に重ねる舗装の三角（#2013）。画面の左（sw）と上（nw）の升へ出る向きだけ（右 ne と下 se は、斜めの手前の絵のセルがそのまま使える）。
# 誘導路のシートの空きに持つ。dat は画像の位置をずらして指す
TAXIWAY_TIPS = {"sw": (1, 8), "nw": (1, 9)}
# 斜めの路肩の角の先の絵が奥と手前の 2 枚に分かれる所（#2013）: (側, つながり方) → 2 枚を重ねた 1 セルの置き場。
# 滑走路の路肩に重ねる道（ami_dat.py の airport_rw_tip_dat_text）は、手前の絵を 1 枚しか持てないので、重ねた物を指す
EDGE_SHOULDER_TIPS = {("ne", "w"): (1, 0)}
# 斜めの帯だけの絵（diag_se の「s」の絵から、誘導路の升に残る角の三角を除いて上下を返した物。#2023 の欠け埋めの道が nw の向きの夏に使う）
EDGE_SHOULDER_STRIP = ("se", (1, 1))
# 横へ 1 升だけずれる斜めの帯を、両端の舗装の折れ目で切った絵（#2060）: 側 → 置き場。つながりが東西の升を基準に描く（南北の升は 1 升斜め隣）。雪は WAY_FRONT_SNOW_ROWS 下
EDGE_SHOULDER_JOGS = {"sw": (1, 1), "ne": (1, 1)}
# 横向きの帯（se・nw）の同じ絵は雪だけ（#2071。夏は今の絵のまま）: 側 → 雪の絵の置き場。両方の升の間の、舗装の升を基準に描く
EDGE_SHOULDER_JOGS_SNOW = {"se": (9, 1), "nw": (9, 1)}
# 大型の滑走路の分岐の絵のセル（置き場は誘導路と同じ）と、斜めの絵のキーが指すセル。斜めの絵は曲がりのセルのまま（見た目は変わらない）で、キーは、
# 隣の升の形が変わったときに本体が滑走路の升の絵を選び直すためにある（weg.cc の calc_image は、斜めの絵を持つ道だけ選び直す。#1865）
RUNWAY_SWITCHES = TAXIWAY_SWITCHES
RUNWAY_DIAGONALS = {"sw": (2, 5), "nw": (2, 6), "ne": (2, 7), "se": (2, 8)}
# 斜めの誘導路の路肩の道（#1865。sheetlib の airport_edge_shoulder_sheet）のうち、手前の絵を持つつながり方: (種類, 側) → dat の添字。
# 描いた絵と違えば、描く側が止まる
EDGE_SHOULDER_FRONTS = {
    ("diag", "nw"): ("ns", "ew", "s", "w", "n", "e", "-", "sw", "nw", "ne", "nse", "new", "nsw", "sew", "nsew"),
    ("diag", "ne"): ("w",), ("diag", "sw"): ("n",),
    **{(_k, _s): ("n", "w") for _k in ("acute", "rw_acute", "rw_obtuse") for _s in ("back", "front")},
    **{(_k, "front"): ("n", "w") for _k in ("short_acute", "rw_short_acute")},   # back は手前の升へ塗らない（#1928）
    **{("bare_acute", _s): ("n", "w") for _s in ("back", "front")},
    ("end", "nw"): ("ns", "ew", "w", "n", "sw", "ne"), ("end", "ne"): ("ew", "n", "e", "nw"),
    ("end", "sw"): ("ns", "w", "s", "nw"),   # se は手前の升へ塗らない（#1928）
}


def canal_snow_rows(has_front):
    """運河のシートの、夏の絵から雪の絵までの行のずらし（閘門に手前の絵がある景観の運河は、手前の絵を持つ way の並び）"""
    return WAY_FRONT_SNOW_ROWS if has_front else CANAL_SNOW_ROWS


def way_snow_rows(has_front):
    """way のシートの、夏の絵から雪の絵までの行のずらし（手前の絵を持つかで違う）"""
    return WAY_FRONT_SNOW_ROWS if has_front else WAY_SNOW_ROWS


# ---------------------------------------------------------------- トンネルの坑口
# 広い坑口（#1102）: 添字 → 隣に坑口のある側（口から見て、高い側の向きを時計回りに 90 度回した側が +1）。並びは本体の
# descriptor/writer/tunnel_writer.cc の "", l, r, m と同じ。どれが選ばれるかは obj/tunnel.cc の tunnel_t::calc_image（docs/reference/way-addon.md）
TUNNEL_BROAD = {"": (), "l": (1,), "r": (-1,), "m": (1, -1)}
# 添字 → 坑口のシートの先頭の行（TUNNEL_BROAD の順に 4 行ずつ: 夏の奥・手前、雪の奥・手前）
TUNNEL_BROAD_ROWS = {bt: 4 * i for i, bt in enumerate(TUNNEL_BROAD)}

# ---------------------------------------------------------------- way-object（壁・橋脚・柵）
WALL_FRONT_ROW = 4         # 壁のシートの、奥の絵から手前の絵までの行のずらし（電化の way-object も同じ並び）
FENCE_FRONT_ROW = 4        # 歩道の柵のシートの手前の絵の行（壁と同じ並び）
PIER_GATE_FRONT_ROW = 4    # 門型の橋脚の手前の絵の行
EMBANKMENT_SNOW_ROWS = 4   # 盛土の雪の行
BRIDGE_SNOW_ROWS = 4       # 橋の雪の行（橋脚は夏と同じセル）

# ---------------------------------------------------------------- 踏切・車庫・操車場
CROSSING_SNOW_ROW = 2      # 踏切の雪の行（夏の奥・手前が行 0・1）
DEPOT_SNOW_ROW = 2         # 車庫の雪の行（夏の奥・手前が行 0・1）
YARD_SNOW_ROW = 1          # 操車場の雪の行（夏の奥の絵が行 0）
# 車庫・操車場の dat の offset（画素。セルの左上から建物の基準点まで）。pak128 は -64,-96。大きな pak は倍。
# GROUND_CY + BUILDING_DROP - 96 = 95 が、線路の絵（GROUND_CY - 32）と同じ行になる（128 のとき）
BUILDING_OFFSET = (-64 * sheet_settings.SCALE, -96 * sheet_settings.SCALE)

# ---------------------------------------------------------------- 車庫・操車場・標識・踏切のセルの位置
# セルは (行, 列)。車庫・操車場は layout の数、標識は 4 向きの列が並び、その右の 1 列がアイコン（行 0）とカーソル（行 1）
DEPOT_LAYOUTS = 4
DEPOT_ICON_CELL = (0, DEPOT_LAYOUTS)
DEPOT_CURSOR_CELL = (1, DEPOT_LAYOUTS)
YARD_LAYOUTS = 8
YARD_ICON_CELL = (0, YARD_LAYOUTS)
YARD_CURSOR_CELL = (1, YARD_LAYOUTS)
# 高架の下の建物（名所の建物。AMI の ami_viaduct_*。#1183）: 種類ごとに 列 = layout（店・改札は 0〜3 = 正面が南・東・北・西、駐輪場（屋根つき・屋根なし）は 0・2 = 列が東西、1・3 = 南北。
# 4〜7 は斜めで、正面が南東・北東・北西・南西。#1355）、
# 行 0 = 夏・行 VIADUCT_SNOW_ROW = 雪（奥の絵）、行 VIADUCT_LIGHT_ROW = 夏・その VIADUCT_SNOW_ROW 下 = 雪の、足元へこぼれる光（手前の絵）。
# その右の列の行 0・1 は空き（名所の建物はアイコン・カーソルを持たない）。offset は車庫と同じ BUILDING_OFFSET
VIADUCT_LAYOUTS = {"shop_a": 8, "shop_b": 8, "gate": 8, "bicycle": 8, "bicycle_open": 8}
VIADUCT_SNOW_ROW = 1
VIADUCT_LIGHT_ROW = 2
VIADUCT_ICON_CELLS = {kind: (0, n) for kind, n in VIADUCT_LAYOUTS.items()}
VIADUCT_CURSOR_CELLS = {kind: (1, n) for kind, n in VIADUCT_LAYOUTS.items()}
# 歩行者デッキのエレベーター棟（名所の建物。AMI の ami_deck_elevator_*。#1453）: 列 = layout（0〜3 = 地上の扉が南・東・北・西。デッキは扉の反対側）、
# 行 0 = 夏・行 DECK_ELEVATOR_SNOW_ROW = 雪（奥の絵）、行 DECK_ELEVATOR_LIGHT_ROW = 夏・その DECK_ELEVATOR_SNOW_ROW 下 = 雪の、地上の扉からこぼれる光（手前の絵）。
# 光は、扉が画面に見える DECK_ELEVATOR_LIT_LAYOUTS だけ（ほかの列は空きで、dat も指さない）。アイコン・カーソルは持たない。offset は車庫と同じ BUILDING_OFFSET
DECK_ELEVATOR_LAYOUTS = 4
DECK_ELEVATOR_LIT_LAYOUTS = (0, 1)
DECK_ELEVATOR_SNOW_ROW = 1
DECK_ELEVATOR_LIGHT_ROW = 2
# プラットホーム（AMI の ami_rail_platform。#691。OTRP の斜め・坂の駅。dims=1,1,112）: 列 = layout % 16、行 = 季節 * PLATFORM_SNOW_ROWS + layout // 16
# （夏が行 0〜6、雪が行 7〜13）。1 つの配置の絵は奥か手前の 1 枚（どちらかは sheetlib の rail_platform.py（判定は platform_layout.py） が決め、dat のキーで振り分ける）。列 16 の行 0・1 がアイコン・カーソル
PLATFORM_SNOW_ROWS = 7
PLATFORM_ICON_CELL = (0, 16)
PLATFORM_CURSOR_CELL = (1, 16)
PLATFORM_COLS = 17


def platform_cell(layout, season):
    """プラットホームの layout と季節（0 = 夏、1 = 雪）のセル (行, 列)"""
    return (season * PLATFORM_SNOW_ROWS + layout // 16, layout % 16)


# 料金所（停留所の作り。AMI の ami_tollgate_*。#690）: 列 0・1 が layout 0・1（南北・東西の道路）、行は 夏の奥・手前、雪の奥・手前。列 2 の行 0・1 がアイコン・カーソル
TOLLGATE_LAYOUTS = 2
TOLLGATE_SNOW_ROWS = 2     # 料金所の雪の行（夏の奥・手前が行 0・1）
TOLLGATE_ICON_CELL = (0, TOLLGATE_LAYOUTS)
TOLLGATE_CURSOR_CELL = (1, TOLLGATE_LAYOUTS)
# 空港の滑走路の端の建物（type=extension。AMI の ami_runway_overrun・ami_runway_approach_lights。#831）: 行 = 向き（layout 0〜3。0 = 滑走路が南・1 = 東・2 = 北・3 = 西）、
# 雪は AIRPORT_BUILDING_SNOW_ROWS 下。列 = 升の番号（y * 幅 + x。幅は向きで変わる）、その右の列の行 0・1 がアイコン・カーソル
AIRPORT_BUILDING_SIZES = {"overrun": (3, 4), "approach_lights": (1, 4)}  # 向き 0 の (横の升, 縦の升)
AIRPORT_BUILDING_LAYOUTS = 4
AIRPORT_BUILDING_SNOW_ROWS = 4
AIRPORT_BUILDING_COLS = 12   # 過走帯の 3 × 4 升が最大
AIRPORT_BUILDING_ICON_CELL = (0, AIRPORT_BUILDING_COLS)
AIRPORT_BUILDING_CURSOR_CELL = (1, AIRPORT_BUILDING_COLS)
# 大型の駐機場（停留所。AMI の ami_air_stop_large。#1046）: 列 = 向き 0〜3（0 = 南につながる・1 = 東・2 = 北・3 = 西）、
# 行 0 = 夏・行 AIR_STAND_SNOW_ROW = 雪（奥の絵だけ。ゲートと搭乗橋は低いので飛行機の下）。列 4 の行 0・1 がアイコン・カーソル
AIR_STAND_LAYOUTS = 4
AIR_STAND_SNOW_ROW = 1
AIR_STAND_ICON_CELL = (0, AIR_STAND_LAYOUTS)
AIR_STAND_CURSOR_CELL = (1, AIR_STAND_LAYOUTS)
# 斜めの駐機場（#1935。airport_diagonal_stand.py）の列: 斜めの 8 配置（本体の配置の番号）と、直線の南北・東西。その右の列の行 0・1 がアイコン・カーソル
AIR_DIAGONAL_STAND_LAYOUTS = (22, 23, 30, 31, 38, 39, 46, 47)
# 配置の番号 → (入る辺の中点, 機首の向き, 横棒の位置)。画面の px（右・下が正）で、横棒の位置は機首の向きの座標（上下なら y・左右なら x）。
# 地図を回すと本体が配置を 22→46→31→39、38→23→47→30 と置き換える（obj/gebaeude.cc の rotate_layout）。絵も同じ順に 90 度ずつ回る向きにする
# （tests/test_catalog_dat.py が確かめる）。横棒は 737-800 の前輪（機首から約 6px）の所。そのままだと升の角で切れる 22・23・38・39 は
# 升に収まる所まで手前に寄せ、30・47 は前輪の所に固定橋の丸い先が重なるので、その手前で止める
AIR_DIAGONAL_STAND_LEADS = {
    22: ((32, -16), (0, 1), 10), 23: ((-32, -16), (0, 1), 10), 30: ((32, 16), (0, -1), 3), 31: ((-32, 16), (0, -1), -4),
    38: ((-32, 16), (1, 0), 21), 39: ((-32, -16), (1, 0), 21), 46: ((32, 16), (-1, 0), -14), 47: ((32, -16), (-1, 0), 2),
}
AIR_DIAGONAL_STAND_STRAIGHT = len(AIR_DIAGONAL_STAND_LAYOUTS)      # 南北の列（次が東西）
AIR_DIAGONAL_STAND_ICON_CELL = (0, AIR_DIAGONAL_STAND_STRAIGHT + 2)
AIR_DIAGONAL_STAND_CURSOR_CELL = (1, AIR_DIAGONAL_STAND_STRAIGHT + 2)

# 地方空港の付属の建物（#1692。ターミナル・管制塔・搭乗待合）: 列 = 向き（layout 0〜3。駐機場の側が南・東・北・西）、行 0 = 夏・行 1 = 雪（奥の絵だけ）。
# 列 4 の行 0・1 がアイコン・カーソル
AIR_BUILDING_LAYOUTS = 4
AIR_BUILDING_ROWS = 2
AIR_BUILDING_ICON_CELL = (0, AIR_BUILDING_LAYOUTS)
AIR_BUILDING_CURSOR_CELL = (1, AIR_BUILDING_LAYOUTS)
# 足元がエプロンの舗装だけの種類（道の側の歩道を敷かない。待合と、両側が駐機場の棟 #1768、高い管制塔 #2008、貨物上屋 #2020）。描く側と render_after.py が同じ定義を読む
AIR_BUILDING_APRON_KINDS = ("lounge", "lounge_stop", "concourse", "concourse_end", "concourse_t", "concourse_corner",
                            "concourse_diagonal", "concourse_diagonal_fill", "concourse_diagonal_fill_bridge", "concourse_diagonal_joint", "concourse_diagonal_joint_left", "concourse_diagonal_end",
                            "tower_tall", "cargo_shed")
# 大型空港の中央棟（#1768。type=extension。AMI の ami_airport_terminal_hall）: AIR_HALL_SIZE = 向き 0 の (東西, 南北) の升。向き 1・3 は入れ替わる（air_hall_size）。
# 列 = 向き * 4 + x、行 = y（夏）・AIR_HALL_SNOW_ROWS + y（雪）。x は東、y は南が正（本体の地図の向き）。奥の絵だけで、どの升にも絵がある。
# 向き 0・2 の行 3（と雪の行 7）、向き 1・3 の x = 3 の列は、升が無いので空。列 16 の行 0・1 がアイコン・カーソル
AIR_HALL_SIZE = (4, 3)
AIR_HALL_LAYOUTS = 4
AIR_HALL_SNOW_ROWS = max(AIR_HALL_SIZE)
AIR_HALL_ROWS = 2 * AIR_HALL_SNOW_ROWS
AIR_HALL_COLS = AIR_HALL_LAYOUTS * max(AIR_HALL_SIZE)
AIR_HALL_ICON_CELL = (0, AIR_HALL_COLS)
AIR_HALL_CURSOR_CELL = (1, AIR_HALL_COLS)


def air_hall_size(layout):
    """中央棟の、向き layout の (東西, 南北) の升の数"""
    return AIR_HALL_SIZE[::-1] if layout % 2 else AIR_HALL_SIZE


def air_hall_cell(layout, x, y, snow):
    """中央棟の、向き layout の升 (x, y) の絵の (行, 列)"""
    return int(snow) * AIR_HALL_SNOW_ROWS + y, layout * max(AIR_HALL_SIZE) + x


# 3×3 の格納庫の建物（type=extension。AMI の ami_hangar_3x3。#1046）: 列 = 向き * 3 + x、行 = y が奥の絵・HANGAR_FRONT_ROW + y が手前の絵。
# 雪は HANGAR_SNOW_ROWS 下。口の升（HANGAR_MOUTH）は絵を持たない（本体はそこに建物を建てず、車庫 ami_hangar_3x3_bay を置く）。列 12 の行 0・1 がアイコン・カーソル
# 車庫の ami_hangar_3x3_bay は、車庫と同じ並び（DEPOT_*）で、絵は口の升の 1 升分
HANGAR_SIZE = 3
HANGAR_LAYOUTS = 4
HANGAR_FRONT_ROW = 3
HANGAR_SNOW_ROWS = 6
HANGAR_COLS = HANGAR_LAYOUTS * HANGAR_SIZE
HANGAR_ICON_CELL = (0, HANGAR_COLS)
HANGAR_CURSOR_CELL = (1, HANGAR_COLS)
# 向きごとの口の升 (x, y)。向きは口の側（0 = 南・1 = 東・2 = 北・3 = 西。車庫の layout と同じ）。pak256 の draw_airport_large.py の WIDE_MOUTH:
# 地図を回すと、本体は向き L を (L+3)%4 に、升 (x, y) を (2-y, x) に移すので、この並びが口の升どうしで対応する
HANGAR_MOUTH = ((1, 2), (2, 1), (1, 0), (0, 1))
ROADSIGN_ICON_CELL = (0, 4)  # 標識は行 0 の列 0〜3 が 4 向きの絵
ROADSIGN_CURSOR_CELL = (1, 4)
# 信号機（#824）: 行 = 状態の組 0〜3、列 = 向きの番号 0〜7 の 32 枚。その下の行 4 の列 0・1 がアイコン・カーソル
TRAFFIC_LIGHT_ICON_CELL = (4, 0)
TRAFFIC_LIGHT_CURSOR_CELL = (4, 1)
# 歩行者デッキの灯（AMI の ami_sign_deck_lamp。#1453）: 列 DECK_LAMP_COLS ずつ、行 0 = image[0]〜[3]、行 1・2 = diagonal[0]〜[7]。アイコン・カーソルは標識と同じ（列 4 の行 0・1）
DECK_LAMP_COLS = 4
DECK_LAMP_ROWS = 3
DECK_LAMP_DIAGONALS = 8
# 踏切（線路 × 道路・水路）の列: (道路または線路の向き, 閉じた絵か) → 列
CROSSING_COLS = {("ns", False): 0, ("ns", True): 1, ("ew", False): 2, ("ew", True): 3}
# 狭軌 × 線路の平面交差（#663）の列: dat の [ns]・[ew]（waytype[0] の線路の向き。上に描く狭軌はその直角）→ 列
NARROW_RAIL_CROSSING_COLS = {"ns": 1, "ew": 0}

# ---------------------------------------------------------------- 斜張橋に見せる way（AMI #382）
# 敷くときのタイルごとの土台の段（0 番が西・北の端。長さがタイルの数）。描く側（sheetlib の stayed.py）は段の分だけ絵を下げ、
# dat を書く側（ami_dat.py の STAYED_KEYS）は段に合うキー（段のあるタイルは平らな絵、段 0 のタイルは坂の絵）を並べる。
# 配布の置き方の画像の手順（ingame/guide.py）もこの値を読む。ingame/stayed.nut の BASE は同じ並びの写し（Squirrel から読めない）
STAYED_BASES = (1, 0, 0, 2, 0, 0, 1)
# セルは (行, 列)。タイルの列の右に 1 列空けて、その次の列がアイコン（行 0）とカーソル（行 1）。シートの列数はアイコンの列まで
STAYED_ICON_CELL = (0, len(STAYED_BASES) + 1)
STAYED_CURSOR_CELL = (1, len(STAYED_BASES) + 1)

# ---------------------------------------------------------------- 盛土の建物の版（AMI #372）
EMBANKMENT_BUILDING_LAYOUT_COUNT = 4  # 建物の layout の数（向きの並びは sheetlib の embankment_building.py）
EMBANKMENT_BUILDING_LONG = ("ramp_fill", "ramp_edge", "ramp_cut")  # 1x2 の種類（#1139。後ろに _left・_right が付く）。ほかは 1x1
# 1x2 の物の、layout（0〜3 = 南・東・北・西へ下る）ごとの (y, x): 坂の上のマス・下のマス
EMBANKMENT_BUILDING_LONG_YX = (((0, 0), (1, 0)), ((0, 0), (0, 1)), ((1, 0), (0, 0)), ((0, 1), (0, 0)))


def embankment_building_cells(kind):
    """盛土の建物の絵のセル: (layout, y, x) → シートの列。1x1 は列 = layout、1x2 は列 = layout * 2 + (0 = 坂の上のマス、1 = 下のマス)"""
    layouts = range(EMBANKMENT_BUILDING_LAYOUT_COUNT)
    if kind.rpartition("_")[0] in EMBANKMENT_BUILDING_LONG:
        return {(la, *EMBANKMENT_BUILDING_LONG_YX[la][k]): la * 2 + k for la in layouts for k in (0, 1)}
    return {(la, 0, 0): la for la in layouts}


# ---------------------------------------------------------------- 駅の上屋・駅舎・跨線橋（AMI の ami_rail_platform_canopy・ami_rail_station・ami_rail_footbridge。#1330）
# 列 = layout、その右の列の行 0・1 がアイコン・カーソル。offset は車庫と同じ BUILDING_OFFSET
# 上屋つきのホーム（#1354 で斜め・坂を足した）: 番号はプラットホームと同じ 112。列 = layout % 16、行 = 季節 * CANOPY_SNOW_ROWS + layout // 16。
# 1 つの配置を奥と手前に分けるとき（platform_layout.canopy_split）の手前の絵は、季節ごとの 8 行目（96〜103 は列 0〜7、40〜47 は列 8〜15）
CANOPY_LAYOUTS = 112
CANOPY_SNOW_ROWS = CANOPY_LAYOUTS // 16 + 1
CANOPY_LIGHT_ROW = 2 * CANOPY_SNOW_ROWS   # ここから下は床の光の組（#1419。canopy_light_cell）
CANOPY_LIGHT_ROWS = CANOPY_LAYOUTS // 16
CANOPY_ROWS = CANOPY_LIGHT_ROW + 2 * CANOPY_LIGHT_ROWS
CANOPY_COLS = 17
CANOPY_ICON_CELL = (0, 16)
CANOPY_CURSOR_CELL = (1, 16)


def canopy_cell(layout, season, split_front=False):
    """上屋つきのホームのシートのセル（行, 列）"""
    return (season * CANOPY_SNOW_ROWS + (CANOPY_SNOW_ROWS - 1 if split_front else layout // 16), layout % 16)


def canopy_light_cell(layout, season):
    """床の光のために足すセル（#1419）。床が奥の絵の配置では手前の絵（光だけ）、床が手前の絵の配置では奥の絵（光の下の床だけ）。
    奥と手前に分ける配置（canopy_split）は手前の絵に光を書き足すので、使わない"""
    return (CANOPY_LIGHT_ROW + season * CANOPY_LIGHT_ROWS + layout // 16, layout % 16)


STATION_HOUSE_LAYOUTS = 4  # 0 = 入口が南・1 = 東・2 = 北・3 = 西
STATION_HOUSE_ROWS = 2     # 行 0 = 夏・行 1 = 雪（奥の絵だけ）
STATION_HOUSE_ICON_CELL = (0, STATION_HOUSE_LAYOUTS)
STATION_HOUSE_CURSOR_CELL = (1, STATION_HOUSE_LAYOUTS)
# 都市の駅の建物（付属の建物。AMI の ami_rail_station_glass・_vault・_colonnade。#1455、大きい _block・_slab・_tower。#1467）: 種類 → 向き 0・2 の (横, 縦) のマス。向き 1・3 は縦横が入れ替わる。
# 向き 0〜3 = 正面が南・東・北・西（車庫・駅舎と同じ）。列 = 向き順に、その向きのマスを y、x の小さい順に並べる（station_building_cell）。
# 行 0 = 夏・行 1 = 雪の奥の絵、行 2 = 夏・行 3 = 雪の、足元へこぼれる光（手前の絵。半透明）。光があるのは STATION_BUILDING_LIT のマスだけ（ほかは空きで、dat も指さない）。
# 右端の列の行 0・1 がアイコン・カーソル。offset は車庫と同じ BUILDING_OFFSET
STATION_BUILDING_SIZES = {"glass": (2, 1), "vault": (2, 1), "colonnade": (1, 1), "block": (2, 2), "slab": (4, 1), "tower": (2, 1)}
STATION_BUILDING_LARGE = ("block", "slab", "tower")  # sheetlib の station_building_large.py が描く種類
STATION_BUILDING_LAYOUTS = 4
STATION_BUILDING_LIGHT_ROW = 2
STATION_BUILDING_ROWS = 4
STATION_BUILDING_COLS = {kind: STATION_BUILDING_LAYOUTS * w * h + 1 for kind, (w, h) in STATION_BUILDING_SIZES.items()}
STATION_BUILDING_ICON_CELLS = {kind: (0, n - 1) for kind, n in STATION_BUILDING_COLS.items()}
STATION_BUILDING_CURSOR_CELLS = {kind: (1, n - 1) for kind, n in STATION_BUILDING_COLS.items()}


# 都市の駅の建物のカーソル（向き 0 の全体。blender/icons.py の station_cursor）: crop = 全体の絵（原点のマスのセルの左上が (128, 0)）から切り出す左上、
# num/den = 縮め方、plate = 札の上端、offset = dat の cursor の offset。数は pak128 の画素。2×1 までは絵と同じ offset で足りる。
# 2×2 は下の 32px がセルを出るので 40px 下から切り、4×1 は幅 320px なので 4/5 に縮めて、敷地の真ん中を実物に合わせる
StationCursor = namedtuple("StationCursor", "crop num den plate offset", defaults=((-64, -96),))
STATION_BUILDING_CURSORS = {"block": StationCursor((128, 40), 1, 1, 36, (-64, -56)), "slab": StationCursor((192, 0), 4, 5, 45, (32, -48))}


def station_building_cursor(kind):
    return STATION_BUILDING_CURSORS.get(kind, StationCursor((128, 0), 1, 1, 78))


def station_building_tiles(kind, layout):
    """その向きのマス (x, y) の並び（シートの列の順）"""
    w, h = STATION_BUILDING_SIZES[kind][::-1 if layout % 2 else 1]
    return [(x, y) for y in range(h) for x in range(w)]


# 光のあるマス（種類 → (向き, x, y) の集まり）。描いた絵と違えば、描く側（sheetlib の station_building.py）が止まる
STATION_BUILDING_DARK = {("glass", 3, 0, 0),  # 正面が西の向きの、入口の無い側のマス（裏の壁に、光のこぼれる口が無い）
                         *(("block", la, 0, 0) for la in range(STATION_BUILDING_LAYOUTS))}  # 2×2 の奥のマスは、足元の地面が建物の裏に隠れる
STATION_BUILDING_LIT = {kind: {(la, *t) for la in range(STATION_BUILDING_LAYOUTS) for t in station_building_tiles(kind, la) if (kind, la, *t) not in STATION_BUILDING_DARK}
                        for kind in STATION_BUILDING_SIZES}


def station_building_cell(kind, layout, x, y, season, light=False):
    """都市の駅の建物のシートのセル（行, 列）。season は 0 = 夏・1 = 雪、light は手前の絵（光の無いマスは None）"""
    if light and (layout, x, y) not in STATION_BUILDING_LIT[kind]:
        return None
    tiles = station_building_tiles(kind, layout)
    return season + (STATION_BUILDING_LIGHT_ROW if light else 0), layout * len(tiles) + tiles.index((x, y))


FOOTBRIDGE_LAYOUTS = 16    # 番号は上屋と同じ
FOOTBRIDGE_SNOW_ROW = 2    # 夏の奥・手前が行 0・1、雪の奥・手前が行 2・3
FOOTBRIDGE_ROWS = 2 * FOOTBRIDGE_SNOW_ROW
FOOTBRIDGE_COLS = FOOTBRIDGE_LAYOUTS + 1
FOOTBRIDGE_ICON_CELL = (0, FOOTBRIDGE_LAYOUTS)
FOOTBRIDGE_CURSOR_CELL = (1, FOOTBRIDGE_LAYOUTS)

# 屋根つきのバス停・タクシー乗り場（道路の停留所。AMI の ami_stop_shelter_*。#1454）: 列 2〜5 が奥の側の南北・東西、手前の側の南北・東西。
# 行 0・1 が夏の奥・手前の絵、行 2・3 が雪の奥・手前の絵。絵は 4 通りで、配置の端のビット（1・2）は絵を変えない
SHELTER_STOP_LAYOUTS = 16
SHELTER_STOP_SNOW_ROW = 2
SHELTER_STOP_ROWS = 2 * SHELTER_STOP_SNOW_ROW
SHELTER_STOP_COLS = 6
SHELTER_STOP_ICON_CELL = (0, 0)
SHELTER_STOP_CURSOR_CELL = (0, 1)


def shelter_stop_cell(layout, season, front):
    """配置（ビット 0 = 東西、ビット 3 = 手前の側）の絵のセル。奥の側に手前の絵は無い（None）"""
    near = layout >> 3 & 1
    return None if front and not near else (season * SHELTER_STOP_SNOW_ROW + front, 2 + (layout & 1) + 2 * near)

# 空港の車寄せの停留所（道路の停留所。AMI の ami_airport_curbside_stop。#2009）: 列 2〜5 が奥の側の南北・東西、手前の側の南北・東西。
# 行は（端の形, 季節, 奥・手前の絵）の順。庇は車両の上に重ねるので、奥の側にも手前の絵がある。
# 端の形はビット 1・2（本体 hausbauer.cc の build_station_extension_depot。1 = 南・東が端、2 = 北・西が端、3 = 両方。0 は途中の升）
AIRPORT_CURBSIDE_ENDS = 4
AIRPORT_CURBSIDE_ROWS = AIRPORT_CURBSIDE_ENDS * 4
AIRPORT_CURBSIDE_COLS = 6
AIRPORT_CURBSIDE_ICON_CELL = (0, 0)
AIRPORT_CURBSIDE_CURSOR_CELL = (0, 1)


def airport_curbside_cell(layout, season, front):
    """配置（ビット 0 = 東西、ビット 1・2 = 端、ビット 3 = 手前の側）の絵のセル"""
    return (((layout >> 1 & 3) * 2 + season) * 2 + front, 2 + (layout & 1) + 2 * (layout >> 3 & 1))


# ---------------------------------------------------------------- 路面表示
MARKING_ROWS = 4           # 路面表示のシートの、夏の絵の行数（雪の絵は MARKING_ROWS 行下）
MARKING_COLS = 10
# 種類ごとの値（雪の絵を夏と別のセルに持つか・絵のあるセルなど）は marking_kinds.py（#352）
