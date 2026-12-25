# 河原の建物の作り（#1332）

川の脇の平らな地面に建てる 1 マスの建物。`ami_riverbed_reed`（葦原）・`ami_riverbed_gravel`（丸石の河原）・`ami_riverbed_grass`（背の低い草むら）。範囲は [ADR 0039](../../../../docs/adr/0039-ami-include-riverbed-buildings.md)、経緯は[記録](../../../../docs/records/2026-12-25_ami-riverbed.md)。

- dat は `blender/ami_dat.py` の `riverbed_dat_text`。シートの列が向き（0〜3。絵の版の違い）、行 0 が夏・1 が雪。費用は盛土の建物と同じ
- 絵は `tools/blender/sheetlib/riverbed.py`。升の外の縁の直線と升ごとのくり返しを崩すため、版ごとに縁を出入りさせ、物を升の外へ少しはみ出させる
- ゲーム内の見本は `ingame/riverbed_sample.nut`。隣り合う升に違う向きを置く
