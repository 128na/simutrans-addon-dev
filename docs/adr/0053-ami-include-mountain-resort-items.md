# ADR: AMI の範囲に v1.17「山あいの観光地」の景観の物を足す

> ステータス: Accepted (2026-12-27)。[ADR 0015](0015-ami-scope-back-to-iss.md) の「iss にある物」に、下の表の物の例外を足す。ほかの部分は有効のまま
> 由来: [#1504](https://github.com/128na/simutrans-addon-dev/issues/1504)・[#1492](https://github.com/128na/simutrans-addon-dev/issues/1492)・[洗い出しの記録](../records/2026-12-26_ami-scenery-mountain-resort.md)

## 背景と問題

v1.17 の題材は「山あいの観光地」で、今ある物で場面を作って足りない物を洗い出し、ユーザーが作る物を選んだ（2026-12-26）。選ばれた物の多くは iss に比較対象が無く、[ADR 0015](0015-ami-scope-back-to-iss.md) の範囲の外になる。物ごとに ADR を足すと同じ理由を何度も書くので、まとめて 1 本にする。

## 決定

次の物を AMI の範囲に入れる。名前・値・物の数・仕組みは、物ごとの issue で決める。

| 番号 | 物 | issue |
|---|---|---|
| 1 | 鳥居 | [#1504](https://github.com/128na/simutrans-addon-dev/issues/1504) |
| 2 | 温泉街の橋（朱の欄干・木） | [#1505](https://github.com/128na/simutrans-addon-dev/issues/1505) |
| 3 | 石灯籠・和風の街灯 | [#1506](https://github.com/128na/simutrans-addon-dev/issues/1506) |
| 4 | 雪と灯のある和風の旅館 | [#1508](https://github.com/128na/simutrans-addon-dev/issues/1508) |
| 5 | 湯けむり・足湯・源泉のやぐら | [#1509](https://github.com/128na/simutrans-addon-dev/issues/1509) |
| 6 | 社殿・手水舎 | [#1510](https://github.com/128na/simutrans-addon-dev/issues/1510) |
| 11 | 滝・岩場 | [#1512](https://github.com/128na/simutrans-addon-dev/issues/1512) |
| 12 | ロープウェイ（走らせる車両を含む） | [#1513](https://github.com/128na/simutrans-addon-dev/issues/1513) |
| 14 | 歩行者の吊り橋 | [#1514](https://github.com/128na/simutrans-addon-dev/issues/1514) |

- 番号は洗い出しの記録の表の番号。同じ版の「石の欄干・柵」([#1507](https://github.com/128na/simutrans-addon-dev/issues/1507)) と「ガードレール・落石よけ」([#1511](https://github.com/128na/simutrans-addon-dev/issues/1511)) は、道や歩道に付く壁・柵なので、ADR 0015 の「付く壁」の内として、この表に入れない
- 町家・茶屋、高い杉・和風の松、展望台（番号 7・10・13）は、この版では作らない
- 実在の社寺・旅館・会社の名前や形の写しは入れない（扁額・看板に実在の名前を書かない）

## 検討した代替案と却下理由

| 案 | 却下理由 |
|---|---|
| 物ごとに ADR を足す（ADR 0045・0052 の形） | 同じ題材・同じ理由の ADR が 9 本並ぶ |
| ほかの作者のアドオンで代える | 雪の積もる絵と夜の灯を持つ物がほとんど無く、鳥居・湯けむりは単独の物が無い（洗い出しの記録） |

## 影響・トレードオフ

- AMI の建物と飾りが増え、pak と描画の時間が増える
- ロープウェイは、AMI で初めて車両を持つことになる
