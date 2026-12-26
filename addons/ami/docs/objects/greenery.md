# 草花の植え込み・低木の寄せ植え・木立の作り（#1461・#1462）

公園や広場に建てる 1 マスの名所の建物。範囲は [ADR 0049](../../../../docs/adr/0049-ami-include-park-greenery.md)。

| 名前 | 中身 |
|---|---|
| `ami_flowerbed_mix_pink`・`_yellow` | 野の花の混植（丈の違う草と花） |
| `ami_flowerbed_block_pink`・`_yellow` | 花の色がまだらに寄る |
| `ami_flowerbed_tall_pink`・`_yellow` | 丈の高い穂の花 |
| `ami_shrubbery_azalea` | つつじの大刈込 |
| `ami_shrubbery_grass` | 丸刈りと下草 |

- dat は `blender/ami_dat.py` の `greenery_dat_text`。シートの列が向き（0〜3。絵の版の違い）、行が季節
- 絵は `tools/blender/sheetlib/greenery.py`。部品は[河原の建物](riverbed.md)と同じ物を使う。ただし足元の板は升の菱形より内へ引っ込めない（引っ込めると、敷石の上で下の芝が直線の縁で見えるため）。株や花の位置は季節で動かさない
- ゲーム内の見本は `ingame/greenery_sample.nut`。隣り合う升に違う向きを置く

## 木立（#1462）

| 名前 | 中身 |
|---|---|
| `ami_grove_bright` | 雑木林。落葉樹（コナラ・クヌギ・カエデ）と下草 |
| `ami_grove_deep` | 常緑（カシ・クスノキ）の混じる濃い木立。落葉樹が混じって季節が分かる |
| `ami_grove_open` | 幹の見える疎らな木立（ケヤキふうなど）と芝・下草 |

- 絵は `tools/blender/sheetlib/grove.py`（足元の板・雪の板などは `greenery.py` の部品）。幹と葉の色はファイルの先頭の表にまとめた
- 落葉樹の樹冠は大きさの違う塊に分けて左右を非対称にする（カシ・クスノキは 1 つの樹冠）。丸い玉を細い幹に刺した形にすると、3×3 で点の格子に見える（ゲームの画面で確かめた。2026-12-26）
- 冬の落葉樹は、幹と枝を灰色寄りの暗い色にする。白茶けた明るい色は芝の上で枯死木に、赤みの強い茶と枯れ葉の多い形は晩秋に見えた（同じ画面）
- 木は高いので、手前の升に建てると奥の道路や建物が隠れる
- 主な使いどころは郊外の広い公園（2026-12-26、ユーザー）。3 物を混ぜ、外周を常緑の混じる木立、内側を雑木林と疎らな木立にして、歩道と開けた芝を通す。1 物だけを 8×8 で並べると、升ごとの木の位置が似ていて斜めの列が読める。混ぜて敷くと目立ちにくい（同じ画面。[8×8 のくり返し](../1462_grove/repeat.jpg)）。駅前には草花・低木・街路樹を勧める

![郊外の広い公園（夏）](../1462_grove/park_summer.jpg)

画面: [公園の秋](../1462_grove/park_autumn.jpg)・[冬](../1462_grove/park_winter.jpg)・[雪](../1462_grove/park_snow.jpg)・[夜](../1462_grove/park_night.jpg)、[単独と 3×3 の 5 季節](../1462_grove/seasons.jpg)、[駅前広場・道路と建物の隣・植え込みの隣](../1462_grove/neighbors.jpg)。見本からの直しの前後（[冬](../1462_grove/fix_winter.jpg)・[秋](../1462_grove/fix_autumn.jpg)）。

## 季節の絵の並び

`backimage[<向き>][0][0][0][0][<季節>]` の季節は 0=夏・1=秋・2=冬・3=春・4=雪（本体の `obj/gebaeude.cc` の `effective_season`）。月の割り当ては `simworld.cc` の `month_to_season`（12〜3 月が冬、4〜5 月が春、6〜9 月が夏、10〜11 月が秋）。雪線より上と北極の気候では、月に関わらず雪の絵になる。夏に雪線のすぐ下の升は、秋か春の絵になる（同じ関数）。

![駅前広場の夏と雪](../1461_greenery/city_summer_snow.jpg)

![駅前広場の春・秋・冬](../1461_greenery/city_spring_autumn_winter.jpg)

![草花の 5 季節](../1461_greenery/seasons_flowerbeds.jpg)

![つつじと丸刈りの 5 季節](../1461_greenery/seasons_others.jpg)
