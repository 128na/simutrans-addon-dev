"""ami_place_auto（#819）を、ユーザーが引いた道路（短い腕・交差点が近く並ぶ）で確かめる。

使い方（アドオンのディレクトリで。先に python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
    GAME_DIR=<検証用のフォルダ> PORT=<ポート> python -X utf8 script_tools/verify_auto_user.py

2026-12-18 にユーザーが F:\\Simutrans\\addon_check の script_test.sve に引いた道路（1x1・2x2・3x3 の十字・T 字路。腕は 2〜3 タイル、交差点どうしは 4〜6 タイル）を、
文字の図（l = 1・2 車線幅、L = 3 車線幅。ツールは道路の種類を見ないので、どれも一般道路で敷く）にして何も無い地面に敷き、交差点ごとにクリックして、
決まる中心・景観が期待どおりか、置けるか（理由の文が出ないか）を見る。以前の「帯」方式では、近くに交差点が並ぶと判別できなかった。
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import verify as v  # noqa: E402

ADDON = v.ADDON
OX, OY = 300, 300
ART = """
...................LLL...
.......ll..........LLL...
..l....ll..........LLL...
..l....ll.......LLLLLL...
lllll..lllll....LLLLLL...
.......lllll....LLLLLL...
..l....ll..........LLL...
..l....ll..........LLL...
lllll..ll..........LLL...
..l........ll...LLLLLLLLL
..l........ll...LLLLLLLLL
...........ll...LLLLLLLLL
........llllllll...LLL...
........llllllll...LLL...
...........ll......LLL...
...........ll............
...........ll............
""".strip("\n").split("\n")
# （クリックの x, y、期待する中心の北西 x, y と 幅x高さ、景観）。座標は ART の中の位置（ユーザーの保存データの x=428, y=726 が原点）
CASES = [
    ((2, 4), (2, 4, 1, 1), "t2"),
    ((2, 8), (2, 8, 1, 1), "x2"),
    ((7, 4), (7, 4, 2, 2), "t44"),
    ((8, 5), (7, 4, 2, 2), "t44"),
    ((8, 1), (7, 4, 2, 2), "t44"),
    ((12, 12), (11, 12, 2, 2), "x4"),
    ((11, 13), (11, 12, 2, 2), "x4"),
    ((20, 4), (19, 3, 3, 3), "t66"),
    ((20, 10), (19, 9, 3, 3), "x6"),
    ((23, 10), (19, 9, 3, 3), "x6"),
]
# 先に置いた交差点（3x3 の T 字路）と表示が重なる 3x3 の十字は、断る
OVERLAP = {f"{OX + 19},{OY + 9},3,3 x6"}
# 2x3 の十字（南北 4 車線 × 東西 6 車線）の手本: ユーザーが script_test2.sve（2026-12-18）で既存の部品だけで手で組んだ 26 タイル。
# 座標は中心の北西のタイルが (0,0)、値は（部品の名前 ami_mark_ 抜き、つながる向き）。道路は中心の北西から x -2〜3・y -2〜4 の十字（南北 2 列・東西 3 行）。
REF46 = {(0, -2): ("junction4_out", 4), (1, -2): ("junction4_in", 4), (0, -1): ("junction4_out", 7), (1, -1): ("junction4_in", 13), (-2, 0): ("junction6_in", 2), (-1, 0): ("junction6_in", 14), (0, 0): ("junction4_in", 9), (1, 0): ("junction4_in", 3), (2, 0): ("junction6_out", 14), (3, 0): ("junction6_out", 8), (-2, 1): ("junction6_m", 2), (-1, 1): ("junction6_m", 13), (0, 1): ("junction6_c", 2), (1, 1): ("junction6_c", 8), (2, 1): ("junction6_m", 7), (3, 1): ("junction6_m", 8), (-2, 2): ("junction6_out", 2), (-1, 2): ("junction6_out", 11), (0, 2): ("junction4_in", 12), (1, 2): ("junction4_in", 6), (2, 2): ("junction6_in", 11), (3, 2): ("junction6_in", 8), (0, 3): ("junction4_in", 7), (1, 3): ("junction4_out", 13), (0, 4): ("junction4_in", 1), (1, 4): ("junction4_out", 1)}
ROAD46 = {(x, y) for x in range(-2, 4) for y in range(-2, 5) if (0 <= x <= 1) or (0 <= y <= 2)}

FIND = """
ami_z = 0; ami_elev = false; ami_scan(%d, %d);
local c = ami_find(%d, %d);
if (c == null) return "none";
if (typeof c == "string") return c;
local k = c[4] + "," + c[2] + "," + c[3];
return c[0] + "," + c[1] + "," + c[2] + "," + c[3] + " " + (k in ami_rules ? ami_rules[k][0] : "なし");
"""


def lay():
    code = 'local pl = player_x(0); local w = way_desc_x("ami_road_general"); local r = "";\n'
    for y, line in enumerate(ART):
        x = 0
        while x < len(line):
            if line[x] == ".":
                x += 1
                continue
            x1 = x
            while x1 + 1 < len(line) and line[x1 + 1] != ".":
                x1 += 1
            code += f'r += command_x.build_way(pl, coord3d({OX + x}, {OY + y}, 0), coord3d({OX + x1}, {OY + y}, 0), w, true) == null ? "" : "!";\n'
            x = x1 + 1
    # 縦に 1 本だけの所は、横の行の敷きでは 1 タイルずつになるので、列でも敷いて道路どうしをつなぐ
    for x in range(len(ART[0])):
        y = 0
        while y < len(ART):
            if x >= len(ART[y]) or ART[y][x] == ".":
                y += 1
                continue
            y1 = y
            while y1 + 1 < len(ART) and x < len(ART[y1 + 1]) and ART[y1 + 1][x] != ".":
                y1 += 1
            if y1 > y:
                code += f'r += command_x.build_way(pl, coord3d({OX + x}, {OY + y}, 0), coord3d({OX + x}, {OY + y1}, 0), w, true) == null ? "" : "!";\n'
            y = y1 + 1
    return code + 'return r == "" ? "ok" : "check " + r;'


def rot_tile(p, k):
    x, y = p
    for _ in range(k):
        x, y = -y, x
    return (x, y)


def rot_dirs(d, k):
    for _ in range(k):
        d = ((d << 1) | (d >> 3)) & 15
    return d


def lay_tiles(tiles, bx, by):
    """道路の占有（タイルの集合）を、行の連続と列の連続で敷く（連続した列も敷いて、道路どうしをつなぐ）"""
    code = 'local pl = player_x(0); local w = way_desc_x("ami_road_general"); local r = "";\n'
    ts = set(tiles)
    for (x, y) in sorted(ts, key=lambda p: (p[1], p[0])):
        if (x - 1, y) in ts:
            continue
        x1 = x
        while (x1 + 1, y) in ts:
            x1 += 1
        if x1 > x:
            code += f'r += command_x.build_way(pl, coord3d({bx + x}, {by + y}, 0), coord3d({bx + x1}, {by + y}, 0), w, true) == null ? "" : "!";\n'
    for (x, y) in sorted(ts):
        if (x, y - 1) in ts:
            continue
        y1 = y
        while (x, y1 + 1) in ts:
            y1 += 1
        if y1 > y:
            code += f'r += command_x.build_way(pl, coord3d({bx + x}, {by + y}, 0), coord3d({bx + x}, {by + y1}, 0), w, true) == null ? "" : "!";\n'
    return code + 'return r == "" ? "ok" : "check " + r;'


def check46(tool, k, label):
    """2x3（k=0）・3x2（k=1。90 度回し）の十字を、手本の道路から敷いて、クリックして、手本の 26 タイルと全部一致するか"""
    bx, by = (360, 360 + 30 * k)
    tiles = {rot_tile(p, k) for p in ROAD46}
    ref = {rot_tile(p, k): (n, rot_dirs(d, k)) for p, (n, d) in REF46.items()}
    # 中心の北西のタイル: k=0 は (0,0)、k=1 は (-2,0)
    nw = rot_tile((0, 0), k) if k == 0 else (-2, 0)
    print(f"[verify-auto-user] {label}: 道路を敷く:", v.mcp(lay_tiles(tiles, bx, by))[:100])
    ok = True
    far = max(sorted(tiles), key=lambda p: abs(p[0] - nw[0]) + abs(p[1] - nw[1]))
    for (dx, dy), what in (((0, 0), "中心の北西"), ((1, 1) if k == 0 else (0, 1), "中心の中ほど"), ((far[0] - nw[0], far[1] - nw[1]), "腕の端")):
        click = (bx + nw[0] + dx, by + nw[1] + dy)
        head = v.mcp(tool + f"\nreturn work(player_x(0), coord3d({click[0]}, {click[1]}, 0), 0);") or "ok"
        d = v.parse(v.mcp(v.DUMP + f"return ami_dump({bx - 6}, {by - 6}, 14, 14, 0);"))
        got = {(x + bx - 6 - 0, y + by - 6 - 0): m for (x, y), (r, m) in d.items() if m != "-"}
        want = {(bx + x, by + y): f"ami_mark_{n}/{dd}" for (x, y), (n, dd) in ref.items()}
        if what == "中心の北西":
            same = head == "ok" and got == want
        else:
            same = head.startswith("置くタイルに、すでに") and got == want
        print(f"[verify-auto-user] {label} {what}: {'同じ' if same else '違う'}（置く: {head[:80]}、置かれた {len(got)} タイル、手本 {len(want)} タイル）")
        if not same and head == "ok":
            print("  手本にだけ:", sorted(set(want.items()) - set(got.items()))[:4], "\n  ツールにだけ:", sorted(set(got.items()) - set(want.items()))[:4])
        ok = ok and same
    return ok


def main():
    out = os.path.join(ADDON, "work", "script_tools_user")
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "build_tools.py"), "--out", out], check=True)
    tool = v.strip(open(os.path.join(out, "ami_place_auto", "tool.nut"), encoding="utf-8").read())
    env = dict(GAME_DIR=os.environ["GAME_DIR"], PORT=v.PORT, NUT="script_tools/empty.nut", PAK=os.environ.get("PAK", "dist/ami.pak"))
    v.sh(["ingame/game.sh"], env)
    ok = True
    try:
        print("[verify-auto-user] 道路を敷く:", v.mcp(lay())[:200])
        seen = {}
        snap = {}
        for (cx, cy), (x0, y0, w, h), scene in CASES:
            x, y = OX + cx, OY + cy
            want = f"{OX + x0},{OY + y0},{w},{h} {scene}"
            got = v.mcp(tool + FIND % (x, y, x, y))
            head = v.mcp(tool + f"\nreturn work(player_x(0), coord3d({x}, {y}, 0), 0);") or "ok"
            # 同じ交差点への 2 回目以降は、すでに表示があるので、上書きせずに断る
            if want in seen:
                same = got == want and head.startswith("置くタイルに、すでに")
            elif want in OVERLAP:
                # 近く並んだ交差点で、表示が先の交差点と重なるときは、上書きせずに断る
                same = got == want and head.startswith("置くタイルに、すでに")
            else:
                same = got == want and head == "ok"
            seen[want] = 1
            # 先に置いた交差点の表示が、あとのクリックで変わっていない（交差点が近く並んでいても重ならない）
            d = v.parse(v.mcp(v.DUMP + f"return ami_dump({OX - 2}, {OY - 2}, {len(ART[0]) + 4}, {len(ART) + 4}, 0);"))
            now = {p: mk for p, (r, mk) in d.items() if mk != "-"}
            moved = [p for p, mk in snap.items() if now.get(p) != mk]
            if moved:
                same = False
            snap.update(now)
            print(f"[verify-auto-user] ({cx},{cy}): {'同じ' if same else '違う'}（決まった中心 {got}、期待 {want}、置く: {head[:100]}{'、先に置いた表示が変わった ' + str(moved[:3]) if moved else ''}）")
            ok = ok and same
        ok = check46(tool, 0, "2x3 の十字") and ok
        ok = check46(tool, 1, "3x2 の十字") and ok
    finally:
        if not os.environ.get("KEEP"):
            v.sh(["ingame/game.sh", "STOP"], env)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
