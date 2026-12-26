# 調査/作業ログ: 山あいの温泉街の場面を v1.17 の物で作り直す

## 目的 / 発端

[#1492](https://github.com/128na/simutrans-addon-dev/issues/1492) の進め方の 4。[#1493 の場面](2026-12-26_ami-scenery-mountain-resort.md)（AMI v1.16 の物だけ）を、v1.17 で足した物で作り直し、同じ場所・同じ大きさで撮り直す。

## 分かったこと（事実）

### 置き換えた物

場面は [`mountain_resort_sample.nut`](../../addons/ami/ingame/mountain_resort_sample.nut)（座標は先頭の注記）。地形・原点は #1493 と同じ。

| 所 | #1493 | 今 |
|---|---|---|
| 温泉街の建物 | pak128 の都市の建物 | AMI の旅館 4 種、足湯、源泉のやぐら、湯口 |
| 南の通り | 車道 | 敷石の歩く通り |
| 橋 | 平らな高架の道路 | 朱の反り橋と木の小橋 |
| 街灯 | 洋風の歩道の街灯 | 行灯と石灯籠 |
| 川沿い | 何も無い | 手前は石の欄干と行灯、向こう岸は丸太の柵（橋の口は空ける） |
| 参道と境内 | 五重塔と pak128 の建物 | 朱の鳥居、社殿、手水舎 |
| 鉄道 | 架線なし | 駅と待避線は門型、単線の本線は片持ちの柱（単線の門型は梁の先が宙で終わる） |
| つづら折りの手前 | 2 車線の道 | 一方通行 2 本にして料金所（上りは逆向きの版） |
| 坂の川 | `river_10` | pak128 の `river_0a`（段の滝が出る） |
| 農場 | 穀物の農場（サイロと畑） | 民家と木立 |
| 停留所（バス） | `small_classic_bus_stop` | 木の待合所 |

町と里に残した pak128 の家は `RES_10_09` だけ。温暖と降雪の敷設は返り値の先頭が `ok`。

橋の口に行灯の街灯を置くと、隣の欄干とつながって端の太い柱が消える。先に別の灯を置いてから Ctrl の建設で置き換えると柱が残る（台本の注記）。

### 画面

全体の 4 枚は等倍の画面（3456×1944）を 0.46 倍に縮めた物、寄りは 2 倍、`town_*` は等倍の切り出し。昼と雪の 6 枚の番号は、画像の下の凡例と対応する。

![昼の全体](2026-12-27_ami-mountain-resort-v117/a_all_day.png)

![雪の全体](2026-12-27_ami-mountain-resort-v117/b_all_snow.png)

![夜の全体](2026-12-27_ami-mountain-resort-v117/all_night.png)

![雪の夜の全体](2026-12-27_ami-mountain-resort-v117/all_nightsnow.png)

![温泉街の等倍・昼](2026-12-27_ami-mountain-resort-v117/town_day.png)

![温泉街の等倍・雪](2026-12-27_ami-mountain-resort-v117/town_snow.png)

![温泉街の等倍・夜](2026-12-27_ami-mountain-resort-v117/town_night.png)

![温泉街の等倍・雪の夜](2026-12-27_ami-mountain-resort-v117/town_nightsnow.png)

![温泉街の雪の寄り](2026-12-27_ami-mountain-resort-v117/c_onsen_snow.png)

![参道と境内の寄り](2026-12-27_ami-mountain-resort-v117/c_shrine_day.png)

![つづら折りと山の宿の雪の寄り](2026-12-27_ami-mountain-resort-v117/c_hairpin_snow.png)

![山の斜面の川の雪の寄り](2026-12-27_ami-mountain-resort-v117/c_slope_snow.png)

### 見えた欠点（直していない）

- 線だけの架線の分岐（待避線の両端 (1,8)・(8,8)）で、線路の無い向きにも線が出る（[#1565](https://github.com/128na/simutrans-addon-dev/issues/1565)）
- ベンチ・石の欄干・丸太の柵・行灯の笠には雪が載らない（ベンチと欄干は季節の絵が無い）
- 雪では pak128 の川が x=-3 で凍った川から流れる川へ急に変わる
- 建物を置いた崖のマスは、壁が石積みでなく茶色い壁や柵になる
- 道路用の温泉街の橋では、歩行者や自転車が欄干の外や橋の下の川の上に見える（使い捨ての区画で撮った。[#1564](https://github.com/128na/simutrans-addon-dev/issues/1564)）

## 推測・未確認事項

- 道路用の橋の歩行者の欠点は、場面の車の橋 x=11 でも起きるはずだが、場面の中では歩行者を撮っていない

## 確かめに使ったコマンド

アドオンのフォルダ（`addons/ami`）で、`python -X utf8 pack/build.py` の後に次を流した。降雪は `SNOW=1`（撮る場所の x に 512 を足す）。夜は起動時に `DAYNIGHT_LEVEL=4`。

```bash
GAME_DIR=<検証用のフォルダ> PORT=47300 GAME_ARGS="-screensize 3456x1944" NUT=ingame/mountain_resort_sample.nut bash -o igncr ingame/game.sh
PORT=47300 SNOW=1 NUT=ingame/mountain_resort_sample.nut bash -o igncr ingame/game.sh RUN
PORT=47300 OUT=work/x ZOOM=3 SPOTS="all:211:201" bash -o igncr ingame/game.sh CAPTURE
PORT=47300 bash -o igncr ingame/game.sh STOP
```

## 結果どうしたか

台本を作り直し、画像をこの記録に残した。物の絵と dat は変えていない。
