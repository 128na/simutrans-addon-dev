"""ami_place_auto の組み合わせ（#918）を、ゲームで確かめる。

使い方（アドオンのディレクトリで。先に python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
    GAME_DIR=<検証用のフォルダ> PORT=<ポート> python -X utf8 script_tools/verify_auto_combos.py

1. ラウンドアバウトの腕 0〜4 本（東・西・北・南の有無 16 通り）。期待は、手本 ingame/scenic_sample.nut の区画 RA・RC の敷き方（輪を辺ごとに、腕のある辺だけ外へ
   道路と表示を引く）をそのまま写して敷いた表示。同じ形の道路だけを別の場所に敷き、輪の角をクリックして、置いた表示（名前・つながる向き）を比べる。
2. 左折バイパス（#851）の 4 つの角それぞれの「なし・k=1・k=2」の組み合わせ（下の COMBOS）。期待は、手本 ingame/left_turn_diag_sample.nut の区画の並び
   （PLOTS）を組み合わせごとに置き換えて敷いた表示。道路（階段を含む）だけを別の場所に敷き、十字の中心の北西をクリックして比べる。
3. 6 車線の十字の左折バイパス（#1090）: 6x4（6 車線が東西・南北）と 6x6 で、2 と同じ組み合わせ。期待は手本 ingame/left_turn_diag6_sample.nut の区画の並びを置き換えて敷いた表示。
   ALL=1 を付けると、COMBOS だけでなく 81 通りの全部を見る（3 つの十字で 243 通り）。ゲームは 2 の後に起動し直す。
終わるとゲームを閉じる（KEEP=1 なら開いたまま）。
"""
import itertools
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import verify as v  # noqa: E402
import verify_auto_bp as bp  # noqa: E402

ADDON = v.ADDON
G = "ami_road_general"
RA_REF, RA_NEW = (60, 60), (60, 400)     # ラウンドアバウトの期待・道路だけの置き場（4x4 の格子。間隔 20）
BP_REF = (20, 200)                         # 期待を敷く原点（手本の区画の並び。ラウンドアバウトの期待と重ならない所）
BP_NEW = (60, 560)
# 角: 0 南西・1 北西・2 北東・3 南東。値: 0 なし・1 k=1・2 k=2
COMBOS = [(1, 0, 0, 0), (0, 2, 0, 0), (0, 0, 1, 0), (0, 0, 0, 2), (1, 2, 0, 0), (2, 1, 0, 0), (1, 0, 2, 0), (0, 1, 0, 2),
          (1, 2, 1, 0), (2, 1, 2, 0), (2, 0, 2, 1), (1, 1, 2, 2), (2, 1, 1, 2), (0, 2, 2, 0), (1, 2, 2, 1), (2, 2, 2, 0), (0, 0, 0, 0),
          (0, 0, 1, 1), (0, 1, 1, 0), (0, 1, 2, 1), (1, 0, 0, 1), (1, 0, 1, 2), (1, 1, 0, 0), (2, 1, 0, 1)]   # 後ろの 7 通りは、同じ近さの別の四角が候補に残る組（レビューで机上に挙がった）
# 6 車線の十字: 名前 → left_turn_diag6_sample.nut の区画の（回す回数, 十字の種類）
KINDS6 = {"6x4（6 車線が東西）": (0, 64), "6x4（6 車線が南北）": (1, 64), "6x6": (0, 66)}
DIRS = [(1, 0), (-1, 0), (0, -1), (0, 1)]    # 東・西・北・南
DUMP_M = v.STACK + '''function ami_dump_m(x0, y0, w, h) {
local s = "";
for (local y = 0; y < h; y++) for (local x = 0; x < w; x++) {
local t = square_x(x0 + x, y0 + y).get_ground_tile();
ami_stack_check(t, x0 + x, y0 + y);
local m = t.get_way(wt_rail);
if (m != null) s += x + "," + y + " " + m.get_desc().get_name() + "/" + m.get_dirs() + "\\n";
}
return s;
}
'''
# 路面表示は「斜めの併設」を閉じて敷く（v65 では build_way の曲がりへの重ね敷きが 2 枚目になる。#2229）
HEAD = ('function bw(n, x0, y0, x1, y1) { local a = coord3d(x0, y0, 0), b = coord3d(x1, y1, 0), w = way_desc_x(n);\n'
        '  if (n.find("ami_mark_") == 0) command_x.build_road(player_x(0), a, b, w, true, {allow_closed_diagonal = false});\n'
        '  else command_x.build_way(player_x(0), a, b, w, true); }\n'
        'local G = "ami_road_general", RA = "ami_mark_roundabout", RB = "ami_mark_roundabout_b";\n'
        'function ring(cx, cy, marks) {\n'
        '  bw(G, cx - 1, cy - 1, cx + 1, cy - 1); bw(G, cx + 1, cy - 1, cx + 1, cy + 1); bw(G, cx + 1, cy + 1, cx - 1, cy + 1); bw(G, cx - 1, cy + 1, cx - 1, cy - 1);\n'
        '  if (!marks) return;\n'
        '  bw(RA, cx - 1, cy + 1, cx - 1, cy - 1); bw(RA, cx - 1, cy - 1, cx + 1, cy - 1); bw(RB, cx + 1, cy - 1, cx + 1, cy + 1); bw(RB, cx + 1, cy + 1, cx - 1, cy + 1);\n'
        '}\n'
        'function arms(cx, cy, a, marks) {\n'
        '  local d = [[1, 0], [-1, 0], [0, -1], [0, 1]];\n'
        '  for (local i = 0; i < 4; i++) if (a[i]) {\n'
        '    bw(G, cx + d[i][0], cy + d[i][1], cx + 5 * d[i][0], cy + 5 * d[i][1]);\n'
        '    if (marks) bw(RA, cx + d[i][0], cy + d[i][1], cx + 2 * d[i][0], cy + 2 * d[i][1]);\n'
        '  }\n'
        '  if (marks) bw(RA, cx, cy, cx, cy);\n'
        '}\n')


def marks(dump):
    return {pos: m for pos, (r, m) in v.parse(dump).items() if m != "-" and not m.startswith("ami_mark_lane")}


def ra_pos(base, i):
    return base[0] + 20 * (i % 4) + 7, base[1] + 20 * (i // 4) + 7   # 輪の中心


def part_ra(tool):
    ok = True
    arms = list(itertools.product((False, True), repeat=4))
    code = HEAD
    for i, a in enumerate(arms):
        cx, cy = ra_pos(RA_REF, i)
        code += f"ring({cx}, {cy}, true); arms({cx}, {cy}, [{', '.join('true' if x else 'false' for x in a)}], true);\n"
        cx, cy = ra_pos(RA_NEW, i)
        code += f"ring({cx}, {cy}, false); arms({cx}, {cy}, [{', '.join('true' if x else 'false' for x in a)}], false);\n"
    v.mcp(code + "return 0;")
    for i, a in enumerate(arms):
        rx, ry = ra_pos(RA_REF, i)
        want = marks(v.mcp(v.DUMP + f"return ami_dump({rx - 7}, {ry - 7}, 15, 15, 0);"))
        nx, ny = ra_pos(RA_NEW, i)
        c = v.strip(tool) + "\n" + v.DUMP + (f"local r = work(player_x(0), coord3d({nx - 1}, {ny - 1}, 0), 0);\n"
                                             f"return (r == null ? \"ok\" : r) + \"\\n\" + ami_dump({nx - 7}, {ny - 7}, 15, 15, 0);")
        head, _, dump = v.mcp(c).partition("\n")
        got = marks(dump)
        same = head == "ok" and got == want
        print(f"[verify-auto-combos] ラウンドアバウト 東{int(a[0])}西{int(a[1])}北{int(a[2])}南{int(a[3])}（腕 {sum(a)} 本）: {'同じ' if same else '違う'}（{head[:140]}）")
        if not same:
            ok = False
            if head == "ok":
                print("  手本にだけ:", sorted(set(want.items()) - set(got.items()))[:6], "\n  ツールにだけ:", sorted(set(got.items()) - set(want.items()))[:6])
    return ok


def sample_text(origin, combos):
    s = open(os.path.join(ADDON, "ingame", "left_turn_diag_sample.nut"), encoding="utf-8").read()
    plots = "[" + ", ".join(f"[{22 * i}, [" + ", ".join(f"[{c}, {k}]" for c, k in enumerate(cb) if k) + "]]" for i, cb in enumerate(combos)) + "]"
    s, n = re.subn(r"local PLOTS = .*?;\n", lambda m: f"local PLOTS = {plots};\n", s, count=1)
    assert n == 1
    return s.replace("local OX = 20;", f"local OX = {origin[0]};").replace("local OY = 20;", f"local OY = {origin[1]};")


def part_bp(tool):
    ok = True
    for k in range(0, len(COMBOS), 12):   # 地図の幅（降雪の台地の手前まで）に収めるため、12 通りずつ
        n = k // 12   # 2 回目からは置き場を南へずらす
        ok = part_bp_chunk(tool, COMBOS[k:k + 12], (BP_REF[0], BP_REF[1] + 30 * n), (BP_NEW[0], BP_NEW[1] + 30 * n)) and ok
    return ok


def part_bp_chunk(tool, combos, ref, new):
    ok = True
    # 期待（手本の敷き方を組み合わせごとに）と道路だけ。どちらも見本の全文で、local と return が重なるので、2 回に分ける
    v.mcp(v.strip(sample_text(ref, combos)))
    v.mcp(v.no_marks(sample_text(new, combos)))
    for i, cb in enumerate(combos):
        dx = 22 * i
        want = marks(v.mcp(v.DUMP + f"return ami_dump({ref[0] + dx}, {ref[1]}, 18, 18, 0);"))
        c = v.strip(tool) + "\n" + v.DUMP + (f"local r = work(player_x(0), coord3d({new[0] + dx + 8}, {new[1] + 8}, 0), 0);\n"
                                             f"return (r == null ? \"ok\" : r) + \"\\n\" + ami_dump({new[0] + dx}, {new[1]}, 18, 18, 0);")
        head, _, dump = v.mcp(c).partition("\n")
        got = marks(dump)
        same = head == "ok" and got == want
        print(f"[verify-auto-combos] バイパス 南西{cb[0]}・北西{cb[1]}・北東{cb[2]}・南東{cb[3]}: {'同じ' if same else '違う'}（{head[:140]}）")
        if not same:
            ok = False
            if head == "ok":
                print("  手本にだけ:", sorted(set(want.items()) - set(got.items()))[:6], "\n  ツールにだけ:", sorted(set(got.items()) - set(want.items()))[:6])
    return ok


def sample6_text(origin, rot, kind, combos):
    s = bp.move(bp.SAMPLE6, origin)
    plots = "[" + ", ".join(f'["c{i}", {24 * i}, 0, {rot}, {kind}, [{", ".join(str(k) for k in cb)}]]' for i, cb in enumerate(combos)) + "]"
    s, n = re.subn(r"local PLOTS = [\s\S]*?;\n", lambda m: f"local PLOTS = {plots};\n", s, count=1)
    assert n == 1
    return s


def part_bp6(tool):
    ok, row, count = True, 0, 0
    combos = list(itertools.product((0, 1, 2), repeat=4)) if os.environ.get("ALL") else COMBOS
    for name, (rot, kind) in KINDS6.items():
        for k in range(0, len(combos), 10):   # 1 行に 10 通り（期待は x=8〜、道路だけは x=256〜。y に 24 ずつ）
            part = combos[k:k + 10]
            ref, new = (8, 8 + 24 * row), (256, 8 + 24 * row)
            row += 1
            head = v.mcp(v.strip(sample6_text(ref, rot, kind, part)))
            if not head.startswith("ok"):
                print(f"[verify-auto-combos] {name}: 期待を敷けない（{head[:200]}）")
                ok = False
            v.mcp(v.no_marks(sample6_text(new, rot, kind, part)))
            for i, cb in enumerate(part):
                dx = 24 * i
                want = marks(v.mcp(v.DUMP + f"return ami_dump({ref[0] + dx}, {ref[1]}, 19, 19, 0);"))
                c = v.strip(tool) + "\n" + v.DUMP + (f"local r = work(player_x(0), coord3d({new[0] + dx + 8}, {new[1] + 8}, 0), 0);\n"
                                                     f"return (r == null ? \"ok\" : r) + \"\\n\" + ami_dump({new[0] + dx}, {new[1]}, 19, 19, 0);")
                head, _, dump = v.mcp(c).partition("\n")
                got = marks(dump)
                same = head == "ok" and got == want
                count += same
                print(f"[verify-auto-combos] {name} 南西{cb[0]}・北西{cb[1]}・北東{cb[2]}・南東{cb[3]}: {'同じ' if same else '違う'}（{head[:140]}）")
                if not same:
                    ok = False
                    if head == "ok":
                        print("  手本にだけ:", sorted(set(want.items()) - set(got.items()))[:6], "\n  ツールにだけ:", sorted(set(got.items()) - set(want.items()))[:6])
    print(f"[verify-auto-combos] 6 車線の十字のバイパス: {count} / {len(combos) * len(KINDS6)} 通りが同じ")
    return ok


def main():
    out = os.path.join(ADDON, "work", "script_tools_combos")
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "build_tools.py"), "--out", out, "--trim", "0"], check=True)
    tool = open(os.path.join(out, "ami_place_auto", "tool.nut"), encoding="utf-8").read()
    env = dict(GAME_DIR=os.environ["GAME_DIR"], PORT=v.PORT, NUT="script_tools/empty.nut", PAK=os.environ.get("PAK", "dist/ami.pak"))
    v.sh(["ingame/game.sh"], env)
    ok = True
    try:
        ok = part_ra(tool) and ok
        ok = part_bp(tool) and ok
        v.sh(["ingame/game.sh", "STOP"], env)
        v.sh(["ingame/game.sh"], env)
        ok = part_bp6(tool) and ok
    finally:
        if not os.environ.get("KEEP"):
            v.sh(["ingame/game.sh", "STOP"], env)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
