# 湯けむり・足湯・源泉のやぐらの作り（#1509）

温泉街の通りや広場に置く名所の建物。範囲は [ADR 0053](../../../../docs/adr/0053-ami-include-mountain-resort-items.md)。案は[見本の記録](../../../../docs/records/2026-12-26_ami-hot-spring-ideas.md)から選んだ。

| 名前 | 中身 | 費用 |
|---|---|---|
| `ami_footbath_gable` | 瓦の切妻の足湯。石の湯船、檜の腰掛け、藍の暖簾と提灯 | 150 cr |
| `ami_footbath_pavilion` | 木の皮の方形屋根の四阿の足湯。四方から腰掛ける | 150 cr |
| `ami_onsen_derrick` | 高い木組みの源泉のやぐら。はしごと湯を受ける桶 | 150 cr |
| `ami_onsen_wellhouse` | 石垣の上の湯小屋ふうのやぐら。湯気抜きの小屋根と木の樋 | 200 cr |
| `ami_onsen_spring` | 岩で囲んだ湯口。敷地の全面は塗らず、湯口のまわりの砂利と石畳だけを描くので、草や雪の上にそのまま置ける | 10 cr |

- すべて 1×1、`type=cur`・`passengers=0`・`chance=0`。向きは 4 つ。維持費は書かない（旅館と同じ）
- 湯気は手前の絵の 8 コマ（`animation_time=200` ミリ秒）。色は 3 段で、雪の日は青みの灰。特別な色を使わないので夜は本体が暗くする
- 256 の絵は描いていない（`src256/` は dat だけ）

## 絵の作り

- 形と湯気は `blender/onsen.py`。瓦屋根・提灯・低木は `blender/wa_parts.py`。dat は `blender/ami_dat.py` の `onsen_dat_text`
- シートの列は向き、行は 0 = 夏の奥、1 = 雪の奥、2〜9 = 夏の湯気のコマ、10〜17 = 雪の湯気のコマ。位置合わせは旅館と同じ（-64,-96）
- 足湯の湯気は屋根の面の上を通さず、棟の向こうから上げる（瓦に貼り付いたひもに見える）
- ゲーム内の見本は `ingame/onsen_sample.nut`

## ゲームの画面

![通り（昼・雪・夜・雪の夜）](../../../../docs/records/2026-12-27_ami-hot-spring/game_street.png)

![4 向きと縦の通り](../../../../docs/records/2026-12-27_ami-hot-spring/game_turns.png)

画面の条件と重さの値は[記録](../../../../docs/records/2026-12-27_ami-hot-spring.md)。
