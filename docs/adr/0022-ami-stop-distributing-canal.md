# ADR: AMI は運河の物を配らず、定義と描く道具は残す

> ステータス: Accepted (2026-12-16)。水路の踏切 7 個は [ADR 0031](0031-ami-restore-canal-crossings.md)（2026-12-21）で、景観の運河 `ami_canal_scenic` と船の車庫 `ami_canal_depot` は [ADR 0033](0033-ami-restore-canal.md)（2026-12-22）で配布に戻した。`ami_canal` は配らないまま
> 由来: [issue #680](https://github.com/128na/simutrans-addon-dev/issues/680)

## 背景と問題

ユーザーの依頼は「ami_canal を廃止」。運河の物は、運河の way 2 個・船の車庫・水路の踏切 7 個の 10 個がある。pak256 は、版を固定した AMI の定義と描く道具を呼んで、自分の運河・船の車庫・水路の踏切を作っている。

## 決定

10 個（`ami_canal`・`ami_canal_scenic`・`ami_canal_depot`・`ami_crossing_<線路|道路>_canal` の 7 個）を AMI の配布から外し、dat・絵・訳・見本を消す。名前と定義（`catalog.py`、`ami_dat.py` の dat を作る関数）と描く道具（`tools/blender/sheetlib/` の `canal.py`・`canal_crossing.py`、車庫の water の形）は残す。外す物は `catalog.NOT_DISTRIBUTED` の 1 か所で決める（範囲も、配布だけ外すことも、2026-12-16 のユーザーの決定）。

## 検討した代替案と却下理由

- 運河の way 2 個だけを外す → 車庫と踏切は運河が無いと意味が薄く、踏切の絵には AMI の運河が描き込まれている。
- 定義と描く道具まで消す → pak256 が次に AMI の版を上げられなくなる。
- pak に組まないだけで、dat と絵は残す → 廃止として中途半端。

## 影響・トレードオフ

- 残した道具は AMI では絵まで流れない。`addons/ami/tests/` は、dat を作れることと、呼ばれる名前があることだけを見る。
- pak256 が運河の道具を自分の側へ移したら、残した定義と道具を消せる。
