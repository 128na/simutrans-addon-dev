# AMI の片持ちの架線柱に、木柱の版を足した（#1535）

## 目的 / 発端

[#1535](https://github.com/128na/simutrans-addon-dev/issues/1535)。[#1499](https://github.com/128na/simutrans-addon-dev/issues/1499) の架線柱はコンクリートの丸柱だけなので、ローカル線や古い電化区間に合う木柱の片持ちを足す。形・値・名前は進捗管理が決めた。

## 足した物

`ami_wall_rail_woodpole_back_catenary`・`ami_wall_rail_woodpole_front_catenary`・`ami_wall_rail_woodpole_twin_catenary` の 3 つ。

- 値は今の片持ちと同じ（費用 4000・維持費 100・1900 年・速さ 1050、斜め 2 本用は 1051）。
- 絵は片持ちと同じ部品で、柱の材質だけを `addons/ami/blender/render.py` の `skin` で替えた。土台（`tools/blender/sheetlib`）は変えていない。
- 斜め 2 本用は専用のシートを持たず、奥と手前の版のシートを借りる。

## 色

並べたのは、源泉のやぐらの暗い木（`onsen.py` の `GREY_WOOD_DK`）、木の小橋の桁（`onsen_bridge.py` の `LOG_LOW`）、やぐらの暗い木を明るくした 2 案の計 4 案。灰色がかった焦げ茶に合い、既存の材質でもある、やぐらの暗い木にした。小橋の桁は赤みが強い。

道路の電柱は木ではなくコンクリートの柱（`sheetlib/sidewalk.py` の `_M_SW_POLE`）なので、色の手本にならなかった。

## 絵とファイルの比べ

| 見た物 | 結果 |
|---|---|
| 奥と手前の版の形（256px 角のマスごとに、絵のある画素を比べた） | アイコンのマスを除く全部のマスで、コンクリートの版と同じ |
| 足す前からある `src/`・`src256/` のファイル | `ex_donors.dat`（木柱の 2 物の行が増えた）を除き、全部バイトで同じ |
| `ami_wall_rail_pole_{back,front}_catenary`・`ami_wall_rail_gate_{back,front}_catenary`・`ami_wall_rail_wire_catenary` の描き直し | バイトで同じ |

## 本体が自分で選ぶ架線

`128na/simutrans` の `OTRP-KUTAv6`（`c0e87f65a`）の `obj/wayobj.cc`・`simtool.cc`・`player/ai_goods.cc` を読み、ゲームで名前を渡さずに架線の道具を使った（`pick.nut`。起動してすぐに流す。道具は最後に使った架線を覚えるので、見本を敷いた後では結果が変わる）。

- `default_oberleitung` は、いちばん速い架線。1050・1051 は 1101 より遅いので選ばれない。保存データの架線が見つからない場面は、ゲームでは試していない。
- `get_overhead_line` は、名前の並びで最初の架線。木柱の版を入れる前も後も `curved_pylon_lgv`（pak128）だった。
- 詳しい決まりは [rail.md の「壁の無い線路の架線」](../../addons/ami/docs/objects/rail.md#壁の無い線路の架線1499)。

重ねたときの置き換わり（ゲーム）:

| 先に張った物 | 上から引いた物 | 残った物 |
|---|---|---|
| コンクリートの片持ち | 木柱の片持ち | コンクリート。Ctrl を押すと木柱 |
| 木柱の片持ち | コンクリートの片持ち | 木柱。Ctrl を押すとコンクリート |
| コンクリートの片持ち | 柱なし | 柱なし |
| 架線つきの壁 | 木柱の片持ち | 架線つきの壁 |

## ゲームで見た結果

`sim-WinGDI64-OTRPv64.exe`、`flat_1024_left_3.sve`。

- コンクリートの版とのつなぎ目（東西・南北の複線）: 線の高さがそろい、切れ目は無い。
- 直線・斜め・曲がり・坂（1 段と 2 段、南北と東西）・T字・十字・踏切・駅: 柱の並びと線は、コンクリートの版と同じ。
- 雪: 茶色の柱がはっきり見える。
- 夜: 柱は草より暗い影絵に見え、木の色は分からない（柱 16,12,16、草 24,40,16 の前後）。坂の日陰の面では目立ちにくい。雪の夜は、はっきり見える。
- 3/4・1/2 の縮小: 木とコンクリートを見分けられる。
- 電車: 奥の柱は車両の後ろに、手前の柱と腕は車両の手前に描かれる。

見ていない物: 地図を回した向き、高い建物の隣（撮ったときは工事中だった）、256。

## 検証マップの空き

物が増えて、検証マップ（`ingame/checkmap.py`）の「全部の物が変わった版」が 31 段に収まらなくなった。斜張橋の見本 `stayed` は 42×16 マスなのに既定の枠（100×90）で数えられていたので、`ingame/catalog.py` の `EXTENT` に実寸を書いた。空き段は 3 段から 8 段に増えた。

## 画像

木柱とコンクリートのつなぎ目（3.5 倍）:

![昼・雪・夜・雪の夜のつなぎ目](2026-12-27_ami-wood-pole-catenary/joint.png)

昼（等倍）:

![直線・斜め・曲がり・坂・分岐・踏切](2026-12-27_ami-wood-pole-catenary/day.png)

雪・夜・雪の夜（等倍）:

![雪と夜](2026-12-27_ami-wood-pole-catenary/snow_night.png)

縮小（3/4・1/2）と、電車が通るコマ（等倍）:

![縮小](2026-12-27_ami-wood-pole-catenary/zoom_out.png)

![電車が通るコマ](2026-12-27_ami-wood-pole-catenary/train.png)

アイコンとカーソル（上がコンクリート、下が木柱。5 倍と 2 倍）:

![アイコンとカーソル](2026-12-27_ami-wood-pole-catenary/icons.png)

## 確かめに使ったコマンド

`addons/ami` で流す。見本の全体を木柱で敷くときは、`ingame/catenary_pole_sample.nut` の写しで、1 つ目の `use("pole")` を `use("woodpole")` に、その後の `use("gate")` を `use("pole")` に替える（コンクリートの片持ちが x の +100 に並ぶ）。

```bash
GAME_DIR=<検証用のフォルダ> PORT=47512 NUT=../../docs/records/2026-12-27_ami-wood-pole-catenary/pick.nut bash ingame/game.sh
PORT=47512 NUT=<写した見本> bash ingame/game.sh RUN
PORT=47512 bash ingame/game.sh STOP
```
