// 見た目だけ 1 車線の高速道路（#802）の見本: SIS の 1lane と AMI の帯（ami_road_expressway_lane_front・_back）を並べ、外寄せ・内寄せの 2 通りを敷く。
// SIS の pak（way.SIS_ExpressWay_1lane_01_ot.pak）は、game.sh の EXTRA_PAKS で写しのゲームにだけ入れる（検証用のフォルダには置かない）。
// 手前側（F）の帯はタイルの手前の縁、奥側（B）は奥の縁に寄る。手前は南北の線で +x 側、東西の線で +y 側（ゲームで SIS と同じに出ることを確かめた）。
//   外寄せ = 帯が外の縁に寄る（間にすき間）: 南北は F が +x 側のタイル、東西は F が +y 側のタイル
//   内寄せ = 帯が内の縁に寄って接する（白線 2 本）: 南北は F が -x 側のタイル、東西は F が -y 側のタイル
// 4 つの組（SIS 外寄せ・SIS 内寄せ・AMI 外寄せ・AMI 内寄せ）を、組 k の原点 (14*k, 0) に置く。1 組に 2 つの区画:
//   南北（原点から y=0〜8。真ん中の 3 タイルが 1 段の丘）: 線は x=1 と x=2
//   東西（原点から (0, 14) 〜 (9, 14) の東西。両端が行き止まり、平ら）: 線は y=15 と y=16
// 撮る場所（SPOTS）: 南北は (14*k+2, 4)、東西は (14*k+5, 16)。降雪側（x>=512）は高さ 8 の台地で、高さで雪になる。
// game.sh の OX が行頭の local OX を置き換える（function gz は置き換えず、台地に敷けるかを見るだけ）。返り値の先頭が ok なら全部敷けた。
local OX = 20;
local OY = 20;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local report = "";
function c(x, y, z = 0) { return coord3d(OX + x, OY + y, z + gz(OX + x)); }
function wy(n) { local d = way_desc_x(n); if (!d.is_valid()) { report += "missing way " + n + "\n"; return null; } return d; }
local SF = wy("SIS_E_RG1_01F"), SB = wy("SIS_E_RG1_01B");
local AF = wy("ami_road_expressway_lane_front"), AB = wy("ami_road_expressway_lane_back");
// 南北の線（丘つき）
function ns(w, x) {
  if (w == null) return;
  command_x.set_slope(pl, c(x, 4), slope.all_up_slope);
  command_x.set_slope(pl, c(x, 3), 4);
  command_x.set_slope(pl, c(x, 5), 36);
  if (command_x.build_way(pl, c(x, 0), c(x, 8), w, true) != null) report += "build_failed ns " + x + "\n";
}
// 東西の線（平ら）
function ew(w, x0, y) {
  if (w == null) return;
  if (command_x.build_way(pl, c(x0, y), c(x0 + 9, y), w, true) != null) report += "build_failed ew " + y + "\n";
}
// 組: f・b = 手前側・奥側の way、outer = 外寄せか
function group(k, f, b, outer) {
  local o = 14 * k;
  // 南北: 外寄せは F が +x 側、内寄せは F が -x 側
  ns(outer ? b : f, o + 1); ns(outer ? f : b, o + 2);
  // 東西: 外寄せは F が +y 側、内寄せは F が -y 側
  ew(outer ? b : f, o, 15); ew(outer ? f : b, o, 16);
}
group(0, SF, SB, true);
group(1, SF, SB, false);
group(2, AF, AB, true);
group(3, AF, AB, false);
return report == "" ? "ok\n" : "check\n" + report;
