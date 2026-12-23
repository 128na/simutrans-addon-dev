# 高架下の建物の作り（#1183）

高架の下の地面に建てる 1 マスの小さい建物。`ami_viaduct_shop_a`・`ami_viaduct_shop_b`（店 2 種。1 マスに 2 軒）・`ami_viaduct_gate`（改札口）・`ami_viaduct_bicycle`（駐輪場）。範囲は [ADR 0036](../../../../docs/adr/0036-ami-include-viaduct-underside-buildings.md)。

## 絵と dat

- 絵は `tools/blender/sheetlib/viaduct.py`。正面を南に置いて作り、向きごとに回す。向きは店と改札口が 4（正面が南・東・北・西）、駐輪場が 2（列が東西・南北）
- シートの行は、夏・雪の奥の絵と、足元へこぼれる光（手前の絵。半透明）の夏・雪。右端の列は空き（`sheet_rows.py` の `VIADUCT_*`）
- 高さは地面から画面の 26px まで。AMI の高架の床の下面は地面から約 27px で、それより高い部分は床に隠れる。雪は、床に隠れない所だけに載せる
- 床は歩道 `ami_sidewalk_tile` と同じれんが。駐輪場は自転車を減らして大きく描く。裏と脇は軒ごとに壁の材料を変える。夜は看板の帯と店の中が光り、足元へ光がこぼれる
- `type=cur`・`passengers=0`・`chance=0`・`noconstruction=1`・`needs_ground=1`。費用は 1 マス 10 cr（盛土の建物と同じ）。8 配置にしない（地図の回転で崩れる。[way-addon.md](../../../../docs/reference/way-addon.md)）
- pak256 の dat（`src256/`）は書くが、絵は描いていない

## 高架の種類との重なり

線路・道路と超電導・チューブ式リニアの高架は、床が建物を覆う。跨座式・懸垂式モノレールと常電導リニアの高架は桁が細く、柱がマスの角に立つので、建物の角に柱が重なる（2026-12-24、OTRP v64。画像は [`1183_viaduct/kinds_posts_zoom.png`](../1183_viaduct/kinds_posts_zoom.png)）。この画像では屋根の奥の端が水平に切れているが、その後、在来線と跨座式・懸垂式モノレール・常電導リニアの高架は下を切らない設定（`clip_below=0`）にしたので、切れない（#1207。決まりは [way-addon.md](../../../../docs/reference/way-addon.md) の「床の下の切り取り」）。

## 置き方

公共事業者に切り替え、名所の建物の道具で、高架の下の地面に建てる。向きは初めは「ランダム」。橋脚を敷いたマスには建たないので、橋脚と交互に並べる。
