# 調査ログ: v1 の始めのコードの見直し（物を足す前のリファクタの要否、#474）

（2026-12-03。読んだのは main の `f55435f5`。行番号はこのコミットのもの）

> Superseded by: [pak256 への影響の記録](2026-12-03_code-review-v1-pak256.md)（直す案が pak256 に効くかの追記だけ。本文はすべて有効）


## 目的 / 発端

AMI は v1（一旦の完成。[#480](https://github.com/128na/simutrans-addon-dev/issues/480)）に向けて再開した。v1 では次の 4 種を足す。

- 路面軌道の速度の段: `ami_tram` を 60 から 80 にし、40 を足す（[#475](https://github.com/128na/simutrans-addon-dev/issues/475)）
- 木まくらぎの線路（[#476](https://github.com/128na/simutrans-addon-dev/issues/476)）
- トンネルの中だけで使う線路 FFU（[#477](https://github.com/128na/simutrans-addon-dev/issues/477)）
- 地下の道路（[#478](https://github.com/128na/simutrans-addon-dev/issues/478)。#477 の後）

物を足す前に、コード面で片付けるべき物があるかを確かめる（2026-11-22 のユーザーの決定。観点は[前回（第 7 弾の見直し）](2026-12-02_code-review-stage7.md)と同じで、重なり・肥大・ぶつかりやすさ・読みにくさ）。進捗管理の依頼で、特に「4 種を足すときに触る所（way の一覧の表・dat の生成・描き出しの対象の表など）がぶつかりやすいか、並べて足せるか」を見た。

## やったこと

- 対象の PR: 前回の見直しの PR #436（`f172fb9f`）の後にマージした 16 件（#439・#445・#446・#449・#451・#452・#454・#456〜#460・#463・#465・#469・#471）。`gh pr list --state merged` で抜けは無かった。
  - 文書と調べだけの物: #439・#446・#451・#454・#456・#458・#460・#463・#465・#469（#447 の iss との比べの群と、Illustrator の道具）。
  - 絵を変えた物: #445（使われない口を畳む。絵は同じ）・#449（チューブの半透明のガラス）・#452・#457（ラウンドアバウトの腕と雪）・#471（踏切の停止線）。
  - 道具: #459（`shoot.py`）。
- 触ったファイルは main のコミット（`git log --numstat f172fb9f..f55435f5`）で数えた。画像・dat・`*.txt`・`*.tab`・`*.pak`・記録・`src*/` は除いた。
- ぶつかりは、PR のコミットの親が 2 つの物（取り込み）を `gh api` の commits で探し、`refs/pull/<番号>/head` を取って `git merge-tree --write-tree --name-only <親 1> <親 2>` で確かめた。force push は、timeline（`--paginate`）の出来事の種類を数えて、`head_ref_force_pushed` が無いことを見た。
- 4 種を足すときに触る所は、grep（`ladder`・`TRAM`・`TRACKS`・`system_type`）と、同じ形の物を足した過去のコミットの `git show --stat` で確かめた（`051460c6` ラダー、`1cb32a99` 狭軌、`40194c84` 路面軌道の架線）。
- カタログの棚の座標は `python -X utf8 ingame/catalog.py --list` で出した。
- 関数の長さは `ast` で数えた。ゲームと描画は動かしていない。`check.sh` も流していない（コードは変えていない）。

## 分かったこと（事実）

### 1. 前回の直す案の今

| 前回の案 | 今 |
|---|---|
| 1 スキルの「手で見るもの」の古い 2 行 | #439 で片付いた |
| 2 リニア・懸垂式・盛土の建物の使われない既定の口 | #445 で片付いた（判断 140 のとおり別の PR。全部のシートがバイトで同じことを PR に載せた） |
| 3 斜張橋の見本と段の並びの写し | 残る。`ingame/stayed.sh`（38 行）のまま。[#438](https://github.com/128na/simutrans-addon-dev/issues/438) で「次に斜張橋を触るとき」 |
| 4 提供用の dat の名前の 7 か所の写し | 残る。`ex_donors.dat` と `__ex_donor` の写しは前回と同じ場所にある（`check_lib.py:28`・`blender/ami_dat.py:66`・`build.py:71`・`blender/icons.py:52`・`blender/round.py:134`・`ingame/beta_check.sh:39`・`:43` ほか）。`release.py:172` の `"ami_rail_old"` も残る。#438 で「次にどれかの検査・組みを触るとき」 |

### 2. 触った回数（16 件。2 件以上の物）

| ファイル | 件数 | 層 |
|---|---|---|
| `docs/reference/iss-ai-source.md` | 3 | 文書（#446 で新しく作った） |
| `addons/ami/blender/render.py` | 2 | 一覧の表（#445・#449） |
| `tools/blender/sheetlib/maglev_parts.py` | 2 | 描くコード（#445・#449） |
| `tools/blender/sheetlib/marking.py` | 2 | 描くコード（#452・#457。差し引き +127 行） |
| `addons/ami/ingame/iss_compare.sh` | 2 | 道具（#454・#456） |
| `.claude/skills/way-refine-rounds/SKILL.md`・`addons/ami/docs/objects/maglev.md`・`marking.md`・`docs/reference/refs-index.md` | 各 2 | 文書 |

- 土台（`sheetlib.py`・`core.py`・`cells.py`）を触った PR は無い。
- 一覧の表で触ったのは `render.py`（#445・#449）と `icons.py`（#449）だけ。`catalog.py`・`ami_dat.py`・`build.py`・`lineup.py` は触っていない。
- 足したファイルの多くは `addons/ami/ingame/` の iss との比べの道具（15 個。下の 5）。

### 3. ぶつかり

| PR | 取り込みのコミット | ぶつかったファイル（`git merge-tree`） |
|---|---|---|
| #452 | `39e879cf`（`8e46e281` と `d3f4ea43`） | `docs/reference/iss-ai-source.md` |
| #457 | `846a6f29` | なし |
| #458 | `0805e084` | なし |
| #471 | `c15d4b68` | なし |

- force push の跡は無かった（#449・#452・#471 の timeline の出来事を数えた。ほかの PR は `head_ref_force_pushed` で絞った問い合わせが 0 件）。squash で入るので、跡の残らない物もありうる（前回と同じ限界）。
- #452 のぶつかり: ラウンドアバウトの作業者（#444）が、Illustrator を COM で流す方法と `util_round_about.ai` の隠しレイヤーの読み方を 3 行足した。同じ時に別の作業者（#450 → #451）が、同じ文書に同じ趣旨の節（`iss-ai-source.md` の 5 章・5.1・6 章）を書いて先にマージした。#452 は main の側を取り、自分の 3 行を捨てた（取り込みのコミットの題「take main's iss-ai-source.md」）。捨てた中身（COM で流す方法・入れ子のレイヤー・ラウンドアバウトの隠しレイヤー）は、main の 66 行（5.1）と 86・91・97 行（6 章）に同じ趣旨がある。
  - 原因は、並べた 2 つの作業が、同じ道具の癖を見つけて同じリファレンスに書いたこと。コードの作りではない。
- ほかの組は、始めた所が前の PR のマージの後で直列か、同じファイルを触っていない（#445 と #449 は `maglev_parts.py`・`render.py` を両方触るが、#449 は #445 のマージの後から始めた）。

### 4. v1 の 4 種を足すときに触る所

前提: 4 種とも新しい waytype ではない（路面軌道は `tram_track`、木まくらぎと FFU は `track`、地下の道路は `road`）。そのため、waytype ごとの表（`icons.py:55` の `WAY_BG`、`beta_check.nut:23`・`:24`・`:29` の `CARRIER`・`DEPOT_OBJ`・`WT`、`catalog.DEPOTS`）と、名前の頭で pak を分ける `build.py:47` の `KINDS` は触らなくてよい（名前を `ami_tram`・`ami_rail_`・`ami_road_` で始めれば）。

#### 4-1. 路面軌道 40（#475）: 路面軌道が 1 つの前提の所

`catalog.TRAM`（`catalog.py:107`）は文字列 1 つで、次の所がそれを 1 つとして使う。

| 場所 | 中身 | 40 を足したとき |
|---|---|---|
| `catalog.py:352` | `BUILT_WAYS.append(TRAM)` | 40 も並べる |
| `render.py:336`〜`345` | `TRAM_KEY` の描き分け（部品・汚れ・雪・`fill_back_band`）。`"label": "60"` は文字で書いてある | 40 の描き分けを足す。架線（`render.py:472`）は `TRAM_KEY` から作る |
| `render.py:832` | `SHEETS[catalog.TRAM]` | 40 も足す |
| `ami_dat.py:358` | `name == catalog.TRAM and not TRAM_SWITCH_IMAGES` | 今は `TRAM_SWITCH_IMAGES` が真なので効かない。偽にすると 40 だけ分岐の絵が残る |
| `check_tram_band.py:23` | `TRAM_KEY` の 1 つだけが `fill_back_band`（#365。256 で軌道の境に暗い線が出るのを止める印）を持つかを見る | **40 の描き分けに印が無くても止まらない** |
| `ingame/catalog.py:149` | 棚の `misc` に `names.TRAM` だけを置く | `--coverage` が 40 の抜けで止まる（CI。追従は強いられる） |
| `blender/round.py:63` | ラウンドの `tram` は `ami_tram` だけ | 40 を試すときに足す |
| 見本の `.nut`: `tram_sample.nut:18`・`tram_catenary.nut:9`・`ex_sample.nut:18`・`depot.nut:24`・`:25`・`:51`・`thumbnail.nut:107`〜`122` | `ami_tram` を文字で持つ | 40 の見本を撮るには書き換えが要る。`--coverage` は棚（`ingame/catalog.py`）に 40 があれば止めないので、見本の足し忘れには気づかない |

- `icons.py:112`（`startswith("ami_tram")`）と `build.py:48`（名前の頭 `ami_tram`）は、40 の名前を `ami_tram` で始めれば効く。
- `label`（`render.py:339` の `"60"`）は、描いた直後のアイコン・カーソルの仮の字。配る絵は `icons.py` が dat の `topspeed` から書き直す（`icons.py:17`・`:154`）。書き直していないシートは `check_icons.py` が `icon_cells.txt` で見つける（#330）。そのため、label が dat とずれても配る絵には出ないが、`render.py:249` の注記「label はアイコンの最高速度の数字」は今の役目と合わない。
- 過去の手本: 路面軌道の架線（`40194c84`）は、`catalog.py`・`render.py`・`ami_dat.py`・`lineup.py`・`release/readme.txt`・`ja_ami.tab`・`ex_donors.dat`・`rail.md`・`ACCEPTANCE.md`・README を触った。

#### 4-2. 木まくらぎ（#476）: `TRACKS` に入れると何が付くか

`catalog.TRACKS`（`catalog.py:79`）に `Track` を 1 つ足すと、次が自動で付く（`catalog.py`・`ami_dat.py`・`render.py`・`ingame/catalog.py` で `TRACKS`・`ALL_TRACKS`・`OLD_TRACKS` を回すループと内包表記の 21 か所。注記の行を除き、`for`・`in` のある行を grep で数えた 23 行から、`OLD_TRACKS` を作る定義（`catalog.py:86`）と `.nut` の配列を読む行（`ingame/catalog.py:280`）を除いた）。

- 通常の版 1・基盤の 4 版・高架の 4 版・橋・トンネル = 11 個、旧描画位置の版（`OLD_TRACKS`）で同じ 11 個 → 22 個
- 踏切 4 個（道路 4 種）・水路の踏切 1 個 → 合わせて 27 個。分岐の提供用の dat（`ex_donors.dat`）の塊も、通常・基盤・高架の版の新旧で 18 個増える（今の `ami_rail_slab` の塊を数えた）
- 描き分けは `render.py:250` の `TRACK_SETTINGS` に 1 件（旧は新から導く。`render.py:263`）、値は `ami_dat.py:76` の `VALUES` に 1 行（基盤・高架・旧は導く）

`Track` には、`Road.variants`（`catalog.py:54`）のような「作る版を減らす」口が無い。#476 は「どれを用意するかを案に書く」ので、減らすと決めたら `Track` に口を足し、上の 21 か所のループを直すことになる（一覧の表の層だが、線路の全部の名前を導く所）。

- **カタログの棚がずれる**（`ingame/catalog.py:133`〜`143`）: 線路の帯は `y=8` から 14 ずつ下へ並び、今は道路の最後（`road_expressway`）が `y=162`。`misc` は `y=190` の決め打ち、流用する見本（`REUSE`）は `y=206` から決め打ち（`--list` で確かめた）。
  - 新だけを足す（帯 1 本）と、道路の最後は `y=176`（10 行で `y=186` まで）で収まる。
  - 旧も付く（帯 2 本）と、道路の最後が `y=190` になり `misc` と重なる。重なりを見る検査は無い（`--self-test` は dat の読みだけ、`--coverage` は名前だけを見る）。
- 狭軌の木まくらぎ（`render.py:318` の `_NARROW_WOOD_SKIN`・`:321` の `_NARROW_WOOD_SNOW`）が、まくらぎの色の流用の候補になる（読んだのは名前だけ。中身が線路の軌間でそのまま使えるかは見ていない）。
- 線路の種類を名前で並べた見本: `crossing_sample.nut:13` と `canal_crossing.nut:16` は `--coverage` が踏切の抜けで止める。`ex_sample.nut:18`・`seam_slope.nut:6`・`old_seam.nut:36`・`old_seam.sh:19`・`old_seam_compose.py:21` は止めない（足し忘れても気づかない）。
- **踏切の見本は 4 × 4 の決め打ち**: `crossing_sample.nut` は `k < 16`・`TRACKS[k % 4]`・`ROADS[k / 4]`・`LEN = START + 16 * SP + 4`（`:18`・`:44`〜`:51`・`:66`〜`:68`）。線路の 5 本目は、配列に足すだけでなく数の書き換えが要り、区画も長くなる。カタログでは踏切の見本は `y=480` の列を `x=167` まで使い、リニアの見本は `y=520`（`ingame/catalog.py:181`〜`:183` の注記）。長くなった区画がほかの区画に当たるかは見ていない。

#### 4-3. FFU と地下の道路（#477・#478）: system_type が 0 と 1 しか無い前提の所

iss の FFU・地下の道路は `system_type=64` の way。AMI の生成と検査は、way の `system_type` を 0（地上）と 1（高架）だけで扱う。

| 場所 | 今 |
|---|---|
| `ami_dat.py:346` | `system_type={1 if name in ELEVATED else 0}` |
| `catalog.py:346` | `ELEVATED_WAYS`（高架の唯一の定義）。地下の集まりは無い |
| `icons.py:155` | アイコンの下の帯（構造）は、橋・トンネル・名前の `_elev_` だけで決める。地下の way は地上の way と同じ見た目になる |
| `lineup.py:105`〜`108` | 一覧の種類の札は `system_type == "1"` だけを見る。地下の way は「線路」「道路」になる |
| `ingame/beta_check.nut:38`〜`47` の `check_way` | 地上に `build_way` で敷き、高さ 0 か `ELEV_UP` のタイルを読む。トンネルの中にしか敷けない way は NG になるはず（ゲームでは試していない） |
| `ingame/catalog.py:70`・`:104`・`:128` | トンネルの棚は、中の way を地上に敷いてからトンネルを掘る形 |

- CI の `check_beta.py` は `system_type` を見ない（`check_beta.py:25` の `KEYS` に無い）。上の `check_way` の NG は、ゲームで `beta_check.sh` を流すまで出ない。
- 本体（OTRP）の `systemtype_t`（`simutrans/simtypes.h:153`）は 0・1・7・255 だけで、64 は無い。64 の way を本体がどう選び・描くかは読んでいない（#477 で確かめる事柄）。
- トンネルの dat は中の way を `way=` で書く（`ami_dat.py:331`）。今の線路・道路のトンネルの中の way は地上の way（`ami_dat.py:273`〜`278`）。
- FFU を `Track`、地下の道路を `Road` にすると、基盤・高架・橋・旧の版まで導かれる（4-2）ので、どちらも狭軌のトンネル（`catalog.py:186` の `NARROW_TUNNEL`、`render.py:873`、`ami_dat.py:278`）と同じく、名前の定数と表への 1 行ずつで足す形になる。
- 過去の手本: 狭軌（`1cb32a99`）は `catalog.py`・`ami_dat.py`・`render.py`・`icons.py`・`build.py`・`check_icons.py`・`release.py`・`release/readme.txt`・`ja_ami.tab`・README・ACCEPTANCE・`docs/objects/` と見本の `.nut`・`.sh` を触った。

#### 4-4. 4 種が同じ所に書き足す物（ぶつかりやすさ）

| 場所 | #475 | #476 | #477 | #478 | ぶつかるか |
|---|---|---|---|---|---|
| `addons/ami/README.md:29`（名前の表の「way（通常の版）」の 1 行） | ○ | ○ | ○ | ○ | **同じ行**。並べると必ずぶつかる |
| `ACCEPTANCE.md` の種類を並べた行（`:24`・`:41`・`:93`・`:120`・`:125` など） | ○ | ○ | △ | △ | 同じ行を書き換えうる |
| `ami_dat.py:76`〜`96` の `VALUES` | `:77` の下 | `:81` の下 | 線路の行の近く | 道路の行の近く | 足す所が 1 行以上離れていればぶつからない。`ami_tram`（`:77`）のすぐ下が線路（`:78`）なので、#475 は `:77` と `:78` の間、#476 は `:81` の下に足すと離れる |
| `src/ex_donors.dat`・`src256/ex_donors.dat`（生成物。`BUILT_WAYS` の順） | ○ | ○ | ○ | ○ | 足す塊の場所は違うが、同じ生成物。ぶつかったら手で合わせず、`ami_dat.py` で作り直す。`src256/` の dat は、v1 で 256 を受け入れ条件にしなくても書く要がある（`check_scaled.py:6` が `src/` と `src256/` の dat の名前の一致を CI で見る。256 の dat は Blender なしで作れる） |
| `release/text/ja_ami.tab`・`en_ami.tab`（名前の順） | `ami_tram` の近く | `ami_rail_slab` の後 | `ami_rail_` の中 | `ami_road_` の中 | 名前が違えば場所が離れる |
| `catalog.py` | `:105`〜`109` | `:75`〜`79` | 新しい定数と地下の定義（`TRACKS` には入れない。4-3） | 同じ地下の定義 | #477 と #478 は同じ所（直列なのでよい）。FFU を `TRACKS` に入れると #476 と `:79` でぶつかる |
| `render.py` | `:330`〜`345`・`:832` | `:250`〜`260` | トンネルの対象の近く | 同じ | 離れている |
| `icons.py:155`・`lineup.py:105`・`beta_check.nut:38` | | | ○ | ○ | 同じ所（直列なのでよい） |
| `release/readme.txt:28`〜`30`（pak の行） | `:30` | `:28` | `:28` | `:29` | #476 と #477 は同じ行。並べるとぶつかる |
| `ingame/catalog.py` | `:149` の棚 | `:133`〜`143` の帯の y（案 4） | `:104` のトンネルの棚（案 3） | 同じ | #476 と #477 は同じファイルの離れた所 |
| `docs/objects/rail.md` | 「路面軌道の作り」（`:64`） | 新しい節 | 新しい節 | `road.md` | 節が違えば離れる |

- 4 種とも土台（`sheetlib.py`・`core.py`・`cells.py`）を触る必要は、今の作りからは見当たらない（新しい描き分けは `render.py` の設定と描くコードの部品で足せる見込み。読んだのは設定の形まで）。
- v1 の管理 issue（#480）が直列にしているのは #477 → #478 だけで、#475・#476・#477 は並べうる。3 つを並べたときに同じ行を書くのは、README の名前の表の 1 行（3 つとも）、`release/readme.txt:28`（#476 と #477）、ACCEPTANCE の種類を並べた行。どれも文書で、後からマージするほうが合わせ直せば済む。コードの同じ行は、FFU を `TRACKS` に入れず（4-3 のとおり狭軌のトンネルの形で）、`VALUES` の行を線路の行から離して足す限り無い。FFU を `TRACKS` に入れると、#476 と同じ `catalog.py:79` の 1 行と、`render.py:250` の `TRACK_SETTINGS`・`ami_dat.py:78`〜`81` の隣り合う所を書くので、並べるとぶつかる。
- [#369](https://github.com/128na/simutrans-addon-dev/issues/369)（値の確定）は `VALUES` の全部の行を書き換えるので、物を足す 4 件と並べるとぶつかる（#480 の流れでは物が揃ってから）。

### 5. 道具と描くコード

- **iss との比べの撮影スクリプト**（#447 の群。#454〜#469）: `ingame/iss_g1r.sh`・`iss_g2.sh`・`iss_g3.sh`・`iss_g4.sh`・`iss_rest.sh` の 5 本（27〜38 行）は同じ作りの写しで、違うのは入れる iss の pak の並び・読む `.nut`・作業のフォルダの名前・撮る所（`for spot in …`）・降雪に塗る範囲・待つ秒（`iss_rest.sh` だけ）。`iss_compare.sh` だけは way の名前を引数で受ける汎用の形。
  - どれも引くのは記録（`docs/records/2026-12-0{2,3}_iss-compare-*.md`）だけで、README・スキルからは引かれていない。#447 の比べは終わっている。
  - 前回の案 5（撮影のスクリプトを 1 つに。#431）と同じ型の写しだが、こちらは調べの道具で、`sample_spots.sh`・`sample_parallel.sh` の並列の撮影に載せる物ではない。
  - v1 の 3 件は「iss と並べた画像」を求める（#476 は受け入れ条件）。地上の way なら `iss_compare.sh` で足りる。トンネルの中は `iss_compare.sh` の `.nut`（`iss_lineup.nut`。地上の区画）では敷けない。
- **`shoot.py`**（#459。300 行）: `main` が 167 行（描く・確かめる・組む・撮るを 1 つの関数で順に流す）。シート名と dat の名前が違う物（踏切）は扱わない（[#468](https://github.com/128na/simutrans-addon-dev/issues/468)）。v1 の 4 種はどれもシート名と dat の名前が同じ（踏切のシートは道路ごとに共通で、木まくらぎの踏切も同じシートを指す）。
- **チューブのガラス**（#449）: `render.py:642` の作業用のシート（`ami_maglev_tube_cover__glass`・`__nodiag`）を `src/` に書き、合成の後に消す（`render.py:813`〜`823` の `tube_cover_sheet`）。PNG の読み書きは RGBA を受けるように直した（`check_lib.py`・`check_cells.py`・`icons.py`）。
- `marking.py` は 1,125 行 → 1,252 行（ラウンドアバウトの腕。#452・#457）。`crossing.py` は 250 行 → 311 行（停止線。#471）。v1 の 4 種は路面表示・踏切の部品を触らない見込み。

### 6. 長さ

| ファイル | 今（行） | 前回 |
|---|---|---|
| `blender/render.py` | 1086 | 1061 |
| `blender/ami_dat.py` | 910 | 910 |
| `blender/catalog.py` | 415 | 415 |
| `blender/icons.py` | 649 | 639 |
| `sheetlib/sheetlib.py` | 1948 | 1948 |
| `addons/ami/README.md` | 459 行・104,232 バイト（`git cat-file -s`） | 458 行・103,296 バイト |
| `addons/ami/ingame/` のファイルの数 | 109 | 94 |

- 長い関数は前回と同じ（`_road_sheet` 574 行・`_track_sheet` 365 行）。新しく 60 行を超えたのは `shoot.py` の `main`（167 行。`ast` の `end_lineno - lineno + 1`）と `icons.py` の `main`（75 行）。

### 7. 文書

- 新しいリファレンス `docs/reference/iss-ai-source.md`（100 行）は、#446 で作り、#451・#459 が書き足した（3 件）。3 のぶつかりはこの文書で起きた。
- `addons/ami/README.md` を触ったのは #459（`shoot.py` の 1 行）だけ。前回 7 件だった README の触りは、この範囲では物を足す PR が無かったので少ない。1,500 バイトを超える行は 4 つ（204・227・231・249 行目）で、前回の 203・226・230・248 行目が 1 行ずれた物。新しくは増えていない（行数 458 → 459）。
- README の名前の表の「way（通常の版）」の行（`README.md:29`）は、way の名前を 1 行に並べる形。前回は「物を足す作業を並べないあいだはぶつからない」として直さなかった（[前回の記録](2026-12-02_code-review-stage7.md)の「直さないもの」）。v1 は物を足す作業を並べうるので、この条件に当たる（4-4・案 1）。
- `tools/README.md` は 154 → 166 行（#451 の Illustrator の道具）。スキル `way-refine-rounds` は #459・#463 で 1 行ずつ（256 で撮るときの下の way の注意）。`addons/ami/docs/objects/` は、絵を変えた PR が自分の物の節に 1〜3 行ずつ足した（`maglev.md`・`marking.md`・`monorail.md`・`crossing.md`）。
- ACCEPTANCE は、線路の種類を名前や数（「線路 4 種」「線路 5 種」）で並べた行が多い（`:24`・`:41`・`:93`・`:120`・`:125` など）。物を足す PR はこれらを書き換える（4-4）。

## 推測・未確認事項

- `system_type=64` の way を本体がどう扱うか（地上に敷けないか、トンネルの道具が中の way として選ぶか、地下の表示で描くか）は読んでいない。`simtypes.h` に 64 が無いので、`way_desc_t` の読み・`tool_build_way` の分け方に別の数え方がありうる。#477 の受け入れ条件どおり、作業者が本体のコードで確かめる。
- `beta_check.nut` の `check_way` が地下の way で NG になるのは、コードの読みからの推測（ゲームでは試していない）。
- 木まくらぎを `TRACKS` に入れたときの数（27 個）は、今の 4 種の名前の数え方からの計算。`SCALED_EXCLUDED`・`check_cells.allow.txt` に足す物が要るかは見ていない。
- チューブのガラスの作業用のシートが `src/` にあるあいだに、`catalog.SCALED_TARGETS`（`src/` の PNG の名前から作る。`catalog.py:412`）を読む別のプロセス（256 の描画）が走ると、`render.py:1072` の `_lost` で止まりうる。描画が途中で落ちて作業用のシートが残ったときも同じ。同じ作業ツリーで 128 と 256 を同時に描かなければ起きない見込みで、試していない。
- 4-4 の「ぶつかる・ぶつからない」は、行の位置からの見込み。git の 3 方向の合わせは、変えた塊が隣り合うとぶつかる（1 行以上離れていれば合わさる）として数えた。
- 次は読んでいない、または差分の大きさだけを見た: `marking.py` の #452・#457 の中身、`crossing.py` の #471 の中身、`tube_glass.py` の合成、`iss_*.nut`、`tools/iss_ai_layers.py`・`iss_ai_render.py`・`tools/illustrator/*`、記録の中身。

## 結果どうしたか

コードは変えていない。直す案を、おすすめの順に並べた。起票はしていない（直すかどうかはユーザーが決める）。

### 直す案（おすすめの順）

| 順 | 何を | なぜ | 場所 | 大きさ | check:user | 256 への影響 | いつ |
|---|---|---|---|---|---|---|---|
| 1 | README の名前の表の「way（通常の版）」の 1 行を、種類ごとの行（路面軌道・線路・道路）に分ける。FFU・地下の道路はトンネルの行か新しい行に書く形を決めておく | 4 種がみな同じ 1 行に名前を書き足す（4-4）。前回「物を足す作業を並べないあいだはぶつからない」として直さなかったが、v1 は #475〜#477 を並べうる | `addons/ami/README.md:29` | 小（文書だけ） | 不要 | なし | 物を足す前（#475〜#477 の着手の前に 1 本） |
| 2 | 路面軌道を複数にする: `catalog.TRAM` の横に路面軌道の並び（例 `TRAMS`。`ami_tram` の名前は保つ）を置き、`BUILT_WAYS`・`render.py` の描き分けと `SHEETS`・`ami_dat.py:358`・`ingame/catalog.py` の棚がそれを回す。`check_tram_band.py` は全部の路面軌道の描き分けを見る。`render.py` の label の注記を「描いた直後の仮の字（配る絵は icons.py が dat から書く）」に直すか、label を `VALUES` の速度から作る | 40 の描き分けが `fill_back_band` を持たなくても検査が止めず、256 で #365 の暗い線が 40 だけに戻りうる（4-1）。`TRAM` を名前で比べる所が 1 つ前提 | `catalog.py`・`render.py`・`ami_dat.py`・`check_tram_band.py`・`ingame/catalog.py` | 小。#475 の中で行う | #475 に含む | 256 の描画は要らない（`check_tram_band.py` は bpy を差し替えて描き分けの表だけを見る）。pak256 が 40 を 256 で組むときに #365 の線が出ないようにする | #475 の中（受け入れ条件に「`check_tram_band.py` が 40 も見る」を足す。256 を求める条件ではない） |
| 3 | 地下の way の扱いを 1 か所にする: `catalog.py` に地下の way の定義を置き（`ELEVATED_WAYS` は名前の集まりで、`ami_dat.py:346` は 0 か 1 しか出せない。名前 → `system_type` の表にするか、地下の集まりを別に置くかは、#477 の最初に本体の扱いを確かめてから決める）、`ami_dat.py:346` の `system_type`、`icons.py:155` の構造の帯、`lineup.py:105` の札、`beta_check.nut` の敷き方（トンネルを掘って中の way を読む）、`ingame/catalog.py` のトンネルの棚がそれを読む | 5 か所が 0 と 1 しか扱わない（4-3）。#478 が同じ所を書き足さずに済み、名前を足すだけになる | 上の 5 か所 | 中。#477 の中で行う。`beta_check.sh` をゲームで 1 回流す | #477 に含む | なし（256 の dat も同じ表から書く） | #477 の中（#478 はそれを使う） |
| 4 | 木まくらぎの作る版を #476 の案で決めてから、`TRACKS` に入れるかを選ぶ。減らすなら `Track` に作る版の口（`Road.variants` と同じ考え）を足す。旧も作るなら、`ingame/catalog.py` の `misc` と `REUSE` の y を下げ、帯どうし・区画どうしが重ならないことを `--self-test` で見る。踏切の見本（`crossing_sample.nut`）の 4 × 4 の決め打ちを、配列の長さから数える形にする | `TRACKS` に入れると 27 個が付き、外せない（4-2）。旧も付けるとカタログの帯が `misc`（y=190）と重なり、気づく検査が無い。踏切の見本は配列に足すだけでは 5 本目を敷かない | `catalog.py`・`ami_dat.py`・`render.py`・`ingame/catalog.py`・`ingame/crossing_sample.nut` | 小〜中。#476 の最初のコミットで | #476 に含む | 256 の dat（`src256/`）も同じ数だけ増える（`check_scaled.py` が見る）。256 の絵は v1 では描かない | #476 の中 |
| 5 | 並べ方の取り決めを割り当ての文に書く: #475・#476・#477 は並べてよい（#478 は #477 の後）。`VALUES` は離れた行に足す（#475 は `:77` の下、#476 は `:81` の下、#477 は狭軌の後の `:95` の下）。FFU は `TRACKS` に入れない（入れるなら #476 と直列にする）。`ex_donors.dat`（`src/`・`src256/`）がぶつかったら手で合わせず `ami_dat.py` で作り直す。README（案 1 を先にしないとき）・`release/readme.txt:28`・ACCEPTANCE・`rail.md` は後からマージするほうが合わせ直す。路面軌道 40 の見本の `.nut`（4-1 の表の最後の行）は `--coverage` が見ないので、割り当ての文に書く。#369 は 4 件の後 | 4-4 の表のとおり、同じファイルでも足す所が離れていれば合わさる。生成物と文書の行は、合わせ直しの手順を先に決めておくと迷わない | 進捗管理の割り当ての文（コードは変えない） | 小 | 不要 | なし | 割り当てのとき |
| 6 | iss との比べの画像は、地上の way なら `ingame/iss_compare.sh` を使い、群ごとの写し（`iss_g*.sh`）をもう 1 本増やさない。トンネルの中の比べ（#477・#478）が要るなら、`iss_compare.sh` に `.nut` を選ぶ口を足す形にする。今ある 5 本は、記録の再現の道具として残す | 5 本は写しだが、比べは終わり、記録だけが引く（5）。まとめても今の作業は楽にならない。v1 で同じ写しが増えるのを止めれば足りる | `ingame/iss_compare.sh`、#476〜#478 の割り当ての文 | 小 | 不要 | なし | v1 の 3 件の着手のとき |

- 1 は文書だけで、描画もゲームも要らない。2〜4 は各 issue の中の作業で、別の issue にしない（物を足す作業と同じファイルを同じ時に触るので、分けると並べられない）。
- 3 は #477 → #478 の直列（#480 の流れ）に乗る。2・3・4 は別のファイルか、同じファイルの離れた所なので、#475・#476・#477 を並べても互いのコードの行には触らない（4-4）。

#### 起票するときの題と受け入れ条件の案

| 案 | 題 | 受け入れ条件 |
|---|---|---|
| 1 | AMI: README の名前の表の way の行を種類ごとに分ける | `addons/ami/README.md` の名前の表で、路面軌道・線路・道路の名前が別の行にある。地下の way の書き場所が決まっている。docs-lint・md-links が通る |
| 2〜4 | （起票しない。#475・#476・#477 の受け入れ条件に足す案） | #475: `check_tram_band.py` が全部の路面軌道の描き分けを見て、40 にも `fill_back_band` がある。#477: 地下の way の定義が `catalog.py` の 1 か所にあり、`ami_dat.py`・`icons.py`・`lineup.py`・`beta_check.nut`・`ingame/catalog.py` がそれを読む。`beta_check.sh` で FFU が敷けた（ゲーム）。#476: 作る版が案のとおりで、`ingame/catalog.py --list` の帯と区画が重ならない |
| 6 | （起票しない。割り当ての文に書く） | — |

### pak256 の進捗管理に知らせる材料

- #475 は `ami_tram` の名前を変えない（issue のとおり。pak256 が使っている名前）。40 は新しい名前で足すので、pak256 の側の名前の一覧に 1 つ増える。
- v1 は 128 用で、256 を受け入れ条件にしない（`.agents/roles/pm-pak256.md` の「AMI v1 は 128 用で、256 は pak256 が受け持つ」）。ただし `check_scaled.py` が `src/` と `src256/` の dat の名前の一致を CI で見るので、v1 で足す物の 256 の dat（Blender なしで書ける）は `src256/` に入る。256 の絵は入らないので、pak256 が組むときに描く。
- 木まくらぎを `TRACKS` に入れると、256 の対象（`catalog.SCALED_TARGETS`）も同じ数（最大 27 個。踏切のシートは共通）だけ増える。
- この範囲で 256 の絵が変わった PR（#449・#452・#457・#471）は、PR の本文に 256 の記述がある（中身の照合はしていない）。#445 は 256 のシートもバイトで同じことを載せた。

### 直さないもの

| 何を | 直さない理由 |
|---|---|
| 前回の案 9（waytype の表を 1 か所に） | v1 の 4 種は新しい waytype を足さない（4 の前提）。条件に当たらない |
| 前回の案 11（`check.sh` の絵の検査の 3 か所） | v1 で絵の検査を足す予定は見当たらない。条件に当たらない |
| #438 の案 3（斜張橋）・案 4（提供用の dat の名前） | v1 の 4 種は斜張橋を触らない。案 4 は「検査・組みを触るとき」で、#477 が `beta_check.nut` を触るが、`beta_check.sh` の提供用の除き方（`:39`・`:43`）とは別の所。触るなら一緒に片付けてよい |
| `iss_*.sh` の 5 本をまとめる | 案 6 のとおり、増やさなければ足りる |
| `shoot.py` の `main` を分ける | 1 本の手順を順に流す関数で、#468 で手を入れるときに考えればよい |
| `iss-ai-source.md` のぶつかり | 並べた 2 つの作業が同じ癖を書いた物で、コードでは防げない。捨てた中身は main にある |
| `_road_sheet`・`_track_sheet` の長さ | 前回と同じ行数で、v1 の 4 種は土台を触る見込みが無い |
