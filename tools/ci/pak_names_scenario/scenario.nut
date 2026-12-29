// 登録された物の名前を出すだけの scenario（tools/ci/check_pak_load.py が使う。#245・#1843）。
// check_pak_load.py は、このファイルの前に `expected <- [["<種類>", "<名前>"], ...]` を足して起動する。
// 出力は、名前を 1 つずつ本体に引けたら「PAKHAS <種類> <名前>」、道具の一覧に出る物は「PAKNAMES <種類> <名前>」の行。種類は makeobj list の種類名（way・way-object・tunnel・bridge・roadsign・building・vehicle）。
// 年表（timeline）が有効かを「PAKNAMES timeline <on|off>」の行で出す（年表が有効だと一覧が絞られるので、check_pak_load.py が有効なら失敗にするのに使う）。最後に「PAKNAMES done」を出す（check_pak_load.py が終わりの合図に使う）。地図 empty-16x16.sve は、128na/simutrans の 0ef69091f の tests/automated-tests/empty-16x16.sve の写し（Simutrans 本体と同じ Artistic License）。
map.file = "empty-16x16.sve"
scenario.short_description = "pak names"
scenario.author = "simutrans-addon-dev"
scenario.version = "0.1"
function get_rule_text(pl) { return ttext("x") }
function get_goal_text(pl) { return ttext("x") }
function get_info_text(pl) { return ttext("x") }
function get_result_text(pl) { return ttext("x") }
function is_tool_allowed(pl, tool_id, wt) { return true }

local done = false
local dumped = false

// 種類ごとの、名前で物を引くクラス（crossing は本体に API が無い）
local classes = { "way": way_desc_x, "way-object": wayobj_desc_x, "tunnel": tunnel_desc_x, "bridge": bridge_desc_x,
                  "roadsign": sign_desc_x, "building": building_desc_x, "vehicle": vehicle_desc_x }

function dump() {
  if (done) return
  done = true
  // 一覧は年表（timeline）で絞られる。年表が有効だと intro_year が先の物が出ないので、有効かを出して、検査の側で失敗にする
  print("PAKNAMES timeline " + (world.use_timeline() ? "on" : "off"))
  local wts = [wt_road, wt_rail, wt_water, wt_monorail, wt_maglev, wt_tram, wt_narrowgauge, wt_air, wt_power]
  foreach (wt in wts) {
    foreach (st in [st_flat, st_elevated, st_tram, 64]) {  // 64 はトンネルの中だけの way（#477。本体に定数は無い）
      foreach (d in way_desc_x.get_available_ways(wt, st)) print("PAKNAMES way " + d.get_name())
    }
    foreach (d in wayobj_desc_x.get_available_wayobjs(wt)) print("PAKNAMES way-object " + d.get_name())
    foreach (d in tunnel_desc_x.get_available_tunnels(wt)) print("PAKNAMES tunnel " + d.get_name())
    foreach (d in bridge_desc_x.get_available_bridges(wt)) print("PAKNAMES bridge " + d.get_name())
    foreach (d in sign_desc_x.get_available_signs(wt)) print("PAKNAMES roadsign " + d.get_name())
    foreach (d in vehicle_desc_x.get_available_vehicles(wt)) print("PAKNAMES vehicle " + d.get_name())
  }
  // 駅・車庫・桟橋・駅の拡張の建物は、どの種類を渡しても同じ一覧（station_building）が出る
  foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) print("PAKNAMES building " + d.get_name())
  // 名所の建物（AMI の盛土の建物は type=cur。#372）は、駅の一覧には出ない
  foreach (bt in [building_desc_x.attraction_land, building_desc_x.attraction_city]) {
    foreach (d in building_desc_x.get_building_list(bt)) print("PAKNAMES building " + d.get_name())
  }
  dumped = true
}

// 名前を 1 つずつ引く。道具の一覧に出ない物（アイコンの無い way など）も、読めていれば引ける。
// 1 回の呼び出しで全部引くと、命令の数の上限で中断されて終わらないので、ステップごとに少しずつ引く
local next = 0
function is_scenario_completed(pl) {
  if (!dumped || next > expected.len()) return 0
  for (local n = 0; n < 100 && next < expected.len(); n++, next++) {
    local e = expected[next]
    if (classes[e[0]](e[1]).is_valid()) print("PAKHAS " + e[0] + " " + e[1])
  }
  if (next == expected.len()) {
    next++
    print("PAKNAMES done")
  }
  return 0
}

function start() { dump() }
function resume_game() { dump() }
