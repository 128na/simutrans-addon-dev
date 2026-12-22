"""ami_place_auto の高速道路の分岐・合流（地上と高架。#819・#795 の 5 部品。Shift の 1 車線の枝は #1093）を、ゲームで確かめる。

使い方（アドオンのディレクトリで。先に python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
    GAME_DIR=<検証用のフォルダ> PORT=<ポート> python -X utf8 script_tools/verify_auto_dm.py

手本は ingame/expwy_main_sample.nut（原点 (120,40)。地上と、y+45 の高架。8 区画ずつ）。同じ道路（高架は橋脚つき）から路面表示だけ抜いたものを
別の場所に敷き、本線の道路の 2 か所（表示の始め f=0 と、本線の遠い端）をクリックして、置いた表示（名前・つながる向き）を手本と比べる。
2 か所目のクリックは、すでに表示があるので、上書きせずに断ることを見る（#819。表示は変わらない）。
続けて、枝が 1 車線の道路の手本（ingame/expwy_lane_sample.nut。地上）を同じように比べる（Shift を押したクリック）。高架の分岐・合流の Shift のクリックは、
置かずに理由を返すことを見る。
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import verify as v  # noqa: E402

ADDON = v.ADDON
LAYS = {"DE": (6, 8), "DS": (30, 4), "DW": (58, 8), "DN": (76, 14), "ME": (6, 30), "MS": (30, 26), "MW": (58, 30), "MN": (76, 36)}
FAR = {"DE": (5, 0), "DS": (0, 5), "DW": (-5, 0), "DN": (0, -5), "ME": (5, 0), "MS": (0, 5), "MW": (-5, 0), "MN": (0, -5)}   # 本線の遠い端（f=L+4 あたり）
SRC = (120, 40)
NEW = (300, 200)
LANE_NEW = (300, 320)   # 1 車線の枝の区画（高架の区画の下）


def marks(dump):
    return {pos: m for pos, (r, m) in v.parse(dump).items() if m != "-"}


def roads_only(nut, new=NEW):
    s = open(os.path.join(ADDON, "ingame", nut), encoding="utf-8").read()
    s = re.sub(r"local ORIGINS = \[\[.*?\]\];", f"local ORIGINS = [[{new[0]}, {new[1]}]];", s, count=1)
    skip = 'if (n.find("ami_mark_") == 0) return;'
    s = re.sub(r"(function way\(tag, n, p0, p1(?:, h = 0)?\) \{)", lambda m: m.group(1) + "\n  " + skip, s, count=1)
    assert skip in s
    return v.strip(s)


def main():
    out = os.path.join(ADDON, "work", "script_tools_dm")
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "build_tools.py"), "--out", out, "--trim", "0"], check=True)
    tool = v.strip(open(os.path.join(out, "ami_place_auto", "tool.nut"), encoding="utf-8").read())
    env = dict(GAME_DIR=os.environ["GAME_DIR"], PORT=v.PORT, NUT="ingame/expwy_main_sample.nut", PAK=os.environ.get("PAK", "dist/ami.pak"))
    v.sh(["ingame/game.sh"], env)
    ok = True
    try:
        ref = {}
        for e in (0, 1):
            for n, (cx, cy) in LAYS.items():
                ref[(e, n)] = marks(v.mcp(v.DUMP + f"return ami_dump({SRC[0] + cx - 8}, {SRC[1] + e * 45 + cy - 8}, 17, 17, {2 * e});"))
        v.mcp(roads_only("expwy_main_sample.nut"))
        for e in (0, 1):
            for n, (cx, cy) in LAYS.items():
                for label, (dx, dy) in (("始め", (0, 0)), ("遠い端", FAR[n])):
                    x, y = NEW[0] + cx + dx, NEW[1] + e * 45 + cy + dy
                    code = tool + "\n" + v.DUMP + (f"local r = work(player_x(0), coord3d({x}, {y}, {2 * e}), 0);\n"
                                                  f"return (r == null ? \"ok\" : r) + \"\\n\" + ami_dump({NEW[0] + cx - 8}, {NEW[1] + e * 45 + cy - 8}, 17, 17, {2 * e});")
                    head, _, dump = v.mcp(code).partition("\n")
                    got, want = marks(dump), ref[(e, n)]
                    if label == "始め":
                        same = head == "ok" and got == want
                    else:
                        # 同じ区画に 2 回目のクリック: すでに表示があるので、上書きせずに断り、表示は変わらない
                        same = head.startswith("置くマスに、すでに") and got == want
                    print(f"[verify-auto-dm] {'高架' if e else '地上'} {n} {label}: {'同じ' if same else '違う'}（{head[:160]}）")
                    if not same:
                        ok = False
                        if head == "ok":
                            print("  手本にだけ:", sorted(set(want.items()) - set(got.items()))[:5], " ツールにだけ:", sorted(set(got.items()) - set(want.items()))[:5])
                    # 次のクリックの比べのため、置いた表示を手本の状態に戻す必要は無い（同じ表示を置き直すだけ）

        def click(x, y, z, keys, ox, oy):
            code = tool + "\n" + v.DUMP + (f"local r = work(player_x(0), coord3d({x}, {y}, {z}), {keys});\n"
                                          f"return (r == null ? \"ok\" : r) + \"\\n\" + ami_dump({ox}, {oy}, 17, 17, {z});")
            head, _, dump = v.mcp(code).partition("\n")
            return head, marks(dump)

        # 高架の Shift は、置かずに理由を返す（表示は変わらない）
        for n, (cx, cy) in LAYS.items():
            head, got = click(NEW[0] + cx, NEW[1] + 45 + cy, 2, 1, NEW[0] + cx - 8, NEW[1] + 45 + cy - 8)
            same = head.startswith("高架には") and got == ref[(1, n)]
            print(f"[verify-auto-dm] 高架 {n} Shift: {'同じ' if same else '違う'}（{head[:160]}）")
            ok = ok and same
        # 1 車線の枝（地上）。手本を別の場所に敷いて読み、道路だけを敷いた区画を Shift でクリックする
        v.mcp(open(os.path.join(ADDON, "ingame", "expwy_lane_sample.nut"), encoding="utf-8").read().replace("[[120, 40]]", f"[[{SRC[0]}, {LANE_NEW[1]}]]"))
        lref = {n: marks(v.mcp(v.DUMP + f"return ami_dump({SRC[0] + cx - 8}, {LANE_NEW[1] + cy - 8}, 17, 17, 0);")) for n, (cx, cy) in LAYS.items()}
        assert all(any(m.startswith("ami_mark_expwy_lane_") for m in map(str, r.values())) for r in lref.values()), "1 車線の手本が敷けていない"
        v.mcp(roads_only("expwy_lane_sample.nut", LANE_NEW))
        for n, (cx, cy) in LAYS.items():
            for label, (dx, dy) in (("始め", (0, 0)), ("遠い端", FAR[n])):
                head, got = click(LANE_NEW[0] + cx + dx, LANE_NEW[1] + cy + dy, 0, 1, LANE_NEW[0] + cx - 8, LANE_NEW[1] + cy - 8)
                want = lref[n]
                same = got == want and (head == "ok" if label == "始め" else head.startswith("置くマスに、すでに"))
                print(f"[verify-auto-dm] 1 車線 {n} {label}: {'同じ' if same else '違う'}（{head[:160]}）")
                if not same:
                    ok = False
                    print("  手本にだけ:", sorted(set(want.items()) - set(got.items()))[:5], " ツールにだけ:", sorted(set(got.items()) - set(want.items()))[:5])
        # 3 本の帯の形から決める経路（auto.nut の ami_dm）の Shift。本線の手前を長くした DE を、表示から 8 マスより遠くでクリックする
        long_new = (LANE_NEW[0], LANE_NEW[1] + 80)
        code = roads_only("expwy_lane_sample.nut", long_new).replace("P(-4, 0)", "P(-20, 0)").replace("P(-4, -1)", "P(-20, -1)")
        code = re.sub(r'\s*lay\("(?!DE")[A-Z]{2}".*', "", code)
        v.mcp(code)
        cx, cy = LAYS["DE"]
        head, got = click(long_new[0] + cx - 12, long_new[1] + cy, 0, 1, long_new[0] + cx - 8, long_new[1] + cy - 8)
        same = head == "ok" and got == lref["DE"]
        print(f"[verify-auto-dm] 1 車線 DE 帯の遠く: {'同じ' if same else '違う'}（{head[:160]}）")
        ok = ok and same
    finally:
        if not os.environ.get("KEEP"):
            v.sh(["ingame/game.sh", "STOP"], env)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
