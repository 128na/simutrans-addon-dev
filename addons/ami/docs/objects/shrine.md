# 山の小さな神社の社殿と手水舎の作り（#1510）

鳥居と石段の先に置く名所の建物。範囲は [ADR 0053](../../../../docs/adr/0053-ami-include-mountain-resort-items.md)。案と寸法の経緯は[案の見本の記録](../../../../docs/records/2026-12-26_ami-shrine-ideas.md)。

| 名前 | 中身 | 費用 |
|---|---|---|
| `ami_temple_shrine_wood` | 流造の社殿。素木、緑青の銅板の屋根、千木と鰹木 | 600 cr |
| `ami_temple_shrine_red` | 入母屋造の社殿。朱塗りの柱と白い壁、檜皮の屋根、石段と高欄 | 800 cr |
| `ami_temple_chozuya_wood` | 手水舎。素木の四本柱に銅板の切妻 | 150 cr |
| `ami_temple_chozuya_red` | 手水舎。朱塗りの四本柱に檜皮の切妻 | 200 cr |

- 1×1 の名所の建物（`type=cur`・`passengers` は社殿が 4、手水舎が 0（[値の理由と測定](../../../../docs/records/2026-12-28_ami-visitor-passengers.md)。#1765）・`chance=0`。維持費は書かず、ほかの名所の建物と同じく本体の既定）。向きは 4 つ（正面が南・東・北・西）
- 雪の絵がある。夜は灯籠と足元の光が灯る
- 敷地は砂利と敷石で、植え込みで囲む。参道は歩道と[鳥居の標識](roadside.md#鳥居の標識の作り1595)（石段と雪は[鳥居の歩道](roadside.md#参道の鳥居の作り1504)）、周りは[木立](greenery.md)と組み合わせる

## 絵の作り

- 形は `blender/shrine.py`、色と部品は `blender/shrine_parts.py`、描く流れとシートの並びは `blender/wa_parts.py`。dat は `blender/ami_dat.py` の `shrine_dat_text`
- シートの列は向き、行は夏・雪の奥の絵と、夏・雪の足元の光（手前の絵・半透明）
- 足元の光が重なる地面は、光の色を先に引いて描く（`sheetlib.station_canopy._under_glow`）。そのままだと昼に地面が緑がかる。下の地面の色を変えると、光の不透明度が 1 段変わる画素が出る（2026-12-28、#1747）
- 手水舎の屋根と柱の実物の影は、敷地の角から出て升の端で四角く切れる。屋根・桁・柱は影を落とさず（`no_shadow`）、小さくして光の側へ寄せた見えない板と短い柱（`caster`）に落とさせる（2026-12-29、#1805）
- 雪の敷地は、本体の雪の地面の色にそろうように屋根の雪より明るくし、弱く発光させる
- 木・石・屋根の質感は `blender/wa_materials.py`（#1747）。木は白木の明るさを残すため、濡れと日焼けを付けない。銅板は一文字葺きの継ぎ目、檜皮は細かい段と明るい軒先、屋根の雪は段がうっすら透ける。朱塗りと白壁は元の材質のまま
- ゲーム内の見本は `ingame/shrine_sample.nut`（2 段上げた境内と石段、4 物の 4 向き）

## ゲームの画面

![素木の境内（昼・雪・夜・雪の夜）](../../../../docs/records/2026-12-27_ami-shrine/game_wood.png)

![朱塗りの境内（昼・雪・夜・雪の夜）](../../../../docs/records/2026-12-27_ami-shrine/game_red.png)

![社殿の 4 向き](../../../../docs/records/2026-12-27_ami-shrine/game_turns_shrine.png)

![手水舎の 4 向き](../../../../docs/records/2026-12-27_ami-shrine/game_turns_chozu.png)
