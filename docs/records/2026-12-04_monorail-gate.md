# 作業ログ: pak256 の規格の跨座式モノレールの門型の柱（#525）

## 目的 / 発端

pak256 の規格（跨座式の高架の柱は門型で、高架の道の絵に描く）は、寸法の設定の値を替えるだけでは描けなかった。描き分けのキー `mono_gate` を足し、AMI の描き分けを写して 256 の試しの高架を描いて、ゲームで撮った。

## 分かったこと（事実）

2026-12-04、OTRP v64、`flat_512_left_v64`（左側通行）。pakset は `pak256poc`（pak128 の 2 倍の拡大）の写しに試しの高架 1 つを足した物。道路・線路・架線・車は pak128 の物の 2 倍で、pak256 の物ではない。モノレールの車両は走らせていない。

- キーと寸法は `tools/README.md` の「跨座式の高架の門型の柱」。寸法は既定のまま（脚の内 12.0m・脚 0.9m・梁の下面 7.6m）で、`monorail.*` の桁と高架の寸法も AMI の値のまま（pak256 の桁の寸法は渡していない）。
- 256 のセルは 512px なので、脚の下端はセルに収まる（東西の直線のセルで、絵の下端は 361 行目）。pak256 の規格の頁の「南の脚の下端がセルを越える」は、この描き方では起きない。
- 脚と梁の箱を重ねて 1 つの物にすると、タイルの切り抜きの Boolean が一方の脚と梁を消した。П 形の断面を押し出した 1 つの閉じた形にし、そのため当初は、T字・十字の重なる門を別の物にした（今は下のとおり 1 タイルに 1 つ）。
- キーを書かない今の物は変わらない。AMI の全対象を 128 と 256 で変更の前後に描き、`src`・`src256`（バイト）と `work`・`work256` の PNG（画素）が一致した。blender-poc の 28 シートも描き直して差分が無かった。
- 規格は直線しか決めていない。曲がり（斜めの絵）・T字・十字は、はじめは出る辺ごとに門を置いた。斜めが続く所で隣のタイルの門と背中合わせになってジグザグに連なり、pak256 の試し（[#525 のコメント](https://github.com/128na/simutrans-addon-dev/issues/525#issuecomment-7408962487)）でも出たので、1 タイルに 1 つ（北・西・東・南の順に辺を選ぶ）に替えたが、斜めは門の向きが 1 タイルごとに替わってまだジグザグに見えた。そこで 2026-12-06 に、ユーザーが案 B を選んだ: 曲がり（隣り合う 2 辺）は北の辺を持つタイルだけ北の辺に門を置く（斜めに続く線路では 2 タイルに 1 つで、向きがそろい、幅は規格の 12.0m のまま）。T字・十字は 1 タイルに 1 つのまま。弱点は、南東・南西へ出る単独の 90 度の曲がり（北の辺が無い）に門が立たないこと。ユーザーは知った上で選んだ。画像は替えた後の物。
- 替えた後の確かめ: 新しい main を取り込んだ上で、跨座式の対象（4766 枚）を 128・256 とアイコンで前後に描いて、`src`・`src256`（バイト）と `work`・`work256` の PNG（画素）が一致した（替えたのは `mono_gate` のときだけ通る所）。
- 前の絵（1 タイルに 1 つ）との差は `diff_*` の画像（左=前、中=後、右=変わった画素が赤）。斜めは門が 1 つおきに消えるだけ（7399 画素）。曲がりと T字は、右端の曲がり 1 か所の門が消えるだけ。ほかに T字の桁の影の三角が消えているのは、取り込んだ main の変更（`junction_no_shadow`）による。道路の上・線路・坂・南北は変わらない（雪の道路の差は車の位置だけ）。
- pak256 の試しで目に付いた所のうち、下の道路で脚が舗装の端に来ること、高架の駅の短い脚が浮くこと、高架の車庫が浮いた箱に見えることは、扱っていない。

画像（`_x4` は最近傍の 4 倍）:

| 場面 | 画像 |
|---|---|
| 温帯・道路の上（東西）と車 | [temperate_road](2026-12-04_monorail-gate-screens/temperate_road.png) |
| 温帯・道路の上（南北） | [temperate_roadns](2026-12-04_monorail-gate-screens/temperate_roadns.png) |
| 温帯・線路と架線の上 | [temperate_rail](2026-12-04_monorail-gate-screens/temperate_rail.png) |
| 温帯・曲がりと T字 | [temperate_shapes](2026-12-04_monorail-gate-screens/temperate_shapes.png) |
| 温帯・斜め | [temperate_diag](2026-12-04_monorail-gate-screens/temperate_diag.png) |
| 温帯・坂（地面を 2 段上げた所を越える） | [temperate_slope](2026-12-04_monorail-gate-screens/temperate_slope.png) |
| 前（1 タイルに 1 つ）との差・斜め | [diff_temperate_diag](2026-12-04_monorail-gate-screens/diff_temperate_diag.png) |
| 前との差・曲がりと T字 | [diff_temperate_shapes](2026-12-04_monorail-gate-screens/diff_temperate_shapes.png) |
| 降雪・道路の上と車 | [snow_road](2026-12-04_monorail-gate-screens/snow_road.png) |
| 降雪・曲がりと T字 | [snow_shapes](2026-12-04_monorail-gate-screens/snow_shapes.png) |
| 4 倍: 梁と桁 | [zoom_gate_girder](2026-12-04_monorail-gate-screens/zoom_gate_girder_x4.png) |
| 4 倍: 手前の脚と車 | [zoom_truck](2026-12-04_monorail-gate-screens/zoom_truck_x4.png) |
| 4 倍: 梁と架線柱 | [zoom_rail_pole](2026-12-04_monorail-gate-screens/zoom_rail_pole_x4.png) |

## 推測・未確認事項

- モノレールの車両・駅・車庫は、この高架と合わせて見ていない。
- 高架の絵は地上の車両より後に描かれる。撮った場面の車（小さいトラック 1 種）では、手前の脚が車の手前に立つだけで、奥の脚が車に重なる所は見なかった。背の高い車や南北の道では確かめていない。
- 降雪の坂は撮ったが画像は載せていない。1 段の坂はゲームで見ていない。
- pak256 の道具（`tools/ami_way.py`）からの呼び出しは流していない。

## 結果どうしたか

#525 の PR。見た目の判断はユーザー（`check:user`）。
