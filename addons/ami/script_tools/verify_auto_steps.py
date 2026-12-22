"""ami_place_auto が、路面表示を置かない所の段差で止まらず、置く所の段差・傾きでは断ることを、ゲームで確かめる（#1084）。

使い方（アドオンのディレクトリで。先に python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
    GAME_DIR=<検証用のフォルダ> PORT=<ポート> python -X utf8 script_tools/verify_auto_steps.py

1. 置かない所の段差: 腕の長い 4 車線の十字（南北・東西 2 列ずつ）を何も無い地面に道路で敷き、腕の途中の直線の車線の線（ami_mark_lane*。自動設置は置かない。auto.nut の ami_drop_lanes）だけが
   通る、腕の外の端のタイル（x4 の既定の trim 3 では、腕の端の 3 タイル）を 1 タイル下げて（道路の端のタイルだけが、道路を敷いたまま下げられる）、中心の北西のタイルをクリックする。置ける（表示が置かれる）。
   以前は、景観を組んだ直後（置かない部品を外す前）に全部のタイルを検査したので、置かない所の段差で「置けない（…）: 高さが違う」と止まった。
2. 置く所の段差・傾き: ラウンドアバウト（輪 3x3 と 4 方向の腕。道路を敷く）の輪の穴（道路が無く、表示を置くタイル）を 1 タイル下げる・傾けて、輪のタイルをクリックする。
   「置けない（…）: 高さが違う」「置けない（…）: 傾いている」と断り、何も置かない。
終わるとゲームを閉じる（KEEP=1 なら開いたまま）。
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import verify as v  # noqa: E402

ADDON = v.ADDON
G = "ami_road_general"
SIZE = 22   # 十字を敷く正方形の一辺（中心の 2x2 は 10〜11）


def lay(bx, by):
    """4 車線の十字（東西の 2 行・南北の 2 列。中心の 2x2 は (10,10)〜(11,11)）"""
    code = f'function bw(x0, y0, x1, y1) {{ return command_x.build_way(player_x(0), coord3d(x0, y0, 0), coord3d(x1, y1, 0), way_desc_x("{G}"), true); }}\n'
    # 腕は、置かない車線の線（中心から 5〜3 タイル外。ツールの --trim 3 の既定）の外の端までにする。道路の端のタイルだけが、道路を敷いたまま下げられる
    code += f"bw({bx + 5}, {by + 10}, {bx + 16}, {by + 10}); bw({bx + 5}, {by + 11}, {bx + 16}, {by + 11});\n"
    code += f"bw({bx + 10}, {by + 5}, {bx + 10}, {by + 16}); bw({bx + 11}, {by + 5}, {bx + 11}, {by + 16});\nreturn 0;"
    return code


def lay_ra(bx, by):
    """ラウンドアバウト: 輪（中心 (bx+10, by+10) の周り 3x3）と、4 方向の腕（8 タイル）"""
    cx, cy = bx + 10, by + 10
    code = f'function bw(x0, y0, x1, y1) {{ return command_x.build_way(player_x(0), coord3d(x0, y0, 0), coord3d(x1, y1, 0), way_desc_x("{G}"), true); }}\n'
    code += f"bw({cx - 1}, {cy - 1}, {cx + 1}, {cy - 1}); bw({cx + 1}, {cy - 1}, {cx + 1}, {cy + 1}); bw({cx + 1}, {cy + 1}, {cx - 1}, {cy + 1}); bw({cx - 1}, {cy + 1}, {cx - 1}, {cy - 1});\n"
    code += f"bw({cx + 1}, {cy}, {cx + 8}, {cy}); bw({cx - 8}, {cy}, {cx - 1}, {cy}); bw({cx}, {cy - 8}, {cx}, {cy - 1}); bw({cx}, {cy + 1}, {cx}, {cy + 8});\nreturn 0;"
    return code


def plan(tool, bx, by):
    """置く部品が通るタイルと、置かない（道路だけの）タイルを、置かずに調べる。戻り: (置くタイルの集合, 道路だけのタイルの一覧)"""
    code = tool + f"""
ami_pl = player_x(0);
local r = ami_scene(coord3d({bx + 10}, {by + 10}, 0), 0);
if (r != null) return "ERR " + r;
local placed = {{}};
foreach (p in ami_tiles()) placed[p[0] + "," + p[1]] <- 1;
local s = "";
foreach (p in ami_roadlist) if (!((p[0] + "," + p[1]) in placed)) s += p[0] + "," + p[1] + " ";
local t = "";
foreach (k, vv in placed) t += k + " ";
return s + "|" + t;"""
    out = v.mcp(code)
    if out.startswith("ERR"):
        raise RuntimeError(out)
    road_only, _, placed = out.partition("|")
    pts = lambda s: [tuple(int(n) for n in q.split(",")) for q in s.split()]
    return set(pts(placed)), pts(road_only)


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def marks(x0, y0):
    d = v.parse(v.mcp(v.DUMP + f"return ami_dump({x0}, {y0}, {SIZE}, {SIZE}, 0);"))
    return sum(1 for p, (r, m) in d.items() if m != "-")


def run_case(tool, label, bx, by, prep, want, ra=False):
    """道路を敷き、prep(置くタイル, 道路だけのタイル) が返すコード（地面を変える）を流して、クリックする。want(返り値の文, 置かれたタイル数) で結果を見る"""
    print(f"[verify-auto-steps] {label}: 道路を敷く:", v.mcp(lay_ra(bx, by) if ra else lay(bx, by))[:80])
    placed, road_only = (set(), []) if ra else plan(tool, bx, by)
    code, tile = prep(placed, road_only)
    print(f"[verify-auto-steps] {label}: 地面を変える（{tile}）:", v.mcp(code)[:120])
    cx = bx + 11 if ra else bx + 10   # ラウンドアバウトは、輪の東の辺の中ほどのタイル
    head = v.work_head(v.mcp(tool + f"\nreturn work(player_x(0), coord3d({cx}, {by + 10}, 0), 0);"))
    n = marks(bx, by)
    ok = want(head, n)
    print(f"[verify-auto-steps] {label}: {'期待どおり' if ok else '違う'}（返り値: {head[:100]}、置かれた表示 {n} タイル）")
    return ok


def main():
    out = os.path.join(ADDON, "work", "script_tools_steps")
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "build_tools.py"), "--out", out], check=True)
    tool = v.strip(open(os.path.join(out, "ami_place_auto", "tool.nut"), encoding="utf-8").read())
    env = dict(GAME_DIR=os.environ["GAME_DIR"], PORT=v.PORT, NUT="script_tools/empty.nut", PAK=os.environ.get("PAK", "dist/ami.pak"))
    v.sh(["ingame/game.sh"], env)
    ok = True
    try:
        def lower(tile):
            return f"return command_x.set_slope(player_x(0), coord3d({tile[0]}, {tile[1]}, 0), slope.all_down_slope) == null ? \"ok\" : \"NG\";"

        def prep_free(bx, by):
            def f(placed, road_only):
                # 置かない道路だけのタイルのうち、置くタイルからいちばん遠い物（腕の外側の端）
                t = max(road_only, key=lambda p: min(cheb(p, q) for q in placed))
                assert min(cheb(t, q) for q in placed) >= 2, "置かない所が見つからない"
                return lower(t), t
            return f

        def hole(bx, by):
            return (bx + 10, by + 10)

        def prep_hole_step(placed, road_only):
            t = hole(340, 950)
            return lower(t), t

        def prep_hole_slope(placed, road_only):
            t = hole(380, 950)
            return f"return command_x.set_slope(player_x(0), coord3d({t[0]}, {t[1]}, 0), slope.north) == null ? \"ok\" : \"NG\";", t

        ok = run_case(tool, "置かない所の段差（道路だけのタイル）", 300, 950, prep_free(300, 950), lambda h, n: h == "ok" and n > 0) and ok
        ok = run_case(tool, "置く所の段差（輪の穴）", 340, 950, prep_hole_step, lambda h, n: h.startswith("置けない（") and "高さが違う" in h and n == 0, ra=True) and ok
        ok = run_case(tool, "置く所の傾き（輪の穴）", 380, 950, prep_hole_slope, lambda h, n: h.startswith("置けない（") and "傾いている" in h and n == 0, ra=True) and ok
    finally:
        if not os.environ.get("KEEP"):
            v.sh(["ingame/game.sh", "STOP"], env)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
