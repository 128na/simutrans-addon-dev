"""交差点の信号機を置くツール ami_place_signal（#1171）を、ゲームで確かめる。

使い方（アドオンのディレクトリで。先に python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
    GAME_DIR=<検証用のフォルダ> PORT=<ポート> python -X utf8 script_tools/verify_signal.py

1. 形: 中心の幅 × 高さ 9 通り（1〜3 タイル）× 十字と T 字路 4 向きの 45 通りを、道路だけで敷いてツールを流し、置いた標識（マスと名前）を、
   readme.txt の「4・6 車線の信号機」の置き方（下の expected。ツールと別に書いたもの）と比べる。クリックは中心か腕の先の道路。
2. もう一度流すと置かずに理由が返る。Shift で全部外れる。
3. 断る形（別の標識がある・出口が道路の端・上り坂・下り坂の腕・橋の端・バス停・道路が無い所のクリック・交差点が無い）で、何も置かれないこと。路面表示がある交差点には置けること。
4. 途中で置けなくなったとき、置いた分が外れること（置く前の検査 ami_sig_why を無効にし、道路の無いマスを置く一覧に足して起こす）。
5. 6 車線の十字の命令の数が OPS_LIMIT 以下であること。
6. 地図を 90 度ずつ回した 3 つの状態（画面の回すボタンを押す）で、十字と T 字 4 向きを 4 車線と 4 車線 × 6 車線で置き、柱の名前が画面の向きに合うこと。
右側通行の地図（2 車線は右側通行用、4・6 車線は断る）は、この道具では流さない（左側通行の保存データを使う。2026-12-23 に保存データの写しの 1038 バイト目を書き換えて手で確かめた）。終わるとゲームを閉じる（KEEP=1 なら開いたまま）。
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import verify as v  # noqa: E402

ADDON = v.ADDON
P = "ami_sign_traffic_light"
NW, SE, TSE, TNW, STOP = P + "_mast_nw", P + "_mast_se", P + "_mast_t_se", P + "_mast_t_nw", P + "_stop"
ROAD = "ami_road_general"
DUMP = '''function ami_dump_s(x0, y0, x1, y1) {
local s = "";
for (local y = y0; y <= y1; y++) for (local x = x0; x <= x1; x++) {
local o = square_x(x, y).get_ground_tile().find_object(mo_roadsign);
if (o != null) s += x + "," + y + " " + o.get_desc().get_name() + "\\n";
}
return s;
}
'''
MISS = ["", "N", "E", "S", "W"]
# 6 車線の十字の命令の数の上限（2026-12-23 に測った値は、中心のクリック 34484、腕の端の 2 回の合計 143195）。本体は 1 回の進みで 10000 命令まで流し、超えた分は次の進みに回る
# （画面のクリックで、分かれても置けて、断る理由の文も出ることを 2026-12-23 に確かめた。verify_auto_ops.py と同じ考え方）
OPS_LIMIT = 45000          # 中心をクリック
OPS_LIMIT_FAR = 200000     # 腕の端をクリックして外し、置き直す 2 回の合計
ARM = 4   # 腕の長さ（中心の端から）


def lines(x0, y0, w, h, miss):
    """道路の直線 [(x0, y0, x1, y1), …]（列ごとに 1 本。無い腕は中心の端まで）"""
    out = []
    for i in range(w):
        out.append((x0 + i, y0 if miss == "N" else y0 - ARM, x0 + i, y0 + h - 1 if miss == "S" else y0 + h - 1 + ARM))
    for j in range(h):
        out.append((x0 if miss == "W" else x0 - ARM, y0 + j, x0 + w - 1 if miss == "E" else x0 + w - 1 + ARM, y0 + j))
    return out


def lay(segs):
    return "".join(f"command_x.build_way(player_x(0), coord3d({a},{b},0), coord3d({c},{d},0), way_desc_x(\"{ROAD}\"), true);\n" for a, b, c, d in segs)


def expected(x0, y0, w, h, miss):
    """説明書の置き方（左側通行）"""
    if w == 1 and h == 1:
        return {(x0, y0): P}
    e = {}
    if miss != "N":
        e[(x0, y0 - 1)] = NW          # 北の出口は西の列
    if miss != "E":
        e[(x0 + w, y0)] = NW          # 東の出口は北の列
    if miss != "S":
        e[(x0 + w - 1, y0 + h)] = SE  # 南の出口は東の列
    if miss != "W":
        e[(x0 - 1, y0 + h - 1)] = SE  # 西の出口は南の列
    for i in range(w):
        for j in range(h):
            e[(x0 + i, y0 + j)] = STOP
    # T 字の突き当たり。無い腕の反対から突き当たる
    far = {"S": ((x0 + w - 1, y0 + h - 1), TSE), "E": ((x0 + w - 1, y0), TSE), "N": ((x0, y0), TNW), "W": ((x0, y0 + h - 1), TNW)}
    if miss:
        e[far[miss][0]] = far[miss][1]
    return e


def rotated(want, r):
    """地図を r 回（90 度ずつ）回した画面で、説明書どおりになる置き方。置くマスは同じで、柱の名前が画面の向きで変わる
    （出口の柱は腕が 90 度進むごとに NW → NW → SE → SE、突き当たりの柱は無い腕が同じ順に変わる）"""
    masts = {NW: ["N", "E"], SE: ["S", "W"], TNW: ["W", "N"], TSE: ["E", "S"]}
    turn = {a: "NESW"[("NESW".index(a) + r) % 4] for a in "NESW"}
    out = {}
    for pos, (name, arm) in want.items():
        if arm:
            group = (NW, SE) if name in (NW, SE) else (TNW, TSE)
            name = next(n for n in group if turn[arm] in masts[n])
        out[pos] = name
    return out


def arms_of(x0, y0, w, h, miss, want):
    """expected の各マスに、柱が向く腕（突き当たりは無い腕。柱が無ければ空）を付ける"""
    out = {}
    for (x, y), name in want.items():
        arm = ""
        if name in (NW, SE):
            arm = "N" if y == y0 - 1 else "S" if y == y0 + h else "W" if x == x0 - 1 else "E"
        elif name in (TNW, TSE):
            arm = miss
        out[(x, y)] = (name, arm)
    return out


def stair(x0, y0, w, h, r, k):
    """角 r（0 南西・1 北西・2 北東・3 南東）の左折バイパスの階段の道路のマスを順に（auto.nut の ami_bp_marks と同じ形）"""
    pts = [(-2, 0), (-2, 1), (-1, 1)] if k == 1 else [(-3, 0), (-3, 1), (-2, 1), (-2, 2), (-1, 2)]
    out = []
    for i, j in pts:
        for _ in range(r):
            i, j = -j - 1, i
        out.append((x0 + (w - 1 if r >= 2 else 1) + i, y0 + (h - 1 if r in (0, 3) else 1) + j))
    return out


def parse(text):
    out = {}
    for line in text.strip().split("\n"):
        if line:
            pos, name = line.split(" ")
            out[tuple(int(a) for a in pos.split(","))] = name
    return out


class Game:
    def __init__(self):
        self.tool = v.strip(open(os.path.join(ADDON, "work", "script_tools_v", "ami_place_signal", "tool.nut"), encoding="utf-8").read())
        self.ok = True

    def run(self, x0, y0, click, keys=0, pre="", post="", z=0):
        """道路などを敷いて（pre）ツールを流し、(返り値, 周りの標識) を返す"""
        code = (self.tool + "\n" + DUMP + pre + post
                + f"local r = work(player_x(0), coord3d({click[0]}, {click[1]}, {z}), {keys});\n"
                + f"return (r == null ? \"ok\" : r) + \"\\n\" + ami_dump_s({x0 - 8}, {y0 - 8}, {x0 + 10}, {y0 + 10});")
        head, _, dump = v.mcp(code).partition("\n")
        return head, parse(dump)

    def check(self, name, cond, detail=""):
        print(f"[verify-signal] {name}: {'よい' if cond else '違う'}{'' if cond else ' ' + str(detail)}")
        self.ok = self.ok and cond


def main():
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "build_tools.py"), "--out", os.path.join(ADDON, "work", "script_tools_v")], check=True)
    env = dict(GAME_DIR=os.environ["GAME_DIR"], PORT=v.PORT, NUT="script_tools/empty.nut", PAK=os.environ.get("PAK", "dist/ami.pak"))
    v.sh(["ingame/game.sh"], dict(env, GAME_ARGS="-screensize 1400x900"))
    g = Game()
    try:
        # 1・2. 45 通り
        k = 0
        for w in (1, 2, 3):
            for h in (1, 2, 3):
                for miss in MISS:
                    x0, y0 = 40 + 30 * (k % 9), 40 + 30 * (k // 9)
                    k += 1
                    want = expected(x0, y0, w, h, miss)
                    click = (x0, y0) if k % 2 else (x0, y0 + h + 2 if miss != "S" else y0 - 3)
                    head, got = g.run(x0, y0, click, pre=lay(lines(x0, y0, w, h, miss)))
                    label = f"{w}x{h} {'十字' if not miss else 'T字(' + miss + 'の腕なし)'}"
                    g.check(label, head == "ok" and got == want, (head, sorted(got.items()), sorted(want.items())))
                    head2, got2 = g.run(x0, y0, click)
                    g.check(label + " もう一度", head2 != "ok" and got2 == want, head2)
                    head3, got3 = g.run(x0, y0, click, keys=1)
                    g.check(label + " Shift で外す", head3 == "ok" and got3 == {}, (head3, got3))
        # 左折バイパス（4 隅。k=1 は角の 1 マス、k=2 は 2 マス手前で分ける 5 マスの階段）。出口の柱は交差点のすぐのマスのまま
        k = 0
        for w, h in ((2, 2), (3, 3), (2, 3), (3, 2)):
            for bk in (1, 2):
                x0, y0 = 40 + 30 * (k % 4), 400 + 30 * (k // 4)
                k += 1
                segs = lines(x0, y0, w, h, "")
                for r in range(4):
                    pts = stair(x0, y0, w, h, r, bk)
                    segs += [(a[0], a[1], b[0], b[1]) for a, b in zip(pts, pts[1:])]
                head, got = g.run(x0, y0, (x0, y0), pre=lay(segs))
                want = expected(x0, y0, w, h, "")
                g.check(f"{w}x{h} 左折バイパス k={bk}", head == "ok" and got == want, (head, sorted(got.items())))
        # 左折の合流がある T 字（4 車線と 6 車線 × 4 車線。k=1 と k=2。枝のある側の 2 隅）
        k = 0
        for w, h in ((2, 2), (3, 2)):
            for bk in (1, 2):
                for miss, corners in (("N", (0, 3)), ("E", (0, 1)), ("S", (1, 2)), ("W", (2, 3))):
                    x0, y0 = 40 + 30 * (k % 8), 480 + 30 * (k // 8)
                    k += 1
                    segs = lines(x0, y0, w, h, miss)
                    for r in corners:
                        pts = stair(x0, y0, w, h, r, bk)
                        segs += [(a[0], a[1], b[0], b[1]) for a, b in zip(pts, pts[1:])]
                    head, got = g.run(x0, y0, (x0, y0), pre=lay(segs))
                    want = expected(x0, y0, w, h, miss)
                    g.check(f"{w}x{h} T字({miss}の腕なし) 左折の合流 k={bk}", head == "ok" and got == want, (head, sorted(got.items())))
        # 2 車線の腕がある形の左折の合流（両側に付くマスは 4 方向になる）
        k = 0
        for w, h, miss, corners, bk in ((1, 1, "", (0, 1, 2, 3), 1), (1, 1, "", (0, 1, 2, 3), 2), (1, 1, "N", (0, 3), 1), (1, 1, "W", (2, 3), 2),
                                        (1, 2, "", (0, 1, 2, 3), 1), (2, 1, "", (0, 1, 2, 3), 1), (2, 1, "N", (0, 3), 1), (1, 3, "E", (0, 1), 2)):
            x0, y0 = 40 + 30 * (k % 8), 640 + 30 * (k // 8)
            k += 1
            segs = lines(x0, y0, w, h, miss)
            for r in corners:
                pts = stair(x0, y0, w, h, r, bk)
                segs += [(a[0], a[1], b[0], b[1]) for a, b in zip(pts, pts[1:])]
            head, got = g.run(x0, y0, (x0, y0), pre=lay(segs))
            want = expected(x0, y0, w, h, miss)
            label = f"{w}x{h} {'十字' if not miss else 'T字(' + miss + 'の腕なし)'} 左折の合流 k={bk}（2 車線の腕）"
            # 4・6 車線の形で、2 車線の腕の両側から 1 マスの合流が付くと、出口のマスが十字になって柱を立てられない
            if bk == 1 and not miss and (w == 1) != (h == 1):
                g.check(label + " は断る", "十字" in head and got == {}, (head, got))
            else:
                g.check(label, head == "ok" and got == want, (head, sorted(got.items())))
        # 合流でない曲がりは外さない（行き止まりへ曲がる道・2 回続けて曲がる道）。合流の角は外す
        x0, y0 = 400, 640
        v.mcp(lay(lines(x0, y0, 1, 1, "") + [(x0 - 3, y0, x0 - 3, y0 - 2), (x0 - 3, y0 - 2, x0 - 2, y0 - 2),
                                              (x0 + 3, y0, x0 + 3, y0 + 1), (x0 + 3, y0 + 1, x0 + 4, y0 + 1), (x0 + 4, y0 + 1, x0 + 4, y0 + 3),
                                              (x0, y0 - 1, x0 - 1, y0 - 1), (x0 - 1, y0 - 1, x0 - 1, y0)]) + "return 1;")
        r = v.mcp(g.tool + f"\nami_locate(coord3d({x0},{y0},0)); ami_sig_strip(); return \"\" + ami_has({x0 - 3},{y0 - 2}) + \" \" + ami_has({x0 + 3},{y0 + 1}) + \" \" + ami_has({x0 + 4},{y0 + 1}) + \" \" + ami_has({x0 - 1},{y0 - 1});")
        g.check("合流でない曲がりは外さない", r.strip() == "true true true false", r)
        # 3. 断る形（4 車線の十字）
        x0, y0 = 40, 240
        roads = lay(lines(x0, y0, 2, 2, ""))
        other = f"command_x.build_sign_at(player_x(0), coord3d({x0 + 2},{y0},0), sign_desc_x.get_available_signs(wt_road).filter(@(i, d) d.get_name() == \"ami_sign_stop\")[0]);\n"
        head, got = g.run(x0, y0, (x0, y0), pre=roads + other)
        g.check("別の標識がある", head.startswith("置けない") and got == {(x0 + 2, y0): "ami_sign_stop"}, (head, got))
        head, got = g.run(x0, y0, (x0, y0), keys=1)
        g.check("Shift は信号機でない標識を外さない", got == {(x0 + 2, y0): "ami_sign_stop"}, (head, got))
        x0 = 80
        short = lay([(x0, y0 - 1, x0, y0 + 5), (x0 + 1, y0 - 1, x0 + 1, y0 + 5), (x0 - 4, y0, x0 + 5, y0), (x0 - 4, y0 + 1, x0 + 5, y0 + 1)])
        head, got = g.run(x0, y0, (x0, y0), pre=short)
        g.check("出口が道路の端", head.startswith("置けない") and got == {}, (head, got))
        x0, y0 = 506, 240   # x=508〜511 は坂（flat_1024_left_3）
        head, got = g.run(x0, y0, (x0, y0), pre=lay([(x0, y0 - 4, x0, y0 + 5), (x0 + 1, y0 - 4, x0 + 1, y0 + 5)]) +
                          f"command_x.build_way(player_x(0), coord3d({x0 - 4},{y0},0), coord3d(513,{y0},8), way_desc_x(\"{ROAD}\"), true);\n"
                          f"command_x.build_way(player_x(0), coord3d({x0 - 4},{y0 + 1},0), coord3d(513,{y0 + 1},8), way_desc_x(\"{ROAD}\"), true);\n")
        g.check("出口が坂", head.startswith("置けない") and got == {}, (head, got))
        x0, y0 = 512, 270   # 西の腕が台地（高さ 8）から下る
        head, got = g.run(x0, y0, (x0, y0), z=8, pre=f"command_x.build_way(player_x(0), coord3d({x0},{y0 - 4},8), coord3d({x0},{y0 + 5},8), way_desc_x(\"{ROAD}\"), true);\n"
                          f"command_x.build_way(player_x(0), coord3d({x0 + 1},{y0 - 4},8), coord3d({x0 + 1},{y0 + 5},8), way_desc_x(\"{ROAD}\"), true);\n"
                          f"command_x.build_way(player_x(0), coord3d(504,{y0},0), coord3d({x0 + 5},{y0},8), way_desc_x(\"{ROAD}\"), true);\n"
                          f"command_x.build_way(player_x(0), coord3d(504,{y0 + 1},0), coord3d({x0 + 5},{y0 + 1},8), way_desc_x(\"{ROAD}\"), true);\n")
        g.check("下り坂の腕", "高さの違う腕" in head and got == {}, (head, got))
        # 出口が橋の端（地面の傾きは 0 で、道だけが坂）
        x0, y0 = 240, 240
        br = ("local br = bridge_desc_x.get_available_bridges(wt_road);\n"
              "local bd = br[0]; foreach (b in br) if (b.get_name().find(\"ami_\") == 0) { bd = b; break; }\n")
        ends = [(x0, y0 - 4, x0, y0 + 1), (x0 + 1, y0 - 4, x0 + 1, y0 + 1), (x0, y0 + 6, x0, y0 + 9), (x0 + 1, y0 + 6, x0 + 1, y0 + 9),
                (x0 - 4, y0, x0 + 5, y0), (x0 - 4, y0 + 1, x0 + 5, y0 + 1)]
        spans = "".join(f"command_x.build_bridge(player_x(0), coord3d({x0 + i},{y0 + 2},0), coord3d({x0 + i},{y0 + 5},0), bd);\n" for i in (0, 1))
        head, got = g.run(x0, y0, (x0, y0), pre=lay(ends) + br + spans)
        g.check("出口が橋の端", head.startswith("置けない") and "橋の端" in head and got == {}, (head, got))
        # 出口にバス停（車庫は行き止まりにだけ建つので、出口には置けない）
        x0, y0 = 280, 240
        stop = (f"local st = building_desc_x.get_available_stations(building_desc_x.station, wt_road, good_desc_x.passenger);\n"
                f"command_x.build_station(player_x(0), coord3d({x0},{y0 - 1},0), st[0]);\n")
        head, got = g.run(x0, y0, (x0, y0), pre=lay(lines(x0, y0, 2, 2, "")) + stop)
        g.check("出口にバス停", head.startswith("置けない") and "駅" in head and got == {}, (head, got))
        # 路面表示がある交差点には置ける
        x0, y0 = 360, 240
        v.mcp(lay(lines(x0, y0, 2, 2, "")) + "return 1;")
        auto = v.strip(open(os.path.join(ADDON, "work", "script_tools_v", "ami_place_auto", "tool.nut"), encoding="utf-8").read())
        mk = v.mcp(auto + f"\nlocal e = work(player_x(0), coord3d({x0},{y0},0), 0); return e == null ? \"ok\" : e;")
        head, got = g.run(x0, y0, (x0, y0))
        g.check("路面表示がある交差点", mk.strip() == "ok" and head == "ok" and got == expected(x0, y0, 2, 2, ""), (mk, head, got))
        head, got = g.run(200, 250, (200, 250))
        g.check("道路の無い所", "道路が無い" in head and got == {}, head)
        head, got = g.run(120, 240, (120, 240), pre=lay([(120, 236, 120, 250)]))
        g.check("交差点が無い", head != "ok" and got == {}, head)
        # 4. 途中で失敗したら外す
        x0, y0 = 160, 240
        head, got = g.run(x0, y0, (x0, y0), pre=lay(lines(x0, y0, 2, 2, "")),
                          post="ami_sig_why = @(p) null;\nlocal orig = ami_sig_plan;\n"
                               f"ami_sig_plan = function(c, left) {{ local p = orig(c, left); p.append([ami_SIG_STOP, {x0 + 7}, {y0 + 7}, 0]); return p; }};\n")
        g.check("途中で失敗したら置いた分を外す", head.startswith("置けない") and got == {}, (head, got))
        # 5. 命令の数
        x0, y0 = 200, 300
        v.mcp(lay(lines(x0, y0, 3, 3, "")) + "return 1;")
        ops = v.mcp(g.tool + f"\nlocal a = get_ops_total(); work(player_x(0), coord3d({x0 + 1},{y0 + 1},0), 0); return get_ops_total() - a;")
        print(f"[verify-signal] 6 車線の十字の命令の数（中心をクリック）: {ops}")
        ops2 = v.mcp(g.tool + f"\nlocal a = get_ops_total(); work(player_x(0), coord3d({x0 + 1},{y0 + 6},0), 1); work(player_x(0), coord3d({x0 + 1},{y0 + 6},0), 0); return get_ops_total() - a;")
        print(f"[verify-signal] 同じ十字の腕の端をクリックして外し、置き直した命令の数: {ops2}")
        g.check("命令の数の上限", int(ops) <= OPS_LIMIT and int(ops2) <= OPS_LIMIT_FAR, (ops, ops2))
        # 6. 回した地図。スクリプトの座標は回しても変わらないので、同じ座標に敷いて流し、名前だけを比べる
        k = 0
        for r in (1, 2, 3):
            v.mcp("gui.click(1103, 16); return 1;")   # 画面の上の、地図を回すボタン（1400x900）
            mark = v.mcp("return coord_to_string(coord(0, 0));")
            x, y = (int(a) for a in mark.strip().split(","))
            seen = (0 if y == 0 else 3) if x == 0 else (1 if y == 0 else 2)
            g.check(f"地図を回した（{r * 90} 度）", seen == r, mark)
            for w, h in ((2, 2), (2, 3)):
                for miss in MISS:
                    x0, y0 = 40 + 30 * (k % 10), 560 + 30 * (k // 10)
                    k += 1
                    base = expected(x0, y0, w, h, miss)
                    want = rotated(arms_of(x0, y0, w, h, miss, base), r)
                    head, got = g.run(x0, y0, (x0, y0), pre=lay(lines(x0, y0, w, h, miss)))
                    label = f"{r * 90} 度 {w}x{h} {'十字' if not miss else 'T字(' + miss + 'の腕なし)'}"
                    g.check(label, head == "ok" and got == want, (head, sorted(got.items()), sorted(want.items())))
    finally:
        if not os.environ.get("KEEP"):
            v.sh(["ingame/game.sh", "STOP"], env)
    return 0 if g.ok else 1


if __name__ == "__main__":
    sys.exit(main())
