"""精細化のラウンド（#934）の、料金所の描き分け。blender/refine/round.py が AMI_FAMILY=tollgate のときに読む。

対象（round.py の FAMILIES の tollgate）: 料金所 4 物（ami_tollgate_<staffed|etc>_<opposite|same>）。
土台は今の本番（render.py と tools/blender/sheetlib/tollgate.py）。ROUND_SETTINGS: ラウンドの鍵 → 設定。
apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ sheetlib.tollgate の関数・値・材質を差し替える。

ラウンド 1（2026-12-19）でユーザーが選んだ組（「おすすめの組」。T6 は「屋根の縁へ出す」）: 1dark・3wall・4big・5stripe・6edge・7stripe・8long を
本番に入れた（sheetlib/tollgate.py の材質 fascia・roof_trim・wall、PLATE・PLATE_Z0・PLATE_TEXT、BAR_SEGS、LAMP_X・LAMP_W と信号灯の置き方、
ISLAND_STRIPES、ARROW）。ゲームの撮影で、灯が札に接し、東西の札がブースの窓を覆ったので、札を 3.0×1.75・下の縁 2.1・字 1.1 倍に、
灯を札の外の側（x 4.26〜4.64）に直した（記録の「本番に入れた」の節）。
ラウンド 1 の鍵（1dark〜8white、確かめ用の 6off、選んだ組の "1"）と apply の中身は、今の本番に重ねると二重にかかるので外した（#351）。
試した案と選んだ組の評価は docs/records/2026-12-19_ami-tollgate-refine-round1.md、外す前の設定と apply は
件名 "ami: add airport and tollgate refine round 1 cases and panels (#934)" のコミットのこのファイルにある（そのコミットの後に、
選んだ組の鍵 "1" と 6edge の灯の位置の直しを足して描いた。git log --grep で探す。rebase でハッシュが変わるため）。

葉を足すときの注意（ラウンド 1 で分かったこと）:
- モジュールは sys.modules["sheetlib.tollgate"] から引く（docs/reference/way-addon.md の 8.2.4）。build・bar・plate・road_arrow・mat と定数は、
  描くときにモジュールから引くので、差し替えれば効く。build の中の直書きの寸法は Rig.box を包み、部品の名前で引数を書き換える
- 部品を名前で外す hook を掛けたら、足す部品には別の名前を付ける（同じ名前だと足した物まで外れる。6edge と 7stripe で一度踏んだ）
- 奥の絵（車両の下）か手前の絵かは、部品の名前（BACK_NAMES）で決まる。路面・島に足す物は奥の名前にする
- 手前の部品を足すと、奥の絵のセルも数画素変わる（手前の物が奥の物を隠す所が抜ける）。ゲームでは手前の絵が上に描かれるので欠陥ではない
- 材質は名前で使い回される（core.material は同じ名前があれば色を見ずに返す）。色を変えるときは新しい名前（r_tg_…）で作る
"""

ROUND_SETTINGS = {
    "0null": {},  # 作りの確かめ: 何も変えない（今の src/ と同じ絵になるか）
}


def apply(cfg, n, R, render):
    assert not cfg, f"tollgate の apply が受ける鍵は無い（ラウンド 1 は本番に入れて外した。冒頭の説明）: {sorted(cfg)}"
