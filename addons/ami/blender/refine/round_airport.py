"""精細化のラウンド（#934）の、空港の描き分け。blender/refine/round.py が AMI_FAMILY=airport のときに読む。

対象（round.py の FAMILIES の airport）: 空港の 14 個（誘導路・誘導路の路肩 4・滑走路・滑走路の路肩 4・エプロン 2・過走帯・進入灯）。
土台は今の本番（render.py と tools/blender/sheetlib/airport.py）。

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の関数・値・色を差し替える。
描くプロセスは対象ごとに別（render_parallel.py）で、この系統の対象は空港の 14 個だけなので、ここで差し替えても、ほかの物の絵は変わらない。

ラウンド 1（2026-12-19）でユーザーが選んだ組（「おすすめの組」: A2=wide・A3=oil・A4=dark・A5=bold・A6=dash・A10=blend。
rub・both・rubend、num、A4 の soft・yellow、A5outline、A10 の mark・dark、A2 の big・tone は入れない）を本番に入れた
（sheetlib/airport.py の JOINT_W・油の染み〔_stain_spots・_stain_at〕・縁線〔EDGE_W〕・LINE・DASH_HW・DASH・雪のぼかし〔SLUSH_W〕と、
それらを色の関数に被せる _finish。render.py は変えていない）。組の版で十字の升、本番の後のゲームの撮影で直線・T 字の升からも染みを外した（同じ染みが格子や列に並んで見えた。染みは行き止まり・単独・カーブの升だけ）。
ラウンド 1 の鍵（0copy・A2wide〜A10dark と "1"）と apply の中身は、今の本番に重ねると二重にかかるので外した（#351 と同じ）。
試した案と選んだ組の評価は docs/records/2026-12-19_ami-airport-refine-round1.md、外す前の案の設定と apply は
件名 "ami: add airport and tollgate refine round 1 cases and panels (#934)" のコミットのこのファイルにある（git log --grep で探す。rebase でハッシュが変わるため）。
組の鍵 "1" と、組の版で直した所（apply の包みの既定の引数の縛り、十字の升の染み）はそのコミットに無い。本番の値は sheetlib/airport.py が正。

葉を足すときの注意（2026-12-19、ラウンド 1 の準備と組の版）:
- モジュールは sys.modules["sheetlib.airport"] から引く（docs/reference/way-addon.md の 8.2.4）。airport_sheet は KINDS・_build・_finish・各色の関数・
  LINE などの定数を、描くときにモジュールの名前で引くので、モジュールの名前を書き換えれば効く
- 過走帯の色の関数は AIRPORT_BUILDINGS["overrun"]["colour"] に関数そのものが入っているので、overrun_colour を書き換えても効かない
- 色ごとに 1 つの板（mesh）で、まだらの材質は板ごとの座標なので、板の外接箱が変わると色の粒が全体でずれる。土台との差の画素を数えるときは注意（差>12 で数える）
- 色の格子は 1 升 200 分割（0.005 升 ≒ 縦 0.32px）。幅は格子の数で効く
- 新しい色の名前は _RGB[False]・_RGB[True]・_GRAIN の 3 か所に足す（雪の色が無いと雪の行で止まる）
- KINDS を包む関数をループの中で作るときは、ループの変数（mode・幅など）を既定の引数で縛る（後の観点の同じ名前に書き換わる。組の版で、
  縁線が黄色の線になった）
"""

ROUND_SETTINGS = {
    "0null": {},  # 作りの確かめ: 何も変えない（今の src/ と同じ絵になるか）
}


def apply(cfg, n, R, render):
    assert not cfg, f"airport の apply が受ける鍵は無い（ラウンド 1 は本番に入れて外した。冒頭の説明）: {sorted(cfg)}"
