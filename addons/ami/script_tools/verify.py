"""スクリプトツール（script_tools/）の置いた結果が、今の見本（ingame/*_sample.nut）と同じかを、ゲームで確かめる（#803）。

使い方（アドオンのディレクトリで。先に python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
    GAME_DIR=<検証用のフォルダ> PORT=<ポート> python -X utf8 script_tools/verify.py [<ケース名> …]

ケースごとにゲームを 1 台起動して見本を敷き、手本の区画と、ツールを別の場所へ置いた結果を、タイルごとの（道路と路面表示の）名前とつながる向きで比べる。
ツールは --trim 0（手本と同じ長さの腕）で作ったものを使う。終わるとゲームを閉じる（KEEP=1 なら開いたまま）。
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ADDON, "ingame"))
import mcp_result  # noqa: E402

PORT = os.environ["PORT"]
# Windows の PATH の先頭に WSL の bash.exe があるので、Git for Windows の bash を探す（WSL の bash は環境変数を渡さない）
BASH = os.environ.get("BASH_EXE") or next((c for c in (os.path.join(os.environ.get("ProgramFiles", "C:/Program Files"), "Git", "bin", "bash.exe"),) if os.path.isfile(c)), "bash")


def find_mcp_client():
    """このリポジトリの隣の simutrans/（OTRP 本体の fork）の mcp_client.py。worktree の中からは親を辿って探す"""
    d = ADDON
    while os.path.dirname(d) != d:
        d = os.path.dirname(d)
        c = os.path.join(os.path.dirname(d), "simutrans", ".agents", "skills", "simutrans-mcp-gui-debug", "scripts", "mcp_client.py")
        if os.path.isfile(c):
            return c
    sys.exit("mcp_client.py が見つからない（MCP_CLIENT で渡す）")


MCP_CLIENT = os.environ.get("MCP_CLIENT") or find_mcp_client()
SAMPLE_ORIGIN = (20, 20)
TOOL_BASE = (100, 300)

DUMP = '''function ami_dump(x0, y0, w, h, hh = 0) {
local s = "";
for (local y = 0; y < h; y++) for (local x = 0; x < w; x++) {
local t = square_x(x0 + x, y0 + y).get_ground_tile();
if (hh != 0) t = tile_x(x0 + x, y0 + y, t.z + hh);
local r = t.is_valid() ? t.get_way(wt_road) : null, m = t.is_valid() ? t.get_way(wt_rail) : null;
s += x + "," + y + " " + (r == null ? "-" : r.get_desc().get_name() + "/" + r.get_dirs()) + " " + (m == null ? "-" : m.get_desc().get_name() + "/" + m.get_dirs()) + "\\n";
}
return s;
}
'''

# 斜張橋の飾り: 区画の各タイルの、地面の高さ・坂と、高さごとの maglev の way（斜張橋の飾り）と高架の線路・道路の名前・つながる向き
DUMP_S = '''function ami_dump_s(x0, y0, w, h) {
local s = "";
for (local y = 0; y < h; y++) for (local x = 0; x < w; x++) {
local g = square_x(x0 + x, y0 + y).get_ground_tile();
s += x + "," + y + " z" + (g.z - square_x(x0, y0).get_ground_tile().z) + "/s" + g.get_slope();
for (local k = 0; k <= 10; k++) {
local t = tile_x(x0 + x, y0 + y, g.z + k);
if (!t.is_valid()) continue;
foreach (wt in [wt_maglev, wt_rail, wt_road]) { local w = t.get_way(wt); if (w != null) s += " " + k + ":" + w.get_desc().get_name() + "/" + w.get_dirs(); }
}
s += "\\n";
}
return s;
}
'''
# 斜張橋のケース: host = 本線の way、(x0,y0)-(x1,y1) = 手本の本線（原点から）、click = 手本の真ん中のタイル
STAYED = {"s_rail_ew": ("ami_rail_ballast_elev_single", (0, 4), (14, 4), (7, 4)), "s_road_ew": ("ami_road_general_elev_single", (0, 14), (14, 14), (7, 14)),
          "s_rail_ns": ("ami_rail_ballast_elev_single", (30, 0), (30, 14), (30, 7)), "s_road_ns": ("ami_road_general_elev_single", (40, 0), (40, 14), (40, 7))}


# ケース: nut = 手本の nut、tool = ツールの名前、keys、box = 手本の区画（原点からの x, y, 幅, 高さ）、click = 区画の中のクリックするタイル（x, y）、
# rot = 手本を時計回りに何回 90 度回した置き方と比べるか（手本が 1 向きだけの T 字路の、ほかの向き）
CASES = {
    "ra": dict(nut="scenic_sample.nut", tool="ami_place_roundabout", keys=0, box=(1, 1, 11, 11), click=(5, 5)),
    "ra_closed": dict(nut="scenic_sample.nut", tool="ami_place_roundabout", keys=1, box=(15, 25, 11, 11), click=(5, 5)),
    "x2": dict(nut="marking_sample.nut", tool="ami_place_x2", keys=0, box=(0, 22, 11, 11), click=(5, 5)),
    "x4": dict(nut="marking_sample.nut", tool="ami_place_x4", keys=0, box=(0, 0, 18, 18), click=(8, 8)),
    "x4s": dict(nut="marking_sample.nut", tool="ami_place_x4s", keys=0, box=(22, 0, 18, 18), click=(8, 8)),
    "x42": dict(nut="marking_sample.nut", tool="ami_place_x42", keys=0, box=(44, 0, 18, 18), click=(8, 8)),
    "x42_r": dict(nut="marking_sample.nut", tool="ami_place_x42", keys=1, box=(44, 0, 18, 18), click=(8, 8), rot=1),
    "t2": dict(nut="marking_sample.nut", tool="ami_place_t2", keys=0, box=(14, 22, 11, 11), click=(5, 5)),
    "t2_w": dict(nut="marking_sample.nut", tool="ami_place_t2", keys=1, box=(56, 22, 11, 11), click=(5, 5)),
    "t2_n": dict(nut="marking_sample.nut", tool="ami_place_t2", keys=2, box=(28, 22, 11, 11), click=(5, 5)),
    "t2_e": dict(nut="marking_sample.nut", tool="ami_place_t2", keys=3, box=(42, 22, 11, 11), click=(5, 5)),
    "t42": dict(nut="marking_sample.nut", tool="ami_place_t42", keys=1, box=(5, 38, 5, 9), click=(3, 4)),
    "t42_s": dict(nut="marking_sample.nut", tool="ami_place_t42", keys=0, box=(5, 38, 5, 9), click=(3, 4), rot=3),
    "t42_n": dict(nut="marking_sample.nut", tool="ami_place_t42", keys=2, box=(5, 38, 5, 9), click=(3, 4), rot=1),
    "t42_e": dict(nut="marking_sample.nut", tool="ami_place_t42", keys=3, box=(5, 38, 5, 9), click=(3, 4), rot=2),
    "t24": dict(nut="marking_sample.nut", tool="ami_place_t24", keys=0, box=(23, 42, 12, 6), click=(5, 0)),
    "t24_w": dict(nut="marking_sample.nut", tool="ami_place_t24", keys=1, box=(23, 42, 12, 6), click=(5, 0), rot=1),
    "t24_n": dict(nut="marking_sample.nut", tool="ami_place_t24", keys=2, box=(23, 42, 12, 6), click=(5, 0), rot=2),
    "t24_e": dict(nut="marking_sample.nut", tool="ami_place_t24", keys=3, box=(23, 42, 12, 6), click=(5, 0), rot=3),
    "t44": dict(nut="marking_sample.nut", tool="ami_place_t44", keys=1, box=(42, 35, 8, 16), click=(6, 7)),
    "t44_s": dict(nut="marking_sample.nut", tool="ami_place_t44", keys=0, box=(42, 35, 8, 16), click=(6, 7), rot=3),
    "t44_n": dict(nut="marking_sample.nut", tool="ami_place_t44", keys=2, box=(42, 35, 8, 16), click=(6, 7), rot=1),
    "t44_e": dict(nut="marking_sample.nut", tool="ami_place_t44", keys=3, box=(42, 35, 8, 16), click=(6, 7), rot=2),
    "x6": dict(nut="marking6_sample.nut", tool="ami_place_x6", keys=0, box=(0, 0, 19, 19), click=(9, 9)),
}
for _i, (_n, _t) in enumerate((("66", "ami_place_t66"), ("64", "ami_place_t64"), ("46", "ami_place_t46"))):
    for _k in range(4):   # 手本の行（y を 24 ずつ南）が向き（90 度ずつ）、列（x を 24 ずつ東）が形
        CASES[f"t{_n}_{_k}"] = dict(nut="marking6t_sample.nut", tool=_t, keys=_k, box=(24 * _i, 24 * _k, 19, 19), click=(9, 9))


for _n, (_w, _a, _b, _c) in STAYED.items():
    CASES[_n] = dict(nut="stayed.nut", tool="ami_place_stayed", keys=0, stayed=(_w, _a, _b, _c))

# 高速道路の分岐・合流: 手本は expwy_marking_sample.nut（地上）と expwy_marking_elev_sample.nut（高架。原点 (120,40)）の区画（lay の中心 cx, cy・進む向き d）。
# 下地（本線・反対の車道・高架は橋脚）は、ツールの前にハーネスが敷く
DM_LAYS = {"DE": (6, 8, "e", False), "DS": (30, 4, "s", False), "DW": (58, 8, "w", False), "DN": (76, 14, "n", False),
           "ME": (6, 30, "e", True), "MS": (30, 26, "s", True), "MW": (58, 30, "w", True), "MN": (76, 36, "n", True)}
for _elev in (False, True):
    for _n, (_cx, _cy, _d, _m) in DM_LAYS.items():
        CASES[("e" if _elev else "g") + "_" + _n] = dict(
            nut="expwy_marking_elev_sample.nut" if _elev else "expwy_marking_sample.nut", tool="ami_place_merge" if _m else "ami_place_diverge",
            keys=1 if _d in "wn" else 0, box=(_cx - 7, _cy - 7, 15, 15), click=(7, 7), dm=(_d, _elev), origin=(120, 40) if _elev else (20, 20))
# 高架で、クリックした位置の z が地面（高架の一段下）でも置けること
CASES["e_DE_g"] = dict(CASES["e_DE"], bz=0)
CASES["e_DE"]["bz"] = 2
for _n in DM_LAYS:
    CASES["e_" + _n].setdefault("bz", 2)


def dm_base(bx, by, d, elev):
    """下地の本線と反対の車道（高架は橋脚つき）を、クリックするタイル（本線の列の f=0）が (bx, by) になるように敷く Squirrel"""
    fv = {"e": (1, 0), "s": (0, 1), "w": (-1, 0), "n": (0, -1)}[d]
    lv = (fv[1], -fv[0])
    x = "ami_road_expressway_elev_single" if elev else "ami_road_expressway"
    out = ""
    for l in (0, -1):
        a = (bx + fv[0] * -4 + lv[0] * l, by + fv[1] * -4 + lv[1] * l)
        b = (bx + fv[0] * 6 + lv[0] * l, by + fv[1] * 6 + lv[1] * l)
        out += f'command_x.build_way(player_x(0), coord3d({a[0]}, {a[1]}, 0), coord3d({b[0]}, {b[1]}, 0), way_desc_x("{x}"), true);\n'
        if elev:
            out += f'command_x.build_way(player_x(0), coord3d({a[0]}, {a[1]}, 0), coord3d({b[0]}, {b[1]}, 0), way_desc_x("ami_pier_road"), true);\n'
    return out


def parse(dump):
    out = {}
    for line in dump.strip().split("\n"):
        pos, r, m = line.split(" ")
        x, y = (int(v) for v in pos.split(","))
        out[(x, y)] = (r, m)
    return out


def rot_dirs(d, k):
    for _ in range(k):
        d = ((d << 1) | (d >> 3)) & 15
    return d


def rot_item(item, k):
    """道路・表示の「名前/つながる向き」を k 回 90 度回した形に"""
    if item == "-":
        return item
    n, d = item.rsplit("/", 1)
    return f"{n}/{rot_dirs(int(d), k)}"


def compare(ref, got, click, box_click, k):
    """手本の dump（区画の中の座標）と、ツールの dump（クリックしたタイルが got_click）を、手本を k 回回して比べる。違う所の一覧を返す"""
    bad = []
    want = {}
    for (x, y), (r, m) in ref.items():
        dx, dy = x - box_click[0], y - box_click[1]
        for _ in range(k):
            dx, dy = -dy, dx
        want[(click[0] + dx, click[1] + dy)] = (rot_item(r, k), rot_item(m, k))
    for pos in sorted(set(want) | set(got)):
        w, g = want.get(pos, ("-", "-")), got.get(pos, ("-", "-"))
        if w != g:
            bad.append(f"  ({pos[0] - click[0]:+d},{pos[1] - click[1]:+d}) 手本 {w[0]} + {w[1]}  /  ツール {g[0]} + {g[1]}")
    return bad


def mcp(code, timeout=300):
    p = subprocess.run([sys.executable, "-X", "utf8", MCP_CLIENT, "--port", PORT, "--run-squirrel", code, "--timeout", str(timeout)],
                       capture_output=True, timeout=timeout + 60)
    res, err = mcp_result.read_result(p.stdout.decode("utf-8", errors="replace") + p.stderr.decode("utf-8", errors="replace"))
    if err:
        raise RuntimeError(err)
    return res


def strip(text):
    out = []
    for line in text.replace("\r", "").split("\n"):
        line = line.strip()
        if line and not line.startswith("//"):
            out.append(line)
    return "\n".join(out)


def sh(cmd, env_extra):
    env = dict(os.environ)
    env.update(env_extra)
    log = os.path.join(ADDON, "work", "script_tools_game.log")
    with open(log, "ab") as f:  # パイプにつなぐと、子のゲームがパイプを握って終わらない
        return subprocess.run([BASH] + cmd, cwd=ADDON, env=env, stdout=f, stderr=subprocess.STDOUT, timeout=900)


def run_stayed(name, c, k):
    """斜張橋: 手本（stayed.nut が原点 SAMPLE_ORIGIN に敷いたもの）と、同じ本線を別の場所に敷いてツールを流した結果の区画を、タイルごとに比べる"""
    global STAYED_OK
    wname, a, b, ck = c["stayed"]
    ox, oy = SAMPLE_ORIGIN
    # 区画: クリックするタイルの中心の 11 x 11
    ref = mcp(DUMP_S + f"return ami_dump_s({ox + ck[0] - 5}, {oy + ck[1] - 5}, 11, 11);")
    tool = open(os.path.join(ADDON, "work", "script_tools_v", c["tool"], "tool.nut"), encoding="utf-8").read()
    bx, by = TOOL_BASE[0] + 40 * (k % 10), TOOL_BASE[1] + 40 * (k // 10)
    dx, dy = bx - ck[0], by - ck[1]
    pier = "ami_pier_rail" if "rail" in wname else "ami_pier_road"
    base = "".join(f'command_x.build_way(player_x(0), coord3d({a[0] + dx}, {a[1] + dy}, 0), coord3d({b[0] + dx}, {b[1] + dy}, 0), way_desc_x("{n}"), true);\n' for n in (wname, pier))
    mcp(base + 'return "ok";')
    code = strip(tool) + "\n" + DUMP_S + f"local r = work(player_x(0), coord3d({bx}, {by}, 2), 0);\nreturn (r == null ? \"ok\" : r) + \"\\n\" + ami_dump_s({bx - 5}, {by - 5}, 11, 11);"
    got = mcp(code)
    head, _, dump = got.partition("\n")
    diff = [f"  手本 {r}  /  ツール {g}" for r, g in zip(ref.strip().split("\n"), dump.strip().split("\n")) if r != g]
    same = head == "ok" and not diff and ref.count("ami_stayed") >= 14 and dump.count("ami_stayed") == ref.count("ami_stayed")
    print(f"[verify] {name}: {'同じ' if same else '違う'}（work の返り値: {head}。斜張橋の way {ref.count('ami_stayed')} 個）")
    if not same:
        STAYED_OK = False
        print("\n".join(diff[:12]))


STAYED_OK = True


def run_group(nut, names):
    env = dict(GAME_DIR=os.environ.get("GAME_DIR", "F:/Simutrans/addon_check"), PORT=PORT, NUT="ingame/" + nut,
               PAK=os.environ.get("PAK", "dist/ami.pak"))
    p = sh(["ingame/game.sh"], env)
    ok = True
    try:
        for k, name in enumerate(names):
            c = CASES[name]
            if "stayed" in c:
                run_stayed(name, c, k)
                continue
            sx, sy, w, h = c["box"]
            org = c.get("origin", SAMPLE_ORIGIN)
            hh = 2 if c.get("dm", (0, False))[1] else 0
            ref = mcp(DUMP + f"return ami_dump({org[0] + sx}, {org[1] + sy}, {w}, {h}, {hh});")
            tool = open(os.path.join(ADDON, "work", "script_tools_v", c["tool"], "tool.nut"), encoding="utf-8").read()
            bx, by = TOOL_BASE[0] + 40 * (k % 10), TOOL_BASE[1] + 40 * (k // 10)
            R = 14
            base = ""
            if "dm" in c:
                if k == 0 or True:
                    mcp(dm_base(bx, by, c["dm"][0], c["dm"][1]) + "return \"ok\";")
            code = strip(tool) + "\n" + DUMP + f"local r = work(player_x(0), coord3d({bx}, {by}, {c.get('bz', 0)}), {c['keys']});\nreturn (r == null ? \"ok\" : r) + \"\\n\" + ami_dump({bx - R}, {by - R}, {2 * R + 1}, {2 * R + 1}, {hh});"
            got = mcp(code)
            head, _, got_dump = got.partition("\n")
            gmap = {pos: v for pos, v in parse(got_dump).items() if v != ("-", "-")}
            click = (R, R)
            bad = compare({p: v for p, v in parse(ref).items()}, gmap, click, c["click"], c.get("rot", 0)) if head == "ok" else []
            same = head == "ok" and not bad
            print(f"[verify] {name}: {'同じ' if same else '違う'}（work の返り値: {head}）")
            if not same:
                ok = False
                print("\n".join(bad[:12]))
    finally:
        if not os.environ.get("KEEP"):
            sh(["ingame/game.sh", "STOP"], env)
    return ok and STAYED_OK


def main():
    names = sys.argv[1:] or list(CASES)
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "build.py"), "--out", os.path.join(ADDON, "work", "script_tools_v"), "--trim", "0"], check=True)
    groups = {}
    for n in names:
        groups.setdefault(CASES[n]["nut"], []).append(n)
    ok = True
    for nut, ns in groups.items():
        ok = run_group(nut, ns) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
