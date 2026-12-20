# 調査: 旧描画位置の線路・壁・橋脚が精細化のラウンドの結果を引き継いでいるか（#1002）

（2026-12-20）

## 目的 / 発端

[#860 の洗い出し](2026-12-19_ami-refine-inventory.md)で、旧描画位置の線路・壁・橋脚（57 個）は、新と同じ部品を使うが引き継ぎを確かめていない物として残った（直す順 6）。#1002 で、引き継いでいるかを描画のコードと絵で確かめた。引き継いでいればラウンドは回さない。

## 分かったこと（事実）

### 判定: 57 個とも引き継いでいる

旧の線路の描く設定は、新の設定を写して基準面（`datums`）と手前への持ち分（`spill`）だけを替える（`addons/ami/blender/render.py` の `for _t in catalog.OLD_TRACKS` の行）。基盤・高架・橋・トンネル・架線つきの壁の設定は、`catalog.ALL_TRACKS`・`_WALL_TRACKS` の同じ繰り返しで新と旧の両方に作る。橋脚は同じ関数（`pier_sheet`・`pier_gate_sheet`）に基準面だけを替えて渡す。

| 物 | dat | 引き継ぎ | 根拠 |
|---|---|---|---|
| 旧の線路（在来線・直結・ラダー・スラブの通常・基盤・高架・橋・トンネル） | 44 | 引き継ぐ | 上の設定の写し、シートの画素の比べ、描き直し |
| 旧の壁・架線つきの壁 | 10 | 引き継ぐ | `TRACK_WALL_SKIN` を新と旧の両方に渡す、同上 |
| 旧の橋脚（1 本柱・高架用・門型） | 3 | 引き継ぐ | 1 本柱は `TRACK_PIER_SKIN`、高架用は `_BRIDGE_PIER_SKIN`、門型は `TRACK_GATE_SKIN` を新と同じ関数で使う、同上 |

57 個の dat の名前は [#860 の記録の付録](2026-12-19_ami-refine-inventory.md)の「旧描画位置」の 4 行。

[精細化の表](../reference/refine-picks.md)の線路・壁・橋脚の行との対応:

| 表の節 | 旧への届き方 | コード（`render.py`） |
|---|---|---|
| レール・まくらぎ・道床と砕石・雪の絵（在来線） | 届く（描かないと決めた行は旧も描かない） | 部品・肌・雪の肌は `TRACK_SETTINGS` の写し。汚れの帯の色はモジュールの定数 |
| 行き止まりの道床の延ばし方・高速線の道床の止める位置 | 届く | `_OLD_STOP` と `_EDGE_BED` の旧の鍵 |
| 高架の行き止まりの端の段 | 当てはまらない（旧は基準面を動かさないので段が元々出ない） | 端の削りの処理は共通 |
| 線路の基盤・高架・壁のコンクリートの肌、橋脚の材質（#78・#83・#659） | 届く | `TRACK_MAT_SKIN`・`TRACK_WALL_SKIN`・`TRACK_PIER_SKIN` |
| スラブ軌道のラウンド | 当てはまらない（本番に入れていない。新も旧も同じ） | — |
| 線路の種類違い（直結・ラダー。#922） | 届く（木まくらぎ・FFU には旧が無い） | 同じ設定の写し |
| 道路・路面軌道・路面表示・踏切・盛土・空港など | 当てはまらない（旧に無い物） | — |
| トンネルの内壁（#933） | 線路の旧の版がある（57 個の外）。旧も同じ繰り返しで描く | `TUNNEL_WALL_KINDS` の繰り返し |

### 今のシートは今のコードで描いた物

- 旧のシート 61 枚（トンネルの内壁 4 枚を含む）のうち 58 枚は、対応する新のシートと同じコミットで最後に更新されている。残る 3 枚（`ami_rail_ballast_old_tunnel`・`ami_rail_slab_old_tunnel`・`ami_wall_rail_old_twin_catenary_front`）は、旧だけの直し（#650）か、作った後に新と別のコミット（#26）のままの物。
- 旧の 11 対象（線路・基盤・高架・橋・トンネル・壁・架線つきの壁・橋脚 3 種）を描き直した（基盤の `single` の対象は壁のシートも書く）。違いは `ami_wall_rail_old_single.png` のアイコンとカーソルの 2 セルだけだった（`icons.py` を流していないための差）。

### 新旧のシートの比べ

旧のシートの全部（61 枚）を、同じセルの新を縦にずらして重ねる画素の比べに掛けた。片方だけが空のセルは無い。材質・部品・色・模様は、縦のずれで色まで一致した。基準面と持ち分で説明できる差は、旧が 1〜4px 上にある、斜めの縁で切られる位置が変わり端が 2〜4px 動く、高架の床版の手前の暗い 1 行が切れる、の 3 種類。画像の見比べは Opus のサブエージェントに任せた。

### 基準面で説明できない差（旧にだけ出る）

| 差 | 画像 |
|---|---|
| 線路の壁の左右の隅の縦の線が、新より最大 10px ほど下まで出る（`center` 以外の版と twin の架線つき） | [`sheet_wall_single_3.6_x8.png`](2026-12-20_ami-old-position-inherit-screens/sheet_wall_single_3.6_x8.png)（T 字のセル 3.6 の右の隅。左が新・右が旧） |
| 門型の橋脚の坂の版で、上の梁が新より 1〜2px 細い | [`sheet_pier_gate_1.7_x8.png`](2026-12-20_ami-old-position-inherit-screens/sheet_pier_gate_1.7_x8.png) |
| 急な坂（セル 1.7・1.8・5.5・5.7）で、旧のレールが新より薄い | [`sheet_ballast_5.7_x8.png`](2026-12-20_ami-old-position-inherit-screens/sheet_ballast_5.7_x8.png) |

壁の隅の差があるセルの数（旧の列 x=80・81・174・175 の下端が新より 5px 以上下のセル）: `back`・`back_catenary` 15、`front`・`front_catenary` 4、`single`・`single_catenary` 19、`twin_catenary_back` 9、`twin_catenary_front` 3、`center`・`center_catenary` 0。このうち通常の壁の dat が使うのは T 字・十字の 4 セル（3.6・3.7・3.9・7.5）。0.11・0.12・1.10〜1.13・4.10 は、架線つきの壁の分岐の追加画像の提供用（`ex_donors.dat`）だけが指す。2.11・2.12・2.14・3.11・3.12・3.14・6.10・7.10 は、どの dat も指さない。

### 壁の隅の差はゲームの等倍では気付かない

旧と新の `ami_wall_rail*_single` を、T 字 4 向きと十字で同じ並びに敷いて撮った（`addon_check` の OTRP、温暖と雪、`ami_rail_old.pak` を追加）。

- 等倍では、旧と新の見分けが付かない（[温暖](2026-12-20_ami-old-position-inherit-screens/game_temperate_x1.png)・[雪](2026-12-20_ami-old-position-inherit-screens/game_snow_x1.png)。左が旧・右が新）。
- 4 倍では、交差部の隅の 1px の縦の線が旧で数 px 長い（[温暖](2026-12-20_ami-old-position-inherit-screens/game_temperate_x4.png)・[雪](2026-12-20_ami-old-position-inherit-screens/game_snow_x4.png)）。同じような縦の線は新にもある。

ユーザーは新旧を並べたゲームの画像（等倍と 4 倍）を見て、壁の隅の差は直すと決めた（2026-12-20、「壁の隅を直す」）。この記録の PR では直さず、[#1006](https://github.com/128na/simutrans-addon-dev/issues/1006) で直す。門型の橋脚の梁と急な坂のレールの差は、そのままにする。

## 推測・未確認事項

引いた: `docs/reference/way-addon.md` の分岐と近い斜めの壁の切れ端の項（この 3 つには当たらない）

- ゲームで撮ったのは壁の `single` の版の T 字・十字だけで、架線つきの壁の分岐の追加画像、門型の橋脚の坂、急な坂のレールはゲームでは見ていない。
- 壁の隅の差が出る原因は、この調査では調べていない（#1006 で確かめる）。

## 確かめに使ったコマンド

`addons/ami` で:

```bash
python -X utf8 ../../tools/blender/render_parallel.py ami_rail_ballast_old ami_rail_ballast_old_base_single ami_rail_slab_old_elev_back ami_rail_concrete_old_bridge ami_rail_ladder_old_elev_front ami_rail_ladder_old_tunnel ami_wall_rail_old_front_catenary ami_wall_rail_old_twin_catenary_front ami_pier_rail_old ami_pier_rail_old_elev ami_pier_rail_old_gate
git status --short src
python -X utf8 pack/build.py
```

ゲームの撮影は `ingame/sample_parallel.sh`（`EXTRA_PAKS=dist/ami_rail_old.pak`）に、次の並びを敷く使い捨ての nut を渡した: 原点 (20,20) と降雪側 (532,20)。旧は y+0、新は y+9 の段に、x を 6 マスおきに T 字 `new`・`nse`・`nsw`・`sew` と十字を置き、`ami_rail_ballast`（旧は `_old`）に `ami_wall_rail_single`（旧は `_old_single`）を重ねた。

## 結果どうしたか

この PR では絵を変えていない。ラウンドは回さない。壁の隅の差は #1006 で直す。`addons/ami/blender/refine/round.py` の旧を対象にしない注記に理由とこの記録を足した。
