# 調査/作業ログ: v1.16 のコンセプトの場面「都市の駅」を本番の物で作る

## 目的 / 発端

[#1446](https://github.com/128na/simutrans-addon-dev/issues/1446)。[都市の駅の洗い出しの場面](2026-12-26_ami-scenery-city-station.md)を、v1.16 で入った物に置き替えて、全部を同時に入れても置けて走れるかを確かめ、組み合わせたときだけ出る欠点を探す。v1.10 の場面は [2026-12-25_ami-concept-scenery.md](2026-12-25_ami-concept-scenery.md)。

## 分かったこと（事実）

### 作った場面

AMI と pak128 の物だけで、OTRP v64 の `flat_1024_left_3.sve` に温暖と降雪で作った。絵は描いていない。場面は [`station_city_sample.nut`](../../addons/ami/ingame/station_city_sample.nut)（座標と撮る所は先頭の注記）。

| 場所 | 使った物 |
|---|---|
| 高架の 3 面 6 線 | 都市型の上屋（#1451）、ホームの階段・エスカレーター（#1452） |
| 駅の正面と奥 | 駅ビル 3 種と駅の建物（#1455・#1467）。駅の建物と 96 マスのホームで 1 つの駅（113 マス） |
| ロータリー | 乗り場の屋根と標柱（#1454）、送迎の駐車場（#1457）、タクシー待機の置き物 |
| 駅前の広場 | 広場の小物（#1456）、草花と低木（#1461）、歩道の草花の帯（#1463） |
| 歩行者のデッキ | デッキの灯とエレベーター棟（ガラス・壁の 2 種。#1453） |
| 車道 | 歩道の舗装（#1477）、6 車線の交差点の表示 |
| 町外れの公園 | 木立（#1462）、草花と低木、広場の小物、れんがの園路 |

pak128 の道路車両にタクシーは無いので、タクシーは駐車場の置き物にし、タクシーのりばにはバスが止まる。

![夏の全体](2026-12-26_ami-concept-city-station/all_summer.jpg)

![雪の全体](2026-12-26_ami-concept-city-station/all_snow.jpg)

![夏の夜の全体](2026-12-26_ami-concept-city-station/all_night.jpg)

![駅の正面とホーム（2 倍）](2026-12-26_ami-concept-city-station/station_front.jpg)

![ロータリーと乗り場（2 倍）](2026-12-26_ami-concept-city-station/rotary.jpg)

![デッキとエレベーター棟（2 倍）](2026-12-26_ami-concept-city-station/deck.jpg)

![公園の夏と雪（2 倍）](2026-12-26_ami-concept-city-station/park.jpg)

### ゲームで確かめたこと

- 温暖・降雪・夜のどの敷き直しも、敷き方の結果が `ok` で、置けなかった物の報告は無かった。`build_wayobj` は載らなくても null を返すことがあるので、帯と街灯は撮った画面で見えた所までを確かめた
- 6 編成の列車（12 両）とバス 5 台が走り出した。撮った画面では、バスはロータリー・幹線道路・高架をくぐる道を動いていた
- 町の建物は、建てた後に 150 秒ほど待ってから撮った

### 組み合わせて出た欠点

番号は画像の番号。絵はどれも直していない。「扱い・案」の起票はしていない。

![欠点の寄り](2026-12-26_ami-concept-city-station/defects.jpg)

| 番号 | 気候 | 見え方 | 扱い・案 |
|---|---|---|---|
| 1 | 雪 | 生け垣・街路樹・中央分離帯の緑は雪を被らない。隣の植え込み・公園の木は白く、差が目立つ | 今の決まりのまま（way-object に季節の絵は無い。[roadside.md](../../addons/ami/docs/objects/roadside.md)） |
| 2 | 雪 | 歩道の草花の帯は、雪でも花が咲いたままで、雪の植え込みの横では浮いて見える。「季節や雪で絵は変わりません」は [player-guide](../../addons/ami/docs/player-guide.md) の書き方どおり | 今の決まりのまま（way-object の制約） |
| 3 | 雪 | デッキの床と地面がほぼ同じ白で、段は柵と柱でしか分からない | 高架の歩道の雪に縁か影の色を足す |
| 4 | 雪の昼 | 歩道の灯の足元の光が灰色のしみに見える（中央分離帯の灯は[既知の制約](../../addons/ami/docs/v1-known-limitations.md)） | 昼は光の部分を出さないか、雪の色に寄せる |
| 5 | 雪 | pak128 の町の建物に雪が無い（AMI の外の物） | AMI では直さない |
| 6 | 雪 | 高架下の駐輪場の床が茶のままで、雪の地面との境が固い | 床の雪の絵を足す |
| 7 | 両方 | ロータリーの角の外側に、縁石の線が道から離れて残る | 曲がりの縁石の線を路面に合わせる |
| 8 | 両方 | 舗装の中に、道と平行の細い明るい線が出る | 面の舗装に使う縁石の無い歩道を足す |
| 9 | 両方 | 灯のあるマスの隣に草花の帯を敷くと、灯の柱が 2 本から 1 本になる。欠点ではなく説明書どおりの動き（[player-guide](../../addons/ami/docs/player-guide.md) の歩道の街灯、[roadside.md](../../addons/ami/docs/objects/roadside.md) の「歩道の街灯の作り」） | 直さない |
| 10 | 両方 | 停留所の隣の歩道のマスに草花の帯があると、停留所の標柱と屋根が帯に重なって見える | [player-guide](../../addons/ami/docs/player-guide.md) に「隣には敷かない」と書いた。この場面の帯は停留所の隣に敷いたままにしている |

洗い出しの場面で挙げた階段の側面の岩肌と角の黒い三角は、今の場面の撮った画面では見えなかった。階段は 1 つの位置を (16,10) から (17,10) へ移したが向きは同じで、見えない理由は確かめていない（引いた: `addons/ami/ingame/station_city_sample.nut:200`）。

## 推測・未確認事項

- 8 の理由は調べていない（引いた: `addons/ami/ingame/station_city_sample.nut:67`）
- 街の自家用車の走りは見ていない
- 地図を回した向きは撮っていない

## 確かめに使ったコマンド

アドオンのフォルダで、`python -X utf8 pack/build.py` の後に次を流した（降雪は `SNOW=1`、夜は `DAYNIGHT_LEVEL=4`。撮る所の座標は nut の先頭の注記）。

```bash
GAME_DIR=<検証用のフォルダ> PORT=47200 GAME_ARGS="-screensize 2400x1400" NUT=ingame/station_city_sample.nut bash -o igncr ingame/game.sh
PORT=47200 OUT=work/x ZOOM=3 SPOTS="all:210:210" bash -o igncr ingame/game.sh CAPTURE
PORT=47200 OUT=work/x ZOOM=0 SPOTS="rotary:209:210 deck:218:213 park:189:231" bash -o igncr ingame/game.sh CAPTURE
PORT=47200 bash -o igncr ingame/game.sh STOP
```

## 結果どうしたか

見本の場面を v1.16 の物に置き替えた（絵・名前・値段・大きさは変えていない）。10 は [player-guide](../../addons/ami/docs/player-guide.md) の草花の帯の所に 1 行足した。
