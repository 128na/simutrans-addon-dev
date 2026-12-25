# 調査/作業ログ: AMI の道路の路面に骨材の粒を入れた（#1350）

## 目的 / 発端

2026-12-25 のテストプレイの指摘「道路の路面がのっぺりして味気ない」と、路面表示の板の色が道路と違う（[#1350](https://github.com/128na/simutrans-addon-dev/issues/1350)）。#1217 の無地の路面を置き換える。

## 分かったこと（事実）

- 案は 3 つ（A: 骨材の粒と走行跡の縁のぼかし、B: A と補修の跡、C: 2 本のわだちと油の筋）。進捗管理が A を選んだ。

![案の比べ](2026-12-25_ami-road-surface-grain/samples.png)

- 粒を材質のまだらで作ると、縁の混ざった画素が青や赤紫に寄る（#1217）。描いた後に画素の明るさへ濃淡の表を足し、3 色を同じ 8 段に丸めると色みが出ない（`tools/blender/road_grain.py`）。
- 板の路面を透明にする方式は、下の道の線と雪が透けるので使えない。道路と板を同じ升の座標の表で引くと、画素がほぼ同じになる。

![板の境](2026-12-25_ami-road-surface-grain/marking_edge.png)

![本番の交差点](2026-12-25_ami-road-surface-grain/production_markings.png)

- 明るさは、画面（8 段に落とした後）で無地のときと同じ平均（幹線 約 40、高速 約 32）にそろえた。16 の段は縮小と夜で黒くつぶれるので使わない。
- 細い道の絵（`narrow_road.py`）は、坂の明るさを生活道路のシートの路面の中央値から取っていた。粒が入ると中央値が 8 段に丸まり、坂の陰影が変わったので、粒を入れる前の値を固定の表（`SLOPE_LIGHT`）にした。細い道のシートは変更前とバイト一致。

## 推測・未確認事項

- 256 の絵は描いていない。
- 遮断機が閉じた踏切、狭軌の踏切、地下道、1 車線の枝の道路は、ゲームの画面で見ていない。

## 確かめに使ったコマンド

`render_parallel.py`（全対象と、影響を受ける対象の描き直し）と `icons.py`、`render_snapshot.py` の `snapshot after` と `snapshot-git before origin/main` と `compare`。

## 結果どうしたか

#1350 の PR で反映した。決めた値と落とした案は [refine-picks.md](../reference/refine-picks.md) と [road.md](../../addons/ami/docs/objects/road.md)。
