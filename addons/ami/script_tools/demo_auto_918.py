"""ami_place_auto で置いたラウンドアバウトと左折バイパスの見本を、ゲームで撮る（#918。ユーザーが見た目を確かめる用）。

使い方（アドオンのディレクトリで。先に python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
    GAME_DIR=<検証用のフォルダ> PORT=<ポート> OUT=<出力のフォルダ> python -X utf8 script_tools/demo_auto_918.py

道路（ラウンドアバウトの輪と腕、左折バイパスの手本 left_turn_diag_sample.nut の道路）だけを敷いて撮り（前）、ami_place_auto で置いてから撮る（後）。
撮った PNG は OUT/<名前>_before.png・<名前>_after.png。ラベル入りの JPEG（docs/918_auto_place_bypass/auto_place.jpg）は、この PNG の中央（ツールバーを除く 704x500）を、前後に並べてラベルを焼き込んで作った（作業の一回きりの合成で、スクリプトには無い）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import subprocess  # noqa: E402

import verify as v  # noqa: E402
import verify_auto_bp as bp  # noqa: E402

ADDON = v.ADDON
OUT = os.environ.get("OUT", os.path.join(ADDON, "work", "demo918"))
RA = (300, 340)   # ラウンドアバウトの中心
G = "ami_road_general"
ROAD = ('function bw(x0, y0, x1, y1) { command_x.build_way(player_x(0), coord3d(x0, y0, 0), coord3d(x1, y1, 0), way_desc_x("%s"), true); }\n' % G)


def ra_roads():
    cx, cy = RA
    code = ROAD
    for (a, b, c, d) in ((cx - 1, cy - 1, cx + 1, cy - 1), (cx + 1, cy - 1, cx + 1, cy + 1), (cx + 1, cy + 1, cx - 1, cy + 1), (cx - 1, cy + 1, cx - 1, cy - 1)):
        code += f"bw({a}, {b}, {c}, {d});\n"
    for (a, b, c, d) in ((cx + 1, cy, cx + 9, cy), (cx - 9, cy, cx - 1, cy), (cx, cy + 1, cx, cy + 9), (cx, cy - 9, cx, cy - 1)):
        code += f"bw({a}, {b}, {c}, {d});\n"
    return code


def shoot(env, spots):
    env = dict(env, OUT=OUT, ZOOM="3", SPOTS=" ".join(f"{n}:{x}:{y}" for n, (x, y) in spots.items()))
    v.sh(["ingame/game.sh", "CAPTURE"], env)


def main():
    out_tools = os.path.join(ADDON, "work", "script_tools_demo")
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "build_tools.py"), "--out", out_tools, "--trim", "3"], check=True)
    tool = v.strip(open(os.path.join(out_tools, "ami_place_auto", "tool.nut"), encoding="utf-8").read())
    env = dict(GAME_DIR=os.environ["GAME_DIR"], PORT=v.PORT, NUT="script_tools/empty.nut", PAK=os.environ.get("PAK", "dist/ami.pak"))
    os.makedirs(OUT, exist_ok=True)
    v.sh(["ingame/game.sh"], env)
    try:
        print(v.mcp(ra_roads() + "return 0;"))
        v.mcp(bp.roads_only("left_turn_diag_sample.nut"))
        bx, by = bp.NEW
        spots = {"ra": RA, "bpA": (bx + 9, by + 9), "bpB": (bx + 49, by + 9), "bpC": (bx + 89, by + 9)}
        shoot(env, {f"{n}_before": p for n, p in spots.items()})
        rs = v.mcp(tool + "\nlocal r = work(player_x(0), coord3d(%d, %d, 0), 0);\nreturn r == null ? \"ok\" : r;" % (RA[0] + 3, RA[1]))
        print("ra:", rs)
        for dx in bp.PLOTS:
            rs = v.mcp(tool + "\nlocal r = work(player_x(0), coord3d(%d, %d, 0), 0);\nreturn r == null ? \"ok\" : r;" % (bx + dx + 8, by + 8))
            print("bp", dx, rs)
        shoot(env, {f"{n}_after": p for n, p in spots.items()})
    finally:
        if not os.environ.get("KEEP"):
            v.sh(["ingame/game.sh", "STOP"], env)


if __name__ == "__main__":
    main()
