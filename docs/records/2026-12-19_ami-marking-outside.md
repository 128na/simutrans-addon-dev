# 作業ログ: #873 の対象の外の路面表示の矢印と塗料の欠けをそろえる（#900）

（2026-12-19）

## 目的 / 発端

#900。#873（路面表示の精細化のラウンド 1。記録は `2026-12-19_ami-marking-refine-round1.md`）で決めた描き方（矢印 = 太い、塗料の欠け = 太い線だけ、本線との境の太い破線 = 太い）が、#873 の対象の外の物とそろっているかを調べた。作業者の調べで、次の 2 つが分かった（見本は手元だけで描いた）:

1. 交差点の中心の「右左折の方向」（`junction4_c`・`junction6_c` の十字。`marking_turn.py`）とラウンドアバウトの輪の矢印は別の作りで、#873 の太い矢印（軸 0.45・矢じり 1.4）より細いまま（右左折の方向は軸 0.3・矢じりの幅 0.6、輪の矢印は軸 0.15〔1px〕・矢じり 1.0）
2. 塗料の欠けの取りこぼしが 3 つある:
   - (a) 右左折の方向の矢印の軸と縞の端: 欠けは多角形 1 枚ごとの狭い方の幅（`_min_width`）が `MARKING_THICK_W`（0.1875）を超えるかで決めていた。軸は弧に沿って 24 枚に割るので 1 枚の幅が約 0.1 になり、細い線と見なされた。縞の端の三角も同じ
   - (b) 横断歩道の標識 `ami_sign_crosswalk`・`_one_way`: `crosswalk_sign_sheet` は `marking_sheet` を通らず、欠けの材質（`_style` の `thick`）が渡っていなかった
   - (c) 高速道路の分かれ（`expwy_a`・`b`・`c` の分かれのセル）の本線との境の太い破線: 破線を 4 つに割って描き、u=-3 で切れた最後の破線は短いので、割った 1 枚の長さが 0.1875 以下になり細い線と見なされた

ユーザーの決定（2026-12-19、進捗管理のセッションの質問欄）: 「両方そろえる」。作業者の案（右左折の方向は軸 0.45・矢じりの幅 0.84、輪の矢印は軸 0.45・矢じり 1.4）で、矢印の太さと欠けの取りこぼしの両方を直す。

## 直したこと

- `tools/blender/sheetlib/marking_turn.py`: `ARROW_SHAFT` 0.3 → 0.45、`ARROW_HEAD_W` 0.6 → 0.84（腕の矢じりを太くした倍率 1.0 → 1.4 と同じ）。矢じりの長さ 1.2・矢印の長さ 2.7 は変えない
- `tools/blender/sheetlib/marking.py`:
  - `_Plan.thick_polys`（太い線の板の並び）と `thick_poly` を足した。`seg` は、幅 `w` が `MARKING_THICK_W` を超えると `thick_polys` に入れる（割った破線の切れ端が、1 枚の長さによらず太い線になる。(c)）
  - `emit` は、太い線の層を「`polys` のうち狭い方の幅が太い物」と `thick_polys` で作る。欠けの材質が無いとき（黄色の中央線など）は、`thick_polys` も白線の材質で描く
  - `_PLAN_LAYERS` に `thick_polys` を入れた（回す `_rot_cw`・曲げる `_bend_plan`・`_bend_jobs` が写す）。手で写す `_ra_shape` の腕・`_ra_tile`・`_mirror` にも足した
  - `_center_turn_mark`: 縞と矢印を `thick_poly` で入れる（枠 0.15 は細い線のまま）。(a)
  - `_ra_shape` の輪の矢印: 軸 `MARKING_RA_ARROW_SHAFT` 0.45、矢じり `MARKING_RA_ARROW_HEAD` (1.4, 0.14 rad)。前は軸 `LINE_W`、矢じり (1.0, 0.12 rad)
- `tools/blender/sheetlib/roadsign.py`: `crosswalk_sign_sheet` に `thick_line` を足した。描く間だけ `marking._style` に入れる（`marking_sheet` と同じ形）。(b)
- `addons/ami/blender/render.py`: 横断歩道の標識に `thick_line=MARKING_LINE_CHIP` を渡す
- `addons/ami/tests/test_marking_turn.py`: 菱形の頂点までの距離の期待を直した。矢印を太くしたので、菱形を矢印から 0.5 離す決まり（`ARROW_CLEAR`）で d が増え、頂点まで 4 車線 1.74 → 1.59、6 車線 2.15 → 1.96（d は 0.87 → 0.96、0.875 → 1.00）。頂点の回り（11.2°・7.1°）、縞の数（6）、6 車線の広がり（3.76 → 3.79。タイルの半分 5 の内）は変わらず検査が通る
- 文書: `addons/ami/docs/objects/marking.md`（右左折の方向の寸法、輪の矢印、#873 の節の後に「#873 の対象の外の物をそろえた（#900）」）、`roadside.md`（横断歩道の標識の欠け）、`docs/reference/refine-picks.md`（路面表示の表に #900 の行）

## 幾何の確かめ（描かずに、全種類の _Plan を作って数えた）

#873 の後の調べと同じ数え方（狭い方の幅が `LINE_W` の 0.9 倍より細く、もう一方の長さが `MARKING_THICK_W` を超える「太い線の切れ端らしい」細い板）で、前と後を比べた。

| 種類 | 前 | 後 |
|---|---|---|
| `junction4_c` | 392 | 0 |
| `junction6_c` | 96 | 0 |
| `diverge_main`・`diverge_ramp`・`merge_main`・`merge_ramp`（元の種類） | 各 32 | 0 |
| `expwy_a`・`expwy_b` | 各 24 | 0 |
| `expwy_c` | 16 | 0 |
| `expwy_ramp_diverge`・`_merge` | 各 32 | 0（ランプの列のタイルの外なので、絵は変わらない。下） |
| `lane4`・`lane6_a`・`lane6_b`・`lane6_m`・`center_yellow` | 48・72・72・32・8 | 同じ（斜めの 1px の線。太い線の切れ端ではない） |

## 128 の全対象の描き比べ

全対象（357 対象、365 シート）を描き直し、`icons.py` を流してから、`HEAD`（= `origin/main` の 3df87231）の `src/` と、セル（256px）ごとに RGBA で比べた。差のあったシートは 9 枚で、全部が直す対象だった。ほかの 356 枚は画素まで同じ（git でもバイトが同じ）。

| シート | 差のあるセル（行, 列） | 何が変わったか |
|---|---|---|
| `ami_mark_junction4_c` | (2,5)〜(2,8)・アイコン (0,0)・カーソル (0,1) | 右左折の方向の矢印の太さ・菱形の大きさ・矢印と縞の欠け |
| `ami_mark_junction6_c` | (3,9)・(0,0)・(0,1) | 十字の中央のタイルの右左折の方向（同じ）。1 タイルのセルの ◇ は変わらない |
| `ami_mark_roundabout`・`_b` | (2,5)〜(2,8)・雪 (6,5)〜(6,8)・(0,0)・(0,1) | 角のタイルの輪の矢印（太さと欠け） |
| `ami_sign_crosswalk` | (0,0)・(0,1)・アイコン (0,4)・カーソル (1,4) | 縞と停止線の欠け（形は同じ。シートは RGB で、透過のキー色 (231,255,255) の画素は前後で同じ） |
| `ami_sign_crosswalk_one_way` | (0,0)〜(0,3)・(0,4)・(1,4) | 同じ |
| `ami_mark_expwy_a`・`_b` | 分かれのセル 3 つ（`a` は (2,6)〜(2,8)、`b` は (2,5)・(2,6)・(2,8)）と雪の同じ列 | 本線との境の太い破線の、u=-3 で切れた切れ端の欠け（1 セル 20〜22 画素） |
| `ami_mark_expwy_c` | (2,5)・(2,7) と雪の同じ列 | 同じ |

- 変わらなかった物: `ami_mark_expwy_ramp_diverge`・`_merge`（切れ端は本線の列のタイルにあり、ランプの列のタイルには出ない）、絵の無い形の図のセル（(3,0)。× と枠は前から太い線で、`thick_polys` に移っても画素は同じ）、ほかの全部の `ami_mark_*`
- 合流（`_mirror` で裏返す絵）の分かれのセルも、分岐と同じ画素数だけ変わった（裏返しの写しに `thick_polys` が付いていく）

## 256 への影響

256 の路面表示・横断歩道の標識の PNG はコミットしていない（`src256/` の PNG は生活道路だけ）。描く道は 128 と同じ（`render.py` を `SHEET_PAK_SIZE=256` で流す）ので、直しはそのまま効く。直す前と後のコードで、256 の 8 シート（`junction4_c`・`junction6_c`・`roundabout`・`roundabout_b`・横断歩道の標識 2 つ・`expwy_a`・`expwy_ramp_diverge`）を描いて、セル（512px）ごとに比べた。差のあるセルは 128 と同じ所だけ（`expwy_ramp_diverge` は差なし）。pak256 は AMI を `AMI_COMMIT` で取って描くので、それを上げるまで pak256 の絵は変わらない。

## ゲームの画面

前（`origin/main` の src で組んだ `dist/ami.pak`）と後（この変更の後に組んだ物）を、`ingame/sample_parallel.sh`（`flat_1024_left_3`、拡大率 3、温暖と雪）で同じ所を撮った。撮った見本と場所: `marking_sample.nut` の X4、`marking6_sample.nut` の X6、`scenic_sample.nut` の RA・RC、`crosswalk_sign_sample.nut` の A・B・C（両方向と一方通行）、`expwy_main_sample.nut`（原点を温暖 (20,40)・雪 (532,40) にした写し）の DE・DS・ME（分岐の東・南行き、合流の東行きの分かれ）。見本の報告は全部 ok。

前後の画面の差は、どれも直した表示の上だけ（道具の帯と時刻の帯を除いて数えた）: X4 616 画素・X6 735・RA と RC 529〜532・横断歩道 571〜1187・高速の分かれ 15〜17。ほかの所の差は 0。並べた画像は [addons/ami/docs/900_marking_outside/](../../addons/ami/docs/900_marking_outside/)（`before_after_temperate.jpg`・`before_after_snow.jpg`。左が前、右が後）。

## 流した検査

- `addons/ami/check.sh`: すべて通った（ruff、`tests/` の 100 件、dat・シート・アイコンの検査、pak のビルド。画面を出さない本体での pak の読み込みは、Windows の手元で `HEADLESS_SIM_BIN` が無いので飛ばした）
- `marking.py` のコメントを 1 行直した後に、`SKIP_BUILD=1 bash addons/ami/check.sh` を流し直して通った（ruff・`tests/` の 100 件を含む）
- `python -X utf8 tools/ci/check_md_links.py`: 0 error。docs-lint: 0 error・0 warning

## 確かめていないこと

- 256 の絵の見た目（セルの差の位置だけを比べた。256 のゲームでは撮っていない）
- 車両を走らせての重なり（路面の表示だけの変更で、重なりの決まりは変えていない）
