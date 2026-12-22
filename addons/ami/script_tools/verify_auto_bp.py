"""ami_place_auto の左折バイパス付きの十字（4 車線どうしは #851・#918、6 車線の 6x4・6x6 は #1090）を、ゲームで確かめる。

使い方（アドオンのディレクトリで。先に python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
    GAME_DIR=<検証用のフォルダ> PORT=<ポート> python -X utf8 script_tools/verify_auto_bp.py

手本は ingame/left_turn_diag_sample.nut（原点 (20,20)。区画 A・B・C を x に 40 ずつ。A は南西が k=2・北東が k=1・北西と南東はバイパスなし、B は 4 隅とも k=1、C は 4 隅とも k=2）。
同じ道路（バイパスの階段の道路を含む）から路面表示だけ抜いたものを別の場所に敷き、十字の中心の北西のタイルをクリックして、置いた表示（名前・つながる向き）を手本と比べる。
6 車線の手本は ingame/left_turn_diag6_sample.nut（区画 H1・H2・V1・V2・M・W1・W2。x・y に 24 ずつ）で、同じように比べる。Shift は 4 車線の十字のスクランブルだけなので、6 車線は Shift でも同じ結果になる。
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
NEW2 = (200, 420)   # Shift の確かめ用の 2 つ目の置き場
PLOTS = (0, 40, 80)
GAZE = ("A", "B", "C")
# 6 車線の手本（left_turn_diag6_sample.nut）の区画: 名前 → 原点からのずれ。どれも 19×19 で、中心の四角の北西は (8,8)
SAMPLE6 = "left_turn_diag6_sample.nut"
PLOTS6 = {"H1": (0, 0), "H2": (24, 0), "V1": (48, 0), "V2": (72, 0), "M": (0, 24), "W1": (24, 24), "W2": (48, 24)}
SRC6 = (20, 60)          # 手本を敷く原点（4 車線の手本と重ならない所）
# クリックの場所ごとの、道路だけを敷く原点・区画の中のクリックするタイル・キー。腕は中心から 3 タイルほど外（分岐・合流と取り違えない。#1044）
CLICKS6 = (("中心", (200, 700), (8, 8), 0), ("中心・Shift", (200, 760), (8, 8), 1), ("西の腕", (20, 140), (5, 9), 0),
           ("東の腕", (20, 200), (13, 9), 0), ("北の腕", (20, 260), (9, 5), 0), ("南の腕", (20, 320), (8, 13), 0))


def marks(dump):
    return {pos: m for pos, (r, m) in v.parse(dump).items() if m != "-" and not m.startswith("ami_mark_lane")}


def move(nut, new):
    s = open(os.path.join(ADDON, "ingame", nut), encoding="utf-8").read()
    return s.replace("local OX = 20;", f"local OX = {new[0]};").replace("local OY = 20;", f"local OY = {new[1]};")


def no_marks(text):
    """見本の nut の、部品を敷く関数（left_turn_diag6_sample.nut は wa、ほかは way）が、路面表示を敷かずに戻るようにした全文"""
    skip = 'if (n.find("ami_mark_") == 0) return;'
    text = re.sub(r"(function (?:way\(tag, n, x0, y0, x1, y1\)|wa\(tag, n, p, q\)) \{)", lambda m: m.group(1) + "\n  " + skip, text, count=1)
    assert skip in text
    return v.strip(text)


def roads_only(nut, new=NEW):
    return no_marks(move(nut, new))


def part6(tool):
    """6 車線の十字（6x4・6x6）＋左折バイパス（#1090）"""
    ok = True
    v.mcp(v.strip(move(SAMPLE6, SRC6)))
    ref = {n: marks(v.mcp(v.DUMP + f"return ami_dump({SRC6[0] + dx}, {SRC6[1] + dy}, 19, 19, 0);")) for n, (dx, dy) in PLOTS6.items()}
    for label, new, (cx, cy), keys in CLICKS6:
        v.mcp(roads_only(SAMPLE6, new))
        for n, (dx, dy) in PLOTS6.items():
            x, y = new[0] + dx, new[1] + dy
            code = tool + "\n" + v.DUMP + (f"local r = work(player_x(0), coord3d({x + cx}, {y + cy}, 0), {keys});\n"
                                          f"return (r == null ? \"ok\" : r) + \"\\n\" + ami_dump({x}, {y}, 19, 19, 0);")
            head, _, dump = v.mcp(code).partition("\n")
            got, want = marks(dump), ref[n]
            same = head == "ok" and got == want and any("junction6_in_bp" in m or "junction6_out_bp" in m for m in want.values())   # 手本に 6 車線の口がある（空どうしの一致にしない）
            print(f"[verify-auto-bp] 6 車線 区画 {n} {label}をクリック: {'同じ' if same else '違う'}（{head[:120]}）")
            if not same:
                ok = False
                if head == "ok":
                    print("  手本にだけ:", sorted(set(want.items()) - set(got.items()))[:8], "\n  ツールにだけ:", sorted(set(got.items()) - set(want.items()))[:8])
            if label != "中心":
                continue
            head2, _, dump2 = v.mcp(code).partition("\n")   # 同じ場所をもう一度: すでに表示があるので断る
            same2 = head2.startswith("置くマスに、すでに") and marks(dump2) == want
            print(f"[verify-auto-bp] 6 車線 区画 {n} 2 回目: {'断った' if same2 else '違う'}（{head2[:120]}）")
            ok = ok and same2
    return ok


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
                same2 = head2.startswith("置くマスに、すでに") and marks(dump2) == want
                print(f"[verify-auto-bp] 区画 {GAZE[PLOTS.index(dx)]} 2 回目: {'断った' if same2 else '違う'}（{head2[:120]}）")
                if not same2:
                    ok = False
        # Shift（keys=1）: 中心の 4 タイルだけがスクランブル（junction4_out）に替わり、ほかは Shift なしと同じ
        v.mcp(roads_only("left_turn_diag_sample.nut", NEW2))
        for dx in PLOTS:
            x, y = NEW2[0] + dx + 8, NEW2[1] + 8
            code = tool + "\n" + v.DUMP + (f"local r = work(player_x(0), coord3d({x}, {y}, 0), 1);\n"
                                          f"return (r == null ? \"ok\" : r) + \"\\n\" + ami_dump({NEW2[0] + dx}, {NEW2[1]}, 18, 18, 0);")
            head, _, dump = v.mcp(code).partition("\n")
            got, want = marks(dump), dict(ref[dx])
            for p in ((8, 8), (9, 8), (8, 9), (9, 9)):
                want[p] = "ami_mark_junction4_out/" + want[p].split("/")[1]
            same = head == "ok" and got == want
            print(f"[verify-auto-bp] 区画 {GAZE[PLOTS.index(dx)]} Shift（スクランブル）: {'同じ' if same else '違う'}（{head[:200]}）")
            if not same:
                ok = False
                if head == "ok":
                    print("  手本にだけ:", sorted(set(want.items()) - set(got.items()))[:8], "\n  ツールにだけ:", sorted(set(got.items()) - set(want.items()))[:8])
        # 十字の腕の上（中心から 3 タイル）のクリックでも、十字が置かれる（腕の近くの階段を分岐・合流と取り違えない。#1044）。クリックごとに別の場所へ敷く
        for i, (label, (ax, ay)) in enumerate((("西の腕", (5, 8)), ("東の腕", (12, 8)), ("北の腕", (8, 5)), ("南の腕", (8, 12)))):
            new3 = (200, 560 + 30 * i)
            v.mcp(roads_only("left_turn_diag_sample.nut", new3))
            for dx in PLOTS:
                x, y = new3[0] + dx + ax, new3[1] + ay
                code = tool + "\n" + v.DUMP + (f"local r = work(player_x(0), coord3d({x}, {y}, 0), 0);\n"
                                              f"return (r == null ? \"ok\" : r) + \"\\n\" + ami_dump({new3[0] + dx}, {new3[1]}, 18, 18, 0);")
                head, _, dump = v.mcp(code).partition("\n")
                same = head == "ok" and marks(dump) == ref[dx]
                print(f"[verify-auto-bp] 区画 {GAZE[PLOTS.index(dx)]} {label}をクリック: {'同じ' if same else '違う'}（{head[:100]}）")
                if not same:
                    ok = False
        ok = part6(tool) and ok
        # 腕が 3 本のラウンドアバウトの扱い（置けるかを知らせるだけ。判定には使わない）
        cx, cy = 300, 600
        ra = ('function bw(x0, y0, x1, y1) { command_x.build_way(player_x(0), coord3d(x0, y0, 0), coord3d(x1, y1, 0), way_desc_x("ami_road_general"), true); }\n'
              f'bw({cx-1},{cy-1},{cx+1},{cy-1}); bw({cx+1},{cy-1},{cx+1},{cy+1}); bw({cx+1},{cy+1},{cx-1},{cy+1}); bw({cx-1},{cy+1},{cx-1},{cy-1});\n'
              f'bw({cx+1},{cy},{cx+8},{cy}); bw({cx-8},{cy},{cx-1},{cy}); bw({cx},{cy+1},{cx},{cy+8});\nreturn 0;')
        v.mcp(ra)
        head, _, _ = v.mcp(tool + f"\nlocal r = work(player_x(0), coord3d({cx + 4}, {cy}, 0), 0);\nreturn (r == null ? \"ok\" : r) + \"\\n\";").partition("\n")
        print(f"[verify-auto-bp] 参考: 腕が 3 本のラウンドアバウト: {head[:200]}")
    finally:
        if not os.environ.get("KEEP"):
            v.sh(["ingame/game.sh", "STOP"], env)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
