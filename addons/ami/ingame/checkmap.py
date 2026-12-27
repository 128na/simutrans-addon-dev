"""検証マップ（すべての物を見て回る保存データ。#1349）を、dat から自動で組んで動いているゲームに敷き、一覧を書く。起動と保存は checkmap.sh。

    python -X utf8 ingame/checkmap.py --port 47300 --out work/checkmap/v1.11 --prev ami-v1.10
    python -X utf8 ingame/checkmap.py --plan --out work/checkmap/plan [--prev ami-v1.10]     … ゲーム無しで一覧だけ
    python -X utf8 ingame/checkmap.py --self-test

置く物は dat（--dat-dir。既定 src）から拾い、種類ごとの標準の敷き方（beta_check.nut の check_*）で 1 升に 1 つ置く。棚は手で書かない。
区画は、00 今の版で足した物・変えた物（--prev のタグの dat と参照する絵のセルを比べる）→ waytype ごと → 踏切 → 名所の建物。
組み合わせと風景は catalog.py の REUSE の見本をそのまま流す。敷けなかった物は missing.tsv に名前と理由を書き、1 つでもあれば終了コード 1。
1 枚の地図に入らないときは、区画の境で 2 枚目以降の地図に分ける（#1573。見本は 1 枚目だけ）。敷くのは 1 回の起動で 1 枚（--map。checkmap.sh が
起動し直す）で、最後の 1 枚の後に全部の地図をまとめた一覧を書く。CHECKMAP_MAX_ROWS（段の数）を指定すると 1 枚を狭めて、分ける形を試せる。
pak256 などの別の pakset でも使えるよう、区画の割り付けの表（GROUPS・KINDS）とアドオンに固有の対（carrier_of・pier_of）はこのファイルの上の方にまとめる。
"""
import argparse
import contextlib
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # アドオンのディレクトリ
INGAME = os.path.join(HERE, "ingame")
sys.path.append(os.path.join(HERE, "blender"))
sys.path.append(os.path.join(HERE, "pack"))
import check_lib  # noqa: E402


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


shelf = _load("ami_ingame_catalog", os.path.join(INGAME, "catalog.py"))  # REUSE の見本・MCP の呼び出し
names = shelf.names

# ---- 区画の割り付け（ここだけがアドオン・pakset ごとの表）
GROUPS = [  # (waytype, 区画の見出し)。表に無い waytype は「その他」に入る
    ("track", "線路"), ("road", "道路"), ("tram_track", "路面軌道"), ("narrowgauge_track", "狭軌"), ("monorail_track", "モノレール"),
    ("maglev_track", "リニア"), ("water", "運河・歩道"), ("air", "空港"), ("power", "送電線"),
]
KINDS = [  # (鍵, 見出し)。並びは区画の順
    ("way", "線路・道"), ("elevated", "高架"), ("way-object", "壁・架線など"), ("bridge", "橋"), ("tunnel", "トンネル"), ("building", "建物・車庫"),
    ("roadsign", "標識"),
]
LAST = [("crossing", "踏切"), ("cur", "名所の建物")]  # waytype に分けない区画
SHAPED_KINDS = ("way", "elevated", "way-object")  # 直線 → 斜め → 直線 → 坂の 1 本で敷く種類（置けない形は index の shape に書く）
CHANGE_NEW, CHANGE_DAT, CHANGE_PIC = "新規", "dat 変更", "絵の変更"

# ---- 地図の上の割り付け
SNOW_DX = shelf.SNOW_DX
X0, Y0 = 8, 8
CELL_W, CELL_H = 12, 7  # 1 升（way は x〜x+10・y〜y+3 に斜めと坂を入れる。隣の升との間は 1 マス。#1512 で 13 から詰めた。看板は y-1、区画の見出しは y-2）
PER_ROW = (shelf.TEMPERATE_END - X0) // CELL_W
Y_END = 204  # 自動の区画はここまで（下は catalog.py の REUSE の見本。y=206〜）。入りきらない段は spare_rows() へ送る
MAP_END = 1024  # 土台の地図の南の端
MARGIN = 4  # 見本の矩形とのすき間。看板は見本の原点より北にも立つ（sidewalk_sample.nut は y-4）
FEW_CELLS = 100  # 全部の物が変わった版の残りの升がこれより少ないと注意を出す（新しい物は 00 と本体の区画の 2 升を使う）


def carrier_of(item, ways):
    """壁の版（back・center・front）は対になる基盤の版に、1 車線の帯の壁はその帯の道路に載せる。対が無ければ beta_check.nut の運び手のまま"""
    if item["name"] in names.LANE_WALLS:
        base = f"{names.ROAD_EXPRESSWAY.way}_lane_{names.LANE_WALLS[item['name']][0]}"
    else:
        m = re.match(r"ami_wall_(rail|road)(_old)?_(back|center|front)", item["name"])
        if not m:
            return None
        way = {"rail": "ami_rail_ballast", "road": "ami_road_expressway"}[m[1]]
        base = f"{way}{m[2] or ''}_base_{m[3]}"
    return base if base in ways else None


def pier_of(item, ways):
    """高架の way の真下に敷く橋脚。無ければ敷かない"""
    if item["kind"] != "elevated" or item["waytype"] not in ("track", "road"):
        return None
    pier = names.PIER_ROAD if item["waytype"] == "road" else names.pier_rail(old="_old" in item["name"])
    return pier if pier in ways and pier != item["name"] else None


# ---- dat
def dat_objects(path):
    """dat の物ごとの {キー: 値}。--- だけでなく obj= の行でも分ける（区切りを忘れた dat で前の物が消えないように）"""
    out = []
    for block in check_lib.dat_blocks(path):
        out.append({})
        for k, v in block:
            k = k.strip().lower()
            if k == "obj" and "obj" in out[-1]:
                out.append({})
            out[-1][k] = v.strip()
    return out


def read_items(dat_dir):
    """dat の物の並び（名前順のファイル順）。提供用の dat は dat_files が除く"""
    items = []
    for path in check_lib.dat_files(dat_dir):
        for d in dat_objects(path):
            if "name" not in d or d.get("obj") == "vehicle" or check_lib.is_hidden_way(d):  # 車両は地図に置かない（#1513）。隠した道は敷けない（#1594）
                continue
            obj, wt = d.get("obj", ""), d.get("waytype", "")
            st = int(d.get("system_type") or 0)
            kind = obj
            if obj == "way" and st == 1 and wt != "air":
                kind = "elevated"
            if obj == "building" and d.get("type") == "cur":
                kind = "cur"
            items.append(dict(name=d["name"], obj=obj, waytype=wt, system_type=st, type=d.get("type", ""), own=d.get("own_waytype", ""),
                              kind=kind, file=os.path.basename(path), keys=d))
    return items


CACHE_SHEETS = 32  # 開いたまま持つシートの数。全部を持つと 2 版で約 19 GB になり、メモリ 16 GB の CI で落ちる（#1369）


def cells(dat_dir, d, cache):
    """dat の値が指す絵のセル（{キー: 画素}）。pak の大きさは check_lib の CELL"""
    from PIL import Image
    out = {}
    for k, v in d.items():
        m = check_lib.REF.match(v)
        if not m:
            continue
        path = os.path.join(dat_dir, m[1] + ".png")
        if path not in cache:
            while len(cache) >= CACHE_SHEETS:
                del cache[next(iter(cache))]  # 古い順に捨てる
            cache[path] = Image.open(path).convert("RGBA") if os.path.exists(path) else None
        im, s = cache[path], check_lib.CELL
        out[k] = None if im is None else im.crop((int(m[3]) * s, int(m[2]) * s, (int(m[3]) + 1) * s, (int(m[2]) + 1) * s)).tobytes()
    return out


def changes(items, dat_dir, old_dir):
    """{名前: 変わり方}。変わっていない物は入らない"""
    old = {i["name"]: i for i in read_items(old_dir)}
    cache, out = {}, {}
    for i in items:
        o = old.get(i["name"])
        if o is None:
            out[i["name"]] = CHANGE_NEW
        elif o["keys"] != i["keys"]:
            out[i["name"]] = CHANGE_DAT
        elif cells(dat_dir, i["keys"], cache) != cells(old_dir, o["keys"], cache):
            out[i["name"]] = CHANGE_PIC
    return out


def prev_src(tag):
    """前の版のタグの src/（work/old_dat/<版>/src。release_check.py の prepare と同じ場所）"""
    dest = os.path.join(HERE, "work", "old_dat", tag.removeprefix("ami-"))
    src = os.path.join(dest, "src")
    if os.path.isdir(src):
        return src
    top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=HERE, capture_output=True, check=True).stdout.decode("utf8").strip()
    addon = os.path.relpath(HERE, top).replace("\\", "/")
    r = subprocess.run(["git", "archive", f"refs/tags/{tag}:{addon}", "src"], cwd=top, capture_output=True)
    if r.returncode:
        sys.exit(f"[checkmap] git archive {tag} が失敗（タグが無ければ git fetch origin tag {tag}）: {r.stderr.decode('utf8', 'replace').strip()}")
    with tarfile.open(fileobj=io.BytesIO(r.stdout)) as t:
        t.extractall(dest, filter="data")
    return src


# ---- 割り付け
def spare_rows():
    """見本の間と下で、横一列がどの見本の矩形（catalog.py の REUSE・EXTENT）にもかからない段の原点の y（北から順）。
    段は看板の y-2 から y+CELL_H-3 まで。降雪側は温暖側と同じ配置なので、温暖側だけで見る"""
    spans = []
    for name, _nut, _x, y, _ in shelf.REUSE:
        for r in shelf._rects(shelf.EXTENT, name):
            dy, h = (r[1], r[3]) if len(r) == 4 else (0, r[1])
            spans.append((y + dy - MARGIN, y + dy + h + MARGIN))
    out, y = [], Y_END + 2
    while y + CELL_H - 2 <= MAP_END:
        if any(y - 2 < bottom and top < y + CELL_H - 2 for top, bottom in spans):
            y += 1
        else:
            out.append(y)
            y += CELL_H
    return out


def sections(items, changed):
    """[(番号, 見出し, 鍵, 新しい段で始めるか, [物])]。00 は足した物・変えた物（下の区画にも重ねて置く）"""
    out = []
    first = sorted((i for i in items if i["name"] in changed),
                   key=lambda i: ((CHANGE_NEW, CHANGE_DAT, CHANGE_PIC).index(changed[i["name"]]), i["name"]))
    if first:
        out.append(("今の版で足した物・変えた物", "changed", True, first))
    last_keys = {k for k, _ in LAST}
    known = [w for w, _ in GROUPS]
    rest = [i for i in items if i["kind"] not in last_keys]
    for wt, title in GROUPS + [(None, "その他")]:
        group = [i for i in rest if (i["waytype"] == wt if wt else i["waytype"] not in known)]
        kinds = [k for k, _ in KINDS]
        new_row = True
        for kind, label in KINDS + [(None, "その他")]:
            part = [i for i in group if (i["kind"] == kind if kind else i["kind"] not in kinds)]
            if part:
                out.append((f"{title} {label}", f"{wt or 'other'}:{kind or 'other'}", new_row, part))
                new_row = False
    for kind, title in LAST:
        part = [i for i in items if i["kind"] == kind]
        if part:
            out.append((title, kind, True, part))
    return [(f"{n:02d}" if first else f"{n + 1:02d}", *s) for n, s in enumerate(out)]


def row_ys():
    """1 枚の地図の、段の番号 → 原点の y"""
    ys = [Y0 + n * CELL_H for n in range((Y_END - Y0) // CELL_H)] + spare_rows()
    return ys[:int(os.environ.get("CHECKMAP_MAX_ROWS") or len(ys))]


def capacity():
    """1 枚の地図に入る升の数"""
    return PER_ROW * len(row_ys())


def layout(secs, compact=False):
    """1 枚の地図の [{section, title, key, no, x, y, header, item}]。x・y は温暖側の升の原点。
    区画ごとに段を改めると入らないときは、改めずに詰めて組み直す（compact。全部の物が変わった版。#1463）"""
    rows, col, row = [], 0, 0
    ys = row_ys()
    for no_sec, title, key, new_row, part in secs:
        if new_row and col and not compact:
            row, col = row + 1, 0
        for n, item in enumerate(part):
            if col >= PER_ROW:
                row, col = row + 1, 0
            if row >= len(ys):
                if not compact:
                    return layout(secs, True)
                raise ValueError(f"区画の段が {len(ys)} 段に収まらない")
            rows.append(dict(section=no_sec, title=title, key=key, no=f"{no_sec}-{n + 1:02d}", x=X0 + col * CELL_W, y=ys[row],
                             header=n == 0, item=item))
            col += 1
    return rows


def split_maps(secs):
    """地図ごとの行の並び。1 枚に入れば 1 枚。入らないときは区画の順のまま、区画の境で次の地図に分ける"""
    try:
        return [layout(secs)]
    except ValueError:
        pass
    groups = [[]]
    for sec in secs:
        try:
            layout(groups[-1] + [sec])
        except ValueError:
            try:
                layout([sec])
            except ValueError:
                raise ValueError(f"区画「{sec[1]}」の {len(sec[4])} 升が 1 枚の地図（{capacity()} 升）に入らない。"
                                 "区画を分けるか CELL_W・CELL_H を詰める")
            groups.append([])
        groups[-1].append(sec)
    return [layout(g) for g in groups]


def plan(items, changed):
    """全部の地図の行。map は 1 から始まる地図の番号"""
    rows = [dict(r, map=k) for k, part in enumerate(split_maps(sections(items, changed)), 1) for r in part]
    main = {r["item"]["name"]: r["no"] for r in rows if r["key"] != "changed"}
    for r in rows:
        r["main_no"] = main[r["item"]["name"]] if r["key"] == "changed" else ""  # 00 の行に本体の区画の番号を添える
    return rows


def map_count(rows):
    return max(r["map"] for r in rows)


def usage(rows):
    """地図ごとの使った升・上限・残り"""
    cap, maps = capacity(), map_count(rows)
    used = [sum(r["map"] == k for r in rows) for k in range(1, maps + 1)]
    return "・".join((f"地図 {k}: " if maps > 1 else "") + f"升 {n} / 上限 {cap}（残り {cap - n}）" for k, n in enumerate(used, 1))


# ---- ゲーム
def nut_code(rows, ja, dx, ways):
    """beta_check.nut の ITEMS・UNDERGROUND・CARRIER_OF・PIER_OF・LABELS を差し替えた squirrel"""
    q = lambda s: json.dumps(s, ensure_ascii=False)
    lines, carriers, piers, labels = [], {}, {}, []
    for r in rows:
        i = r["item"]
        x, y = r["x"] + dx, r["y"]
        lines.append(f"[{q(i['name'])},{q(i['obj'])},{q(i['waytype'])},{i['system_type']},{q(i['type'])},{q(i['own'])},{x},{y}]")
        c, p = carrier_of(i, ways), pier_of(i, ways)
        if c:
            carriers[i["name"]] = c
        if p:
            piers[i["name"]] = p
        no = r["no"] + (f"（{r['main_no']}）" if r["main_no"] else "")
        labels.append(f"[{x},{y - 1},{q(no + ' ' + ja.get(i['name'], i['name']))}]")
        if r["header"]:
            labels.append(f"[{x},{y - 2},{q('== ' + r['section'] + ' ' + r['title'] + ' ==')}]")
    table = lambda d: "{" + ", ".join(f"[{q(k)}] = {q(v)}" for k, v in d.items()) + "}"
    under = {w: t for w, t in names.TUNNEL_ONLY_WAYS.items()}
    repl = {"ITEMS": "[" + ",\n".join(lines) + "]", "UNDERGROUND": table(under), "CARRIER_OF": table(carriers), "PIER_OF": table(piers),
            "LABELS": "[" + ",\n".join(labels) + "]", "SHAPED": "true"}
    with open(os.path.join(INGAME, "beta_check.nut"), encoding="utf8") as f:
        src = f.read()
    for k, v in repl.items():
        src, n = re.subn(rf"^local {k} = .*$", lambda _: f"local {k} = {v};", src, count=1, flags=re.M)
        if n != 1:
            raise ValueError(f"beta_check.nut に local {k} の行が無い")
    return shelf.compact(src)


def parse_result(out):
    """run_squirrel の返り値から ({名前または看板の文字: 理由}, {名前: 欠けた形})。返りが読めなければ例外"""
    body = json.loads(out).get("result")
    if not isinstance(body, str) or not body.startswith(("ok ", "ng ")):
        raise ValueError(f"ゲームの返事を読めない: {out[:600]}")
    ng, shape = {}, {}
    for line in body.splitlines()[1:]:
        s = re.match(r"^SHAPE (\S+): ([^|]*)\|(.*)$", line)
        if s:
            shape[s[1]] = (s[2], s[3])
            continue
        m = re.match(r"^NG (.*) \(([^()]*)\): (.*)$", line)
        if not m:
            raise ValueError(f"NG の行を読めない: {line}")
        ng.setdefault(m[1], m[3])
    return ng, shape


def missing_crossings(items, log):
    """ログに登録の無い踏切。踏切はどれが選ばれたかを script から読めず、pak128 の踏切でも敷けてしまうので、本体の登録の行で見る（beta_check.sh と同じ）"""
    with open(log, encoding="utf8", errors="replace") as f:
        text = f.read()
    if "register_desc()" not in text:
        raise ValueError(f"ログに踏切の登録の行が無い（-debug 3 で起動する）: {log}")
    got = set(re.findall(r"register_desc\(\):.(\w+)\s*$", text, flags=re.M))
    return [i["name"] for i in items if i["kind"] == "crossing" and i["name"] not in got]


# ---- 一覧
def write_lists(out, rows, ja, changed, ng, conditions, shapes):
    """index.tsv・index.md・missing.tsv。ng は {(side, 名前): 理由}。返り値は置けなかった物の数"""
    os.makedirs(out, exist_ok=True)
    bad = {}
    for (side, name), why in ng.items():
        bad.setdefault(name, []).append(f"{side}: {why}" if side else why)

    def put(fname, lines):
        with open(os.path.join(out, fname), "w", encoding="utf8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")

    def shape_of(i):
        """(欠けた形, 理由)。地下の way はトンネルの中の直線にしか敷かない"""
        if i["name"] in names.TUNNEL_ONLY_WAYS:
            return "直線だけ", "地下の way（トンネルの中に敷く）"
        if i["kind"] not in SHAPED_KINDS:
            return "", ""
        return shapes.get(i["name"], ("直線・斜め・坂", ""))

    maps = map_count(rows)  # 1 枚のときは、地図の列を足さない（前の版の一覧と同じ形）
    head = "section\tno\tmain_no\tname\tname_ja\tx\ty\tsnow_x\tshape\tshape_reason\tchange\tstatus" + ("\tmap" if maps > 1 else "")
    put("index.tsv", [head] + ["\t".join(str(v) for v in (
        r["title"], r["no"], r["main_no"], r["item"]["name"], ja.get(r["item"]["name"], ""), r["x"], r["y"], r["x"] + SNOW_DX,
        *shape_of(r["item"]), changed.get(r["item"]["name"], ""), "ng" if r["item"]["name"] in bad else "ok",
        *([r["map"]] if maps > 1 else []))) for r in rows])
    kinds = {r["item"]["name"]: r["item"]["kind"] for r in rows}
    kinds.update({n: "見本" for n in bad if n.startswith("見本 ")})
    put("missing.tsv", ["name\tname_ja\tkind\treason"] + [
        f"{n}\t{ja.get(n, '')}\t{kinds.get(n, 'label')}\t{' / '.join(why)}" for n, why in sorted(bad.items())])
    md = ["# 検証マップ", "", "## 開くのに要るもの", ""] + [f"- {c}" for c in conditions]
    col = lambda v: f" {v} |" if maps > 1 else ""
    md += ["", "## 区画（温暖側の座標。降雪側は x+%d）" % SNOW_DX, "", "| 区画 | 見出し | 物の数 | 始まり (x, y) |" + col("地図"),
           "|---|---|---|---|" + ("---|" if maps > 1 else "")]
    for r in rows:
        if r["header"]:
            count = sum(1 for s in rows if s["section"] == r["section"])
            md.append(f"| {r['section']} | {r['title']} | {count} | ({r['x']}, {r['y']}) |" + col(r["map"]))
    md.append(f"| - | 組み合わせ・風景（見本） | {len(shelf.REUSE)} 区画 | y={shelf.REUSE[0][3]}〜 |" + col(1))
    for name, _nut, x, y, _ in shelf.REUSE:
        md.append(f"| - | {name} | | ({x}, {y}) |" + col(1))
    md += ["", f"## 置けなかった物: {len(bad)}", ""] + [f"- {n}（{ja.get(n, '')}）: {' / '.join(w)}" for n, w in sorted(bad.items())]
    put("index.md", md)
    return len(bad)


def self_test():
    errors = []

    def item(name, obj="way", waytype="track", st=0, typ=""):
        kind = "elevated" if obj == "way" and st == 1 and waytype != "air" else ("cur" if typ == "cur" else obj)
        return dict(name=name, obj=obj, waytype=waytype, system_type=st, type=typ, own="", kind=kind, keys={})

    items = [item("a"), item("e", st=1), item("w", "way-object"), item("z", waytype="space"), item("x", "crossing", ""),
             item("new_kind", "factory")]
    rows = plan(items, {"w": CHANGE_NEW})
    got = [r["item"]["name"] for r in rows]
    if sorted(got) != sorted([i["name"] for i in items] + ["w"]):
        errors.append(f"全部の物が置かれない（知らない waytype・obj も置く）: {got}")
    if rows[0]["item"]["name"] != "w" or rows[0]["section"] != "00":
        errors.append("変えた物が先頭の区画に無い")
    if len({(r["x"], r["y"]) for r in rows}) != len(rows):
        errors.append("升が重なる")
    if plan(items, {})[0]["section"] != "01":
        errors.append("変えた物が無いときの番号が 01 でない")
    try:
        plan([item(f"i{n}") for n in range(capacity() + 1)], {})
        errors.append("1 つの区画が 1 枚に入らない数でも止まらない")
    except ValueError:
        pass
    errors += self_test_overflow()
    errors += self_test_split()
    errors += self_test_run()
    ng = parse_result(json.dumps({"result": "ng 2 items\nNG a (way): desc missing\nSHAPE b: 直線だけ|build_way 4: x\n"}))
    if ng != ({"a": "desc missing"}, {"b": ("直線だけ", "build_way 4: x")}):
        errors.append(f"NG の読みが違う: {ng}")
    for bad_out in ('{"error": "x"}', json.dumps({"result": "Call function failed"})):
        try:
            parse_result(bad_out)
            errors.append(f"読めない返事で止まらない: {bad_out}")
        except ValueError:
            pass
    code = nut_code(plan([item("ami_wall_rail_center", "way-object")], {}), {}, SNOW_DX, {"ami_rail_ballast_base_center"})
    if 'CARRIER_OF = {["ami_wall_rail_center"] = "ami_rail_ballast_base_center"}' not in code or f"{X0 + SNOW_DX},{Y0}]" not in code:
        errors.append("squirrel の差し替えが違う")
    if 'local SHAPED = true;' not in code:
        errors.append("斜めと坂の形が有効になっていない")
    ways = {"ami_rail_ballast_old_base_back", "ami_road_expressway_lane_front", "ami_pier_road", "ami_road_general_elev"}
    for name, want in (("ami_wall_rail_old_back", "ami_rail_ballast_old_base_back"), ("ami_wall_road_lane_front", "ami_road_expressway_lane_front")):
        if carrier_of(item(name, "way-object"), ways) != want:
            errors.append(f"{name} の載せ先が違う: {carrier_of(item(name, 'way-object'), ways)}")
    if pier_of(item("ami_road_general_elev", waytype="road", st=1), ways) != "ami_pier_road":
        errors.append("高架に橋脚が付かない")
    errors += self_test_dat()
    with tempfile.TemporaryDirectory() as d:
        if rows[0]["main_no"] != next(r["no"] for r in rows[1:] if r["item"]["name"] == "w"):
            errors.append("00 の行の本体の番号が違う")
        if write_lists(d, rows, {}, {}, {("温暖", "a"): "desc missing"}, ["c"], {"e": ("直線だけ", "理由")}) != 1:
            errors.append("置けなかった物の数が違う")
        with open(os.path.join(d, "missing.tsv"), encoding="utf8") as f:
            if "a\t\tway\t温暖: desc missing" not in f.read():
                errors.append("missing.tsv の行が違う")
        with open(os.path.join(d, "index.tsv"), encoding="utf8") as f:
            if "\te\t\t" not in (text := f.read()) or "直線だけ" not in text:
                errors.append("index.tsv に欠けた形が無い")
    if errors:
        sys.exit("[checkmap] self-test 失敗: " + " / ".join(errors))
    print("[checkmap] self-test ok")


def self_test_overflow():
    """src の dat の全部の物が変わった版でも入る。空き段は地図に収まり、見本にかからない（#1417）。
    定数を変えた退行も拾うよう、地図の端 1024・段の範囲 y-2〜y+5・すき間 4 は数値で書く"""
    items = read_items(os.path.join(HERE, "src"))
    errors = []
    try:
        for label, src in (("今の数", items), ("100 物増やした数", more_items(items, 100))):
            rows = plan(src, {i["name"]: CHANGE_NEW for i in src})
            errors += check_maps(src, rows, label)
            report(f"全部の物が変わった版（{label} {len(src)} 物）", rows)
        rows = plan(items, {i["name"]: CHANGE_NEW for i in items})
    except ValueError as e:
        return [f"全部の物が変わった版が入らない: {e}"]
    spare = spare_rows()
    if any(y - 2 < 204 or y + 5 > 1024 for y in spare) or any(b - a < 7 for a, b in zip(spare, spare[1:])):
        errors.append(f"空き段が地図の外に出る・重なる: {spare}")
    for name, _nut, _x, y, _ in shelf.REUSE:
        for r in shelf._rects(shelf.EXTENT, name):
            dy, h = (r[1], r[3]) if len(r) == 4 else (0, r[1])
            if any(s - 2 < y + dy + h + 4 and y + dy - 4 < s + 5 for s in spare):
                errors.append(f"空き段が見本 {name} にかかる")
                break
    many = [dict(rows[0]["item"], name=f"i{n}") for n in range(PER_ROW * 30)]  # 上の区画の 28 段を超える数
    got = [r["y"] for r in plan(many, {})]
    if got != sorted(got) or sorted(set(got))[-2:] != spare[:2]:
        errors.append("溢れた段が空き段へ北から順に入らない")
    return errors


def more_items(items, n):
    """区画の割合を保ったまま n 物を増やした並び（自己テスト用）"""
    return items + [dict(items[k * len(items) // n], name=f"more{k}") for k in range(n)]


def check_maps(items, rows, label):
    """全部の物が 00 と本体の区画に 1 つずつ置かれ、区画が地図をまたがず、升が地図の中で重ならない"""
    errors = []
    names_ = sorted(i["name"] for i in items)
    for key in (True, False):
        if sorted(r["item"]["name"] for r in rows if (r["key"] == "changed") == key) != names_:
            errors.append(f"{label}: 置かれない物・重なる物がある")
    if len({(r["map"], r["x"], r["y"]) for r in rows}) != len(rows):
        errors.append(f"{label}: 升が重なる")
    if len({(r["section"], r["map"]) for r in rows}) != len({r["section"] for r in rows}):
        errors.append(f"{label}: 区画が 2 枚の地図にまたがる")
    if any(sum(r["map"] == k for r in rows) > capacity() for k in range(1, map_count(rows) + 1)):
        errors.append(f"{label}: 1 枚の上限を超える")
    return errors


def self_test_split():
    """1 枚に入らない数は区画の境で分かれ、1 枚に入る数は分けない"""
    errors = []
    half = capacity() // 2 + 1
    items = [dict(name=f"{w}{n}", obj="way", waytype=w, system_type=0, type="", own="", kind="way", keys={})
             for w in ("track", "road") for n in range(half)]
    rows = plan(items, {})
    if [sorted({r["item"]["waytype"] for r in rows if r["map"] == k}) for k in range(1, map_count(rows) + 1)] != [["track"], ["road"]]:
        errors.append("区画の境で 2 枚に分かれない")
    if map_count(plan(items[:capacity()], {})) != 1:
        errors.append("ちょうど 1 枚に入る数で分かれる")
    changed = plan(items[:half], {i["name"]: CHANGE_NEW for i in items[:half]})
    if map_count(changed) != 2 or any(r["main_no"] == "" for r in changed if r["key"] == "changed"):
        errors.append("地図をまたぐ 00 の区画に、本体の区画の番号が無い")
    with tempfile.TemporaryDirectory() as d:
        write_lists(d, rows, {}, {}, {}, [], {})
        with open(os.path.join(d, "index.tsv"), encoding="utf8") as f:
            lines = f.read().splitlines()
        if not lines[0].endswith("\tmap") or not lines[-1].endswith("\t2"):
            errors.append("分けたときの index.tsv に地図の番号が無い")
        write_lists(d, plan(items[:1], {}), {}, {}, {}, [], {})
        with open(os.path.join(d, "index.tsv"), encoding="utf8") as f:
            if not f.readline().endswith("\tstatus\n"):
                errors.append("1 枚のときの index.tsv の列が変わった")
    return errors


def self_test_run():
    """ゲームの代わりを差し込んで main を 2 枚の地図で通す。見本は 1 枚目だけ、置けなかった物は 2 枚の合計"""
    laid, samples, found = [], [], {}

    def run_squirrel(_client, _port, code, _timeout):
        if code == "sample":
            samples.append(code)
            return "ok"
        laid.append([r["item"]["name"] for r in code])
        found.setdefault((len(laid) - 1) // 2, code[0]["item"]["name"])  # 地図ごとに 1 物を置けなかったことにする
        return json.dumps({"result": f"ng 1\nNG {code[0]['item']['name']} (way): x\n"})

    fakes = dict(load_client=lambda: None, run_squirrel=run_squirrel, reuse_code=lambda *_: "sample", reuse_ok=lambda _: True)
    saved = {k: getattr(shelf, k) for k in fakes}
    real = {k: globals()[k] for k in ("nut_code", "missing_crossings")}
    env = os.environ.get("CHECKMAP_MAX_ROWS")
    errors = []
    try:
        for k, v in fakes.items():
            setattr(shelf, k, v)
        globals().update(nut_code=lambda rows, *_: rows, missing_crossings=lambda *_: [])
        os.environ["CHECKMAP_MAX_ROWS"] = "10"
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            run = lambda k: main(["--port", "1", "--log", "x", "--out", d, "--map", str(k)])
            if run(1) != 0 or os.path.exists(os.path.join(d, "index.tsv")):
                errors.append("途中の地図で一覧を書く・失敗にする")
            first = len(samples)
            if run(2) != 1:
                errors.append("前の地図で置けなかった物があるのに終了コードが 0")
            with open(os.path.join(d, "missing.tsv"), encoding="utf8") as f:
                missing = f.read()
            names_ = [i["name"] for i in read_items(os.path.join(HERE, "src"))]
        if first != 2 * len(shelf.REUSE) or len(samples) != first:
            errors.append("見本を 1 枚目だけに敷いていない")
        if len(laid) != 4 or sorted(laid[0] + laid[2]) != sorted(names_):
            errors.append("地図ごとの升を敷いていない")
        if len(set(found.values())) != 2 or any(f"\n{n}\t" not in missing for n in found.values()):
            errors.append("置けなかった物が 2 枚の合計でない")
    finally:
        for k, v in saved.items():
            setattr(shelf, k, v)
        globals().update(real)
        os.environ.pop("CHECKMAP_MAX_ROWS", None)
        if env is not None:
            os.environ["CHECKMAP_MAX_ROWS"] = env
    return errors


def report(label, rows):
    """使った升・上限・残り。残りが少ないときは注意（終了コードは変えない）"""
    print(f"[checkmap] {label}: 地図 {map_count(rows)} 枚。{usage(rows)}")
    cap = capacity()
    biggest = max(sum(s["section"] == r["section"] for s in rows) for r in rows if r["header"])
    if map_count(rows) == 1 and cap - len(rows) < FEW_CELLS:
        print(f"[checkmap] !!! 注意: 残り {cap - len(rows)} 升（新しい物は約 {(cap - len(rows)) // 2} 個）で、検証マップが 2 枚に分かれる")
    if cap - biggest < FEW_CELLS:
        print(f"[checkmap] !!! 注意: 一番大きい区画が {biggest} 升。1 枚の上限 {cap} 升を超えると作れない")


def self_test_dat():
    """read_items の分類と changes（dat と絵のセル・アルファ）、踏切の登録の読み"""
    from PIL import Image
    errors = []
    with tempfile.TemporaryDirectory() as d:
        old, new = os.path.join(d, "old"), os.path.join(d, "new")
        dats = {"a": "obj=way\nname=a\nsystem_type=1\nwaytype=track\nimage[ns]=p.0.1\n",
                "b": "obj=way\nname=b\nwaytype=air\nsystem_type=1\nimage[ns]=p.0.0\nobj=building\nname=c\ntype=cur\n",
                "e": "obj=way\nname=e\nwaytype=road\n"}
        cell = check_lib.CELL
        for folder, alpha in ((old, 255), (new, 128)):
            os.mkdir(folder)
            for name, text in dats.items():
                if folder == old and name == "e":
                    text = text.replace("waytype=road", "waytype=track")
                with open(os.path.join(folder, f"{name}.dat"), "w", encoding="utf8") as f:
                    f.write(text)
            im = Image.new("RGBA", (cell * 2, cell), (1, 2, 3, 255))
            im.paste((1, 2, 3, alpha), (cell, 0, cell * 2, cell))  # 0.1 のセル（a が指す）だけ濃さが違う
            im.save(os.path.join(folder, "p.png"))
        items = read_items(new)
        kinds = {i["name"]: i["kind"] for i in items}
        if kinds != {"a": "elevated", "b": "way", "c": "cur", "e": "way"}:
            errors.append(f"dat の分類が違う: {kinds}")
        os.remove(os.path.join(old, "b.dat"))
        got = changes(items, new, old)
        if got != {"a": CHANGE_PIC, "b": CHANGE_NEW, "c": CHANGE_NEW, "e": CHANGE_DAT}:
            errors.append(f"前の版との違いが違う: {got}")
        log = os.path.join(d, "simu.log")
        with open(log, "w", encoding="utf8") as f:
            f.write("Message: crossing_logic_t::register_desc():\tami_crossing_a_b\n")
        crossings = [dict(name=n, kind="crossing") for n in ("ami_crossing_a_b", "ami_crossing_a_c")]
        if missing_crossings(crossings, log) != ["ami_crossing_a_c"]:
            errors.append(f"登録の無い踏切が分からない: {missing_crossings(crossings, log)}")
    return errors


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--plan", action="store_true", help="ゲーム無しで一覧だけを書く")
    ap.add_argument("--port", type=int)
    ap.add_argument("--out", help="一覧の出力先")
    ap.add_argument("--prev", help="比べる前の版のタグ（例 ami-v1.10）。無ければ 00 の区画は作らない")
    ap.add_argument("--dat-dir", default=os.path.join(HERE, "src"))
    ap.add_argument("--log", help="ゲームの simu.log（-debug 3。踏切が pak にあるかを見る）。敷くときに要る")
    ap.add_argument("--map", type=int, help="敷く地図の番号（1 から）。2 枚以上に分かれる版では要る。地図の数は <out>/maps.txt に書く")
    ap.add_argument("--save-name", help="保存データの名前（index.md に 2 枚目以降の名前を書く）")
    ap.add_argument("--condition", action="append", default=[], help="index.md の「開くのに要るもの」の行")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    if not a.out or (not a.plan and (a.port is None or not a.log)):
        ap.error("--out と、--plan か --port と --log が要る")
    import lineup
    ja = lineup.ja_names()
    dat_dir = os.path.abspath(a.dat_dir)
    items = read_items(dat_dir)
    if not items:
        sys.exit(f"[checkmap] 置く物が 0 件: {dat_dir}")
    changed = changes(items, dat_dir, prev_src(a.prev)) if a.prev else {}
    rows = plan(items, changed)
    maps, k = map_count(rows), a.map or 1
    ways = {i["name"] for i in items if i["obj"] == "way"}
    ng, shapes = {}, {}
    if not a.plan:
        if maps > 1 and a.map is None:
            sys.exit(f"[checkmap] 地図が {maps} 枚に分かれる版。--map で 1 枚ずつ敷く（ingame/checkmap.sh）")
        if not 1 <= k <= maps:
            sys.exit(f"[checkmap] --map {k} は無い（地図は {maps} 枚）")
        os.makedirs(a.out, exist_ok=True)
        if a.map:
            with open(os.path.join(a.out, "maps.txt"), "w", encoding="utf8", newline="\n") as f:
                f.write(f"{maps}\n")
        state = lambda n: os.path.join(a.out, f"laid_{n}.json")
        for n in range(1, k):  # 前の地図で置けなかった物と欠けた形を足す
            with open(state(n), encoding="utf8") as f:
                before = json.load(f)
            ng.update({(side, name): why for side, name, why in before["ng"]})
            shapes.update(before["shapes"])
        part = [r for r in rows if r["map"] == k]
        for name in missing_crossings(items, a.log):
            ng[("", name)] = "踏切がログに登録されていない（pak に無い）"
        client = shelf.load_client()
        for side, dx in (("温暖", 0), ("降雪", SNOW_DX)):
            out = shelf.run_squirrel(client, a.port, nut_code(part, ja, dx, ways), 900)
            found, short = parse_result(out)
            shapes.update(short)
            for name, why in found.items():
                ng[(side, name)] = why
            print(f"[checkmap] {side}側: {len(part)} 升を敷いた（地図 {k} / {maps}）", flush=True)
            for name, nut, x, y, repl in shelf.REUSE if k == 1 else []:
                out = shelf.run_squirrel(client, a.port, shelf.reuse_code(nut, x, y, side == "降雪", repl), 600)
                if not shelf.reuse_ok(out):
                    ng[(side, f"見本 {name}")] = out[:300].replace("\t", " ").replace("\n", " ")
        if k < maps:
            with open(state(k), "w", encoding="utf8", newline="\n") as f:
                json.dump({"ng": [[*key, why] for key, why in ng.items()], "shapes": shapes}, f, ensure_ascii=False)
            return 0
    conditions = list(a.condition)
    if maps > 1:
        others = "・".join(f"{a.save_name or '<名前>'}_map{n}.sve" for n in range(2, maps + 1))
        conditions.append(f"地図は {maps} 枚に分かれている。2 枚目以降は {others}（見本の区画は 1 枚目だけ）")
    bad = write_lists(a.out, rows, ja, changed, ng, conditions, shapes)
    report("今の版", rows)
    count = {k: sum(1 for v in changed.values() if v == k) for k in (CHANGE_NEW, CHANGE_DAT, CHANGE_PIC)}
    if shapes:
        print(f"[checkmap] 坂・斜めに敷けず形が欠けた物 {len(shapes)}（理由は index.tsv の shape_reason）")
    print(f"[checkmap] 物 {len(items)}（{', '.join(f'{k} {v}' for k, v in count.items())}）・置けなかった物 {bad}。一覧: {a.out}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
