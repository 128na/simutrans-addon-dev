"""置き方の道具（景観 ami_place_auto・信号機 ami_place_signal）が、道路用の歩道（ami_sidewalk*_road。#1180）を車道と数えないことを、ゲームで確かめる（#1201）。

使い方（アドオンのディレクトリで。先に python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
    GAME_DIR=<検証用のフォルダ> PORT=<ポート> python -X utf8 script_tools/verify_sidewalk.py

4・6 車線の十字と T 字路 4 向き（中心の幅 × 高さは 2×2・3×3・2×3・3×2）を、道路の周りの全部のマス（角も）に歩道を敷いた形と、敷かない形で作り、
1. 信号機: 置いた標識が readme.txt の置き方（verify_signal.expected）と同じこと。
2. 景観: 置いた表示（線路の way の名前とつながる向き）と道路が、歩道の無い形の結果と同じこと。
3. 斜張橋（ami_place_stayed）: 地上の歩道と道路を本線と扱わないこと（その上をクリックすると、置かずに理由が返る）。
junction.nut の歩道を除く 2 行を消すと落ちる（2026-12-23 に確かめた）。終わるとゲームを閉じる（KEEP=1 なら開いたまま）。
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import verify as v  # noqa: E402
import verify_signal as vs  # noqa: E402

ADDON = v.ADDON
SIDEWALK = "ami_sidewalk_asphalt_road"
SHAPES = [(2, 2), (3, 3), (2, 3), (3, 2)]
R = 8   # 景観の結果を比べる範囲（交差点の北西の角からのマス）


def side_runs(segs):
    """道路の直線の周りのマス（角も）を、横の連続ごとの直線にする"""
    road = set()
    for a, b, c, d in segs:
        road |= {(x, y) for x in range(a, c + 1) for y in range(b, d + 1)}
    side = {(x + i, y + j) for x, y in road for i in (-1, 0, 1) for j in (-1, 0, 1)} - road
    runs = []
    for x, y in sorted(side, key=lambda p: (p[1], p[0])):
        if runs and runs[-1][1] == y and runs[-1][2] == x - 1:
            runs[-1][2] = x
        else:
            runs.append([x, y, x])
    return side, runs


def lay_sidewalk(runs):
    return "".join(f'command_x.build_way(player_x(0), coord3d({a},{y},0), coord3d({c},{y},0), way_desc_x("{SIDEWALK}"), true);\n' for a, y, c in runs)


def main():
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "build_tools.py"), "--out", os.path.join(ADDON, "work", "script_tools_v")], check=True)
    env = dict(GAME_DIR=os.environ["GAME_DIR"], PORT=v.PORT, NUT="script_tools/empty.nut", PAK=os.environ.get("PAK", "dist/ami.pak"))
    v.sh(["ingame/game.sh"], env)
    ok = True

    def check(name, cond, detail=""):
        nonlocal ok
        print(f"[verify-sidewalk] {name}: {'よい' if cond else '違う'}{'' if cond else ' ' + str(detail)}")
        ok = ok and cond

    try:
        tool = {n: v.strip(open(os.path.join(ADDON, "work", "script_tools_v", n, "tool.nut"), encoding="utf-8").read())
                for n in ("ami_place_signal", "ami_place_auto", "ami_place_stayed")}
        k = 0
        for w, h in SHAPES:
            for miss in vs.MISS:
                label = f"{w}x{h} {'十字' if not miss else 'T字(' + miss + 'の腕なし)'}"
                results = {}
                for side in (False, True):
                    for kind in (("signal", "auto") if side else ("auto",)):   # 信号機の歩道なしの形は verify_signal が見る
                        x0, y0 = 30 + 30 * (k % 12), 30 + 30 * (k // 12)
                        k += 1
                        segs = vs.lines(x0, y0, w, h, miss)
                        tiles, runs = side_runs(segs)
                        pre = vs.lay(segs) + (lay_sidewalk(runs) if side else "")
                        count = (f"local n = 0; foreach (p in [{','.join(f'[{x},{y}]' for x, y in sorted(tiles))}]) {{ local s = square_x(p[0], p[1]).get_ground_tile().get_way(wt_road); "
                                 f"if (s != null && s.get_desc().get_name() == \"{SIDEWALK}\") n++; }} return n;")
                        v.mcp(pre + "return 1;")
                        if side:
                            n = v.mcp(count).strip()
                            check(f"{label} 歩道を敷けた（{kind}）", n == str(len(tiles)), (n, len(tiles)))
                        t = tool["ami_place_signal" if kind == "signal" else "ami_place_auto"]
                        dump = (vs.DUMP + f"return (r == null ? \"ok\" : r) + \"\\n\" + ami_dump_s({x0 - 8}, {y0 - 8}, {x0 + 10}, {y0 + 10});" if kind == "signal"
                                else v.DUMP + f"return (r == null ? \"ok\" : r) + \"\\n\" + ami_dump({x0 - R}, {y0 - R}, {2 * R + 1}, {2 * R + 1});")
                        head, _, out = v.mcp(t + "\n" + f"local r = work(player_x(0), coord3d({x0}, {y0}, 0), 0);\n" + dump).partition("\n")
                        if kind == "signal":
                            got = {(x - x0, y - y0): n for (x, y), n in vs.parse(out).items()}
                        else:   # 道路の欄は、歩道を無しにして比べる
                            got = {p: ("-" if r.startswith(SIDEWALK) else r, m) for p, (r, m) in v.parse(out).items()}
                        results[kind, side] = (head, got)
                        if side:   # 交差点の北西の角の斜め隣の歩道をクリックすると、道路の無い所と同じに断る
                            head = v.mcp(t + f"\nlocal r = work(player_x(0), coord3d({x0 - 1}, {y0 - 1}, 0), 0); return r == null ? \"ok\" : r;").strip()
                            check(f"{label} 歩道のクリックは断る（{kind}）", "道路が無い" in head, head)
                want = {(x, y): n for (x, y), n in vs.expected(0, 0, w, h, miss).items()}
                head, got = results["signal", True]
                check(f"{label} 信号機（歩道あり）", head == "ok" and got == want, (head, sorted(got.items())))
                (head0, base), (head1, got) = results["auto", False], results["auto", True]
                marks = sum(1 for r, m in base.values() if m != "-")
                diff = sorted((p, base[p], got.get(p)) for p in base if base[p] != got.get(p))
                check(f"{label} 景観（歩道ありと無しで同じ。表示 {marks} マス）", head0 == head1 == "ok" and marks > 0 and not diff, (head0, head1, diff[:6]))
        # 3. 斜張橋: 地上の歩道と道路は本線でない（Ctrl で南北・キーなしで東西の両方）
        for k, (x0, name) in enumerate(((40, SIDEWALK), (80, "ami_road_general"))):
            y0 = 400
            v.mcp(f'command_x.build_way(player_x(0), coord3d({x0},{y0},0), coord3d({x0 + 6},{y0},0), way_desc_x("{name}"), true); return 1;')
            for keys in (0, 2):
                head = v.mcp(tool["ami_place_stayed"] + f"\nlocal r = work(player_x(0), coord3d({x0 + 3}, {y0}, 0), {keys}); return r == null ? \"ok\" : r;").strip()
                check(f"斜張橋は地上の {name} を本線と扱わない（キー {keys}）", "道や線路がある" in head, head)
        # 高架の本線（道路）の下に歩道や地上の道があっても、高架だけを本線にする: 短い高架は断り、7 マスの高架には飾れる
        for x0, under, length in ((120, "ami_road_general", 5), (160, SIDEWALK, 7)):
            y0 = 400
            v.mcp(f'command_x.build_way(player_x(0), coord3d({x0},{y0},0), coord3d({x0 + 6},{y0},0), way_desc_x("{under}"), true);\n'
                  f'command_x.build_way(player_x(0), coord3d({x0},{y0},0), coord3d({x0 + length - 1},{y0},0), way_desc_x("ami_road_general_elev_single"), true); return 1;')
            head = v.mcp(tool["ami_place_stayed"] + f"\nlocal r = work(player_x(0), coord3d({x0 + 3}, {y0}, 0), 0); return r == null ? \"ok\" : r;").strip()
            check(f"下が {under} の {length} マスの高架", ("7 マス続いていない" in head) if length < 7 else head == "ok", head)
    finally:
        if not os.environ.get("KEEP"):
            v.sh(["ingame/game.sh", "STOP"], env)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
