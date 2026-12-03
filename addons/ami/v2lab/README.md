# AMI v2 の試し（v2lab）

AMI v2（pak256 を前提にした高精細な作り方の研究、#497）の試しの置き場です。今は、pak256 の規格（`128-bit-net/pak256` の `site/spec/rail.md`）の線路の直線 1 タイルを 256 で描きます（#495）。

- 配布物（`release/`・`src/`・`src256/`）には入りません。`addons/ami/blender/` と `tools/blender/` の道具は読むだけで、変えません。
- 出力は `v2lab/work/`（git の外）に書きます。見本の画像は `v2lab/docs/` に置きます。
- 経緯と測った値は [記録](../../../docs/records/2026-12-03_ami-v2-straight-tile.md) にあります。

## 持ち分

| 持ち主 | 中身 | 置き場 |
|---|---|---|
| スクリプト（形） | rail.md の寸法で作る形（道床・まくらぎ・レール）。m の値は `common.py` が持つ | `shape.py`・`common.py` |
| 人（見た目） | 材質（下の 5 つ）・光（太陽 `sun`・空 `World`）・描画の質（エンジン・サンプル数・Filter Size） | `look.blend` |
| ゲームの決まり | カメラ（正投影・X60°・Z45°）・解像度・基準点・透明の背景・出力の形式・色の変換（Standard）。描くたびにかけ直す | `render_tile.py` |

- 形のコレクション `GEN` は、描くたびに `shape.py` が消して作り直します。`GEN` の中を手で直しても残りません。
- `.blend` でカメラなどを動かしても、絵の位置は変わりません（描くときに上書きします）。
- 描くたびに、材質・光・描画の設定を `work/look_dump.json` に書き出します。前の回と比べれば、何を変えたかが分かります。

材質の枠（`shape.py` が名前で引きます）:

| 名前 | 部分 |
|---|---|
| `v2_ballast` | 道床の上面 |
| `v2_ballast_side` | 道床の斜面 |
| `v2_sleeper` | まくらぎ |
| `v2_rail_head` | レールの頭（上面。画面では 1px に満たない） |
| `v2_rail_side` | レールの側面 |

模様は、タイルの 1 辺を周期にするノードのグループ `v2_tile_coord` を通して付けています（タイルの辺で模様がつながる）。新しい模様の座標も、このグループの出力 `Vector`・`W` を Noise（4D）につなぎます。

## 触って試す手順

1. Blender 4.5 で `addons/ami/v2lab/look.blend` を開きます。
2. 材質を変えます。Shading の画面で `GEN` の物（`ballast`・`sleeper0`・`rail_n` など）を選ぶと、その材質のノードが出ます。光は `sun` と World です。
   - 形も見たいときは、Scripting の画面で `shape.py` を開いて流します（`GEN` が作り直されます）。
3. 保存します（Ctrl+S）。保存していない変更は描かれません。
4. 次のどちらかを流します（どこから流してもかまいません）。
   - 速いループ（約 4〜6 秒）: `python -X utf8 addons/ami/v2lab/loop.py`。描いて、検査し、pak まで作ります。
     - 見るのは `addons/ami/v2lab/work/view_cells.png` です。上の段が v2 のセル、下の段が今の AMI の 256 のセルで、左が南北、右が東西です。4 倍に拡大して草の色の上に置いています。
     - `work/view_chain.png` は、v2 の直線を 3 枚つないだ絵（2 倍）です。
   - ゲームまで（約 23 秒）: `python -X utf8 addons/ami/v2lab/loop.py --game`。ゲームを起動し、敷いて撮ってから閉じます。
     - 見るのは `addons/ami/v2lab/work/shots/ew.png`・`ns.png` です。草の上に v2 の直線と今の AMI の直線を 3 タイルずつ敷いて撮ります。v2 は道床の細い方です。
5. 気に入ったら `look.blend` をコミットします。`*.blend1`（Blender の控え）は git が無視します。

Blender で開いたままでも、手順 4 は描けます（2026-12-03 に確かめました）。別の Blender の場所は環境変数 `SHEET_BLENDER` で渡します。

## コマンド

| コマンド | すること |
|---|---|
| `python -X utf8 addons/ami/v2lab/loop.py` | 描く → 後処理 → makeobj（速いループ） |
| `... loop.py --game` | 上に続けて、ゲームで撮る（`GAME_DIR` は既定で `F:/Simutrans/addon_check`、ポートは既定で 47340。`PORT` で替えられます） |
| `... loop.py --flat` | 材質を平らな色に替えて描き、寸法を rail.md と比べます（`work/check_flat.txt`・`work/view_cells_flat.png`） |
| `D:/bin/blender/blender.exe -b --factory-startup --python-exit-code 1 --python addons/ami/v2lab/seed_look.py` | 最初の `look.blend` を作ります。`look.blend` があると止まります（人の変更を消さないため） |

- 段ごとの秒は `work/loop_times.txt` に足していきます。
- 写しの `.blend` で試すときは、環境変数 `V2_LOOK` にそのパスを渡します。
- `post.py` は毎回、次を検査します。
  - 特殊色・透過色に当たった画素を 1 だけずらして直し、その数を書きます。
  - 半透明の画素が残っていないかを見ます。
  - 直線を 3 枚つないだときに、タイルの辺の上で道床が透けないかを見ます。

  結果は `work/check.txt` に書きます。

## 比べ相手（今の AMI の 256 の在来線）

`--game` は、`addons/ami/dist256/ami_rail.pak` があれば一緒に入れます。無ければ v2 だけを敷きます。作るときは、`addons/ami` で次を流します（[AMI の README](../README.md) の「pak の大きさ」）。

```bash
SHEET_PAK_SIZE=256 python -X utf8 ../../tools/blender/render_parallel.py ami_rail_ballast
SHEET_PAK_SIZE=256 BUILD_SKIP_MISSING=1 python -X utf8 build.py
```

描いた 256 のシートは手元だけの物です。リポジトリの直下で `git clean -Xfq addons/ami/src256` を流すと消えます。

## セルの決まり

- セル 256×256・makeobj `pak256`・基準点（タイルの中心）(128, 192)・dat のオフセットなしです（rail.md の「絵のセルの中の位置」と同じ）。今の AMI の 256 は、セル 512・`pak512`・オフセット −128,−64 です。
- 4 倍（1024×1024）で描いてから、面積で縮めます。
  - レールは、ほかの物を holdout にした層（影は残ります）でも描きます。覆った割合が 128/255 以上の画素は、その層の色にします（AMI の `THIN_ALPHA` と同じ）。
  - それから、アルファ 25 未満を透明、それ以上を不透明にして、地面の菱形の外を消します。
