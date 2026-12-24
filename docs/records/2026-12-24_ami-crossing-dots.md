# AMI の水路の踏切の点線と、幹線道路の交差点の白い点（#1240）

原因と直し方は [`crossing.md`](../../addons/ami/docs/objects/crossing.md) と [`road.md`](../../addons/ami/docs/objects/road.md)。ここには画面の範囲と、v1.8 へ取り込むときの手順を残す。

## 画面（v64、夏と雪、等倍と 3 倍）

- [`crossing.png`](2026-12-24_ami-crossing-dots-screens/crossing.png)・[`trunk.png`](2026-12-24_ami-crossing-dots-screens/trunk.png): 一般道路の水路の踏切と、幹線の 6×6 の十字・4×4 の T 字。
- [`crossing-all.png`](2026-12-24_ami-crossing-dots-screens/crossing-all.png): 生活道路・高速道路の水路の踏切（南北・東西、雪）と線路の水路の踏切。線路の踏切のシートは変えていないので、東西は同じ画面を前後に置いた。線路には、直す前から点線は出ていない。
- [`junction-all.png`](2026-12-24_ami-crossing-dots-screens/junction-all.png): 幹線の 4×4 の十字・6×6 の十字・T 字（雪）、高速の 6×6 の十字と T 字。高速には、直す前から白い点は出ていない。
- 見ていない物: 坂と高架の上の交差点、高速の 4×4 の十字、線路の水路の踏切の東西の雪、256 の版。
- 残っている小さい点: 道路の水路の踏切の欄干の端の外に、暗い灰色の点が 1〜2px ある（6 倍で分かる程度）。雪の踏切を横切る細い暗い線は、直す前からある。

## v1.8（7120193c）へ点線の直しだけを取り込むとき

点線は 7120193c でも出る（#1240 のコメント、#1237 の作業者の確かめ）。コミット `3d75a311` を cherry-pick すると、間に道路の路面と景観の運河の絵が変わっている（#1217・#1237）ので、PNG 3 枚が衝突する。`canal_crossing.py` は 7120193c から直しの前まで変わっていない。

1. `3d75a311` を cherry-pick し、PNG 3 枚は 7120193c の側を採る。署名の空白を直した `246b6f26` も続けて取る。
2. 7120193c の上で `ami_crossing_canal_road_local`・`_general`・`_expressway` の 3 対象を描き直す。
3. ゲームの画面で点線が消えたのを見る（7120193c の上では描いていないし、見てもいない）。
