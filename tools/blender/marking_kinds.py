"""路面表示（marking）の種類ごとの表の唯一の定義（Blender を使わない。#352）。

種類を 1 つ足すと、種類の一覧・絵のあるセル・カーソルのセル・アイコンの絵・アイコンの字・雪の絵を持つかを、
描く側（sheetlib の marking.py）と dat を書く側（AMI の ami_dat.py）・アイコンを書く側（AMI の icons.py）・物の一覧（AMI の catalog.py）が
別々の表に持っていた（6 つ。#349 の記録の案 4）。ここに 1 つだけ置き、どれもここから引く。種類を足すときに触るのは、この表と、
描く関数（marking.py の marking_jobs）と、材質を変える種類ならアドオンの描き分け（AMI の render.py）。描いたセルがこの表の cells と違えば、marking.py の marking_sheet が止める。

置くのは種類ごとの値（種類は描き方で、どのアドオンが使っても同じ）だけ。どの物の名前で配るか（ami_mark_<種類>）はアドオンの側に置く。
セルの位置は sheetlib の way のシートの並び（AMI の ami_dat.py の IMAGES と同じ。iss・blender-poc の線路の並び）。
"""
from collections import namedtuple

# ---------------------------------------------------------------- 形ごとのセル（行, 列）
STRAIGHTS = frozenset({(0, 2), (0, 3)})                                            # 直線（[ns]・[ew]）
SLOPES = frozenset({(1, 0), (1, 1), (1, 2), (1, 3), (1, 5), (1, 6), (1, 7), (1, 8)})  # 坂（1 段・2 段）
DEADENDS = frozenset({(0, 5), (0, 6), (0, 7), (0, 8)})                             # 行き止まり（[s]・[w]・[n]・[e]）
CURVES = frozenset({(2, 5), (2, 6), (2, 7), (2, 8)})                               # 曲がり（[sw]・[nw]・[ne]・[se]）
DIAGONALS = frozenset({(2, 0), (2, 1), (2, 2), (2, 3)})                            # 斜め（diagonal[sw]・[nw]・[ne]・[se]。#564）
CLOSES = frozenset({(2, 4), (2, 9)})                                               # 近い斜め（diagonal[close1]・[close2]。#564。1 タイル空けて並ぶ斜め 2 本が分け合う十字のタイル）
TEES = frozenset({(3, 5), (3, 6), (3, 7), (3, 8)})                                 # T字（[nse]・[new]・[nsw]・[sew]）
SINGLE = (0, 9)                                                                     # 1 タイル（[-]）
CROSS = (3, 9)                                                                      # 十字（[nsew]）

# 種類の値:
#   group: "street"（一般道路に重ねる白線と路面。#187・#189）、"expwy"（高速道路に重ねる分岐・合流。#188）、"color"（一般道路に重ねる路面の色と黄色の中央線。#313）、
#          "verge"（一般道路に重ねる、車道の外の歩道の見た目の舗装。#1477）
#   cells: 絵のあるセル。ほかの形（平地の形・坂）は、全種類で同じ図のセル（HINT）を指す（#677）
#   cursor: カーソル（シートの (0, 1)）に写すセル
#   icon: アイコンの絵にする形（dat の image の添字。AMI は icons.py が image<icon>[0] の絵を使う）
#   label: アイコンの左上の字（AMI は icons.py が書く）
#   snow: 雪の絵（[1]）を夏と別のセル（sheet_rows.MARKING_ROWS 行下）に持つか
Kind = namedtuple("Kind", "group cells cursor icon label snow")

_LANE = STRAIGHTS | SLOPES | DEADENDS
_LANE_BENT = _LANE | CURVES | DIAGONALS | CLOSES # 直線の絵を道路の曲がり（円弧）と斜め（直線）に沿わせた物を足す（#564。sheetlib の marking.py の _bend_jobs）
_CENTER2 = DEADENDS | TEES | {SINGLE, CROSS}
_ARM4 = DEADENDS | TEES | CURVES

# 種類 → 値。並びは物の一覧（AMI の catalog.MARKINGS）の並び
# 1 タイルの左折バイパス（#1166）の角の番号（0 南西・1 北西・2 北東・3 南東）。絵の向き（sheetlib/marking.py）と、道具の並び（script_tools/auto.nut の SINGLE）の元
BYPASS_SINGLE = {"bypass_sw": 0, "bypass_nw": 1, "bypass_ne": 2, "bypass_se": 3}

KINDS = {
    # 一般道路の多車線と交差点（#187・#189。種類の意味は sheetlib の marking.py の冒頭）
    "lane4": Kind("street", _LANE_BENT, (0, 2), "[ns]", "線", False),
    "junction2": Kind("street", _CENTER2 | CURVES, (0, 7), "[n]", "交", False),
    "junction2_t": Kind("street", _CENTER2 | CURVES, (0, 7), "[sew]", "丁", False),
    "junction2_ts": Kind("street", DEADENDS | TEES, (0, 7), "[n]", "直", True),
    "junction2_tb": Kind("street", DEADENDS | TEES, (0, 7), "[n]", "枝", False),
    "junction4_in": Kind("street", _ARM4, (3, 5), "[nse]", "入", True),
    "junction4_out": Kind("street", _ARM4, (3, 7), "[nsw]", "出", True),
    "junction4_c": Kind("street", CURVES | DEADENDS, (2, 8), "[se]", "印", False),
    # 4 車線の T 字（#687）: 左折先の無い腕の入る側、右折の無い腕の出る側（どちらも 1 マス目）、中心の閉じた側の乙（甲は junction4_c）
    "junction4_in_t": Kind("street", TEES, (3, 5), "[nse]", "右", False),
    "junction4_out_ts": Kind("street", TEES | CURVES, (3, 7), "[nsw]", "直", True),
    "junction4_e": Kind("street", DEADENDS, (0, 7), "[n]", "閉", False),
    # 左折バイパス（#851）の口: junction4_in・junction4_out の腕の、外の路側線を開けて曲線でバイパスへつなぐ版。
    # T字 = 1 マス目から分ける口（k=1。欠ける向きが外の側。入る側の路側寄りの矢印は直進だけ）、曲がり = 2 マス目から分ける口（k=2。交差点の側と外の側＝バイパスへつなぐ）。
    # アイコンの字は、バイパスが分かれる入る側が 分、合わさる出る側が 合（junction4_in・junction4_out の 入・出 と札を分ける）
    "junction4_in_bp": Kind("street", TEES | CURVES, (3, 5), "[nse]", "分", True),
    "junction4_out_bp": Kind("street", TEES | CURVES, (3, 7), "[nsw]", "合", True),
    # 左折バイパス（#851）の斜めの 1 車線と島: 曲がり = バイパスの階段のマス（k=2）、行き止まり = 1 マス目から分ける 1 マスのバイパス（k=1）と、
    # その向きを決めるために外の草地へ 1 マス引く印（絵なし）。島の側が角ごとに逆なので、西の 2 角（南西・北西）が a（アイコンの字は 西）、東の 2 角（北東・南東）が b（東）。
    # 雪の絵は別のセル（島と外の歩道を、AMI の歩道と同じ雪にする）
    "bypass_a": Kind("street", CURVES | DEADENDS, (2, 7), "[ne]", "西", True),
    "bypass_b": Kind("street", CURVES | DEADENDS, (2, 7), "[ne]", "東", True),
    # 左折バイパスの 1 マスのバイパス（k=1）の、1 タイルで完結する版（#1166）。外の草地のマスへ引かずに敷けるので、外のマスが空く（歩道・建物を置ける）。
    # 角ごと（sw 南西・nw 北西・ne 北東・se 南東）に 1 本。絵は 1 タイル（[-]）のセルだけで、ほかの形は図のセル。bypass_a・_b の k=1 は前の版で敷いた所のために残す
    "bypass_sw": Kind("street", frozenset({SINGLE}), SINGLE, "[-]", "南西", True),
    "bypass_nw": Kind("street", frozenset({SINGLE}), SINGLE, "[-]", "北西", True),
    "bypass_ne": Kind("street", frozenset({SINGLE}), SINGLE, "[-]", "北東", True),
    "bypass_se": Kind("street", frozenset({SINGLE}), SINGLE, "[-]", "南東", True),
    # 左折バイパスの 6 車線の側の口（#1090。6x4・6x6 の十字）: junction6_in・junction6_out の腕の外の列に、junction4_in_bp・_out_bp と同じ口を開けた版。
    # セル・カーソル・字・雪は 4 車線の口と同じ（アイコンの右下の数字で見分ける）。斜めのマスは bypass_a・_b（k=2）と bypass_sw ほか（k=1）を 4 車線と共通で使う
    "junction6_in_bp": Kind("street", TEES | CURVES, (3, 5), "[nse]", "分", True),
    "junction6_out_bp": Kind("street", TEES | CURVES, (3, 7), "[nsw]", "合", True),
    "lane6_a": Kind("street", _LANE_BENT, (0, 2), "[ns]", "甲", False),
    "lane6_b": Kind("street", _LANE_BENT, (0, 2), "[ns]", "乙", False),
    "lane6_m": Kind("street", _LANE_BENT | TEES, (0, 2), "[ns]", "央", True),  # T字は 6 車線の T 字の、右折の無い腕の中の列（#687）
    "junction6_in": Kind("street", DEADENDS | TEES, (3, 5), "[nse]", "入", False),
    "junction6_out": Kind("street", DEADENDS | TEES, (3, 7), "[nsw]", "出", False),
    "junction6_m": Kind("street", DEADENDS | TEES, (3, 5), "[nse]", "中", True),
    "junction6_c": Kind("street", DEADENDS | {CROSS, SINGLE}, (3, 9), "[nsew]", "心", False),
    # 6 車線の T 字（#687）: 左折先の無い腕の入る列、枝の腕の入る列・中の列（どれも 1 マス目）、中心の閉じた側の真ん中（行き止まり）と印の無い中央（十字）と 1 タイル（#832）
    "junction6_in_t": Kind("street", TEES, (3, 5), "[nse]", "右", False),
    "junction6_in_tb": Kind("street", TEES, (3, 5), "[nse]", "枝", False),
    "junction6_m_tb": Kind("street", TEES, (3, 5), "[nse]", "岐", True),
    "junction6_e": Kind("street", DEADENDS | {CROSS, SINGLE}, (0, 7), "[n]", "閉", False),
    # 2 車線の通り × 6 車線の枝の T 字（t26。中心 3×1）の、閉じた側の縁の真ん中の 1 タイル（#832）。接続を持てず向きを絵に持てないので、閉じた側（北・東・南・西）ごとの 4 部品
    "junction6_cl_n": Kind("street", {SINGLE}, SINGLE, "[-]", "北", False),
    "junction6_cl_e": Kind("street", {SINGLE}, SINGLE, "[-]", "東", False),
    "junction6_cl_s": Kind("street", {SINGLE}, SINGLE, "[-]", "南", False),
    "junction6_cl_w": Kind("street", {SINGLE}, SINGLE, "[-]", "西", False),
    # ラウンドアバウト 3×3（#372）: 行き止まり = 腕、T字 = 腕のある辺、曲がり = 輪の角、1 タイル = 中心の島。
    # 直線 = 腕の無い辺（#794。輪の円のまま閉じた絵）。直線の絵は南北・東西の 2 つしか無く、辺は 4 つあるので、2 物（西・北の辺と東・南の辺）に分ける
    "roundabout": Kind("street", DEADENDS | CURVES | TEES | STRAIGHTS | {SINGLE}, (2, 5), "[sw]", "環", True),
    "roundabout_b": Kind("street", DEADENDS | CURVES | TEES | STRAIGHTS | {SINGLE}, (2, 5), "[sw]", "乙", True),
    # 高速道路の分岐・合流（#188）: 行き止まり = テーパー、T字 = 平行、曲がり = 分かれ
    "diverge_main": Kind("expwy", _ARM4, (0, 7), "[n]", "分", True),
    "diverge_ramp": Kind("expwy", _ARM4, (0, 7), "[n]", "岐", True),
    "merge_main": Kind("expwy", _ARM4, (0, 7), "[n]", "合", True),
    "merge_ramp": Kind("expwy", _ARM4, (0, 7), "[n]", "流", True),
    # 本線の列だけの分岐・合流（#795。SIS と同じ作り）: 部品は組（EXPWY_PARTS）ごとに 1 本。セルは組から導く（_part_cells）
    # 路面の色と黄色の中央線（#313）: 直線・坂・行き止まり（直線と同じ絵）。色の舗装は十字・1 タイル・T字も。
    # 色の舗装の雪の絵は、十字・1 タイル・T字だけが夏と違う（下の道路の路側の雪のまだらを隠さない。#1522）
    "paving_red": Kind("color", _LANE_BENT | TEES | {SINGLE, CROSS}, (0, 2), "[ns]", "赤", True),
    "paving_blue": Kind("color", _LANE_BENT | TEES | {SINGLE, CROSS}, (0, 2), "[ns]", "青", True),
    "paving_green": Kind("color", _LANE_BENT | TEES | {SINGLE, CROSS}, (0, 2), "[ns]", "緑", True),
    "paving_red_striped": Kind("color", _LANE_BENT, (0, 2), "[ns]", "縞", False),
    "center_yellow": Kind("color", _LANE_BENT, (0, 2), "[ns]", "黄", False),
    # 車道の外（路肩と、曲がり・斜め・T字・十字の角の三角）の歩道の見た目の舗装（#1477）: 車道の形の全部を持つ。雪の絵は歩道と同じ雪の板。
    # verge は灰色の敷石、ほかは歩道の種類（ami_sidewalk_<舗装>）と同じ材質
    "verge": Kind("verge", _LANE_BENT | TEES | {SINGLE, CROSS}, (0, 2), "[ns]", "歩", True),
    "verge_asphalt": Kind("verge", _LANE_BENT | TEES | {SINGLE, CROSS}, (0, 2), "[ns]", "歩", True),
    "verge_brick": Kind("verge", _LANE_BENT | TEES | {SINGLE, CROSS}, (0, 2), "[ns]", "歩", True),
    "verge_tile": Kind("verge", _LANE_BENT | TEES | {SINGLE, CROSS}, (0, 2), "[ns]", "歩", True),
}


# ---------------------------------------------------------------- 本線の列だけの高速道路の分岐・合流（#795）
# 直線の絵は進む向きで取り違える（東行きと西行きが同じ [ew]）ので、向きを部品に組み分ける。分岐と合流の平行の絵（補助車線）は画素が同じなので、
# 同じ向きなら共有する（北行きだけは、合流の端を塞ぐので別の絵。#1431）。組の中でつながる向き（キー）が重ならない（_check_parts が確かめる）。
# 本線の列の部品: 向きごとに、テーパー（行き止まり）・平行（直線）・分かれ（曲がり）の 3 枚。分かれの隣のランプ側の 1 マスの部品: 向きごとに行き止まり 1 枚
EXPWY_MAIN_PARTS = {
    "expwy_a": (("diverge", "e"), ("diverge", "s"), ("merge", "s")),
    "expwy_b": (("diverge", "w"), ("merge", "w"), ("merge", "n")),
    "expwy_c": (("diverge", "n"), ("merge", "e")),
}
EXPWY_RAMP_PARTS = {
    "expwy_ramp_diverge": tuple(("diverge", d) for d in "nesw"),
    "expwy_ramp_merge": tuple(("merge", d) for d in "nesw"),
}
# 枝（ランプ）が 1 レーン道路の分岐・合流（#1093）の、枝の部品: 分かれ（曲がり 4 向き）と、その隣のランプ側の 1 マス（行き止まり 4 向き）を 1 本に持つ。
# 本線の列のテーパー・平行は expwy_a・b・c のまま（分かれのマスだけ、この部品を上に敷き直す）
EXPWY_LANE_PARTS = {
    "expwy_lane_diverge": tuple(("diverge", d) for d in "nesw"),
    "expwy_lane_merge": tuple(("merge", d) for d in "nesw"),
}
EXPWY_PARTS = {**EXPWY_MAIN_PARTS, **EXPWY_RAMP_PARTS, **EXPWY_LANE_PARTS}
_V = {"n": (0, 1), "e": (1, 0), "s": (0, -1), "w": (-1, 0)}     # sheetlib の marking.py の _DIRS と同じ（n = (0, 1)）
_LETTER = {v: k for k, v in _V.items()}
_DEAD_CELL = {"s": (0, 5), "w": (0, 6), "n": (0, 7), "e": (0, 8)}
_CURVE_CELL = {frozenset("sw"): (2, 5), frozenset("nw"): (2, 6), frozenset("ne"): (2, 7), frozenset("se"): (2, 8)}


def _opp(c):
    return _LETTER[(-_V[c][0], -_V[c][1])]


def _left(c):
    v = _V[c]
    return _LETTER[(-v[1], v[0])]


def _right(c):
    v = _V[c]
    return _LETTER[(v[1], -v[0])]


def expwy_member_cells(kind, d, ramp=False):
    """部品の 1 メンバー（kind = "diverge" か "merge"、d = 進む向き）が使うセル → (役, 元の種類のセル)。
    本線の列: テーパー（分岐は進む向き・合流は戻る向きへつながる行き止まり）・平行（直線。東西は [ew] の (0, 3)、南北は [ns] の (0, 2)）・
    分かれ（曲がり。分岐は戻る向きと左、合流は進む向きと左）。元のセル（diverge_main・merge_main のセル）は、直線以外は同じセル。
    ランプ側の 1 マス: 行き止まり 1 枚（つながる向きは右 = 本線の側）。元は diverge_ramp・merge_ramp の分かれの曲がり"""
    if ramp:
        src = frozenset({_opp(d) if kind == "diverge" else d, _right(d)})
        return {_DEAD_CELL[_right(d)]: ("ramp", _CURVE_CELL[src])}
    taper = _DEAD_CELL[d if kind == "diverge" else _opp(d)]
    split = _CURVE_CELL[frozenset({_opp(d) if kind == "diverge" else d, _left(d)})]
    return {taper: ("taper", taper), ((0, 3) if d in "ew" else (0, 2)): ("par", None), split: ("split", split)}


def expwy_lane_cells(part):
    """枝が 1 レーン道路の部品（EXPWY_LANE_PARTS）のセル → (役 = "split" か "ramp", "diverge" か "merge", 進む向き)"""
    cells = {}
    for kind, d in EXPWY_LANE_PARTS[part]:
        for cell, (role, _) in (*expwy_member_cells(kind, d).items(), *expwy_member_cells(kind, d, True).items()):
            if role in ("split", "ramp"):
                assert cell not in cells, (part, cell)
                cells[cell] = (role, kind, d)
    return cells


def _part_cells(part):
    if part in EXPWY_LANE_PARTS:
        return frozenset(expwy_lane_cells(part))
    cells = {}
    ramp = part in EXPWY_RAMP_PARTS
    for kind, d in EXPWY_PARTS[part]:
        for cell, (role, src) in expwy_member_cells(kind, d, ramp).items():
            # 平行の絵は分岐と合流で同じ。北行きの合流だけは端を塞ぐ別の絵（marking.py の _expwy_sealed。#1431）
            pic = (role, d, kind == "merge" and d == "n") if role == "par" else (role, kind, d)
            assert cells.setdefault(cell, pic) == pic, (part, cell, cells[cell], pic)
    return frozenset(cells)


def _check_parts():
    assert set(EXPWY_PARTS) == {*EXPWY_MAIN_PARTS, *EXPWY_RAMP_PARTS, *EXPWY_LANE_PARTS}
    for kind in ("diverge", "merge"):
        for d in "nesw":
            assert sum(1 for p in EXPWY_MAIN_PARTS.values() if (kind, d) in p) == 1, (kind, d)   # どの向きもちょうど 1 つの部品に入る
            assert sum(1 for p in EXPWY_RAMP_PARTS.values() if (kind, d) in p) == 1, (kind, d)
            assert sum(1 for p in EXPWY_LANE_PARTS.values() if (kind, d) in p) == 1, (kind, d)


_check_parts()
_PART_LABEL = {"expwy_a": "甲", "expwy_b": "乙", "expwy_c": "丁", "expwy_ramp_diverge": "出", "expwy_ramp_merge": "入",
               "expwy_lane_diverge": "出1", "expwy_lane_merge": "入1"}   # アイコンの字（icon_font.bdf にある字。丙は無い）
for _p in EXPWY_PARTS:
    _cs = _part_cells(_p)
    _cur = (0, 7) if (0, 7) in _cs else (0, 8)
    KINDS[_p] = Kind("expwy", _cs, _cur, "[%s]" % next(k for k, v in _DEAD_CELL.items() if v == _cur), _PART_LABEL[_p], True)


# 絵の無い形（つながる向き 16 通りの平地の形・坂）に置く「ここには置かない」の図（#677）のセル。全種類が、このセルに同じ 1 枚の図を持ち、
# dat の絵の無いキー（image・imageup・imageup2）はすべてこのセルを指す（種類ごと・形ごとに描き分けない）。シートの 4 行目の左端（形のセルと重ならない空き）
HINT = (3, 0)
KINDS = {k: v._replace(cells=frozenset(v.cells) | {HINT}) for k, v in KINDS.items()}


def kinds_of(group):
    """その group の種類（KINDS の並び）"""
    return tuple(k for k, v in KINDS.items() if v.group == group)


SNOW_KINDS = frozenset(k for k, v in KINDS.items() if v.snow)

for _k, _v in KINDS.items():
    assert _v.group in ("street", "expwy", "color", "verge"), (_k, _v.group)
    assert _v.cursor in _v.cells, (_k, _v.cursor)  # カーソルは絵のあるセルを写す
