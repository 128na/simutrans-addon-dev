# 舗装つきの建物の奥の辺の点線（#1780）

## 目的 / 発端

大型空港の棟（[記録](2026-12-28_ami-airport-diagonal-concourse.md)）で直した「升の奥の 2 辺がエプロンより 1px 低く、隣の舗装との境に草が点線に出る」欠けが、ほかの建物にもあるかを数えて直す。

## 分かったこと（事実）

測り方: `addon_check` の写し（OTRPv64、`flat_1024_left_3.sve`）に建物を 1 物ずつ（1 升の物は 2 つ並べて）置き、周りを `ami_apron` で囲んで、地図の 4 向きを撮った。
直す前の pak（A）と直した pak（B）の同じ画面を比べ、違う画素のうち地面の草の色の画素を数える（草の色は A の草だけの所から集めた）。

- 最初に数えた 51 物は、`src/` の PNG で、地面の段の `backimage` が升の内側の 97% 以上を塗り、奥の辺が 8 列以上欠ける物。
- この 51 物のうち、ゲームで草の点線が出たのは 27 物。下の表の数は向き 0〜3 の順で、直した後は全部 0。
- 上の条件から外れる舗装つきの物（空港の本館・駅舎・ホーム・車庫など）は、後で別に数えた（下の「ほかの舗装つきの物」）。

| 物 | 直す前 | 直した後 |
|---|---|---|
| `ami_power_substation_2x2` | 34・27・8・8 | 0・0・0・0 |
| `ami_power_substation_1x1` | 24・17・19・12 | 0・0・0・0 |
| `ami_onsen_derrick` | 26・16・12・12 | 0・0・0・0 |
| `ami_airport_terminal_corridor` | 32・23・7・0 | 0・0・0・0 |
| `ami_viaduct_bicycle_open` | 15・15・15・15 | 0・0・0・0 |
| `ami_chozuya_wood` | 4・3・29・20 | 0・0・0・0 |
| `ami_chozuya_red` | 4・3・29・20 | 0・0・0・0 |
| `ami_airport_lounge` | 16・6・32・0 | 0・0・0・0 |
| `ami_onsen_wellhouse` | 8・9・13・19 | 0・0・0・0 |
| `ami_footbath_pavilion` | 16・9・11・9 | 0・0・0・0 |
| `ami_control_tower` | 7・11・17・0 | 0・0・0・0 |
| `ami_footbath_gable` | 4・9・7・10 | 0・0・0・0 |
| `ami_ryokan_2f` | 7・6・3・11 | 0・0・0・0 |
| `ami_ryokan_3f` | 7・7・4・9 | 0・0・0・0 |
| `ami_ryokan_copper` | 7・7・5・7 | 0・0・0・0 |
| `ami_shrine_red` | 3・4・14・3 | 0・0・0・0 |
| `ami_airport_terminal_corner` | 15・8・0・0 | 0・0・0・0 |
| `ami_shrine_wood` | 3・3・13・3 | 0・0・0・0 |
| `ami_ryokan_garden` | 5・5・5・5 | 0・0・0・0 |
| `ami_airport_terminal_annex_solar` | 7・8・0・0 | 0・0・0・0 |
| `ami_airport_terminal_annex` | 5・10・0・0 | 0・0・0・0 |
| `ami_machiya_plaster` | 0・0・8・6 | 0・0・0・0 |
| `ami_shop_teahouse` | 0・0・5・6 | 0・0・0・0 |
| `ami_machiya_board` | 0・0・5・6 | 0・0・0・0 |
| `ami_airport_terminal_deck` | 3・8・0・0 | 0・0・0・0 |
| `ami_machiya_low` | 0・0・5・5 | 0・0・0・0 |
| `ami_shop_souvenir` | 0・1・1・6 | 0・0・0・0 |

- 直さなかった 24 物: `ami_fishing_pots`、`ami_fishing_kei_truck`、`ami_fishing_forklift`、`ami_fishing_boxes`、`ami_viaduct_shop_b`、`ami_viaduct_shop_a`、`ami_viaduct_gate`、`ami_viaduct_bicycle`、`ami_fishing_wooden_boat`、`ami_fishing_net`、`ami_lighthouse_white`、`ami_lighthouse_red`、`ami_fishing_boat`、`ami_fishing_banya`、`ami_quay_wall_inner`、`ami_quay_inner`、`ami_quay_straight`、`ami_quay_corner`、`ami_market_empty`、`ami_market_fish`、`ami_market_cart`、`ami_quay_wall_corner`、`ami_fishing_gear_shed`、`ami_riverbed_gravel`。
  - 漁港・岸壁・市場・灯台・高架下の店と門と駐輪場（屋根あり）は、写すと画素は変わるが（変わらない物もある）、草の点は出ない。
  - `ami_fishing_boxes` は 4 向きで 1 画素だけ。`ami_riverbed_gravel`（水ぎわ）は縁がもともと草の株で、点線には見えない。
- 雪（降雪側の台地）: 地面の雪と建物の雪の色が近く、画素の色では点と区別できない。拡大して見て、漁港の番屋・船・倉庫は点が見えなかった。
  直した物は 6 物（`ami_power_substation_2x2`・`ami_viaduct_bicycle_open`・`ami_airport_terminal_corridor`・`ami_chozuya_red`・`ami_ryokan_2f`・`ami_machiya_low`）の前後を拡大した。
  手水舎・旅館・町家は直す前に白い点線が出ていて、直した後は消えた。ほかの 3 物は、拡大した所では前後とも点線が見えなかった。残りの 21 物の雪の場面は拡大して比べていない。
- 隣の舗装: 草の点はエプロンと砂利の道（`ami_road_narrow_dirt`）の隣で出た。歩道（`ami_sidewalk`・`ami_sidewalk_concrete`・`ami_sidewalk_brick`）の隣では、道の絵が隙間を塗るのでほぼ出ない。
  砂利の道の隣で直した後に残った数は、源泉・足湯の湯気の動きが道の草に重なった画素。空港の拡張建物は歩道と道の上に停留所が置けず、この比べに入っていない。
- 描き直し: 作りの違う 9 物（搭乗棟の通路・待合・駐輪場・変電所 2x2・足湯・町家・神社・旅館の庭・源泉のやぐら）を Blender で描き直すと、直した PNG と画素が一致した。
  通路と待合はアイコンのセルだけ違った（アイコンは建物の絵から作る）ので、アイコンを持つ 7 物（空港の建物と管制塔）のアイコンを作り直した。
- 大型空港の斜めの棟（#1768 で直し済み）は、腕を 4 方向（南東・北東・北西・南西）に組んで周りをエプロンにし、地図の 4 向きで地面の草の色の画素は 0。雪の場面（1 向き）でも点は見えず、継ぎ目の壁と屋根は途切れていない。
- 256 の絵は扱わない（コミットしている 256 の絵は生活道路だけ）。旧描画位置の版に対象の建物は無い。

## ほかの舗装つきの物（直さない）

空港・駅・ホーム・車庫・駅前の 49 物を同じやり方で置き（停留所と車庫は自分の way の上、周りは `ami_apron`）、48 物を 4 向きで撮った。
直す前の pak と、この 48 物にも同じ処理を掛けた pak を比べた。ホームや駅舎は、隣が線路の升の草地になる向きがあり、そこでは違う画素の全部が「草の点」に数わる。
そのため、上下とも草でない 1px の草の画素だけを数え直した（同じ数え方で、直した 27 物は上の表とほぼ同じ数になる）。
下の数は向き 0〜3 の順。拡大して見ると、どれも角や植え込みのきわの 1〜2 画素で、点線は無い。ホームは、延ばすと隣の草地の側にぎざぎざが出た。このため直していない。

| 物 | 1px の草の画素 |
|---|---|
| `ami_hangar_3x3` | 1・1・3・2 |
| `ami_rail_platform_canopy`（と `_folded`・`_skylight`・エスカレーターと階段の 6 物） | 2・1・1・1 |
| `ami_airport_terminal_main` | 2・0・1・0 |
| `ami_rail_station_block` | 1・2・0・0 |
| `ami_rail_platform` | 2・0・0・1 |
| `ami_rail_station_glass`・`_tower`・`_vault` | 1・1・0・0 |
| `ami_deck_elevator_wall` | 0・0・2・0 |
| `ami_deck_elevator_glass` | 0・0・1・0 |

0 だった物（32 物）: 航空の停留所 2・進入灯・過走帯・格納庫の車庫、車庫 6（鉄道・道路・路面電車・軽便・モノレール・超電導）、`ami_rail_station_slab`、路面電車のホーム 2、跨線橋 2、`ami_rail_yard`、待合所 6、料金所 2、駐車の車と空き区画 7。

数えていない物:

- `ami_guideway_station`: 高架の軌道の駅で、この置き方では置けなかった。
- 水辺（`ami_canal_depot`・波止め・跨線橋の水辺の階段）、自然の物（河原・岩・源泉の湧き・草の地面の漁港の物）、盛土の建物、標識: issue の対象（空港・駅舎・ホーム・駅前広場・車庫・高架下の舗装）に入らないと判断した。
- これらの物の雪の場面。

町並みの前後（左が直す前）:

![町並みの前後](2026-12-28_ami-building-upper-edge.png)

## 結果どうしたか

`addons/ami/blender/close_upper.py` を足し、27 物の描画の後に奥の 2 辺を 1px 上へ写す。決まりは [way-addon.md](../reference/way-addon.md) に書いた。
