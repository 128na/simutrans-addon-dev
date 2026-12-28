# 調査: 新交通の高架駅の仮の形を実機に置いた（#1703 段 1）

## 目的 / 発端

[#1703](https://github.com/128na/simutrans-addon-dev/issues/1703) の段 1。本番の絵の前に、色を付けた簡単な形の相対式の駅（`type=stop`、`waytype=monorail_track`）を、[#1702](https://github.com/128na/simutrans-addon-dev/issues/1702) の仮の軌道と車両に置いて比べた。引いた: docs/records/2026-12-28_ami-guideway-survey.md

## 分かったこと（事実）

環境は `addon_check` の写し（`sim-WinGDI64-OTRPv64.exe`、`flat_1024_left_3.sve`、等倍、4 両の編成、2026-12-28）。車両オフセット量は左側通行 -16。

### 形

軌道の外側（中心から 3.44〜4.96。1 マス = 10）にホーム（床の高さ 0.60）、外の縁に柵、ホームの上だけの片持ちの屋根（下面 3.36）。駅の柱は地面まで下ろさない。屋根だけが違う 3 案を置いた。

| 案 | 奥の屋根 | 手前の屋根 | 見え方 |
|---|---|---|---|
| a | 広い | なし | 両側の列車が全部見える。いちばん軽い |
| b | 広い | 広い（端のマスは半分） | 手前の列車の屋根が隠れる。側面の窓と帯は見える |
| c | 細い | 細い | 手前の列車の屋根の上を細い屋根が横切り、線が混み合う |

![3 案（左から a・b・c。上が東西、下が南北。等倍）](2026-12-28_ami-guideway-station-trial/variants.png)

![3 案（2 倍）](2026-12-28_ami-guideway-station-trial/variants_x2.png)

### 軌道の手前の絵が駅の手前の絵より後に描かれる

仮の軌道は手前の側壁を way の `frontimage` に持っていた。この状態では、手前のホームの柵が側壁に隠れてほとんど見えなかった。駅の手前の絵を赤紫に塗ると、赤紫は側壁の上下にだけ出て、側壁の上に側壁の絵が重なっていた。軌道の dat から `frontimage`・`frontdiagonal` を外す（側壁は `backimage` にも描いてあるので残る）と、柵が全部見えた。

![直す前（左）と後（右）](2026-12-28_ami-guideway-station-trial/wall_order.png)

車体の半幅の外は 3.375、側壁の内の面は 3.72 で、側壁が車両の手前に要る重なりは画面で 1px 未満（寸法からの計算）。

### 端と中間

`dims=1,1,8`（向き 2 × 南か東の端・北か西の端が切れる）の 1 物で、4 マス並べると中間は切れ目なくつながり、両端に端の柵が出た。端の版を別の物にする必要は無い。

### 右側通行

`drive_on_left` を直した写し（`settings.get_drive_on_left()` が `false`、オフセット量 16）で案 a を置いた。同じ pak の駅で、2 編成が両側に停まった。

### 6 車線の道路の上と、下の歩道へのつなぎ

`ami_mark_lane6_*` を重ねた 6 車線の中央の列の上に案 a を 4 マス建てた。駅は自分のマスの中に収まり、地面の柱は軌道の中央 1 本柱だけ。駅の隣のマスに高架の歩道（`ami_sidewalk_elev`、柵は `ami_wall_sidewalk_single`）を車線の上へ引き、道路の外で歩道橋（階段）（`ami_sidewalk_bridge_stairs`）で地面の歩道へ下ろせた。今ある部品だけでつながる。歩道と駅の境は駅の柵が続いたままで、出入口には見えない。

![6 車線の上の駅と歩道橋](2026-12-28_ami-guideway-station-trial/six_lane.png)

## 推測・未確認事項

- 軌道は前の寸法の仮の絵（側壁の上面 0.42）。新しい寸法（`guideway_dims.py`、上面 0.32）の軌道との重なりは見ていない。
- 歩道を付けたのは手前の 1 面だけ。奥の面の側は建てていない。
- 1 マスだけの駅、斜めの線、雪、256 の絵は見ていない。

## 確かめに使ったコマンド

`addons/ami/` で、git 管理外の `work/1703/`（描画 `station.py`、ゲームの外の合成 `preview_station.py`、敷く台本 `st_setup.nut`・`st_train.nut`・`st_road.nut`、6 車線は `ingame/marking6_sample.nut` を原点 1 か所 (20,40) にした `marking6.nut`）を、`ingame/game.sh` に `EXTRA_PAKS` で仮の軌道・車両の pak と駅の pak を渡して流した。

## 結果どうしたか

段 1 の結果を [#1703](https://github.com/128na/simutrans-addon-dev/issues/1703) に書いて、進捗管理の判断を待つ。側壁の描き先は #1702 の担当へ知らせた。
