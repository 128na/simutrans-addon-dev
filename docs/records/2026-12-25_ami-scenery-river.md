# 調査/作業ログ: 川を渡るローカル線と小さな町の駅を作り、足りない物を洗い出す

## 目的 / 発端

[#1325](https://github.com/128na/simutrans-addon-dev/issues/1325)。v1.10 のコンセプト（[#1324](https://github.com/128na/simutrans-addon-dev/issues/1324)）「川を渡るローカル線と、小さな町の駅」の場面を、今ある物だけの版と試しの物を足した版で作り、足りない物を番号つきの画像と一覧にした。2026-12-25。ユーザーの言葉（2026-12-25）は「以前のようにコンセプトを決めて必要なもの洗い出しながら進めて」。

## 分かったこと（事実）

### 作った場面

交換駅（相対式 2 面 2 線）→ 踏切 → 築堤 → 堤防 → 川の鉄橋 → 対岸の堤防と田畑を、1 本の線路の上に作った。駅前に小さな町並みと生活道路を置いた。絵は描いていない。場面は [`station_river_sample.nut`](../../addons/ami/ingame/station_river_sample.nut)（座標は先頭の注記）。堤防と川は地形の上げ下げで作った。

版は 2 つで、起動のときの `EXTRA_PAKS` で切り替える。「今ある物だけ」は AMI と pak128。「試しの版」は、[#1320](https://github.com/128na/simutrans-addon-dev/issues/1320) の駅舎・上屋・跨線橋と、[#1321](https://github.com/128na/simutrans-addon-dev/issues/1321) の下路トラスの試しの pak を足す（試しの pak はリポジトリに入れていない）。

左が今ある物だけ、右が試しの版。

![全体の比べ](2026-12-25_ami-scenery-river/compare_all.png)

![駅の比べ](2026-12-25_ami-scenery-river/compare_station.png)

![鉄橋の比べ](2026-12-25_ami-scenery-river/compare_bridge.png)

![雪の比べ](2026-12-25_ami-scenery-river/compare_snow.png)

![雪の駅の比べ](2026-12-25_ami-scenery-river/compare_snow_station.png)

![夜の比べ](2026-12-25_ami-scenery-river/compare_night.png)

![夜の駅の比べ](2026-12-25_ami-scenery-river/compare_night_station.png)

全体は等倍、寄りは 2 倍で撮った。試しの pak は、下書きの PR [#1323](https://github.com/128na/simutrans-addon-dev/pull/1323)（駅）と [#1326](https://github.com/128na/simutrans-addon-dev/pull/1326)（トラス）のブランチで作れる。

### 足りない物

番号は画像の印と同じ。

![全体の番号](2026-12-25_ami-scenery-river/all.png)

![駅の番号](2026-12-25_ami-scenery-river/station.png)

![鉄橋の番号](2026-12-25_ami-scenery-river/bridge.png)

![雪の駅の番号](2026-12-25_ami-scenery-river/station_snow.png)

効果と手間は見積もり。順は作業者のお勧め。

| 順 | 番号 | 作る物 | 効果 | 手間 | 使い回し | 範囲の決まり | 既存との重なり | 本体の仕組み |
|---|---|---|---|---|---|---|---|---|
| 1 | 2 | 単線の下路トラスの鉄橋 | 大 | 中 | 川・谷・海 | AMI の橋の範囲内 | pak128 の橋もトラスだが、床と幅が AMI の線路と違う | `bridge`。`pillar_distance` で橋脚を間引く |
| 2 | 1 | 木造の駅舎・ホームの上屋・跨線橋 | 大 | 中 | ローカル線の駅 | 決め直しが要る（[ADR 0015](../adr/0015-ami-scope-back-to-iss.md)・[0036](../adr/0036-ami-include-viaduct-underside-buildings.md)） | pak128 の駅舎は洋風。AMI のホームは板だけ | `stop` と `extension` |
| 3 | 3 | 細い道（里道・堤防の上・遊歩道） | 大 | 中 | 農村・住宅地・公園 | 道路と歩道は範囲内 | 今の道は幅が 1 マスいっぱい | `way`（`road`） |
| 4 | 4 | 細い道の踏切 | 中 | 小〜中 | 3 と組 | 踏切は範囲内 | 土の道でも舗装の踏切の絵になる | `crossing`（道路側の `speed` で選ぶ） |
| 5 | 5 | 水際の護岸 | 大 | 大（仕組みの試しが先） | 川・池・海岸 | 決めるのがよい | AMI の法面は水際の坂で使えない | `ground_obj` か `way`（ゲームでは試していない） |
| 6 | 6 | 河原の草・葦・砂利 | 中〜大 | 中 | 池・空き地 | 決めるのがよい | 葦と砂利の河原は pak128 で見つけていない | `cur` か `ground_obj` |
| 7 | 9 | 線路脇の低い柵 | 中 | 小〜中 | 全部の線路 | 線路の柵は決めるのがよい | AMI の柵は歩道用だけ | `way-object` |
| 8 | 8 | 堤防の細い階段・坂路 | 小〜中 | 小（3 の坂の絵） | 神社・公園 | 範囲内 | 今の歩道を坂に敷くと階段になる | `way` の坂の絵 |
| 9 | 12 | 雪の絵のある屋外の駐輪場・駐車場 | 小 | 小 | 駅前・店 | 決めるのがよい | 高架下の駐輪場は雪が積もらない | `cur` |
| - | 作らない案: 7 水田（手間が大きく AMI の範囲から遠い）、10 出発信号機（pak128 にある）、11 瓦屋根の家（別のアドオンの規模）、13 水門（護岸の後で考える） | | | | | | | |

### 作る物の選び（進捗管理の判断。2026-12-25、ユーザー「取捨選択は進捗管理の裁量で決めてok」）

| 番号 | 物 | 判断 |
|---|---|---|
| 1 | 駅舎・上屋・跨線橋 | 作る（[#1330](https://github.com/128na/simutrans-addon-dev/issues/1330)） |
| 2 | トラスの鉄橋 | 作る（[#1329](https://github.com/128na/simutrans-addon-dev/issues/1329)） |
| 3・4 | 細い道と、その踏切 | 作る（[#1331](https://github.com/128na/simutrans-addon-dev/issues/1331)） |
| 5 | 水際の護岸 | 仕組みを確かめ、置けるなら作る（[#1332](https://github.com/128na/simutrans-addon-dev/issues/1332)） |
| 6 | 河原の草・葦・砂利 | 作る（[#1332](https://github.com/128na/simutrans-addon-dev/issues/1332)） |
| 9 | 線路脇の低い柵 | 次の版の候補 |
| 8 | 堤防の細い階段 | 今は作らない。細い道の坂の絵で足りるかを先に見る |
| 12 | 雪の駐輪場・駐車場 | 作らない |
| 7・10・11・13 | 水田・信号機・瓦屋根の家・水門 | 作らない |

### ゲームで確かめたこと

- 2 版とも、温暖と降雪で、列車は駅から鉄橋を渡って対岸まで走り、バスは踏切を越えた
- 水面に建物は建たない（「No suitable ground!」。本体の `simworld.cc` の `square_is_free`）
- 水際の坂に建物は建つが、マスが平らに持ち上がって絵が合わない
- 坂と進む向きが違う法面は敷けなかった（理由の文は空。`bauer/wegbauer.cc` の `check_slope`・`is_allowed_step`）
- 盛土の `way` の高さに線路は敷けなかった（理由の文は空。どの判定で断られたかは調べていない）

### 地面の飾り（`ground_obj`）をスクリプトから植えると exe が落ちた

- 使った物: `tool_build_groundobj` を公共事業者で `work(pl, pos, "100<名前>")`。名前は、試しの pak の `zz_probe_slope`（坂の絵つき）と `bushes`・`flowers`。`bushes`・`flowers` は、検証用のフォルダの pak128 には無い（`makeobj list` で出る `ground_obj` は `cactus…` だけ）
- exe: 検証用のフォルダの `sim-WinGDI64-OTRPv64.exe`（版の文字列は OTRP v64.1、2026-12-12 の日付のファイル）
- `origin/OTRP-KUTAv6`（c0e87f65a、v64.2）の `simtool.cc` の `tool_plant_groundobj_t::work` は、名前が見つからないときの道筋で落ちる。`groundobj_t::find_groundobj` が NULL を返しても、`desc->get_phases()`（坂）と `desc->get_price()`（平ら）を、`if(desc && …)` の前で読む。`init` が確かめるのは引数の長さと先頭の 0/1 だけで、名前は確かめない
- 確かめ直した結果: 同じ exe で、名前 `100cactus000_0` は平らなマスに植えられて落ちなかった。`100bushes`（この pak には無い名前）は落ちた。落ちるのは、名前が見つからないとき。不具合を起票するかは、進捗管理が決める。決まりは [script-api.md](../reference/script-api.md) の 13 章

## 推測・未確認事項

- 護岸の仕組み（`ground_obj` か、坂を上る向きの `way` か）は、ゲームでは試していない
- 線路脇の柵を架線と同じマスに置けるかは、試していない

## 結果どうしたか

作る物は #1329・#1330・#1331・#1332。同じ場面を使う。
