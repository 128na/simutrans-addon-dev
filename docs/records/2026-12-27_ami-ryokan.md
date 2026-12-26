# AMI の和風の旅館の本番（#1508）

## 目的 / 発端

[#1508](https://github.com/128na/simutrans-addon-dev/issues/1508)。[案の記録](2026-12-26_ami-ryokan-ideas.md)の 4 案（A・B・D は 1×1、C は 1×2）を進捗管理が選んだので、手元の設定で描き直して本番にした。

## 分かったこと（事実）

- 高さ・壁の位置・屋根と壁の色は案のままで、次を直した。
  - A の 2 階の窓は、手すりを 0.56 から 0.50 に下げ、障子の下端も下げて広く見せた
  - 手すりの下端のぎざぎざは、瓦の筋に載るのが原因だった。壁ぎわに平らな雨押さえを入れた
  - 敷地の角に透ける画素は、地面を敷地の外まで描いて菱形で切る形にしてなくした（32 枚すべて 0）
  - B の裏は、2・3 階の窓に小さい手すりと戸袋、1 階に縦格子の窓を付けた
  - 玄関ののれんは奥の戸で桁に隠れていたので、車寄せの桁に移した
- ゲーム（OTRP v64・pak128・`flat_1024_left_3.sve`）で、昼・雪・夜・雪の夜、4 向き、通りの両側に混ぜた並び、木造の駅舎の隣、1 段・2 段の坂の 1 マス、庭つきの 2 マスの同じ坂に建てた。どれも建った。見本は `addons/ami/ingame/ryokan_sample.nut`
- 町がある地図で旅館の隣に停留所を置くと、名前に旅館の名前が入る（「松橋 庭のある旅館前 停」）。町が無い地図では「land stop 1 停」になる（本体の `simhalt.cc` の `create_name` は、町が無いと名所を見ない）

![通りの両側（昼・雪・夜・雪の夜）](2026-12-27_ami-ryokan/game_street.png)

![縦の通り・駅舎の隣・坂](2026-12-27_ami-ryokan/game_places.png)

![木造の駅舎と並べた合成（ゲームの画面ではない。夏・雪）](2026-12-27_ami-ryokan/beside.png)

## 推測・未確認事項

- 256px の絵は描いていない（dat だけ置いた）
- pak128 の町の建物の隣、高架の下や上との重なりは撮っていない

## 確かめに使ったコマンド

`addons/ami/` で流した。

```bash
python -X utf8 ../../tools/blender/render_parallel.py ami_ryokan_2f ami_ryokan_3f ami_ryokan_garden ami_ryokan_copper
python -X utf8 pack/build.py
GAME_DIR=<検証用のフォルダ> PORT=47500 NUT=ingame/ryokan_sample.nut EXTRA_TEXTS=release/text/ja_ami.tab bash ingame/game.sh
```

## 結果どうしたか

[#1508](https://github.com/128na/simutrans-addon-dev/issues/1508) の PR に入れた。
