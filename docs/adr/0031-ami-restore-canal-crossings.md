# ADR: AMI は水路の踏切（跳ね橋）7 個だけ配布に戻す。運河・景観の運河・船の車庫は配らない

> ステータス: Accepted (2026-12-21)
> 由来: [issue #1056](https://github.com/128na/simutrans-addon-dev/issues/1056)・[ADR 0022](0022-ami-stop-distributing-canal.md)（一部を置き換える）

## 背景と問題

ADR 0022 は、運河の物 10 個（運河 2・船の車庫・水路の踏切 7）を配らないと決めた。その理由は、運河が無いと踏切の意味が薄いことと、踏切の絵に AMI の運河が描き込まれていることだった。

その後、次のことが分かった（2026-11-22 に確かめた。[crossing.md](../../addons/ami/docs/objects/crossing.md)）。

- 本体は踏切を waytype の組と速さだけで選ぶので、AMI の道路・線路が pak128 の運河や歩道（`ami_sidewalk*`。waytype が water）を横切る所でも、この踏切が選ばれる。踏切を配らないと、そこには pak128 の跳ね橋（塔のある昇開橋）が出て、道路の速さも下がる（#1056 の確認）。
- v1.0 の保存データで道路が運河を渡っていたとき、v1.2 では運河が歩道に置き換わり、踏切の絵が歩道と道路のものになる（#1047 の確認）。

2026-12-21、ユーザーが「踏切 7 個を戻す」と決めた。

## 決定

- 水路の踏切 7 個（`ami_crossing_<rail_ballast|rail_concrete|rail_ladder|rail_slab|road_local|road_general|road_expressway>_canal`）を配布に戻す。`catalog.NOT_DISTRIBUTED` から外す。pak は `ami_extra.pak`。
- 運河（`ami_canal`・`ami_canal_scenic`）と運河の船庫（`ami_canal_depot`）は、ADR 0022 のとおり配らない。
- 踏切の下地の運河の絵（`src/ami_canal.png`）は、dat を持たない中間物として `src/` に置く。pak に入らない。描き直しで同じ絵が出る（`render.py` の `SHEETS` と `render_after.py` の順）。写したセルの控え（`*.road_cells.txt`）を `check_crossing.py` が見る。
- 下地の水面の色は、pak128 の運河（`canal_020`・`canal_030`）の青灰に合わせる。踏切は pak128 の運河の上に敷く前提にする。
- 橋の形は、低い跳ね上げ式のまま戻す（2026-12-21、ユーザーの決定。昇開橋に寄せる作り直しはしない）。
- pak128 の線路・道路が運河を渡る所と、歩道と道路が交わる所にも AMI の跳ね橋が出る。これは受け入れる（#117・#166 で受け入れ済み。2026-12-21 に再確認）。

## 検討した代替案と却下理由

- 運河も戻す → 運河は pak128 のものがあり、AMI の運河は配らないというユーザーの決定（2026-12-16）を変えない。
- 踏切の描画の中で運河のセルだけを `work/` に描き、`src/` に置かない → 変更が大きく、写したセルの控えの検査の作りも変わる。
- 橋の形を昇開橋に寄せる → 作り直しが大きい。ユーザーが今の形でよいとした。

## 影響・トレードオフ

- `src/` に dat の無い PNG（`ami_canal.png`）が残る。`catalog.SCALED_TARGETS` に入る（256 で描く対象）。
- pak256 が呼ぶ名前・定義・描く関数は変わらない。縁の半透明を切る処理は引数 `cut_edges`（既定は切らない）にして、AMI だけが使う。
