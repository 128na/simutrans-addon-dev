# 草花の植え込みと低木の寄せ植えの作り（#1461）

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

## 季節の絵の並び

`backimage[<向き>][0][0][0][0][<季節>]` の季節は 0=夏・1=秋・2=冬・3=春・4=雪（本体の `obj/gebaeude.cc` の `effective_season`）。月の割り当ては `simworld.cc` の `month_to_season`（12〜3 月が冬、4〜5 月が春、6〜9 月が夏、10〜11 月が秋）。雪線より上と北極の気候では、月に関わらず雪の絵になる。夏に雪線のすぐ下の升は、秋か春の絵になる（同じ関数）。

![駅前広場の夏と雪](../1461_greenery/city_summer_snow.jpg)

![駅前広場の春・秋・冬](../1461_greenery/city_spring_autumn_winter.jpg)

![草花の 5 季節](../1461_greenery/seasons_flowerbeds.jpg)

![つつじと丸刈りの 5 季節](../1461_greenery/seasons_others.jpg)
