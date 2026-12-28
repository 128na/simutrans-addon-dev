# 作業ログ: wa の精細化のラウンド 1

（2026-12-28）

## 目的 / 発端

issue [#1737](https://github.com/128na/simutrans-addon-dev/issues/1737)「ami: 木・瓦・漆喰・石の質感を上げる（旅館・寺社・町家）」。ユーザーの言葉（2026-12-28）: 「旅館のような木材・天然素材の建物はもう少し素材の質感を出せるようにしたいかな。」

代表は `ami_ryokan_3f`・`ami_temple_hall` と、町家の板壁（`ami_machiya_board`。進捗管理が足した）。形・寸法・名前・価格・灯りの位置は変えない。

土台の確かめ: 何も指定しない版（`0null`）で描いた `ami_ryokan_3f`・`ami_temple_hall`・`ami_machiya_board` は、`src/` と画素まで一致した（アイコン・カーソルのセルを除く）。

## 意味の木

```
和の建物の素材
├─ 木 ─┬─ 柱・梁・桁・手すり ── 1 本ごとの色 / 長手のむら / 根元の濡れ・日焼け
│      └─ 板壁・縁の床板 ── 板の幅と境
├─ 瓦 ─┬─ 1 枚ごとの濃淡
│      ├─ 葺き足（横の段）
│      └─ 棟の下と軒先
├─ 漆喰 ── 雨だれ・腰の汚れ
├─ 石 ── 目地・欠け・苔
├─ 外した: 檜皮・銅板の層（代表の 2 物に無い。#1732 で社殿に当てるときに見る）
└─ 外した: 障子の紙（灯りの位置は変えない決まりで、紙が 3〜5px と小さい）
```

`docs/reference/refine-picks.md` に木造の建物の行は無かった。

## 観点と案

9 観点 × 各 2 案。案の中身は下の自動の表。分け方は、和の建物の材質を別名（`wd_…`）で作り、駅舎・上屋・社殿の材質は書き換えない（進捗管理が承認）。

## 案ごとの評価

| 観点 | 案 | 名前 | 良い所 | 悪い所（欠陥・くどさ・そろい） |
|---|---|---|---|---|
| wood | 1 | 明るさと赤みが 1 本ずつ少し違う | どの柱・桁も少しずつ違い、縞にならずに木の組み物に見える | — |
| wood | 2 | 何本かだけ灰色に枯れた木と赤黒い木 | — | 枯れた灰色の材が、等倍で汚れに見えやすい |
| along | 1 | 緩いむら | 規則が無く、ほかの木の観点と重ねてもうるさくない | — |
| along | 2 | 両端が暗く中ほどが明るい | — | 手すりの 1 本ごとに同じ明暗がくり返す |
| plank | 1 | 幅の違う板と暗い境 | 町家の横の壁が、等倍で縦の板張りと分かる | — |
| plank | 2 | 境の脇の明るい角と板の途中の継ぎ目 | — | 継ぎ目が横に並んで帯に見えやすい |
| age | 2 | 部材ごとに高さの違う濡れと、手すり・桁の退色 | 根元が自然に暗く、色はこげ茶のまま | — |
| age | 1 | そろった濡れの帯と壁の上の退色 | — | 日なたの板壁の上が白っぽくかすむ |
| tile | 1 | 全部の瓦に小さい濃淡 | 面の全体が瓦の集まりに見える | 町家・店では濃淡が目立つ（本番は 7 割） |
| tile | 2 | 差し替えた瓦がまばらに混じる | — | 明るい 1 枚が、本堂の広い屋根で点に見える |
| course | 2 | 1 段ごとに上が暗く下が明るい | 線を引かずに重なりが分かり、tile と重ねても格子にならない | — |
| course | 1 | 重なりの細い線 | — | 縦の筋と合わせて格子に寄る |
| roof | 1 | 棟の下を暗く軒先を明るく（なだらか） | 屋根の反りが分かり、段が付かない | — |
| roof | 2 | 棟と軒の 1 段だけ。軒に苔 | — | 段が付いて瓦の濃淡とけんかする |
| plaster | 1 | 軒下の雨だれと薄い腰の汚れ | 白いまま漆喰と分かる | ラウンドの濃さでは差が小さい（本番は広い面を濃くした） |
| plaster | 2 | 高さの違う腰の汚れと淡いむら | — | 小さい壁では一様なくすみに見える |
| stone | 1 | 目地と、石 1 つごとの濃淡 | 基壇と石段が切石を並べた物に見える | — |
| stone | 2 | 欠けと苔 | — | 石段と足元の石が緑に寄る |

## 選んだ組

`wood=1,along=1,plank=1,age=2,tile=1,course=2,roof=1,plaster=1,stone=1`（選んだ人: 進捗管理）。

選んだ人の言葉（2026-12-28。言い換えない）:

> #1737 の組は、おすすめのまま: wood=1,along=1,plank=1,age=2,tile=1,course=2,roof=1,plaster=1,stone=1。次の手直しを入れて、段 3（本番）へ進んでください。
> 1. 旅館の木をもう一段（今の 1.5 倍ほど）... 2. 町家・店の瓦の濃淡は今の 7 割に。... 3. 漆喰は、広い面...だけ、軒下の雨だれと腰の汚れを等倍で気づく程度に。

段 3 の指示: 「鐘楼・山門・塀は、専用の描き方に同じ考え...を当てる。土塀は、上塗りのむらと下のほうの汚れをごく薄く。」

## 落とした案と理由

| 観点 | 選んだ案 | 落とした案 | 理由 |
|---|---|---|---|
| wood | 1 | 2 | 枯れた灰色の材が、等倍で汚れに見えやすい（AI の読み。選んだ人はおすすめをそのまま選んだ） |
| along | 1 | 2 | 手すりの 1 本ごとに同じ明暗がくり返す（AI の読み。選んだ人はおすすめをそのまま選んだ） |
| plank | 1 | 2 | 継ぎ目が横に並んで帯に見えやすい（AI の読み。選んだ人はおすすめをそのまま選んだ） |
| age | 2 | 1 | 日なたの板壁の上が白っぽくかすむ（AI の読み。選んだ人はおすすめをそのまま選んだ） |
| tile | 1 | 2 | 明るい 1 枚が、本堂の広い屋根で点に見える（AI の読み。選んだ人はおすすめをそのまま選んだ） |
| course | 2 | 1 | 縦の筋と合わせて格子に寄る（AI の読み。選んだ人はおすすめをそのまま選んだ） |
| roof | 1 | 2 | 段が付いて瓦の濃淡とけんかする（AI の読み。選んだ人はおすすめをそのまま選んだ） |
| plaster | 1 | 2 | 小さい壁では一様なくすみに見える（AI の読み。選んだ人はおすすめをそのまま選んだ） |
| stone | 1 | 2 | 石段と足元の石が緑に寄る（AI の読み。選んだ人はおすすめをそのまま選んだ） |

## 本番に入れた内容

- `addons/ami/blender/wa_materials.py`（新設）に、質感の組 `Look` と材質の作り方をまとめた。建物ごとの濃さは各建物のモジュールから `wa_parts.sheet` に渡す。渡さない物（社殿・手水舎）は元の材質のまま
- 鐘楼・山門・塀は、専用の描き方の材質を同じ考えで包んだ
- 手直し: 旅館の木の差を 1.8 倍（1.5 倍では弱く見えた）・手すりは束 2 本ごとに継いだ材・上の階ほど灰色に寄せる（板の差も 1.5 倍）。町家・店の瓦の濃淡は 7 割。漆喰の雨だれと泥はねは、本堂・鐘楼・町家・店の広い面だけ濃くした（旅館は壁が小さく区切られているので濃くしない）。鐘楼は木の差を 1.2 倍、石は形にある目地に合わせた
- 切妻の足湯と湯小屋は瓦の濃淡だけそろえた
- 系統 `wa` の描き分け（`blender/refine/round_wa.py`）と選ばなかった案は外した。コミットしていない版なので、案の版は描き直せない（案の時点のコードの控えは、作業した手元の `work/` にだけある）

## 評価の表（前のラウンドと比べて）

| 観点 | ① 欠陥 | ② 写実 | ③ くどさ | ④ そろい |
|---|---|---|---|---|
| wood（組） | 差なし | 柱・手すりが 1 本ずつ読める | 物差しが無い。ゲームの画面で、うるさい所は見えなかった | 和の建物・塀・門で同じ作り |
| along（組） | 差なし | 長い材のむら | 物差しが無い。ゲームの画面で、うるさい所は見えなかった | 和の建物・塀・門で同じ作り |
| plank（組） | 差なし | 町家の横の壁が縦の板張りに見える | 物差しが無い。ゲームの画面で、うるさい所は見えなかった | 和の建物・塀・門で同じ作り |
| age（組） | 差なし | 根元の濡れと、上の階の日焼け | 物差しが無い。ゲームの画面で、うるさい所は見えなかった | 和の建物・塀・門で同じ作り |
| tile（組） | 差なし | 屋根が瓦の集まりに見える | 物差しが無い。ゲームの画面で、うるさい所は見えなかった | 和の建物・塀・門で同じ作り |
| course（組） | 差なし | 瓦の段が読める | 物差しが無い。ゲームの画面で、うるさい所は見えなかった | 和の建物・塀・門で同じ作り |
| roof（組） | 差なし | 棟の下が沈み軒先が立つ | 物差しが無い。ゲームの画面で、うるさい所は見えなかった | 和の建物・塀・門で同じ作り |
| plaster（組） | 差なし | 町家の広い白壁の雨だれは 2 倍で読め、土塀の汚れは 2 倍でもわずか | 物差しが無い。ゲームの画面で、うるさい所は見えなかった | 和の建物・塀・門で同じ作り |
| stone（組） | 差なし | 基壇と石段の目地。等倍ではわずか | 物差しが無い。ゲームの画面で、うるさい所は見えなかった | 和の建物・塀・門で同じ作り |

欠陥は、本番の 21 枚すべてで、透明の画素と特別な色（灯り・プレイヤー色）の画素が変更前と 1 画素も違わないことで確かめた。

## 分かったこと（事実）

- pak の色は 8 段きざみなので、木（明るさ 100 前後）の差は 0.08 より小さいと消える
- ラウンドの版の pak の物の名前には `_round1` が付く。手書きの見本の nut が元の名前のままだと、本番の絵が建ち、前後の画面が画素まで同じになる

## 推測・未確認事項

- 水平な棟の部材（傾きが無い瓦）は、1 枚ごとではなく一様に少し明るくなる。塀の切れる端の切り口、山門の妻の白壁と破風には質感が付かない（レビューの指摘。画面では目立たないので直していない）
- 銅板の屋根（`ami_ryokan_copper`）は 1 枚ごとの濃淡が無い（瓦ではないので付けていない）
- 板塀は、暗い板の並びが升ごとに同じくり返しになる
- 鐘楼の石と柱の差は、等倍ではほとんど読めない
- 建物のくどさの物差しは無い。画面の見た目で判断した
- pak256（`src256/`）はこれらの物の絵が無いので対象外

## 確かめに使ったコマンド

```
python -X utf8 tools/blender/render_parallel.py <32 対象>    # 変わる 21 と、変わらないはずの 11
blender -b --factory-startup --python addons/ami/blender/icons.py
python -X utf8 addons/ami/pack/build.py
bash addons/ami/ingame/game.sh    # NUT は手元の町並みの見本。昼・雪（SNOW=1）・夜（DAYNIGHT_LEVEL=4）
python -X utf8 tools/ci/pick_tests.py
```

<!-- combine:begin 道具（combine.py）が書き直す。手で書き足さない -->

- 系統: `wa`（`addons/ami/blender/refine/`）。ラウンドの番号: 1
- 土台のコミット: `f1e616414`（描くコードか src/ に未コミットの変更あり）

| 観点 | 鍵 | 案 | 土台との差分 | 描いた対象 | 外形の差（土台と不透明な画素の形が違うセル・画素） | 雪/夏の変化画素（向きごと） |
|---|---|---|---|---|---|---|
| wood（木の部材 1 本ごとの色） | `1_wood_1` | 明るさと赤みが 1 本ずつ少し違う | `{'wood': 'tone'}` | ami_machiya_board ami_machiya_low ami_machiya_plaster ami_ryokan_2f ami_ryokan_3f ami_ryokan_copper ami_ryokan_garden ami_shop_souvenir ami_shop_teahouse ami_temple_hall | 差なし | 2897/3226 2906/3255 1752/1751 1763/1751 |
| wood（木の部材 1 本ごとの色） | `1_wood_2` | 何本かだけ、灰色に枯れた木と赤黒い木 | `{'wood': 'worn'}` | ami_machiya_board ami_machiya_low ami_machiya_plaster ami_ryokan_2f ami_ryokan_3f ami_ryokan_copper ami_ryokan_garden ami_shop_souvenir ami_shop_teahouse ami_temple_hall | 差なし | 1593/1896 1426/1657 1128/1098 997/956 |
| along（木の長手方向の濃淡） | `1_along_1` | 緩いむら | `{'along': 'drift'}` | ami_machiya_board ami_machiya_low ami_machiya_plaster ami_ryokan_2f ami_ryokan_3f ami_ryokan_copper ami_ryokan_garden ami_shop_souvenir ami_shop_teahouse ami_temple_hall | 差なし | 2432/2744 2479/2821 1526/1492 1550/1538 |
| along（木の長手方向の濃淡） | `1_along_2` | 両端が暗く、中ほどが明るい | `{'along': 'ends'}` | ami_machiya_board ami_machiya_low ami_machiya_plaster ami_ryokan_2f ami_ryokan_3f ami_ryokan_copper ami_ryokan_garden ami_shop_souvenir ami_shop_teahouse ami_temple_hall | 差なし | 2642/2970 2671/3016 1643/1621 1655/1650 |
| plank（板壁と縁の床板） | `1_plank_1` | 幅の違う板と暗い境 | `{'plank': 'gap'}` | ami_machiya_board ami_machiya_low ami_machiya_plaster ami_ryokan_2f ami_ryokan_3f ami_ryokan_copper ami_ryokan_garden ami_shop_souvenir ami_shop_teahouse ami_temple_hall | 差なし | 278/286 344/345 791/813 823/831 1052/1076 1173/1192 |
| plank（板壁と縁の床板） | `1_plank_2` | 境の脇に明るい角、板の途中に継ぎ目 | `{'plank': 'lap'}` | ami_machiya_board ami_machiya_low ami_machiya_plaster ami_ryokan_2f ami_ryokan_3f ami_ryokan_copper ami_ryokan_garden ami_shop_souvenir ami_shop_teahouse ami_temple_hall | 差なし | 283/293 335/339 787/799 790/797 1054/1080 1201/1222 |
| age（根元の濡れと日焼け） | `1_age_1` | そろった濡れの帯と、日なたの壁の上のほうの退色 | `{'age': 'band'}` | ami_machiya_board ami_machiya_low ami_machiya_plaster ami_ryokan_2f ami_ryokan_3f ami_ryokan_copper ami_ryokan_garden ami_shop_souvenir ami_shop_teahouse ami_temple_hall | 差なし | 1862/2042 1728/1849 678/668 733/737 |
| age（根元の濡れと日焼け） | `1_age_2` | 部材ごとに高さの違う濡れと、手すり・桁の退色 | `{'age': 'ragged'}` | ami_machiya_board ami_machiya_low ami_machiya_plaster ami_ryokan_2f ami_ryokan_3f ami_ryokan_copper ami_ryokan_garden ami_shop_souvenir ami_shop_teahouse ami_temple_hall | 差なし | 2115/2521 2002/2409 1197/1181 1206/1214 |
| tile（瓦 1 枚ごとの濃淡） | `1_tile_1` | 全部の瓦に小さい濃淡 | `{'tile': 'scatter'}` | ami_machiya_board ami_machiya_low ami_machiya_plaster ami_ryokan_2f ami_ryokan_3f ami_ryokan_copper ami_ryokan_garden ami_shop_souvenir ami_shop_teahouse ami_temple_hall | 差なし | 654/3579 653/3592 384/5846 379/5863 |
| tile（瓦 1 枚ごとの濃淡） | `1_tile_2` | 差し替えた瓦がまばらに混じる | `{'tile': 'patch'}` | ami_machiya_board ami_machiya_low ami_machiya_plaster ami_ryokan_2f ami_ryokan_3f ami_ryokan_copper ami_ryokan_garden ami_shop_souvenir ami_shop_teahouse ami_temple_hall | 差なし | 92/834 87/893 58/1645 67/1588 |
| course（瓦の葺き足） | `1_course_1` | 平瓦の重なりの細い線 | `{'course': 'line'}` | ami_machiya_board ami_machiya_low ami_machiya_plaster ami_ryokan_2f ami_ryokan_3f ami_ryokan_copper ami_ryokan_garden ami_shop_souvenir ami_shop_teahouse ami_temple_hall | 差なし | 213/1853 205/1828 252/3262 250/3339 |
| course（瓦の葺き足） | `1_course_2` | 1 段ごとに、上が暗く下が明るい | `{'course': 'step'}` | ami_machiya_board ami_machiya_low ami_machiya_plaster ami_ryokan_2f ami_ryokan_3f ami_ryokan_copper ami_ryokan_garden ami_shop_souvenir ami_shop_teahouse ami_temple_hall | 差なし | 646/2935 638/2926 415/4650 390/4679 |
| roof（棟の下と軒先） | `1_roof_1` | なだらかに、棟の下を暗く軒先を明るく | `{'roof': 'fade'}` | ami_machiya_board ami_machiya_low ami_machiya_plaster ami_ryokan_2f ami_ryokan_3f ami_ryokan_copper ami_ryokan_garden ami_shop_souvenir ami_shop_teahouse ami_temple_hall | 差なし | 549/2358 581/2364 158/1870 162/1899 |
| roof（棟の下と軒先） | `1_roof_2` | 棟の下の 1 段と軒の 1 段だけ。軒に苔を少し | `{'roof': 'band'}` | ami_machiya_board ami_machiya_low ami_machiya_plaster ami_ryokan_2f ami_ryokan_3f ami_ryokan_copper ami_ryokan_garden ami_shop_souvenir ami_shop_teahouse ami_temple_hall | 差なし | 568/2040 580/2038 158/1237 159/1295 |
| plaster（漆喰の汚れ） | `1_plaster_1` | 軒下からの雨だれと、薄い腰の汚れ | `{'plaster': 'drip'}` | ami_machiya_board ami_machiya_low ami_machiya_plaster ami_ryokan_2f ami_ryokan_3f ami_ryokan_copper ami_ryokan_garden ami_shop_souvenir ami_shop_teahouse ami_temple_hall | 差なし | 49/82 58/91 302/336 249/281 91/107 81/87 |
| plaster（漆喰の汚れ） | `1_plaster_2` | 高さの違う腰の汚れと、淡いむら | `{'plaster': 'waist'}` | ami_machiya_board ami_machiya_low ami_machiya_plaster ami_ryokan_2f ami_ryokan_3f ami_ryokan_copper ami_ryokan_garden ami_shop_souvenir ami_shop_teahouse ami_temple_hall | 差なし | 91/119 83/114 451/484 444/473 127/138 100/103 |
| stone（石） | `1_stone_1` | 目地と、石 1 つごとの濃淡 | `{'stone': 'joint'}` | ami_machiya_board ami_machiya_low ami_machiya_plaster ami_ryokan_2f ami_ryokan_3f ami_ryokan_copper ami_ryokan_garden ami_shop_souvenir ami_shop_teahouse ami_temple_hall | 差なし | 25/30 26/32 580/1474 583/1492 |
| stone（石） | `1_stone_2` | 欠けと苔 | `{'stone': 'moss'}` | ami_machiya_board ami_machiya_low ami_machiya_plaster ami_ryokan_2f ami_ryokan_3f ami_ryokan_copper ami_ryokan_garden ami_shop_souvenir ami_shop_teahouse ami_temple_hall | 差なし | 39/43 34/43 623/1558 603/1489 |

実行したコマンド（`addons/ami/` で）:

```
python -X utf8 blender/refine/combine.py wa
python -X utf8 blender/refine/combine.py wa "wood=1,along=1,plank=1,age=2,tile=1,course=2,roof=1,plaster=1,stone=1"
```

- 案 18 版を描いた回: 336 秒（描き終えた対象は飛ばす）
- 組 wood=1,along=1,plank=1,age=2,tile=1,course=2,roof=1,plaster=1,stone=1（128）を描いた回: 13 秒
- 組 wood=1,along=1,plank=1,age=2,tile=1,course=2,roof=1,plaster=1,stone=1（128）を描いた回: 92 秒

<!-- combine:end -->

## 結果どうしたか

画面の前後（左が前、右が後）: [旅館](../../addons/ami/docs/1737_materials/ryokan_x2.png)・[本堂](../../addons/ami/docs/1737_materials/hall_x2.png)・[町家](../../addons/ami/docs/1737_materials/machiya_x2.png)・[町並み](../../addons/ami/docs/1737_materials/town_ba.png)・[夜](../../addons/ami/docs/1737_materials/night_ba.png)

本番の絵に入れた。描き直して変わったのは 21 枚（旅館 4・本堂・鐘楼・町家 3・茶屋・土産物屋・山門 4・塀 4・切妻の足湯・湯小屋）。木造駅舎・上屋 3・社殿 2・手水舎 2・足湯の四阿・湯櫓・湯畑の 11 枚はバイト単位で同じだった。pick_tests が選んだ 106 本は全部成功。
