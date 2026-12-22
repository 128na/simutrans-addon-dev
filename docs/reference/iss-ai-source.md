# iss の元データ（`.ai`）の読み方

手本の iss（`../refs/iss/src/ai/` の 40 個）は Illustrator の `.ai`。2026-12-02 に、互換データの無かった 39 個を PDF 互換で保存し直した（iss のコミット `8c9b223`）ので、Illustrator が無くても PDF として読める。このリファレンスは、読み方と癖をまとめる。何がどの AMI の物に当たるかと、比べた結果は [記録](../records/2026-12-02_iss-ai-compare.md)。iss は CC BY 4.0（形と数値は参考にしてよい。[refs-index.md](refs-index.md)）。

- 確かめた日: 2026-12-02（PyMuPDF 2.2（`pymupdf.version`＝(2.2, MuPDF 1.28.6)）。`pdfCompatible` で保存し直した版の 40 個すべてを開いて描き出せた）
- 絵は変えない。`refs/iss` はこのリポジトリの変更対象ではない（このリポジトリの作業で iss のリポジトリにコミットしない。5 章の `../refs/iss/src/ai_layers/` は iss の側に入っている物）

## 1. 道具

- PyMuPDF（`pip install --target <一時フォルダ>/pylib pymupdf`。ユーザーの了承済み＝判断 141。リポジトリと配る物には入れない）と Pillow。
- 描き出しと中身の確認は [`tools/iss_ai_render.py`](../../tools/iss_ai_render.py)。`PYLIB=<一時フォルダ>/pylib` を設定して `python -X utf8 tools/iss_ai_render.py <.ai> --info`（中身の概要）、`... <.ai> <PNG> --scale 2 --clip x0,y0,x1,y1`（描き出し）。

- 隠しレイヤーの中身は、Illustrator で書き出した物を [`tools/iss_ai_layers.py`](../../tools/iss_ai_layers.py) で読む（5 章）。

## 2. 癖（描き出したら白紙に見えた、で止まらないために）

| 癖 | 中身 | 対処 |
|---|---|---|
| 線が白 | 路面表示などの `.ai` は白い線と灰の面だけで、背景が透明。白紙の PNG には灰色の島しか写らない（`util_round_about` は 1563 パス中 1502 が白の塗り） | `get_pixmap(alpha=True)` で取り、暗い背景に重ねる（道具がやる） |
| ペーストボード | パス全体の座標は -16119〜1472 のように広がる（`util_round_about`）。アートボードは 1024×1024 ほどで、描き出されるのはアートボードの中だけ | `--info` の「artboard内」のパス数を見る。アートボードの外の物は描かれない |
| レイヤー（OCG） | `util_round_about` は `アドオン用`（on）・`配置作成用`（off）・`レイヤー 23`（off）の 3 つ。PDF のパス 1563 本は全部 `アドオン用`（`get_drawings()` の `layer`）で、`set_layer` でどう切り替えても描き出された画素は同じ（暗い背景で確かめた）。Illustrator ではパスが 2547 本なので、隠しレイヤーの分（約 980 本）は PDF に出ていない（2026-12-02） | 隠しレイヤーの中身は、Illustrator で書き出した物を読む（5 章。40 個すべて書き出し済み）。書き出しの手順は 6 章。レイヤー名は `--info` でも読める |
| アートボードの大きさ | 1024×1024（`depot`・`rail_turn_table`・`rail_yard`・`util_round_about`）から 8192×2560（`icon_util_512`）まで。`road_under` は 2 ページ | 縮小して見る（40 個の一覧は記録の画像）。ページは `--page` |
| セルの並び | 256px のセルを並べた作り（`rail.ai` は 2560×1536＝10×6 セル、`util_round_about` は 4×4）。絵の菱形は 128px の幅 | 各セルを `--clip` で切る（座標は `256 * 列` など） |
| 色の意味 | `util_round_about` は白＝白線、灰（0.71）＝島（13 本の青 0.11, 0.12, 0.53 は用途を確かめていない）。`util_intersection` の赤紫の細線は設計用の外形線に見える。`rail_bridge` の青は床の色 | 色の意味は `.ai` ごとに違う。絵の色を AMI と比べるときは、用途を確かめてから |
| セルの中の位置 | `util_round_about` の dat のオフセットは `-64,-96`（way は `-64,-32`）。セルの中のタイルの中心は x=128、y=192（way は y=128） | 座標を取るときはその `.ai` の dat のオフセットから中心を決める |
| 重いファイル | `water.ai` 約 10.8 万パス、`icon_util2.ai` 約 3 万パス。描き出しに数十秒かかる | 一度に全部回さず、必要な物だけ |

## 3. パスの座標を使うとき

- `page.get_drawings()` の各要素は `rect`・`fill`・`color`（線の色）・`items`（線分・曲線）。座標の単位はポイントで、PNG の等倍（scale 1）と同じ。
- iss のセルは 256px、菱形の幅は 128px。島の円は約 89×44px（等倍。1 タイルに内接する円は幅 約 90px なので、径は約 1 タイル）。AMI の寸法（タイル 1 辺 = 10）へは、1 タイルの幅 128px を 1 辺と見て換算する。
- 数値は絵の目測より重い根拠だが、元データは Illustrator でレイアウトした絵なので、AMI の Blender の寸法とは作りが違う。数値をそのまま入れず、形・並び・広がりの考え方を借りる。

## 4. 内容の見分け方

| 見るところ | 分かること |
|---|---|
| `rail_bridge.ai` の文字 | 橋の配置標準（`NS 0.2`・`EW 0.3`・ランプ・アプローチ・橋脚のセル番号とオフセット `-64,-32`）が絵に書き込んである。dat の `image[…]=…n.r.c` の読み方の手がかり |
| `util_round_about.ai` | `round_about.dat` の image の並び（行 0 = `-`、行 1 = `s w n e`、行 2 = `sw nw ne se`、行 3 = `new nse sew nsw`）がそのままセルの並び |
| 薄い色の細い線のシート | 設計用の線なので絵ではない（`debug_describe`・`util_pier4` の薄い枠） |

## 5. 書き出した物（隠しレイヤーの中身。Illustrator なしで読む）

40 個すべての、レイヤーの木とレイヤーごとの絵を、Illustrator 2027 で書き出してある。128na/iss の master（`../refs/iss/src/ai_layers/<.ai の名前>/`）に入っていて（2026-12-08）、全レイヤーを PDF のレイヤーにした `<名前>_layers.pdf` もある（読み方は同じ場所の README）。書き出しの道具は、参照資料のフォルダの `iss_ai_layers/<.ai の名前>/`（git 管理外。`../refs/` と同じ階層）に書く。40 個の要約は [記録](../records/2026-12-02_iss-ai-layers.md)。

| ファイル | 中身 |
|---|---|
| `tree.json` | ドキュメントの概要（アートボード、全体のパス・グループ・複合パス・文字・シンボル・ラスターの数）と、レイヤーの木。各ノードは `path`（`0-3` ＝ 最上位の 0 番の下の 3 番）・`name`・`visible`・`locked`・`own_items`（そのレイヤー自身の物の数。サブレイヤーの中は含まない）・`own_counts`（型ごとの数。グループの中の葉まで数える）・`own_bounds`・`total_items`・`total_bounds`（`[左, 上, 右, 下]`、pt。y は上が大きい）・`children`・`export` |
| `layer_<path>.png` | そのレイヤー**自身の物だけ**の絵（サブレイヤーは隠す）。透明背景。白い線は白紙では見えないので、暗い背景に重ねて見る |
| `layer_<path>.pdf` | 同じ絵のベクター。PyMuPDF で開ける（`get_drawings()` でパスの座標も取れる） |
| `all.png` | 全レイヤーを表示にした絵（隠しレイヤーも重なるので、参考） |

- 自身の物の無いレイヤー（`own_items` が 0。最上位の入れ物など）は絵を書かない。
- 絵はどれも、そのレイヤーの範囲（`own_bounds`）に合わせた範囲で切ってあり、外側に 2pt の余白がある。切った範囲は `export.artboard_rect`（`[左, 上, 右, 下]`、ドキュメント座標）。**複数のレイヤーを重ねるときは、この座標で置く**（道具がやる）。アートボードの外（ペーストボード）の物も写っている。
- 長辺が 4096px を超えるときは縮小して書く（`export.png_scale_percent`）。PDF は縮小しない。
- 道具は [`tools/iss_ai_layers.py`](../../tools/iss_ai_layers.py)（PyMuPDF と Pillow が要る。`PYLIB` は 1 章と同じ）:
  - `python -X utf8 tools/iss_ai_layers.py tree <書き出しのフォルダ>`: レイヤーの木を読みやすく出す
  - `... find <iss_ai_layers のフォルダ> 塗り`: 名前を含むレイヤーを全ファイルから探す
  - `... render <書き出しのフォルダ> <PNG> --layers 0-3,0-5 --scale 2`: 指定したレイヤーを同じ座標で重ねて描く
- SVG は使わない。Illustrator の SVG は、隠したレイヤーも `display:none` で中に残し、PyMuPDF はそれに従わず全部描くので、レイヤーごとの絵にならない。PDF は隠したレイヤーを書かないので、PyMuPDF で PNG と同じ絵になる（確かめ方は[記録](../records/2026-12-02_iss-ai-layers.md)）。
- `tree` の「表示」は実効（祖先もすべて表示）。自身のフラグが表示でも親が隠しなら「隠し(親が隠し)」と出る（`tree.json` の `visible` は自身のフラグ）。
- 新しい `.ai` を足したときは、`tree.json` の `printable` を見る（`false` のレイヤーを PDF が書くかは未確認）。

### 5.1 例: ラウンドアバウトの全体図（#444）

`util_round_about.ai` の最上位の `配置作成用`（隠し）には、タイルに分ける前の全体図と設計の補助線がある。PDF（1〜4 章）には出ない。サブレイヤーは `tree` で見る: `0-3` 塗り（白と灰の面。全体図）・`0-1` 線・`0-5` ワイヤー2・`0-6` ワイヤー・`0-8` 導線・`0-9` 道路幅・`0-10` 道路サンプル・`0-11` タイル（番号は 2026-12-02 の書き出しのとき。`tree` で確かめる）。

```powershell
python -X utf8 tools/iss_ai_layers.py render <参照資料のフォルダ>/iss_ai_layers/util_round_about work/ra_fill.png --layers 0-3 --scale 2
python -X utf8 tools/iss_ai_layers.py render <参照資料のフォルダ>/iss_ai_layers/util_round_about work/ra_wire.png --layers 0-3,0-1,0-8,0-9 --scale 2
```

## 6. 書き出しの手順（Illustrator があるとき）

`.ai` を足したとき、書き出しを流し直すときの手順。Illustrator が要る。無い場合は 5 章の書き出した物を使う。

- 道具: [`tools/illustrator/export_iss_ai.ps1`](../../tools/illustrator/export_iss_ai.ps1)（流す側）と [`tools/illustrator/iss_ai_layers.jsx`](../../tools/illustrator/iss_ai_layers.jsx)（Illustrator の中で動く ExtendScript）。
- 流し方（リポジトリの直下から。Windows PowerShell 5.1 で確認。pwsh 7 は未確認）:

  ```powershell
  powershell -NoProfile -File tools/illustrator/export_iss_ai.ps1 -SrcDir <iss の src/ai> -OutRoot <参照資料のフォルダ>/iss_ai_layers [-Name util_round_about] [-MaxPx 4096] [-NoPdf] [-Force]
  ```

  `-Name` を省くと全部。書き出し済み（`tree.json` に `errors` の欄がある）は飛ばし、`-Force` で流し直す。1 個 2〜20 秒ほど（40 個を 1 本ずつ流して数分。`export_iss_ai.ps1` の出力に 1 個ごとの秒が出る）。
- 仕組み:
  - COM で Illustrator を呼ぶ（`New-Object -ComObject Illustrator.Application`）。画面のクリックやキー入力は要らない。`DoJavaScriptFile(<jsx のパス>)` で `.jsx` を流す。
  - `.jsx` に引数を渡す口が無いので、流す側が 1 個ごとに入口の `.jsx`（`var ISS_AI = …; var ISS_OUT = …;` を決めて `$.evalFile` で本体を読む。一時フォルダに作る）を作って流す。
  - `.jsx` は `app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS` にしてから `app.open` する（リンク切れや色設定の確認の窓で止まらないため）。最後は必ず `doc.close(SaveOptions.DONOTSAVECHANGES)`。**`.ai` は保存しない**（`saveAs` で PDF を書くので、書類の名前は変わるが、元の `.ai` は変わらない）。
  - Illustrator は共有の道具。ほかの人が書類を開いている間は待ち、1 本ずつ流す。
- 癖（ここで詰まった）:
  - **最上位のレイヤーの `pageItems` は、サブレイヤーの中の物を含まず、空のことが多い。** 数や範囲、絵を取るにはサブレイヤーを再帰でたどる（`layer.layers`）。`util_round_about` の `配置作成用` は自身 0 個で、全部サブレイヤーにある。
  - **最上位のレイヤーだけを切り替えても、隠れたサブレイヤーは出ない。** レイヤーごとの絵は、全レイヤー（サブレイヤーまで）を隠してから、対象とその祖先だけを表示にして書き出す。親を表示にしても子が自動で出るとは限らないので、毎回、再帰で全部の表示を明示してから切り替える。
  - **型の名前は `it.typename`（小文字）。** `it.typeName` は `undefined` になり、グループの中へ入れない。
  - ExtendScript は ES3。`JSON` が無いので、`tree.json` は手で組み立てる。
  - `ExportOptionsPNG24` の `artBoardClipping = false` だと、ペーストボードの物も含めた範囲が書かれるが、大きくなりすぎる（`util_round_about` は座標が -16119〜1472 に広がる）。代わりに、アートボード 0 を一時的に書き出す物の範囲に合わせ（`artboardRect`）、アートボードで切って書く。保存しないので元のアートボードは変わらない。範囲がアートボードの上限（16383pt）を超えるときは、`export.artboard_fitted` が `false` になり、切らずに書く。
  - SVG は使えない（5 章）。レイヤーごとの PDF は `doc.saveAs(file, PDFSaveOptions)`（`preserveEditability=false`、`artboardRange="1"`）で書く。
  - **`.jsx` を流せるのは COM（`Illustrator.Application` の `DoJavaScriptFile`）だけ。** Illustrator の exe に `.jsx` を引数で渡す方法と、`.jsx` を開く方法では動かない（確かめた日: 2026-12-02、#444・#450）。流し方は上の仕組みの 1 つ目。
  - **Windows PowerShell 5.1 は、BOM の無い UTF-8 の `.ps1` に日本語があると、構文エラーになる**（確かめた日: 2026-12-02、#450）。`tools/illustrator/` の `.ps1` は BOM 付き UTF-8 で保存する（`export_iss_ai.ps1` は BOM 付き）。エディタや書き込みの道具が BOM を落とさないかを、保存の後に先頭の 3 バイト（`EF BB BF`）で確かめる。pwsh 7 は BOM が無くても UTF-8 で読むので、5.1 でだけ起きる。
  - Illustrator の書類は `doc.layers[i].layers[j]`…と入れ子。レイヤーのロック（`locked`）は読むだけで、書き出しに影響しない。
- 書き出した後、`tree` で数を確かめる（`tree.json` の `totals.pathItems` が Illustrator の書類の数）。`errors` が空であること。
