# 調査ログ: 第 6 弾の終わりのコードの見直し（リファクタの要否、#374）

（2026-12-01。読んだのは main の `51b67e6b`。行番号はこのコミットのもの）

## 目的 / 発端

段の終わりに、コード面でリファクタをするべきかを確かめる（2026-11-22 のユーザーの決定）。第 6 弾（狭軌・リニア・路面軌道の架線・景観の補助、[#374](https://github.com/128na/simutrans-addon-dev/issues/374)）の終わりに、次の段の前に片付ける直しの案をユーザーに出すための材料。

観点は[前回（第 5 弾の見直し）](2026-11-26_code-review-stage5.md)と同じで、重なり・肥大・ぶつかりやすさ・読みにくさ。あわせて、前回の直す案（#350〜#355）が戻っていないか、繰り返し起きたこと（物を足したときの追従の漏れ、共通の描画の変更の副作用、文書の食い違い）を検査で防げるか、第 7 弾の候補（#373・#382・#418）で触る所を見た。

## やったこと

- 対象の PR: 進捗管理の依頼の 32 件（#356〜#359・#361・#363・#364・#367・#368・#377・#380・#381・#383・#384・#386・#387・#389・#390・#395・#397・#400〜#403・#405〜#407・#410・#411・#414・#416・#417）に、#348 を足した 33 件。`gh pr list --state merged` で一覧の抜けは無かったが、#348（`cfc488be`、release.py の版名の止め）は前回の一覧（#346 まで）にも今回の一覧（#349 の後）にも無かった（マージは #349 より前）。
  - 文書だけは #397・#417、画像だけは #405。#401 は #416 で取り消したので、残った物だけを見た。
- 触ったファイルは main のコミット（`git log --numstat cfc488be^..51b67e6b`、#349 を除く）で数え、画像・dat・`*.txt`・`rounds/`・記録を除いた（`gh pr view --json files` は 100 件で頭打ちで、#380 が欠ける）。README の節ごとの件数は、`git log -p -U100000 cfc488be^..51b67e6b -- addons/ami/README.md` の足した行を、コードの囲みの中を除いた見出しで分けた。
- ぶつかりは、PR のコミットの親が 2 つの物（取り込み）を探し、`git merge-tree --write-tree --name-only <親 1> <親 2>` で確かめた。並べた組は、PR の最初のコミットの親（main のどこから始めたか）と、その後に main に入った PR から数えた。
- 関数の長さは `ast` で数えた。表の中身は grep と本体を読んで確かめた。
- ゲームと描画は動かしていない。`check.sh` も流していない（コードは変えていない）。

## 分かったこと（事実）

### 1. 前回の直す案の今

| 前回の案 | 直した PR | 今 |
|---|---|---|
| #350 節を指す注記を物ごとの文書へ。README の節の表を 1 行説明に | #356 | 戻っていない。残る「README の「」」は、ほとんどが README 自身の節を指す。物ごとの文書の節を指すのは ADR の 2 行（`docs/adr/0008-ami-scope-second-phase.md:115`・`docs/adr/0013-ami-six-lane-outer-tiles-mirrored-parts.md:26`）。段ごとの汚しの節と確認待ちの一覧は README から無くなり、一覧は #369 に移った |
| #351 本番に入れた精細化の鍵を外す | #358 | 戻っていない。`round_wave5.py`・`round_road.py`・`round_tram.py` は作りの確かめの鍵だけ、`round_wave3.py` は本番に入っていない葉だけを残す。外した中身の引き方（`a15b576`）が注記にある |
| #352 路面表示の種類の表を 1 か所に | #357 | 戻っていない。`tools/blender/marking_kinds.py` の `KINDS` だけ。#383 の `roundabout` は、ここの 1 行（`marking_kinds.py:52`）と、描く側の `marking.py`（`:771` の関数と `:788` の分かれ）、路面の色の `render.py:890` で足せた（`catalog.py`・`ami_dat.py`・`icons.py` に名前は出てこない） |
| #353 まくらぎ・レールを載せた床を 1 つの部品に | #359 | 戻っていない（`tools/blender/sheetlib/deck_track.py`） |
| #354 256 の持ち分マスク | #364 | 戻っていない。副作用（#365）を #368 で直した |
| #355 256 のコンクリートの粒 | #361 | 戻っていない。残った大きなまだら（#379）を #384 で弱めた |

それより前の案のうち、**#303（検査の共通の関数を `check_lib.py` に）は、dat の読みだけ戻りかけている。** 今回の範囲で足した次の 3 つが、どれも `check_lib.read_dats`（`check_lib.py:25`）を使わず、自分で dat を読む。前からある自前の読みに、`lineup.py:54` と `icons.py:76` の `read_dat`、`ingame/catalog.py:204` の `src_names`（#204。#403 の `--coverage` も使う）がある。

- `check_texts.py:29` の `dat_names`（#402）、`check_beta.py:34` の `dat_items`（#410）
- `check_curve_join.py:53` の `main`（#381。`check_lib` の定数は引く）
- 同じ時期に足した `check_snow_edge.py`（#367）は PNG だけを読むので、当たらない
- わざと違う読み方をしている所もある: `check_beta.py` は「1 つの dat は 1 つの物」を見るために `obj=` で物を分け（`beta_check.sh` の awk に合わせた）、`lineup.py` は 2 つ目の物があると止まる。`check_curve_join.py` は絵のキーを正規表現で取る
- 分岐の追加画像の提供用の物の除き方も、名前の末尾（`ex_graft.DONOR_SUFFIX`）で除くものと、ファイル名 `ex_donors.dat` で除くものがある

### 2. 触った回数（33 件。3 件以上の物）

| ファイル | 件数 | 層 |
|---|---|---|
| `addons/ami/README.md` | 23 | 文書 |
| `docs/reference/way-addon.md` | 12 | 文書 |
| `addons/ami/blender/render.py` | 11 | 一覧の表 |
| `tools/README.md` | 9 | 文書 |
| `addons/ami/check.sh` | 8 | 検査 |
| `addons/ami/ACCEPTANCE.md` | 7 | 文書 |
| `addons/ami/blender/ami_dat.py`・`catalog.py`・`icons.py` | 各 6 | 一覧の表 |
| `tools/blender/sheetlib/sheetlib.py` | 6 | 土台（#363・#368・#381・#387・#401・#416。#401 と #416 は足して取り消した物なので、残ったのは 4 件） |
| `release/text/ja_ami.tab` | 5 | 文書 |
| `release.py`・`check_icons.py`・`ingame/catalog.py`・`ingame/tram_catenary.nut`・`docs/objects/rail.md`・`maglev.md` | 各 4 | 検査・道具・文書 |
| `build.py`・`lineup.py`・`docs/objects/depot.md`・`roadside.md`・`ingame/beta_check.nut`・`scenic_sample.nut`・`tram_catenary.sh`・スキル `way-addon-build` | 各 3 | 検査・道具・文書 |

- ほかに `tools/blender/sheetlib/monorail_parts.py` が 3 件（描くコード）。
- 前回（18 件）は README 10 件、`sheetlib.py` 0 件だった。
- 物を足す PR が触ったファイル（画像・dat・`*.txt` を除く）: 狭軌（#377）18、リニア（#380）21、景観の補助（#383）25、路面軌道の架線（#386）13。前回は 12（路面の色）と 16（転車台）。

### 3. ぶつかり

| PR | 取り込みのコミット | ぶつかったファイル（`git merge-tree`） |
|---|---|---|
| #380（リニア。相手は #377 狭軌） | `728ab8eb`（`9b059c55` と `1cb32a99`） | **8 つ**: `README.md`・`blender/ami_dat.py`・`blender/catalog.py`・`blender/icons.py`・`build.py`・`docs/objects/depot.md`・`release.py`・`release/readme.txt`（全部 `addons/ami/` の下） |
| #363・#387・#390・#397・#414 | `f91d61f6`・`f7cade63`・`36bfa178`・`8d144475`・`914743a6` | なし |

- 前回は 0 件だった。
- 8 つの中身は、どれも「表の末尾や `elif` の列に 1 行ずつ足した」「長い 1 行に書き足した」もの（`build.KINDS`、`icons.WAY_BG` と `describe` の `elif`、`ami_dat.DEPOT_VALUES`、`catalog` の車庫などの表、`release.py` の docstring、`release/readme.txt` の一覧、`depot.md` の長い 1 行）。README は 4 つの塊で、今あるのは…の羅列（7 行目）、名前の表と dat の名前の羅列（47 行目）、「物ごとの作り」の表、`build.py` の説明の長い 1 行。
- `render.py`・`ja_ami.tab`・`sheetlib/depot.py` も両側が触ったが、自動で合わさった。
- 始めた後に別の PR が main に入った組は 18 組（後から入った側は 16 件）。そのうち同じファイル（画像・dat・記録などを除く）を触った組は 9 組で、ぶつかったのは #377 と #380 の 1 組だけ。新しい waytype を足す物どうしを並べた組は、これだけだった。
- squash で入るので、rebase・force-push したブランチは跡が残らず、18 組は下限（前回と同じ限界）。

### 4. 一覧の表

- **waytype と名前の頭・pak・種類・色・車庫の対応が、別々の表に分かれている。** waytype を 1 つ足すと、次の全部に 1 行ずつ足す。#380 でぶつかった所とほぼ同じ。
  - `build.py:46` の `KINDS`、`lineup.py:25` の `WAYTYPES`・`:36` の `SPECIAL`・`:77` の `kind_label`
  - `icons.py:55` の `WAY_BG` と `:99` の `describe`、`ami_dat.py:674` の `DEPOT_VALUES`
  - `ingame/beta_check.nut:23` の `CARRIER`・`:24` の `DEPOT_OBJ`・`:29` の `WT`
  - `release.py:45` の `KINDS`（`build.py` の `KINDS` の名前の写し。注記で「同じ」としていて、一致を見る物は無い）と docstring、`release/readme.txt`、README
- `icons.py` の `describe` は、名前の頭を `elif` で並べ、どれにも当たらないと線路の色になる。`check_icons.py` の背景色の検査（waytype の違う物の色相の差）が落とすので、黙っては通らない。
- `ami_dat.py:433` の `monorail_power_dat_text` は、リニアのガイドとチューブの dat も書く（名前と中身が違う。docstring には書いてある）。
- `ingame/catalog.py` は、Blender を使わない `blender/catalog.py` を引かずに、版・種類の名前を手で写している（`ingame/catalog.py:95` の `SINGLE_ONLY_ROADS` など。`blender/catalog.py` の `Road.variants` と同じ中身）。`--coverage`（#403）は、名前がコードに出てくるかを見る（敷けたかは見ない）。
- `release.py --paks` は、並べた pak が `dist/` にあるかと、全部入りと種類別を混ぜていないか（`release.py:116`）を見るが、`KINDS` にある pak を並べ忘れても止まらない。並べる物は README の「配る形」に版ごとに手で書いてある。

### 5. 描くコード

- **リニアの設定（`render.py`）に、同じ作りの写しが 3 組ある。**
  - 壁の差し替え表: `render.py:580` の `_MAG_WALLS` と `:600` の `_TUBE_WALLS` は、壁の高さだけが違う同じ式。`_TUBE_WALLS` の式は既定の高さなので、線路の `_EDGE_WALLS`（`render.py:398`）と同じ形になる（`track_parts.py:412` の `wallL`・`wallR` も既定の `_wall_shape`）。流用できる。
  - 「版 × 地上・高架」のループが、超電導（`render.py:588`）とチューブ式（`:605`）で同じ形。
  - `maglev_parts.py:63` の `_guide_side` の中の左右の決め方と、`:178` の `_sides` が同じ式。
- **壁の切り口の裏面を描かない口（`cull_diag_wall_ends`）は、壁を way-object に分ける物にしか効かない。** `_track_sheet`（`sheetlib.py:910`）で `render_layers` に渡すのは `wall_sheet` の枝（`:1185`〜`:1191`）だけで、壁を way の絵に焼き込む枝（`:1197`。リニアはこちら）は渡さない。指定するのも線路の基盤の版（`render.py:446`）だけ。`cells.py:323` の `_cull_diag_wall_ends` は、部品の名前 `wallL`・`wallR` だけを見る（リニアのガイド・チューブの輪は対象にならない）。
- `sheetlib` の描き分けの辞書（prof）のキーは約 59 種あり、`prof.get("…")` のキーの綴りを見る検査が無い。違えば黙って既定値になる。
- #401 で足して #416 で取り消した `ends_behind` は、コードに残っていない（grep 0 件）。残ったのは `way-addon.md` の 2 行（`docs/reference/way-addon.md:118`・`:119`）と `maglev.md` の 1 行で、取り消した後の事実と合っている。
- private（`_` で始まる名前）を別のモジュールから引く所: `render.py`・`calib.py` から `R._wall_shape`・`R._M_WALL` など、`describe.py` から `marking` の物、`embankment_building.py:31` から `_emb_solid`・`_emb_height`。
- 共有の `describe.py:24` の材質の名前に `ami_` が付く（AMI だけの名前）。

### 6. 肥大

| 何 | 今 | 前回 |
|---|---|---|
| `_road_sheet`（`sheetlib.py:195`） | 574 行 | 557 行 |
| `_track_sheet`（`sheetlib.py:910`） | 359 行 | 354 行 |
| `sheetlib.py` | 1902 行 | 数えていない |
| `marking.py` | 1089 行 | 997 行 |
| `render.py` | 1026 行 | 数えていない |
| `README.md` | 455 行・111,444 バイト | 455 行 |

- README の大きい節は「導入と検証」31 KB、「pak の大きさ」18 KB、「ビルド」12 KB、頭 10 KB（7 行目の 1 行が 4,678 字）、「目的と中身」8 KB（47 行目の 1 行が 2,065 字）。
- README を触った 23 件が足した節: 「pak の大きさ」12、「ビルド」7、「導入と検証」4、頭・「目的と中身」・「物ごとの作り」・「カタログ」各 3、「遊ぶ人向けの敷き方」2、ほか 3 つに各 1（1 件が複数の節を触る）。
  - 回数と量の元は、手順の節。足した行を読むと、「pak の大きさ」の 12 件は、検査の説明が 6 件（#367・#381・#402・#406・#410・#414。#406 は手順も）、256 の描き方の説明が 4 件（#361・#364・#368・#384）、手順が #411、物の例が #377。
  - ぶつかりと食い違いの元は、羅列の行（7・47 行目。物を足す PR が触る）。

### 7. 文書の食い違い

- README の 7 行目（今あるのは…）と 47 行目（今ある dat の名前）は、物を足す PR が手で書き足す同じ一覧。`lineup.py` が dat から一覧を作る（配る zip の `ami_lineup.txt`）ので三重になる。今ある食い違い（行を読んで確かめた物）:
  - 7 行目は「道路 3 種の通常の版（local・general・expressway）」で、幹線道路 `ami_road_trunk` が無い。47 行目の道路の名前にも無い。
  - 47 行目に、路面軌道の架線 `ami_tram_catenary`（#386）と、線路 × 道路の踏切（`ami_crossing_rail_*_road_*`、16 個）が無い。7 行目にも路面軌道の架線が無い。
  - 47 行目の「車庫 6 つ」は、今は 7 つ（rail・tram・road・monorail・canal・maglev・narrow）。#377 と #380 が別々に数を足し、合わせたときに 1 つ少なくなった。
  - 47 行目の「道路それぞれの `_elev_<版>`（4 版）」は、一般道路・生活道路では `single` だけ（`catalog.py` の `Road.variants`）。
- README 200 行目は「種類別の 4 つを入れた zip を置く」で始まるが、beta.6 は 9 本（`docs/records/2026-11-27_ami-beta6-release.md`）。
- スキル `way-addon-build` の追従先（`SKILL.md:64`）は、軌道の種類を足すときの `catalog.py`・`render.py`・`ami_dat.py` の 3 つだけ。訳・カタログの棚・`beta_check`・`lineup`・README は挙げていない。

### 8. 繰り返し起きたこと

| 起きたこと | 今の守り | まだ守りが無い所 |
|---|---|---|
| 物を足したときの追従の漏れ（訳 #396、カタログの棚 #398、`beta_check` #408・#412） | `check_texts.py`（#402）、`ingame/catalog.py --coverage`（#403）、`check_beta.py`（#410・#414）、`lineup.py --check`。前の 4 つの漏れは検査で止まる | `release.py --paks` の並べ忘れ、`release/readme.txt` の主な中身、README の羅列 |
| 見本の物の抜けに気づかない（#404） | #407 で見本の全部を `is_valid()` の判定に直した | 新しい見本が `null` と比べたときに止める検査は無い |
| 見本の雪の判定が、カタログの温暖側を雪にする（#392・#398 で 2 度直した） | `ingame/catalog.py` の注記（168 行付近。温暖側の x を 256 未満に置く） | 判定 `OX >= 256` が 8 本に残る（下の 9） |
| 共通の描画の変更の副作用 | 直した後に、その現象の検査を足した（#367 `check_snow_edge`、#368 `check_tram_band`、#381 `check_curve_join`） | 起きる前に気づく手順（下） |

- 共通の描画の変更の副作用は、この段で 4 組あった: #360（#363）→ #378（#381）、#354（#364）→ #365（#368）、#355（#361）→ #379（#384。効きの不足）、#394（#401）→ #413（#416 で取り消し）。
- #394 → #413 は、車庫の所だけを撮り、way-object（ガイド）を重ねた行き止まりを撮っていなかった。シートの PNG は別々の物（way と way-object）なので、シートの検査では重なりが見えず、本体の描き順の合成が要る。
- `check.sh` は、128・256（絵が全部ある）・256（絵のある物だけ）で同じ検査の並びを 3 回書く（96〜136 行、151〜157 行、160〜163 行）。#381 は 3 か所に足した。

### 9. ゲームの道具

- `ingame/narrow.sh`（53 行）・`maglev.sh`（72 行）・`monorail.sh`（47 行）は、名前・撮る所の一覧・注記のほかは同じ作り（`diff` を読んで確かめた。違いは、ゲームの写しの場所の名前、ポートの例、`SPOTS`（狭軌・リニアは「名前 x y」を 1 行ずつ、monorail は「名前:x:y」を空白で並べた形で、回し方も違う）、maglev の `ONLY` と `SNOW` の置き換え、起動後に見せる位置）。
- monorail の撮る所は #389 で `sample_spots.sh` の `MONORAIL_SPOTS` に移ったが、狭軌とリニアは自分の中に持つ（`sample_spots.sh` の `case` に `narrow.nut`・`maglev.nut` が無い）。#373 の精細化で、`sample_parallel.sh` の並列の撮影に載らない。
- 雪の判定 `OX >= 256` が残る見本は 8 本: `canal_crossing.nut:104`・`crossover_wall.nut:84`・`depot.nut:76`・`monorail.nut:90`・`narrow.nut:78`・`pole_sample.nut:109`・`sidewalk_struct.nut:113`・`suspended_sample.nut:150`。`canal.nut`・`maglev.nut`・`tram_catenary.nut` は `local SNOW = 9;` を書き換える形で、置き場所に縛られない。
- `round.py` の `FAMILIES` に狭軌・リニアが無い（`round.py`・`round_*.py` に `maglev`・`narrow` は 0 件）。#373 で精細化するなら足す。

### 10. 第 7 弾の候補で触る所

| issue | 触る所 | 先に直した方がよい物 |
|---|---|---|
| #418（リニアのカーブ・斜めの縦線） | `render.py` のリニアの節、`maglev_parts.py`、`sheetlib.py` の `_track_sheet`、`cells.py` | 案 3（壁の差し替え表・ループ・`render_layers` の引数の通り道）。案 4（確かめの手順）。prof のキーを足すなら案 10 |
| #373（汚し・精細化。狭軌・リニア・景観の補助） | `round.py`・`round_*.py`、狭軌・リニアの見本と `.sh`、`scenic_sample.nut`（撮る所は `sample_spots.sh` にある） | 案 5（`.sh` をまとめ、撮る所を `sample_spots.sh` へ）。見本を触るとき案 6（雪の判定） |
| #382（橋に見せる補助の way） | 物を足す追従先の全部 | 案 1（README の羅列）・案 12（追従先の一覧）。案 7（カタログの名前）は一緒に。物を足した次のリリースの前に案 8。「物を足す作業を並べない」は守る |

## 推測・未確認事項

- #418 の縦線の原因が、壁の切り口の面（5 の `cull_diag_wall_ends`）かは、確かめていない。issue にも未確認とある。取り込まなかった [PR #415](https://github.com/128na/simutrans-addon-dev/pull/415) は、斜め・カーブで切り口の裏面を描かないと草が出る恐れがあるとして外した（試していない）。案 3 は引数の通り道をそろえる整理で、縦線を直すとは限らない。
- 案 3 の「128 と 256 の PNG がバイトで同じ」は見込みで、描いていない。
- 雪の判定 8 本を直したときの、カタログの保存データの作り直しの要否は確かめていない。
- `canal.sh`・`depot.sh`・`crossover_wall.sh` などの `CAPTURE` のある `.sh` は、行数の差だけを見て、案 5 でまとめられるかは読んでいない。
- 次の所は読んでいない、または名前だけを見た: 記録の中身、`.nut` の敷き方の部分、`tram_catenary.sh`、blender-poc、`marking.py` の多角形の部分、#405 の画像。
- 「README の「」」の分け方は、見出しの名前の突き合わせによる（前回と同じ限界）。

## 結果どうしたか

コードは変えていない。直す案を、おすすめの順に並べた。起票はしていない（直すかどうかはユーザーが決める）。開いている issue（#418・#382・#374・#373・#369・#50）に当たる物は無かった（2026-12-01 に `gh issue list --state open` で見た）。

### 直す案（おすすめの順）

| 順 | 何を | なぜ | 場所 | 大きさ | check:user | 256 への影響 | 度合い |
|---|---|---|---|---|---|---|---|
| 1 | README の羅列を消す。7 行目の「今あるのは…」と経緯の列、47 行目の dat の名前の列を、`lineup.py` と物ごとの文書へのリンクにする。200 行目の「種類別の 4 つ」と版ごとのコマンドを、今の作り方と記録へのリンクにする | #380 のぶつかりの元で、食い違いが溜まっている（7）。#382 でも書き足す | `addons/ami/README.md` | 小（文書だけ） | 不要 | なし | すぐ直す |
| 2 | dat の読みを `check_lib.read_dats` にそろえ、提供用の物の除き方も 1 つにする。「1 つの dat は 1 つの物」を見る 2 つ（`check_beta.py`・`lineup.py`）は、`read_dats` の結果をファイルごとに数えて同じ所で止める（止まらなくなるなら、その 2 つはそろえない） | #303 が戻りかけている（1）。dat の書き方を変えたとき、検査ごとに読み方がずれる | `check_texts.py`・`check_beta.py`・`check_curve_join.py`・`ingame/catalog.py`、できれば `lineup.py`。描く側の `icons.py` は残す | 小 | 不要 | なし（256 の検査も同じ結果のことを確かめる） | すぐ直す |
| 3 | リニアの壁の差し替え表と「版 × 地上・高架」のループを 1 つにし、`cull_diag_wall_ends` を `_track_sheet` の両方の枝で `render_layers` に渡せるようにする（指定しない物の絵は変えない） | #418 がちょうどここを触る。今のままだと、壁の直しを 2〜3 か所に書き、切り口の口は効かない枝にある（5） | `blender/render.py`、`sheetlib.py`、`maglev_parts.py` | 小〜中。土台を触るので、ほかの描画の作業と並べない | 不要（絵が変わらない） | 128・256 のシートがバイトで同じことを確かめる | すぐ直す（#418 の最初の別コミットか、前の PR） |
| 4 | 共通の描画を変えたときの確かめの手順を足す: 前後で変わったセルを列挙して PR に載せ、変わったセルの形（行き止まり・カーブ・T字・坂など）ごとに、重ねる物（way-object・車庫）と隣のタイルを付けてゲームで前後を撮る | この段で副作用が 4 組。#401 は重ねた形を見なかった（8） | スキル `way-addon-build` の「確かめ方」。列挙は今ある `sheet_diff.py` でできるかを着手のときに見る | 小（文書。列挙の道具を足すなら小） | 不要 | 256 でも同じ手順 | すぐ直す（#418 の前） |
| 5 | `narrow.sh`・`maglev.sh`・`monorail.sh` を 1 つの共通のスクリプトにし、撮る所を `sample_spots.sh` に移す | #373 で狭軌・リニアを何度も撮る。今は並列の撮影に載らない（9） | `addons/ami/ingame/` | 小〜中。ゲームで 1 回流して確かめる | 不要 | 256 の撮影も同じ道具 | 次の段（#373）で触るとき |
| 6 | 見本の雪の判定 8 本を、`local SNOW = 9;` の形にそろえる。そろえたら、見本に `OX >=` の判定が無いことを `ingame/catalog.py --coverage` で見る（戻りを止める） | 同じ誤りを 2 度直した（#392・#398）。カタログの置き場所が x<256 に縛られる（9） | `ingame/*.nut` 8 本、`game.sh`・各 `.sh`・`ingame/catalog.py` の書き換えの側 | 小。温暖側・降雪側をゲームで 1 回ずつ流す | 不要（カタログの保存データを作り直すなら、保存はユーザー） | なし | 次の段で触るとき（#373 で `narrow.nut` を触るとき一緒に） |
| 7 | `ingame/catalog.py` の版・種類の名前を `blender/catalog.py` から引く | 写しが増え、物を足すたびに手で足す（4） | `ingame/catalog.py` | 小〜中 | 不要 | なし | 次の段（#382）で触るとき |
| 8 | `release.py` が、`build.py` の `KINDS` を引き（自分の写しをやめ）、そこにあって `--paks` に無い pak を知らせて止まる（外すときは明示する）。`release.py --check` で、`release/readme.txt` の主な中身に `build.py` の `KINDS` の pak の行が全部あるか（旧描画位置の pak を除く）も見る。README の「配る形」から版ごとの並びを減らす | 並べ忘れても止まらない（4）。物を足した次のリリースで漏れる。`readme.txt` は pak ごとに 1 行あり、足し忘れを見る物が無い（8） | `release.py`（`--check` の自己の確かめも） | 小 | 不要 | なし | 次の段で触るとき（次のリリースの前） |
| 9 | waytype・名前の頭・pak・種類・色・車庫の対応を 1 か所（`catalog.py`）に置き、`build`・`lineup`・`icons`・`ami_dat` が引く | #380 のぶつかった 8 つのうち 5 つ（`ami_dat.py`・`catalog.py`・`icons.py`・`build.py`・`release.py`）がこの場所（3・4） | `catalog.py`・`build.py`・`release.py`・`lineup.py`・`icons.py`・`ami_dat.py`。`beta_check.nut` は `check_beta.py` が守るので残す | 中 | 不要（絵・dat が変わらない） | 128・256 の dat と PNG が同じことを確かめる | 次の段で触るとき（次に waytype を足すとき。第 7 弾の候補に新しい waytype は無い）。代わりに「物を足す作業どうしを並べない」を割り当ての決まりにするだけでも、ぶつかりは避けられる。選ぶのは進捗管理 |
| 10 | 描き分けの辞書（prof）のキーの綴りを見る: 許すキーの集合を 1 か所に置き、登録のときに違うキーを止める | 綴りの違いが黙って既定値になる（5） | `sheetlib.py`、`render.py` の入口、blender-poc | 小 | 不要 | なし | 次の段で触るとき（#418 で `cull_*` のキーを足す・変えるとき） |
| 11 | `check.sh` の絵の検査の並びを、128・256・256（絵のある物だけ）で 1 つの関数にする | 検査を 1 つ足すと 3 か所に書く（8） | `addons/ami/check.sh` | 小 | 不要 | 流れる検査の数が前後で同じことを確かめる | 次の段で触るとき（次に絵の検査を足すとき） |
| 12 | 物を足すときの追従先の一覧をスキルに足す（訳・カタログの棚・`beta_check`・`KINDS`・`release/readme.txt`・物ごとの文書・新しい種類の物なら `tools/ci/pak_names_scenario/scenario.nut`（#383 で触った）。検査が止める物と、手で見る物を分けて書く） | スキルは 3 つしか挙げていない（7）。追従の漏れが 4 回起きた | スキル `way-addon-build` の 64 行 | 小（文書） | 不要 | なし | すぐ直す（#382 の前） |

- 1・2・4・12 は描画もゲームも要らない。1・4・12 は文書だけで、1 つの PR にまとめてもよい。
- 3 は土台の層なので単独で。2 と 11 は `check.sh`・検査を触るので、続けて 1 人で。

### pak256 の進捗管理に知らせる材料

- 新しく知らせる物は無い。前回知らせた 2 つ（コンクリートの粒、地面の決まりの写し）のうち、粒は #361・#384 で直した。`check_ground_mask.py` が pak256 の地面の決まりを写していることは変わらない。

### 直さないもの

| 何を | 直さない理由 |
|---|---|
| `_road_sheet`・`_track_sheet` を分ける | 今回 `sheetlib.py` を触った 4 件（取り消しの組を除く）は、どれも長い関数の中の数行で、ぶつかっていない。分けると全種類の絵の比べが要り、#418 と同じ所を動かすことになる。前回の「道路の形を足す段の前に見直す」に、「#418 で `_track_sheet` に枝を足すことになったら、その枝だけを関数に出す」を足す |
| `marking.py`（1089 行）を分ける | 増えた分は #383 のラウンドアバウト。触るのは路面表示の作業だけで、ぶつかっていない（前回と同じ） |
| `icons.py` の `describe` の「どれでもなければ線路」 | 忘れると `check_icons.py` の背景色の検査が落とす。案 9 をするときに一緒に消える |
| `check_beta.py` と `beta_check.nut` が運び手の選び方を 2 か所に持つ | Squirrel と Python で共有できない。`check_beta.py` の `--self-test` と、CI の検査がずれを止める |
| `monorail_power_dat_text` の改名 | 名前だけで、docstring に書いてある。次に呼ぶ物を足すときに一緒に |
| private の名前を別のモジュールから引くこと | 形の作りを共有するための物で、誤りは起きていない。公開の名前にすると触る所が広い |
| `describe.py` の材質の名前の `ami_` | 使うのは AMI だけ。名前を変えると材質の模様の種（名前で決まるか未確認）が変わるおそれがあり、得る物が無い |
| ADR の「README の」の 2 行（#350 の残り） | ADR は書いたら変えない。節は見出しの名前で物ごとの文書から引ける |
| 共通の描画の副作用を、シートの検査だけで止める | way と way-object の重なりは本体の描き順の合成が要り、検査が大きくなる。現象ごとの検査（今の 3 つ）と、案 4 の手順で足りる |
| 新しい見本が `null` と比べたときに止める検査（#404） | 見本を足すのは段に数本で、見本の写しから書き始める（写しの元は #407 で直った）。また起きたら検査にする |
| README の羅列・`release/readme.txt` の説明の文と dat を突き合わせる検査 | 羅列は案 1 で消えれば突き合わせる物が無くなる。`readme.txt` は pak の名前の行だけ案 8 で見る。行の中の説明は遊ぶ人に向けた文で、名前の一覧は `lineup.py` が別に作るので、突き合わせられない。案 12 の「手で見る物」に入れる |
| README の手順の節（「導入と検証」「pak の大きさ」「ビルド」）を別の文書に分ける | 回数の元だが、小さな箇所に分かれていてぶつかったのは「ビルド」の長い 1 行だけ。案 1 の後に、まだ食い違いが出るなら見直す |
