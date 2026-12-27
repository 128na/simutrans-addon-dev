# 新交通の作り（#1702）

日暮里・舎人ライナーのような、1 マス複線の軽い高架の新交通。軌道は monorail の高架の way で、1 マスが上下 2 本の走行路になる（車両オフセット量）。範囲と pak の分け方は [ADR 0061](../../../../docs/adr/0061-ami-add-guideway-transit.md)、案と寸法の経緯は[下見の記録](../../../../docs/records/2026-12-28_ami-guideway-survey.md)と[仮の試しの記録](../../../../docs/records/2026-12-28_ami-guideway-trial.md)。pak は `ami_guideway.pak` で、全部入りの `ami.pak` には入らない（`pack/build.py` の `KINDS`・`belongs`）。高架駅（#1703）がそろうまで配らない（`UNRELEASED`）。

| 名前 | 中身 |
|---|---|
| `ami_guideway_way` | 高架の軌道（中央の 1 本柱つき）。最高 60 km/h |
| `ami_guideway_nopillar` | 柱なしの軌道。交差点の上など、柱が立てられないマスに敷き分ける |
| `ami_guideway_car` | 車両（長さ 8・60 人・60 km/h）。白い車体に帯 1 本。自由に連結できる |

車庫は monorail の車庫（`ami_monorail_depot` など）を使う。値は `blender/ami_dat.py` の `GUIDEWAY_*`。桁が細いので床の下の物は切らない（`clip_below=0`）。高架の下の段数は pak128 の既定の 2 段。

## 敷き方

- 軌道は `車両オフセット量` を左側通行の地図で -16、右側通行で 16 にして敷く（スクリプトの `build_road` では `vehicle_offset` が量の 2 倍。-32・32）。`build_way` はオフセットを捨てる
- 両端の駅の手前に信号を置く
- 6 車線道路の中央に通すときは、交差点の中と両側の 2 マス（右折車線と導流帯の区間）を柱なしにする。分離帯のある直線は柱つきで収まる
- 曲がりは少なめに。角で車体の端が少し出る（手前の角で、車体の高さの半分ほど）
- 分岐は勧めない（T 字の絵は直線が交わる形で、描くだけ）
- monorail の車両と軌道につながる

## 絵の作り

- 寸法は `blender/guideway_dims.py`（高架駅 #1703 と共有）。形・色は `blender/guideway.py`。dat は `ami_dat.py` の `guideway_*_dat_text`
- シートの並びは ロープウェイの索の way と同じ（`ami_dat.py` の `ROPEWAY_WAY_COLS`）。行 0 が奥の絵、行 1 が手前の絵。車両は n・w・s・e・nw・sw・se・ne の 8 列
- 雪の絵は持たない（雪の上でも夏の絵）
- 直線と行き止まりは手前の絵（`front…`）を指さない（高架駅の手前の柵を隠すため。奥の絵が側壁も持つ。#1703）
