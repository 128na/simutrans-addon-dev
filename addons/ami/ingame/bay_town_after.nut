// bay-town の後始末（ingame/gallery_shots.sh が夏まで進めた後に流す）。進む間に市が駅前の商店を pak128 の家に建て替え、
// 道を市の道にすることがあるので、建て直す。座標は bay_town_sample.nut と同じ原点。返り値は「ok 直した数」か、直せなかった升。
local OX = 200;
local OY = 300;
local pub = player_x(1), pl = player_x(0), report = "", fixed = 0;
local MID = ["COM_01_19", "COM_00_22", "COM_11_29", "COM_01_17", "COM_06_22", "COM_01_21", "COM_05_20", "COM_01_23", "COM_10_25", "COM_05_23", "COM_07_22"];
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
for (local y = -13; y <= 7; y++) for (local x = -44; x <= 44; x++) {
  local w = tile(x, y).get_way(wt_road);
  if (w != null && w.get_desc().get_name().find("CityRoad") == 0) { command_x.build_way(pl, g(x, y), g(x, y), way_desc_x("ami_road_local"), true); fixed++; }
  local b = tile(x, y).find_object(mo_building);
  if (b == null || b.get_desc().get_name().find("RES_") != 0) continue;
  command_x(tool_remover).work(pub, g(x, y)); fixed++;
  local n = MID[((x + 101) * 7919 + (y + 89) * 104729) % 100003 % MID.len()];
  command_x(tool_build_house).work(pub, g(x, y), "10" + n);
  local a = tile(x, y).find_object(mo_building);
  if (a == null || a.get_desc().get_name() != n) report += n + " " + x + "," + y + " ";
}
return report == "" ? "ok " + fixed : "check " + report;
