# 作業ログ: wa の精細化のラウンド 2

（2026-12-28）

## 目的 / 発端

issue [#1747](https://github.com/128na/simutrans-addon-dev/issues/1747)「ami: v1.17 の温泉街・社殿などに精細化のラウンドを回す」。ユーザーの言葉（2026-12-28）: 「旅館のような木材・天然素材の建物はもう少し素材の質感を出せるようにしたいかな。」「温泉あたりからざらつきが弱くなっている。精細化のラウンドが足りていないのかも？」

## 下調べと分け方

`ami-v1.16` と `ami-v1.17` の差から、v1.17 で足した物と v1.16 の駅ビルを、旅館と町家の隣に並べて等倍と 3 倍（昼・雪・夜）で見た。進捗管理が次の分け方を決めた。

- A（#1737 の組を当てるだけ）: 社殿 2・手水舎 2・足湯の四阿と切妻・やぐら・湯小屋の木と石
- B（新しい案）: 檜皮と木の皮の屋根、銅板の屋根、朱塗り、雪の屋根
- C（そのまま）: 湯口・湯気・反り橋と小橋・鳥居・石灯籠・行灯・欄干と丸太の柵・料金所の逆向き・架線柱・v1.16 の駅ビル（細くて等倍で読めないか、今の絵で材が読める）

## 意味の木

```
温泉街と社殿の素材
├─ 木・石 ── #1737 の組（素木は濡れと日焼けなし。やぐらは灰色の焼けを残す）
├─ 屋根 ─┬─ 檜皮・杉皮 ── 段の細かさ / 軒の厚み / 物で材を分ける
│        ├─ 銅板 ── 一文字葺きの継ぎ目 / 緑の差
│        └─ 雪 ── 段が透ける / 軒先と棟の影
├─ 朱塗り ── 1 本ごとの濃さ / 日の当たる側
└─ 外した: 湯気・岩・鳥居や灯籠などの細い物（等倍で読めない）
```

## 案ごとの評価

| 観点 | 案 | 名前 | 良い所 | 悪い所 |
|---|---|---|---|---|
| bark | 1 | 全部を同じ檜皮（細かい段・明るい軒先） | 細かい段が檜皮・杉皮に見える | 四阿は板の目にも見える |
| bark | 2 | 社殿・手水舎は段の浅い檜皮と厚い軒、四阿は杉皮の板 | 物で材が違う | 四阿の四角い板の並びが西洋のスレートに見え、旅館の隣で浮く |
| copper | 1 | 一文字葺きの継ぎ目の細い線と、1 枚ごとの緑の差 | 銅板と読める | 旅館は縦の筋が弱くなり鱗のように見えかける |
| copper | 2 | 1 段ごとの陰影と、緑青の淡いむら | — | 旅館で明るいむらが斑に見える |
| red | 1 | 1 本ごとに朱の濃さが少し違う | 汚れて見えない | 3 倍でも土台との差がほとんど見えない |
| red | 2 | 日の当たる面と上のほうが少し明るい朱 | — | 手水舎の柱の下が沈む。差は見えにくい |
| snow | 1 | 葺き材の段がうっすら透ける | 四阿の白い三角 4 枚が葺いた屋根に見える | 日陰の面とやぐらは段がほとんど読めない |
| snow | 2 | 段に加えて、軒先と棟の下に青い影 | — | — |

## 選んだ組

選んだ人の言葉（進捗管理。2026-12-28）: 「#1747 の組は **bark=1, copper=1, red=0, snow=1** にします。」「copper: 1。旅館の緑の屋根は、縦の筋が弱くなって鱗のように見えかけている。元の縦の筋を今より少し残し、横の継ぎ目を弱めた 1 段を本番で試して、旅館だけはそちらにしてよい」

## 落とした案と理由

| 観点 | 選んだ案 | 落とした案 | 理由 |
|---|---|---|---|
| bark | 1 | 2 | 四阿の板の並びがスレートに見える |
| copper | 1（旅館は弱めた 1 段） | 2 | 旅館で斑に見える |
| red | 0（入れない） | 1・2 | 差が見えない。材質と決まりを増やさない |
| snow | 1 | 2 | 段が透けるだけで足りる |

## 本番に入れた内容

- A と選んだ案を `addons/ami/blender/wa_materials.py`・`shrine.py`・`shrine_parts.py`・`onsen.py` に入れた。描き直して変わったのは 9 枚（社殿 2・手水舎 2・足湯 2・やぐら・湯小屋・銅板の旅館）
- 旅館の銅板は、縦の桟の暗さを元の約半分残し、横の継ぎ目を社殿の約半分に弱めた。旅館の雪は元のまま
- 朱の社殿と手水舎の白壁の雨だれは、3 倍で並べても読めなかったので入れない
- 切妻の足湯の奥の腰掛けは、板の乱数が上限に振れて前より約 28% 明るくなっていた（進捗管理の指摘）。拭かれた檜（`clean`）の明るさの幅を −22〜+29% から −15〜+3%、赤みを ±9% から ±3% にした。檜を使う足湯の四阿・湯小屋・やぐらの桶の縁も少し暗くなる
- 系統 `wa` の描き分け（`blender/refine/round_wa.py`）と選ばなかった案は外した。外す前はコミット `ami: apply the wooden-building materials to the shrines, footbaths and derricks and add round 2 options (#1747)` にある

## 前後の測り（`check_flat.py`。夏 / 雪の平らな面の割合）

| シート | 前 | 後 |
|---|---|---|
| ami_shrine_red | 0.008 / 0.176 | 0.005 / 0.014 |
| ami_shrine_wood | 0.010 / 0.021 | 0.006 / 0.005 |
| ami_chozuya_red | 0.007 / 0.297 | 0.004 / 0.262 |
| ami_chozuya_wood | 0.005 / 0.292 | 0.004 / 0.258 |
| ami_footbath_pavilion | 0.040 / 0.481 | 0.034 / 0.140 |
| ami_footbath_gable | 0.031 / 0.079 | 0.023 / 0.067 |
| ami_onsen_derrick | 0.032 / 0.125 | 0.033 / 0.136 |
| ami_onsen_wellhouse | 0.046 / 0.091 | 0.039 / 0.083 |
| ami_ryokan_copper | 0.027 / 0.075 | 0.028 / 0.075 |

手水舎の雪の 0.26 は、日陰の屋根の面の段が読めない分が残る。

## 分かったこと（事実）

- 足元の光の下の地面の色が 1 段変わると、光の不透明度が 1 段変わる画素が出る（`ami_shrine_wood` の雪で 1 画素、39 → 47。`_under_glow` が地面の色から逆に引くため）
- 変わらないはずの物（ほかの AMI の絵）は、コミット済みの `src/` とバイト一致。9 枚の透明の画素と特別な色（灯り・プレイヤー色）の画素は、前の絵と同じ

## 確かめに使ったコマンド

```
python -X utf8 blender/refine/combine.py wa
python -X utf8 blender/refine/combine.py wa "bark=2,copper=1,red=1,snow=1"
python -X utf8 addons/ami/pack/build.py
python -X utf8 addons/ami/checks/check_flat.py --base origin/main --values
```

画面の前後（上が前、下が後）: [昼](../../addons/ami/docs/1747_materials/all_x1_day.png)・[雪](../../addons/ami/docs/1747_materials/all_x1_snow.png)・[夜](../../addons/ami/docs/1747_materials/all_x1_night.png)・[社殿と手水舎の 2 倍](../../addons/ami/docs/1747_materials/west_x2_day.png)・[足湯と本堂の 2 倍](../../addons/ami/docs/1747_materials/east_x2_day.png)

<!-- combine:begin 道具（combine.py）が書き直す。手で書き足さない -->

- 系統: `wa`（`addons/ami/blender/refine/`）。ラウンドの番号: 2
- 土台のコミット: `e543ea389`（描くコードか src/ に未コミットの変更あり）

| 観点 | 鍵 | 案 | 土台との差分 | 描いた対象 | 外形の差（土台と不透明な画素の形が違うセル・画素） | 雪/夏の変化画素（向きごと） |
|---|---|---|---|---|---|---|
| bark（檜皮・杉皮の屋根） | `2_bark_1` | 全部を同じ檜皮（細かい段・明るい軒先） | `{'bark': 'hiwada'}` | ami_chozuya_red ami_footbath_pavilion ami_shrine_red | 差なし | 341/1698 352/1661 203/1104 172/1381 |
| bark（檜皮・杉皮の屋根） | `2_bark_2` | 社殿・手水舎は段の浅い檜皮と厚い軒、四阿は杉皮の板 | `{'bark': 'split'}` | ami_chozuya_red ami_footbath_pavilion ami_shrine_red | 差なし | 348/1692 356/1670 217/1129 176/1390 |
| copper（銅板の屋根） | `2_copper_1` | 一文字葺きの継ぎ目の細い線と、1 枚ごとの緑の差 | `{'copper': 'seam'}` | ami_chozuya_wood ami_ryokan_copper ami_shrine_wood | 差なし | 81/1192 83/1186 130/881 549/3498 |
| copper（銅板の屋根） | `2_copper_2` | 1 段ごとの陰影と、緑青の淡いむら | `{'copper': 'step'}` | ami_chozuya_wood ami_ryokan_copper ami_shrine_wood | 差なし | 84/1196 85/1197 123/881 606/3515 |
| red（朱塗り） | `2_red_1` | 1 本ごとに朱の濃さが少し違う | `{'red': 'piece'}` | ami_chozuya_red ami_shrine_red | 差なし | 710/752 676/715 503/520 482/488 |
| red（朱塗り） | `2_red_2` | 日の当たる面と上のほうが少し明るい朱 | `{'red': 'sun'}` | ami_chozuya_red ami_shrine_red | 差なし | 687/746 762/813 469/479 479/490 |
| snow（雪の屋根） | `2_snow_1` | 葺き材の段がうっすら透ける | `{'snow': 'course'}` | ami_chozuya_red ami_chozuya_wood ami_footbath_pavilion ami_onsen_derrick ami_shrine_red ami_shrine_wood | 差なし | 雪だけ1413 雪だけ632 雪だけ1027 雪だけ293 |
| snow（雪の屋根） | `2_snow_2` | 段に加えて、軒先と棟の下に青い影 | `{'snow': 'edge'}` | ami_chozuya_red ami_chozuya_wood ami_footbath_pavilion ami_onsen_derrick ami_shrine_red ami_shrine_wood | 差なし | 雪だけ1401 雪だけ781 雪だけ1161 雪だけ273 |

実行したコマンド（`addons/ami/` で）:

```
python -X utf8 blender/refine/combine.py wa
python -X utf8 blender/refine/combine.py wa "bark=2,copper=1,red=1,snow=1"
```

- 案 8 版を描いた回: 389 秒（描き終えた対象は飛ばす）
- 案 8 版を描いた回: 210 秒（描き終えた対象は飛ばす）
- 案 8 版を描いた回: 166 秒（描き終えた対象は飛ばす）
- 組 bark=2,copper=1,red=1,snow=1（128）を描いた回: 39 秒

<!-- combine:end -->

## 結果どうしたか
