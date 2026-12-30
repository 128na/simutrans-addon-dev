# AMI: `bake_walls` の道路の分岐の枝の口（#1832）

## 目的 / 発端

壁を way の絵に焼き込む描き分け（`bake_walls`）の道路で、分岐の切り替わった絵（nse1〜sew2）の枝の口が壁でふさがるかを描いて確かめた。指摘は pak256 の高架の道路から（[128-bit-net/pak256#557](https://github.com/128-bit-net/pak256/issues/557)）。

## 分かったこと（事実）

- 直す前は、T 字の切り替わった絵（1・2）の枝の口が 4 向きともふさがった。通常の T 字と十字は開いていた。
- 原因は、切り替わった絵に枝の経路を足す条件が `wall_sheet` だけだったこと。`bake_walls` は `wall_sheet` を外すので、本線だけの経路になった。線路（`track_sheet`）は全部の経路を持つので起きない。
- `bake_walls` の高架は、雪の縁の直し（#1314）が無い持ち分マスク（`_full_own.png`）を読んで、描画が落ちた。
- AMI の描き分けに `bake_walls` を使う物は無い（2026-12-30、`git grep`）。

画像の条件（3 枚とも上が直す前、下が直した後。列は T 字の 4 向きと十字、行は通常・1・2）:

| 画像 | 描き分け |
|---|---|
| [plain.png](2026-12-30_ami-bake-walls-mouth/plain.png) | AMI の幹線道路の高架（`elev single`）に `bake_walls`・`front_row`、`switch_diag` は偽。夏 |
| [diag.png](2026-12-30_ami-bake-walls-mouth/diag.png) | 同じで `switch_diag` は真。夏 |
| [plain-snow.png](2026-12-30_ami-bake-walls-mouth/plain-snow.png) | `plain.png` の雪の絵 |

- 試し描きの描き分けはコミットしていない。分岐の追加画像（`ex_switches`）は外した。
- 「直す前」は、落ちる所（持ち分マスク）だけを先に直して描いた。

## 推測・未確認事項

- ゲーム内の表示、256 の描画は見ていない。橋の道路は分岐の絵を持たない（AMI の `BRIDGE_CELLS`）。

## 確かめに使ったコマンド

- `python -X utf8 -m unittest discover -s tools/ci -p "test_bake_walls_road.py"`
- `addons/ami` で `render_parallel.py ami_rail_ballast ami_rail_ballast_elev_single ami_road_trunk ami_road_expressway ami_wall_road_single ami_road_trunk_base_single ami_road_trunk_elev_single ami_road_trunk_bridge ami_road_expressway_elev_single` を流し、`git status` で `src/` の差が 0 件。

## 結果どうしたか

`tools/blender/sheetlib/sheetlib.py` の `_road_sheet` を直した（#1832 の PR）。決まりは `tools/README.md` の「欄干」の項の前に書いた。
