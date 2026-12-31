# 描く道具を外から使う口

AMI の描く道具を、このリポジトリの外（pak256.LongScale の `tools/ami_way*.py`）から使うときの境を決める文書（[#553](https://github.com/128na/simutrans-addon-dev/issues/553)）。寸法のキーと描き分けのキーの意味は [README.md](README.md) にあり、ここには「どれが外に出す口か」と「変えるときの決まり」を書く。

下の一覧は、pak256 の `5d66771c`（当時使っていた AMI は `caf31a43`）の `tools/ami_way.py`・`ami_way_blender.py`・`ami_way_hooks.py` と `infra/` の JSON を読み、このリポジトリの `a60bfe3e` と照らしたもの（2026-12-09）。描いて確かめてはいない。「[口でない所の差し替え](#口でない所の差し替え)」の節と `icons.py` の行は、pak256 の `d3c6df7`（使っている AMI は `6a7c91f1`）の `tools/` を読んで直した（2026-12-22）。踏切の行と `catalog` の踏切の表・`monorail_elev`・`BROAD_TUNNELS`・`WAY_FRONT_SNOW_ROWS` は、pak256 の `0b8115b`（使っている AMI は `f06962e0`）の `tools/` を読んで足した（2026-12-31。[#2012](https://github.com/128na/simutrans-addon-dev/issues/2012)）。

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
| `tunnel_sheet(kind, profile, sheet, label, road_profile, mat_skin, clearance, slope_cut, broad, dress)` | 坑口。`kind` は `"track"`・`"expressway"`、`road_profile` は名前か辞書、`clearance` は m でなく描く単位（m は `UNIT_M` で割る）、`broad` は広い坑口（`l`・`r`・`m`）の指定、`dress` は躯体に部品を足す関数（省けば何も足さない） |
| `pier_sheet(sheet, datums, label, across, anchor, cy, top_drop, diag_k, style, mat_skin)` | 橋脚 |
| `canal_sheet(sheet, label, water=None)` | 運河。`water` は水面の色（(lo, hi, ramp)。省けば `_M_WATER`。AMI は pak128 の運河の色を渡す。#1056） |
| `crossing_sheet(sheet, road_sheet, datums, rail)` | 踏切。`road_sheet` は先に `src256/` に置いた道路のシートのファイル名、`datums` は描き分けのキーと同じ、`rail` はレールの (内側, 外側, 上面) |
| `canal_crossing_sheet(sheet, canal_sheet, kind, datums, rail, road_sheet, snow_rows, cut_edges, under_grid, railing_rgb, girder_rgb)` | 水路の踏切。`canal_sheet` は先に `src256/` に置いた運河のシートのファイル名、`kind` は `"road"`（`road_sheet` の道路の路面を床に写す）か `"rail"`（`datums`・`rail` は踏切と同じ。pak256 はこちらにも `road_sheet` を渡す）。`snow_rows` は夏の絵から雪の絵までの行のずらし、後ろの 4 つは縁と桁の描き方（pak256 は跳ね橋で渡す） |
| `depot_model_sheet(sheet, kind, work, way)` | 車庫。`way(layout, snow)`（`layout` は 0 = 南・1 = 東）の戻り値は [README.md の「寸法の設定」](README.md#寸法の設定) の `depot_model_sheet` の項 |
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
| `sheet_rows.WAY_FRONT_SNOW_ROWS` | 手前の絵を持つ way の、夏の絵から雪の絵までの行のずらし |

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
| `render.RAIL_IN`・`RAIL_OUT`・`RAIL_Z1` | レールの内側・外側・上面（踏切の `rail` に渡す） |
| `render.TRACK_WALL_SKIN`・`TRACK_PIER_SKIN`・`ROAD_MAT_SKIN`・`CANAL_LABEL` | AMI と同じ材質と字（`TRACK_PIER_SKIN` は #1220 より前の橋脚の暗い灰。AMI の橋脚の way は `body` で描く） |
| `catalog.profile(名前)` | AMI の物の名前から描き分けの名前を引く。架線の描き分けは、その後ろに `_catenary` を足した名前（路面軌道） |
| `catalog.DEPOTS`（要素の `name`） | 車庫の一覧 |
| `catalog.CROSSINGS`・`NARROW_RAIL_CROSSINGS`・`CANAL_CROSSINGS` | 踏切の名前 → (線路, 道路)・(狭軌, 線路)・水路と交わる way。線路の要素は `way`（way の名前）を持つ |
| `catalog.crossing_sheet(道路)`・`canal_crossing_sheet(way)`・`NARROW_CROSSING_RAIL_SHEET` | dat の本文の中のシート名（pak256 は自分の名前に置き換える） |
| `catalog.monorail_elev(版)` | 跨座式モノレールの高架の物の名前（pak256 は `"center"`） |
| `catalog.BROAD_TUNNELS` | 広い坑口を持つトンネルの物の名前 |
| `ami_dat.dat_text(name, sheet, front=…)`・`bridge_dat_text(name, base, sheet)`・`tunnel_dat_text(name, base, sheet)`・`pier_dat_text(name, sheet)`・`wall_dat_text(name, sheet, catenary=…, tram=…)`・`depot_dat_text(depot)`・`crossing_dat_text(name, track_way, road, sheet)`・`narrow_rail_crossing_dat_text(name, narrow, track)`・`canal_crossing_dat_text(name, way)` | dat の本文。`SHEET_PAK_SIZE=256` で呼ぶ |
| dat の本文の形 | 1 行 1 キー。`obj=`・`name=`・`copyright=` の行と、絵の参照 `シート名.行.列`（`シート名` は渡した名前） |
| dat のキー | pak256 が行を差し替える `intro_year`・`topspeed`・`cost`・`maintenance`・`way`・`pillar_distance`・`waytype`（行が無いと pak256 が止まる）。車庫の床に読む `image[s][0]`・`image[e][0]`（雪は `[1]`）と、値の形 `シート名.行.列,x,y` |
| `icons.py` と `ICONS_CONFIG` | [icons.md の「ほかのアドオンから使う」](../addons/ami/docs/objects/icons.md#ほかのアドオンから使う532)（pak256 の `tools/ami_way.py`・`way_icons.py` が使う） |
| 手本にする物の名前 | `ami_road_local`・`ami_road_trunk`（`_bridge`・`_elev_single`・`_tunnel`）・`ami_rail_ballast`（`_bridge`・`_elev_single`・`_tunnel`）・`ami_pier_rail`・`ami_pier_road`・`ami_canal`（配らないが定義は残す。#680）・`ami_monorail_straddle`（`_elev_center`・`_tunnel`）・`ami_tram`・`ami_tram_catenary`・`ami_wall_rail_center_catenary`・`ami_rail_depot`・`ami_road_depot`・`ami_canal_depot`・`ami_monorail_depot`・`ami_tram_depot` |

### `addons/ami/` の検査

| 口 | 使い方 |
|---|---|
| `check_icons.py [src のディレクトリ]`（[#591](https://github.com/128na/simutrans-addon-dev/issues/591)） | アイコン・カーソルの検査。引数なしは全部を 1 本で流す。終了コードは 0 = 通った・1 = 落ちた（出力の形は変えない） |
| `check_icons.py --shard i/n` | dat の名前（対象。`render_parallel.py` の対象の名前と同じ）を名前順に並べて連続で n 個に割り、i 番目（1 から）の物だけ検査する。割る式は `render_parallel.py --shard` と同じ（先に描く対象の並べ替えは無い）。全体にまたがる検査は見ない（`--shard` だけでは全部をそろえたことにならない） |
| `check_icons.py --only 名前…` | dat の名前か物の名前で絞る。`--shard` と一緒なら共通部分。知らない名前は終了コード 1 で止まる |
| `check_icons.py --cross` | 全体にまたがる検査（アイコンの背景色の組・同じ絵のアイコン・dat に無い物の控えの行）。`--shard`・`--only` が無ければ、これだけを見る |
| `check_icons.py --jobs N\|auto` | 分けた流しと全体の検査を N 本のプロセスで並べ、結果を合わせて 1 本で流したのと同じ出力にする（指摘の行は並べ替える。#1078）。`--shard`・`--only`・`--cross` とは一緒に使えない。`check.sh` は `--jobs auto` |
| `check_icons.py --fresh シート…` | ほかの検査はせず、そのシートが `icons.py` を流した後の物かだけを見る。`render_snapshot.py snapshot --icons` が呼ぶ（#951） |

分けて流すときは `--shard 1/n` … `--shard n/n` と `--cross` を 1 本ずつ流す。全部の終了コードが 0 なら 1 本の流しが 0 のときで、出るエラーの行の合計も 1 本のときと同じ（行は重ならない）。`--cross` は全部のアイコンの上の行を読むので、`--shard` 1 本より重い。

## 運河の絵の描き比べ

AMI の描き比べは AMI の運河の絵（`ami_canal`・`ami_canal_scenic`・`ami_canal_depot` と水路の踏切の 4 枚。#1056・#1138 で戻した）しか見ず、pak256 の運河・船の車庫・水路の踏切の絵は見ない（#680・#781）。`tools/blender/sheetlib/` の共通の部分、`depot.py`、`canal.py`、`canal_crossing.py` を直したら、pak256 の道具で運河・船の車庫・水路の踏切を前後で描き、比べる。pak256 の checkout には何も書かず、写しの中で描く。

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

下の表は、差し替えの全部ではない。pak256 の `d3c6df7` には、ほかにも中の定数や関数の差し替え（`tools/ami_way_blender.py` の `override(…)` と `__globals__` を使う所）がある。中の名前を変えるときは、pak256 の `tools/` をその名前で grep する。

### 口がまだ無い

| pak256 の差し替え | 触っている中の物 | 状態 |
|---|---|---|
| `shift_tram_poles`（路面軌道の架線の直線の柱をずらす） | `TRAM_CAT_DROPPER.shape` から入る `catenary_parts` の `_tram_supports`（戻り値の 5 つ組）・`_VIEWER` | 起票していない |
| 景観の高架の運河の雪の行（`ami_dat.sheet_rows.canal_snow_rows` を置き換える） | `ami_dat.sheet_rows` の `canal_snow_rows`・`way_snow_rows` | 起票していない |
| `canal_bank`（運河の岸の道を足す） | `canal` の `canal_build`・`_shell`・`ROAD_STYLE`・`_SNOW`・`apply_slope`・材質の関数 | 起票していない |
