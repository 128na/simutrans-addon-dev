# 雪国の町の置き物の作り（#2188）

雪と暮らしている跡を足す、1 升の名所の建物。全体の案内は [AMI の README](../../README.md)。

## 雪囲い

| 名前 | 中身 |
|---|---|
| `ami_nature_yukigakoi_rope` | 雪つり（庭木に縄の円錐） |
| `ami_nature_yukigakoi_frame` | 丸太と板の三角の囲い。中の庭木が見える |
| `ami_nature_yukigakoi_screen` | 屏風形の板囲い |
| `ami_nature_yukigakoi_mix` | 組み合わせ |

- 絵は `blender/yukigakoi.py`。dat は草花の植え込みと同じ `greenery_dat_text`（列 = 向き 0〜3、行 = 夏・秋・冬・春・雪）
- 4 つの形を 1 物の 4 版にせず 4 物に分ける。本体は配置が 4 以下の建物を地図の回転で `(layout+3)&3` に回すので、版を形の違いに使うと、地図を回すと別の形に入れ替わる（`../simutrans` の `obj/gebaeude.cc` の `rotate_layout`）
- 冬（雪線の下）は、雪の載らない囲いを組んだ姿にする
- 裏庭に置く。手前側の並び（家の裏が見える側）で雪国と分かる助けになる
- 地図を回しても形は入れ替わらず、庭の向きだけが回る（4 向きをゲームで撮った。OTRP v64_3_1、2027-01-01）
