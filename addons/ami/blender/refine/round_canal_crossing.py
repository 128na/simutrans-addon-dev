"""精細化のラウンド（#1067）の、水路の踏切（跳ね橋）の描き分け。blender/refine/round.py が AMI_FAMILY=canal_crossing のときに読む。

対象（round.py の FAMILIES の canal_crossing）: 水路の踏切のシート 4 枚（ami_crossing_canal_rail〔線路 4 種で共通〕・_road_local・
_road_general・_road_expressway）。土台は今の本番（render.py の SHEETS が呼ぶ tools/blender/sheetlib/canal_crossing.py の
canal_crossing_sheet）。奥の絵の下地の運河と、床の路面の道路のセルは src/ から写す（変えない）。

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の関数・値を差し替える。
描くプロセスは対象ごとに別（render_parallel.py）で、この系統の対象は水路の踏切のシートだけなので、ここで差し替えても、ほかの物の絵は変わらない。

ラウンド 1（2026-12-21）でユーザーが選んだ組 A1=a,A2=a,A3=a,A4=c,A5=a から、線路の欄干（A3 a）とまくらぎ（A5 a）を外して本番に入れた
（ユーザー「線路の欄干とまくらぎは今のまま」）。道路 3 種は A1 a（起こした奥の桁の裏の格子）・A2 a（起こした桁の表の白線）・A3 a（欄干を
鋼の灰に）・A4 c（桁の青灰を暗く）、線路は A1 a・A4 c だけ。canal_crossing.py の canal_crossing_sheet の引数 under_grid・face_lines・
railing_rgb・girder_rgb（_leaf の同じ口と _road_marks、UNDER_GRID・UNDER_GRID_INSET・FACE_LINE_RGB）と、render.py の
CANAL_CROSSING_RAILING_RGB・CANAL_CROSSING_GIRDER_RGB。sheetlib の既定は今までの絵のまま。使わなかった案（A1 b・c、A2 b・c、A3 b・c、
A4 a・b、A5、線路の A3）の口は本番に入れていない。
ラウンド 1 の鍵（LEAVES の 5 観点の案）と apply の中身（_leaf・_railings・_M_*・GIRDER_D・CANAL_CROSSING_DIRS の差し替え、白線を読む _marks）は、
今の本番に重ねると二重にかかるので外した（#351 と同じ）。案を並べる道具 canal_monorail_compare.py も LEAVES を読むので一緒に外した
（モノレールの案の比べ画像も作っていたが、モノレールの B1・B3 は本番に入れていない。round_monorail_straddle.py の冒頭）。
試した案と選んだ組の評価は docs/records/2026-12-21_ami-canal-crossing-monorail-refine-round1.md、外す前の LEAVES・apply・
canal_monorail_compare.py はコミット 5126acfe（件名 "ami: record the picked canal crossing refine round 1 set with in-game shots (#1067)"。
このリポジトリは squash マージなので、マージ後は main にこのコミットが無い。この作業の PR のブランチ（git fetch origin refs/pull/<PR 番号>/head。
PR の本文にコミットを書いてある）から探す）にある。

葉を足すときの注意（ラウンド 1 で分かったこと）:
- モジュールは sys.modules["sheetlib.canal_crossing"] から引く（docs/reference/way-addon.md の 8.2.4）。canal_crossing_sheet は _leaf・
  _railings・_M_*・GIRDER_D を描くときにモジュールの名前で引くので、モジュールの名前を書き換えれば効く。render.py の SHEETS は
  R.canal_crossing_sheet で呼ぶので、関数ごと包むときは R の名前も替える
- 起こした桁の裏が見えるのは奥の側の桁だけ。手前の側の桁の裏に物を足すと、起こした根元で 1px が外形の外へ出た。裏の物は桁の両端から少し
  内へ止める（縦桁 0.2。外した案 b の板は 0.15）
- GIRDER_D は閉じた絵で桁を起こす軸の高さにも効く（形を変える案になる）
- 線路の床のまくらぎ（_M_SLEEPER）は deck_track の DECK_LOOK を import 時に写した組で、転車台・遷車台と共有しない
"""

ROUND_SETTINGS = {
    "0null": {},  # 作りの確かめ: 何も変えない（今の src/ と同じ絵になるか）
}


def apply(cfg, n, R, render):
    assert not cfg, f"canal_crossing の apply が受ける鍵は無い（ラウンド 1 は本番に入れて外した。冒頭の説明）: {sorted(cfg)}"
