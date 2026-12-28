# 歩道橋（階段）の作り（#1596）

地上から高架の歩道へ上がる、階段の歩道橋。`obj=bridge`、waytype は歩道と同じ船（`water`）。名前は `ami_sidewalk_bridge_stairs`、表示名は「歩道橋（階段）」。費用は 1 マス 20 cr（維持費 0.40）と登場の 1900 年は高架の歩道と同じ。長さは `max_length=6`。値は `blender/ami_dat.py` の `SIDEWALK_STAIRS_BRIDGE_VALUES`。

本番の確かめは[記録](../../../../docs/records/2026-12-27_ami-sidewalk-stairs-bridge.md)。

## 形の決定

案はスロープと白い柵、階段と白い柵、階段と化粧パネルの 3 つを描いて、階段と白い柵に決めた（#1596 のコメント）。スロープは 1 マスで 2 段上がるので急に見え、化粧パネルは高架の柵との境で切れる。

## 架かる所

架かる形と架からない形は、[way アドオンの決まりの「橋」](../../../../docs/reference/way-addon.md#橋)の「地上と高架の歩道をつなぐ橋」の行。

## 絵の作り

- 形・色は `blender/sidewalk_stairs_bridge.py`。床・基盤・躯体・柵・柱は、写しを作らず高架の歩道を描く `tools/blender/sheetlib/sidewalk.py` の関数を呼ぶ。自前は階段・側桁・点字ブロック・脚・地面の陰
- dat は `blender/ami_dat.py` の `stairs_bridge_dat_text`。シートの並びは吊り橋と同じ（谷の浅い絵の列は無い）
- 段の数は向きで変える（`FLIGHT_SEEN`・`FLIGHT_HIDDEN`。#1729）。低い側が手前の向き（蹴上げが見える）は 2 段上りが 14、1 段上りが 8。高い側が手前の向きは 7 と 4（細かくすると 1 段が 2 行以下になって網目に見える）。地上の歩道の 2 段の坂の階段は 16 段（`sheetlib/sidewalk.py` の `STAIR_STEPS`）
- 地面の陰は、反り橋・小橋の橋の下の影と同じ濃さ（`onsen_bridge.py` の `SHADOW_PEAK`）
- ゲーム内の見本は `ingame/sidewalk_stairs_bridge_sample.nut`
