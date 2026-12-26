# AMI の高圧の送電線（地上の 5 種）の本番（#1523）

## 目的 / 発端

[#1523](https://github.com/128na/simutrans-addon-dev/issues/1523)。案は[見本の記録](2026-12-26_ami-power-lines-ideas.md)から選んだ。今回は 3 つの PR の 1 つ目で、地上の線 5 種と範囲の [ADR 0055](../adr/0055-ami-include-power-lines.md)。形・寸法・色は見本のまま、手元の描画の道で描き直した。作りは [power.md](../../addons/ami/docs/objects/power.md)。

## 分かったこと（事実）

OTRPv64・pak128・`flat_1024_left_3` で確かめた。

- 電気は届く: 地熱の発電所の隣の変電所から、66kV・pak128 の `Powerline`・500kV・275kV・鋼管柱を混ぜて 2 つの鶏舎の隣の変電所まで敷くと、3 つの情報窓の網の番号が同じになった。鶏舎に需要が無く、消費は 0MW のままだった
- 種類の違う線はつながる。敷き替えは、道具では `topspeed` の大きい方が残り（ctrl で上書き。コードの読み）、スクリプトの `build_way` は `straight=true` なら関係なく置き換える。pak128 の `Powerline` は `topspeed` 999
- `topspeed` を電圧そのもの（66〜500）にすると、AMI の 66kV が本体の「既定の送電線」になり、送電線の橋の区間や橋を外した跡が 66kV になる（`bauer/wegbauer.cc` の `weg_search` の読み。レビューで分かった）。1000 + 電圧にした。ゲームで確かめた値のうち網と維持費は、この直しの前の値で敷いた
- 維持費は 1 マスごとに dat の値の 2 倍が月の支出になった（この保存データの月の長さのため）。建設費は dat の値
- 直した 2 点: 500kV の 2 段の上り坂の地線がマスの上端を超えて切れた（その 2 枚だけ 8px 下げて描き、位置合わせで戻す）。66kV の T 字・十字のがいしが白い塊に見えた（太さ 2px → 1px）
- 読み込みの確認（`ingame/beta_check.sh`）は 518 物で ok。送電線は way ではないので、敷けて電線があることだけを見る

## ゲームの画面

![交わり（昼）](2026-12-27_ami-power-lines/game_cross.png)

![交わり（雪）](2026-12-27_ami-power-lines/game_snow_cross.png)

![曲がり・T 字・十字・斜め（昼）](2026-12-27_ami-power-lines/game_shape.png)

![曲がり・T 字・十字・斜め（雪）](2026-12-27_ami-power-lines/game_snow_shape.png)

![坂](2026-12-27_ami-power-lines/game_slope.png)

![斜め](2026-12-27_ami-power-lines/game_diag.png)

![夜](2026-12-27_ami-power-lines/game_night_shape.png)

![雪の夜](2026-12-27_ami-power-lines/game_snow_night_shape.png)

![3/4](2026-12-27_ami-power-lines/game_34.png)

![1/2（夜）](2026-12-27_ami-power-lines/game_half_night.png)

![高架の線路と交わる所（2 倍。上は昼、下は雪）](2026-12-27_ami-power-lines/elevated_2x.png)

![アイコン（2 倍）](2026-12-27_ami-power-lines/icons_2x.png)

![道具の窓（特別建築物）](2026-12-27_ami-power-lines/toolbar.png)

## 弱点

- 画面で縦になる斜め（北東・南西）は 3 段の電線が同じ列に重なる
- 500kV は背が高く、奥の数マスに線が重なる
- 種類の違う線の十字は、片方の種類の絵になり、もう片方の線が宙で切れて見える
- 坂の道をまたぐマスは、鉄塔が道の中に立つ（コードの読み）
- 高架と交わる所では、手前の高架が奥のマスの下の段の電線を隠して切れて見える。高架の下に鉄塔のマスがあると、鉄塔が高架を突き抜けて見える
- 275kV・500kV のアイコンは鉄塔の上が切れる

## 推測・未確認事項

- 登場の年のうち鋼管柱の 1970 は出どころが無い
- 高架の描く順は本体の決まりと推測（コードは読んでいない）
- 電力の消費、電線の下を走る車両、地図の回転、256、本家 125.0.1 は見ていない

## 結果どうしたか

地上の 5 種を [#1523](https://github.com/128na/simutrans-addon-dev/issues/1523) の 1 つ目の PR にした。橋・地下・変電設備は後の PR で作る。

## 確かめに使ったコマンド

```bash
# addons/ami で
python -X utf8 ../../tools/blender/render_parallel.py ami_power_66 ami_power_66p ami_power_275 ami_power_500 ami_power_500r
python -X utf8 pack/build.py
GAME_DIR=<検証用のフォルダ> PORT=47500 NUT=ingame/power_sample.nut bash ingame/game.sh
```
