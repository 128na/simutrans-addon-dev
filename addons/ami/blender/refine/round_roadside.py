"""精細化のラウンド（#875）の、道路まわりの物の描き分け。blender/refine/round.py が AMI_FAMILY=roadside のときに読む。

対象（round.py の FAMILIES の roadside）: 中央分離帯・植栽の壁（ami_wall_road_<front|center|back>_<divider|planter>）、道路の電柱
（ami_road_pole_<back|front>）、板のある道路標識（ami_sign_<min_50|one_way|speed_40|speed_60|speed_80|stop>）。
土台は今の本番（render.py と tools/blender/sheetlib の road_parts.py・vegetation.py・sidewalk.py・roadpole.py・roadsign3d.py）。

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の設定に cfg を重ねる。
描くプロセスは対象ごとに別（render_parallel.py）で、この系統の対象は上の物だけなので、ここで差し替えても、ほかの物（道路の壁・歩道の電柱・
信号機・横断歩道の標識など）の絵は変わらない。

ラウンド 1（2026-12-19）でユーザーが選んだ組（「おすすめの組」: 2coping・4rows3・6thin・8glyph。1・7 は変えない、12 と分離帯の側壁の肌は見送り）を
本番に入れた（road_parts.py の median_cap_parts・planter_parts、vegetation.py の planter_geo の rows・period、roadpole.py の
road_pole_sheet の thin_wire、roadsign.py・roadsign3d.py の roadsign_sheet の glyph と PLATES の big、render.py の ROAD_DIVIDER_CAP・
ROAD_PLANTER_HEDGE・ROAD_POLE_THIN_WIRE・ROADSIGN_BIG_GLYPH）。sheetlib の既定は今までの絵のまま。
ラウンド 1 の鍵（1joint〜8glyph と "1"）と apply の中身は、今の本番に重ねると二重にかかるので外した（#351 と同じ）。
試した案と選んだ組の評価は docs/records/2026-12-19_ami-roadside-refine-round1.md、外す前の設定と apply は
件名 "ami: add the picked roadside round 1 set as key 1 (#875)" のコミットのこのファイルにある（git log --grep で探す。rebase でハッシュが変わるため）。

葉を足すときの注意（2026-12-19、このラウンドの下調べ）:
- モジュールは sys.modules["sheetlib.<名前>"] から引く（docs/reference/way-addon.md の 8.2.4）
- 道路の部品は sheetlib.sheetlib の ROAD_PARTS と描き分けの "parts" を描くときに引く（road_sheet）。部品の名前が median で始まる物が分離帯として 1 本だけ残る（select_walls）
- 縁石の帯の材質 median_curb は、描き分けの mat_skin（名前 → 材質）で替える。render.ROAD_MAT_SKIN は壁・基盤と共有の辞書なので、
  分離帯の描き分けにだけ新しい辞書を入れる
- 植栽の形は road_parts.planter_parts の部品が vegetation.planter_geo を描くときに引く（AMI は group "planter_rows3" の 3 列）
- 道路の電柱は sidewalk.py の _pole_parts（直線・坂・分岐）と roadpole.py の _diag_parts（斜め）の 2 か所で作る。両方に効かせる
- 標識の板の寸法（FACE・TEXT・TEXT_BIG・BOLD）は roadsign3d.py の名前を描くときに引く。板の形は PLATES の関数（big の引数を持つ）
"""

ROUND_SETTINGS = {
    "0null": {},  # 作りの確かめ: 何も変えない（今の src/ と同じ絵になるか）
}


def apply(cfg, n, R, render):
    assert not cfg, f"roadside の apply が受ける鍵は無い（ラウンド 1 は本番に入れて外した。冒頭の説明）: {sorted(cfg)}"
