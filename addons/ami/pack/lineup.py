"""AMI の物の一覧を src/ の dat から作る（アドオンのディレクトリで `python -X utf8 pack/lineup.py`。#138）。

    python -X utf8 pack/lineup.py                                # 引数なしは build.py の KINDS の種類別の pak の全部の一覧を標準出力へ（txt の表）
    python -X utf8 pack/lineup.py --paks ami_rail ami_road -o work/lineup.txt
    python -X utf8 pack/lineup.py --format html -o work/lineup.html
    python -X utf8 pack/lineup.py --check                        # 全部の dat から作れ、種類別の pak で全部を一度ずつ覆うか（check.sh）
    python -X utf8 pack/lineup.py --self-test                    # dat の読み（1 ファイル 1 物・提供用の dat を除く）の確かめ

手で書かず dat から作るので、一覧は dat と必ず一致する。どの dat がどの pak に入るかは build.py の KINDS（名前の頭）と belongs（旧描画位置の物は ami_rail_old.pak だけ。#26）。
release.py は zip を作るときに、選んだ pak の分の一覧（txt）を ami_lineup.txt として入れる。
列: 名前・日本語の名前（release/text/ja_ami.tab から。末尾の「（AMI）」と説明は省く。#1047）・種類・最高速度（km/h）・購入費（cr）・維持費（cr/月）・登場年。dat の cost・maintenance は 1/100 cr なので 100 で割る（roadsign の cost は cr 単位なのでそのまま。#122）。
知らない名前（blender/catalog.py の NAME_KINDS に無い）と知らない obj があれば止まる（新しい種類を足したら NAME_KINDS か kind_label を直す）。
"""
import argparse
import html
import os
import re
import sys
import tempfile
import unicodedata

from build import KINDS, belongs
import catalog  # build が blender/ を import の探す先に入れる（下の check_lib も同じ）
from check_lib import DONOR_DAT, dat_blocks, dat_files, is_hidden_way

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # アドオンのディレクトリ
SRC = os.path.join(HERE, "src")
JA_TAB = os.path.join(HERE, "release", "text", "ja_ami.tab")

WAYTYPES = {
    "track": "線路",
    "road": "道路",
    "tram_track": "路面軌道",
    "water": "運河",
    "monorail_track": "モノレール",
    "maglev_track": "リニア",
    "narrowgauge_track": "狭軌",
    "air": "空港",
    "power": "送電線",
}
OBJ_ORDER = ("way", "bridge", "tunnel", "way-object", "crossing", "building", "vehicle")
MARK = re.compile(r"(?:\\n)*(?:（AMI。?([^）]*)）|\s*\(AMI[,;.]?([^)]*)\))")  # 訳の名前の印。1・2 番目は説明（日本語・英語）
COLUMNS = ("名前", "日本語の名前", "種類", "最高速度", "購入費", "維持費", "登場年")
NOTE = (
    "この一覧はアドオンの定義（dat）から自動で作っています。最高速度は km/h、購入費は cr、維持費は cr/月です。"
    "壁・柵・電柱・橋脚・歩道・盛土・路面表示・転車台・車庫・空港の道・料金所・ロープウェイの駅は速度の欄を空けています。ゴンドラと新交通の車両の維持費の欄は空けています（走行費は 1 km ごとに掛かります）。踏切の最高速度は「道路/線路」の順です。"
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
    kind = catalog.name_kind(name)  # 表に無い名前は失敗する（#751）
    if kind.label:  # 名前で呼び方が決まる物
        label = kind.label.format(wt=wt)
        if t == "way" and o.get("system_type") == "1" and o.get("waytype") != "air":  # air の 1 は滑走路（#844）
            label += "（高架）"
        if t == "way-object" and "{wt}" in kind.label and o.get("own_waytype") == "electrified_track":
            label += "（架線つき）"  # 壁・トンネルの内壁
        return label
    if t == "way":
        if o.get("system_type") == "1" and o.get("waytype") != "air":
            return wt + "（高架）"
        if o.get("system_type") == str(catalog.UNDERGROUND_SYSTEM_TYPE):
            return wt + "（地下）"
        return wt + ("（基盤）" if "_base_" in o.get("name", "") else "")
    if t == "bridge":
        return f"{wt}の橋"
    if t == "tunnel":
        return f"{wt}のトンネル"
    if t == "crossing":
        return f"踏切（{waytype(o.get('waytype[0]', ''))}×{waytype(o.get('waytype[1]', ''))}）"
    if t == "building" and o.get("type") == "depot":
        return f"{wt}の車庫"
    if t == "building" and o.get("type") == "stop":
        return f"{wt}の操車場"  # 荷を扱わない駅の建物（ami_rail_yard。#115）
    if t == "roadsign":
        return "道路標識"
    raise ValueError(f"{o.get('name')}: 知らない obj（{t} {o.get('type', '')}）。blender/catalog.py の NAME_KINDS か lineup.py の kind_label に足す")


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
    if t in ("way-object", "building", "roadsign") or not catalog.name_kind(o.get("name", "")).speed:
        return ""
    return o.get("speed" if t == "vehicle" else "topspeed", "")


def ja_names(path=JA_TAB):
    with open(path, encoding="utf8") as f:
        return ja_names_from(f.read())


def tab_texts(text):
    """訳の表（ja_ami.tab・en_ami.tab）→ {dat の名前: (見える名前, 説明)}。訳の行は「キー」の次の行。名前の印「（AMI）」と、説明つきの印「（AMI。…）」・「(AMI, …)」を名前から外し、
    「…」を説明として返す（無ければ空）。印を 2 行目に置いた建物の訳の改行（\\n\\n。#1496）も省く"""
    lines = text.replace("\r\n", "\n").split("\n")[1:]
    out = {}
    for key, value in zip(lines[::2], lines[1::2]):
        m = MARK.search(value)
        out[key] = (MARK.sub("", value), (m[1] or m[2] or "").strip() if m else "")
    return out


def ja_names_from(text):
    """{dat の名前: 遊ぶ人に見える日本語の名前}。説明つきの印の説明は長く、一覧の列が広がるので省く"""
    return {key: name for key, (name, _) in tab_texts(text).items()}


def row(o, ja):
    if o["name"] not in ja:
        raise ValueError(f"{o['name']}: release/text/ja_ami.tab に日本語の名前が無い")
    return (
        o["name"],
        ja[o["name"]],
        kind_label(o),
        speed(o),
        money(o.get("cost")) if o.get("obj") != "roadsign" else f"{int(o['cost']):,}",  # roadsign の cost は cr 単位（way-addon.md の 5 章）
        money(o.get("maintenance")),
        o.get("intro_year", ""),
    )


def pak_objs(pak, src=SRC):
    """pak の名前（拡張子なし）に入る物（read_dat の形）。並びは種類（OBJ_ORDER）、名前の順。分岐の追加画像の提供用の dat は dat_files が除く"""
    if pak != "ami" and pak + ".pak" not in KINDS:
        raise ValueError(f"知らない pak: {pak}（build.py の KINDS）")
    objs = []
    for path in dat_files(src):
        if belongs(pak + ".pak", os.path.splitext(os.path.basename(path))[0]):
            o = read_dat(path)
            if "name" not in o:
                raise ValueError(f"{path}: name が無い")
            if not is_hidden_way(o):
                objs.append(o)
    objs.sort(key=lambda o: (OBJ_ORDER.index(o["obj"]) if o.get("obj") in OBJ_ORDER else len(OBJ_ORDER), o["name"]))
    return objs


def pak_rows(pak, src=SRC, ja=None):
    """pak の名前（拡張子なし）に入る物の行（pak_objs の順）"""
    ja = ja_names() if ja is None else ja
    return [row(o, ja) for o in pak_objs(pak, src)]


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
        ja = {"ami_rail_t": "線路Ｔ", "ami_rail_u": "線路Ｕ"}
        rows = pak_rows("ami_rail", d, ja)
        want = [("ami_rail_t", "線路Ｔ", "線路", "100", "123", "1", "1900")]
        if rows != want:
            errors.append(f"物の行が合わない（提供用の dat が入る・費用の割り算が違う）: {rows}")
        if pak_rows("ami", d, ja) != want:
            errors.append("全部入りに提供用の dat が入る")
        put("ami_rail_two.dat", "obj=way\nname=ami_rail_a\n---\nobj=way\nname=ami_rail_b\n")
        try:
            pak_rows("ami_rail", d, ja)
            errors.append("1 つの dat に物が 2 つあっても止まらない")
        except ValueError:
            pass
        os.remove(os.path.join(d, "ami_rail_two.dat"))
        put("ami_rail_noname.dat", "obj=way\nwaytype=track\n")
        try:
            pak_rows("ami_rail", d, ja)
            errors.append("name の無い dat で止まらない")
        except ValueError:
            pass
        os.remove(os.path.join(d, "ami_rail_noname.dat"))
        put("ami_rail_nojp.dat", "obj=way\nname=ami_rail_nojp\nwaytype=track\n")
        try:
            pak_rows("ami_rail", d, ja)
            errors.append("日本語の名前の無い物で止まらない")
        except ValueError:
            pass
        if ja_names_from("§#\nami_a\nあ（AMI）\nami_b\nい（AMI。説明）\nami_c\nう（3 台）\\n\\n（AMI）\n") != {"ami_a": "あ", "ami_b": "い", "ami_c": "う（3 台）"}:
            errors.append("日本語の名前の印の取り方が違う")
    under = {"obj": "way", "name": "ami_rail_u", "waytype": "track", "system_type": str(catalog.UNDERGROUND_SYSTEM_TYPE)}
    if not kind_label(under).endswith("（地下）"):
        errors.append(f"地下の way の種類に「（地下）」が付かない: {kind_label(under)}")
    runway = {"obj": "way", "name": "ami_runway_large", "waytype": "air", "system_type": "1"}
    if "高架" in kind_label(runway):
        errors.append(f"滑走路（air の system_type=1）が高架と表示される: {kind_label(runway)}")
    try:
        kind_label({"obj": "way", "name": "ami_nothing", "waytype": "track"})
        errors.append("表に無い名前で止まらない")
    except ValueError:
        pass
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
    right = (False, False, False, True, True, True, True)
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
            cells = "".join(f'<td{" class=n" if i >= 3 else ""}>{e(c)}</td>' for i, c in enumerate(r))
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
