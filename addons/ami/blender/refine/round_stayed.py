"""精細化のラウンド（#933）の、斜張橋の飾りの描き分け。blender/refine/round.py が AMI_FAMILY=stayed のときに読む。
round_roadside.py と同じ形（ROUND_SETTINGS と apply）。

対象（round.py の FAMILIES の stayed）: ami_stayed_rail_back・rail_front・road_back・road_front（#382）。土台は今の本番
（tools/blender/sheetlib/stayed.py の _build）。

ラウンド 1（2026-12-19）でユーザーが選んだ組（「おすすめの組」: 1 ケーブル=2 ハープ形、3 主塔=2 A 字、4 肌=1 ±12% のまだら、
5 桁=2 張り出した床版と陰の腹、6 縁=1 鋼の欄干、7 雪=2 厚く張り出す）を、本番の stayed.py の _build に入れた（既定の絵を選んだ組にした。
pak256 は stayed_sheet を使わない）。組を重ねると干渉した 2 か所（A 字の主塔ではケーブルを同じ側の脚に付ける、欄干を床版の縁に立てる）も
直して入れた（ラウンドの鍵 "1fit"。直さない重ねただけの版が鍵 "1"）。
ラウンド 1 の鍵（観点ごとの案 "<観点>_<案>"・"0same"・"1"・"1fit"）と、それを描く apply・_build_case・_materials・_frustum・_reorigin は、
今の本番に重ねると二重にかかるので外した（#351 と同じ）。
試した案と選んだ組の評価は docs/records/2026-12-19_ami-stayed-refine-round1.md。外す前の設定と apply は、
件名 "ami: add the picked cable-stayed round 1 set as key 1 (#933)" のコミットのこのファイルにある（git log --grep で探す。rebase でハッシュが
変わるため）。観点ごとの案だけなら、件名 "ami: add refine-round cases for the tunnel inner walls and the cable-stayed dressing (#933)" のコミット。

葉を足すときの注意（2026-12-19、このラウンドで分かったこと）:
- stayed_sheet はタイルごとに橋の全体を (du, dz) だけ動かして作り直す。位置で決まる模様（Object 座標の材質）は、部品の原点を橋の基準に
  置き直して（stayed.py の _reorigin）、タイルが変わっても同じ模様にする
- 差し替えは sys.modules["sheetlib.stayed"] の _build を、このプロセスの中でだけ替える（共有の stayed.py は変えない）
"""

ROUND_SETTINGS = {
    "0null": {},  # 作りの確かめ: 何も変えない（今の src/ と同じ絵になるか）
}


def apply(cfg, n, R, render):
    assert not cfg, f"stayed の apply が受ける鍵は無い（ラウンド 1 は本番に入れて外した。冒頭の説明）: {sorted(cfg)}"
