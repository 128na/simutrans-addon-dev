# 作業ログ: harbor の精細化のラウンド 1（漁港まわりのコンクリート。#1731）

（2026-12-28）

## 目的 / 発端

ユーザー「温泉あたりからざらつきが弱くなっている。精細化のラウンドが足りていないのかも？256のほうは問題なさそう」（2026-12-28）。#1731 で v1.19 の漁港と v1.20 の空港・漁港の物を洗い、漁港の広い面の平らさを直した。変更の行は v1.21（v1.20 はタグ済み）。

原因: 岸壁と舗装が共有するコンクリート（`blender/quay.py` の `TOP`・`AMP=0.035`）のまだらが ±3.5% しかなく、ゲームの色（8 段きざみの切り捨て）でほぼ 1 段になった。歩道の舗装は不透明の画素の 68% が (176,176,176) だった（2026-12-28、`src/` の PNG を数えた）。

対象の外にした物と理由:

- 空港の建物（ターミナル・管制塔・搭乗待合・固定橋・作業車）: このまま。駅ビル（v1.16）と同じ部品と描き方で、等倍で並べて差が見えない（進捗管理の判断。[比べた画像](../../addons/ami/docs/1731_harbor/01_before_compare_1x.png)）
- 寺社と町家: このまま。玉砂利・瓦・板に粒があり、平らな面の割合は 0.15 未満
- 番屋・漁具倉庫・荷さばき場の屋根と壁: このまま（床は舗装と同じ材質で変わる）
- ロープウェイの柱: このまま（細い）

## 意味の木

- 岸壁
  - 天端: 地のむらと骨材 / 打ち継ぎ目地 / 濡れ・水たまりの跡 / 油染みとタイヤの跡 / 塩の白い筋
  - 側面: 潮の線とフジツボ / 錆の垂れ / 型枠の跡（外した: 側面の見える高さが約 16px で目地と重なる）
  - 付く物: 係船柱・防舷材・車止めのまわりの汚れ / 車止めの塗り（外した: 版のそろいが崩れる）
- 消防車庫の床と壁
- ロープウェイの駅舎の内壁
- 空港の建物の外壁と屋上（進捗管理が外した）

## 観点と案

下の「確かめに使ったコマンド」の表。案の画像は [03_cases.png](../../addons/ami/docs/1731_harbor/03_cases.png)（左から土台・a・b）。似た物の下敷きは #1215 のコンクリート（打ち放しと縁の汚れ）。

## 案ごとの評価

| 観点 | 案 | 良い所 | 悪い所 |
|---|---|---|---|
| ground | a | 粒とむらが出て、古いコンクリートに見える | － |
| ground | b | 粒がはっきりする | 暗く緑が強い |
| joint | a | 網のような細かい格子が消える | － |
| joint | b | 目地の位置は変わらない | 網の目が残る |
| wet | a | 物を扱う升が使われて見える | 何も無い升に付けると同じ楕円が並ぶ（外した） |
| wet | b | 水際が湿って見える | 帯が一様 |
| oil | a | 車と荷の升だけで模様にならない | 等倍では小さい |
| oil | b | 岸に沿う跡が出る | 升ごとに並ぶ。タイヤの跡はほぼ見えない |
| salt | a・b | b は水際の乾いた感じが出る | どちらも等倍でほとんど目立たない |
| tide | a | 緑の帯と乾いた帯が等倍で読める | － |
| tide | b | フジツボの粒 | 緑が細く読みにくい |
| rust・dirt | a・b | － | 試したが等倍で読めず見送り |
| fire | a・b | a は床の跡と縦の目地が読める | 物が小さく差は少ない |
| inner | a・b | a は柱と梁で面が割れる | hall は手前の絵に隠れて見えない。base・summit で約 350 画素 |

## 選んだ組

`ground=a,joint=a,wet=a,oil=a,salt=b,tide=a,rust=0,dirt=0,fire=a,inner=a`。歩道の舗装には地のむらと目地だけ。

選んだ人の言葉（進捗管理、2026-12-28）: 「地のむらと目地はとても良い。海の近くの古いコンクリートに見え、網の目も消えた。」「rust・dirt は等倍で見えないので入れない（見えない物をコードに残さない）。記録には「試したが等倍で読めず見送り」と書く。」「wet は、何も無い岸壁の升から外した今の形でよい。」

本番に入れる段で足した 2 つ（進捗管理の指示）:

- 雪の版の岸壁の側面にも潮の線を入れる（季節で帯が消えたり出たりしないように。天端の雪はそのまま）
- 市場の床の薄い桃色を、新しい舗装の色に合わせる

## 落とした案と理由

| 観点 | 選んだ案 | 落とした案 | 理由 |
|---|---|---|---|
| ground | a | b | 暗く緑が強い |
| joint | a | b | 網の目が残る |
| wet | a（何も無い升を除く） | b | 帯が一様 |
| oil | a | b | 升ごとに並ぶ |
| salt | b | a | 筋が細く見えない |
| tide | a | b | 帯が読みにくい |
| rust | 0 | a・b | 試したが等倍で読めず見送り |
| dirt | 0 | a・b | 試したが等倍で読めず見送り |
| fire | a | b | 壁の目地が細かい |
| inner | a | b | 板の目地が細かい |

## 評価の表（前のラウンドと比べて）

| 観点 | ① 欠陥 | ② 写実 | ③ くどさ | ④ そろい |
|---|---|---|---|---|
| ground・joint（組） | 輪郭は土台と同じ | 良くなった | 敷き詰めても模様にならない | 舗装と天端の境で色と目地が合う |
| wet・oil（組） | 同じ | 良くなった | 何も無い升に染みは無い | 同じ |
| salt・tide（組） | 同じ | 良くなった | 同じ | 雪の版の側面にも潮の線 |
| fire・inner（組） | 同じ | 少し良くなった | 同じ | 消防車庫の目地と内壁の柱は雪の版に無い |

## 分かったこと（事実）

- ゲームの色は 8 段きざみの切り捨てなので、まだらの明るさの差が 8 未満の面は 1 色になる。漁港のコンクリートは、段の中ほど（夏の日なた 164）からの差 ±4 を超える粒とむらで描く（`blender/weathered_concrete.py`。2026-12-28）
- 升ごとに同じ位置に出る染みは、敷き詰めると等倍でも列になって見える。何も無い升には染みを置かない（2026-12-28、OTRP v64 の画面）
- 平らな面の割合（夏。`.agents/tools/grain_check.py` の物差し）は、漁港の物が 0.34〜0.54 から 0.05 以下になった。歩道の舗装は 0.47・0.52 から 0.00。残り: `ami_fire_station` 0.26→0.24（屋根と壁は平らな造り）、`ami_ropeway_hall` 0.41→0.35（内壁は手前の絵に隠れる）、`ami_ropeway_summit` 0.26→0.21・`_base` 0.23→0.19（同じ内壁）
- 雪の値は変わらない。展望デッキ 0.34 と消波ブロックの停留所 0.20 は雪の天端

## 推測・未確認事項

- 256 の画面は見ていない

## 確かめに使ったコマンド

<!-- combine:begin 道具（combine.py）が書き直す。手で書き足さない -->

- 系統: `harbor`（`addons/ami/blender/refine/`）。ラウンドの番号: 1
- 土台のコミット: `22c934a07`（描くコードか src/ に未コミットの変更あり）

| 観点 | 鍵 | 案 | 土台との差分 | 描いた対象 | 外形の差（土台と不透明な画素の形が違うセル・画素） | 雪/夏の変化画素（向きごと） |
|---|---|---|---|---|---|---|
| ground（地のむらと骨材の粒） | `1_ground_a` | わずかに黄みの古いコンクリート。細かい粒と淡いむら | `{'ground': 'a'}` | ami_fishing_banya ami_fishing_boat ami_fishing_boxes ami_fishing_forklift ami_fishing_gear_shed ami_fishing_kei_truck ami_fishing_net ami_fishing_pots ami_fishing_wooden_boat ami_lighthouse_red ami_lighthouse_white ami_market_cart ami_market_empty ami_market_fish ami_quay_boat_stop ami_quay_cargo_stop ami_quay_corner ami_quay_inner ami_quay_light_stop ami_quay_stop ami_quay_stop_left ami_quay_stop_right ami_quay_straight ami_quay_wall_corner ami_quay_wall_inner ami_quay_wall_stop ami_quay_wall_stop_left ami_quay_wall_stop_right ami_sidewalk_concrete ami_wave_stop ami_wave_stop_left ami_wave_stop_right | 26 セル・87213 画素 | — |
| ground（地のむらと骨材の粒） | `1_ground_b` | わずかに緑みで 1 段暗い。粒が大きく、すり減った所が明るい | `{'ground': 'b'}` | ami_fishing_banya ami_fishing_boat ami_fishing_boxes ami_fishing_forklift ami_fishing_gear_shed ami_fishing_kei_truck ami_fishing_net ami_fishing_pots ami_fishing_wooden_boat ami_lighthouse_red ami_lighthouse_white ami_market_cart ami_market_empty ami_market_fish ami_quay_boat_stop ami_quay_cargo_stop ami_quay_corner ami_quay_inner ami_quay_light_stop ami_quay_stop ami_quay_stop_left ami_quay_stop_right ami_quay_straight ami_quay_wall_corner ami_quay_wall_inner ami_quay_wall_stop ami_quay_wall_stop_left ami_quay_wall_stop_right ami_sidewalk_concrete ami_wave_stop ami_wave_stop_left ami_wave_stop_right | 26 セル・87213 画素 | — |
| joint（打ち継ぎ目地） | `1_joint_a` | 1 升に縦横 1 本ずつ。少し濃く | `{'joint': 'a'}` | ami_fishing_banya ami_fishing_boat ami_fishing_boxes ami_fishing_forklift ami_fishing_gear_shed ami_fishing_kei_truck ami_fishing_net ami_fishing_pots ami_fishing_wooden_boat ami_lighthouse_red ami_lighthouse_white ami_market_cart ami_market_empty ami_market_fish ami_quay_boat_stop ami_quay_cargo_stop ami_quay_corner ami_quay_inner ami_quay_light_stop ami_quay_stop ami_quay_stop_left ami_quay_stop_right ami_quay_straight ami_quay_wall_corner ami_quay_wall_inner ami_quay_wall_stop ami_quay_wall_stop_left ami_quay_wall_stop_right ami_sidewalk_concrete ami_wave_stop ami_wave_stop_left ami_wave_stop_right | 25 セル・87212 画素 | — |
| joint（打ち継ぎ目地） | `1_joint_b` | 間隔は今のまま。濃さにむら | `{'joint': 'b'}` | ami_fishing_banya ami_fishing_boat ami_fishing_boxes ami_fishing_forklift ami_fishing_gear_shed ami_fishing_kei_truck ami_fishing_net ami_fishing_pots ami_fishing_wooden_boat ami_lighthouse_red ami_lighthouse_white ami_market_cart ami_market_empty ami_market_fish ami_quay_boat_stop ami_quay_cargo_stop ami_quay_corner ami_quay_inner ami_quay_light_stop ami_quay_stop ami_quay_stop_left ami_quay_stop_right ami_quay_straight ami_quay_wall_corner ami_quay_wall_inner ami_quay_wall_stop ami_quay_wall_stop_left ami_quay_wall_stop_right ami_sidewalk_concrete ami_wave_stop ami_wave_stop_left ami_wave_stop_right | 25 セル・87212 画素 | — |
| wet（濡れ・水たまりの跡） | `1_wet_a` | 魚と網を扱う升にだけ水の跡 | `{'wet': 'a'}` | ami_fishing_banya ami_fishing_boat ami_fishing_boxes ami_fishing_forklift ami_fishing_gear_shed ami_fishing_kei_truck ami_fishing_net ami_fishing_pots ami_fishing_wooden_boat ami_lighthouse_red ami_lighthouse_white ami_market_cart ami_market_empty ami_market_fish ami_quay_boat_stop ami_quay_cargo_stop ami_quay_corner ami_quay_inner ami_quay_light_stop ami_quay_stop ami_quay_stop_left ami_quay_stop_right ami_quay_straight ami_quay_wall_corner ami_quay_wall_inner ami_quay_wall_stop ami_quay_wall_stop_left ami_quay_wall_stop_right ami_wave_stop ami_wave_stop_left ami_wave_stop_right | 24 セル・87002 画素 | — |
| wet（濡れ・水たまりの跡） | `1_wet_b` | 水際に沿った、しぶきの湿り | `{'wet': 'b'}` | ami_fishing_banya ami_fishing_boat ami_fishing_boxes ami_fishing_forklift ami_fishing_gear_shed ami_fishing_kei_truck ami_fishing_net ami_fishing_pots ami_fishing_wooden_boat ami_lighthouse_red ami_lighthouse_white ami_market_cart ami_market_empty ami_market_fish ami_quay_boat_stop ami_quay_cargo_stop ami_quay_corner ami_quay_inner ami_quay_light_stop ami_quay_stop ami_quay_stop_left ami_quay_stop_right ami_quay_straight ami_quay_wall_corner ami_quay_wall_inner ami_quay_wall_stop ami_quay_wall_stop_left ami_quay_wall_stop_right ami_wave_stop ami_wave_stop_left ami_wave_stop_right | 24 セル・87002 画素 | — |
| oil（油染みとタイヤの跡） | `1_oil_a` | 車・荷のある升に油染みとタイヤの跡。ほかの岸壁には付けない | `{'oil': 'a'}` | ami_fishing_banya ami_fishing_boat ami_fishing_boxes ami_fishing_forklift ami_fishing_gear_shed ami_fishing_kei_truck ami_fishing_net ami_fishing_pots ami_fishing_wooden_boat ami_lighthouse_red ami_lighthouse_white ami_market_cart ami_market_empty ami_market_fish ami_quay_boat_stop ami_quay_cargo_stop ami_quay_corner ami_quay_inner ami_quay_light_stop ami_quay_stop ami_quay_stop_left ami_quay_stop_right ami_quay_straight ami_quay_wall_corner ami_quay_wall_inner ami_quay_wall_stop ami_quay_wall_stop_left ami_quay_wall_stop_right ami_wave_stop ami_wave_stop_left ami_wave_stop_right | 24 セル・87002 画素 | — |
| oil（油染みとタイヤの跡） | `1_oil_b` | 岸壁に沿って続く薄いタイヤの跡と、小さな油染み | `{'oil': 'b'}` | ami_fishing_banya ami_fishing_boat ami_fishing_boxes ami_fishing_forklift ami_fishing_gear_shed ami_fishing_kei_truck ami_fishing_net ami_fishing_pots ami_fishing_wooden_boat ami_lighthouse_red ami_lighthouse_white ami_market_cart ami_market_empty ami_market_fish ami_quay_boat_stop ami_quay_cargo_stop ami_quay_corner ami_quay_inner ami_quay_light_stop ami_quay_stop ami_quay_stop_left ami_quay_stop_right ami_quay_straight ami_quay_wall_corner ami_quay_wall_inner ami_quay_wall_stop ami_quay_wall_stop_left ami_quay_wall_stop_right ami_wave_stop ami_wave_stop_left ami_wave_stop_right | 24 セル・87002 画素 | — |
| salt（塩の白い筋） | `1_salt_a` | 波の形の細い白い筋 2 本 | `{'salt': 'a'}` | ami_quay_boat_stop ami_quay_cargo_stop ami_quay_corner ami_quay_inner ami_quay_light_stop ami_quay_stop ami_quay_stop_left ami_quay_stop_right ami_quay_straight ami_quay_wall_corner ami_quay_wall_inner ami_quay_wall_stop ami_quay_wall_stop_left ami_quay_wall_stop_right ami_wave_stop ami_wave_stop_left ami_wave_stop_right | 25 セル・87003 画素 | — |
| salt（塩の白い筋） | `1_salt_b` | 水際から陸へかすれる白い帯 | `{'salt': 'b'}` | ami_quay_boat_stop ami_quay_cargo_stop ami_quay_corner ami_quay_inner ami_quay_light_stop ami_quay_stop ami_quay_stop_left ami_quay_stop_right ami_quay_straight ami_quay_wall_corner ami_quay_wall_inner ami_quay_wall_stop ami_quay_wall_stop_left ami_quay_wall_stop_right ami_wave_stop ami_wave_stop_left ami_wave_stop_right | 24 セル・87002 画素 | — |
| tide（側面の潮の線とフジツボ） | `1_tide_a` | 暗い緑の帯と、その上の白っぽい乾いた帯 | `{'tide': 'a'}` | ami_quay_boat_stop ami_quay_cargo_stop ami_quay_light_stop ami_quay_stop ami_quay_stop_left ami_quay_stop_right ami_quay_wall_stop ami_quay_wall_stop_left ami_quay_wall_stop_right | 18 セル・62076 画素 | — |
| tide（側面の潮の線とフジツボ） | `1_tide_b` | 緑は細く、フジツボの白い粒を多く | `{'tide': 'b'}` | ami_quay_boat_stop ami_quay_cargo_stop ami_quay_light_stop ami_quay_stop ami_quay_stop_left ami_quay_stop_right ami_quay_wall_stop ami_quay_wall_stop_left ami_quay_wall_stop_right | 18 セル・62076 画素 | — |
| rust（側面の錆の垂れ） | `1_rust_a` | 防舷材の金具と目地から | `{'rust': 'a'}` | ami_quay_boat_stop ami_quay_cargo_stop ami_quay_light_stop ami_quay_stop ami_quay_stop_left ami_quay_stop_right ami_quay_wall_stop ami_quay_wall_stop_left ami_quay_wall_stop_right | 18 セル・62076 画素 | — |
| rust（側面の錆の垂れ） | `1_rust_b` | 壁の所々に細く薄く | `{'rust': 'b'}` | ami_quay_boat_stop ami_quay_cargo_stop ami_quay_light_stop ami_quay_stop ami_quay_stop_left ami_quay_stop_right ami_quay_wall_stop ami_quay_wall_stop_left ami_quay_wall_stop_right | 18 セル・62076 画素 | — |
| dirt（係船柱・防舷材・車止めのまわりの汚れ） | `1_dirt_a` | 足元の暗い汚れと、防舷材のまわりの擦れ | `{'dirt': 'a'}` | ami_quay_boat_stop ami_quay_cargo_stop ami_quay_corner ami_quay_inner ami_quay_light_stop ami_quay_stop ami_quay_stop_left ami_quay_stop_right ami_quay_straight ami_quay_wall_corner ami_quay_wall_inner ami_quay_wall_stop ami_quay_wall_stop_left ami_quay_wall_stop_right | 19 セル・62077 画素 | — |
| dirt（係船柱・防舷材・車止めのまわりの汚れ） | `1_dirt_b` | a に、係船柱の錆の輪と、綱で擦れた明るい跡を足す | `{'dirt': 'b'}` | ami_quay_boat_stop ami_quay_cargo_stop ami_quay_corner ami_quay_inner ami_quay_light_stop ami_quay_stop ami_quay_stop_left ami_quay_stop_right ami_quay_straight ami_quay_wall_corner ami_quay_wall_inner ami_quay_wall_stop ami_quay_wall_stop_left ami_quay_wall_stop_right | 19 セル・62077 画素 | — |
| fire（消防車庫の床と壁） | `1_fire_a` | 床に水とタイヤの跡、壁は縦の目地 | `{'fire': 'a'}` | ami_fire_station | 差なし | — |
| fire（消防車庫の床と壁） | `1_fire_b` | 床の跡は薄く、壁は縦横の目地 | `{'fire': 'b'}` | ami_fire_station | 差なし | — |
| inner（ロープウェイの駅舎の内壁） | `1_inner_a` | 柱と梁で割り、腰から下を暗く | `{'inner': 'a'}` | ami_ropeway_base ami_ropeway_hall ami_ropeway_summit | 6 セル・31819 画素 | — |
| inner（ロープウェイの駅舎の内壁） | `1_inner_b` | 板の目地で細かく割り、腰から下を少し暗く | `{'inner': 'b'}` | ami_ropeway_base ami_ropeway_hall ami_ropeway_summit | 6 セル・31819 画素 | — |

実行したコマンド（`addons/ami/` で）:

```
python -X utf8 blender/refine/combine.py harbor
python -X utf8 blender/refine/combine.py harbor "ground=a,joint=a,wet=a,oil=a,salt=b,tide=a,rust=a,dirt=a,fire=a,inner=a"
```

- 案 20 版を描いた回: 775 秒（描き終えた対象は飛ばす）
- 組 ground=a,joint=a,wet=a,oil=a,salt=b,tide=a,rust=a,dirt=a,fire=a,inner=a（128）を描いた回: 81 秒
- 案 20 版を描いた回: 609 秒（描き終えた対象は飛ばす）
- 組 ground=a,joint=a,wet=a,oil=a,salt=b,tide=a,rust=a,dirt=a,fire=a,inner=a（128）を描いた回: 65 秒

<!-- combine:end -->

## 結果どうしたか

選んだ組を本番のコードに入れた（`blender/weathered_concrete.py`。ラウンドの版 `round_harbor.py` は消した。消す前のコードは、#1731 の PR のコミット "ami: add the harbor refine round (#1731)" にある。main へはまとめて 1 コミットで入るので、PR の側で引く）。

上の組のコマンドは、段 2 で選んでもらうために描いた組（`rust=a,dirt=a` 入り）で、`02_pick_scene_1x.png` もその組の画面。選ばれた `rust=0,dirt=0` の組は描き分けの版を作らず、本番のコードに直接入れた。

PR の前のレビューで 2 つ直した（2026-12-28）: 魚箱とかごの升は名前の表（`WET`）に合わず跡が付いていなかったので、表を作りの名前（`gear_a`・`gear_b`）に直した。胸壁の雪の版の目地は古い間隔が残っていたので、夏と同じにした。直した後の漁港の画面は `04_after_harbor.png`。前後の画面（同じ場所・等倍）は、漁港の昼 `05`→`04`、雪 `06`→`07`、岸壁 `08`→`09`、町の歩道 `10`→`11`。
