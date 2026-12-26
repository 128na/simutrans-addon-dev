# AMI の架線の線を、分岐で線路のある向きだけに張った（#1565）

## 目的 / 発端

[#1565](https://github.com/128na/simutrans-addon-dev/issues/1565)。片側へ分かれる分岐に架線を張ると、線路の無い向きにも線が出る。原因は[直す前の調べ](2026-12-27_ami-catenary-switch.md)にある。この記録は、直した内容と確かめた結果。

## 直した内容

- `tools/blender/sheetlib/sheetlib.py` の `_track_sheet`: 架線の線（まとまり `catenary`）を、分岐の絵 1・2 のセルでも走行面の経路に張る。前は ex 画像のセルだけだった。柱・梁・壁・道床の経路は変えない。
- `addons/ami/blender/ami_dat.py` の `wall_dat_text`: 分岐のキー（`nse1`〜`nsew2`）が、T字・十字のセルでなく、分岐のセルを指す。
- 描き直したのは `EX_WAYOBJS` の 19 物の 128 のシート。dat は 128・256 とも作り直した。

## 直す前との比べ（256px 角のマス単位）

| 見た物 | 結果 |
|---|---|
| 19 枚のシートで変わったマス | どの枚も同じ 10 マス（手前の絵の分岐。行 6 の列 10〜14 = `nse1`・`new1`・`nsw1`・`sew1`・`nsew1`、行 7 の列 10〜14 = `nse2`・`new2`・`nsw2`・`sew2`・`nsew2`）。合計 190 マス |
| 19 枚のほかのマス（奥の分岐のマスも） | 0 マス（同じ） |
| 分岐のマスと、直す前に指していた T字・十字のマス | 線の画素が消えただけ。足された画素は無い。柱・梁・壁は同じ |
| 架線の線を持たない物の描き直し | ファイルごとバイトで同じ。流したのは `ami_rail_ballast`・`ami_rail_ballast_base_back`・`ami_rail_slab`・`ami_tram`・`ami_tunnel_box_rail`・`ami_wall_rail_back`（アイコンを入れた後）・`ami_monorail_power`・`ami_maglev_guide` |

## ほかの電化と、ほかの利用者

| 物 | この直しで |
|---|---|
| 高速線 | 専用の架線が無く、同じ架線（`ami_wall_rail_*_catenary`）を張るので直る |
| モノレール（跨座式・懸垂式）の電化 | 変わらない。線のまとまりを使わず、分岐のマスは #1150 で持っている |
| リニアのガイド（`ami_maglev_guide`） | 変わらない。dat に分岐のキーが無く、T字・十字の絵のまま。片側の分岐では、線路の無い向きにもガイドの帯が出る（下の画像） |
| `ami_wall_rail_twin_catenary`・`ami_wall_rail_truss_catenary` など、`EX_WAYOBJS` の外の架線 | dat が分岐のマスを指さないので、ゲームの見た目は変わらない。次に描き直すと、使っていない分岐のマスだけが変わる見込み（描き直していない） |
| pak256 | AMI の版をコミットで固定しているので、今は変わらない。版を上げて架線を描き直すと、同じ直しが入る |
| blender-poc | 架線の線のまとまりを使わない |

256 の架線のシートは、コミットの対象外で手元に無い。256 で配るときに描く対象は、同じ 19 物。

## ゲームで見た結果

- 片側の分岐 8 通り（温暖。線だけ・片持ち・門型・壁つき・路面軌道と、地上に敷いたトンネルの内壁）: 線路の無い向きの線が消えた。分かれた先の 1 マス目まで線を追い、途切れる所は無かった。
- 雪（線だけ・片持ち奥・門型手前・壁つき奥・壁つき手前・路面軌道）、夜（4 か所）、奥と手前の 2 本並び（15 通り）も同じ。
- 両側に分かれる分岐・通常の T字・通常の十字は、前と同じ見た目。十字を分岐 1・2 に固定すると、線もその番号の線路に合う。
- 電車（3 両）が分岐を通るコマで、線は車両の手前に描かれ、余分な線は無い（撮った向きは、直す前が枝へ入る側、直した後が枝から出る側）。
- **列車の予約で線も替わる**: 枝が曲がらない T字は、はじめは通常の絵で、線は両側のカーブに張られる。電車が枝へ入る経路を予約すると、線路と一緒に片側のカーブだけの線に替わり、通った後もそのまま残る（路面軌道は、本体が予約で絵を替えない）。
- 壁つきの架線で、線路の無い側へ梁と床が伸びるのは、前と同じく残る（この直しの対象外）。

見ていない物: 高架・橋・トンネルの中、旧用の架線（`_old_`）、256。

## 画像

線だけの架線、直す前と直した後（2 倍）:

![線だけの架線の、片側の分岐 8 通り](2026-12-27_ami-catenary-switch-fix/wire_before_after.png)

ほかの種類、直す前と直した後（等倍）:

![片持ち・門型・壁つき・路面軌道の、片側の分岐 8 通り](2026-12-27_ami-catenary-switch-fix/kinds_before_after.png)

直した後（等倍）:

![残りの種類の、片側の分岐 8 通り](2026-12-27_ami-catenary-switch-fix/more_kinds_after.png)

![両側の分岐・十字・渡り線・固定した十字](2026-12-27_ami-catenary-switch-fix/other_shapes_after.png)

![奥と手前の 2 本並びの渡り線](2026-12-27_ami-catenary-switch-fix/pairs_after.png)

![雪の、片側の分岐 8 通り](2026-12-27_ami-catenary-switch-fix/snow_after.png)

夜（2 倍）:

![夜の片側の分岐](2026-12-27_ami-catenary-switch-fix/night_after.png)

電車が通るコマ（等倍。上が直す前、下が直した後）:

![電車が分岐を通るコマ](2026-12-27_ami-catenary-switch-fix/train.png)

枝が曲がらない T字で、予約の前・電車が枝へ入る所・通った後（2 倍）:

![予約で線路と線が一緒に替わる](2026-12-27_ami-catenary-switch-fix/reserve.png)

リニアのガイドと、跨座式の電化（3 倍。この直しで変わらない物）:

![リニアのガイドの帯が、線路の無い向きにも出る](2026-12-27_ami-catenary-switch-fix/maglev_guide.png)

## 作り直し

`addons/ami` で流す（起動した物は `STOP` で止める）。`reserve.nut` は `build.nut` の後に流す。

```bash
GAME_DIR=<検証用のフォルダ> PORT=47511 NUT=../../docs/records/2026-12-27_ami-catenary-switch-fix/build.nut bash ingame/game.sh
PORT=47511 NUT=../../docs/records/2026-12-27_ami-catenary-switch-fix/reserve.nut bash ingame/game.sh RUN
PORT=47511 bash ingame/game.sh STOP
```
