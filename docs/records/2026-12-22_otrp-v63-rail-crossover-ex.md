# 調査/作業ログ: OTRP v63 以前の、十字に ex を出す渡り線

## 目的 / 発端

`docs/reference/way-switch-images.md` の 9.4 に、v63 以前だけの渡り線の形が今の決まりとして残っていた。今の本体（`v64_1_1`）にこの処理は無いので、ここへ移した（#1123）。今の決まりは [way-switch-images.md](../reference/way-switch-images.md)。

## 分かったこと（事実）

`v63_4` の `boden/wege/weg.cc` の `select_switch_image` には、十字（向き 15）の枝に三方分岐のほかの次の形がある（タグのコミットを読んだ、2026-12-22）。`v64`・`v64_1`・`v64_1_1` の同じ関数の十字の枝には三方分岐だけがある。

次は移す前の文章のまま。文中の「9.2」は way アドオンの知見の章の番号。

| 形 | 線路の引き方 | 使われる絵 |
|---|---|---|
| 渡り線 | 十字の東隣が西–北のカーブで、向きの制限（信号など）で西だけになっている。北隣は北へ、西隣の南隣は南か西へつながる | 十字に ex（`sew`、`nw` = false）、西隣に switch 画像（`nw` = false） |

- 渡り線は東隣が西–北のときだけで、左右反対の形はコメントアウトされている。
  西隣に switch 画像を付けるので、西隣は T字を想定していると読める（カーブだと絵の番号が範囲の外になる）。
  `nse` の `nw` = false の絵は 9.2 の表では北–東のカーブで、渡る経路（南–東）と合わない。作者の意図は確かめられていない。

この形は、ほかの形と一緒に blender-poc の見本（`ingame/switch_ex_shapes.nut`）で敷いた（2026-11-14、絵は通常のまま）。

`v63_3`・`v63_4`・`128na/simutrans` の `feature/script-save`（`1cc2e78b9`）の間で、選ぶ処理と読む処理のファイル（`boden/wege/weg.cc`・`boden/grund.cc`・`obj/wayobj.cc`・`obj/wayobj.h`・`descriptor/way_desc.h`・`descriptor/way_obj_desc.h`・`descriptor/reader/way_reader.cc`・`way_obj_reader.cc`）の差は、`v63_4` の `weg.cc` の情報表示の 1 行（車両のずれの表示）だけ（`git diff`、2026-11-21）。`v63_3` は 9.1 の KUTA_v6 のコミットを含む。

## 結果どうしたか

知見の文書の 9.4 は `v64_1_1` の決まりにし、この記録へのリンクを置いた（#1123）。
