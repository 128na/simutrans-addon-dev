"""誘導路の路肩を敷くツール ami_place_taxiway_shoulder（#1899）を、ゲームで確かめる。

使い方（アドオンのディレクトリで。先に python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
    GAME_DIR=<検証用のフォルダ> PORT=<ポート> python -X utf8 script_tools/verify_taxiway.py [--stage diff,repeat,add,turn,remove,size] [--shots]

基準は見本 ingame/airport_diagonal_sample.nut の表（遊ぶ人と同じドラッグで敷いた結果）。場面ごとに誘導路と滑走路だけを敷き、誘導路を 1 回クリックして、
路肩の升の道の名前とつながる向きを表と比べる。
- diff: 25 番（路肩を敷かない場面）を除く全部の場面。07 番は、場面の端で誘導路が切れる所で手本が路肩を 1 升先へ延ばすので、その 4 升だけ違ってよい。
  滑走路のまっすぐの路肩（ami_runway_shoulder_ew/ns）は、口の周りだけをツールが敷くので、表にあってツールに無い升と、向きが表より少ない升は許す。
- repeat: もう 2 回、違う升をクリックしても表と変わらない。
- add: 誘導路を半分だけ敷いてクリックし、残りを足してもう一度クリックした結果が、最初から全部敷いて 1 回のときと同じ。
- turn: 場面を 90・180・270 度回して敷き、クリックした結果の形（升の位置とつながる向き）が、回した表と同じ（奥・手前は向きで入れ替わるので役の種類だけ比べる）。
- remove: Ctrl を押したクリックで、路肩が全部外れ、誘導路は残る。
- cap: 上限（150 升）を超える長い誘導路（まっすぐと 45 度の階段）を、離れた升を何回かクリックして敷いた結果が、上限を外した道具の 1 回と同じ。
- runway: 口が両側にある・滑走路の端に口がある・滑走路が十字に交わる・つながらない 2 本の誘導路の場面で、滑走路のまっすぐの升の両脇に全部路肩があり、
  2 本を押す順を入れ替えても同じで、Ctrl のクリックで路肩が全部外れる。
- size: 誘導路 50・200・500 タイルの命令の数（上限を超える分は、残す）。
違いがあれば終了コード 1。終わるとゲームを閉じる（KEEP=1 なら開いたまま）。
"""
import argparse
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import verify as v  # noqa: E402

ADDON = v.ADDON
N, E, S, W = 1, 2, 4, 8
D = {N: (0, -1), E: (1, 0), S: (0, 1), W: (-1, 0)}
OPP = {N: S, S: N, E: W, W: E}
LARGE = "ami_taxiway_large"
P = "ami_taxiway_shoulder_"
RUNWAY_PLAIN = tuple("ami_runway_shoulder_" + s for s in ("ew_n", "ew_s", "ns_w", "ns_e"))
SCENE_07_EXTRA = {(2, 11), (2, 12), (3, 11), (3, 12)}   # 場面の端で手本だけが路肩を 1 升延ばす所
SKIP = {25}
STAGES = ["diff", "repeat", "add", "turn", "remove", "cap", "runway", "size"]

HELP = '''function g(x, y) { return coord3d(x, y, square_x(x, y).get_ground_tile().z); }
function lay(n, x0, y0, x1, y1, c) { local e = command_x.build_way(player_x(0), g(x0, y0), g(x1, y1), way_desc_x(n), c == 1); if (e != null) print("lay " + n + " " + x0 + "," + y0 + " " + e); }
function dump(x0, y0, x1, y1) {
local s = "";
for (local y = y0; y <= y1; y++) for (local x = x0; x <= x1; x++) {
local w = square_x(x, y).get_ground_tile().get_way(wt_air);
if (w != null) s += x + "," + y + "," + w.get_dirs() + "," + w.get_desc().get_name() + ";";
}
return s;
}
'''


def scenes():
    text = open(os.path.join(ADDON, "ingame", "airport_diagonal_sample.nut"), encoding="utf-8").read()
    names = re.search(r"local W = \[(.*?)\];", text, re.S)[1]
    names = re.findall(r'"([a-z0-9_]+)"', names)
    out = []
    for m in re.finditer(r'^\[\d+,\d+,\[(.*?)\],"([0-9a-z]+)"\],?\s*//\s*(.*)$', text, re.M):
        drags = [[int(a) for a in q.split(",")] for q in re.findall(r"\[([0-9,]+)\]", "[" + m[1] + "]")]
        cells = {}
        for i in range(0, len(m[2]), 4):
            a, b, n, r = (int(c, 36) for c in m[2][i:i + 4])
            cells[a - 2, b - 2] = (names[n], r)
        out.append((m[3], names, drags, cells))
    assert len(out) == 27, len(out)
    return out


def is_shoulder(n):
    return "_shoulder_" in n


def components(cells):
    """大型の誘導路のつながりのまとまりごとに升の一覧（本体の道具の集め方と同じ）"""
    left = {p for p, (n, r) in cells.items() if n == LARGE}
    out = []
    while left:
        comp = [min(left)]
        left.discard(comp[0])
        i = 0
        while i < len(comp):
            p = comp[i]
            i += 1
            for d, (dx, dy) in D.items():
                q = (p[0] + dx, p[1] + dy)
                if cells[p][1] & d and q in left:
                    left.discard(q)
                    comp.append(q)
        out.append(sorted(comp))
    return out


def click(clicks, ox, oy, keys=0):
    return "".join(f"{{ local r = work(player_x(0), g({ox + x}, {oy + y}), {keys}); if (r != null) print(r); }}\n" for x, y in clicks)


class Game:
    def __init__(self):
        path = os.path.join(ADDON, "work", "script_tools_v", "ami_place_taxiway_shoulder", "tool.nut")
        self.tool = v.strip(open(path, encoding="utf-8").read())
        self.ok = True

    def run(self, code, ox, oy, span=20):
        r = v.mcp(self.tool + "\n" + HELP + code + f"return dump({ox - 3}, {oy - 3}, {ox + span}, {oy + span});")
        out = {}
        for item in r.split(";"):
            if item:
                x, y, d, n = item.split(",")
                out[int(x) - ox, int(y) - oy] = (n, int(d))
        return out

    def check(self, name, bad):
        print(f"[verify-taxiway] {name}: {'よい' if not bad else '違う ' + str(bad[:8])}", flush=True)
        self.ok = self.ok and not bad


def diff(want, got, allow=()):
    """表と違う升。want・got は {升: (道, 向き)}"""
    bad = []
    for p in sorted(set(want) | set(got)):
        if p in allow:
            continue
        w, g = want.get(p), got.get(p)
        if w and w[0] in RUNWAY_PLAIN and (g is None or (g[0] == w[0] and g[1] & w[1] == g[1])):
            continue
        if w != g:
            bad.append((p, w, g))
    return bad


def drags(names, ds, ox, oy, which=lambda d: True):
    return "".join(f'lay("{names[d[0]]}", {ox + d[1]}, {oy + d[2]}, {ox + d[3]}, {oy + d[4]}, {d[5]});\n' for d in ds
                   if not is_shoulder(names[d[0]]) and which(d))


def origin(i, base=40):
    return base + 20 * (i % 10), base + 20 * (i // 10)


def clicks_of(cells, k=0):
    return [c[(len(c) * k) // 3] for c in components(cells)]


def stage_diff(g, sc, repeat, add, remove):
    for i, (title, names, ds, cells) in enumerate(sc):
        if i in SKIP:
            continue
        ox, oy = origin(i)
        allow = SCENE_07_EXTRA if i == 7 else ()
        core = drags(names, ds, ox, oy)
        got = g.run(core + click(clicks_of(cells), ox, oy), ox, oy)
        want = dict(cells)
        g.check(f"diff {i:02d} {title}", diff(want, got, allow))
        if repeat:
            got2 = g.run(click(clicks_of(cells, 1), ox, oy) + click(clicks_of(cells, 2), ox, oy), ox, oy)
            g.check(f"repeat {i:02d}", diff(got, got2))
        if remove:
            left = g.run(click(clicks_of(cells), ox, oy, 2), ox, oy)
            keep = {p: (n, r) for p, (n, r) in got.items() if not is_shoulder(n)}
            g.check(f"remove {i:02d}", diff(keep, left))
    if add:
        for i, (title, names, ds, cells) in enumerate(sc):
            if i in SKIP or not components(cells):
                continue
            taxi = [d for d in ds if names[d[0]] == LARGE]
            if len(taxi) < 2:
                continue
            half = taxi[:(len(taxi) + 1) // 2]
            ox, oy = origin(i, 250)
            allow = SCENE_07_EXTRA if i == 7 else ()
            first = drags(names, ds, ox, oy, lambda d: names[d[0]] != LARGE or d in half)
            partial = g.run(first, ox, oy)
            got = g.run(click(clicks_of(partial), ox, oy) + drags(names, ds, ox, oy, lambda d: d not in half and names[d[0]] == LARGE)
                        + click(clicks_of(cells), ox, oy), ox, oy)
            g.check(f"add {i:02d} {title}", diff(cells, got, allow))


def rot_p(p):
    return 11 - p[1], p[0]


def rot_r(r):
    return ((r << 1) | (r >> 3)) & 15


def role_kind(n):
    """回すと奥・手前・側の名前が入れ替わるので、役の種類にまとめる"""
    for s in ("outer", "diag", "runway_shoulder_acute", "runway_shoulder_obtuse"):
        if s in n:
            return s
    if n.startswith(P + "acute"):
        return "acute"
    if n in RUNWAY_PLAIN:
        return "rw"
    return "straight" if is_shoulder(n) else n


def edges_code(cells, ox, oy):
    """誘導路・滑走路の升を、隣り合う 2 升ずつ敷く（遊ぶ人のドラッグと違い、回しても階段の折れ方が変わらない）。
    手本と同じく滑走路どうしの辺を先に敷く（後から誘導路を重ねても、速い滑走路の名前が残る）"""
    core = {p: q for p, q in cells.items() if not is_shoulder(q[0])}
    taxi, runway = "", ""
    for (x, y), (n, r) in core.items():
        for d in (E, S):
            q = (x + D[d][0], y + D[d][1])
            if r & d and q in core:
                both = n == core[q][0]
                name = n if both else (core[q][0] if "runway" in n else n)
                line = f'lay("{name}", {ox + x}, {oy + y}, {ox + q[0]}, {oy + q[1]}, 0);\n'
                if "runway" in name:
                    runway += line
                else:
                    taxi += line
    return runway + taxi


def stage_turn(g, sc):
    for i, (title, names, ds, cells) in enumerate(sc):
        if i in SKIP or not components(cells):
            continue
        base = None
        cur = cells
        for k in range(4):
            ox, oy = origin(i, 40)[0] + 240 * k, origin(i, 450)[1]
            got = g.run(edges_code(cur, ox, oy) + click(clicks_of(cur), ox, oy), ox, oy)
            got = {p: (role_kind(n), r) for p, (n, r) in got.items()}
            if k == 0:
                base = got
            else:
                want = base
                for _ in range(k):
                    want = {rot_p(p): (n, rot_r(r)) for p, (n, r) in want.items()}
                g.check(f"turn {i:02d} {k * 90}", [(p, want.get(p), got.get(p)) for p in sorted(set(want) | set(got)) if want.get(p) != got.get(p)])
            cur = {rot_p(p): (n, rot_r(r)) for p, (n, r) in cur.items()}


def snake(x0, y0, rows):
    """まっすぐ 30 升と 45 度の階段を交互に折り返す 1 本の誘導路。(敷くコード, 升の一覧)"""
    code, cells, x, y, step = "", [], x0, y0, 1
    for r in range(rows):
        x2 = x + step * 30
        code += f'lay("{LARGE}", {x}, {y}, {x2}, {y}, 0);\n'
        cells += [(a, y) for a in range(min(x, x2), max(x, x2) + 1)][::step]
        x = x2
        for i in range(4):   # 階段（横 1・縦 1 を 4 回）
            code += f'lay("{LARGE}", {x}, {y}, {x + step}, {y}, 0);\nlay("{LARGE}", {x + step}, {y}, {x + step}, {y + 1}, 0);\n'
            cells += [(x + step, y), (x + step, y + 1)]
            x, y = x + step, y + 1
        step = -step
    return code, cells


def stage_cap(g):
    res = []
    for k, whole in enumerate((True, False)):
        ox, oy = 100, 700 + 60 * k
        code, cells = snake(ox, oy, 8)
        rel = [(x - ox, y - oy) for x, y in cells]
        tool = g.tool.replace("AMI_CAP <- 150;", "AMI_CAP <- 100000;") if whole else g.tool
        assert tool != g.tool or not whole
        keep, g.tool = g.tool, tool
        if whole:
            clicks = [rel[0]]
        else:   # 終わり・始め・真ん中の順に、100 升ごと
            idx = list(range(0, len(rel), 100)) + [len(rel) - 1]
            clicks = [rel[i] for i in idx[::-1][:1] + idx[:-1:2] + idx[1:-1:2]]
        got = g.run(code + click(clicks, ox, oy), ox, oy, 40)
        g.tool = keep
        res.append(got)
        print(f"[verify-taxiway] cap: 誘導路 {len(rel)} 升、クリック {len(clicks)} 回、路肩 {sum(is_shoulder(n) for n, r in got.values())} 升", flush=True)
    g.check("cap（分けて敷いた結果と 1 回）", diff(res[0], res[1]))


def stage_runway(g):
    def lay(n, ox, oy, pts):
        return "".join(f'lay("{n}", {ox + a}, {oy + b}, {ox + c}, {oy + d}, 0);\n' for (a, b), (c, d) in zip(pts, pts[1:]))
    res = []
    for k, order in enumerate(((0, 1), (1, 0))):
        ox, oy = 300 + 60 * k, 800
        code = lay("ami_runway_large", ox, oy, [(0, 0), (34, 0)]) + lay("ami_runway_large", ox, oy, [(18, -8), (18, 8)])
        # A: x=8 の両側の直角の口と、南側の端（x=0）の口。B: 北側の、滑走路から直に斜めの口
        a = [[(8, 0), (8, -6)], [(8, 0), (8, 6)], [(0, 0), (0, 5)]]
        b = [(28, 0), (28, -1), (27, -1), (27, -2), (26, -2), (26, -3), (25, -3), (25, -4)]
        code += "".join(lay(LARGE, ox, oy, pts) for pts in a) + lay(LARGE, ox, oy, b)
        clicks = [(8, -3), (26, -2)]
        got = g.run(code + click([clicks[i] for i in order], ox, oy), ox, oy, 40)
        res.append(got)
        missing = []
        for (x, y), (n, r) in got.items():
            if "runway_large" not in n:
                continue
            for axis, sides in ((E | W, (N, S)), (N | S, (E, W))):
                if r & axis == axis:
                    missing += [(x, y, d) for d in sides if (x + D[d][0], y + D[d][1]) not in got]
        g.check(f"runway {k}: 脇の抜け", missing)
        left = g.run(click(clicks, ox, oy, 2) + click(clicks, ox, oy, 2), ox, oy, 40)
        g.check(f"runway {k}: Ctrl で外れる", [(p, n) for p, (n, r) in left.items() if is_shoulder(n)])
    g.check("runway: 押す順を入れ替えても同じ", diff(res[0], res[1]))


def stage_size(g):
    """まっすぐと 45 度を含む長い 1 本の誘導路（直線の列を 20 升おきに折り返す）"""
    for k, n in enumerate((50, 200, 500)):
        ox, oy = 700, 700 + 40 * k
        code, left, x, y, step = "", n, ox, oy, 1
        while left > 0:
            m = min(left, 50)
            x2 = x + step * (m - 1)
            code += f'lay("{LARGE}", {x}, {y}, {x2}, {y}, 0);\n'
            left -= m
            if left > 0:
                code += f'lay("{LARGE}", {x2}, {y}, {x2}, {y + 4}, 0);\n'
                left -= 3
                y += 4
            x, step = x2, -step
        r = v.mcp(g.tool + "\n" + HELP + code + f"""local t0 = get_ops_total(); local r = work(player_x(0), g({ox}, {oy}), 0); local t1 = get_ops_total();
local r2 = work(player_x(0), g({ox}, {oy}), 0); local t2 = get_ops_total();
return "ops " + (t1 - t0) + " " + (t2 - t1) + " " + (r == null ? "ok" : r);""", 600)
        print(f"[verify-taxiway] size {n}: {r}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default=",".join(STAGES))
    ap.add_argument("--only", default="", help="場面の番号（カンマ区切り）")
    a = ap.parse_args()
    stages = a.stage.split(",")
    only = {int(x) for x in a.only.split(",") if x}
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "build_tools.py"), "--out", os.path.join(ADDON, "work", "script_tools_v")], check=True)
    env = dict(GAME_DIR=os.environ["GAME_DIR"], PORT=v.PORT, NUT="script_tools/empty.nut", PAK=os.environ.get("PAK", "dist/ami.pak"))
    v.sh(["ingame/game.sh"], dict(env, GAME_ARGS="-screensize 1400x900"))
    g = Game()
    sc = scenes()
    if only:
        SKIP.update(set(range(len(sc))) - only)
    try:
        if {"diff", "repeat", "add", "remove"} & set(stages):
            stage_diff(g, sc, "repeat" in stages, "add" in stages, "remove" in stages)
        if "turn" in stages:
            stage_turn(g, sc)
        if "cap" in stages:
            stage_cap(g)
        if "runway" in stages:
            stage_runway(g)
        if "size" in stages:
            stage_size(g)
    finally:
        if os.environ.get("KEEP") != "1":
            v.sh(["ingame/game.sh", "STOP"], dict(env))
    print("[verify-taxiway] " + ("すべて一致" if g.ok else "違いあり"))
    return 0 if g.ok else 1


if __name__ == "__main__":
    sys.exit(main())
