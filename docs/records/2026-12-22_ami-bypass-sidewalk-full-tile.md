# 作業ログ: AMI の左折バイパスの外の歩道を、タイル全体に広げる（#1086）

## 目的 / 発端

ユーザーのテストプレイ（2026-12-21、v1.4 の候補を遊ぶ所に入れた後）の指摘「左折レーンの歩道タイルを斜めで切らずにタイル全体を埋める。（waterの歩道と隣接させたとき隙間ができる）」。対象は左折バイパスの `ami_mark_bypass_a`・`ami_mark_bypass_b`（#851・#902）。車線の外の歩道は、白線の外 0.3 から w = 3.75（`MARKING_BP_WALK_OUT`）までの斜めの帯で、その外は草地が見えていた。

## 分かったこと（事実）

- **「water の歩道」は AMI の歩道 `ami_sidewalk`**。`ami_sidewalk` の dat は `waytype=water`（`addons/ami/src/ami_sidewalk.dat`）。ユーザーの保存データ（pak128 と AMI の v1.4 の候補の pak。遊ぶフォルダの `ami_ss.sve`。読むだけにし、写しを作業用のフォルダで開いた）を script で読むと、左折バイパスの隣の歩道のタイルは `get_way(wt_water)` で `ami_sidewalk` と出る。保存データの中に、運河・水のタイル・ほかの waytype が water の物は無かった（地上のタイルの way の名前を全面で数えた）。
- 保存データの左折バイパスは 2 か所（4 車線の十字の北西の角が k=1、北東の角が k=2。十字の中心はタイル (100〜101, 225〜226)）。`ami_sidewalk` が隣にあるのは北東の角（k=2）: バイパスの階段 (102,223)・(102,224)・(103,224) の外の隣に、北の腕に沿う歩道 (102,215〜222) と東の腕に沿う歩道 (104〜106,224) がある。北西の角の隣は草地。
- 隙間の出方: 階段の両端のタイル（(102,223)・(103,224)）の外の側は、w = 3.75 の斜めの線で切られ、その外の三角が草地になる。隣の `ami_sidewalk` は辺まで歩道なので、斜めの帯と歩道のあいだに草地の三角が残る（角のタイル (103,223) は何も置いていない草地）。階段の真ん中のタイルの外の側は小さな角だけで、角まで w ≦ 3.54 なので前から埋まっていた（縁石の上面の帯だけが角に少し出ていた）。撮った絵は [`addons/ami/docs/1086_bypass_sidewalk/ami_ss_ne.png`](../../addons/ami/docs/1086_bypass_sidewalk/ami_ss_ne.png) の左（前）。
- 直したこと: `tools/blender/sheetlib/marking.py` の `_bypass_tile` で、外の側の縁石の板と敷石を、上限なし（タイルの辺まで。`emit` がタイルの辺の外 `MARKING_BP_SEAM` = 0.12 で切る）にした。使わなくなった `MARKING_BP_WALK_OUT` を消した。島の側と同じく、タイルの辺には縁石の帯を付けず、敷石を辺まで敷く。高さ（`SIDEWALK_H` = 0.25）・縁石の幅・敷石の材質は前と同じ（島と同じで、AMI の歩道の作りに合わせてある）。雪の絵は前と同じく雪の板 1 枚（`MARKING_BP_ISLE_SNOW_Z`）で、範囲だけが広がる。
- 変わったセル（128。セルの画素で比べた）: `ami_mark_bypass_a` は 12 セル、`ami_mark_bypass_b` は 11 セル（夏・雪の、階段の両端と 1 マスのバイパスのセルが 2100〜2600 画素ずつ。階段の真ん中のセルが 8〜18 画素で、角の縁石の上面の帯が敷石になった所。アイコン・カーソルのセル）。車線・白線・島・横断歩道の画素は変わっていない（前後のセルを並べて見た）。
- 同じ `marking.py` を使うほかの 128 の対象（路面表示のほかの 40 と `ami_wall_road_clear`・`ami_sign_crosswalk`・`ami_sign_crosswalk_one_way` の計 43）は、描き直してバイト一致（`git status` で PNG・控えに差が出ない）。
- `sheet_audit.py`（アドオン全体）の最後の行は `[audit] NG セル 28056 候補 1755`（ほかの物の穴・点の候補を含む全体の数。前の数は取っていない）。左折バイパスの行は、k=1 の草地のマス（絵なし。`checks/check_cells.allow.txt` に控えてある）の空のセルと、直線のセル（`image[ns]`。この変更で変わっていないセル）の「つないだときのすき間 [1, 1, 1]」だけで、変えたセルの行は無い。`checks/check_cells.py` は通った。
- ゲームで、左折バイパスの外の隣に、`ami_sidewalk`（腕に沿う 2 本と角のマス）、運河（pak128 の `canal_030`）、草地を置いた所を、夏（温暖）・雪（降雪の台地）、k=1・k=2 で前後同じ位置で撮った（[`addons/ami/docs/1086_bypass_sidewalk/before_after.png`](../../addons/ami/docs/1086_bypass_sidewalk/before_after.png)。画面の左 = 南西が歩道（角のマスも歩道）、上 = 北西が運河、右 = 北東が草地、下 = 南東が歩道（角のマスは草地））。
  - 歩道が隣: 草地の三角が無くなり、バイパスの歩道と `ami_sidewalk` が続く。境には `ami_sidewalk` の行き止まりの縁石の帯が線として見える（`ami_sidewalk` どうしをつながずに並べたときと同じ）。奥の側（バイパスのタイルが手前に重なる側）では、帯の半分ほどがバイパスの絵の辺の外 0.12 に隠れ、2 倍のズームでは薄い点線に見える。等倍ではほとんど見えない。
  - 運河が隣: 運河の端と腕のあいだを歩道が埋める。境に隙間は無い。
  - 草地が隣: バイパスのタイルの外形が、タイルの形の階段（のこぎり形）に見える。手前の辺には歩道の板の側面（縁石の色）が出る。
- 意見（Opus のサブエージェント 1 つに前後の絵を見せた）: 隙間は無くなった。草地の隣ではのこぎり形が前の斜めの帯より不自然だが、隙間を無くす指摘の方が重いので全面を埋める方針でよい。外の辺に縁石の帯を付けると歩道の隣で二重の線になるので、今の辺まで敷石の形でよい。車線・島・横断歩道に意図しない変化は無い。結論は「このまま進めてよい（奥の継ぎ目の点線だけ等倍で確かめる）」。等倍で確かめ、ほとんど見えないので直していない。

## 推測・未確認事項

- 自然の水辺（岸。海・湖の水のタイル）との隣り合わせは撮っていない（平らな検証の地図に水のタイルが無く、作らなかった）。運河で代えた。
- 奥の継ぎ目の点線は、`ami_sidewalk` の行き止まりの縁石の帯に、手前に描くバイパスの絵（辺の外 0.12 まで）が重なるためと見ている（画素の位置で見た。描く順は確かめていない）。
- 256 の絵は描いていない（pak256 が AMI の版を上げるときに描く）。4/3 倍などの拡大の画面は撮っていない。
- 高架・坂の上のバイパスは作りに無いので見ていない。

## 確かめに使ったコマンド

アドオンのディレクトリ（`addons/ami`）で:

```bash
python -X utf8 ../../tools/blender/render_parallel.py ami_mark_bypass_a ami_mark_bypass_b
# marking.py を使うほかの対象のバイト一致（blender/catalog.py の MARKINGS と ROAD_WALL_CLEAR、横断歩道の標識 2 つ）
python -X utf8 ../../tools/blender/render_parallel.py <その 45 対象>; git status --short
python -X utf8 pack/build.py
blender -b --factory-startup --python-exit-code 1 --python ../../tools/blender/sheet_audit.py -- .
python -X utf8 checks/check_cells.py
# ゲーム: 前は v1.4 の候補の pak、後は ami_road.pak だけを作り直した物に替え、ingame/left_turn_diag_sample.nut の後に
# 区画 B・C の角の外へ ami_sidewalk・canal_030 を敷く行を足した写しを、温暖と SNOW=1 で敷いて CAPTURE（ZOOM 3 と 0）
```

## 結果どうしたか

- `tools/blender/sheetlib/marking.py`（外の歩道をタイルの辺まで）、`addons/ami/src/ami_mark_bypass_a.png`・`ami_mark_bypass_b.png` と控え、`addons/ami/docs/objects/marking.md` の「左折バイパスの作り」の寸法の島の項を直した。前後の絵は `addons/ami/docs/1086_bypass_sidewalk/`。

## レビュー後の追記（2026-12-22）

- 「セルの画素で比べた」の数え方は、シートのセルの区切り（`catalog` のセルの大きさ）に合わせた。128 画素刻みの単純なグリッドとは行の割りが違うので、別の数え方では数が合わない
- 外の歩道がタイルの辺まで届くことを守る単体テストは足していない（`_bypass_tile` は Blender のシーンを作る側で、Blender なしで幾何を取り出す口が無い）。この形を戻すと落ちるのは、`check_icons.py` のアイコン・カーソルのセルの hash だけ。守りが要るなら別の issue で、`_bypass_tile` の領域を返す口を切り出す
- 歩道の隣の奥の側の薄い点線は、ユーザーの確認（`check:user`）で見てもらう点（PR の本文に書いた）
