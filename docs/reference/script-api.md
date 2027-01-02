# 本体のスクリプト API（Squirrel）の控え

ゲームの見本（`addons/*/ingame/*.nut`）で、建てた物を確かめるときに使う本体のスクリプト API と、駅の建て方の癖。作業の手順は書かない。

- 本体のソースは、このリポジトリの隣の `simutrans/script/api/`（OTRP の fork）。名前を探すときは、`register_method` や `create_class` の行を `grep` する
- 各項目に確かめた場所と日付を書く。ゲームで動かして確かめたものは「ゲームで確認」と書く

## 1. 貨物

| 使い方 | 意味 | 確かめた場所（日付） |
|---|---|---|
| `foreach (g in good_desc_list_x()) { … }` | 全貨物（`good_desc_x`）を回す。貨物の名前を決め打ちしなくてよい | `script/api/api_obj_desc.cc` の 683〜699 行（`good_desc_list_x`。`_nexti` が `get_next_ware_desc`）。ゲームで確認（2026-11-25） |
| `g.get_catg_index()` | 貨物の分類。0 = 旅客、1 = 郵便、2 = なし、3 以上 = それ以外（貨物） | `api_obj_desc.cc` の 726〜729 行（2026-11-25） |
| `good_desc_x.passenger`・`good_desc_x.mail` | 旅客・郵便 | `api_obj_desc.cc` の 720〜721 行（2026-11-25） |

貨物を「名前の決め打ち」で探すと、pakset によって名前が違い、1 つも引けないまま「受け取らない」と判定して通ってしまう。`good_desc_list_x` を回し、`get_catg_index() > 2` の貨物が 1 つ以上あることを確かめてから、駅が受け取るかを見る。

## 2. 駅（halt）と建物

| 使い方 | 意味 | 確かめた場所（日付） |
|---|---|---|
| `square_x(x, y).get_tile_at_height(z).get_halt()` | そのタイルの駅（無ければ null） | `script/api/api_tiles.cc` の 185 行（`get_halt`）。ゲームで確認（2026-11-25） |
| `halt.accepts_good(good_desc_x)` | その貨物を扱うか（旅客・郵便・貨物とも） | `script/api/api_halt.cc` の 301 行。ゲームで確認（2026-11-25） |
| `halt.get_tile_list()` | 駅のタイルの一覧。`foreach` でも `.len()` でも数えられる | `api_halt.cc` の 360 行。ゲームで確認（`.len()` が 2 を返した。2026-11-25） |
| `halt.get_name()` | 駅の名前。建物の名前ではない | ゲームで確認（2026-11-25） |
| `tile.find_object(mo_building)` | タイルの建物（`building_x`）。停留所・車庫など | `api_tiles.cc` の 168 行、`script/api/api_const.cc` の 254 行（`mo_building`）。ゲームで確認（2026-11-25） |
| `building.get_desc().get_name()` | 建物の `dat` の `name`（例 `ami_road_bus_stop`） | `script/api/api_map_objects.cc` の 615 行（`gebaeude_t::get_tile` を `get_desc` の名前で公開している）。ゲームで確認（2026-11-25）。`get_desc().get_desc()` は無い（「index 'get_desc' does not exist」） |
| `building.get_name()` | 常に `Gebaeude`（建物の種類の名前）で、`dat` の名前ではない | ゲームで確認（2026-11-25） |
| スクリプトで公共事業者として置いた名所の建物の撤去（`tool_remover`、`tile.remove_object`） | どちらも撤去できなかった。公共事業者を渡しても「Der Besitzer erlaubt das Entfernen nicht」（原因は調べていない） | ゲームで確認（2027-01-01、OTRPv64_3_1） |

町の建物（住宅・商業・工業。例 `JPN_com_zk2_*`）は、地図に町が 1 つも無いとスクリプトで建てられない（`No suitable ground` が返る）。町の建物を並べて見本の通りを作るときは、次の順にする。

1. 見本から離れた所に町を作る（`command_x(tool_add_city).work(player_x(1), pos)`）。
2. 建物を建てる（`command_x(tool_build_house).work(player_x(1), pos, "1<向き>名前")`。先頭の `1` は気候を無視する指定）。
3. 撮る前に時間を進めて、建設中の絵を終わらせる（`debug.set_game_speed(64)` で 15〜20 秒）。

確かめた場所: 本体の `simtool.cc` の `tool_build_house_t::work_on_ground`（町の建物で、近い町が無ければ断る。OTRP-KUTAv6、コードの読み。2027-01-01）。ゲームで確認（2027-01-01、OTRPv64_3_1、#2193・#2199）。

次の 2 つの呼び出しは、エラーを返さずにゲームが落ちる。

| 呼び出し | 落ちる理由と避け方 | 確かめた場所（日付） |
|---|---|---|
| `command_x(tool_build_house)` で駅の建物（停留所・付属の建物など。`type=stop`・`extension`・`dock`・`flat_dock`・`depot`）を建てる | 停留所・付属の建物は `command_x.build_station`、車庫は `command_x.build_depot` で建てる。名所の道具は、建てた駅の建物を駅に入れるときに、引数の市（市が無ければ NULL）を駅として読む（ゲームで確かめたのは付属の建物と、停留所の `LKW_Ladezone`〔2027-01-01、OTRP v64_3_1〕。同じ日の #2133 でも、ほかの作者の `Lagerplatz_Sand`〔付属の建物〕と `JHSDF_tower_crane1`〔停留所〕で落ちた） | 本体の `bauer/hausbauer.cc` の `hausbauer_t::build`（`station_building.is_contained` の行。OTRP-KUTAv6 の `8c980d21f`、コードの読み）。ゲームで確認（2026-12-30、OTRPv64、`flat_1024_left_3.sve`、試しの付属の建物） |
| `cursor` も `icon` も無い駅の建物を `command_x.build_station` で建てる | 建てる道具の初期化が、絵の節の有無を確かめずに読む。試しの pak でも `cursor` か `icon` を持たせる（どちらかがあれば節ができる。`descriptor/writer/building_writer.cc`）。メニューに出さないだけなら `icon` を抜いて `cursor` は残す | 本体の `simtool.cc` の `tool_build_station_t::init`（`get_cursor()->get_image_id(0)`。同上、コードの読み）。ゲームで確認（2026-12-30、同上。`cursor` のある版は同じ場所で断りの文が返った） |

ほかの作者の建物は、建てる前に `building_desc_x("名前").get_type()` で種類を見る。1 = 市内の名所、2 = 郊外の名所、34 = 停留所、35 = 駅の付属の建物、37・38・39 = 都市の住宅・商業・工業（本体の `descriptor/building_desc.h` の `building_desc_t::btype`。OTRP-KUTAv6。ゲームでも 1・2・34・35・38 を読んだ。2027-01-01、OTRPv64_3_1、#2211）。34・35 は `tool_build_house` で建てない（上の表）。

`noconstruction=1` の無い建物は、建てた直後は建設中の絵になる。撮る前に時間を進める（[render-tools-quirks.md の 8.2.2](render-tools-quirks.md#822-ゲーム起動画面保存データ敷き方)）。

## 3. 3 タイルの連なりは、端から順に建てる

`command_x.build_station(pl, coord3d, building_desc)` で連なりの停留所（道路の停留所や操車場）を並べるとき、**端から順に建てる**。真ん中を最後に建てる並び（4 → 6 → 5）にすると、5 は片側の駅にしかつながらず、もう片側は別の駅の飛び地になる。

- ゲームで確認（2026-11-25、`addons/ami/ingame/road_stop_sample.nut`（#297 で停留所とともに削除。ADR 0016）、`flat_512_left_v64`）: 4 → 6 → 5 の順で建てると、`halt.get_tile_list().len()` が 2 で、駅の名前が 2 つに分かれた（建設後の画面でも隣り合う 2 つの駅名の札が出た）。4 → 5 → 6 の順で建てると 3 になり、1 つの駅になった（道路 3 種 × 温暖・降雪の 30 か所）
- 原因: 本体は、建てるタイルの周りの駅を way の向く先から順に探し、最初に見つけた 1 つだけにつなげる（`simtool.cc` の `suche_nahe_haltestelle`。OTRP-KUTAv6 の `e963310`、コードの読み。2026-12-23）。つなげたい操作は、端から順に建てて回避する
- 線路を並べた 2 面のホームも同じで、前に建てた面の隣でないタイルから建てると別の駅になる。隣り合う線の順（例 y=1 → 0 → 2 → 3）に建てると 1 つの駅になる（ゲームで確認、2026-12-23、#1173）

## 4. way・標識の desc と信号の状態

| 使い方 | 意味 | 確かめた場所（日付） |
|---|---|---|
| `way_desc_x("名前")` | **pak に無い名前でも null にならない**（中身が空の desc が返る）。`command_x.build_way` に渡すと「No way provided」で失敗する。使えるかは `is_valid()` か、一覧から名前で探して確かめる（[render-tools-quirks.md](render-tools-quirks.md) の #404 の行） | ゲームで確認（2026-11-25、#278。AMI の線路が無い pak256poc だけの起動で、`way_desc_x("ami_rail_ballast") != null` が真になり、`build_way` が失敗した） |
| 無い名前の desc を使った呼び出し（`get_name()`・`get_waytype()`・`command_x.build_way`・`build_wayobj`・`build_bridge`） | どれも例外になる。`run_squirrel` の返りは `{"error":"Call function failed"}` だけで、名前も理由も返らない（理由はゲームのログに、`-debug 2` で起動したときに出る）。`throw "文"` の文も返らない。`try`/`catch` で受けた値は、`command_x` の例外では文、desc のメソッドの例外では null（同じ呼び出しの中で先に `command_x` が例外を出していると、その文が残って返る）。`is_valid()` は使える。名前を知らせるには、`is_valid()` で控えて `catch` の中で**返り値として**返す（`addons/ami/ingame/nut_lib.sh` の `guard_nut`） | ゲームで確認（2026-12-16、#737。`addon_check` の v64 で AMI の pak に無い名前を `run_squirrel` で流し、返りと `-debug 2` のログを見た） |
| 2 点を指して溝をまたぐ橋を架ける（`command_x(tool_build_bridge).work`） | 岸のマスに道が無いうちに架ける。先に通りの道を敷いてあると、空の文字列が返って架からない。架けると、橋の長さに関係なく、端の道が 1 方向で外の隣のマスに道を敷ければ、両端の外のマスに橋と同じ種類の道が 1 マスのびる（`brueckenbauer.cc` の `build_bridge` の「if start or end are single way, and next tile is not, try to connect」）。そこに建物を置くなら `command_x(tool_remove_way).work(pl, c, c, "" + 道の種類)` で撤去する（歩道の橋は `wt_water`、車の通る橋は `wt_road`） | ゲームで確認（2026-12-27、#1619。OTRP v64。橋の無い川のマス、のびた道に建てた旅館の「No suitable ground」） |
| 地下の坂のトンネルを掘る | 坑口を 1 回で指す `command_x(tool_build_tunnel).work(pl, 坑口, 名前)` は山の反対側まで貫く。2 点の形 `work(pl, 始点, 終点, 名前)` を坑口の坂から呼ぶと例外「First click has side effects」になるので、始点は洞道の中のマスにする（枝が掘れる）。行き止まりのマスを `command_x.set_slope(pl, c, slope.all_down_slope)` で下げると坂になり（2 回で 2 段）、下げた高さから先へ掘れる | ゲームで確認（2026-12-28、#1672。OTRP v64、AMI の送電線の洞道。`addons/ami/ingame/power_under_slope_sample.nut`） |
| 橋の上に `command_x.build_wayobj` で張る | 始点・終点の z は橋の床の高さ（pak128 の平地から立ち上がる橋は地面の 2 段上）。違う高さを渡すと、例外にならず空の文字列が返るのに張られない。マスごとに読んで確かめる | ゲームで確認（2026-12-25、#1329。AMI の下路トラスの橋に架線を張った） |
| Ctrl を押した建設をスクリプトで試す（way-object の置き換えなど） | `local t = command_x(tool_build_wayobj); t.set_flags(2); t.work(pl, 始点, 終点, "<名前>")`。2 が Ctrl、1 が Shift。`command_x.build_wayobj` は普通の建設だけで、フラグを渡せない | 本体の `script/api/api_command.cc`（`c0e87f65a`）。ゲームで確認（同じ組の普通と Ctrl の結果が分かれる。2026-12-27、OTRPv64、#1507） |
| `command_x(tool_build_house).work` の成否を見る | 成功は `null`。建物の名前が引けないときは、例外にならず空の文字列 `""` が返る。`v == ""` を成功に含めると、欠けた場面を「ok」と通すので、`v != null` を失敗にする | 本体の `simtool.cc` の `tool_build_house_t::work_on_ground`（`desc==NULL` で `""`。`OTRP-KUTAv6` の `8c980d21f`、コードの読み。2026-12-31、#1965） |
| 名所の建物を 2 点の範囲に置く | `local t = command_x(tool_build_house); t.set_flags(2); t.work(player_x(1), 始点, 終点, "1<向き>名前")`。`set_flags(2)`（Ctrl）が無いと例外「First click has side effects」で 1 つも建たない。向きは `0`〜`3` で固定、`#` は升ごとの乱数 | 本体の `simtool.cc` の `tool_build_house_t::do_work`・`work_on_ground`（`OTRP-KUTAv6`）。ゲームで確認（8×6 の 48 升。2026-12-28、OTRPv64、#1724） |
| `command_x.build_road(pl, 始点, 終点, desc, true, {allow_closed_diagonal=false})` | 閉じた斜めにせず、交差点を敷く。指定しなければ、スクリプトは閉じた斜めを許す（既定が `true`）。`command_x.build_way` はこの指定を受けない（引数が 6 個で固定） | ゲームで確認（2026-12-25、#1310 の撮影）。`script/api/api_command.cc` の `command_build_road`・`command_build_way`（OTRP-KUTAv6 の `c0e87f65a`） |
| 路面表示・道路の上の路面軌道（路面軌道扱いの way）を、曲がりの形の同じ扱いの way の上に敷く（v65） | 閉じた斜めを許す敷き方（`command_x.build_way`、指定の無い `build_road`、手の道具の「斜めの併設を許可」）は、`straight` が真（手では Ctrl）で、元の敷物が曲がりの形で、足す向きがその向きと重ならないとき（1 升の敷き直しは向き 0 なので当たる）、置き換わらず 2 枚目が重なる（`grund.cc` の `get_weg_to_extend` が、v65 は同じ種類の way の数が 2 未満なら足す）。v64_3_1 は置き換わる。`command_x.build_road(…, {allow_closed_diagonal=false})` は、1 升も 2 升のドラッグも両版で同じ結果（置き換わり、向きが残る）。重なった 2 枚は `command_x(tool_remover).work(pl, c)` を 2 回で両方消え（道路は残る）、隣のマスから敷き直せる（`tool_remove_way` に `wt_tram` を渡しても消えない。路面表示の way の `get_waytype()` は `wt_rail`）。AMI のロープウェイの支柱（モノレール型）は、まっすぐな索の上では両版とも置き換わる | ゲームで確認（2027-01-02、#2229。OTRP v64_3_1 と v65）。本体の不具合は [128na/simutrans#85](https://github.com/128na/simutrans/issues/85) |
| ツールの全文の後ろに、確かめの関数をつないで 1 回の `run_squirrel` で流す | 同じ名前の関数は後の定義が勝つ。確かめ側の名前がツールの関数（`ami_one` など）と重なると、ツールが確かめ側の関数を呼んで失敗する。確かめ側はツールに無い名前にする | ゲームで確認（2027-01-02、#2226。`[the index 'get_objects' does not exist]`） |
| `foreach (w in way_desc_x.get_available_ways(wt_rail, st_flat)) { … w.get_name() … }` | 使える way の一覧。線路（`wt_rail`）・道路（`wt_road`）はここで名前を探せる。**路面軌道（`ami_tram`。`waytype=tram_track`）は、`wt_rail`・`wt_tram`・`wt_road` のどの一覧にも出なかった**ので、名前で `way_desc_x` を引く（pak に無いときは `build_way` が失敗する） | ゲームで確認（2026-11-25、#278。AMI の dist/ami.pak で `ami_` で始まる名前を 3 つの一覧から集めた。線路と道路は出て、`ami_tram` は出なかった。本体のコードでは読んでいない） |
| `tile.get_way(wt_rail)` | 道に重ねた路面軌道（`waytype=tram_track`。路面表示 `ami_mark_junction2` など）は `wt_rail` で読める。`wt_tram` は null が返り、敷けていても「無い」と出る | ゲームで確認（2027-01-01、#2081。`pak_dev` の OTRP v64_3_1。信号の交差点の升で `wt_road`=道・`wt_tram`=null・`wt_rail`=`ami_mark_junction2`） |
| `sign_desc_x.get_available_signs(wt_rail)` | 使える信号・標識の一覧（`wt_road` は道路標識）。`d.is_signal()`・`d.get_cost()` が読める（`cost` は dat の値の 100 倍） | ゲームで確認（2026-11-25、#278）。`is_signal` は `api_obj_desc.cc` |
| `command_x.build_sign_at(pl, coord3d, sign_desc)` | 置けたら null、置けなければ文字列を返すこともあるが、**標識が既にある踏切などでは例外「Tool has no effects」を投げる**ので、`try`/`catch` で包む。1 マスに標識は 1 つで、信号と道路標識はどちらを先に置いても同じタイルに置けない | ゲームで確認（2026-11-25、#278。本体の `simtool.cc` の標識の置き方も reviewer が読んだ） |
| `sign_x(x, y, z).get_state()` | 信号の状態（0 = 停止、1 = 進行）。列車が通る間だけ 1 になる | ゲームで確認（2026-11-25、#278。`api_map_objects.cc` の `roadsign_get_state`） |
| `vehicle_desc_x.get_available_vehicles(wt_rail)` の機関車 | 電化が要る機関車（`v.needs_electrification()` が真）は、架線の無い線路では出庫しても動かない（`convoy.get_state()` が 0 のまま）。試しの列車は電化不要の機関車を選ぶ | ゲームで確認（2026-11-25、#278。pak128 の先頭の機関車が `aceG_Head`（電化）で、車庫から動かなかった） |
| 地図を回したときの座標と向き | スクリプトの座標・`ribi`・坂は、地図を回しても元の向きのまま（本体が画面の側との間で変換する）。`coord_to_string(coord(0, 0))` は画面の側の座標を返すので、回した数が分かる（0 回は `0,0`、1 回は右上の端 `x,0`、2 回は `x,y`、3 回は `0,y`）。向きごとに別の物を置くスクリプトは、ここから画面の向きを出す | `script/api_param.cc` の `coordinate_transform_t`、`script/api/api_scenario.cc` の `koord_to_string_intern`（OTRP-KUTAv6、コードの読み）。ゲームで確認（2026-12-23、#1171。OTRP v64 で画面の回すボタンを押し、3 つの向きを読んだ。`addons/ami/script_tools/verify_signal.py`） |

## 5. 車両を止めて撮る

| 使い方 | 意味 | 確かめた場所（日付） |
|---|---|---|
| `debug.set_game_speed(0)` と `debug.set_game_speed(1)` | 車両をほぼ止めて、動かし直せる。`0` は完全には止めず、倍率を等速の 1/16（画面下の表示は `T=0.06`）に落とす（本体は `speed * 16` を時間の倍率にし、倍率が 0 以下になると 1 にする）。ゲームの時刻の進みは下の `ticks` の行のとおり約 1/20。`1` で等速に戻る。落とした間は `gui.jump`・撮影ができる | ゲームで確認（#567、2026-12-09、#607、2026-12-09。OTRP v64。列車・道路車両を橋の上で止めて撮り、`1` で動き出した）。`script/api/api_control.cc` の `set_game_speed` |
| 踏切・跳ね橋の手前で車両を待たせて撮る | 手前の升に駅（停留所）を建て、編成の 1 つ目の予定を「積載 100% まで待つ」（`schedule_entry_x(駅, 100, 0)`）にする。車庫は手前側の端に置く。車両は手前の升で止まったままになるので、橋が上がる（船が升に来る）まで待って `set_game_speed(0)` で撮る | ゲームで確認（#1398・#1403、2026-12-26。OTRP v64） |
| `world.get_time().ticks` | ゲームの時刻（ticks）。`set_game_speed` が効いたかを、間をあけて 2 回読んだ差で測れる。1 秒あたりに直すときは、読みの間隔をゲームの外の時計で測る（`sleep 1` をはさんで `mcp_client.py` を 2 回起動すると、実際の間隔は約 1.4 秒になる） | ゲームで確認（2026-12-10、#637。OTRP v64、`flat_512_left_v64`、`frames_per_second = 25`。MCP の同じプロセスから約 10 秒あけて 3 回ずつ読み、`time.monotonic` で割った。読み込んだ直後（`T=1.00`）は 1 秒あたり 998〜1001、`set_game_speed(0)` の間（`T=0.06`）は 50.9〜51.1、`(1)` で戻した後（`T=1.00`）は 997〜999）。本体は経過の実時間（ms）× 倍率 / 16 を整数に切り捨てて足す（`simintr.cc` の `interrupt_check`）ので、倍率 16 では 1 秒に約 1000、倍率 1 では上限が 62.5 で、1 回の端数が切り捨てられる分さらに遅い（呼ぶ間隔は描画の間隔で、25 fps を保つように調整される。40 ms 前後なら 1 回に 2 で、実測の 51/s は約 39 ms にあたる。コードの読みからの計算）。#614 の実測（約 80 と約 1600）は、間隔を測らずに 1 秒とした値で、実際は 1 秒より長かったと考えられる（当時の間隔は記録が無い） |
| 走っている車を、撮る範囲に来たところで止める | `foreach (c in world.get_convoy_list()) { local p = c.get_pos(); … }` で位置を数え、`set_game_speed(4)` で 1 秒進めては `set_game_speed(0)` で止めて、範囲に入るまで繰り返す。物の下を通る車（門など）も、範囲をその升にすれば待てる見込み（この形では試していない）。歩行者は 17 章の撮り方 | ゲームで確認（2027-01-02、#2220。通りの中ほどの升に 2 台そろうまで 1〜7 回） |
| `debug.pause()` | `debug` の API には**解除が無い**。撮影のために使わず、止めるときは上の `set_game_speed(0)` を使う。画面の一時停止ボタンを `gui.click` すれば解除できた（v64、2027-01-01、#2136 の作業で確認） | `script/api/api_control.cc` の `pause_game`（コードの読み）。解除はゲームで確認 |
| `local sch = schedule_x(wt_air, entries); sch.flags = 128;`（航空機の垂直離着陸。OTRP v65 から） | 予定の画面の「垂直に離着陸する」と同じ。`change_schedule` で渡る。v65 より前の版では立てない | 本体 `script/api/api_schedule.cc` の `flags` と `dataobj/schedule.h` の `VERTICAL_TAKE_OFF_LANDING`（`feature/vtol-stack-8-enable`）。OTRP v65 の先行ビルドで、滑走路の無い 1 升の停留所との離着陸と、保存・読み直しの後も残ることを確認（2026-12-30、#1858） |

## 6. 高さ指定のタイルと、10000 命令で中断した呼び出しの返り値

| 使い方 | 意味 | 確かめた場所（日付） |
|---|---|---|
| `tile_x(x, y, z)` | その高さにタイルが無いと、**地面のタイルが返る**（null でも無効でもない）。高架の道路を数えるときに使うと、下の地面の道路まで数える | 保存データの高架（`ami_scan` が数えた 34 マスのうち、高架の下の地面の道路が 7）。ゲームで確認（2026-12-21、AMI #1043）。本体の説明（`api_tiles.cc` の 142 行）も「無ければ地面のタイル」 |
| `square_x(x, y).get_tile_at_height(z)` | その高さのタイルだけ。無ければ null（`is_valid()` を呼ぶ前に null を見る） | `simplan.h` の `get_boden_in_hoehe`（`api_tiles.cc` の 387 行）。同じ数え方で下の地面の道路が 0。ゲームで確認（2026-12-21） |
| スクリプトツールの `work` が 1 回 10000 命令を超える | 呼び出しは中断され、続きは次の更新で動く。**中断した呼び出しが同期で返す文は、前の呼び出しの残りになる**（`script/script.cc` の `intern_call_function` は中断のとき返り値を取り除いて "suspended" を返し、`simtool-scripted.cc` の `tool_exec_script_t::work` は `static plainstring res` を返す）。終わったときの返り値は、`exec_script_base_work_callback`（`intern_resume_call` → `intern_call_callbacks`）で後から出る経路がある | コードの読み（2026-12-21）。画面のクリックでは、前の呼び出しの文が残る形は再現していない。2026-12-23（#1171、OTRP v64、`ami_place_signal`。6 車線の十字で約 34,000 命令）の画面のクリックでは、分かれて動いても信号機が全部置け、断る理由の文の窓も出た（窓は数秒で閉じる）。スクリプトの側から直す手は見つかっていない（先頭でわざと中断させても、同期で返る文が古いことは変わらない） |

## 7. 車庫を建てる・車庫から出す

| 使い方 | 意味 | 確かめた場所（日付） |
|---|---|---|
| `building_desc_x.get_building_list(building_desc_x.depot)` | 車庫だけではない。停留所・駅の建物・港も同じ一覧で返る（AMI では `ami_stop_rotary_*`・`ami_tollgate_*`・`ami_tram_platform*`・`ami_rail_yard`）。`waytype` や名前の接頭辞だけで選ぶと停留所に当たり、`build_depot` が「No depot provided」で失敗する。**車庫は名前で選ぶ**。名前を決め打ちにできないときは `d.get_type() == building_desc_x.depot` でも絞る。並びは貨物の種類・容量・レベル・名前の順なので、pak128 と AMI を入れた状態では waytype の先頭は車庫だが、pak に依る | `bauer/hausbauer.cc` の `get_list`（`depot` も `station_building` を返す）・`compare_station_desc`。ゲーム（OTRP v64、pak128 と AMI の pak）で一覧と `get_type()` を出して確認（2026-12-24、#1249） |
| `command_x.build_depot(pl, pos, depot_desc)`（路面軌道の車庫） | 併用軌道の車庫は道路のマスに建たない（way が 2 本あるマスは「Tile not empty.」）。見本では車庫の手前のマスから道路を敷く | `simtool.cc` の `tool_build_depot_t::tool_depot_aux`（`has_two_ways()`。OTRP-KUTAv6 の f201998、コードの読み。2026-12-22）。作り方の例は `addons/ami/ingame/tram_platform_sample.nut`（#1092） |
| `depot.start_convoy(pl, cnv)` | 後ろに連結が要る車両（`can_be_last()` が偽）は、1 両のままだと車庫から出ない。**シングルプレイでは、出庫しなくても `start_convoy` は true を返す**。最後尾になれる車両（`get_successors()` から選ぶ）まで足してから出し、直後に `cnv.is_in_depot()` が偽かを見る（出た編成は同じ呼び出しの中で車庫を離れる。行き先が 1 つだけで別の車庫のときは、そちらの車庫へ移るので真のまま） | `simdepot.cc` の `start_convoi`・`can_start_convoi`（`pruefe_alle()` が偽なら出さない）・`simconvoi.cc` の `convoi_t::pruefe_alle`・`start`、`simconvoi.h` の `in_depot`・`script/api/api_command.cc` の `param<call_tool_init>::push`（ネットワークでなければ true。OTRP-KUTAv6 の f201998、コードの読み。2026-12-22）。作り方の例は `tram_platform_sample.nut` の `start_convoy`（#1092） |
| pak128 の `JNR_D51` を車庫に足す | 炭水車（`JNR_tender_S`）は本体が自動で付ける。続けて自分でも足すと炭水車が 2 両になり、`start_convoy` は true を返すのに出庫しない | `addon_check`（v64）の写しで、車庫の中の編成の車両を `get_vehicles()` で読んで確かめた（`ingame/yard_gallery_sample.nut`。2026-12-29、#1849） |
| 高架の上で車両を走らせる | 高架の way の端に車庫を建てられるので、台地を作らずに出庫できる | ゲームで確認（OTRPv64、2026-12-28、#1767。[記録](../records/2026-12-28_ami-scenic-power-line-high.md)） |

## 8. 台地へ上る坂を作る

| 使い方 | 意味 | 確かめた場所（日付） |
|---|---|---|
| `command_x.set_slope(pl, pos, 値)`（持ち上げたタイルの隣を坂にする） | 値は台地の側で決まる。1 段は、台地の北のタイルが 4・南が 36・西が 12・東が 28。2 段は、西が 24・東が 56。段数が合わない値だと段差ができて way がつながらない | ゲームで確認（OTRPv64。南北の 1 段と東西の 1・2 段を敷いて撮った。2026-12-23、#1145）。南北の 1 段の作り方の例は `addons/ami/ingame/suspended_sample.nut` の S の区画 |
| 坂（階段）にするマスは、way を敷く前に坂にする | way か送電線があるマスは、つながりが 1 方向の端で、坂の向きがその way と合うときしか坂にできず、ほかは「Tile not empty.」で断られる。階段は坂にしてから歩道を敷く | 本体 `simtool.cc` の `tool_setslope_t::tool_set_slope_work`（c0e87f65a の読み）。直線の途中の歩道が断られることはゲームで確認（OTRP v64、2026-12-26、#1447 の `ingame/station_city_sample.nut` のデッキの階段） |

## 9. 地図を回す

| 使い方 | 意味 | 確かめた場所（日付） |
|---|---|---|
| `gui.click(1103, 16)`（画面の上の回すボタン） | 地図を 90 度回す。位置はツールバーの並びに依るので、押すたびに `coord_to_string(coord(0, 0))` で向きを確かめる（スクリプトの座標は回しても同じ場所を指す）。`command_x` では回せない（`GENERAL_TOOL` 以外は断られる） | ゲームで確認（2026-12-23、#1182。OTRP v64・1400x900 と 1600x1000）。幅 2400 の画面では `gui.click(1104, 15)`（2026-12-27、OTRP v64）。回す `gui.click` と同じ `run_squirrel` の中で `coord_to_string` を読むと、回る前の値が返る。次の呼び出しで反映される（2027-01-01、#2124。OTRP v64_3_1、1600x1000）。`addons/ami/script_tools/verify_signal.py`、`script/api/api_command.cc` の `command_constructor` |
| `world.get_attraction_list()` で名所の建物を数える | 一覧の先頭の 1 件は、建物の先頭のマスかを確かめずに返る。地図を回すと、複数のマスの同じ建物が 2 回数えられることがある。件数は、位置（建物の先頭のマス）や升で重なりを除いて数える | 本体の `script/api/get_next.cc`（最初の 1 件）と `script/api/api_world.cc` の `get_next_attraction_base`（コードの読み）。2×2 の建物で件数が増え、升は減らないのをゲームで確認（2027-01-02、OTRPv64_3_1、#2234） |

## 10. ゲームの設定値を変える（高度な設定の画面）

先にスクリプトの `settings.set_…` を探す（`script/api/api_settings.cc`。`foot_path_weight` などには口がある。コードの読み、2026-12-24）。口が無い設定（`allow_merge_distant_halt` など）は、画面を `gui.click` で操作して変える。下の表の `foot_path_weight` は、反映の時を `settings.get_…` で読めるので試しに使った。

| 使い方 | 意味 | 確かめた場所（日付） |
|---|---|---|
| `gui.open_dialog_tool(27)` | 「高度な設定」の画面を開く（タブは「全般」。`DIALOG_SETTINGS`） | `simmenu.h`（OTRP-KUTAv6、コードの読み）。ゲームで確認（2026-12-24、#1211。OTRP v64） |
| 「経路」のタブを `gui.click` → 右のスクロールバーを `gui.drag` → 数値の欄の右の矢印を `gui.click` | 値を 1 段上げる（`foot_path_weight` は 24 → 32 → 64 → 128 と倍の段で上がった）。#1181 の作業者は `allow_merge_distant_halt` をこの手順で変えた。座標は撮った絵で確かめる | ゲームで確認（2026-12-24、#1211） |
| 開いてスクロールした直後の 1 回目の `gui.click` | 効かないことがある。押すたびに撮って、欄の値が変わったのを確かめる（変わらなければもう一度） | ゲームで確認（2026-12-24、#1211。撮影 3 枚で、1 回目は変わらず 2 回目で変わった） |
| 画面を閉じる（左上の × を `gui.click`） | **ここで設定に反映される**。開いている間は `settings.get_foot_path_weight()` が前の値のまま（欄の表示は新しい値）で、閉じると新しい値になる | `gui/settings_frame.cc` の `infowin_event`（`WIN_CLOSE` で `read` する。OTRP-KUTAv6、コードの読み）。ゲームで確認（2026-12-24、#1211） |

## 11. 1 升の道を敷く、呼び出しをまたぐ値

| 使い方 | 意味 | 確かめた場所（日付） |
|---|---|---|
| `tool_build_way` で 1 升だけの道 | 始点と終点が同じだと敷けない（空文字が返る）。2 升敷いて、1 升を `command_x(tool_remove_way).work(pl, c, c, "" + wt_air)` で撤去する（`wt_air` は滑走路の例。道の種類に合わせる） | ゲームで確認（滑走路。2026-12-24。[pak256 の game-check.md](https://github.com/128-bit-net/pak256/blob/56e706c01c04e27cef9555d3a62b850112c69ffc/docs/game-check.md)） |
| 根のテーブルに置いた変数 | 次の `run_squirrel` に残らない（使うと `Call function failed`）。編成は番号を返して控え、次の呼び出しで `world.get_convoy_list()` から番号で探す | 同上 |
| 空港の道（`wt_air`）を 1 升だけ別の道に敷き直す | `command_x.build_way(pl, a, a, desc, true)` は、まっすぐの升の向きは残るが、曲がり・T 字の升の向きが消える。曲がりは `command_x.build_road(pl, a, a, desc, true, {allow_closed_diagonal=false})` で向きが残る（T 字は欠ける）。`tool_build_way` の 1 升は何もしない | ゲームで確認（2026-12-30、OTRP v64。`ami_place_taxiway_shoulder`） |
| 1 升の道の撤去 `command_x(tool_remove_way).work(pl, c, c, "" + wt_air)` | 隣の升のその向きのつながりも消える。向きが 0 の升は撤去できないことがあった | ゲームで確認（2026-12-30、OTRP v64） |
| 道の上に別の道を敷く | 下の道の向き（ribi）が新しい道の升に残る | ゲームで確認（2026-12-30、OTRP v64） |

## 12. 引退した車両

| 使い方 | 意味 | 確かめた場所（日付） |
|---|---|---|
| `vehicle_desc_x.get_available_vehicles(wt)` | 設定「引退した車両も買える」（`obsolete_vehicles_allowed`）が有効だと、引退した車両も返す。引退したかは desc の `is_retired(time)` で読む | `script/api/api_obj_desc.cc` の `get_available_vehicles` と `is_retired` の登録（OTRP-KUTAv6、コードの読み。2026-12-24） |

## 13. 地面の飾り（ground_obj）を植える

| 呼び方 | 挙動 | 根拠 |
|---|---|---|
| `command_x(tool_build_groundobj).work(pl, pos, "100<名前>")` | pak に無い名前を渡すと exe が落ちる（エラーは返らない）。先に `makeobj list` で名前を確かめる | 本体の `simtool.cc` の `tool_plant_groundobj_t::work` が、名前の引けなかった NULL を読む（OTRP-KUTAv6 の c0e87f65a）。ゲームで確認（2026-12-25、OTRP v64.1。`100cactus000_0` は植わり、pak128 に無い `100bushes` は落ちた。#1325） |
| 木を植える `command_x(tool_plant_tree).work(player_x(1), tile, "11,<名前>")` | 地図の設定で木が無効（`flat_1024_left_3.sve`）のとき、公共事業者でない呼び出しは `Trees disabled!` を返す。`player_x(1)` を渡した呼び出しでも、`mcp_client.py` を `--player-nr 1` を付けずに流すと返った。付けると植わる。坂の升（角の坂も）にも植わる | 本体の `simtool.cc` の `tool_plant_tree_t::work`（`get_tree_distribution()==TREE_DIST_NONE && !player->is_public_service()`。OTRP-KUTAv6）。ゲームで確認（2027-01-02、OTRP v64_3_1、#2280） |

## 14. 道具のエラーの窓は時間で消える

| すること | 挙動 | 根拠 |
|---|---|---|
| 道具が断ったかを窓で確かめる | 窓は時間がたつと消える（`w_time_delete`）。`gui.click` の直後に続けて撮り、間に長い待ちを挟まない | 本体の `simtool.cc` の `open_error_msg_win`、`gui/simwin.cc`（`MESG_WAIT` を数え下げて閉じる。OTRP-KUTAv6 の c0e87f65a、コードの読み、2026-12-26）。ゲームで確かめたのは pak256（[game-check.md](https://github.com/128-bit-net/pak256/blob/bfdf5259607dd2a694cb0d3c958943b0b4951b76/docs/game-check.md)・[PR 1191](https://github.com/128-bit-net/pak256/pull/1191)、2026-12-25） |

## 15. 月を進めて季節の絵を見る

AMI の撮影では `MONTH=<1〜12>`（`ingame/month_wait.py`。使い方は [AMI の README](../../addons/ami/README.md#導入と検証)）で、下の手順をまとめて行える。スクリプトから月を直に変える手段は無い。画面の年送りの道具（`tool_step_year`）も、`command_x` は「Invalid tool called」で断る（`GENERAL_TOOL` 以外は作れない。`script/api/api_command.cc` の `command_constructor`。OTRPv64 のゲームで確認、2026-12-30）。`debug.set_game_speed(30)` のように速くして、`world.get_time().month`（0〜11）が狙いの月になるまで待ち、`set_game_speed(1)` に戻す。季節の絵の描き直しは少し後になるので、数秒待ってから撮る。速さを戻す前に待つと、待ちの間も速いまま先の月へ進む（下の実測の 200 倍の場合は 1 秒に約 0.4 か月で、5 秒待つと約 2 か月。例の 30 倍ならずっと小さい。この割り算は #1515 の計算で、待ちそのものは測り直していない）。200 倍では 30 秒で 12 か月進んだ（ゲームで確認。2026-12-26、#1461。OTRP v64、`flat_1024_left_3.sve`、1 か月 = 524288 ticks）。月と季節の対応は本体の `simworld.cc` の `month_to_season`（12〜3 月が冬、4〜5 月が春、6〜9 月が夏、10〜11 月が秋。コードの読み）。

## 16. 高架の way を高さ固定で敷く

| 呼び方 | 挙動 | 根拠 |
|---|---|---|
| `command_x(tool_build_way).work(pl, 始点, 終点, "<名前>,1,0,0,0,1,0,1")` | 引数の最後の `1` が高さ固定。高さは始点の高さ + 高架の段（+ 4 番目の値の段の指定）で、地面の坂に沿わない。終点は平面の位置だけが使われる。経路の地面がその高さに届くか隙間が足りないと、空文字で断られる（低い所を始点にすると起きやすい）。高い台を始点にする | 本体の `simtool.cc` の `tool_build_way_t::is_fixed_height_mode`・`calc_fixed_height` と `bauer/wegbauer.cc` の経路の探索（OTRP-KUTAv6 の c0e87f65a、コードの読み）。ゲームで確認（OTRPv64、2026-12-26、#1493。懸垂式モノレールを 22 マス渡し、車両が往復した） |
| `command_x.build_road` などの表の引数の `height_offset` | 既定の高架の高さ（pak128 は 2 段）に足す段数。2 にすると地面から +4。道具の窓の「height offset」と同じ値 | 本体の `script/api/api_command.cc` の `height_offset` と `simtool.cc` の `calc_fixed_height`（OTRP-KUTAv6 の c0e87f65a、コードの読み）。ゲームで確認（OTRPv64、2026-12-28、#1767。[記録](../records/2026-12-28_ami-scenic-power-line-high.md)） |
| 高架の way に、架線などの way-object を敷く | 座標の z は、地面の高さでなく way のある段にする（#1918 の地図では z=2）。z=0 を渡すと何も出ず、エラーも出ない | #1918 の作業者のゲームでの確認（OTRP v64_3、2026-12-30。[#1897 のコメント](https://github.com/128na/simutrans-addon-dev/issues/1897) に報告がある） |
| 高架の way の上に置く標識を、画面で手で押す | 地面でなく way の高さを押す。地面を押すと「ここには信号機を設置できません」になる | ゲームで `gui.click` で確認（OTRPv64、2026-12-28、pak128 の等倍。地面の 32px 上。#1767。[記録](../records/2026-12-28_ami-scenic-power-line.md)） |

## 17. 歩行者を道に出す

歩行者（`pedestrian_t`）は道路だけを歩き、歩道（`waytype=water`）の上は歩かない。町の建物から客が生まれたとき、その建物の隣の道に出る（設定の `random_pedestrians` が有効なとき）。

| すること | 書き方・結果 | 確かめた場所 |
|---|---|---|
| 歩行者の出る通りを作る | 道路を引き、`command_x(tool_add_city).work(player_x(1), 位置)` で町を作り、道路の脇に `command_x(tool_build_house).work(player_x(1), 位置, "10<建物の名前>")` で住宅・商店を建てる。`debug.set_game_speed(30)` で 1〜2 分進めると、通りに数人ずつ出る | 本体の `simcity.cc`・`vehicle/pedestrian.cc`（`c0e87f65a`）。ゲームで確認（2026-12-27、OTRPv64、#1507） |
| 歩行者のいるマスを撮る | `tile.find_object(mo_pedestrian)` でマスを探し、見つけたら `debug.set_game_speed(0)` で遅くしてから撮る | ゲームで確認（同上） |
| 住宅の名前を指定する | スクリプトの `building_desc_x` に町の住宅の種類は無い（`city_res` は存在しない）。pak128 の名前（`RES_00_08` など）を直に `"10RES_00_08"` の形で渡す | ゲームで確認（2026-12-27、OTRPv64、#1622） |
| 名所の建物（`type=cur`）だけの通りに歩行者を出す | AMI の町家・茶屋・土産物屋は名所の建物で、市に入らないので歩行者が出ない。通り沿いにいったん市の建物（pak128 の `COM_09_22` など）を置いて時間を進め、`set_game_speed(0)` で止めてから `tool_remover` で撤去して置き直すと、歩行者は道に残る。市の建物を置くと、市が道を市の道に替えて家も建てるので、`build_way(…, true)` で敷き直し、増えた建物を撤去する。手本は `addons/ami/ingame/shotengai_scene.nut`・`shotengai_shops.nut` | ゲームで確認（2027-01-02、OTRPv64_3_1、`flat_1024_left_3`、#2220） |
| 市の建物（`building_desc_x`）を種類とレベルで選ぶ | `building_desc_x.city_com` は無く、`building_desc_x` にレベルを読むメソッドも無い。名前を直に渡す。pak の中の名前は `cityhouses.com.all.pak` などを読んで調べる | 本体 `script/api/api_obj_desc.cc` の読みと、ゲームで「the index 'city_com' does not exist」を確認（2027-01-02、#2220） |
| 市を大きくする | `command_x(tool_change_city_size).work(player_x(1), 町の位置, "60")` は通った。`"800"` を渡すとゲームの応答が止まった | ゲームで確認（60 は 2027-01-02、#2220。800 は #2200 の作業で、#2220 の本文に記録。OTRPv64_3_1） |

## 18. 海と港の場面を作る

建物と停留所の建つ所の決まりは [way-addon.md の「建物」](way-addon.md#建物車庫停留所名所)。下はどれも OTRPv64、2026-12-27、`flat_1024_left_3.sve` で確かめた（#1592）。場面の例は `addons/ami/ingame/harbor_sample.nut`。

| すること | 書き方・結果 |
|---|---|
| 海を作る | 格子の点を 1 段下げてから、`command_x(tool_change_water_height).work(player_x(1), 位置, "1")` を当てる。下げた範囲の縁の 1 マスが海岸の坂になる。掘り残した点（2×2 点で 1 マス）は突堤・小島になる |
| 敷けたかを確かめる | `build_way`・`build_wayobj` などは、返りが成功（空文字か `null`）でも何も置かないことがある（坂に沿う向きの歩道など）。タイルを読んで確かめる |
| `command_x.build_way` で滑走路・エプロン（`wt_air`）を、道路のあるタイルを通る線に引く | 返りは空文字で、例外にならないまま、線の全部が敷かれない（道路の手前のタイルにも置かれない）。敷けた時の返りは `null` | ゲームで確認（2027-01-01、OTRPv64_3_1、`flat_1024_left_3.sve`。AMI の `ami_apron` と `ami_road_local`。[#2083](https://github.com/128na/simutrans-addon-dev/issues/2083)） |
| 船揚場の斜路 | 歩道の舗装を海岸の 1 段の坂へ下ろすと、石段にならず斜路の絵になる |
| 砂浜を海まで敷く | 歩道の舗装（白砂は `ami_sidewalk_gravel_white`）は、海岸の坂に沿う向き（東西の海岸なら東西）では敷けない。列ごとに、平らな升から坂の升へ下る向き（南北）に引くと、海まで砂が続く（2027-01-01、OTRPv64_3_1、#2211）。直線の坂は 4 方向とも敷けるが、角の坂の升（本体の坂の値 37・39・31・13 と 3・27・9・1）には敷けない（2027-01-01、#2216） |
| 船の車庫 | 海岸の坂を通って海へ出る水路 1 本の行き止まり（平らなマス）に建ち、船が海へ出られる。開けた海のマスに会社 0 で置くと「Depots must be built on flat dead-end way tiles!」で断られた（1 か所。理由は調べていない） |
| 降雪の台地に森を植える | 極地の気候のままでは `tool_forest` を流しても木が植わらない。植える間だけ `command_x.change_climate_at` で `cl_tundra` にし、植えた後に戻すと、木は残り雪の絵になる |
| 種類の違う道の T 字 | 後から敷いた道の絵になる。幹線の絵を通すときは、枝の道を先に敷く |
| 停留所の名札 | 撮影にも写る。スクリプトで消す方法は見つけていない |

## 19. 地下の表示と、停留所の名前の確かめ

| すること | 書き方・結果 | 確かめた場所 |
|---|---|---|
| 地下の表示に切り替える | 地下表示の道具はスクリプトに無い。`gui.open_dialog_tool(7)`（表示設定）で窓を開き、`--capture` で座標を見ながら「マップ表示設定」のタブと「地下表示モード」を `gui.click` する（日本語・704×560 の窓で (87,75) と (15,127)）。もう 1 度押すと戻る | ゲームで確認（2026-12-27、OTRPv64、#1622） |
| 停留所の名前に景観の建物の名前を出す | 町が無い地図では、隣に建物があっても「land stop 1 stop」になる。先に `tool_add_city` で町を作る | 本体の `simhalt.cc` の `create_name`（`origin/OTRP-KUTAv6`）。ゲームで確認（同上） |

## 20. 敷く呼び出しと台本の決まり

| 使い方 | 意味 | 確かめた場所（日付） |
|---|---|---|
| `command_x.build_way` の第 5 引数 `straight` | `true` は Ctrl を押したドラッグと同じ（直線で引く。Ctrl で変わる敷き替えの決まりもそのまま当たる）。`false` は Ctrl なし | 本体の `script/api/api_command.cc` の `build_way`（フラグ 2 = Ctrl）と `simtool.cc` の `tool_build_way_t::calc_route`（OTRP-KUTAv6 の `8c980d21f`、コードの読み、2026-12-30） |
| Squirrel の変数の名前に `base` を使う | 予約語なので、台本の構文エラーになる | ゲームで確認（2026-12-27、OTRPv64、#1594） |
| `command_x.build_station` の向きの引数 | ribi（`dir` の値）を渡す | ゲームで確認（同上） |
| `command_x.build_station` で AMI の搭乗待合（`ami_airport_lounge`）を建てる向き | 駐機場がある側の ribi を渡す（待合が駐機場の西なら東 = 2） | 台本 `addons/ami/ingame/airport_international_sample.nut`。ゲームで確認（OTRPv64、2026-12-28、#1768） |
| 同じマスに、同じ速さの way-object を重ねて建てる | Ctrl を押さない建設（`command_x.build_wayobj`）では置き換わらない（前の物が残る） | ゲームで確認（同上） |
| `command_x.build_bridge`（始点と終点）と `command_x.build_bridge_at`（端の 1 点） | `build_bridge` は Ctrl を押して架けた形で、高い橋を先に選ぶ（岸の上に坂を作って上げる）。`build_bridge_at` は道の端を 1 回押して架けた形（Ctrl なし）。橋の上の way の違いは [AMI の道路の作り](../../addons/ami/docs/objects/road.md) | 本体の `script/api/api_command.cc` の `build_bridge`（フラグ 2 = Ctrl）・`build_bridge_at`（0）、`simtool.cc` の `tool_build_bridge_t::do_work`、`bauer/brueckenbauer.cc` の `find_end_pos` の `high_bridge`（OTRP-KUTAv6 の `c0e87f65a`、コードの読み）。岸の坂はゲームで確認（2026-12-27、OTRPv64、#1594） |
| 曲がりの升（本線の端で折り返した角など）から、まだ無い向きへ `build_way` する | 向きは足されず、同じ升に 2 本目の別の道ができて本線とつながらない（`has_two_ways` が真。車が車庫から出られなかった）。`command_x.build_way` の `straight` が `true` だと、閉じた斜めを許すため。本線の外へ伸ばす枝（車庫の枝など）は、本線と 1 本で敷く | `boden/grund.cc` の `get_weg_to_extend`（曲がり 1 本の升に、重ならない向きを足すと 2 本目を作る）と `bauer/wegbauer.cc` の `build_road`・`build_track`（v64_3、コードの読み）。症状はゲームで確認（`flat_1024_left_3.sve`、2026-12-29、#1849。`suburb_road_gallery_sample.nut` の車庫の枝） |
| 同じ升を端にする 2 本の `build_way` で三差路を作る | 同じ種類の道が 1 升に 2 本重なり（`has_two_ways` が真）、三差路がつながらない絵になることがある。通る側を先に 1 本で敷き、枝をその升まで敷くとつながる | ゲームで確認（`get_way_dirs_masked`。2026-12-29、OTRPv64、#1866。`temple_town_sample.nut`） |
| 道の升に歩道（水路の waytype）を重ねて敷く | 踏切になる。AMI の道どうしでない踏切は、`pack/gallery_page.py` が名前を組み立てられず失敗する | ゲームで確認（2026-12-29、#1866。高速の IC の参道） |
| 市の建物を置いた後に月を進める | `city_x.set_citygrowth_enabled(false)` を呼んでも、置いた商店が pak128 の住宅に、道が市の道に変わることがある（原因は確かめていない）。撮る前に建て直す | ゲームで確認（2026-12-29、OTRPv64、#1866。`ingame/bay_town_after.nut` が 15 升を直した） |
| 1 行に複数の呼び出しがある行の途中に `//` コメントを足す | コメントは行末まで効くので、後ろの呼び出しが黙って消える（返り値は `ok` のまま）。コメントは独立した行に書く | `addons/ami/ingame/` の台本で起きた（2026-12-29、#1849 の前の作業。この行では再現させていない） |
| `command_x(tool_plant_tree)` で木を 1 本植える | 木の分布が「無し」の設定の地図では、公共事業者でないと「Trees disabled!」が返る。`work()` に `player_x(1)` を渡しても台本を流しているプレイヤーで実行されるので（`game.sh` の RUN は 0）、公共事業者で植えるには MCP を `--player-nr 1` で流す（[way-addon.md](way-addon.md) の木の項） | 本体の `script/api/api_command.cc`（`get_my_player` があれば引数のプレイヤーを使わない）と `simtool.cc` の `NOTICE_NO_TREES`（コードの読み）。`player_nr` 0 で「Trees disabled!」はゲームで確認（`flat_1024_left_3.sve`、2026-12-29、#1849） |
| プレイヤー 0 のまま、種類を絞って木を植える | 森の道具（`tool_forest`）を 2×2 で使う（南東の 1 マスに 1〜数本植わる）。種類は選べないので、気候を一時的に替え、要らない種類や枯れた樹齢（480 か月超）があれば `tool_remover` で升を空けて植え直す。最後に升を読み返し、植わっていなければ失敗にする | ゲームで確認（同上。`ingame/pass_gallery_sample.nut` の `tree()`） |
| 排気の煙の粒（`get_type()` が 3〜5）が撮る画像に無いことを台本で確かめる | 画面に写る範囲の全部を、地面の上下の高さ（`get_tile_at_height`）まで数える。狭い範囲の地面の升（`get_ground_tile`）だけでは、端の車と高架・橋の車の煙を落とし、0 と返っても写る | ゲームで確認（2026-12-30、OTRPv64、#1849。`grade_separation_gallery_sample.nut` の範囲が画像より狭く、2 か所に写った） |
| `depot_x.append_vehicle` で車両を足す | 要る車両（蒸気機関車の炭水車など）が自動で付き、足した数より両数が増えることがある | ゲームで確認（2026-12-29、#1849。`yard_gallery_sample.nut` の `JNR_D51`） |

## 21. 地図の物を数えるときに漏れる物

| 物 | 挙動と数え方 | 根拠 |
|---|---|---|
| 車庫の中の編成の車両 | タイルの物にならないので、`tile_x::get_objects` を回しても出ない。`world.get_convoy_list()` の編成の `get_vehicles()`（`vehicle_desc_x` の並び）で名前を読む。保存して開き直した後も出る | 本体の `simdepot.cc` の `append_vehicle`（タイルに置かない。OTRP-KUTAv6 の c0e87f65a）。`addons/ami/ingame/save_compare.sh` を v1.18 → v1.18.1 の pak で流し、ロープウェイの車両 2 両が前後で出た（2026-12-27、#1637） |
| 送電線の電線（`powerline_x`） | `get_desc` が無く、`get_name` はどの種類も「Leitung」。種類は script から読めないので、升の位置で数える。公開ページの「使った物」（`addons/ami/ingame/gallery_used.nut`）では、テーマが敷いた名前を `gallery_shots.sh` の `POWERLINES` で渡す（2026-12-29、#1849）。開くときに pak に名前の無い送電線は、ログに「Unknown powerline <名前> replaced by <名前>」の警告が出て、代わりの送電線になる | `obj/leitung2.h` の `get_name`、`obj/leitung2.cc` の `leitung_t::rdwr`、`script/api/api_map_objects.cc`（OTRP-KUTAv6 の c0e87f65a、コードの読み。2026-12-27、#1637） |
| 踏切（`mo_crossing`）と橋脚（`get_type()` が 20） | `get_desc` が無い。踏切の名前は、同じマスの 2 本の way の名前から組み立てる（`addons/ami/pack/gallery_page.py` の `crossing_name`。AMI の道どうし（水路の暗渠は `get_way(wt_water)`）のときだけ）。橋脚は橋の床の desc で数える | ゲームで確認（2026-12-29、#1824。`addon_check` の v64） |

## 22. 建設の窓の名前の絞り込みと、メニューからの開き方

| 物 | 挙動 | 根拠 |
|---|---|---|
| 絞り込みの欄に打った語 | Enter を押すか、ほかの窓へ移ったときに一覧に効く。内部の名前と訳した名前の部分一致で、大文字と小文字を区別しない。文字を打つ口はスクリプトに無い | `gui/components/gui_textinput.cc`（`call_listeners`）、`gui/curiosity_edit.cc`、`gui/infra_edit.cc` の `is_name_ok`、`script/api/api_gui.cc`（手元の OTRP、コードの読み。2026-12-29、#1830） |
| 欄がある窓と版 | 名所の建物（`dialog_tool[21]`）の欄は遅くとも OTRP v62_5_2 から。way（37）・wayobj（38）・駅（39）・標識（40）の窓は v63_4 から。本家の trunk の `curiosity_edit`・`way_builder_frame` には無い | タグ `v62_5_2`・`v63_3`・`v63_4`・`v64`〜`v64_3` のソース（teamhimeh/simutrans）と simutrans/simutrans の master（コードの読み。2026-12-29、#1830） |
| pak128 の `menuconf.tab` で開ける窓 | 名所の建物は地図の編集ツール。way の窓はメインのツールバーの王冠のボタン（`toolbar[0][22]=dialog_tool[37]`。pak128 2.10.1・2.10.3 にあり、2.8.2 のタグには無い。simutrans/pak128 の `pak128.prototype/config/menuconf.tab`、コードの読み）。`dialog_tool[37]=38,F7` の行は、同じキーの先の行が勝つので読まれず、F7 は効かない。wayobj・駅・標識の窓は割り当てが無い（下の行のスクリプトツールで開ける） | pak128 の `menuconf.tab` と `dataobj/tabfile.cc` の `tabfileobj_t::put`（F7 はコードの読み）。王冠のボタンで開くことはゲームで確認（`gui.click`。2026-12-29、#1830。`addon_check` の v64_3） |
| スクリプトツールから窓を開く | `gui.open_dialog_tool(38)`（wayobj）・`39`（駅）・`40`（標識・信号）は、配るスクリプトツールの `init` の中からも呼べる。地図を押さず、道具を選んだだけで開く。`init` が false を返せば、ふつうの道具を選んでいるときは替わらない。1 クリックのスクリプトツールは 1 つの実体（`general_tool[TOOL_EXEC_SCRIPT]`）に読み込むので、直前がスクリプトツールだと、選択中の実体が新しい道具の中身に替わる（地図を押すと新しい道具の `work` が呼ばれる）。3 つは初めは同じ場所に重なって開く（ずらした位置は本体が覚える）。`gui.open_dialog_tool` はタグ `v64` にある（本家は無し） | `script/api/api_gui.cc`（`export_gui`）・`simworld.cc`（`local_set_tool`）・`gui/script_tool_frame.cc`（`item_action`）のコードの読み。開くことと、直前がスクリプトツールのときに地図を押すと新しい道具の `work` が呼ばれることはゲームで確認（2026-12-29、#1851。`addon_check` の v64_3・pak128） |

## 23. スクリプトツールが黙って選ばれないとき・一時停止

| 物 | 挙動 | 根拠 |
|---|---|---|
| ゲームのフォルダの `script/tool_base.nut` か `script/script_base.nut` が無い | 配るスクリプトツールが、画面に何も出さずに選ばれず、直前の道具のままになる（照会の道具なら、地図を押すとマスの詳細の窓が開く）。`ami_place_taxiway_shoulder` と `ami_place_auto` で同じ。読み込めたときは、カーソルが虫眼鏡からショベルカーに変わる。ログを有効にすると `simu.log` に `load_base_script: error [Reading / compiling script failed]` が残る。`script/` を本家 125.0.1 の配布版にすると敷けた。OTRP v65 の Windows 版の配布物は実行ファイルだけで `script/` は入っていない | 公式の v65 の exe と AMI v1.22 で再現（`flat_1024_left_3.sve`、画面の操作と同じ経路。2027-01-01、#2204）。黙って終わり、直前の道具が残るのは `simworld.cc` の `local_set_tool`（タグ `v65`、コードの読み） |
| 一時停止中に `ami_place_taxiway_shoulder` で押す | 路肩が一部だけ敷かれ、解除すると残りが敷かれる。途中で止まる理由は未確認 | 同上（2027-01-01、#2204。OTRP v65） |
| ゲームのフォルダのパスに ASCII でない文字がある | OTRP v65 の Windows 版は `script/*.nut` を読めず、2 つのファイルがあってもスクリプトツールが選ばれない。`ß` と日本語（`日本語`・`表示`）で確かめた | 公式の v65 の exe で、同じファイルのままフォルダ名だけを変えて再現（シナリオの起動。`ß`、2027-01-01、#2204）。日本語のフォルダは、上流 `OTRP-KUTAv6` の `f1ff28fd3` を組んだ実行ファイルで確かめた（上流の PR [teamhimeh/simutrans#891](https://github.com/teamhimeh/simutrans/pull/891)。2027-01-02 の時点で未マージ）。本体の `squirrel/sqstdlib/sqstdio.cc` の `sqstd_fopen` が UTF-8 のパスをふつうの `fopen` に渡す（タグ `v65`、コードの読み）。ツールも同じ読み込みの処理を通る（コードの読み）。本体の issue: [128na/simutrans#81](https://github.com/128na/simutrans/issues/81) |
| スクリプトツールのフォルダ（`tool/<名前>/`）の名前に ASCII でない文字がある | フォルダの名前も半角の英数字だけにする。日本語などだと、上のとおり `tool.nut` が読めず、読み込めないツールを選ぶとゲームが落ちる見込み | 本体の `simtool-scripted.cc` の `exec_script_base_t::load_script` が、読み込みに失敗しても先へ進む（コードの読み。本体の issue [128na/simutrans#82](https://github.com/128na/simutrans/issues/82)。落ちることは、構文エラーの `tool.nut` で本体の側が再現） |
