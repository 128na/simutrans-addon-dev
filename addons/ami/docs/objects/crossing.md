# AMI の踏切の作り

> 水路の踏切（運河の跳ね橋）は、#680 で運河と一緒に配布から外し（[ADR 0022](../../../../docs/adr/0022-ami-stop-distributing-canal.md)）、#1056 で 7 個を配布に戻した（[ADR 0031](../../../../docs/adr/0031-ami-restore-canal-crossings.md)）。景観の運河と運河の船庫も #1138 で戻した（[ADR 0033](../../../../docs/adr/0033-ami-restore-canal.md)）。下地の運河の絵 `src/ami_canal.png` は dat を持たない中間物で、水面の色は pak128 の運河（`canal_030`）の青灰に合わせている（`render.py` の `CANAL_WATER_PAK128`）。縁の半透明は `cut_edges` で切る（床の板・欄干の端がゲームで水色の点の列にならないように）。見本は `ingame/canal_crossing.nut` だけを戻した（pak128 の運河 `canal_030` と景観の運河 `ami_canal_scenic` の上に敷く版。カタログの棚 `ingame/catalog.py` に載る）。起動の `canal_crossing.sh` は外したまま（git の履歴にある）。どの踏切が選ばれるか（#1056 の実測。本体の `crossing_logic.cc` の `get_crossing`: 候補を「道路の最高速度、water の最高速度」の降順に並べ、各 way の速さ以上のうち最小の最高速度の物を選ぶ。年代設定が有効なら導入年も見る）: pak128 の `CrossingRoadWater` は 100/25。`canal_020`（20 km/h。2026-12-21 実測）の上は、AMI の在来線のコンクリート・はしご・スラブ（240・360・480）と一般道路・高速道路が AMI の跳ね橋で、バラスト軌道（160）・`Rail_160_Tracks`・生活道路・`Road_050` は pak128 の跳ね橋（水路の速さ 20 は、AMI の 60 より pak128 の 25 のほうが近いので、way の速さが pak128 の上限〔線路 160・道路 100〕以下だと pak128 が選ばれる）。pak128 の運河 `canal_030`（30）の上は、どの道路（AMI の 3 種と `Road_050`）も AMI の跳ね橋。歩道（速さ 1）の上は、一般道路（120）・高速道路（360）が AMI で、生活道路（40）と `Road_050`（50）は pak128 の跳ね橋（AMI の生活道路の踏切は 40/60 で、pak128 の 100/25 のほうが歩道の 1 に近い）。pak256 が使う定義と描く道具は残している。

線路と道路の踏切、水路の踏切、狭軌の踏切の作り。全体の案内は [AMI の README](../../README.md)。文中の `ingame/…`・`blender/…`・`docs/…` などのパスは `addons/ami/` から数える。

## 踏切の作り（#111）

作るもの・見た目・値の決め方は、2026-11-21 に進捗管理が推奨案で決めた（[#111 のコメント](https://github.com/128na/simutrans-addon-dev/issues/111#issuecomment-7059345141)。見た目はユーザーが PR で確かめる）。

- 線路 4 種 × 道路 4 種の 16 個（`ami_crossing_<線路>_<道路>`。例 `ami_crossing_rail_ballast_road_general`。`blender/catalog.py` の `CROSSINGS`）。本体は踏切を waytype の組と速さだけで選ぶ（way の名前は見ない。`docs/reference/way-addon.md` の 5 章）ので、組ごとに速さの合う踏切を置く。高速道路の踏切も作る（無いと pak128 の踏切が出る）。pak128 などほかの way との組でも、速さの近い AMI の踏切が選ばれることがある。見本の区画 M で見た組（2026-11-21、`docs/crossing_mixed.png`。左から）: `Rail_100_Tracks`×`Road_050` と `ami_rail_ballast`×`Road_050` は pak128 の踏切、`Rail_100_Tracks`×`ami_road_general`・`Rail_160_Tracks`×`ami_road_local` は AMI の踏切、`ami_rail_slab`×`Road_050` は AMI の一般道路の踏切（pak128 の踏切は 480km/h の線路に足りない）で、pak128 の道路の上に AMI の路面が出る。どの組も way の速さは踏切で下がらなかった（`[check]` の行の `full`）
- 絵は道路の種類ごとに 1 枚（`src/ami_crossing_road_<道路>.png`）で、線路の 4 種で同じ（踏切の中は道床が見えない）。描くのは `tools/blender/sheetlib/crossing.py` の `crossing_sheet`
  - 奥の絵（乗り物より前に描く）は、pak128 の踏切と同じくタイル全面を描き、下の way の絵を隠す（隠さないと AMI の道床が路面の上に出る。iss の配布版の踏切も、奥の絵に路面ごと描く）。その道路の直線のセル（`src/ami_road_<道路>.png` の `0.2`・`0.3`、雪は 4 行下）を下地に写し（停止線のあいだの中央線だけは消す。下の「停止線」）、線路に沿う踏板（路面より明るい灰。線路を横切る暗い目地を 2.5 おきに引き、両縁に細い暗い帯。`render.py` の `_CROSSING_LOOK` の `panel`。#1217）・レールの頭・溝と、奥の側の遮断機・警報機を重ねる。レールと踏板は線路の way のレールと同じ基準面（`_DATUMS` の `rail`）・横の範囲・上面の高さで、隣の線路のタイルのレールとつなぐ（`render.py` が線路の `RAIL_IN`・`RAIL_OUT`・`RAIL_Z1` を `rail=` で渡す。踏板の上面はレールの頭の高さ。#129）
  - 停止線（#462。2026-12-03、ユーザーの決定）: 奥の絵の 2 つの道路の口（タイルの端）に、進入する車線の中心線から路側線の中心まで引く。道路 4 種すべて。太さは iss の踏切の停止線と同じ（`sheetlib/crossing.py` の `STOP_D`・`STOP_W`）。停止線のあいだは中央線を引かず（写した道路のセルの白い画素を、横の路面の画素で埋める）、路側線は残す。iss は停止線を踏切の奥の絵に描き、道路 30・50 の踏切に引いて 120 の踏切には引いていないが、AMI は 4 種すべてに引く。SIS には線路の踏切が無い（`refs/sis` に `obj=crossing` の dat が無いことを見た）
  - 手前の絵（乗り物の後に描く）は、手前の側の遮断機・警報機だけ。奥・手前は線路で分ける（東西の線路は南の側、南北の線路は東の側が手前）。車は踏切のタイルの外で止まるので、タイルの上を通る列車に合わせた
  - 遮断機・警報機は日本式の第 1 種踏切（黄黒の遮断かん、黄黒の柱に X 字の標識と赤い 2 灯）を、道路の左側（左側通行）に線路を挟んで 2 基。開いた絵は遮断かんが立ち、閉じた絵は進む側の車線をふさいで赤い灯が点く。灯の点滅（絵の切り替え）は無い（OTRP は絵の添字を雪の絵に使う）
  - 精細化のラウンド 1（#915。2026-12-19、ユーザーが選んだ 3groove・6big・10clear。[記録](../../../../docs/records/2026-12-19_ami-crossing-refine-round1.md)）で、次の 3 つを変えた。値は `render.py` の `CROSSING_FLANGE_W`・`CROSSING_LAMP`・`CROSSING_SNOW_CLEAR`・`CROSSING_SNOW_EDGE` で、`crossing_sheet` の `flange_w`・`lamp`・`snow_clear`・`snow_edge` に渡す（`sheetlib` の既定は前の絵のまま。pak256 は既定で描く）。狭軌×道路の踏切も同じ値。狭軌×線路（`ami_crossing_narrow_rail`）は変わらない
    - レールの内側の溝の幅 0.10 → 0.22（約 1.6px）。雪の絵では、除雪した車道（\|s\| ≤ 2.8）だけ 0.22 で、3.4 から外の路肩は前の 0.10 のまま（あいだは幅を直線で細める）。路肩の雪の上に太い黒い線を通すと、隣の線路のタイルの茶色いレールにつながって見えた（ゲームの撮影で見つけた欠点 1）
    - 赤い灯 0.2 → 0.3、2 灯の間隔 0.32 → 0.40、灯の背板 0.95×0.34 → 1.20×0.46（真っ黒）
    - 雪の絵の踏板: 車道（線路に沿う位置 \|s\| ≤ 3.4。道路 4 種の雪の絵の、車道の黒い所と路肩の白い所の境）は除雪した夏のゴム、路肩だけ雪の踏板。踏板は 1 枚で、色だけを \|s\| 2.5〜3.9 でゴムから雪の踏板 (0.80, 0.83, 0.88) へぼかす（`_snow_edge_material`。写した道路の雪の絵の、車道の黒から路肩の白へのぼかしの帯 2.4〜4.0 に合わせる。上面も側面も同じ位置で同じ色）。初めに本番に入れた形は踏板を線路に沿って 3 本（雪・ゴム・雪）に分けていたので、ゲームで路肩の端に明るい雪の箱が残り、ゴムとの境が縦にくっきり分かれて段に見えた（欠点 2）。雪の板をゴムに重ねる形は、路肩の雪の下にゴムの暗い側面が見えたので使わない
- 道路のシートを描いた後に描く（`render.py` の `SHEETS` は登録の順に描く。`render_parallel.py` で並べて描くときは、`blender/render_after.py` の順で道路・運河のシートを描き終えてから踏切が始まる。#539）。道路の絵を描き直したら踏切も描き直す。描き直し忘れは `check.sh` の `check_crossing.py` が見つける（踏切を描くときに、写した道路のセルの sha256 を `src/ami_crossing_road_<道路>.road_cells.txt` に控え、今の道路のシートと比べる。#130）
- 道具が無いので、アイコン・カーソルは持たない（`blender/icons.py` は dat に `icon` の無い物を飛ばす）
- pak は付属（`ami_extra.pak`）に入れる（線路・道路と組で使う）
- 値: 速さは両方の way の最高速度（踏切で速度を落とさない）、登場年は 2 つの way の遅い方、音なし（`sound=-1`。iss と同じ）。`blender/ami_dat.py` の `crossing_dat_text`
- 見本は `ingame/crossing_sample.sh`（`ingame/crossing_sample.nut`・`crossing_train.nut`）。20 組（線路 5 種 × 道路 4 種）を、道路が南北の向き（H 線）と東西の向き（V 線）で温暖・降雪に敷き、開いた絵と、列車を走らせて閉じた絵を撮る。撮った画面に AMI の踏切の絵が出ているかは `JUDGE=1` で判定する（`ingame/crossing_judge.py`。AMI の遮断機・警報機の黄色と、pak128 の踏切の標識の赤の画素を数え、どちらも無ければ踏切が写っていないとする。script からは踏切の名前が読めず、ほかの pak の踏切が選ばれても way の速さは変わらないため。#128）。撮った画面は `docs/crossing_<気候>_<線>_<開閉>.png`（左上から、行が道路 local・general・trunk・expressway、列が線路 ballast・concrete・ladder・slab。この画像は木まくらぎを足す前の 16 組。今の `COMPOSE=1` は wood の列を足した 5 列で並べる）

## 水路の踏切の作り（#117）

作るもの・見た目・名前は、2026-11-22 にユーザーが推奨案で決めた（[#117 のコメント](https://github.com/128na/simutrans-addon-dev/issues/117#issuecomment-7065997662)。見た目はユーザーが PR で確かめる）。

- 線路 4 種・道路 3 種 × 運河の 7 個（`ami_crossing_<線路|道路>_canal`。例 `ami_crossing_rail_ballast_canal`・`ami_crossing_road_general_canal`。`blender/catalog.py` の `CANAL_CROSSINGS`）。線路×道路の踏切と同じく、本体は waytype の組と速さだけで踏切を選ぶので、way ごとに速さの合う踏切を置く。路面軌道・モノレールと運河の踏切は作らない（どの pak にも無いので、今は運河を横切れない）
- 跳ね橋。2 枚の桁が両岸（水面の縁）を軸に、タイルの中心へ半分ずつ渡る。開いた絵（線路・道路の乗り物が通る）は桁を下ろし、閉じた絵（船が通る）は 78 度起こす。本体は `waytype[1]`（`water`）の船が来ると閉じる（`dataobj/crossing_logic.cc`）。遮断機は付けない（iss・pak128 の運河の踏切も無い）。描くのは `tools/blender/sheetlib/canal_crossing.py` の `canal_crossing_sheet`
  - 奥の絵は、線路×道路の踏切と同じくタイル全面を描き、下の way の絵を隠す。運河の直線のセル（`src/ami_canal.png` の `0.2`・`0.3`、雪は 4 行下）を下地に写し、その上に桁を描く
  - 道路: 床はタイルの幅いっぱい（運河の笠石の外の縁まで）で、床の縁の下に暗い青灰の桁、両側に鋼の灰の欄干（下の精細化のラウンド 1 の前は青灰の桁と白い欄干）。床の路面は、その道路の直線のセルを写す。絵は道路の種類ごとに 1 枚（`src/ami_crossing_canal_road_<道路>.png`）。閉じた絵では、岸（軸の外）だけ道路のセルを写す
  - 線路: 半幅 1.6 の鋼の床に、木のまくらぎとレール。レールは線路の way と同じ基準面（`_DATUMS` の `rail`）・横の範囲・高さで、隣の線路のタイルのレールとつなぐ。線路の 4 種で共通の 1 枚（`src/ami_crossing_canal_rail.png`）。岸の部分は、閉じた絵でも床とレールを残す
  - 床と桁の下端は、運河の水面（way の高さから −0.45）より上に置く。初めは桁が深く（床の上面から 0.57 下）水面に食い込んで見えたので、床を薄く（0.08）し、桁を道路 0.20・線路 0.10 にした（2026-11-22、ユーザーの確認。水面の高さは運河の way・#161 の景観の運河と共通なので変えない。`docs/canal_crossing_girder_before_after.png`。左が前、右が後）
  - 手前の絵は、閉じた絵の手前の岸の桁だけ（船の後に描く）。奥・手前は運河で分ける（東西の運河は南の岸、南北の運河は東の岸が手前）。開いた絵の手前の絵は空
  - 精細化のラウンド 1（#1067。記録は [docs/records/2026-12-21_ami-canal-crossing-monorail-refine-round1.md](../../../../docs/records/2026-12-21_ami-canal-crossing-monorail-refine-round1.md)、選んだ案は [docs/reference/refine-picks.md](../../../../docs/reference/refine-picks.md)）で次を足した。どれも形（不透明な画素の外形）を変えず、`canal_crossing_sheet` の引数で渡す（既定は前の絵のまま。pak256 の呼び方は変わらない）。値は `render.py` の水路の踏切の所
    - 道路 3 種: 起こした奥の桁の裏の横桁・縦桁の格子（`under_grid`）、起こした手前の桁の表の白線（`face_lines`。写した道路の南北の直線のセルから白線の位置を読むので、道路の白線を変えたら水路の踏切も描き直す）、欄干を鋼の灰（0.46・0.48・0.50。`railing_rgb`）、床の縁の桁の青灰を暗く（0.10・0.165・0.225。`girder_rgb`）
    - 線路: 起こした奥の桁の裏の格子と、桁の暗い青灰だけ。欄干（白）とまくらぎ（`deck_track` の `DECK_LOOK`）は前のまま（ユーザー「線路の欄干とまくらぎは今のまま」。理由は、進捗管理の伝言と撮影からの読みで、下りた線路の橋で灰の欄干は水面になじんで見えにくく、#922 の赤みのまくらぎは隣の線路より目立った）
  - 道路の閉じた奥の絵には、奥の起こした桁の根元と水面の間（高さ 2〜4px）と水面の縁の 1px に、シートで透ける画素がある（開いた絵では塗る所。写した運河のセルも透明）。ゲームでは、踏切の奥の絵の下に運河の way の絵が描かれるので、pak128 の運河 `canal_030` の上では、その笠石の灰と水面の青で隠れ、草は見えない（2026-12-21、夏・雪 × 南北・東西 × 道路 3 種で確かめた）。ほかの運河の上では、その運河の絵の色が出る（確かめていない）。直さないことにした（#1067。直すなら道路にも線路の `_bank` と同じ固定の岸の石を足す。寸法は記録）
- 踏切の奥の絵の下には、このタイル自身の運河の way の絵が描かれる。踏切の絵が透けている画素には、その運河の絵が出る。道路が入ってくる側の菱形の辺（南北は右上、東西は左上）では、景観の運河の笠石の上の縁が、道路の直線のセルより 1px 高い。そこが透けていて、路面を横切る白い点線になった（#1240。シートの画素を重ねて 2 列に 1 つ、笠石の色を数え、v64 の画面で確かめた。隣の升の絵ではない）。`canal_crossing.py` の `_fill_far_edge` が、道路の踏切だけ、辺の上の 3 段（`FAR_EDGE_ROWS`）を道路の向きに手前の画素で埋める。歩道の縁石は踏切の絵より 3px 高く、灰色の 2px の線が残っていた（#1258、2026-12-24。シートの画素を重ねて数え、v64 の夏と雪の画面で確かめた）。2 段目より上は踏切の絵でなく道路の直線のセルから写す（踏切の絵から写すと、欄干の端や床の継ぎ目の画素が隣の升の道路の上に点で出た）。pak128 の `Highway_130` が歩道を横切る升は、2026-12-24 の画面（v64、年代が 1930 年の保存データ）では欄干の無い別の踏切の絵が出て、この直しの前後で画素が変わらず、線が残る。下の「歩道の上で選ばれる跳ね橋」（年代設定なし）とは条件が違う
- 運河・道路のシートを描いた後に描く。描き直し忘れは `check_crossing.py` が見つける（写した運河・道路のセルの sha256 を `src/ami_crossing_canal_<road_<道路>|rail>.road_cells.txt` に控える。線路×道路の踏切と同じ作り）
- 値（#110 の一覧）: 運河の側は 60 km/h、線路・道路の側は way の最高速度（踏切で速度を落とさない）。登場年は 2 つの way の遅い方、音なし（`sound=-1`）。`blender/ami_dat.py` の `canal_crossing_dat_text`
- 道具が無いので、アイコン・カーソルは持たない。pak は付属（`ami_extra.pak`）
- 歩道（`ami_sidewalk*`）も waytype が `water` なので、AMI の一般道路・高速道路が歩道を横切るタイルにも、この跳ね橋が出る（ほかの速い道路と線路も同じ。次の項目。生活道路は pak128 の跳ね橋のまま。上の「どの踏切が選ばれるか」。前は pak128 の運河の踏切の跳ね橋が出ていた）。歩道は乗り物が通らないので、桁は下りたまま。これは承知のうえで受け入れた（2026-11-22、ユーザーの決定）。歩道専用の踏切（横断歩道の絵）は [#166](https://github.com/128na/simutrans-addon-dev/issues/166)
- 歩道の上で選ばれる跳ね橋（2026-12-22、v64・`flat_512_left_v64`・年代設定なしで敷いて画面で確かめた）: AMI の跳ね橋は、線路の 240 以上（`ami_rail_concrete`・`ami_rail_ladder`・`ami_rail_slab`・`Rail_240_Tracks`）と道路の 120 以上（`ami_road_general`・`ami_road_trunk`・`ami_road_expressway`・`Highway_130`）。pak128 の跳ね橋は、線路の 160 以下（`Rail_060_Tracks`・`080B`・`100`・`120`・`160`・`ami_rail_wood`・`ami_rail_ballast`）と道路の 90 以下（`Road_030`・`050`・`090`・`ami_road_local`）。`canal_020` の上も同じで、`canal_030` の上は上の全部が AMI の跳ね橋。狭軌は歩道にも運河にも敷き重ねられない。
- 踏切の絵の確かめは、景観の運河 `ami_canal_scenic` の上でも撮る。#1240 の白い点線は、pak128 の `canal_030` の上では直す前から出なかった（v64、2026-12-24）
- 見本は `ingame/canal_crossing.nut`（運河は pak128 の `canal_030` と `ami_canal_scenic`。カタログの棚として流す。起動の `canal_crossing.sh` と、その `SNOW`・`CAPTURE`・`WATCH` は #680 で外した。git の履歴にある）。東西の運河を南北の 7 種が横切る区画 H（`[ns]` の絵）と、南北の運河を東西の 7 種が横切る区画 V（`[ew]` の絵）を敷き、船・列車・車を往復させる。H・V は運河ごとに 1 組ずつ敷く。区画 H（`canal_030` の方）には pak128 の `Rail_160_Tracks`・`Road_050` との組（M）、別に歩道を一般道路が横切るタイル（W）も敷く
  - 確かめたこと（2026-11-22、`OTRPv64_3.exe`、`flat_512.sve`）: 14 か所と M・W がどれも踏切になり（`is_crossing`）、way の速さは踏切で下がらなかった（`[check]` の `full`）。船と、線路の機関車・道路の車が、どの踏切のタイルも通った（`WATCH`。車は桁が下りるまで岸で待ち、船は車が渡り終えるまで待った）。M の `Rail_160_Tracks`×運河は AMI の線路の跳ね橋（pak128 の運河の踏切と速さが同じ 160 で、後に読んだ AMI が選ばれる）、`Road_050`×運河は AMI の一般道路の跳ね橋（pak128 の道路の上に AMI の路面が出る）。W は AMI の一般道路の跳ね橋
  - 確認画像: `docs/canal_crossing_<気候>_<H|V>_<open|closed>.png`（左上から ballast・concrete・ladder・slab・local・general・expressway）、`docs/canal_crossing_mixed.png`（上の段が M の 2 つと W の開いた絵、下の段が M の閉じた絵と降雪側の W）、`docs/canal_crossing_zoom_*.png`（3 倍に拡大した切り抜き）

## 狭軌の踏切の作り（#663）

相手は道路 4 種と在来線の線路 4 種（`blender/catalog.py` の `NARROW_ROAD_CROSSINGS`・`NARROW_RAIL_CROSSINGS`）。狭軌の 2 種と組で 16 個。pak128 には狭軌の踏切が無い。

- 道路の踏切（`ami_crossing_<narrow_wood|narrow_ballast>_<道路>`）: 在来線の踏切と同じ絵の作りで、レールの頭と溝の位置だけを狭軌に寄せる。踏板と遮断機の柱は在来線と同じ大きさ（ユーザーの決定、2026-12-15）。絵は道路ごとに 1 枚（`src/ami_crossing_narrow_road_<道路>.png`）で、狭軌の 2 種で共用する。dat の `waytype[0]` は道路、`waytype[1]` は狭軌
- 線路との直角交差（`ami_crossing_<narrow_wood|narrow_ballast>_rail_<線路>`）: 絵はレールだけ（`src/ami_crossing_narrow_rail.png`。ユーザーの決定、同日）。本体は waytype の番号の小さい線路を下、狭軌を上に描くので、狭軌の道床に隠れる線路のレールを中央の道床の幅だけ描き直す（`tools/blender/sheetlib/crossing.py` の `rail_crossing_sheet`）。開閉の絵と雪の絵は同じ
  - dat の `waytype[0]` は線路、`waytype[1]` は狭軌。本体は踏切を `waytype[0]` が番号の小さい方という前提で速さを合わせて選ぶ（`dataobj/crossing_logic.cc` の `get_crossing`）。逆に書くと速さの違う踏切が選ばれ、240 km/h 以上の線路が 160 km/h に下がった。iss の狭軌の交差（`iss_ctn_*`）は逆の順で書かれている
  - 列車が重なる所では、`waytype[1]` の狭軌が優先になる
- 値は在来線の踏切と同じ決め方（両方の way の最高速度、登場年は遅い方、音なし）
- 見本は `ingame/narrow_crossing_sample.nut`（`ingame/catalog.py` も流す）。16 組を狭軌が東西・南北の向き、温暖側と降雪側に敷く。2026-12-15 に `flat_512_left_v64.sve` で 64 タイルすべてが踏切になり速さが下がらないこと、狭軌・道路・在来線の試しの車両が通ることを見た。狭軌の車両は、pak128 の気動車の写しの waytype を変えた試しの物（リポジトリには入れていない）
  - 確認画像: `docs/narrow_crossing_before_after.png`（直す前後）、`docs/narrow_crossing_vehicles.png`（車両が通る所）
