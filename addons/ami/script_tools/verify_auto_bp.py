"""ami_place_auto の左折バイパス付きの十字（#851・#918）を、ゲームで確かめる。

使い方（アドオンのディレクトリで。先に python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
    GAME_DIR=<検証用のフォルダ> PORT=<ポート> python -X utf8 script_tools/verify_auto_bp.py [--shoot]

手本は ingame/left_turn_diag_sample.nut（原点 (20,20)。区画 A・B・C を x に 40 ずつ。A は南西が k=2・北東が k=1・北西と南東はバイパスなし、B は 4 隅とも k=1、C は 4 隅とも k=2）。
同じ道路（バイパスの階段の道路を含む）から路面表示だけ抜いたものを別の場所に敷き、十字の中心の北西のタイルをクリックして、置いた表示（名前・つながる向き）を手本と比べる。
腕の途中の直線の車線の線（ami_mark_lane*）は、自動設置が置かないので、比べから外す。終わるとゲームを閉じる（KEEP=1 なら開いたまま）。
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import verify as v  # noqa: E402
import verify_auto as va  # noqa: E402

ADDON = v.ADDON
SRC = (20, 20)
NEW = (200, 300)
PLOTS = (0, 40, 80)
GAZE = ("A", "B", "C")


def marks(dump):
    return {pos: m for pos, (r, m) in v.parse(dump).items() if m != "-" and not m.startswith("ami_mark_lane")}


def roads_only(nut):
    s = open(os.path.join(ADDON, "ingame", nut), encoding="utf-8").read()
    s = s.replace("local OX = 20;", f"local OX = {NEW[0]};").replace("local OY = 20;", f"local OY = {NEW[1]};")
    skip = 'if (n.find("ami_mark_") == 0) return;'
    s = re.sub(r"(function way\(tag, n, x0, y0, x1, y1\) \{)", lambda m: m.group(1) + "\n  " + skip, s, count=1)
    assert skip in s
    return v.strip(s)


def main():
    out = os.path.join(ADDON, "work", "script_tools_bp")
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "build_tools.py"), "--out", out, "--trim", "0"], check=True)
    tool = v.strip(open(os.path.join(out, "ami_place_auto", "tool.nut"), encoding="utf-8").read())
    env = dict(GAME_DIR=os.environ["GAME_DIR"], PORT=v.PORT, NUT="ingame/left_turn_diag_sample.nut", PAK=os.environ.get("PAK", "dist/ami.pak"))
    v.sh(["ingame/game.sh"], env)
    ok = True
    try:
        ref = {}
        for dx in PLOTS:
            ref[dx] = marks(v.mcp(v.DUMP + f"return ami_dump({SRC[0] + dx}, {SRC[1]}, 18, 18, 0);"))
        v.mcp(roads_only("left_turn_diag_sample.nut"))
        for keys, label in ((0, "通常"),):
            for dx in PLOTS:
                x, y = NEW[0] + dx + 8, NEW[1] + 8
                code = tool + "\n" + v.DUMP + (f"local r = work(player_x(0), coord3d({x}, {y}, 0), {keys});\n"
                                              f"return (r == null ? \"ok\" : r) + \"\\n\" + ami_dump({NEW[0] + dx}, {NEW[1]}, 18, 18, 0);")
                head, _, dump = v.mcp(code).partition("\n")
                got, want = marks(dump), ref[dx]
                same = head == "ok" and got == want
                print(f"[verify-auto-bp] 区画 {GAZE[PLOTS.index(dx)]} {label}: {'同じ' if same else '違う'}（{head[:200]}）")
                if not same:
                    ok = False
                    if head == "ok":
                        print("  手本にだけ:", sorted(set(want.items()) - set(got.items()))[:8], "\n  ツールにだけ:", sorted(set(got.items()) - set(want.items()))[:8])
                # 同じ場所をもう一度: すでに表示があるので断る
                head2, _, dump2 = v.mcp(tool + "\n" + v.DUMP + (f"local r = work(player_x(0), coord3d({x}, {y}, 0), {keys});\nreturn (r == null ? \"ok\" : r) + \"\\n\" + ami_dump({NEW[0] + dx}, {NEW[1]}, 18, 18, 0);")).partition("\n")
                same2 = head2.startswith("置くタイルに、すでに") and marks(dump2) == want
                print(f"[verify-auto-bp] 区画 {GAZE[PLOTS.index(dx)]} 2 回目: {'断った' if same2 else '違う'}（{head2[:120]}）")
                if not same2:
                    ok = False
    finally:
        if not os.environ.get("KEEP"):
            v.sh(["ingame/game.sh", "STOP"], env)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
