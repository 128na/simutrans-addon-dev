# 送迎の駐車場とタクシー待機場の作り（#1457）

平らな地面に建てる 1 マスの名所の建物 7 つ。送迎の駐車場 `ami_parking_car_a`・`_car_b`・`_car_c`・`_car_empty`（3 台・2 台・1 台・空き）と、タクシー待機場 `ami_parking_taxi_a`・`_taxi_b`・`_taxi_empty`（4 台・3 台・空き）。範囲は [ADR 0051](../../../../docs/adr/0051-ami-include-pickup-parking.md)。

生け垣の雪（#1489。2026-12-26）は、舗装の側の 1 列だけに低めに載せる。3 列すべてに載せると、地面の雪と同じ白で生け垣の縁が欠けて見えた。

- dat は `blender/ami_dat.py` の `parking_dat_text`。シートの列が枠の向き（0〜3）、行は 夏の奥・夏の手前・雪の奥・雪の手前。費用は高架下の建物と同じ 10 cr
- 絵は `tools/blender/sheetlib/parking.py`。版は向きでなく別の物に分ける（向きを版に使うと、置く向きを選べない）
- 手前の絵は、夜に白線がうっすら見えるための半透明の線だけ
- 持ち主は公共事業者。坂に建てると地面が平らになる（2026-12-26 に `tool_build_house` で確かめた）
- ゲーム内の見本は `ingame/parking_sample.nut`
