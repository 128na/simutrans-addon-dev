// 商店街の場面（#2220）の仕上げ。通りの両側の仮の建物を撤去して、店を並べる（後の通りには交番も置く）。
// 市の建物を置くと市が道を市の道に替えて家を建てるので、道を敷き直し、AMI でない建物を撤去する。
// shotengai_scene.nut と shotengai_cars.nut の後、時間を進めて歩く人を出してから、時間を止めて流す。
// 使い方: PORT=<番号> NUT=ingame/shotengai_shops.nut bash ingame/game.sh RUN（雪は SNOW=1）
local OX = 200;
local OY = 300;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local pub = player_x(1);
local report = "";
function c(x, y) { return coord3d(OX + x, OY + y, gz(OX + x)); }
function row(by, y, rot, names) {
  foreach (i, n in names) {
    if (n == ".") continue;
    local p = c(1 + i, by + y);
    local e = command_x(tool_remover).work(pub, p);
    if (e != null && e != "") report += "remove " + (1 + i) + "," + (by + y) + ": " + e + "\n";
    e = command_x(tool_build_house).work(pub, p, "1" + rot + n);
    if (e != null) report += "house " + n + " " + (1 + i) + "," + (by + y) + ": " + e + "\n";
  }
}

local MP = "ami_town_machiya_plaster";
local MB = "ami_town_machiya_board";
local ML = "ami_town_machiya_low";
local TE = "ami_town_shop_teahouse";
local SV = "ami_town_shop_souvenir";

// 道を shotengai_scene.nut と同じに敷き直す（表の通りを最後に）
function way(by, n, x0, y0, x1, y1) {
  local e = command_x.build_way(pl, c(x0, by + y0), c(x1, by + y1), way_desc_x(n), true);
  if (e != null) report += "way " + n + " " + x0 + "," + (by + y0) + ": " + e + "\n";
}
foreach (by in [0, 30]) {
  way(by, "ami_road_narrow_paved", 0, -8, 0, 8);
  way(by, "ami_road_narrow_paved", 15, -8, 15, 8);
  way(by, "ami_road_narrow_paved", -7, -4, 22, -4);
  way(by, "ami_road_narrow_dirt", -7, 4, 22, 4);
  way(by, "ami_road_narrow_paved", -10, 0, 0, 0);
  way(by, "ami_road_narrow_paved", 15, 0, 25, 0);
  way(by, "ami_sidewalk_tile_road", 0, 0, 15, 0);
  // 市が建てた建物を撤去する（道の上の車庫は残す）
  for (local x = -10; x <= 25; x++) {
    for (local y = -8; y <= 8; y++) {
      if (y == 0) continue;
      local b = square_x(OX + x, OY + by + y).get_ground_tile().find_object(mo_building);
      if (b != null && b.get_desc().get_name().find("ami_") != 0) {
        local e = command_x(tool_remover).work(pub, c(x, by + y));
        if (e != null && e != "") report += "remove " + x + "," + (by + y) + ": " + e + "\n";
      }
    }
  }
}

// x=1〜14。北は正面が見える側、南は裏が見える側。南の x=1 は門の足元を見せるために空ける
foreach (by in [0, 30]) {
  row(by, -1, 0, [MP, SV, TE, MB, SV, TE, ML, MP, SV, ML, TE, MB, ML, by == 30 ? "ami_civic_koban" : MP]);
  row(by, 1, 2, [".", TE, ML, MP, SV, MB, TE, ML, SV, MP, ML, TE, MB, SV]);
}
return report == "" ? "ok" : report;
