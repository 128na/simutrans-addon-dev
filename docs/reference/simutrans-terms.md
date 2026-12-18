# Simutrans の用語集

Simutrans（本家 std と OTRP）の用語のうち、取り違えた例があるものを集める。OTRP に限らず、本家の用語も入れる。作業の前に、設定名・dat のキー・画面の言葉が出てきたら、ここで意味を引く。

- 日本語の表示は、本体の `ja.tab`（配布版の `simutrans/text/ja.tab` と、OTRP の `documentation/ja.OTRP.tab`）にある訳を使う。訳が無い物は「訳なし」と書く。
- 「本体のソース」は OTRP の `origin/OTRP-KUTAv6`（`boden/`・`bauer/` などの置き場。本家の今のソースは `src` の下の `simutrans` フォルダにあり、置き場が違う）。本家は `simutrans/simutrans` の `master`。
- 各項目の「確かめた場所」は、ソースの場所・記録・ゲームの表示。確かめられなかった事は「未確認」と書く。決まりを新しく確かめたら、確かめた場所を付けて足す。

## 項目

### closed diagonal（閉じた斜め）

| 欄 | 内容 |
|---|---|
| 意味 | 1 マスを被せた、狭い複線間隔の斜めの敷き方。ユーザーの言葉（2026-12-17。[issue #809](https://github.com/128na/simutrans-addon-dev/issues/809)）: 「allow closed diagonal で引ける 1 マス被せた狭い複線間隔での設置方法」。OTRP の実装では、1 つのタイルで、向きが重ならない曲がり 2 本が、タイルを分け合う（`boden/grund.cc` の `disjoint_diagonal`。判定の `ribi_t::are_disjoint_legs` は `dataobj/ribi.h` にあり、敷き途中で片方が単独の向きでも「重ならない」とみなす）。2 本目の作り方は、**同じ waytype は Ctrl（直進）も必要**、別の waytype は反対側の斜めの曲がりなら Ctrl なしでも作れる（`bauer/wegbauer.h` の `allow_closed_diagonal` のコメント、`wegbauer.cc` 375〜377 行）。ソースは「closed diagonal」を、設定の名前と、2 本が分け合うタイルの状態の両方に使う（`hausbauer.cc` の `build_station_on_closed_diagonal`） |
| 画面の表示 | 「allow closed diagonal」＝「斜めの併設を許可」（way builder など道具の窓のチェック。`gui/way_edit.cc` 128 行、`gui/overtaking_mode.cc` 158 行）。説明文は「1マスの向かい合う斜めに2本の道を併設できるようにします. 同じ種類の道ではCtrlも押してください.」。表示設定の「always allow closed diagonal」（`gui/display_settings.cc` 544 行）は、道具の既定を入にする。こちらと、その説明文は訳なし（配布版・OTRP の `ja.tab` に無い） |
| 設定・ソース | 設定 `always_allow_closed_diagonal`（`simuconf.tab`、`dataobj/settings.cc` 1358 行、`dataobj/environment.h`）。道具の側は `way_builder_t::allow_closed_diagonal`（`bauer/wegbauer.h`。AI・街の道路などでは既定で切）。2 本の way の組み替えは `grund_t::weg_erweitern`（`boden/grund.cc`） |
| 本家と OTRP | OTRP にある（上のソース）。本家の `master` に、設定・道具の窓の `allow closed diagonal` は見つからなかった。一方、本家の `obj/way/schiene.h` 26 行のコメントは、近い斜めの十字 1 本の way（`reserved2`・`enter2`）を「closed_diagonals」と呼んでいる。ユーザーの「std 版でも使える」（2026-12-17）が、この本家の近い斜め（Ctrl の直進で敷く十字 1 本の way）を指すのかは**未確認**。本家のどの版・どの操作かも未確認 |
| 取り違えやすい言い方 | 「closed」だけで言うと、踏切の `closedimage`（閉じた絵）や T 字路の閉じた側、運河の閉じた絵と混ざる。AMI #797 では「高架の closed に路面軌道を敷けない」の closed が、この閉じた斜めだった（AMI の名前ではなかった）。AMI の物の名前の `_closed` の末尾は、この閉じた斜めに敷く用の版（[ADR 0024](../adr/0024-ami-closed-diagonal-variant-naming.md)） |
| 確かめた場所 | 上のソースの行。取り違えた例と、閉じた斜めの道路 2 本に路面軌道を重ねられない事は [記録](../records/2026-12-17_ami-tram-closed-diagonal.md)、[way-addon.md](way-addon.md) の「閉じた斜め」の項。`ja.OTRP.tab` の 1304〜1307 行 |

### close diagonal（近い斜め）

| 欄 | 内容 |
|---|---|
| 意味 | 1 タイルずらして並べた、平行な斜め 2 本（OTRP の `way_desc.h` 236 行のコメント: 「two parallel diagonals one tile apart; every second tile is a four-way tile」。本家の `way_desc.h` にこのコメントは無い）。絵（way の `diagonal[close1]`・`diagonal[close2]`）と形の呼び名 |
| 閉じた斜めとの違い | 平行な斜め 2 本という**形**は同じで、呼び名が違う。**close は形と絵の名前**（dat のキー・`close_diagonal` の関数）、**closed は 2 本の way が 1 タイルを分け合う敷き方・状態の名前**（OTRP の設定・道具）。ただし本体のソースの呼び名は混在する（OTRP の `weg.cc` 1020 行は、2 本の way の敷き方にも「close diagonals」を使い、本家の `schiene.h` は近い斜めを「closed_diagonals」と呼ぶ）ので、言葉だけでは決めず、設定の名前（`allow closed diagonal`）か dat のキー（`close1`）で見分ける。OTRP の結果: Ctrl の直進（`straight_route_mode`）で、`allow_closed_diagonal` が入のとき、分け合うタイルは way 2 本。通常のルートで敷くと 2 本目が 1 本目に足されて十字 1 本の way（ribi 15）になり、近い斜めの絵があれば出る（`boden/grund.cc` 2159〜2164 行、`bauer/wegbauer.cc` 3274・3346・3382・3452 行、[way-addon.md](way-addon.md) の `straight=true`・`false` の記述）。近い斜めの絵が無い way を通常のルートで敷いた結果は**未確認** |
| 画面の表示 | 訳なし（配布版・OTRP の `ja.tab` に該当の語が無い）。AMI の文書では「近い斜め」と書いている |
| 設定・ソース | `way_desc_t::get_close_diagonal_image_id`・`has_close_diagonal_image`（`descriptor/way_desc.h`）、`weg_t::check_close_diagonal`・`is_close_diagonal`（`boden/wege/weg.cc`・`weg.h`）。dat の `diagonal[close1]`（北西と南東）・`diagonal[close2]`（北東と南西） |
| 本家と OTRP | 両方にある。符号の名前（`close_diagonal`・`close_diagonals`）は本家の `descriptor/way_desc.h`（68・194・206 行）と `obj/way/weg.cc`（180・260・412・453 行）にある（いずれも本家の `src` 以下の `simutrans` フォルダの中。`master`、2026-12-18 に読んだ）。本家は絵が無い近い斜めを普通の斜めの絵で描く（`weg.cc` 457〜459 行付近）。「2 本の way のまま」は OTRP の話 |
| 確かめた場所 | 上のソース。間隔と絵の割り当ては [way-addon.md](way-addon.md) の「近い斜め」の行（本家 r12021、OTRP の `check_close_diagonal`。ゲームで敷いて確かめた） |

### closedimage・openimage（踏切の閉じた絵・開いた絵）

| 欄 | 内容 |
|---|---|
| 意味 | 踏切（`crossing`）の dat のキー。`waytype[1]` の乗り物が来て踏切が閉じているときの絵が `closedimage`、開いているときが `openimage`。閉じた斜めとは関係ない |
| 画面の表示 | 絵のキーで、画面の表示は無い。踏切の訳は `ja.tab` の「踏切」 |
| 設定・ソース | `descriptor/crossing_desc.h`（`open_ns`・`closed_ns` など）。動き方は [way-addon.md](way-addon.md) の「踏切の開閉と水路の踏切」の行（`dataobj/crossing_logic.cc`。ゲームで確かめた） |
| 本家と OTRP | 両方にある（踏切は本家の機能。OTRP の `crossing_logic.cc` で確かめた。本家のソースで同じ形かは未確認） |
| 取り違えやすい言い方 | 「closed」を閉じた斜めの意味で言うときは、「closed diagonal」と書き分ける。踏切の絵は `closedimage`・「閉じた絵」と書く |

## 項目を足すとき

- 用語を取り違えた例（`docs/records/`・issue）から集める。推測で書かず、確かめた場所（ソースの行・記録・ゲームの表示）を付ける。確かめられなかった事は「未確認」と書く。
- 日本語の表示は、新しい訳を付ける前に、既存の `ja.tab`（OTRP と本家の配布版）にある名前を探す。
