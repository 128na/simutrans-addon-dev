# AMI の見た目だけの変電設備の本番（#1523）

## 目的 / 発端

[#1523](https://github.com/128na/simutrans-addon-dev/issues/1523) の 3 つの PR の 3 つ目。電気をつながない飾りの変電設備を 2 つ（1×1・2×2）足した。案は[見本の記録](2026-12-26_ami-power-lines-ideas.md)、範囲と値は [ADR 0055](../adr/0055-ami-include-power-lines.md)、作りは [power.md](../../addons/ami/docs/objects/power.md)。前の 2 つは[地上の線](2026-12-27_ami-power-lines.md)と[橋・地下](2026-12-27_ami-power-bridge-tunnel.md)。

## 分かったこと（事実）

OTRPv64・pak128・`flat_1024_left_3` で確かめた。

- 4 向きの両方と、送電線の端の隣・道路・pak128 の建物・AMI の旅館と木立との並び、坂のマスを、温暖側と降雪側に敷き、見本の返り値は `ok`
- 建設費は 1×1 が 400 cr、2×2 が 1600 cr。本体は dat の `cost`（どちらも 40000）にマスの数を掛ける（`simtool.cc` の `tool_build_house_t`）ので、2×2 は値の 4 倍になる。見本の 160000 のままだと 6400 cr になったので直した
- 坂（1 段・2 段）には、本体が石の擁壁を付けて平らにして建てる
- 市内の建物（`RES_…`・`COM_…`）は、町が 1 つも無い地図では建たない。見本は町が無ければ離れた所に作る
- 読み込みの確認（`ingame/beta_check.sh`、`ami_power.pak` だけ）は 10 物で ok

## 見本から変えた所

形・寸法・色は見本のまま。仕上げだけを直した。

- 敷地の縁のコンクリートを 4 辺に付けた（見本は 2 辺）
- 窓・戸・盤の扉を画素の数で置き、同じ部品がどこでも同じ形になるようにした
- 制御の建物の北の面にも窓を 2 つ付けた（向きを変えたときに無地の壁が見え、夜も暗くなるため）
- 屋根と防火の壁のむらを弱め、灰色の面の色の段のまだらを取った
- 雪の面を、周りの雪と同じ明るさにした
- 母線から遮断器へ下ろす線を、母線のたるみの上の点につないだ
- 構内の灯の足元に光を足した
- マスの切り分けは、画面の列でなく、見えている点の座標で決めた

## ゲームの画面

![4 向き（昼。1×1 と 2×2 の向き 0・1）](2026-12-27_ami-power-substation/directions_a.png)

![4 向き（昼。2×2 の向き 2・3）](2026-12-27_ami-power-substation/directions_b.png)

![275kV の端の隣（昼。東と南から来る線）](2026-12-27_ami-power-substation/line_a.png)

![275kV の端の隣（昼。西から来る線と門の前の道路）](2026-12-27_ami-power-substation/line_b.png)

![1×1 と 66kV の鋼管柱](2026-12-27_ami-power-substation/small.png)

![町の並び（昼）](2026-12-27_ami-power-substation/town.png)

![坂のマス](2026-12-27_ami-power-substation/slope.png)

![雪](2026-12-27_ami-power-substation/snow.png)

![町の並び（雪）](2026-12-27_ami-power-substation/snow_town.png)

![夜](2026-12-27_ami-power-substation/night.png)

![町の並び（夜）](2026-12-27_ami-power-substation/night_town.png)

![雪の夜](2026-12-27_ami-power-substation/snow_night.png)

![3/4](2026-12-27_ami-power-substation/game_34.png)

![1/2](2026-12-27_ami-power-substation/game_half.png)

## 弱点

- 鉄構と、隣の端の鉄塔の間に電線は張られない。並べても線はそこで途切れる
- 2×2 の向き 1 は、鉄構 2 基が手前に重なって込み合う
- 夜は暗い。1×1 は建物が無いので、灯 1 本だけになる。灯が奥の角に立つ向きでは、足元の光が機器に隠れる
- 雪では、門の扉と柵の見分けが付きにくい

## 推測・未確認事項

- 500kV の線の登場の年 1973（東京電力の 500kV の運用）は、検索の要約で読んだだけで、原文は未確認
- 登場の年 1950 は推定。門形の鉄構の屋外変電所がいつから広まったかを検索したが、年の分かる資料は見つからなかった。遮断器の形（ガス遮断器を元にした横の筒）は、もっと新しい時代の物の可能性がある
- pak128 の変電所の道具は動かして比べていない。道具は建物でなく skin（`PowerSource`・`PowerDest`）を使うので変わらない、というのは本体のコードの読み
- 街に勝手に建たないこと（`chance=0`）もコードの読みで、町を育てて試してはいない
- 停留所の名前に入る名前、地図の回転、256、本家 125.0.1 は見ていない

## 確かめに使ったコマンド

```bash
# addons/ami で
python -X utf8 ../../tools/blender/render_parallel.py ami_power_substation_1x1 ami_power_substation_2x2
python -X utf8 blender/ami_dat.py
SHEET_PAK_SIZE=256 python -X utf8 blender/ami_dat.py
python -X utf8 pack/build.py
GAME_DIR=<検証用のフォルダ> PORT=47504 NUT=ingame/power_yard_sample.nut bash ingame/game.sh
SNOW=1 PORT=47504 NUT=ingame/power_yard_sample.nut bash ingame/game.sh RUN
PORT=47504 PAKS=dist/ami_power.pak GAME_DIR=<検証用のフォルダ> bash ingame/beta_check.sh
```

夜は、`DAYNIGHT_LEVEL=4` を付けて起動し直した。

## 結果どうしたか

[#1523](https://github.com/128na/simutrans-addon-dev/issues/1523) の 3 つ目の PR の中身にした。
