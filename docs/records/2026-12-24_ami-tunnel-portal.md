# AMI の坑口を打ち放しと笠石に描き直した（#1215）

## 目的 / 発端

坑口の上面が 1 升いっぱいの無地の灰色の板で、雪の絵でも上面に雪が無かった。コンクリートの構造物の作りを決めた（[部品の記録](2026-12-24_ami-concrete-parts.md)）ので、坑口の本番に入れた。

## 分かったこと（事実）

- 坑口を持つ 21 物（線路 11・モノレール 1・リニア 3・道路 6。狭軌と FFU を含む。128）を `concrete_parts` の `portal_dress(portal_look())` で描き直した。笠石と左右の縁、口の縁、夏は土、雪の絵は雪の上面。内壁の way-object と地上の壁・橋脚・橋は変えていない
- 型枠の継ぎ目の濃さを見本の 0.22 から 0.32 にした（灰色をそろえる後処理で線の一部が消えたため）
- 灰色の段をそろえる後処理（`LEVEL_GREYS`）を坑口の 21 枚に掛けた。青みのある画素（雪・舗装・道床）は元の色に戻す（掛けると坑口の升の雪だけが青い斑になる）
- 坑口以外の 407 枚のシートは、描く前とバイト単位で同じ。`sheet_audit.py` の坑口の候補は 0、`check_tunnel.py`・`check_icons.py`・`check_cells.py` は通った
- ゲームの画面（`addon_check`、温暖と降雪）で、4 向き・並べた坑口・列車と車の出入り・夜・曲がり・坂・行き止まり・分岐を見て、新しい欠点は無かった。口の縁が手前の絵に移った画素で車両が欠けることは無かった

画像: [`2026-12-24_ami-tunnel-portal-screens/`](2026-12-24_ami-tunnel-portal-screens/)。[温暖の前後](2026-12-24_ami-tunnel-portal-screens/1_summer.png)・[雪の前後](2026-12-24_ami-tunnel-portal-screens/2_snow.png)・[3 本並び](2026-12-24_ami-tunnel-portal-screens/3_wide.png)・[列車と車](2026-12-24_ami-tunnel-portal-screens/4_trains.png)・[砂漠と岩](2026-12-24_ami-tunnel-portal-screens/7_desert_rock.png)。

## 推測・未確認事項

- 見ていないもの: 狭軌の車両（検証環境に無い）、壁・架線を通した状態、1/2・1/4 の縮小、夏の季節の画面、256
- 砂漠と岩では、上面の土（茶の 1 色）が地面の色と違う
- 雪の東の口は、右奥の縁が地面の雪と近い色で見えにくい

## 確かめに使ったコマンド

`addons/ami` で、`python -X utf8 pack/build.py` の後、`GAME_DIR=<addon_check> PORT=<ポート> bash ingame/sample_parallel.sh`（見本 `ingame/tunnel_portal.nut`）と、撮影用の手元の道具（コミットしていない）。

## 結果どうしたか

坑口の本番に入れた（#1215）。橋脚と橋は #1220、壁は #1221。
