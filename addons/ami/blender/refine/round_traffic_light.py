"""精細化のラウンド（#1065）の、道路の信号機の描き分け。blender/refine/round.py が AMI_FAMILY=traffic_light のときに読む。

対象（round.py の FAMILIES の traffic_light）: 信号機の左側通行用 ami_sign_traffic_light と右側通行用 ami_sign_traffic_light_rhd。
土台は今の本番（render.py の SHEETS が呼ぶ tools/blender/sheetlib の roadsign.trafficlight_sheet → trafficlight3d.py）。

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の関数・値を差し替える。
描くプロセスは対象ごとに別（render_parallel.py）で、この系統の対象は信号機の 2 物だけなので、ここで差し替えても、ほかの物の絵は変わらない。

ラウンド 1（2026-12-21）でユーザーが選んだ組 pole=a,dirt=a,glow=a,box=a から、根元の汚れ（dirt=a）を外した
pole=a,hood=0,lens=0,plate=0,ped=0,dirt=0,glow=a,box=a（ユーザー「汚れを外して入れる」）を本番に入れた
（trafficlight3d.py の trafficlight_sheet・_jp_pole・_jp_head の引数 seam・lit_r・ctrl_box と SEAM_*・CTRL_BOX_*、roadsign.py の
trafficlight_sheet の同じ引数、render.py の TRAFFIC_LIGHT_SEAM_PX・TRAFFIC_LIGHT_LIT_R_PX・TRAFFIC_LIGHT_CTRL_BOX）。sheetlib の既定は今までの絵のまま。
ラウンド 1 の鍵（LEAVES の 8 観点の案、DROPPED、足場の確かめの 0copy）と apply の中身（_jp_pole・_jp_head・_jp_ped の写し）は、
今の本番に重ねると二重にかかるので外した（#351 と同じ）。案を並べる道具 traffic_light_compare.py も LEAVES を読むので一緒に外した。
試した案と選んだ組の評価は docs/records/2026-12-21_ami-traffic-light-refine-round1.md、外す前の LEAVES・apply・traffic_light_compare.py は
コミット ac762e10（件名 "ami: record the traffic light refine round 1 picked combination and its in-game shots (#1065)"。
このリポジトリは squash マージなので、マージ後は main にこのコミットが無い。この作業の PR のブランチ（git fetch origin refs/pull/<PR 番号>/head。PR の本文にコミットを書いてある）から探す）にある。

葉を足すときの注意（ラウンド 1 で分かったこと）:
- モジュールは sys.modules["sheetlib.trafficlight3d"] から引く（docs/reference/way-addon.md の 8.2.4）。trafficlight_sheet は _jp_pole を、
  _jp_pole は _jp_head・_jp_ped を、描くときにモジュールの名前で引くので、モジュールの名前を書き換えれば効く
- 灯の材質は夜に光る色（#891）。光る画素の数（土台 693）が減る案（庇・枠）は、灯が小さく見える
- 奥側の柱は灯器の裏が見える。灯器のまわりに足す物（輪・枠）は裏から光る点・縁として見えることがある（ラウンド 1 の glow b）
"""

ROUND_SETTINGS = {
    "0null": {},  # 作りの確かめ: 何も変えない（今の src/ と同じ絵になるか）
}


def apply(cfg, n, R, render):
    assert not cfg, f"traffic_light の apply が受ける鍵は無い（ラウンド 1 は本番に入れて外した。冒頭の説明）: {sorted(cfg)}"
