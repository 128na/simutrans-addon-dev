# 本体のスクリプト API（Squirrel）の控え

ゲームの見本（`addons/*/ingame/*.nut`）で、建てた物を確かめるときに使う本体のスクリプト API と、駅の建て方の癖。作業の手順は書かない。

- 本体のソースは `E:\addon_dev\simutrans\script\api\`（OTRP の fork）。名前を探すときは、`register_method` や `create_class` の行を `grep` する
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

## 3. 3 タイルの連なりは、端から順に建てる

`command_x.build_station(pl, coord3d, building_desc)` で連なりの停留所（道路の停留所や操車場）を並べるとき、**端から順に建てる**。真ん中を最後に建てる並び（4 → 6 → 5）にすると、5 は片側の駅にしかつながらず、もう片側は別の駅の飛び地になる。

- ゲームで確認（2026-11-25、`addons/ami/ingame/road_stop_sample.nut`（#297 で停留所とともに削除。ADR 0016）、`flat_512_left_v64`）: 4 → 6 → 5 の順で建てると、`halt.get_tile_list().len()` が 2 で、駅の名前が 2 つに分かれた（建設後の画面でも隣り合う 2 つの駅名の札が出た）。4 → 5 → 6 の順で建てると 3 になり、1 つの駅になった（道路 3 種 × 温暖・降雪の 30 か所）
- 原因は、本体の駅の建て方の読みでは未確認（推測: 建てるタイルに隣り合う駅が複数あるとき、つなげるのは 1 つだけ）。つなげたい操作は、端から順に建てて回避する

## 4. way・標識の desc と信号の状態

| 使い方 | 意味 | 確かめた場所（日付） |
|---|---|---|
| `way_desc_x("名前")` | **pak に無い名前でも null にならない**（中身が空の desc が返る）。`command_x.build_way` に渡すと「No way provided」で失敗する。使えるかは `is_valid()` か、一覧から名前で探して確かめる（[way-addon.md](way-addon.md) の #404 の行） | ゲームで確認（2026-11-25、#278。AMI の線路が無い pak256poc だけの起動で、`way_desc_x("ami_rail_ballast") != null` が真になり、`build_way` が失敗した） |
| `foreach (w in way_desc_x.get_available_ways(wt_rail, st_flat)) { … w.get_name() … }` | 使える way の一覧。線路（`wt_rail`）・道路（`wt_road`）はここで名前を探せる。**路面軌道（`ami_tram`。`waytype=tram_track`）は、`wt_rail`・`wt_tram`・`wt_road` のどの一覧にも出なかった**ので、名前で `way_desc_x` を引く（pak に無いときは `build_way` が失敗する） | ゲームで確認（2026-11-25、#278。AMI の dist/ami.pak で `ami_` で始まる名前を 3 つの一覧から集めた。線路と道路は出て、`ami_tram` は出なかった。本体のコードでは読んでいない） |
| `sign_desc_x.get_available_signs(wt_rail)` | 使える信号・標識の一覧（`wt_road` は道路標識）。`d.is_signal()`・`d.get_cost()` が読める（`cost` は dat の値の 100 倍） | ゲームで確認（2026-11-25、#278）。`is_signal` は `api_obj_desc.cc` |
| `command_x.build_sign_at(pl, coord3d, sign_desc)` | 置けたら null、置けなければ文字列を返すこともあるが、**標識が既にある踏切などでは例外「Tool has no effects」を投げる**ので、`try`/`catch` で包む。1 マスに標識は 1 つで、信号と道路標識はどちらを先に置いても同じタイルに置けない | ゲームで確認（2026-11-25、#278。本体の `simtool.cc` の標識の置き方も reviewer が読んだ） |
| `sign_x(x, y, z).get_state()` | 信号の状態（0 = 停止、1 = 進行）。列車が通る間だけ 1 になる | ゲームで確認（2026-11-25、#278。`api_map_objects.cc` の `roadsign_get_state`） |
| `vehicle_desc_x.get_available_vehicles(wt_rail)` の機関車 | 電化が要る機関車（`v.needs_electrification()` が真）は、架線の無い線路では出庫しても動かない（`convoy.get_state()` が 0 のまま）。試しの列車は電化不要の機関車を選ぶ | ゲームで確認（2026-11-25、#278。pak128 の先頭の機関車が `aceG_Head`（電化）で、車庫から動かなかった） |

## 5. 車両を止めて撮る

| 使い方 | 意味 | 確かめた場所（日付） |
|---|---|---|
| `debug.set_game_speed(0)` と `debug.set_game_speed(1)` | 車両をほぼ止めて、動かし直せる。`0` は完全には止めず、倍率を等速の 1/16（画面下の表示は `T=0.06`）に落とす（本体は `speed * 16` を時間の倍率にし、倍率が 0 以下になると 1 にする）。ゲームの時刻の進みは下の `ticks` の行のとおり約 1/20。`1` で等速に戻る。落とした間は `gui.jump`・撮影ができる | ゲームで確認（#567、2026-12-09、#607、2026-12-09。OTRP v64。列車・道路車両を橋の上で止めて撮り、`1` で動き出した）。`script/api/api_control.cc` の `set_game_speed` |
| `world.get_time().ticks` | ゲームの時刻（ticks）。`set_game_speed` が効いたかを、間をあけて 2 回読んだ差で測れる。1 秒あたりに直すときは、読みの間隔をゲームの外の時計で測る（`sleep 1` をはさんで `mcp_client.py` を 2 回起動すると、実際の間隔は約 1.4 秒になる） | ゲームで確認（2026-12-10、#637。OTRP v64、`flat_512_left_v64`、`frames_per_second = 25`。MCP の同じプロセスから約 10 秒あけて 3 回ずつ読み、`time.monotonic` で割った。読み込んだ直後（`T=1.00`）は 1 秒あたり 998〜1001、`set_game_speed(0)` の間（`T=0.06`）は 50.9〜51.1、`(1)` で戻した後（`T=1.00`）は 997〜999）。本体は経過の実時間（ms）× 倍率 / 16 を整数に切り捨てて足す（`simintr.cc` の `interrupt_check`）ので、倍率 16 では 1 秒に約 1000、倍率 1 では上限が 62.5 で、1 回の端数が切り捨てられる分さらに遅い（呼ぶ間隔は描画の間隔で、25 fps を保つように調整される。40 ms 前後なら 1 回に 2 で、実測の 51/s は約 39 ms にあたる。コードの読みからの計算）。#614 の実測（約 80 と約 1600）は、間隔を測らずに 1 秒とした値で、実際は 1 秒より長かったと考えられる（当時の間隔は記録が無い） |
| `debug.pause()` | **元に戻せない**。撮影のために使わず、止めるときは上の `set_game_speed(0)` を使う | `script/api/api_control.cc` の `pause_game`（コードの読み。ゲームでは動かしていない） |

## 6. 最前面を奪わずに起動して撮る

スクリプトの API ではなく、本体の起動と撮影の癖。起動のしかたは `addons/ami/ingame/launch_min.py`。

| 事実 | 意味 | 確かめた場所（日付） |
|---|---|---|
| GDI 版は窓を作った後に `ShowWindow(hwnd, SW_SHOW)` を呼ぶ | 起動する側の `STARTUPINFO`（`STARTF_USESHOWWINDOW`）の `wShowWindow` がこの呼び出しを置き換える。指定なしは窓が出た直後に最前面を奪う。`7`（`SW_SHOWMINNOACTIVE`）は最小化して奪わない（後で窓を `SW_SHOWNOACTIVATE` で戻すと 704x560 になり、撮影の大きさも変わらない）。`4`（`SW_SHOWNOACTIVATE`）は奪わないが手前に重なる（小さい試し窓で確認） | `sys/simsys_w.cc` の `create_window`。ゲームで確認（#654、2026-12-12、OTRP v64、Windows 11） |
| `capture_screen` は内部の画面バッファを読む | 最小化していても撮れ、ゲームの時間も等速で進む（10.26 秒で `ticks` が 10253 増えた） | `display/simgraph16.cc` の `display_snapshot`。ゲームで確認（#654、2026-12-12） |
| `-screensize` を付けないときの大きさは 704x560 | 起動のしかたに関係ない | `simmain.cc` の `disp_width = min(704, res.w)`（コードの読み）。最小化の起動の撮影は 704x560（2026-12-12） |
| 最小化の起動では実機のマウスが届かない | 左上の道具の帯の吹き出しが撮影に写る。`gui.click(-10000000, -10000000)`（画面の外）で消える。`config/simuconf.tab` の `show_tooltips = 0` はテーマ（`themes/*.tab`）の指定が後から上書きするので効かない | ゲームで確認（#654、2026-12-12）。`gui/gui_theme.cc` の `show_tooltips` |
