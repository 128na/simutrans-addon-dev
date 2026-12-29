// AMI の斜めの大型の誘導路の見本（#1825）。行 0 = T 字 8 向き（列 0〜3 は画面の縦の斜め、4〜7 は横の斜め）、
// 行 1 = 直線の誘導路が斜めを横切る形（T 字 2 つ）、行 2 = エプロン版（周りをエプロンで埋める）。区画は 14×14、原点 (OX, OY)。
// 検証用の flat_1024_left_3.sve に敷く（SNOW=1 で降雪側）。返り値は ok か、敷けなかった理由
local pl = player_x(0);
local out = "";
function at(ox, oy, p) { return coord3d(ox + p[0], oy + p[1], gz(ox)); }
function path(ox, oy, name, pts) {
  local d = way_desc_x(name);
  if (!d.is_valid()) return name + " missing\n";
  local s = "";
  for (local i = 1; i < pts.len(); i++) {
    local e = command_x.build_way(pl, at(ox, oy, pts[i-1]), at(ox, oy, pts[i]), d, false);
    if (e != null) s += name + " " + pts[i-1][0] + "," + pts[i-1][1] + ": " + e + "\n";
  }
  return s;
}
function stair(x, y, s1, s2, n) {
  local r = [[x, y]];
  for (local i = 0; i < n; i++) { local s = (i % 2 == 0) ? s1 : s2; x += s[0]; y += s[1]; r.append([x, y]); }
  return r;
}
function line(j, d, n) {
  local r = [];
  for (local i = 0; i <= n; i++) r.append([j[0] + d[0] * i, j[1] + d[1] * i]);
  return r;
}
local E = [1, 0], W = [-1, 0], S = [0, 1], N = [0, -1];
local OX = 20;
local OY = 60;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local T = "ami_taxiway_large", A = "ami_taxiway_large_apron";
local SB = "ami_taxiway_shoulder_back", SF = "ami_taxiway_shoulder_front";
local OB = "ami_taxiway_shoulder_outer_back", OF = "ami_taxiway_shoulder_outer_front";
local CASES = [["v", [4, 4], W], ["v", [4, 4], S], ["v", [5, 4], E], ["v", [5, 4], N],
               ["h", [4, 8], E], ["h", [4, 8], S], ["h", [4, 7], W], ["h", [4, 7], N]];
function diag(ox, oy, k, name, n = 11) { return path(ox, oy, name, k == "v" ? stair(1, 1, E, S, n) : stair(1, 10, E, N, n)); }
function branch(ox, oy, name, j, d) {
  local s = path(ox, oy, name, line(j, d, 5));
  local side = d[0] != 0 ? [[0, -1], SB, [0, 1], SF] : [[-1, 0], SB, [1, 0], SF];
  foreach (k in [0, 2]) {
    local a = side[k];
    s += path(ox, oy, side[k + 1], [[j[0] + d[0] * 2 + a[0], j[1] + d[1] * 2 + a[1]], [j[0] + d[0] * 5 + a[0], j[1] + d[1] * 5 + a[1]]]);
  }
  return s;
}
// 行 0: T 字 8 向き
foreach (col, c in CASES) {
  local ox = OX + 14 * col, oy = OY;
  out += diag(ox, oy, c[0], T);
  out += branch(ox, oy, T, c[1], c[2]);
}
// 行 1: 直進の横切り
foreach (col, c in [["v", [4, 4], W, E], ["h", [4, 8], W, E]]) {
  local ox = OX + 14 * col, oy = OY + 14;
  out += diag(ox, oy, c[0], T);
  out += path(ox, oy, T, [[0, c[1][1]], c[1]]);
  out += path(ox, oy, T, [c[1], [11, c[1][1]]]);
}
// 行 2: エプロン版（周りをエプロンで埋める。誘導路の升はよけて敷き、つながないようにする）
foreach (col, c in [["v", [4, 4], W], ["h", [4, 8], S]]) {
  local ox = OX + 14 * col, oy = OY + 28;
  local d = c[0] == "v" ? stair(1, 1, E, S, 11) : stair(1, 10, E, N, 11), br = line(c[1], c[2], 4);
  out += path(ox, oy, A, d) + path(ox, oy, A, br);
  local used = {};
  foreach (p in d) used[p[0] + "_" + p[1]] <- true;
  foreach (p in br) used[p[0] + "_" + p[1]] <- true;
  for (local y = 0; y < 13; y++) {
    local from = 0;
    for (local x = 0; x <= 13; x++) {
      if (x == 13 || (x + "_" + y) in used) {
        if (x - from >= 2) out += path(ox, oy, "ami_apron", [[from, y], [x - 1, y]]);
        from = x + 1;
      }
    }
  }
}
gui.close_all_windows();
return out == "" ? "ok" : out;
