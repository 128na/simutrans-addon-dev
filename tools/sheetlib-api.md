# 描く道具を外から使う口

AMI の描く道具を、このリポジトリの外（pak256.LongScale の `tools/ami_way*.py`）から使うときの境を決める文書（[#553](https://github.com/128na/simutrans-addon-dev/issues/553)）。寸法のキーと描き分けのキーの意味は [README.md](README.md) にあり、ここには「どれが外に出す口か」と「変えるときの決まり」を書く。

下の一覧は、pak256 の `5d66771c`（使っている AMI は `caf31a43`）の `tools/ami_way.py`・`ami_way_blender.py`・`ami_way_hooks.py` と `infra/` の JSON を読み、このリポジトリの `a60bfe3e` と照らしたもの（2026-12-09）。描いて確かめてはいない。`tools/build_ami256.py`（AMI の物を丸ごと 256 で組む道具）が使う口は、ここには入れていない。

## 変えるときの決まり

口は「[口の一覧](#口の一覧)」に載っている物だけ。載っていない名前は、`R.名前`（`sheetlib/__init__.py` は `_` で始まる名前も出す）やモジュールのグローバルで引けても中の物で、断りなく変わる。

- 口は、足すのは自由。引数やキーを足すときは、書かなければ前と同じ絵・同じ dat になるようにする。
- 口の名前・引数・戻り値・キーの意味・出力の置き場を変える、または消す PR は、マージの前に pak256 の側へ知らせ、この文書も同じ PR で直す。
- 口の既定の絵が変わる直しも、同じく知らせる。
- pak256 は AMI の版をコミットで固定しているので、知らせが無くても手元の絵はすぐには変わらない。版を上げるときに、この一覧と、下の「[口でない所の差し替え](#口でない所の差し替え)」が当たるかを確かめる。
- 外から使う側が新しい名前を使い始めるときは、先に起票して口にする。中の関数の差し替えは、口ができるまでのつなぎにする。

## 口の一覧

### 呼び出しの前提

| 口 | 中身 |
|---|---|
| 今の場所（cwd） | 出力と作業ファイルの根。256 は `src256/`・`work256/` |
| `SHEET_PAK_SIZE`・`SHEET_BLENDER`・`SHEET_SLOTS`・`SHEET_SLOT_DIR` | [sheet_settings.py](blender/sheet_settings.py) の値 |
| `SHEET_DIMS` | 寸法の JSON。`sheetlib` の import より前に入れる。キーは [README.md の「寸法の設定」](README.md#寸法の設定) の全部が口 |
| `addons/ami/blender/render.py` の import | 読み込むだけなら何も描かず、描き分けを `R.TRACK_PROFILES`・`R.ROAD_PROFILES` に登録する |

### `tools/blender/`

`render.R`（= `sheetlib`）から引く名前。

| 口 | 使い方 |
|---|---|
| `TRACK_PROFILES`・`ROAD_PROFILES` | 手本の辞書を写し、新しい名前で登録する（手本の辞書は書き換えない） |
| `track_sheet(profile)`・`road_sheet(style)` | 登録した名前のシートを描く |
| `tunnel_sheet(kind, profile, sheet, label, road_profile, mat_skin, clearance, slope_cut)` | 坑口 |
| `pier_sheet(sheet, datums, label, across, anchor, cy, top_drop, diag_k, style, mat_skin)` | 橋脚 |
| `canal_sheet(sheet, label)` | 運河 |
| `depot_sheet(sheet, kind, work, way)` | 車庫。`way(layout, snow)` の戻り値は [README.md の「寸法の設定」](README.md#寸法の設定) の `depot_sheet` の項 |
| `run_targets(sheets, default_targets)`・`sheet_path(name)`・`WORK` | 描く入口、シートのパス、作業の場所 |
| `Datum(drop, 0)`・`FLAT` | 基準面。`datums` は `{"bed": …, "rail": …}` |
| `ROAD_CY`・`ROAD_BASE_DROP`・`DIAG_EDGE` | 道路の橋脚を AMI と同じ位置に置くための値 |

そのほかのモジュール。

| 口 | 使い方 |
|---|---|
| `render_slots.SlotPool(dir, slots)`（`try_acquire()`・枠の `release()`）・`render_slots.kill_children_with_parent()` | 描画の枠を AMI と分け合う |
| `sheet_settings.SLOT_DIR`・`sheet_settings.SLOTS` | 上に渡す値 |

### 描き分けのキー

pak256 が使っているキー。意味は [README.md の「共通とアドオンの設定の分け方」](README.md#共通とアドオンの設定の分け方) とその後の節。キーの全部の一覧は `sheetlib/core.py` の `TRACK_PROFILE_KEYS`・`ROAD_PROFILE_KEYS` で、ここに無いキーを使い始めるときは、この表に足す。

| 使い方 | キー |
|---|---|
| 書く（線路） | `sheet`・`datums`・`ex_switches`・`front_row`・`bed_fills`・`diag_widths`・`bake_walls`・`mono_gate`・`mono_gate_ends`・`wall_sheet`・`wall_only`・`snow`・`groups`・`cat_mast`・`wall_label`・`snow_skin` |
| 書く（道路） | `sheet`・`prefix`・`front_row`・`center`・`label`・`open_tee`・`paved_edge`・`road_curb`・`edge_line`・`switch_diag`・`ex_switches`・`bake_walls` |
| 読む | `groups`・`spill`・`label`・`mono_gate`・`snow_skin` |

### `addons/ami/blender/`

pak256 は AMI の物を手本にするので、`sheetlib` だけでなくここにも頼っている。

| 口 | 使い方 |
|---|---|
| `render.R`・`render.catalog` | 上の道具の入口 |
| `render.TRACK_WALL_SKIN`・`TRACK_PIER_SKIN`・`ROAD_MAT_SKIN`・`CANAL_LABEL` | AMI と同じ材質と字 |
| `catalog.profile(名前)` | AMI の物の名前から描き分けの名前を引く |
| `catalog.DEPOTS`（要素の `name`） | 車庫の一覧 |
| `ami_dat.dat_text(name, sheet, front=…)`・`bridge_dat_text(name, base, sheet)`・`tunnel_dat_text(name, base, sheet)`・`pier_dat_text(name, sheet)`・`wall_dat_text(name, sheet, catenary=…, tram=…)`・`depot_dat_text(depot)` | dat の本文。`SHEET_PAK_SIZE=256` で呼ぶ |
| dat の本文の形 | 1 行 1 キー。`obj=`・`name=`・`copyright=` の行と、絵の参照 `シート名.行.列`（`シート名` は渡した名前）。pak256 はこれを書き換える |
| `icons.py` と `ICONS_CONFIG` | [icons.md の「ほかのアドオンから使う」](../addons/ami/docs/objects/icons.md#ほかのアドオンから使う532)（pak256 はまだ使っていない） |
| 手本にする物の名前 | `ami_road_local`・`ami_road_trunk`（`_bridge`・`_elev_single`・`_tunnel`）・`ami_rail_ballast`（`_bridge`・`_elev_single`・`_tunnel`）・`ami_pier_rail`・`ami_pier_road`・`ami_canal`・`ami_monorail_straddle`（`_elev_center`・`_tunnel`）・`ami_tram`・`ami_tram_catenary`・`ami_wall_rail_center_catenary`・`ami_rail_depot`・`ami_road_depot`・`ami_canal_depot`・`ami_monorail_depot`・`ami_tram_depot` |

## 口でない所の差し替え

pak256 が中の物を差し替えている所。ここに挙げた中の名前は口にしない。

### 口があり、pak256 の側で置き換えられる

どれも描き比べていないので、同じ絵になるかは未確認。

| pak256 の差し替え | 代わりの口 | 要る版 |
|---|---|---|
| `halve_sheet`（車庫の床の way を半分に縮めた写し） | `depot_sheet` の `way` の戻り値の 6 つ目（セルの画素数）。拡大した形を 1px 縮める処理はしない | 今の固定の版にある（[#545](https://github.com/128na/simutrans-addon-dev/pull/545)） |
| `cut_tunnel_hood`（`render_cell` を包んで坑口を奥と手前に分け、坂で切る） | `tunnel_sheet` の `clearance`・`slope_cut=True` | [#572](https://github.com/128na/simutrans-addon-dev/pull/572) 以後 |
| `depot_icons`（車庫のアイコンとカーソルを自前で作る） | `icons.py` と `ICONS_CONFIG` | [#563](https://github.com/128na/simutrans-addon-dev/pull/563) 以後 |
| `UNIT_M = 2.64` の写し | `sheet_dims.UNIT_M` | 今の固定の版にある |

### 口がまだ無い

| pak256 の差し替え | 触っている中の物 | 状態 |
|---|---|---|
| `snow_gate_top`（門の梁の上面を雪にする） | `monorail_gate_fills` の部品の名前 `mono_pier` と材質の中身、`MONO_SNOW_RGB` | [#560](https://github.com/128na/simutrans-addon-dev/issues/560) で口にする（部品の名前が変わる予定） |
| `narrow_tunnel_floor`（坑口の中の床を狭める） | `_tunnel_sheet` のグローバル `box`（寸法が `(TILE, 0.01)` の呼び出し） | 起票していない |
| `shift_tram_poles`（路面軌道の架線の直線の柱をずらす） | `catenary_parts` の `_tram_supports`（戻り値の 5 つ組）・`_VIEWER` | 起票していない |
| `canal_bank`（運河の岸の道を足す） | `canal` の `canal_build`・`_shell`・`ROAD_STYLE`・`_SNOW`・材質の関数 | 起票していない |
| `drop_forced_switches`（両側通行の道路の dat から分岐の追加画像を外す） | `ami_dat` の出力の行 | AMI の側の不具合は [#536](https://github.com/128na/simutrans-addon-dev/issues/536) |

`cut_tunnel_hood` を残したまま版を上げる場合は、`render_cell` と床の `box` の名前は `a60bfe3e` にも残っている（コードの読み。描いて確かめていない）。

縁石の道路の路側線と角、跨座式の門を両端に置く差し替えは、[#552](https://github.com/128na/simutrans-addon-dev/issues/552)・[#550](https://github.com/128na/simutrans-addon-dev/issues/550) の口に置き換わり、pak256 の `5d66771c` には残っていない。
