"""ami_place_auto（#819）で、クリックの近くに輪（ラウンドアバウト）と交差点が両方あるとき、近い方に置けること、高架の道路を数えるのがその高さのタイルだけであることを、ゲームで確かめる（#1043）。

使い方（アドオンのディレクトリで。先に python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
    GAME_DIR=<検証用のフォルダ> PORT=<ポート> python -X utf8 script_tools/verify_auto_ring.py
  REUSE=1 を付けると、すでに動いているゲームを使い、起動も終了もしない（KEEP=1 は終了だけしない）。

1. 輪と十字
   輪（3x3 の道路の中心だけ抜いたもの。穴は (OX+10, OY+10)。北と南に腕）と、東の 1x1 の十字（中心 (OX+17, OY+10)）を、道路どうしをつなげて敷く。
   輪の穴と十字は、クリックの 10 タイル以内（ami_NEAR）に入る。次の順にクリックする。
   a. 輪と十字から同じ近さの所 … どちらか決められないと断る（何も置かない）
   b. 輪の上 … 輪が置ける（輪が近い）
   c. 十字の中心 … 十字が置ける（輪の表示が先にあっても。#1043 の前は「置くマスに、すでに…」で断られた）
   d. 輪の上（2 回目）… 輪の表示があるので、上書きせずに断る（輪が選ばれたうえで断られる）
2. 高架の下の地面の道路
   ingame/expwy_main_sample.nut の高架の本線（ME。z=2）の下に、地面の道路を 1 本交差させ、高架をクリックしたとき、道路のタイルの集まりに地面の道路が入らないこと。
   高架の道路が置く所の下の地面に線路・路面表示があっても、「すでにある」と断られないこと（高架と地面は別のタイル）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import subprocess
import verify as v  # noqa: E402

ADDON = v.ADDON
OX, OY = 300, 300
G = "ami_road_general"


def build(x0, y0, x1, y1, z=0, name=G):
    return f'r += command_x.build_way(pl, coord3d({x0}, {y0}, {z}), coord3d({x1}, {y1}, {z}), way_desc_x("{name}"), true) == null ? "" : "!";\n'


def lay_ring():
    code = 'local pl = player_x(0); local r = "";\n'
    hx, hy = OX + 10, OY + 10
    # 輪: 外周 8 タイル
    code += build(hx - 1, hy - 1, hx + 1, hy - 1) + build(hx - 1, hy + 1, hx + 1, hy + 1)
    code += build(hx - 1, hy - 1, hx - 1, hy + 1) + build(hx + 1, hy - 1, hx + 1, hy + 1)
    # 北と南の腕（辺の中央の外。長さ 6）、東の腕は十字の西の腕につなぐ
    code += build(hx, hy - 7, hx, hy - 2) + build(hx, hy + 2, hx, hy + 7)
    code += build(hx + 2, hy, OX + 20, hy)
    # 十字（中心 (OX+17, OY+10)。南北に 6 タイル）
    code += build(OX + 17, hy - 6, OX + 17, hy + 6)
    return code + 'return r == "" ? "ok" : "check " + r;'


MARKS = v.STACK + 'local r = ""; for (local x = %d; x < %d; x++) for (local y = %d; y < %d; y++) { ami_stack_check(square_x(x, y).get_ground_tile(), x, y); local m = square_x(x, y).get_ground_tile().get_way(wt_rail); if (m != null) r += x + "," + y + " " + m.get_desc().get_name() + "\\n"; } return r;'


def marks(x0, y0, x1, y1):
    return {l.split(" ")[0]: l.split(" ")[1] for l in v.mcp(MARKS % (x0, x1 + 1, y0, y1 + 1)).strip().split("\n") if l}


def click(tool, x, y, z=0):
    return v.work_head(v.mcp(tool + f"\nreturn work(player_x(0), coord3d({x}, {y}, {z}), 0);"))


def part_ring(tool):
    ok = True
    print("[verify-auto-ring] 輪と十字を敷く:", v.mcp(lay_ring())[:100])
    box = (OX, OY, OX + 22, OY + 20)
    hx, hy = OX + 10, OY + 10
    steps = [
        ("a 同じ近さ", (OX + 14, hy), lambda h, m: h.startswith("輪と交差点のどちらか決められない") and not m),
        ("b 輪の上", (hx + 1, hy - 1), lambda h, m: h == "ok" and any(n.startswith("ami_mark_ra") or "round" in n for n in m.values()) and not any(int(k.split(",")[0]) >= OX + 15 for k in m)),
        ("c 十字の中心", (OX + 17, hy), lambda h, m: h == "ok" and any(int(k.split(",")[0]) >= OX + 15 for k in m)),
        ("d 輪の上（2 回目）", (hx + 1, hy - 1), lambda h, m: h.startswith("置くマスに、すでに")),
    ]
    for label, (x, y), pred in steps:
        head = click(tool, x, y)
        m = marks(*box)
        good = pred(head, m)
        print(f"[verify-auto-ring] {label} ({x},{y}): {'同じ' if good else '違う'}（{head[:110]}、表示 {len(m)} タイル）")
        ok = ok and good
    return ok


def part_ring2(tool):
    """輪の東西に、同じ近さの十字が 2 つ（交差点どうしは決められない）。輪の上のクリックは、輪の方が近いので輪に置ける"""
    hx, hy = OX + 10, OY + 50
    code = 'local pl = player_x(0); local r = "";\n'
    code += build(hx - 1, hy - 1, hx + 1, hy - 1) + build(hx - 1, hy + 1, hx + 1, hy + 1) + build(hx - 1, hy - 1, hx - 1, hy + 1) + build(hx + 1, hy - 1, hx + 1, hy + 1)
    code += build(hx - 12, hy, hx - 2, hy) + build(hx + 2, hy, hx + 12, hy)
    code += build(hx - 8, hy - 4, hx - 8, hy + 4) + build(hx + 8, hy - 4, hx + 8, hy + 4)
    print("[verify-auto-ring] 輪と同じ近さの十字 2 つを敷く:", v.mcp(code + 'return r == "" ? "ok" : "check " + r;')[:100])
    box = (hx - 14, hy - 8, hx + 14, hy + 8)
    # 輪の上（輪までは 0、十字までは 7 で同点）。交差点側の「決められない」より、近い輪を採る
    h1 = click(tool, hx + 1, hy - 1)
    m = marks(*box)
    good1 = h1 == "ok" and len(m) > 0 and all(abs(int(k.split(",")[0]) - hx) <= 4 for k in m)   # 東西の腕の輪の表示は 11 タイル。十字の上には置かない
    print(f"[verify-auto-ring] e 輪の上（十字が同点で 2 つ） ({hx + 1},{hy - 1}): {'同じ' if good1 else '違う'}（{h1[:80]}、表示 {len(m)} タイル）")
    return good1


# 高架: ME（本線は東向き、起点 (120+6, 40+45+30) = (126, 115)、z=2）の下を、南北の地面の道路が横切る
EX, EY = 126, 115


def part_elev(tool):
    ok = True
    lay = 'local pl = player_x(0); local r = "";\n' + build(EX + 3, EY - 4, EX + 3, EY + 4, 0)
    print("[verify-auto-ring] 高架の下に地面の道路を敷く:", v.mcp(lay + 'return r == "" ? "ok" : "check " + r;')[:100])
    got = v.mcp(tool + f"""
ami_z = 2; ami_elev = true; ami_scan({EX + 1}, {EY});
local under = 0, up = 0;
foreach (p in ami_roadlist) {{ if (p[0] == {EX + 3} && (p[1] < {EY} || p[1] > {EY + 1})) under++; if (p[1] == {EY}) up++; }}
return under + " " + up + " " + ami_roadlist.len();""")
    under, up, n = (int(s) for s in got.split())
    good = under == 0 and up > 3
    print(f"[verify-auto-ring] 高架の道路のタイル {n} 個（高架の本線 {up} 個、下の地面の道路 {under} 個）: {'同じ' if good else '違う'}")
    ok = ok and good
    # 高架の置き場の下の地面に路面表示があっても、高架の「置くマスにすでにある」にはならない（地面の側では引っかかる）
    lay = 'local pl = player_x(0); local r = "";\n' + build(EX + 5, EY, EX + 6, EY, 0, "ami_mark_roundabout")
    print("[verify-auto-ring] 高架の下の地面に路面表示を置く:", v.mcp(lay + 'return r == "" ? "ok" : "check " + r;')[:100])
    got = v.mcp(tool + f"""
ami_ops = [["x", [{EX + 5}, {EY}], [{EX + 6}, {EY}]]];
ami_z = 2; ami_elev = true; local up = ami_taken();
ami_z = 0; ami_elev = false; local down = ami_taken();
return (up == null ? "null" : "taken") + " " + (down == null ? "null" : "taken");""")
    good = got == "null taken"
    print(f"[verify-auto-ring] ami_taken（高架 / 地面）: {got}: {'同じ' if good else '違う'}")
    return ok and good


def main():
    out = os.path.join(ADDON, "work", "script_tools_ring")
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "build_tools.py"), "--out", out], check=True)
    tool = v.strip(open(os.path.join(out, "ami_place_auto", "tool.nut"), encoding="utf-8").read())
    env = dict(GAME_DIR=os.environ["GAME_DIR"], PORT=v.PORT, NUT="ingame/expwy_main_sample.nut", PAK=os.environ.get("PAK", "dist/ami.pak"))
    if not os.environ.get("REUSE"):
        v.sh(["ingame/game.sh"], env)
    ok = True
    try:
        ok = part_ring(tool) and ok
        ok = part_ring2(tool) and ok
        ok = part_elev(tool) and ok
    finally:
        if not os.environ.get("KEEP") and not os.environ.get("REUSE"):
            v.sh(["ingame/game.sh", "STOP"], env)
    print("[verify-auto-ring]", "全部同じ" if ok else "違うものがある")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
