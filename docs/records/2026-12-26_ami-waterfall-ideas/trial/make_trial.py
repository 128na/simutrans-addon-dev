"""試しの dat（way 2 種・建物 2 種）を書いて makeobj で pak にし、ゲームに敷く nut を書く（#1531）。

    python3 make_trial.py <シートのあるフォルダ> <作業用の出力先>
way は「平らな所 = 岩の岸の谷川、坂 = 滝」の 1 つの物。平らな所の絵は 2 種で同じ"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
STREAM = ["ns", "ew", "s", "w", "n", "e", "-", "sw", "nw", "ne", "se", "nse", "new", "nsw", "sew", "nsew"]
OFF = "-64,-32"
os.makedirs(OUT, exist_ok=True)
for k, name in (("a1", "ami_ravine_fall"), ("a2", "ami_ravine_cascade")):
    t = [f"# #1531 の試し。配らない", "obj=way", f"name={name}", "copyright=AMI (CC BY 4.0)", "intro_year=1900", "intro_month=1", "retire_year=2999", "retire_month=1",
         "waytype=water", "cost=40000", "maintenance=500", "topspeed=20", "system_type=0", f"icon=> stream.0.0", f"cursor=stream.0.0,{OFF}"]
    for s in (0, 1):
        t += [f"image[{r}][{s}]=stream.{s}.{c},{OFF}" for c, r in enumerate(STREAM)]
        for c, d in enumerate((12, 9, 3, 6)):
            t += [f"imageup[{d}][{s}]=fall_{k}.{s}.{c},{OFF}", f"imageup2[{d}][{s}]=fall_{k}.{s}.{c + 4},{OFF}"]
    open(f"{HERE}/{name}.dat", "w").write("\n".join(t) + "\n")
for k, name in (("b1", "ami_rock_cliff"), ("b2", "ami_rock_field")):
    t = ["# #1531 の試し。配らない", "obj=building", f"name={name}", "copyright=AMI (CC BY 4.0)", "type=cur", "intro_year=1900", "intro_month=1", "retire_year=2999", "retire_month=1",
         "dims=1,1,4", "passengers=0", "chance=0", "noconstruction=1", "needs_ground=1", "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", "cost=1000"]
    t += [f"backimage[{c}][0][0][0][0][{s}]=rock_{k}.{s}.{c},{OFF}" for c in range(4) for s in (0, 1)]
    open(f"{HERE}/{name}.dat", "w").write("\n".join(t) + "\n")
for f in os.listdir(SRC):
    if f.endswith(".png"):
        shutil.copy(os.path.join(SRC, f), OUT)
dats = sorted(f for f in os.listdir(HERE) if f.endswith(".dat"))
AMI = os.path.join(HERE, "..", "..", "..", "..", "addons", "ami", "src")
near = ["ami_canal_scenic", "ami_riverbed_gravel", "ami_riverbed_grass", "ami_riverbed_reed"]      # 並べて見る今の AMI の物
for n in near:
    for ext in (".dat", ".png"):
        shutil.copy(os.path.join(AMI, n + ext), OUT)
for f in dats:
    shutil.copy(os.path.join(HERE, f), OUT)
subprocess.run(["makeobj", "pak256", "trial.pak", *dats, *(n + ".dat" for n in near)], cwd=OUT, check=True)

# ---- nut: 北（か西・南・東）が高い台地を作り、4 本の川を流す。上の段差は 2 段、下の段差は 1 段
NUT = '''local pl = player_x(0), pub = player_x(1), rep = "";
function tr(n, f) { local e; try { e = f(); } catch (k) { e = k; } if (e != null && e != true && e != "") rep += n + "=" + e + " "; }
local D = "%(d)s", SNOW = %(snow)d;
function m(u, v) { return D == "n" ? [v, u] : D == "s" ? [v, 15 - u] : D == "w" ? [u, v] : [15 - u, v]; }  // u: 上流からの升、v: 横
function g(u, v) { local p = m(u, v); return coord3d(p[0], p[1], square_x(p[0], p[1]).get_ground_tile().z); }
function gp(u) { return u <= 5 ? 3 : u <= 9 ? 1 : 0; }                 // 格子の線 u の高さ
//SPLIT
if (SNOW) for (local x = 0; x < 16; x++) for (local y = 0; y < 16; y++) tr("cl", @() command_x.change_climate_at(pub, coord3d(x, y, square_x(x, y).get_ground_tile().z), cl_arctic));
function way(n, a, b, v) { tr(n + a, @() command_x.build_way(pub, g(a, v), g(b, v), way_desc_x(n), true)); }
way("ami_ravine_fall", 2, 13, 3);
way("ami_ravine_cascade", 2, 13, 6);
way("ami_canal_scenic", 2, 4, 9); way("ami_ravine_fall", 4, 6, 9); way("ami_canal_scenic", 6, 8, 9); way("ami_ravine_fall", 8, 10, 9); way("ami_canal_scenic", 10, 13, 9);
way("%(river)s", 2, 4, 12); way("ami_ravine_cascade", 4, 6, 12); way("%(river)s", 6, 8, 12); way("ami_ravine_fall", 8, 10, 12); way("%(river)s", 10, 13, 12);
function rock(n, u, v, r) { tr(n + u + "," + v, @() command_x(tool_build_house).work(pub, g(u, v), "1" + r + n)); }
local R = D == "n" ? 0 : D == "w" ? 1 : D == "s" ? 2 : 3;
// 岩壁は奥の岸（v の小さい側）に置く。手前の岸に置くと滝を隠すので、手前は低い岩場にする
rock("ami_rock_cliff", 6, 2, R); rock("ami_rock_field", 7, 2, 1); rock("ami_rock_field", 6, 4, 0); rock("ami_rock_cliff", 6, 5, R); rock("ami_rock_field", 6, 7, 2);
rock("ami_rock_cliff", 10, 2, R); rock("ami_rock_field", 10, 4, 3); rock("ami_rock_field", 10, 7, 1); rock("ami_riverbed_gravel", 11, 4, 0); rock("ami_riverbed_grass", 11, 7, 1); rock("ami_riverbed_reed", 12, 4, 2);
gui.close_all_windows();
gui.set_zoom(1);
gui.jump(g(7, 7));
return "ok " + rep;
'''
# 地形は 1 行ずつ別の呼び出しで上げる（shot.sh が順に流す）
LAND = '''local up = command_x(tool_raise_land), n = "";
for (local v = 0; v <= 15; v++) { local p = [%(p)s], e = up.work(player_x(1), coord3d(p[0], p[1], square_x(p[0], p[1]).get_ground_tile().z), "%(h)d"); if (e != null && e != "") n += e; }
return n;
'''
for d in "nwse":
    for snow in (0, 1):
        head, tail = (NUT % dict(d=d, snow=snow, river="river_10")).split("//SPLIT\n")
        open(f"{OUT}/{d}{snow}.nut", "w").write(head + tail)
    for u in range(10):
        q = u if d in "nw" else 16 - u
        if q < 16:
            open(f"{OUT}/{d}_land{u}.nut", "w").write(LAND % dict(p=f"v, {q}" if d in "ns" else f"{q}, v", h=3 if u <= 5 else 1))
