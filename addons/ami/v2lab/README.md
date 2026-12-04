# AMI v2 の試し（v2lab）

## 目的と中身

AMI v2（pak256 を前提にした高精細な作り方の研究、#497）の試しの置き場です。今は、pak256 の規格（`128-bit-net/pak256` の `site/spec/rail.md`）の線路の直線・斜め・曲がり・行き止まり・分岐（T字・十字・OTRP の分岐の絵）・近い斜め・坂を、夏と雪の 2 枚ずつ 256 で描きます（#495・#517）。形はスクリプトで作り、材質と光は人が Blender のファイル `look.blend` で触ります。

- 配布物（`release/`・`src/`・`src256/`）には入りません。
- `addons/ami/blender/` と `tools/blender/` の道具は読むだけで、変えません。
- 出力は `v2lab/work/`（git の外）に書きます。見本の画像は `v2lab/docs/` に置きます。
- 経緯と測った値は、[直線の記録](../../../docs/records/2026-12-03_ami-v2-straight-tile.md) 、[斜めの記録](../../../docs/records/2026-12-03_ami-v2-diagonal.md)、[曲がりと行き止まりの記録](../../../docs/records/2026-12-03_ami-v2-curves-ends.md)、[地面の高さのレールの記録](../../../docs/records/2026-12-04_ami-v2-ground-level-rails.md)、[分岐の記録](../../../docs/records/2026-12-04_ami-v2-junctions.md)、[坂と雪の記録](../../../docs/records/2026-12-04_ami-v2-slopes-snow.md) にあります。

| ファイル | 役目 |
|---|---|
| `common.py` | 寸法（m の値。多くは rail.md）・セルと経路・材質の枠の名前 |
| `shape.py` | 形（コレクション `GEN` を作り直す。Blender の中で読む） |
| `look.blend` | 見た目（材質・光・描画の質）。人が触る |
| `seed_look.py` | 最初の `look.blend` を作る種 |
| `add_materials.py` | `look.blend` に、無い材質の枠だけを足す |
| `render_tile.py` | 描く（Blender の中で流す）。ゲームの決まりをかけ直し、4 倍の大きさで描く |
| `post.py` | 描いた後: 縮める・切る・検査・シートと dat・makeobj・確かめの画像 |
| `loop.py` | 1 本の手順（描く → 後処理 →（`--game`）ゲームで撮る） |
| `straight.nut` | ゲームの見本（v2 と今の AMI の直線を並べて敷き、v2 の斜め・曲がり・1 タイルの物・分岐・近い斜め・坂を敷く。温暖側と降雪側の両方） |

way の名前は `ami_v2lab_rail` です（`work/ami_v2lab_rail.pak`、pak256）。

## 対象

- OTRP v64（`sim-WinGDI64-OTRPv64.exe`）
- pak256 の大きさのタイル（ゲームでの確かめは `pak256poc` の地面）

## ライセンス

- コードと絵は AMI と同じ CC BY 4.0 です（dat の `copyright=AMI v2lab (CC BY 4.0)`）。
- 模様は Blender のノード（Noise）で作っており、画像のテクスチャは使っていません。
- 寸法は pak256 の規格 `rail.md` から引いています。

## 必要なもの

- Blender 4.5 LTS。既定は `D:/bin/blender/blender.exe` で、別の場所は環境変数 `SHEET_BLENDER` で渡します。
- Python と Pillow・numpy（`post.py`）。
- makeobj（`PATH` にあるもの）。
- `--game` のときは、次も要ります。
  - Git for Windows の bash（別の場所は `GIT_BASH`）。
  - 環境変数 `GAME_DIR`: 検証用のフォルダ。親フォルダの `AGENTS.md` の `addon_check` です。
  - 環境変数 `PAKSET_SRC`: `pak256poc` の元のフォルダ（作り方は親フォルダの `AGENTS.md`）。
  - `PORT`（または `--port`）: 作業ごとに割り当てられた範囲の中の値。

## 今の決まりごと

### 持ち分

| 持ち主 | 中身 | 置き場 |
|---|---|---|
| スクリプト（形） | rail.md の寸法（レールの幅と高さは別）で作る形（道床・まくらぎ・レール・車止め） | `shape.py`・`common.py` |
| 人（見た目） | 材質（下の表）、光（太陽 `sun`・World）、描画の質（エンジン・サンプル数・Filter Size） | `look.blend` |
| ゲームの決まり | カメラ（正投影・X60°・Z45°）、解像度、基準点、透明の背景、出力の形式、色の変換（Standard） | `render_tile.py` |

- 形のコレクション `GEN` は、描くたびに `shape.py` が消して作り直します。`GEN` の中を手で直しても残りません。
- ゲームの決まりは描くたびにかけ直すので、`.blend` でカメラなどを動かしても、絵の位置は変わりません。
- 描くたびに、材質・光・描画の設定を `work/look_dump.json` に書き出します。前の回の分は `work/look_dump_prev.json` に残すので、2 つを比べれば何を変えたかが分かります。

材質の枠（`shape.py` が名前で引きます）:

| 名前 | 部分 |
|---|---|
| `v2_ballast` | 道床の上面 |
| `v2_ballast_side` | 道床の斜面 |
| `v2_sleeper` | まくらぎ |
| `v2_rail_head` | レールの頭（画面で 1px の線） |
| `v2_rail_side` | レールの側面（頭の 1px 下か右の線） |
| `v2_buffer` | 車止め |
| `v2_buffer_lamp` | 車止めの灯 |
| `v2_ballast_snow`・`v2_ballast_side_snow`・`v2_sleeper_snow` | 雪の絵の道床とまくらぎ。レールと車止めは夏と同じ材質 |

雪の枠は、`add_materials.py` が夏の材質の写し（模様は同じ）の 2 色だけを替えて作りました。夏の材質の模様を変えても、雪の枠は変わりません。

模様は、タイルの 1 辺を周期にするノードのグループ `v2_tile_coord` を通して付けています（タイルの辺で模様がつながります）。斜めは経路の長さが 1 周期なので、模様が経路の向きに約 0.71 倍に詰まります。新しい模様を足すときも、このグループの出力 `Vector`・`W` を Noise（4D）につなぎます。

### 経路と斜め

- セルは経路（タイルの 2 辺の中点を結ぶ直線）で決まります（`common.py` の `PATHS`）。`ns`・`ew` が直線、`d_sw`・`d_ne`・`d_nw`・`d_se` が斜め（dat の `diagonal[...]`）です。
- 斜めは、道床・まくらぎの横の幅と軌間を 1/√2 にします（`DIAG_BED`・`rail_offset`。#517、判断 227・237）。軌間は約 1.06m で、直線の 1.5m（車両）より狭くなります。pak256 の `rail.md` の「斜めを 1/√2 に縮める理由はない」とは違います。
- 曲がり（`c_sw` など。dat の `image[sw]` など）は、斜めが続かない角にだけ出ます。タイルの角を中心にした半径 13.2m の円弧で、直線と同じ断面です（`CURVES`）。
- 行き止まり（`end_n` など）は、閉じた側の辺からタイルの 1/4 でレールを止めて車止めを置きます。1 タイルだけの絵（`single`）は両端に車止めです。
- 模様の周期は 1 つの経路の長さです。経路の長さに合わせて、物の x の倍率を掛けています（`shape.py` の `place`）。

### 分岐と近い斜め

- T字（`nse` など）と十字（`nsew`）は、直線と曲がりの経路を重ねて作ります（`common.py` の `JUNCTIONS`）。T字の三角のすき間は道床で埋めます（`shape.py` の `tee_fill`）。
- 分岐の絵（`nse1`〜`nsew2`）は、道床は元の T字・十字のまま、まくらぎとレールを直線と片側の曲がりだけにします。
- 近い斜め（`close1`・`close2`。dat の `diagonal[...]`）は、斜め 2 本を重ねます。

### 坂と雪

- 坂（`up12` など。dat の `imageup[...]`・`imageup2[...]`）は、直線の形をタイルの辺で切ってから持ち上げます（`shape.py` の `lift`）。1 段は画面の 32px で、`pak256poc` の地面に合わせています。
- 坂のセルは、残す範囲を地面の形より上下に 2px 広げます（`post.py` の `own_mask`）。広げないと、坂と下の平地の継ぎ目に地面の画素が点々と出ます。
- 雪の絵（dat の `[1]`）は、全部のセルを雪の材質でもう 1 回描きます。シートの 1 行目が夏、2 行目が雪です。

### 高さとレール

- 道床・まくらぎ・レールは、地面の高さに薄く置きます（判断 235）。`rail.md` の道床の高さ（上面 −0.25m、底 −0.6m）とは違います。地面より下に描くと直線と斜めの境に楔が残り、レールの頭を上げると路面軌道との継ぎ目に段が出るためです。
- レールは立体ではなく、平らな帯 2 本（頭と側面）です。帯は画面で 1px の幅で、位置は画素で決まります（`shape.py` の `rails`、`common.py` の `rail_pixel_shift`）。帯の位置や幅を変えると、境でレールがつながらなくなります。
- 色と質は、今までどおり `look.blend` の `v2_rail_head`・`v2_rail_side` で変えます。

### セルの決まり

- セルは 256×256、makeobj は `pak256`、基準点（タイルの中心）は (128, 192)、dat のオフセットはありません（rail.md の「絵のセルの中の位置」と同じ）。
  - 今の AMI の 256 は、セル 512・`pak512`・オフセット −128,−64 です。
- 4 倍（1024×1024）で描いてから、面積で縮めます。
- レールと車止めの細い部品は、ほかの物を holdout にした層（影は残る）でも描きます。覆った割合が 128/255 以上の画素は、その層の色にします（AMI の `THIN_ALPHA` と同じ）。レールはこの層だけで描きます（全部の層に描くと隣の画素へにじむ）。
- それから、アルファ 25 未満を透明、それ以上を不透明にして、地面の菱形（坂は四隅を上げた形を、上下に 2px 広げた範囲）の外を消します。

## ビルド（描く・組む）

| コマンド | すること |
|---|---|
| `python -X utf8 addons/ami/v2lab/loop.py` | 描く → 後処理 → makeobj（速いループ） |
| `python -X utf8 addons/ami/v2lab/loop.py --game` | 上に続けて、ゲームで撮る（「必要なもの」の環境変数が要ります） |
| `python -X utf8 addons/ami/v2lab/loop.py --flat` | 材質を平らな色に替えて描き、寸法を rail.md と比べる（`work/check_flat.txt`・`work/view_cells_flat.png`） |
| `D:/bin/blender/blender.exe -b --factory-startup --python-exit-code 1 --python addons/ami/v2lab/seed_look.py` | 最初の `look.blend` を作る。`look.blend` があると止まる（人の変更を消さないため） |
| `D:/bin/blender/blender.exe -b addons/ami/v2lab/look.blend --python-exit-code 1 --python addons/ami/v2lab/add_materials.py` | `look.blend` に無い材質の枠（車止め・雪）を足す。`seed_look.py` で作った後にも流す |

- `--only d_` のように、描くセルを名前の前の部分で絞れます（カンマで並べる）。ほかのセルは前の回の絵を使います。
- どこから流してもかまいません。段ごとの秒は `work/loop_times.txt` に足していきます。
- `post.py` は毎回、次を `work/check.txt` に書きます。
  - 特殊色・透過色に当たった画素の数（1 だけずらして直します）。
  - 切る前に半透明だった縁の画素の数（知らせるだけです）。
  - 直線・斜め・直線から斜め・曲がり・行き止まり・T字・十字・近い斜め・坂を本体と同じ並びに重ねて、道床の上面（端から 0.1m 内側まで）が透けないか（透ければ止まります）。道床の縁の段は、この検査では分かりません。分岐の絵だけの穴と、T字の三角を埋めた所も見ません。
  - 雪の絵が、夏と透ける所・細い部品の画素で同じか（違えば止まります）。
  - レールが決めた画素に出ているか。直線・斜め・近い斜め・1 段の坂は、1 画素でも違えば止まります。2 段の坂は、タイルの端の丸めで違う画素（`post.py` の `EDGE_ROUNDING`）だけを通します。
  - 坂の高い辺が dat のキーと合うか、継ぎ目の広げが 2px 目まで残るか（違えば止まります）。
  - 雪の絵が夏と全く同じでないか。色の良し悪しは分かりません。雪の絵は `work/view_scenes_snow.png` で見ます。雪の材質は、Shading の画面の材質の一覧から `v2_ballast_snow` などを選んで開きます。
  - 曲がりと分岐は、直線の経路の画素が欠けるか、決めた画素から 1px より離れると止まります。分岐の絵の曲がりの対応（`common.py` の `JUNCTIONS`）の誤りは分かりません。決めた画素は形と同じ値（`common.py`）から出すので、軌間などの値そのものを変えたことは分かりません。直線と斜めの境の続き方と、頭と側面の色の取り違えも見ません。

試すときに使う環境変数:

| 変数 | 中身 |
|---|---|
| `V2_LOOK` | 別の `.blend` を描く（写しで試すとき） |
| `V2_NO_THIN` | `1` で、細い部品の層を重ねない（比べるとき。レールは丸ごと消え、車止めの細い所も欠けます） |
| `ZOOM` | 撮る拡大率（既定 3 = 等倍。0 は 2 倍。本体の `display/simgraph16.cc` の拡大率の表） |

## 導入と検証

### 触って試す手順

1. Blender 4.5 で `addons/ami/v2lab/look.blend` を開きます。
2. 材質を変えます。
   - Shading の画面で `GEN` の物（`ballast`・`sleeper0`・`rail_n_head0` など）を選ぶと、その材質のノードが出ます。
   - 光は `sun` と World です。
   - 形も見たいときは、Scripting の画面で `shape.py` を開いて流します（`GEN` が作り直されます）。
3. Ctrl+S で保存します。保存していない変更は描かれません。Blender は開いたままでかまいません。
4. 次のどちらかを流します。
   - 速いループ（50 秒ほど。描く段の時間はばらつきます）: `python -X utf8 addons/ami/v2lab/loop.py`。
     - 見るのは `addons/ami/v2lab/work/view_cells.png` です。上の段が v2 のセル、下の段が今の AMI の 256 のセルで、左が南北、右が東西です。4 倍に拡大して、草の色の上に置いています。
     - `work/view_chain.png` は、v2 の直線を 3 枚つないだ絵（2 倍）です。
     - `work/view_scenes.png` は、斜め・曲がり・行き止まり・分岐の並びと、1 タイルの絵（等倍）です。
   - ゲームまで（3 分ほど）: `loop.py --game`。ゲームを起動し、敷いて撮ってから閉じます。
     - 見るのは `addons/ami/v2lab/work/shots/` の PNG です。`s_` で始まる物は、同じ並びの降雪側です。`slope1.png`・`slope2.png` は 1 段と 2 段の丘の坂 4 向きです。`ew.png`・`ns.png` は、v2 の直線と今の AMI の直線を 3 タイルずつ並べた所です（v2 は道床の細い方）。`diag_v.png`・`diag_v2.png`・`diag_h.png`・`diag_h2.png` は、画面で縦と横の斜めが直線につながる所です（4 枚で境の 8 通り）。`ring.png` は曲がり 4 つ、`single.png` は 1 タイルの絵です。行き止まりは `ew.png`・`ns.png` の両端に出ます。`t_*.png`・`cross.png` は分岐、`auto_*.png` は自動で切り替わる分岐、`fix*.png` は固定の道具で切り替えた十字、`close*.png` は近い斜めです。
5. 気に入ったら `look.blend` をコミットします。`*.blend1`（Blender の控え）は git が無視します。
   - 画面の Blender で保存すると、画面の状態（Shading の左のファイルブラウザが開いていたフォルダなど）も `.blend` に入ります。手元のフォルダのパスが入ることがあります（[記録](../../../docs/records/2026-12-03_ami-v2-straight-tile.md) の「推測・未確認事項」）。

### 比べ相手（今の AMI の 256 の在来線）

`--game` は、`addons/ami/dist256/ami_rail.pak` があれば一緒に入れます。無ければ v2 だけを敷きます。作るときは、`addons/ami` で次を流します（[AMI の README](../README.md) の「pak の大きさ」）。

```bash
SHEET_PAK_SIZE=256 python -X utf8 ../../tools/blender/render_parallel.py ami_rail_ballast
SHEET_PAK_SIZE=256 BUILD_SKIP_MISSING=1 python -X utf8 build.py
```

描いた 256 のシートは手元だけの物です。リポジトリの直下で `git clean -Xfq addons/ami/src256` を流すと消えます。

## 残っていること

寸法を設定で替えられるようにする土台は #496 です。
