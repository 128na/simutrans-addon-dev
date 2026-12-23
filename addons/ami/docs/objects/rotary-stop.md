# 停車枠の停留所の作り（#1181）

駅前ロータリー用の、上屋の無い道路の停留所。`ami_stop_rotary_bus`（1 マス 1 台の枠）・`ami_stop_rotary_taxi`（1 マス 2 台の枠）。範囲は [ADR 0035](../../../../docs/adr/0035-ami-include-road-stops.md)。使い方は [利用者向けの説明](../player-guide.md#駅前のロータリー)。

## 絵と dat

- 絵は白線の枠だけで、路面は塗らない（`tools/blender/sheetlib/rotary_stop.py`）。下の道路の路面と線がそのまま見えるので、道路の種類で路面は変わらない。寸法は 2 車線の道路の中央の両側に合わせた
- シートの列は、アイコン・カーソル・南北の直線・東西の直線。雪の絵は無い（夏と同じ。除雪した想定）
- `dims=1,1,48`（`ami_dat.py` の `rotary_stop_dat_text`）。配置 0〜15 は直線（偶数が南北、奇数が東西）。16〜47 は曲がりと斜めで、絵は空（`-`）。番号の決まりは [way-addon.md](../../../../docs/reference/way-addon.md) の「斜め・坂に建つ停留所」
- 値は `level=2`・1950 年から・旅客と郵便。`cost`・`maintenance` は書かない（本体が level と simuconf.tab から決める）。pak128 の medium のバス停と同じ level
- 曲がりに絵を持たせない理由: 曲がりと、斜めの階段の 1 マスは、本体が同じ番号を渡す。角の縞の版は、斜めに並べると縞が互い違いの波になった（2026-12-23、ゲームの画面）。ユーザーの決定は「角の縞をやめる」
- pak256 の dat（`src256/`）は書くが、絵は描いていない
- 画像は [全体（夏・雪・夜・右側通行）](../1181_rotary/ring.png)・[角の拡大](../1181_rotary/corners.png)・[斜めの連続](../1181_rotary/diagonal.png)・[ほかの道路の上](../1181_rotary/other_roads.png)・[メニュー](../1181_rotary/menu.png)

## ゲームで確かめた癖（2026-12-23、OTRP v64、`flat_1024_left_3.sve`）

- 直線・曲がり・斜めに建つ。T 字・十字は「No through station here!」、坂は「Stops on slope require a slope-capable descriptor!」
- バスは曲がりのマスを行き先にすると、曲がりで停まる
- 輪が口で切れていると、建てる順で駅が 2 つになる。駅の統合の道具（`tool_merge_stop`）で 1 つになる（試した保存データでは通った。統合できる距離は設定 `allow_merge_distant_halt` 未満で、既定の 2 では隣り合う駅だけ）
- 横断歩道のマスにも建ち、枠と縞が重なって見える
- 停車中のバスの後ろに並んだ街の車は、直線でも曲がりでも追い越さずに待つ。バスは追い越していく（一方通行の輪で、待ちのバス 1 台と通るバス 3 台、街の車を足しながら見た）
