# ADR: AMI の 4 車線の輪の角のために、中央分離帯の版に back_divider を足す（ADR 0010 の「back_divider を作らない」を置き換える）

> ステータス: Accepted (2026-12-03)。[ADR 0010](0010-ami-divider-between-two-road-tiles.md) の版の構成のうち、`back_divider` を作らない決定を置き換える。0010 のほかの決定は有効
> 由来: [#498](https://github.com/128na/simutrans-addon-dev/issues/498)（ユーザーの判断 209）

## 背景と問題

[ADR 0010](0010-ami-divider-between-two-road-tiles.md) は、中央分離帯の版を `front_divider`・`center_divider`・`twin_divider` の 3 つにし、`back_divider` は「1 タイルの中心線の分離帯」に含めて作らないと決めた。

この構成では、4 車線の輪の北東の角で分離帯が 1 タイル途切れる。内の輪の角は壁 `back` のタイルで、そこに内側の壁と分離帯を一緒に描く物が無い（way-object は 1 タイルに 1 つ）。

## 決定

2026-12-03、ユーザーの判断 209（案「A back_divider を足す」）。

- `ami_wall_road_back_divider` を足す。奥の側壁と、手前の側の位置の分離帯を持つ。値は `front_divider` と同じ。
- 使いみちは、4 車線の輪の角。内の輪の角の `back` のタイルに重ねる。
- ADR 0010 の「分離帯は手前のタイルの奥の側壁の位置に立てる」は、`back_divider` だけは当てはまらない（奥の版のタイルに重ね、手前の側に立てる）。
- 1 タイルの中心線の分離帯（`single_divider`）を作らない決定は変えない。
- 今ある物の名前・値・絵は変えない。

## 検討した代替案と却下理由

- 角の途切れを直さず、v1 の制限に載せる → ユーザーが、版を足して直す方を選んだ。

## 影響・トレードオフ

- 版が 1 つ増え、訳・カタログ・256 版の dat も要る。
- 角に重ねると置き換えになり、両隣の壁の接続が切れるので、両隣の区間を角まで敷き直す。敷き方は [「中央分離帯の作り」](../../addons/ami/docs/objects/roadside.md)。
- 壁の無い 4 車線（`center_divider`）の輪の同じ角は、途切れたまま残る。
  - 追記（#513、2026-12-10、ユーザーの判断 330「案 A」）: 物を足さずに直した。外の北東の角に分離帯を敷かず、既存の壁 `ami_wall_road_center` を 1 つ重ねる（敷き方は [「中央分離帯の作り」](../../addons/ami/docs/objects/roadside.md)）。この ADR の決定（`back_divider` を足す）は変えない。
