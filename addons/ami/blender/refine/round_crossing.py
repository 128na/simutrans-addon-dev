"""精細化のラウンド（#915）の、踏切の描き分け。blender/refine/round.py が AMI_FAMILY=crossing のときに読む。

対象（round.py の FAMILIES の crossing）: 線路 × 道路の踏切（ami_crossing_road_<道路 4>）、狭軌 × 道路（ami_crossing_narrow_road_<道路 4>）、
狭軌 × 線路（ami_crossing_narrow_rail）。
土台は今の本番（render.py の踏切の SHEETS と tools/blender/sheetlib/crossing.py）。踏切は道路のシートを src/ から写す（下地は変えない）。

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の設定に cfg を重ねる。
描くプロセスは対象ごとに別（render_parallel.py）で、この系統の対象は踏切だけなので、ここで差し替えても、ほかの物の絵は変わらない。

ラウンド 1（2026-12-19）でユーザーが選んだ組（「１変えない ２変えない ３groove ４変えない ５変えない ６big ９変えない 10clear」）を
本番に入れた（sheetlib/crossing.py の crossing_sheet の flange_w・lamp・snow_clear、render.py の CROSSING_FLANGE_W・CROSSING_LAMP・
CROSSING_SNOW_CLEAR）。sheetlib の既定は今までの絵のまま。10clear は、路肩の薄い雪の板の下に暗い側面が見えた欠点を、
踏板を線路に沿って 3 本（路肩の雪・車道のゴム・路肩の雪）に分ける形（snow_clear）に直して入れた。
ラウンド 1 の鍵（1grain〜10clear と "1"）と apply の中身は、今の本番に重ねると二重にかかるので外した（#351 と同じ）。
試した案と選んだ組の評価は docs/records/2026-12-19_ami-crossing-refine-round1.md、外す前の設定と apply は
件名 "ami: add the picked crossing round 1 set as key 1 (#915)" のコミットのこのファイルにある（git log --grep で探す。rebase でハッシュが変わるため）。

葉を足すときの注意（ラウンド 1 で分かったこと）:
- モジュールは sys.modules["sheetlib.crossing"]・["sheetlib.core"] から引く（docs/reference/way-addon.md の 8.2.4）
- 遮断機・警報機の寸法の定数（ARM_STRIPE・SIGN_L など）は _assembly が描くときに引くので、定数を書き換えれば効く。
  赤い灯の大きさと背板は、AMI は crossing_sheet の lamp で渡しているので、定数（LAMP_SIZE など）を書き換えても効かない
- 踏板の上に板を重ねるときは、踏板の上面より 0.006 上に置き、レールの頭と溝の所を抜く（0.001 では踏板と奥行きを取り合って途切れた）
- 鍵は <観点番号><短い名前>（round.py の pak 側が [0-9A-Za-z]+ だけを受ける）
"""

ROUND_SETTINGS = {
    "0null": {},  # 作りの確かめ: 何も変えない（今の src/ と同じ絵になるか）
}


def apply(cfg, n, R, render):
    assert not cfg, f"crossing の apply が受ける鍵は無い（ラウンド 1 は本番に入れて外した。冒頭の説明）: {sorted(cfg)}"
