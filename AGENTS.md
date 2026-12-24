# リポジトリの作業ガイド

## 構成

Simutrans アドオンのモノレポ。新しいアドオンは `addons/<addon-name>/` に独立したプロジェクトとして作り、ソース・素材・文書・設定・テストをその中にまとめる。

- 共有のツールは、複数のアドオンが使うときだけリポジトリ直下（`tools/`）に置く。2 つ目のアドオンが既存アドオンのツールを使い始めるときは、その変更の最初のコミットで `tools/` へ移す（アドオンをまたいで `addons/<別のアドオン>/` を参照しない）。
- 隣の `../refs/` は参照用で、このリポジトリの変更対象ではない。何をどこで引くかと流用の可否は `docs/reference/refs-index.md`。`../simutrans` は OTRP 本体の fork で、本体の改修をするとき以外は参照だけにする。

## ビルド・テスト・検証

- リポジトリ全体のビルドは無い。変更するアドオンの README とスクリプトに従い、そこに書かれたビルド・検証だけを実行する。
- `.dat` から pak を作るときは `makeobj`（`PATH` にある）を使う。アドオンのフォルダで `makeobj pak128 .\dist\example.pak .\src\example.dat`（`pak128` は対象の pakset に合わせる）。生成物はアドオンが決めた出力先に置く。
- 文書は docs-lint で検査する（CI でも走る）。手元では [`docs/README.md` の「検証」](docs/README.md#検証)のコマンドをそのまま使う（npx にパッケージ名だけを渡すと、別の作者のパッケージを実行する）。対象はリポジトリ直下と `docs/` の md。規約は `docs/README.md`。
- md の相対リンクとアンカー（`#見出し`）は `md-links` が検査する（CI でも走る）。対象はすべての md（`addons/`・`.claude/` も）。手元ではリポジトリの直下で `python -X utf8 tools/ci/check_md_links.py`。md のほかに、リンク先のファイルを移動・削除したときや見出しを変えたときも流す。
- 自動の検査が無いものは、範囲を絞って手で確かめ、確かめていないことを報告する。ゲーム内の見た目はユーザーが確認する。

## 書き方と名前

- 言語・フォーマッタ・命名は、対象のアドオンで使っているものに合わせる。モノレポ全体で 1 つのツールを強制しない。
- アドオンのフォルダ名は小文字のハイフン区切り（例: `addons/urban-bridges/`）。設定と依存はアドオンの中に置く。
- 文書（README・docs・スキル）は日本語で書く。

## コミットと PR

- コミットメッセージは英語の命令形で、先頭に対象を付ける（例: `blender-poc: close the seam between tunnel portals and the adjoining track`、文書だけなら `docs: …`）。
- PR には、利用者から見た変更、対象のアドオン、関連する issue、実行したビルド・検証とその結果を書く。見た目が変わる変更にはスクリーンショットを付ける。
- PR の本文の雛形は `.github/pull_request_template.md`（項目は上の内容に加え、確かめていないことも書く）。
- 直したらローカルでコミットして止まる。push・PR 作成・マージはユーザーの指示を待つ。
  - 例外: 複数セッションでの開発で、進捗管理から issue を割り当てられた作業者（issue に `status:in-progress`）は、push と PR の作成まで進めてよい。マージは、issue に `check:user` が無ければ CI とレビューの後に作業者が行い、`check:user` があれば進捗管理を通したユーザーの承認の後に行う（`merge:ok` のラベルは使わない）。手順はこのリポジトリの外（作業の置き場の親フォルダ）にある。
  - 例外: issue を渡されたクラウドの Claude Code のセッションは、push と PR の作成まで進めてよい。マージはしない（下の「クラウドの Claude Code で動くとき」）。

## クラウドの Claude Code で動くとき

- してよい物: 案の見本の描画と下見、ゲームの画面の撮影（[`addons/ami/README.md` の「クラウドの Claude Code でゲームの画面を撮る」](addons/ami/README.md#クラウドの-claude-code-でゲームの画面を撮る)）、文書、検査、道具のテストと直し。描画は [`addons/ami/README.md` の「クラウドの Claude Code での描画」](addons/ami/README.md#クラウドの-claude-code-での描画)の手順で行う。
- しない物: 本番の絵（`src/`・`src256/` のシート）の差し替え（クラウドで描いた絵は、手元の絵と縁と影が違う）、ゲーム内の見た目の合否の判定（手元のゲームで決める）。作業の途中でどちらかが要ると分かったら、報告に書く。
- 成果は、渡された issue へのコメントか PR まで。マージ、ラベルの付け外し、issue のクローズはしない。
- GitHub は `gh api`（REST）で読み書きする。`gh issue`・`gh pr`・`gh release` は GraphQL を使うため、通らないことがある。
- 隣のフォルダ（`../refs`・`../simutrans` など）は無い。手本との比べが要る所は「未確認」と書く。
- 着手の前に、同じ issue の開いた PR とブランチが無いかを見る。手元のセッションとは連携していない。
- 検査のやり方は [`addons/ami/README.md` の「クラウドの Claude Code での検査」](addons/ami/README.md#クラウドの-claude-code-での検査)を読む。
- クラウドに渡す issue は、雛形 `.github/ISSUE_TEMPLATE/cloud.md` で、本文だけで着手できるように書く。

## TODO・未解決の課題

- やり残し・未解決の課題・次にやることは、文書やコードの中の TODO・「未完成」の注記にせず、このリポジトリの GitHub issue に起票する。記録（`docs/records/`）は経緯と材料を残す場所で、追うべき作業の置き場にしない。
- 起票してよいのは、依頼の範囲内か、ユーザーが認めたもの。起票は外に出る操作なので、範囲外のものは先にユーザーに確認する。
- issue の雛形は `.github/ISSUE_TEMPLATE/`。手元のセッションで進める物は `local.md`、クラウドの Claude Code に渡す物は `cloud.md`（ラベル `cloud` が付く）。雛形を使わない起票もできる。
- issue には、何が分かっていて何が未確認か、再現手順、次に調べること、関連する記録・PR へのリンクを書く。記録に材料があるなら、記録へのリンクで足りる。
- 記録やスクリプトの先頭の注記に TODO を書いたときは、対応する issue の番号かリンクを添える。issue が閉じたら注記を直す（記録は書いたら変えないので、記録には経過を足さず issue に書く）。
- 本体（OTRP）の不具合は `128na/simutrans`、OTRP の知見サイトは `128na/otrp-knowledge` に起票する。このリポジトリの issue には、本体側の issue へのリンクを添える。

## 文書の置き場所

| 書くもの | 置き場所 |
|---|---|
| 作業方法（進め方、回すツールと順番、直す場所、確かめ方） | スキル `.claude/skills/<名前>/SKILL.md` |
| 知見（本体の決まり、`.dat` のキー、手本の作り、道具の癖） | `docs/reference/<主題>.md` |
| 調べた経緯・作業の記録 | `docs/records/YYYY-MM-DD_slug.md`（書いたら変えない） |
| 決めた理由 | `docs/adr/NNNN-slug.md` |
| アドオンの今の状態（目的・対象・ビルド・検証手順） | `addons/<addon-name>/README.md`（決まりは `addons/README.md`） |

- スキルと知見を混ぜない。スキルに決まりを書き写さず、リファレンスへのリンクで引く。決まりを新しく確かめたら、確かめた場所を付けてリファレンスに足す。
- 作業の前に、対応するリファレンスを読む（way 系アドオンは、入口の `docs/reference/way-addon.md` を読んでから、そこの「どの文書を読むか」の表で要る文書を引き、`docs/reference/refs-index.md` も読む。Simutrans の用語は `docs/reference/simutrans-terms.md`）。サブエージェントに任せるときは、依頼文でスキル `way-addon-build` も指定する。
- 規約の全体は `docs/README.md`。

## アドオンの文書とライセンス

- 各アドオンの README の決まりは `addons/README.md` にある。
- アーカイブのコードや素材を使う前に、ライセンスと帰属を確かめる。リポジトリ直下のライセンスは、アドオンの中身には自動では及ばない。
