# ADR: AMI の範囲に空港の貨物地区を足す

> ステータス: Accepted (2026-12-31。上屋は案 B。進捗管理が決めた（2026-12-26 の権限）)。[ADR 0060](0060-ami-include-airport-buildings.md)・[ADR 0064](0064-ami-include-large-airport-terminal.md) の空港の建物に足す
> 由来: [#2006](https://github.com/128na/simutrans-addon-dev/issues/2006)、[#2020](https://github.com/128na/simutrans-addon-dev/issues/2020)

## 背景と問題

AMI の空港には、貨物を受け入れる物が無い。大型の駐機場（`ami_air_stop_large`）は旅客と郵便だけを扱うので、それだけの空港では貨物機が荷を積めない。

## 決定

空港の貨物地区として、次の 4 物を範囲に入れる。

| 物 | issue | 状態 |
|---|---|---|
| 貨物上屋（`ami_airport_cargo_shed`） | [#2020](https://github.com/128na/simutrans-addon-dev/issues/2020) | 足した |
| 航空コンテナの置き場 | [#2021](https://github.com/128na/simutrans-addon-dev/issues/2021) | 足した |
| 貨物の積み込み車（ハイリフトローダー） | [#2021](https://github.com/128na/simutrans-addon-dev/issues/2021) | 足した |
| 燃料タンクと防油堤 | [#2022](https://github.com/128na/simutrans-addon-dev/issues/2022) | 足した |

### 貨物上屋

- 1×1 の付属の建物（`type=extension`・`waytype=air`・`enables_ware=1`・level 4）を 1 物だけ。並べると 1 棟に見え、端は閉じる。
- 形はゆるい切妻の青緑の屋根に越屋根。縮小しても旅客のターミナルと見分けられる。
- 値は pak128 の `Airport1990_Warehouse`（level 7）より小さくした。

### 仕組み

- 貨物は、駅が貨物を受け入れて初めて動く。受け入れるのは、`enables_ware` を持つ付属の建物か停留所が 1 つでも駅にあるとき。
- AMI の駐機場と上屋を同じ駅にすると、貨物機がその駐機場で荷を積み降ろしする（2026-12-31、OTRP v64_3_1 で鮮魚を運んで確かめた。画面は [airport.md の貨物上屋](../../addons/ami/docs/objects/airport.md#貨物上屋2020)）。
- トラックの停留所（pak128 の `CarStop`）も貨物を受け入れる。駐機場の隣に置いた空港は、上屋が無くても貨物が通る。
- 上屋が要るのは、トラックの停留所を置かない空港と、貨物の空港らしい景色を作るとき。
- 工場は、駅の広がり（pak128 は 2 升）に入る駅を使う。上屋も停留所も、工場から遠ければ荷は来ない。

## 検討した代替案と却下理由

- 平屋根の 1 物（高さ約 7.7m） → 灰色の屋根がターミナルに近く、縮小で見分けにくい。
- 切妻の上屋と事務所の 2 物 → 承認された範囲の物の数（4 物）を超える。
- 上屋を作らず、トラックの停留所で代える → 仕組みは足りるが、空港の貨物地区の景色が作れない。

## 影響・トレードオフ

- 駐機場より画面の手前側のすぐ隣に建てると、飛行機の大半が上屋の後ろに隠れる。奥の側では切れなかった（向き 0 で確かめた）。
- 夜の明かりの口は、1 升ごとに同じ間隔で並ぶ。
