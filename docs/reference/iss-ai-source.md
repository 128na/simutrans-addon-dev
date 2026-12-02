# iss の元データ（`.ai`）の読み方

手本の iss（`../refs/iss/src/ai/` の 40 個）は Illustrator の `.ai`。2026-12-02 に、互換データの無かった 39 個を PDF 互換で保存し直した（iss のコミット `8c9b223`）ので、Illustrator が無くても PDF として読める。このリファレンスは、読み方と癖をまとめる。何がどの AMI の物に当たるかと、比べた結果は [記録](../records/2026-12-02_iss-ai-compare.md)。iss は CC BY 4.0（形と数値は参考にしてよい。[refs-index.md](refs-index.md)）。

- 確かめた日: 2026-12-02（PyMuPDF 2.2（`pymupdf.version`＝(2.2, MuPDF 1.28.6)）。`pdfCompatible` で保存し直した版の 40 個すべてを開いて描き出せた）
- 絵は変えない。`refs/iss` はこのリポジトリの変更対象ではない（iss のリポジトリにコミットしない）

## 1. 道具

- PyMuPDF（`pip install --target <一時フォルダ>/pylib pymupdf`。ユーザーの了承済み＝判断 141。リポジトリと配る物には入れない）と Pillow。
- 描き出しと中身の確認は [`tools/iss_ai_render.py`](../../tools/iss_ai_render.py)。`PYLIB=<一時フォルダ>/pylib` を設定して `python -X utf8 tools/iss_ai_render.py <.ai> --info`（中身の概要）、`... <.ai> <PNG> --scale 2 --clip x0,y0,x1,y1`（描き出し）。

## 2. 癖（描き出したら白紙に見えた、で止まらないために）

| 癖 | 中身 | 対処 |
|---|---|---|
| 線が白 | 路面表示などの `.ai` は白い線と灰の面だけで、背景が透明。白紙の PNG には灰色の島しか写らない（`util_round_about` は 1563 パス中 1502 が白の塗り） | `get_pixmap(alpha=True)` で取り、暗い背景に重ねる（道具がやる） |
| ペーストボード | パス全体の座標は -16119〜1472 のように広がる（`util_round_about`）。アートボードは 1024×1024 ほどで、描き出されるのはアートボードの中だけ | `--info` の「artboard内」のパス数を見る。アートボードの外の物は描かれない |
| レイヤー（OCG） | `util_round_about` は `アドオン用`（on）・`配置作成用`（off）・`レイヤー 23`（off）の 3 つ。PDF のパス 1563 本は全部 `アドオン用`（`get_drawings()` の `layer`）で、`set_layer` でどう切り替えても描き出された画素は同じ（暗い背景で確かめた）。Illustrator ではパスが 2547 本なので、隠しレイヤーの分（約 980 本）は PDF に出ていない（2026-12-02） | 隠しレイヤーの中身が要るときは Illustrator（5 章）。レイヤー名は `--info` で読める |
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

## 5. Illustrator（ExtendScript）で読むとき

- Illustrator 2027（体験版。`C:\Program Files\Adobe\Adobe Illustrator 2027`）は `.jsx` で動かせる。PDF で読めない物（レイヤーの階層、グループ、シンボル）が要るときだけ使う。画面のクリックやキー入力はしない。
- 流し方（PowerShell。Illustrator は起動していなくてよい。COM で起動して流す）: `$ai = New-Object -ComObject Illustrator.Application; $null = $ai.DoJavaScriptFile("<jsx のパス>")`。結果は `.jsx` がファイルに書く（`File.open("w")`）。`Illustrator.exe <jsx>` と引数で渡す・`.jsx` を開く方法は、スクリプトが動かなかった（2026-12-02）。
- レイヤーは入れ子。`util_round_about.ai` の最上位 `配置作成用` は `pageItems` が空で、中のサブレイヤー（`doc.layers[0].layers[i]`）に絵がある。見え方は、一つずつ `visible` を切り替えて `exportFile(..., ExportType.PNG24, o)`（`o.artBoardClipping = false`・`o.transparency = true`。倍率は `horizontalScale`・`verticalScale`）で書き出す。パスの点は `pathPoints[i].anchor`・`leftDirection`・`rightDirection`（座標は `visibleBounds` と同じ向きで、Y は下が負）。`pageItems` の要素は `typeName` が読めないことがあるので、`pathPoints`・`pathItems`・`pageItems` を順に試す。
- `util_round_about.ai` の隠しサブレイヤー（2026-12-02。#444）: `配置作成用` の `線`（真上から見た 3×3 の全体図。縁の線がなめらかな版）・`塗り`（全体図。縁の線がゆるやかな曲線から輪の円へ丸く接する版。1 タイル＝128pt、全体 896pt）・`導線`・`道路幅`（輪の車線の八角形の補助線。矢印は無い）・`ワイヤー`・`タイル`ほか。`アドオン用` の `レイヤー 22` に、タイルに割った後のセル（等角）がある。タイル分割前の全体図の寸法の取り方は[記録](../records/2026-12-02_ami-roundabout-arm-444.md)。
- 先頭で `app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;` を設定してから `app.open(new File(path))`。`doc.layers.length`・`doc.pathItems.length`・`doc.groupItems.length` で数を取れる（`util_round_about.ai` は 3 レイヤー・2547 パス・431 グループ）。
- 書き出しは `doc.exportFile(file, ExportType.PNG24, opts)`（`ExportOptionsPNG24`）。
- 体験版の期限は 2026-12-09 ごろ（未確認）。期限後は PDF の読み方（1〜4 章）に頼る。
