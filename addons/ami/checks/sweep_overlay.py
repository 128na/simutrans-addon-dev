"""シートをゲームに近い順（全タイルの way → タイルごとの物と手前の絵）で重ね、下の層が 1〜2px の筋で見える所（縁の点線・線、升の境の線）を拾う（#1298）。手で流す道具で、CI と check.sh には入れない。

使い方と、拾える物・拾えない物は addons/ami/README.md の「重ねの総当たり」。アドオンのフォルダ（addons/ami/）で:

    python -X utf8 checks/sweep_overlay.py --all                 # 全部（2 本ずつ並べる）→ まとめ
    python -X utf8 checks/sweep_overlay.py --list                # 区分と waytype ごとの場面の数
    python -X utf8 checks/sweep_overlay.py --group slope:road    # 1 区分だけ（--shard 1/3 で分ける）
    python -X utf8 checks/sweep_overlay.py --report              # 出力をまとめて、一覧の画像を作る
    python -X utf8 checks/sweep_overlay.py --self-test

--size 256 は src256/ のシートを読む（手元に描いた分だけ。無いシートの場面は「絵が無い」に数える）。出力は --out（既定 work/sweep<size>/）:
hits_<区分>_<waytype>_<i>of<n>.tsv（拾った物）、groups.tsv（形の近い物をまとめた代表）、contactNN.png（代表を 4 倍で並べた一覧。左上の番号が groups.tsv の行）。
拾った物は崩れとは限らない（意図した白線・目地も掛かる）。一覧と等倍のゲーム画面で確かめる。前に「変えない」と決めた形は sweep_overlay.allow.tsv で除く。
"""
import argparse
import collections
import concurrent.futures
import functools
import glob
import itertools
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
AMI = os.path.dirname(HERE)
sys.path.append(HERE)
sys.path.append(os.path.join(AMI, "blender"))
import overlay_scenes  # noqa: E402

ALLOW = os.path.join(HERE, "sweep_overlay.allow.tsv")
BG = {0: (96, 128, 56), 1: (228, 232, 236)}  # 地面の代わりの色（夏・雪）
UNDERGROUND = (48, 44, 40)  # トンネルの内壁は地下で見るので、地面の代わりを暗くする
CLEAR = (231, 255, 255)
REF = re.compile(r"^>?\s*([A-Za-z0-9_\-]+)\.(\d+)\.(\d+)\s*(?:,\s*(-?\d+)\s*,\s*(-?\d+))?")
THRESH = 30  # 両側の色との差（RGB の距離）
PER_SHARD = 2500  # 1 本の場面の数の目安（1 分ほど）
SIZE, K, SRC = 128, 1, os.path.join(AMI, "src")


def set_size(size):
    global SIZE, K, SRC
    SIZE, K = size, size // 128
    SRC = os.path.join(AMI, "src" if K == 1 else "src256")


def read_objs():
    from check_lib import dat_blocks, dat_files  # dat の行の読みは check_lib の 1 か所
    objs = {}
    for f in dat_files(SRC):
        for pairs in dat_blocks(f):
            d = {k.strip().lower(): v.strip() for k, v in pairs}
            if d:
                objs[d.get("name", "?")] = d
    return objs


@functools.lru_cache(maxsize=48)
def sheet(name):
    p = os.path.join(SRC, name + ".png")
    if not os.path.exists(p):
        return None
    a = np.array(Image.open(p).convert("RGBA"))
    a[(a[..., 0] == CLEAR[0]) & (a[..., 1] == CLEAR[1]) & (a[..., 2] == CLEAR[2]), 3] = 0
    return a


def ref_of(d, key, season):
    """季節の添字を除いたキーから (シート, 行, 列, x, y)。無ければ None"""
    v = d.get("%s[%d]" % (key, season)) or d.get(key) or d.get("%s[0]" % key)
    m = REF.match(v) if v and v != "-" else None
    if not m:
        return None
    s, r, c, ox, oy = m.groups()
    return s, int(r), int(c), int(ox or 0), int(oy or 0)


def background(name, category, season):
    """地面の代わりの色。トンネルの内壁（地下で見る way-object）は暗くする"""
    return UNDERGROUND if underground(name, category) else BG[season]


def underground(name, category):
    return name.startswith("ami_tunnel_") and category != "tunnel"


def seasons(name, category):
    """見る季節。踏切の [1] はアニメの 2 こま目、地下の way は雪の絵を使わないので、夏だけ"""
    return (0,) if category == "crossing" or underground(name, category) else (0, 1)


def render(tiles, season, bg=None):
    """場面を重ねて (rgb, 層の番号) を返す。絵が無ければ None。画面は真ん中のタイルの周りだけ（144x148。256 は 2 倍）。
    番号は描いた順（0 は地面）で、大きいほど手前。不透明度が半分以上の画素を、その層の画素とする"""
    w, h = 144 * K, 148 * K
    z0 = next((z for i, j, z, _ in tiles if i == 0 and j == 0), 0)
    draws = []
    ordered = sorted(tiles, key=lambda t: (t[0] + t[1], t[2], t[0]))
    # 本体は先に全タイルの地面と way を描き、次にタイルごとに物と手前の絵を描く（display/simview.cc。橋の下などの切り抜きは再現しない）
    for ground, passes in ((True, ("way",)), (False, ("way", "back", "front"))):
      for i, j, z, layers in ordered:
        x = 8 * K + (i - j) * 64 * K
        y = 8 * K + ((i + j) * 32 - (z - z0) * 16) * K
        diagonal = set()  # way-object の斜めの絵（backdiagonal）があるときは、角の絵（backimage）を重ねない
        for phase in passes:
            # 手前の絵は、本体は物の並びの後ろから描く（way-object が先、way が最後で上。dataobj/objlist.cc の display_obj_fg）
            groups = [list(g) for _, g in itertools.groupby(layers, key=lambda t: id(t[0]))]
            for d, ph, key in [t for g in (groups[::-1] if phase == "front" else groups) for t in g]:
                if ph != phase:
                    continue
                if phase == "way" and ground == overlay_scenes.elevated(d):
                    continue  # 地上の way は先にまとめて、高架の way はそのタイルの番で描く（display/simplan.cc）
                if key.startswith(("backimage[", "frontimage[")) and (id(d), phase) in diagonal:
                    continue
                ref = ref_of(d, key, season)
                if ref:
                    if "diagonal" in key:
                        diagonal.add((id(d), phase))
                    draws.append((ref, x, y))
    if not draws:
        return None
    rgb = np.empty((h, w, 3), np.uint8)
    rgb[:] = bg or BG[season]
    lay = np.zeros((h, w), np.int16)
    cell = 256 * K
    for n, ((s, r, c, ox, oy), x, y) in enumerate(draws, 1):
        a = sheet(s)
        if a is None:
            return None
        px, py = x + ox, y + oy  # dat のずらしは、その大きさの画素の値（src256/ の dat は 2 倍で書かれている）
        x0, y0, x1, y1 = max(px, 0), max(py, 0), min(px + cell, w), min(py + cell, h)
        if x1 <= x0 or y1 <= y0:
            continue
        part = a[r * cell + y0 - py:r * cell + y1 - py, c * cell + x0 - px:c * cell + x1 - px]
        if part.shape[:2] != (y1 - y0, x1 - x0):
            continue  # dat がシートの外を指す（check_cells.py が見る）
        al = part[..., 3:4].astype(np.float32) / 255
        m = part[..., 3] > 0
        reg = rgb[y0:y1, x0:x1]
        reg[m] = (part[..., :3] * al + reg * (1 - al) + 0.5).astype(np.uint8)[m]
        lay[y0:y1, x0:x1][part[..., 3] >= 128] = n
    return rgb, lay


def strips(rgb, lay):
    """縦に 1〜2px（256 は 4px まで）の長さで、上下が別の層で色も違う画素の強さ。横は転置して呼ぶ"""
    c = rgb.astype(np.int32)
    out = np.zeros(lay.shape, np.float32)
    n = lay.shape[0]
    for length in (1, 2 * K):
        for off in range(length):
            up, dn = off + 1, length - off
            sl = slice(up, n - dn)
            p = lay[sl]
            a, b = lay[0:n - dn - up], lay[up + dn:n]
            ok = (a != p) & (b != p) & ((p < a) | (p < b) | (p == 0))
            for i in range(1, up):
                ok &= lay[up - i:n - dn - i] == p
            for i in range(1, dn):
                ok &= lay[up + i:n - dn + i] == p
            # 両側が 3px 以上続く面であること（架線・柱のような細い線の間は拾わない）
            for i in (1, 2):
                ok &= np.roll(lay, i, axis=0)[0:n - dn - up] == a
                ok &= np.roll(lay, -i, axis=0)[up + dn:n] == b
            if not ok.any():
                continue
            da = ((c[sl] - c[0:n - dn - up]) ** 2).sum(-1)
            db = ((c[sl] - c[up + dn:n]) ** 2).sum(-1)
            sc = np.sqrt(np.minimum(da, db))
            view = out[sl]
            np.maximum(view, np.where(ok & (sc > THRESH), sc, 0), out=view)
    return out


@functools.lru_cache(maxsize=2)
def inside_mask(k):
    """真ん中のタイルの地面と、その上の範囲"""
    yy, xx = np.mgrid[0:148 * k, 0:144 * k]
    u, v = (xx - 72 * k) / (64.0 * k), (yy - 104 * k) / (32.0 * k)
    return (np.abs(u) <= 1.05) & (v <= 1.1 - np.abs(u)) & (v >= -2.5 + np.abs(u))


def judge(rgb, lay):
    """拾った画素を近い物どうしまとめて、点線・線の大きさの物だけを (強さ, 画素数, x0, y0, x1, y1) で返す"""
    sc = np.maximum(strips(rgb, lay), strips(rgb.transpose(1, 0, 2), lay.T).T)
    sc[~inside_mask(K)] = 0
    pts = set(zip(*(v.tolist() for v in np.nonzero(sc))))
    res = []
    while pts:
        first = pts.pop()
        comp, stack = [first], [first]
        while stack:
            y, x = stack.pop()
            for dy in range(-4, 5):
                for dx in range(-4, 5):
                    q = (y + dy, x + dx)
                    if q in pts:
                        pts.remove(q)
                        comp.append(q)
                        stack.append(q)
        ys, xs = [p[0] for p in comp], [p[1] for p in comp]
        x0, y0, x1, y1 = min(xs), min(ys), max(xs) + 1, max(ys) + 1
        if len(comp) >= 8 * K and max(x1 - x0, y1 - y0) >= 14 * K:
            res.append((float(sum(sc[p] for p in comp)), len(comp), x0, y0, x1, y1))
    return sorted(res, reverse=True)


def read_allow():
    """(物の正規表現, 場面の正規表現, 季節 0|1|*, 理由)"""
    rules = []
    if os.path.exists(ALLOW):
        for line in open(ALLOW, encoding="utf-8"):
            if line.strip() and not line.startswith("#"):
                name, scene, season, reason = line.rstrip("\n").split("\t", 3)
                rules.append((re.compile(name), re.compile(scene), season, reason))
    return rules


def allowed(rules, name, scene, season):
    return any(n.fullmatch(name) and s.fullmatch(scene) and season_ in ("*", str(season)) for n, s, season_, _ in rules)


def all_targets(objs):
    return [t + (objs[t[0]].get("waytype") or "-",) for t in overlay_scenes.targets(objs)]


def grouped(targets):
    """{区分:waytype: [場面]}。順は固定"""
    g = collections.defaultdict(list)
    for t in targets:
        g["%s:%s" % (t[3], t[5])].append(t)
    return dict(sorted(g.items()))


def run_group(args):
    objs = read_objs()
    groups = grouped(all_targets(objs))
    if args.group not in groups:
        sys.exit("区分が無い: %s（--list で見る）" % args.group)
    i, n = (int(v) for v in args.shard.split("/"))
    todo = [t for t in groups[args.group][i - 1::n] if not args.only or re.search(args.only, t[0])]
    rules = read_allow()
    rows, missing, skipped, count = [], set(), 0, 0
    for name, base, scene, _category, tiles, _waytype in todo:
        for season in seasons(name, _category):
            got = render(tiles, season, background(name, _category, season))
            if got is None:
                missing.add(name)
                continue
            count += 1
            res = judge(*got)
            if not res:
                continue
            if allowed(rules, name, scene, season):
                skipped += 1
                continue
            rows.append((sum(r[0] for r in res), sum(r[1] for r in res), name, base, scene, season) + res[0][2:])
    os.makedirs(args.out, exist_ok=True)
    group = args.group.replace(":", "_")
    for old in glob.glob(os.path.join(args.out, "hits_%s_*of*.tsv" % group)):
        if not old.endswith("of%d.tsv" % n):
            os.remove(old)  # 前に違う分け方で流した出力がまとめに混ざらないように
    path = os.path.join(args.out, "hits_%s_%dof%d.tsv" % (group, i, n))
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("# scenes %d allowed %d missing %s\n" % (count, skipped, " ".join(sorted(missing))))
        for r in sorted(rows, key=lambda r: -r[0]):
            f.write("\t".join(str(v) for v in r) + "\n")
    print("%s %s: 場面 %d、拾った %d、除いた %d、絵が無い物 %d" % (args.group, args.shard, count, len(rows), skipped, len(missing)), flush=True)


def shards(n):
    return max(1, -(-n * 2 // PER_SHARD))


# 子のプロセスは優先度「低」で起動する（tools/blender/render_parallel.py の既定と同じ）。同じ PC の描画やほかの作業を止めないため
LOW_PRIORITY = ({"creationflags": subprocess.IDLE_PRIORITY_CLASS} if os.name == "nt" else {"preexec_fn": lambda: os.nice(19)})


def run_all(args):
    groups = grouped(all_targets(read_objs()))
    cmds = []
    for g, ts in groups.items():
        n = shards(len(ts))
        for i in range(1, n + 1):
            cmd = [sys.executable, "-X", "utf8", os.path.abspath(__file__), "--group", g, "--shard", "%d/%d" % (i, n),
                   "--size", str(SIZE), "--out", args.out]
            cmds.append(cmd + (["--only", args.only] if args.only else []))
    os.makedirs(args.out, exist_ok=True)
    for old in glob.glob(os.path.join(args.out, "hits_*.tsv")):
        os.remove(old)
    print("%d 本を %d 本ずつ流す" % (len(cmds), args.jobs), flush=True)
    with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
        codes = list(pool.map(lambda c: subprocess.run(c, **LOW_PRIORITY).returncode, cmds))
    if any(codes):
        sys.exit("失敗した区分がある: %s" % ", ".join("%s %s" % (c[5], c[7]) for c, code in zip(cmds, codes) if code))
    report(args)


def family(name):
    """版違いを 1 つにまとめる名前"""
    name = re.sub(r"__ex_donor|_old|_catenary|_light|_pole", "", name)
    return "_".join(name.split("_")[:3])


def report(args):
    rows, missing = [], set()
    for path in glob.glob(os.path.join(args.out, "hits_*.tsv")):
        for line in open(path, encoding="utf-8"):
            if line.startswith("#"):
                missing.update(line.split(" missing ", 1)[1].split())
            else:
                rows.append(line.rstrip("\n").split("\t"))
    rows.sort(key=lambda r: (-float(r[0]), r[2:6]))
    groups = collections.OrderedDict()
    for r in rows:
        x0, y0, x1, y1 = (int(v) // (24 * K) for v in r[6:10])
        groups.setdefault((family(r[2]), x0, y0, x1, y1), []).append(r)
    with open(os.path.join(args.out, "groups.tsv"), "w", encoding="utf-8", newline="") as f:
        for i, g in enumerate(groups.values()):
            f.write("%d\t%d\t%s\n" % (i, len(g), "\t".join(g[0])))
    for old in glob.glob(os.path.join(args.out, "contact*.png")):
        os.remove(old)
    objs = read_objs()
    scenes = {(t[0], t[1], t[2]): (t[3], t[4]) for t in all_targets(objs)}
    crops = []
    for i, g in enumerate(groups.values()):
        r = g[0]
        category, tiles = scenes[(r[2], r[3], r[4])]
        rgb = render(tiles, int(r[5]), background(r[2], category, int(r[5])))[0]
        cx, cy = (int(r[6]) + int(r[8])) // 2, (int(r[7]) + int(r[9])) // 2
        im = Image.fromarray(rgb).crop((cx - 48 * K, cy - 32 * K, cx + 48 * K, cy + 32 * K)).resize((384, 256), Image.NEAREST)
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, 383, 22), fill=(0, 0, 0))
        d.text((2, 0), "#%d x%d %s" % (i, len(g), r[2][4:]), fill=(255, 255, 0))
        d.text((2, 11), "%s %s s%s" % (r[3][4:], r[4], r[5]), fill=(255, 255, 255))
        crops.append(im)
    for p in range(0, len(crops), 30):
        out = Image.new("RGB", (1940, 6 * 261), (255, 0, 255))
        for k, im in enumerate(crops[p:p + 30]):
            out.paste(im, (k % 5 * 388, k // 5 * 261))
        out.save(os.path.join(args.out, "contact%02d.png" % (p // 30)))
    print("拾った %d 件、形でまとめて %d、絵が無くて見ていない物 %d。一覧 %s" % (len(rows), len(groups), len(missing), args.out))


def self_test():
    """壊した入力で落ちることと、隙間の無い入力で拾わないことを確かめる"""
    lay = np.full((148, 144), 2, np.int16)
    rgb = np.full((148, 144, 3), 80, np.uint8)
    assert judge(rgb, lay) == [], "一様な面を拾った"
    for axis, name in ((0, "横の線"), (1, "縦の線")):
        lay2, rgb2 = lay.copy(), rgb.copy()
        sl = (100, slice(50, 90)) if axis == 0 else (slice(60, 100), 70)
        lay2[sl], rgb2[sl] = 1, 220  # 下の層が 1px 見える
        assert judge(rgb2, lay2), "%sを拾わない" % name
    lay2, rgb2 = lay.copy(), rgb.copy()
    lay2[100, 40:100:2], rgb2[100, 40:100:2] = 0, 220
    assert judge(rgb2, lay2), "点線を拾わない"
    rule = [(re.compile("ami_x.*"), re.compile("slope.*"), "1", "")]
    assert allowed(rule, "ami_x1", "slope1_n", 1) and not allowed(rule, "ami_x1", "slope1_n", 0)
    assert not allowed(rule, "ami_y", "slope1_n", 1)
    read_allow()
    check_order()
    check_offset()
    check_scenes()
    print("self-test ok")


def check_order():
    """重ねる順: 地上の way は先、手前の絵は way-object が先で way が上。高架の way はそのタイルの番で描く"""
    global sheet
    real = sheet
    try:
        sheet = lambda name: np.dstack([np.full((256 * K, 256 * K), {"way": 10, "front": 20, "obj": 30}[name], np.uint8)] * 3 + [np.full((256 * K, 256 * K), 255, np.uint8)])
        way = {"obj": "way", "image[ns]": "way.0.0", "frontimage[ns]": "front.0.0"}
        obj = {"obj": "way-object", "frontimage[ns]": "obj.0.0"}
        layers = [(way, "way", "image[ns]"), (way, "front", "frontimage[ns]"), (obj, "front", "frontimage[ns]")]
        rgb, lay = render([(0, 0, 0, layers)], 0)
        assert rgb[100, 72, 0] == 20, "way の手前の絵がいちばん上でない"
        deck = dict(way, system_type="1", waytype="track")
        both = [(way, "way", "image[ns]")]
        assert render([(0, 0, 0, both + [(obj, "front", "frontimage[ns]")]), (0, 1, 0, both)], 0)[0][100, 72, 0] == 30, "地上の way が物より先に描かれていない"
        assert render([(0, 0, 0, [(obj, "front", "frontimage[ns]")]), (0, 1, 0, [(deck, "way", "image[ns]")])], 0)[0][100, 72, 0] == 10, "高架の way がタイルの番で描かれていない"
    finally:
        sheet = real


def check_offset():
    """dat のずらしのある物で、128 と 256（値もシートも 2 倍）の重なりが同じ形になる（#1930）"""
    global sheet
    real, size = sheet, SIZE

    def marker(name):
        a = np.zeros((256 * K, 256 * K, 4), np.uint8)
        a[100 * K:140 * K, 100 * K:140 * K] = 255
        return a

    try:
        sheet = marker
        lays = []
        for s in (128, 256):
            set_size(s)
            way = {"obj": "way", "image[ns]": "way.0.0,%d,%d" % (-64 * K, -32 * K)}
            lays.append(render([(0, 0, 0, [(way, "way", "image[ns]")])], 0)[1])
        small, big = lays
        assert small[76, 44] == 1 and small[75, 44] == 0 and small[76, 43] == 0, "ずらした場所に絵が無い"
        assert np.array_equal(big, small.repeat(2, 0).repeat(2, 1)), "256 の重なりが 128 の 2 倍でない"
    finally:
        sheet = real
        set_size(size)


def check_scenes():
    """場面の組み立て: 下に敷く way の名前が実在し（base_way が落とす）、どの物にも場面があり、斜めのタイルに絵がある"""
    objs = read_objs()
    seen = collections.Counter(t[0] for t in all_targets(objs))
    lost = [n for n, d in objs.items() if d.get("obj") in ("way", "way-object", "bridge", "tunnel", "crossing", "building")
            and d.get("type") != "depot" and not n.endswith("__ex_donor") and not seen[n]]
    assert not lost, "場面の無い物: %s" % " ".join(lost)
    for name, prefix in (("ami_rail_ballast", "par"), ("ami_rail_ballast", "slope"), ("ami_wall_road_front_divider", "slope"),
                         ("ami_hangar_3x3", "L0_t"), ("ami_hangar_3x3", "L0_by_")):
        assert any(n == name and s.startswith(prefix) for n, s in ((t[0], t[2]) for t in all_targets(objs))), "%s の %s の場面が無い" % (name, prefix)
    for name, d in objs.items():
        if d.get("obj") == "way" and ref_of(d, "image[ne]", 0):  # 絵を持たない層（-）の way は見ない
            layers = overlay_scenes.way_layers(d, "d:ne")
            assert any(ref_of(d, key, 0) for _, _, key in layers), "%s の斜めのタイルに絵が無い" % name


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--all", action="store_true")
    mode.add_argument("--group", help="区分:waytype（--list の名前）")
    mode.add_argument("--list", action="store_true")
    mode.add_argument("--report", action="store_true")
    mode.add_argument("--self-test", action="store_true")
    ap.add_argument("--shard", default="1/1")
    ap.add_argument("--jobs", type=int, default=2, help="--all で並べる本数（既定 2。描画と一緒に動かしても重くならない数）")
    ap.add_argument("--only", help="物の名前の正規表現")
    ap.add_argument("--size", type=int, choices=(128, 256), default=128)
    ap.add_argument("--out")
    args = ap.parse_args()
    set_size(args.size)
    args.out = os.path.abspath(args.out or os.path.join(AMI, "work", "sweep%d" % SIZE))
    if args.self_test:
        self_test()
    elif args.list:
        for g, ts in grouped(all_targets(read_objs())).items():
            print("%-32s 場面 %6d  本数 %d" % (g, len(ts) * 2, shards(len(ts))))
    elif args.group:
        run_group(args)
    elif args.all:
        run_all(args)
    else:
        report(args)


if __name__ == "__main__":
    main()
