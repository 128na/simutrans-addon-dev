"""配る pak の読み込みの確認（ingame/beta_check.nut）が、dat の物の種類に追いついているかを、ゲームなしで見る（#408）。

    python -X utf8 checks/check_beta.py              # 検査
    python -X utf8 checks/check_beta.py --self-test  # 抜けた表を見つけられるかの確かめ

見るもの（敷く物は beta_check.sh と同じく src/*.dat。分岐の追加画像の提供用 ex_donors.dat は除く）:
    - 1 つの dat は 1 つの物（beta_check.sh の awk は 1 ファイルに 1 物しか読まない）
    - obj（building は type）に、beta_check.nut の敷き方の分岐がある
    - way・way-object の waytype が WT に、way-object・車庫・操車場の waytype が CARRIER に、車庫の waytype が DEPOT_OBJ にある。
      付属の建物の waytype は CARRIER と EXT_STOP（先に置く停留所）にある
    - beta_check.nut の運び手の名前（"ami_…"）が dat にある。CARRIER の運び手は、キーの waytype の way
    - way-object ごとに beta_check.nut が選ぶ運び手（CARRIER、名前に _old があれば _old を付けた物、OVERRIDE の差し替え）が、その waytype の way
    - 電化の名前（_catenary・_power・_guide）の way-object は own_waytype=electrified_track（beta_check.nut は電化を own_waytype で判定する）
    - 踏切の名前が ami_crossing_<way>_<way> で、beta_check.nut の check_crossing の分け目（rest.find("_road_") など）で分けられ、
      分けた両方の way の dat がある。check_crossing が way を決まった waytype（t.get_way(wt_rail) など）で読むときは、way の waytype がそれに合う（#777）
    - check_way が way を読む高さ（条件 ? ELEV_UP : 0）の条件を dat の way ごとに当て、system_type=1 で air でない way（高架）だけを
      上の段で、ほか（air の system_type=1＝滑走路を含む）を地面で読む（#844・#870）。条件が読めない書き方なら失敗にする
      （読めるのは st・wt・整数・文字列と == != && || と括弧）
    - 敷く場所の列: way などの列（OX から COL_DX ずつ東へ。1 列は MAX_Y まで）の東端がトンネルの列（OX+TUNNEL_DX）より西で、
      トンネルの列が物を数える範囲（count_lib.sh の x の既定）の端の 8 タイルより西（#1666。物が増えて列が重なると、敷けない物が出る）
実際に敷けるかは beta_check.sh をゲームで流して見る。
"""
import argparse
import os
import re
import sys
import tempfile

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))  # check_lib・catalog
from catalog import TUNNEL_ONLY_WAYS  # noqa: E402
from check_lib import DONOR_DAT, dat_blocks, dat_files, is_hidden_way  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # アドオンのディレクトリ
NUT = os.path.join(HERE, "ingame", "beta_check.nut")
COUNT_LIB = os.path.join(HERE, "ingame", "count_lib.sh")
KEYS = ("obj", "name", "waytype", "type", "own_waytype", "system_type", "icon")
ELECTRIC_NAME = re.compile(r"_(catenary|power|guide)")  # way-object だけに当てる
NEEDS = {  # 敷き方（obj、building は obj と type） → waytype が要る表
    "way": ("WT",),
    "way-object": ("WT", "CARRIER"),
    "building depot": ("CARRIER", "DEPOT_OBJ"),
    "building stop": ("CARRIER",),
    "vehicle": ("WT", "CARRIER"),  # ロープウェイのゴンドラ（#1513）
    "building extension": ("CARRIER", "EXT_STOP"),  # 滑走路の端の建物（#831）・駅舎（#1330）
}


def dat_items(root=HERE):
    """[(ファイル名, [物ごとの {キー: 値}])]。read_dats は使わず、物を --- でなく obj= の行で分ける（beta_check.sh の awk に合わせる）:
    --- を忘れて 2 つ続いた dat も 2 個と数え、物の無い dat も 0 個として出して、「1 つの dat は 1 つの物」で落とす"""
    result = []
    for path in dat_files(os.path.join(root, "src")):
        objs = []
        for block in dat_blocks(path):
            for key, value in block:
                key = key.lower()
                if key not in KEYS:
                    continue
                if key == "obj":
                    objs.append({})
                if objs:
                    objs[-1][key] = value
        if not objs or not all(is_hidden_way(o) for o in objs):  # 隠した道（#1594）は beta_check.sh も敷かない
            result.append((os.path.basename(path), objs))
    return result


def parse_nut(text):
    """beta_check.nut の (表の名前 → {キー: 値}、OVERRIDE は [(waytype, 語, 運び手)], 敷き方の集合, 運び手の名前の集合,
    踏切の名前の分け目（check_crossing が探す順）, 踏切の way を読む決まった waytype の定数（desc から読むなら空）)"""
    code = "\n".join(line.split("//")[0] for line in text.splitlines())
    tables = {}
    for name in ("CARRIER", "DEPOT_OBJ", "EXT_STOP", "WT"):
        m = re.search(rf"^local {name} = \{{(.*?)\}};", code, re.M)
        tables[name] = dict(re.findall(r'(\w+)\s*=\s*"?(\w+)', m[1])) if m else {}
    m = re.search(r"^local OVERRIDE = \[(.*)\];", code, re.M)
    tables["OVERRIDE"] = re.findall(r'\["(\w+)", "(\w+)", "(\w+)"\]', m[1]) if m else []
    kinds = set()
    for m in re.finditer(r'obj == "([\w-]+)"(?: && it\[4\] == "(\w+)")?', code):
        kinds.add(f"{m[1]} {m[2]}" if m[2] else m[1])
    carriers = {n for n in re.findall(r'"(ami_\w+)"', code) if not n.endswith("_")}
    m = re.search(r"^function check_crossing\(.*?^\}", code, re.M | re.S)
    body = m[0] if m else ""
    seps = re.findall(r'rest\.find\("(\w+)"\)', body)
    # 水路の踏切（#1056・#1802）を扱う（名前の終わりの語で、運河・用水路の water の way を使う）
    seps += [s for s in WATER_SUFFIXES if f'"{s}"' in body]
    fixed = re.findall(r"\bget_way\((wt_\w+)\)", body)
    return tables, kinds, carriers, seps, fixed


def parse_elevation(nut):
    """check_way が way を上の段で読む条件を、(st, wt) → bool の関数にする。読めなければ None"""
    code = "\n".join(line.split("//")[0] for line in nut.splitlines())
    m = re.search(r"^function check_way\(.*?^\}", code, re.M | re.S)
    found = re.findall(r"\bat\(x \+ 2, y, (.*?) \? ELEV_UP : 0\)", m[0]) if m else []
    if len(found) != 1:
        return None
    # 知っている語だけを Python の式に直す（! や関数呼び出しは、意味を取り違えないように読めない扱い）
    token = re.compile(r'\s*(?:(&&)|(\|\|)|(==|!=|\(|\)|"\w*"|\d+\b|st\b|wt\b))')
    text, pos, words = found[0].strip(), 0, []
    while pos < len(text):
        t = token.match(text, pos)
        if not t:
            return None
        words.append("and" if t[1] else "or" if t[2] else t[3])
        pos = t.end()
    try:
        expr = compile(" ".join(words), "check_way", "eval")
    except SyntaxError:
        return None
    return lambda st, wt: bool(eval(expr, {"__builtins__": {}}, {"st": st, "wt": wt}))


def check(items, nut):
    tables, kinds, carriers, seps, fixed = parse_nut(nut)
    errors = [f"beta_check.nut の表 {n} が読めない" for n, keys in tables.items() if not keys]
    names = set()
    for fname, objs in items:
        if len(objs) != 1:
            errors.append(f"{fname}: 物が {len(objs)} 個ある（beta_check.sh は 1 ファイルに 1 物だけを敷く）")
        for o in objs:
            name = o.get("name", fname)
            names.add(name)
            kind = f"building {o.get('type', '')}" if o["obj"] == "building" else o["obj"]
            if kind not in kinds:
                errors.append(f"{name}: beta_check.nut に {kind} の敷き方が無い")
                continue
            errors += [f"{name}: beta_check.nut の {t} に waytype={o.get('waytype')} が無い"
                       for t in NEEDS.get(kind, ()) if o.get("waytype") not in tables[t]]
    errors += [f"beta_check.nut の運び手が dat に無い: {n}" for n in sorted(carriers - names)]
    ways = {(o.get("name"), o.get("waytype")) for _, objs in items for o in objs if o["obj"] == "way"}
    errors += [f"beta_check.nut の CARRIER の {wt} の運び手が、その waytype の way でない: {n}"
               for wt, n in tables["CARRIER"].items() if (n, wt) not in ways]
    elevated = parse_elevation(nut)
    if elevated is None:
        errors.append("beta_check.nut の check_way の高さの分岐（条件 ? ELEV_UP : 0）が読めない")
    else:
        for fname, objs in items:
            for o in objs:
                if o["obj"] != "way":
                    continue
                st, wt = int(o.get("system_type") or "0"), o.get("waytype")  # 無い・空は 0（beta_check.sh と同じ）
                want = st == 1 and wt != "air"
                if elevated(st, wt) != want:
                    errors.append(f"{o.get('name', fname)}: beta_check.nut の check_way が waytype={wt}・system_type={st} の way を"
                                  f"{'地面' if want else '高架（ELEV_UP）'}で読む（正しくは{'高架（ELEV_UP）' if want else '地面'}）")
    crossings = [o.get("name", "") for _, objs in items for o in objs if o["obj"] == "crossing"]
    if crossings and not seps:
        errors.append("beta_check.nut の check_crossing の名前の分け目が読めない")
    elif crossings:
        way_types = dict(ways)
        for name in crossings:
            errors += check_crossing(name, seps, fixed, way_types, tables["WT"], '"sidewalk_road"' in nut)
    for _, objs in items:
        for o in objs:
            if o["obj"] != "way-object":
                continue
            name, wt = o.get("name", ""), o.get("waytype")
            if ELECTRIC_NAME.search(name) and o.get("own_waytype") != "electrified_track":
                errors.append(f"{name}: 電化の名前だが own_waytype={o.get('own_waytype')}（electrified_track でない）")
            if wt not in tables["CARRIER"]:
                continue  # 上で出している
            # beta_check.nut の check_wayobj と同じ順で運び手を選ぶ
            carrier = tables["CARRIER"][wt] + ("_old" if "_old" in name else "")
            for owt, word, other in tables["OVERRIDE"]:
                if wt == owt and word in name:
                    carrier = other
            if (carrier, wt) not in ways:
                errors.append(f"{name}: beta_check.nut の運び手 {carrier} が waytype={wt} の way でない")
    return errors


def check_layout(items, nut, count_lib):
    """way などの列・トンネルの列・物を数える範囲の位置が重ならないか。敷く物は PAKS で減るので、dat の全部で数えれば足りる側になる"""
    code = "\n".join(line.split("//")[0] for line in nut.splitlines())
    v = {}
    for name in ("OX", "OY", "ROW", "MAX_Y", "COL_DX", "TUNNEL_DX"):
        m = re.search(rf"^local [^\n]*\b{name} = (\d+)", code, re.M)
        if not m:
            return [f"beta_check.nut の {name} が読めない"]
        v[name] = int(m[1])
    m = re.search(r"xmax=\$\{3:-(\d+)\}", count_lib)
    if not m:
        return ["count_lib.sh の数える範囲（xmax の既定）が読めない"]
    xmax = int(m[1])
    n = sum(1 for _, objs in items for o in objs if o["obj"] != "tunnel" and o.get("name") not in TUNNEL_ONLY_WAYS)
    rows = (v["MAX_Y"] - v["OY"]) // v["ROW"]
    cols = -(-n // rows)
    way_east = v["OX"] + cols * v["COL_DX"] - 1
    tunnel_west = v["OX"] + v["TUNNEL_DX"]
    tunnel_east = tunnel_west + 6  # check_tunnel が使うのは x+2〜x+6
    errors = []
    if way_east >= tunnel_west:
        errors.append(f"beta_check.nut の way の列（{cols} 列、東端 x={way_east}）がトンネルの列（x={tunnel_west}〜）に重なる")
    if tunnel_east >= xmax - 8:
        errors.append(f"beta_check.nut のトンネルの列（東端 x={tunnel_east}）が物を数える範囲（x<{xmax}）の端の 8 タイルより東")
    return errors


WATER_SUFFIXES = ("_canal_fast", "_canal", "_ditch")  # 水路の踏切の名前の終わり（長い物を先に）


def check_crossing(name, seps, fixed, way_types, wt_table, sidewalk=False):
    """踏切 1 つを beta_check.nut の check_crossing と同じ分け方で見る。way_types は {way の名前: waytype}"""
    prefix = "ami_crossing_"
    rest = name[len(prefix):]
    suffix = next((s for s in WATER_SUFFIXES if rest.endswith(s)), None)
    if name.startswith(prefix) and suffix:  # 水路の踏切: 相手の way（名前の前半）が dat にあり、beta_check.nut が扱う
        other = rest[:-len(suffix)]
        land = "ami_" + ("sidewalk_road" if other == "road_sidewalk" and sidewalk else other)
        errors = [] if suffix in seps else [f"{name}: beta_check.nut の check_crossing が水路の踏切（{suffix}）を扱わない"]
        return errors + ([] if land in way_types else [f"{name}: 交わる way の dat が無い: {land}"])
    cut = next((c for c in (rest.find(s) for s in seps) if c >= 0), None)
    if not name.startswith(prefix) or cut is None:
        return [f"{name}: beta_check.nut が踏切の名前を分けられない（{prefix}<way>_<way>、分け目は {' '.join(seps)}）"]
    other = rest[cut + 1:]
    if other == "road_sidewalk" and sidewalk:  # 歩道の踏切（#1373）: 名前の語は road_sidewalk で、way は道路の属性の歩道
        other = "sidewalk_road"
    ways = ["ami_" + rest[:cut], "ami_" + other]
    errors = [f"{name}: 交わる way の dat が無い: {w}" for w in ways if w not in way_types]
    errors += [f"{name}: beta_check.nut は {w} を {c} で読むが、waytype={way_types[w]}"
               for w, c in zip(ways, fixed) if w in way_types and wt_table.get(way_types[w]) != c]
    return errors


def self_test():
    nut = ('local CARRIER = {track = "ami_a"};\nlocal DEPOT_OBJ = {track = mo_depot_rail};\nlocal WT = {track = wt_rail};\n'
           'local EXT_STOP = {track = "ami_a"};\nif (obj == "building" && it[4] == "extension") r = 6;\n'
           'if (obj == "way") r = 1;\nelse if (obj == "way-object") r = 2;\n'
           'else if (obj == "building" && it[4] == "depot") r = 3;\nelse if (obj == "building" && it[4] == "stop") r = 4;\n'
           'local OVERRIDE = [["track", "sub", "ami_a"]];\n'
           'function check_crossing(n, x, y) {\n  local cut = rest.find("_road_");\n  cut = rest.find("_rail_");\n'
           '  local a = t.get_way(td.get_waytype());\n  local b = t.get_way(rd.get_waytype());\n}\n'
           'if (obj == "crossing") r = 5;\n'
           'function check_way(n, wt, st, x, y) {\n  local t = at(x + 2, y, st == 1 && wt != "air" ? ELEV_UP : 0);\n}\n')

    def items(*objs):
        return [(f"{o['name']}.dat", [o]) for o in objs]

    way = {"obj": "way", "name": "ami_a", "waytype": "track"}
    depot = {"obj": "building", "name": "d", "type": "depot", "waytype": "track"}
    wayobj = {"obj": "way-object", "name": "o", "waytype": "track"}
    stop = {"obj": "building", "name": "s", "type": "stop", "waytype": "track"}
    bad = {
        "知らない waytype の way": (items(way, {**way, "name": "m", "waytype": "maglev_track"}), nut),
        "運び手の無い way-object": (items(way, {**wayobj, "waytype": "maglev_track"}), nut),
        "運び手の無い操車場": (items(way, {**stop, "waytype": "maglev_track"}), nut),
        "DEPOT_OBJ だけの抜け": (items(way, depot), nut.replace("DEPOT_OBJ = {track", "DEPOT_OBJ = {road")),
        "運び手の waytype が表のキーと違う": (items({**way, "waytype": "road"}), nut.replace("WT = {track", "WT = {road = wt_road, track")),
        "運び手の無い車庫": (items(way, {**depot, "waytype": "maglev_track"}), nut),
        "知らない type の建物": (items(way, {**depot, "type": "cur"}), nut),
        "知らない obj": (items(way, {"obj": "tunnel", "name": "t", "waytype": "track"}), nut),
        "運び手の名前が dat に無い": (items({**way, "name": "ami_b"}), nut),
        "1 ファイルに 2 物": ([("two.dat", [way, {**way, "name": "ami_c"}])], nut),
        "表が読めない": (items(way), nut.replace("local WT = ", "local WT2 = ")),
        "OVERRIDE が読めない": (items(way), nut.replace("local OVERRIDE = ", "local OVERRIDE2 = ")),
    }
    # 別の理由の誤りで通らないように、出る誤りの文も見る
    road = {**way, "name": "ami_r", "waytype": "road"}
    old = {**way, "name": "ami_a_old"}
    catenary = {**wayobj, "name": "o_catenary", "own_waytype": "electrified_track"}
    expected = {
        "差し替えの運び手の waytype が違う": ("運び手 ami_r が", items(way, road, {**wayobj, "name": "o_sub"}),
                                    nut.replace('"sub", "ami_a"', '"sub", "ami_r"').replace("WT = {track", "WT = {road = wt_road, track")),
        "_old の運び手が無い": ("運び手 ami_a_old が", items(way, {**wayobj, "name": "o_old"}), nut),
        "電化の名前で own_waytype が違う": ("電化の名前", items(way, {**catenary, "own_waytype": "track"}), nut),
        "停留所の無い付属の建物": ("EXT_STOP に waytype=road", items({**way, "waytype": "road"}, {**depot, "type": "extension", "waytype": "road"}),
                        nut.replace("WT = {track", "WT = {road = wt_road, track").replace('CARRIER = {track', 'CARRIER = {road = "ami_a", track')),
    }
    # 踏切（#777）。nut_before は #765 の直し前の形（_road_ だけで分け、wt_rail・wt_road で読む）
    wt_nut = nut.replace("WT = {track = wt_rail", "WT = {road = wt_road, narrow = wt_narrow, track = wt_rail")
    nut_before = wt_nut.replace('  cut = rest.find("_rail_");\n', "").replace("t.get_way(td.get_waytype())", "t.get_way(wt_rail)").replace("t.get_way(rd.get_waytype())", "t.get_way(wt_road)")
    canal_nut = wt_nut.replace('  local cut = rest.find("_road_");\n', '  local canal = rest.slice(rest.len() - 6) == "_canal";\n  local cut = canal ? 1 : rest.find("_road_");\n')
    rail = {**way, "name": "ami_rail_b"}
    road_x = {**way, "name": "ami_road_x", "waytype": "road"}
    narrow = {**way, "name": "ami_narrow_x", "waytype": "narrow"}
    road_n = {**way, "name": "ami_road_n", "waytype": "narrow"}
    ways = (way, rail, road_x, narrow, road_n)

    def crossing(rest):
        return {"obj": "crossing", "name": f"ami_crossing_{rest}"}

    by_road, by_rail = crossing("rail_b_road_x"), crossing("narrow_x_rail_b")
    sidewalk, walk_way = crossing("rail_b_road_sidewalk"), {**road_x, "name": "ami_sidewalk_road"}  # 歩道の踏切（#1373）
    walk_nut = wt_nut.replace("  local a = t.get_way", '  if (other == "road_sidewalk") other = "sidewalk_road";\n  local a = t.get_way')
    expected.update({
        "#765 直し前の nut は軽便×線路の名前を分けられない": ("名前を分けられない", items(*ways, by_rail), nut_before),
        "#765 直し前の nut は軽便×道路を wt_rail で読む": ("ami_narrow_x を wt_rail で読む", items(*ways, crossing("narrow_x_road_x")), nut_before),
        "決まった waytype の読みに 2 本目が合わない": ("ami_road_n を wt_road で読む", items(*ways, crossing("rail_b_road_n")), nut_before),
        "踏切の 1 本目の way が無い": ("way の dat が無い: ami_rail_z", items(*ways, crossing("rail_z_road_x")), wt_nut),
        "踏切の 2 本目の way が無い": ("way の dat が無い: ami_road_y", items(*ways, crossing("rail_b_road_y")), wt_nut),
        "踏切の相手が way でない": ("way の dat が無い: ami_rail_o", items(*ways, {**wayobj, "name": "ami_rail_o"}, crossing("narrow_x_rail_o")), wt_nut),
        "頭が ami_crossing_ でない": ("名前を分けられない", items(*ways, {**by_rail, "name": "ami_cross_narrow_x_rail_b"}), wt_nut),
        "踏切の分け目が読めない": ("分け目が読めない", items(*ways, by_rail), wt_nut.replace("rest.find", "rest.search")),
        "歩道の踏切を扱わない nut": ("way の dat が無い: ami_road_sidewalk", items(*ways, walk_way, sidewalk), wt_nut),
        "歩道の踏切の道の dat が無い": ("way の dat が無い: ami_sidewalk_road", items(*ways, sidewalk), walk_nut),
        "水路の踏切（#1056）を扱わない nut": ("水路の踏切（_canal）を扱わない", items(*ways, crossing("rail_b_canal")), wt_nut),
        "水路の踏切の相手の way が無い": ("way の dat が無い: ami_rail_z", items(*ways, crossing("rail_z_canal")), canal_nut),
    })
    # check_way の高さの分岐（#844・#870）。runway は地面、elev は高架で読む
    runway = {**way, "name": "ami_runway", "waytype": "air", "system_type": "1"}
    elev = {**way, "name": "ami_a_elev", "system_type": "1"}
    air_nut = nut.replace("WT = {track", "WT = {air = wt_air, track")
    heights = items(way, runway, elev)
    cond = 'st == 1 && wt != "air"'
    expected.update({
        "air を除かない分岐は滑走路を高架で読む": ("ami_runway: beta_check.nut の check_way", heights, air_nut.replace(cond, "st == 1")),
        "高架を地面で読む分岐": ("ami_a_elev: beta_check.nut の check_way", heights, air_nut.replace(cond, "st == 2")),
        "地面の way を高架で読む分岐": ("ami_a: beta_check.nut の check_way", heights, air_nut.replace(cond, 'wt != "air"')),
        "高さの分岐の書き方が違う": ("高さの分岐", heights, air_nut.replace("? ELEV_UP : 0", "? 0 : ELEV_UP")),
        "高さの条件に知らない語": ("高さの分岐", heights, air_nut.replace(cond, "is_elevated(st, wt)")),
        "check_way が無い": ("高さの分岐", heights, air_nut.replace("function check_way(", "function check_way2(")),
        "|| で air を除かない": ("ami_runway: beta_check.nut の check_way", heights,
                          air_nut.replace(cond, 'st == 1 || wt != "air"')),
    })
    good = items(way, old, wayobj, catenary, {**wayobj, "name": "o_sub"}, {**wayobj, "name": "o_old"}, depot, stop,
                 rail, road_x, narrow, by_road, by_rail)
    errors = [f"正しい物で誤り: {e}" for e in check(good, wt_nut)]
    for c in (cond, 'wt != "air" && (st == 1 || st == 1)'):  # || と括弧の読み
        errors += [f"高さの正しい分岐 {c} で誤り: {e}" for e in check(heights, air_nut.replace(cond, c))]
    errors += [f"水路の踏切で誤り: {e}" for e in check(items(*ways, crossing("rail_b_canal")), canal_nut)]
    errors += [f"歩道の踏切で誤り: {e}" for e in check(items(*ways, walk_way, sidewalk), walk_nut)]
    # 直し前の nut でも在来×道路は敷ける
    errors += [f"直し前の nut の在来×道路で誤り: {e}" for e in check(items(*ways, by_road), nut_before)]
    errors += [f"見逃した: {label}" for label, args in bad.items() if not check(*args)]
    errors += [f"見逃した: {label}" for label, (text, *args) in expected.items() if not any(text in e for e in check(*args))]
    with tempfile.TemporaryDirectory() as d:  # dat の読み: --- を忘れた 2 物は 2 個、物の無い dat は 0 個で出し、提供用の dat は除く
        os.mkdir(os.path.join(d, "src"))
        for fname, text in (("a.dat", "obj=way\nname=a\nsystem_type=1\nobj=way\nname=b\n"), ("empty.dat", "# x\n"), (DONOR_DAT, "obj=way\n")):
            with open(os.path.join(d, "src", fname), "w", encoding="utf8") as f:
                f.write(text)
        read = dat_items(d)
        counts = [(fname, len(objs)) for fname, objs in read]
        if counts != [("a.dat", 2), ("empty.dat", 0)]:
            errors.append(f"dat の物の数え方が違う: {counts}")
        elif read[0][1][0].get("system_type") != "1":  # 読み落とすと、高さの分岐の確認が全部の way を地面と見て素通りする
            errors.append("dat の system_type を読んでいない")
    layout = "local OX = 20, OY = 20, ROW = 4;\nlocal MAX_Y = 500, COL_DX = 12;\nlocal TUNNEL_DX = 150, TUNNEL_ROW = 8;\n"
    lib = "local port=$1 xmax=${3:-200}\n"
    many = items(*[{**way, "name": f"w{i}"} for i in range(481)])  # 5 列
    errors += [f"正しい列の位置で誤り: {e}" for e in check_layout(many, layout, lib)]
    for label, word, text, count in (("way の列がトンネルの列に重なる", "に重なる", layout.replace("= 150", "= 40"), lib),
                                     ("トンネルの列が数える範囲の外", "数える範囲", layout.replace("= 150", "= 200"), lib),
                                     ("列の定数が読めない", "COL_DX が読めない", layout.replace("COL_DX", "COL_DX2"), lib),
                                     ("数える範囲が読めない", "count_lib.sh", layout, "")):
        if not any(word in e for e in check_layout(many, text, count)):
            errors.append(f"見逃した: {label}")
    # 境界の両側（481 本は 5 列で東端 x=79、数える範囲は x=192 の手前まで）と、トンネルの物を列に数えないこと
    under = items(*[{**way, "name": f"w{i}"} for i in range(480)], {"obj": "tunnel", "name": "t"}, {**way, "name": "ami_power_275_under"})
    for label, want, data, dx in (("way の列のすぐ東は通す", True, many, 60), ("way の列と 1 タイル重なる", False, many, 59),
                                  ("数える範囲の端は通す", True, many, 165), ("数える範囲の端に 1 タイル入る", False, many, 166),
                                  ("トンネルと地下の way は way の列に数えない", True, under, 48)):
        if (not check_layout(data, layout.replace("= 150", f"= {dx}"), lib)) != want:
            errors.append(f"列の位置の判定が違う: {label}")
    if errors:
        sys.exit("[check_beta] self-test 失敗: " + " / ".join(errors))
    print(f"[check_beta] self-test ok（見つける {len(bad) + len(expected) + 6}）")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--nut", default=NUT, help="比べる beta_check.nut（直す前の版で落ちるかを確かめるとき）")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    items = dat_items()
    if not items:
        sys.exit("[check_beta] dat が 1 つも読めない")
    with open(args.nut, encoding="utf8") as f:
        nut = f.read()
    with open(COUNT_LIB, encoding="utf8") as f:
        errors = check(items, nut) + check_layout(items, nut, f.read())
    if errors:
        sys.exit("[check_beta] 失敗:\n  " + "\n  ".join(errors))
    print(f"[check_beta] ok（dat の物 {len(items)}、beta_check.nut の敷き方と表がそろっている）")


if __name__ == "__main__":
    main()
