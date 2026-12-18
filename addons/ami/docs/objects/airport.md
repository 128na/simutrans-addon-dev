# AMI の空港の道の作り

大型の誘導路・路肩・曲がりの外側の路肩の端の作り（[ADR 0025](../../../../docs/adr/0025-ami-include-airport.md)、#689）。全体の案内は [AMI の README](../../README.md)。文中の `blender/…`・`ingame/…` は `addons/ami/` の下、`sheetlib/…` は `tools/blender/sheetlib/` の下。

## 元と帰属

形と寸法は、pak256（`128-bit-net/pak256`）の大型空港（`objects/airport/draw_airport_large.py`、MIT。素材は CC BY-SA 4.0。同じ著作者）の形の関数を写した。pak256 の PNG は使わず、AMI の描画の仕組み（Blender）で描き直した（ADR 0025）。pak256 側の決まりは、pak256 の `docs/airport.md`（組み方）と `site/spec/air.md`、手本の調べは pak256 の `docs/records/2026-12-17_large-airport-parts.md`（pak256 の PR 620 までを写した。pak256 main 800e02d）。AMI の素材は CC BY 4.0 で配る。

## 物と値

| 名前 | waytype・system_type | 役割 | topspeed |
|---|---|---|---|
| `ami_taxiway_large` | `air`・0 | 大型の誘導路（3 升の幅の中央の升。飛行機が走る道）。直線は黄色の中心線、曲がりは弧、T 字・十字は中心から辺へ線、行き止まり・単独は升の辺で平らに切る | 25 |
| `ami_taxiway_shoulder_back` | `air`・0 | 誘導路の路肩（北側・西側の脇の升）。舗装を中央の升の側に寄せた帯（幅 8.8m）。絵のための別の道 | 10 |
| `ami_taxiway_shoulder_front` | `air`・0 | 同（南側・東側の脇の升） | 10 |
| `ami_taxiway_shoulder_outer_back` | `air`・0 | 曲がりの外側の路肩の端（北側・西側）。つながる向きが 1 つの升の絵が弧で、ほかの向きはふつうの路肩と同じ | 9 |
| `ami_taxiway_shoulder_outer_front` | `air`・0 | 同（南側・東側） | 9 |

- 値（`cost`・`maintenance`・`max_weight` 20・`intro_year` 1900）は pak256 と同じ（`blender/ami_dat.py` の `AIRPORT_NAME_VALUES`）。`topspeed` は 誘導路 > 路肩 > 路肩の端 の順。本体は道を引くとき、引いた先に今の道より速い道があればそのまま残し、つながる向きだけ足す（`bauer/wegbauer.cc` の `build_track`）。この順なら、路肩の端を路肩の 1 升目から引いても、その升は路肩のまま残る（Ctrl を押さずに引くとき。誘導路の升に路肩を通しても誘導路が残る）（pak256 の記録。AMI の見本 `ingame/airport_sample.nut` でも同じ順で敷く）。
- 縮尺は AMI も 1 升 = 26.4m（`tools/blender/sheet_dims.py` の `UNIT_M` 2.64 × 10 単位）で pak256 と同じ。誘導路の舗装 44m = 中央の升 26.4m + 両脇の路肩の升 8.8m ずつ。
- 曲がりの升（`ami_taxiway_large` の曲がりの 4 セル）の絵は、外側の弧を路肩の幅（8.8m）だけ広げてある。路肩の端を敷かない曲がり（AI の空港など）には、外側に路肩の色の縁が付く。

## 絵の作り

- `sheetlib/airport.py`（`airport_sheet`）。形は「升の中の点 (u, v) → 色（舗装・路肩・黄色・無し）」の関数で決め（pak256 の `taxiway_colour`・`shoulder_colour`・`outer_colour` を写した）、升を 200×200 の格子で見て、同じ色が続く所を 1 枚の板（地面の上 0.02）にまとめて描く。
- セルの位置と持ち分は歩道と同じ（`ROAD_CY`。オフセット `-64,-32`）。セルは直線・行き止まり・1 タイル・カーブ・T 字・十字（夏と雪）。坂・斜め・近い斜め・分岐の絵は持たない（air の道は坂に敷けない。pak256 の空港と同じ）。路肩の「単独（つながる辺なし）」のセルは絵が無い（`checks/check_cells.allow.txt` に控え）。
- 質感: 舗装・路肩・黄線は、AMI の道路の路面と同じ `noisy_material`（粒の細かさ 60）で、色の幅（暗い色・明るい色。舗装 0.55〜1.55 倍、路肩 0.78〜1.25 倍、黄線 0.85〜1.10 倍）をノイズで混ぜる（`sheetlib/airport.py` の `_GRAIN`。2026-12-18、べた塗りだったのをユーザーの指示で変えた）。行き止まりの末端は pak256 の丸めをやめ、道路の端と同じに平らに切る（同じ指示）。共通の描画（`core.py`・`road_parts.py` など）は変えていない。
- 雪の絵: 路肩は雪色、舗装は雪をかぶった青灰、黄色の線は薄れた黄（`sheetlib/airport.py` の `_RGB`。2026-12-18、ユーザーが見本で確かめた）。pak256 の空港は気候の絵を持たない地面の印だが、AMI の歩道・道路・盛土と同じく雪の絵を持つ。
- アイコンの地の色は、空港専用のマゼンタ（`blender/icon_info.py` の `WAY_BG["air"]`）。dat の waytype `air` が、ほかの waytype の色相から 20 度以上離れる（`docs/objects/icons.md`）。左上の字は「空」。速度の札に出る 9 のために `blender/icon_font.bdf` に 9 の字を足した。

## 組み方

pak256 の組み方と同じ順（pak256 の `docs/airport.md`）。見本は `ingame/airport_sample.nut`（曲がり 4 向き。温暖・雪）。

1. 大型の誘導路を引く（曲がりの升から腕の向きへ）。
2. 両脇に誘導路の路肩を引く。路肩は、誘導路の升の上には通さない（通すと誘導路の升に横の向きが足され、路肩と誘導路がつながる）。内の隅は、2 つの腕の内側の路肩が出会う升が、丸みの絵になる。
3. 曲がりの外側は、曲がりの升の外側が路肩の幅だけ弧に広がる。曲がりの升の両隣（外側の脇）の 2 升に、**曲がりの外側の路肩の端**を 1 升ずつ引く。引くのは、腕に沿った外側の路肩の 1 升目から曲がりの升の側へ 1 升で、弧の端が路肩につながる。物は、中央の升に対する脇の側で選ぶ（北側か西側なら `_back`、南側か東側なら `_front`）。

## 確かめていないこと・今回の範囲の外

- 滑走路・エプロン・端の飾り・灯・標識は、ADR 0025 のとおり別の issue（要るかはユーザーの判断）。
- 256 版は作らない（ADR 0015。pak256 が AMI の空港を取り込むかは pak256 側の別の判断）。
- 夜の絵、飛行機を走らせる確かめは、この issue では確かめていない（絵のための道で、飛行機の道は pak256 と同じ値）。
