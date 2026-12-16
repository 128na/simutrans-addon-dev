# 0023: AMI は運河の物を配らない

- 状態: 採用（2026-12-16、ユーザーの決定。#680）
- 対象: AMI。[ADR 0008](0008-ami-scope-second-phase.md) の運河・水路の踏切・船の車庫の範囲を改める

## 決めたこと

- 次の 10 個を AMI の配布から外す: `ami_canal`・`ami_canal_scenic`・`ami_canal_depot`・水路の踏切 7 個（`ami_crossing_<線路|道路>_canal`）。dat・絵・訳・見本を消し、`ami_canal.pak` は作らない。
- 名前と定義（`catalog.py`・`ami_dat.py` の dat を作る関数）と、描く道具（`tools/blender/sheetlib/` の `canal.py`・`canal_crossing.py` と車庫の water の形）は残す。外す物は `catalog.NOT_DISTRIBUTED` の 1 か所で決める。

## 理由

- ユーザーの依頼は「ami_canal を廃止」。範囲は 10 個すべて、外すのは配布だけ、と決めた（2026-12-16、[#680](https://github.com/128na/simutrans-addon-dev/issues/680)）。
- 道具まで消すと、AMI の版を固定して使っている pak256 が次に版を上げられなくなる（pak256 は自分の運河・船の車庫・水路の踏切を AMI の道具で作っている）。

## 影響

- 残す定義は AMI の検査では絵まで流れない。`tests/test_catalog_dat.py` は dat を作れることだけを見る。
- 残すのをやめるには、先に pak256 が道具を自分の側へ移す。
