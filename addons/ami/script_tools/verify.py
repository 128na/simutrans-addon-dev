"""スクリプトツール（script_tools/）の置いた結果が、今の見本（ingame/*_sample.nut）と同じかを、ゲームで確かめる（#803）。

使い方（アドオンのディレクトリで。先に python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
    GAME_DIR=<検証用のフォルダ> PORT=<ポート> python -X utf8 script_tools/verify.py [<ケース名> …]

ケースごとにゲームを 1 台起動して見本を敷き、手本の区画と、ツールを別の何も無い地面へ置いた結果を、タイルごとの名前とつながる向きで比べる。
交差点・ラウンドアバウト・分岐・合流のツールは路面表示（ami_mark_）だけを置くので、手本の道路は比べず、ツールが道路を置いていないことを確かめる。
ツールは --trim 0（手本と同じ長さの腕）で作ったものを使う。終わるとゲームを閉じる（KEEP=1 なら開いたまま）。
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ADDON, "ingame"))
import mcp_result  # noqa: E402
from catalog import load_client, run_squirrel  # noqa: E402

PORT = os.environ["PORT"]
# Windows の PATH の先頭に WSL の bash.exe があるので、Git for Windows の bash を探す（WSL の bash は環境変数を渡さない）
BASH = os.environ.get("BASH_EXE") or next((c for c in (os.path.join(os.environ.get("ProgramFiles", "C:/Program Files"), "Git", "bin", "bash.exe"),) if os.path.isfile(c)), "bash")


try:
    MCP = load_client()
except FileNotFoundError as e:
    sys.exit(f"mcp_client.py が見つからない（MCP_CLIENT で渡す）: {e.filename}")
SAMPLE_ORIGIN = (20, 20)
TOOL_BASE = (100, 300)

# 路面表示・路面軌道（wt_rail の way）が 1 マスに 2 枚重なったら、例外で台本を不合格にする（#2226。v65 では重なりうる。get_way は 1 枚目しか読まない）。
# 置いた結果を読む関数（ami_dump・ami_dump_m など）は、読むマスごとにこれを呼ぶ
STACK = '''function ami_stack_check(t, x, y) {
local n = 0;
foreach (o in t.get_objects()) if (o.get_type() == mo_way && o.get_desc().get_waytype() == wt_rail) n++;
if (n > 1) throw "way が重なっている: " + x + "," + y + " に " + n + " 枚";
}
'''

DUMP = STACK + '''function ami_dump(x0, y0, w, h, hh = 0) {
local s = "";
for (local y = 0; y < h; y++) for (local x = 0; x < w; x++) {
local t = square_x(x0 + x, y0 + y).get_ground_tile();
if (hh != 0) t = tile_x(x0 + x, y0 + y, t.z + hh);
if (t.is_valid()) ami_stack_check(t, x0 + x, y0 + y);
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
STAYED = {"s_rail_ew": ("ami_rail_ballast_elev_single", (4, 4), (10, 4), (7, 4)), "s_road_ew": ("ami_road_general_elev_single", (4, 14), (10, 14), (7, 14)),
          "s_rail_ns": ("ami_rail_ballast_elev_single", (30, 4), (30, 10), (30, 7)), "s_road_ns": ("ami_road_general_elev_single", (40, 4), (40, 10), (40, 7))}


# ケース: nut = 手本の nut、tool = ツールの名前、keys、box = 手本の区画（原点からの x, y, 幅, 高さ）、click = 区画の中のクリックするタイル（x, y）、
# rot = 手本を時計回りに何回 90 度回した置き方と比べるか（手本が 1 向きだけの T 字路の、ほかの向き）
CASES = {
    "ra": dict(nut="scenic_sample.nut", tool="ami_place_roundabout", keys=0, box=(1, 1, 11, 11), click=(5, 5)),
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


# 既にある高架の本線に飾るだけ（s_*。クリックの高さは本線の高さ）、橋脚の下の地面の高さでクリック（s_*_g）、何も無い地面から本線ごと置く（fs_*。キーで線路・道路と向き）、橋の下に橋脚のある高架に置いて撤去の知らせを見る（s_*_under。1 マスは歩道を重ねる）
for _n, (_w, _a, _b, _c) in STAYED.items():
    CASES[_n] = dict(nut="stayed.nut", tool="ami_place_stayed", keys=1 if "road" in _n else 0, stayed=(_w, _a, _b, _c), bz=2)   # 道路用の飾りは Shift（#1956）
    CASES[_n + "_g"] = dict(CASES[_n], bz=0)
    CASES[_n + "_long"] = dict(CASES[_n], long=4)   # 橋より長い本線（前後 4 マスずつ）に飾るだけ
    if _n == "s_rail_ew":
        CASES[_n + "_under"] = dict(CASES[_n], under=True)
    CASES["f" + _n] = dict(CASES[_n], fresh=True, bz=0, keys=(1 if "road" in _n else 0) | (2 if "ns" in _n else 0))

# 高速道路の分岐・合流（地上）: 手本は expwy_main_sample.nut の区画（lay の中心 cx, cy・進む向き d）。向きはキー（東=なし、西=Shift、南=Ctrl、北=Shift+Ctrl）
DM_LAYS = {"DE": (6, 8, "e", False), "DS": (30, 4, "s", False), "DW": (58, 8, "w", False), "DN": (76, 14, "n", False),
           "ME": (6, 30, "e", True), "MS": (30, 26, "s", True), "MW": (58, 30, "w", True), "MN": (76, 36, "n", True)}
DM_KEYS = {"e": 0, "w": 1, "s": 2, "n": 3}
for _n, (_cx, _cy, _d, _m) in DM_LAYS.items():
    CASES["g_" + _n] = dict(nut="expwy_main_sample.nut", tool="ami_place_merge" if _m else "ami_place_diverge", keys=DM_KEYS[_d],
                            box=(_cx - 7, _cy - 7, 15, 15), click=(7, 7), origin=(120, 40))   # 見本の原点は ORIGINS（#795）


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
        want[(click[0] + dx, click[1] + dy)] = ("-", rot_item(m, k))   # 手本の道路は比べない（ツールは道路を置かない）
    for pos in sorted(set(want) | set(got)):
        w, g = want.get(pos, ("-", "-")), got.get(pos, ("-", "-"))
        if w != g:
            bad.append(f"  ({pos[0] - click[0]:+d},{pos[1] - click[1]:+d}) 手本 {w[0]} + {w[1]}  /  ツール {g[0]} + {g[1]}")
    return bad


def mcp(code, timeout=300):
    # mcp_client.py を別のプロセスで起動してコードを引数で渡すと、Windows のコマンドラインの上限（32767 字）に当たる（#929）。
    # 同じプロセスに読み込んで、ソケットで送る（ingame/catalog.py と同じ）
    try:
        raw = run_squirrel(MCP, int(PORT), code, timeout)
    except KeyError:  # 応答が届かなかった（run_squirrel が返り値の id を引けない）
        raw = ""
    res, err = mcp_result.read_result(raw)
    if err:
        raise RuntimeError(err)
    return res


def work_head(r):
    """ツールの work の返り値を文にする。置けたら null が返る（1 回で終わる小さい形では "None" と読まれ、中断した呼び出しでは前の返り値の "" になる。#1084）"""
    return "ok" if r in ("", None, "None") else r


def no_marks(text):
    """見本の nut の、部品を敷く関数（way(tag, n, …)。left_turn_diag6_sample.nut は wa）が、路面表示を敷かずに戻るようにした全文（strip 済み）"""
    skip = 'if (n.find("ami_mark_") == 0) return;'
    text = re.sub(r"(function (?:way|wa)\(tag, n,[^)]*\) \{)", lambda m: m.group(1) + "\n  " + skip, text, count=1)
    assert skip in text
    return strip(text)


def strip(text):
    out = []
    for line in text.replace("\r", "").split("\n"):
        line = line.strip()
        if line and not line.startswith("//"):
            # 行の終わりのコメント（" // …"）も削る。文字列の中の // は削らない
            i = line.find(" //")
            while i >= 0 and line[:i].count('"') % 2 == 1:
                i = line.find(" //", i + 1)
            if i >= 0:
                line = line[:i].rstrip()
            out.append(line)
    return "\n".join(out)


def sh(cmd, env_extra):
    """cmd（ingame/game.sh の呼び出し）を流す。STOP 以外が失敗したら、理由を出して終了コード 1 で止まる。

    起動を断られたまま MCP に送ると、同じポートの別のゲーム（別の地図）で確かめが流れる（#2244）。
    STOP の失敗では止めない（後始末で、確かめの結果を捨てない）。
    """
    env = dict(os.environ)
    for mode in ("STOP", "RUN", "CAPTURE"):  # 残っていると、起動の呼び出しが別の動作になる（game.sh の MODE）
        env.pop(mode, None)
    env.update(env_extra)
    log = os.path.join(ADDON, "work", "script_tools_game.log")
    os.makedirs(os.path.dirname(log), exist_ok=True)
    with open(log, "ab") as f:  # パイプにつなぐと、子のゲームがパイプを握って終わらない
        start = f.seek(0, os.SEEK_END)
        done = subprocess.run([BASH] + cmd, cwd=ADDON, env=env, stdout=f, stderr=subprocess.STDOUT, timeout=900)
    if done.returncode and cmd[1:] != ["STOP"]:
        with open(log, "rb") as f:  # 今回の呼び出しが書いた分だけを出す
            f.seek(start)
            said = f.read().decode("utf-8", "replace").strip()
        sys.exit(f"[verify] {' '.join(cmd)} が失敗した（終了コード {done.returncode}）ので、確かめを止める。ログ: {log}\n{said[-2000:]}")
    return done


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
    m = c.get("long", 0)
    ex, ey = (m if a[1] == b[1] else 0), (m if a[0] == b[0] else 0)
    def way(n, p, q):
        return f'command_x.build_way(player_x(0), coord3d({p[0]}, {p[1]}, 0), coord3d({q[0]}, {q[1]}, 0), way_desc_x("{n}"), true);\n'

    # 手本は橋の前後に 3 マスの高架（橋脚つき）を持つ。橋の下の 7 マスには橋脚が無い（#1907）
    ux, uy = (1, 0) if a[1] == b[1] else (0, 1)
    p0, p1 = (a[0] + dx - ex, a[1] + dy - ey), (b[0] + dx + ex, b[1] + dy + ey)
    q0, q1 = (a[0] + dx - 3 * ux, a[1] + dy - 3 * uy), (b[0] + dx + 3 * ux, b[1] + dy + 3 * uy)
    piers = way(pier, q0, (a[0] + dx - ux, a[1] + dy - uy)) + way(pier, (b[0] + dx + ux, b[1] + dy + uy), q1)
    under = c.get("under", False)
    if under:   # 橋の下にも橋脚を敷き、真ん中の 1 マスには歩道（road）を重ねる
        piers = way(pier, q0, q1) + way("ami_sidewalk_road", (bx, by), (bx, by))
    after = ""
    if not c.get("fresh"):
        mcp(way(wname, p0 if m else q0, p1 if m else q1) + ("" if m else piers) + 'return "ok";')
    else:
        # 前後の高架は、ツールが 7 マスを敷いた後に足す（先に敷くと、前後の 1 マスに way があると言って置かない）
        after = way(wname, q0, (a[0] + dx, a[1] + dy)) + way(wname, (b[0] + dx, b[1] + dy), q1) + piers
    code = strip(tool) + "\n" + DUMP_S + f"local r = work(player_x(0), coord3d({bx}, {by}, {c['bz']}), {c['keys']});\n{after}return (r == null ? \"ok\" : r) + \"\\n\" + ami_dump_s({bx - 5}, {by - 5}, 11, 11);"
    got = mcp(code)
    head, _, dump = got.partition("\n")
    diff = [f"  手本 {r}  /  ツール {g}" for r, g in zip(ref.strip().split("\n"), dump.strip().split("\n")) if r != g]
    if m or under:   # 本線が手本より長い・橋の下に橋脚があるので区画は比べず、置けたことと飾りの数だけを見る
        diff = []
    ok = head == "ok"
    if under:   # 撤去の知らせに橋の 7 マスが全部（歩道を重ねたマスも）載る
        walk = mcp(f'local w = square_x({bx}, {by}).get_ground_tile().get_way(wt_road); return w == null ? "-" : w.get_desc().get_name();')
        ok = walk == "ami_sidewalk_road" and "撤去する" in head and all(f"({a[0] + dx + i},{a[1] + dy})" in head for i in range(7))
    same = ok and not diff and ref.count("ami_stayed") >= 14 and dump.count("ami_stayed") == ref.count("ami_stayed")
    print(f"[verify] {name}: {'同じ' if same else '違う'}（work の返り値: {head}。斜張橋の way {ref.count('ami_stayed')} 個）")
    if not same:
        STAYED_OK = False
        print("\n".join(diff[:12]))


STAYED_OK = True

# 斜張橋の複線（#1956）: 並べた高架の本線のいちばん外の両脇に、1 本のときの手本と同じ形の飾りが付く。
# lanes = 列（直角の向きのずれ → 本線の way）。keys は飾りの種類（0 = 線路用、1 = 道路用）。way の "std_rail"・"std_road" は pak128 の標準の高架
DECO = '''function ami_deco(bx, by, ns) {
local s = "", bad = 0, g0 = square_x(bx, by).get_ground_tile().z;
for (local l = -5; l <= 10; l++) for (local i = -7; i <= 7; i++) {
local x = ns ? bx + l : bx + i, y = ns ? by + i : by + l, g = square_x(x, y).get_ground_tile();
if (g.z != g0 || g.get_slope() != 0) bad++;
for (local k = 1; k <= 10; k++) {
local t = tile_x(x, y, g0 + k);
if (!t.is_valid() || t.z != g0 + k) continue;
local w = t.get_way(wt_maglev);
if (w != null && w.get_desc().get_name().find("ami_stayed_") == 0) s += i + "," + l + ":" + w.get_desc().get_name() + "/" + k + "/" + w.get_dirs() + ";";
}
}
return bad + "|" + s;
}
'''
STD = '''function ami_std(wt) {
foreach (d in way_desc_x.get_available_ways(wt, st_elevated)) if (d.get_name().find("ami_") != 0) return d.get_name();
return "";
}
'''
MR, MD = "ami_rail_ballast_elev_single", "ami_road_general_elev_single"
MULTI = {
    "m2_rail_ew": dict(lanes={0: MR, 1: MR}), "m3_rail_ew": dict(lanes={0: MR, 1: MR, 2: MR}), "m4_rail_ew": dict(lanes={0: MR, 1: MR, 2: MR, 3: MR}),
    "m2_road_ns": dict(lanes={0: MD, 1: MD}, ns=True, keys=1), "m4_road_ew": dict(lanes={0: MD, 1: MD, 2: MD, 3: MD}, keys=1),
    "m3_mix_ns": dict(lanes={0: MR, 1: MD, 2: MR}, ns=True), "m1_road_ew": dict(lanes={0: MD}), "m2_std_rail": dict(lanes={0: "std_rail", 1: "std_rail"}),
    "m2_std_road": dict(lanes={0: "std_road", 1: "std_road"}, keys=1),
}
# 置かずに理由を返す場面: lanes のほかに extra（[way, (i0, l0), (i1, l1), 地面か]）を敷き、press（i, l, keys）で why を含む文が返る
REFUSE = {
    "r_short": dict(lanes={0: MR}, extra=[(MR, (-6, 1), (2, 1), False)], press=(0, 0, 0), why="7 マス続いていない"),
    "r_branch": dict(lanes={0: MD}, extra=[(MD, (2, 0), (2, 4), False)], press=(0, 0, 0), why="脇の列に高架"),
    "r_cross": dict(lanes={0: MD, 1: MD}, extra=[(MD, (2, 0), (2, 1), False)], press=(0, 0, 0), why="分かれている"),
    "r_side": dict(lanes={0: MD, 1: MD}, extra=[(MD, (-2, 2), (2, 2), True)], press=(0, 0, 0), why="道や線路がある"),
    "r_side_up": dict(lanes={0: MR}, extra=[(MR, (1, 1), (6, 1), False)], press=(-2, 0, 0), why="脇の列に高架"),
    "r_fresh": dict(lanes={0: MR}, press=(0, 1, 0), why="脇の列に高架"),
    "r_label": dict(lanes={0: MR}, label=(1, 1), press=(0, 0, 0), why="地形を動かせない"),
    "r_none": dict(lanes={0: MR}, press=(0, 0, 2), why="外す斜張橋の飾りが無い"),
}
# 間に空きがある並び: 空きが 2 マスなら両方の組に付き、1 マスなら隣の組の飾りと脇の列が重なるので後の組は置かない
GAP = {"g2": 3, "g1": 2}


def stayed_lanes(c, bx, by, extra=()):
    ns = c.get("ns", False)

    def pos(i, l):
        return (bx + l, by + i) if ns else (bx + i, by + l)

    code = STD + "local pl = player_x(0);\n"
    ways = [(w, (-6, l), (6, l), False) for l, w in c["lanes"].items()] + list(extra)
    for w, a, b, ground in ways:
        name = {"std_rail": "ami_std(wt_rail)", "std_road": "ami_std(wt_road)"}.get(w, f'"{w}"')
        p, q = pos(*a), pos(*b)
        if ground:
            name = '"ami_road_general"'
        code += f"command_x.build_way(pl, coord3d({p[0]}, {p[1]}, 0), coord3d({q[0]}, {q[1]}, 0), way_desc_x({name}), true);\n"
    if "label" in c:
        p = pos(*c["label"])
        code += f'label_x.create(coord({p[0]}, {p[1]}), pl, "x");\n'
    mcp(code + 'return "ok";')
    return pos


def press(tool, pos, keys, bx, by, ns):
    got = mcp(tool + "\n" + DECO + f"local r = work(player_x(0), coord3d({pos[0]}, {pos[1]}, 0), {keys});\nreturn (r == null ? \"ok\" : r) + \"\\n\" + ami_deco({bx}, {by}, {'true' if ns else 'false'});")
    head, _, dump = got.partition("\n")
    bad, _, items = dump.partition("|")
    return head, int(bad), sorted(filter(None, items.split(";")))


def single_profile(ns):
    """手本の 1 本の橋の飾り: i（-3〜3）→ (高さ, 向き)。back と front は同じ形"""
    _, a, b, ck = STAYED["s_rail_ns" if ns else "s_rail_ew"]
    ox, oy = SAMPLE_ORIGIN
    dump = mcp(DECO + f"return ami_deco({ox + ck[0]}, {oy + ck[1]}, {'true' if ns else 'false'});")
    out = {}
    for item in filter(None, dump.partition("|")[2].split(";")):
        at, v = item.split(":")
        i, l = (int(x) for x in at.split(","))
        if l == -1 and -3 <= i <= 3:
            out[i] = v.split("/", 1)[1]
    assert len(out) == 7, f"手本の飾りが 7 個でない: {out}"
    return out


def expected(prof, keys, lo, hi):
    kind = "road" if keys & 1 else "rail"
    return sorted(f"{i},{l}:ami_stayed_{kind}_{side}/{v}" for i, v in prof.items() for l, side in ((lo - 1, "back"), (hi + 1, "front")))


def fail(name, text):
    global STAYED_OK
    STAYED_OK = False
    print(f"[verify] {name}: {text}")


def run_multi(name, c, k):
    bx, by = TOOL_BASE[0] + 40 * (k % 10), TOOL_BASE[1] + 40 * (k // 10)
    tool = strip(open(os.path.join(ADDON, "work", "script_tools_v", "ami_place_stayed", "tool.nut"), encoding="utf-8").read())
    ns, keys = c.get("ns", False), c.get("keys", 0)
    pos = stayed_lanes(c, bx, by, c.get("extra", ()))
    if "why" in c:
        i, l, pk = c["press"]
        head, bad, items = press(tool, pos(i, l), pk, bx, by, ns)
        ok = c["why"] in head and bad == 0 and not items
        print(f"[verify] {name}: {'同じ' if ok else '違う'}（work の返り値: {head}。飾り {len(items)} 個）")
        if not ok:
            fail(name, f"坂や段の残り {bad}")
        return
    n = len(c["lanes"])
    want = expected(single_profile(ns), keys, 0, n - 1)
    for l in range(n):
        head, bad, items = press(tool, pos(0, l), keys, bx, by, ns)
        if head != "ok" or bad or items != want:
            return fail(name, f"違う（{l} 番目の本線を押した。返り値: {head}、坂や段の残り {bad}、飾り {len(items)} 個: {items[:4]}、手本 {want[:4]}）")
        head, bad, items = press(tool, pos(0, l), keys, bx, by, ns)
        if "もう付いている" not in head or bad or items != want:
            return fail(name, f"違う（2 回目。返り値: {head}、飾り {len(items)} 個）")
        # 橋の端に近いマスを Ctrl で押しても全部外れる
        head, bad, items = press(tool, pos(2, n - 1 - l), 2 | (l & 1), bx, by, ns)
        if head != "ok" or bad or items:
            return fail(name, f"違う（Ctrl で外す。返り値: {head}、坂や段の残り {bad}、残った飾り {len(items)} 個: {items[:4]}）")
    print(f"[verify] {name}: 同じ（{n} 本のどれを押しても同じ。2 回目は変えず、Ctrl で外れる）")


def run_gap(name, gap, k):
    bx, by = TOOL_BASE[0] + 40 * (k % 10), TOOL_BASE[1] + 40 * (k // 10)
    tool = strip(open(os.path.join(ADDON, "work", "script_tools_v", "ami_place_stayed", "tool.nut"), encoding="utf-8").read())
    pos = stayed_lanes(dict(lanes={0: MR, 1: MR, 1 + gap: MR}), bx, by)
    prof = single_profile(False)
    head, bad, items = press(tool, pos(0, 0), 0, bx, by, False)
    if head != "ok" or bad or items != expected(prof, 0, 0, 1):
        return fail(name, f"違う（手前の組。返り値: {head}、飾り {len(items)} 個）")
    head, bad, items = press(tool, pos(0, 1 + gap), 0, bx, by, False)
    if gap >= 3:
        want = sorted(expected(prof, 0, 0, 1) + expected(prof, 0, 1 + gap, 1 + gap))
        ok = head == "ok" and items == want
    else:
        ok = "脇の列に斜張橋の飾り" in head and items == expected(prof, 0, 0, 1)
    # 後の組の本線を Ctrl で押しても、手前の組の飾りは残る（空き 1 マスは何も外れず、空き 2 マスは後の組だけが外れる）
    head, bad2, items = press(tool, pos(0, 1 + gap), 2, bx, by, False)
    cleared = items == expected(prof, 0, 0, 1) and (head == "ok" if gap >= 3 else "外さない" in head)
    ok, bad = ok and cleared, bad or bad2
    print(f"[verify] {name}: {'同じ' if ok and not bad else '違う'}（空き {gap - 1} マス。後の組の返り値: {head}。飾り {len(items)} 個）")
    if not ok or bad:
        fail(name, f"坂や段の残り {bad}")


def run_between(name, ns, k):
    """1 マスの空きで両隣に飾った橋がある、間の本線を Ctrl で押しても何も外れず、両隣の橋はそれぞれ外せる"""
    bx, by = TOOL_BASE[0] + 40 * (k % 10), TOOL_BASE[1] + 40 * (k // 10)
    tool = strip(open(os.path.join(ADDON, "work", "script_tools_v", "ami_place_stayed", "tool.nut"), encoding="utf-8").read())
    pos = stayed_lanes(dict(lanes={0: MR, 2: MR, 4: MR}, ns=ns), bx, by)
    prof = single_profile(ns)
    for l in (0, 4):
        head, bad, items = press(tool, pos(0, l), 0, bx, by, ns)
        if head != "ok" or bad:
            return fail(name, f"違う（{l} の橋。返り値: {head}）")
    steps = ((2, "外さない", expected(prof, 0, 0, 0) + expected(prof, 0, 4, 4)), (0, "ok", expected(prof, 0, 4, 4)), (4, "ok", []))
    for l, why, want in steps:
        head, bad, items = press(tool, pos(0, l), 2, bx, by, ns)
        if why not in head or bad or items != sorted(want):
            return fail(name, f"違う（{l} の本線を Ctrl。返り値: {head}、飾り {len(items)} 個）")
    print(f"[verify] {name}: 同じ（間の本線の Ctrl は断り、両隣の橋は外れる）")


def run_half(name, k):
    """片側の列の飾りだけを撤去した橋を Ctrl で押すと、残りは外さない"""
    bx, by = TOOL_BASE[0] + 40 * (k % 10), TOOL_BASE[1] + 40 * (k // 10)
    tool = strip(open(os.path.join(ADDON, "work", "script_tools_v", "ami_place_stayed", "tool.nut"), encoding="utf-8").read())
    pos = stayed_lanes(dict(lanes={0: MR}), bx, by)
    prof = single_profile(False)
    head, bad, items = press(tool, pos(0, 0), 0, bx, by, False)
    if head != "ok" or bad:
        return fail(name, f"違う（置く。返り値: {head}）")
    mcp(tool + f"\nami_pl = player_x(0); ami_stayed_strip(ami_pl, square_x({bx}, {by}).get_ground_tile().z, {bx}, {by + 1}, false); return 1;")
    want = sorted(x for x in expected(prof, 0, 0, 0) if "_back/" in x)
    head, bad, items = press(tool, pos(0, 0), 2, bx, by, False)
    ok = "そろっていない" in head and not bad and items == want
    print(f"[verify] {name}: {'同じ' if ok else '違う'}（片側だけの橋を Ctrl。返り値: {head}。飾り {len(items)} 個）")
    if not ok:
        fail(name, "残りの飾りが変わった")


for _n, _ns in (("between", False), ("between_ns", True)):
    CASES[_n] = dict(nut="stayed.nut", tool="ami_place_stayed", between=True, ns=_ns)
CASES["half"] = dict(nut="stayed.nut", tool="ami_place_stayed", half=True)
for _n, _c in {**MULTI, **REFUSE}.items():
    CASES[_n] = dict(_c, nut="stayed.nut", tool="ami_place_stayed", multi=True)
for _n, _g in GAP.items():
    CASES[_n] = dict(nut="stayed.nut", tool="ami_place_stayed", gap=_g)


def run_group(nut, names):
    env = dict(GAME_DIR=os.environ["GAME_DIR"], PORT=PORT, NUT="ingame/" + nut,
               PAK=os.environ.get("PAK", "dist/ami.pak"))
    p = sh(["ingame/game.sh"], env)
    ok = True
    try:
        for k, name in enumerate(names):
            c = CASES[name]
            if "multi" in c:
                run_multi(name, c, k)
                continue
            if "between" in c:
                run_between(name, c["ns"], k)
                continue
            if "half" in c:
                run_half(name, k)
                continue
            if "gap" in c:
                run_gap(name, c["gap"], k)
                continue
            if "stayed" in c:
                run_stayed(name, c, k)
                continue
            sx, sy, w, h = c["box"]
            org = c.get("origin", SAMPLE_ORIGIN)
            hh = 0
            ref = mcp(DUMP + f"return ami_dump({org[0] + sx}, {org[1] + sy}, {w}, {h}, {hh});")
            tool = open(os.path.join(ADDON, "work", "script_tools_v", c["tool"], "tool.nut"), encoding="utf-8").read()
            bx, by = TOOL_BASE[0] + 40 * (k % 10), TOOL_BASE[1] + 40 * (k // 10)
            R = 14
            code = strip(tool) + "\n" + DUMP + f"local r = work(player_x(0), coord3d({bx}, {by}, 0), {c['keys']});\nreturn (r == null ? \"ok\" : r) + \"\\n\" + ami_dump({bx - R}, {by - R}, {2 * R + 1}, {2 * R + 1}, {hh});"
            got = mcp(code)
            head, _, got_dump = got.partition("\n")
            gmap = {pos: v for pos, v in parse(got_dump).items() if v != ("-", "-")} if head == "ok" else {}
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
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "build_tools.py"), "--out", os.path.join(ADDON, "work", "script_tools_v"), "--trim", "0", "--all"], check=True)
    groups = {}
    for n in names:
        groups.setdefault(CASES[n]["nut"], []).append(n)
    ok = True
    for nut, ns in groups.items():
        ok = run_group(nut, ns) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
