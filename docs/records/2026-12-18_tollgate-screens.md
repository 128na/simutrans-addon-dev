# 料金所 4 物のゲーム内の画面（#690）

[ADR 0026](../adr/0026-ami-include-tollgate.md) の料金所 4 物（有人・ETC 専用 × 出入口 1 車線ずつ・同じ向きの 2 車線）を、AMI の道路の上に建てた画面。作りは [tollgate.md](../../addons/ami/docs/objects/tollgate.md)。

- 撮り方: `ingame/sample_parallel.sh` に `NUT=ingame/tollgate_sample.nut`（後）と、駅を建てる行だけを外した同じ nut（前。道路だけ）を渡し、検証用の `flat_1024_left_3.sve`（左側通行の既定の地図）の温暖側 (20,920)・降雪側 (532,920) で撮った。2026-12-18。
- 各画像は、左から 南北の前・後、東西の前・後。行は 4 つの版（有人・1 車線ずつ／有人・同じ向き／ETC 専用・1 車線ずつ／ETC 専用・同じ向き）。

| 画像 | 内容 |
|---|---|
| [ba_G_temperate.png](2026-12-18_tollgate-screens/ba_G_temperate.png)・[ba_G_snow.png](2026-12-18_tollgate-screens/ba_G_snow.png) | 一般道路・温暖・降雪 |
| [ba_E_temperate.png](2026-12-18_tollgate-screens/ba_E_temperate.png)・[ba_E_snow.png](2026-12-18_tollgate-screens/ba_E_snow.png) | 高速道路（壁・電柱つき）・温暖・降雪 |
| [ba_W_temperate.png](2026-12-18_tollgate-screens/ba_W_temperate.png)・[ba_W_snow.png](2026-12-18_tollgate-screens/ba_W_snow.png) | 横に 3 つ並べた組（屋根がつながる。1 つの駅になる） |
| [label_ippan_1x_4x.png](2026-12-18_tollgate-screens/label_ippan_1x_4x.png) | 有人の札「一般」の見え方（等倍と 4 倍） |

見えること:

- 建てた道路のタイルは駅になり、「land stop N 停」の名札が出る。隣り合う 3 つは 1 つの駅になる（`halt tiles=3`。見本の `[check]` の行）。
- 壁・電柱のあるタイルにも建てられる。
- 「一般」の札は、等倍では白い塊に見えて 2 文字に読めない（4 倍に拡大すれば読める）。ユーザーは「一般でok」と決めた。
- 向かい合う車線の版は、出口の遮断棒の 1 本が屋根の奥に隠れる（屋根の高さのため）。
