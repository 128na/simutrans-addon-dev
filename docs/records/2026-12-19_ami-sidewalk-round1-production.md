# 作業ログ: 歩道まわりの物の精細化のラウンド 1 を本番に入れた（#874）

（2026-12-19）

## 目的 / 発端

#874 の精細化のラウンド 1（[記録](2026-12-19_ami-sidewalk-refine-round1.md)）で試した葉のうち、ユーザーが採ると決めた物（2026-12-19「おすすめで」）を、
ラウンドの版（`addons/ami/blender/refine/round_sidewalk.py` の `apply` が、描くプロセスの中でだけ関数と値を書き換えていた）から本番のコードへ移した。
進め方はスキル `way-refine-rounds` の「本番に入れる」。

- 採った: 街路樹の樹冠の形（`ROUND_SETTINGS["1"]` の `crown=(3, 0.85, 0.15, 0.85, True)`・`hang`・`shadow`）、電線 1px 不透明（`wire=255`）、舗装 brick・tile の濃淡の混ぜ（`mix=(0.1, 0.7)`）
- 採らなかった（コードに入れていない）: 生け垣の刈り込み（今の丸い房のまま）、植樹ます、2 段目の腕金、電線の半透明

## 分かったこと（事実）

### 本番に入れた形

`tools/blender/sheetlib` の既定は今までの絵のままにし、新しい値は `addons/ami/blender/render.py` から渡す（引数か別の名前で分ける）。

| 葉 | sheetlib（既定は今までの絵） | render.py が渡す値 |
|---|---|---|
| 樹冠（`crown`・`hang`） | `vegetation.py` に `_species_masses`（ラウンドの `_crown_species` を写した。乱数を引く順も同じ）を足し、`tree_parts(..., crown=None)` で選ぶ。無ければ今までの `_species_parts` | `SIDEWALK_TREE_CROWN = dict(k=3, kz=0.85, koff=0.15, kr=0.85, taper=True, hang=True)` |
| 影（`shadow`） | `sidewalk.py` の `_tree_edge(..., crown=None, shadow_k=1.0)` と `sidewalk_tree_sheet` の同じ引数。影の半径とずれを `v * shadow_k` にした（1.0 で今までと同じ値。辺の決め方は触っていない） | `SIDEWALK_TREE_SHADOW_K = {"ginkgo": 0.55, "sweetgum": 0.65, "dogwood": 0.66}` |
| 電線（`wire=255`） | `sidewalk.py` に `sidewalk_thin_wires(path)`（ラウンドの `_wire_sheet` の不透明の枝を写した）を足し、`sidewalk_pole_sheet(..., thin_wire=False)` が `make_sheet` の直後に呼ぶ | `SIDEWALK_POLE_THIN_WIRE = R.SCALE == 1`（128 だけ。下の「256 への影響」） |
| 舗装（`mix`） | `sidewalk.py` に `sidewalk_mix_brick_material`（ラウンドの `_mix_brick` を写した） | `SIDEWALK_PAVING_MIX = (0.1, 0.7)`・`SIDEWALK_PAVING_MIX_COLORS`。`SIDEWALK_PAVINGS` の brick・tile がこれを使う。混ぜる色はラウンドと同じ式（`a + c * (b - a)`）で計算する |

巻き添えの扱い:

- 樹冠: 中央分離帯の植栽（`planter_geo`）は `_species_parts` も `tree_parts` も使わない（別の作り）。新しい材質は別の名前（幹 `veg_bark_pale`、葉 `veg_leaf_<種>_m_<色>`）にしたので、名前で使い回される植栽の材質（`veg_bark`・`veg_leaf_rd_*`・`veg_leaf_hg_*`）とは混ざらない。`_leaf_mat`・`_clump_color` は変えていない
- 電線: 道路の電柱（`roadpole.py`）は `_pole_parts` を使うが、シートは自分の `make_sheet` で書き、`sidewalk_pole_sheet` を通らない。`_pole_parts`・`POLE_*` は変えていない
- 舗装: `ami_sidewalk` 本体の `SIDEWALK_PAVING` と asphalt は変えていない

### 確かめ（手順 2〜5）

2. **ラウンドの版との比べ**: 先にラウンド 1 の版（外す前のコード）で 18 対象（街路樹 12・電柱 4〔柵つき 2 を含む〕・brick・tile）を描き直し（143 秒）、ラウンド 1 のときの `work/rounds/sidewalk/round1/src/` と RGBA で比べて、25 枚のうちこの 18 枚が全画素同じことを確かめた（描画が再現することの確かめ）。
   本番のコードで同じ 18 対象を描き（`render_parallel.py`。123 秒、描画の合計 1224 秒）、ラウンドの版の絵とセル（256px）ごとに RGBA で比べた。**18 枚とも、アイコンとカーソルのセル（(0,0)・(0,1)。本番は `icons.py` が書き直す）を除いて全画素が一致**した。
   下の 3 の全対象の描き直しの後に、コミットした `src/` の 18 枚も、ラウンド 1 のときの絵（描き直す前に退避した物）と同じ比べで一致した。
3. **変えていないはずのシートのバイト同一**: 128 の全対象（351 対象。`render_parallel.py --list` の全部を 1 回で）を本番のコードで描き直し（1888 秒。ほかの作業者の描画と枠を分け合い、枠待ち 304 秒）、続けて `icons.py`（全部）を流してから `git status addons/ami/src` を見た。
   変わったのは 18 シートの PNG と、その `icon_cells.txt`（カーソルの絵が変わるので控えの sha256 も変わる）の 36 ファイルだけで、**ほかのシートは変更前（HEAD）とバイト単位で同じ**。名指しで確かめたい物（`ami_sidewalk_asphalt`・`ami_sidewalk_elev`・`ami_sidewalk`・柵 `ami_wall_sidewalk_back`・`_front`・`_single`・生け垣 `ami_sidewalk_hedge_back`・`_front`・道路の電柱 `ami_road_pole_back`・`_front`・植栽 `ami_wall_road_back_planter`・`_center_planter`・`_front_planter`）も、この回で描き直して変わっていない。
   描いている途中（`icons.py` の前）は、壁のシート（`ami_wall_rail_*` など、基盤の対象が一緒に書くシート）のアイコンのセルなどが仮の絵で違って見えたが、`icons.py` の後には消えた（README の「描いた後に icons.py を流してから比べる」のとおり）。`check_icons.py --only <18 対象>` も通った。
4. **`sheet_audit.py`**: 系統の 25 物の dat と参照するシートを前（HEAD の `src/`）と後で別のフォルダに写して流した。`sheet_audit.py` の最後の行の**候補の数は 412 → 309**（どちらも NG。NG の印は前からある物）。
   下のシートごとの数は、`sheet_audit.py` の出力の行から、穴の候補の座標（`holes` の組）の個数を自分のスクリプトで数え直した物で、候補の数とは単位が違う（ラウンド 1 の記録の「電柱 4 枚で 106 → 111」とも比べられない）:
   - 減った: 街路樹の 11 枚（例 モミジバフウの back 110 → 4、ハナミズキの front 77 → 13。樹冠の縁の 1px の穴の候補が減った）
   - 増えた: 電柱 4 枚（`ami_sidewalk_pole_back` 30 → 47・`_front` 34 → 46・`ami_wall_sidewalk_back_pole` 102 → 119・`_front_pole` 87 → 90）。`ami_sidewalk_pole_front` の十字の手前の絵（`frontimage[nsew]` の (130,108)・(123,108) の 4px）と急坂の手前の絵（`frontimageup[6]` の (123,97) の 5px）を最近傍 8 倍で前後を並べて見た。1px になった電線と電線・腕木・柱の頭の間に囲まれた地面で、線の欠けではない（2px の線では埋まっていた所）。ラウンド 1 の記録の評価（線の交わる所の 1px の囲み）と同じ。「つないだときのすき間」の値も上がった（例 669 → 709。線が細くなって透明の画素が増えた分）。柵つきの 2 枚は拡大していない（座標の一覧からの判断）
   - 増えた: `ami_sidewalk_tree_ginkgo_hedge_front` 13 → 15。直線の手前の絵の (155,125) の 5px は、幹と生け垣と樹冠に囲まれた地面（幹が見えるようになった所）で、最近傍 6 倍で見て欠けではなかった。ラウンド 1 の記録の「生け垣つきの front は囲まれた透明の画素が増えた」と同じ物
5. **ゲームでの撮り直し**: `pack/build.py` で `dist/ami.pak` を組み直し（324 dat）、`ingame/sample_parallel.sh`（`GAME_DIR=F:/Simutrans/addon_check`・`JOBS=4`・`BASE_PORT=47310`・地図は既定の `flat_1024_left_3`）で、`tree_sample`（28 画面）・`hedge_sample`（12）・`pole_sample`（18）・`sidewalk_struct`（26）・`sidewalk_slope_elev`（4）を温暖と降雪の両側で撮った（`addons/ami/work/shoot874/prod_*`。git 管理外）。見本の報告は全部 ok（名前引きの `[check]` 28・9・11・9・0 行）。
   ラウンド 1 のときの撮影（`work/shoot874/r1_*`。合成は `addons/ami/docs/refine/sidewalk-round1/game/`）と画素で比べると、**88 画面とも、違うのは画面の下の状態の帯（y 542〜551 の時刻・日付の表示）だけ**で、ゲームの画面の絵は同じだった。
   自分でも最近傍 3〜4 倍で、モミジバフウの生け垣つき（`temperate_T5_NS`）と電柱の急坂（`temperate_D2`）を見た。見えた欠点はラウンド 1 の記録の「残る欠点」と同じ物（急坂の上で線の交わる所の 1〜2px のかぎ）だけだった。

### ラウンドの版から外した物（手順 6）

`round_sidewalk.py` から、本番に入れた鍵（`1crowna`〜`1mixd` と `"1"`）と `apply` の中身（樹冠・植樹ます・刈り込み・腕金・電線・舗装の関数）を外した。`0null` と系統の足場（`round.py` の `FAMILIES` の `sidewalk`）は残し、冒頭の説明に本番に入れたことと、外す前の設定と `apply` が 件名 "ami: add sidewalk refine round 1 (street trees, wire, paving mix) as a round family (#874)" のコミット（rebase でハッシュが変わるため件名で引く） のこのファイルにあることを書いた。
外した後に、`AMI_FAMILY=sidewalk python -X utf8 blender/refine/round.py 0` が通り（25 dat・25 シートの `work/rounds/ami_sidewalk_round0.pak`）、`0null` で 3 対象（brick・`ami_sidewalk_pole_front`・`ami_sidewalk_tree_dogwood_hedge_front`）を描くと、アイコンとカーソルのセルを除いて今の `src/` と全画素が同じだった。

### 256 への影響

- 樹冠・影・舗装の変更は、物の座標（ワールドの単位）と材質だけで、画素の数を持たない。256（`SCALE` 2）でも同じ形を 2 倍の細かさで描く（樹皮の `noisy_material` は中で `SCALE` を掛ける。舗装の Brick の Scale は今の `brick_material` と同じく `SCALE` を掛けない物の座標の模様）。256 は描いて確かめていない
- 電線の後処理（`sidewalk_thin_wires`）は画素の数で決める: 列ごと・行ごとに **1 画素**だけ残し、切れ目のつなぎと柱の保護も隣の 1 画素を見る。128 の電線は描くと多くの列で 2px（直線の東西のセルで、列ごとの組の長さ 1px が 77・2px が 179 → 後処理の後は 1px が 253・2px が 3）
- 256 で `ami_sidewalk_pole_front` だけを描いて（`SHEET_PAK_SIZE=256`。後処理は掛けていない。測った後に `src256/` の PNG と控えは消した）同じ数え方で測ると、直線の東西のセルで列ごとの組の長さは 3px が 265・4px が 237（2px が 13）、南北の直線で 3px が 270・4px が 235。128 の約 2 倍の太さ。これを 1 画素に削ると、画面での太さは 128 の 1px の半分になる
- このため、`render.py` は後処理を 128 だけに掛けると決めた（`SIDEWALK_POLE_THIN_WIRE = R.SCALE == 1`）。256 の電線は今までの太さ（3〜4px）のまま。256 で 128 と同じ見え方（画面で 1px ≒ 256 の 2 画素）にするなら、残す画素の数を `SCALE` 個にする後処理が要る（今は無い）。256 にも 1 画素で掛けるなら、`SIDEWALK_POLE_THIN_WIRE` を真にするだけでよい

## 推測・未確認事項

- 256 のシートは、電線の太さを測った `ami_sidewalk_pole_front` のほかは描いていない（樹冠・舗装の 256 の絵は見ていない）
- `crown=None`・`shadow_k=1.0`・`thin_wire=False`（sheetlib の既定）を通る絵は、128 の AMI にはもう無い。既定で今までの絵になることは、コードの読み（`shadow_k=1.0` は `v * 1.0` で同じ値、`crown` が無ければ前の `_species_parts`、`thin_wire` が偽なら後処理を呼ばない）で、描いて確かめてはいない
- `check.sh` は通った（ruff を含む。画面を出さない本体での pak の読み込みは、手元に本体が無いので飛ばした）
- 電線の後処理は色（暗い茶）で電線を見分ける。電柱のシートに同じ色の範囲の部品を足すと巻き込みうる（ラウンド 1 の記録の未確認事項と同じ。部品の太さか描き方で 1px にする形にはしていない）
- ラウンド 1 の記録の「残る欠点」と「推測・未確認事項」は、そのまま本番に入った（坂と平らなタイルの電線のつなぎ目、道路の電柱の 2px の線と並べたときの太さ、カーブ・T字・坂・高架の街路樹のセルのゲームでの見え方など）
- 街路樹の角のタイルの欠点は別に調べている（このたびは `_tree_edge`・`_fence_cell` の辺の決め方を変えていない）

## 結果どうしたか

ラウンド 1 で採った葉を本番に入れ、`src/` の 18 シートを描き直した（ラウンドの版と、アイコンとカーソルを除いて全画素が同じ。ほかの 333 対象はバイト単位で変わらない）。
物の作りの文書は `addons/ami/docs/objects/roadside.md` の「歩道の種類」「電柱の作り」「歩道の街路樹の作り」の節を直した。
