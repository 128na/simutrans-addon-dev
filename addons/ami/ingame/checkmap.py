"""検証マップ（すべての物を見て回る保存データ。#1349）を、dat から自動で組んで動いているゲームに敷き、一覧を書く。起動と保存は checkmap.sh。

    python -X utf8 ingame/checkmap.py --port 47300 --out work/checkmap/v1.10 --prev ami-v1.9.1
    python -X utf8 ingame/checkmap.py --plan --out work/checkmap/plan [--prev ami-v1.9.1]     … ゲーム無しで一覧だけ
    python -X utf8 ingame/checkmap.py --self-test

置く物は dat（--dat-dir。既定 src）から拾い、種類ごとの標準の敷き方（beta_check.nut の check_*）で 1 升に 1 つ置く。棚は手で書かない。
区画は、00 今の版で足した物・変えた物（--prev のタグの dat と参照する絵のセルを比べる）→ waytype ごと → 踏切 → 名所の建物。
組み合わせと風景は catalog.py の REUSE の見本をそのまま流す。敷けなかった物は missing.tsv に名前と理由を書き、1 つでもあれば終了コード 1。
pak256 などの別の pakset でも使えるよう、区画の割り付けの表（GROUPS・KINDS）とアドオンに固有の対（carrier_of・pier_of）はこのファイルの上の方にまとめる。
"""
import argparse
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
    ("maglev_track", "リニア"), ("water", "運河・歩道"), ("air", "空港"),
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
CELL_W, CELL_H = 13, 7  # 1 升（way は y〜y+3 に斜めと坂を入れる。看板は y-1、区画の見出しは y-2）
PER_ROW = (shelf.TEMPERATE_END - X0) // CELL_W
Y_END = 204  # 自動の区画はここまで（下は catalog.py の REUSE の見本。y=206〜）


def carrier_of(item, ways):
    """壁の版（back・center・front）は、名前で対になる基盤の版に載せる。対が無ければ beta_check.nut の運び手のまま"""
    m = re.match(r"ami_wall_(rail|road)_(back|center|front)", item["name"])
    if not m:
        return None
    base = {"rail": f"ami_rail_ballast_base_{m[2]}", "road": f"ami_road_expressway_base_{m[2]}"}[m[1]]
    if "_old" in item["name"]:
        base += "_old"
    return base if base in ways else None


def pier_of(item, ways):
    """高架の way の真下に敷く橋脚。無ければ敷かない"""
    if item["kind"] != "elevated" or item["waytype"] not in ("track", "road"):
        return None
    pier = names.PIER_ROAD if item["waytype"] == "road" else names.pier_rail(old="_old" in item["name"])
    return pier if pier in ways and pier != item["name"] else None


# ---- dat
def read_items(dat_dir):
    """dat の物の並び（名前順のファイル順）。提供用の dat は dat_files が除く"""
    items = []
    for path in check_lib.dat_files(dat_dir):
        for block in check_lib.dat_blocks(path):
            d = {k.strip().lower(): v.strip() for k, v in block}
            if "name" not in d:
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
            cache[path] = Image.open(path).convert("RGB") if os.path.exists(path) else None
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


def layout(secs):
    """[{section, title, key, no, x, y, header, item}]。x・y は温暖側の升の原点"""
    rows, col, row = [], 0, 0
    for no_sec, title, key, new_row, part in secs:
        if new_row and col:
            row, col = row + 1, 0
        for n, item in enumerate(part):
            if col >= PER_ROW:
                row, col = row + 1, 0
            rows.append(dict(section=no_sec, title=title, key=key, no=f"{no_sec}-{n + 1:02d}", x=X0 + col * CELL_W, y=Y0 + row * CELL_H,
                             header=n == 0, item=item))
            col += 1
    main = {r["item"]["name"]: r["no"] for r in rows if r["key"] != "changed"}
    for r in rows:
        r["main_no"] = main[r["item"]["name"]] if r["key"] == "changed" else ""  # 00 の行に本体の区画の番号を添える
    bottom = Y0 + (row + 1) * CELL_H
    if bottom > Y_END:
        raise ValueError(f"自動の区画が y={bottom} まで伸びて、見本の区画（y={Y_END}〜）にかかる。CELL_W・CELL_H を詰めるか地図を分ける")
    return rows


def plan(items, changed):
    return layout(sections(items, changed))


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
    under = {w: t for w, t in names.UNDERGROUND_WAYS.items()}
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
        s = re.match(r"^SHAPE (\S+): (.*)$", line)
        if s:
            shape[s[1]] = s[2]
            continue
        m = re.match(r"^NG (.*) \(([^()]*)\): (.*)$", line)
        if not m:
            raise ValueError(f"NG の行を読めない: {line}")
        ng.setdefault(m[1], m[3])
    return ng, shape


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
        if i["kind"] not in SHAPED_KINDS:
            return ""
        return shapes.get(i["name"], "直線・斜め・坂")

    head = "section\tno\tmain_no\tname\tname_ja\tx\ty\tsnow_x\tshape\tchange\tstatus"
    put("index.tsv", [head] + ["\t".join(str(v) for v in (
        r["title"], r["no"], r["main_no"], r["item"]["name"], ja.get(r["item"]["name"], ""), r["x"], r["y"], r["x"] + SNOW_DX,
        shape_of(r["item"]), changed.get(r["item"]["name"], ""), "ng" if r["item"]["name"] in bad else "ok")) for r in rows])
    kinds = {r["item"]["name"]: r["item"]["kind"] for r in rows}
    put("missing.tsv", ["name\tname_ja\tkind\treason"] + [
        f"{n}\t{ja.get(n, '')}\t{kinds.get(n, 'label')}\t{' / '.join(why)}" for n, why in sorted(bad.items())])
    md = ["# 検証マップ", "", "## 開くのに要るもの", ""] + [f"- {c}" for c in conditions]
    md += ["", "## 区画（温暖側の座標。降雪側は x+%d）" % SNOW_DX, "", "| 区画 | 見出し | 物の数 | 始まり (x, y) |", "|---|---|---|---|"]
    for r in rows:
        if r["header"]:
            count = sum(1 for s in rows if s["section"] == r["section"])
            md.append(f"| {r['section']} | {r['title']} | {count} | ({r['x']}, {r['y']}) |")
    md.append(f"| - | 組み合わせ・風景（見本） | {len(shelf.REUSE)} 区画 | y={shelf.REUSE[0][3]}〜 |")
    for name, _nut, x, y, _ in shelf.REUSE:
        md.append(f"| - | {name} | | ({x}, {y}) |")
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
        plan([item(f"i{n}") for n in range(PER_ROW * 40)], {})
        errors.append("区画が見本にかかっても止まらない")
    except ValueError:
        pass
    ng = parse_result(json.dumps({"result": "ng 2 items\nNG a (way): desc missing\nSHAPE b: 直線だけ\n"}))
    if ng != ({"a": "desc missing"}, {"b": "直線だけ"}):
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
    with tempfile.TemporaryDirectory() as d:
        if rows[0]["main_no"] != next(r["no"] for r in rows[1:] if r["item"]["name"] == "w"):
            errors.append("00 の行の本体の番号が違う")
        if write_lists(d, rows, {}, {}, {("温暖", "a"): "desc missing"}, ["c"], {"e": "直線だけ"}) != 1:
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


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--plan", action="store_true", help="ゲーム無しで一覧だけを書く")
    ap.add_argument("--port", type=int)
    ap.add_argument("--out", help="一覧の出力先")
    ap.add_argument("--prev", help="比べる前の版のタグ（例 ami-v1.9.1）。無ければ 00 の区画は作らない")
    ap.add_argument("--dat-dir", default=os.path.join(HERE, "src"))
    ap.add_argument("--condition", action="append", default=[], help="index.md の「開くのに要るもの」の行")
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return 0
    if not a.out or (not a.plan and a.port is None):
        ap.error("--out と、--plan か --port が要る")
    import lineup
    ja = lineup.ja_names()
    dat_dir = os.path.abspath(a.dat_dir)
    items = read_items(dat_dir)
    if not items:
        sys.exit(f"[checkmap] 置く物が 0 件: {dat_dir}")
    changed = changes(items, dat_dir, prev_src(a.prev)) if a.prev else {}
    rows = plan(items, changed)
    ways = {i["name"] for i in items if i["obj"] == "way"}
    ng, shapes = {}, {}
    if not a.plan:
        client = shelf.load_client()
        for side, dx in (("温暖", 0), ("降雪", SNOW_DX)):
            out = shelf.run_squirrel(client, a.port, nut_code(rows, ja, dx, ways), 900)
            found, short = parse_result(out)
            shapes.update(short)
            for name, why in found.items():
                ng[(side, name)] = why
            print(f"[checkmap] {side}側: {len(rows)} 升を敷いた", flush=True)
            for name, nut, x, y, repl in shelf.REUSE:
                out = shelf.run_squirrel(client, a.port, shelf.reuse_code(nut, x, y, side == "降雪", repl), 600)
                if not shelf.reuse_ok(out):
                    ng[(side, f"見本 {name}")] = out[:300].replace("\t", " ").replace("\n", " ")
    bad = write_lists(a.out, rows, ja, changed, ng, a.condition, shapes)
    count = {k: sum(1 for v in changed.values() if v == k) for k in (CHANGE_NEW, CHANGE_DAT, CHANGE_PIC)}
    print(f"[checkmap] 物 {len(items)}（{', '.join(f'{k} {v}' for k, v in count.items())}）・置けなかった物 {bad}。一覧: {a.out}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
