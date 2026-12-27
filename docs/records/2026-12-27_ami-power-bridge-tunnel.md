# AMI の送電線の橋と地下の本番（#1523）

## 目的 / 発端

[#1523](https://github.com/128na/simutrans-addon-dev/issues/1523) の 3 つの PR の 2 つ目。275kV の橋（川や谷を越える径間）と、地下（坑口と洞道）を足した。案は[見本の記録](2026-12-26_ami-power-lines-ideas.md)、範囲と値は [ADR 0055](../adr/0055-ami-include-power-lines.md)、作りは [power.md](../../addons/ami/docs/objects/power.md)、地上の線は[1 つ目の記録](2026-12-27_ami-power-lines.md)。

## 分かったこと（事実）

OTRPv64・pak128・`flat_1024_left_3` で確かめた。

- 橋 6 本（1 段・2 段の谷を東西と南北、平地からを東西と南北）と、地下 3 本（東西・南北・枝分かれ）を敷き、どれも両端の電線が同じ送電網になった（`powerline_x.is_connected`）
- pak128 の道具は変わらない: `PowerBridge` を線の無い坂・線をつないだ坂・平地に、`PowerTunnel` を線の無い坂・線をつないだ坂に敷き、`ami_power.pak` を入れた時と入れない時で、1 手ごとの建設費と維持費の増え方が同じ。6 か所の画面の画素の違いは 0（下の表と、[比べに使った台本](2026-12-27_ami-power-bridge-tunnel/pak128_tools.nut)）
- 地下の変電所の道具（pak128）は、AMI を入れても `PowerTunnel` を敷く。AMI の坑口と洞道の維持費が 40 のままだと、本体が維持費の最も低いトンネルを選ぶので AMI の物になる所だった（レビューで `simtool.cc` と `bauer/tunnelbauer.cc` を読んで分かった。40 の状態はゲームで試していない）。710 に直してから、[台本](2026-12-27_ami-power-bridge-tunnel/underground_substation.nut)で発電所の下に建てて `PowerTunnel` になるのを見た。下の表と画面は 40 のときに撮った（`PowerBridge`・`PowerTunnel` の道具の結果には効かない）
- `PowerBridge` は 2 段の坂には架からない（AMI の有無に関係ない）。AMI の橋は架かる
- 見本の dat の落とし穴: 橋の奥の絵が空だと、本体は 2 段の坂でも 1 段の絵を使う（`descriptor/bridge_desc.cc` の `get_start`）。奥にも手前と同じセルを書いて直した
- 橋の線は、隣のマスの建物・木立の奥と手前に正しく重なった。真下のマスに旅館と木立を置いた谷には架けられなかった（本体は、真下の建物が橋までの高さに収まらないと断る。`bauer/brueckenbauer.cc` の読み）
- 橋を外すと、端に pak128 の `Powerline` の鉄塔が残る。坑口を外すと、275kV の坂の鉄塔が残る
- 読み込みの確認（`ingame/beta_check.sh`、`ami_power.pak` だけ）は 8 物で ok

| 手 | 建設費（画面の単位） | 維持費の増え方 |
|---|---|---|
| `PowerBridge`、線の無い 1 段の坂 | 4200 | 8700 |
| `PowerBridge`、`Powerline` をつないだ坂 | 4200 | 8650 |
| `PowerBridge`、平地 | 4900 | 10150 |
| 平地の橋を外す | 6125 | -10050 |
| `PowerTunnel`、線の無い坂 | 6000 | 16800 |
| `PowerTunnel`、`Powerline` をつないだ坂 | 6000 | 15400 |

（`ami_power.pak` の有無で同じ値）

## 見本から変えた所

形・寸法・色は見本のまま。

- 洞道: 東西の向きで手前に来ていた高い壁を奥へ移し、中のケーブルが見えるようにした。曲がり・T 字・十字の絵を足した（見本は直線の絵で代用）
- 坑口: 横に張るがいしを灰色にし、上を向くケーブルの端（白）と見分けられるようにした。雪の屋根は周りの雪と同じ明るさにした
- 洞道の way に、坂の鉄塔の絵を足した（坑口を外した跡のため）

検証マップ（`ingame/checkmap.py`）は、全部の物が変わった版で区画の段が足りなくなった（自己テストが失敗）。1 升の幅を 13 から 12（`beta_check.nut` の `COL_DX` と同じ）に詰めた。新しい幅の地図をゲームに敷いてはいない。

## ゲームの画面

![2 段の谷を東西に越える橋（昼）](2026-12-27_ami-power-bridge-tunnel/bridge_ew.png)

![谷を南北に越える橋（昼。左が 2 段、右が 1 段）](2026-12-27_ami-power-bridge-tunnel/bridge_ns.png)

![谷の底の建物・木立と橋の重なり](2026-12-27_ami-power-bridge-tunnel/bridge_buildings.png)

![平地から立ち上がる橋](2026-12-27_ami-power-bridge-tunnel/bridge_flat.png)

![橋（雪）](2026-12-27_ami-power-bridge-tunnel/bridge_snow.png)

![橋（雪の夜）](2026-12-27_ami-power-bridge-tunnel/bridge_snow_night.png)

![東西の坑口（昼）](2026-12-27_ami-power-bridge-tunnel/portal_ew.png)

![南北の坑口（昼）](2026-12-27_ami-power-bridge-tunnel/portal_ns.png)

![坑口（雪）](2026-12-27_ami-power-bridge-tunnel/portal_snow.png)

![坑口（夜）](2026-12-27_ami-power-bridge-tunnel/portal_night.png)

![洞道（地下の表示。直線・曲がり・T 字）](2026-12-27_ami-power-bridge-tunnel/underground.png)

![3/4](2026-12-27_ami-power-bridge-tunnel/game_34.png)

![1/2](2026-12-27_ami-power-bridge-tunnel/game_half.png)

![橋を外した跡](2026-12-27_ami-power-bridge-tunnel/removed_bridge.png)

![坑口を外した跡](2026-12-27_ami-power-bridge-tunnel/removed_portal.png)

![pak128 の橋（AMI の送電線を入れた状態）](2026-12-27_ami-power-bridge-tunnel/pak128_bridge.png)

![pak128 の地下（同じ）](2026-12-27_ami-power-bridge-tunnel/pak128_tunnel.png)

![道具の窓（特別建築物）](2026-12-27_ami-power-bridge-tunnel/toolbar.png)

## 弱点

- 平地から立ち上がる橋は、端のマスの中で電線が上がるので、折れて見える
- 橋を外すと、端に pak128 の `Powerline` の鉄塔が残る
- 口が奥を向く坑口（南・東が高い坂）は、口が見えず、台と鉄塔だけになる

## 推測・未確認事項

- 保存データに知らない名前の送電線の橋・トンネルがあると、維持費の安い AMI の橋（30）に置き換わりうる（コードの読み。試していない）
- 電力の消費、高架との交わり、洞道の十字の絵（ゲームの中）、地図の回転、256、本家 125.0.1 は見ていない

## 確かめに使ったコマンド

```bash
# addons/ami で
python -X utf8 ../../tools/blender/render_parallel.py ami_power_275_bridge ami_power_275_tunnel ami_power_275_under
python -X utf8 pack/build.py
GAME_DIR=<検証用のフォルダ> PORT=47503 NUT=ingame/power_bridge_sample.nut bash ingame/game.sh
SNOW=1 PORT=47503 NUT=ingame/power_bridge_sample.nut bash ingame/game.sh RUN
# pak128 の道具の比べ（EXTRA_PAKS を付けた時と付けない時）
GAME_DIR=<検証用のフォルダ> PORT=47503 PAK=dist/ami_rail.pak EXTRA_PAKS=dist/ami_power.pak NUT=../../docs/records/2026-12-27_ami-power-bridge-tunnel/pak128_tools.nut bash ingame/game.sh
PORT=47503 PAKS=dist/ami_power.pak GAME_DIR=<検証用のフォルダ> bash ingame/beta_check.sh
```

夜と地下の表示は、起動したゲームの表示の設定の窓（「明るさ」を 4、「地下表示モード」）で切り替えた。

## 結果どうしたか

[#1523](https://github.com/128na/simutrans-addon-dev/issues/1523) の 2 つ目の PR にした。変電設備は 3 つ目の PR で作る。
