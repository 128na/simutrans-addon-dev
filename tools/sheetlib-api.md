# 描く道具を外から使う口

AMI の描く道具を、このリポジトリの外（pak256.LongScale の `tools/ami_way*.py`）から使うときの境を決める文書（[#553](https://github.com/128na/simutrans-addon-dev/issues/553)）。寸法のキーと描き分けのキーの意味は [README.md](README.md) にあり、ここには「どれが外に出す口か」と「変えるときの決まり」を書く。

下の一覧は、pak256 の `5d66771c`（使っている AMI は `caf31a43`）の `tools/ami_way.py`・`ami_way_blender.py`・`ami_way_hooks.py` と `infra/` の JSON を読み、このリポジトリの `a60bfe3e` と照らしたもの（2026-12-09）。描いて確かめてはいない。`tools/build_ami256.py`（AMI の物を丸ごと 256 で組む道具）が使う口は、ここには入れていない。

## 変えるときの決まり

口は「[口の一覧](#口の一覧)」に載っている物だけ。関数は、載っている引数だけが口。載っていない名前と引数は、`R.名前`（`sheetlib/__init__.py` は `_` で始まる名前も出す）やモジュールのグローバルで引けても中の物で、断りなく変わる。

- 口は、足すのは自由。引数やキーを足すときは、書かなければ前と同じ絵・同じ dat になるようにする。
- 次の PR は、本文の「pak256 への影響」の節に、改名・削除した物の名前、口の変更（絵や既定値が変わるならその中身）、pak256 の呼び元を grep した結果を書く。口を変える PR は、この文書も同じ PR で直す。
  - 物を改名する、または消す。
  - 口の名前・引数・戻り値・キーの意味・出力の置き場を変える、または消す。
  - 同じ指定のまま、口の関数で描く形や、寸法・描き分けのキーの既定値（`sheetlib` の値と、`addons/ami/blender/render.py` が上書きする値の両方）が変わる。
- それ以外の AMI の物の見た目の改良（手本の描き分けや材質を変える）は、書く対象にしない。pak256 は AMI の版をコミットで固定しているので、版を上げるときに描き比べて気づく。
- 版を上げるときは、下の「[口でない所の差し替え](#口でない所の差し替え)」が当たるかも確かめる。
- 外から使う側が新しい名前・引数・キーを使い始めるときは、先に起票して、この一覧に足す。中の関数の差し替えは、口ができるまでのつなぎにする。

## 口の一覧

### 呼び出しの前提

| 口 | 中身 |
|---|---|
| ディレクトリの並び | `addons/ami/` と `tools/blender/` がリポジトリの中のこの位置にある |
| 描くときの今の場所（cwd） | 出力と作業ファイルの根。256 は `src256/`・`work256/` |
| dat を書くときの呼び方 | Blender でない Python で、cwd を `addons/ami/blender` にして `ami_dat`・`catalog` を import する |
| `SHEET_PAK_SIZE`・`SHEET_BLENDER`・`SHEET_SLOTS`・`SHEET_SLOT_DIR` | [sheet_settings.py](blender/sheet_settings.py) の値 |
| `SHEET_DIMS` | 寸法の JSON。`sheetlib` の import より前に入れる。キーは [README.md の「寸法の設定」](README.md#寸法の設定) の全部が口 |
| `addons/ami/blender/render.py` の import | 読み込むだけなら何も描かず、描き分けを `R.TRACK_PROFILES`・`R.ROAD_PROFILES` に登録する |

### `tools/blender/`

`render.R`（= `sheetlib`）から引く名前。

| 口 | 使い方 |
|---|---|
| `TRACK_PROFILES`・`ROAD_PROFILES` | 手本の辞書を写し、新しい名前で登録する（手本の辞書は書き換えない） |
| `track_sheet(profile)`・`road_sheet(style)` | 登録した名前のシートを描く |
| `tunnel_sheet(kind, profile, sheet, label, road_profile, mat_skin, clearance, slope_cut)` | 坑口。`kind` は `"track"`・`"expressway"`、`road_profile` は名前か辞書、`clearance` は m でなく描く単位（m は `UNIT_M` で割る） |
| `pier_sheet(sheet, datums, label, across, anchor, cy, top_drop, diag_k, style, mat_skin)` | 橋脚 |
| `canal_sheet(sheet, label, water=None)` | 運河。`water` は水面の色（(lo, hi, ramp)。省けば `_M_WATER`。AMI は pak128 の運河の色を渡す。#1056） |
| `depot_sheet(sheet, kind, work, way)` | 車庫。`way(layout, snow)`（`layout` は 0 = 南・1 = 東）の戻り値は [README.md の「寸法の設定」](README.md#寸法の設定) の `depot_sheet` の項 |
| `run_targets(sheets, default_targets)`・`sheet_path(name)`・`WORK` | 描く入口、シートのパス、作業の場所。`run_targets` は `--` の後の対象の名前を描き（`--` が無ければ `default_targets`）、後が空・名前でない引数・知らない名前・0 件では終了コード 0 以外で止まる（[#573](https://github.com/128na/simutrans-addon-dev/issues/573)） |
| `Datum(drop, 0)`・`FLAT` | 基準面。描き分けの `datums` は `{"bed": …, "rail": …}` |
| `ROAD_CY`・`ROAD_BASE_DROP`・`DIAG_EDGE` | 道路の橋脚を AMI と同じ位置に置くための値 |

そのほかのモジュール。

| 口 | 使い方 |
|---|---|
| `render_slots.SlotPool(directory, total)`（`try_acquire()`・枠の `release()`）・`render_slots.kill_children_with_parent()` | 描画の枠を AMI と分け合う |
| `sheet_settings.SLOT_DIR`・`sheet_settings.SLOTS` | 上に渡す値 |
| `sheet_dims.UNIT_M` | 描く道具の 1 単位の長さ（m） |
| `sheet_rows.WAY_FRONT_ROW` | 手前の絵の行（描き分けの `front_row` に渡す値。pak256 は今 `4` を直に書いている） |

### 描き分けのキー

pak256 が使っているキー。意味は [README.md の「共通とアドオンの設定の分け方」](README.md#共通とアドオンの設定の分け方) とその後の節。そこに説明の無い `prefix`（道路の作業ファイルの名前の頭）・`datums`（基準面）・`switch_diag`（斜めの分岐の絵）は、`sheetlib` のコードが正。キーの全部の一覧は `sheetlib/core.py` の `TRACK_PROFILE_KEYS`・`ROAD_PROFILE_KEYS`。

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
| `catalog.profile(名前)` | AMI の物の名前から描き分けの名前を引く。架線の描き分けは、その後ろに `_catenary` を足した名前（路面軌道） |
| `catalog.DEPOTS`（要素の `name`） | 車庫の一覧 |
| `ami_dat.dat_text(name, sheet, front=…)`・`bridge_dat_text(name, base, sheet)`・`tunnel_dat_text(name, base, sheet)`・`pier_dat_text(name, sheet)`・`wall_dat_text(name, sheet, catenary=…, tram=…)`・`depot_dat_text(depot)` | dat の本文。`SHEET_PAK_SIZE=256` で呼ぶ |
| dat の本文の形 | 1 行 1 キー。`obj=`・`name=`・`copyright=` の行と、絵の参照 `シート名.行.列`（`シート名` は渡した名前） |
| dat のキー | pak256 が行を差し替える `intro_year`・`topspeed`・`cost`・`maintenance`・`way`・`pillar_distance`・`waytype`（行が無いと pak256 が止まる）。車庫の床に読む `image[s][0]`・`image[e][0]`（雪は `[1]`）と、値の形 `シート名.行.列,x,y` |
| `icons.py` と `ICONS_CONFIG` | [icons.md の「ほかのアドオンから使う」](../addons/ami/docs/objects/icons.md#ほかのアドオンから使う532)（pak256 はまだ使っていない） |
| 手本にする物の名前 | `ami_road_local`・`ami_road_trunk`（`_bridge`・`_elev_single`・`_tunnel`）・`ami_rail_ballast`（`_bridge`・`_elev_single`・`_tunnel`）・`ami_pier_rail`・`ami_pier_road`・`ami_canal`（配らないが定義は残す。#680）・`ami_monorail_straddle`（`_elev_center`・`_tunnel`）・`ami_tram`・`ami_tram_catenary`・`ami_wall_rail_center_catenary`・`ami_rail_depot`・`ami_road_depot`・`ami_canal_depot`（同じ）・`ami_monorail_depot`・`ami_tram_depot` |

### `addons/ami/` の検査

| 口 | 使い方 |
|---|---|
| `check_icons.py [src のディレクトリ]`（[#591](https://github.com/128na/simutrans-addon-dev/issues/591)） | アイコン・カーソルの検査。引数なしは全部を 1 本で流す。終了コードは 0 = 通った・1 = 落ちた（出力の形は変えない） |
| `check_icons.py --shard i/n` | dat の名前（対象。`render_parallel.py` の対象の名前と同じ）を名前順に並べて連続で n 個に割り、i 番目（1 から）の物だけ検査する。割る式は `render_parallel.py --shard` と同じ（先に描く対象の並べ替えは無い）。全体にまたがる検査は見ない（`--shard` だけでは全部をそろえたことにならない） |
| `check_icons.py --only 名前…` | dat の名前か物の名前で絞る。`--shard` と一緒なら共通部分。知らない名前は終了コード 1 で止まる |
| `check_icons.py --cross` | 全体にまたがる検査（アイコンの背景色の組・同じ絵のアイコン・dat に無い物の控えの行・飛ばした物の数）。`--shard`・`--only` が無ければ、これだけを見る |
| `check_icons.py --jobs N\|auto` | 分けた流しと全体の検査を N 本のプロセスで並べ、結果を合わせて 1 本で流したのと同じ出力にする（指摘の行は並べ替える。#1078）。`--shard`・`--only`・`--cross` とは一緒に使えない。`check.sh` は `--jobs auto` |
| `check_icons.py --fresh シート…` | ほかの検査はせず、そのシートが `icons.py` を流した後の物かだけを見る。`render_snapshot.py snapshot --icons` が呼ぶ（#951） |

分けて流すときは `--shard 1/n` … `--shard n/n` と `--cross` を 1 本ずつ流す。全部の終了コードが 0 なら 1 本の流しが 0 のときで、出るエラーの行の合計も 1 本のときと同じ（行は重ならない）。`--cross` は全部のアイコンの上の行を読むので、`--shard` 1 本より重い。

## 運河の絵の描き比べ

AMI の描き比べは AMI の運河の絵（`ami_canal` と水路の踏切 7 枚。#1056 で戻した）しか見ず、pak256 の運河・船の車庫・水路の踏切の絵は見ない（#680・#781）。`tools/blender/sheetlib/` の共通の部分、`depot.py`、`canal.py`、`canal_crossing.py` を直したら、pak256 の道具で運河・船の車庫・水路の踏切を前後で描き、比べる。pak256 の checkout には何も書かず、写しの中で描く。

下は Git Bash で、直した AMI の作業ツリーの直下で流す。`$P256` は pak256 の場所、`$T` は空の作業用フォルダ（リポジトリの外）。「前」は直す前のコミット、「後」は直しをコミットした版（未コミットの直しは `git stash create` の出力でもよい。stash の一覧は変えないが、未追跡のファイルは入らないので、ファイルを足した直しはコミットする）。全体を `( set -e; … )` で囲み、途中の描画が失敗したら比べない（失敗した物は「前」の絵が残り、差が無いように見える）。

```bash
( set -e
cp -r "$P256"/tools "$P256"/infra "$P256"/objects "$P256"/config "$T"/
NAMES=$(cd "$T"/infra && ls -d */*canal* | sed 's|.*/||')
[ -n "$NAMES" ]   # 空だと ami_way.py は全部を描く
echo "AMI_COMMIT=$(git rev-parse <前のコミット>)" > "$T"/infra/ami.env
python -X utf8 "$T"/tools/ami_way.py render --force --ami-repo "$PWD" $NAMES
cp -r "$T"/infra "$T"/infra-before
echo "AMI_COMMIT=$(git rev-parse <後のコミット>)" > "$T"/infra/ami.env
python -X utf8 "$T"/tools/ami_way.py render --force --ami-repo "$PWD" $NAMES
diff -rq -x ami.env "$T"/infra-before "$T"/infra && echo "運河の絵と dat は同じ"   # 違いが出たら変わった
)
```

- 同じ版を 2 回描くと差は出ない（2026-12-17、`pak256_canal` など 5 個）。踏切の `*.road_cells.txt`（写した下の絵の控え）は、下の絵が変わると一緒に変わる。
- 違ったシートは Blender で `tools/blender/sheet_diff.py` を流して画素を見る（`"$SHEET_BLENDER" -b --factory-startup --python-exit-code 1 --python tools/blender/sheet_diff.py -- "$T"/infra-before/<種類>/<名前>/<名前>.png "$T"/infra/<種類>/<名前>/<名前>.png`。透過の範囲が同じで色だけの違いは `ALL=1` で出る。256px ごとに数えるので、pak256 の 512px のセルは行・列を 2 で割る）。変えてよい違いかを判断し、変わるなら PR の「pak256 への影響」に書く。
- 「前」が pak256 の道具と合わずに失敗するときは、直しより前から合っていない（pak256 は AMI の版を固定している）。失敗の文を PR に書き、pak256 の `infra/ami.env` の版を「前」にして原因を切り分ける。

## 口でない所の差し替え

pak256 が中の物を差し替えている所。ここに挙げた中の名前は口にしない。

### 口があり、pak256 の側で置き換えられる

どれも描き比べていないので、同じ絵になるかは未確認。

| pak256 の差し替え | 代わりの口 | 要る版 |
|---|---|---|
| `halve_sheet`（車庫の床の way を半分に縮めた写し） | `depot_sheet` の `way` の戻り値の 6 つ目（セルの画素数）。拡大した形を 1px 縮める処理はしない | 今の固定の版にある（[#545](https://github.com/128na/simutrans-addon-dev/pull/545)） |
| `cut_tunnel_hood`（`render_cell` を包んで坑口を奥と手前に分け、坂で切る） | `tunnel_sheet` の `clearance`・`slope_cut=True`（AMI 自身は `slope_cut` を使っていない） | [#572](https://github.com/128na/simutrans-addon-dev/pull/572) 以後 |
| `depot_icons`（車庫のアイコンとカーソルを自前で作る） | `icons.py` と `ICONS_CONFIG`。地の色・四隅の字・カーソルの札が付き、dat とシートをその場で書き換えるので、絵の作りは今と違う | [#563](https://github.com/128na/simutrans-addon-dev/pull/563) 以後 |
| `UNIT_M = 2.64` の写し | `sheet_dims.UNIT_M` | 今の固定の版にある |
| `snow_gate_top`（門の梁の上面を雪にする） | 雪の絵の差し替え `MONO_SNOW_SKIN`（`monorail_parts.py`。門の部品の名前は `mono_gate_pier` で、片側の柱 `mono_pier` と分けてある） | [#560](https://github.com/128na/simutrans-addon-dev/issues/560) 以後 |

### 口がまだ無い

| pak256 の差し替え | 触っている中の物 | 状態 |
|---|---|---|
| `narrow_tunnel_floor`（坑口の中の床を狭める） | `_tunnel_sheet` のグローバル `box`（寸法が `(TILE, 0.01)` の呼び出し）・`TILE`・`TUNNEL_BORE`・`TUNNEL_HOOD` | 起票していない |
| `shift_tram_poles`（路面軌道の架線の直線の柱をずらす） | `TRAM_CAT_DROPPER.shape` から入る `catenary_parts` の `_tram_supports`（戻り値の 5 つ組）・`_VIEWER` | 起票していない |
| `canal_bank`（運河の岸の道を足す） | `canal` の `canal_build`・`_shell`・`ROAD_STYLE`・`_SNOW`・`apply_slope`・材質の関数 | 起票していない |
| `drop_forced_switches`（両側通行の道路の dat から分岐の追加画像を外す） | `ami_dat` の出力の行 | AMI の側の不具合は [#536](https://github.com/128na/simutrans-addon-dev/issues/536) |

縁石の道路の路側線と角、跨座式の門を両端に置く差し替えは、[#552](https://github.com/128na/simutrans-addon-dev/issues/552)・[#550](https://github.com/128na/simutrans-addon-dev/issues/550) の口に置き換わり、pak256 の `5d66771c` には残っていない。

### 版を `a60bfe3e` に上げるときの見込み

コードの読みで、描いて確かめていない。

- `cut_tunnel_hood`・`narrow_tunnel_floor` を残しても、差し替える `render_cell` と床の `box` の呼び出しは残っている。`cut_tunnel_hood` はほかにも多くの中の名前と作業ファイルの名前（`*_back_full.png`）に頼っているので、描いて確かめる。
- 跨座式の坑口は、引数に関係なく中の way の高さが変わる（[#572](https://github.com/128na/simutrans-addon-dev/pull/572) の直し）。pak256 の絵が変わる。
