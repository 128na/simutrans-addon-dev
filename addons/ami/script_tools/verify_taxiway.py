"""誘導路の路肩を敷くツール ami_place_taxiway_shoulder（#1899）を、ゲームで確かめる。

使い方（アドオンのディレクトリで。先に python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
    GAME_DIR=<検証用のフォルダ> PORT=<ポート> python -X utf8 script_tools/verify_taxiway.py [--stage diff,repeat,add,turn,remove,cap,runway,rwclick,maprot,short,gap,side,stub,size,edge]

基準は見本 ingame/airport_diagonal_sample.nut の表（遊ぶ人と同じドラッグで敷いた結果）。場面ごとに誘導路と滑走路だけを敷き、誘導路を 1 回クリックして、
路肩の升の道の名前とつながる向きを表と比べる。
- diff: 25 番（路肩を敷かない場面）を除く全部の場面。07 番は、場面の端で誘導路が切れる所で手本が路肩を 1 升先へ延ばすので、その 4 升だけ違ってよい。
  滑走路の脇も表と 1 升ずつ同じ（口のある滑走路は全長を敷くので）。
- repeat: もう 2 回、違う升をクリックしても表と変わらない。
- add: 誘導路を半分だけ敷いてクリックし、残りを足してもう一度クリックした結果が、最初から全部敷いて 1 回のときと同じ。
- turn: 場面を 90・180・270 度回して敷き、クリックした結果の形（升の位置とつながる向き）が、回した表と同じ（奥・手前は向きで入れ替わるので役の種類だけ比べる）。
- remove: Ctrl を押したクリックで、路肩が全部外れ、誘導路は残る。
- cap: 上限（150 升）を超える長い誘導路（まっすぐと 45 度の階段）を、離れた升を何回かクリックして敷いた結果が、上限を外した道具の 1 回と同じ。建物の脇は続きの座標にしない。
- runway: 口が両側にある・滑走路の端の近くに口がある（端の升からは誘導路を敷けないことも見る）・滑走路が十字に交わる・つながらない 2 本の誘導路の場面で、滑走路のまっすぐの升の両脇に全部路肩があり、
  2 本を押す順を入れ替えても同じで、Ctrl のクリックで路肩が全部外れる。
- rwclick: 滑走路をクリックした結果が、口のある誘導路のまとまりを全部クリックした結果と名前まで同じ（滑走路のある場面を 4 向きに回して。滑走路のどの升でも、2 回目も）。
  口の無い滑走路は両脇の全長に路肩があり、Ctrl のクリックで全部外れる。口が 2 本で上限を超える誘導路は、滑走路のクリックと知らせの座標をたどった結果が、上限を外した 1 回と同じ。
- maprot: 地図を 90・180・270 度回した状態で敷いてクリックした結果が、回した向きの場面を回していない地図に敷いた結果と、名前まで同じ（滑走路のある場面は滑走路のクリックも）。
- short: 直線が足りない斜め（#1926。平行側の直線 1 升・滑走路側の直線 1 升・滑走路から直に斜め。左右）で、舗装に重ならないように変えた升が SHORT の表のとおり。
  直に斜めが 5 升以上の所は変えない。
- gap: 間が 1 升の列（#1953。口が片側だけ・両側、長さ 2・4）を 4 向きに敷き、列の升が両脇の路肩・口の端になる。
  片側の路肩を手で敷いた所（前の版の空港）をクリックすると同じ結果になり、もう一度クリックしても変わらず、Ctrl のクリックで路肩が全部外れる。
- cap の間の列・maprot の間の列: 上限をまたぐ 1 升あけた U 字と、回した地図の間の列（#1953 の分。#1931）。runway 端の脇の 1 升は、口が端の升の隣のときだけ端の脇の道を敷く（#1931・#1982）。
- side: 片側がエプロンの斜めの升は片側版になり、両側・草地を 1 升残した所は替わらない。2 回押して同じで、Ctrl で戻る。草地を 1 升残した所はエプロンの升を知らせる（#1981・#1982）。
- stub: 短い枝の付け根（#2030）。エプロン版の枝と、脇に建物のある枝の角の升が本線の側の版になり、曲がる誘導路とまっすぐの誘導路が向かい合う角の升はまっすぐの側の版になる（4 向き）。
  直角の曲がりの片方の脇がエプロンか建物なら、反対の脇の角の升は 1 升だけの外側の端になり、2 回押して同じで、Ctrl で外れる（#2060。4 向き）。
- size: 誘導路 50・200・500 タイルの命令の数（上限を超える分は、残す）。
- edge: 短い斜めの総当たり 640 場面（#2013）を撮り、舗装が草に接する画素が 6、舗装・黄線に乗った路肩の画素が 150、草への細い突き出しの画素が 0 を超えると落ちる（残る形の接する画素と突き出しの上限は verify_taxiway_edge.allow.txt）。40 分ほどかかる。
  `--edge-only <場面の名前の正規表現>` で絞る。結果は work/edge/result.txt（長い順。`EDGE_OUT` で work/ の下の置き場を変える）。
  分けて同時に流すときは、ポートと `EDGE_OUT` を変え、`--edge-only '_r0$'` などで場面を分ける。
違いがあれば終了コード 1。終わるとゲームを閉じる（KEEP=1 なら開いたまま）。
"""
import argparse
import os
import re
import subprocess
import sys
import time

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
STAGES = ["diff", "repeat", "add", "turn", "remove", "cap", "runway", "rwclick", "maprot", "short", "gap", "side", "stub", "size", "edge"]
TOOL_OUT = os.path.join(ADDON, "work", "script_tools_v_" + v.PORT)
EDGE_CENTER = (0, 104)   # 飛んだ先の升の中心が、画面の中央からずれる画素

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
        path = os.path.join(TOOL_OUT, "ami_place_taxiway_shoulder", "tool.nut")
        self.tool = v.strip(open(path, encoding="utf-8").read())
        self.ok = True

    def run(self, code, ox, oy, span=20, north=3):
        r = v.mcp(self.tool + "\n" + HELP + code + f"return dump({ox - 3}, {oy - north}, {ox + span}, {oy + span});")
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
        if w != g:
            bad.append((p, w, g))
    return bad


def drags(names, ds, ox, oy, which=lambda d: True):
    return "".join(f'lay("{names[d[0]]}", {ox + d[1]}, {oy + d[2]}, {ox + d[3]}, {oy + d[4]}, {d[5]});\n' for d in ds
                   if not is_shoulder(names[d[0]]) and which(d))


def origin(i, base=40):
    return base + 20 * (i % 10), base + 20 * (i // 10)


# 場面の置き場所は、ここだけで決める。名前ごとに (範囲 (x0, y0, x1, y1), 原点を返す式)。範囲どうしは重ねない。
# 地図（flat_1024_left_3）の x 508〜511 は坂、x 512 からは雪の台地
PLACES = {
    "diff": ((37, 37, 245, 105), lambda i: origin(i)),   # repeat・remove も同じ場所
    "add": ((247, 247, 450, 315), lambda i: origin(i, 250)),
    "short": ((91, 321, 362, 446), lambda i, j: (100 + 60 * j + 120 * (i // 4), 330 + 30 * (i % 4))),
    "short_more": ((91, 261, 244, 300), lambda k: (100 + 40 * k, 270)),
    "turn": ((37, 447, 965, 512), lambda i, k: (origin(i)[0] + 240 * k, origin(i, 450)[1])),
    "cap_gap": ((337, 557, 450, 580), lambda k: (340, 560 + 12 * k)),
    "maprot_base": ((157, 617, 318, 680), lambda j, k: (160 + 20 * j, 620 + 20 * (k - 1))),
    "maprot_turned": ((157, 717, 318, 778), lambda j, r: (160 + 20 * j, 720 + 20 * (r - 1))),
    "maprot_gap_base": ((397, 617, 465, 668), lambda n, k: (400 + 16 * n, 620 + 16 * (k - 1))),
    "maprot_gap_turned": ((397, 677, 465, 728), lambda n, r: (400 + 16 * n, 680 + 16 * (r - 1))),
    "cap": ((97, 696, 150, 800), lambda k: (100, 700 + 60 * k)),
    "cap_build": ((197, 696, 255, 704), lambda: (200, 700)),
    "rot_c": ((797, 97, 830, 250), lambda k: (800, 100 + 40 * k)),
    "rot_user": ((838, 390, 872, 425), lambda: (850, 400)),
    "size": ((697, 697, 755, 820), lambda k: (700, 700 + 40 * k)),
    "runway_both": ((297, 788, 400, 812), lambda k: (300 + 60 * k, 800)),
    "runway_between": ((418, 788, 445, 804), lambda: (420, 800)),
    "runway_click": ((517, 728, 620, 752), lambda k: (520 + 60 * k, 740)),
    "runway_note": ((697, 638, 790, 660), lambda k: (700 + 30 * k, 645)),
    "runway_plain": ((637, 728, 668, 752), lambda: (640, 740)),
    "side": ((37, 527, 140, 548), lambda k: (40 + 20 * k, 530)),
    "stub": ((37, 993, 470, 1015), lambda k: (50 + 20 * k, 1004)),
    "runway_end": ((630, 778, 668, 790), lambda: (640, 780)),
    "gap": ((97, 816, 350, 832), lambda n, k: (100 + 16 * k + 64 * n, 820)),
    "gap_between": ((97, 838, 130, 846), lambda k: (100 + 16 * k, 840)),
    "rwclick": ((37, 847, 830, 935), lambda n: (40 + 40 * (n % 20), 850 + 35 * (n // 20))),
    "rwclick_plain": ((37, 937, 105, 975), lambda k: (40 + 40 * k, 940)),
    "rwclick_cap": ((110, 937, 505, 990), lambda k: (200 + 130 * k, 940)),
}


def spot(name, *index):
    """場面の原点。範囲から出たら止める"""
    (x0, y0, x1, y1), at = PLACES[name]
    x, y = at(*index)
    assert x0 <= x <= x1 and y0 <= y <= y1, ("置き場所が範囲の外", name, index, x, y)
    return x, y


def check_places():
    """範囲が重ならないことを確かめる"""
    boxes = {n: box for n, (box, _) in PLACES.items()}
    names = list(boxes)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            (ax0, ay0, ax1, ay1), (bx0, by0, bx1, by1) = boxes[a], boxes[b]
            assert ax1 < bx0 or bx1 < ax0 or ay1 < by0 or by1 < ay0, ("置き場所が重なる", a, b)


def clicks_of(cells, k=0):
    return [c[(len(c) * k) // 3] for c in components(cells)]


def stage_diff(g, sc, repeat, add, remove):
    for i, (title, names, ds, cells) in enumerate(sc):
        if i in SKIP:
            continue
        ox, oy = spot("diff", i)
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
            ox, oy = spot("add", i)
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
            ox, oy = spot("turn", i, k)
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


def lay(n, ox, oy, pts):
    """点の列を順につないで敷くコード"""
    return "".join(f'lay("{n}", {ox + a}, {oy + b}, {ox + c}, {oy + d}, 0);\n' for (a, b), (c, d) in zip(pts, pts[1:]))


def follow_clicks(g, ox, oy, keys=0):
    """(ox, oy) の誘導路を押し、知らせの座標を順に押す。クリック数（20 回で終わらなければ None）"""
    at = (ox, oy)
    for n in range(1, 21):
        msg = v.mcp(g.tool + f"\nlocal r = work(player_x(0), coord3d({at[0]}, {at[1]}, square_x({at[0]}, {at[1]}).get_ground_tile().z), {keys}); return r == null ? \"\" : r;", 600)
        m = re.search(r"\((\d+),(\d+)\)", msg) if "続きがあります" in msg else None
        if not m:
            return n
        at = (int(m[1]), int(m[2]))
    return None


def stage_cap_gap(g):
    """間が 1 升の列が上限（150 升）をまたぐ（#1953 で見ていなかった分）: 1 升あけた 2 本を東の端でつないだ U 字。分けて敷いた結果が、上限を外した 1 回と同じ"""
    res = []
    for k, whole in enumerate((True, False)):
        ox, oy = spot("cap_gap", k)
        code = lay(LARGE, ox, oy, [(0, 0), (100, 0)]) + lay(LARGE, ox, oy, [(100, 0), (100, 2)]) + lay(LARGE, ox, oy, [(100, 2), (0, 2)])
        keep = g.tool
        assert "AMI_CAP <- 150;" in keep
        if whole:
            g.tool = keep.replace("AMI_CAP <- 150;", "AMI_CAP <- 100000;")
            res.append(g.run(code + click([(0, 0)], ox, oy), ox, oy, 104, 3))
        else:
            g.run(code, ox, oy)
            n = follow_clicks(g, ox, oy)
            g.check("cap 間の列: 知らせをたどると終わる", [] if n and n > 1 else [("クリック数", n)])
            print(f"[verify-taxiway] cap 間の列: クリック {n} 回", flush=True)
            res.append(g.run("", ox, oy, 104, 3))
            g.check("cap 間の列: Ctrl も知らせをたどると終わる", [] if follow_clicks(g, ox, oy, 2) else ["終わらない"])
            g.check("cap 間の列: Ctrl で全部外れる", [(p, q) for p, q in g.run("", ox, oy, 104, 3).items() if is_shoulder(q[0])])
        g.tool = keep
    g.check("cap 間の列（分けて敷いた結果と 1 回）", diff(res[0], res[1]))
    column = [(x, 1) for x in range(1, 99) if res[0].get((x, 1), ("", 0))[0] != P + "sides"]
    g.check("cap 間の列: 列が両脇の路肩", column)


def stage_cap(g):
    res = []
    for k, whole in enumerate((True, False)):
        ox, oy = spot("cap", k)
        code, cells = snake(ox, oy, 8)
        rel = [(x - ox, y - oy) for x, y in cells]
        tool = g.tool.replace("AMI_CAP <- 150;", "AMI_CAP <- 100000;") if whole else g.tool
        assert tool != g.tool or not whole
        keep, g.tool = g.tool, tool
        if whole:
            got = g.run(code + click([rel[0]], ox, oy), ox, oy, 40)
            n = 1
        else:   # 知らせの座標を、無くなるまで順にクリックする
            g.run(code, ox, oy)
            at, n = (ox, oy), 0
            while at and n < 20:
                msg = v.mcp(g.tool + f"\nlocal r = work(player_x(0), coord3d({at[0]}, {at[1]}, square_x({at[0]}, {at[1]}).get_ground_tile().z), 0); return r == null ? \"\" : r;", 600)
                n += 1
                m = re.search(r"\((\d+),(\d+)\)", msg) if "続きがあります" in msg else None
                at = (int(m[1]), int(m[2])) if m else None
            g.check("cap: 知らせをたどると終わる", [] if at is None else [at])
            got = g.run("", ox, oy, 40)
        g.tool = keep
        res.append(got)
        print(f"[verify-taxiway] cap: 誘導路 {len(rel)} 升、クリック {n} 回、路肩 {sum(is_shoulder(n) for n, r in got.values())} 升", flush=True)
    g.check("cap（分けて敷いた結果と 1 回）", diff(res[0], res[1]))
    # 続きの座標は、建物があって敷けない升の脇を指さない
    ox, oy = spot("cap_build")
    keep, g.tool = g.tool, g.tool.replace("AMI_CAP <- 150;", "AMI_CAP <- 20;")
    build = "".join(f'command_x(tool_build_house).work(player_x(1), g({ox + x}, {oy - 1}), "10ami_civic_fire_station");\n' for x in (10, 11))
    g.run(lay(LARGE, ox, oy, [(0, 0), (50, 0)]) + build, ox, oy)
    msg = v.mcp(g.tool + f"\nlocal r = work(player_x(0), coord3d({ox}, {oy}, square_x({ox}, {oy}).get_ground_tile().z), 0); return (square_x({ox + 10}, {oy - 1}).get_ground_tile().find_object(mo_building) == null || square_x({ox + 11}, {oy - 1}).get_ground_tile().find_object(mo_building) == null ? \"建物なし \" : \"\") + (r == null ? \"\" : r);", 600)
    m = re.search(r"続きがあります。\((\d+),(\d+)\)", msg)
    g.check("cap: 建物の脇は続きにしない", [] if m and int(m[1]) >= ox + 18 and "建物なし" not in msg else [msg])
    g.tool = keep


def stage_runway(g):
    res = []
    for k, order in enumerate(((0, 1), (1, 0))):
        ox, oy = spot("runway_both", k)
        code = lay("ami_runway_large", ox, oy, [(0, 0), (34, 0)]) + lay("ami_runway_large", ox, oy, [(18, -8), (18, 8)])
        # A: x=8 の両側の直角の口と、西の端の近くの口（端の升からは誘導路を敷けず、1 升内側だと端の脇が 1 升だけになって敷けないので、x=2）。B: 北側の、滑走路から直に斜めの口
        a = [[(8, 0), (8, -6)], [(8, 0), (8, 6)], [(2, 0), (2, 5)]]
        b = [(28, 0), (28, -1), (27, -1), (27, -2), (26, -2), (26, -3), (25, -3), (25, -4)]
        code += "".join(lay(LARGE, ox, oy, pts) for pts in a) + lay(LARGE, ox, oy, b)
        clicks = [(8, -3), (26, -2)]
        got = g.run(code + click([clicks[i] for i in order], ox, oy), ox, oy, 40, 9)
        res.append(got)
        missing = []
        for (x, y), (n, r) in got.items():
            if "runway_large" not in n:
                continue
            eff = sum(d for d in D if r & d and "runway_large" in got.get((x + D[d][0], y + D[d][1]), ("",))[0])
            for axis, sides in ((E | W, (N, S)), (N | S, (E, W))):
                if eff & axis:
                    missing += [(x, y, d) for d in sides if not eff & d and (x + D[d][0], y + D[d][1]) not in got]
        g.check(f"runway {k}: 脇の抜け", missing)
        left = g.run(click(clicks, ox, oy, 2) + click(clicks, ox, oy, 2), ox, oy, 40, 9)
        g.check(f"runway {k}: Ctrl で外れる", [(p, n) for p, (n, r) in left.items() if is_shoulder(n)])
    g.check("runway: 押す順を入れ替えても同じ", diff(res[0], res[1]))
    # 滑走路のクリック: 口が両側・端の交わる滑走路と、片側だけの口。路肩の無い状態から端・交点・枝の先を押した結果が、誘導路を全部クリックした結果と同じ
    taxis = [[(8, 0), (8, -6)], [(8, 0), (8, 6)], [(2, 0), (2, 5)], [(28, 0), (28, -1), (27, -1), (27, -2), (26, -2), (26, -3), (25, -3), (25, -4)]]
    for k, (name, rws, ways, tclicks, rclicks) in enumerate((
            ("交わる滑走路", [[(0, 0), (34, 0)], [(18, -8), (18, 8)]], taxis, [(8, -3), (8, 3), (2, 3), (26, -2)], [(34, 0), (18, 0), (18, -8), (0, 0)]),
            ("片側の端の口", [[(0, 0), (20, 0)]], [[(19, 0), (19, 6)]], [(19, 3)], [(0, 0), (20, 0), (11, 0)]))):
        ox, oy = spot("runway_click", k)
        code = "".join(lay("ami_runway_large", ox, oy, pts) for pts in rws) + "".join(lay(LARGE, ox, oy, pts) for pts in ways)
        want = g.run(code + click(tclicks, ox, oy), ox, oy, 40, 9)
        g.check(f"runway 滑走路のクリック {name}: 誘導路が敷けている", [c for c in tclicks if want.get(c, ("",))[0] != LARGE])
        for c in rclicks:
            left = g.run(click(tclicks, ox, oy, 2), ox, oy, 40, 9)
            g.check(f"runway 滑走路のクリック {name}: 先に外れる", [(p, q) for p, q in left.items() if is_shoulder(q[0])])
            g.check(f"runway 滑走路のクリック {name} {c}", diff(want, g.run(click([c], ox, oy), ox, oy, 40, 9)))
    # 端の脇の 1 マス（#1931・#1982）: 口が端のマスの隣のときだけ、端の脇の道を敷く。知らせは出さない。もう 1 マス内側なら端の脇の道は使わない
    for k, (xs, gap) in enumerate((((19,), True), ((18,), False), ((8, 10), False))):   # 最後は中ほどの 1 升おきの口（端でないので使わない）
        x = xs[0]
        ox, oy = spot("runway_note", k)
        g.run(lay("ami_runway_large", ox, oy, [(0, 0), (20, 0)]) + "".join(lay(LARGE, ox, oy, [(a, 0), (a, 6)]) for a in xs), ox, oy, 24, 9)
        msg = v.mcp(g.tool + f"\nlocal r = work(player_x(0), coord3d({ox + x}, {oy + 3}, square_x({ox + x}, {oy + 3}).get_ground_tile().z), 0); return r == null ? \"\" : r;", 600)
        got = g.run("", ox, oy, 24, 9)
        ends = got.get((20, 1), ("",))[0]
        bad = [] if msg.strip() == "" else [msg]
        if (ends == "ami_runway_shoulder_gap_ew_s_e" if gap else not ends.startswith("ami_runway_shoulder_gap_")) is False:
            bad.append(f"(20,1) = {ends}")
        g.check(f"runway 端の脇の道（口 x={xs}）", bad)
    # 口の無い交わる滑走路: 4 本の枝の両脇。交点から押しても同じ
    ox, oy = spot("runway_plain")
    got = g.run(lay("ami_runway_large", ox, oy, [(0, 0), (20, 0)]) + lay("ami_runway_large", ox, oy, [(10, -8), (10, 8)])
                + click([(10, 8)], ox, oy), ox, oy, 24, 9)
    missing = [(x, y) for x, y in [(t, s) for t in range(21) for s in (-1, 1) if t not in (9, 10, 11)]
               + [(10 + s, t) for t in range(-8, 9) for s in (-1, 1) if t not in (-1, 0, 1)] if (x, y) not in got]
    g.check("runway 口なしの交わる滑走路: 脇の抜け", missing)
    left = g.run(click([(10, 8)], ox, oy, 2), ox, oy, 24, 9)
    g.check("runway 口なしの交わる滑走路: 先に外れる", [(p, q) for p, q in left.items() if is_shoulder(q[0])])
    g.check("runway 口なしの交わる滑走路: 交点から", diff(got, g.run(click([(10, 0)], ox, oy), ox, oy, 24, 9)))
    # 滑走路の端の升からは、誘導路を直角にもまっすぐにも敷けない（docs/objects/airport.md の決まりの確かめ）
    ox, oy = spot("runway_end")
    got = g.run(lay("ami_runway_large", ox, oy, [(0, 0), (20, 0)]) + lay(LARGE, ox, oy, [(20, 0), (20, 6)])
                + lay(LARGE, ox, oy, [(0, 0), (-6, 0)]), ox, oy, 24)
    g.check("runway: 端の升からは誘導路を敷けない", [(p, q) for p, q in got.items() if q[0] == LARGE])
    # つながらない 2 本の誘導路が 1 升あけて並ぶ所は、片方を押せば間の升にも路肩がある
    ox, oy = spot("runway_between")
    code = lay("ami_runway_large", ox, oy, [(0, 0), (20, 0)]) + lay(LARGE, ox, oy, [(8, 0), (8, -6)]) + lay(LARGE, ox, oy, [(10, 0), (10, -6)])
    got = g.run(code + click([(8, -3)], ox, oy), ox, oy, 24, 9)
    g.check("runway: 1 升あけた誘導路の間", [y for y in range(-5, -1) if (9, y) not in got])


def mouth_clicks(cells):
    """(口のある誘導路のまとまりごとの升, 滑走路の升)"""
    rw = {p for p, (n, r) in cells.items() if n == "ami_runway_large"}
    comps = [c for c in components(cells) if any(cells[x, y][1] & d and (x + dx, y + dy) in rw for x, y in c for d, (dx, dy) in D.items())]
    return [c[0] for c in comps], sorted(rw)


def stage_rwclick(g, sc):
    n = 0
    for i, (title, names, ds, cells) in enumerate(sc):
        if i in SKIP or not mouth_clicks(cells)[1]:
            continue
        cur = cells
        for k in range(4):
            taxi, rw = mouth_clicks(cur)
            ox, oy = spot("rwclick", n)
            n += 1
            code = edges_code(cur, ox, oy)
            if taxi:
                want = g.run(code + click(taxi, ox, oy), ox, oy, 25)
                g.run(click(taxi, ox, oy, 2), ox, oy, 25)
            got = g.run(("" if taxi else code) + click([rw[0]], ox, oy), ox, oy, 25)
            if taxi:
                g.check(f"rwclick {i:02d} {k * 90}", diff(want, got))
            again = g.run(click([rw[len(rw) // 2], rw[-1]], ox, oy), ox, oy, 25)
            g.check(f"rwclick {i:02d} {k * 90}: ほかの升・2 回目", diff(got, again))
            left = g.run(click([rw[-1]], ox, oy, 2), ox, oy, 25)
            g.check(f"rwclick {i:02d} {k * 90}: Ctrl", [(p, q) for p, q in left.items() if is_shoulder(q[0])])
            cur = {rot_p(p): (m, rot_r(r)) for p, (m, r) in cur.items()}
    # 口の無い滑走路（東西・南北）: 両脇の全長。端の升をクリックしても同じ
    for k, end in enumerate(((20, 0), (0, 20))):
        ox, oy = spot("rwclick_plain", k)
        got = g.run(lay("ami_runway_large", ox, oy, [(0, 0), end]) + click([(end[0] // 2, end[1] // 2)], ox, oy), ox, oy, 24)
        along = [(t, 0) for t in range(21)] if k == 0 else [(0, t) for t in range(21)]
        sides = [(0, -1), (0, 1)] if k == 0 else [(-1, 0), (1, 0)]
        want = {(x + dx, y + dy) for x, y in along for dx, dy in sides}
        have = {p for p, (m, r) in got.items() if m in RUNWAY_PLAIN}
        g.check(f"rwclick 口なし {k}: 両脇の全長", sorted(want ^ have))
        g.check(f"rwclick 口なし {k}: 端の升", diff(got, g.run(click([(0, 0), end], ox, oy), ox, oy, 24)))
        left = g.run(click([end], ox, oy, 2), ox, oy, 24)
        g.check(f"rwclick 口なし {k}: Ctrl", [(p, q) for p, q in left.items() if is_shoulder(q[0])])
    # 上限を超える誘導路が 2 本の口につながる: 滑走路のクリックから知らせをたどった結果が、上限を外した 1 回と同じ。
    # どの升を押しても 1 回目の結果が同じで、Ctrl も知らせをたどれば全部外れる
    def follow(ox, oy, keys):
        """滑走路を押し、知らせの座標を順に押す。知らせが尽きたら滑走路をもう一度押し、そこも知らせが無ければ終わり。クリック数（終わらなければ None）"""
        runway = at = (ox - 3, oy + 4)
        for n in range(1, 30):
            msg = v.mcp(g.tool + f"\nlocal r = work(player_x(0), coord3d({at[0]}, {at[1]}, square_x({at[0]}, {at[1]}).get_ground_tile().z), {keys}); return r == null ? \"\" : r;", 600)
            m = re.search(r"\((\d+),(\d+)\)", msg) if "続きがあります" in msg else None
            if m and at == runway:
                again = ("、Ctrl を押して" if keys else "") + "滑走路をもう一度"
                g.check(f"rwclick 上限: 知らせの押し直し（keys {keys}）", [] if "終わったら" + again in msg else [msg])
            if m:
                at = (int(m[1]), int(m[2]))
            elif at == runway:
                return n
            else:
                at = runway
        return None

    res, first = [], []
    for k, mode in enumerate(("whole", "split", "other")):
        ox, oy = spot("rwclick_cap", k)
        code, cells = snake(ox, oy, 8)
        code = (lay("ami_runway_large", ox, oy, [(-3, -2), (-3, 6)]) + code + lay(LARGE, ox, oy, [(-3, 0), (0, 0)])
                + lay(LARGE, ox, oy, [(-3, 2), (-83, 2)]))
        keep = g.tool
        assert "AMI_CAP <- 150;" in keep
        # 分ける方の 1 回目は上限を奇数にする（口の並べ方が押した升で変われば、対象の升が変わる）
        g.tool = keep.replace("AMI_CAP <- 150;", "AMI_CAP <- 100000;" if mode == "whole" else "AMI_CAP <- 149;")
        if mode == "whole":
            res.append(g.run(code + click([(-3, 4)], ox, oy), ox, oy, 40))
            wests = [g.run("", ox - 80, oy, 76)]
        else:
            first.append(g.run(code + click([(-3, 4 if mode == "split" else -2)], ox, oy), ox, oy, 40))
            g.tool = keep
        if mode == "split":
            n = follow(ox, oy, 0)
            g.check("rwclick 上限: 知らせをたどると終わる", [] if n else ["終わらない"])
            print(f"[verify-taxiway] rwclick 上限: クリック {n} 回", flush=True)
            # 西へ伸びる 2 本目は dump の外なので、西側は別に読む
            res.append(g.run("", ox, oy, 40))
            wests.append(g.run("", ox - 80, oy, 76))
            g.check("rwclick 上限: Ctrl も知らせをたどると終わる", [] if follow(ox, oy, 2) else ["終わらない"])
            left = list(g.run("", ox, oy, 40).items()) + list(g.run("", ox - 80, oy, 76).items())
            g.check("rwclick 上限: Ctrl で全部外れる", [(p, q) for p, q in left if is_shoulder(q[0])])
        g.tool = keep
    g.check("rwclick 上限（分けて敷いた結果と 1 回）", diff(res[0], res[1]))
    g.check("rwclick 上限（2 本目の誘導路。分けて敷いた結果と 1 回）", diff(wests[0], wests[1]))
    g.check("rwclick 上限: 押す升を変えても 1 回目が同じ", diff(first[0], first[1]))


def rot_shape(cells, k):
    for _ in range(k):
        cells = {rot_p(p): (n, rot_r(r)) for p, (n, r) in cells.items()}
    return cells


def stage_maprot(g, sc):
    pick = [i for i in (0, 4, 8, 12, 13, 17, 19, 22) if i not in SKIP]
    base = {}
    for k in range(1, 4):
        for j, i in enumerate(pick):
            ox, oy = spot("maprot_base", j, k)
            cells = rot_shape(sc[i][3], k)
            got = g.run(edges_code(cells, ox, oy) + click(clicks_of(cells), ox, oy), ox, oy, 15)   # 隣の場面を入れない
            base[i, k] = got
    gaps = ((4, False), (4, True), (2, False), (2, True))

    def gap_code(n, k, ox, oy):
        """間の列の場面を時計回りに k 回まわして敷くコードと、西の端の升（クリックする所）"""
        lines, column = gap_scene(*gaps[n])
        def turn(p):
            for _ in range(k):
                p = rot_p(p)
            return p
        return "".join(lay(LARGE, ox, oy, [turn(a), turn(b)]) for a, b in lines), turn((0, 8)), {turn(p) for p in column}

    for k in range(1, 4):
        for n in range(len(gaps)):
            ox, oy = spot("maprot_gap_base", n, k)
            code, at, column = gap_code(n, k, ox, oy)
            got = g.run(code + click([at], ox, oy), ox, oy, 12, 0)
            g.check(f"maprot gap {n} {k * 90}: 回していない地図の列", [p for p in sorted(column) if "shoulder_sides" not in got.get(p, ("",))[0]])
            base["gap", n, k] = got
    for r in (1, 2, 3):
        v.mcp("gui.click(1103, 16); return 1;")   # 画面の上の、地図を回すボタン（1400x900）
        x, y = (int(a) for a in v.mcp("return coord_to_string(coord(0, 0));").strip().split(","))
        seen = (0 if y == 0 else 3) if x == 0 else (1 if y == 0 else 2)
        g.check(f"maprot: 地図を回した（{r * 90} 度）", [] if seen == r else [seen])
        for j, i in enumerate(pick):
            ox, oy = spot("maprot_turned", j, r)
            cells = sc[i][3]
            got = g.run(edges_code(cells, ox, oy) + click(clicks_of(cells), ox, oy), ox, oy, 15)
            g.check(f"maprot {i:02d} {r * 90}", diff(base[i, r], rot_shape(got, r)))
            rw = mouth_clicks(cells)[1]
            if rw:
                g.run(click(clicks_of(cells), ox, oy, 2), ox, oy, 15)
                got = g.run(click([rw[0]], ox, oy), ox, oy, 15)
                g.check(f"maprot {i:02d} {r * 90}: 滑走路のクリック", diff(base[i, r], rot_shape(got, r)))
        for n in range(len(gaps)):
            ox, oy = spot("maprot_gap_turned", n, r)
            code, at, column = gap_code(n, 0, ox, oy)
            got = g.run(code + click([at], ox, oy), ox, oy, 12, 0)
            g.check(f"maprot gap {n} {r * 90}", diff(base["gap", n, r], rot_shape(got, r)))
            left = g.run(click([at], ox, oy, 2), ox, oy, 12, 0)
            g.check(f"maprot gap {n} {r * 90}: Ctrl", [(p, q) for p, q in left.items() if is_shoulder(q[0])])
    v.mcp("gui.click(1103, 16); return 1;")


# 場面 (左右, 滑走路側の直線, 斜めの升数, 平行側の直線) と、見る升 → (道の名前の ami_ より後, 向き)。null は路肩を置かない升
SHORT = {
    "平行側の直線 1 升": [
        ((1, 2, 6, 1), {(5, 6): ("taxiway_shoulder_short_back", 8)}),
        ((-1, 2, 6, 1), {(4, 6): ("taxiway_shoulder_short_back", 2)})],
    "滑走路側の直線 1 升": [
        ((1, 1, 6, 2), {(2, 1): ("runway_shoulder_ew_s", 12), (2, 2): ("taxiway_shoulder_diag_sw", 5), (4, 1): ("runway_shoulder_short_front", 2)}),
        ((-1, 1, 6, 2), {(5, 1): ("runway_shoulder_short_front", 8), (7, 1): ("runway_shoulder_ew_s", 6), (7, 2): ("taxiway_shoulder_diag_se", 5)})],
    "滑走路から直に斜め（平行側 1 升）": [
        ((1, 0, 4, 1), {(4, 3): ("taxiway_shoulder_short_back", 8), (6, 2): ("taxiway_shoulder_end_ne", 6), (6, 3): ("taxiway_shoulder_back", 3)}),
        ((-1, 0, 4, 1), {(3, 2): ("taxiway_shoulder_end_nw", 12), (3, 3): ("taxiway_shoulder_back", 9), (5, 3): ("taxiway_shoulder_short_back", 2)})],
    "滑走路から直に斜め（平行側 2 升）": [
        ((1, 0, 4, 2), {(6, 2): ("taxiway_shoulder_end_ne", 6), (6, 3): ("taxiway_shoulder_front", 5)}),
        ((-1, 0, 4, 2), {(3, 2): ("taxiway_shoulder_end_nw", 12), (3, 3): ("taxiway_shoulder_back", 5)})],
    "滑走路から直に斜め 6 升（変えない）": [
        ((1, 0, 6, 2), {(6, 2): ("taxiway_shoulder_diag_ne", 2)}),
        ((-1, 0, 6, 2), {(3, 2): ("taxiway_shoulder_diag_nw", 8)})],
}


def short_path(h, ltop, n, lbot):
    """滑走路の口から、まっすぐ ltop 升、斜め n 升、まっすぐ lbot 升の点の列"""
    pts = [(3 if h > 0 else 6, y) for y in range(ltop + 2)]
    x, y = pts[-1]
    for k in range(n - 1):
        x, y = (x + h, y) if k % 2 == 0 else (x, y + 1)
        pts.append((x, y))
    for _ in range(lbot + 1):
        x, y = (x + h, y) if n % 2 == 1 else (x, y + 1)
        pts.append((x, y))
    return pts


def stage_short(g):
    for i, (title, cases) in enumerate(SHORT.items()):
        for j, (spec, want) in enumerate(cases):
            pts = short_path(*spec)
            py = pts[-1][1]
            ox, oy = spot("short", i, j)
            code = lay(LARGE, ox, oy, [(-6, py), (14, py)]) + lay(LARGE, ox, oy, pts) + lay("ami_runway_large", ox, oy, [(-6, 0), (14, 0)])
            got = g.run(code + click([(-5, py)], ox, oy), ox, oy, 40, 9)
            expect = {p: None if v is None else ("ami_" + v[0], v[1]) for p, v in want.items()}
            g.check(f"short {title} {'右' if spec[0] > 0 else '左'}", diff(expect, {p: got.get(p) for p in expect}))
    # 2 つの斜めの端が同じ相手の升（(7, 2)）を取り合う: 先の升（西）だけに端の部品を置き、後の升は今の形のまま（#1928）
    a, b = short_path(1, 0, 4, 1), [(x + 5, y) for x, y in short_path(-1, 0, 4, 1)]
    (ox, oy), py = spot("short_more", 0), a[-1][1]
    code = lay(LARGE, ox, oy, [(-6, py), (20, py)]) + lay(LARGE, ox, oy, a) + lay(LARGE, ox, oy, b) + lay("ami_runway_large", ox, oy, [(-6, 0), (20, 0)])
    got = g.run(code + click([(-5, py)], ox, oy), ox, oy, 40, 9)
    expect = {(6, 2): ("ami_taxiway_shoulder_end_ne", 6), (7, 2): ("ami_taxiway_shoulder_end_ne", 8), (8, 2): None}
    g.check("short 相手の升の取り合い", diff(expect, {p: got.get(p) for p in expect}))
    # 向き合う 2 つの端（(6, 2) と (7, 2)）は互いを相手にして、両方に部品を置く（#1928）
    b = [(x + 4, y) for x, y in short_path(-1, 0, 4, 1)]
    ox = spot("short_more", 1)[0]
    code = lay(LARGE, ox, oy, [(-6, py), (20, py)]) + lay(LARGE, ox, oy, a) + lay(LARGE, ox, oy, b) + lay("ami_runway_large", ox, oy, [(-6, 0), (20, 0)])
    got = g.run(code + click([(-5, py)], ox, oy), ox, oy, 40, 9)
    expect = {(6, 2): ("ami_taxiway_shoulder_end_ne", 6), (7, 2): ("ami_taxiway_shoulder_end_nw", 12)}
    g.check("short 向き合う端", diff(expect, {p: got.get(p) for p in expect}))
    # 敷いた後に斜めをまっすぐに敷き替えてもう一度クリックすると、端の部品は相手の升の分も一緒に外れる（#1928）
    ox = spot("short_more", 2)[0]
    a = short_path(1, 0, 4, 1)
    code = lay(LARGE, ox, oy, [(-6, py), (14, py)]) + lay(LARGE, ox, oy, a) + lay("ami_runway_large", ox, oy, [(-6, 0), (14, 0)]) + click([(-5, py)], ox, oy)
    for x, y in a[:-1]:
        if 0 < y < py:
            code += f'command_x(tool_remove_way).work(player_x(0), g({ox + x}, {oy + y}), g({ox + x}, {oy + y}), "" + wt_air);\n'
    got = g.run(code + lay(LARGE, ox, oy, [(5, 0), (5, py)]) + click([(-5, py)], ox, oy), ox, oy, 40, 9)
    left = {p: got[p] for p in ((6, 2), (7, 2)) if got.get(p) and "shoulder_end_" in got[p][0]}
    g.check("short 斜めを敷き替えた後", diff({}, left))


def stage_side(g):
    """片側がエプロンの斜め（#1982）とエプロンの升の知らせ（#1981）。k: 0・1 = 片側が脇まで、2 = 両側が脇まで、3 = 草地を 1 升残した片側"""
    side, apron = LARGE + "_apron_side", "ami_apron"
    pts = [(0, 3), (4, 3), (9, 8), (9, 13)]
    for k, (title, corners, gap) in enumerate((("右上がエプロン", [(13, 0)], 1), ("左下がエプロン", [(0, 13)], 1),
                                              ("両側がエプロン", [(13, 0), (0, 13)], 1), ("草地を 1 升残す", [(13, 0)], 2))):
        ox, oy = spot("side", k)
        code = "".join(f'lay("{LARGE}", {ox + a}, {oy + b}, {ox + c}, {oy + d}, {int(i == 1)});\n'
                       for i, ((a, b), (c, d)) in enumerate(zip(pts, pts[1:])))
        taxi = set(g.run(code, ox, oy, 16))
        seen, todo = set(corners), list(corners)
        while todo:
            x, y = todo.pop()
            for dx, dy in D.values():
                q = (x + dx, y + dy)
                if 0 <= q[0] <= 13 and 0 <= q[1] <= 13 and q not in seen and q not in taxi:
                    seen.add(q)
                    todo.append(q)
        fill = [q for q in sorted(seen) if min(abs(q[0] - x) + abs(q[1] - y) for x, y in taxi) >= gap]
        g.run("".join(f'lay("{apron}", {ox + x}, {oy + y}, {ox + x}, {oy + y}, 1);\n' for x, y in fill), ox, oy, 16)
        hit = f"g({ox + 1}, {oy + 3})"
        def press(keys):
            return v.mcp(g.tool + f"\nlocal r = work(player_x(0), coord3d({ox + 1}, {oy + 3}, square_x({ox + 1}, {oy + 3}).get_ground_tile().z), {keys}); return r == null ? \"\" : r;", 600)
        msg = press(0)
        one = g.run("", ox, oy, 16)
        sides = [q for q, (n, r) in one.items() if n == side]
        bad = []
        if bool(sides) != (k < 2):
            bad.append(f"片側版 {len(sides)} 升")
        if ("はエプロンなので" in msg) != (k == 3):
            bad.append(f"知らせ {msg!r}")
        press(0)
        bad += diff(one, g.run("", ox, oy, 16))
        press(2)
        bad += [q for q, (n, r) in g.run("", ox, oy, 16).items() if n == side or is_shoulder(n)]
        g.check(f"side {title}", bad)
    # 草地版の直線からエプロン版の斜めへ続く所: エプロン版だけに接する升には敷かず、知らせも出さない
    ox, oy = spot("side", 4)
    code = "".join(f'lay("{LARGE + ("" if i == 0 else "_apron")}", {ox + a}, {oy + b}, {ox + c}, {oy + d}, {int(i == 1)});\n'
                   for i, ((a, b), (c, d)) in enumerate(zip(pts, pts[1:])))
    code += "".join(f'lay("{apron}", {ox + x}, {oy + y}, {ox + 13}, {oy + y}, 1);\n' for y, x in ((5, 9), (6, 10), (7, 11), (8, 12)))
    g.run(code, ox, oy, 16)
    msg = v.mcp(g.tool + f"\nlocal r = work(player_x(0), coord3d({ox + 1}, {oy + 3}, square_x({ox + 1}, {oy + 3}).get_ground_tile().z), 0); return r == null ? \"\" : r;", 600)
    got = g.run("", ox, oy, 16)
    near = lambda q, name: any(got.get((q[0] + i, q[1] + j), ("",))[0] == name for i in (-1, 0, 1) for j in (-1, 0, 1))
    bad = [q for q, (n, r) in got.items() if is_shoulder(n) and near(q, LARGE + "_apron") and not near(q, LARGE)]
    if not any(is_shoulder(n) for n, r in got.values()):
        bad.append("路肩が無い")
    if "はエプロンなので" in msg:
        bad.append(f"知らせ {msg!r}")
    g.check("side エプロン版の脇", bad)


def stage_stub(g):
    """エプロン版の短い枝の付け根（#2030）。角の升はつながる道の側の版にする（同じ列の先の升と同じ名前。違うと舗装から離れた板になる）。
    4 向きの形を回していない地図に敷く（奥と手前の版は画面の向きで決まるので、地図を回した所と同じ形になる）"""
    for k in range(4):
        ox, oy = spot("stub", k)
        turn = lambda p: edge_rot(p, k)
        code = "".join(lay(n, ox, oy, [turn(a), turn(b)]) for n, a, b in
                       ((LARGE, (-6, 0), (6, 0)), (LARGE + "_apron", (0, 0), (0, -3))))
        x, y = turn((-6, 0))
        got = g.run(code + click([(x, y)], ox, oy), ox, oy, 8, 8)
        bad = [(c, got.get(c), got.get(f)) for c, f in ((turn((-1, -1)), turn((-3, -1))), (turn((1, -1)), turn((3, -1))))
               if got.get(c, ("",))[0] != got.get(f, ("なし",))[0]]
        g.check(f"stub {k}", bad)
        # 脇の升に建物がある枝（角の升から枝の側へのつながりが無くなる）
        ox, oy = spot("stub", k + 4)
        code = "".join(lay(LARGE, ox, oy, [turn(a), turn(b)]) for a, b in (((-6, 0), (6, 0)), ((0, 0), (0, -3))))
        for q in ((-1, -2), (1, -2)):
            bx, by = turn(q)
            code += f'command_x(tool_build_house).work(player_x(1), g({ox + bx}, {oy + by}), "10ami_civic_fire_station");\n'
        got = g.run(code + click([(x, y)], ox, oy), ox, oy, 8, 8)
        bad = [(c, got.get(c), got.get(f)) for c, f in ((turn((-1, -1)), turn((-3, -1))), (turn((1, -1)), turn((3, -1))))
               if got.get(c, ("",))[0] != got.get(f, ("なし",))[0]]
        g.check(f"stub {k} 建物の脇", bad)
        # 南はまっすぐの誘導路の端、北は西から来て北へ曲がる誘導路（西の端でつながる）。向かい合う角の升 (0,0) は、まっすぐの南の道の北側の版
        ox, oy = spot("stub", k + 8)
        code = "".join(lay(LARGE, ox, oy, [turn(a), turn(b)]) for a, b in
                       (((-5, 1), (0, 1)), ((-5, -1), (0, -1)), ((0, -1), (0, -4)), ((-5, -1), (-5, 1))))
        got = g.run(code + click([turn((-5, 1))], ox, oy), ox, oy, 8, 8)
        nx, ny = turn((0, -1))
        want = P + ("back" if (nx, ny) in ((0, -1), (-1, 0)) else "front")
        c = turn((0, 0))
        g.check(f"stub {k} 曲がりと向かい合う", [] if got.get(c, ("",))[0] == want else [(c, got.get(c), want)])
    # 上でつながる U 字の平行な誘導路が両側とも横へ 1 升ずれる形: 同じ角の升が 2 つの向きで鋭い角になっても道具が止まらない（#2030）
    ox, oy = spot("stub", 12)
    u = ((1, 4), (1, 3), (2, 3), (2, 2), (2, 1), (3, 1), (3, 0), (4, 0), (4, 4), (3, 4), (3, 5))
    got = g.run(lay(LARGE, ox, oy, u) + click([u[0]], ox, oy), ox, oy, 8, 8)
    n = sum("acute_bare" in v[0] for v in got.values())
    g.check("stub 2 回入る角", [] if n else [("acute_bare", n)])
    # 直角の曲がりの片方の脇がエプロンか建物（#2060）: 反対の脇の角の升は、どこにもつながらない 1 升だけの外側の端になる（エプロンへはつながない）
    letter = {(0, -1): "n", (1, 0): "e", (0, 1): "s", (-1, 0): "w"}
    for k in range(8):
        r, building = k % 4, k >= 4
        ox, oy = spot("stub", 13 + k)
        turn = lambda p: edge_rot(p, r)
        code = lay(LARGE, ox, oy, [turn((-5, 0)), turn((0, 0)), turn((0, 5))])
        if building:
            bx, by = turn((-1, -1))
            code += f'command_x(tool_build_house).work(player_x(1), g({ox + bx}, {oy + by}), "10ami_civic_fire_station");\n'
        else:
            code += lay("ami_apron", ox, oy, [turn((-4, -1)), turn((-1, -1))])
        start = [turn((-5, 0))]
        got = g.run(code + click(start, ox, oy), ox, oy, 8, 8)
        c = turn((0, -1))
        side = "back" if turn((0, -1)) in ((0, -1), (-1, 0)) else "front"
        want = (f"{P}outer_solo_{side}_{letter[turn((-1, 0))]}", 0)
        bad = [] if got.get(c) == want else [(c, got.get(c), want)]
        if not building:
            bad += [(q, got.get(q)) for q in (turn((-3, -1)), turn((-1, -1))) if got.get(q, ("",))[0] != "ami_apron"]
        again = g.run(click(start, ox, oy), ox, oy, 8, 8)
        bad += [("2 回目", q) for q in set(got) | set(again) if got.get(q) != again.get(q)]
        removed = g.run(click(start, ox, oy, 2), ox, oy, 8, 8)
        bad += [("Ctrl の残り", q, v2) for q, v2 in removed.items() if is_shoulder(v2[0])]
        g.check(f"stub {r} 曲がりの脇が{'建物' if building else 'エプロン'}", bad)


def two_ways(ox, oy, x0, y0, x1, y1):
    """同じ升に道が 2 本ある升（路肩の敷き方の失敗。曲がりへ後から向きを足すとできる）"""
    r = v.mcp(f"""local s = ""; for (local y = {oy + y0}; y <= {oy + y1}; y++) for (local x = {ox + x0}; x <= {ox + x1}; x++)
if (square_x(x, y).get_ground_tile().has_two_ways()) s += (x - {ox}) + "," + (y - {oy}) + " "; return s;""")
    return r.split()


def stage_rot_user(g):
    """短い斜めの C の形を 4 向きに敷く（向きが違うと、端の部品の相手の升は画面の左右が埋まっていて上下になる。#1928）。
    斜めの口が 3 つと直角の曲がりのある並びは、三差路の升に道が 2 本できない"""
    def turn(p, k):
        x, y = p
        for _ in range(k):
            x, y = -y, x
        return x, y
    runs = [(LARGE, [(-6, 4), (10, 4)]), (LARGE, short_path(-1, 0, 4, 1)), ("ami_runway_large", [(-6, 0), (10, 0)])]
    for k in range(4):
        pts = [[turn(q, k) for q in r] for _, r in runs]
        mx, my = min(x for r in pts for x, _ in r), min(y for r in pts for _, y in r)
        pts = [[(x - mx + 2, y - my + 2) for x, y in r] for r in pts]
        ox, oy = spot("rot_c", k)
        code = "".join(lay(n, ox, oy, r) for (n, _), r in zip(runs, pts))
        got = g.run(code + click([(pts[0][0][0] + (pts[0][1][0] - pts[0][0][0]) // 16, pts[0][0][1] + (pts[0][1][1] - pts[0][0][1]) // 16)], ox, oy), ox, oy, 24, 3)
        ends = sorted(p for p, v_ in got.items() if "shoulder_end_" in v_[0])
        bad = two_ways(ox, oy, 0, 0, 22, 22)
        g.check(f"rot C {k}", [] if len(ends) == 4 and not bad else [("端の部品の升", ends), ("2 本の升", bad)])
    # 斜め 3 本・十字 3 つ・エプロンへ続く枝・右端の直角の曲がり
    ox, oy = spot("rot_user")
    ds = [("ami_apron", (-2, y), (10, y)) for y in range(4, 8)] + [(LARGE, (-6, 0), (12, 0)), (LARGE, (12, 0), (12, -4)), (LARGE, (-6, 0), (-6, -4))]
    for x in (0, 5, 9):
        ds += [(LARGE, (x, 0), (x, 3)), (LARGE + "_apron", (x, 3), (x, 4)), (LARGE + "_apron", (x, 4), (x, 7))]
    ds += [(LARGE + "_apron", (0, 4), (9, 4)), (LARGE + "_apron", (0, 6), (9, 6))]
    code = "".join(lay(n, ox, oy, [a_, b_]) for n, a_, b_ in ds)
    for pts in ([(0, 0), (0, -1), (0, -2), (1, -2), (1, -3), (2, -3), (2, -4)],
                [(5, 0), (5, -1), (5, -2), (4, -2), (4, -3), (3, -3), (3, -4)],
                [(9, 0), (9, -1), (9, -2), (8, -2), (8, -3), (7, -3), (7, -4)]):
        code += lay(LARGE, ox, oy, pts)
    code += lay("ami_runway_large", ox, oy, [(-8, -4), (14, -4)])
    first = g.run(code + click([(-3, 0)], ox, oy), ox, oy, 18, 8)
    g.check("user の並び: 1 回目で道が 2 本の升が無い", two_ways(ox, oy, -8, -6, 14, 3))
    got = g.run(click([(-3, 0)] * 3, ox, oy), ox, oy, 18, 8)
    g.check("user の並び: 1 回目と 4 回目が同じ", diff(first, got))
    g.check("user の並び: 三差路の路肩", diff({(11, -2): ("ami_taxiway_shoulder_back", 13)}, {(11, -2): got.get((11, -2))}))
    g.check("user の並び: 斜めと直線の角は端の部品", diff({(10, -2): ("ami_taxiway_shoulder_end_ne", 6)}, {(10, -2): got.get((10, -2))}))
    left = g.run(click([(-3, 0)] * 4, ox, oy, 2), ox, oy, 18, 8)
    g.check("user の並び: Ctrl で路肩が残らない", [(p, v_) for p, v_ in left.items() if "_shoulder_" in v_[0]])


def gap_scene(length, both):
    """東西の誘導路 y=8 から北へ x=3・5 の枝（間の列 x=4 が length 升）。both は列の北の端も東西の誘導路で閉じる。
    返り値は (引く線の列, 列の升 {升: (役, 向き)})。役は D（両脇）・DM（口の端）"""
    top = 8 - length
    lines = [((0, 8), (8, 8))] + [((x, top - 1 if both else top), (x, 8)) for x in (3, 5)]
    if both:
        lines.append(((0, top - 1), (8, top - 1)))
    column = {}
    for y in range(top, 8):
        r = (N if y > top else 0) | (S if y < 7 else 0)
        mouth = y == 7 or (both and y == top)
        if length == 1:
            r = 0
        column[4, y] = (P + ("sides_mouth" if mouth else "sides"), r)
    return lines, column


def turned(p, k):
    """9 升四方の中で k 回、時計回りに回した升"""
    for _ in range(k):
        p = (8 - p[1], p[0])
    return p


def stage_gap(g):
    for n, (length, both) in enumerate(((4, False), (4, True), (2, False), (2, True))):
        for k in range(4):
            ox, oy = spot("gap", n, k)
            lines, column = gap_scene(length, both)
            want = {turned(p, k): (name, rot_r_k(r, k)) for p, (name, r) in column.items()}
            core = "".join(lay(LARGE, ox, oy, [turned(a, k), turned(b, k)]) for a, b in lines)
            at = [turned((0, 8), k)]
            old = lay(P + "back", ox, oy, [turned((4, 7), k), turned((4, 8 - length), k)])
            got = g.run(core + old + click(at, ox, oy), ox, oy, 8, 0)
            tag = f"gap 長さ{length} {'両口' if both else '片口'} {k * 90}度"
            g.check(tag, diff(want, {p: got.get(p) for p in want}))
            got2 = g.run(click(at, ox, oy), ox, oy, 8, 0)
            g.check(tag + " もう一度", diff(got, got2))
            left = g.run(click(at, ox, oy, 2), ox, oy, 8, 0)
            g.check(tag + " Ctrl", diff({p: v_ for p, v_ in got.items() if not is_shoulder(v_[0])}, left))
    # つながらない 2 本の間の列は、どちらをクリックしても両脇の路肩になる
    for k, x in enumerate((0, 2)):
        ox, oy = spot("gap_between", k)
        got = g.run(lay(LARGE, ox, oy, [(0, 0), (0, 6)]) + lay(LARGE, ox, oy, [(2, 0), (2, 6)]) + click([(x, 3)], ox, oy), ox, oy, 8, 1)
        bad = [(y, got.get((1, y))) for y in range(1, 6) if got.get((1, y), ("", 0))[0] != P + "sides"]
        g.check(f"gap つながらない 2 本 x={x}", bad)


def rot_r_k(r, k):
    for _ in range(k):
        r = ((r << 1) | (r >> 3)) & 15
    return r


def stage_size(g):
    """まっすぐと 45 度を含む長い 1 本の誘導路（直線の列を 20 升おきに折り返す）"""
    for k, n in enumerate((50, 200, 500)):
        ox, oy = spot("size", k)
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


# edge: 短い斜めの仲間の総当たり（#2013）。場面の局所の座標は、分かれ目 (0, 0)、平行な誘導路が y = 0、滑走路が y = gap + 1
EDGE_PITCH, EDGE_COLS, EDGE_BATCH = 20, 22, 40
EDGE_ORIGIN = (30, 30)
EDGE_JUNCTIONS = ("cross", "tee", "bend", "stem")   # 十字・T 字・横から来て曲がる・奥の幹だけから曲がる
EDGE_LIMIT = 6   # 舗装が草に接する画素（等倍）がこれを超える場面は落とす
EDGE_STEPS = 13   # 路肩の両側の草までがこの画素以内（舗装を挟まない）なら、草への突き出しに数える
EDGE_BLOB = 60    # 突き出しに数えるまとまりの最小の画素
EDGE_OVER_LIMIT = 150   # 舗装・黄線に乗った路肩の画素がこれを超える場面は落とす（合う形でも境の 30〜94 画素は出る）
EDGE_ALLOW = os.path.join(HERE, "verify_taxiway_edge.allow.txt")   # 残る欠けの場面。「名前<TAB>画素の上限<TAB>理由」


def edge_cases():
    out = []
    for junction in EDGE_JUNCTIONS:
        for side in (1, -1):
            for first in ("s", "x"):
                for gap in (2, 3, 4):
                    for length in range(1, 5):
                        if length > (gap if first == "s" else gap + 1):
                            continue
                        for k in range(4):
                            out.append((junction, side, first, gap, length, k))
    return out


def edge_name(c):
    return "%s_%s%s_g%d_l%d_r%d" % (c[0], "p" if c[1] > 0 else "m", c[2], c[3], c[4], c[5])


def edge_rot(p, k):
    for _ in range(k):
        p = (-p[1], p[0])
    return p


def edge_path(side, first, gap, length):
    """分かれ目から滑走路までの升の並び。斜めの分は縦と横を交互に進み、残りはまっすぐ縦に進む"""
    pts, x, y, left = [(0, 0)], 0, 0, length
    turn = first
    while y < gap + 1:
        if turn == "x" and left:
            x, left = x + side, left - 1
            turn = "s"
        else:
            y += 1
            turn = "x"
        pts.append((x, y))
    return pts


def edge_lay(c, ox, oy):
    """場面の誘導路と滑走路を敷く命令と、クリックする升（局所の座標）"""
    junction, side, first, gap, length, k = c
    lines = []
    if junction in ("cross", "tee"):
        lines.append(((-8, 0), (8, 0)))
    elif junction == "bend":
        lines.append(((-8 * side, 0), (0, 0)))
    if junction in ("cross", "stem"):
        lines.append(((0, -6), (0, 0)))
    pts = edge_path(side, first, gap, length)
    lines += list(zip(pts, pts[1:]))
    start = lines[0][0]

    def w(p):
        q = edge_rot(p, k)
        return ox + q[0], oy + q[1]

    code = "".join('lay("%s", %d, %d, %d, %d, 0);\n' % ((LARGE,) + w(a) + w(b)) for a, b in lines)
    code += 'lay("ami_runway_large", %d, %d, %d, %d, 0);\n' % (w((-9, gap + 1)) + w((9, gap + 1)))
    return code, w(start)


def edge_cells(c):
    """草と舗装の境を数える升（斜めの周り。滑走路と誘導路の端は入れない）"""
    junction, side, first, gap, length, k = c
    xs = sorted((-2 * side, (length + 2) * side))
    return [edge_rot((x, y), k) for x in range(xs[0], xs[1] + 1) for y in range(-1, gap + 3)]


def edge_count(path, cells, center):
    """撮った絵で、cells の升の中の、舗装の画素のうち草の画素に接する数。center は画面の中央に出る升（局所）"""
    from PIL import Image, ImageChops, ImageDraw
    im = Image.open(path).convert("RGB")
    r, g, b = im.split()
    hi = ImageChops.lighter(ImageChops.lighter(r, g), b)
    grass = ImageChops.multiply(ImageChops.subtract(g, r).point(lambda a: 255 if a > 25 else 0),
                                ImageChops.subtract(g, b).point(lambda a: 255 if a > 25 else 0))
    gray = ImageChops.difference(r, g).point(lambda a: 255 if a < 10 else 0)
    road = ImageChops.multiply(gray, hi.point(lambda a: 255 if a < 85 else 0))
    mask = Image.new("L", im.size, 0)
    d = ImageDraw.Draw(mask)
    cx, cy = im.width // 2 + EDGE_CENTER[0], im.height // 2 + EDGE_CENTER[1]
    for x, y in cells:
        sx = cx + ((x - center[0]) - (y - center[1])) * 64
        sy = cy + ((x - center[0]) + (y - center[1])) * 32
        d.polygon([(sx - 64, sy), (sx, sy - 32), (sx + 64, sy), (sx, sy + 32)], fill=255)
    d.rectangle((0, 0, im.width, 40), fill=0)
    d.rectangle((0, im.height - 20, im.width, im.height), fill=0)
    near = ImageChops.lighter(ImageChops.lighter(ImageChops.offset(grass, 1, 0), ImageChops.offset(grass, -1, 0)),
                              ImageChops.lighter(ImageChops.offset(grass, 0, 1), ImageChops.offset(grass, 0, -1)))
    hit = ImageChops.multiply(ImageChops.multiply(road, near), mask)
    return hit.histogram()[255]


def edge_over(before, after, cells, center):
    """路肩を敷く前後の絵から、(舗装・黄線に乗った路肩の画素, 両側が草の細い路肩 = 草への突き出し の画素)"""
    from PIL import Image, ImageChops, ImageDraw

    def split(path):
        im = Image.open(path).convert("RGB")
        r, g, b = im.split()
        hi = ImageChops.lighter(ImageChops.lighter(r, g), b)
        flat = ImageChops.multiply(ImageChops.difference(r, g).point(lambda a: 255 if a < 10 else 0),
                                   ImageChops.difference(g, b).point(lambda a: 255 if a < 10 else 0))
        yellow = ImageChops.multiply(ImageChops.multiply(r.point(lambda a: 255 if a > 150 else 0),
                                                         g.point(lambda a: 255 if a > 120 else 0)),
                                     b.point(lambda a: 255 if a < 100 else 0))
        dark = ImageChops.multiply(flat, hi.point(lambda a: 255 if a < 85 else 0))
        white = ImageChops.multiply(flat, hi.point(lambda a: 255 if a > 195 else 0))
        light = ImageChops.multiply(flat, hi.point(lambda a: 255 if 100 <= a <= 175 else 0))
        grass = ImageChops.multiply(ImageChops.subtract(g, r).point(lambda a: 255 if a > 25 else 0),
                                    ImageChops.subtract(g, b).point(lambda a: 255 if a > 25 else 0))
        return ImageChops.lighter(ImageChops.lighter(dark, yellow), white), light, grass

    pave, _, _ = split(before)
    laid, shoulder, grass = split(after)
    mask = Image.new("L", pave.size, 0)
    d = ImageDraw.Draw(mask)
    cx, cy = pave.width // 2 + EDGE_CENTER[0], pave.height // 2 + EDGE_CENTER[1]
    for x, y in cells:
        sx = cx + ((x - center[0]) - (y - center[1])) * 64
        sy = cy + ((x - center[0]) + (y - center[1])) * 32
        d.polygon([(sx - 64, sy), (sx, sy - 32), (sx + 64, sy), (sx, sy + 32)], fill=255)
    d.rectangle((0, 0, pave.width, 40), fill=0)
    d.rectangle((0, pave.height - 20, pave.width, pave.height), fill=0)
    over = ImageChops.multiply(ImageChops.multiply(pave, shoulder), mask)
    # 舗装（敷いた後の物。滑走路の路肩が足す舗装も含む）を通らずに、帯の両側の草へ EDGE_STEPS 画素以内で届く路肩
    free = ImageChops.invert(ImageChops.lighter(pave, laid))
    thin = Image.new("L", pave.size, 0)
    for dx, dy, steps in ((0, 1, EDGE_STEPS), (1, 0, EDGE_STEPS), (1, 2, EDGE_STEPS // 2), (1, -2, EDGE_STEPS // 2)):
        hits = []
        for sign in (1, -1):
            h = grass
            for _ in range(steps):
                h = ImageChops.lighter(grass, ImageChops.multiply(ImageChops.offset(h, -dx * sign, -dy * sign), free))
            hits.append(h)
        thin = ImageChops.lighter(thin, ImageChops.multiply(*hits))
    far = ImageChops.multiply(ImageChops.multiply(shoulder, thin), mask)
    return over.histogram()[255], blob_pixels(far, EDGE_BLOB)


def blob_pixels(im, least):
    """白い画素のつながったまとまりのうち、least 画素以上の物の画素の合計（角の先の数画素は数えない）"""
    box = im.getbbox()
    if not box:
        return 0
    crop = im.crop(box)
    px = crop.load()
    left = {(x, y) for y in range(crop.height) for x in range(crop.width) if px[x, y]}
    total = 0
    while left:
        stack, size = [left.pop()], 0
        while stack:
            x, y = stack.pop()
            size += 1
            for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if q in left:
                    left.remove(q)
                    stack.append(q)
        if size >= least:
            total += size
    return total


def edge_allow():
    out = {}
    if os.path.exists(EDGE_ALLOW):
        for line in open(EDGE_ALLOW, encoding="utf-8"):
            if line.strip() and not line.startswith("#"):
                name, limit, spike, _ = line.rstrip("\n").split("\t", 3)
                out[name] = int(limit), int(spike)
    return out


def stage_edge(env, only):
    """総当たりの場面を敷いて路肩の道具を 1 回押し、撮った絵で、舗装が草に接する長さを数える。長い順の一覧を work/edge/result.txt に書く"""
    out = os.path.join(ADDON, "work", os.environ.get("EDGE_OUT", "edge"))
    os.makedirs(out, exist_ok=True)
    cases = [c for c in edge_cases() if not only or re.search(only, edge_name(c))]
    v.sh(["ingame/game.sh", "STOP"], dict(env))
    v.sh(["ingame/game.sh"], dict(env, GAME_ARGS="-screensize 1920x1200"))
    g = Game()
    allow, counts, extra, errors = edge_allow(), {}, {}, []
    for b in range(0, len(cases), EDGE_BATCH):
        code, clicks, spots = "", "", []
        for i, c in enumerate(cases[b:b + EDGE_BATCH], b):
            ox = EDGE_ORIGIN[0] + EDGE_PITCH * (i % EDGE_COLS)
            oy = EDGE_ORIGIN[1] + EDGE_PITCH * (i // EDGE_COLS)
            laid, start = edge_lay(c, ox, oy)
            code += laid
            clicks += click([start], 0, 0)
            cells = edge_cells(c)
            mid = tuple((min(a) + max(a)) // 2 for a in zip(*cells))
            spots.append((edge_name(c), ox + mid[0], oy + mid[1], cells, mid))
        # lay・click の失敗は print で出るだけなので、この命令の中だけ print を集め、出た物があれば落とす
        head = 'local errs = [];\nlocal print = function(s) { errs.append("" + s); };\n'
        tail = 'local m = ""; foreach (e in errs) m += e + "; "; return m;'
        msg = v.mcp(head + HELP + code + tail, 600)
        shot = " ".join(f"{n}:{x}:{y}" for n, x, y, _, _ in spots)
        before = os.path.join(out, "before")
        for n, *_ in spots:
            if os.path.exists(os.path.join(before, n + ".png")):
                os.remove(os.path.join(before, n + ".png"))
        time.sleep(6)   # 敷いた直後の費用の浮き文字が消えるのを待つ（敷く前の絵に写ると、舗装の画素に数える）
        v.sh(["ingame/game.sh", "CAPTURE"], dict(env, OUT=before, ZOOM="3", WAIT="0.3", SPOTS=shot))
        msg += v.mcp(g.tool + "\n" + head + HELP + clicks + tail, 600)
        if msg:
            print(f"[verify-taxiway] edge: {msg[:300]}", flush=True)
            errors.append(msg[:200])
        for n, *_ in spots:
            if os.path.exists(os.path.join(out, n + ".png")):
                os.remove(os.path.join(out, n + ".png"))   # 撮れなかったときに前の絵を数えない
        v.sh(["ingame/game.sh", "CAPTURE"], dict(env, OUT=out, ZOOM="3", WAIT="0.3",
                                                 SPOTS=" ".join(f"{n}:{x}:{y}" for n, x, y, _, _ in spots)))
        for n, _, _, cells, mid in spots:
            counts[n] = edge_count(os.path.join(out, n + ".png"), cells, mid)
            extra[n] = edge_over(os.path.join(before, n + ".png"), os.path.join(out, n + ".png"), cells, mid)
        # 画面の移動が間に合わずに違う絵を撮ることがある（640 場面で 1 件出た）ので、上限を超えた場面は長く待って撮り直す
        again = [s for s in spots if counts[s[0]] > allow.get(s[0], (EDGE_LIMIT, 0))[0]
                 or extra[s[0]][0] > EDGE_OVER_LIMIT or extra[s[0]][1] > allow.get(s[0], (EDGE_LIMIT, 0))[1]]
        if again:
            v.sh(["ingame/game.sh", "CAPTURE"], dict(env, OUT=out, ZOOM="3", WAIT="1.5",
                                                     SPOTS=" ".join(f"{n}:{x}:{y}" for n, x, y, _, _ in again)))
            for n, _, _, cells, mid in again:
                counts[n] = edge_count(os.path.join(out, n + ".png"), cells, mid)
                extra[n] = edge_over(os.path.join(before, n + ".png"), os.path.join(out, n + ".png"), cells, mid)
        print(f"[verify-taxiway] edge: {min(b + EDGE_BATCH, len(cases))} / {len(cases)}", flush=True)
    order = sorted(counts, key=lambda n: (-counts[n], n))
    with open(os.path.join(out, "result.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.writelines(f"{n}\t{counts[n]}\t{extra[n][0]}\t{extra[n][1]}\n" for n in order)
    bad = [(n, counts[n]) for n in order if counts[n] > allow.get(n, (EDGE_LIMIT, 0))[0]]
    g.check(f"edge {len(cases)} 場面の敷き方と道具の失敗", errors)
    g.check(f"edge {len(cases)} 場面（舗装が草に接する長さ）", bad)
    g.check(f"edge {len(cases)} 場面（舗装・黄線に乗った路肩の画素）", [(n, extra[n][0]) for n in order if extra[n][0] > EDGE_OVER_LIMIT])
    g.check(f"edge {len(cases)} 場面（草への細い突き出しの画素）", [(n, extra[n][1]) for n in order if extra[n][1] > allow.get(n, (EDGE_LIMIT, 0))[1]])
    return g.ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default=",".join(STAGES))
    ap.add_argument("--only", default="", help="場面の番号（カンマ区切り）")
    ap.add_argument("--edge-only", default="", help="edge の場面の名前の正規表現")
    a = ap.parse_args()
    check_places()
    stages = a.stage.split(",")
    only = {int(x) for x in a.only.split(",") if x}
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "build_tools.py"), "--out", TOOL_OUT], check=True)
    env = dict(GAME_DIR=os.environ["GAME_DIR"], PORT=v.PORT, NUT="script_tools/empty.nut", PAK=os.environ.get("PAK", "dist/ami.pak"))
    v.sh(["ingame/game.sh"], dict(env, GAME_ARGS="-screensize 1400x900"))
    g = Game()
    sc = scenes()
    if stages == ["edge"]:
        ok = stage_edge(env, a.edge_only)
        if os.environ.get("KEEP") != "1":
            v.sh(["ingame/game.sh", "STOP"], dict(env))
        print("[verify-taxiway] " + ("すべて一致" if ok else "違いあり"))
        return 0 if ok else 1
    if only:
        SKIP.update(set(range(len(sc))) - only)
    try:
        if {"diff", "repeat", "add", "remove"} & set(stages):
            stage_diff(g, sc, "repeat" in stages, "add" in stages, "remove" in stages)
        if "turn" in stages:
            stage_turn(g, sc)
        if "cap" in stages:
            stage_cap(g)
            stage_cap_gap(g)
        if "runway" in stages:
            stage_runway(g)
        if "rwclick" in stages:
            stage_rwclick(g, sc)
        if "maprot" in stages:
            stage_maprot(g, sc)
        if "short" in stages:
            stage_short(g)
            stage_rot_user(g)
        if "gap" in stages:
            stage_gap(g)
        if "side" in stages:
            stage_side(g)
        if "stub" in stages:
            stage_stub(g)
        if "size" in stages:
            stage_size(g)
        if "edge" in stages:
            v.sh(["ingame/game.sh", "STOP"], dict(env))
            g.ok = stage_edge(env, a.edge_only) and g.ok
    finally:
        if os.environ.get("KEEP") != "1":
            v.sh(["ingame/game.sh", "STOP"], dict(env))
    print("[verify-taxiway] " + ("すべて一致" if g.ok else "違いあり"))
    return 0 if g.ok else 1


if __name__ == "__main__":
    sys.exit(main())
