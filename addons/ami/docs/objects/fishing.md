# 漁港の飾り（#1643・#1658）

網干し場・漁具の置き場・引き揚げた船の、1×1 の名所の建物（公共事業者が建てる。`passengers=0`・`chance=0`）。範囲に入れた理由は [ADR 0058](../../../../docs/adr/0058-ami-include-harbor-items.md)、置く所の決まりは [way-addon.md の「建物」](../../../../docs/reference/way-addon.md)。

## 物

| 名前 | 作り（`fishing.py`） | 足元 |
|---|---|---|
| `ami_fishing_net` / `…_net_grass` | 網干し場（丸太の架けに網を垂らす。`net_a`） | 舗装 / 草地 |
| `ami_fishing_pots` | 蛸壺と浮標（`gear_b`） | 舗装 |
| `ami_fishing_boxes` | 魚箱の山と浮子（`gear_a`） | 舗装 |
| `ami_fishing_wooden_boat` / `…_wooden_boat_grass` | 引き揚げた木の和船と巻揚機（`boat_a`） | 舗装 / 草地 |
| `ami_fishing_boat` | 引き揚げた沿岸の漁船（白い船体に青の線。`boat_c`） | 舗装 |
| `ami_fishing_banya` / `…_banya_grass` | 番屋（焼けた板壁と瓦の切妻。`fishing_sheds.py`。#1658） | 舗装 / 草地 |
| `ami_fishing_gear_shed` / `…_gear_shed_grass` | 漁具倉庫（あせた青緑の波板の片流れ、奥に網と浮子。`fishing_sheds.py`。#1658） | 舗装 / 草地 |

## 作り方と決めたこと

- 向き（layout）は物を 90 度ずつ回した物: 0 = 正面が南、1 = 東、2 = 北、3 = 西。行は夏・雪。
- 足元は 2 通り。舗装の版は「歩道（明るいコンクリート）」と色と目地がそろう絵、草地の版は透かし。建物の下の地面は草なので、透かしを舗装の中に置くと緑の四角が出る。そのため足元ごとに別の物にした（2026-12-27、#1643。進捗管理が画面で決めた）。
- 漁船は 1 マスにほぼ収まる最大の大きさ（長さ 8.5 単位。タイル 1 辺 = 10 単位）で、pak128 の `Fishing_Boat_1` より少し小さく見える。
- 雪は足元と物の上面に積もる。夜に光るのは番屋の窓 1 か所と漁具倉庫の間口の裸電球だけで、本体の夜に光る色（`window_dark`）で塗る（`fishing_sheds.py`・`fishing.py`。#1658）。

## 確かめ方

`ingame/fishing_sample.nut` で、温暖側と降雪側に 7 物を 4 向きずつ並べる。漁港の場面は `ingame/quay_sample.nut`（入江と岸壁の内側に置く）。使い方はそれぞれの先頭。
