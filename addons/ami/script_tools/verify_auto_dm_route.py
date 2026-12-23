"""ami_place_auto の高速道路の分岐・合流を、実際の路線の中（本線の両端・枝の先に道路がつながっている）で、ゲームで確かめる（#1044）。

使い方（アドオンのディレクトリで。先に python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
    GAME_DIR=<検証用のフォルダ> PORT=<ポート> python -X utf8 script_tools/verify_auto_dm_route.py

手本は ingame/expwy_main_sample.nut（verify_auto_dm.py と同じ。8 区画 × 地上・高架）。同じ道路から路面表示だけを抜いた物を別の場所に敷き、さらに道路をつなぐ。
  A 路線: 本線の前の端に直線の続き、後ろの端に曲がり、枝の先に曲がり
  B 交差点: 本線の前の端の先に、横切る道路（交差点）
本線の始め（f=0）をクリックして、置いた表示（名前・つながる向き）が手本と同じかを比べる。
続けて、近くの交差点（B の交差点の中心）をクリックして、分岐・合流でなく交差点に置けることを見る（B のうち地上の 1 区画）。
最後に、断る形（T 字路・幅 3 の道路・枝が本線と平行でない形）で、何も置かずに理由が返ることを見る。
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import verify as v  # noqa: E402
import verify_auto_dm as dm  # noqa: E402

ADDON = v.ADDON
FWD = {"e": (1, 0), "s": (0, 1), "w": (-1, 0), "n": (0, -1)}
DIR = {"DE": "e", "DS": "s", "DW": "w", "DN": "n", "ME": "e", "MS": "s", "MW": "w", "MN": "n"}
L = 2


def vec(name):
    fv = FWD[DIR[name]]
    return fv, (fv[1], -fv[0])


def roads_at(new):
    s = dm.roads_only("expwy_main_sample.nut")
    return s.replace(f"local ORIGINS = [[{dm.NEW[0]}, {dm.NEW[1]}]];", f"local ORIGINS = [[{new[0]}, {new[1]}]];")


def extras(new, e, name, kind):
    """手本の道路につなぐ道路の列（命令の文）。手本と同じ区画（e: 0 地上・1 高架）の、前後・枝の先に足す"""
    cx, cy = dm.LAYS[name]
    fv, lv = vec(name)
    merge = name[0] == "M"
    split, sg = (0, -1) if merge else (L, 1)
    z = 0   # 高架の道路も、手本と同じに地面の高さで指定して敷く（高さ 2 に上がる）
    way = "ami_road_expressway_elev_single" if e else "ami_road_expressway"

    def P(f, l):
        return (new[0] + cx + fv[0] * f + lv[0] * l, new[1] + e * 45 + cy + fv[1] * f + lv[1] * l)

    def seg(a, b):
        (x0, y0), (x1, y1) = P(*a), P(*b)
        # 高架は、橋脚（地面の ami_pier_road）を先に敷いてから、高さ 2 の道路を敷く（手本と同じ）
        pier = f'command_x.build_way(pl, coord3d({x0}, {y0}, 0), coord3d({x1}, {y1}, 0), way_desc_x("ami_pier_road"), true);\n' if e else ""
        return pier + f'command_x.build_way(pl, coord3d({x0}, {y0}, {z}), coord3d({x1}, {y1}, {z}), way_desc_x("{way}"), true);\n'

    code = 'local pl = player_x(0); local r = "";\n'
    # 前の端（f=L+4 の先）に直線の続き
    code += seg((L + 5, 0), (L + 12, 0)) + seg((L + 5, -1), (L + 12, -1))
    if kind == "A":
        # 後ろの端に曲がり: 直線を 3 マス足し、本線の反対側（-l）へ 2 列で曲がる
        code += seg((-5, 0), (-9, 0)) + seg((-5, -1), (-9, -1))
        code += seg((-9, -1), (-9, -9)) + seg((-10, -1), (-10, -9)) + seg((-10, 0), (-10, 0))
        # 枝の先に曲がり: 枝の行を 3 マス足し、+l へ 8 マス
        t = split + 4 * sg
        code += seg((t + sg, 1), (t + 3 * sg, 1)) + seg((t + 3 * sg, 1), (t + 3 * sg, 9))
    elif kind == "C":
        # 近くの交差点: 本線のすぐ先（f=L+7）を、1 本幅の道路が横切る（本線の表示から 5 タイル）
        code += seg((L + 7, -8), (L + 7, 8))
    else:
        # 前の端の先に、横切る 1 本幅の道路（交差点）。f=L+9 を l=-8〜+8 で
        code += seg((L + 9, -8), (L + 9, 8))
    # つないだ道路が、その高さに本当にあるか（前の端の先と、枝の先の曲がりの端）
    chk = P(L + 10, 0) if kind == "A" else P(L + 7, 6) if kind == "C" else P(L + 9, 6)
    code += f'local t = square_x({chk[0]}, {chk[1]}).get_tile_at_height({2 * e}); return t != null && t.is_valid() && t.get_way(wt_road) != null ? "ok" : "no road at {chk[0]},{chk[1]}";'
    return code


def lay_shape(bx, by, tiles):
    """東向きの座標 (f, l) の道路の集まりを、(bx, by) を f=0・l=0 にして、行ごとの連続で敷く"""
    code = 'local pl = player_x(0);\n'
    for l in sorted({t[1] for t in tiles}):
        fs = sorted(t[0] for t in tiles if t[1] == l)
        a = fs[0]
        for i, f in enumerate(fs):
            if i + 1 == len(fs) or fs[i + 1] != f + 1:
                if f > a:
                    code += f'command_x.build_way(pl, coord3d({bx + a}, {by + l}, 0), coord3d({bx + f}, {by + l}, 0), way_desc_x("ami_road_expressway"), true);\n'
                a = fs[i + 1] if i + 1 < len(fs) else a
    for f in sorted({t[0] for t in tiles}):
        ls = sorted(t[1] for t in tiles if t[0] == f)
        a = ls[0]
        for i, l in enumerate(ls):
            if i + 1 == len(ls) or ls[i + 1] != l + 1:
                if l > a:
                    code += f'command_x.build_way(pl, coord3d({bx + f}, {by + a}, 0), coord3d({bx + f}, {by + l}, 0), way_desc_x("ami_road_expressway"), true);\n'
                a = ls[i + 1] if i + 1 < len(ls) else a
    return code + 'return "ok";'


MAIN = [(f, l) for f in range(-4, L + 5) for l in (0, -1)]
# 断る形（東向き。ramp は枝の行）
REFUSE = {
    "T 字路（枝が本線と垂直）": MAIN + [(L, l) for l in range(1, 9)],
    "幅 3 の道路（枝の行が全長にある）": MAIN + [(f, 1) for f in range(-4, L + 5)],
    "本線が 1 本幅（反対の車道が無い）": [(f, 0) for f in range(-4, L + 5)] + [(L, 1)] + [(f, 1) for f in range(L, L + 5)],
    "枝が本線から離れている（つながらない）": MAIN + [(f, 3) for f in range(L, L + 5)],
}


def main():
    out = os.path.join(ADDON, "work", "script_tools_dm_route")
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "build_tools.py"), "--out", out, "--trim", "0"], check=True)
    tool = v.strip(open(os.path.join(out, "ami_place_auto", "tool.nut"), encoding="utf-8").read())
    env = dict(GAME_DIR=os.environ["GAME_DIR"], PORT=v.PORT, NUT="ingame/expwy_main_sample.nut", PAK=os.environ.get("PAK", "dist/ami.pak"))
    v.sh(["ingame/game.sh"], env)
    ok = True
    try:
        ref = {}
        for e in (0, 1):
            for n, (cx, cy) in dm.LAYS.items():
                ref[(e, n)] = {k: m for k, m in dm.marks(v.mcp(v.DUMP + f"return ami_dump({dm.SRC[0] + cx - 8}, {dm.SRC[1] + e * 45 + cy - 8}, 17, 17, {2 * e});")).items() if m.startswith('ami_mark_')}
        for kind, new in (("A", (300, 200)), ("B", (300, 400))):
            v.mcp(roads_at(new))
            for e in (0, 1):
                for n, (cx, cy) in dm.LAYS.items():
                    r = v.mcp(extras(new, e, n, kind))
                    x, y = new[0] + cx, new[1] + e * 45 + cy
                    code = tool + "\n" + v.DUMP + (f"local r = work(player_x(0), coord3d({x}, {y}, {2 * e}), 0);\n"
                                                  f"return (r == null ? \"ok\" : r) + \"\\n\" + ami_dump({x - 8}, {y - 8}, 17, 17, {2 * e});")
                    head, _, dump = v.mcp(code).partition("\n")
                    got = {k: m for k, m in dm.marks(dump).items() if m.startswith('ami_mark_')}
                    want = ref[(e, n)]
                    same = head == "ok" and got == want and r == "ok"
                    print(f"[verify-auto-dm-route] {kind} {'高架' if e else '地上'} {n}: {'同じ' if same else '違う'}（{head[:140]}、道路 {r[:20]}）")
                    if not same:
                        ok = False
                        if head == "ok":
                            print("  手本にだけ:", sorted(set(want.items()) - set(got.items()))[:4], " ツールにだけ:", sorted(set(got.items()) - set(want.items()))[:4])
        # 近くの交差点: 本線の表示まで 5 タイルの所を、道路が横切る。本線の始めをクリックすれば分岐、横切る道路の中心をクリックすれば交差点
        new = (300, 600)
        v.mcp(roads_at(new))
        n = "DE"
        cx, cy = dm.LAYS[n]
        v.mcp(extras(new, 0, n, "C"))
        x, y = new[0] + cx, new[1] + cy
        want = ref[(0, n)]
        for label, (cxx, cyy), is_dm in (("交差点の中心", (x + L + 7, y), False), ("本線の始め", (x, y), True)):
            code = tool + "\n" + v.DUMP + (f"local r = work(player_x(0), coord3d({cxx}, {cyy}, 0), 0);\n"
                                          f"return (r == null ? \"ok\" : r) + \"\\n\" + ami_dump({x - 8}, {y - 8}, 25, 17, 0);")
            head, _, dump = v.mcp(code).partition("\n")
            got = {k: m for k, m in dm.marks(dump).items() if m.startswith("ami_mark_")}
            n_dm = sum(1 for m in got.values() if "expwy" in m)
            if is_dm:
                same = head == "ok" and {k: m for k, m in got.items() if "expwy" in m} == want
            else:
                same = head == "ok" and n_dm == 0 and len(got) > 0
            print(f"[verify-auto-dm-route] 近くの交差点 {label}: {'同じ' if same else '違う'}（{head[:100]}、表示 {len(got)} タイル、うち分岐・合流 {n_dm}）")
            ok = ok and same
        # 本線の両側に枝（平行部が短く、両端とも本線につながる形。#1165）: 押した本線の側の枝にだけ置く。反対の本線を押すと、もう片方にも置ける
        bx, by = 300, 800
        tiles = [(f, l) for f in range(-4, 13) for l in (0, 1)] + [(2, -1), (3, -1), (5, 2), (6, 2)]
        v.mcp(lay_shape(bx, by, tiles))
        for row, rows, label in ((0, {by - 1, by}, "手前の本線"), (1, {by - 1, by, by + 1, by + 2}, "反対の本線")):
            head = v.work_head(v.mcp(tool + f"\nreturn work(player_x(0), coord3d({bx + 4}, {by + row}, 0), 0);"))
            d = v.parse(v.mcp(v.DUMP + f"return ami_dump({bx - 8}, {by - 8}, 25, 17, 0);"))
            got = {y + by - 8 for (x, y), (r, m) in d.items() if "expwy" in m}
            same = head == "ok" and got == rows
            print(f"[verify-auto-dm-route] 両側に枝（{label}を押す）: {'同じ' if same else '違う'}（{head[:100]}、表示の行 {sorted(got)}）")
            ok = ok and same
        # 断る形
        for i, (label, tiles) in enumerate(REFUSE.items()):
            bx, by = 300 + 30 * i, 700
            v.mcp(lay_shape(bx, by, tiles))
            head = v.work_head(v.mcp(tool + f"\nreturn work(player_x(0), coord3d({bx}, {by}, 0), 0);"))
            d = v.parse(v.mcp(v.DUMP + f"return ami_dump({bx - 8}, {by - 8}, 25, 17, 0);"))
            expwy = [m for p, (r, m) in d.items() if "expwy" in m]
            same = not expwy
            print(f"[verify-auto-dm-route] 断る形 {label}: {'同じ' if same else '違う'}（{head[:150]}。分岐・合流の表示 {len(expwy)} タイル）")
            ok = ok and same
    finally:
        if not os.environ.get("KEEP"):
            v.sh(["ingame/game.sh", "STOP"], env)
    print("[verify-auto-dm-route]", "全部同じ" if ok else "違うものがある")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
