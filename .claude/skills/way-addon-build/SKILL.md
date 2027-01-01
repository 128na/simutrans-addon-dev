---
name: way-addon-build
description: Simutrans の way 系アドオン（AMI の線路・道路・側壁・架線・高架・橋脚・橋・トンネル）を Blender のスクリプトで作る・直すときの作業手順。手本を refs の索引から引く、本体のソースで確かめる、確認用の色で見てからゲームで見る、どのファイルを直すか、確かめ方、サブエージェントへの任せ方。「AMI の次のステップを進めて」「高速線/道路/路面軌道を作りたい」「側壁を付けたい」「高架/橋/トンネルを作りたい」「back/center/front を作りたい」「基盤がはみ出す/すき間が出る」「壁に縦線が出る」「手前の絵（frontimage）を分けたい」「雪の絵を足したい」「分岐の絵 / switch 画像を作りたい」「新しい way アドオンを足したい」と言われたとき、addons/ami の render・dat・ingame を直すときに使う。本体の描き方・dat のキー・持ち分などの決まりは docs/reference/way-addon.md（入口。そこの表から要る文書を引く）、手本の場所は docs/reference/refs-index.md を読む。位置合わせ（つなぎ目のずれ）は way-calibration スキル。
---

# way アドオンを作る・直す手順（Blender のスクリプト）

ここには作業の進め方だけを書く。作業の前に次を読む。

- 決まり（本体の描き方、持ち分、dat のキー、側壁・基盤の作り）: [docs/reference/way-addon.md](../../../docs/reference/way-addon.md)。入口なので、先に読んでから、「どの文書を読むか」の表で要る文書（分岐の絵、部品の大きさ、信号機、描画の道具の癖）を引く
- 手本の場所と使ってよい範囲: [docs/reference/refs-index.md](../../../docs/reference/refs-index.md)
- アドオンの今の状態とできたと言う条件: `addons/<アドオン>/README.md`・`ACCEPTANCE.md`
- 位置合わせ: [way-calibration](../way-calibration/SKILL.md)

## 1. 進め方

1. **最新の `main` から始める。** `git status -sb` で今のブランチと遅れを確かめ、issue の範囲と言葉（`close` と `center` など）を自分の言葉で言い直す
2. **手本を先に見る。** `refs-index.md` で作るものを引き、iss の dat と絵を読む。標準とのつなぎ、線の本数や高さ、雪、橋・トンネルのキーは pak128 も見る。数値は手本から測る
3. **本体のソースで決まりを確かめる。** dat のキー・絵の番号・建設の条件は `../simutrans/descriptor/`・`bauer/`・`script/api/` を読む。リファレンスに無い決まりを確かめたら、確かめた場所を付けて足す
4. **受け入れ条件を確かめる。** `ACCEPTANCE.md` の該当の行を確かめ、足りなければ足す
5. **確認用の色でセルを見る → ゲームで見る。** `SHEET_LAYOUT=1` で部品ごとの単色で描き（`work/layout/`）、形が合ってから通常の色で描いてゲームに入れる。シートを台本で切り出すときは[セルと雪の行の読み方](../../../tools/README.md#シートのセルと雪の行絵を自分で切り出すとき)
6. **自分で見つける。** 描いたセル、ゲームの見本、判定ツールで確かめる。ユーザーに指摘された欠陥は、次から同じものが見える区画か判定に足す
7. **ユーザーが確かめられる形で止まる。** 見る場所の座標と観点を一覧にする。止まり方は、誰から頼まれたかで分ける
   - ユーザーから直接頼まれたとき: 見本を敷いたゲームを開いたままにする（ゲームは最小化で起動するので、タスクバーから戻して見ると伝える）。ローカルでコミットして止まる（push・PR・マージは指示を待つ。[AGENTS.md の「コミットと PR」](../../../AGENTS.md#コミットと-pr)）
   - 進捗管理から割り当てられた作業者（issue に `status:in-progress`）: push・PR・マージは同じ節の例外に従う。ゲームは開いたままにせず、作業者の手順書（作業の置き場の親フォルダの `.agents/roles/worker.md`）のとおり、自分が起動したゲームを閉じてから終える。ユーザーに見てもらう所は、ゲームではなく PR のスクリーンショットで渡す
8. **分かったことを書き分ける。** 決まりはリファレンスへ、経緯は `docs/records/` へ、手順が変わったらこのスキルへ

作業の報告（PR を作るときは本文）には「見た手本」を書く。

```text
見た手本: <ファイル:行または画像のセル> / 取り入れたこと / 取り入れなかったことと理由
```

## 2. 「できない」と言う前に

「本体の制限」「作れない」と報告するのは、次の 4 つを済ませてからにする。

1. 検証環境の差を除いた（exe の版、`script/`、入れた pak、保存データ）
2. アドオンの `build.py` と同じ設定で作った（AMI は `pak256`。試しの pak も同じ）
3. 同じことをしている手本を、refs の実物でゲームに出して比べた
4. 本体のソースの該当する箇所を示せる

報告には、見た手本のファイルと、試した条件を書く。

## 3. どこを直すか

描画の共通部分は `tools/blender/sheetlib/`。アドオンは設定と名前を持つ。設定の分け方は [tools/README.md](../../../tools/README.md)。

| もの | 役目 |
|---|---|
| `addons/ami/blender/catalog.py` | 軌道の種類の表（Blender を使わない）。way・基盤・高架・橋・トンネルの名前を導く |
| `addons/ami/blender/render.py` | AMI のプロファイル（`TRACK_PROFILES`。種類ごとの設定は `TRACK_SETTINGS`）と描く対象（`SHEETS`） |
| `addons/ami/blender/ami_dat.py` | dat の書き出しと値。dat は手で書かない |
| `addons/ami/blender/addon_config.py` | 判定の道具が読む名前の対応 |
| `addons/ami/pack/build.py` | makeobj で pak を作る |
| `addons/ami/ingame/sample.nut` | ゲームに敷く見本。先頭の `TRACK` で軌道の種類を選ぶ |
| `Datum(drop, ground)` | 基準面。`bed`（路盤）と `rail`（走行面）。描画位置のずれは部品ではなく基準面が持つ |
| `Part` | 部品。基準面・横幅の倍率・材質・形・まとまり（`group`） |
| `assemble` | 部品を経路ごとに作り、基準面の分だけ動かし、坂を当て、タイルの外を切る |
| `build_base` | 基盤と高架の躯体。残した壁の外側を削る |
| `render_layers` | 高さのある部品を別の層として描き、奥と手前の絵に分ける |
| `TRACK_PROFILES` のキー | シート名・基準面・`groups`・`walls`・`snow`・`skin`・`snow_skin`・`replace`・`track_parts`・`parts`・`bed_fills` など。意味は `tools/README.md` と `track_sheet` の説明 |

- AMI の軌道の種類を足すときは、`catalog.py` の `TRACKS`、`render.py` の `TRACK_SETTINGS`（部品と材質は上のキーで渡す）、`ami_dat.py` の `VALUES` に足す。共有の壁・架線・橋脚は足さない。旧描画位置の版（`OLD_TRACKS`。`TRACK_SETTINGS` が新の設定から導き、壁・架線・橋脚も旧用が別にある）も要るので、`TRACKS` に足したら `OLD_TRACKS` の分も増える（ADR 0011）。waytype が `track` でない軌道（狭軌）は `TRACKS` に入れず別に持つ（[AMI の「狭軌の作り」](../../../addons/ami/docs/objects/narrow.md)）
- 部品を足すときは、乗る基準面を選ぶ。部品ごとに位置を足し引きしない
- 寸法・色は名前の付いた定数にする（ADR 0005）
- 共通部分を直したら、既存のアドオン（凍結した blender-poc は除く）のシートが変わらないことを確かめる
- 描き直しは `python -X utf8 ../../tools/blender/render_parallel.py [--jobs 16] <対象>...`。ログは `work/render_<対象>.log`。ほかの作業者と同時に描いても、Blender の数は共有の描画の枠（`SHEET_SLOTS`）を超えない（`tools/README.md` の「描画が遅いとき」）
- Boolean は `sheetlib` の `boolean()` を使う（`tools/README.md` の「描画が遅いとき」）

### 物を足すときの追従先（AMI）

上の表と軌道の種類の項のほかに、次をそろえる。

push の前は、リポジトリの直下で `python -X utf8 tools/ci/pick_tests.py` を流す（変えたファイルから検査を選ぶ。使い方は [AMI の README の「ビルド」](../../../addons/ami/README.md#ビルド)。#1656）。

検査が止めるもの（`check.sh`。CI でも走る）:

| 追従先 | 止める検査 |
|---|---|
| 新しい waytype: `blender/icon_info.py` の `WAY_BG`（背景色） | `check_icon_cards.py`・`check_icons.py` |
| 新しい名前の頭: `blender/catalog.py` の `NAME_KINDS`（アイコンの地の色・字と、一覧の種類の呼び方） | `lineup.py --check`・`check_icon_cards.py`（`icons.py` も流したときに失敗する） |
| アイコンの無い道（メニューに出さず、道具が敷く物）: `addons/ami/checks/pak_hidden.tab` に `<種類><タブ><名前><タブ><理由>` を足す | `tools/ci/check_pak_load.py`（CI。手元の Windows では飛ばすことがある） |
| 新しい waytype の車庫: `ami_dat.py` の `DEPOT_VALUES` | `ami_dat.py`（`KeyError`） |
| 札の控え `checks/check_icon_cards.txt`（`check_icon_cards.py --update` で書き直し、差分を読む） | `check_icon_cards.py` |
| 訳 `release/text/ja_ami.tab`・`en_ami.tab` | `check_texts.py` |
| アイコンの左上の新しい漢字の札: `docs/objects/icons.md` の「物 × 左上」の表の行に足す。表の左上の列は、説明の文でも 1 字を「」で囲むと札の字として読まれる。上の `pick_tests.py` が選ぶ（#1089・#1091・#1650 で CI が落ちた）。見るのは字だけで、物の行があるかは見ない | `tools/ci/test_doc_lists.py`（`md-links` の CI。`check.sh` では走らない） |
| `addons/ami/README.md` の「もの \| 名前」の表（dat の `name=` が、表の `…` の型のどれかに当たること。読み方は検査の先頭の説明）。型に当たる名前（今ある行の版違い・way の名前の型など）は、行を足さなくても通る。上の `pick_tests.py` が選ぶ（#1669） | `tools/ci/test_doc_lists.py`（`md-links` の CI。`check.sh` では走らない） |
| 盛土の dat の割り当て（`ami_dat.py` の `embankment_dat_text`。`image[…]`・`diagonal[…]` のキーと、閉じた斜め用・四角錐の版の指す先）や盛土のシートの形を変えるとき: 期待するセルと形を直す（`check_embankment.py` の `check_closed`・`check_diagonals` など。#1045 で `_closed` の斜めのキーを足したときは、検査が古い決まりのまま落ちた） | `check_embankment.py` |
| 検証マップ（`ingame/checkmap.py`）は dat から自動で敷くので、足し先は無い。風景・組み合わせを見せたいときだけ `ingame/catalog.py` の `REUSE` | `checkmap.py --plan`（`check.sh`） |
| `ingame/catalog.py` の `REUSE` の区画（見本の nut を流す枠。1 区画は 100×90 マス）の重なり。枠より大きい区画は `EXTENT` に実寸を書く（検査が見るのは申告した矩形で、nut を直して範囲が変わったら `EXTENT` も直す） | `ingame/catalog.py --self-test`（`reuse_overlaps`。`check.sh`。#837） |
| 新しい waytype: `ingame/beta_check.nut` の `WT`（`air = wt_air` のような waytype の表）。way-object・車庫・building の stop と extension（操車場・プラットホーム・料金所・滑走路の端の建物）を足すなら `CARRIER` にも、車庫なら `DEPOT_OBJ` にも（要る表は `checks/check_beta.py` の `NEEDS`） | `check_beta.py`（`check.sh`。足し忘れは CI で落ちる） |
| `ingame/beta_check.nut` の敷き方と表 | `check_beta.py`（実際に敷けるかは `beta_check.sh` をゲームで流す） |
| `build.py` の `KINDS`（新しい名前の頭）、`lineup.py` の `kind_label`（新しい obj） | `lineup.py --check` |
| `release.py` は `build.KINDS` を引く。配る時の `--paks` の並べ忘れ | `release.py`（`check.sh`） |
| `release/readme.txt` の pak の行・盛土の項のアイコンの右下の字（`check_icon_cards.txt` と比べる）・動作確認の行の検証の本体の版（`game_lib.sh` の `EXE` の既定） | `release.py --check`（`check.sh`） |
| 意図して空にしたセルの控え `checks/check_cells.allow.txt`（`check_cells.py` が「空のセルを指す」で落ちたら、描き忘れ・dat のセルのずれでないと確かめてから `python -X utf8 checks/check_cells.py --update` で書き直し、差分を読む） | `check_cells.py`（`check.sh`） |
| アイコンの字: `blender/icon_font.bdf` に無い字（例: 「空」）は、`m+10r.bdf` から写して足す（手順は `docs/objects/icons.md` の「字を足す」） | `check_icon_cards.py`（`icons.py` も「字が無い」で止まる） |
| 付属の建物（`type=extension`）の `ingame/beta_check.nut` の敷き方: extension は自分の駅（halt）の隣にしか建たない。空港の停留所を行き止まりに置く（無いと「No terminal station here!」）。見本の nut と `beta_check.nut` の両方に要る | `check_beta.py`（`check.sh` の後半で初めて落ちる。#831） |
| 航空・水・道路などの停留所の建物: `addons/ami/tests/test_station_waytype.py` の `WAYTYPE_BY_HEAD`（名前の頭 → waytype） | `test_station_waytype.py`（`pick_tests.py` と CI） |
| 升の地面いっぱいに舗装の画素を塗る建物（エプロンと同じく下の辺から 1px 出る）: `checks/check_depot.py` の `FLAT_PAVEMENT`（#1858） | `check_depot.py` |
| 新しい種類の物（scenario が列挙していない obj・建物の type）: `tools/ci/pak_names_scenario/scenario.nut` | `tools/ci/check_pak_load.py`（手元の Windows では飛ばすことがある） |
| 軒や庇が 1 升の箱の外へ出る建物: `checks/check_depot.py` の `OVERHANG`（上限の画素。ゲームの画面で隣の升との重なりに欠けが無いかを見てから足す。#2020） | `check_depot.py` |
| 升いっぱいに舗装する建物（奥の 2 辺の点線）: `blender/close_upper.py` の `SHEETS`（田畑は `WRAP` も）と `tests/test_close_upper.py` の `EXPECTED`、掛けないなら同じテストの `SMALL_GAP`・`NO_DOTS`（#1780・#2181。決まりは [way-addon.md](../../../docs/reference/way-addon.md)） | `test_close_upper.py`（どの一覧にも無い建物があれば落ちる） |

手で見るもの（忘れても止まらない）:

- `release/readme.txt` の行の中の説明の文（pak の行そのものは上の表の `release.py --check` が止める）
- 地方空港の建物で、足元がエプロンの舗装だけ（道の側の歩道を敷かない）の種類: `tools/blender/sheet_rows.py` の `AIR_BUILDING_APRON_KINDS`（描画と `render_after.py` が読む。#2008・#2020）
- 描くときにほかの対象のシートを読む対象を足したら、`blender/render_after.py` に先に描く対象を登録したかを確かめる（決まりと足し忘れの警告は [道具の癖の 8.2.4](../../../docs/reference/render-tools-quirks.md#824-描画シートsheetlib測る道具) の踏切の行。#2219）
- 見本の nut の物の一覧（`KINDS` など）へ足すと、区画が隣に重なることがある。足した後は、見本の敷き直しで隣の区画との重なりを見る（#2085）
- 新しい way: ゲームのタイル一覧でつなぎ目を測る道具（`tools/blender/seam_judge.py` など）が読む「dat の名前 → シート名」の `blender/addon_config.py` の `SHEETS`（`catalog.BUILT_WAYS` などに入らない way は 1 行足す。足し忘れても止まらない。#2256）
- 物の名前を手で並べているテスト（`addons/ami/tests/test_*_dat.py` の `NAMES`・`WANT`・`COSTS` など。今ある系統に物を足すときは、その系統のテストの並びにも足す。足し忘れても落ちず、新しい物が確かめられないだけになる）
- 物ごとの文書 `docs/objects/<種類>.md`。新しい文書なら README の「物ごとの作り」の表に 1 行
- `lineup.py` の `WAYTYPES` と `catalog.py` の `NAME_KINDS` の `label`（種類の呼び方。名前の頭が今ある行に当たると、way-object のほかは呼び方を足し忘れても止まらない）

## 4. 確かめ方

| 何を | どうやって |
|---|---|
| 部品の出方 | `SHEET_LAYOUT=1` で描いて `work/layout/` を見る。部品の色は `sheetlib/layout_colors.py` に足す |
| 一部のセルだけ試す | `SHEET_ONLY=ew,nse,diag_nw` を付けて描く。シートは `work/only/` に書かれ、`src/` は変わらない |
| 既存の絵が変わらない | `git status` の `src/` の差分と `tools/blender/sheet_diff.py` |
| 描画の道具を直して絵が変わらない（AMI） | 基準はコミット済みの PNG にせず、変更前のコードで描いた絵にする（コミット済みの絵が今の描画とずれていることがある）。`origin/main` の別の worktree で、直す作業と並べて描いておくと待ちが減る（同じ worktree で作るなら、新しい版を一時のコミットで退避し、変更前に戻して描き、新しい版に戻して描く）。描いた後は `icons.py`（全部）まで流してから比べる（[AMI の「ビルド」](../../../addons/ami/README.md#ビルド)）。全シートの比較は `sheet_diff.py` を `xargs -P8` で 1 組ずつ回す（約 1.5 分）。「出力が変わらない」ことを確かめるときは、`src/` のシートはバイトで比べてよい。`work/` の中間の PNG は日時などのメタ情報が入ってバイトでは一致しないので、画素（`sheet_diff.py`）で比べる。変更前後の 2 本は並べずに順に流す（並べると描画の枠を取り合う）。一部の対象だけを描き直して比べるときも、引数なしの `icons.py` まで流す（流さないと、アイコンとカーソルの札だけが食い違う）。比べた後は `src/` を戻す |
| `tools/blender/sheetlib` を直した（blender-poc） | 何もしない。[blender-poc](../../../addons/blender-poc/README.md) は凍結しているので、シートを描き直さない（#774） |
| 描く対象の集まりの前後（AMI） | 名前の一覧は `render_parallel.py --list`（描かない。[tools の「使い方」](../../../tools/README.md#使い方)） |
| `tools/blender/sheetlib` の共通の部分か `canal.py`・`canal_crossing.py`・`depot.py` を直した（運河） | AMI は運河（`ami_canal` と水路の踏切 7 個）を描くが、pak256 側の描き方は別なので、AMI の全対象が同じでも pak256 の運河の絵は変わりうる。[運河の絵の描き比べ](../../../tools/sheetlib-api.md#運河の絵の描き比べ)も流す |
| ゲームでの前後（AMI） | 撮影の手順を自分で作らず、`ingame/before_after.sh` を使う（見本の全区画をまとめて撮るのは `ingame/sample_parallel.sh`。モノレールも同じ道具。[AMI の「導入と検証」](../../../addons/ami/README.md#導入と検証)）。前の pak は、`git archive <前のコミット> addons/ami tools | tar -x -C <一時の場所>`（一時の場所は先に作る。`origin/main` を指すと、後から入ったほかの変更が混ざる）の写しでビルドし（使い終えたら写しを消す。`git worktree add` はフックに断られることがある）、`before_after.sh` の `PAKDIR_BEFORE` か `sample_parallel.sh` の `PAK=` で渡す。拡大の切り抜きは座標で決める（差分から位置を探すと片方が外れる）。隠れて見えにくい差は、並べるときに出る違う画素の数（`OUT/pairs/diff.tsv`）で確かめる。車両を待つ場面は `WAIT_NUT`。`game.sh` の既定の地図（`flat_1024_left_3`）と `before_after.sh` のカタログ（`ami_catalog`）は敷いてある場所が違うので、流用するときは地図を確かめる |
| AMI の全体 | README の「導入と検証」の順に `blender/ami_dat.py`・`build.py`・`ingame/sample_check.sh`・`ingame/sample_capture.sh`。全区画をまとめて撮るだけなら `ingame/sample_parallel.sh`（8 台） |
| シート全体の欠陥の候補 | `tools/blender/sheet_audit.py`（参照先の空セル、端の切れ、小さな穴と点、つないだときのすき間）。同じ作りの軌道は `--compare` で塗りの範囲を比べる |
| 画面の細い暗い縦の筋（前後の比べ） | `tools/blender/screen_lines.py`（[使い方](../../../tools/README.md#ゲームの画面を測る道具筋を拾う描いたコマを数える)） |
| 画面の筋やはみ出しを、どのコマが描いたか | `tools/blender/screen_cells.py`（[使い方](../../../tools/README.md#ゲームの画面を測る道具筋を拾う描いたコマを数える)） |
| ドットの欠け・はみ出し・接続部のずれ | 見たい所を `tools/blender/zoom.py` で 3 倍以上に拡大して読む。等倍の画像だけで「問題なし」としない（限界は [render-tools-quirks.md](../../../docs/reference/render-tools-quirks.md) の 8.3） |
| 色加減 | 前後の比較は `ALL=1` を付けた `sheet_diff.py`、タイルどうしの比較は同じ部品の画素の値で見る。小さな色の差は画像を読んでも分からない。最後の見た目はユーザーが見る |
| アイコン・カーソル（AMI） | 書き込みは `addons/ami/blender/icons.py`、ゲームのメニュー・カーソルの撮影は `addons/ami/ingame/icon_capture.sh`。流し方・札の字などの決まりは [AMI の「アイコン・カーソル」](../../../addons/ami/docs/objects/icons.md#アイコンカーソル25)。シートを描き直した後の流し直しの条件もそこにある |
| 雪 | 検証の地図（[render-tools-quirks.md](../../../docs/reference/render-tools-quirks.md) の 8.1）の降雪側（AMI の地図は x=512〜の台地）に同じ見本を敷く |
| 車両との重なり | スクリプトで走らせられるものは走らせ（`ingame/*_train.nut`）、決まったタイルに来た瞬間を `addons/ami/ingame/vehicle_shot.py` で撮る（[使い方](../../../addons/ami/README.md#導入と検証)）。最後の見た目はユーザーが見る |
| 斜めの継ぎ目・カーブの隣の行き止まりや T 字や坂（AMI のリニア） | `ingame/maglev.nut` の J・JU 区画（撮る所の名前は `j_*`・`tube_j_*`） |

### 共通の描画を変えて絵が変わるとき（AMI）

共通の描画のコードの直しは、狙った物の外の絵も変える（#401 は車庫の所だけを撮り、way-object を重ねた行き止まりの崩れ #413 を見落とした）。シートは物ごとに別なので、重なりはシートの検査では見えない。

1. 変更前のコードで描いた絵と比べ、**変わったセルを全部列挙して PR に載せる**（描き方と比べ方は上の表の「描画の道具を直して絵が変わらない」。`ALL=1` を付ける）
2. 列挙したセルを dat の絵のキーで引き、形（行き止まり・カーブ・T字・十字・坂・斜めなど）に分ける
3. 形ごとに、**重ねる物（way-object・車庫）と隣のタイル**を付けて、**地上・高架・雪**を前後に撮る（道具は上の表の「ゲームでの前後」）
4. 撮った前後は、目で見る前に `tools/blender/screen_lines.py` で新しく出た筋の候補を拾い、残った筋は `screen_cells.py` でどのコマの絵かを数える（[使い方](../../../tools/README.md#ゲームの画面を測る道具筋を拾う描いたコマを数える)）
5. 重ねる物が無いなど撮れない組み合わせと、撮らなかった形は、PR に「見ていない」と書く

### 順番（長い所を繰り返さない。AMI）

全部の描き直しとゲームの撮影は時間がかかる。次の順で、形が変わるたびにやり直す範囲を小さくする。

1. **変えた対象だけを描いて、撮影と調整を進める。** `render_parallel.py <変えた対象>...` → `build.py` → 撮影。セルだけを見る `SHEET_ONLY` は `work/only/` に書くので、ゲームの撮影には使えない。撮影は `ingame/sample_parallel.sh`・`before_after.sh` を使い、1 台ずつ撮る手順を自分で作らない
2. **変えていない物の確かめは、形が決まった後に 1 回。** 全部の描き直しと比べ（上の表の「描画の道具を直して絵が変わらない」）は、共通の描画のコードを触ったときに要る。方針が変わるうちに流さない
3. **`check.sh` は撮影の後に 1 回。** `check.sh` は中で `build.py` を呼ぶので、直後に `build.py` を流さない

### 分岐（switch・ex）の絵を直すとき

一つの要素だけ直して終わらせない（#205 で、高速道路の分岐の轍だけを直し、路肩の白線がカーブのまま残った。経緯は `docs/records/2026-11-23_ami-expressway-switch-diagonal.md`）。描き方の決まりは [リファレンス 9 章](../../../docs/reference/way-switch-images.md#9-分岐switchの絵otrp-専用)。

- 直したセルを、線路の手本（同じ分岐のセル）と並べて、次の要素を 1 つずつ見る: 轍、白線（路側線・中央線）、雪、壁、基盤、高架
- 並べた画像は 3 倍以上に拡大して読む（上の「ドットの欠け…」の行）
- 確かめた要素と、手本と違ったものを、PR の本文に並べる。見ていない要素は「見ていない」と書く

### 検査と修正を自分で回すとき

ユーザーの確認を待たずに「検査 → 修正 → 再検査」を回すときは、無限に続けないよう回数を数える。

- 同じ箇所の修正は 5 回まで。1 つのアドオンの修正は合計 20 回まで
- 上限に達したら修正を止め、残った候補と試したことを報告する
- 修正の回数と、直した箇所は記録（`docs/records/`）に残す
- 最後の見た目の判断はユーザーに残す。自動で確かめられた範囲と、確かめられなかった範囲を分けて報告する

## 5. サブエージェントに任せるとき

| 担当 | 任せること |
|---|---|
| メイン | issue の範囲、設計と名前と値の判断、「できない」の判定、報告の確かめ、ユーザーとのやり取り |
| `worker-basic` | 手本の調査と測定、結果の集計、3 倍以上に拡大した画像の欠陥探し。読み取りが中心 |
| `ticket-worker` | 1 つの issue の実装、描画、ゲームの確認、ローカルコミット。画像を読む作業もここで行う |
| `worker-light` | 変更箇所が決まった置換などの定型作業 |
| `reviewer` | コードと文書の確認。見た目の合否は任せない |

`ticket-worker` への依頼文には次を必ず書く。

- issue の番号と、始めるコミット
- このスキルと、読むリファレンス（`way-addon.md` とその表で引いた文書・`refs-index.md`）
- 見る手本と、報告に「見た手本」を書くこと
- 2 章の「できない」の条件
- 完了条件（`ACCEPTANCE.md` の行、敷く見本、ユーザーに見てもらう座標）
- どこで止まるか（1 章の 7。ユーザーから直接頼まれた作業ならローカルコミットで止まる）。ゲームは自分で起動した物だけ閉じること

長い作業は確認の区切りごとにコミットする。ユーザーの指摘は同じワーカーに続けて渡す。

## 6. 作業の注意

- モジュールの直下のループ変数や、関数の中の変数に、既にある関数・変数と同じ名前を使わない（`_side`・`half` を上書きして形が崩れた）
- 「タイルの境にある面」を探すときは符号を見る（両端が境にある側面まで消した）
- ゲームを名前でまとめて終了させない。自分が起動したゲームだけを閉じる
- 動作検証のゲームは検証の地図で起動する（地図の名前と決まりは [render-tools-quirks.md](../../../docs/reference/render-tools-quirks.md) の 8.1）。開くたびに空なので、見本は毎回流す
- 画像は必要なセルだけ切り出し、拡大して読む（`tools/blender/zoom.py`・`hcat.py`）。数値で判定できるものは先に数値で見る
- スクリプトのファイルは heredoc ではなく Write・Edit で書く
- 複数の物が共有する定数（例: 道路の中央線の破線の割り方 `CENTER_DASHES`）を変えるときは、先に `grep` で、その値を読んでいる・写している所（例: 路面表示の `marking.py`）を探し、描き直す対象に入れる
- ゲームの並べ方（隣のタイルとのつながり、斜めの描き方など）の理解が要る直しは、着手の前に本体の描画の決まりを調べる時間を見込む。決まりが分からないまま値を試さない
- PR のブランチで、後から main に入った道具（スクリプトなど）を使うときは、`git merge origin/main` で取り込んでから使う
- 片付けで `rm -rf` するのは `work/`・`dist/` など git 管理外の一時の置き場だけにする。その下に追跡しているフォルダ（AMI の `rounds/` など）があるときは避ける
- ゲームを起動するスクリプトを裏で流すときは、Bash ツールの `run_in_background` でコマンドそのものを流す。`( … ) &` で切り離すと、ツールの呼び出しが終わった時点で子が消えて空振りする。出力はパイプでつながずファイルに向ける（[AMI の「導入と検証」](../../../addons/ami/README.md#導入と検証)）
