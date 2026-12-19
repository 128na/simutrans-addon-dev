# ADR: AMI の盛土の角を四角錐にした版は、名前の最後に `_pyramid` を付け、作りは `_closed` の版（ADR 0024）と同じにする

> ステータス: Accepted (2026-12-19)
> 由来: [#853](https://github.com/128na/simutrans-addon-dev/issues/853)（PR 856）・[ADR 0024](0024-ami-closed-diagonal-variant-naming.md)

## 背景と問題

盛土の法面の角（曲がり）は、辺の高さを隣の直線の楔と合わせた台の角で、斜めの稜線で折れる。これとは別に、外の角を高い角が頂点の錐、内の角を低い角が頂点の逆さの錐にした見た目の版が要るという依頼（#853）があった。曲がりの絵は dat のキーで way ごとに固定されるので、通常の物とは別の版の way にするしかない。[ADR 0024](0024-ami-closed-diagonal-variant-naming.md) は閉じた斜めの版の名前と作りを決めたが、角の形を変える版は範囲外で、`_pyramid` はそこに書かれていない。ADR 0024 は書いた後は編集できない（`docs/README.md`）ので、決めたことを新しい ADR に残す。

## 決定

- 角を四角錐にした版の名前は、通常の物の名前の最後に `_pyramid` を付けた `<物>_pyramid` にする。盛土 2 本（`ami_embankment_front_pyramid`・`ami_embankment_back_pyramid`）だけを作る。
- 作りは ADR 0024 の `_closed` と同じ。dat は通常の物のシートのセルを名前で指し、曲がり 4 セルだけを版の小さなシート（`<物>_pyramid.png`）に描く（`tools/blender/sheetlib/sheetlib.py` の `embankment_sheet(pyramid=True)`・`_emb_height(pyramid=True)`）。通常の物の絵と dat、`diag_*` は変えない。
- `_closed` と `_pyramid` は別の軸で、組み合わせた名前（`_closed_pyramid` など）は作らない。必要になったら新しい ADR で決める。

## 検討した代替案と却下理由

- 通常の物の曲がりを四角錐に置き換える: 通常の物は既に敷かれた地図の見た目を変えてしまう。通常の物を残す決定（ADR 0024）と合わない。
- `_closed` の版の中で曲がりの形も変える: 閉じた斜めに敷くかどうかと角の形の好みは別の選択で、1 つの名前に混ぜるとプレイヤーが選び分けられない。

## 影響・トレードオフ

- 盛土の way が 2 本、名前の訳が 2 組増える。メニューの盛土の欄に 2 つ増える。pak256 は way が 2 本増える。
- 再検討のきっかけ: 線路・道路などの角にも同じ形を足すとき。
