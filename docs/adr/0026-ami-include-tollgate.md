# ADR: AMI に料金所を入れる（ADR 0015 の「iss にある物」の線引きの例外）

> ステータス: Accepted (2026-12-18)
> 由来: [#690](https://github.com/128na/simutrans-addon-dev/issues/690)（ユーザーの依頼 2026-12-15「料金所（有人、ETC専用、出入口１車線ずつ、出口・入口専用2車線）の追加」）・[ADR 0015](0015-ami-scope-back-to-iss.md)・[ADR 0025](0025-ami-include-airport.md)

## 背景と問題

[ADR 0015](0015-ami-scope-back-to-iss.md)（2026-11-26）は、AMI の範囲を iss にある物に戻した。iss に比較対象も土台も無い物は範囲に入れない。

料金所の物は iss にも、pak128・SIS（標準にコード `tg` はあるが物は無い）・日本の pak（pak128.japan）・pak256 にも無い（2026-12-18 に、`toll`・`tollgate`・`tollbooth`・`gate`・`料金`・`ETC` で探した）。唯一 blender-poc の `bpoc_tollbooth`（building 1×1、ブースだけ）がある。ADR 0002・0008 は「移さない」と決めた。

## 決定

- **AMI に料金所を入れる。** ADR 0015 の線引き（iss にある物）の例外とする。空港（ADR 0025）と同じ扱いで、景観アドオンとして入れる。
- 理由はユーザーの決定（2026-12-18、#690。質問欄）:「作る。ADR に例外を書く」。
- 範囲は #690 の 4 通りだけ: ブースの種類（有人・ETC 専用）× 車線の使い方（1 車線ずつ・同じ向きの 2 車線）。ほかの道路の施設（停留所など）は ADR 0015・0016 のまま入れない。
- 入れる物は 4 物: `ami_tollgate_staffed_opposite`（有人・1 車線ずつ）・`ami_tollgate_staffed_same`（有人・同じ向きの 2 車線）・`ami_tollgate_etc_opposite`（ETC 専用・1 車線ずつ）・`ami_tollgate_etc_same`（ETC 専用・同じ向きの 2 車線）。名前は `ami_tollgate_<ブース>_<車線>`、景観の pak（`ami_scenery.pak`）に入れる。有人の札の文字は「一般」、ETC 専用は「ETC」（ユーザーの決定、2026-12-18。「一般」は 8〜10px では等倍でつぶれると伝えた上で「一般でok」）。作りは [docs/objects/tollgate.md](../../addons/ami/docs/objects/tollgate.md)。
- 料金所は見た目だけの物にする。本体に通行料の物は無い（`way_toll_*` は他プレイヤーの道路を走るときの課金）。
- **料金所は停留所の作り（building の `type=stop`・`waytype=road`。荷は扱わず `noinfo=1`）で入れる**。駅になる副作用（名前・名札・隣り合う料金所が 1 つの駅になる）は承知の上。理由: ユーザーの回答（2026-12-18、#690）「SIS など既存のアドオンと同じ」。SIS の標準（`refs/sis/standards/SIStandards.xlsx` の Road シート、コード `tg`＝料金所＝TollGate）は building 実装、pak128 の `parking.dat` は荷を扱わない道路の停留所、JP Historical の関所は道路をまたぐ門を停留所で作っている（2026-12-18 に確かめた）。
- ADR 0016 は停留所そのもの（バス停・荷役所）を外した決めなので、料金所の停留所の作りとは矛盾しない。
- 128 向けに作る。256 への対応は ADR 0015 のとおり今は進めない。

## 検討した代替案と却下理由

- 入れない（ADR 0015 のまま） → ユーザーが入れると決めた。
- 道路の way-object（向きは軸の 2 通りだけ。道路の壁・電柱と同居できない）・roadsign（駅にならないが、SIS の標準と違う） → 見本で比べ、ユーザーが「SIS など既存のアドオンと同じ」と答えたので採らない。
- 道路の脇の building（blender-poc 式） → 道路のタイルには置けず、車線をまたげないので料金所に見えない。

## 影響・トレードオフ

- ADR 0015 の線引きに、空港に続く 2 つ目の例外ができる。ほかの物を入れるときは、そのつど別の issue で範囲を決める。
- 料金所の dat・カタログ・訳・検査・見本を維持する物が増える。
- 再検討のきっかけ: 料金所の範囲が 4 通りを超えて広がりそうなとき。
