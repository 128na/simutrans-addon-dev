# AMI の架線が分岐で線路の無い向きにも出る原因（#1565）

## 目的 / 発端

[#1565](https://github.com/128na/simutrans-addon-dev/issues/1565)。待避線の端のような分岐に架線を張ると、線路の無い向きにも架線が出る。原因と直せるかを調べた（直してはいない）。

## 分かったこと（事実）

- **原因**: 本体は、下の線路が分岐の絵（switch 画像）を出していて、架線が線路の全部の脚に沿っているとき、架線も同じ番号の分岐の絵を選ぶ（`obj/wayobj.cc` の `wayobj_t::get_junction_image` 759 行。線路の番号は `boden/wege/weg.cc` 557 行の `switch_image_nr = 16 + 形 + (switch_nw ? 5 : 0)`。`OTRP-KUTAv6` の `c0e87f65a`）。AMI の架線は、その分岐の番号（16〜25）に T字・十字の絵を指している（`addons/ami/blender/ami_dat.py` の `wall_dat_text`）。
- 架線のシートには分岐の 1・2 のマス（行 2・3 の列 10〜14 と、手前の絵の行）が描かれているが、線は T字の形のまま（`tools/blender/sheetlib/sheetlib.py` の 1765〜1766 行。線を分岐の経路にするのは Y字・三方分岐（ex 画像）のマスだけ）。
- ゲームでの比べ（下の表と画像）: 片側の分岐は、撮った架線の全部で余分な線が出る。両側に分かれる分岐（Y字）と十字は、AMI の架線では出ない。pak128 の `classic_catenary` は Y字でも出る。

| 形 | 線だけ | 片持ち（back・front） | 壁つき（back） | pak128 classic |
|---|---|---|---|---|
| 片側の分岐（4 向き） | 出る | 出る | 出る | 出る |
| 両側に分かれる分岐（2 向き） | 出ない | 出ない | 出ない | 出る |
| 十字 | 出ない | 出ない | 出ない | 出ない |

## 直し方（案）

- `sheetlib.py` の分岐の絵の線を、Y字・三方分岐と同じく走行面の経路（直線 + 片側のカーブ）に張る（`on_rails` の条件から `ex_cell` を外す。土台の変更）。
- `ami_dat.py` の分岐のキー（`nse1`〜`nsew2`）が、T字のマスでなく分岐のマスを指す。
- 描き直すのは、架線の 19 物のシート（`EX_WAYOBJS`）。分岐のキーは 1 物 10 個（T字の 4 形 × 2 と十字 2）。256 は dat だけ。
- pak128 の架線は、AMI の絵では直せない。

## 画像

![片側の分岐（東西の本線から南へ）](2026-12-27_ami-catenary-switch/sheet_side1_ew-main_south.png)

![片側の分岐（東西の本線から北へ）](2026-12-27_ami-catenary-switch/sheet_side2_ew-main_north.png)

![片側の分岐（南北の本線から東へ）](2026-12-27_ami-catenary-switch/sheet_side3_ns-main_east.png)

![片側の分岐（南北の本線から西へ）](2026-12-27_ami-catenary-switch/sheet_side4_ns-main_west.png)

![両側に分かれる分岐（根元が東）](2026-12-27_ami-catenary-switch/sheet_y_root-east.png)

![両側に分かれる分岐（根元が南）](2026-12-27_ami-catenary-switch/sheet_y_root-south.png)

![十字](2026-12-27_ami-catenary-switch/sheet_cross.png)

## 推測・未確認事項

- 直し方はコードの読みで、描き直してゲームで見てはいない。
- 撮っていない物: カーブが画面の横向きになる鏡の 4 通り、等倍、雪、夜、門型と front の壁つきの架線。19 物の全部のシートに分岐のマスがあるかは、線だけの架線のシートでしか見ていない。
- 壁つきの back の一部（`side2`・`side3`・Y字など）で、分岐のマスから線路の無い側へ梁と床が伸びる。原因は調べていない（架線の線とは別の物）。

## 確かめに使ったコマンド

```bash
# addons/ami で。OTRPv64、pak128
python -X utf8 pack/build.py
GAME_DIR=<検証用のフォルダ> PORT=47510 NUT=../../docs/records/2026-12-27_ami-catenary-switch/build.nut bash ingame/game.sh
```

## 結果どうしたか

調べだけ。直し方は #1565 で選ぶ。
