"""道路に合わせて景観を置くツール ami_place_auto（#819）を、ゲームで確かめる。

使い方（アドオンのディレクトリで。先に python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
    GAME_DIR=<検証用のフォルダ> PORT=<ポート> python -X utf8 script_tools/verify_auto.py [<ケース名> …] [--remeasure]

手順:
1. 手本（ingame/*_sample.nut。verify.py の CASES の区画）の道路の占有を、ゲームに敷いて測る（work/auto_footprints.json に控える。--remeasure で測り直す）。
2. ケースごとに、その占有（verify.py の rot の向きに回したもの）を何も無い地面に道路（ami_road_general の直線）だけで敷く。
   道路のつながる向きは手本と違うが、ツールは占有だけを読む。
3. 期待は、これまでの 1 景観ごとのツール（ami_place_<景観>。#803 で手本と同じ結果を確かめた）を、別の何も無い地面にキー付きで置いた表示。
4. ami_place_auto を、道路の 2 か所（クリック位置に近い所と、いちばん遠い腕の端）でクリックし、置いた表示（名前・つながる向き）が期待と同じかを比べる。
ツールは --trim 0 のもの（手本と同じ長さの腕）を使う。終わるとゲームを閉じる（KEEP=1 なら開いたまま）。
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import verify as v  # noqa: E402

ADDON = v.ADDON
FOOT = os.path.join(ADDON, "work", "auto_footprints.json")
DUMP_M = '''function ami_dump_m(x0, y0, w, h) {
local s = "";
for (local y = 0; y < h; y++) for (local x = 0; x < w; x++) {
local t = square_x(x0 + x, y0 + y).get_ground_tile();
local m = t.get_way(wt_rail);
if (m != null) s += x + "," + y + " " + m.get_desc().get_name() + "/" + m.get_dirs() + "\\n";
}
return s;
}
'''
# 道路の占有に出てはいけない・出なくてよい物の注: 高速道路の見本は道路の名前が違うが、占有だけを使うので一般道路で敷く
G = "ami_road_general"


def lane_tiles(dump):
    return {l.split(" ")[0] for l in dump.strip().split("\n") if " ami_mark_lane" in l}


def strip_lane(dump, lanes=None):
    """腕の途中の直線の車線の線（ami_mark_lane*）は、ツールが置かない（#819。交差点の表示と同じタイルの車線の線と、その外側の 1 タイルだけは置く）。
    手本で車線の線があり、ツールには無いタイル（lanes）は、両方から外して比べる"""
    lines = dump.strip().split("\n")
    if lanes is None:
        lanes = lane_tiles(dump)
    return "\n".join(l for l in lines if l.split(" ")[0] not in lanes)


def rotate(tiles, click, k):
    out = []
    for x, y in tiles:
        dx, dy = x - click[0], y - click[1]
        for _ in range(k):
            dx, dy = -dy, dx
        out.append((click[0] + dx, click[1] + dy))
    return out


def measure(only):
    """手本の区画の道路の占有（区画の中の座標）を測る"""
    cases = {n: c for n, c in v.CASES.items() if "stayed" not in c and (not only or n in only)}
    groups = {}
    for n, c in cases.items():
        groups.setdefault(c["nut"], []).append(n)
    out = {}
    for nut, names in groups.items():
        env = dict(GAME_DIR=os.environ["GAME_DIR"], PORT=v.PORT, NUT="ingame/" + nut, PAK=os.environ.get("PAK", "dist/ami.pak"))
        v.sh(["ingame/game.sh"], env)
        try:
            for n in names:
                c = cases[n]
                sx, sy, w, h = c["box"]
                ox, oy = v.SAMPLE_ORIGIN
                dump = v.mcp(v.DUMP + f"return ami_dump({ox + sx}, {oy + sy}, {w}, {h}, 0);")
                tiles = [list(p) for p, (r, m) in v.parse(dump).items() if r != "-"]
                out[n] = dict(tool=c["tool"], keys=c["keys"], rot=c.get("rot", 0), click=list(c["click"]), tiles=tiles)
        finally:
            if not os.environ.get("KEEP"):
                v.sh(["ingame/game.sh", "STOP"], env)
    return out


def run_lines(tiles, dx, dy):
    """占有を、行ごとの連続に分けて道路の直線として敷くスクリプト"""
    rows = {}
    for x, y in tiles:
        rows.setdefault(y, []).append(x)
    # コマンドラインの長さ（Windows は 32767 字まで）に収めるため、敷く呼び出しは短い関数にまとめる
    code = f'function ami_bw(x0, y0, x1, y1) {{ command_x.build_way(player_x(0), coord3d(x0, y0, 0), coord3d(x1, y1, 0), way_desc_x("{G}"), true); }}\n'
    for y, xs in sorted(rows.items()):
        xs.sort()
        s = p = xs[0]
        for x in xs[1:] + [None]:
            if x is None or x != p + 1:
                code += f'ami_bw({s + dx}, {y + dy}, {p + dx}, {y + dy});\n'
                s = x
            p = x
    return code


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    foot = None
    if os.path.isfile(FOOT) and "--remeasure" not in sys.argv:
        foot = json.load(open(FOOT, encoding="utf-8"))
        if args and not all(a in foot for a in args):
            foot = None
    if foot is None:
        os.makedirs(os.path.dirname(FOOT), exist_ok=True)
        foot = measure(args)
        json.dump(foot, open(FOOT, "w", encoding="utf-8"), ensure_ascii=False)
    # 高速道路の分岐・合流（g_*）は、枝が本線とつながる向き（道路のつながる向き）を読むので、道路の実物の敷き方が要る。verify_auto_dm.py で確かめる
    names = [n for n in foot if (not args or n in args) and not n.startswith("g_")]
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "build_tools.py"), "--out", os.path.join(ADDON, "work", "script_tools_v"), "--trim", "0", "--all"], check=True)
    env = dict(GAME_DIR=os.environ["GAME_DIR"], PORT=v.PORT, NUT="script_tools/empty.nut", PAK=os.environ.get("PAK", "dist/ami.pak"))
    v.sh(["ingame/game.sh"], env)
    ok = True
    try:
        auto = open(os.path.join(ADDON, "work", "script_tools_v", "ami_place_auto", "tool.nut"), encoding="utf-8").read()
        for k, n in enumerate(names):
            c = foot[n]
            click = tuple(c["click"])
            tiles = [tuple(t) for t in c["tiles"]]
            if c["rot"]:
                tiles = rotate(tiles, click, c["rot"])
            R = 14
            ref_base = (100 + 40 * (k % 10), 300 + 40 * (k // 10))   # 期待を置く所（クリックするタイルの位置）
            tool = open(os.path.join(ADDON, "work", "script_tools_v", c["tool"], "tool.nut"), encoding="utf-8").read()
            code = v.strip(tool) + "\n" + DUMP_M + f"local r = work(player_x(0), coord3d({ref_base[0]}, {ref_base[1]}, 0), {c['keys']});\nreturn (r == null ? \"ok\" : r) + \"\\n\" + ami_dump_m({ref_base[0] - R}, {ref_base[1] - R}, {2 * R + 1}, {2 * R + 1});"
            head, _, want = v.mcp(code).partition("\n")
            if head != "ok":
                print(f"[verify-auto] {n}: 期待を作れない（{head}）")
                ok = False
                continue
            # クリックするタイル: 近い所（クリックに近い道路）と、いちばん遠い所（腕の端）
            def d(t):
                return abs(t[0] - click[0]) + abs(t[1] - click[1])
            near = min(tiles, key=d)
            far = max(tiles, key=d)
            for label, tgt in (("近い所", near), ("腕の端", far)):
                base = (100 + 40 * (k % 10), 600 + 80 * (k // 10) + (0 if label == "近い所" else 40))
                dx, dy = base[0] - click[0], base[1] - click[1]
                lay = run_lines(tiles, dx, dy)
                keys = 1 if n == "x4s" else 0
                v.mcp(lay + "return 0;")   # 敷くのと置くのを分ける（1 回のコマンドラインは 32767 字まで）
                code = v.strip(auto) + "\n" + DUMP_M + (f"local r = work(player_x(0), coord3d({tgt[0] + dx}, {tgt[1] + dy}, 0), {keys});\n"
                       f"return (r == null ? \"ok\" : r) + \"\\n\" + ami_dump_m({base[0] - R}, {base[1] - R}, {2 * R + 1}, {2 * R + 1});")
                head, _, got = v.mcp(code).partition("\n")
                same = head == "ok" and strip_lane(got, lane_tiles(want) - lane_tiles(got)) == strip_lane(want, lane_tiles(want) - lane_tiles(got))
                print(f"[verify-auto] {n} ({label} {tgt[0] - click[0]:+d},{tgt[1] - click[1]:+d}): {'同じ' if same else '違う'}（work の返り値: {head}）")
                if not same:
                    ok = False
                    if head == "ok":
                        ig = lane_tiles(want) - lane_tiles(got)
                        wl, gl = set(strip_lane(want, ig).split("\n")), set(strip_lane(got, ig).split("\n"))
                        print("  期待にだけ:", sorted(wl - gl)[:6], "\n  ツールにだけ:", sorted(gl - wl)[:6])
    finally:
        if not os.environ.get("KEEP"):
            v.sh(["ingame/game.sh", "STOP"], env)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
