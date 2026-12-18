# 空港のエプロン 2 種の見本（2026-12-18、#829）

## 目的 / 発端

#689 の続き（段 1）。pak256 の `pak256_apron`・`pak256_apron_line` を、景観アドオンとして AMI に入れる（ADR 0025 の範囲）。

## 分かったこと（事実）

- 元は pak256 の `objects/airport/draw_airport_large.py`（`apron_colour`・`apron_line_colour`）。舗装は 170,168,160、目地は 146,144,138、目地は 1/3 升ごと。値は `cost` 8000・`maintenance` 100・`topspeed` 15 と 17・`max_weight` 20・`intro_year` 1900。
- 向きで絵を変える要否: 無い。way の絵はつながり方（セル）ごとで、エプロンの舗装はどのつながり方でも同じ。黄線は誘導路と同じ関数で 4 方向を描き分ける。
- `ingame/airport_apron_sample.nut` で、3×3 の駐機場の輪（入口は十字）・直線・T 字・単独を温暖と雪で敷き、way の名前とつながりが期待どおりだった。0.75 倍（`gui.set_zoom(4)`）で撮った。
- ユーザーが見本を承認した（2026-12-18「このまま本番へ」。色・目地・雪の色はそのまま）。

![温暖と雪、エプロンと誘導線付き](2026-12-18_airport-apron-screens/panel_games.png)

![駐機場の拡大（最近傍 3 倍）](2026-12-18_airport-apron-screens/panel_zoom.png)

見た点: 駐機場の輪の線が 4 つの角で途切れず、入口の十字で揃う。舗装の継ぎ目に隙間・段が無い。雪は誘導路の舗装より明るい青灰で、黄線は薄れた色。

## 推測・未確認事項

- 飛行機を走らせる確かめ、夜の絵は、#689 と同じく、この issue では確かめていない。
- 256 版は作らない（ADR 0015）。

## 結果どうしたか

`sheetlib/airport.py` に色関数 `apron_colour`・`apron_line_colour` を足し、`ami_apron`・`ami_apron_line` を登録した。#829 の PR を参照。
