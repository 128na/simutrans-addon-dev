"""AMI の物の一覧を src/ の dat から作る（アドオンのディレクトリで `python -X utf8 pack/lineup.py`。#138）。

    python -X utf8 pack/lineup.py                                # 引数なしは build.py の KINDS の種類別の pak の全部の一覧を標準出力へ（txt の表）
    python -X utf8 pack/lineup.py --paks ami_rail ami_road -o work/lineup.txt
    python -X utf8 pack/lineup.py --format html -o work/lineup.html
    python -X utf8 pack/lineup.py --check                        # 全部の dat から作れ、種類別の pak で全部を一度ずつ覆うか（check.sh）
    python -X utf8 pack/lineup.py --self-test                    # dat の読み（1 ファイル 1 物・提供用の dat を除く）の確かめ

手で書かず dat から作るので、一覧は dat と必ず一致する。どの dat がどの pak に入るかは build.py の KINDS（名前の頭）と belongs（旧描画位置の物は ami_rail_old.pak だけ。#26）。
release.py は zip を作るときに、選んだ pak の分の一覧（txt）を ami_lineup.txt として入れる。
列: 名前・種類・最高速度（km/h）・購入費（cr）・維持費（cr/月）・登場年。dat の cost・maintenance は 1/100 cr なので 100 で割る（roadsign の cost は cr 単位なのでそのまま。#122）。
知らない obj があれば止まる（新しい種類を足したら KIND_LABELS を直す）。
"""
import argparse
import html
import os
import sys
import tempfile
import unicodedata

from build import KINDS, belongs
import catalog  # build が blender/ を import の探す先に入れる（下の check_lib も同じ）
from check_lib import DONOR_DAT, dat_blocks, dat_files

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # アドオンのディレクトリ
SRC = os.path.join(HERE, "src")

WAYTYPES = {
    "track": "線路",
    "road": "道路",
    "tram_track": "路面軌道",
    "water": "運河",
    "monorail_track": "モノレール",
    "maglev_track": "リニア",
    "narrowgauge_track": "狭軌",
}
# 別の waytype を借りている物（橋脚・盛土・路面表示は路面軌道、歩道と歩道の柵は運河。iss と同じ作り）。名前の頭で種類を出し、速度の欄は空ける。
# 高架（system_type=1）の way には「（高架）」を足す。上から順に当てる
SPECIAL = {
    "ami_pier_rail": "線路の橋脚",
    "ami_pier_road": "道路の橋脚",
    "ami_road_floor_elev": "分岐・合流の床",
    "ami_sidewalk": "歩道",
    "ami_wall_sidewalk_": "歩道の柵",
    "ami_embankment_": "盛土",
    "ami_mark_": "路面表示",
    "ami_stayed_": "斜張橋の飾り",  # 斜張橋に見せる way（#382）。リニアの高架の way を借りる。速さ 1
    "ami_rail_turntable": "転車台・遷車台",  # 道路の way（iss と同じ。#314）。速さ 65535 は自動で選ばれないための値なので、速度の欄は空ける
}
OBJ_ORDER = ("way", "bridge", "tunnel", "way-object", "crossing", "building")
COLUMNS = ("名前", "種類", "最高速度", "購入費", "維持費", "登場年")
NOTE = (
    "この一覧はアドオンの定義（dat）から自動で作っています。最高速度は km/h、購入費は cr、維持費は cr/月です。"
    "壁・柵・電柱・橋脚・歩道・盛土・路面表示・転車台・車庫は速度の欄を空けています。踏切の最高速度は「道路/線路」の順です。"
)


def read_dat(path):
    """dat の物のキーと値（キーは小文字）。AMI の dat は 1 ファイルに 1 つの物。2 つ目の物があれば止まる（一覧から黙って落とさない）。
    read_dats は使わない: 最初の区切りより前だけを読み、その後に obj= があれば止まる（区切りが先頭にある dat も止まる）。
    同じキーは先の値を取る"""
    first, *rest = [[(k.strip().lower(), v.strip()) for k, v in block] for block in dat_blocks(path)]
    if any(k == "obj" for block in rest for k, _ in block):
        raise ValueError(f"{os.path.basename(path)}: 1 つの dat に物が 2 つ以上ある（lineup.py は 1 つずつを前提にしている）")
    obj = {}
    for k, v in first:
        obj.setdefault(k, v)
    return obj


def waytype(v):
    return WAYTYPES.get(v, v)


def kind_label(o):
    """遊ぶ人向けの種類の名前。旧描画位置（SIS に合う。#26）の物は「（旧位置）」を足す"""
    return _kind_label(o) + ("（旧位置）" if catalog.is_old(o.get("name", "")) else "")


def _kind_label(o):
    t = o.get("obj")
    wt = waytype(o.get("waytype", ""))
    name = o.get("name", "")
    if t == "way-object" and name.startswith("ami_tunnel_"):  # トンネルの内壁（#688）
        own = o.get("own_waytype", "")
        return f"{wt}のトンネルの内壁" + ("（架線つき）" if own == "electrified_track" else "")
    if t == "way-object" and name.endswith("_divider"):
        return "中央分離帯"  # 道路の壁の版（ami_wall_road_<版>_divider。#118）
    if t == "way-object" and name.startswith("ami_monorail") and name.endswith("_power"):
        # モノレールの電化（#116）。見た目が合うのは、それぞれの方式の way の上
        return "モノレールの電化（" + ("懸垂式用" if "_suspended_" in name else "跨座式用") + "）"
    if t == "way-object" and name == "ami_tram_catenary":
        return "路面軌道の架線"  # #376。道具は線路の way-object の一覧に出る（本体が tram_track を track として読む）
    if t == "way-object" and name == "ami_maglev_guide":
        return "リニアのガイド（電化）"  # 超電導のガイド（#371）。own_waytype=electrified_track
    if t == "way-object" and name == "ami_maglev_tube_cover":
        return "リニアのチューブ"  # チューブ式のチューブ（#371）。電化しない
    if t == "way-object" and name.startswith("ami_road_pole_"):
        return "道路の電柱"  # #662（電化はしない）。歩道の電柱より先に当てる
    if t == "way-object" and "_pole" in name:
        # 歩道の電柱（ami_sidewalk_pole_<版>）と柵つきの電柱（ami_wall_sidewalk_<版>_pole。#120）。SPECIAL の歩道・歩道の柵より先に当てる
        return "柵つきの電柱" if name.startswith("ami_wall_") else "電柱"
    if t == "building" and name.startswith("ami_embankment_"):
        return "盛土の建物"  # 盛土の建物の版（#372）。SPECIAL の盛土の way より先に当てる
    for prefix, label in SPECIAL.items():
        if name.startswith(prefix):
            return label + ("（高架）" if t == "way" and o.get("system_type") == "1" else "")
    if t == "way" and name.startswith("ami_monorail_suspended"):  # 懸垂式モノレール（#116）。跨座式と見分ける
        return "懸垂式モノレール" + ("（高架）" if o.get("system_type") == "1" else "")
    if t == "way":
        if o.get("system_type") == "1":
            return wt + "（高架）"
        if o.get("system_type") == str(catalog.UNDERGROUND_SYSTEM_TYPE):
            return wt + "（地下）"
        return wt + ("（基盤）" if "_base_" in o.get("name", "") else "")
    if t == "bridge":
        return f"{wt}の橋"
    if t == "tunnel":
        return f"{wt}のトンネル"
    if t == "way-object":
        own = o.get("own_waytype", "")
        part = "壁" if name.startswith("ami_wall_") else "付属物"
        return f"{wt}の{part}" + ("（架線つき）" if own == "electrified_track" else "")
    if t == "crossing":
        return f"踏切（{waytype(o.get('waytype[0]', ''))}×{waytype(o.get('waytype[1]', ''))}）"
    if t == "building" and o.get("type") == "depot":
        return f"{wt}の車庫"
    if t == "building" and o.get("type") == "stop":
        return f"{wt}の操車場"  # 荷を扱わない駅の建物（ami_rail_yard。#115）
    if t == "roadsign":
        return "道路標識"
    raise ValueError(f"{o.get('name')}: 知らない obj（{t} {o.get('type', '')}）。lineup.py の kind_label に足す")


def money(v):
    if v is None:
        return ""
    try:
        n = int(v)
    except ValueError:
        raise ValueError(f"数でない費用: {v}") from None
    return f"{n // 100:,}" if n % 100 == 0 else f"{n / 100:,.2f}"


def speed(o):
    t = o.get("obj")
    if t == "crossing":
        return "/".join(o.get(f"speed[{i}]", "?") for i in (0, 1))
    if t in ("way-object", "building", "roadsign") or o.get("name", "").startswith(tuple(SPECIAL)):
        return ""
    return o.get("topspeed", "")


def row(o):
    return (
        o["name"],
        kind_label(o),
        speed(o),
        money(o.get("cost")) if o.get("obj") != "roadsign" else f"{int(o['cost']):,}",  # roadsign の cost は cr 単位（way-addon.md の 5 章）
        money(o.get("maintenance")),
        o.get("intro_year", ""),
    )


def pak_rows(pak, src=SRC):
    """pak の名前（拡張子なし）に入る物の行。並びは種類（OBJ_ORDER）、名前の順。分岐の追加画像の提供用の dat は dat_files が除く"""
    if pak != "ami" and pak + ".pak" not in KINDS:
        raise ValueError(f"知らない pak: {pak}（build.py の KINDS）")
    objs = []
    for path in dat_files(src):
        if belongs(pak + ".pak", os.path.splitext(os.path.basename(path))[0]):
            o = read_dat(path)
            if "name" not in o:
                raise ValueError(f"{path}: name が無い")
            objs.append(o)
    objs.sort(key=lambda o: (OBJ_ORDER.index(o["obj"]) if o.get("obj") in OBJ_ORDER else len(OBJ_ORDER), o["name"]))
    return [row(o) for o in objs]


def check_kinds():
    """種類別の pak の物を合わせると全部入り（ami）と同じになるか。どの KINDS にも当たらない dat があれば、その名前を返す"""
    every = {r[0] for r in pak_rows("ami")}
    parts = [r[0] for k in KINDS for r in pak_rows(k[:-4])]
    return sorted(every - set(parts)) + sorted({n for n in parts if parts.count(n) > 1})


def self_test():
    """dat の読み: 物の名前・費用が行になる、提供用の dat は一覧に入らない、1 つの dat に物が 2 つあれば止まる、名前が無ければ止まる"""
    errors = []
    with tempfile.TemporaryDirectory() as d:
        def put(fname, text):
            with open(os.path.join(d, fname), "w", encoding="utf8") as f:
                f.write(text)

        put("ami_rail_t.dat", "obj=way\nname=ami_rail_t\nwaytype=track\ntopspeed=100\ncost=12300\nmaintenance=100\nintro_year=1900\n")
        put(DONOR_DAT, "obj=way\nname=ami_rail_t__ex_donor\nwaytype=track\n---\nobj=way\nname=ami_rail_u__ex_donor\n")
        rows = pak_rows("ami_rail", d)
        want = [("ami_rail_t", "線路", "100", "123", "1", "1900")]
        if rows != want:
            errors.append(f"物の行が合わない（提供用の dat が入る・費用の割り算が違う）: {rows}")
        if pak_rows("ami", d) != want:
            errors.append("全部入りに提供用の dat が入る")
        put("ami_rail_two.dat", "obj=way\nname=ami_rail_a\n---\nobj=way\nname=ami_rail_b\n")
        try:
            pak_rows("ami_rail", d)
            errors.append("1 つの dat に物が 2 つあっても止まらない")
        except ValueError:
            pass
        os.remove(os.path.join(d, "ami_rail_two.dat"))
        put("ami_rail_noname.dat", "obj=way\nwaytype=track\n")
        try:
            pak_rows("ami_rail", d)
            errors.append("name の無い dat で止まらない")
        except ValueError:
            pass
    under = {"obj": "way", "name": "ami_rail_u", "waytype": "track", "system_type": str(catalog.UNDERGROUND_SYSTEM_TYPE)}
    if not kind_label(under).endswith("（地下）"):
        errors.append(f"地下の way の種類に「（地下）」が付かない: {kind_label(under)}")
    if errors:
        sys.exit("[lineup] self-test 失敗: " + " / ".join(errors))
    print("[lineup] self-test ok")


def width(s):
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)


def pad(s, w, right):
    sp = " " * (w - width(s))
    return sp + s if right else s + sp


def render_txt(title, sections):
    """sections: [(pak の名前, 行のリスト)]。全角を 2 桁として列をそろえる"""
    right = (False, False, True, True, True, True)
    allrows = [COLUMNS] + [r for _, rows in sections for r in rows]
    ws = [max(width(r[i]) for r in allrows) for i in range(len(COLUMNS))]
    out = [title, "", NOTE, ""]
    for pak, rows in sections:
        out.append(f"■ {pak}.pak（{len(rows)} 個）")
        out.append("  " + "  ".join(pad(c, ws[i], right[i]) for i, c in enumerate(COLUMNS)).rstrip())
        out.append("  " + "  ".join("-" * w for w in ws))
        for r in rows:
            out.append("  " + "  ".join(pad(c, ws[i], right[i]) for i, c in enumerate(r)).rstrip())
        out.append("")
    return "\n".join(out)


def render_html(title, sections):
    e = html.escape
    out = [
        "<!doctype html>",
        '<html lang="ja"><head><meta charset="utf-8">',
        f"<title>{e(title)}</title>",
        "<style>table{border-collapse:collapse}th,td{border:1px solid #ccc;padding:2px 6px}"
        "td.n{text-align:right}</style>",
        "</head><body>",
        f"<h1>{e(title)}</h1>",
        f"<p>{e(NOTE)}</p>",
    ]
    for pak, rows in sections:
        out.append(f"<h2>{e(pak)}.pak（{len(rows)} 個）</h2>")
        out.append("<table><thead><tr>" + "".join(f"<th>{e(c)}</th>" for c in COLUMNS) + "</tr></thead><tbody>")
        for r in rows:
            cells = "".join(f'<td{" class=n" if i >= 2 else ""}>{e(c)}</td>' for i, c in enumerate(r))
            out.append(f"<tr>{cells}</tr>")
        out.append("</tbody></table>")
    out.append("</body></html>")
    return "\n".join(out)


def lineup(paks, version=None, fmt="txt"):
    title = "AMI（AI Marunage Infrastructure）" + (f"{version} " if version else "") + "物の一覧"
    sections = [(p, pak_rows(p)) for p in paks]
    return (render_html if fmt == "html" else render_txt)(title, sections)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--paks", nargs="+", default=[k[:-4] for k in KINDS], help="pak の名前（拡張子なし）。ami は全部入り")
    ap.add_argument("--version", help="見出しに入れる版の名前")
    ap.add_argument("--format", choices=("txt", "html"), default="txt")
    ap.add_argument("-o", "--output", help="書き出すファイル（無ければ標準出力）")
    ap.add_argument("--check", action="store_true", help="全部の dat から作れることと、種類別の pak で全部の物を一度ずつ覆うことを確かめる（check.sh）")
    ap.add_argument("--self-test", action="store_true", help="dat の読みの確かめ（check.sh）")
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return
    if a.check:
        try:
            bad = check_kinds()
        except ValueError as err:
            sys.exit(f"[lineup] {err}")
        if bad:
            sys.exit("[lineup] 種類別の pak に入らないか、二重に入る物: " + " ".join(bad))
        print(f"[lineup] {len(pak_rows('ami'))} 個の物が種類別の pak に一度ずつ入る")
        return
    try:
        text = lineup(a.paks, a.version, a.format)
    except ValueError as err:
        sys.exit(f"[lineup] {err}")
    if a.output:
        os.makedirs(os.path.dirname(os.path.abspath(a.output)), exist_ok=True)
        with open(a.output, "w", encoding="utf8") as f:
            f.write(text)
        print(f"[lineup] {a.output}")
    else:
        print(text)


if __name__ == "__main__":
    main()
