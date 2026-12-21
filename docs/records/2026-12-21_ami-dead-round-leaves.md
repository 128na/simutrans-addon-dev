# 作業: 精細化のラウンドの、鍵を持たない系統のモジュールを 1 つにまとめた（#1076）

（2026-12-21）

## 目的 / 発端

2026-12-21 のコードの見直し（範囲 fe6cc324..ca112775。項目 C4・C5）で、`addons/ami/blender/refine/round_<系統>.py` のうち 17 本が中身の無いモジュール（`ROUND_SETTINGS = {"0null": {}}` と、`assert` だけの `apply`）になっていた。ラウンドを本番に入れた後、鍵と `apply` の中身を外した（#351 の決まり）残りで、何も描き分けない。ほかに 4 本（`rail_slab`・`road4`・`wave3`・`marking`）は、選ばれなかった案の口だけが残っていた。ユーザーの決定で v1.4 の前に片付ける（#1076）。配る絵・dat・動きは変えない。

## したこと

- 21 本を外し、共有の `addons/ami/blender/refine/round_null.py`（鍵を持たない `apply`）にまとめた。`round.py` の `FAMILIES` の 21 系統の `module` を `round_null` にした。足場の確かめの鍵 `0null` は `leaves.py` の `settings` が自動で作るので、どの系統でも今までどおり描ける。路面軌道（`tram`）だけは手で書いた `0check`（設定なし）を持っていたが、`0null` と同じ中身なので持ち越さない
- 外す前のファイルは main の `ca112775` にある（`git show ca112775:addons/ami/blender/refine/round_<系統>.py`）
- 各ファイルの冒頭の注記（本番に入れた物、記録、外す前のコミット、葉を足すときの注意）には、記録に無い経緯（本番に入れた後の直し、外す前のコミットの件名）と、次のラウンドで要る注意が入っていた。この記録の末尾に、そのまま写した
- 系統の次のラウンドを回すときは、今の本番を土台にした `round_<系統>.py` を足し、`FAMILIES` の `module` を書き換える（`round_null.py` の冒頭とスキル `refine-rounds`）
- 残した物: `round_platform.py`（旅客ホームの本番の描き方 `PRODUCTION_DETAIL` を重ねる `apply` を持つ）、`round_monorail_straddle.py`（記録が参照する）

## ほかの片付け（同じ #1076 の 3 コミット）

`round_<系統>.py` の整理のほかに、呼び元の無い物と選ばれなかった案の鍵を外した。外した物の案の中身と理由は、次の既存の記録にある。

| コミット | 外した物 | 案の中身と理由の置き場 |
|---|---|---|
| 6642e57d | `tools/blender/sheetlib/rail_platform.py` の 12 の鍵（`slab_foot`・`ramp_rgb`・`ramp_band`・`joints`・`cracks`・`patch`・`snow_berm`・`line_dash`・`line2`・`snow_line_dash`・`line_u`・`slab_rgb`）。本番が使うのは `PRODUCTION_DETAIL` の 4 つ（`deck_mat`・`face_joints`・`ramp_ribs`・`snow_mat`）だけ | `docs/records/2026-12-21_ami-platform-refine-round1.md` の表（12 個とも載っている） |
| 11ffff99 | `catenary_parts.py` の `tram_pole_round`・`tram_pole_base`、`tram_cat_fills` の引数 `pole`・`arm`、定数 `TRAM_CAT_FILLS` | `docs/records/2026-12-20_ami-depot-refine-round1.md`（`tram_pole_round`・`tram_pole_base` の値） |
| 84781c49 | 読まれない引数 4 つ（`sheetlib.py` の `select_walls` の `wall_names`、`assemble.py` の `_part_objects` の `paths`、`marking_turn.py` の `_stripes` の `outline`、`vegetation.py` の `hedge_parts` の `scale`） | 案ではなく、使われていない口 |

確かめ方: 名前ごとに、AMI の作業ツリーで `git grep -w <名前>`（`docs/records` を除く）をかけ、pak256 は `E:\addon_dev\pak256` で `git fetch` した後に `git grep <名前> origin/main` をかけた。どれも呼び元・読む所が無かった。位置引数で渡してずれる呼び元も無い。128 の 10 対象（`ami_rail_platform`・`ami_tram_catenary`・`ami_rail_ballast`・`ami_wall_rail_back_catenary`・`ami_road_local`・`ami_mark_junction4_c`・分離帯 2・生け垣 2）を描き直し、PNG と dat が HEAD とバイト単位で同じことを確かめた。全 23 系統で `0null` を 1 対象ずつ描き、`src/` との差がアイコンとカーソルのセルだけであることも確かめた。

残した物: `refine/calib.py`（`ingame/calib_capture.sh`・`calib.nut`・`calib_tram.nut` が出力を使う）、`tram_cat_fills`・`tram_arm_brace`（`render.py` が使う）。

## 選ばれなかった案の口だけの 4 本: 案の中身と理由の置き場

外す前に、案の中身と落とした理由が記録か `docs/reference/refine-picks.md` にあるかを確かめた。選んだ組が本番に入っていない物（ユーザーが選んだのに入れていない物）は無かった。

| 系統 | 外した鍵 | ユーザーの決定 | 案の中身と理由の置き場 |
|---|---|---|---|
| `rail_slab` | ラウンド 1〜4 の鍵（`1rail`〜`1snow2`・`1a`〜`1d`・`1`、`2joint`〜`2c`・`2`、`3nostud`・`3nofast`・`3head`・`3`、`4wearc`・`4rust`・`4joint`）と、観点 × 案の形の見本（`ROUND = "5"` の `LEAVES`。`joint`・`skin`。値は 2joint・2jointl・2slab・1snow の写し） | スラブ軌道はラウンド 0（本番のまま）と決まった（[2026-11-20_ami-road-refine-production.md](2026-11-20_ami-road-refine-production.md)） | [ラウンド 1](2026-11-20_ami-slab-refine-round1.md)・[2](2026-11-20_ami-slab-refine-round2.md)・[3](2026-11-20_ami-slab-refine-round3.md)・[4](2026-11-20_ami-slab-refine-round4.md)、`refine-picks.md` の「スラブ軌道（高速線）」 |
| `road4` | `1sh`・`1sh2`・`1sh3`・`1sh4`・`1ch`・`1ch2`・`1ch3`（と、それを描く `_shoulder_part`。外す部品の名前 `shoulder` は本番に無かった。見直しの C3） | `1sh4` を本番に入れた後、ユーザーが不採用にして取り消した（「見ただけでは意匠が分からなかったのでなしにする」） | [第 4 弾ラウンド 1](2026-11-25_ami-wave4-refine-round1.md)、`refine-picks.md` の「幹線道路・一般道路の路肩（#256）」。`1sh2` だけはどちらにも無い（下に書き足した） |
| `wave3` | `1chip`・`1chip2` | 入れていない。#873 で、太い線・矢印・縞だけに欠けを入れる形（`marking` の観点 3）に変わった | [第 3 弾ラウンド 1](2026-11-23_ami-wave3-refine-round1.md)、`refine-picks.md` の「路面表示（ami_mark_*）」 |
| `marking` | 観点 2・5・6・8・10 の案（`2_cross_wide`・`_real`、`5_skin_grain`・`_patch`、`6_zebra_wide`・`_steep`・`_gap`、`8_closed_bold`・`_cover`、`10_snow_packed`・`_wet`・`_patchy`・`_buried`）と、それを描く `apply`・`_world`・`_skin_material`・`_patch_material`・`_snow_material` など | どの観点も「変えない」 | [ラウンド 1](2026-12-19_ami-marking-refine-round1.md)の案の表と「選んだ組」、`refine-picks.md` の「路面表示（ami_mark_*）」 |

書き足し（`road4` の `1sh2`）: 路肩の砂ぼこりの帯を、白線の外 0.1〜0.9 に狭めた案（色は `1sh` と同じ暗い側 (0.05, 0.047, 0.040)・明るい側 (0.11, 0.100, 0.085)、Scale 40）。`1sh` の次に書かれた鍵で、評価の言葉は記録に残っていない。コードの注記では、続く `1sh3`（0.15〜0.8）は `1sh` の「帯が一様で縁石のように見え、分岐の口で四角く切れる」を受けて、帯を細くし色の差を小さくした案。

## 外したモジュールの冒頭の注記（写し）

`ca112775` の各ファイルの docstring を、そのまま写した（行数はファイル全体）。中のパスと行番号は、そのときの物。

### round_airport.py（系統 `airport`、35 行）

```text
精細化のラウンド（#934）の、空港の描き分け。blender/refine/round.py が AMI_FAMILY=airport のときに読む。

対象（round.py の FAMILIES の airport）: 空港の 14 個（誘導路・誘導路の路肩 4・滑走路・滑走路の路肩 4・エプロン 2・過走帯・進入灯）。
土台は今の本番（render.py と tools/blender/sheetlib/airport.py）。

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の関数・値・色を差し替える。
描くプロセスは対象ごとに別（render_parallel.py）で、この系統の対象は空港の 14 個だけなので、ここで差し替えても、ほかの物の絵は変わらない。

ラウンド 1（2026-12-19）でユーザーが選んだ組（「おすすめの組」: A2=wide・A3=oil・A4=dark・A5=bold・A6=dash・A10=blend。
rub・both・rubend、num、A4 の soft・yellow、A5outline、A10 の mark・dark、A2 の big・tone は入れない）を本番に入れた
（sheetlib/airport.py の JOINT_W・油の染み〔_stain_spots・_stain_at〕・縁線〔EDGE_W〕・LINE・DASH_HW・DASH・雪のぼかし〔SLUSH_W〕と、
それらを色の関数に被せる _finish。render.py は変えていない）。組の版で十字の升、本番の後のゲームの撮影で直線・T 字の升からも染みを外した（同じ染みが格子や列に並んで見えた。染みは行き止まり・単独・カーブの升だけ）。
ラウンド 1 の鍵（0copy・A2wide〜A10dark と "1"）と apply の中身は、今の本番に重ねると二重にかかるので外した（#351 と同じ）。
試した案と選んだ組の評価は docs/records/2026-12-19_ami-airport-refine-round1.md、外す前の案の設定と apply は
件名 "ami: add airport and tollgate refine round 1 cases and panels (#934)" のコミットのこのファイルにある（git log --grep で探す。rebase でハッシュが変わるため）。
組の鍵 "1" と、組の版で直した所（apply の包みの既定の引数の縛り、十字の升の染み）はそのコミットに無い。本番の値は sheetlib/airport.py が正。

葉を足すときの注意（2026-12-19、ラウンド 1 の準備と組の版）:
- モジュールは sys.modules["sheetlib.airport"] から引く（docs/reference/way-addon.md の 8.2.4）。airport_sheet は KINDS・_build・_finish・各色の関数・
  LINE などの定数を、描くときにモジュールの名前で引くので、モジュールの名前を書き換えれば効く
- 過走帯の色の関数は AIRPORT_BUILDINGS["overrun"]["colour"] に関数そのものが入っているので、overrun_colour を書き換えても効かない
- 色ごとに 1 つの板（mesh）で、まだらの材質は板ごとの座標なので、板の外接箱が変わると色の粒が全体でずれる。土台との差の画素を数えるときは注意（差>12 で数える）
- 色の格子は 1 升 200 分割（0.005 升 ≒ 縦 0.32px）。幅は格子の数で効く
- 新しい色の名前は _RGB[False]・_RGB[True]・_GRAIN の 3 か所に足す（雪の色が無いと雪の行で止まる）
- KINDS を包む関数をループの中で作るときは、ループの変数（mode・幅など）を既定の引数で縛る（後の観点の同じ名前に書き換わる。組の版で、
  縁線が黄色の線になった）
```

### round_airport_large.py（系統 `airport_large`、28 行）

```text
精細化のラウンド（#1057）の、大型の駐機場と 3×3 の格納庫の描き分け。blender/refine/round.py が AMI_FAMILY=airport_large のときに読む。
round_airport.py と同じ形（ROUND_SETTINGS と apply）。

対象（round.py の FAMILIES の airport_large）: 大型の駐機場 ami_air_stop_large、3×3 の格納庫の建物 ami_hangar_3x3、口の升の車庫
ami_hangar_3x3_bay。土台は今の本番（render.py と tools/blender/sheetlib/airport.py の airport_stand_sheet・airport_hangar_sheet・
airport_hangar_bay_sheet）。

ラウンド 1（2026-12-21、ユーザーが選んだ組 wall=1・edge=1・roof=0・equip=2・door=1・grime=0・gate=1。「おすすめの組」から、
屋根の肌〔roof〕と汚れ〔grime〕を「両方外して入れる」）を本番に入れた: 格納庫の外の面の縦の継ぎ目と足元の巾木、棟の天窓の帯と換気塔 1 本、
口の枠、駐機場のゲートの両脇の窓と搭乗橋の蛇腹（sheetlib/airport.py の HANGAR_SEAMS・HANGAR_PLINTH_M・HANGAR_ROOF_BOXES・
HANGAR_DOOR_FRAME・BRIDGE_BELLOWS と _hangar_trim_parts。render.py は変えていない）。
本番に入れるときに、雪の絵の天窓（口が東・西で帯が屋根の雪に埋もれ、端の点だけが残った）と換気塔（上面が屋根の雪に溶けて凹んで見えた）を直した。
本番で描いたシートは、roof=0・grime=0 の組をラウンドの口で描いた版（この直しの前）のシートと、雪の手前の絵の天窓・換気塔のセルとアイコン・カーソルのセルを除いて画素まで同じだった。
ラウンド 1 の鍵（観点 × 案の LEAVES と apply の中身）と sheetlib の look の口は、今の本番に重ねると二重にかかるので外した（#351 と同じ）。
試した案と選んだ組の評価は docs/records/2026-12-21_ami-airport-large-refine-round1.md、外す前の LEAVES と apply は、件名
"ami: add the airport_large refine family and draw round 1 cases for the hangar and stand (#1057)" のコミット（d81645e3）のこのファイルと
sheetlib/airport.py にある（git log --grep で探す。rebase でハッシュが変わるため）。

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の設定に cfg を重ねる。
```

### round_canal_crossing.py（系統 `canal_crossing`、40 行）

```text
精細化のラウンド（#1067）の、水路の踏切（跳ね橋）の描き分け。blender/refine/round.py が AMI_FAMILY=canal_crossing のときに読む。

対象（round.py の FAMILIES の canal_crossing）: 水路の踏切のシート 4 枚（ami_crossing_canal_rail〔線路 4 種で共通〕・_road_local・
_road_general・_road_expressway）。土台は今の本番（render.py の SHEETS が呼ぶ tools/blender/sheetlib/canal_crossing.py の
canal_crossing_sheet）。奥の絵の下地の運河と、床の路面の道路のセルは src/ から写す（変えない）。

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の関数・値を差し替える。
描くプロセスは対象ごとに別（render_parallel.py）で、この系統の対象は水路の踏切のシートだけなので、ここで差し替えても、ほかの物の絵は変わらない。

ラウンド 1（2026-12-21）でユーザーが選んだ組 A1=a,A2=a,A3=a,A4=c,A5=a から、線路の欄干（A3 a）とまくらぎ（A5 a）を外して本番に入れた
（ユーザー「線路の欄干とまくらぎは今のまま」）。道路 3 種は A1 a（起こした奥の桁の裏の格子）・A2 a（起こした桁の表の白線）・A3 a（欄干を
鋼の灰に）・A4 c（桁の青灰を暗く）、線路は A1 a・A4 c だけ。canal_crossing.py の canal_crossing_sheet の引数 under_grid・face_lines・
railing_rgb・girder_rgb（_leaf の同じ口と _road_marks、UNDER_GRID・UNDER_GRID_INSET・FACE_LINE_RGB）と、render.py の
CANAL_CROSSING_RAILING_RGB・CANAL_CROSSING_GIRDER_RGB。sheetlib の既定は今までの絵のまま。使わなかった案（A1 b・c、A2 b・c、A3 b・c、
A4 a・b、A5、線路の A3）の口は本番に入れていない。
ラウンド 1 の鍵（LEAVES の 5 観点の案）と apply の中身（_leaf・_railings・_M_*・GIRDER_D・CANAL_CROSSING_DIRS の差し替え、白線を読む _marks）は、
今の本番に重ねると二重にかかるので外した（#351 と同じ）。案を並べる道具 canal_monorail_compare.py も LEAVES を読むので一緒に外した
（モノレールの案の比べ画像も作っていたが、モノレールの B1・B3 は本番に入れていない。round_monorail_straddle.py の冒頭）。
試した案と選んだ組の評価は docs/records/2026-12-21_ami-canal-crossing-monorail-refine-round1.md、外す前の LEAVES・apply・
canal_monorail_compare.py はコミット 5126acfe（件名 "ami: record the picked canal crossing refine round 1 set with in-game shots (#1067)"。
このリポジトリは squash マージなので、マージ後は main にこのコミットが無い。この作業の PR のブランチ（git fetch origin refs/pull/<PR 番号>/head。
PR の本文にコミットを書いてある）から探す）にある。

葉を足すときの注意（ラウンド 1 で分かったこと）:
- モジュールは sys.modules["sheetlib.canal_crossing"] から引く（docs/reference/way-addon.md の 8.2.4）。canal_crossing_sheet は _leaf・
  _railings・_M_*・GIRDER_D を描くときにモジュールの名前で引くので、モジュールの名前を書き換えれば効く。render.py の SHEETS は
  R.canal_crossing_sheet で呼ぶので、関数ごと包むときは R の名前も替える
- 起こした桁の裏が見えるのは奥の側の桁だけ。手前の側の桁の裏に物を足すと、起こした根元で 1px が外形の外へ出た。裏の物は桁の両端から少し
  内へ止める（縦桁 0.2。外した案 b の板は 0.15）
- GIRDER_D は閉じた絵で桁を起こす軸の高さにも効く（形を変える案になる）
- 線路の床のまくらぎ（_M_SLEEPER）は deck_track の DECK_LOOK を import 時に写した組で、転車台・遷車台と共有しない
```

### round_crossing.py（系統 `crossing`、32 行）

```text
精細化のラウンド（#915）の、踏切の描き分け。blender/refine/round.py が AMI_FAMILY=crossing のときに読む。

対象（round.py の FAMILIES の crossing）: 線路 × 道路の踏切（ami_crossing_road_<道路 4>）、狭軌 × 道路（ami_crossing_narrow_road_<道路 4>）、
狭軌 × 線路（ami_crossing_narrow_rail）。
土台は今の本番（render.py の踏切の SHEETS と tools/blender/sheetlib/crossing.py）。踏切は道路のシートを src/ から写す（下地は変えない）。

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の設定に cfg を重ねる。
描くプロセスは対象ごとに別（render_parallel.py）で、この系統の対象は踏切だけなので、ここで差し替えても、ほかの物の絵は変わらない。

ラウンド 1（2026-12-19）でユーザーが選んだ組（「１変えない ２変えない ３groove ４変えない ５変えない ６big ９変えない 10clear」）を
本番に入れた（sheetlib/crossing.py の crossing_sheet の flange_w・lamp・snow_clear、render.py の CROSSING_FLANGE_W・CROSSING_LAMP・
CROSSING_SNOW_CLEAR）。sheetlib の既定は今までの絵のまま。10clear は、路肩の薄い雪の板の下に暗い側面が見えた欠点を、
踏板を線路に沿って 3 本（路肩の雪・車道のゴム・路肩の雪）に分ける形（snow_clear）に直して入れた。
ラウンド 1 の鍵（1grain〜10clear と "1"）と apply の中身は、今の本番に重ねると二重にかかるので外した（#351 と同じ）。
試した案と選んだ組の評価は docs/records/2026-12-19_ami-crossing-refine-round1.md、外す前の設定と apply は
件名 "ami: add the picked crossing round 1 set as key 1 (#915)" のコミットのこのファイルにある（git log --grep で探す。rebase でハッシュが変わるため）。

葉を足すときの注意（ラウンド 1 で分かったこと）:
- モジュールは sys.modules["sheetlib.crossing"]・["sheetlib.core"] から引く（docs/reference/way-addon.md の 8.2.4）
- 遮断機・警報機の寸法の定数（ARM_STRIPE・SIGN_L など）は _assembly が描くときに引くので、定数を書き換えれば効く。
  赤い灯の大きさと背板は、AMI は crossing_sheet の lamp で渡しているので、定数（LAMP_SIZE など）を書き換えても効かない
- 踏板の上に板を重ねるときは、踏板の上面より 0.006 上に置き、レールの頭と溝の所を抜く（0.001 では踏板と奥行きを取り合って途切れた）
- 鍵は <観点番号><短い名前>（round.py の pak 側が [0-9A-Za-z]+ だけを受ける）
```

### round_depot.py（系統 `depot`、30 行）

```text
精細化のラウンド（#998）の、車庫・操車場・路面軌道の架線・石畳の路面軌道の描き分け。blender/refine/round.py が AMI_FAMILY=depot のときに読む。
round_tunnelwall.py と同じ形（ROUND_SETTINGS と apply）。

対象（round.py の FAMILIES の depot）: 車庫 6 物（ami_<rail|tram|road|monorail|maglev|narrow>_depot。配らない船の車庫は描かない）、
操車場 ami_rail_yard、路面軌道の架線 ami_tram_catenary、石畳の路面軌道 ami_tram_stone。土台は今の本番（render.py の DEPOT_LOOK・
YARD_LOOK・TRAM_CAT_BRACE・_TRAM_STONE_BED と、tools/blender/sheetlib の depot.py・yard.py・catenary_parts.py）。

ラウンド 1（2026-12-20）でユーザーが選んだ組（「全部おすすめで」: roof=1 防水シートの継ぎ目、equip=1 越屋根、window=1 縦長の高窓、
door=2 枠を太く暗く、bar=1 柵の棒を太く、deck=1 歩み板の縁の暗い桁、pole=1 腕の斜めの吊り材、stone=2 敷石を大きく）を本番に入れた。
本番で描いたシートは、組んだ版のシートとアイコン・カーソルのセルを除いて画素まで同じだった。
その後、ゲームで見えた欠点を 3 つ直した（リニアの車庫は側壁の窓なし、雪の屋根の吹きだまり、雪の操車場の桁と下の棒の色。記録の「欠点直し」）。
ラウンド 1 の鍵（観点 × 案の LEAVES と apply の中身）は、今の本番に重ねると二重にかかるので外した（#351 と同じ）。試した案・選んだ組の
評価は docs/records/2026-12-20_ami-depot-refine-round1.md、外す前の LEAVES と apply は、件名
"ami: add the depot refine family and draw round 1 cases (#998)" のコミットのこのファイルにある（git log --grep で探す。
rebase でハッシュが変わるため）。

屋上の設備の決まり（check_depot.py と docs/objects/depot.md）: 絵は箱 1 段の六角形の中、奥の絵の上端は y32 より下。笠木の上面が
ちょうど 2 段（BOX_H）で、その上に高架や箱積みの物が載るので、屋上の物の上端は BOX_H より下に収める。壁から出す物（枠・窓の枠）も、
壁の面からタイルの端までの 0.1（depot.py の OUTSET）より外へ出さない。

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の設定に cfg を重ねる。
```

### round_embankment.py（系統 `embankment`、35 行）

```text
精細化のラウンド（#939）の、盛土（法面）の描き分け。blender/refine/round.py が AMI_FAMILY=embankment のときに読む。
round_tunnelwall.py と同じ形（ROUND_SETTINGS と apply）。

対象（round.py の FAMILIES の embankment）: 盛土の way（ami_embankment_front・back と _closed・_pyramid）と盛土の建物
（ami_embankment_building・_corner）。どれも render.py の _emb_skin の材質（sheetlib の lattice_concrete_material）を使うので、
材質を変える案は建物にも同じにかかる。土台は今の本番（render.py の EMBANKMENT_LATTICE・EMBANKMENT_RIB・EMBANKMENT_WEATHER・
EMBANKMENT_GRAIN・EMBANKMENT_JOINT・EMBANKMENT_DIAG_PERIOD・_emb_skin）。

ラウンド 1（2026-12-20）でユーザーが選んだ組（「2 grain / それ以外はお勧めでOK」: 1_slim リブを細く・面取りを強く、2_grain 升の面に細かい粒、
4_joint 縦の面に縦目地、5_band 天端の明るい帯、9_thin 雪のリブを細く濃く。10 建物とのそろえは同じ材質なので自動）を本番に入れた
（render.py の EMBANKMENT_LATTICE・EMBANKMENT_RIB・EMBANKMENT_GRAIN・EMBANKMENT_JOINT と _emb_mat、core の lattice_concrete_material の
引数 face_grain・side_joint。既定は掛けないので、ほかの物の絵は変わらない）。組んだときに粒の Bump を 0.10 → 0.055 にした（1_slim が陰影を 1.8 倍に
するため。記録）。本番で描いたシートは、選んだ組の版（鍵 "1"）のシートとアイコン・カーソルのセルを除いて画素まで同じだった。
5_band（core の引数 cap）は、ゲームで段に重ねた盛土の段の境と内の角に明るい線が出たので、本番から外した（2026-12-20、ユーザー「帯を外してマージ」）。
ラウンド 1 の鍵（案の 1_n3〜9_white、足場の確かめの 0same、選んだ組の "1"）と apply の中身（材質の節点の木に案の葉を足す _post）は、今の本番に重ねると
二重にかかるので外した（#351 と同じ）。試した案・選んだ組の評価・本番に入れた確かめは docs/records/2026-12-20_ami-embankment-refine-round1.md、
外す前の設定と apply は、件名 "ami: add the embankment refine family and draw round 1 cases for six viewpoints (#939)" のコミットのこのファイル
にある（git log --grep で探す。rebase でハッシュが変わるため）。選んだ組の鍵 "1"（案の差分を重ねる _combine と粒の Bump の割り戻し）は、
本番に入れる作業の中で足して外したのでコミットに無い。形は記録に書いた。

葉を足すときの注意（ラウンド 1 で分かったこと）:
- 材質の後から足す葉は、lattice_concrete_material の色の出口（汚しの後）と Bump の高さの入口に割り込む。Bump の強さ（EMBANKMENT_LATTICE の bump）は
  リブの陰影と一緒に、高さに足した葉（粒・目地）の陰影も強める。陰影を変える案と高さを足す案を組むときは、足す量を割り戻す
- 1 タイルの升が奇数の案は、core の offset で枠を period/2 ずらす（タイルの辺にリブを置く）。斜めの升は TILE/√2 を偶数で割る（core の assert）

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の設定に cfg を重ねる。
```

### round_rail_variants.py（系統 `rail_variants`、31 行）

```text
精細化のラウンド（#922）の、在来線の種類違い（弾性まくらぎ直結軌道・ラダー・木まくらぎ・FFU）の描き分け。
blender/refine/round.py が AMI_FAMILY=rail_variants のときに読む。

対象（round.py の FAMILIES の rail_variants）: 直結・ラダーの全部の版（通常・基盤・高架・橋・トンネル）、木まくらぎの全部の版、FFU と FFU のトンネル。
旧描画位置（_old）は描かない。土台は今の本番（render.py の「弾性まくらぎ直結軌道」「ラダー」「木まくらぎ」「FFU」の節と、tools/blender/sheetlib）。

ラウンド 1（2026-12-19）でユーザーが選んだ組（「おすすめの組」: 2a のり面を暗く・3b 直結の道床を暗く・4a ラダーの梁の間を暗く・6b 木まくらぎに赤み・
9b FFU のまくらぎを濃く。1・7・8 は変えない。2a は直結・ラダーの基盤・高架・橋にも「そろえる」）を本番に入れた（render.py の CONC_SLOPE_DARK・
CONC_DIRECT_DARK・_CONC_TOP_SECTION・_conc_slope_shape・_CONC_BED_FILLS・_edge_beds の conc_slope、LADDER_BEAM・LADDER_GAP_RGB、
WOOD_SLEEPER_RGB、FFU_SLEEPER_RGB）。共有の sheetlib は変えていない。
ラウンド 1 の鍵（案の bedskin_a〜ffurgb_b と選んだ組の "1"）と apply の中身は、今の本番に重ねると二重にかかるので外した（#351 と同じ）。
試した案・選んだ組の評価・本番に入れた確かめは docs/records/2026-12-19_ami-rail-variants-refine-round1.md、外す前の設定と apply は
件名 "ami: add the picked rail_variants round 1 set as key 1 and draw the concrete and ladder structures too (#922)" のコミットの
このファイルにある（git log --grep で探す。rebase でハッシュが変わるため）。

葉を足すときの注意（ラウンド 1 で分かったこと）:
- 描き分けは import のときの写し（基盤・高架・橋の版は way の版の浅い写し、ラダー・FFU の skin は直結の skin を元にした辞書）。中身を書き換えず、
  対象の描き分けごとに skin・snow_skin・replace・parts・diag_replace を写してから入れ直す
- 線路に bed の基準面の部品を足すときは、描き分けの bed_fills にも名前を入れる（分岐の絵では bed_fills の名前の部品だけが走行面の経路で作られる）
- 新しい部品は雪の絵の材質（snow_skin）にも足す。ラダーの分岐の斜めの側（diag_replace）は在来線のまくらぎ

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の設定に cfg を重ねる。
```

### round_road.py（系統 `road`、24 行）

```text
精細化のラウンド（#56）の、道路一式（基盤・高架・橋・トンネル・道路の壁・道路用の橋脚・歩道）の描き分け。blender/refine/round.py が AMI_FAMILY=road のときに読む。

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、render.py の設定（R.ROAD_PROFILES など）に cfg を重ねる。土台は今の render.py。
共有の tools/blender/sheetlib の値をモジュールごと書き換えない（ほかの系統の絵が変わる）。要るときは、描き分けの辞書の中で差し替える。

ラウンド 3（2026-11-20）を本番（render.py の「道路一式の質感」と、sheetlib の asphalt_skin の ramp・wear_t、road_sheet・tunnel_sheet・
pier_sheet の mat_skin、road_sheet の snow_skin、sidewalk_sheet の paving・snow）に入れた。ラウンド 1〜4 の鍵と apply は、入れる前の本番に
重ねる作りで、今の本番に重ねると本番とラウンドの設定が混ざる（今の本番を土台にした比べにならない）ので、#351 で外した。
ラウンド 4（路面を 5.5 倍に明るくする案）は本番に入れなかった（docs/objects/road.md の「道路の作り」。絵の pak は削除した。34189c81 の rounds/ami_road_round4.pak）。
試した葉と決めた値は docs/records/2026-11-20_ami-road-refine-round<n>.md、外す前の設定と apply は a15b576 のこのファイルにある。
第 4 弾の物は、今の本番を土台にした系統 road4（blender/refine/round_road4.py）で回した。

次のラウンドを回すときは、今の本番を土台にした鍵と apply を足す。道路の描き分け（sheetlib の road_sheet）は、プロファイルの辞書から材質（skin）しか
差し替えられない（部品の形を差し替える口が無い）。形を変える試しは、この系統を描くプロセスの中でだけ sheetlib.sheetlib の ROAD_PARTS を
差し替える（render_parallel は対象ごとに別のプロセス）。本番に入れるときは、road_sheet に部品の差し替えの口を足して置き換える。
```

### round_roadside.py（系統 `roadside`、35 行）

```text
精細化のラウンド（#875）の、道路まわりの物の描き分け。blender/refine/round.py が AMI_FAMILY=roadside のときに読む。

対象（round.py の FAMILIES の roadside）: 中央分離帯・植栽の壁（ami_wall_road_<front|center|back>_<divider|planter>）、道路の電柱
（ami_road_pole_<back|front>）、板のある道路標識（ami_sign_<min_50|one_way|speed_40|speed_60|speed_80|stop>）。
土台は今の本番（render.py と tools/blender/sheetlib の road_parts.py・vegetation.py・sidewalk.py・roadpole.py・roadsign3d.py）。

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の設定に cfg を重ねる。
描くプロセスは対象ごとに別（render_parallel.py）で、この系統の対象は上の物だけなので、ここで差し替えても、ほかの物（道路の壁・歩道の電柱・
信号機・横断歩道の標識など）の絵は変わらない。

ラウンド 1（2026-12-19）でユーザーが選んだ組（「おすすめの組」: 2coping・4rows3・6thin・8glyph。1・7 は変えない、12 と分離帯の側壁の肌は見送り）を
本番に入れた（road_parts.py の median_cap_parts・planter_parts、vegetation.py の planter_geo の rows・period、roadpole.py の
road_pole_sheet の thin_wire、roadsign.py・roadsign3d.py の roadsign_sheet の glyph と PLATES の big、render.py の ROAD_DIVIDER_CAP・
ROAD_PLANTER_HEDGE・ROAD_POLE_THIN_WIRE・ROADSIGN_BIG_GLYPH）。sheetlib の既定は今までの絵のまま。
ラウンド 1 の鍵（1joint〜8glyph と "1"）と apply の中身は、今の本番に重ねると二重にかかるので外した（#351 と同じ）。
試した案と選んだ組の評価は docs/records/2026-12-19_ami-roadside-refine-round1.md、外す前の設定と apply は
件名 "ami: add the picked roadside round 1 set as key 1 (#875)" のコミットのこのファイルにある（git log --grep で探す。rebase でハッシュが変わるため）。

葉を足すときの注意（2026-12-19、このラウンドの下調べ）:
- モジュールは sys.modules["sheetlib.<名前>"] から引く（docs/reference/way-addon.md の 8.2.4）
- 道路の部品は sheetlib.sheetlib の ROAD_PARTS と描き分けの "parts" を描くときに引く（road_sheet）。部品の名前が median で始まる物が分離帯として 1 本だけ残る（select_walls）
- 縁石の帯の材質 median_curb は、描き分けの mat_skin（名前 → 材質）で替える。render.ROAD_MAT_SKIN は壁・基盤と共有の辞書なので、
  分離帯の描き分けにだけ新しい辞書を入れる
- 植栽の形は road_parts.planter_parts の部品が vegetation.planter_geo を描くときに引く（AMI は group "planter_rows3" の 3 列）
- 道路の電柱は sidewalk.py の _pole_parts（直線・坂・分岐）と roadpole.py の _diag_parts（斜め）の 2 か所で作る。両方に効かせる
- 標識の板の寸法（FACE・TEXT・TEXT_BIG・BOLD）は roadsign3d.py の名前を描くときに引く。板の形は PLATES の関数（big の引数を持つ）
```

### round_sidewalk.py（系統 `sidewalk`、42 行）

```text
精細化のラウンド（#874）の、歩道まわりの物の描き分け。blender/refine/round.py が AMI_FAMILY=sidewalk のときに読む。

対象（round.py の FAMILIES の sidewalk）: 歩道の種類・高架の歩道（ami_sidewalk_<舗装>・ami_sidewalk_elev）、生け垣（ami_sidewalk_hedge_*）、
街路樹（ami_sidewalk_tree_*）、電柱（ami_sidewalk_pole_*）、歩道の柵と柵つきの電柱（ami_wall_sidewalk_*）。ami_sidewalk 本体は入れない。
土台は今の本番（render.py と tools/blender/sheetlib の sidewalk.py・vegetation.py）。

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の設定に cfg を重ねる。
描くプロセスは対象ごとに別（render_parallel.py）で、この系統の対象は歩道系だけなので、ここで差し替えても #874 の外の物
（道路の電柱 ami_road_pole_*、中央分離帯の植栽 ami_wall_road_*_planter、ami_sidewalk 本体）の絵は変わらない。

ラウンド 1（2026-12-19）で採った葉（街路樹の樹冠を 3 つの塊に・垂れた房の寄せ・影の縮め、電線 1px 不透明、舗装 brick・tile の濃淡の混ぜ〔1 割・色差 0.7 倍〕）を
本番に入れた（vegetation.py の _species_masses と tree_parts の crown、sidewalk.py の _tree_edge の shadow_k・sidewalk_thin_wires・
sidewalk_mix_brick_material、render.py の SIDEWALK_TREE_CROWN・SIDEWALK_TREE_SHADOW_K・SIDEWALK_POLE_THIN_WIRE・SIDEWALK_PAVING_MIX）。
採らなかった葉（植樹ます pit・生け垣の刈り込み trim・2 段目の腕金 arm2・電線の半透明）は本番に入れていない。
ラウンド 1 の鍵（1crowna〜1mixd と "1"）と apply の中身は、今の本番に重ねると二重にかかるので外した（#351 と同じ）。
試した葉と決めた値は docs/records/2026-12-19_ami-sidewalk-refine-round1.md、本番に入れたときの確かめは
docs/records/2026-12-19_ami-sidewalk-round1-production.md、外す前の設定と apply は 件名 "ami: add sidewalk refine round 1 (street trees, wire, paving mix) as a round family (#874)" のコミットのこのファイルにある（git log --grep で探す。rebase でハッシュが変わるため）。

葉を足すときの注意（2026-12-19、第 1 段の下調べ）:
- モジュールは sys.modules["sheetlib.sidewalk"]・sys.modules["sheetlib.vegetation"] から引く。`import sheetlib.sidewalk` などは、
  sheetlib/__init__.py が名前を写して出すので、モジュールでなく同じ名前の物を返すことがある（docs/reference/way-addon.md の 8.2.4）
- R.HEDGE_H・R.POLE_H のような R の名前を書き換えても効かない（__init__.py が import のときに写した値。描く関数は自分のモジュールの名前を引く）。
  sidewalk.py が road_parts・wall_parts から `from … import` で取った値（CURB_W・SIDEWALK_H・_M_CURB・_M_BASE など）も写しなので、
  road_parts 側を書き換えても sidewalk.py には効かない。sidewalk モジュールの名前を書き換える
- 関数の引数の既定値は定義のときに決まる（_fence_cell の rise=FENCE_RISE、sidewalk_tree_sheet の count など）。値を替えるなら呼ぶ側の関数を包む。
  街路樹の crown・shadow_k と電柱の thin_wire は render.py の SHEETS の lambda が渡すので、render.py の SIDEWALK_TREE_CROWN などを書き換える
  （SHEETS の lambda は描くときに名前を引く）
- 材質は名前で使い回される（core の material・noisy_material は同じ名前の材質があればそれを返す）。色・模様を替える材質は、
  f"r{n}_..." のような新しい名前で作る（round_wave3.py と同じ）
- 本番に入れる段では巻き添えが出る: vegetation の _leaf_mat・_clump_color・_HEDGE・_LEAF・_M_SOIL・SHADOW_RGB（影）・樹皮の材質 veg_bark は
  中央分離帯の植栽（planter_geo・planter_material。road_parts.py 297〜308 行）と共有。電柱の部品（_pole_parts・pole_shift・POLE_*・_M_SW_POLE*・
  FENCE_ALPHA・_own・_jobs・SIDEWALK_H・PAVING_TH）は道路の電柱（roadpole.py。_pole_parts は 95 行）が使う。本番に入れるときは引数・別の名前で分けるか、巻き添えを決めてから直す
- 舗装の種類の材質は render.SIDEWALK_PAVINGS（dict）の値。ami_sidewalk 本体の SIDEWALK_PAVING は替えない
```

### round_stayed.py（系統 `stayed`、29 行）

```text
精細化のラウンド（#933）の、斜張橋の飾りの描き分け。blender/refine/round.py が AMI_FAMILY=stayed のときに読む。
round_roadside.py と同じ形（ROUND_SETTINGS と apply）。

対象（round.py の FAMILIES の stayed）: ami_stayed_rail_back・rail_front・road_back・road_front（#382）。土台は今の本番
（tools/blender/sheetlib/stayed.py の _build）。

ラウンド 1（2026-12-19）でユーザーが選んだ組（「おすすめの組」: 1 ケーブル=2 ハープ形、3 主塔=2 A 字、4 肌=1 ±12% のまだら、
5 桁=2 張り出した床版と陰の腹、6 縁=1 鋼の欄干、7 雪=2 厚く張り出す）を、本番の stayed.py の _build に入れた（既定の絵を選んだ組にした。
pak256 は stayed_sheet を使わない）。組を重ねると干渉した 2 か所（A 字の主塔ではケーブルを同じ側の脚に付ける、欄干を床版の縁に立てる）も
直して入れた（ラウンドの鍵 "1fit"。直さない重ねただけの版が鍵 "1"）。
ラウンド 1 の鍵（観点ごとの案 "<観点>_<案>"・"0same"・"1"・"1fit"）と、それを描く apply・_build_case・_materials・_frustum・_reorigin は、
今の本番に重ねると二重にかかるので外した（#351 と同じ）。
試した案と選んだ組の評価は docs/records/2026-12-19_ami-stayed-refine-round1.md。外す前の設定と apply は、
件名 "ami: add the picked cable-stayed round 1 set as key 1 (#933)" のコミットのこのファイルにある（git log --grep で探す。rebase でハッシュが
変わるため）。観点ごとの案だけなら、件名 "ami: add refine-round cases for the tunnel inner walls and the cable-stayed dressing (#933)" のコミット。

葉を足すときの注意（2026-12-19、このラウンドで分かったこと）:
- stayed_sheet はタイルごとに橋の全体を (du, dz) だけ動かして作り直す。位置で決まる模様（Object 座標の材質）は、部品の原点を橋の基準に
  置き直して（stayed.py の _reorigin）、タイルが変わっても同じ模様にする
- 差し替えは sys.modules["sheetlib.stayed"] の _build を、このプロセスの中でだけ替える（共有の stayed.py は変えない）
```

### round_tollgate.py（系統 `tollgate`、31 行）

```text
精細化のラウンド（#934）の、料金所の描き分け。blender/refine/round.py が AMI_FAMILY=tollgate のときに読む。

対象（round.py の FAMILIES の tollgate）: 料金所 4 物（ami_tollgate_<staffed|etc>_<opposite|same>）。
土台は今の本番（render.py と tools/blender/sheetlib/tollgate.py）。ROUND_SETTINGS: ラウンドの鍵 → 設定。
apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ sheetlib.tollgate の関数・値・材質を差し替える。

ラウンド 1（2026-12-19）でユーザーが選んだ組（「おすすめの組」。T6 は「屋根の縁へ出す」）: 1dark・3wall・4big・5stripe・6edge・7stripe・8long を
本番に入れた（sheetlib/tollgate.py の材質 fascia・roof_trim・wall、PLATE・PLATE_Z0・PLATE_TEXT、BAR_SEGS、LAMP_X・LAMP_W と信号灯の置き方、
ISLAND_STRIPES、ARROW）。ゲームの撮影で、灯が札に接し、東西の札がブースの窓を覆ったので、札を 3.0×1.75・下の縁 2.1・字 1.1 倍に、
灯を札の外の側（x 4.26〜4.64）に直した（記録の「本番に入れた」の節）。
ラウンド 1 の鍵（1dark〜8white、確かめ用の 6off、選んだ組の "1"）と apply の中身は、今の本番に重ねると二重にかかるので外した（#351）。
試した案と選んだ組の評価は docs/records/2026-12-19_ami-tollgate-refine-round1.md、外す前の設定と apply は
件名 "ami: add airport and tollgate refine round 1 cases and panels (#934)" のコミットのこのファイルにある（そのコミットの後に、
選んだ組の鍵 "1" と 6edge の灯の位置の直しを足して描いた。git log --grep で探す。rebase でハッシュが変わるため）。

葉を足すときの注意（ラウンド 1 で分かったこと）:
- モジュールは sys.modules["sheetlib.tollgate"] から引く（docs/reference/way-addon.md の 8.2.4）。build・bar・plate・road_arrow・mat と定数は、
  描くときにモジュールから引くので、差し替えれば効く。build の中の直書きの寸法は Rig.box を包み、部品の名前で引数を書き換える
- 部品を名前で外す hook を掛けたら、足す部品には別の名前を付ける（同じ名前だと足した物まで外れる。6edge と 7stripe で一度踏んだ）
- 奥の絵（車両の下）か手前の絵かは、部品の名前（BACK_NAMES）で決まる。路面・島に足す物は奥の名前にする
- 手前の部品を足すと、奥の絵のセルも数画素変わる（手前の物が奥の物を隠す所が抜ける）。ゲームでは手前の絵が上に描かれるので欠陥ではない
- 材質は名前で使い回される（core.material は同じ名前があれば色を見ずに返す）。色を変えるときは新しい名前（r_tg_…）で作る
```

### round_traffic_light.py（系統 `traffic_light`、32 行）

```text
精細化のラウンド（#1065）の、道路の信号機の描き分け。blender/refine/round.py が AMI_FAMILY=traffic_light のときに読む。

対象（round.py の FAMILIES の traffic_light）: 信号機の左側通行用 ami_sign_traffic_light と右側通行用 ami_sign_traffic_light_rhd。
土台は今の本番（render.py の SHEETS が呼ぶ tools/blender/sheetlib の roadsign.trafficlight_sheet → trafficlight3d.py）。

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の関数・値を差し替える。
描くプロセスは対象ごとに別（render_parallel.py）で、この系統の対象は信号機の 2 物だけなので、ここで差し替えても、ほかの物の絵は変わらない。

ラウンド 1（2026-12-21）でユーザーが選んだ組 pole=a,dirt=a,glow=a,box=a から、根元の汚れ（dirt=a）を外した
pole=a,hood=0,lens=0,plate=0,ped=0,dirt=0,glow=a,box=a（ユーザー「汚れを外して入れる」）を本番に入れた
（trafficlight3d.py の trafficlight_sheet・_jp_pole・_jp_head の引数 seam・lit_r・ctrl_box と SEAM_*・CTRL_BOX_*、roadsign.py の
trafficlight_sheet の同じ引数、render.py の TRAFFIC_LIGHT_SEAM_PX・TRAFFIC_LIGHT_LIT_R_PX・TRAFFIC_LIGHT_CTRL_BOX）。sheetlib の既定は今までの絵のまま。
ラウンド 1 の鍵（LEAVES の 8 観点の案、DROPPED、足場の確かめの 0copy）と apply の中身（_jp_pole・_jp_head・_jp_ped の写し）は、
今の本番に重ねると二重にかかるので外した（#351 と同じ）。案を並べる道具 traffic_light_compare.py も LEAVES を読むので一緒に外した。
試した案と選んだ組の評価は docs/records/2026-12-21_ami-traffic-light-refine-round1.md、外す前の LEAVES・apply・traffic_light_compare.py は
コミット ac762e10（件名 "ami: record the traffic light refine round 1 picked combination and its in-game shots (#1065)"。
このリポジトリは squash マージなので、マージ後は main にこのコミットが無い。この作業の PR のブランチ（git fetch origin refs/pull/<PR 番号>/head。PR の本文にコミットを書いてある）から探す）にある。

葉を足すときの注意（ラウンド 1 で分かったこと）:
- モジュールは sys.modules["sheetlib.trafficlight3d"] から引く（docs/reference/way-addon.md の 8.2.4）。trafficlight_sheet は _jp_pole を、
  _jp_pole は _jp_head・_jp_ped を、描くときにモジュールの名前で引くので、モジュールの名前を書き換えれば効く
- 灯の材質は夜に光る色（#891）。光る画素の数（土台 693）が減る案（庇・枠）は、灯が小さく見える
- 奥側の柱は灯器の裏が見える。灯器のまわりに足す物（輪・枠）は裏から光る点・縁として見えることがある（ラウンド 1 の glow b）
```

### round_tram.py（系統 `tram`、22 行）

```text
精細化のラウンド（#56）の、路面軌道の描き分け。blender/refine/round.py が AMI_FAMILY=tram のときに読む。

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、render.py の設定（R.TRACK_PROFILES など）に cfg を重ねる。土台は今の render.py。
共有の tools/blender/sheetlib の値をモジュールごと書き換えない（ほかの系統の絵が変わる）。要るときは、描き分けの辞書の中で差し替える。

ラウンド 4（2026-11-20）を本番（sheetlib の tram_parts と track_sheet の cell_fills）に入れた。ラウンド 1〜4 の鍵と apply は、入れる前の本番に
重ねる作りで、本番で無くした定数（TRAM_SEAM_W・TRAM_OIL_U）を読むので今の本番では動かなかった。#351 で外した。
試した葉と決めた値は docs/records/2026-11-20_ami-tram-refine-round<n>.md、外す前の設定と apply は a15b576 のこのファイルにある。

次のラウンドを回すときは、今の本番を土台にした鍵と apply を足す。路面軌道の部品（sheetlib の tram_parts）は、寸法を部品を作るときに形へ
焼き込んでいるので、定数を書き換えても効かない。apply は cfg の値で部品（TRAM_TRACK_PARTS と汚れの TRAM_WEAR_REPLACE に当たるもの）を
作り直し、描き分けの辞書の写しに入れる。雪の絵は夏と同じ（docs/objects/rail.md の「路面軌道の作り」。除雪された想定）なので、
汚れの帯を作り直したら snow_skin も同じ材質にする。
```

### round_tunnelwall.py（系統 `tunnelwall`、34 行）

```text
精細化のラウンド（#933）の、トンネルの内壁の描き分け。blender/refine/round.py が AMI_FAMILY=tunnelwall のときに読む。
round_roadside.py と同じ形（ROUND_SETTINGS と apply）。

対象（round.py の FAMILIES の tunnelwall）: 開削・シールドの内壁 14 物（ami_tunnel_*）。土台は今の本番（render.py が import 時に
tunnel_walls.register で登録した描き分け）。

ラウンド 1（2026-12-19）でユーザーが選んだ組（「おすすめの組」: 1skin_1・2vis_1・3post_3・4seg_3・5lamp_1・7streak_1。4 と 5 は直線だけ）を
本番に入れた（tunnel_walls.py の OPT_DEFAULT。1skin_1 と 7streak_1 はどちらも壁の材質を書くので、まだらに筋を足した 1 つの材質
〔tunnel_walls._skin の noisy + streak〕にまとめた。直線だけは opt の straight_only、照明を 1 本おきの柱に載せるのは _posts の at）。
ラウンド 1 の鍵（観点ごとの案 1skin_1〜7streak_3、選んだ組 "1"、確かめの 1skin0・1base、作りの確かめ 0rereg）と apply の中身は、
今の本番に重ねると二重にかかるので外した（#351 と同じ）。
試した案・選んだ組と、その評価は docs/records/2026-12-19_ami-tunnel-wall-refine-round1.md（選んだ組の差分の書き方も記録にある）。
観点ごとの案の設定と apply は、件名 "ami: add refine-round cases for the tunnel inner walls and the cable-stayed dressing (#933)" の
コミットのこのファイルにある（git log --grep で探す。rebase でハッシュが変わるため）。選んだ組の鍵 "1" と確かめの鍵はコミットしていない
（中身は記録の「組み方」）。

葉を足すときの注意（2026-12-19、このラウンドの下調べ）:
- 内壁の部品は render の import 時に作られ、寸法と材質を部品の中に閉じ込める。モジュールの定数を書き換えるだけでは効かないので、
  tunnel_walls.parts の opt（キーと既定は OPT_DEFAULT）で渡し、apply で render.tunnel_walls.register(render.catalog, render._p, opt) と作り直す
- 材質は名前で bpy の材質を引き直すので、案の材質には本番と別の名前を付ける（tunnel_walls._skin が辞書から名前を作る。同じ辞書なら同じ名前）
- 新しい部品は _far（手前を向く壁は作らない）と seen_part（分岐・十字の斜めの経路を作らない）を通す。並べる物は _bent も
- 経路の形で絞る（直線だけなど）ときは、部品の外側（_far・_bent の前）で見る（tunnel_walls._by_straight。L 字のカーブは _bent が
  2 本の直線の脚に分けるので、中で見ると直線に見える）
- シールドの継ぎ目の隙間 seg_gap は、直線の _segments と分岐の _shell の両方が使う。周の向きの継ぎ目 seg_split は _segments だけ
- 照明は描画で光らせる（emit）だけで、本体の夜に光る特殊色は使っていない
```

### round_wave5.py（系統 `wave5`、18 行）

```text
精細化のラウンド（#56 の流れ。#331）の、第 5 弾の物（路面の色・黄色の中央線・交差点の中心の印、転車台・遷車台）の描き分け。
blender/refine/round.py が AMI_FAMILY=wave5 のときに読む。

ラウンド 1〜3 は本番（render.py の MARKING_COLOR_ARGS・MARKING_COLOR_LIFT と、sheetlib の marking.py・turntable.py）に入れた（#331）。
今の本番に重ねると二重にかかる（走行跡は本番の口が変わったので落ちる）ので、その鍵と apply の中身（render.py の写しを含む）は #351 で外した。
試した葉と決めた値は docs/records/2026-11-26_ami-wave5-refine-round1.md、外す前の設定と apply は a15b576 のこのファイルにある。

次のラウンドを回すときは、今の本番を土台にした鍵と apply を足す。
ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の設定に cfg を重ねる。
```

### round_wave6.py（系統 `wave6`、20 行）

```text
精細化のラウンド（#373）の、第 6 弾の物（狭軌・リニア・ラウンドアバウト・盛土の建物、溜めてあったモノレールの細部）の描き分け。
blender/refine/round.py が AMI_FAMILY=wave6 のときに読む。

ラウンド 1〜4 の結果（と、判断 128〜134 で選んだ組）は本番（render.py と sheetlib の maglev_parts・marking・embankment_building・monorail_parts）に
入れた（#373）。今の本番に重ねると二重にかかるので、その鍵と apply の中身は外した。試した葉と評価は docs/records/2026-12-02_ami-wave6-refine-round1.md、
本番に入れた物と外した物は docs/records/2026-12-02_ami-wave6-refine-production.md、外す前の設定と葉は da8d27a のこのファイルにある。
#444（ラウンドアバウトの腕の縁の線・導流帯の形）の試し 3 つ（鍵 444a・444b・444c）は、判断 146〜151 で本番（sheetlib の marking.py）に入れて外した。
試した経緯は docs/records/2026-12-02_ami-roundabout-arm-444.md、外す前の試しは fa527a5e のこのファイルにある。

次のラウンドを回すときは、今の本番を土台にした鍵と apply を足す。
ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の設定に cfg を重ねる。
```

### round_rail_slab.py（系統 `rail_slab`、213 行）

```text
精細化のラウンド（#56）の、高速線（スラブ軌道）一式の描き分け。blender/refine/round.py が AMI_FAMILY=rail_slab のときに読む。

ROUND_SETTINGS: ラウンドの鍵（"1"・葉の試しの "1xxx" など）→ 設定。値の決め方は docs/records/ の各ラウンドの記録
（docs/records/2026-11-20_ami-slab-refine-round<n>.md）。
apply(cfg, n, R, render): 描く前に、render.py の設定（R.TRACK_PROFILES など）に cfg を重ねる。土台は今の render.py。
共有の tools/blender/sheetlib の値をモジュールごと書き換えない（ほかの系統の絵が変わる）。要るときは、描き分けの辞書の中で差し替える。

設定の鍵（どれも無くてよい）:
    rail        True: レールを在来線の本番（render.py の RAIL_*。暗いさび色の 1px の側面と、明るい頭の帯）にそろえる
    rail_head   False: rail のうち、明るい頭の帯を載せない（側面の形と色だけそろえる）
    wear_t      汚れの帯ごとの、スラブの色からの寄せ具合の倍率（名前 → 倍率。0 で描かない）。sheetlib の SLAB_WEAR_K の上に掛ける
    fastener    (線路に沿う幅, 横切る幅): 締結装置の大きさ（sheetlib の FASTENER_ALONG・FASTENER_ACROSS は 0.22・0.34）
    fastener_rgb  締結装置の色
    snow_clean  True: 雪の絵で、汚れの帯も雪にする（在来線のラウンド 6 の clean）
    snow_rgb    雪の絵の道床・スラブの雪の色（在来線の本番は 0.945・0.945・1.0）
    snow_parts  True: 雪の絵で、締結装置と突起も雪にする（レールだけが出る）
    bed_rgb     コンクリート道床の色（暗い側, 明るい側。sheetlib の SLAB_BED_LO・HI は 0.30〜0.38）
    bed_u       コンクリート道床の (下面, 上面) の半幅（sheetlib は 1.72・1.68。在来線の道床の下面は 1.9）
    joint       (線路に沿う幅, 色): スラブの継ぎ目に、スラブの幅いっぱいの暗い帯を載せる（継ぎ目を見せる）
    wear_centre (半幅, 寄せ具合の倍率): さびの帯 2 本ずつを描かず、レールの間の油の帯をこの半幅に広げる
    slab_rgb    軌道スラブの色（暗い側, 明るい側。sheetlib の SLAB_LO・HI は 0.60〜0.68）
    drop        描かない部品の名前（例: 突起 slab_stud・欠き込み slab_notch・締結装置 slab_fastener・そのさび sleeper_rust）
    head_rgb    rail で載せる明るい頭の帯の色（在来線は 0.92・0.91・0.88）
```

### round_road4.py（系統 `road4`、68 行）

```text
精細化のラウンド（#56 の流れ。#256）の、第 4 弾の物（幹線道路・円弧と L 字の一般道路・生活道路・Y 字と三方分岐の絵）の描き分け。
blender/refine/round.py が AMI_FAMILY=road4 のときに読む。

土台は今の本番（render.py の道路一式の質感。ラウンド 3 まで入れ済み）。round_road.py の apply（入れる前の本番に重ねる作りで、
今の本番に重ねると質感が二重になる）は使わなかった（#351 で外した）。ここは本番の描き分け（R.ROAD_PROFILES の skin）には触らず、部品の追加と材質の差し替えだけをする。

ROUND_SETTINGS: ラウンドの鍵（"1"・葉の試しの "1xxx"）→ 設定。値の決め方は docs/records/ の記録。
設定のキー（どれも無くてよい）:
    shoulder: 路肩の砂ぼこりの帯 (内側の離れ, 外側の離れ, 暗い色, 明るい色, Scale)。路側の白線（実線）の外へ、白線の縁から内側の離れ〜外側の離れ
        の帯を 1 本ずつ敷く。白線と同じ部品（where="line"）なので、分岐・十字・T字・Y 字の線の切れ目・V 字の角にそのまま沿う
    line_chip: 白線のかすれ (色の暗い側, 色の明るい側, Scale, 発光, ramp)。白線を一色の白から、まだらにかすれた白へ替える
apply(cfg, n, R, render): 描く前に、sheetlib の部品の並びと render.py の描き分けを、このプロセスの中でだけ差し替える。
```

### round_wave3.py（系統 `wave3`、33 行）

```text
精細化のラウンド（#56 の流れ。#197）の、第 3 弾の物（路面表示・運河と景観の運河）の描き分け。blender/refine/round.py が AMI_FAMILY=wave3 のときに読む

ROUND_SETTINGS: ラウンドの鍵（葉の試しの "1xxx"）→ 設定。値の決め方は docs/records/ の記録。
apply(cfg, n, R, render): 描く前に、render.py の設定と sheetlib の材質を、このプロセスの中でだけ差し替える（描くプロセスは対象ごとに別。
共有の sheetlib の値をモジュールごと書き換えない）。

ユーザーが選んだ葉（1wl2・2slush6）は PR #218 で本番（render.py の `MARKING_SLUSH_T`、canal.py の `SCENIC_STYLE` の `waterline`）に入った。
今の本番に重ねると二重にかかるので、その口を使う葉（水際の染み 1wl・1wl2・2wl3、雪の縁 2slush6。採らなかった 1wl・2wl3 も、
本番の染みに重なる）とラウンド "1"・"2"、apply のその分は #351 で外した
（外す前の設定と apply は a15b576 のこのファイル）。残した 1chip・1chip2 は本番に入っていない葉で、今の本番に重ねて描き直せる。
入れなかった葉: 1chip2（1px の路側線が点々に切れる）、2wl3（染みが長くてくどい）、1rip（さざ波。PR #214 で取り下げた）。

意味の木（第 3 弾の物）: docs/records/2026-11-23_ami-wave3-refine-round1.md

設定のキー（どれも無くてよい）:
    chip: 白線の塗料の欠け。(欠けの色, 欠けの段の位置の上端, Scale)。路面表示の白線の材質（render.MARKING_LINE_WORN）を、
        2 色の段の下端が欠け（路面の色）になるまだらに替える
```

### round_marking.py（系統 `marking`、251 行）

```text
精細化のラウンド（#873）の、路面表示の「その後に足した」19 物の描き分け。blender/refine/round.py が AMI_FAMILY=marking のときに読む。

対象（round.py の FAMILIES の marking）: ami_mark_expwy_a・_b・_c・_ramp_diverge・_ramp_merge、junction2_tb・_ts、junction4_e・_in_t・_out_ts、
junction6_cl_n/e/s/w・_e・_in_t・_in_tb・_m_tb、roundabout_b。土台は今の本番（render.py と tools/blender/sheetlib の marking.py・marking_turn.py）。

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の関数・材質を差し替える。
描くプロセスは対象ごとに別（render_parallel.py）で、この系統の対象は上の 19 物だけなので、ここで差し替えても、ほかの路面表示・道路の絵は変わらない。
ただし差し替える関数（_Plan.crosswalk・emit、_closed_line、_expwy_zebra）は、系統の外の路面表示（junction4_in・junction4_out・junction6_m・
junction4_c など）と共有する。案を本番に入れるときは、隣り合う兄弟の物にも同じ直しを入れるかを決める（記録の「そろい」）。

案の鍵は "1_<観点>_<案>"（スキル refine-rounds の「案と選んだ組の書き方」）。どれも空の土台に 1 つの差分だけを載せる（前の案に積まない）。
選んだ組の版 "1" は、ユーザーが観点ごとに選んだ後に {**a, **b, ...} で作る（キーは観点ごとに別なので重ならない）。
記録は docs/records/2026-12-19_ami-marking-refine-round1.md。

本番に入れた（2026-12-19。ユーザーの選んだ組「曲がる矢印は直進と長さを揃えて縦長に、他はおすすめで」）: 観点 1 の bold（曲がる矢印の縦長と、
直進左折の枝の離しを足した）・観点 3 の light・観点 7 の bold。本番は render.py の MARKING_ARROW_STYLE・MARKING_CHIP・MARKING_BOUNDARY_W を、
sheetlib の marking_sheet の口（arrow・thick_line・boundary_w）に渡す。重ねると二重にかかるので、観点 1・3・7 の鍵（選んだ組の "1" と、
入れなかった案 1_arrow_real・3_chip_heavy・7_bound_dense も。土台が変わり、本番の口の値に負けるか二重にかかる）と apply の中身を外した（#351）。
外す前の設定と apply は、コミット「ami: keep the straight-left branch head apart from the straight head in the picked marking combo (#873)」の
このファイルにある。残した観点（2・5・6・8・10）の案は、今の本番（観点 1・3・7 を入れた絵）を土台に差分を載せる。

設定のキー（どれも無くてよい。観点ごとに 1 つ）:
    cross:  横断歩道の縞と停止線（(縞の幅, 周期, 4 車線の停止線の u, 2 車線の停止線の u)。停止線の u は None なら変えない。観点 2）
    skin:   路面の肌（"grain" 粒を粗く強く / "patch" 補修跡。一般道路は四角の継ぎ当て、高速は車輪の通る所の長い帯。観点 5）
    zebra:  高速の導流帯の縞（(幅, 間隔, 傾き, 枠の線とのすき間)。傾きは縞の v = 傾き × u の向き。今は 1 = 45°。観点 6）
    closed: 閉じた側の路側線（"bold" 太く / "cover" 線の外の縁まで路面で覆う。観点 8）
    snow:   雪の絵（雪のセルを持つ種類だけ）の路面（"packed" 圧雪で白っぽい / "wet" 濡れて暗い / "patchy"・"buried" 路面に雪がまだらに残り、
            白線が所々埋もれる。観点 10）
```

## 後から main に入った airport_large（#1057）

このブランチを main に取り込む間に、#1057 が鍵を持たない `round_airport_large.py` を足したので、同じく外して `round_null` にまとめた（`FAMILIES` の `airport_large` の `module` を `round_null` にした）。外す前の冒頭の注記を写す。外す前のファイルは main の `6680b623` にある。

```text
精細化のラウンド（#1057）の、大型の駐機場と 3×3 の格納庫の描き分け。blender/refine/round.py が AMI_FAMILY=airport_large のときに読む。
round_airport.py と同じ形（ROUND_SETTINGS と apply）。

対象（round.py の FAMILIES の airport_large）: 大型の駐機場 ami_air_stop_large、3×3 の格納庫の建物 ami_hangar_3x3、口の升の車庫
ami_hangar_3x3_bay。土台は今の本番（render.py と tools/blender/sheetlib/airport_large.py の airport_stand_sheet・airport_hangar_sheet・
airport_hangar_bay_sheet）。

ラウンド 1（2026-12-21、ユーザーが選んだ組 wall=1・edge=1・roof=0・equip=2・door=1・grime=0・gate=1。「おすすめの組」から、
屋根の肌〔roof〕と汚れ〔grime〕を「両方外して入れる」）を本番に入れた: 格納庫の外の面の縦の継ぎ目と足元の巾木、棟の天窓の帯と換気塔 1 本、
口の枠、駐機場のゲートの両脇の窓と搭乗橋の蛇腹（sheetlib/airport_large.py の HANGAR_SEAMS・HANGAR_PLINTH_M・HANGAR_ROOF_BOXES・
HANGAR_DOOR_FRAME・BRIDGE_BELLOWS と _hangar_trim_parts。render.py は変えていない）。
本番に入れるときに、雪の絵の天窓（口が東・西で帯が屋根の雪に埋もれ、端の点だけが残った）と換気塔（上面が屋根の雪に溶けて凹んで見えた）を直した。
本番で描いたシートは、roof=0・grime=0 の組をラウンドの口で描いた版（この直しの前）のシートと、雪の手前の絵の天窓・換気塔のセルとアイコン・カーソルのセルを除いて画素まで同じだった。
ラウンド 1 の鍵（観点 × 案の LEAVES と apply の中身）と sheetlib の look の口は、今の本番に重ねると二重にかかるので外した（#351 と同じ）。
試した案と選んだ組の評価は docs/records/2026-12-21_ami-airport-large-refine-round1.md、外す前の LEAVES と apply は、件名
"ami: add the airport_large refine family and draw round 1 cases for the hangar and stand (#1057)" のコミット（d81645e3）のこのファイルと
そのコミット時点の sheetlib/airport.py にある（git log --grep で探す。rebase でハッシュが変わるため）。

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の設定に cfg を重ねる。
```
