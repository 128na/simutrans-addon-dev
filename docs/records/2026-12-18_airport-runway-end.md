# 空港の滑走路の端の建物 2 種の見本（2026-12-18、#831）

## 目的 / 発端

#689 の続き（段 4）。pak256 の `pak256_runway_overrun`（過走帯。3×4 升）と `pak256_approach_lights`（進入灯。1×4 升）を、景観アドオンとして AMI に入れる（ADR 0025 の範囲）。AMI には `type=extension` の飾りの建物の前例が無かった。

## 分かったこと（事実）

- 元は pak256 の `objects/airport/draw_airport_large.py`（`overrun_colour`・`approach_colour`・`approach_rows`・`_frames`・`_inverse`・`draw_light_row`。MIT、同じ著作者）。pak128 にも同じ役の `special_ALSF-2_DT_stop`（`type=extension`・`dims=1,2,4`・4 向き）がある。SIS・iss には無い（`sis/airport`・`iss/src` を探した）。
- 向きは要る。本体の `tool_station_building_aux`（`simtool.cc`）は、向きが決まっていると `desc` の layout を向きで引き、置く升は建物の左上、大きさは `get_size(rotation)`（向き 1・3 は縦横が入れ替わる）。過走帯の山形の標・末端の灯・進入灯の列は向きで絵が変わるので、`dims` の 3 つ目は 4（layout 0 = 滑走路が南・1 = 東・2 = 北・3 = 西）。
- 付属の建物は自分の駅（halt）に隣り合う升にしか建たない（向きが決まっていても `suche_nahe_haltestelle` が駅を探し、無ければ失敗）。AMI には air の駅の建物が無いので、見本では pak128 の `AirStop_AirportBlg` を過走帯の東隣に置いた。2 つ目（進入灯）は、1 つ目の建物が駅の一部になるので、それに隣り合えば建つ。
- 作り: 地面の印（舗装・路肩・黄色の山形・赤い末端の灯・柱の台）は平らな板、進入灯は柱・横木・灯の立体（`sheetlib/airport.py` の `airport_building_sheet`）。シートは 行 = 向き（雪は 4 行下）、列 = 升の番号（`y * 幅 + x`）。絵は奥の絵（`backimage`）だけ。灯は升の境をまたぐので、横木は升で切って境で途切れないようにした。
- `ingame/airport_runway_end_sample.nut` で、4 向きとも過走帯と進入灯が 1 回で建ち、滑走路の端と合った（温暖・雪）。
- ユーザーが見本を承認した（2026-12-18「このまま本番へ」。向き 4 通り・費用 30000／維持費 900・名前・灯の大きさ・山形の標の黄色の点は見本のまま）。

![4 向き × 温暖・雪（上から向き 0〜3。左が温暖、右が雪）](2026-12-18_airport-runway-end-screens/panel_games.png)

![向き 0・温暖の過走帯と進入灯（最近傍 3 倍）](2026-12-18_airport-runway-end-screens/panel_zoom_s.png)

## 推測・未確認事項

- 飛行機を走らせる確かめ、夜の絵は確かめていない（絵のための建物で、駅の拡張）。
- 山形の標の角に黄色の小さな点が 2 つある（pak256 の式どおり）。
- 灯の柱は 2.2m で、等倍では細く見える（pak256 の 2D の絵と同じくらいの大きさ）。
- 256 は dat だけ（`src256/`）。256 の絵は作らない（ADR 0015）。
- 費用・維持費は料金所と同じ（30000・900、level 1）。pak256 は本体の既定で値なし。

## 結果どうしたか

`sheetlib/airport.py` に建物の色関数と灯の立体を足し、`ami_runway_overrun`・`ami_runway_approach_lights` を登録した。#831 の PR を参照。
