# 調査ログ: v1 の見直しの直す案が pak256 の使っている所に効くか（#474）

（2026-12-03。AMI は main の `f55435f5`、pak256 は main の `b5a8441`（`128-bit-net/pak256`）を読んだ。行番号はこれらのコミットのもの）

## 目的 / 発端

[v1 の始めのコードの見直し](2026-12-03_code-review-v1.md) の後、pak256 が AMI の描く道具を直さずに使って自前の道の絵を描き始めた（pak256 の issue [#328](https://github.com/128-bit-net/pak256/issues/328)）。直す案のうち `addons/ami/blender/` の使い方（呼び出しの引数・関数名・ファイルの場所・出力の形）を変えるものが、pak256 の使っている所に効くかを確かめた。効くものはマージ前に pak256 に知らせる。

## 分かったこと（事実）

### pak256 が使っている所

pak256 は AMI を 2 とおりに使い、どちらもコミットを固定している。AMI のマージだけでは壊れず、pak256 が固定を上げたときに効く。

| 使い方 | 固定 | 読む・呼ぶ物 |
|---|---|---|
| 自前の道の絵と dat（`tools/ami_way.py`・`tools/ami_way_blender.py`） | `infra/ami.env` の `f55435f5` | `ami_dat.dat_text(name, sheet)`（引数 2 つ。`ami_way.py:101`）と、その出力の行の形（絵の参照 `<base>.行.列`、`obj=`・`name=`・`copyright=`・`intro_year=`・`topspeed=`・`cost=`・`maintenance=`。`ami_way.py:63-82`）。`import render`（読み込むだけでは描かない）、`render.R`・`render.catalog`、`catalog.profile`、`R.ROAD_PROFILES`（キー `sheet`・`prefix`）、`R.road_sheet`、`R.run_targets`（`ami_way_blender.py:14-30`）、`way.json` の `profile` のキー（`R.check_profile_keys` が見る）。環境変数 `SHEET_PAK_SIZE`・`SHEET_BLENDER`・`AMI_ADDON`・`PAK256_WAY_SPEC`。出力は作業の場所の `src256/<名前>.png`。`tools/blender/` の `render_slots`・`sheet_settings` |
| AMI の 256 版の zip（`tools/build_ami256.py`） | `vendor/ami/build.env` の `2f429b0` | `catalog.SCALED_TARGETS`・`SCALED_CROSSING_SHEETS`・`MONORAIL_TUNNEL`（`:166-167`）、`blender/ami_dat.py` の実行と `src256/` の dat、`blender/icons.py` とその `[icon] …シートが無い` の行、`tools/blender/render_parallel.py` の最後の行、名前を並べた `check_*.py`、`PAKS` の名前、`release/text/*.tab`。子の環境から外す変数の一覧 `SCRUB`（AMI に描き分けの環境変数を足すなら関係する） |

今 pak256 が自前で描いている物は、`ami_road_local` を手本にした道路 1 つ（`infra/road/pak256_road_trial/way.json`、`profile` は空）。

### 直す案ごと

案の番号は元の記録の「直す案」の表のもの。

| 案 | `blender/` の使い方を変えるか | pak256 の使っている所に効くか | 守る条件 |
|---|---|---|---|
| 1 README の way の行を分ける | 変えない | 効かない（文書だけ） | なし |
| 2 路面軌道を複数にする（#475） | `catalog` に名前を足し、`dat_text` の中の `name == catalog.TRAM`（`ami_dat.py:358`）を直す | **条件つきで効かない**。pak256 は `catalog.TRAM` を読まないが、`dat_text` は呼んでいる | `dat_text(name, sheet)` の引数を変えない。名前 `ami_tram` と `catalog.TRAM` を残す。今ある物の出力の変化は #475 が意図した分（`ami_tram` の速度 60 → 80）だけにする |
| 3 地下の way の定義を 1 か所にする（#477） | `dat_text` の中の `system_type`（`ami_dat.py:346`）と、`icons.py` を直す | **今の呼び方には条件つきで効かない**。6 件の中で、pak256 が呼ぶ所に一番近い | `dat_text` の引数と今ある物の出力・アイコンの絵を変えない。`icons.py` の `[icon]` で始まり「シートが無い」を含む行を残す（`build_ami256.py:292-312` が読む） |
| 4 木まくらぎの版を決める・`Track` に版の指定を足す（#476） | `catalog.Track` と `TRACKS` | 効かない（pak256 の `.py` は `TRACKS`・`Track` を読まない） | 今ある物の名前を変えない |
| 5 並べ方の取り決め | 変えない | 効かない（進め方だけ） | なし |
| 6 iss の比べの撮影スクリプトの写しを増やさない | 変えない（`ingame/`） | 効かない（pak256 の `tools/`・`objects/` の `.py`・`.nut` に `ingame/` を読むコードは検索で無かった。文書の言及だけある） | なし |

6 件とも、上の条件を守れば、今の pak256 の呼び方に対して引数・関数名・ファイルの場所・出力の形は変わらない。マージ前に pak256 に知らせる必要がある案は、今の時点では無い。次のときは、その PR のマージ前に知らせる。

- 条件を守れないとき。
- pak256 が高架・橋・トンネル・車庫の dat も `ami_dat.py` から作るようになった後の案 3（下の「推測・未確認事項」）。

案とは別に、v1 で足す物と値の変更は、pak256 が固定を上げると届く。

- #475 は `ami_tram` の速度を変える（名前は変えない）。
- 新しい物は、`src/` に png があれば `catalog.SCALED_TARGETS` に自動で入り（`catalog.py:396-412`）、256 の組みの対象になる。描かせない物は `SCALED_EXCLUDED`（`catalog.py:399`）に理由を付けて書く。
- 新しい名前には `release/text/*.tab` の訳が要る（`check_texts.py`）。`PAKS` に無い pak を足すときは、`build_ami256.py` の側も直す必要がある。

案 2・3 の受け入れ条件に足すなら: 「今ある way の `ami_dat.py` の出力（128 と 256 の dat）は、issue で決めた変更のほかは変わらない」。

## 推測・未確認事項

- pak256 の自前の道路の一式（pak256 の #329）・線路（#330）・路面軌道と架線（#331）・踏切（#332）・運河とモノレール（#333）は 2026-12-03 の時点で開いた issue で、開いている PR は無かった。AMI のどの呼び口を新しく使うかは未確認。今の `ami_way.py` は `dat_text` だけ、`ami_way_blender.py` は道路（`ROAD_PROFILES`）だけを扱う。高架・橋・トンネル・車庫に広げると `bridge_dat_text`・`tunnel_dat_text`・`depot_dat_text`・`TUNNELS`・`ELEVATED`、線路・路面軌道に広げると `R.TRACK_PROFILES` などを使うと考えられるので、案 2〜4 を実装するときに pak256 の main をもう一度読む。
- pak256 の側のコードは読んだだけで、AMI を直した状態で `ami_way.py`・`build_ami256.py` を流してはいない。
- pak256 の `tools/test_stations.py:117` は AMI の路面軌道の架線の柱の位置を値で写している。直す案に柱を動かすものは無い。

## 結果どうしたか

コードは変えていない。起票も issue への書き足しもしていない（受け入れ条件に足すことと、マージ前の通知の扱いは、進捗管理に渡した）。元の記録の冒頭に、この記録へのラベルを足した。
