"""検証マップ（すべての物を見て回る保存データ。#1349・#1600）を、dat から自動で組んで動いているゲームに敷き、一覧を書く。起動と保存は checkmap.sh。

    python -X utf8 ingame/checkmap.py --port 47300 --out work/checkmap/v1.11 --prev ami-v1.10
    python -X utf8 ingame/checkmap.py --plan --out work/checkmap/plan [--prev ami-v1.10]     … ゲーム無しで一覧だけ
    python -X utf8 ingame/checkmap.py --self-test

置く物は dat（--dat-dir。既定 src）から拾い、dat のキーと種類から 1 升の図を決める（図は checkmap_figures.py、敷くのは checkmap_lay.nut）。棚は手で書かない。
アイコンの無い物（前の版のために隠して残す物。踏切と名所の建物はもともと持たないので除く）は置かない。
区画は、00 今の版で足した物・変えた物（--prev のタグの dat と参照する絵のセルを比べる）→ 公開の一覧のページと同じ順（pak → 種類 → 名前）。
奥・中・手前の版がある物は、区画の最後に組み合わせの升を足す。組み合わせと風景は catalog.py の REUSE の見本をそのまま流す。
敷けなかった物は missing.tsv に名前と理由を書き、1 つでもあれば終了コード 1。向きや形の一部だけが出ない物は、index.md の「出ていない形」に理由つきで残す。
1 枚の地図に入らないときは、区画の境で 2 枚目以降の地図に分ける（#1573。見本は 1 枚目だけ）。敷くのは 1 回の起動で 1 枚（--map。checkmap.sh が
起動し直す）で、最後の 1 枚の後に全部の地図をまとめた一覧を書く。CHECKMAP_MAX_ROWS（段の数）を指定すると 1 枚を狭めて、分ける形を試せる。
アドオンに固有の表（運び手・橋脚・pak の見出し）はこのファイル、図の形は checkmap_figures.py（pakset に固有の名前を持たない）にある。
"""
import argparse
import contextlib
import functools
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import zlib

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # アドオンのディレクトリ
INGAME = os.path.join(HERE, "ingame")
sys.path.append(os.path.join(HERE, "blender"))
sys.path.append(os.path.join(HERE, "pack"))
sys.path.append(os.path.join(HERE, "checks"))
import check_lib  # noqa: E402


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


shelf = _load("ami_ingame_catalog", os.path.join(INGAME, "catalog.py"))  # REUSE の見本・MCP の呼び出し
figures = _load("ami_checkmap_figures", os.path.join(INGAME, "checkmap_figures.py"))
names = shelf.names
PATHS = list(sys.path)
sys.path.insert(0, os.path.join(HERE, "blender"))  # この下の lineup が読む catalog は ingame でなく blender の物
import lineup  # noqa: E402
import build  # noqa: E402
import check_beta  # noqa: E402
import crossing_select  # noqa: E402
sys.path[:] = PATHS  # 戻して catalog の名前も空ける（この後で ingame/ の道具が自分の catalog.py を読めるように。build.py も先頭に足す）
sys.modules.pop("catalog", None)

# ---- アドオンごとの表
PAK_TITLES = {"ami_rail": "線路", "ami_tram": "路面軌道", "ami_road": "道路", "ami_monorail": "モノレール", "ami_power": "送電線", "ami_canal": "運河",
              "ami_maglev": "リニア", "ami_narrow": "狭軌", "ami_extra": "壁・高架の脚・歩道・踏切", "ami_scenery": "景観・空港", "ami_ropeway": "ロープウェイ", "ami_guideway": "新交通",
              "ami_rail_old": "旧位置の線路"}
OBJ_TITLES = {"way": "線路・道", "bridge": "橋", "tunnel": "トンネル", "way-object": "壁・架線など", "crossing": "踏切", "building": "建物", "roadsign": "標識"}
GROUP_WORDS = ("back", "center", "front")  # 奥・中・手前の版の名前の語（way・way-object）
CHANGE_NEW, CHANGE_DAT, CHANGE_PIC = "新規", "dat 変更", "絵の変更"
# 敷き方に無い形（index.md の「出ていない形」に、いつも書く）
NOT_SHOWN = ["踏切の閉じた状態（列車が来ると閉じる。見本の踏切の区画で列車を走らせて見る）",
             "トンネルの中の way・内壁は地上に出ない（地下の表示で見る。index.md の「トンネルの中の見方」）"]
TUNNEL_VIEW = ["1. 台の外の平地（坑口と同じ高さ）にマウスを置いて Ctrl+U を押すと、その高さで切った断面の表示になる。台の中の線路・道が見える。",
               "2. 高さは End で 1 段上げ、Home で 1 段下げる。もう一度 Ctrl+U で戻る。（U だけなら全部の地下の表示）",
               "（キーは pak128 の menuconf.tab の割り当て。高さがカーソルの位置から決まることは本体の simtool.cc の tool_show_underground_t で確かめた。画面では確かめていない）"]

# ---- 地図の上の割り付け
SNOW_DX = shelf.SNOW_DX
X0, Y0 = 8, 8
X_END = shelf.TEMPERATE_END
Y_END = 204  # 見本（catalog.py の REUSE。y=206〜）より上の範囲の下端
MAP_END = 1024  # 土台の地図の南の端
MARGIN = 4  # 見本の矩形とのすき間
GAP = 1  # 升と升の間（タイル）
GAP_TALL = 2  # 高い建物の区画の間（隣の屋根が重ならない）
FEW_ROWS = 40  # 全部の物が変わった版の残りの縦がこれより少ないと注意を出す（タイル）
BATCH = 25  # 1 回の run_squirrel で敷く升の数


def hidden(i):
    """前の版のために隠して残す物（アイコン無し）。踏切と名所の建物はもともとアイコンを持たない"""
    if i["obj"] not in ("way", "way-object", "bridge", "tunnel", "roadsign", "building") or i["kind"] == "cur":
        return False
    return not any(k.startswith("icon") for k in i["keys"])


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
            if any(build.belongs(p, d.get("name", "")) for p in build.UNRELEASED):  # 配らない pak の物は zip に無い（#1702）
                continue
            if "name" not in d or d.get("obj") in ("vehicle", "ground_obj") or check_lib.is_hidden_way(d):  # 車両は地図に置かない（#1513）。隠した道は敷けない（#1594）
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


# ---- 升の図
def load_tables():
    """beta_check.nut の運び手の表（敷き方の確認と同じ物を使う）"""
    with open(os.path.join(INGAME, "beta_check.nut"), encoding="utf8") as f:
        text = f.read()
    tables = check_beta.parse_nut(text)[0]
    m = re.search(r"^local SIGN_CARRIER = \{(.*?)\};", text, re.M)
    tables["SIGN_CARRIER"] = dict(re.findall(r'(\w+)\s*=\s*"(\w+)"', m[1])) if m else {}
    return tables


class Context:
    def __init__(self, items):
        self.tables = load_tables()
        self.items = {i["name"]: i for i in items}
        self.ways = {i["name"] for i in items if i["obj"] == "way"}

    def carrier(self, name, wt):
        """付属の建物・停留所・標識の運び手"""
        r = self.tables["CARRIER"][wt]
        for owt, word, other in self.tables["OVERRIDE"]:
            if wt == owt and word in name:
                r = other
        return r

    def wayobj_carrier(self, item):
        """way-object の運び手。壁の版は対になる基盤の版"""
        name, wt = item["name"], item["waytype"]
        base = self.tables["CARRIER"][wt] + ("_old" if "_old" in name else "")
        for owt, word, other in self.tables["OVERRIDE"]:
            if wt == owt and word in name:
                base = other
        return carrier_of(item, self.ways) or base


def carrier_of(item, ways):
    """壁の版（back・center・front）は対になる基盤の版に、1 車線の帯の壁はその帯の道路に載せる。対が無ければ None"""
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


def has_key(item, prefix):
    return any(k.startswith(prefix) for k in item["keys"])


def switch_differs(item):
    """分岐の絵の 1 と 2 が違う物（同じなら固定の格子を足さない）"""
    value = lambda a: [v for k, v in sorted(item["keys"].items()) if k.startswith(f"image[{a}]")]
    return value("new1") != value("new2") or value("nsew1") != value("nsew2")


def crossing_ways(item, ctx):
    """踏切の名前から 2 本の way（beta_check.nut の check_crossing と同じ分け方）。分けられない名前は ValueError"""
    rest = item["name"].removeprefix("ami_crossing_")
    suffix = next((s for s in crossing_select.WATER_SUFFIXES if rest.endswith(s)), None)
    if suffix:  # 水路の踏切: 運河とその写し（_canal_fast）は運び手の水の way、暗渠（_ditch。#1802）は用水路
        way0 = {"_ditch": "ami_canal_ditch", "_water_sidewalk": "ami_sidewalk"}.get(suffix) or ctx.tables["CARRIER"]["water"]
        other = rest[:-len(suffix)]
    else:
        cut = rest.find("_road_")
        if cut < 0:
            cut = rest.find("_rail_")
        if cut < 0:
            raise ValueError(f"踏切の名前を道 2 本に分けられない: {item['name']}")
        way0, other = "ami_" + rest[:cut], rest[cut + 1:]
    return way0, "ami_" + ("sidewalk_road" if other == "road_sidewalk" else other)


def crossing_table(items):
    """踏切の組（crossing_select の並び）。pak128 の踏切も同じ交わりの候補になる"""
    out = list(crossing_select.PAK128)
    for i in items:
        if i["obj"] == "crossing":
            k = i["keys"]
            out.append((i["name"], k["waytype[0]"], int(k["speed[0]"]), int(k["speed[1]"]), int(k.get("intro_year", 1900)),
                        int(k.get("retire_year", 2999)), k["waytype[1]"]))
    return sorted(out, key=functools.cmp_to_key(crossing_select.compare))


def chosen_crossing(item, table, ctx, year):
    """item の交わりに本体が置く踏切の名前。year は時代設定の年（0 は時代設定なし）"""
    # crossing_select は waytype[0] の速さから比べるので、waytype[0] の番号が小さい前提（AMI と pak128 の踏切はどれもそう）
    speed = {ctx.items[w]["waytype"]: int(ctx.items[w]["keys"]["topspeed"]) for w in crossing_ways(item, ctx)}
    wt0, wt1 = item["keys"]["waytype[0]"], item["keys"]["waytype[1]"]
    usable = [c for c in table if (c[1], c[6]) == (wt0, wt1) and (year == 0 or c[4] <= year < c[5])]
    got = crossing_select.select(usable, speed[wt0], speed[wt1])
    return got[0] if got else None


def fast_copies():
    """運河の踏切の写し（_fast）→ 元の踏切。速い水の way（DITCH_SPEED + 1 以上）用で、AMI にも pak128 にも無い"""
    copies = getattr(lineup.catalog, "CANAL_CROSSING_COPIES", {})  # 前のタグの catalog には無い（addon-ami-game-check.yml）
    out = {name: lineup.catalog.canal_crossing(way) for name, (way, _art, water_speed) in copies.items() if water_speed is not None}
    narrow = getattr(lineup.catalog, "NARROW_CANAL_CROSSINGS", {})  # 狭軌の写し（#1952）
    return {**out, **{name: name.removesuffix("_fast") for name, (_n, water_speed) in narrow.items() if water_speed is not None}}


def check_chosen(items, ctx, year, ng, shapes):
    """踏切ごとに、選ばれる名前が置こうとした名前と同じかを見る。写しは出ていない形、ほかの違いは置けなかった物"""
    table, copies = crossing_table(items), fast_copies()
    for item in items:
        if item["obj"] != "crossing":
            continue
        got = chosen_crossing(item, table, ctx, year)
        if got == item["name"]:
            continue
        name = item["name"]
        if name in copies and got == copies[name]:
            speed = lineup.catalog.CANAL_CROSSING_FAST_SPEED
            shapes[name] = ("出ない", f"速さ {speed} 以上の水の way 用の写し。ここでは {got}（同じ絵）が出る")
        else:
            ng[("", name)] = f"この交わりには {got} が出る"


def figure_of(item, ctx):
    """物 1 つの図。敷き方の無い種類は、読む所の無い図（敷けない物に数える）"""
    name, obj, wt = item["name"], item["obj"], item["waytype"]
    t = ctx.tables
    if obj == "crossing":
        way0, way1 = crossing_ways(item, ctx)
        return figures.crossing(name, way0, way1)
    if obj == "way":
        under = getattr(names, "TUNNEL_ONLY_WAYS", getattr(names, "UNDERGROUND_WAYS", {}))  # 前の版のタグは名前が違う・無い
        if name in under:
            return figures.tunnel_inside(under[name], name, t["WT"][wt], wt == "power")
        if wt == "power":
            return figures.power(name)
        wc = t["WT"][wt]
        check = ("way", wc, item["kind"] == "elevated")
        pier = pier_of(item, ctx.ways)
        fig = figures.Figure()
        figures.w7(fig, name, check, slopes=has_key(item, "imageup"), pier=pier)
        if has_key(item, "image[new2]") and switch_differs(item):
            figures.switch_parts(fig, name, check, wc, pier=pier)
        if has_key(item, "diagonal[close1]"):
            figures.close_parts(fig, name, check, pier=pier)
        return fig
    if obj == "way-object":
        carrier = ctx.wayobj_carrier(item)
        if not has_key(item, "backimage[ns]") and not has_key(item, "frontimage[ns]"):
            fig = figures.closed_diagonal(carrier, name)  # 斜めの絵だけの版
            at = (1, 1)
        else:
            at = (3, 0)
            slopes = (has_key(item, "backimageup") or has_key(item, "frontimageup")) and has_key(ctx.items[carrier], "imageup")
            fig = figures.Figure()
            figures.w7(fig, carrier, ("obj",), slopes=slopes, obj=name)
        if electrifies(item):
            electric_checks(fig, [item], ctx)
        else:  # ほかの物は電化しないことを 1 マスで読む
            fig.check("electric", *at, name, t["WT"][wt], False)
        return fig
    if obj == "bridge":
        return figures.bridge(name, int(item["keys"].get("pillar_distance") or 0), has_key(item, "backimage2"),
                              int(item["keys"].get("max_length") or 0))
    if obj == "tunnel":
        return figures.tunnel(name, has_key(item, "frontimage[nl]"))
    if obj == "roadsign":
        carrier = t["SIGN_CARRIER"].get(wt, t["CARRIER"][wt])
        if item["keys"].get("is_signal") == "1" and wt == "road":  # 道路の信号機は分岐に置く。歩道の灯（is_signal=1）は腕に置く
            return figures.sign_grid(name, carrier, t["WT"][wt])
        return figures.sign_cross(name, carrier, t["WT"][wt], item["keys"].get("single_way") == "1")
    if obj == "building":
        dims = (item["keys"].get("dims") or "1,1,1").split(",")
        w, h, layouts = (int(dims[n]) if n < len(dims) else 1 for n in range(3))
        if item["type"] == "cur":
            return figures.landmark(name, w, h, layouts)
        if item["type"] == "depot":
            return figures.depot(name, t["CARRIER"][wt])
        if item["type"] == "stop":
            return figures.stop(name, ctx.carrier(name, wt), layouts, wt == "air" or "ropeway" in name)
        if item["type"] == "harbour":
            return figures.harbour(name)
        if item["type"] == "extension":
            return figures.extension(name, ctx.carrier(name, wt), t["EXT_STOP"][wt], w, h)
    return figures.Figure()


def groups_of(items):
    """[(物の並び)]。名前の back・center・front の語だけが違う way・way-object の組（2 つ以上）。並びは back → center → front"""
    found = {}
    for i in items:
        if i["obj"] not in ("way", "way-object"):
            continue
        parts = i["name"].split("_")
        hits = [n for n, p in enumerate(parts) if p in GROUP_WORDS]
        if len(hits) != 1:
            continue
        word = parts[hits[0]]
        key = (i["obj"], i["waytype"], i["system_type"], tuple(parts[:hits[0]]), tuple(parts[hits[0] + 1:]))
        found.setdefault(key, {})[word] = i
    return [[g[w] for w in GROUP_WORDS if w in g] for g in found.values() if len(g) >= 2]


def electrifies(item):
    """way を電化する way-object（架線・ガイド・モノレールの給電など）か"""
    return item["obj"] == "way-object" and item["own"] == "electrified_track"


def electric_checks(fig, members, ctx):
    """電化する物は、way-object を読むマスの全部で電化も読む（1 マスの抜けを失敗にする。#2051）。単独の升と、奥・中・手前の組の升で使う"""
    wts = {m["name"]: ctx.tables["WT"][m["waytype"]] for m in members if electrifies(m)}
    for x, y, name in [(c[1], c[2], c[3]) for c in fig.checks if c[0] == "obj" and c[3] in wts]:
        fig.check("electric", x, y, name, wts[name], True)


def group_figure(members, ctx):
    first = members[0]
    ids = [m["name"] for m in members]
    if first["obj"] == "way":
        wc = ctx.tables["WT"][first["waytype"]]
        piers = {m["name"]: pier_of(m, ctx.ways) for m in members}
        return figures.group(ids, True, {}, piers, wc, first["kind"] == "elevated", all(has_key(m, "imageup") for m in members))
    carriers = {m["name"]: ctx.wayobj_carrier(m) for m in members}
    slopes = all((has_key(m, "backimageup") or has_key(m, "frontimageup")) and has_key(ctx.items[carriers[m["name"]]], "imageup") for m in members)
    fig = figures.group(ids, False, carriers, {}, "", False, slopes)
    electric_checks(fig, members, ctx)
    return fig


# ---- 割り付け
def page_key(i):
    """公開の一覧のページ（pack/lineup_page.py）と同じ並び: pak → 種類 → 名前"""
    pak = next((n for n, p in enumerate(build.KINDS) if build.belongs(p, i["name"])), len(build.KINDS))
    order = lineup.OBJ_ORDER
    return pak, order.index(i["obj"]) if i["obj"] in order else len(order), i["name"]


def section_title(i):
    pak = next((p[:-4] for p in build.KINDS if build.belongs(p, i["name"])), "その他")
    return f"{PAK_TITLES.get(pak, pak)} {OBJ_TITLES.get(i['obj'], 'その他')}"


def make_cell(members, ctx, group):
    fig = group_figure(members, ctx) if group else figure_of(members[0], ctx)
    return dict(members=members, fig=fig, group=group)


def sections(items, changed):
    """[(番号, 見出し, 鍵, [升])]。00 は足した物・変えた物（下の区画にも重ねて置く）。隠して残す物は置かない"""
    shown = [i for i in items if not hidden(i)]
    ctx = Context(items)
    out = []
    first = sorted((i for i in shown if i["name"] in changed),
                   key=lambda i: ((CHANGE_NEW, CHANGE_DAT, CHANGE_PIC).index(changed[i["name"]]), i["name"]))
    if first:
        out.append(("今の版で足した物・変えた物", "changed", [make_cell([i], ctx, False) for i in first]))
    by_section = {}
    for i in sorted(shown, key=page_key):
        by_section.setdefault((section_title(i), page_key(i)[:2]), []).append(i)
    for (title, key), part in by_section.items():
        cells_ = [make_cell([i], ctx, False) for i in part]
        cells_ += [make_cell(g, ctx, True) for g in groups_of(part)]
        out.append((title, f"{key[0]}:{key[1]}", cells_))
    return [(f"{n:02d}" if first else f"{n + 1:02d}", *s) for n, s in enumerate(out)]


def free_spans():
    """升を置ける縦の範囲 [(上, 下)]。見本の矩形（catalog.py の REUSE・EXTENT）にかからない所（降雪側は温暖側と同じ配置）"""
    taken = []
    for name, _nut, _x, y, _ in shelf.REUSE:
        for r in shelf._rects(shelf.EXTENT, name):
            dy, h = (r[1], r[3]) if len(r) == 4 else (0, r[1])
            taken.append((y + dy - MARGIN, y + dy + h + MARGIN))
    out, top = [(Y0, Y_END)], Y_END + 2
    for a, b in sorted(taken):
        if a > top:
            out.append((top, a))
        top = max(top, b)
    if top < MAP_END:
        out.append((top, MAP_END))
    return out


def layout(secs):
    """1 枚の地図の行（物ごと。組の升は同じ x・y の行が並ぶ）。区画は続けて詰め（00 の区画の後だけ段を改める）、段の高さは一番高い升。入らなければ ValueError"""
    spans = free_spans()
    limit = int(os.environ.get("CHECKMAP_MAX_ROWS") or 0)
    rows, state = [], dict(span=0, y=spans[0][0], x=X0, h=0, shelves=1, changed=False)

    def new_shelf(gap):
        if state["h"]:
            state["y"] += state["h"] + gap
            state["shelves"] += 1
        state["x"], state["h"] = X0, 0

    for no_sec, title, key, cells_ in secs:
        tall = any(c["members"][0]["obj"] == "building" for c in cells_)
        gap = GAP_TALL if tall else GAP
        if state["changed"] and key != "changed":
            new_shelf(GAP_TALL)
        state["changed"] = key == "changed"
        n_single = n_group = 0
        for c in cells_:
            w, h = c["fig"].w, c["fig"].h
            if state["x"] + w > X_END:
                new_shelf(gap)
            while state["y"] + h > spans[state["span"]][1]:
                if state["span"] + 1 >= len(spans):
                    raise ValueError("升が 1 枚の地図に収まらない")
                state.update(span=state["span"] + 1, y=spans[state["span"] + 1][0], x=X0, h=0)
            if limit and state["shelves"] > limit:
                raise ValueError(f"段が {limit} 段に収まらない")
            if c["group"]:
                n_group += 1
                no = f"{no_sec}-G{n_group:02d}"
            else:
                n_single += 1
                no = f"{no_sec}-{n_single:02d}"
            for m, item in enumerate(c["members"]):
                rows.append(dict(section=no_sec, title=title, key=key, no=no, x=state["x"], y=state["y"], w=w, h=h, item=item,
                                 cell=c, header=(n_single == 1 and n_group == 0 and m == 0)))
            state["x"] += w + gap
            state["h"] = max(state["h"], h)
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
                raise ValueError(f"区画「{sec[1]}」の {len(sec[3])} 升が 1 枚の地図に入らない。区画を分けるか升を詰める")
            groups.append([])
        groups[-1].append(sec)
    return [layout(g) for g in groups]


def plan(items, changed):
    """全部の地図の行。map は 1 から始まる地図の番号"""
    rows = [dict(r, map=k) for k, part in enumerate(split_maps(sections(items, changed)), 1) for r in part]
    main = {r["item"]["name"]: r["no"] for r in rows if r["key"] != "changed" and not r["cell"]["group"]}
    for r in rows:
        r["main_no"] = main.get(r["item"]["name"], "") if r["key"] == "changed" else ""  # 00 の行に本体の区画の番号を添える
    return rows


def map_count(rows):
    return max(r["map"] for r in rows)


def cells_of(rows):
    """升ごとに 1 行（敷く順）"""
    seen, out = set(), []
    for r in rows:
        if (r["map"], r["no"]) not in seen:
            seen.add((r["map"], r["no"]))
            out.append(r)
    return out


def usage(rows):
    """地図ごとの升の数・使った縦の下端・残り"""
    maps, out = map_count(rows), []
    for k in range(1, maps + 1):
        part = [r for r in rows if r["map"] == k]
        bottom = max(r["y"] + r["h"] for r in part)
        out.append((f"地図 {k}: " if maps > 1 else "") + f"升 {len(cells_of(part))}・下端 y={bottom}（残り {free_height(bottom)} タイル）")
    return "・".join(out)


def free_height(bottom):
    """下端より下の、置ける縦の残り"""
    return sum(max(0, b - max(a, bottom)) for a, b in free_spans())


# ---- ゲーム
def to_nut(v):
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return v if v.startswith(("wt_", "slope.")) else json.dumps(v, ensure_ascii=False)
    if isinstance(v, (list, tuple)):
        return "[" + ",".join(to_nut(x) for x in v) + "]"
    return str(v)


def nut_code(cells_, dx):
    """checkmap_lay.nut の CELLS を差し替えた squirrel。cells_ は [(番号, 行)]"""
    body = "[" + ",\n".join(to_nut([n, r["x"] + dx, r["y"], r["cell"]["fig"].cmds, r["cell"]["fig"].checks]) for n, r in cells_) + "]"
    with open(os.path.join(INGAME, "checkmap_lay.nut"), encoding="utf8") as f:
        src = f.read()
    src, n = re.subn(r"^local CELLS = .*$", lambda _: f"local CELLS = {body};", src, count=1, flags=re.M)
    if n != 1:
        raise ValueError("checkmap_lay.nut に local CELLS の行が無い")
    return shelf.compact(src)


# 時代設定の年（無ければ 0。踏切は時代で使える物が絞られる）
YEAR_NUT = "return world.use_timeline() ? world.get_time().year : 0;"


def game_year(out):
    year = json.loads(out).get("result")
    if not str(year).isdigit():
        raise ValueError(f"ゲームの年を読めない: {out[:300]}")
    return int(year)


def parse_result(out, cells=None):
    """run_squirrel の返り値から [(升の番号, 物の名前, 読めた数, 読む数, 理由)]。返りが読めなければ例外"""
    body = json.loads(out).get("result")
    if not isinstance(body, str) or not body.startswith("ok "):
        raise ValueError(f"ゲームの返事を読めない: {out[:600]}")
    if cells is not None and body.splitlines()[0] != f"ok {cells} cells":
        raise ValueError(f"敷いた升の数が違う（送ったのは {cells}）: {out[:600]}")
    found = []
    lines = []
    for line in body.splitlines()[1:]:
        if line.startswith("C ") or not lines:
            lines.append(line)
        else:
            lines[-1] += " " + line  # ゲームの理由の文は改行を含むことがある
    for line in lines:
        m = re.match(r"^C (\d+) (\S+) (\d+)/(\d+)\|(.*)$", line)
        if not m:
            raise ValueError(f"升の行を読めない: {line}")
        found.append((int(m[1]), m[2], int(m[3]), int(m[4]), m[5]))
    return found


def judge(found, ng, shapes, side):
    """読めなかった所を、敷けなかった物（1 つも読めない）と一部だけの物（出ていない形）に分けて足す"""
    for _no, name, ok, total, why in found:
        name, _, strict = name.partition("#")  # 架線の電化と高架の下の橋脚は、一部でも失敗
        if strict == "electric" and (side, name) in ng:  # 同じ物が複数の升で抜けたら、座標を全部出す
            ng[(side, name)] += "、" + why
        elif ok == 0 or strict:
            ng.setdefault((side, name), why)
        else:
            shapes.setdefault(name, (f"一部（{ok}/{total}）", why))


def unchecked(rows):
    """読む所の無い物（敷き方が無い）。敷いても何も読めないので、置けなかった物にする"""
    return sorted({m["name"] for r in cells_of(rows) for m in r["cell"]["members"]
                   if not any(c[3] == m["name"] for c in r["cell"]["fig"].checks)})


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

    maps = map_count(rows)  # 1 枚のときは、地図の列を足さない
    head = "section\tno\tmain_no\tname\tname_ja\tx\ty\tsnow_x\tshape\tshape_reason\tchange\tstatus\tw\th" + ("\tmap" if maps > 1 else "")
    put("index.tsv", [head] + ["\t".join(str(v) for v in (
        r["title"], r["no"], r["main_no"], r["item"]["name"], ja.get(r["item"]["name"], ""), r["x"], r["y"], r["x"] + SNOW_DX,
        *shapes.get(r["item"]["name"], ("", "")), changed.get(r["item"]["name"], ""), "ng" if r["item"]["name"] in bad else "ok", r["w"], r["h"],
        *([r["map"]] if maps > 1 else []))) for r in rows])
    kinds = {r["item"]["name"]: r["item"]["kind"] for r in rows}
    kinds.update({n: "見本" for n in bad if n.startswith("見本 ")})
    put("missing.tsv", ["name\tname_ja\tkind\treason"] + [
        f"{n}\t{ja.get(n, '')}\t{kinds.get(n, 'label')}\t{' / '.join(why)}" for n, why in sorted(bad.items())])
    put("index.md", index_md(rows, ja, shapes, bad, conditions, maps))
    return len(bad)


def index_md(rows, ja, shapes, bad, conditions, maps):
    col = lambda v: f" {v} |" if maps > 1 else ""
    cell_rows = {}
    for r in rows:
        cell_rows.setdefault((r["map"], r["no"]), []).append(r)
    md = ["# 検証マップ", "", "## 開くのに要るもの", ""] + [f"- {c}" for c in conditions]
    md += ["", f"## 区画（温暖側の座標。降雪側は x+{SNOW_DX}）", "", "| 区画 | 見出し | 升の数 | 始まり (x, y) |" + col("地図"),
           "|---|---|---|---|" + ("---|" if maps > 1 else "")]
    for r in rows:
        if r["header"]:
            count = len({s["no"] for s in rows if s["section"] == r["section"]})
            md.append(f"| {r['section']} | {r['title']} | {count} | ({r['x']}, {r['y']}) |" + col(r["map"]))
    md.append(f"| - | 組み合わせ・風景（見本） | {len(shelf.REUSE)} 区画 | y={shelf.REUSE[0][3]}〜 |" + col(1))
    for name, _nut, x, y, _ in shelf.REUSE:
        md.append(f"| - | {name} | | ({x}, {y}) |" + col(1))
    md += ["", "## 升の図", "",
           "- 線路・道: 外の輪（曲がりと、坂 1 段・2 段と端）の中に、8 角形と十字（斜め 4 向き・T 字 4 向き・十字）。分岐の絵がある物は下に固定 1・2 の格子、近い斜めの絵がある物はさらに 2 つ。",
           "- 組（番号に G）: 奥・中・手前の版を、同心の輪で組み合わせる。",
           "- 橋: 東西と南北に 2 本ずつ（片端が坂の上）。高さ 2 の絵がある橋は 1 本足す。トンネル: 台の四方の坑口（並列の絵がある物は 3 本並びも）。",
           "- 車庫・停留所・付属の建物・名所の建物: 向きと置き方を全部。標識・信号機: 道の 4 本の腕（信号機は格子）。"]
    md += ["", "## トンネルの中の見方", ""] + TUNNEL_VIEW
    md += ["", f"## 出ていない形: {len(shapes)} 物と常に出ないもの", ""] + [f"- {t}" for t in NOT_SHOWN]
    md += [f"- {n}（{ja.get(n, '')}）: {form}。{why}" for n, (form, why) in sorted(shapes.items())]
    md += ["", f"## 置けなかった物: {len(bad)}", ""] + [f"- {n}（{ja.get(n, '')}）: {' / '.join(w)}" for n, w in sorted(bad.items())]
    md += ["", "## 一覧（公開のページと同じ順。座標は温暖側の升の左上）"]
    section = None
    for key, part in cell_rows.items():
        r = part[0]
        if r["section"] != section:
            section = r["section"]
            md += ["", f"### {section} {r['title']}", "", "| 番号 | 日本語の名前 | 種類 | 座標 (x, y) | 大きさ |" + col("地図"),
                   "|---|---|---|---|---|" + ("---|" if maps > 1 else "")]
        label = " + ".join(ja.get(p["item"]["name"], p["item"]["name"]) for p in part)
        kind = "組（奥・中・手前）" if r["cell"]["group"] else kind_of(r["item"])
        md.append(f"| {r['no']} | {label} | {kind} | ({r['x']}, {r['y']}) | {r['w']}×{r['h']} |" + col(r["map"]))
    return md


def kind_of(item):
    """遊ぶ人向けの種類の名前（公開のページと同じ）。名前の表に無い物は obj"""
    try:
        return lineup.kind_label(item["keys"])
    except (KeyError, ValueError):
        return item["obj"]


def self_test():
    errors = []

    def item(name, obj="way", waytype="track", st=0, typ="", keys=None):
        kind = "elevated" if obj == "way" and st == 1 and waytype != "air" else ("cur" if typ == "cur" else obj)
        return dict(name=name, obj=obj, waytype=waytype, system_type=st, type=typ, own="", kind=kind,
                    keys=keys if keys is not None else {"icon": "x", "name": name, "obj": obj})

    real = read_items(os.path.join(HERE, "src"))
    errors += self_test_real(real)
    errors += self_test_figures()
    ctx = Context(real)
    cmds = lambda n: figure_of(ctx.items[n], ctx).cmds
    ops = lambda n: {c[0] for c in cmds(n)}
    elev = cmds("ami_rail_ballast_elev_back")
    if not any(c[0] == "W" and c[5] == names.pier_rail(old=False) for c in elev):
        errors.append("高架に橋脚を敷かない")
    if "PIN" not in ops("ami_rail_ballast") or "S" not in ops("ami_rail_ballast"):
        errors.append("分岐の固定か坂が無い")
    if not groups_of(list(ctx.items.values())):
        errors.append("組の升が無い")
    ng = {}
    judge([(0, "p#pier", 3, 4, "r")], ng, {}, "温暖")
    if ng != {("温暖", "p"): "r"}:
        errors.append("橋脚が一部だけ敷けないときに失敗にしない")
    empty = [dict(map=1, no="01-01", cell=dict(members=[dict(name="e")], fig=figures.Figure()))]
    if unchecked(empty) != ["e"]:
        errors.append("読む所の無い物を失敗にしない")
    try:
        parse_result(json.dumps({"result": "ok 1 cells\n"}), 2)
        errors.append("升の数の違う返事で止まらない")
    except ValueError:
        pass
    a = item("ami_rail_ballast")
    w = item("w", "way-object")
    rows = plan([a, item("e", st=1), w, item("h", keys={})], {"w": CHANGE_NEW})
    got = [r["item"]["name"] for r in rows]
    if sorted(got) != sorted(["ami_rail_ballast", "e", "w", "w"]):
        errors.append(f"置く物が違う（隠して残す物は置かない）: {got}")
    if rows[0]["item"]["name"] != "w" or rows[0]["section"] != "00":
        errors.append("変えた物が先頭の区画に無い")
    if overlaps(rows):
        errors.append("升が重なる")
    if plan([a], {})[0]["section"] != "01":
        errors.append("変えた物が無いときの番号が 01 でない")
    errors += self_test_split()
    errors += self_test_run()
    found = parse_result(json.dumps({"result": "ok 2 cells\nC 3 b 1/4|way -: x\ny\n"}))
    if found != [(3, "b", 1, 4, "way -: x y")]:
        errors.append(f"升の読みが違う: {found}")
    for bad_out in ('{"error": "x"}', json.dumps({"result": "Call function failed"})):
        try:
            parse_result(bad_out)
            errors.append(f"読めない返事で止まらない: {bad_out}")
        except ValueError:
            pass
    ng, shapes = {}, {}
    judge([(0, "a", 0, 4, "r"), (1, "b", 1, 4, "s")], ng, shapes, "温暖")
    if ng != {("温暖", "a"): "r"} or shapes != {"b": ("一部（1/4）", "s")}:
        errors.append("敷けなかった物と一部の物の分け方が違う")
    ctx = Context(real)
    code = nut_code([(0, dict(x=X0, y=Y0, cell=make_cell([ctx.items["ami_wall_rail_center"]], ctx, False)))], SNOW_DX)
    if '"ami_rail_ballast_base_center"' not in code or f"[0,{X0 + SNOW_DX},{Y0}," not in code or "wt_rail" not in code or '"wt_rail"' in code:
        errors.append("squirrel の差し替えが違う")
    errors += self_test_dat()
    with tempfile.TemporaryDirectory() as d:
        if rows[0]["main_no"] != next(r["no"] for r in rows[1:] if r["item"]["name"] == "w"):
            errors.append("00 の行の本体の番号が違う")
        if write_lists(d, rows, {}, {}, {("温暖", "e"): "desc missing"}, ["c"], {"w": ("一部（1/4）", "理由")}) != 1:
            errors.append("置けなかった物の数が違う")
        with open(os.path.join(d, "missing.tsv"), encoding="utf8") as f:
            if "e\t\televated\t温暖: desc missing" not in f.read():
                errors.append("missing.tsv の行が違う")
        with open(os.path.join(d, "index.tsv"), encoding="utf8") as f:
            if "一部（1/4）" not in f.read():
                errors.append("index.tsv に欠けた形が無い")
        with open(os.path.join(d, "index.md"), encoding="utf8") as f:
            text = f.read()
            if "## 出ていない形" not in text or "## 一覧" not in text:
                errors.append("index.md に一覧と出ていない形が無い")
    if errors:
        sys.exit("[checkmap] self-test 失敗: " + " / ".join(errors))
    print("[checkmap] self-test ok")


def overlaps(rows):
    """升どうしが同じタイルに重なるか（すき間 1 タイル以上）"""
    seen = {}
    for r in cells_of(rows):
        for x in range(r["x"], r["x"] + r["w"] + 1):
            for y in range(r["y"], r["y"] + r["h"] + 1):
                if seen.setdefault((r["map"], x, y), r["no"]) != r["no"]:
                    return True
    return False


def self_test_real(items):
    """src の dat の全部の物（と全部の物が変わった版）が、升が重ならず、地図の中で見本にかからずに置ける"""
    errors = []
    shown = [i for i in items if not hidden(i)]
    for label, changed in (("今の版", {}), ("全部の物が変わった版", {i["name"]: CHANGE_NEW for i in items})):
        try:
            rows = plan(items, changed)
        except (ValueError, KeyError) as e:
            return [f"{label}が置けない: {e!r}"]
        names_ = sorted(i["name"] for i in shown)
        if sorted(r["item"]["name"] for r in rows if r["key"] != "changed" and not r["cell"]["group"]) != names_:
            errors.append(f"{label}: 置かれない物・重なる物がある")
        if overlaps(rows):
            errors.append(f"{label}: 升が重なる")
        if len({(r["section"], r["map"]) for r in rows}) != len({r["section"] for r in rows}):
            errors.append(f"{label}: 区画が 2 枚の地図にまたがる")
        spans = free_spans()
        if any(not any(a <= r["y"] and r["y"] + r["h"] <= b for a, b in spans) for r in rows) or any(r["x"] + r["w"] > X_END for r in rows):
            errors.append(f"{label}: 升が置ける範囲の外")
        if any(not r["cell"]["fig"].checks for r in rows):
            errors.append(f"{label}: 読む所の無い升がある（敷き方が無い）")
        report(f"{label}（{len(shown)} 物）", rows)
    pages = [r["item"]["name"] for r in plan(items, {}) if not r["cell"]["group"]]
    if pages != [o["name"] for p in build.KINDS for o in lineup.pak_objs(p[:-4]) if o["name"] in {i["name"] for i in shown}]:
        errors.append("地図の並びが公開のページの並びと違う")
    return errors


FIGURE_CRC = {'w7': 3434984212, 'w7_pier': 3478817605, 'w7_flat': 4080505906, 'switch': 636866197, 'close': 3609172364, 'diagonal': 2386754063,
              'group_way': 3081349205, 'group_obj': 1798596628, 'bridge': 431863082, 'bridge2': 1518204891, 'tunnel': 1696702949, 'tunnel3': 1178043994,
              'sign': 1789193022, 'turn': 2038549309}


def self_test_figures():
    """代表の図の命令と読む所（名前は仮の物）。図を変えたら、ゲームで敷いて確かめてから値を直す"""
    def w7(*a):
        fig = figures.Figure()
        figures.w7(fig, *a)
        return fig

    def with_base(add):
        fig = figures.Figure()
        add(fig)
        return fig

    check = ("way", "wt_rail", False)
    made = {
        "w7": w7("a", check), "w7_pier": w7("a", check, True, "p"), "w7_flat": w7("a", check, False),
        "switch": with_base(lambda f: figures.switch_parts(f, "a", check, "wt_rail")),
        "close": with_base(lambda f: figures.close_parts(f, "a", check)),
        "diagonal": figures.closed_diagonal("c", "o"),
        "group_way": figures.group(["b", "c", "f"], True, {}, {"b": "p"}, "wt_rail", True, True),
        "group_obj": figures.group(["b", "f"], False, {"b": "x", "f": "y"}, {}, "", False, False),
        "bridge": figures.bridge("a", 2, False), "bridge2": figures.bridge("a", 2, True),
        "tunnel": figures.tunnel("a", False), "tunnel3": figures.tunnel("a", True),
        "sign": figures.sign_cross("a", "c", "wt_road", False), "turn": figures.sign_cross("a", "c", "wt_road", True),
    }
    got = {k: zlib.crc32(repr((f.cmds, f.checks, f.w, f.h)).encode()) for k, f in made.items()}
    if got != FIGURE_CRC:
        return [f"図の命令・読む所が変わった: {', '.join(k for k in got if got[k] != FIGURE_CRC.get(k))}（{got}）"]
    return []


def self_test_split():
    """1 枚に入らない数は区画の境で分かれ、1 枚に入る数は分けない"""
    errors = []
    items = [dict(name=f"ami_{w}_{n}", obj="way", waytype=wt, system_type=0, type="", own="", kind="way", keys={"icon": "x"})
             for w, wt in (("rail", "track"), ("road", "road")) for n in range(40)]
    env = os.environ.get("CHECKMAP_MAX_ROWS")
    os.environ["CHECKMAP_MAX_ROWS"] = "1"
    try:
        rows = plan(items, {})
        if map_count(rows) != 2:
            errors.append("区画の境で 2 枚に分かれない")
        with tempfile.TemporaryDirectory() as d:
            write_lists(d, rows, {}, {}, {}, [], {})
            with open(os.path.join(d, "index.tsv"), encoding="utf8") as f:
                lines = f.read().splitlines()
            if not lines[0].endswith("\tmap") or not lines[-1].endswith("\t2"):
                errors.append("分けたときの index.tsv に地図の番号が無い")
    finally:
        os.environ.pop("CHECKMAP_MAX_ROWS", None)
        if env is not None:
            os.environ["CHECKMAP_MAX_ROWS"] = env
    return errors


def self_test_run():
    """ゲームの代わりを差し込んで main を 2 枚の地図で通す。見本は 1 枚目だけ、置けなかった物は 2 枚の合計"""
    laid, samples, found = [], [], {}

    def run_squirrel(_client, _port, code, _timeout):
        if code == YEAR_NUT:
            return json.dumps({"result": 0})
        if code == "sample":
            samples.append(code)
            return "ok"
        laid.append([r["item"]["name"] for _, r in code])
        name = code[0][1]["item"]["name"]
        found.setdefault(code[0][1]["map"], name)  # 地図ごとに 1 物を置けなかったことにする
        return json.dumps({"result": f"ok {len(code)} cells\nC 0 {name} 0/1|x\n"})

    fakes = dict(load_client=lambda: None, run_squirrel=run_squirrel, reuse_code=lambda *_: "sample", reuse_ok=lambda _: True)
    saved = {k: getattr(shelf, k) for k in fakes}
    real = {k: globals()[k] for k in ("nut_code", "missing_crossings", "read_items")}
    env = os.environ.get("CHECKMAP_MAX_ROWS")
    errors = []
    try:
        for k, v in fakes.items():
            setattr(shelf, k, v)
        real_items = [i for i in real["read_items"](os.path.join(HERE, "src")) if i["name"].startswith(("ami_rail_", "ami_road_"))]
        globals().update(nut_code=lambda cells_, *_: cells_, missing_crossings=lambda *_: [], read_items=lambda *_: real_items)
        os.environ["CHECKMAP_MAX_ROWS"] = "2"  # 1 段では線路・道の区画（60 升）が入らない
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            count = map_count(plan(real_items, {}))
            if count < 2:
                return ["1 枚に入らない試しの数が作れない"]
            run = lambda k: main(["--port", "1", "--log", "x", "--out", d, "--map", str(k)])
            if run(1) != 0 or os.path.exists(os.path.join(d, "index.tsv")):
                errors.append("途中の地図で一覧を書く・失敗にする")
            first = len(samples)
            for k in range(2, count + 1):
                last = run(k)
            if last != 1:
                errors.append("前の地図で置けなかった物があるのに終了コードが 0")
            with open(os.path.join(d, "missing.tsv"), encoding="utf8") as f:
                missing = f.read()
        if first != 2 * len(shelf.REUSE) or len(samples) != first:
            errors.append("見本を 1 枚目だけに敷いていない")
        if any(f"\n{n}\t" not in missing for n in found.values()):
            errors.append("置けなかった物が全部の地図の合計でない")
    finally:
        for k, v in saved.items():
            setattr(shelf, k, v)
        globals().update(real)
        os.environ.pop("CHECKMAP_MAX_ROWS", None)
        if env is not None:
            os.environ["CHECKMAP_MAX_ROWS"] = env
    return errors


def report(label, rows):
    """升の数・残り。残りが少ないときは注意（終了コードは変えない）"""
    print(f"[checkmap] {label}: 地図 {map_count(rows)} 枚。{usage(rows)}")
    left = free_height(max(r["y"] + r["h"] for r in rows if r["map"] == map_count(rows)))
    if map_count(rows) == 1 and left < FEW_ROWS:
        print(f"[checkmap] !!! 注意: 残りの縦 {left} タイルで、検証マップが 2 枚に分かれる")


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
    ja = lineup.ja_names()
    dat_dir = os.path.abspath(a.dat_dir)
    items = read_items(dat_dir)
    if not items:
        sys.exit(f"[checkmap] 置く物が 0 件: {dat_dir}")
    changed = changes(items, dat_dir, prev_src(a.prev)) if a.prev else {}
    rows = plan(items, changed)
    maps, k = map_count(rows), a.map or 1
    ng, shapes = {("", n): "敷き方が無い（読む所の無い図）" for n in unchecked(rows)}, {}
    ctx, year = Context(items), 0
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
            shapes.update({n_: tuple(v) for n_, v in before["shapes"].items()})
        part = cells_of([r for r in rows if r["map"] == k])
        for name in missing_crossings(items, a.log):
            ng[("", name)] = "踏切がログに登録されていない（pak に無い）"
        client = shelf.load_client()
        year = game_year(shelf.run_squirrel(client, a.port, YEAR_NUT, 60))
        for side, dx in (("温暖", 0), ("降雪", SNOW_DX)):
            for at in range(0, len(part), BATCH):
                batch = list(enumerate(part[at:at + BATCH], at))
                out = shelf.run_squirrel(client, a.port, nut_code(batch, dx), 900)
                judge(parse_result(out, len(batch)), ng, shapes, side)
                print(f"[checkmap] {side}側: {at + len(batch)} / {len(part)} 升（地図 {k} / {maps}）", flush=True)
            for name, nut, x, y, repl in shelf.REUSE if k == 1 else []:
                out = shelf.run_squirrel(client, a.port, shelf.reuse_code(nut, x, y, side == "降雪", repl), 600)
                if not shelf.reuse_ok(out):
                    ng[(side, f"見本 {name}")] = out[:300].replace("\t", " ").replace("\n", " ")
        if k < maps:
            with open(state(k), "w", encoding="utf8", newline="\n") as f:
                json.dump({"ng": [[*key, why] for key, why in ng.items()], "shapes": shapes}, f, ensure_ascii=False)
            return 0
    check_chosen(items, ctx, year, ng, shapes)
    conditions = list(a.condition)
    if maps > 1:
        others = "・".join(f"{a.save_name or '<名前>'}_map{n}.sve" for n in range(2, maps + 1))
        conditions.append(f"地図は {maps} 枚に分かれている。2 枚目以降は {others}（見本の区画は 1 枚目だけ）")
    bad = write_lists(a.out, rows, ja, changed, ng, conditions, shapes)
    report("今の版", rows)
    count = {k: sum(1 for v in changed.values() if v == k) for k in (CHANGE_NEW, CHANGE_DAT, CHANGE_PIC)}
    if shapes:
        print(f"[checkmap] 一部の形が出ない物 {len(shapes)}（理由は index.tsv の shape_reason と index.md）")
    print(f"[checkmap] 物 {len(items)}（隠して残す {sum(hidden(i) for i in items)}。{', '.join(f'{k} {v}' for k, v in count.items())}）・置けなかった物 {bad}。一覧: {a.out}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
