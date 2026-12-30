"""公開ページの景観の見本（/ami/gallery/。#1824）を gallery/ の場面のデータから作る（アドオンのディレクトリで）。

    python -X utf8 pack/gallery_page.py -o <フォルダ>                 # index.html と画像を作る
    python -X utf8 pack/gallery_page.py --check                      # 一時のフォルダに作って確かめるだけ（check.sh）
    python -X utf8 pack/gallery_page.py --used <ログ> <テーマ>        # ingame/gallery_used.nut の返り値から gallery/<テーマ>/used.json を書く
    python -X utf8 pack/gallery_page.py --crop <撮った画像のフォルダ> <テーマ> <名前:左:上:幅:高さ> …   # 切り出して gallery/<テーマ>/<名前>.webp
    python -X utf8 pack/gallery_page.py --coverage                   # どのテーマにも載っていない物を pak ごとに数える

テーマは gallery/themes.json の順。gallery/<テーマ>/scene.json（題・説明・画像）と used.json（使った物。撮影の台本が地図から作る）を読む。
AMI の物の名前は dat と訳の表から引くので、used.json にある名前が dat から無くなると失敗する（改名の後は撮り直す）。
"""
import argparse
import html
import json
import os
import re
import shutil
import sys
import tempfile

from PIL import Image

import lineup
import lineup_page

HERE = lineup.HERE
GALLERY = os.path.join(HERE, "gallery")
TITLE = "AMI 景観の見本"
HOUSES = ("RES_", "COM_", "IND_")
# 風景に写らないので、数えない物（--coverage）。名前の判定と理由
OUT_OF_SIGHT = (
    (lambda n, pak: pak == "ami_rail_old.pak", "旧描画位置の版（古いアドオンの線路につなぐ用。見た目は今の版と同じ）"),
    (lambda n, pak: n.endswith("_under"), "地下の中だけで使う（地下用の道と洞道）"),
    (lambda n, pak: n.startswith(("ami_tunnel_box_", "ami_tunnel_shield_")), "トンネルの中の内壁"),
)


def used_from_log(text):
    """gallery_used.nut の返り値（"ok;種類|名前|画面の名前|数;…"）→ used.json の中身"""
    result = json.loads(text)["result"]
    if not result.startswith("ok;"):
        raise ValueError(f"used の返り値が ok でない: {result[:200]}")
    used = {"ami": set(), "pak128": set(), "houses": set(), "trees": set()}
    for rec in result[3:].split(";"):
        if not rec:
            continue
        kind, name, shown, _ = rec.split("|")
        if kind == "unknown":
            raise ValueError(f"名前の読めない物が画像に写っている: {name}")
        if kind == "crossing":
            used["ami"].add(crossing_name(*name.split("+")))
        elif name.startswith("ami_"):
            used["ami"].add(name)
        elif kind == "tree":
            used["trees"].add(name)
        elif name.startswith(HOUSES):
            used["houses"].add(name)
        else:
            used["pak128"].add(shown.strip().split("\n")[0] or name)   # 説明つきの名前は 1 行目だけ
    return {k: sorted(v) for k, v in used.items()}


def crossing_name(first, second):
    """踏切（道と水路の暗渠を含む）の道 2 本の名前（狭軌・線路・道路・水路の順）→ AMI の踏切の名前。速さが道と同じ踏切を本体が選ぶ（pak128 の踏切に同じ速さの組は無い）。
    木まくらぎの線路は専用の踏切が無く（catalog.RAIL_WOOD）、速さの近い砕石の物が選ばれる。線路と歩道の踏切は、道路の属性の歩道（`_road`）なら歩行者専用踏切（水路の属性の歩道は跳ね橋になるので、ここでは名前を組み立てない。
    ただし狭軌は、水路の属性の歩道でも歩行者専用踏切 `_water_sidewalk`。#1952）"""
    if first == "ami_rail_wood":
        first = "ami_rail_ballast"
    if second.startswith("ami_sidewalk") and second.endswith("_road"):
        second = "ami_road_sidewalk"
    elif first.startswith("ami_narrow_") and second.startswith("ami_sidewalk"):
        return f"ami_crossing_{first[4:]}_water_sidewalk"
    if not (first.startswith(("ami_narrow_", "ami_rail_", "ami_road_")) and second.startswith(("ami_rail_", "ami_road_", "ami_canal_"))):
        raise ValueError(f"AMI の踏切の名前を組み立てられない: {first} と {second}")
    # 景観の運河の踏切は運河の名前の踏切になる（本体が選ぶ踏切の絵は canal 用だけ）
    if second == "ami_canal_scenic":
        second = "ami_canal"
    return f"ami_crossing_{first[4:]}_{second[4:].replace('canal_', '')}"


def ami_names():
    """dat の名前 → (画面の名前〔一覧の頁と同じ〕, dat の obj)"""
    ja = lineup_page.read_tab(lineup.JA_TAB)
    return {o["name"]: (ja[o["name"]][0], o["obj"]) for pak in lineup_page.KINDS for o in lineup.pak_objs(pak[:-4]) if o["name"] in ja}


def groups(names, table):
    """版違い（同じ obj で、「（」の前が同じ名前）を 1 つにまとめる → [(札の文字, 一覧の行の名前)]。table は ami_names() の形"""
    missing = [n for n in names if n not in table]
    if missing:
        raise ValueError("used.json にある物が dat に無い（改名か削除。撮り直す）: " + ", ".join(missing))
    found = {}
    for n in names:
        label, obj = table[n]
        found.setdefault((label.split("（")[0], obj), []).append(n)
    return [(table[ns[0]][0] if len(ns) == 1 else f"{base} {len(ns)} 種", ns[0]) for (base, _), ns in sorted(found.items())]


def card_key(name, table):
    """--coverage で 1 つと数える単位。版違いは groups と同じ。踏切は道の組み合わせ違いなので、交わる相手（水路・歩道・道路など）ごとに 1 つ"""
    label, obj = table[name]
    if obj == "crossing":
        base = name.removesuffix("_fast")
        for end, kind in (("_ditch", "用水路の暗渠"), ("_canal", "運河の踏切"), ("_sidewalk", "歩行者専用踏切")):
            if base.endswith(end):
                return kind, obj
        return ("道路の踏切" if "_road_" in base else "線路どうしの交差"), obj
    # 括弧の中だけを落とす（「高速線（スラブ軌道）の高架」は地上と別の 1 つ）
    n = 1
    while n:
        label, n = re.subn(r"（[^（）]*）", "", label)
    return label, obj


def coverage(used, table, paks):
    """used（載った名前の集合）と paks（[(pak の名前, その物の dat の名前の一覧)]）から、(pak ごとの [(pak, 載った数, 全部の数, [載っていない (札, 種類, 名前の一覧)])], 数えない [(理由, 名前の一覧)])"""
    rows, excluded = [], {}
    for pak, names in paks:
        cards = {}
        for n in names:
            why = next((r for test, r in OUT_OF_SIGHT if test(n, pak)), None)
            if why:
                excluded.setdefault(why, []).append(n)
            else:
                cards.setdefault(card_key(n, table), []).append(n)
        if cards:
            missing = [(*k, v) for k, v in cards.items() if not used & set(v)]
            rows.append((pak, len(cards) - len(missing), len(cards), missing))
    return rows, list(excluded.items())


def print_coverage(gallery=GALLERY):
    with open(os.path.join(gallery, "themes.json"), encoding="utf8") as f:
        slugs = json.load(f)
    used = set()
    for slug in slugs:
        with open(os.path.join(gallery, slug, "used.json"), encoding="utf8") as f:
            used.update(json.load(f)["ami"])
    rows, excluded = coverage(used, ami_names(), [(p, [o["name"] for o in lineup.pak_objs(p[:-4])]) for p in lineup_page.KINDS])
    print(f"テーマ {len(slugs)} 個。載った {sum(r[1] for r in rows)} / {sum(r[2] for r in rows)}（版違い・踏切の道の組み合わせは 1 つと数える）")
    for pak, seen, total, missing in rows:
        print(f"{pak}: {seen} / {total}")
        for label, obj, names in missing:
            print(f"  - {label}（{obj}。{names[0]}{'' if len(names) == 1 else f' ほか {len(names) - 1}'}）")
    for why, names in excluded:
        print(f"数えない {len(names)} 物: {why}")


def section(slug, scene, used, table):
    e = html.escape
    figures = "".join(
        f'<figure><a href="{e(slug)}/{e(i["file"])}"><img src="{e(slug)}/{e(i["file"])}" alt="{e(i["alt"])}" loading="lazy"></a>'
        f'<figcaption>{e(i["alt"])}</figcaption></figure>' for i in scene["images"])
    ami = "".join(f'<li><a href="../#{e(n)}">{e(label)}</a></li>' for label, n in groups(used["ami"], table))
    other = [e(v) for v in used["pak128"]]
    if used["houses"]:
        other.append(f"住宅と商店 {len(used['houses'])} 種")
    if used["trees"]:
        other.append(f"木 {len(used['trees'])} 種")
    pak128 = f'<h3>使った物（pak128）</h3><ul>{"".join(f"<li>{v}</li>" for v in other)}</ul>' if other else ""
    return (f'<section id="{e(slug)}"><h2>{e(scene["title"])}</h2><p>{e(scene["text"])}</p>{figures}'
            f'<h3>使った物（AMI）</h3><ul>{ami}</ul>{pak128}</section>')


CSS = """:root{color-scheme:light dark}
body{margin:0 auto;max-width:1100px;padding:12px;font:16px/1.7 system-ui,sans-serif}
h1{font-size:1.4rem}h2{font-size:1.2rem;border-bottom:2px solid #8886;margin-top:2rem}h3{font-size:1rem;margin-bottom:.2rem}
figure{margin:0 0 1rem}img{max-width:100%;height:auto;display:block;border-radius:4px}figcaption{font-size:.85rem;opacity:.75}
ul{display:flex;flex-wrap:wrap;gap:.3rem .5rem;list-style:none;padding:0;margin:.3rem 0}
li{border:1px solid #8886;border-radius:4px;padding:0 .5rem;font-size:.9rem}nav li{border:none}"""


def build(out, gallery=GALLERY):
    """out に index.html とテーマごとの画像を作る。テーマの数を返す"""
    with open(os.path.join(gallery, "themes.json"), encoding="utf8") as f:
        slugs = json.load(f)
    table = ami_names()
    nav, body = [], []
    for slug in slugs:
        read = {}
        for n in ("scene", "used"):
            with open(os.path.join(gallery, slug, n + ".json"), encoding="utf8") as f:
                read[n] = json.load(f)
        os.makedirs(os.path.join(out, slug), exist_ok=True)
        for i in read["scene"]["images"]:
            shutil.copyfile(os.path.join(gallery, slug, i["file"]), os.path.join(out, slug, i["file"]))
        nav.append(f'<li><a href="#{html.escape(slug)}">{html.escape(read["scene"]["title"])}</a></li>')
        body.append(section(slug, read["scene"], read["used"], table))
    page = (f'<!DOCTYPE html>\n<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n'
            f'<title>{TITLE}</title><link rel="icon" href="data:,"><style>{CSS}</style></head><body>\n<h1>{TITLE}</h1>\n'
            '<p>AMI と pak128 の物だけで作った風景です。画像を押すと元の大きさで開きます。AMI の物の名前を押すと<a href="../">アドオン一覧</a>の行へ移ります。</p>\n'
            f'<nav><ul>{"".join(nav)}</ul></nav>\n{chr(10).join(body)}\n</body></html>\n')
    with open(os.path.join(out, "index.html"), "w", encoding="utf8", newline="\n") as f:
        f.write(page)
    return len(slugs)


def crop(src, theme, specs, gallery=GALLERY):
    for spec in specs:
        name, *box = spec.split(":")
        x, y, w, h, *size = map(int, box)   # size（幅:高さ）があれば縮める
        with Image.open(os.path.join(src, name + ".png")) as im:
            out = im.convert("RGB").crop((x, y, x + w, y + h))
            path = os.path.join(gallery, theme, name + ".webp")
            if size:   # 縮めると色が増えて可逆では数倍重くなるので、非可逆で保存する
                out.resize(tuple(size), Image.LANCZOS).save(path, quality=92, method=6)
            else:
                out.save(path, lossless=True, quality=100, method=6)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-o", "--out", default=os.path.join(HERE, "work", "gallery_page"))
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--used", nargs=2, metavar=("LOG", "THEME"))
    ap.add_argument("--crop", nargs="+", metavar="ARG")
    ap.add_argument("--coverage", action="store_true")
    args = ap.parse_args()
    if args.coverage:
        print_coverage()
        return 0
    if args.crop:
        crop(args.crop[0], args.crop[1], args.crop[2:])
        return 0
    if args.used:
        log, theme = args.used
        with open(log, encoding="utf8") as f:
            used = used_from_log(f.read())
        groups(used["ami"], ami_names())
        with open(os.path.join(GALLERY, theme, "used.json"), "w", encoding="utf8", newline="\n") as f:
            json.dump(used, f, ensure_ascii=False, indent=1)
            f.write("\n")
        print(f"[gallery_page] {theme}: AMI {len(used['ami'])} 物")
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        n = build(tmp if args.check else args.out)
    print(f"[gallery_page] {n} テーマ" + ("" if args.check else f": {args.out}"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
