local OX = 20;
local OY = 20;
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function img(x, y) { local w = tile(x, y).get_way(wt_rail); return w == null ? -1 : w.get_image_id(); }
local out = "";
// 参考の T字（列: 枝 E(nse)・W(nsw)・N(new)・S(sew)）
local ref = [];
foreach (j, val in [0, 1, 2, 3, 4]) { local a = []; foreach (k in [0,1,2,3]) a.append(img(5 + k * 6, 72 + j * 5)); ref.append(a); out += "ref pin" + val + " E,W,N,S: " + a[0] + " " + a[1] + " " + a[2] + " " + a[3] + "\n"; }
// 形ごとの分岐のタイルの枝の向き（参考の列）。-1 は十字
local COL = [3, 2, 0, 1, 0, 3, -1];
local NAMES = ["S1", "S2", "S3", "S4", "Y_E", "Y_S", "X"];
foreach (row in [0,1,2,3,4,5]) {
  out += "row" + row + ":";
  foreach (col, k in COL) {
    local x = 5 + col * 11, y = 5 + row * 11;
    local id = img(x, y);
    local w = tile(x, y).get_way(wt_rail);
    local o = tile(x, y).find_object(mo_wayobj);
    local kind = "?";
    if (k >= 0) foreach (j in [0,1,2,3,4]) if (ref[j][k] == id) { kind = "pin" + j; break; }
    out += " " + NAMES[col] + "=" + id + "(" + kind + " dirs " + (w == null ? "-" : w.get_dirs()) + " " + (o == null ? "-" : "obj") + ")";
  }
  out += "\n";
}
return out;
