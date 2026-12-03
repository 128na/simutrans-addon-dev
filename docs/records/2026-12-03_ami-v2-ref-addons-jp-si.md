# 調査/作業ログ: 参考アドオン（JP・SI）の分析（#494）

（2026-12-03）

## 目的 / 発端

AMI の v2（pak256 を前提とした、より高精細なインフラアドオンの作り方の研究）の材料として、Blender で作った参考資料 2 件の作り方・自動化の範囲・ライセンスを調べた（[#494](https://github.com/128na/simutrans-addon-dev/issues/494)）。

## この記録の読み方

- 下の A〜E は、2026-12-03 に進捗管理のサブエージェントが調べた本文（#494 の最初のコメント）を写したもの。直したのは、絶対パスを相対の書き方にしたことと、先頭の見出しの組み直しだけ。
- 「確認」「推測」「未確認」の区別は調べた時点のまま。「確認」の大半は、記録にするときに確かめ直していない。
- D は調べた時点の思いつきの一覧で、決まりでも、やると決めたことでもない。
- 調べ方: README・md・スクリプト・dat・ディレクトリ構成・PNG（Read で見た）。.blend は中身を開いていない（zstd 圧縮で、ファイルの置き方・名前・大きさだけから推した）。「確認」は文書・ファイルで確かめた事実、「推測」は構成から推したこと。

略称（パスはリポジトリの直下から見た相対の書き方）: JP = `../refs/pak128-jp-historical-addons`、SI = `../refs/SomethingIndustrial_Rail_Infra_v1.0.0/SomethingIndustrial_Rail_Infra_v1.0.0`

## 使うときの決まりごと（ライセンスとテクスチャ）

- JP の成果物は CC0 1.0。`scripts/datt.rb` だけ MIT（Copyright (c) 2014 wa）。
- **JP のテクスチャ（`Texture/`）は使わない。** 出どころの記載が無く、画像生成 AI の名前のファイルと、pak128 本家の地面テクスチャに似た名前のファイルが混ざるため（詳しくは A6）。
- JP の .blend・PNG には、そのテクスチャを使った材質や絵が含まれうる（A1。.blend は開いておらず未確認）。E は「条件なし」で流用可とするが、.blend・PNG をそのまま流用するときも、テクスチャの出どころを確かめる。
- SI は Artistic License 2.0 または MIT License（利用者が選ぶデュアルライセンス。Copyright (c) 2026 SomethingIndustrial）。

## 記録にするときに確かめ直した点（2026-12-03）

- JP の `LICENSE` が CC0 1.0 の本文で始まること、README の 7 章が CC0 としていること、`scripts/datt.rb` の先頭が MIT であること、`Texture/` に `Gemini_Generated_*.jpg` が 2 枚あること。
- SI の `LICENSE.txt` が上のデュアルライセンスであること、README が既存アドオン・`pak.nippon` の画像を流用していないとしていること。
- このリポジトリの側: `addons/ami/` の `check_cells.py`・`check_snow_edge.py`・`shoot.py`・`lineup.py`・`check.sh`・`ACCEPTANCE.md` と `docs/adr/0002-ami-scope.md` があること。標識の `offset_left` は、C・D の本文の「784 行付近」ではなく、この時点では `addons/ami/blender/ami_dat.py` の 800〜820 行付近にある。
- E の「ADR 0002 のライセンス方針に合わせるなら…出典と表示を残す」は調査した側の考え。`docs/adr/0002-ami-scope.md` にあるライセンスの決まりは「CC BY 4.0」で、取り込むときの出典の扱いは書かれていない。
- それ以外（.blend の数と大きさ、スクリプトの行数、画像の寸法、dat の中身など）は確かめ直していない。

## A. JP（pak128 日本風歴史アドオン。作者 phystam、コミットは 15 件、2026-11〜12）

### A1. 作業の流れ
- 確認: 1 物 1 .blend。`<カテゴリ>/<物>/<物>.blend` + `.dat`（datt から生成）+ スプライト PNG。.blend は 429 個（buildings 167、vehicles 92、Industries 81、stations 41、ways 14、bridges 8 ほか）。最大 3.6MB、中央値 約 200KB、最小 約 98KB。
- 確認: 共通部品は別ファイルのライブラリ。`components/<名>/<名>.blend` + `component.json`（collection 名・anchor・license=CC0 などの索引）。Blender 側のアドオン `simutrans_blender_kit` の `insert_component` で取り込む（`.agents/skills/simutrans-blender-kit/references/workflow_automation.md` の Recipe 3）。部品は井戸・人物 3 種の 4 つだけ。
- 確認: 共通テクスチャは `Texture/`（画像 約 60 枚、26MB。.xcf の元データも一部）。材質は Principled BSDF + Box 投影の画像テクスチャ（`simutrans_blender.md` 3 章）。
- 確認: カメラ・ライト・描き出し・切り出し・シート詰め・dat 出力は、第三者製の Blender アドオン `simutrans_blender_kit`（リポジトリには入っていない。`bpy.ops.simutrans.build_rig / render_sheet / check_colors / compile_pak` など）が受け持つ。シーンの `scene.simutrans` のプロパティで pakset・種類・向き数などを持つ（`.agents/skills/simutrans-blender-kit/references/addon_api_reference.md`）。作者はこれを改造してアンチエイリアス設定（`anti_aliasing`、`filter_size=1.5`）を足した（README 1 章 ③）。
- 確認: 後処理は物ごとに Blender の bpy スクリプトで書き足す。リポジトリに残っているスクリプトは `scripts/build_kofun_horses.py`（518 行、車両 1 件分のモデルと描き出し。出力先に作者の Google ドライブの絶対パスが入っている）と `scripts/tree_lib.py`（880 行、樹木の共通ライブラリ）だけ。道路・橋の描き出しスクリプトは見当たらない。推測: 道路・橋は AI が Blender MCP 経由で `execute_blender_code` を流して作り、スクリプトは残さず .blend の中に結果だけ残している（`.agents/skills/blender-mcp/SKILL.md` の作業手順がその形）。
- 確認: dat は Ruby のプリプロセッサ（`scripts/datt.rb` 513 行、MIT、pak128.japan-Ex+Addons 由来）で作る。`<カテゴリ>.datt` + カテゴリ直下の `parameters.xlsx`（Google スプレッドシート同期、`scripts/sync_sheets.rb`）+ 物ごとの `.datt`（画像参照だけを書く）。`scripts/make.rb` が sync → makedat → makeobj → merge → tab を回し、3 つの pak（Goods / Ancient / Feudal）にまとめる。`build.bat` はそれを呼ぶだけ。
- 確認: way の画像は 1 物の PNG に全部入る。例 `ways/asuka_stone_road/asuka_stone_road.png` は 512x768（128px のセル 4x6）。16 方向 + 坂（imageup）+ 坂 2（imageup2）、夏と積雪の 2 枚（`asuka_stone_road_snow.png`）。dat は `image[ns][0]=...` `image[ns][1]=..._snow...` の形。
- 確認: 斜め道は別の物 `asuka_stone_road_diag`（1024x896）。

### A2. 人と自動の分け方
- 確認: 材質・色味は人（または AI）が Blender で触る作り。材質は .blend に持ち、画像テクスチャで質感を出す。
- 確認: 数値で決めている所: タイルの寸法（1 タイル = 2.0 BU = 20m）、勾配の高さ（`COAST_HEIGHT = 0.408248`）、ブリード（`±1.015〜1.04 BU`）、テクスチャの整数周期、予約色検査（`check_colors`）。
- 確認: 自動と人の境目は「描き出しとシート作り・dat は自動（キット）、形と材質は Blender で手作業（AI 経由）、最終の見た目判断は人」。ただし後処理は 2D のタイルマスク（厳密ひし形・斜面マスクで境界を α=255 に固定）を物ごとに書いている（`simutrans_blender.md` 12・13 章）。

### A3. AI を使った作業の記録・手順書
- 確認: AI は Antigravity（Google のコード用エージェント）。`component.json` の author が "Antigravity"、README 1 章に「AIコーディングエージェント（Antigravity等）が Blender の解析・bpy 実行・モデリング・レンダリング・視覚検証を自律的に行う」とある。Blender MCP（`uvx mcp-for-blender`）を使う。
- 確認: `.agents/skills/` に 2 つのスキル。`blender-mcp`（MCP ツールの逆引き表、状態確認 → シーン確認 → 作る → `look` で目視 → フィードバックの流れ、トラブル対処）と `simutrans-blender-kit`（pakset 設定 → build_rig → モデリング → transform_apply → validate → preview → render_sheet → check_colors → compile_pak。Recipe 4 本、モデリングの決まり、アイコン・カーソル・特殊色の決まり、OTRP の斜め・坂の stop の決まり）。
- 確認: 知見は 2 つの md に積んでいる。`simutrans_blender.md`（45KB、15 章。座標系、デフォルメ、材質、冬の画像、FrontImage/BackImage の Holdout 2 パス、港湾・way のタイル境界シーム解消、樹木、道路車両・標識・歩行者の左側通行オフセット）と `bridges/README.md`（`ramp` の向きが way と 180 度逆、`ramp2` は pak128 で必須、橋脚の Z 基準と前後 2 分割、手前・奥の判定）。`OTRP_stop_diagonal_slope_guide.md`（231 行。dims=48/80/112 のレイアウト番号、斜めの幾何、坂の添字）。
- 確認: うまくいかなかった点が決まりの形で書かれている。ミリ単位で重なる面の Z-fighting でマゼンタ・シアンの原色ノイズが出る（貫通させる、join、`check_colors`）。素の直方体をタイルに切ると境界に暗い線が出る（側面壁をなくす、整数周期、ブリード、2D マスクで不透明に固定）。`kit` の `filter_size=0` だとジャギーが出て pak128.japan に混ぜると浮く（そのため改造）。`seasons=3` は描かれない。ramp の向きが逆。FrontImage は高さ 0 だけ。
- 確認: 調査資料は AI（画像は画像生成モデル）で書いたもの。`research/` に 10 本の md（時代考証 + フェーズ計画）と `images/` のコンセプト図版。図版が生成サーバーのクォータ・503 で作れなかったという記述がある（`research/heian_transport_phaseB_research.md` ほか）。コンセプト図を先に作って（または建築様式の調査 → 実装計画 → 実装完了の記録）フェーズ A〜D で回している。
- 確認: 作成リスト.md（399 行）が全体の進捗表（✅ 完了 / 🚧 / 📋）。
- 未確認: 会話ログや AI に何を指示したかの記録はない。何を人が直したかの記録もない（git のコミットメッセージは 15 件で、中身は大きなまとめ）。

### A4. 改善ループを速くする工夫
- 確認: `preview`（1 向き）と `preview_sheet`（8 向きの接触シート）、`night_preview`、`validate`（描く前の検査）、`check_colors`（描いた後の検査）。`*_preview*.png` は `.gitignore` で除外していて、確認用画像が実際にある運用。
- 確認: 季節を `season_0` `season_1` のコレクションで切り替え、材質だけ雪用に差し替えて同じ形を 2 回描く。
- 確認: 先に 1 つ仕上げて展開する使い方: 階層は「全アドオン共通の規約（simutrans_blender.md）」に一般化していく形（12 章の港湾のシーム対策を 13 章で全 way に一般化した、と本文にある）。
- 確認: パックを `--pack=feudal` などで絞って高速ビルドできる（`make.rb`）。

### A5. インフラの作り方
- 確認: ways 14 種、bridges 8 種、crossings 2 種、way-objects 1 種（弥生の柵）。すべて 1 タイル 128px（pak128、`DEFAULT_PAK_SIZE = 128`）。128 以外への対応はない。
- 確認: way は 16 方向 + 坂 + 坂 2 + 斜め（別の物）+ 夏/積雪。道路・水路のタイル境界は第 13 章の 4 原則で解消する。高架・トンネル・踏切の way は無い（橋は `bridges/` に 8 種、`ramp`/`ramp2`/`pillar` あり）。
- 確認: 橋は backimage/frontimage の分離、Holdout の 2 パス、橋脚は前後 2 分割で両端寄せ。
- 確認: 道路車両・標識・歩行者の左側通行オフセット表（`simutrans_blender.md` 15 章）は、そのままインフラ作業の参考になる。

### A6. ライセンス
- 確認: `LICENSE` は CC0 1.0。リポジトリの成果物（.blend・dat・PNG・スクリプト）は CC0 と明記（README 7 章）。`scripts/datt.rb` だけ MIT（Copyright 2014 wa。pak128.japan-Ex+Addons 由来）。
- 確認: `components/*/component.json` の license も CC0。
- 未確認（注意）: テクスチャの出どころは書かれていない。`Texture/` には `Gemini_Generated_Image_*.jpg`・`Gemini_Generated_藁敷き詰め.jpg`（AI 画像生成）があり、`grass_temperate` `grass_tropic` `rock` `sand` `snow` `water`（.xcf 付き）などは pak128 本家の地面テクスチャに似た名前だが、由来の記載はなく、本家由来かは未確認。ほかの jpg（`stone_tile.jpg` 2048x2048、`asuka_kawara_tile.jpg` ほか）も出どころは書かれていない。CC0 の表示は作者の主張で、第三者素材が混ざっていないかは確かめられない。
- 未確認: 参照した写真・図版を模した形の著作権（歴史建築の再現なので原則問題が少ないが記載なし）。

### A7. 品質の印象を測れる事実
- 確認: 128px 等角（20m = 64px 幅、1px ≒ 31cm）。アンチエイリアスは `filter_size=1.5`（Blender の標準 1.5 付近）で建物は柔らかく、タイル境界は 2D マスクで α=255 に固定する二段構え。
- 確認: オーバーサンプリング・サンプル数の記載はない（EEVEE Next を使うとある）。樹木はカード + カットアウトの EEVEE 向け作り（`DITHERED` + `Alpha > 0.44`）。
- 確認: テクスチャは 256〜2048px。ポリゴンは粗い方で、デフォルメ（庇・窓の凹みを 30〜50cm に誇張）で見せる方針。
- 確認（PNG を見た）: `nara_official_road_bridge.png` は赤い高欄、白い欄干、板の路面、石積みの坂が読める。形の数は 4 方向の `back/front` 分け + start/ramp/ramp2 + pillar。

---

## B. SI（SomethingIndustrial Rail Infra v1.0.0。日本型鉄道インフラの完成パック）

### B1. 作業の流れ
- 確認: 配布形は `pak/`（コンパイル済み 113 個）+ `source/`（dat・PNG・.blend）+ `ja.tab` + README。`source/` は `way/`（44）・`way-object/`（48）・`bridge/`（11）・`tunnel/`（4）・`building/`（6）。
- 確認: 1 物 1 フォルダ = `<Name>.dat` + `<Name>.png` + `<name>.blend`（.blend は 104 個。`PierMono*` 9 種は `PierElev*` の .blend を共用）。.blend は 98〜650KB 程度（way 約 350KB、高架 約 650KB、橋 約 180KB）。1 物 1 .blend で、共通の部品・材質のライブラリは無い（推測。リンクやアペンドの有無は .blend を開かないと分からない）。
- 確認: way-object は 1 フォルダに複数の物（例 `CatenaryLatticeHigh/` に Single・DoubleFar・DoubleNear の 3 つの .blend/.dat/.png）。
- 確認: スクリプトは同梱されない（`.py` `.rb` `.md` は source に 0 件）。dat の冒頭に `# --- graphics (generated - do not hand-edit) ---` とあり、画像参照部分は生成物。手書き部分には本体のソース行への言及があるコメントが多い（`wayobj.cc:270`、`way_obj_writer.cc:78`、`builder/tunnelbauer.cc`、`tunnel_desc.cc slope_indices`、`obj/wayobj.cc:558`）。推測: dat は AI エージェントがスクリプトで書き出し、本体のソースを読んで規則を確かめながら作った（文体が AI のコメントの典型）。
- 確認: 作者表記は全部 `SomethingIndustrial`、README に「Blender によるプロシージャルモデリング・レンダリングで新規制作」「既存アドオンや pak.nippon の画像アセットは一切流用していない」とある。
- 確認: makeobj 60.12 でビルド、サイズは dat の画像に合わせて指定（pak64・pak96・pak256 の混在）。

### B2. 人と自動の分け方
- 未確認: 材質を人が Blender で触れるか、数値で決めているか。README に手順がなく、ソースにスクリプトも無い。「プロシージャル」という言葉だけ。.blend はあるので人が開いて直すことは可能。
- 確認: 見た目の印象は単色に近い材質（バラスト・枕木・レール・コンクリート）で、画像テクスチャは無さそう（PNG の見た目から推測）。

### B3. AI の記録
- 確認: README・LICENSE に AI の記載はない。作りのメモは dat のコメントだけ（本体のソース行と、落とし穴の注意。例: 「WITHOUT AN ICON THERE IS NO TOOL」「WITHOUT THESE THE CATENARY VANISHES ON EVERY HILL」「NOTE THE SPELLING」）。手順書・ログ・知見の md は無い。README の「特殊な設置ルール」（斜張橋の主塔を building(stop) で作る、橋脚を monorail_track + 水路駅舎にするなど）が工夫の記録として読める。

### B4. 速く回す工夫
- 確認: 記載なし。見えるのは「同じ形の派生」（Elev から Mono へ .blend 共用、way の 4 種類 × 通常/高架/トンネル/道床）と、way ごとにシートの並びが同じ（BallastTrack と BallastTrackElevated の並びがそっくり）という展開の仕方。

### B5. インフラの作り方（ここが AMI に一番近い）
- 確認: way の種類: 地上 4 + 高架 4 + トンネル 4 + 道床（レールなし）8 + 橋脚 22 + 水路橋脚土台 2 = 44。軌道の形式は 4（バラスト、フローティング・ラダー、灰色バラスト、スラブ）。AMI の `ami_rail_ballast / concrete / ladder / slab` と近い。
- 確認: way のシートは 4 列。`BallastTrack.png` は 256x1280（64px のセル 4x20）、高架は 384x1920（96px のセル 4x20）。dat は `image[...]`（16 方向 + `new1/new2/nse1…` の分岐の細分）+ `diagonal[ne/nw/se/sw]` + `imageup[3/6/9/12]` + `imageup2[...]`、夏 `[0]` と積雪 `[1]`。つまり斜め・坂・坂 2・積雪まで 1 枚のシートに入る。
- 確認: 高架は `system_type=1`（way の「高架」版）、橋脚は `monorail_track`（`system_type=0/1`、`topspeed=0`）で多段積み（`tram_track` では高架多段ができないため）。トンネルは `system_type=255` の専用 way + 坑口 4 種（`backimage[n/s/e/w]`、`nl/nm/nr…` の幅広の坑口、`frontimage` とも）。
- 確認: 橋 11 種: 全部 `pillar_distance` と `max_length` を持つ。dat は `backimage/frontimage/backstart/frontstart/backramp/frontramp/backpillar` + 2 段版（`...2`）。画像のオフセット `,-16,-24`。シートは 768x1056（96px のセル 8x11）。斜張橋・鋼アーチ橋の主塔は橋では描かず、building(stop) `dims=1,1,8` を橋の上に建てる作り（3 タイル分の主塔を一番手前のタイルに描く。pak256）。
- 確認: way-object 48 種: 架線柱（有柱・無柱）、高架側壁、防音壁、スノーシェルター、第三軌条、トンネル側壁、剛体架線。`back/front` を 2 層、複線用に `DoubleFar/DoubleNear` の片側版。坂画像（`frontimageup[n]` `n=3 w=6 e=9 s=12`）が無いと坂で消えることが dat のコメントにある。
- 確認: タイルの大きさは 64（way・架線・トンネル）・96（高架・橋脚・橋・側壁）・256（大型橋主構）の混在。128 には対応していない（README は「64px 基準環境向け」）。
- 確認: 踏切（crossing）は無い。

### B6. ライセンス
- 確認: Artistic License 2.0 または MIT のデュアル（利用者が選ぶ）。`LICENSE.txt` に MIT 全文、Copyright (c) 2026 SomethingIndustrial。.blend・dat・PNG・pak・ja.tab が対象と明記。改変・再配布・商用・サブライセンス可、著作権表示と許諾文の同梱が条件。
- 確認: 「既存アドオンや pak.nippon の画像アセットは一切流用していない」と README に書いてある。テクスチャの出どころの記載は無い（単色材質に見えるので外部画像はあまり使っていない様子。確認ではない）。

### B7. 品質の印象を測れる事実
- 確認（PNG を見た）: 64〜96px のセルで、単色の面にバラストとレールを描いた簡素な見た目。坂・斜め・分岐が全部そろっていて「形の網羅」は強いが、質感はほぼ無い。AMI の 128（と 256）の描き込みには及ばない。
- 未確認: 描き出し解像度・オーバーサンプリング・アンチエイリアスの設定。

---

## C. AMI（比較用）

- `addons/ami/` に blender/（render.py、round_*.py、calib.py、catalog.py、icons.py、ami_dat.py など）と、共通の道具 `tools/blender/sheetlib/`（30 近いモジュール: track_parts、road_parts、wall_parts、slab_parts、sidewalk、marking、canal、crossing、depot、embankment_building ほか）。.blend は作らず、Python が形と材質を手続きで組んで描き、シート・dat まで出す。pak128 と 256（`src256/`）の両方、チェック群（check_*.py、`check.sh`）、ラウンド（`rounds/`）、ACCEPTANCE.md、ADR、docs/objects/*.md を持つ。

---

## D. AMI に取り入れられそうな候補

1. JP の「共通規約 md」の項目を AMI の検査に足す: タイル境界の外周は不透明に固定する（厳密ひし形マスク `[62-2d .. 65+2d]` と、斜面 `imageup H=16 / imageup2 H=32` の線形逆写像）、ブリード `±1.02〜1.04 BU`、テクスチャ整数周期、側面壁を張らない。AMI の `check_cells.py` / `check_snow_edge.py` と照らして、足りない検査があれば足す（JP `simutrans_blender.md` 13 章。AMI で同じ問題が起きているかは未確認）。
2. JP の `bridges/README.md`: ramp が way と 180 度逆、`ramp2` は pak128 で必須、橋脚は前後 2 分割で両端寄せ（Y=±0.82）、手前・奥の判定式（`sin(az)` の符号）。AMI の橋の作りと違いがないか照合する。
3. JP の Holdout 2 パス（Back/Front 分割で、反対側を `ShaderNodeHoldout` にして影を保つ）。AMI の橋・壁・架線の back/front 分けと比べて、影の欠けが出ている物に使える。
4. SI の分岐の細分（`new1/new2/nse1/nse2/nsew1/nsew2/nsw1/nsw2/sew1/sew2`）が 1 枚のシートに入る並び方と、`diagonal`・`imageup[3/6/9/12]`・`imageup2` の dat。AMI の dat 出力（`ami_dat.py`）と突き合わせる。
5. SI の本体ソースへの言及つきコメント（どの .cc の何行が理由か）を AMI の dat の注記や docs/reference に増やす。落とし穴（アイコン無しだとツールが出ない、坂の画像が無いと坂で消える、スペルの違い）は検査の項目にできる。
6. SI の「橋の主塔を building(stop) で置く」「橋脚を monorail_track + system_type で多段積み」「トンネル専用 way（system_type=255）」の仕掛け。AMI の斜張橋（`ami_stayed_*`）・橋脚・トンネルの設計の比較材料（AMI は maglev_track の高架 way で作る別の手）。
7. JP のスキル構成: `blender-mcp`（逆引き表 + 状態確認 → 目視 → フィードバック）と、規約を skill + reference に分ける形。AMI はすでに「スキルは作業方法、リファレンスは知見」と分けているので新しい要素は少ないが、`look` による目視確認と接触シート（`preview_sheet`）の使い方は AMI の撮り方（`shoot.py`、`lineup.py`）の参考になる。
8. JP の左側通行の車線オフセット表・標識の `offset_left`・歩行者 `offset=24` の式（15 章）。AMI が車両・標識を扱うときの根拠として使える（AMI は標識の `offset_left` を既に扱っている: `ami_dat.py` 784 行付近）。
9. 取り入れない方がよい点: JP の「.blend を物ごとに持ち、スクリプトは残さない」は AI の再現性が弱い（道路・橋のスクリプトが残っていない）。SI の「手書き部分と generated 部分の分離」は採るとよいが、SI はスクリプト自体を配っていない。AMI の「手続きで組む + 検査 + 記録」の方が再現性は高い。

## E. ライセンスの結論

- JP: リポジトリの成果物は CC0（`LICENSE`）で、.blend・dat・PNG・スクリプトは流用可（条件なし）。ただし `Texture/` の出どころは書かれておらず、AI 生成画像（Gemini）と、pak128 本家のものに似た名前の画像が混ざる。テクスチャをそのまま流用するのは避け、必要なら自作するか出どころを確かめる。`scripts/datt.rb` は MIT（著作権表示を残す）。
- SI: Artistic License 2.0 または MIT（選択）。.blend・テクスチャ・モデル・dat・PNG・pak を流用・改変・再配布してよい（商用可）。条件は MIT なら著作権表示と許諾文の同梱、Artistic 2.0 なら改変したことの表示など。第三者素材は混ぜていないと README にあるが、確かめる手段は無い（.blend の中のテクスチャは未確認）。
- どちらも「形を見て自作する」「規約や手順を参考にする」だけなら問題はなく、AMI（ADR 0002 のライセンス方針）に合わせるなら、モデルや画像を直接取り込む場合のみ出典と表示を残す。

## 結果どうしたか

記録に残しただけで、コード・素材・リファレンスは変えていない。v2 で決まりにする候補は #494 のコメントに挙げた。
