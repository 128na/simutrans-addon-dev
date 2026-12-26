# 調査/作業ログ: 山あいの温泉街を今ある物で作り、足りない物を洗い出す

## 目的 / 発端

[#1493](https://github.com/128na/simutrans-addon-dev/issues/1493)。v1.17 の題材「山あいの観光地」（[#1492](https://github.com/128na/simutrans-addon-dev/issues/1492)）。題材の順は[足りない物の多さの記録](2026-12-26_ami-v117-theme-gap.md)で決めた。

## 分かったこと（事実）

### 作った場面

AMI v1.16 と pak128 の物だけで、谷川と石積みの護岸・平らな橋・旅館の並ぶ通り・神社の参道・つづら折りの道・トンネルと鉄橋のある小さな駅・杉と紅葉の山を、OTRP v64 の `flat_1024_left_3.sve` に温暖と降雪で作った。場面は [`mountain_resort_sample.nut`](../../addons/ami/ingame/mountain_resort_sample.nut)（座標は先頭の注記）。絵は描いていない。温暖と降雪の両方で、列車とバスが走った。

番号は下の表と同じ。全体の画像は等倍の画面を 0.46 倍に縮めた。寄りは 2 倍の画面。

![昼の全体](2026-12-26_ami-scenery-mountain-resort/a_all_day.png)

![雪の全体](2026-12-26_ami-scenery-mountain-resort/b_all_snow.png)

![夜の全体](2026-12-26_ami-scenery-mountain-resort/all_night.png)

![雪の夜の全体](2026-12-26_ami-scenery-mountain-resort/all_nightsnow.png)

![温泉街の雪の寄り](2026-12-26_ami-scenery-mountain-resort/c_onsen_snow.png)

![参道と境内の寄り](2026-12-26_ami-scenery-mountain-resort/c_shrine_day.png)

![つづら折りと山の宿の雪の寄り](2026-12-26_ami-scenery-mountain-resort/c_hairpin_snow.png)

![山の斜面の川の雪の寄り](2026-12-26_ami-scenery-mountain-resort/c_slope_snow.png)

### 足りない物と選び

効果と手間は見積もり。11 の「今ある物との重なり」は、選びの後の確かめで `river_0a` の小さな滝が分かったので直した。選びはユーザー（2026-12-26、進捗管理の質問欄）。

| 番号 | 物 | 効果 | 手間 | 港・寺社への使い回し | 今ある物との重なり | 本体の仕組み | 選び |
|---|---|---|---|---|---|---|---|
| 1 | 鳥居 | 大 | 小〜中 | 寺社の主役 | 単独の物は無い | way-object か道路標識 | 作る [#1504](https://github.com/128na/simutrans-addon-dev/issues/1504) |
| 2 | 温泉街の橋（朱の欄干・木） | 大 | 小〜中 | 寺社の太鼓橋、港の小橋 | ほかの作者の朱塗りの橋が 1 つ（雪・灯なし） | 高架の道路（1 マス） | 作る [#1505](https://github.com/128na/simutrans-addon-dev/issues/1505) |
| 3 | 石灯籠・和風の街灯 | 中〜大（夜） | 小 | 寺社、港町の通り | 歩道の街灯は洋風 | way-object | 作る [#1506](https://github.com/128na/simutrans-addon-dev/issues/1506) |
| 4 | 雪と灯のある和風の旅館 | 大 | 大 | 門前町、港町の宿 | 無い | 名所の建物 1×1・1×2 | 作る [#1508](https://github.com/128na/simutrans-addon-dev/issues/1508) |
| 5 | 湯けむり・足湯・源泉のやぐら | 大 | 中 | 足湯は広場に | 無い | 名所の建物のアニメーション | 作る [#1509](https://github.com/128na/simutrans-addon-dev/issues/1509) |
| 6 | 社殿・手水舎 | 大 | 中 | 寺社の主役 | ほかの作者の大きい社（雪なし） | 名所の建物 | 作る [#1510](https://github.com/128na/simutrans-addon-dev/issues/1510) |
| 7 | 雪と灯のある町家・茶屋・土産物屋・共同浴場 | 大（雪） | 中〜大 | 門前町、港町 | ほかの作者の町家・銭湯（雪なし） | 名所の建物 | 今は作らない（次の候補） |
| 8 | 山道のガードレール・落石よけ | 中 | 小〜中 | 海沿いの道 | 無い | 道路の way-object | 作る [#1511](https://github.com/128na/simutrans-addon-dev/issues/1511) |
| 9 | 川沿いの石の欄干・柵 | 中 | 小 | 港の岸壁、境内 | 歩道の柵はある | way-object | 作る [#1507](https://github.com/128na/simutrans-addon-dev/issues/1507) |
| 10 | 高い杉・和風の松 | 中 | 中 | 寺社の森、海岸の松 | AMI の木立は雑木と常緑 | 名所の建物 | 今は作らない（次の候補） |
| 11 | 滝・岩場 | 中〜大 | 中 | 海辺の岩場 | `river_0a` の坂に小さな滝が出る | 坂の絵を持つ水路か地面の物 | 作る [#1512](https://github.com/128na/simutrans-addon-dev/issues/1512) |
| 12 | ロープウェイ | 中〜大 | 大 | 展望の山 | 無い | monorail の way と車両 | 作る [#1513](https://github.com/128na/simutrans-addon-dev/issues/1513) |
| 13 | 展望台 | 小〜中 | 中 | 弱い | 無い | 名所の建物 | 今は作らない（次の候補） |
| 14 | 歩行者の吊り橋 | 中 | 中〜大 | 弱い | ほかの作者の吊り橋の部品は鉄道の巨大な橋で使えない | 橋 | 作る [#1514](https://github.com/128na/simutrans-addon-dev/issues/1514) |

作らない案として出し、そのままにした物: 棚田・畑（効果が弱い）、寺の本堂と寺院一式（寺社の題材で扱う）。

ロープウェイへのユーザーの言葉（2026-12-26）:「ロープウェイは1タイルで複線になる機能使うとコンパクトにできるかも」（車両オフセット量の 1 マス複線、[#1103](https://github.com/128na/simutrans-addon-dev/issues/1103)。#1513 に書いた）。

今の範囲は「iss にある物」（[ADR 0015](../adr/0015-ami-scope-back-to-iss.md)）なので、作る物の多くは範囲の例外を足す決定が要る。

### 本体で作れるか

本体（`128na/simutrans` の `OTRP-KUTAv6`、`c0e87f65a`）のソースの読みと、ゲーム（OTRP v64）の試し。

| 物 | 読み | ゲームの試し |
|---|---|---|
| ロープウェイ | 専用の仕組みは無い。高架の monorail（懸垂式など）をゴンドラの絵の車両が走る形か、橋（`pillar_distance=0`）・送電線の流用。高さ固定の敷き方は `simtool.cc`・`bauer/wegbauer.cc`。橋の上がれる高さは `bauer/brueckenbauer.cc` で 2 段まで | 高さ固定の monorail で谷を渡し、車両が往復した（桁と門形の柱が太く、索道には見えない）。懸垂式の地上の版を高さ 0→12 に敷いて、車両が登った |
| 滝 | 地面の物（`ground_obj`。`obj/groundobj.cc`）か、坂に敷く水路の way の絵 | pak128 の川 3 種・運河・AMI の運河とも、1 段と 2 段の坂に敷けてつながる。`river_0a` は 2 段の坂の上端に小さな滝（落ちる水と岩）の絵が出る（東へ落ちる側だけ見た）。`river_10`・`river_30`・`canal_020` は坂の上端で水が切れ、AMI の運河は水門の絵になる。pak128 の地面の物は坂に植わらない（下） |
| 地面の物 | 坂用の絵の無い物（`get_phases()==2`）は、坂では断る（`simtool.cc` の `tool_plant_groundobj_t::work`） | pak128 の物は坂に植わらず、返り値は null でエラーも出ない |
| 鳥居 | 道路の way-object（`obj=way-object`。手前の絵は車両の上。1 マスに waytype ごと 1 つ。`obj/wayobj.cc`）か、道路標識の手前の絵（`obj/roadsign.cc`） | 今ある物に鳥居は無く、試していない |
| 湯けむり | 名所の建物は phase が 2 以上なら常に動く（`obj/gebaeude.cc`）。産業の煙は生産中だけ（`simfab.cc`） | 今ある物に湯けむりは無く、試していない |
| 斜面の建物 | 1 マスの建物はどの坂にも建ち、地面は坂の最高点の平らな基礎になる。2 マス以上は高さがそろう所だけ（`simworld.cc` の `square_is_free`、`bauer/hausbauer.cc`） | 1 マスは 1 段・2 段の坂に建ち、下に石積み風の土台が出る。2×2 の `MT_HOTEL_0` は坂で「No suitable ground!」 |

### 場面を作って分かった敷き方

- 溝（通りより 2 段低い川）の上の平らな橋は、高架の道路を 1 マス敷くと、床が通りの高さにそろう
- 木を 1 本ずつ植える道具は、木なしの分布の地図では「Trees disabled!」。森の道具を狙った範囲で使った
- この地図は雪線が 7 なので、温暖側も高さ 7 から上は一年中雪になる。降雪側の川底は高さ 6 で雪にならないため、場面の nut で気候を極地に変えた

### 題材の記録の判定の直し

[前の記録](2026-12-26_ami-v117-theme-gap.md)の「山あいの観光地」の表は、名前と作者だけで判断していた。ほかの作者の物をゲームに仮置きして絵を見た結果、次のように直す（画像は使用条件が分からないので入れていない）。

| 物 | 前の判定 | 直し |
|---|---|---|
| ほかの作者の建物全体 | 一部は「足りる」 | 雪の積もる絵を持つ建物は、見た物には 1 つも無い |
| 寺（`JPN_Zen_Temple1`・`JPN_Hydrangea_Temple`） | 足りる（雪あり） | 半分。雪は塀の外の地面だけ（`Zen`）か無し（`Hydrangea`）。夜の灯も無い。寺社の題材の表にも同じ物がある |
| 歩行者の吊り橋（`suspension_bridge_parts*`） | 半分 | 無い。線路の高架の巨大な吊り橋の部品で、人の渡る橋に見えない（`parts2`・`parts4` は平地で見ただけ、`_cable` は見ていない） |
| 土産物屋の町並み（`zk2_Machiya_com*`） | 半分（灯なし） | 半分。`com02` 以外の 2 階建て町家は灯がある。`com06`〜`08` はわら屋根の屋台で、町家ではない |
| 神社（`gobanboshi_oomiwajinja`） | 半分（灯あり） | 半分。夜の灯は見えなかった |
| 共同浴場（`JPN_Public_Bath1`） | 半分 | 半分。温泉街に合う銭湯で、灯もある。雪は無い |
| 表に無かった物 | — | `gobanboshi_syunurinohashi01`（朱塗りの道路の橋）が温泉街の川に合う。雪・灯は無い |
| 滝・岩壁 | 無い | 半分。pak128 の `river_0a` を 2 段の坂に敷くと小さな滝の絵が出る。大きな滝と岩壁は無い |

### 今ある物の崩れの候補（直していない）

座標は場面の原点からの相対。

| 所 | 見え方 |
|---|---|
| 川の坂 (-5,2)・(-7,2)・(-9,2) の付近 | pak128 の川と運河で、坂の上端に芝（雪）の帯が横切り、水が切れて見える（AMI の運河では出ない） |
| 河原 x=14、y=4 より南の西の壁 | 河原の建物を置いたマスの壁だけ、石積みでなく茶色い柵のような絵になる（土台の絵と見ているのは推測） |
| 歩道の街灯の足元 (-2..10,1) | 雪の昼に灰色のしみに見える（[都市の駅の記録](2026-12-26_ami-scenery-city-station.md)にも出た） |
| `COM_03_21` などの pak128 の都市の建物 | 雪でも屋根に雪が載らない |

## 推測・未確認事項

- ロープウェイの索や橋の流用（飾り）はゲームで試していない
- 鳥居・湯けむりの作り方はコードの読みだけで、試作していない
- `gobanboshi_hanyoustation-moku*` は、置き方を誤ってゲームを落としたので絵を見ていない

## 確かめに使ったコマンド

アドオンのフォルダ（`addons/ami`）で、`python -X utf8 pack/build.py` の後に次を流した。降雪は `SNOW=1`（撮る場所の x に 512 を足す）。夜は起動時に `DAYNIGHT_LEVEL=4`。

```bash
GAME_DIR=<検証用のフォルダ> PORT=47500 GAME_ARGS="-screensize 3456x1944" NUT=ingame/mountain_resort_sample.nut bash -o igncr ingame/game.sh
PORT=47500 SNOW=1 NUT=ingame/mountain_resort_sample.nut bash -o igncr ingame/game.sh RUN
PORT=47500 OUT=work/x ZOOM=3 SPOTS="all:211:201" bash -o igncr ingame/game.sh CAPTURE
PORT=47500 bash -o igncr ingame/game.sh STOP
```

ロープウェイと滝の試しは、同じ地図の平らな所に敷く使い捨ての nut で流した（リポジトリには入れていない）。

## 結果どうしたか

見本の場面（[`mountain_resort_sample.nut`](../../addons/ami/ingame/mountain_resort_sample.nut)）を入れ、本体の決まりを [way-addon.md](../reference/way-addon.md) と [script-api.md](../reference/script-api.md) に足した。作る物は #1504〜#1514。
