# AMI の駅の上屋・駅舎・跨線橋の作り

在来線の駅の 3 物の作り（#1330）。範囲に入れた理由は [ADR 0038](../../../../docs/adr/0038-ami-include-station-buildings.md)、遊ぶ人向けの建て方は [player-guide.md](../player-guide.md#駅の上屋駅舎跨線橋)。文中の `ingame/…`・`blender/…`・`checks/…` は `addons/ami/` から、`tools/blender/…` はリポジトリの直下から数える。

## 物と値

| 名前 | 種類 | 配置 | 費用 | 維持費（月） | level | 容量 | 描くモジュール（`tools/blender/sheetlib/`） |
|---|---|---|---|---|---|---|---|
| `ami_rail_platform_canopy` | `stop`・`track` | 16 | 1200 cr | 36 cr | 2 | 64 | `station_canopy.py` |
| `ami_rail_footbridge` | `stop`・`track` | 16 | 1200 cr | 36 cr | 2 | 64 | `station_bridge.py` |
| `ami_rail_station` | `extension`・`track` | 4（入口が南・東・北・西） | 1000 cr | 36 cr | 2 | 64 | `station_house.py` |

- 値は pak128 の式にそろえた: 費用は level × 600 cr（付属の建物は 500 cr）、維持費は level × 18 cr（どちらも dat の値。維持費は、地図の 1 か月の長さで変わる）、容量は level × 32。屋根の無い低いホームは level 1（600 cr・18 cr・32）。level 2 は、pak128 の屋根のある小さい駅 `train_small_station_early` と 1 マスの駅舎 `Almuthof_StationBlg` と同じ
- 3 物とも旅客と郵便を扱い、登場年は低いホームと同じ 1900 年。`ami_rail.pak` に入る
- 配置の番号は低いホームの 0〜15 と同じ（[platform.md](platform.md)）。平地の直線だけ
- 共通の色と材質は `station_parts.py`。トタンの赤さび色は上屋と跨線橋、薄緑の鉄骨も両方、クリーム色は駅舎と跨線橋で共通にして、1 つの駅に見せる

## 決まり

- 1 マスに駅の建物は 1 つなので、跨線橋はホーム・階段・橋の半分を 1 マスにまとめた `stop` にする（本体の `simtool.cc` の `tool_station_aux` が前の建物を置き換える。コードの読み、2026-12-25）
- 駅舎（`extension`）は隣に駅が無いと建たないので、ホームの後に建てる。駅舎は 4 配置なので、後からホームを足しても面は変わらない（本体の `simtool.cc` の `tool_station_aux`。コードの読み、2026-12-25）
- 手前の面の屋根（`frontimage`）は、止まっている車両の後に描かれる。屋根が線路に寄って高いと、車両の側面が隠れる。軒の内端が線路の中心から 2.70・高さ 2.66（タイル 1 辺 = 10）では車両がほぼ隠れ、3.10・2.38 で窓が出た（pak128 の車両。2026-12-25、#1320）
- 上屋の軒の縁は、雪でも赤さび色のまま残す。縁まで白くすると、雪の地面と見分けられない（2026-12-25、ゲームの画面で比べた）
- 跨線橋が線路に落とす影は半透明の黒（濃さ 88）で、奥の絵の地面に置く。シートは RGBA になる。アイコンとカーソルは不透明にするので、影を外す（`blender/icons.py`）
- 跨線橋は、本体が高さを数える奥の絵の上端が y22（2 段）で、手前の絵の上端は y9。2 段上の高架は引けてしまい、橋と重なる見込み（コードの読み。ゲームでは試していない）。遊ぶ人には、上に高架を引かないように書いた
- 夜は、駅舎と跨線橋の窓、灯り、自動販売機、階段の口が本体の特殊色で灯る

## 確かめ方

- `ingame/station_sample.nut`: 東西と南北の相対式の駅、駅舎の 4 向き、上屋 1 マス・2 マス、低いホームとの並び、列車の停車。温暖側と降雪側に敷く
- 箱 1 段に収まるかは `checks/check_depot.py`（跨線橋は背が高いので、奥の絵の上端が y17 より下かだけを見る。上屋と駅舎は、はみ出してよい画素の数を決めてある）
- dat のキーが指すセルは `tests/test_station_dat.py`
- 画像（OTRP v64、等倍、2026-12-25）: [夏](../1330_station/summer.png)・[雪](../1330_station/snow.png)・[夜](../1330_station/night.png)・[南北の線路](../1330_station/north_south.png)・[入口が北の駅舎](../1330_station/house_north.png)
