# AMI の信号機の止まる動き・夜・坂・橋の上をゲームで確かめた（#891）

## 目的 / 発端

[#891](https://github.com/128na/simutrans-addon-dev/issues/891)。[#824](https://github.com/128na/simutrans-addon-dev/issues/824) の信号機で確かめていなかった、車が信号で止まり青で動くか・夜の見た目・坂と橋の上の見た目を確かめる。環境は `addon_check` の v64 の exe と `flat_1024_left_3.sve`（左側通行）。

## 分かったこと（事実）

### 止まる・動く

- 十字路（`ingame/traffic_light_drive.nut`。南北と東西の道に車を 1 台ずつ往復。車は `Pegaso_6038_Urban` 52km/h）を約 200,000 ticks（3091 回の読み取り）記録した（`ingame/traffic_light_drive.py`。生の記録は `2026-12-20_ami-traffic-light-ingame/drive.tsv`）。
- 交差点へ進んだのは南北 5 回・東西 6 回で、直前と直後の信号はどれもその向きの青（南北は状態 0、東西は状態 1）。
- その 11 回はどれも、青でないあいだに交差点の 1 つ手前のタイルで待ってから、青で進んだ。待っているあいだの `get_speed()` は 1km/h（`drive.tsv`）で、0 にはならない。

### 坂・橋の上（昼）

- `ingame/traffic_light_slope_sample.nut`: 1 段と 2 段の丘の 4 方向の坂 8 タイルと、東西・南北の橋の両端と中ほど（高さ 2）の 6 タイルに置けた。
- 坂のタイルと橋の端の坂では、2 本の柱の一方が坂の段ぶん浮き、もう一方が沈んで下が路面に切られる（画面の画素で、1 段の坂で 16px、2 段で 32px）。
- pak128 標準の `traffic_light` も同じ坂で同じ位置に出る（`2026-12-20_ami-traffic-light-ingame/problems.png` の上の段）。本体の `obj/roadsign.cc` の `calc_image` は、坂の段ぶんの高さを前の絵か奥の絵の片方に足す。
- 橋の中ほどは 2 本の柱とも路面の縁に立った。

### 夜（`DAYNIGHT_LEVEL=4`）

- 直線・十字・角 4 通り・T 字 4 通りと坂・橋で撮った。灯の画素は周りと同じように暗くなり、光らない（赤は昼 (248,64,64)、夜 (72,20,24)）。信号機の絵が本体の夜に光る色（特殊色）を使っていないため（`tools/blender/sheetlib/trafficlight3d.py` の `_LENS` はふつうの色）。

### 灯を光る色に直した後（同日）

- 信号機のシートを 128・256 で描き直した。128 の直す前との差は点いた灯の画素とその縁（アイコン・カーソルは灯の画素）だけで、特殊色は 128・256 とも入った。アイコン・カーソルは `icons.py` が特殊色を 1 ずらすので光らない。
- 直す前と後の pak で、十字路の 4 状態を昼と夜に撮った（[等倍](2026-12-20_ami-traffic-light-ingame/lamps-1x.png)・[4 倍](2026-12-20_ami-traffic-light-ingame/lamps-4x.png)）。夜は後の点いた灯だけが明るいまま（撮った画素は赤 (248,32,24)・黄 (248,252,80)・緑 (0,220,0)）で、昼と夜で同じ値だった。消えた灯・箱・柱は暗い。

## 推測・未確認事項

- 坂の浮き沈みが本体の決めた足し方のどの部分から来るかは、ソースを読んだ範囲の見立てで、本体を直して確かめてはいない。
- 右側通行の地図、256px の pak では撮っていない。雪の地面では撮っていない（信号機に雪の絵は無い）。

## 確かめに使ったコマンド

アドオンのフォルダ（`addons/ami`）で、`python -X utf8 pack/build.py` で pak を作った後。

```bash
GAME_DIR=<検証用のフォルダ> PORT=47300 NUT=ingame/traffic_light_drive.nut bash -o igncr ingame/game.sh
python -X utf8 ingame/traffic_light_drive.py --port 47300 --cross 70,50 --ns 1 --ew 2 --seconds 200 --out <記録の .tsv>
DAYNIGHT_LEVEL=4 GAME_DIR=<検証用のフォルダ> PORT=47300 NUT=ingame/traffic_light_slope_sample.nut bash -o igncr ingame/game.sh
```

`--ns`・`--ew` は、敷いた後の返り値の編成の番号。上の記録は、判定の式（待ちとみなす速さ）を直す前の道具で取り、同じ記録を直した式で数え直した。

## 結果どうしたか

- 本体の決まりを `docs/reference/way-addon.md` の 13 章に、信号機の今の状態を `addons/ami/docs/objects/roadside.md` に書いた。
- 夜の灯は、ユーザーの判断（2026-12-20「光る色にする」）で、点いている灯を本体の特殊色（赤・黄・緑）にした（`trafficlight3d.py` の `_GLOW`、`roadsign3d.py` の `_render_special_mask`）。上の「夜」の節は直す前の測定。
- 坂は「文書に書くだけ」（同日のユーザーの判断）。`addons/ami/docs/v1-known-limitations.md` と配布の readme に書いた。
