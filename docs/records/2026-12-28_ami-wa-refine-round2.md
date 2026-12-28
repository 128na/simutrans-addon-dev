# 作業ログ: wa の精細化のラウンド 2

（2026-12-28）

## 目的 / 発端

## 意味の木

## 観点と案

## 案ごとの評価

| 観点 | 案 | 名前 | 良い所 | 悪い所（欠陥・くどさ・そろい） |
|---|---|---|---|---|
| bark | 1 | 全部を同じ檜皮（細かい段・明るい軒先） | | |
| bark | 2 | 社殿・手水舎は段の浅い檜皮と厚い軒、四阿は杉皮の板 | | |
| copper | 1 | 一文字葺きの継ぎ目の細い線と、1 枚ごとの緑の差 | | |
| copper | 2 | 1 段ごとの陰影と、緑青の淡いむら | | |
| red | 1 | 1 本ごとに朱の濃さが少し違う | | |
| red | 2 | 日の当たる面と上のほうが少し明るい朱 | | |
| snow | 1 | 葺き材の段がうっすら透ける | | |
| snow | 2 | 段に加えて、軒先と棟の下に青い影 | | |

## 選んだ組

選んだ人の言葉（日付つき。言い換えない）:

## 落とした案と理由

| 観点 | 選んだ案 | 落とした案 | 理由 |
|---|---|---|---|
| bark | | | |
| copper | | | |
| red | | | |
| snow | | | |

## 評価の表（前のラウンドと比べて）

| 観点 | ① 欠陥 | ② 写実 | ③ くどさ | ④ そろい |
|---|---|---|---|---|
| bark（組） | | | | |
| copper（組） | | | | |
| red（組） | | | | |
| snow（組） | | | | |

## 分かったこと（事実）

## 推測・未確認事項

## 確かめに使ったコマンド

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
