"""精細化のラウンド（#1057）の、大型の駐機場と 3×3 の格納庫の描き分け。blender/refine/round.py が AMI_FAMILY=airport_large のときに読む。
round_airport.py と同じ形（ROUND_SETTINGS と apply）。

対象（round.py の FAMILIES の airport_large）: 大型の駐機場 ami_air_stop_large、3×3 の格納庫の建物 ami_hangar_3x3、口の升の車庫
ami_hangar_3x3_bay。土台は今の本番（render.py と tools/blender/sheetlib/airport_large.py の airport_stand_sheet・airport_hangar_sheet・
airport_hangar_bay_sheet）。

ラウンド 1（2026-12-21、ユーザーが選んだ組 wall=1・edge=1・roof=0・equip=2・door=1・grime=0・gate=1。「おすすめの組」から、
屋根の肌〔roof〕と汚れ〔grime〕を「両方外して入れる」）を本番に入れた: 格納庫の外の面の縦の継ぎ目と足元の巾木、棟の天窓の帯と換気塔 1 本、
口の枠、駐機場のゲートの両脇の窓と搭乗橋の蛇腹（sheetlib/airport_large.py の HANGAR_SEAMS・HANGAR_PLINTH_M・HANGAR_ROOF_BOXES・
HANGAR_DOOR_FRAME・BRIDGE_BELLOWS と _hangar_trim_parts。render.py は変えていない）。
本番に入れるときに、雪の絵の天窓（口が東・西で帯が屋根の雪に埋もれ、端の点だけが残った）と換気塔（上面が屋根の雪に溶けて凹んで見えた）を直した。
本番で描いたシートは、roof=0・grime=0 の組をラウンドの口で描いた版（この直しの前）のシートと、雪の手前の絵の天窓・換気塔のセルとアイコン・カーソルのセルを除いて画素まで同じだった。
ラウンド 1 の鍵（観点 × 案の LEAVES と apply の中身）と sheetlib の look の口は、今の本番に重ねると二重にかかるので外した（#351 と同じ）。
試した案と選んだ組の評価は docs/records/2026-12-21_ami-airport-large-refine-round1.md、外す前の LEAVES と apply は、件名
"ami: add the airport_large refine family and draw round 1 cases for the hangar and stand (#1057)" のコミット（d81645e3）のこのファイルと
そのコミット時点の sheetlib/airport.py にある（git log --grep で探す。rebase でハッシュが変わるため）。

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の設定に cfg を重ねる。
"""

ROUND_SETTINGS = {
    "0null": {},  # 作りの確かめ: 何も変えない（今の src/ と同じ絵になるか）
}


def apply(cfg, n, R, render):
    assert not cfg, f"airport_large の apply が受ける鍵は無い（ラウンド 1 は本番に入れて外した。冒頭の説明）: {sorted(cfg)}"
