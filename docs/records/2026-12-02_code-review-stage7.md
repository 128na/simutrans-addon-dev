# 調査ログ: 第 7 弾の終わりのコードの見直し（リファクタの要否、#423）

（2026-12-02。読んだのは main の `25e63ff6`。行番号はこのコミットのもの）

## 目的 / 発端

段の終わりに、コード面でリファクタをするべきかを確かめる（2026-11-22 のユーザーの決定）。第 7 弾（リニアのカーブ・橋に見せる way・汚しとなじみ、[#423](https://github.com/128na/simutrans-addon-dev/issues/423)）の終わりに、次の段の前に片付ける直しの案をユーザーに出すための材料。

観点は[前回（第 6 弾の見直し）](2026-12-01_code-review-stage6.md)と同じで、重なり・肥大・ぶつかりやすさ・読みにくさ。進捗管理の依頼で、特に次の所を見た。

- #432 の `height_bands` の坂の直しと、継ぎ目（判断 132 の g_joint・b_joint）の口
- #430 の斜張橋に見せる補助の way
- #433・#434 の `release.py`・`check_lib` の照合

あわせて、前回の直す案（#420〜#422 ほか）が片付いたかを見た。

## やったこと

- 対象の PR: #419 の後にマージした 11 件（#424〜#427・#429〜#435）。`gh pr list --state merged` で抜けは無かった。#428 は issue で PR ではない。
  - 文書だけは #424・#435。
  - #426 と #427 は同じ作業者の重ねた PR（#427 のブランチは #426 のコミットを含む）。
- 触ったファイルは main のコミット（`git log --numstat 667ac3e9..25e63ff6`）で数えた。画像・dat・`*.txt`・`*.pak`・記録は除いた。
- ぶつかりは、PR のコミットの親が 2 つの物（取り込み）を探し、`git merge-tree --write-tree --name-only <親 1> <親 2>` で確かめた。中身は merge-tree が書いた木の `<<<<<<<` の塊を読んだ。
  - 並べた組は、PR の最初のコミットの親（main のどこから始めたか）で見た。
- 関数の長さは `ast` で数えた。
- 描き分けのキーの一覧と読む側の突き合わせは、`sheetlib/*.py` の `prof`・`rp` などの名前の後の `.get("…")`・`["…"]` を正規表現で拾った。
- README のバイト数は `git cat-file -s`（作業ツリーの CRLF を数えない）で数えた。前回の記録の 111,444 は作業ツリーの値で、同じ数え方の前回の値は 110,989。
- ゲームと描画は動かしていない。`check.sh` も流していない（コードは変えていない）。

## 分かったこと（事実）

### 1. 前回の直す案の今

| 前回の案 | 直した PR | 今 |
|---|---|---|
| 1 README の羅列を消す | #424（#420） | 7 行目・47 行目の羅列と 200 行目の古い「配る形」は無い。名前の表（`addons/ami/README.md:26` から始まる表。種類ごとの名前の形）は残し、スキルの「手で見るもの」に入れた。#430 はこの表の「景観」の行に書き足した |
| 2 dat の読みを `check_lib` にそろえる | #425（#421）・#434（#422） | 下の 1-1 |
| 3 リニアの壁の表とループ、`cull_diag_wall_ends` の通り道 | #426 | 片付いた。壁の差し替え表は線路の `_EDGE_WALLS` を流用し、ループは 1 つ。`_track_sheet` は焼き込む枝でも `render_layers` に渡す |
| 4 共通の描画を変えたときの確かめの手順 | #424 | スキル `way-addon-build` に入った。#432 は PR に変わったセルを数で載せた（シートごとの数。セルの一覧は作業の `cmpall.txt`）。#427 は変わるシートとセル（行・列）を PR に載せ、形ごとに前後を撮った |
| 5 撮影のスクリプトを 1 つに | #431 | 狭軌・リニア・跨座式は `ingame/waytype_sample.sh` を呼ぶ 13 行になった。ただし #430 が同じ日に足した `ingame/stayed.sh`（38 行）は前の形の写し（下の 5） |
| 6 見本の雪の判定 | #431 | `OX >=` の判定は `.nut` に残っていない（`canal.nut:8` は注記だけ）。`ingame/catalog.py --coverage` の `position_snow` が戻りを止め、`game.sh` は `SNOW=1` の無い降雪側の `OX` を知らせる |
| 7 `ingame/catalog.py` の名前を `blender/catalog.py` から | #429 | 片付いた（`_load_names` で読む） |
| 8 `release.py` の並べ忘れ | #433（#422） | 片付いた。`release.py:47` が `build.KINDS` を引き、`--paks` の並べ忘れと `release/readme.txt` の pak の行のずれで止まる |
| 9 waytype の表を 1 か所に | 見送り | 第 7 弾に新しい waytype は無い。#430 の斜張橋は既存の `maglev_track` を借りた |
| 10 描き分けのキーの綴りの検査 | #426 | 片付いた。`core.py:34` の `TRACK_PROFILE_KEYS`（46 個）と `ROAD_PROFILE_KEYS`（41 個）は、読む側のキーと過不足なく一致した（上の正規表現で拾った範囲） |
| 11 `check.sh` の絵の検査の並びを 1 つの関数に | 見送り | 今も 3 か所（`check.sh:96`〜`138`・`152`〜`159`・`161`〜`165`）。この段に絵の検査を足した PR は無い |
| 12 物を足すときの追従先の一覧 | #424 | スキルに入った。#430 は、斜張橋に当たる追従先（訳・カタログの棚・`KINDS`・`lineup.py` の `SPECIAL`・`release/readme.txt`・物ごとの文書・README の名前の表）を触った（`beta_check` は既存の waytype なので表の追加は要らず、新しい種類の物でもないので scenario も要らない）。ただし一覧の 2 行が #433 の後で古い（下の 6） |

#### 1-1. dat の読み（案 2）

- 行の読みは `check_lib.dat_blocks` の 1 か所になった。
- 「1 つの dat は 1 つの物」や「名前を全部拾う」を見る 4 つ（`check_texts.py`・`check_beta.py`・`ingame/catalog.py`・`lineup.py`）は、`read_dats` でなく `dat_blocks` の塊を自分で見る（理由は各 docstring）。#421 の受け入れ条件の「そろえると止まらなくなるならそろえない」どおり。
- 提供用の dat の除き方は、この 4 つでは `check_lib.dat_files`（`check_lib.py:31`）にそろった。`check_curve_join.py` は `read_dats` を使い、ファイル名の頭（`ami_road_`。`:62`）で絞るので、提供用の物は入らない。
- 新しく足した自己テスト（`lineup.py --self-test`・`ingame/catalog.py --self-test`。#434）は、`---` の無い dat・提供用の dat・名前の無い dat を入力に作り、読みが戻ると落ちる作り（差分を読んだ）。`release.py` の自己テストは、1 本減らした `--paks` と readme の行の漏れで止まること、`--omit` で減らしたときは止まらないことを見る。
- 残った物:
  - `read_dats`（`check_lib.py:51`）自身は `dat_files` を通らず、提供用の dat も読む。`check_cells`・`check_depot`・`check_icons` などセルを見る検査は、提供用の物のセルも見る（わざと）。
  - `check_icons.py:35` は名前の末尾（`ex_graft.DONOR_SUFFIX`）で除く。
  - `ingame/beta_check.sh` は自分で除く（`:39` の埋め込みの Python と `:43` の `case`）。
  - 提供用の dat のファイル名は 7 か所に書いてある: `check_lib.py:28` の `DONOR_DAT`、`blender/ami_dat.py:66` の `EX_DONORS_DAT`、`build.py:71` の `EX_DONORS`、`blender/icons.py:52` の `SKIP_DATS`、`blender/round.py:134` の文字列、`check_scaled.py:21` の `EX_DONORS`、`ingame/beta_check.sh:39`・`:43`。
  - 名前の末尾 `__ex_donor` は、`ami_dat.py:67`・`ex_graft.py:22` の定数のほか、`blender/round.py:138`・`:141` が文字列で持つ（自己テストの入力は除く）。
  - `ingame/thumbnail_compose.py:59` は `ami_*.dat` の頭で選んで除く（ファイル名は書かない）。
  - 探した範囲: `ex_donors` と `__ex_donor` を、リポジトリ全体（記録・md・`src*/` の dat を除く）で探した。`check_cells.allow.txt` の提供用の物の名前は、許す空のセルの一覧（データ）なので数えていない。

### 2. 触った回数（11 件。2 件以上の物）

| ファイル | 件数 | 層 |
|---|---|---|
| `addons/ami/README.md` | 7 | 文書 |
| `addons/ami/ingame/catalog.py` | 5 | 道具 |
| `addons/ami/blender/render.py` | 4 | 一覧の表 |
| `tools/blender/sheetlib/core.py`・`sheetlib.py` | 各 3 | 土台（#426・#427・#432） |
| `lineup.py`・`docs/objects/roadside.md`・`docs/reference/way-addon.md` | 各 3 | 一覧の表・文書 |
| `check.sh`・`check_beta.py`・`check_curve_join.py`・`check_lib.py`・`check_texts.py`・`blender/ami_dat.py`・`blender/catalog.py`・`maglev_parts.py`・`tools/README.md` ほか 7 つ | 各 2 | 検査・一覧の表・描くコード・文書 |

- 物を足した PR は #430（斜張橋）だけで、触ったファイル（画像・dat・`*.txt` を除く）は 19。精細化を本番に入れた #432 は 26、撮影の道具の #431 は 23。
- 前回（33 件）は README 23 件・`sheetlib.py` 6 件だった。

### 3. ぶつかり

| PR | 取り込みのコミット | ぶつかったファイル（`git merge-tree`） |
|---|---|---|
| #427（相手は #426 を squash した `032c3149`） | `79cf1b40`（`348d322d` と `032c3149`） | `tools/blender/sheetlib/core.py`・`tools/README.md` |
| #427（#426 のブランチの取り込み） | `0e0acc54` | なし |

- 原因は重ねた PR と squash: #427 のブランチは #426 のコミット（`d014a4b9`・`3647bd8a`）を含み、main には #426 が squash で入った。両側が同じ塊を別々に持つ形になり、#427 が書き換えた行がぶつかった。
- ぶつかった塊:
  - `core.py` は `TRACK_PROFILE_KEYS` の折り返した 2 行。#427 はキーを 2 つ足すのに、空白区切りで折り返した 2 行を書き換えた（`core.py:34` の形。#426 が作った）。
  - `tools/README.md` は `cull_diag_wall_ends` の 1 行の説明。#427 はその前に 2 行を足し、同じ行を書き換えた。
- 合わせた結果は、塊ごとに片方の親と同じ（`git show --cc` に差分が出ない）。
- ほかの PR は、始めた所が前の PR のマージで、直列だった。同じ始点は #424（文書）と #425（検査）の 2 つだけで、同じファイルは触っていない。
- squash で入るので、rebase・force-push したブランチは跡が残らない（前回と同じ限界）。#432 は 3 つのコミットの始点が #431 のマージの後で、ラウンドの作業を始めた所は分からない。

### 4. 土台（`core.py`・`sheetlib.py`・`cells.py`）

- **`height_bands`（`core.py:344`。#432）**: 高さで色を変える材質を作り、坂で持ち上げた高さを引く。`apply_slope` が、材質に印（`SLOPE_DZ`）のある形だけ、持ち上げた高さを頂点の属性に書く（`core.py:755`）。
  - 使うのはリニアの防音壁の 1 つ（`render.py:591` の `MAG_WALL_MAT`）。
  - 帯の高さ（1.48・1.62）は Object の z の値で、壁の高さ `MAG_WALL_H`（`maglev_parts.py:25` の 1.9）から導かずに `render.py` に書いてある。壁の高さを変えると、笠木の帯が壁の上に合わなくなる。
  - 坂の直しはシートの画素で確かめてある（[本番に入れた記録](2026-12-02_ami-wave6-refine-production.md)。坂のセルだけが変わった）。
- **継ぎ目の口**は新しい物ではなく、前からある `tiled_concrete_material` の `joint=`（`core.py:306`）。判断 132 の 2 つを、`render.py` の `MAG_WALL_MAT`（壁。`mat_skin` で `wall` の材質を差し替える）と `BEAM_TOP_MAT`（桁の上面。`beam_parts` の `top`）が渡す。
  - `joint=` の線は Object の x・y の格子に引く。東西・南北の直線の壁では片方の線だけが当たる。壁の位置（`WALL_U` 2.15〜2.37）は線（±1.25・±3.75）に重ならない。
  - `_MAG_TUBE` は `mat_skin` を `TRACK_MAT_SKIN` に戻すので、チューブ式の壁には継ぎ目が入らない（判断 132 のとおり）。
- **`_curve_end_stubs`（`sheetlib.py:905`。#427）**: 共通の `_track_sheet` の中にある、リニアのための特別な処理。キーの名前は一般の形だが、中身は `curve_sw` のセルと西の辺に決め打ち（`sheetlib.py:1212`）。理由は docstring に長く書いてある。
  - `cells.py:335` の `cull_back` は、この延長にだけ付く印。
- `_track_sheet` の仕事の選び方（`sheetlib.py:1064` の前後）は、`diag_curves`・`diag_curve_cells`・`curve_cells` の 3 つの組み合わせを 1 つの内包表記の中の条件で分ける。
- 長さ: `_road_sheet` 574 行（前回 574）、`_track_sheet` 365 行（前回 359）、`sheetlib.py` 1948 行（前回 1902）、`core.py` 904 行。

### 5. 描くコードと道具

- **#432 で足した引数の口は、既定の側を通る呼び手が無い。**
  - `maglev_parts.py` の `guideway_parts`（`:50`）・`guide_parts`（`:100`）・`beam_parts`（`:131`）・`tube_track_parts`（`:164`）・`tube_frame_parts`（`:240`）、`monorail_parts.py:189` の `suspended_parts(slim=)`、`embankment_building_sheet` の `open_floor`・`lip`。
  - 呼ぶのはどれも `addons/ami/blender/render.py` の 1 か所で、いつも口を渡す（grep。blender-poc は呼ばない）。
  - 既定の材質（`_M_MAG_FLOOR`・`_M_GUIDE`・`_M_MAG_TOP`・`_M_TUBE_FRAME` など）は、どこからも使われない前の絵の値。
  - 記録の「口を渡さなければ前の絵のまま」は、ほかのシートの絵を変えないための作りで、共有の物（`core.py` の材質・`_emb_solid`・`marking_sheet`）には当たる。リニアの部品・懸垂式・盛土の建物は AMI だけが使うので、前の絵を残す相手がいない。
  - リニアの見た目は、`maglev_parts.py` の形と、`render.py:583`〜`640` の材質・帯の寸法の 2 か所に分かれた。
- **`round.py:170` の `patch_dat` の口は、定義する `round_*.py` が無い**（grep 0 件）。#432 の PR のブランチのコミット `da8d27a`（main では `24c151fd` に squash）の `round_wave6.py` にあった、ラウンドアバウトの雪の行をシートの下の行へ向ける物で、本番に入れたときに外した残り。
- **斜張橋（#430）の作りの写し:**
  - タイルごとの土台の段は 3 か所にある: `sheetlib/stayed.py:23` の `STAYED_BASES`、`blender/ami_dat.py:544` の `STAYED_KEYS`（段に合う絵のキーの並び）、`ingame/stayed.nut:18` の `BASE`。
  - 見ているのは `ami_dat.py:550` の数（7）の assert だけ。段とキーの対応は見ていない。
  - `ami_dat.py` は Blender を使わないので `sheetlib` を引けない。共有の `sheetlib` は AMI の `catalog.py` を引かない（`import catalog` は 0 件）。両方が読める先例は、`tools/blender/` に置いた Blender を使わない表（`sheet_rows.py`・`marking_kinds.py`。`marking.py` と `ami_dat.py` が読む）。
- **`ingame/stayed.sh`（#430）は、#431 の前の撮影のスクリプトと同じ作り**（自前の `run_nut`・撮る所の `SPOTS`・撮影のループ）。
  - #430 は #431 より 1 時間あまり先にマージした。#431 は #430 のマージから始めたが、`waytype_sample.sh` の `case` は narrow・maglev・monorail の 3 つで、`stayed` は入っていない。
  - 撮る所が `sample_spots.sh` に無いので、`sample_parallel.sh` の並列の撮影に載らない（前回の案 5 の理由と同じ）。
- `release.py:172` は旧描画位置の pak の名前を `"ami_rail_old"` と書く。同じファイルの `OLD`（`:50`。`build.OLD_PAK` から作る）を使っていない。

### 6. 文書

- **スキル `way-addon-build` の「手で見るもの」の 2 行が、#433 の後で古い。**
  - `SKILL.md:90` の「`release.py` の `KINDS`（`build.py` の写し）と、配る時の `--paks` の並び」: `release.py` は `build.KINDS` を引き、`--paks` の並べ忘れで止まる。
  - `SKILL.md:91` の「`release/readme.txt` の主な中身」: pak の行は `release.py --check`（`check.sh`）が止める。手で見るのは、行の中の説明の文だけ。
- README は 458 行・103,296 バイト（前回 110,989）。1,500 バイトを超える行は 4 つ（203・226・230・248 行目。どれも手順の節。文字数で 1,500 を超えるのは 230 行目だけ）。
- README を触った 7 件のうち、物を足す PR（#430）が触ったのは、名前の表の「景観」の行・ADR の一覧・「物ごとの作り」の表・遊ぶ人向けの敷き方・カタログの表と流用した見本の羅列（`README.md:411`）。羅列の行は、見本を足す PR が書き足す形のまま。

### 7. 一覧の表（`catalog.py`・`render.py`・`ami_dat.py`・`icons.py`・`build.py`・`lineup.py`）

| ファイル | 今（行） | 前回（`51b67e6b`） | 増えた元 |
|---|---|---|---|
| `blender/render.py` | 1061 | 1026 | #432 のリニアの材質と帯（`render.py:583`〜`599`）と、狭軌の雪・懸垂式の `slim`・島・盛土の建物の `lip`。#430 の 3 行、#426・#427 の出入り |
| `blender/ami_dat.py` | 910 | 876 | #430 の斜張橋の dat（33 行）、#432 の注記の 1 行 |
| `blender/catalog.py` | 415 | 412 | #430 の `STAYEDS` |
| `blender/icons.py` | 639 | 634 | #430 の斜張橋（`describe`・`picture_keys`・`icon_picture` の 3 か所） |
| `build.py` | 161 | 161 | #430 は `KINDS` の行に書き足した |
| `lineup.py` | 303 | 267 | #434 の自己テスト（34 行）、#430 の `SPECIAL` の 1 行 |

- 物を足した #430 は、この層の 6 つを全部触った（前回の 4 節の「waytype を 1 つ足すと全部に 1 行ずつ」と同じ形。waytype は足していないので、`WAY_BG`・`DEPOT_VALUES`・`beta_check.nut` の表は触っていない）。作業が直列だったので、ぶつかっていない。
- 長い関数は `ami_dat.py` の `write_all`（68 行）、`render.py` は関数が短く、設定を並べる形のまま。

### 8. 繰り返し起きたこと

- 共通の描画を変えた 3 件（#426・#427・#432）の後に、副作用の issue は出ていない（2026-12-01 以降に起票された issue は #418・#420〜#423・#428 だけ。#418 は #426・#427 の元の issue、#420〜#422 は前回の案、#423 は管理、#428 は撮影の道具の issue）。前回は 4 組あった。3 件とも、PR に変わったセルか、全部のシートがバイトで同じことを載せた。
- 見本に無い形の欠陥を見落とす型が、1 回あった: #432 のラウンドの見本に坂が無く、壁の笠木の帯が坂で斜めの線になる欠陥を、本番に入れる比べで見つけた（[本番に入れた記録](2026-12-02_ami-wave6-refine-production.md)の「本番で直したこと」）。前回の #401 → #413（重ねた形を撮っていなかった）と同じ型。#432 は見本に坂の区画を足した。

## 推測・未確認事項

- `joint=` の線は x・y の格子なので、斜め・カーブの壁では、壁に沿った線の間隔が直線（2.5）と変わるはず（両方の線が当たる）。絵では見ていない。本番に入れた記録にも、この点の記述は無い。
- `height_bands` が坂を引くのは、`apply_slope` で持ち上げた分だけ。次の 2 つは読んでいない:
  - `apply_slope` の後の `clip_to_tile`（`assemble.py:174`）など、形を切る処理で頂点の属性が保たれるか。
  - `apply_slope` を通らずに形を持ち上げる枝（坂の始まり・橋の端など）で、この材質を使う所が無いか。
  - 坂のセルはシートの画素で確かめてある（記録）ので、今の絵では起きていない見込み。
- 描き分けのキーの突き合わせは、決め打ちの変数名（`prof` など）の後のキーだけを拾った。別の名前の変数で読むキーは数えていない。
- 斜張橋の段とキーの対応（`STAYED_BASES` と `STAYED_KEYS`）が今あっているかは、数だけ見た（ゲームでの見た目は #430 で撮ってある）。
- 次の所は読んでいない、または差分だけを見た: `marking.py` の `_ra_extras` の多角形の中身、`stayed.nut` の敷き方、`wave6_lineup.nut`、#427・#432 の画像、記録の中身（本番に入れた記録の前半のほか）。

## 結果どうしたか

コードは変えていない。直す案を、おすすめの順に並べた。起票はしていない（直すかどうかはユーザーが決める）。開いている issue（#428・#423・#369・#50。2026-12-02 に `gh issue list --state open` で見た）に当たる物は無かった。

### 直す案（おすすめの順）

| 順 | 何を | なぜ | 場所 | 大きさ | check:user | 256 への影響 | 度合い |
|---|---|---|---|---|---|---|---|
| 1 | スキルの「手で見るもの」の古い 2 行を、今の検査に合わせて直す（`release.py` の並べ忘れと `readme.txt` の pak の行は「検査が止めるもの」の表へ移し、手で見るのは `readme.txt` の行の中の説明の文に絞る） | 古い手順が、無くなった写しを見に行かせる（6） | `.claude/skills/way-addon-build/SKILL.md:90`・`:91` | 小（文書だけ） | 不要 | なし | すぐ直す |
| 2 | #432 の使われない既定の口を畳む: 値は `render.py` に置いたまま（#432 の決め。共有の部品はアドオンの値を入口から受ける）、`maglev_parts.py` の使われない前の材質と「渡さなければ前の絵」の分かれ道をやめ、引数を必ず渡す形にする。`suspended_parts` の `slim`、`embankment_building_sheet` の `open_floor`・`lip` も同じ（`_emb_solid` の既定は盛土の way が使うので残す）。`round.py` の `patch_dat` の口を外す（スキル `way-refine-rounds` に載せる予定が無いかを着手のときに見る）。笠木の帯の高さの横に `MAG_WALL_H` との関係を書き、帯が壁の高さを超えないことを assert で見る | 既定の側は誰も通らず、前の絵の値が 2 組目として残る（5）。既定の値を直しても絵が変わらず、迷う。帯の高さが壁の高さと別の所にある（4）。帯の高さを `MAG_WALL_H` から引き算で導くと、浮動小数点の端数で絵が変わりうるので、導かない | `tools/blender/sheetlib/maglev_parts.py`・`monorail_parts.py`・`embankment_building.py`、`addons/ami/blender/render.py`・`round.py` | 小〜中。全部のシートがバイトで同じことを確かめる（128・256・blender-poc。#432 と同じ比べ方） | 不要（絵が変わらない） | 256 のシートも同じことを確かめる | 次の段で触るとき（リニア・懸垂式・盛土の建物を次に描き直すとき） |
| 3 | 斜張橋の見本を `waytype_sample.sh` に載せ（`stayed.sh` を 13 行の呼び手にする）、撮る所を `sample_spots.sh` に移す。土台の段の並びを `tools/blender/` の Blender を使わない表（`sheet_rows.py`・`marking_kinds.py` と同じ置き方）の 1 か所に置き、`sheetlib/stayed.py`・`ami_dat.py` が読む（段とキーの対応を assert で見る）。`stayed.nut` の `BASE` は注記で対を書いたまま | 前回の案 5 の後に、同じ写しが 1 つ増えた（5）。段の並びが 3 か所にあり、数しか見ていない（5） | `addons/ami/ingame/stayed.sh`・`waytype_sample.sh`・`sample_spots.sh`、`blender/ami_dat.py`、`tools/blender/sheetlib/stayed.py` と新しい表 | 小。ゲームで 1 回流して撮影を確かめる。シートと dat が前後で同じことを確かめる | 不要 | なし | 次の段で触るとき（斜張橋を直すか、見本を足すとき） |
| 4 | 提供用の dat のファイル名と名前の末尾を 1 か所に置き、7 か所の写しをやめる。置き場所は、`blender/` の側（`ami_dat.py`・`icons.py`。`icons.py` は Blender の中で動く）からも読める、`tools/blender/` の Blender を使わない表（案 3 と同じ置き方）にする（`ex_graft.py`・`check_lib.py` はアドオンの直下で、`blender/` の側は `sys.path` に入れていない）。`beta_check.sh` は、埋め込みの Python で `check_lib.dat_files` を引き（basename を取る）、`:43` の `case` は消す（`:44` が `:39` で選んだ一覧だけを通すので、今も要らない）。`release.py:172` の `"ami_rail_old"` を `OLD` にする | 写しは今そろっているが、名前を変えると 7 か所を直す（1-1）。前回の案 2 の残り | `check_lib.py`・`blender/ami_dat.py`・`build.py`・`blender/icons.py`・`blender/round.py`・`check_scaled.py`・`ingame/beta_check.sh`・`release.py` | 小 | 不要 | なし（256 の検査も同じ結果のことを確かめる） | 次に触るとき（どれかの検査・組みを触る PR で一緒に） |

- 1 は描画もゲームも要らない（文書だけ）。
- 2 は描くコードの層（`maglev_parts.py` など）と一覧の表（`render.py`）を触る。全部のシートを描いて比べるので、ほかの描画の作業と並べない。
- 3 はゲームを使う。4 は検査だけで、2・3 のどちらとも別に回せる。

#### 起票するときの題と受け入れ条件の案

| 案 | 題 | 受け入れ条件 |
|---|---|---|
| 1 | AMI: way-addon-build の「手で見るもの」を今の検査に合わせる | スキルの「手で見るもの」に、検査が止めるものが残っていない。`release.py` の並べ忘れと `readme.txt` の pak の行は「検査が止めるもの」の表にある。docs-lint・md-links が通る |
| 2 | AMI: リニア・懸垂式・盛土の建物の使われない既定の口を畳む | 128・256 の全部のシートと blender-poc のシートが、前後でバイト単位で同じ。`maglev_parts.py` に使われない材質と、渡さないときの分かれ道が残らない。笠木の帯の高さと `MAG_WALL_H` の関係が注記と assert にある。`round.py` に定義する物の無い口が残らない。`check.sh`・CI が通る |
| 3 | AMI: 斜張橋の見本を共通の撮影スクリプトに載せ、段の並びを 1 か所にする | `stayed.sh` が `waytype_sample.sh` を呼ぶだけになり、撮る所が `sample_spots.sh` にある。段の並びの写しが Python の側に無く（`tools/blender/` の表の 1 か所）、段とキーの対応を assert で見る。前後で `src/`・`src256/` の dat とシートが同じ。ゲームで温暖側・降雪側を 1 回ずつ敷いて撮れた |
| 4 | AMI: 提供用の dat の名前を 1 か所にする | `rg ex_donors` と `rg __ex_donor` の当たり（md・`docs/records/`・`src*/`・`check_cells.allow.txt` を除く）が、定義・注記・自己テストの入力だけになる。`release.py` に旧描画位置の pak の名前の文字列が残らない。各検査・`lineup.py --check`・`ingame/catalog.py --coverage`・`check_beta.py` の出力が前後で同じ。`check.sh`・CI が通る |

- 2〜4 は今すぐ困っている物ではない。1 つの issue（例: 「AMI: 第 7 弾の見直しの残り（使われない口・写し）」）にまとめ、触るときに片付けてもよい。選ぶのは進捗管理とユーザー。

### pak256 の進捗管理に知らせる材料

- 新しく知らせる物は無い。この段の共通の描画の変更で 256 の絵が変わったもの（#427・#432）は、変わるシートとセルを PR の本文に載せてある（256 の側に知らせ済み）。PR の本文によると 256 も見てある: #426 は 128・256 の全部のシートがバイトで同じ、#427 は変わる 16 枚を挙げ、256（`pak256poc`）でも撮った（撮っていない組は PR にある）、#432 は 256 の全部のシートを比べた。

### 直さないもの

| 何を | 直さない理由 |
|---|---|
| `_curve_end_stubs` を一般の形にする | リニアのカーブの縦線のための特別な処理で、ほかの物に当てる予定が無い。理由が docstring にあり、キーを渡さない物の絵は変わらない。次に別の物で同じ筋が出たら、そのときに向きを引数にする |
| `_track_sheet` の仕事の選び方（3 つのキーの組み合わせ）を分ける | 6 行増えただけで、ぶつかっていない。前回の「`_track_sheet` に枝を足すことになったら、その枝だけを関数に出す」を続ける |
| `joint=` の斜めの線の間隔 | 絵の判断で、判断 132 でユーザーが見て入れた。気になるなら見た目の issue（#369 の一覧）に足す |
| `read_dats` が提供用の dat も読むこと | セルを見る検査は、提供用の物のセルも見るのが正しい。配る物だけを見る検査は `dat_files` か名前の末尾で除いている |
| 案 9（waytype の表を 1 か所に） | 第 7 弾は新しい waytype を足していない。作業は直列で、ぶつかりは重ねた PR の 1 件だけ。前回の「次に waytype を足すとき」を続ける |
| 案 11（`check.sh` の 3 か所） | この段に絵の検査を足した PR は無い。前回の「次に絵の検査を足すとき」を続ける |
| README の名前の表・流用した見本の羅列 | スキルの「手で見るもの」に入っている。この段にぶつかりは無かった。物を足す作業を並べない決まり（#423）のあいだは、ぶつからない |
| 重ねた PR と squash のぶつかり | 作業の進め方の物で、コードでは防げない。手順（重ねた PR は、前の PR のマージの後に main へ rebase する）は進捗管理が決める |
| `TRACK_PROFILE_KEYS`・`ROAD_PROFILE_KEYS` を 1 行 1 キーにする | #427 のぶつかりの主な元は重ねた PR と squash で、1 行 1 キーにしても同じ所にキーを足す 2 つの PR はぶつかる。土台の `core.py` のコードの書き直しで、コメントだけの直しではないので、ほかと並べられない（`pm.md` の割り当ての 2）。得る物が小さい |
