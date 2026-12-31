# 送迎の駐車場とタクシー待機場の作り（#1457）

平らな地面に建てる 1 マスの名所の建物 7 つ。送迎の駐車場 `ami_plaza_parking_car_a`・`_car_b`・`_car_c`・`_car_empty`（3 台・2 台・1 台・空き）と、タクシー待機場 `ami_plaza_parking_taxi_a`・`_taxi_b`・`_taxi_empty`（4 台・3 台・空き）。範囲は [ADR 0051](../../../../docs/adr/0051-ami-include-pickup-parking.md)。

生け垣の雪（#1489。2026-12-26）は、舗装の側の 1 列だけに低めに載せる。3 列すべてに載せると、地面の雪と同じ白で生け垣の縁が欠けて見えた。

- dat は `blender/ami_dat.py` の `parking_dat_text`。シートの列が枠の向き（0〜3）、行は 夏の奥・夏の手前・雪の奥・雪の手前。費用は高架下の建物と同じ 10 cr
- 絵は `tools/blender/sheetlib/parking.py`。版は向きでなく別の物に分ける（向きを版に使うと、置く向きを選べない）
- 手前の絵は、夜に白線がうっすら見えるための半透明の線だけ。雪の日は積もった分だけ線を消すので、ほとんど光らない（雪の上で光らせない。#1660）
- 雪は通路を薄くしてわだちを透かし、区画の中と縁石の足もとを濃くする（#1660）
- 持ち主は公共事業者。坂に建てると地面が平らになる（2026-12-26 に `tool_build_house` で確かめた）
- ゲーム内の見本は `ingame/parking_sample.nut`

## 大型車の駐車場の作り（#2109）

普通車の駐車場と同じ 1 マスの名所の建物 5 版 `ami_plaza_parking_truck_a`（3 台）・`_b`（2 台）・`_c`（1 台）・`_empty`（空き）・`_light`（照明の柱）。範囲は [ADR 0078](../../../../docs/adr/0078-ami-include-rest-area.md)。

- 絵は `tools/blender/sheetlib/parking_truck.py`（版は `KINDS`、車は `TRUCKS` の表）。縁石・生け垣・舗装・白線・雪・夜の線は `parking.py` を使い、並べて 1 つの駐車場に見えるようにする
- 車の大きさは、走る pak128 のトラックに合わせる（長さ 5.2 前後。実寸の比ではなく、ゲームの車両の絵に合わせる）。枠は辺に直角で 1 マスに 3 つ
- dat は普通車と同じ `blender/ami_dat.py` の `parking_dat_text`。費用は普通車の駐車場と同じ
- 運転台は白を主にする。原色の運転台を続けると、長い列で縞に見える
- 斜め（60 度、2×1 マス）の枠は、置ける長さが 2 マス単位になるので採らなかった（ADR 0078）

## 立体駐車場の作り（#2097）

自走式の立体駐車場の名所の建物 2 物。鉄骨の `ami_plaza_parking_tower_steel`（2×1 マス）と、RC の `ami_plaza_parking_tower_rc`（2×2 マス）。範囲と、名所の建物にした理由は [ADR 0075](../../../../docs/adr/0075-ami-include-parking-tower.md)。

- 絵は `tools/blender/sheetlib/parking_tower.py`。車の形は平置きの `parking.py` を使い、同じ大きさにする。階の高さは街のビルと駅の建物に合わせる
- dat は `blender/ami_dat.py` の `parking_tower_dat_text`。向き 4 つは出入口の向き（南・東・北・西）で、置く人が選ぶ
- シートの列は（向き × 向きの中のマス）、行は 夏の奥・雪の奥・夏の灯り・雪の灯り
- 字の表示は等倍で読めないので描かない（「P」の看板だけ）。満空は緑の灯り、出口は矢印
- 停留所を先に作ってから建てると、駅名に物の名前が付かない

