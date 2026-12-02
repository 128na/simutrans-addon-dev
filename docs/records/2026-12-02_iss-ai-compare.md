# 作業ログ: iss の元データ（.ai）と AMI の物の対応と、直す所の一覧（#441）

（2026-12-02）

## 目的 / 発端

#441。第 8 弾（作った物の見直し、#440）の 1 つ目。手本の iss の元データ（`../refs/iss/src/ai/` の 40 個）と AMI の物を並べ、直す所を探す（判断 140、ユーザー「ISSの元データーであるaiファイルをpdf互換設定…これらのデータを参照して調整すべき点を確認して対応したい」）。調べだけで、絵・dat は変えない。範囲は、40 個の対応表・読み方・ラウンドアバウトの比べまでに絞った。残り 39 個の寸法・色の比べは別の issue に分ける（判断 142、ユーザー「今の分を出し、残りは別の issue」）。読み方は [iss-ai-source.md](../reference/iss-ai-source.md)。

## 分かったこと（事実）

### 1. 40 個はすべて PDF として開いて描き出せた

PyMuPDF で 40 個すべてを開けた（`road_under` は 2 ページ。画面は暗い背景に重ねて見た）。白線の `.ai` は透明背景に白で描かれているので、白紙に描くと灰の面しか見えない（読み方の癖は [iss-ai-source.md](../reference/iss-ai-source.md) の 2 章）。

### 2. 40 個と AMI の物の対応

「比べた」は、並べて見て形・並びの差を書いたもの。「内容のみ」は、何が描かれているかと AMI の対応を確かめただけで、寸法・色の差は未比較（5 章）。

| `.ai` | 描かれている物 | AMI の物 | 状態 |
|---|---|---|---|
| `rail` | 線路の全セル（直線・坂・車止め・カーブ・分岐・渡り線・十字。10×6 セル） | `ami_rail_*`（5 種の way） | 内容のみ |
| `rail_wall` | 線路の壁（4 版 × 左右・端） | `ami_wall_rail_*` | 内容のみ |
| `rail_catenary` | 架線の柱と腕（版ごと、分岐用の枠つき） | `ami_wall_rail_*_catenary` | 内容のみ |
| `rail_bridge` | 橋の配置標準（ランプ・アプローチ・橋脚の位置を書き込んだ見本。`NS 0.2` など） | `ami_*_bridge` | 内容のみ |
| `rail_pier` | 橋脚（線路用。単柱と門型） | `ami_pier_rail`・`ami_pier_rail_gate` | 内容のみ |
| `rail_tunnel`・`rail_tunnel2` | 坑口（8 行 × 4 向き。`rail_tunnel2` は水路つきと細い版） | `ami_*_tunnel` | 内容のみ |
| `rail_turn_table` | 転車台・遷車台（円形と四角） | `ami_rail_turntable` | 内容のみ |
| `rail_yard` | 操車場の柱と屋根（4 向きの並び。段数は画像が切れていて未確認） | `ami_rail_yard` | 内容のみ |
| `depot` | 車庫の建物（4 向き）と、内部の絵（2） | `ami_*_depot` | 内容のみ |
| `bridge` | 橋の床の色の板（単色） | `ami_*_bridge` の床 | 内容のみ |
| `crossing` | 踏切（線路 × 道路。24 セル。灰と黒の路面の縁） | `ami_crossing_<線路>_<道路>` | 内容のみ |
| `crossing-water` | 水路の踏切 | `ami_crossing_<線路\|道路>_canal` | 内容のみ |
| `road_tunnel`・`road_under` | 道路の坑口と地下の道路（`road_under` は地下の way） | `ami_road_*_tunnel`。地下の way は **対応なし**（AMI はトンネルの坑口だけ） | 内容のみ |
| `road_sign1`・`road_sign2` | 道路標識（iss は 31 種と #61 にある。`.ai` の中身は縮小画像で判別できず数えていない） | `ami_sign_*`（6 種＋横断歩道 2 種）。残りは **対応なし**（ADR 0008「道路標識: 数を絞る」） | 内容のみ |
| `util_bridge1` | 細い柱の列（橋に見せる補助の way の長さ違い） | `ami_stayed_*`（斜張橋に見せる飾り。#382）が近い | 内容のみ |
| `util_embankment` | 盛土（全・半・ゆがみ × 前後・段。法枠の格子つき） | `ami_embankment_*`・`ami_embankment_building*` | 内容のみ |
| `util_gently_curve`・`util_gently_point` | ゆるやかなカーブ・分岐（線路の斜めの長い曲線） | **対応なし**（#61 の一覧の「ゆるやかな分岐」は AMI なし。#88 は別の題で、この物を入れない決定の根拠ではない） | 内容のみ |
| `util_intersection` | 交差点の設計図（真上からの図。4 車線 × 4 車線、右折専用、スクランブルの横断歩道、矢印） | `ami_mark_junction4_*`・`lane4`（既に iss の同じ物を手本に作った。[marking.md](../../addons/ami/docs/objects/marking.md)） | 内容のみ（#187・#313 で確かめ済み） |
| `util_pier`・`util_pier3`・`util_pier4` | 橋脚（地上・高架・円柱・箱） | `ami_pier_*` | 内容のみ |
| `util_pole` | 電柱（版ごとに柱と電線） | `ami_sidewalk_pole_*`・`ami_wall_sidewalk_*_pole` | 内容のみ |
| `util_round_about` | ラウンドアバウトの路面表示（3×3。島・腕・角・T 字） | `ami_mark_roundabout` | **比べた**（3 章） |
| `util_round_about2` | 4×4 の輪の部品（隅の扇形と導流帯） | **対応なし**（4×4 は作らない。[marking.md](../../addons/ami/docs/objects/marking.md)） | 内容のみ |
| `util_sidewalk` | 歩道の舗装の模様 6 種（れんが・タイル・舗石ほか） | `ami_sidewalk_<asphalt\|brick\|tile>`（3 種） | 内容のみ |
| `util_step` | 段差（階段状の面。2 行 × 4 向き） | **対応なし**（盛土の段差。ADR 0008 の第 2 弾の物） | 内容のみ |
| `water`・`water_canal` | 水面と、運河の石の縁・閘門・分岐 | `ami_canal`・`ami_canal_scenic` | 内容のみ |
| `debug_describe` | 説明用の色の way（赤の矢印・十字・カーブ） | `ami_describe_<色>` | 内容のみ |
| `icon_way1`・`icon_way2`・`icon_way3`・`icon_bridge`・`icon_util1`・`icon_util2`・`icon_util_512` | アイコンとカーソルのシート（種類別の色つき） | AMI のアイコン（`check_icons.py` の対象） | 内容のみ |

表は 40 個すべて（`icon_*` の 7 つ、`util_pier3`・`util_pier4` など 1 行にまとめた物を含む）。「比べた」は 1 個（`util_round_about`）、残りの 39 個は「内容のみ」。リニア・モノレール・狭軌の `.ai` は iss に無い。

画像（`addons/ami/docs/441_iss_ai/`）: 全体の一覧を [1](../../addons/ami/docs/441_iss_ai/sheets_1_bridge_tunnel_yard.png)・[2](../../addons/ami/docs/441_iss_ai/sheets_2_sign_pier_step.png)・[3](../../addons/ami/docs/441_iss_ai/sheets_3_water_icon.png)・[4](../../addons/ami/docs/441_iss_ai/sheets_4_rail_wall_depot_crossing_embankment_pole.png)（暗い背景。各 `.ai` を縮小して並べた。見出しの名前が `.ai`）。ほかに [交差点](../../addons/ami/docs/441_iss_ai/intersection_dark.png)・ラウンドアバウト 2 つ（3 章）。40 個すべてがどれかの画像に写っている。縮小のため、`road_sign1`・`icon_util_512` の中身（標識の種類・アイコンの色）は画像から読めない。画像は iss（作者 128na、CC BY 4.0）の `.ai` を描き出した物で、形と数値の参考として載せる。

### 3. ラウンドアバウト（`util_round_about`・`util_round_about2`。#444 の材料）

画像: [全体](../../addons/ami/docs/441_iss_ai/round_about_dark.png)・[腕のタイル 5 倍](../../addons/ami/docs/441_iss_ai/round_about_arm_x5.png)・[4×4 の部品](../../addons/ami/docs/441_iss_ai/round_about2_dark.png)。AMI は [roundabout_temperate.png](../../addons/ami/docs/373_refine/roundabout_temperate.png) と [RA.png](../../addons/ami/docs/372_scenic/RA.png)（ともに今の見た目）。

`util_round_about` は 4×4 の枠（セル 256px）に、`round_about.dat` の image の並びで描いてある。行 0 = 中心の島、行 1 = 腕（`s w n e`）、行 2 = 角（`sw nw ne se`）、行 3 = T 字（`new nse sew nsw`）。島は灰の楕円で約 89×44px（等倍。径は約 1 タイル）、路面と白線は白。

| 見る所 | iss | AMI（今） | 差と直し方の案 |
|---|---|---|---|
| 腕のタイルの道路の縁 | 縁の線が、輪に近づくにつれ外へ S 字に広がる（フレア）。道路が輪へ曲線でつながって見える | 縁の線は道路と同じ幅の直線のまま輪の円にぶつかる | **直す**。#444 の「道路幅が同じで曲線でつながらない」の原因。腕の口の縁をフレアで輪の外縁へつなぐ |
| 腕の分離（導流帯） | 腕の中心線に、灰の待避島（横断歩道がまたぐ）を挟んで、斜線の導流帯が左右にある。外へ細く長く先細り、先は破線になる | 片側だけの小さな斜線の三角と横断歩道 | **直す**（形を寄せる）。島を中心線に置き、導流帯を両側に長くする |
| 横断歩道 | 待避島をまたいで両車線にある。輪側の縁は点線 | 一方の車線と三角の横に寄っている | 上と合わせて直す |
| 輪の外縁と腕の口 | 外縁の弧が腕の口でフレアの縁線へなめらかにつながる（T 字・腕の両方）。口の所は点線 | 外縁の円が腕の口で切れ、白線が腕の縁と離れて見える（ユーザーの「ゼブラゾーンと円形部分の間が離れている」） | **直す**。外縁の弧の端を、フレアした縁線の端と同じ点にそろえる |
| 角（輪の隅） | 矢印は破線の弧に沿う。角に三角（島の一部）が付く | 矢印は直線の短い矢印。角に島の一部は無い | 分からない（見た目の好み。#444 の範囲外） |
| 島 | 明るい灰の楕円 | 縁石の輪と芝の円（判断 130・#373） | **意図して違える**（判断 130） |
| 輪の幅 | 3×3 の輪。内外の白線の間は約 1 タイル未満 | ほぼ同じ（3×3） | 目測では差は小さい |

セルを並べた画像: [round_about_cells_iss_vs_ami.png](../../addons/ami/docs/441_iss_ai/round_about_cells_iss_vs_ami.png)（左が iss の `.ai`、右が `addons/ami/src/ami_mark_roundabout.png` の同じ向きのセル。上から腕 `s`・腕 `w`・角 `sw`・T 字 `new`（AMI のセルは 0.5・0.6・2.5・3.6、iss は 1,0・1,1・2,0・3,0）。iss は dat のオフセットが `-64,-96` なので、タイルの中心をそろえて切った。等倍の 1.5 倍）。

**構造の違い（上の画像で確かめた）**: iss の腕の絵は、線と導流帯が**タイルの菱形の外へはみ出す**（フレアの縁線も導流帯も隣のタイルへ延びる）。`.ai` には線と島だけがあり、路面の面は描かれていない（路面は下の道路の絵と見られる。推測）。AMI の腕のセルは**タイルの菱形の中だけ**（路面の暗い面ごと）で、導流帯は 1 タイルの中の小さな三角。AMI は菱形で切っているので、フレアを隣のタイルへ延ばせず、道路幅のまま輪の円にぶつかる。したがって #444 の直しは、(a) iss のように画像を菱形の外へはみ出させる（隣のタイルの下の絵の上に重なる。重なり順と、輪・腕の上に敷く別の道路の路面との折り合いを確かめる）か、(b) 1 タイルの中で縁線を内側へ寄せて曲線にする（フレアの量は小さくなる）かの選択になる。どちらにするかは、直す作業で決める。

要約: #444 の直しの核は、(1) 腕の口の縁線をフレアさせて輪の外縁へ滑らかにつなぐ、(2) 腕の分離を中心線の待避島＋両側の導流帯にする、の 2 つ。数値（フレアの開き・導流帯の長さ）は元データのパスの座標から取れる（読み方は [iss-ai-source.md](../reference/iss-ai-source.md) の 3 章）。

### 4. 見つけた iss の作り（AMI の作りに役立つ物）

- `.ai` のレイヤーは「アドオン用」（絵）、「配置作成用」（位置合わせの下書き。絵には出ない）の分け方。AMI の Blender の絵（`render.py`）とは作りが別で、そのまま取り入れる物は無い。
- `rail_bridge.ai` は、橋の配置標準（セル番号・オフセット `-64,-32`・ランプ・アプローチ・橋脚の並び）を絵に書き込んだ見本で、dat の image の並びを確かめる手がかりになる。
- `util_round_about.ai` のセルの並びは dat の image の並びと一致するので、AMI の `ami_mark_roundabout.dat` の image の割り当てを突き合わせる手がかりになる。ただし T 字の並びは iss が `new nse sew nsw`（行 3 の左から）、AMI の dat は `nse`=3.5・`new`=3.6・`nsw`=3.7・`sew`=3.8 で、セル番号の割り当てが違う（向きが合っていれば問題は無い。比べるときは向きの名前で引く）。

## 推測・未確認事項（5 章）

- 2 章の「内容のみ」の 39 個は、描かれている物と AMI の対応を確かめただけで、寸法（幅・高さ・間隔・角の形）・色の差は比べていない。理由（確かめたもの）: AMI も iss も 256px セルで、way の dat のセル番号とオフセット（`-64,-32`）は同じ並びなので、セルの対応は取れる（`ami_rail_slab.dat` と iss の `track_slab.dat` で確認）。ただし `.ai` は 1 枚の完成品ではなく層（`rail.ai` はレールとまくらぎだけ）や設計用の図（`util_intersection`）で、AMI の完成した絵と同じ見た目に重ならない。ラウンドアバウトのように路面表示だけを描いた `.ai` は重ねられる（`round_about.dat` のオフセットは `-64,-96` で way と違う。セルの中のタイルの中心は y = 192）。層を重ねた完成品は iss の `release/pak128/` の pak にあり、物ごとに突き合わせるのが次の段（案 B）。
- ゆるやかな分岐（`util_gently_*`）・地下の道路（`road_under`）・段差（`util_step`）・標識の残り・4×4 の輪が AMI に無いのは、#61 の一覧と [marking.md](../../addons/ami/docs/objects/marking.md)・ADR 0008（標識は「数を絞る」）で確かめた範囲。入れない理由を個別に決めた記録は、`util_gently_*`・`road_under`・`util_step` では見つけていない（未確認）。標識の数（iss 31 種、AMI 8 種）は #61 と README の数字で、`.ai` の中身は数えていない。
- `rail_tunnel2` の「水路つきと細い版」、`util_bridge1` と `ami_stayed_*` の対応、車庫の内部の絵、`road_under` の中身は、一覧の画像を見た印象で、dat や iss の dat と突き合わせていない（推測）。
- **PDF にはレイヤーの一部の中身しか入っていない可能性がある**。`util_round_about` で、PDF のパスは 1563 本で全部が `アドオン用` のレイヤー、Illustrator ではパスが 2547 本（前の作業の値）。`set_layer` でレイヤーを切り替えても（暗い背景で比べても）描き出された絵は 5 通りとも同じ（画素が一致）で、隠しレイヤー（`配置作成用`・`レイヤー 23`）の分は PDF に出ていない。隠しレイヤーの中身を見るときは Illustrator が要る。
- `rail.ai` は、レールとまくらぎの層だけを描いた物（道床・砂利・ノイズは別の層で、`definitions.json` が重ねて 1 枚にする。[refs-index.md](../../docs/reference/refs-index.md) の 3 章）。AMI の完成した絵（道床つき）とは、同じセル番号に重ねても比べられない。レールの位置は、完成した iss の pak の絵を `tools/blender/ref_measure.py` で測る（#56 などで済み）。
- 色の意味（`util_round_about` の青など）は、`rail_bridge` では青が床の色に見えるなど、`.ai` ごとに違う。位置合わせの印と決めつけない。

## 結果どうしたか

- 読み方を [iss-ai-source.md](../reference/iss-ai-source.md) と [`tools/iss_ai_render.py`](../../tools/iss_ai_render.py) にまとめた。
- 絵・dat は変えていない。
- 起票の案は次のとおり（起票は進捗管理がユーザーに聞いてから。この記録からは起票していない）。

### 起票の案

| 案 | 題 | 直す見える要素 | 受け入れ条件 | `check:user` | 256 への影響 |
|---|---|---|---|---|---|
| A（#444 に統合） | ラウンドアバウトの腕の口をフレアで輪へつなぐ | 腕の縁線の S 字のフレア、外縁の弧との接続、腕の分離（待避島＋両側の導流帯）、横断歩道の位置 | 3 章の差を直す。ゼブラゾーンと円の間に隙間が無い。4 種の道路・温暖と降雪・128 と 256 の前後の画像 | あり（見た目） | あり（`src256` の同じ dat。絵は 256 で描き直し） |
| B | iss の完成品と寸法・色を物ごとに比べる（群ごとに PR を分ける。判断 142） | 群 1: 線路（`rail`・`rail_wall`・`rail_catenary`・`rail_pier`・`util_pier*`）。群 2: 橋・トンネル・踏切（`rail_bridge`・`bridge`・`rail_tunnel*`・`road_tunnel`・`crossing*`）。群 3: 景観（`util_embankment`・`util_sidewalk`・`util_pole`・`road_sign*`・`util_step`・`water*`）。群 4: 建物と道具（`depot`・`rail_yard`・`rail_turn_table`・`debug_describe`・`util_intersection`） | 各群で、iss の dat のセル番号とオフセットで iss の完成品（`../refs/iss/release/pak128/` の pak の絵、または層を重ねた物）と AMI のセルを同じ倍率で並べた画像を `docs/` に置き、差を「直す（理由）／意図して違える（判断・ADR の番号）／分からない」に分けた記録がある。絵は変えない | なし（調べだけ） | なし |
| C | 範囲外の物を入れるかを決める | 標識の残り・段差・ゆるやかな分岐・地下の道路・4×4 の輪 | ユーザーの判断を ADR に残す | なし | 入れるなら新しい物の数だけ |
