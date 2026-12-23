"""ami_place_auto の高速道路の分岐・合流を、本線の両側に枝がある形・高架の片側だけの形で、ゲームで確かめる（#1165）。

使い方（アドオンのディレクトリで。先に python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
    GAME_DIR=<検証用のフォルダ> PORT=<ポート> python -X utf8 script_tools/verify_auto_dm_both.py

手本は ingame/expwy_main_sample.nut の DE（東の分岐。地上と高架）と DW（西の分岐）。何も無い地面に道路だけを敷き、置いた表示を手本と比べる。
  1. 地上の両側: DE の道路に、反対の車道の西向きの分岐の枝（DW と同じ形）を足す。本線の表示の位置をクリックすると DE、反対の車道の枝をクリックすると DW の表示が置ける。
  2. 高架の片側: DE の高架の道路から反対の車道を抜く。本線をクリックすると DE の表示が置ける。
  3. 断る文: 本線の後ろの端を短くした DE は、枝をクリックすると「本線の道路が足りない」と座標を返し、何も置かない（反対側の枝が置けるときも）。
  4. 両側の同点は押した本線の側に置く。反対の車道の外側が枝でない道路（3 本目・脇道）なら置かない。
  5. 残りの条件（反対の車道・枝の側の脇・反対の車道の外側・枝の外側）は、それぞれの文と座標を返し、何も置かない（#1189）。
終わるとゲームを閉じる（KEEP=1 なら開いたまま）。
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import verify as v  # noqa: E402
import verify_auto_dm as dm  # noqa: E402

ADDON = v.ADDON
BOTH, ONE, SHORT, MIXED, OPP = (400, 200), (400, 260), (400, 320), (400, 360), (400, 400)
LONG = (400, 440)   # 本線の f=0 のタイル
REASON = (300, 480)   # 置けない理由の条件 2〜5 の区画（東へ 40 ずつ）


def roads(base, e, main_from=-4, opposite=True, both=False, south=0, south_len=4):
    """東の分岐（枝は北）の道路。both なら、反対の車道（南）に西向きの分岐の枝を足す。高架は橋脚つき"""
    bx, by = base
    way = "ami_road_expressway_elev_single" if e else "ami_road_expressway"

    def seg(x0, y0, x1, y1):
        a, b = f"coord3d({bx + x0}, {by + y0}, 0)", f"coord3d({bx + x1}, {by + y1}, 0)"
        pier = f'command_x.build_way(pl, {a}, {b}, way_desc_x("ami_pier_road"), true);\n' if e else ""
        return pier + f'command_x.build_way(pl, {a}, {b}, way_desc_x("{way}"), true);\n'

    def ramp(x0, y0, x1, y1):   # 枝は橋脚を敷かない（手本と同じ）
        return f'command_x.build_way(pl, coord3d({bx + x0}, {by + y0}, 0), coord3d({bx + x1}, {by + y1}, 0), way_desc_x("{way}"), true);\n'

    code = "local pl = player_x(0);\n" + seg(main_from, 0, 6, 0)
    if opposite:
        code += seg(main_from, 1, 6, 1)
    code += ramp(2, 0, 2, -1) + ramp(2, -1, 6, -1)
    if both:
        code += ramp(south, 1, south, 2) + ramp(south, 2, south - south_len, 2)
    return code + "return 0;"


def main():
    out = os.path.join(ADDON, "work", "script_tools_dmb")
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "build_tools.py"), "--out", out, "--trim", "0"], check=True)
    tool = v.strip(open(os.path.join(out, "ami_place_auto", "tool.nut"), encoding="utf-8").read())
    env = dict(GAME_DIR=os.environ["GAME_DIR"], PORT=v.PORT, NUT="ingame/expwy_main_sample.nut", PAK=os.environ.get("PAK", "dist/ami.pak"))
    v.sh(["ingame/game.sh"], env)
    ok = True

    def marks_at(bx, by, z):
        """(bx, by) を中心にした 17x17 の路面表示（中心からの位置 → 名前・向き）"""
        d = dm.marks(v.mcp(v.DUMP + f"return ami_dump({bx - 8}, {by - 8}, 17, 17, {z});"))
        return {(x - 8, y - 8): m for (x, y), m in d.items()}

    def click(x, y, z):
        return v.mcp(tool + f'\nlocal r = work(player_x(0), coord3d({x}, {y}, {z}), 0);\nreturn r == null ? "ok" : r;').strip()

    def check(label, cond, head):
        nonlocal ok
        print(f"[verify-auto-dm-both] {label}: {'同じ' if cond else '違う'}（{head[:160]}）")
        ok = ok and cond

    try:
        ref = {}
        for n in ("DE", "DW"):
            cx, cy = dm.LAYS[n]
            for e in (0, 1):
                ref[(e, n)] = marks_at(dm.SRC[0] + cx, dm.SRC[1] + e * 45 + cy, 2 * e)
        for e in (0, 1):
            tag = "高架" if e else "地上"
            v.mcp(roads((BOTH[0] + 40 * e, BOTH[1]), e, both=True))
            bx, by = BOTH[0] + 40 * e, BOTH[1]
            head = click(bx, by, 2 * e)
            check(f"{tag} 両側 本線（東の分岐）", head == "ok" and marks_at(bx, by, 2 * e) == ref[(e, "DE")], head)
            # 反対の車道の分岐は西向き。分かれ（f=L）が (bx, by+1) なので、f=0 は東へ 2
            head = click(bx - 1, by + 2, 2 * e)
            got = marks_at(bx + 2, by + 1, 2 * e)
            want = ref[(e, "DW")]
            check(f"{tag} 両側 反対の枝（西の分岐）", head == "ok" and all(got.get(k) == m for k, m in want.items()), head)
        # 反対側の枝が長くても（平行部 30 マス）、本線の表示は置ける
        base = (LONG[0], LONG[1])
        v.mcp(roads(base, 0, both=True, south_len=30))
        head = click(base[0], base[1], 0)
        check("地上 反対側の枝が長い", head == "ok" and marks_at(base[0], base[1], 0) == ref[(0, "DE")], head)
        # 2 本の本線のあいだの同点（表示の区間から本線方向に離れた所）は、押した側の本線にする
        for row, n in ((0, "DE"), (1, "DW")):
            base = (BOTH[0] + 40 * row, BOTH[1] + 30)
            v.mcp(roads(base, 0, both=True))
            head = click(base[0] + 4, base[1] + row, 0)
            got = marks_at(base[0] + 2 * row, base[1] + row, 0)
            check(f"地上 両側 同点（{n} の側の本線）", head == "ok" and all(got.get(k) == m for k, m in ref[(0, n)].items()), head)
        # 片側（北）だけが条件を満たさないとき、その枝を押すと、置ける反対側に置かず、理由を返す
        v.mcp(roads(MIXED, 0, main_from=0, both=True, south=3))
        head = click(MIXED[0] + 2, MIXED[1] - 1, 0)
        check("地上 片側が短い", "本線の道路が足りない" in head and not marks_at(MIXED[0], MIXED[1], 0), head)
        # 反対の車道の外側に、枝でない道路（3 本目の道路・T 字の脇道）があるときは、分岐の表示を置かない
        for i, (label, extra) in enumerate((("3 本目の道路", (-4, 2, 6, 2)), ("反対の車道の脇道", (1, 1, 1, 5)))):
            base = (OPP[0] + 40 * i, OPP[1])
            x0, y0, x1, y1 = extra
            v.mcp(roads(base, 0)[: -len("return 0;")] +
                  f'command_x.build_way(pl, coord3d({base[0] + x0}, {base[1] + y0}, 0), coord3d({base[0] + x1}, {base[1] + y1}, 0), way_desc_x("ami_road_expressway"), true);\nreturn 0;')
            head = click(base[0], base[1], 0)
            check(f"地上 {label}", not any("expwy" in m for m in marks_at(base[0], base[1], 0).values()), head)
        v.mcp(roads(ONE, 1, opposite=False))
        head = click(ONE[0], ONE[1], 2)
        check("高架 片側だけ", head == "ok" and marks_at(ONE[0], ONE[1], 2) == ref[(1, "DE")], head)
        # 反対の車道の先を曲げる（道路全体が 3 本の帯だけだと、帯の形から置く経路になるため）
        v.mcp(roads(SHORT, 0, main_from=0)[: -len("return 0;")] +
              f'command_x.build_way(pl, coord3d({SHORT[0] + 6}, {SHORT[1] + 1}, 0), coord3d({SHORT[0] + 6}, {SHORT[1] + 5}, 0), way_desc_x("ami_road_expressway"), true);\nreturn 0;')
        head = click(SHORT[0] + 2, SHORT[1] - 1, 0)
        check("地上 本線が短い", "本線の道路が足りない（%d,%d）" % (SHORT[0] - 1, SHORT[1]) in head and not marks_at(SHORT[0], SHORT[1], 0), head)
        # 残りの条件（#1189）: 理由の文と座標。(名前, 反対の車道を敷き始める x, 足す道路, 理由, 外れたタイル)。道路は本線の f=0 のタイルからの位置
        for i, (label, opp_from, extra, why, at) in enumerate((
                ("反対の車道が短い", 1, None, "反対の車道が足りない", (-1, 1)),
                ("枝の側の脇の道路", -4, (-6, -1, 0, -1), "枝の側の本線の脇に、ほかの道路がある", (0, -1)),
                ("反対の車道の外側の道路", -4, (-4, 2, 6, 2), "反対の車道の外側に、枝の形でない道路がある", (0, 2)),
                ("枝の外側の道路", -4, (2, -2, 6, -2), "枝の外側に道路がある", (2, -2)))):
            base = (REASON[0] + 40 * i, REASON[1])

            def line(x0, y0, x1, y1):
                return (f'command_x.build_way(pl, coord3d({base[0] + x0}, {base[1] + y0}, 0), coord3d({base[0] + x1}, {base[1] + y1}, 0), '
                        'way_desc_x("ami_road_expressway"), true);\n')

            code = roads(base, 0, opposite=False)[: -len("return 0;")] + line(opp_from, 1, 6, 1) + line(6, 1, 6, 5)
            v.mcp(code + (line(*extra) if extra else "") + "return 0;")
            head = click(base[0] + 2, base[1] - 1, 0)
            want = "%s（%d,%d）" % (why, base[0] + at[0], base[1] + at[1])
            check(f"地上 {label}", want in head and not marks_at(base[0], base[1], 0), head)
    finally:
        if not os.environ.get("KEEP"):
            v.sh(["ingame/game.sh", "STOP"], env)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
